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


@click.command("seed-demo")
@click.option("--owner-email", required=True, help="Correo de un propietario ACTIVO ya creado.")
@click.option("--yes", is_flag=True, help="Confirma agregar datos de demostración.")
@click.option("--allow-production", is_flag=True, help="Permitir explícitamente en producción.")
@with_appcontext
def seed_demo(owner_email, yes, allow_production):
    """Carga idempotente de gastronomía sintética, sin usuarios ni contraseñas."""
    import os
    from datetime import date, timedelta
    from models import Restaurante, Categoria, Plato, Oferta

    if os.getenv("APP_ENV", "development").lower() == "production" and not allow_production:
        raise click.ClickException(
            "Bloqueado en producción: revisar riesgos y agregar --allow-production."
        )
    if not yes:
        click.confirm("¿Crear datos ficticios identificados [DEMO]?", abort=True)

    owner = Usuario.query.filter_by(email=owner_email.strip().lower()).first()
    if not owner or not owner.activo or owner.rol not in ("PROPIETARIO", "ADMIN"):
        raise click.ClickException("Se requiere un propietario o admin activo existente.")

    categorias = [
        ("[DEMO] Parrilla", "demo-parrilla"),
        ("[DEMO] Pasta", "demo-pasta"),
    ]
    relaciones = [
        ("[DEMO] Parrilla del Centro", "Argentina", 20, "demo-parrilla",
         [("Asado de la casa", 12000.00), ("Provoleta", 5500.00)]),
        ("[DEMO] Casa de Pastas", "Italiana", 16, "demo-pasta",
         [("Ravioles caseros", 10500.00), ("Ñoquis", 7900.00)]),
    ]

    try:
        cat_by_slug = {}
        for nombre, slug in categorias:
            categoria = Categoria.query.filter_by(slug=slug).first()
            if categoria is None:
                categoria = Categoria(nombre=nombre, slug=slug)
                db.session.add(categoria)
            cat_by_slug[slug] = categoria
        db.session.flush()

        for nombre, cocina, capacidad, slug, platos in relaciones:
            restaurante = Restaurante.query.filter_by(
                nombre=nombre, propietario_id=owner.id
            ).first()
            if restaurante is None:
                restaurante = Restaurante(
                    nombre=nombre, tipo_cocina=cocina,
                    capacidad_total=capacidad, propietario_id=owner.id,
                )
                db.session.add(restaurante)
                db.session.flush()
            if cat_by_slug[slug] not in restaurante.categorias:
                restaurante.categorias.append(cat_by_slug[slug])
            for plato_nombre, precio in platos:
                existe = Plato.query.filter_by(
                    restaurante_id=restaurante.id, nombre=plato_nombre
                ).first()
                if existe is None:
                    db.session.add(Plato(
                        restaurante_id=restaurante.id,
                        nombre=plato_nombre,
                        precio=precio,
                        descripcion="Plato de demostración, no es una oferta real.",
                    ))
            if Oferta.query.filter_by(
                restaurante_id=restaurante.id,
                titulo="[DEMO] Promoción de muestra"
            ).first() is None:
                hoy = date.today()
                db.session.add(Oferta(
                    restaurante_id=restaurante.id,
                    titulo="[DEMO] Promoción de muestra",
                    descripcion="Promoción ficticia para pruebas académicas.",
                    descuento_porcentaje=10,
                    fecha_inicio=hoy, fecha_fin=hoy + timedelta(days=30),
                ))
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    click.echo("Datos [DEMO] cargados sin crear cuentas ni credenciales. Es seguro repetir.")
