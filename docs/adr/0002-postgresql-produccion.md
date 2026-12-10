# ADR-0002: Persistencia

Estado: propuesto, no desplegado.

Contexto: SQLite sirve para pruebas y desarrollo; disponibilidad concurrente y hosting multiinstancia demandan una solución transaccional apropiada.

Decisión propuesta: PostgreSQL en el despliegue con SQLAlchemy y Alembic; SQLite aislada en pytest. Antes de adoptar la versión final, implementar un control transaccional de cupos y pruebas simultáneas.

Consecuencias: migración y hosting adicionales; no ejecutar `flask db stamp` sobre bases preexistentes sin comparar esquema y respaldar datos.
