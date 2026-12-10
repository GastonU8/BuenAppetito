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

@restaurant_bp.route("/buscar-restaurantes", methods=["GET", "POST"])
@requiere_login
def buscar_restaurantes():
    nombre = ""
    tipo_cocina = ""
    nombre_plato = ""
    resultados = []

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        tipo_cocina = request.form.get("tipo_cocina", "").strip()
        nombre_plato = request.form.get("nombre_plato", "").strip()

        query = Restaurante.query

        if nombre:
            query = query.filter(Restaurante.nombre.ilike(f"%{nombre}%"))

        if tipo_cocina:
            query = query.filter(Restaurante.tipo_cocina.ilike(f"%{tipo_cocina}%"))

        if nombre_plato:
            # Buscar platos que coincidan y luego sus restaurantes
            restaurantes_por_plato = (
                Restaurante.query.join(Plato)
                .filter(Plato.nombre.ilike(f"%{nombre_plato}%"))
            )
            # Unimos (OR) con la búsqueda anterior
            query = query.union(restaurantes_por_plato)

        resultados = query.distinct().all()

    return render_template(
        "buscar_restaurantes.html",
        resultados=resultados,
        nombre=nombre,
        tipo_cocina=tipo_cocina,
        nombre_plato=nombre_plato,
    )
