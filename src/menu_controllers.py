from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
)

from services import requiere_login, requiere_rol, UsuarioFacade
from database import db
from models import Restaurante, Plato
from domain_validation import plato as validar_plato, DatoInvalido

menu_bp = Blueprint("menu", __name__)


def _es_propietario_del_restaurante(usuario, restaurante):
    return usuario and restaurante and restaurante.propietario_id == usuario.id


# ---------- Ver menú de un restaurante (cliente, propietario, admin) ----------

@menu_bp.route("/restaurante/<int:restaurante_id>/menu")
@requiere_login
def ver_menu(restaurante_id):
    restaurante = Restaurante.query.get(restaurante_id)
    if not restaurante:
        flash("Restaurante no encontrado", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    # platos ya viene por la relación backref
    platos = restaurante.platos
    return render_template(
        "menu_restaurante.html",
        restaurante=restaurante,
        platos=platos,
    )


# ---------- Crear plato (solo propietario/admin) ----------

@menu_bp.route("/restaurante/<int:restaurante_id>/menu/nuevo", methods=["GET", "POST"])
@requiere_login
@requiere_rol("PROPIETARIO", "ADMIN")
def crear_plato(restaurante_id):
    restaurante = Restaurante.query.get(restaurante_id)
    if not restaurante:
        flash("Restaurante no encontrado", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    usuario = UsuarioFacade.obtener_usuario_actual()

    # Si es propietario, tiene que ser dueño de ese restaurante
    if usuario.rol == "PROPIETARIO" and not _es_propietario_del_restaurante(usuario, restaurante):
        flash("No puedes gestionar el menú de otro restaurante", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    if request.method == "POST":
        try:
            datos = validar_plato(request.form)
        except DatoInvalido as error:
            flash(str(error), "danger")
            return render_template("plato_form.html", restaurante=restaurante, plato=None), 400

        nuevo = Plato(**datos, restaurante_id=restaurante.id)
        db.session.add(nuevo)
        db.session.commit()

        flash("Plato creado correctamente", "success")
        return redirect(url_for("menu.ver_menu", restaurante_id=restaurante.id))

    return render_template("plato_form.html", restaurante=restaurante, plato=None)


# ---------- Editar plato ----------

@menu_bp.route("/plato/<int:plato_id>/editar", methods=["GET", "POST"])
@requiere_login
@requiere_rol("PROPIETARIO", "ADMIN")
def editar_plato(plato_id):
    plato = Plato.query.get(plato_id)
    if not plato:
        flash("Plato no encontrado", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    restaurante = plato.restaurante
    usuario = UsuarioFacade.obtener_usuario_actual()

    if usuario.rol == "PROPIETARIO" and not _es_propietario_del_restaurante(usuario, restaurante):
        flash("No puedes gestionar el menú de otro restaurante", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    if request.method == "POST":
        try:
            datos = validar_plato(request.form)
        except DatoInvalido as error:
            flash(str(error), "danger")
            return render_template("plato_form.html", restaurante=restaurante, plato=plato), 400
        for campo, valor in datos.items():
            setattr(plato, campo, valor)

        db.session.commit()
        flash("Plato actualizado correctamente", "success")
        return redirect(url_for("menu.ver_menu", restaurante_id=restaurante.id))

    return render_template("plato_form.html", restaurante=restaurante, plato=plato)


# ---------- Eliminar plato ----------

@menu_bp.route("/plato/<int:plato_id>/eliminar", methods=["POST"])
@requiere_login
@requiere_rol("PROPIETARIO", "ADMIN")
def eliminar_plato(plato_id):
    plato = Plato.query.get(plato_id)
    if not plato:
        flash("Plato no encontrado", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    restaurante = plato.restaurante
    usuario = UsuarioFacade.obtener_usuario_actual()

    if usuario.rol == "PROPIETARIO" and not _es_propietario_del_restaurante(usuario, restaurante):
        flash("No puedes gestionar el menú de otro restaurante", "danger")
        return redirect(url_for("restaurant.listar_restaurantes"))

    db.session.delete(plato)
    db.session.commit()

    flash("Plato eliminado correctamente", "info")
    return redirect(url_for("menu.ver_menu", restaurante_id=restaurante.id))
