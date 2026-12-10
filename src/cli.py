"""Comando de arranque seguro del primer administrador.

Uso: flask create-admin --username nombre --email admin@example.com
Solicita contraseña por consola (no se escribe en el historial del shell).
"""
import click
from flask.cli import with_appcontext
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash
from database import db
from models import Usuario


@click.command("create-admin")
@click.option("--username", required=True, help="Nombre de usuario del administrador.")
@click.option("--email", required=True, help="Correo del administrador.")
@with_appcontext
def create_admin(username, email):
    username = username.strip()
    email = email.strip().lower()
    if not 3 <= len(username) <= 80 or not 3 <= len(email) <= 120 or "@" not in email:
        raise click.ClickException("Nombre de usuario o correo inválido.")
    password = click.prompt(
        "Contraseña (mínimo 12 caracteres)", hide_input=True, confirmation_prompt=True
    )
    if len(password) < 12:
        raise click.ClickException("La contraseña debe tener al menos 12 caracteres.")
    if Usuario.query.filter(
        (Usuario.email == email) | (Usuario.nombre_usuario == username)
    ).first():
        raise click.ClickException("Usuario o correo ya existente; no se cambió ningún rol.")
    nuevo = Usuario(
        nombre_usuario=username, email=email,
        password_hash=generate_password_hash(password),
        rol="ADMIN", plan="FREE", activo=True,
    )
    db.session.add(nuevo)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise click.ClickException("Usuario o correo ya existente.") from exc
    click.echo("Administrador creado. La contraseña no fue almacenada en texto plano.")
