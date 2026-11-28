from datetime import datetime, date
from flask import Blueprint, render_template, request, redirect, url_for, flash
from services import (
    requiere_login,
    requiere_rol,
    UsuarioFacade,
    ReservaService,
    ReservaEstadoService,
)
from models import Restaurante, Reserva

reserva_bp = Blueprint("reserva", __name__)

# Instancia del servicio de reservas
reserva_service = ReservaService()


@reserva_bp.route("/reservar/<int:restaurante_id>")
@requiere_login
def reservar_form(restaurante_id):
    restaurante = Restaurante.query.get(restaurante_id)
    if not restaurante:
        flash("Restaurante no encontrado", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    fecha_hoy = date.today().isoformat()

    return render_template(
        "reservar_form.html",
        restaurante=restaurante,
        fecha_hoy=fecha_hoy,
    )

@reserva_bp.route("/reservar/crear", methods=["POST"])
@requiere_login
def crear_reserva():
    usuario = UsuarioFacade.obtener_usuario_actual()
    try:
        restaurante_id = int(request.form["restaurante_id"])
        fecha = datetime.strptime(request.form["fecha"], "%Y-%m-%d").date()
        hora = datetime.strptime(request.form["hora"], "%H:%M").time()
        personas = int(request.form["personas"])
    except (ValueError, KeyError):
        flash("Datos de reserva inválidos. Verificá la fecha, hora y cantidad de personas.", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    reserva, error = reserva_service.crear_reserva(
        usuario, restaurante_id, fecha, hora, personas
    )

    if error:
        flash(error, "danger")
        return redirect(url_for("reserva.reservar_form", restaurante_id=restaurante_id))

    flash("Reserva creada con éxito", "success")
    return redirect(url_for("reserva.mis_reservas"))


@reserva_bp.route("/mis-reservas")
@requiere_login
def mis_reservas():
    usuario = UsuarioFacade.obtener_usuario_actual()
    reservas = Reserva.query.filter_by(usuario_id=usuario.id).order_by(
        Reserva.fecha.desc(), Reserva.hora.desc()
    ).all()
    return render_template("mis_reservas.html", reservas=reservas)


@reserva_bp.route("/restaurante/<int:restaurante_id>/reservas")
@requiere_login
@requiere_rol("PROPIETARIO", "ADMIN")
def reservas_restaurante(restaurante_id):
    restaurante = Restaurante.query.get(restaurante_id)
    if not restaurante:
        flash("Restaurante no encontrado", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    usuario = UsuarioFacade.obtener_usuario_actual()
    if usuario.rol == "PROPIETARIO" and restaurante.propietario_id != usuario.id:
        flash("No puedes ver las reservas de un restaurante que no es tuyo", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    reservas = Reserva.query.filter_by(restaurante_id=restaurante_id).order_by(
        Reserva.fecha.desc(), Reserva.hora.desc()
    ).all()

    return render_template(
        "reservas_restaurantes.html",
        restaurante=restaurante,
        reservas=reservas
    )

@reserva_bp.route("/reserva/<int:reserva_id>/estado/<nuevo_estado>", methods=["POST"])
@requiere_login
def cambiar_estado_reserva(reserva_id, nuevo_estado):
    """Autorizar cada mutación por titularidad y rol reales."""
    from flask import abort
    from database import db
    usuario = UsuarioFacade.obtener_usuario_actual()
    reserva = db.session.get(Reserva, reserva_id)
    if reserva is None:
        abort(404)
    if usuario.rol == "CLIENTE":
        if reserva.usuario_id != usuario.id or nuevo_estado != "CANCELADA":
            abort(403)
    elif usuario.rol == "PROPIETARIO":
        if reserva.restaurante.propietario_id != usuario.id:
            abort(403)
    elif usuario.rol != "ADMIN":
        abort(403)
    _, error = ReservaEstadoService.cambiar_estado(reserva_id, nuevo_estado)
    if error:
        flash(error, "danger")
    else:
        flash(f"Reserva actualizada a {nuevo_estado}", "success")
    if usuario.rol == "CLIENTE":
        return redirect(url_for("reserva.mis_reservas"))
    return redirect(url_for("reserva.reservas_restaurante", restaurante_id=reserva.restaurante_id))
