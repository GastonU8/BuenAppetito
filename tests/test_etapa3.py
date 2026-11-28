"""Pruebas de API y reglas de negocio con SQLite temporal."""
from datetime import date, datetime, timedelta, time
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
def environment(tmp_path):
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "solo-test-no-usar-en-produccion",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(tmp_path / "test.sqlite"),
    })
    with app.app_context():
        db.create_all()
        admin = Usuario(nombre_usuario="admin", email="admin@test.local", password_hash=generate_password_hash("test"), rol="ADMIN", activo=True)
        owner = Usuario(nombre_usuario="owner", email="owner@test.local", password_hash=generate_password_hash("test"), rol="PROPIETARIO", activo=True)
        other = Usuario(nombre_usuario="other", email="other@test.local", password_hash=generate_password_hash("test"), rol="PROPIETARIO", activo=True)
        client = Usuario(nombre_usuario="client", email="client@test.local", password_hash=generate_password_hash("test"), rol="CLIENTE", activo=True)
        db.session.add_all([admin, owner, other, client])
        db.session.flush()
        restaurant = Restaurante(nombre="Local prueba", tipo_cocina="Italiana", capacidad_total=4, propietario_id=owner.id)
        db.session.add(restaurant)
        db.session.commit()
        ids = (admin.id, owner.id, other.id, client.id, restaurant.id)
    yield app, app.test_client(), ids
    with app.app_context():
        db.session.remove()
        db.drop_all()

def authenticate(client, uid):
    with client.session_transaction() as s:
        s["usuario_id"] = uid
    response = client.get("/api/v1/csrf")
    assert response.status_code == 200
    return {"X-CSRFToken": response.json["csrf_token"]}

def test_crud_categorias_y_relacion_nn(environment):
    app, web, (admin, owner, other, customer, restaurant) = environment
    assert web.get("/api/v1/categorias").status_code == 200
    authenticate(web, customer)
    assert web.post("/api/v1/categorias", json={"nombre":"Vegano","slug":"vegano"}).status_code == 403
    h = authenticate(web, admin)
    assert web.post("/api/v1/categorias", json={"nombre":"Vegano","slug":"vegano"}).status_code == 400
    created = web.post("/api/v1/categorias", json={"nombre":"Vegano","slug":"vegano"}, headers=h)
    assert created.status_code == 201
    cat = created.json["id"]
    assert web.post("/api/v1/categorias", json={"nombre":"Vegano","slug":"vegano"}, headers=h).status_code == 409
    edited = web.patch(f"/api/v1/categorias/{cat}", json={"nombre":"Vegetariano","slug":"vegetariano"}, headers=h)
    assert edited.status_code == 200
    h = authenticate(web, other)
    assert web.put(f"/api/v1/restaurantes/{restaurant}/categorias/{cat}", headers=h).status_code == 403
    h = authenticate(web, owner)
    assert web.put(f"/api/v1/restaurantes/{restaurant}/categorias/{cat}", headers=h).status_code == 200
    assert len(web.get(f"/api/v1/restaurantes/{restaurant}/categorias").json) == 1
    h = authenticate(web, admin)
    assert web.delete(f"/api/v1/categorias/{cat}", headers=h).status_code == 409
    assert web.delete(f"/api/v1/restaurantes/{restaurant}/categorias/{cat}", headers=h).status_code == 204
    assert web.delete(f"/api/v1/categorias/{cat}", headers=h).status_code == 204

def test_canceladas_no_ocupan_y_limites_de_reservas(environment):
    app, _, (admin, owner, other, customer, restaurant) = environment
    with app.app_context():
        user = db.session.get(Usuario, customer)
        fecha = date.today() + timedelta(days=2)
        hora = time(20, 0)
        service = ReservaService()
        r1, error = service.crear_reserva(user, restaurant, fecha, hora, 4)
        assert error is None
        r2, error = service.crear_reserva(user, restaurant, fecha, hora, 1)
        assert r2 is None and error is not None
        r1.estado = "CANCELADA"
        db.session.commit()
        r3, error = service.crear_reserva(user, restaurant, fecha, hora, 3)
        assert r3 is not None and error is None
        assert service.crear_reserva(user, restaurant, fecha, hora, 0)[0] is None
        assert service.crear_reserva(user, restaurant, date.today()-timedelta(days=1), hora, 1)[0] is None

def test_smtp_opcional_sin_credenciales(environment, monkeypatch):
    app, _, (admin, owner, other, customer, restaurant) = environment
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.delenv("SMTP_FROM", raising=False)
    with app.app_context():
        from notification_service import notificar_reserva
        user = db.session.get(Usuario, customer)
        res = Reserva(usuario_id=user.id, restaurante_id=restaurant, fecha=date.today()+timedelta(days=1), hora=time(20), numero_personas=2, estado="PENDIENTE")
        db.session.add(res)
        db.session.commit()
        assert notificar_reserva(res) is False
