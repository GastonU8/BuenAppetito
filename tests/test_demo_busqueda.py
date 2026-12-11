"""Datos de demostración reproducibles y búsqueda sin efectos secundarios."""
from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from app import create_app
from database import db
from models import Usuario, Restaurante, Plato, Oferta, Categoria


@pytest.fixture
def contexto(tmp_path):
    app = create_app({
        "TESTING": True,
        "WTF_CSRF_ENABLED": True,
        "SECRET_KEY": "clave-de-test-unicamente",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(tmp_path / "demo.sqlite"),
    })
    with app.app_context():
        db.create_all()
        propietario = Usuario(
            nombre_usuario="prop_demo_evidencias",
            email="prop_demo@example.test",
            rol="PROPIETARIO", plan="FREE", activo=True,
            password_hash="dummy-hash-no-usar",
        )
        invitado = Usuario(
            nombre_usuario="cliente_demo_evidencias",
            email="cliente_demo@example.test",
            rol="CLIENTE", plan="FREE", activo=True,
            password_hash="dummy-hash-no-usar",
        )
        db.session.add_all([propietario, invitado])
        db.session.commit()
        ids = (propietario.id, invitado.id)
    yield app, app.test_client(), ids
    with app.app_context():
        db.session.remove()
        db.drop_all()


def poblar(app):
    runner = app.test_cli_runner()
    resultado = runner.invoke(args=[
        "seed-demo", "--owner-email", "prop_demo@example.test", "--yes"
    ])
    assert resultado.exit_code == 0, resultado.output


def test_comando_demo_idempotente_y_sin_credenciales(contexto):
    app, _, ids = contexto
    poblar(app)
    poblar(app)
    with app.app_context():
        assert Usuario.query.count() == 2
        assert Restaurante.query.count() == 2
        assert Plato.query.count() == 4
        assert Oferta.query.count() == 2
        assert Categoria.query.count() == 2
        for r in Restaurante.query.all():
            assert r.propietario_id == ids[0]
            assert len(r.categorias) == 1
            assert r.nombre.startswith("[DEMO]")


def test_comando_demo_rechaza_produccion_sin_permiso(contexto, monkeypatch):
    app, _, _ = contexto
    monkeypatch.setenv("APP_ENV", "production")
    resultado = app.test_cli_runner().invoke(args=[
        "seed-demo", "--owner-email", "prop_demo@example.test", "--yes"
    ])
    assert resultado.exit_code != 0
    assert "--allow-production" in resultado.output
    with app.app_context():
        assert Restaurante.query.count() == 0


def test_comando_demo_no_crea_para_cliente(contexto):
    app, _, _ = contexto
    resultado = app.test_cli_runner().invoke(args=[
        "seed-demo", "--owner-email", "cliente_demo@example.test", "--yes"
    ])
    assert resultado.exit_code != 0
    with app.app_context():
        assert Restaurante.query.count() == 0


def test_busqueda_get_por_cocina_nombre_y_plato(contexto):
    app, cliente, (_, id_cliente) = contexto
    poblar(app)
    with cliente.session_transaction() as session:
        session["usuario_id"] = id_cliente
    todos = cliente.get("/buscar-restaurantes?nombre=DEMO")
    assert todos.status_code == 200
    assert b"Parrilla del Centro" in todos.data
    assert b"Casa de Pastas" in todos.data

    por_plato = cliente.get("/buscar-restaurantes?nombre_plato=Ravioles")
    assert por_plato.status_code == 200
    assert b"Casa de Pastas" in por_plato.data
    assert b"Parrilla del Centro" not in por_plato.data

    combinado = cliente.get(
        "/buscar-restaurantes?nombre=Pastas&tipo_cocina=Argentina&nombre_plato=Ravioles"
    )
    assert combinado.status_code == 200
    assert b"No se encontraron restaurantes" in combinado.data
    assert b"<form method=\"get\"" in combinado.data

    assert cliente.post("/buscar-restaurantes", data={"nombre": "DEMO"}).status_code == 405


def test_busqueda_no_modifica_la_base(contexto):
    app, cliente, (_, id_cliente) = contexto
    poblar(app)
    with cliente.session_transaction() as s:
        s["usuario_id"] = id_cliente
    with app.app_context():
        antes = (Restaurante.query.count(), Plato.query.count(), Oferta.query.count())
    for _ in range(3):
        assert cliente.get("/buscar-restaurantes?nombre=DEMO").status_code == 200
    with app.app_context():
        despues = (Restaurante.query.count(), Plato.query.count(), Oferta.query.count())
    assert antes == despues
