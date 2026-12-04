"""Cria a tabela do snapshot atual de estoque por produto."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_inventario"
down_revision: Union[str, None] = "0001_importacoes"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Cria a tabela usada para persistir o último snapshot de estoque."""
    op.create_table(
        "inventory_items",
        sa.Column("product_id", sa.String(length=128), nullable=False),
        sa.Column("product_name", sa.String(length=255), nullable=False),
        sa.Column("category", sa.String(length=255), nullable=False),
        sa.Column("quantity_available", sa.Integer(), nullable=False),
        sa.Column("reorder_point", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("quantity_available >= 0", name="ck_inventory_quantity_nonnegative"),
        sa.CheckConstraint("reorder_point >= 0", name="ck_inventory_reorder_point_nonnegative"),
        sa.PrimaryKeyConstraint("product_id"),
    )


def downgrade() -> None:
    """Remove a tabela de estoque criada por esta revisão."""
    op.drop_table("inventory_items")
