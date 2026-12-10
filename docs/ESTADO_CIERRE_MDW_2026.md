# BuenAppetito — Estado de cierre para MDW UAI 2026

Fecha de última auditoría: 10/12/2026.

## 1. Evidencia ya comprobada (rama de desarrollo, no main)
- Modelos: Usuario, Restaurante, Reserva, Plato, Oferta, Cupon, Suscripción, Visita y Categoría.
- Relaciones: 1:N de reservas y platos, N:N restaurante_categorias. Versionado Alembic.
- Roles CLIENTE / PROPIETARIO / ADMIN y autorizaciones por recurso.
- Flujo de cliente y propietario desde navegador real, incluido el error por cupo agotado.
- CI: 17 tests backend + 3 E2E navegador + 1 concurrencia PostgreSQL, aprobados en
  https://github.com/GastonU8/BuenAppetito/actions/runs/48463693896
- Arquitectura Flask MVC justificada en docs/adr/0001-flask-mvc.md.

## 2. Entregables bloqueantes (NO certificados como completos)
| Requisito de cátedra | Verificación necesaria | Estado |
|---|---|---|
| Producción estable | URL pública HTTPS accesible y funcional | NO |
| Migración de producción | Comprobar esquema/versión en PostgreSQL del hosting | NO |
| Proceso real en producción | CLIENTE solicita, PROPIETARIO confirma, CLIENTE cancela | NO |
| Servicio externo | Envío SMTP real o integración alternativa verificada | NO |
| Pull request revisado | Aprobación de otro integrante, antes de merge | NO |
| Main protegida | Configurar revisión obligatoria y prohibir push directo | NO |
| Evidencia de equipo | Cuatro colaboradores y participación verificable | SIN VERIFICAR |
| Eje metodológico | Entregas individuales en UAI Online Ultra | SIN VERIFICAR |
| Defensa y aprobación | Instancias académicas confirmadas por docente | SIN VERIFICAR |
| Datos originales en Git | Auditar historial público del archivo SQLite | NO |

Estos estados no son una calificación del docente.

## 3. Orden de cierre recomendado
1. Pedir revisión humana del PR #4. Luego integrar los PR apilados:
   #4 -> #3 -> #2 -> #1 -> adaptacion-mdw-2026.
2. Tras la revisión del equipo, preparar una PR de release hacia main,
   proteger main y repetir los checks. No fusionar a ciegas.
3. Auditar el SQLite histórico: se retiró del árbol reciente, NO de Git History.
   Si hay datos personales, coordinadamente sanear el historial ANTES del deploy.
4. Conectar un hosting y PostgreSQL persistente, revisar eventuales cargos.
   Aplicar migraciones en producción y configurar SECRET_KEY.
5. Crear administrador seguro y cargar un restaurante de demostración.
6. Probar SMTP con una casilla de destino de prueba y registrar prueba del
   error controlado (fallo de SMTP no debe cancelar la reserva).
7. Ejecutar scripts/public_smoke.py --url https://URL-REAL y guardar el resultado
   junto con la evidencia de los dos roles.
8. Repetir el flujo completo desde celular real; no alcanza el emulador.
9. Documentar URL, integrantes, responsabilidades, capturas y resultados en README.
10. Preparar defensa de 10 minutos y las preguntas de código.

## 4. Verificación de despliegue (sin modificar datos)
```powershell
python scripts/public_smoke.py --url https://tu-aplicacion.example.com
```
Comprueba salud/BD, inicio, login con CSRF, API de categorías y ausencia de
la ruta antigua de elevación de rol. No reemplaza la prueba funcional real.
Puede ejecutarse manualmente desde Actions cuando el workflow esté en main.

## 5. Alcance excluido
No hay pago online ni aplicación nativa. La disponibilidad es por franja
de hora exacta; no se reservan mesas físicas ni se computan solapes.
