from flask import Flask, render_template
from flask_wtf.csrf import CSRFProtect
import os
from database import init_db, db
from controllers import auth_bp
from dashboard_controllers import dashboard_bp
from restaurant_controllers import restaurant_bp 
from reserva_controllers import reserva_bp
from menu_controllers import menu_bp
from services import UsuarioFacade
from oferta_controllers import oferta_bp
from plan_controller import plan_bp
from admin_controllers import admin_bp
from categoria_api import categoria_bp
from cli import create_admin, seed_demo
from models import Usuario
from sqlalchemy import text
from flask import jsonify, session, current_app
from reserva_api import reserva_api_bp

def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
    if test_config:
        app.config.update(test_config)
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("Definir SECRET_KEY en el entorno")

    app.config.setdefault("WTF_CSRF_ENABLED", not app.testing)
    app.config.setdefault("SESSION_COOKIE_HTTPONLY", True)
    app.config.setdefault("SESSION_COOKIE_SAMESITE", "Lax")
    app.config.setdefault("SESSION_COOKIE_SECURE", os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true")
    app.config.setdefault("ENABLE_VIP_DEMO", os.getenv("ENABLE_VIP_DEMO", "false").lower() == "true")
    if os.getenv("APP_ENV", "development").lower() == "production":
        if app.config.get("TESTING") is not True:
            uri = app.config.get("SQLALCHEMY_DATABASE_URI") or os.getenv("DATABASE_URL", "")
            if not uri or uri.startswith("sqlite:"):
                raise RuntimeError("En producción se requiere DATABASE_URL de PostgreSQL.")
        app.config["SESSION_COOKIE_SECURE"] = True
    init_db(app)
    CSRFProtect(app)
    app.cli.add_command(create_admin)
    app.cli.add_command(seed_demo)

    @app.before_request
    def sincronizar_sesion():
        """No confiar en un rol almacenado antes de que el admin lo cambie."""
        uid = session.get("usuario_id")
        if not isinstance(uid, int):
            return
        u = db.session.get(Usuario, uid)
        if not u or not u.activo:
            session.clear()
            return
        campos = {
            "usuario_rol": u.rol,
            "usuario_nombre": u.nombre_usuario,
            "usuario_plan": u.plan,
        }
        for clave, valor in campos.items():
            if session.get(clave) != valor:
                session[clave] = valor

    @app.get("/healthz")
    def healthz():
        """Salud de aplicación y conexión a base, sin detalles privados."""
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify(status="ok"), 200
        except Exception:
            current_app.logger.exception("La base de datos no responde")
            return jsonify(status="unavailable"), 503

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(restaurant_bp)
    app.register_blueprint(reserva_bp)
    app.register_blueprint(menu_bp)
    app.register_blueprint(oferta_bp)
    app.register_blueprint(plan_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(categoria_bp)
    app.register_blueprint(reserva_api_bp)



    @app.route("/")
    def index():
        # GET no debe generar efectos de escritura en base de datos.
        u = UsuarioFacade.obtener_usuario_actual()
        return render_template("index.html", usuario=u)

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=False, host='127.0.0.1', port=5000)
