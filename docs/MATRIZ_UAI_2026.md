# Matriz de cumplimiento — Metodologías de Desarrollo Web UAI 2026

Fuentes de la cátedra:
- [Equipos, roles y núcleo obligatorio](https://dariomaranes.github.io/UAI-MDW-2026/docs/equipos-y-roles.md)
- [Rúbricas oficiales y notas individuales](https://dariomaranes.github.io/UAI-MDW-2026/docs/rubricas.md)
- [Clase 14: sistema bajo carga](https://dariomaranes.github.io/UAI-MDW-2026/clase-14/index.html)
- [Calendario 2026](https://dariomaranes.github.io/UAI-MDW-2026/docs/calendario.md)

Esta matriz mide **evidencia disponible**; no reemplaza la evaluación docente.
Un test verde NO prueba que el requisito esté funcionando en producción.

## A. Núcleo obligatorio

| Criterio | Evidencia del código | Estado verificable |
|---|---|---|
| Dos roles distintos | `Usuario.rol`, login, controladores y tests de permisos | Implementado en rama release; falta demo publicada |
| Cinco entidades, 1:N, N:N, CRUD | `src/models.py`, migraciones 0001–0003, CRUD de platos y categorías | Implementado y validado por CI |
| Flujo punta a punta | Playwright: login, menú, reserva, confirmación y cancelación | Probado en entorno temporal |
| Integración externa | `src/notification_service.py`, tests SMTP con proveedor falso | **Pendiente prueba de envío con proveedor real** |
| URL pública estable | `render.yaml`, `scripts/public_smoke.py` | **No publicada ni verificada** |

## B. Parcial I — Backend

| Peso según profesor | Criterio | Evidencia / brecha |
|---|---|---|
| 30% | Modelo de datos | 8 entidades propias sin contar usuarios; relaciones y migraciones. Índices versionados; justificación en `docs/PERFORMANCE_INDICES.md` |
| 25% | API | CRUD categorías; reservas/aforo; 201/400/401/403/404/409. Falta colección exportada tipo Postman si se busca nivel destacado |
| 15% | Validación y errores | `domain_validation.py` y pruebas de valores inválidos. Falta evaluación UX manual completa de errores |
| 20% | Autenticación y roles | Tres roles; validación real en DB, CSRF y titularidad. Verificar en producción |
| Dentro de API | Servicio externo | SMTP configurable y falla controlada probada; no hay recepción real verificada |
| 10% | Producción | **Bloqueante: URL pública y login operativo** |

## C. Parcial II — Aplicación

| Peso según profesor | Criterio | Evidencia / brecha |
|---|---|---|
| 30% | Flujo completo | 3 pruebas navegador (flujo dos roles, error y móvil); falta validar públicamente |
| 25% | UI y experiencia | Bootstrap responsive, tokens CSRF, mensajes. Falta auditoría de accesibilidad con teclado y los cinco estados de pantallas |
| 20% | Estado y datos | Consultas server-side actualizadas. Aún no hay evidencia de performance de la URL publicada |
| 15% | Testing | Tests en GitHub Actions, concurrencia PostgreSQL. Repetir sobre release aprobada |
| 10% | Código | Flask MVC, blueprints, servicio transaccional, ADR. Debe poder explicarlo cada integrante |

## D. Demo Day — Cierre

| Peso según profesor | Criterio | Evidencia / brecha |
|---|---|---|
| 40% | Producto funciona | No demostrado en URL pública |
| 25% | Decisiones y trade-offs | ADR-0001 Flask MVC y ADR-0002 PostgreSQL; explicar beneficios, límites |
| 15% | Producción y operación | CI, Render propuesto, healthcheck; faltan logs y deploy verificados |
| 10% | Retrospectiva | Elaborar balance trabajo original 2024 → adaptación 2026, decisiones y aprendizajes |
| 10% | Presentación | Guion de diez minutos; no hay constancia de presentación del equipo |

## E. Requisitos de equipo y eje metodológico

- La cátedra pide **4 integrantes** y review cruzado; PR #5 todavía requiere aprobación externa a su autor.
- Los cuestionarios y el TP N° 1 se entregan **individualmente** en UAI Online Ultra; no tenemos evidencia de cumplimiento.
- Según calendario 2026, Parcial I 06/10, Parcial II 17/11 y Demo Day/recuperatorios 24/11 **ya pasaron**. Las condiciones de regularización deben confirmarse con el docente: el código posterior no cambia automáticamente las notas previas.
- Antes de fusionar el release, proteger `main` con 1 review ajena y tres checks: `test`, `browser-e2e`, `postgres-concurrency`.

## F. Guion de defensa en 10 minutos

1. **0:00–1:00** Problema gastronómico y MVP. Qué se excluyó.
2. **1:00–2:00** Actores y permisos: CLIENTE, PROPIETARIO y ADMIN.
3. **2:00–4:30** Demo cliente: menú, búsqueda, reserva, consulta de estado.
4. **4:30–5:30** Demo propietario: confirmación/cancelación; autorización sobre sus locales.
5. **5:30–6:30** Modelo: 1:N, N:N, migraciones y CRUD.
6. **6:30–7:30** Concurrencia de cupos, 409, 10 solicitudes y consultas indexadas.
7. **7:30–8:30** Integración SMTP y respuesta ante fallos del proveedor.
8. **8:30–9:30** Arquitectura Flask MVC, elección vs. Next.js, CI, hosting.
9. **9:30–10:00** Retrospectiva y limitaciones.

Este guion es **preparación**, no evidencia de una defensa realizada.

## Próxima decisión (sin ampliar alcance)
1. Review humano del PR #5 y protección de `main`.
2. Publicar a URL estable usando proveedores/planes aprobados por el equipo.
3. Probar SMTP real y recorrer el flujo en producción desde escritorio y celular.
4. Adjuntar evidencias y consultar la situación académica con el docente.
