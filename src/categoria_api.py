"""API de categorías y relación N:N con restaurantes (métodos seguros)."""
import re
from flask import Blueprint, jsonify, request, session
from flask_wtf.csrf import generate_csrf, validate_csrf
from wtforms.validators import ValidationError
from sqlalchemy.exc import IntegrityError
from database import db
from models import Categoria, Restaurante, Usuario

categoria_bp = Blueprint("categoria_api", __name__, url_prefix="/api/v1")

def actor(roles=None):
    uid = session.get("usuario_id")
    user = db.session.get(Usuario, uid) if isinstance(uid, int) else None
    if user is None or not user.activo:
        return None, (jsonify(error="Autenticación requerida"), 401)
    if roles and user.rol not in roles:
        return None, (jsonify(error="Sin permisos"), 403)
    return user, None

def check_csrf():
    try:
        validate_csrf(request.headers.get("X-CSRFToken", ""))
    except ValidationError:
        return jsonify(error="Token CSRF inválido"), 400
    return None

def serialize(c):
    return {"id": c.id, "nombre": c.nombre, "slug": c.slug}

def validated_payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, "Se requiere un objeto JSON"
    nombre, slug = data.get("nombre"), data.get("slug")
    if not isinstance(nombre, str) or not 1 <= len(nombre.strip()) <= 80:
        return None, "Nombre inválido (1–80 caracteres)"
    if not isinstance(slug, str) or len(slug) > 80 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        return None, "Slug inválido"
    return {"nombre": nombre.strip(), "slug": slug}, None

def allowed_restaurant(restaurante_id):
    user, error = actor({"PROPIETARIO", "ADMIN"})
    if error:
        return None, error
    restaurant = db.session.get(Restaurante, restaurante_id)
    if restaurant is None:
        return None, (jsonify(error="Restaurante inexistente"), 404)
    if user.rol != "ADMIN" and restaurant.propietario_id != user.id:
        return None, (jsonify(error="Restaurante de otro propietario"), 403)
    return restaurant, None

@categoria_bp.get("/csrf")
def token():
    _, error = actor()
    return error if error else jsonify(csrf_token=generate_csrf())

@categoria_bp.get("/categorias")
def listar():
    return jsonify([serialize(c) for c in db.session.query(Categoria).order_by(Categoria.nombre).all()])

@categoria_bp.get("/restaurantes/<int:rid>/categorias")
def listar_restaurante(rid):
    r = db.session.get(Restaurante, rid)
    return (jsonify([serialize(c) for c in r.categorias]) if r else (jsonify(error="Restaurante inexistente"), 404))

@categoria_bp.post("/categorias")
def crear():
    _, error = actor({"ADMIN"})
    if error:
        return error
    if (error := check_csrf()):
        return error
    data, problem = validated_payload()
    if problem:
        return jsonify(error=problem), 400
    c = Categoria(**data)
    db.session.add(c)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="Slug duplicado"), 409
    return jsonify(serialize(c)), 201

@categoria_bp.patch("/categorias/<int:cid>")
def editar(cid):
    _, error = actor({"ADMIN"})
    if error:
        return error
    if (error := check_csrf()):
        return error
    c = db.session.get(Categoria, cid)
    if c is None:
        return jsonify(error="Categoría inexistente"), 404
    data, problem = validated_payload()
    if problem:
        return jsonify(error=problem), 400
    c.nombre, c.slug = data["nombre"], data["slug"]
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error="Slug duplicado"), 409
    return jsonify(serialize(c))

@categoria_bp.delete("/categorias/<int:cid>")
def borrar(cid):
    _, error = actor({"ADMIN"})
    if error:
        return error
    if (error := check_csrf()):
        return error
    c = db.session.get(Categoria, cid)
    if c is None:
        return jsonify(error="Categoría inexistente"), 404
    if c.restaurantes:
        return jsonify(error="Primero desvincular restaurantes"), 409
    db.session.delete(c)
    db.session.commit()
    return "", 204

@categoria_bp.put("/restaurantes/<int:rid>/categorias/<int:cid>")
def vincular(rid, cid):
    r, error = allowed_restaurant(rid)
    if error:
        return error
    if (error := check_csrf()):
        return error
    c = db.session.get(Categoria, cid)
    if c is None:
        return jsonify(error="Categoría inexistente"), 404
    if c not in r.categorias:
        r.categorias.append(c)
        db.session.commit()
    return jsonify([serialize(item) for item in r.categorias])

@categoria_bp.delete("/restaurantes/<int:rid>/categorias/<int:cid>")
def desvincular(rid, cid):
    r, error = allowed_restaurant(rid)
    if error:
        return error
    if (error := check_csrf()):
        return error
    c = db.session.get(Categoria, cid)
    if c is None or c not in r.categorias:
        return jsonify(error="Asociación inexistente"), 404
    r.categorias.remove(c)
    db.session.commit()
    return "", 204
