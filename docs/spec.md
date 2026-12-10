# BuenAppetito — Especificación funcional (MDW 2026)

## Necesidad y actores
Una persona quiere encontrar un restaurante, conocer su menú y solicitar una reserva sin llamadas telefónicas. El propietario administra su establecimiento; el administrador supervisa usuarios y categorías.

Roles: CLIENTE, PROPIETARIO, ADMIN.

## Historias de usuario y aceptación
1. Como visitante, puedo registrarme como CLIENTE e iniciar sesión; no puedo elegir roles privilegiados.
2. Como cliente, puedo filtrar restaurantes y ver sus platos y ofertas.
3. Como cliente, puedo solicitar una reserva futura especificando comensales; la aplicación impide exceder la capacidad disponible para esa fecha/hora.
4. Como cliente, puedo consultar y cancelar mis propias reservas. No puedo alterar reservas ajenas.
5. Como propietario, puedo gestionar los platos, ofertas y reservas de mis restaurantes, nunca los de otro propietario.
6. Como administrador, puedo listar usuarios, activarlos/desactivarlos y convertir CLIENTE ↔ PROPIETARIO mediante autorización de servidor.
7. Como administrador, puedo administrar categorías; como propietario, puedo asociar categorías a mis restaurantes.

## Modelo de dominio
Usuario 1:N Restaurante (propietario)
Usuario 1:N Reserva; Restaurante 1:N Reserva
Restaurante 1:N Plato; Restaurante 1:N Oferta
Restaurante N:N Categoria (tabla restaurante_categorias)
Usuario 1:N Suscripcion; Usuario 1:N Cupon

## Flujo principal de reservas
Login → búsqueda → menú → elegir fecha/hora y cantidad → validar disponibilidad → registrar PENDIENTE → notificar intento de reserva vía SMTP, si configurado → propietario CONFIRMADA / CANCELADA → COMPLETADA.

Estados válidos: PENDIENTE → CONFIRMADA o CANCELADA; CONFIRMADA → COMPLETADA o CANCELADA. Estados CANCELADA y COMPLETADA son terminales.

## No funcionales
Permisos siempre verificados en backend y por propiedad del recurso. Formularios mutantes por POST con CSRF. Variables de entorno para secretos. Aplicación usable en celular y escritorio, mensajes de validación y tests automatizados.

## Limitaciones pendientes
Capacidad actualmente calculada por igualdad exacta de hora; aún no se evita sobreventa bajo solicitudes concurrentes. SMTP externo real y despliegue público no verificados. Auditoría de accesibilidad, integración y rendimiento pendientes.

## Criterios de aceptación — Dado / Cuando / Entonces

**H1 — Autenticación y permisos:** Dado un visitante no autenticado, cuando completa el registro con datos válidos, entonces se genera una cuenta CLIENTE, nunca PROPIETARIO o ADMIN. Error: si el correo ya existe, se rechaza sin duplicarlo.

**H2 — Consulta gastronómica:** Dado un cliente autenticado y restaurantes cargados, cuando busca por nombre, cocina o plato, entonces visualiza los establecimientos coincidentes y puede abrir sus menús. Error: cuando no existen coincidencias, la interfaz informa que no hay resultados.

**H3 — Solicitud de reserva:** Dado un restaurante con cupos disponibles en una franja, cuando el cliente solicita una reserva futura y una cantidad positiva de personas, entonces el sistema registra la reserva en estado PENDIENTE. Error: si la solicitud excede el cupo de la franja, se rechaza y no se almacena.

**H4 — Gestión de reservas y permisos:** Dado un propietario autenticado y una reserva de su restaurante, cuando confirma o cancela una reserva en un estado que lo permite, entonces el nuevo estado se almacena. Error: un propietario de otro restaurante recibe una denegación; una reserva COMPLETADA o CANCELADA no admite nuevas transiciones.

**H5 — CRUD de categorías:** Dado un ADMIN autenticado con token CSRF válido, cuando crea una categoría con nombre y slug no repetido, entonces se almacena y puede editarla o eliminarla si no tiene restaurantes asociados. Error: slug duplicado devuelve 409.

## Reglas de negocio y alcance negativo
- En esta versión las reservas se asignan por **capacidad de personas y franja horaria exacta**, no por mesas físicas individuales.
- El flujo de pago VIP es solamente demostrativo, se deshabilita por defecto y no procesa cobros reales.
- No se implementan delivery, pagos online, chat ni aplicación móvil nativa.
- Las notificaciones SMTP no equivalen a entrega garantizada.
- La protección de reservas concurrentes todavía no está completada; no afirmar disponibilidad en tiempo real fiable.

## Requisitos de calidad medibles pendientes de evidencia
- Control de permisos mediante pruebas de tres roles (incluye acceso a recursos ajenos).
- Verificación responsive a ancho de 375 px y navegación por teclado sin pérdida de funcionalidad.
- Comprobación de formularios con error, carga vacía, éxito y reintento.
- Prueba de dos reservas simultáneas sobre la última capacidad disponible en la base de despliegue.
- URL de producción accesible externamente y demo completa de cliente a propietario.

## Mapa de pantallas y verificación en navegador
| Ruta | Actor | Acción relevante |
|---|---|---|
| `/login` | Público | Login real con formulario y CSRF |
| `/register` | Público | Crear CLIENTE |
| `/restaurantes` | Autenticado | Listado y acceso a menús |
| `/restaurante/{id}/menu` | Autenticado | Ver platos; propietario CRUD |
| `/reservar/{id}` | Cliente | Solicitar mesa; ver error sin cupos |
| `/mis-reservas` | Cliente | Ver estado y cancelar |
| `/restaurante/{id}/reservas` | Propietario / Admin | Confirmar/cancelar |
| `/admin/usuarios` | Admin | Gestionar roles |
| `/healthz` | Público | Estado operativo del servidor y conexión a BD |

Las pruebas de navegador deben cubrir el flujo completo con los dos roles y
un caso de error, como exige la rúbrica de Parcial II.
