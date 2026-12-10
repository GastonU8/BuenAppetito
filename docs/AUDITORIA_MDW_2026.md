# Auditoría del trabajo final — revisión 28/11/2026

Referencias públicas: https://dariomaranes.github.io/UAI-MDW-2026/index.html
Repositorio: https://github.com/GastonU8/BuenAppetito

## Matriz de verificación
| Condición de la cátedra | Evidencia | Estado |
|---|---|---|
| Autenticación y 2 roles | usuarios, login, roles CLIENTE/PROPIETARIO/ADMIN | Implementado; prueba E2E pendiente |
| 5 entidades propias | Restaurante, Reserva, Plato, Oferta, Cupon, Categoria, etc. | Cumple a nivel modelo |
| Relaciones 1:N y N:N | models.py y migraciones 0001/0002 | Implementado; validar BD antigua |
| CRUD | platos y API de categorías | Implementado; prueba manual pendiente |
| Proceso transaccional | búsqueda, menú, reserva, gestión de estados | Parcial; concurrencia y horario pendiente |
| Servicio externo real | SMTP configurable, sin credenciales ni envío real verificado | Parcial |
| URL pública funcional | No hay URL de despliegue confirmada | Pendiente |
| Pruebas automatizadas | tests/test_etapa3.py y tests/test_seguridad.py | CI por comprobar |
| Pull requests | PR #1 de etapa 3 y PR de seguridad | En revisión; main intacto |
| Historial y seguridad del repo | .db y .pyc están versionados | Pendiente: auditar y limpiar |
| Documentación funcional | docs/spec.md, API_ETAPA3.md, ADR | En progreso |
| Docker y Compose | No presentes | Pendiente de confirmar obligatoriedad por consigna |
| Accesibilidad y diseño responsive | Bootstrap y viewport, pendiente test WCAG | Parcial |
| README para correr y desplegar | documentación dispersa | Pendiente de consolidación |
| Demostración/defensa | No se verificó grabación o demo pública | Pendiente |

## Riesgos prioritarios
- Crítico: concurrencia de reservas. No publicar con promesa de cupos en tiempo real hasta garantizar operación atómica.
- Alto: auditar archivos SQLite y cachés Python versionados antes de liberar código y datos.
- Alto: pruebas manuales de permisos, migración a BD preexistente y flujos de extremo a extremo.
- Medio: prueba SMTP con proveedor real y estrategia de reintentos.
- Medio: corregir pantallas e indicadores e inspección accesibilidad.

## Recomendación de cierre
1. Esperar tests y corregir fallas antes de marcar PR listo.
2. Fusionar PR de seguridad a la rama de etapa 3 y luego PR #1 a adaptacion-mdw-2026 tras revisión.
3. Completar concurrencia transaccional y verificación con PostgreSQL.
4. Publicar, comprobar URL externa y realizar demo con los tres roles.
5. Preparar entrega documental, evidencias de CI y defensa académica.

## Actualización técnica 10/12/2026 — Etapa 5
- PR #4 añade pruebas reales de navegador con Playwright (cliente,
  propietario, error de cupos, permiso ajeno y pantalla 375 px).
- GitHub Actions ahora verifica backend, flujo E2E y concurrencia en
  PostgreSQL 16, además de SQLite. Comprobación del proveedor real pendiente.
- Configuración Render / Gunicorn / PostgreSQL preparada como propuesta;
  no existe un despliegue público verificado ni recursos externos creados.
- CLI seguro para crear ADMIN y ruta `/healthz`.
- Se excluyen del árbol de esta rama los `.pyc` y `.db` preexistentes,
  pero el historial sigue conteniendo las versiones antiguas.
- Pendientes de acreditación: review de otro integrante, producción,
  SMTP externo efectivo y evidencias/entregas individuales.
