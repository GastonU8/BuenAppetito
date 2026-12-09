"""Contrato REST de reservas: disponibilidad, alta e historial.

Las mutaciones usan el token X-CSRFToken (Flask-WTF global) y la cookie
de sesión, igual que las operaciones existentes.
"""
from datetime import date, datetime, time
from flask import Blueprint, jsonify, request
from database import db
from models import Reserva, Restaurante
from categoria_api import actor
from services import ReservaService

reserva_api_bp = Blueprint("reserva_api", __name__, url_prefix="/api/v1")
servicio = ReservaService()


def parse_fecha_hora(fecha, hora):
    if not isinstance(fecha, str) or not isinstance(hora, str):
        return None
    try:
        fecha_obj = date.fromisoformat(fecha)
        hora_obj = time.fromisoformat(hora)
        # Limitar precisión a franjas HH:MM; no aceptar segundos.
        if len(hora) != 5 or hora_obj.second or hora_obj.microsecond:
            return None
        return fecha_obj, hora_obj
    except ValueError:
        return None


def serializar(reserva):
    return {
        "id": reserva.id,
        "restaurante_id": reserva.restaurante_id,
        "usuario_id": reserva.usuario_id,
        "fecha": reserva.fecha.isoformat(),
        "hora": reserva.hora.strftime("%H:%M"),
        "personas": reserva.numero_personas,
        "estado": reserva.estado,
    }


@reserva_api_bp.get("/restaurantes/<int:restaurante_id>/disponibilidad")
def disponibilidad(restaurante_id):
    parsed = parse_fecha_hora(request.args.get("fecha"), request.args.get("hora"))
    if not parsed:
        return jsonify(error="Fecha u hora inválida; usar AAAA-MM-DD y HH:MM"), 400
    fecha, hora = parsed
    if datetime.combine(fecha, hora) <= datetime.now():
        return jsonify(error="Fecha y hora deben ser futuras"), 400
    restaurante = db.session.get(Restaurante, restaurante_id)
    if restaurante is None:
        return jsonify(error="Restaurante inexistente"), 404
    libres = servicio.disponibilidad(restaurante_id, fecha, hora)
    return jsonify(
        restaurante_id=restaurante_id,
        fecha=fecha.isoformat(),
        hora=hora.strftime("%H:%M"),
        capacidad=restaurante.capacidad_total,
        disponibles=libres,
        nota="Disponibilidad informativa. Se confirma al crear la reserva.",
    )


@reserva_api_bp.post("/reservas")
def crear_reserva_api():
    usuario, error = actor({"CLIENTE", "ADMIN"})
    if error:
        return error
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Enviar objeto JSON"), 400
    parsed = parse_fecha_hora(data.get("fecha"), data.get("hora"))
    personas = data.get("personas")
    restaurante_id = data.get("restaurante_id")
    if not parsed or type(personas) is not int or type(restaurante_id) is not int:
        return jsonify(error="Datos inválidos: restaurante_id, fecha, hora, personas"), 400
    if personas < 1:
        return jsonify(error="Personas debe ser mayor que cero"), 400
    if restaurante_id < 1:
        return jsonify(error="Restaurante inválido"), 400
    fecha, hora = parsed
    if datetime.combine(fecha, hora) <= datetime.now():
        return jsonify(error="Fecha y hora deben ser futuras"), 400
    creada, problem = servicio.crear_reserva(usuario, restaurante_id, fecha, hora, personas)
    if problem:
        if problem == "El restaurante no existe":
            return jsonify(error=problem), 404
        if "capacidad" in problem.lower():
            return jsonify(error=problem), 409
        return jsonify(error=problem), 400
    return jsonify(serializar(creada)), 201


@reserva_api_bp.get("/reservas/mias")
def mis_reservas_api():
    usuario, error = actor()
    if error:
        return error
    reservas = (
        db.session.query(Reserva)
        .filter(Reserva.usuario_id == usuario.id)
        .order_by(Reserva.fecha.desc(), Reserva.hora.desc())
        .all()
    )
    return jsonify([serializar(r) for r in reservas])
