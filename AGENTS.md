# Instrucciones verificables — BuenAppetito

- Antes de escribir lógica, leer `docs/spec.md` y `docs/CONTRATO_RESERVAS.md`.
- Mantener arquitectura Flask con blueprints, services y modelos SQLAlchemy (ADR-0001).
- Nunca subir claves, passwords, datos personales, bases *.db ni pycache nuevos.
- Toda mutación lleva autorización del servidor y CSRF, también si no existe botón en la interfaz.
- Una reserva pasa por el servicio de dominio con bloqueo transaccional; no duplicar la lógica en la API o la vista.
- Cambios de esquema siempre con migraciones Alembic; no ejecutar `create_all()` en producción.
- Abrir pull requests desde ramas y no fusionar a main sin review humano de otro integrante.
- CI requerido: pytest backend y Playwright del flujo principal por cada PR.
- Si una integración externa falla, no perder el estado de la reserva y registrar el fallo.
- Antes de desplegar, comprobar URL pública, healthcheck, acceso de cliente y propietario, y variables de entorno.
- El stack difiere del sugerido en la materia y está justificado en `docs/adr/0001-flask-mvc.md`.
