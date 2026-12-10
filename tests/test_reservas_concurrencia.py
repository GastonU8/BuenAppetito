"""Regresión del cupo: 10 pedidos simultáneos y contrato REST.

Se incluye ANTES del arreglo para evidenciar la race condition del
algoritmo 'consultar cupos y luego insertar'.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta, time
import threading
import time as clock
from pathlib import Path
import sys

import pytest
from werkzeug.security import generate_password_hash

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from app import create_app
from database import db
from models import Usuario, Restaurante, Reserva
from services import ReservaService


@pytest.fixture
def escenario(tmp_path):
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "solo-en-pruebas-aleatorio",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(tmp_path / "carrera.sqlite"),
    })
    with app.app_context():
        db.create_all()
        usuarios = [
            Usuario(nombre_usuario=f"u{i}", email=f"u{i}@test.local",
                    password_hash=generate_password_hash("password-prueba"),
                    rol="CLIENTE", activo=True)
            for i in range(10)
        ]
        db.session.add_all(usuarios)
        db.session.flush()
        restaurante = Restaurante(nombre="Restaurante de prueba",
                                 tipo_cocina="Argentina",
                                 capacidad_total=3, propietario_id=usuarios[0].id)
        db.session.add(restaurante)
        db.session.commit()
        ids = [u.id for u in usuarios]
        rid = restaurante.id
    yield app, ids, rid
    with app.app_context():
        db.session.remove()
        db.drop_all()


def test_diez_solicitudes_concurrentes_no_sobrevenden(escenario, monkeypatch):
    app, ids, rid = escenario
    fecha, hora = date.today() + timedelta(days=3), time(21, 0)
    barrier = threading.Barrier(len(ids), timeout=15)

    # Amplía la ventana de carrera original sin intervenir la solución:
    # el método antiguo sumaba, luego esperaba y recién escribía.
    original_add = db.session.add
    def slow_add(item):
        if isinstance(item, Reserva):
            clock.sleep(0.04)
        return original_add(item)
    monkeypatch.setattr(db.session, "add", slow_add)

    def worker(uid):
        with app.app_context():
            u = db.session.get(Usuario, uid)
            barrier.wait()
            try:
                creada, error = ReservaService().crear_reserva(
                    u, rid, fecha, hora, 1
                )
                return creada is not None, error
            finally:
                db.session.remove()

    with ThreadPoolExecutor(max_workers=len(ids)) as pool:
        respuestas = list(pool.map(worker, ids))

    with app.app_context():
        activas = Reserva.query.filter_by(
            restaurante_id=rid, fecha=fecha, hora=hora
        ).filter(Reserva.estado.in_(("PENDIENTE", "CONFIRMADA"))).all()
        assert sum(r.numero_personas for r in activas) == 3
    assert sum(ok for ok, _ in respuestas) == 3
    assert sum(not ok for ok, _ in respuestas) == 7


def test_api_informa_disponibilidad_y_rechaza_409(escenario):
    app, ids, rid = escenario
    client = app.test_client()
    with client.session_transaction() as session:
        session["usuario_id"] = ids[1]
        session["usuario_rol"] = "CLIENTE"
    fecha = (date.today() + timedelta(days=4)).isoformat()
    url = f"/api/v1/restaurantes/{rid}/disponibilidad?fecha={fecha}&hora=20:00"
    disp = client.get(url)
    assert disp.status_code == 200
    assert disp.json["disponibles"] == 3
    payload = {"restaurante_id": rid, "fecha": fecha, "hora": "20:00", "personas": 3}
    creada = client.post("/api/v1/reservas", json=payload)
    assert creada.status_code == 201
    assert creada.json["estado"] == "PENDIENTE"
    rechazada = client.post("/api/v1/reservas", json=payload)
    assert rechazada.status_code == 409
    assert client.get(url).json["disponibles"] == 0


def test_api_csrf_requerido_con_configuracion_real(escenario):
    app, ids, rid = escenario
    app.config["WTF_CSRF_ENABLED"] = True
    cliente = app.test_client()
    with cliente.session_transaction() as sesion:
        sesion["usuario_id"] = ids[2]
    fecha = (date.today() + timedelta(days=5)).isoformat()
    datos = {"restaurante_id": rid, "fecha": fecha, "hora": "20:00", "personas": 2}
    sin_token = cliente.post("/api/v1/reservas", json=datos)
    assert sin_token.status_code == 400
    token = cliente.get("/api/v1/csrf")
    assert token.status_code == 200
    creada = cliente.post("/api/v1/reservas", json=datos,
                          headers={"X-CSRFToken": token.json["csrf_token"]})
    assert creada.status_code == 201
    assert creada.json["usuario_id"] == ids[2]
    propias = cliente.get("/api/v1/reservas/mias")
    assert propias.status_code == 200
    assert len(propias.json) == 1


def test_disponibilidad_libera_cancelaciones(escenario):
    app, ids, rid = escenario
    fecha, hora = date.today() + timedelta(days=2), time(20, 0)
    with app.app_context():
        usuario = db.session.get(Usuario, ids[1])
        reserva, error = ReservaService().crear_reserva(usuario, rid, fecha, hora, 3)
        assert reserva and error is None
        assert ReservaService.disponibilidad(rid, fecha, hora) == 0
        from services import ReservaEstadoService
        _, problema = ReservaEstadoService.cambiar_estado(reserva.id, "CANCELADA")
        assert problema is None
        assert ReservaService.disponibilidad(rid, fecha, hora) == 3
