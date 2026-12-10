# Performance e índices — Clase 14 MDW UAI 2026

**Fuente:** https://dariomaranes.github.io/UAI-MDW-2026/clase-14/index.html

## Decisión y costo
El profesor solicita medir consultas con muchos datos, identificar un índice
que resuelva una búsqueda frecuente y poder explicar cuándo conviene usarlo.
No necesitamos añadir un nuevo módulo: optimizamos consultas que ya existen.

La clase `ReservaService` busca cupos por restaurante, fecha, hora y estado.
Sin índice, el motor puede recorrer las reservas completas. Con
`ix_reservas_rest_fecha_hora_estado`, dispone de las primeras columnas para
buscar las reservas de una franja y determinar la ocupación. El índice no
**garantiza** por sí mismo que una consulta siempre sea rápida: debe
confirmarse con `EXPLAIN` en el motor que utilicemos.

| Índice | Consulta beneficiada | Justificación |
|---|---|---|
| `ix_reservas_rest_fecha_hora_estado` | Disponibilidad y creación de reserva | WHERE por restaurante, fecha, hora, estado |
| `ix_reservas_usuario_fecha_hora` | Mis reservas / historial | Filtrado por usuario, orden temporal |
| `ix_restaurantes_propietario` | Panel de propietario | Listar locales por propietario |
| `ix_platos_restaurante` | Menú gastronómico | Buscar platos de un restaurante |

Los índices también cuestan escritura y espacio: se eligieron solo cuatro
consultas frecuentes del flujo principal, sin crear índices indiscriminados.

## Migraciones y pruebas
- Migración Alembic `0003_indices_reservas.py`, reversible.
- La declaración en `src/models.py` mantiene el esquema coherente con el ORM.
- `tests/test_indices_rendimiento.py` comprueba que los cuatro índices
  existan y crea **50.000 reservas sintéticas** en una SQLite aislada.
- La prueba `EXPLAIN QUERY PLAN` comprueba uso real del índice de aforo.
- GitHub Actions ejecuta `flask db upgrade` antes de las pruebas.

## Verificación PostgreSQL antes de defensa
Una vez migrada la base real, usando un conjunto **de pruebas** representativo:

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT COALESCE(SUM(numero_personas), 0)
FROM reservas
WHERE restaurante_id = 1
  AND fecha = DATE '2027-02-10'
  AND hora = TIME '21:00'
  AND estado IN ('PENDIENTE', 'CONFIRMADA');
```

Guardar el resultado antes/después si se dispone de una copia de datos
anterior a la migración y explicar el índice utilizado o por qué el
planificador escoge otro plan (p. ej. muy pocos registros).

**No ejecutar cargas masivas ni EXPLAIN ANALYZE sobre producción** sin
planificación; el test de 50.000 filas trabaja exclusivamente en BD temporal.

## Qué podemos defender
1. Diferencia entre índice y clave foránea.
2. Por qué el índice empieza con restaurante_id.
3. Cómo el bloqueo transaccional y el índice resuelven problemas distintos:
   consistencia frente a concurrencia, versus rendimiento de lecturas.
4. Por qué la base de pruebas no equivale a la publicación en producción.
