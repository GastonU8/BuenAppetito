"""Ambiente Alembic para Flask-SQLAlchemy."""
from logging.config import fileConfig
from alembic import context
from flask import current_app

config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name)

def get_db():
    return current_app.extensions["migrate"].db

def get_metadata():
    return get_db().metadata

def get_url():
    # Alembic interpreta % en las URLs como secuencias de interpolación.
    return str(get_db().engine.url).replace("%", "%%")

def run_migrations_offline():
    context.configure(
        url=get_url(),
        target_metadata=get_metadata(),
        literal_binds=True,
        compare_type=True,
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online():
    with get_db().engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=get_metadata(),
            compare_type=True,
            render_as_batch=connection.dialect.name == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
