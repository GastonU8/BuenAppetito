# ADR-0001: Reutilización de Flask MVC

Estado: aceptado provisionalmente para la entrega 2026.

Contexto: BuenAppetito ya dispone de controladores, modelos SQLAlchemy, servicios y vistas HTML/Jinja con Bootstrap. Reescribirlo desde cero implicaría descartar código y evidencia del modelo de negocio.

Decisión: conservar Flask/Python para el backend y Jinja/Bootstrap para las vistas, con separación de blueprints, servicios y persistencia; mantener migraciones Alembic y pruebas pytest.

Consecuencias: menor riesgo de reescritura y posibilidad de explicar las capas. Requiere documentar la elección frente a Next.js/TypeScript, cubrir seguridad/validación, publicar en hosting WSGI compatible y aportar evidencias.
