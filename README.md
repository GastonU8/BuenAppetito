# BuenAppetito — Trabajo final de Desarrollo Web UAI 2026

Sistema de reservas gastronómicas desarrollado con **Flask**, **SQLAlchemy**,
**Jinja/Bootstrap**, **Alembic** y **pytest**. Proyecto recuperado de la
documentación académica original y ampliado con roles, API REST y pruebas.

## Funcionalidades
- Registro de cliente e inicio de sesión.
- Roles CLIENTE, PROPIETARIO y ADMIN con autorización en servidor.
- Restaurantes, menús/platos, ofertas, cupones y categorías N:N.
- Búsqueda, solicitud, consulta, confirmación y cancelación de reservas.
- Bloqueo transaccional de la fila del restaurante para reducir la sobreventa.
- Notificación opcional SMTP de reserva en estado PENDIENTE.
- API HTTP y tests en GitHub Actions.

## Ejecutar en Windows PowerShell

Requiere Python 3.12 y Git instalados.

```powershell
git clone https://github.com/GastonU8/BuenAppetito.git
cd BuenAppetito
# Ejecutar desde main después de aprobar y fusionar el PR #5.
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:SECRET_KEY = [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(32))
$env:PYTHONPATH = "src"
$env:FLASK_APP = "app:create_app"
$env:DATABASE_URL = "sqlite:///buenappetito-dev.db"
flask db upgrade
flask run
```

Abrir http://127.0.0.1:5000. Para pruebas nuevas usar exclusivamente una
BD de desarrollo o de tests; no aplicar migraciones sin respaldo sobre la
BD original.

## Pruebas

```powershell
python -m pytest -q tests --ignore=tests/e2e --ignore=tests/test_postgres_concurrencia.py
```

El pipeline de GitHub Actions instala dependencias, verifica sintaxis, crea
el esquema mediante migraciones y ejecuta pytest.

## Documentación
- [Especificación funcional](docs/spec.md)
- [Contrato de reservas](docs/CONTRATO_RESERVAS.md)
- [API de categorías](docs/API_ETAPA3.md)
- [Auditoría de requisitos](docs/AUDITORIA_MDW_2026.md)
- [Decisiones de arquitectura](docs/adr/0001-flask-mvc.md)

## Avisos de seguridad y alcance
- La rama `main` conserva la versión histórica. La versión académica
  requiere integrar PR #1, #2 y #3 en orden de dependencias, con revisión.
- No se garantiza aún disponibilidad por mesas físicas ni solapes entre
  franjas. Los cupos se calculan por restaurante, fecha y hora exacta.
- La estrategia de bloqueo pasó las pruebas de PostgreSQL 16 en CI; aún
  falta comprobarla en el proveedor y verificar una URL pública.
- El email SMTP necesita configuración externa. **No** ingresar secretos
  en Git.
- Hay una base SQLite y bytecode versionados en el historial anterior.
  Deben auditarse y retirarse del repositorio antes de publicar cualquier
  dato real.
- Los formularios son protegidos con CSRF en esta rama; las mutaciones API
  requieren cookie de sesión y `X-CSRFToken`.

## Etapa 5 — Demostración y preparación de publicación

Las pruebas de navegador recorren **login → menú → reserva → confirmación del
propietario → cancelación del cliente**. Hay otro caso de error de capacidad
y una inspección de pantalla móvil (375 px), usando Playwright/Chromium.

Para ejecutarlas localmente:

```powershell
python -m pip install -r requirements-e2e.txt
python -m playwright install chromium
python -m pytest -q tests/e2e
```

El conjunto normal de tests no requiere Chromium:

```powershell
python -m pytest -q tests --ignore=tests/e2e
```

Para generar el primer ADMIN *tras* `flask db upgrade`:

```powershell
flask create-admin --username admin --email admin@example.com
```
El comando solicita la contraseña sin mostrarla. El registro público siempre
crea CLIENTE. El administrador asigna PROPIETARIO desde el panel de usuarios.

Para publicar, revisar `render.yaml` y
`docs/DESPLIEGUE_Y_DEMO.md`. El archivo es una **propuesta**, no un servicio
ya creado; el alta requiere tu conexión a Render y revisión de tarifas.

## Higiene del repositorio
Los `*.pyc` y la base SQLite de prueba se retiraron del árbol de esta rama.
Permanecen en el historial anterior y en `main`; retirar archivos del HEAD
**no borra versiones anteriores**. Antes de publicar cuentas reales, revisar
si ese historial expone datos y decidir si hace falta una limpieza histórica
coordinada con el equipo. Nunca cambiar el historial de `main` sin review.

## Comprobación de producción (pendiente de URL real)

Después de fusionar la rama de entrega, publicar y aplicar migraciones:
```powershell
python scripts/public_smoke.py --url https://URL-REAL
```
Comprueba sin credenciales que responden el sitio, login (CSRF), API pública y
base de datos, y que no se exponga el endpoint de cambio de rol. En GitHub
Actions habrá un workflow manual para este chequeo, una vez fusionado a main.
Ver [checklist de cierre](docs/ESTADO_CIERRE_MDW_2026.md).

## Rama candidata actual

Hasta la revisión humana y la integración del PR #5, la versión completa
está en `fix/cierre-validaciones-release-2026`. Para probarla antes de
fusionar, después de clonar usá:

```powershell
git fetch origin
git switch fix/cierre-validaciones-release-2026
```

La URL pública y el proveedor de correo **todavía deben ser conectados y
verificados**. En esta etapa no se publican datos ni se crean servicios pagos.

## Alineación con la evaluación UAI 2026

La [matriz de rúbrica y guion de defensa](docs/MATRIZ_UAI_2026.md)
relaciona cada requisito obligatorio, peso del parcial y criterio del
Demo Day con evidencia concreta y brechas. El cumplimiento técnico no
sustituye el despliegue ni la aprobación académica.


## Evidencias para la defensa
El flujo de navegador conserva capturas automáticas desde la BD temporal,
y existe un catálogo seguro para el demo:
[Guía de demo y evidencias](docs/GUIA_DEMO_EVIDENCIAS.md).
El comando \`flask seed-demo --owner-email EMAIL --yes\` no crea credenciales;
la búsqueda de restaurantes utiliza GET y filtros combinados.
