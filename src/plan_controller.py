"""VIP demo deshabilitado por defecto y restringido a POST."""
from flask import Blueprint, render_template, redirect, url_for, flash, current_app, abort
from services import requiere_login, UsuarioFacade, PagoService
from models import Cupon

plan_bp = Blueprint("plan", __name__)

@plan_bp.route("/mi-plan")
@requiere_login
def mi_plan():
    usuario = UsuarioFacade.obtener_usuario_actual()
    cupones = Cupon.query.filter_by(usuario_id=usuario.id).order_by(Cupon.fecha_expiracion).all()
    return render_template("mi_plan.html", usuario=usuario, cupones=cupones)

@plan_bp.route("/mi-plan/activar-demo", methods=["POST"])
@requiere_login
def activar_plan_demo():
    if not current_app.config.get("ENABLE_VIP_DEMO", False):
        abort(404)
    usuario = UsuarioFacade.obtener_usuario_actual()
    if usuario.es_premium:
        flash("Ya tenés un plan VIP.", "info")
        return redirect(url_for("plan.mi_plan"))
    PagoService.activar_premium_demo(usuario)
    flash("Plan VIP simulado; no hay pagos reales.", "success")
    return redirect(url_for("plan.mi_plan"))
