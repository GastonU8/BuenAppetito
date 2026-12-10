"""Las reglas de configuración de producción son parte del contrato."""
import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from app import create_app
from database import db


def test_produccion_rechaza_sqlite_implicitamente(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="PostgreSQL"):
        create_app({"SECRET_KEY": "clave-del-test"})


def test_healthcheck_con_bd_test(tmp_path):
    app = create_app({
        "TESTING": True, "SECRET_KEY": "clave-del-test",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(tmp_path / "health.db"),
    })
    resp = app.test_client().get("/healthz")
    assert resp.status_code == 200
    assert resp.json == {"status": "ok"}
    with app.app_context():
        db.session.remove()
