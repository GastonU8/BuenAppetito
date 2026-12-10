"""Comprobación sin credenciales de una instancia pública de BuenAppetito.

No modifica el servidor ni la base de datos. Solo lee páginas públicas.
Uso: python scripts/public_smoke.py --url https://mi-app.ejemplo.com
"""
import argparse
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


def normalizar_url(value):
    """Acepta HTTPS público; HTTP solamente en localhost para pruebas."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Falta la URL pública")
    raw = value.strip()
    parsed = urlsplit(raw)
    if (not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or parsed.path not in ("", "/")):
        raise ValueError("Se requiere la URL raíz, sin credenciales, ruta ni parámetros")
    try:
        parsed.port
    except ValueError as exc:
        raise ValueError("Puerto inválido") from exc
    local = parsed.hostname in ("localhost", "127.0.0.1", "::1")
    if parsed.scheme != "https" and not (parsed.scheme == "http" and local):
        raise ValueError("La URL pública debe usar HTTPS")
    return f"{parsed.scheme}://{parsed.netloc}"


def obtener(url, opener):
    request = Request(url, headers={"User-Agent": "BuenAppetito-smoke/1.0"})
    try:
        with opener(request, timeout=10) as response:
            return response.getcode(), response.read(131072).decode("utf-8", errors="replace")
    except HTTPError as exc:
        return exc.code, ""
    except (OSError, URLError, TimeoutError) as exc:
        raise RuntimeError(f"No se pudo acceder a {urlsplit(url).path}: {type(exc).__name__}") from exc


def comprobar(base_url, opener=urlopen):
    """Devuelve errores encontrados; lista vacía significa comprobaciones aprobadas."""
    url_base = normalizar_url(base_url)
    fallos = []
    for ruta, descripcion in [
        ("/healthz", "salud y conexión a la base"),
        ("/", "pantalla de inicio"),
        ("/login", "inicio de sesión"),
        ("/api/v1/categorias", "API pública de categorías"),
        ("/debug/set_rol/ADMIN", "ruta insegura eliminada"),
    ]:
        try:
            estado, contenido = obtener(url_base + ruta, opener)
        except RuntimeError as exc:
            fallos.append(f"{descripcion}: {exc}")
            continue
        esperado = 404 if ruta.startswith("/debug/") else 200
        if estado != esperado:
            fallos.append(f"{descripcion}: HTTP {estado}; se esperaba {esperado}")
            continue
        if ruta == "/healthz":
            try:
                if json.loads(contenido).get("status") != "ok":
                    fallos.append("Healthcheck: la aplicación no confirma BD operativa")
            except (ValueError, AttributeError):
                fallos.append("Healthcheck: respuesta JSON inválida")
        elif ruta == "/" and "BuenAppetito" not in contenido:
            fallos.append("Inicio: no se identificó la aplicación")
        elif ruta == "/login" and ('name="csrf_token"' not in contenido or "<form" not in contenido):
            fallos.append("Login: formulario o token CSRF ausente")
        elif ruta == "/api/v1/categorias":
            try:
                if not isinstance(json.loads(contenido), list):
                    fallos.append("API categorías: se esperaba un listado JSON")
            except ValueError:
                fallos.append("API categorías: JSON inválido")
    return fallos


def main(argv=None):
    parser = argparse.ArgumentParser(description="Verificar despliegue público de BuenAppetito")
    parser.add_argument("--url", default=os.environ.get("PUBLIC_BASE_URL"),
                        help="URL raíz HTTPS de producción")
    args = parser.parse_args(argv)
    try:
        fallos = comprobar(args.url)
    except ValueError as exc:
        print(f"URL inválida: {exc}", file=sys.stderr)
        return 2
    if fallos:
        for fallo in fallos:
            print("FALLO:", fallo)
        return 1
    print("OK: disponibilidad pública, base, login, categorías y ruta debug deshabilitada.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
