# Etapa 5 — Pruebas visuales y preparación de despliegue (MDW 2026)

## Qué implementamos y cómo se prueba
La cátedra exige un proceso completo desde UI, manejo de errores y pruebas
del flujo con cada rol. El test `tests/e2e/test_flujo_web.py` abre Chromium,
crea una base temporal sin datos reales y verifica:

1. CLIENTE inicia sesión y consulta un menú.
2. CLIENTE solicita 2 plazas en un restaurante de capacidad 3.
3. PROPIETARIO inicia sesión y confirma la reserva.
4. CLIENTE consulta CONFIRMADA y cancela.
5. Un segundo escenario agota el cupo: la UI muestra un error y no crea más filas.
6. CLIENTE no puede acceder a reservas de PROPIETARIO.
7. Pantalla de login usable a 375px sin scroll horizontal.

Cada Pull Request ejecuta un job de pruebas de backend y otro con navegador
Chromium. Requiere review humano antes de integrar a `main`.

## Preparación para producción (Render como opción)
`render.yaml` describe un servicio Flask/Gunicorn y una base PostgreSQL
persistente. Es una plantilla: **NO creó un servicio ni una URL pública.**
Crear recursos en Render puede implicar cobros; revisar precio y plan antes
de aplicar. El comando `preDeployCommand` requiere un servicio pago según
la documentación de Render. La publicación es una acción separada.

### Orden para habilitar la versión
1. Revisar y fusionar PR #3 hacia PR #2, luego PR #2 hacia PR #1, y por
   último PR #1 hacia `adaptacion-mdw-2026`, con revisión de otra persona.
   Esta etapa 5 se integra hacia PR #3 antes de seguir esa secuencia.
2. Verificar que las pruebas de backend y browser-e2e estén verdes.
3. Revisar historial: la rama original incluye SQLite `.db` y `.pyc`;
   no publicar información real, migrar/anonimizar los datos y purgar
   secretos del historial si los hubiera (requiere decisión explícita).
4. En Render conectar el repo y seleccionar `render.yaml` como Blueprint.
   Revisar configuración y costos, usar rama `adaptacion-mdw-2026`.
5. Definir `APP_ENV=production`, `DATABASE_URL` (Postgres privado) y
   `SECRET_KEY` aleatoria; no dejar contraseñas en el repositorio.
6. Aplicar migraciones (`flask db upgrade`) con el comando pre-deploy
   configurado. No usar una base vieja sin validar y respaldar esquema.
7. Generar un ADMIN inicial desde la Shell segura de la plataforma:
   `PYTHONPATH=src FLASK_APP=app:create_app flask create-admin --username admin --email admin@ejemplo.com`
   Ingresar la contraseña mediante el prompt oculto (mínimo 12 caracteres).
   El registro público crea solo CLIENTE. El ADMIN puede asignar PROPIETARIO.
8. Crear un usuario cliente, uno propietario, un restaurante y un plato;
   recorrer el ciclo crear/confirmar/cancelar en la URL pública.
9. Verificar `https://<servicio>/healthz` retorna `{"status":"ok"}`.
10. Validar acceso desde celular, inicio/cierre de sesión, alertas y permisos.

## Evidencia de entrega y defensa del profesor
- Adjuntar URL pública verificada y captura del ciclo de reserva.
- Guardar URL de CI verde y PR revisado por un segundo integrante.
- Mostrar relación N:N `restaurante_categorias`, migraciones y 5+ entidades.
- Explicar bloqueo de capacidad, código 409 y test con 10 solicitudes.
- Explicar que SMTP es opcional y falla sin perder la reserva; probar un
  proveedor real antes de decir que la integración está operativa.
- Comentar ventajas y limitaciones de Flask MVC, PostgreSQL, Gunicorn.
- Completar entregas individuales del eje metodológico en UAI Online Ultra.

## Límites abiertos que no se deben ocultar
El aforo es por hora exacta, no por ocupación de mesas durante intervalos
que puedan solaparse. Las pruebas concurrentes se ejecutaron sobre SQLite y PostgreSQL 16 en
GitHub Actions, con resultados aprobados. Falta validación sobre el
PostgreSQL del proveedor real y no hay URL pública verificada. No hay URL pública,
ni confirmación de SMTP real, ni constancia de review humano, a esta fecha.

## Test de concurrencia sobre PostgreSQL real (CI)
La job `postgres-concurrency` de GitHub Actions inicia PostgreSQL 16
temporal en un servicio Docker, ejecuta `flask db upgrade` y llama diez
veces al servicio de reservas en hilos separados. La aserción correcta es
**3 aprobadas + 7 rechazadas = 3 plazas ocupadas**, sin HTTP 500.
La prueba no reemplaza la validación manual del hosting, pero comprueba
la misma tecnología de base que usará la versión desplegada.

## Verificación externa de la URL

Antes de afirmar que el sistema está desplegado, ejecutar:
```powershell
python scripts/public_smoke.py --url https://URL-REAL
```
El comando solo hace GET públicos y no escribe datos. Requiere HTTPS fuera de
localhost. También existe un workflow manual de GitHub Actions que quedará
disponible al fusionar a la rama por defecto. Documentar la URL y el
resultado; luego probar con usuarios de los dos roles y datos de demostración.
