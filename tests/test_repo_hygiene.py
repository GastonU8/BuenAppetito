"""Casos básicos del control de higiene del repositorio."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.repo_hygiene import prohibited, audit


def test_rechaza_bd_y_claves():
    for p in (
        "src/instance/buenappetito.db", "src/__pycache__/services.cpython-313.pyc",
        ".env", ".env.production", "secrets/key.pem", "keys/id_rsa",
        "export.sqlite3", r"windows\instance\app.db",
    ):
        assert prohibited(p), p


def test_acepta_codigo_y_ejemplo_de_env():
    paths = (
        "src/app.py", "tests/test_app.py", ".env.example",
        "render.yaml", "docs/RELEASE_CANDIDATE.md",
    )
    assert audit(paths) == []
