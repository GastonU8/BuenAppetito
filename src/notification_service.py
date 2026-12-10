"""Notificaciones transaccionales por SMTP externo.

Configuración opt-in: SMTP_HOST, SMTP_PORT, SMTP_USERNAME,
SMTP_PASSWORD, SMTP_FROM, SMTP_USE_TLS.
La entrega no está garantizada: para producción usar outbox/reintentos.
"""
import logging
import os
import smtplib
from email.message import EmailMessage

logger = logging.getLogger(__name__)

def notificar_reserva(reserva):
    """No permitimos que problemas de correo interrumpan una reserva guardada.

    La reserva ya está confirmada en la base en estado PENDIENTE.
    Esta función nunca debe mostrar credenciales ni causar error HTTP 500.
    """
    host = os.environ.get("SMTP_HOST")
    sender = os.environ.get("SMTP_FROM")
    if not host or not sender:
        logger.info("SMTP no configurado para reserva %s", reserva.id)
        return False
    try:
        destination = reserva.usuario.email if reserva.usuario else None
        if not destination:
            return False
        mensaje = EmailMessage()
        mensaje["From"] = sender
        mensaje["To"] = destination
        mensaje["Subject"] = f"BuenAppetito: reserva #{reserva.id}"
        mensaje.set_content(
            f"Tu solicitud de reserva #{reserva.id} fue registrada con estado {reserva.estado}.\n"
            f"Restaurante: {reserva.restaurante.nombre}\n"
            f"Fecha: {reserva.fecha.isoformat()}\n"
            f"Hora: {reserva.hora.strftime('%H:%M')}\n"
            f"Personas: {reserva.numero_personas}\n"
            "El restaurante podrá confirmar la reserva posteriormente."
        )
        with smtplib.SMTP(host, int(os.environ.get("SMTP_PORT", "587")), timeout=8) as client:
            if os.environ.get("SMTP_USE_TLS", "true").lower() == "true":
                client.starttls()
            username = os.environ.get("SMTP_USERNAME")
            password = os.environ.get("SMTP_PASSWORD")
            if username and password:
                client.login(username, password)
            client.send_message(mensaje)
        return True
    except Exception:
        # El envío es una funcionalidad secundaria tras el commit.
        # Logger no imprime contraseñas, tokens ni cuerpo del mensaje.
        logger.exception("Falló notificación de la reserva %s", reserva.id)
        return False
