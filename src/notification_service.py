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
    host = os.environ.get("SMTP_HOST")
    sender = os.environ.get("SMTP_FROM")
    if not host or not sender:
        logger.info("Correo no configurado; no se envía confirmación para reserva %s", reserva.id)
        return False
    if not reserva.usuario.email:
        return False
    mensaje = EmailMessage()
    mensaje["From"] = sender
    mensaje["To"] = reserva.usuario.email
    mensaje["Subject"] = f"BuenAppetito: reserva #{reserva.id}"
    mensaje.set_content(
        f"Tu solicitud de reserva #{reserva.id} fue registrada con estado {reserva.estado}.\n"
        f"Restaurante: {reserva.restaurante.nombre}\n"
        f"Fecha: {reserva.fecha.isoformat()}\n"
        f"Hora: {reserva.hora.strftime('%H:%M')}\n"
        f"Personas: {reserva.numero_personas}\n"
        "El restaurante podrá confirmar la reserva posteriormente."
    )
    try:
        with smtplib.SMTP(host, int(os.environ.get("SMTP_PORT", "587")), timeout=8) as smtp:
            if os.environ.get("SMTP_USE_TLS", "true").lower() == "true":
                smtp.starttls()
            username = os.environ.get("SMTP_USERNAME")
            password = os.environ.get("SMTP_PASSWORD")
            if username and password:
                smtp.login(username, password)
            smtp.send_message(mensaje)
        return True
    except (smtplib.SMTPException, OSError, ValueError):
        logger.exception("Error enviando confirmación de reserva %s", reserva.id)
        return False
