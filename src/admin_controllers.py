from flask import Blueprint, render_template, redirect, url_for, flash

from services import requiere_login, requiere_rol
from database import db
from models import Usuario

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/admin/usuarios")
@requiere_login
@requiere_rol("ADMIN")
def administrar_usuarios():
    usuarios = Usuario.query.order_by(Usuario.rol, Usuario.nombre_usuario).all()
    return render_template("admin_usuarios.html", usuarios=usuarios)


@admin_bp.route("/admin/usuarios/<int:usuario_id>/toggle-activo")
@requiere_login
@requiere_rol("ADMIN")
def toggle_usuario_activo(usuario_id):
    usuario = Usuario.query.get(usuario_id)
    if not usuario:
        flash("Usuario no encontrado.", "danger")
        return redirect(url_for("admin.administrar_usuarios"))

    usuario.activo = not usuario.activo
    db.session.commit()

    estado = "activado" if usuario.activo else "dado de baja"
    flash(f"Usuario {usuario.nombre_usuario} ha sido {estado}.", "success")
    return redirect(url_for("admin.administrar_usuarios"))
