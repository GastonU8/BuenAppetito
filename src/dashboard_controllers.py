from flask import Blueprint, render_template, redirect, url_for
from services import requiere_login, UsuarioFacade, ReportService


dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@requiere_login
def dashboard_home():
    usuario = UsuarioFacade.obtener_usuario_actual()

    if not usuario:
        return redirect(url_for("auth.login"))

    # ADMIN
    if usuario.rol == "ADMIN":
        stats = ReportService.stats_admin()
        return render_template("dashboard_admin.html", stats=stats)

    # PROPIETARIO
    if usuario.rol == "PROPIETARIO":
        stats = ReportService.stats_propietario(usuario)
        reservas_por_restaurante = ReportService.propietario_reservas_por_restaurante(usuario)
        ocupacion_hoy = ReportService.propietario_ocupacion_hoy(usuario)
        porcentaje_confirmadas = ReportService.propietario_porcentaje_confirmadas(usuario)
        hora_pico = ReportService.propietario_hora_pico(usuario)

        return render_template(
            "dashboard_propietario.html",
            stats=stats,
            reservas_por_restaurante=reservas_por_restaurante,
            ocupacion_hoy=ocupacion_hoy,
            porcentaje_confirmadas=porcentaje_confirmadas,
            hora_pico=hora_pico,
        )

    # CLIENTE (por defecto)
    stats = ReportService.stats_cliente(usuario)
    reservas_por_rest = ReportService.cliente_reservas_por_restaurante(usuario)
    reservas_por_fecha = ReportService.cliente_reservas_por_fecha(usuario)
    porcentaje = ReportService.cliente_porcentaje_completadas(usuario)

    return render_template(
        "dashboard_cliente.html",
        stats=stats,
        reservas_por_restaurante=reservas_por_rest,
        reservas_por_fecha=reservas_por_fecha,
        porcentaje_completadas=porcentaje,
    )


