from flask import Blueprint, render_template, request, redirect, url_for, flash
from services import requiere_login, requiere_rol
from database import db
from models import Restaurante, Plato
from services import UsuarioFacade
from domain_validation import restaurante as validar_restaurante, DatoInvalido

restaurant_bp = Blueprint("restaurant", __name__)


# Listado general de restaurantes (visible para todos los logueados por ahora)
@restaurant_bp.route("/restaurantes")
@requiere_login
def listar_restaurantes():
    restaurantes = Restaurante.query.all()
    return render_template("restaurantes_list.html", restaurantes=restaurantes)


# Alta de restaurante (solo PROPIETARIO y ADMIN)
@restaurant_bp.route("/restaurantes/nuevo", methods=["GET", "POST"])
@requiere_login
@requiere_rol("PROPIETARIO", "ADMIN")
def crear_restaurante():
    if request.method == "POST":
        try:
            datos = validar_restaurante(request.form)
        except DatoInvalido as error:
            flash(str(error), "danger")
            return render_template("restaurante_form.html"), 400

        propietario = UsuarioFacade.obtener_usuario_actual()
        nuevo = Restaurante(**datos, propietario_id=propietario.id)

        db.session.add(nuevo)
        db.session.commit()

        flash("Restaurante creado correctamente", "success")
        return redirect(url_for("restaurant.listar_restaurantes"))

    return render_template("restaurante_form.html")

@restaurant_bp.get("/buscar-restaurantes")
@requiere_login
def buscar_restaurantes():
    """Consulta idempotente: filtros AND en URL, sin mutar base ni usar CSRF."""
    nombre = request.args.get("nombre", "").strip()
    cocina = request.args.get("tipo_cocina", "").strip()
    plato = request.args.get("nombre_plato", "").strip()
    if any(len(value) > 120 for value in (nombre, cocina, plato)):
        flash("Los criterios no pueden superar los 120 caracteres.", "danger")
        return render_template(
            "buscar_restaurantes.html", resultados=[], nombre=nombre,
            tipo_cocina=cocina, nombre_plato=plato,
        ), 400

    resultados = []
    if nombre or cocina or plato:
        consulta = Restaurante.query
        if nombre:
            consulta = consulta.filter(Restaurante.nombre.ilike(f"%{nombre}%"))
        if cocina:
            consulta = consulta.filter(Restaurante.tipo_cocina.ilike(f"%{cocina}%"))
        if plato:
            # AND entre filtros: no incluir locales que solo cumplen
            # el plato cuando se pidió también un nombre/cocina distinto.
            consulta = consulta.filter(
                Restaurante.platos.any(Plato.nombre.ilike(f"%{plato}%"))
            )
        resultados = consulta.order_by(Restaurante.nombre).all()

    return render_template(
        "buscar_restaurantes.html", resultados=resultados,
        nombre=nombre, tipo_cocina=cocina, nombre_plato=plato,
    )
