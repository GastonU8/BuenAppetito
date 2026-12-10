"""Verifica validación del dominio y correo externo sin enviar emails reales."""
from datetime import date, timedelta, time
from pathlib import Path
import sys

import pytest
from werkzeug.security import generate_password_hash

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from app import create_app
from database import db
from models import Usuario, Restaurante, Plato, Oferta, Reserva
from services import ReservaService, UsuarioFacade


@pytest.fixture()
def escenario(tmp_path):
    app = create_app({
        "TESTING": True, "WTF_CSRF_ENABLED": True,
        "SECRET_KEY": "solo-para-pruebas-no-publicar",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(tmp_path / "validacion.sqlite"),
    })
    with app.app_context():
        db.create_all()
        owner = Usuario(nombre_usuario="owner_validaciones",
                        email="owner@example.test",
                        password_hash=generate_password_hash("TestPass123!"),
                        rol="PROPIETARIO", activo=True)
        other = Usuario(nombre_usuario="owner_ajeno",
                        email="other@example.test",
                        password_hash=generate_password_hash("TestPass123!"),
                        rol="PROPIETARIO", activo=True)
        client = Usuario(nombre_usuario="cliente_validaciones",
                         email="cliente@example.test",
                         password_hash=generate_password_hash("TestPass123!"),
                         rol="CLIENTE", activo=True)
        db.session.add_all([owner, other, client])
        db.session.flush()
        restaurant = Restaurante(nombre="Restaurante Prueba", tipo_cocina="Criolla",
                                capacidad_total=10, propietario_id=owner.id)
        db.session.add(restaurant)
        db.session.commit()
        ids = {"owner": owner.id, "other": other.id, "client": client.id,
               "restaurant": restaurant.id}
    yield app, app.test_client(), ids
    with app.app_context():
        db.session.remove()
        db.drop_all()


def autenticarse(client, uid):
    with client.session_transaction() as sesion:
        sesion["usuario_id"] = uid
    response = client.get("/api/v1/csrf")
    assert response.status_code == 200
    return response.json["csrf_token"]


def test_restaurante_rechaza_capacidad_incorrecta_y_acepta_valido(escenario):
    app, client, ids = escenario
    token = autenticarse(client, ids["owner"])
    ruta = "/restaurantes/nuevo"
    for raw in ("-1", "0", "NaN", "1.5", "10001"):
        respuesta = client.post(ruta, data={
            "csrf_token": token, "nombre": "Mi local",
            "tipo_cocina": "Parrilla", "capacidad_total": raw,
        })
        assert respuesta.status_code == 400
    with app.app_context():
        assert Restaurante.query.count() == 1
    ok = client.post(ruta, data={
        "csrf_token": token, "nombre": "Nuevo restaurante",
        "tipo_cocina": "Parrilla", "capacidad_total": "40",
    })
    assert ok.status_code == 302
    with app.app_context():
        assert Restaurante.query.count() == 2


def test_platos_no_permiten_precios_negativos_ni_infinitos(escenario):
    app, client, ids = escenario
    token = autenticarse(client, ids["owner"])
    ruta = f"/restaurante/{ids['restaurant']}/menu/nuevo"
    for precio in ("-15", "NaN", "Infinity", "abc", "5.999"):
        resp = client.post(ruta, data={
            "csrf_token": token, "nombre": "Milanesa",
            "descripcion": "Test", "precio": precio,
        })
        assert resp.status_code == 400
    with app.app_context():
        assert Plato.query.count() == 0
    ok = client.post(ruta, data={
        "csrf_token": token, "nombre": "Milanesa",
        "descripcion": "Test", "precio": "1500.50",
    })
    assert ok.status_code == 302
    with app.app_context():
        plato = Plato.query.one()
        assert plato.precio == 1500.5
        plato_id = plato.id
    invalid_edit = client.post(f"/plato/{plato_id}/editar", data={
        "csrf_token": token, "nombre": "Precio inválido",
        "descripcion": "Test", "precio": "-500",
    })
    assert invalid_edit.status_code == 400
    with app.app_context():
        assert db.session.get(Plato, plato_id).precio == 1500.5

    autenticarse(client, ids["other"])
    denegada = client.post(f"/plato/{plato_id}/eliminar", data={"csrf_token":token})
    # La sesión cambia; el token anterior sigue siendo el mismo en una cookie,
    # pero nunca puede eliminar el registro del dueño legítimo.
    assert denegada.status_code in (302, 400, 403)
    with app.app_context():
        assert Plato.query.count() == 1


