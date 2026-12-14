# Guía de demostración y evidencias de BuenAppetito

## Propósito
Esta guía transforma el funcionamiento automatizado en evidencia académica.
No implica que exista una URL pública ni que un compañero haya aprobado el PR.

## Preparar un catálogo ficticio (sin compartir contraseñas)
1. Ejecutar migraciones y crear el primer admin con \`flask create-admin\`.
2. Registrar un usuario CLIENTE desde el navegador.
3. Desde el panel ADMIN, convertir ese usuario en PROPIETARIO o crear
   una cuenta específica y asignarle dicho rol.
4. Cargar **solo datos de ejemplo** mediante:

\`\`\`powershell
$env:PYTHONPATH="src"
$env:FLASK_APP="app:create_app"
flask seed-demo --owner-email propietario@example.test --yes
\`\`\`

El propietario debe existir, estar activo y ser PROPIETARIO o ADMIN.
El comando crea dos restaurantes ficticios (parrilla y pastas), cuatro
platos, dos categorías N:N y promociones. No crea cuentas, correos ni
contraseñas y al repetirlo no duplica registros.

Está bloqueado en modo producción salvo la opción explícita
\`--allow-production\`. Cargar datos ficticios en un servicio real exige
revisar antes el plan, el costo y la política de uso del entorno.

## Evidencias automáticas mediante GitHub Actions
El job \`browser-e2e\` abre Chromium y recorre el sistema, usando una base
**temporal sintética** que se destruye después de cada prueba.
Si el entorno contiene \`EVIDENCE_DIR\`, genera PNG:
- \`01_inicio_cliente.png\`
- \`02_menu.png\`
- \`03_reserva_pendiente.png\`
- \`04_confirmacion_propietario.png\`
- \`05_confirmacion_cliente.png\`
- \`06_cancelacion_cliente.png\`
- \`07_error_capacidad.png\`
- \`08_login_movil.png\`
- \`09_busqueda_con_filtros.png\`

GitHub Actions los empaqueta como artifact **buenappetito-evidencias**
en cada ejecución con una retención de 30 días. Para obtenerlos:
1. Abrir \`Actions\` → seleccionar la ejecución del PR.
2. Desplazarse a \`Artifacts\` y elegir \`buenappetito-evidencias\`.
3. Revisar las imágenes y usarlas para la exposición citando el run.
Las imágenes se basan en **cuentas example.test**, no son capturas reales
de producción. No presentarlas como pruebas de un hosting publicado.

## Comprobación en la URL real (pendiente)
Cuando se apruebe un despliegue y esté activo, ejecutar:
\`\`\`powershell
python scripts/public_smoke.py --url https://DOMINIO-REAL
\`\`\`
Después ejecutar manualmente búsqueda, reserva, confirmación y cancelación
en la URL pública; probar con móvil real y con un correo SMTP de pruebas.
Guardar capturas nuevas con datos sensibles ocultos y el resultado de CI.

## Explicación para la defensa
1. Por qué búsqueda usa GET y cambia solo la URL: no modifica datos.
2. Por qué crear/confirmar una reserva usa POST y CSRF.
3. Cómo el backend protege cupos y permisos sin confiar en el navegador.
4. Por qué se utilizan datos sintéticos y se evita la base SQLite histórica.
5. Qué demuestran las capturas E2E y qué queda sin acreditar sin publicar.
