# Adaptación BuenAppetito — Trabajo Final MDW 2026

## Punto de partida
Se preserva `main` y se trabaja en `adaptacion-mdw-2026`. Base existente: Flask, Jinja/Bootstrap, SQLAlchemy y SQLite. El documento académico de 2024 se toma como antecedente y el código actual como fuente de implementación. Este plan es una propuesta de alcance; validar cada requisito exacto con la consigna antes de marcar cumplimiento.

## Alcance de la primera entrega (MVP)
- Actores: CLIENTE, PROPIETARIO y ADMIN, con autorización por recurso además de por rol.
- Cliente: registro, login, búsqueda de restaurantes, menú, consulta de cupos, creación y cancelación de reservas, historial.
- Propietario: alta/edición de su restaurante, CRUD de platos y gestión de reservas *solo* de sus restaurantes.
- Administrador: gestión de usuarios y estadísticas.
- Entidades existentes: Usuario, Restaurante, Reserva, Plato, Oferta, Cupon, Suscripcion, Visita.
- Relaciones: 1:N existentes (Restaurante→Platos, Usuario→Reservas, Restaurante→Reservas). Modelar N:N genuina y justificable (ejemplo: etiquetas de cocina ↔ restaurantes, si el alcance y la consigna lo requieren), con tabla intermedia y pruebas.
- Integración externa útil: email transaccional para confirmaciones de reservas, con adaptador configurable y simulación en pruebas.

## Riesgos encontrados en la inspección inicial
1. `src/app.py`: SECRET_KEY literal, debug activo y escucha de red en desarrollo. Usar variables de entorno, desactivar debug en producción, configurar servidor WSGI.
2. `src/reserva_controllers.py`: cambio de estado por GET; ejecutar por POST y exigir CSRF, autorización por propietario real/cliente propietario de la reserva; validar transiciones.
3. `src/services.py`: capacidad calculada sumando todas las reservas, incluidas canceladas; falta controlar reservas simultáneas. Contar estados vigentes, fecha/hora superpuesta y realizar transacción/serialización adecuada.
4. `src/database.py`: SQLite y `create_all()` sin migraciones. Añadir Alembic/Flask-Migrate; evaluar PostgreSQL para despliegue multiusuario.
5. `src/controllers.py`: registro de PROPIETARIO sin proceso de aprobación; revisar escalamiento de privilegios y validaciones.
6. `src/services.py`: el login no verifica la marca `activo`. Verificar autorización en base de datos, no confiar exclusivamente en rol de sesión.
7. `src/instance/buenappetito.db` y `__pycache__` están versionados: retirarlos del seguimiento sin destruir el archivo de origen; examinar antes de publicar por posible información personal.
8. Incluir manejo de errores y pruebas de seguridad y concurrencia; separar operaciones de lectura de efectos secundarios.

## Implementación por fases
### Fase A — Resguardo y base técnica
- Crear rama dedicada [realizado].
- Documentar entorno, dependencias mínimas y configuración `.env.example` sin secretos.
- Configurar app factory y modo test, evitar cambios implícitos al importar el módulo.
- Preparar base de pruebas temporal y fixture de datos no sensibles.

### Fase B — Seguridad y roles
- Mover secretos a configuración por entorno; deshabilitar debug para producción.
- Protección CSRF para formularios POST, autorización por propietario y estado activo.
- Validar datos, fechas futuras, número positivo de comensales, límites.
- Prohibir operaciones de cambio de estado por GET y auditar transiciones.

### Fase C — Modelo y proceso
- Migraciones, integridad relacional y relación N:N justificada.
- Reserva de punta a punta: búsqueda→disponibilidad→creación→confirmación/cancelación.
- Capacidad coherente por intervalo y transacción segura frente a concurrencia.

### Fase D — Integración y calidad
- Notificación externa real configurable (correo), con modo fake en tests.
- Pruebas unitarias e integración; pruebas de autorización, capacidad y doble reserva.
- README, trazabilidad de casos de uso, evidencias y diagrama ER actualizado.

### Fase E — Despliegue y defensa
- PostgreSQL y WSGI cuando el proveedor lo requiera; HTTPS, variables de entorno, logs, migraciones.
- Validación manual en producción, métricas básicas, documentación y demo reproducible.

## Criterios mínimos de aceptación de la primera versión
1. Cliente puede reservar una plaza disponible y ver su reserva.
2. Reserva cancelada no consume capacidad.
3. No se crea reserva excediendo capacidad, incluso ante peticiones concurrentes.
4. Propietario A no puede modificar reservas, menús ni restaurantes de B.
5. Invitado no puede modificar datos; cliente tampoco puede actuar como admin.
6. Los métodos GET no provocan cambios de estado.
7. Hay al menos una prueba automatizada por regla crítica y una demostración de integración externa.
8. La aplicación arranca con configuración documentada y sin secretos en el repositorio.