def test_oferta_fechas_y_porcentaje_son_validaciones_del_servidor(escenario):
    app, client, ids = escenario
    token = autenticarse(client, ids["owner"])
    ruta = f"/restaurante/{ids['restaurant']}/ofertas/nueva"
    datos = {
        "csrf_token": token, "titulo": "Promoción",
        "descripcion": "Un descuento de prueba",
        "fecha_inicio": "2027-01-01", "fecha_fin": "2027-01-15",
        "descuento_porcentaje": "15",
    }
    for invalido in ("-10", "101", "NaN", "Infinity"):
        r = client.post(ruta, data={**datos, "descuento_porcentaje": invalido})
        assert r.status_code == 400
    r = client.post(ruta, data={**datos, "fecha_fin": "2026-12-31"})
    assert r.status_code == 400
    with app.app_context():
        assert Oferta.query.count() == 0
    ok = client.post(ruta, data=datos)
    assert ok.status_code == 302
    with app.app_context():
        item = Oferta.query.one()
        item_id = item.id
    r = client.post(f"/oferta/{item_id}/editar",
        data={**datos, "descuento_porcentaje": "-1"})
    assert r.status_code == 400
    with app.app_context():
        assert db.session.get(Oferta, item_id).descuento_porcentaje == 15


def test_fachada_no_permite_asignar_admin_por_parametro(escenario):
    app, client, ids = escenario
    with app.app_context():
        usuario, error = UsuarioFacade.registrar_usuario(
            "intenta_admin", "intenta@example.test", "una-contrasenia", rol="ADMIN"
        )
        assert usuario is None and error is not None
        assert Usuario.query.filter_by(email="intenta@example.test").first() is None


def test_correo_smtp_simulado_sale_despues_de_registrar(escenario, monkeypatch):
    app, _, ids = escenario
    correos = []
    eventos = []
    class SMTPFalso:
        def __init__(self, host, port, timeout):
            assert host == "smtp.test.local"
            assert port == 587
            assert timeout == 8
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False
        def starttls(self):
            eventos.append("tls")
        def login(self, username, password):
            eventos.append(("login", username))
        def send_message(self, message):
            correos.append(message)

    monkeypatch.setenv("SMTP_HOST", "smtp.test.local")
    monkeypatch.setenv("SMTP_FROM", "avisos@example.test")
    monkeypatch.setenv("SMTP_USERNAME", "usuario-test")
    monkeypatch.setenv("SMTP_PASSWORD", "clave-falsa")
    monkeypatch.setenv("SMTP_USE_TLS", "true")
    monkeypatch.setattr("notification_service.smtplib.SMTP", SMTPFalso)

    with app.app_context():
        usuario = db.session.get(Usuario, ids["client"])
        creada, error = ReservaService().crear_reserva(
            usuario, ids["restaurant"], date.today() + timedelta(days=2), time(20), 2
        )
        assert error is None
        assert creada.estado == "PENDIENTE"
        assert Reserva.query.count() == 1
    assert len(correos) == 1
    assert correos[0]["To"] == "cliente@example.test"
    assert "PENDIENTE" in correos[0].get_content()
    assert "tls" in eventos
    assert ("login", "usuario-test") in eventos


def test_fallo_smtp_no_borra_reserva(escenario, monkeypatch):
    app, _, ids = escenario
    monkeypatch.setenv("SMTP_HOST", "smtp.test.local")
    monkeypatch.setenv("SMTP_FROM", "avisos@example.test")

    class SMTPConError:
        def __init__(self, *args, **kwargs):
            raise OSError("Servidor SMTP de pruebas no disponible")

    monkeypatch.setattr("notification_service.smtplib.SMTP", SMTPConError)
    with app.app_context():
        usuario = db.session.get(Usuario, ids["client"])
        creada, error = ReservaService().crear_reserva(
            usuario, ids["restaurant"], date.today() + timedelta(days=3), time(21), 1
        )
        assert error is None
        assert creada.id is not None
        assert Reserva.query.count() == 1
