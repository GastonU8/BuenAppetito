from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_db(app):
    """
    Configura la base de datos y crea las tablas usando SQLite.
    """
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///buenappetito.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    # Importar modelos aquí para que estén registrados antes de create_all
    with app.app_context():
        from models import Usuario, Restaurante, Reserva  # noqa: F401
        db.create_all()
