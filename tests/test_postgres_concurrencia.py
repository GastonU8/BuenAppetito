"""Prueba transaccional con PostgreSQL 16 real.

GitHub Actions arranca un contenedor PostgreSQL de prueba y aplica las
migraciones antes de ejecutar este archivo. No altera ninguna BD real.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta, time
from pathlib import Path
import os
import sys
import threading

from werkzeug.security import generate_password_hash
from sqlalchemy import func

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from app import create_app
from database import db
from models import Reserva, Restaurante, Usuario
from services import ReservaService


def test_postgresql_diez_solicitudes_compiten_por_tres_plazas():
    uri = os.environ["DATABASE_URL"]
    assert uri.startswith(("postgresql://", "postgresql+psycopg://")), (
        "Esta prueba debe correr en PostgreSQL, nunca en SQLite"
    )
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "ci-only-not-a-production-secret",
        "SQLALCHEMY_DATABASE_URI": uri,
    })
    with app.app_context():
        assert db.engine.dialect.name == "postgresql"
        people = [
            Usuario(nombre_usuario=f"pg_cliente_{i}",
                    email=f"pg_cliente_{i}@example.test",
                    password_hash=generate_password_hash("password-de-prueba"),
                    rol="CLIENTE", activo=True)
            for i in range(10)
        ]
        db.session.add_all(people)
        db.session.flush()
        r = Restaurante(nombre="Restaurante PG", tipo_cocina="Regional",
                        capacidad_total=3, propietario_id=people[0].id)
        db.session.add(r)
        db.session.commit()
        rid = r.id
        user_ids = [u.id for u in people]
    fecha, hora = date.today() + timedelta(days=5), time(21, 0)
    barrier = threading.Barrier(10, timeout=15)

    def reservar(uid):
        with app.app_context():
            try:
                usuario = db.session.get(Usuario, uid)
                barrier.wait()
                creada, error = ReservaService().crear_reserva(
                    usuario, rid, fecha, hora, 1
                )
                return (creada is not None), error
            finally:
                db.session.remove()

    with ThreadPoolExecutor(max_workers=10) as executor:
        results = list(executor.map(reservar, user_ids))

    with app.app_context():
        plazas_ocupadas = (
            db.session.query(func.coalesce(func.sum(Reserva.numero_personas), 0))
            .filter(Reserva.restaurante_id == rid,
                    Reserva.fecha == fecha, Reserva.hora == hora,
                    Reserva.estado.in_(("PENDIENTE", "CONFIRMADA")))
            .scalar()
        )
        assert plazas_ocupadas == 3, "Se creó una sobreventa"
        assert Reserva.query.filter_by(restaurante_id=rid).count() == 3
        db.session.remove()
    assert sum(ok for ok, _ in results) == 3
    assert sum(not ok for ok, _ in results) == 7
    assert all("capacidad" in (error or "").lower() for ok, error in results if not ok)
