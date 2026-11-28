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
