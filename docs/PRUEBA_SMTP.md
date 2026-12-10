# Integración SMTP — demostración del requisito externo

La materia exige una integración externa **real**, no solamente un
servicio implementado o simulado. El proyecto soporta envío de email
opcional al crear una reserva PENDIENTE; no envía cuando faltan
`SMTP_HOST` y `SMTP_FROM`. La reserva se confirma en la base antes
del intento de envío y un error de SMTP no la elimina.

## Variables a configurar exclusivamente en el hosting
- `SMTP_HOST`: servidor saliente verificado.
- `SMTP_PORT`: puerto (ejemplo 587).
- `SMTP_FROM`: remitente autorizado en ese proveedor.
- `SMTP_USERNAME` y `SMTP_PASSWORD`: credenciales SMTP o token de app.
- `SMTP_USE_TLS=true`: activar STARTTLS si el proveedor lo exige.

No usar la contraseña personal del correo ni subir secretos a GitHub.
Validar autenticación y políticas del proveedor antes de usarlo.

## Prueba que se debe demostrar
1. Usar una cuenta de correo de pruebas bajo tu control como CLIENTE.
2. Conectar credenciales SMTP en el proveedor de hosting, no en el repositorio.
3. Crear reserva futura. Verificar en pantalla estado PENDIENTE.
4. Verificar llegada del correo y que el contenido indique
   solicitud registrada, no confirmación definitiva del restaurante.
5. Revisar logs sin exponer contraseñas ni información privada.
6. Desactivar temporalmente el SMTP en un entorno de pruebas y comprobar
   que la reserva sigue guardada.
7. Registrar evidencia de recepción para la defensa (captura con
   datos sensibles ocultos).

## Pruebas automáticas existentes
`tests/test_validaciones_smtp.py` utiliza un SMTP falso y comprueba
envío exitoso y falla controlada. **No demuestra conexión externa real.**
No marcar este requisito como completo hasta recibir un correo real.

## Límite conocido
El envío es sincrónico y no tiene cola ni reintentos. Para volumen real
conviene implementar outbox; no es necesario agregar otro módulo
para el alcance académico si el SMTP conectado cumple el caso previsto.
