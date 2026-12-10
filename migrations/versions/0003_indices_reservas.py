"""Índices de consultas frecuentes: cupos, historial, platos y propietario.

Revision ID: 0003
Revises: 0002
Los índices mejoran lecturas sobre tablas grandes y evitan scans innecesarios
en consultas de aforo e historial. Ejecutar junto al despliegue, no manualmente
sobre una base existente sin backup.
"""
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "ix_restaurantes_propietario", "restaurantes", ["propietario_id"]
    )
    op.create_index(
        "ix_reservas_rest_fecha_hora_estado",
        "reservas", ["restaurante_id", "fecha", "hora", "estado"]
    )
    op.create_index(
        "ix_reservas_usuario_fecha_hora",
        "reservas", ["usuario_id", "fecha", "hora"]
    )
    op.create_index(
        "ix_platos_restaurante", "platos", ["restaurante_id"]
    )


def downgrade():
    op.drop_index("ix_platos_restaurante", table_name="platos")
    op.drop_index("ix_reservas_usuario_fecha_hora", table_name="reservas")
    op.drop_index("ix_reservas_rest_fecha_hora_estado", table_name="reservas")
    op.drop_index("ix_restaurantes_propietario", table_name="restaurantes")
