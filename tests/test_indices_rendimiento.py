"""Indices para el MVP: comprobar presencia y plan de consulta con 50.000 reservas.

La prueba no usa tiempos máximos arbitrarios: el tiempo depende de la máquina.
Se comprueba que el motor realmente emplee el índice para buscar capacidad.
"""
from datetime import date, datetime, timedelta, time
from pathlib import Path
import sys

import pytest
from sqlalchemy import insert, inspect, text

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from app import create_app
from database import db
from models import Reserva, Restaurante, Usuario


@pytest.fixture
def app_con_datos(tmp_path):
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "clave-solo-pruebas-performance",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(tmp_path / "indices.sqlite"),
    })
    with app.app_context():
        db.create_all()
        propietario = Usuario(
            nombre_usuario="prop_rendimiento",
            email="prop-rendimiento@example.test",
            password_hash="hash-prueba-no-autenticable",
            rol="PROPIETARIO",
            activo=True,
        )
        db.session.add(propietario)
        db.session.flush()
        restaurante = Restaurante(
            nombre="Restaurante Rendimiento", tipo_cocina="Regional",
            capacidad_total=100, propietario_id=propietario.id,
        )
        db.session.add(restaurante)
        db.session.commit()
        yield app, propietario.id, restaurante.id
        db.session.remove()
        db.drop_all()


def test_indices_de_reserva_presentes(app_con_datos):
    app, _, _ = app_con_datos
    with app.app_context():
        nombres = {
            idx["name"] for idx in inspect(db.engine).get_indexes("reservas")
        }
        assert "ix_reservas_rest_fecha_hora_estado" in nombres
        assert "ix_reservas_usuario_fecha_hora" in nombres
        assert "ix_restaurantes_propietario" in {
            idx["name"] for idx in inspect(db.engine).get_indexes("restaurantes")
        }
        assert "ix_platos_restaurante" in {
            idx["name"] for idx in inspect(db.engine).get_indexes("platos")
        }


def test_plan_consulta_aforo_50000_registros(app_con_datos):
    app, usuario_id, restaurante_id = app_con_datos
    dias = date(2027, 1, 1)
    estados = ("PENDIENTE", "CONFIRMADA", "CANCELADA", "COMPLETADA")
    with app.app_context():
        # Inserción masiva exclusiva del entorno temporal: sin datos reales.
        batch = []
        for i in range(50_000):
            batch.append({
                "fecha": dias + timedelta(days=i % 365),
                "hora": time(19 + (i % 4), 0),
                "numero_personas": 1,
                # El default legado datetime.utcnow genera 50.000 warnings.
                # Valor fijo evita ruido sin cambiar la lógica productiva.
                "creado_en": datetime(2027, 1, 1, 0, 0),
                "estado": estados[i % 4],
                "usuario_id": usuario_id,
                "restaurante_id": restaurante_id,
            })
            if len(batch) == 1000:
                db.session.execute(insert(Reserva), batch)
                batch.clear()
        if batch:
            db.session.execute(insert(Reserva), batch)
        db.session.commit()

        db.session.execute(text("ANALYZE"))
        base = """
            FROM reservas
            WHERE restaurante_id = :restaurante
              AND fecha = :fecha
              AND hora = :hora
              AND estado IN ('PENDIENTE','CONFIRMADA')
        """
        args = {
            "restaurante": restaurante_id,
            "fecha": "2027-01-03",
            "hora": "20:00:00.000000",
        }
        consulta = text("SELECT COALESCE(SUM(numero_personas), 0) " + base)
        resultado = db.session.execute(consulta, args).scalar_one()
        assert isinstance(resultado, int) and resultado >= 0

        explicacion = text("EXPLAIN QUERY PLAN " + str(consulta))
        planes = db.session.execute(explicacion, args).all()
        detalle = " ".join(str(fila[-1]) for fila in planes).lower()
        assert "ix_reservas_rest_fecha_hora_estado" in detalle, detalle

        # El test comprueba el plan, no promete un tiempo de respuesta
        # universal. Benchmark real en PostgreSQL requiere EXPLAIN ANALYZE.
