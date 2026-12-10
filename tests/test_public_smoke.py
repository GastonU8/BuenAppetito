"""Pruebas del verificador público; no hacen solicitudes a internet."""
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlsplit

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.public_smoke import comprobar, normalizar_url


class Respuesta:
    def __init__(self, estado, body):
        self.estado = estado
        self.body = body.encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def getcode(self):
        return self.estado

    def read(self, size=-1):
        return self.body[:size] if size > -1 else self.body


def simulador(*, bd="ok", debug_status=404):
    datos = {
        "/healthz": (200, '{"status":"' + bd + '"}'),
        "/": (200, "<h1>BuenAppetito</h1>"),
        "/login": (200, '<form><input name="csrf_token"></form>'),
        "/api/v1/categorias": (200, '[{"nombre":"Italiana"}]'),
        "/debug/set_rol/ADMIN": (debug_status, ""),
    }

    def abrir(request, timeout):
        path = urlsplit(request.full_url).path
        status, body = datos[path]
        if status >= 400:
            raise HTTPError(request.full_url, status, "error", None, None)
        return Respuesta(status, body)

    return abrir


def test_despliegue_publico_correcto():
    assert comprobar("https://app.example.com", opener=simulador()) == []


def test_despliegue_detecta_bd_no_disponible():
    errores = comprobar("https://app.example.com", opener=simulador(bd="unavailable"))
    assert any("Healthcheck" in error for error in errores)


def test_despliegue_detecta_ruta_de_roles_insegura():
    errores = comprobar("https://app.example.com", opener=simulador(debug_status=200))
    assert any("ruta insegura" in error for error in errores)


@pytest.mark.parametrize("url", [
    "http://buenappetito.example.com",
    "https://user:password@example.com",
    "https://example.com/ruta",
    "https://example.com?key=secreto",
    "",
])
def test_url_publica_invalida(url):
    with pytest.raises(ValueError):
        normalizar_url(url)


def test_http_local_permitido_solo_para_desarrollo():
    assert normalizar_url("http://127.0.0.1:5000/") == "http://127.0.0.1:5000"
