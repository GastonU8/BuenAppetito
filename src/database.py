"""Inicialización de persistencia y migraciones versionadas (sin create_all implícito)."""
import os
from pathlib import Path
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()

def init_db(app):
    url = app.config.get("SQLALCHEMY_DATABASE_URI") or os.getenv(
        "DATABASE_URL", "sqlite:///buenappetito.db"
    )
    # Render entrega postgresql://; la dependencia elegida es psycopg v3.
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    app.config["SQLALCHEMY_DATABASE_URI"] = url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
    migrate.init_app(app, db, directory=str(Path(__file__).resolve().parent.parent / "migrations"))
