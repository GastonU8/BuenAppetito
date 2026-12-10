"""Esquema inicial de BuenAppetito (sin categorías).

En BD creada antes de las migraciones, comprobar el esquema y usar
flask db stamp 0001, luego flask db upgrade. Nunca stamp a ciegas.
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("usuarios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre_usuario", sa.String(80), nullable=False, unique=True),
        sa.Column("email", sa.String(120), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("rol", sa.String(20), nullable=False),
        sa.Column("plan", sa.String(20), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False),
    )
    op.create_table("restaurantes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.String(120), nullable=False),
        sa.Column("tipo_cocina", sa.String(80), nullable=False),
        sa.Column("capacidad_total", sa.Integer(), nullable=False),
        sa.Column("propietario_id", sa.Integer(), sa.ForeignKey("usuarios.id"), nullable=False),
    )
    op.create_table("reservas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("hora", sa.Time(), nullable=False),
        sa.Column("numero_personas", sa.Integer(), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column("creado_en", sa.DateTime(), nullable=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id"), nullable=False),
        sa.Column("restaurante_id", sa.Integer(), sa.ForeignKey("restaurantes.id"), nullable=False),
    )
    op.create_table("platos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.String(120), nullable=False),
        sa.Column("descripcion", sa.String(255), nullable=True),
        sa.Column("precio", sa.Float(), nullable=False),
        sa.Column("restaurante_id", sa.Integer(), sa.ForeignKey("restaurantes.id"), nullable=False),
    )
    op.create_table("ofertas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("titulo", sa.String(120), nullable=False),
        sa.Column("descripcion", sa.String(255), nullable=True),
        sa.Column("descuento_porcentaje", sa.Float(), nullable=False),
        sa.Column("fecha_inicio", sa.Date(), nullable=False),
        sa.Column("fecha_fin", sa.Date(), nullable=False),
        sa.Column("restaurante_id", sa.Integer(), sa.ForeignKey("restaurantes.id"), nullable=False),
    )
    op.create_table("suscripciones",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id"), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False),
        sa.Column("fecha_inicio", sa.Date(), nullable=False),
        sa.Column("fecha_fin", sa.Date(), nullable=True),
        sa.Column("mp_subscription_id", sa.String(100), nullable=True),
    )
    op.create_table("cupones",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("codigo", sa.String(50), nullable=False, unique=True),
        sa.Column("descuento_porcentaje", sa.Float(), nullable=False),
        sa.Column("fecha_expiracion", sa.Date(), nullable=False),
        sa.Column("usado", sa.Boolean(), nullable=False),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id"), nullable=False),
        sa.Column("restaurante_id", sa.Integer(), sa.ForeignKey("restaurantes.id"), nullable=True),
    )
    op.create_table("visitas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("path", sa.String(255), nullable=False),
        sa.Column("usuario_id", sa.Integer(), sa.ForeignKey("usuarios.id"), nullable=True),
    )

def downgrade():
    for tabla in ("visitas","cupones","suscripciones","ofertas","platos","reservas","restaurantes","usuarios"):
        op.drop_table(tabla)
