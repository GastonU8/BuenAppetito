# BuenAppetito — Etapa 3

## Alcance implementado
- Modelo relacional con Categoria y relación N:N restaurante_categorias.
- Alembic revisiones 0001 (esquema legado) y 0002 (categorías).
- API CRUD de categorías, vinculación y desvinculación con permisos por recurso y CSRF.
- Capacidad por fecha/hora exacta; CANCELADA y COMPLETADA no ocupan cupo.
- Validación de cantidad positiva y fecha/hora futura.
- Notificación SMTP opcional y tests de rutas, modelo y negocio.
- Workflow de GitHub Actions para migraciones y tests.

## Instalación
```sh
python -m pip install -r requirements.txt
export PYTHONPATH=src
export FLASK_APP=app:create_app
export SECRET_KEY="un-secreto-aleatorio-largo"
flask db upgrade
flask run
```
PowerShell: sustituir export por `$env:NOMBRE="valor"`.

## Precaución al migrar datos existentes
La migración 0001 crea las tablas del sistema original. Si la base ya
existe, hacer backup y comparar el esquema real con 0001 antes de
`flask db stamp 0001`; el comando stamp NO modifica ni valida tablas.
Luego `flask db upgrade` ejecutará 0002. No correr 0001 sobre tablas
ya existentes.

## API de categorías
GET /api/v1/categorias (público)
GET /api/v1/restaurantes/{id}/categorias (público)
GET /api/v1/csrf (usuario autenticado)
POST /api/v1/categorias (ADMIN)
PATCH /api/v1/categorias/{id} (ADMIN)
DELETE /api/v1/categorias/{id} (ADMIN)
PUT /api/v1/restaurantes/{id}/categorias/{categoria_id} (ADMIN/propietario)
DELETE /api/v1/restaurantes/{id}/categorias/{categoria_id} (ADMIN/propietario)

Para mutaciones: cookie de sesión y header `X-CSRFToken` tomado de
GET /api/v1/csrf. Crear/editar recibe JSON:
`{"nombre":"Sin TACC", "slug":"sin-tacc"}`.
Una categoría vinculada no puede eliminarse hasta desvincularla.

## SMTP
Definir SMTP_HOST, SMTP_FROM, SMTP_PORT y, si aplica,
SMTP_USERNAME, SMTP_PASSWORD y SMTP_USE_TLS. El servicio retorna False
si está deshabilitado o falla. No implica confirmación automática
del restaurante: se avisa registro en estado PENDIENTE.

## Pendientes antes de producción
- Los envíos se ejecutan síncronos; falta outbox/reintentos.
- Aún falta bloqueo atómico para reservas simultáneas y superposición
  de horarios; comparar franjas exactas no impide sobreventas concurrentes.
- Rutas heredadas siguen requiriendo hardening de métodos/CSRF y
  remoción de /debug/set_rol. Resolver Etapa 2 antes del despliegue.
- La base .db original y archivos .pyc permanecen en historia Git:
  auditar si contienen información privada y limpiar antes de publicar.
- Validar migraciones existentes antes de hacer stamp y ejecutar tests CI.
