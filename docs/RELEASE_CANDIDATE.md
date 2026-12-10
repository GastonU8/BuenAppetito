# Candidato de entrega — BuenAppetito UAI MDW 2026

## Evidencias técnicas y alcance
Esta rama consolida PR #1, #2, #3 y #4 más el cierre de validaciones.
El proyecto usa Flask MVC, SQLAlchemy, migraciones Alembic, PostgreSQL
en producción y pruebas con pytest / Playwright.

**El código está listo para revisión, NO publicado ni aprobado por el docente.**

## Revisión humana requerida
El profesor solicita una revisión por otro integrante. No autocertificar
aprobaciones ni fusionar usando solo el resultado de GitHub Actions.

1. El integrante accede al Pull Request de release y abre `Files changed`.
2. Revisa autenticación, permisos, migraciones, integridad de reservas,
   validadores, CI, servicios externos y secretos.
3. Prueba localmente, comenta incidencias y verifica su corrección.
4. Emite una revisión **Approve** solo si la considera correcta.
5. Tras la aprobación, volver a ejecutar CI y recién entonces integrar
   el PR de entrega, conservando la evidencia en GitHub.

Si no está configurada la protección de `main`, el propietario deberá
activar la regla que exija 1 review y checks obligatorios. Tener tests
verdes no significa tener un review humano.

## Checklist final
- [x] Entidades, cardinalidades, N:N y migraciones documentadas.
- [x] Login y roles; permisos verificados en tests de backend.
- [x] Flujo reservas en Playwright y prueba de 10 solicitudes.
- [x] Validación server-side de restaurantes, platos y ofertas.
- [x] Simulación de SMTP exitoso y fallido (sin envío real).
- [ ] Aprobación humana de PR.
- [ ] Proteger main con review y pruebas obligatorias.
- [ ] Publicar URL estable HTTPS con PostgreSQL persistente.
- [ ] Ejecutar las migraciones en el hosting y comprobar la base.
- [ ] Crear admin inicial, cliente y propietario de demostración.
- [ ] Validar envío SMTP con cuenta de pruebas real.
- [ ] Ejecutar prueba de humo pública y recorrido de punta a punta.
- [ ] Auditar binarios históricos en el repositorio público.
- [ ] Confirmar con el docente situación de parciales y cuestionarios.

## Pruebas
Ejecutar en rama candidata:
```sh
python -m pip install -r requirements.txt
PYTHONPATH=src python -m pytest -q tests --ignore=tests/e2e --ignore=tests/test_postgres_concurrencia.py
```
Los jobs de GitHub Actions ejecutan además tests Playwright y PostgreSQL.
No se deben correr tests de concurrencia contra una BD compartida.

## Hosting
`render.yaml` es una configuración propuesta, no un despliegue.
**No contratar servicios sin consultar precios.** Revisar el plan,
aplicar migraciones de manera segura y después probar `/healthz`.
No ejecutar una base de datos SQLite del historial del repositorio.

## Funcionalidad excluida
No incorpora pagos reales, delivery ni asignación de mesa específica.
Disponibilidad por fecha y hora exactas, sin solapes de duración. Esa
limitación debe explicarse en la defensa, no ocultarse.


## Control preventivo de archivos y planes (10/12/2026)
Se incorporó \`scripts/repo_hygiene.py\` como paso de CI, y un informe
de riesgo del SQLite histórico y condiciones del hosting:
[SEGURIDAD_Y_DESPLIEGUE.md](SEGURIDAD_Y_DESPLIEGUE.md).
El blueprint declara planes pagos y desactiva el despliegue automático.
El SMTP queda protegido también frente a errores de composición del mensaje.
