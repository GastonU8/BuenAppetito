# Seguridad y decisiones pendientes antes de hacer público BuenAppetito

## Auditoría del árbol y del historial (10/12/2026)
Se revisó el archivo SQLite versionado en la rama histórica \`main\`.
Contiene datos de cuentas de usuario (correos y hashes de contraseña).
Por privacidad, no se reproducen aquí los valores.

- El archivo está excluido del **árbol** de la rama candidata, pero sigue
  siendo recuperable desde \`main\` y los commits anteriores.
- Retirarlo de la última versión NO equivale a borrarlo del historial.
- No utilizar ni redistribuir ese archivo como base del demo ni asumir
  que sus cuentas son ficticias.
- Si alguna cuenta real comparte esa contraseña con otros sistemas,
  corresponde evaluar el restablecimiento de credenciales y el alcance
  con su titular. No inferir que el hash equivale a contraseña pública.
- Antes de reescribir historia, coordinarlo con los otros integrantes,
  realizar backup privado, validar qué información es real y planificar
  re-clonado de colaboradores. No se ha realizado una limpieza histórica.
- El script \`scripts/repo_hygiene.py\` impide que futuras versiones vuelvan
  a incorporar archivos .db/.pyc, claves privadas y archivos .env rastreados.
  No escanea todas las versiones anteriores.

## Despliegue propuesto: aprobación previa
\`render.yaml\` declara el plan web \`0.5c-512mb\` y la base
\`0.1c-256mb\`: ambos **requieren cobro**, según Render.
\`preDeployCommand\` también exige un servicio web de pago.
El despliegue automático queda desactivado; la base limita el acceso
directo desde internet mediante \`ipAllowList: []\`.

**NO crear el Blueprint sin autorización del titular de la cuenta.**
Revisar costos vigentes y posibles cargos de almacenamiento/tráfico:
- https://render.com/pricing
- https://render.com/docs/blueprint-spec
- https://render.com/docs/free

Render dispone de opciones gratuitas con limitaciones, pero su Postgres
gratuito expira luego de 30 días; por eso no se lo toma como solución
estable para una entrega que el docente debe poder visitar posteriormente.

## Criterios de salida
- CI backend, navegador, base Postgres y escaneo de archivos: verde.
- Revisión humana independiente en PR #5 y protección de \`main\`.
- Auditoría del historial de SQLite acordada y resuelta.
- Alta de hosting autorizada y migraciones verificadas en base nueva.
- Registro del primer ADMIN y datos de demo sin información personal real.
- Correo SMTP real recibido en casilla de pruebas.
- Repetir pruebas de reserva desde navegador y ejecutar smoke de URL.
