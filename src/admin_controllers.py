"""Administración únicamente por POST y por ADMIN vigente en DB."""
from flask import Blueprint, render_template, redirect, url_for, flash, abort, request
from services import requiere_login, requiere_rol, UsuarioFacade
from database import db
from models import Usuario

admin_bp = Blueprint("admin", __name__)

@admin_bp.route("/admin/usuarios")
@requiere_login
@requiere_rol("ADMIN")
def administrar_usuarios():
    usuarios = Usuario.query.order_by(Usuario.rol, Usuario.nombre_usuario).all()
    return render_template("admin_usuarios.html", usuarios=usuarios)

@admin_bp.route("/admin/usuarios/<int:usuario_id>/toggle-activo", methods=["POST"])
@requiere_login
@requiere_rol("ADMIN")
def toggle_usuario_activo(usuario_id):
    admin = UsuarioFacade.obtener_usuario_actual()
    if usuario_id == admin.id:
        abort(403)
    usuario = db.session.get(Usuario, usuario_id)
    if not usuario:
        abort(404)
    usuario.activo = not usuario.activo
    db.session.commit()
    flash(f"Estado actualizado: {usuario.nombre_usuario}", "success")
    return redirect(url_for("admin.administrar_usuarios"))

@admin_bp.route("/admin/usuarios/<int:usuario_id>/rol", methods=["POST"])
@requiere_login
@requiere_rol("ADMIN")
def asignar_rol(usuario_id):
    admin = UsuarioFacade.obtener_usuario_actual()
    if usuario_id == admin.id:
        abort(403)
    usuario = db.session.get(Usuario, usuario_id)
    if not usuario:
        abort(404)
    if usuario.rol == "ADMIN":
        abort(403)
    nuevo = request.form.get("rol")
    if nuevo not in ("CLIENTE", "PROPIETARIO"):
        abort(400)
    usuario.rol = nuevo
    db.session.commit()
    flash("Rol actualizado.", "success")
    return redirect(url_for("admin.administrar_usuarios"))
