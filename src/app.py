from flask import Flask, render_template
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
from datetime import date
from models import Visita
from categoria_api import categoria_bp

def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
    if test_config:
        app.config.update(test_config)
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("Definir SECRET_KEY en el entorno")

    init_db(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(restaurant_bp)
    app.register_blueprint(reserva_bp)
    app.register_blueprint(menu_bp)
    app.register_blueprint(oferta_bp)
    app.register_blueprint(plan_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(categoria_bp)



    @app.route("/")
    def index():
        # Registrar visita
        u = UsuarioFacade.obtener_usuario_actual()
        v = Visita(
            fecha=date.today(),
            path="/",
            usuario_id=u.id if u else None,
        )
        db.session.add(v)
        db.session.commit()

        return render_template("index.html", usuario=u)

    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=False, host='127.0.0.1', port=5000)
