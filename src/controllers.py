from flask import Blueprint, render_template, request, redirect, url_for, flash
from services import UsuarioFacade
from werkzeug.security import generate_password_hash
from database import db
from models import Usuario

auth_bp = Blueprint('auth', __name__)



@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        nombre_usuario = request.form["nombre_usuario"]
        email = request.form["email"]
        password = request.form["password"]
        rol = request.form.get("rol", "CLIENTE")

        # Evitar que alguien se registre como ADMIN desde el formulario
        if rol not in ["CLIENTE", "PROPIETARIO"]:
            rol = "CLIENTE"

        # Validar que el email o usuario no exista
        existente = Usuario.query.filter(
            (Usuario.email == email) | (Usuario.nombre_usuario == nombre_usuario)
        ).first()

        if existente:
            flash("El usuario o email ya está registrado.", "danger")
            return render_template("register.html")

        nuevo = Usuario(
            nombre_usuario=nombre_usuario,
            email=email,
            password_hash=generate_password_hash(password),
            rol=rol,
            plan="FREE",
            activo=True,
        )
        db.session.add(nuevo)
        db.session.commit()

        flash("Registro exitoso. Ahora podés iniciar sesión.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html")

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        usuario, error = UsuarioFacade.autenticar(
            email = request.form['email'],
            password = request.form['password'],
        )
        if error:
            flash(error, 'error')
            return redirect(url_for('auth.login'))
        
        return redirect(url_for('index'))
    
    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    UsuarioFacade.logout()
    flash('Sesión cerrada correctamente.', 'info')
    return redirect(url_for('auth.login'))