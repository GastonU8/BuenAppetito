"""Pruebas de navegador real (Playwright/Chromium) del flujo académico.

Cliente: iniciar sesión -> ver menú -> pedir reserva.
Propietario: confirmar. Cliente: consultar confirmada y cancelar.
Escenario de error: se rechaza una segunda reserva por falta de cupos.
Todas las cuentas y datos son efímeros y aislados por test.
"""
from datetime import date, timedelta
from pathlib import Path
import sys
import threading
import os

import pytest
from playwright.sync_api import sync_playwright, expect
from werkzeug.security import generate_password_hash
from werkzeug.serving import make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from app import create_app
from database import db
from models import Plato, Restaurante, Usuario, Reserva

PASSWORD = "SoloPrueba123!NUNCA-PRODUCCION"
FECHA = (date.today() + timedelta(days=4)).isoformat()


@pytest.fixture()
def entorno_web(tmp_path):
    app = create_app({
        "TESTING": True,
        "WTF_CSRF_ENABLED": True,
        "SECRET_KEY": "unica-clave-de-pruebas-e2e-nunca-produccion",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(tmp_path / "e2e.sqlite"),
    })
    with app.app_context():
        db.create_all()
        owner = Usuario(
            nombre_usuario="propietario_demo", email="propietario@example.test",
            password_hash=generate_password_hash(PASSWORD),
            rol="PROPIETARIO", activo=True,
        )
        client = Usuario(
            nombre_usuario="cliente_demo", email="cliente@example.test",
            password_hash=generate_password_hash(PASSWORD),
            rol="CLIENTE", activo=True,
        )
        db.session.add_all([owner, client])
        db.session.flush()
        restaurant = Restaurante(
            nombre="Restaurante Demo", tipo_cocina="Argentina",
            capacidad_total=3, propietario_id=owner.id,
        )
        db.session.add(restaurant)
        db.session.flush()
        db.session.add(Plato(nombre="Milanesa Demo", precio=8500.0,
                             descripcion="Plato de prueba", restaurante_id=restaurant.id))
        db.session.commit()
        restaurante_id = restaurant.id

    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield app, f"http://127.0.0.1:{server.server_port}", restaurante_id
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()
        with app.app_context():
            db.session.remove()
            db.drop_all()


@pytest.fixture()
def page(entorno_web):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 820})
        page = context.new_page()
        page.set_default_timeout(8000)
        try:
            yield page
        finally:
            context.close()
            browser.close()


def evidencia(page, nombre):
    """Sólo capturas de la BD temporal y cuentas ficticias del test."""
    destino = os.environ.get("EVIDENCE_DIR")
    if destino:
        carpeta = Path(destino)
        carpeta.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(carpeta / (nombre + ".png")), full_page=True)


def login(page, base_url, email):
    page.goto(base_url + "/login", wait_until="domcontentloaded")
    page.locator('input[name="email"]').fill(email)
    page.locator('input[name="password"]').fill(PASSWORD)
    page.get_by_role("button", name="Entrar").click()
    expect(page.get_by_role("heading", name="Bienvenido a BuenAppetito")).to_be_visible()


def reservar(page, base_url, cantidad, fecha=FECHA):
    page.goto(base_url + "/restaurantes", wait_until="domcontentloaded")
    page.get_by_role("link", name="Ver menú").click()
    expect(page.get_by_text("Milanesa Demo")).to_be_visible()
    evidencia(page, "02_menu")
    page.get_by_role("link", name="Reservar", exact=True).click()
    expect(page.get_by_role("heading", name="Solicitar reserva en Restaurante Demo")).to_be_visible()
    page.locator('input[name="fecha"]').fill(fecha)
    page.locator('input[name="hora"]').fill("20:00")
    page.locator('input[name="personas"]').fill(str(cantidad))
    page.get_by_role("button", name="Solicitar reserva").click()


def test_e2e_reserva_y_confirmacion_dos_roles(page, entorno_web):
    app, url, _ = entorno_web
    login(page, url, "cliente@example.test")
    evidencia(page, "01_inicio_cliente")
    reservar(page, url, 2)
    expect(page).to_have_url(url + "/mis-reservas")
    expect(page.get_by_text("PENDIENTE", exact=True)).to_be_visible()
    evidencia(page, "03_reserva_pendiente")

    page.get_by_role("button", name="Cerrar sesión").click()
    login(page, url, "propietario@example.test")
    page.goto(url + "/restaurantes", wait_until="domcontentloaded")
    page.get_by_role("link", name="Ver reservas").click()
    expect(page.get_by_text("PENDIENTE", exact=True)).to_be_visible()
    page.get_by_role("button", name="Confirmar", exact=True).click()
    expect(page.get_by_text("CONFIRMADA", exact=True)).to_be_visible()
    evidencia(page, "04_confirmacion_propietario")

    page.get_by_role("button", name="Cerrar sesión").click()
    login(page, url, "cliente@example.test")
    page.get_by_role("link", name="Mis reservas").click()
    expect(page.get_by_text("CONFIRMADA", exact=True)).to_be_visible()
    evidencia(page, "05_confirmacion_cliente")
    page.get_by_role("button", name="Cancelar", exact=True).click()
    expect(page.get_by_text("CANCELADA", exact=True)).to_be_visible()
    evidencia(page, "06_cancelacion_cliente")
    with app.app_context():
        reserva = db.session.query(Reserva).one()
        assert reserva.estado == "CANCELADA"


def test_e2e_error_por_cupos_y_permisos(page, entorno_web):
    app, url, restaurante_id = entorno_web
    login(page, url, "cliente@example.test")
    reservar(page, url, 3)
    expect(page.get_by_text("PENDIENTE", exact=True)).to_be_visible()
    reservar(page, url, 2)
    expect(page.get_by_text("No hay capacidad suficiente", exact=False)).to_be_visible()
    evidencia(page, "07_error_capacidad")
    with app.app_context():
        assert db.session.query(Reserva).count() == 1

    # Un cliente no puede acceder al panel de reservas del propietario.
    page.goto(url + f"/restaurante/{restaurante_id}/reservas", wait_until="domcontentloaded")
    expect(page.get_by_text("No tienes permisos", exact=False)).to_be_visible()


def test_login_en_pantalla_movil_375px(page, entorno_web):
    _, url, _ = entorno_web
    page.set_viewport_size({"width": 375, "height": 812})
    page.goto(url + "/login", wait_until="load")
    expect(page.locator('input[name="email"]')).to_be_visible()
    expect(page.get_by_role("button", name="Entrar")).to_be_visible()
    ancho = page.evaluate("document.documentElement.scrollWidth")
    assert ancho <= 377, f"Se detectó overflow horizontal a 375px: {ancho}px"
    evidencia(page, "08_login_movil")


def test_busqueda_desde_navegador_con_filtros_get(page, entorno_web):
    _, url, _ = entorno_web
    login(page, url, "cliente@example.test")
    page.goto(url + "/buscar-restaurantes", wait_until="domcontentloaded")
    page.locator("#buscar-nombre").fill("Demo")
    page.locator("#buscar-cocina").fill("Argentina")
    page.locator("#buscar-plato").fill("Milanesa")
    page.get_by_role("button", name="Buscar", exact=True).click()
    assert "nombre=Demo" in page.url
    expect(page.get_by_text("Restaurante Demo", exact=True)).to_be_visible()
    evidencia(page, "09_busqueda_con_filtros")
    page.locator("#buscar-cocina").fill("Italiana")
    page.get_by_role("button", name="Buscar", exact=True).click()
    expect(page.get_by_text("No se encontraron restaurantes", exact=False)).to_be_visible()
