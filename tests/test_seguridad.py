"""Regresión de seguridad: permisos, mutaciones GET y CSRF."""
from datetime import date, timedelta, time
from pathlib import Path
import sys
import pytest
from werkzeug.security import generate_password_hash

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from app import create_app
from database import db
from models import Usuario, Restaurante, Reserva

@pytest.fixture()
def env(tmp_path):
    app = create_app({"TESTING":True, "WTF_CSRF_ENABLED":True,
                      "SECRET_KEY":"clave-de-test-no-es-de-produccion",
                      "SQLALCHEMY_DATABASE_URI":"sqlite:///"+str(tmp_path/"secure.db")})
    with app.app_context():
        db.create_all()
        people=[]
        for role in ("ADMIN","PROPIETARIO","PROPIETARIO","CLIENTE","CLIENTE"):
            name=f"p{len(people)}"
            user=Usuario(nombre_usuario=name,email=f"{name}@example.test",password_hash=generate_password_hash("Password123!"),rol=role,activo=True)
            db.session.add(user);people.append(user)
        db.session.flush()
        restaurants=[
            Restaurante(nombre="R1",tipo_cocina="Italiana",capacidad_total=20,propietario_id=people[1].id),
            Restaurante(nombre="R2",tipo_cocina="Argentina",capacidad_total=20,propietario_id=people[2].id)
        ]
        db.session.add_all(restaurants);db.session.flush()
        r=Reserva(usuario_id=people[3].id,restaurante_id=restaurants[0].id,
                  fecha=date.today()+timedelta(days=2),hora=time(21),numero_personas=2,estado="PENDIENTE")
        db.session.add(r);db.session.commit()
        ids=[u.id for u in people];reservation_id=r.id
    yield app, app.test_client(), ids, reservation_id
    with app.app_context():
        db.session.remove();db.drop_all()

def login_as(client,id):
    with client.session_transaction() as s:
        s["usuario_id"]=id
        s["usuario_rol"]="ADMIN" # incluso una sesión manipulada no debe elevar permisos
    with client.session_transaction() as s:
        s["usuario_rol"]="CLIENTE"
    # Token generado por Flask-WTF para la sesión en pruebas.
    from flask_wtf.csrf import generate_csrf
    with client.application.test_request_context():
        pass
    resp=client.get("/login")
    import re
    match=re.search(r'name="csrf_token" value="([^"]+)"',resp.get_data(as_text=True))
    assert match is not None
    return match.group(1)

def test_debug_endpoint_desaparece(env):
    app,client,ids,res=env
    assert client.get("/debug/set_rol/ADMIN").status_code==404

def test_registro_publico_no_puede_autoproclamarse_propietario(env):
    app,client,ids,res=env
    token=login_as(client,ids[3])
    response=client.post("/register",data={
        "csrf_token":token,"nombre_usuario":"nuevo_usuario",
        "email":"nuevo@example.test","password":"Password123!","rol":"PROPIETARIO"
    })
    assert response.status_code==302
    with app.app_context():
        assert Usuario.query.filter_by(nombre_usuario="nuevo_usuario").first().rol=="CLIENTE"

def test_get_no_cambia_reserva_ni_usuario(env):
    app,client,ids,res=env
    login_as(client,ids[0])
    assert client.get(f"/reserva/{res}/estado/CANCELADA").status_code==405
    assert client.get(f"/admin/usuarios/{ids[3]}/toggle-activo").status_code==405
    assert client.get("/mi-plan/activar-demo").status_code==405
    with app.app_context():
        assert db.session.get(Reserva,res).estado=="PENDIENTE"
        assert db.session.get(Usuario,ids[3]).activo

def test_sin_token_no_hay_modificacion(env):
    app,client,ids,res=env
    login_as(client,ids[0])
    assert client.post(f"/reserva/{res}/estado/CANCELADA").status_code==400
    with app.app_context():
        assert db.session.get(Reserva,res).estado=="PENDIENTE"

def test_propietario_ajeno_no_puede_modificar_reserva(env):
    app,client,ids,res=env
    token=login_as(client,ids[2])
    response=client.post(f"/reserva/{res}/estado/CONFIRMADA",data={"csrf_token":token})
    assert response.status_code==403
    with app.app_context():
        assert db.session.get(Reserva,res).estado=="PENDIENTE"

def test_cliente_no_puede_cambiar_reserva_ajena(env):
    app,client,ids,res=env
    token=login_as(client,ids[4])
    response=client.post(f"/reserva/{res}/estado/CANCELADA",data={"csrf_token":token})
    assert response.status_code==403

def test_cambios_de_estado_validos_y_terminales(env):
    app,client,ids,res=env
    token=login_as(client,ids[1])
    r=client.post(f"/reserva/{res}/estado/CONFIRMADA",data={"csrf_token":token})
    assert r.status_code==302
    r=client.post(f"/reserva/{res}/estado/COMPLETADA",data={"csrf_token":token})
    assert r.status_code==302
    r=client.post(f"/reserva/{res}/estado/CANCELADA",data={"csrf_token":token},follow_redirects=True)
    assert r.status_code==200
    with app.app_context():
        assert db.session.get(Reserva,res).estado=="COMPLETADA"

def test_admin_puede_promover_sin_habilitar_autoelevacion(env):
    app,client,ids,res=env
    token=login_as(client,ids[0])
    r=client.post(f"/admin/usuarios/{ids[3]}/rol",data={"csrf_token":token,"rol":"PROPIETARIO"})
    assert r.status_code==302
    with app.app_context():
        assert db.session.get(Usuario,ids[3]).rol=="PROPIETARIO"
    assert client.post(f"/admin/usuarios/{ids[0]}/rol",data={"csrf_token":token,"rol":"CLIENTE"}).status_code==403
