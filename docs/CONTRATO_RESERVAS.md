# Contrato REST — Disponibilidad y reservas

Versión: v1. API Flask JSON; autenticación por cookie de sesión.
Para operaciones mutantes, obtener `GET /api/v1/csrf` con sesión
autenticada y enviar `X-CSRFToken` en la misma sesión.

## Endpoints
| Método | URL | Rol | OK | Errores |
|---|---|---|---|---|
| GET | `/api/v1/restaurantes/{id}/disponibilidad?fecha=AAAA-MM-DD&hora=HH:MM` | Público | 200 | 400/404 |
| POST | `/api/v1/reservas` | CLIENTE, ADMIN | 201 | 400/401/403/404/409 |
| GET | `/api/v1/reservas/mias` | Autenticado | 200 | 401 |

### Ejemplo de reserva
```json
{"restaurante_id": 1, "fecha": "2027-02-10", "hora": "21:00", "personas": 2}
```

### Respuesta 201
```json
{"id": 101, "restaurante_id": 1, "usuario_id": 4, "fecha": "2027-02-10", "hora": "21:00", "personas": 2, "estado": "PENDIENTE"}
```

### Respuesta 409
```json
{"error":"No hay capacidad suficiente para esa franja"}
```

## Reglas del modelo
- La disponibilidad solo es informativa; el alta revalida la cantidad de personas.
- PENDIENTE y CONFIRMADA ocupan capacidad; CANCELADA y COMPLETADA no.
- La capacidad corresponde a **franjas por hora exacta**. El modelo no define duración de la mesa: 20:00 y 20:30 son franjas independientes.
- La transacción adquiere un bloqueo de escritura sobre la fila Restaurante antes de sumar e insertar; no se debe modificar ni aislar la operación en distintas transacciones.
- Durante la migración a PostgreSQL validar mediante pruebas reales de múltiples conexiones, con aislamiento READ COMMITTED.
- Para recibir 201 se requiere usuario activo; se devuelve un 409 por aforo insuficiente.

## Límites y pendientes de presentación
- No hay asignación física de mesas ni franjas solapadas; definir duración de reserva si el profesor lo requiere.
- No hay funcionalidad de reintentos/outbox para notificaciones fallidas.
- Deben verificarse pruebas simultáneas en PostgreSQL y la URL pública del sistema.
