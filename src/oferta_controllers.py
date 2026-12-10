from datetime import date

from flask import Blueprint, render_template, request, redirect, url_for, flash

from services import requiere_login, requiere_rol, UsuarioFacade
from database import db
from models import Restaurante, Oferta
from domain_validation import oferta as validar_oferta, DatoInvalido

oferta_bp = Blueprint("oferta", __name__)


def _es_propietario(usuario, restaurante):
    return usuario and restaurante and restaurante.propietario_id == usuario.id


# ---------- Ofertas públicas (clientes) ----------

@oferta_bp.route("/ofertas")
@requiere_login
def ver_ofertas_publicas():
    hoy = date.today()
    ofertas = Oferta.query.filter(
        Oferta.fecha_inicio <= hoy,
        Oferta.fecha_fin >= hoy
    ).all()

    return render_template("ofertas_publicas.html", ofertas=ofertas, hoy=hoy)


# ---------- Ofertas por restaurante (propietario/admin) ----------

@oferta_bp.route("/restaurante/<int:restaurante_id>/ofertas")
@requiere_login
@requiere_rol("PROPIETARIO", "ADMIN")
def ofertas_restaurante(restaurante_id):
    restaurante = Restaurante.query.get(restaurante_id)
    if not restaurante:
        flash("Restaurante no encontrado", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    usuario = UsuarioFacade.obtener_usuario_actual()
    if usuario.rol == "PROPIETARIO" and not _es_propietario(usuario, restaurante):
        flash("No puedes gestionar ofertas de un restaurante que no es tuyo", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    return render_template(
        "ofertas_restaurante.html",
        restaurante=restaurante,
        ofertas=restaurante.ofertas,
    )


# ---------- Crear oferta ----------

@oferta_bp.route("/restaurante/<int:restaurante_id>/ofertas/nueva", methods=["GET", "POST"])
@requiere_login
@requiere_rol("PROPIETARIO", "ADMIN")
def crear_oferta(restaurante_id):
    restaurante = Restaurante.query.get(restaurante_id)
    if not restaurante:
        flash("Restaurante no encontrado", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    usuario = UsuarioFacade.obtener_usuario_actual()
    if usuario.rol == "PROPIETARIO" and not _es_propietario(usuario, restaurante):
        flash("No puedes gestionar ofertas de un restaurante que no es tuyo", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    if request.method == "POST":
        try:
            datos = validar_oferta(request.form)
        except DatoInvalido as error:
            flash(str(error), "danger")
            return render_template("oferta_form.html", restaurante=restaurante, oferta=None), 400
        nueva = Oferta(**datos, restaurante_id=restaurante.id)
        db.session.add(nueva)
        db.session.commit()

        flash("Oferta creada correctamente", "success")
        return redirect(url_for("oferta.ofertas_restaurante", restaurante_id=restaurante.id))

    return render_template("oferta_form.html", restaurante=restaurante, oferta=None)


# ---------- Editar oferta ----------

@oferta_bp.route("/oferta/<int:oferta_id>/editar", methods=["GET", "POST"])
@requiere_login
@requiere_rol("PROPIETARIO", "ADMIN")
def editar_oferta(oferta_id):
    oferta = Oferta.query.get(oferta_id)
    if not oferta:
        flash("Oferta no encontrada", "danger")
        return redirect(url_for("dashboard.dashboard_home"))

    restaurante = oferta.restaurante
    usuario = UsuarioFacade.obtener_usuario_actual()

    if usuario.rol == "PROPIETARIO" and not _es_propietario(usuario, restaurante):
        flash("No puedes gestionar ofertas de un restaurante que no es tuyo", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    if request.method == "POST":
        try:
            datos = validar_oferta(request.form)
        except DatoInvalido as error:
            flash(str(error), "danger")
            return render_template("oferta_form.html", restaurante=restaurante, oferta=oferta), 400
        for campo, valor in datos.items():
            setattr(oferta, campo, valor)

        db.session.commit()
        flash("Oferta actualizada correctamente", "success")
        return redirect(url_for("oferta.ofertas_restaurante", restaurante_id=restaurante.id))

    return render_template("oferta_form.html", restaurante=restaurante, oferta=oferta)


# ---------- Eliminar oferta ----------

@oferta_bp.route("/oferta/<int:oferta_id>/eliminar", methods=["POST"])
@requiere_login
@requiere_rol("PROPIETARIO", "ADMIN")
def eliminar_oferta(oferta_id):
    oferta = Oferta.query.get(oferta_id)
    if not oferta:
        flash("Oferta no encontrada", "danger")
        return redirect(url_for("dashboard.dashboard_home"))

    restaurante = oferta.restaurante
    usuario = UsuarioFacade.obtener_usuario_actual()

    if usuario.rol == "PROPIETARIO" and not _es_propietario(usuario, restaurante):
        flash("No puedes gestionar ofertas de un restaurante que no es tuyo", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    db.session.delete(oferta)
    db.session.commit()

    flash("Oferta eliminada correctamente", "info")
    return redirect(url_for("oferta.ofertas_restaurante", restaurante_id=restaurante.id))
