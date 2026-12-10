"""Chequeos estáticos del blueprint antes de publicar en Render."""
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def test_render_despliega_solo_main_revisada():
    blueprint = (REPO / "render.yaml").read_text(encoding="utf-8")
    assert "    branch: main" in blueprint
    assert "branch: adaptacion-mdw-2026" not in blueprint
    assert "healthCheckPath: /healthz" in blueprint
    assert 'generateValue: true' in blueprint
    assert "preDeployCommand:" in blueprint
    assert "fromDatabase:" in blueprint


def test_no_hay_password_en_blueprint():
    content = (REPO / "render.yaml").read_text(encoding="utf-8")
    assert "SMTP_PASSWORD:" not in content
    assert "SECRET_KEY: " not in content
