"""Cuentas públicas siempre con rol CLIENTE."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from services import UsuarioFacade
from werkzeug.security import generate_password_hash
from database import db
from models import Usuario

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        nombre = request.form.get("nombre_usuario", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not 3 <= len(nombre) <= 80 or not (3 <= len(email) <= 120) or "@" not in email or len(password) < 8:
            flash("Datos inválidos: contraseña de mínimo 8 caracteres.", "danger")
            return render_template("register.html"), 400
        existente = Usuario.query.filter((Usuario.email == email) | (Usuario.nombre_usuario == nombre)).first()
        if existente:
            flash("El usuario o email ya está registrado.", "danger")
            return render_template("register.html"), 409
        nuevo = Usuario(nombre_usuario=nombre, email=email, password_hash=generate_password_hash(password),
                        rol="CLIENTE", plan="FREE", activo=True)
        db.session.add(nuevo)
        db.session.commit()
        flash("Registro exitoso. Ahora podés iniciar sesión.", "success")
        return redirect(url_for("auth.login"))
    return render_template("register.html")

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario, error = UsuarioFacade.autenticar(
            email=request.form.get("email", "").strip().lower(),
            password=request.form.get("password", ""),
        )
        if error:
            flash(error, "danger")
            return redirect(url_for("auth.login"))
        return redirect(url_for("index"))
    return render_template("login.html")

@auth_bp.route("/logout", methods=["POST"])
def logout():
    UsuarioFacade.logout()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("auth.login"))
