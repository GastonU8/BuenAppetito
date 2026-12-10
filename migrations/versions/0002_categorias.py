"""Categorías gastronómicas: relación muchos a muchos con restaurantes."""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "categorias",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.String(80), nullable=False),
        sa.Column("slug", sa.String(80), nullable=False, unique=True),
    )
    op.create_table(
        "restaurante_categorias",
        sa.Column("restaurante_id", sa.Integer(), sa.ForeignKey("restaurantes.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("categoria_id", sa.Integer(), sa.ForeignKey("categorias.id", ondelete="CASCADE"), primary_key=True),
    )

def downgrade():
    op.drop_table("restaurante_categorias")
    op.drop_table("categorias")
