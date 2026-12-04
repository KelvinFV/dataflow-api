"""Registra snapshots imutáveis e preserva o estoque atual existente."""

from collections.abc import Sequence
from uuid import uuid4

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003_historico_estoque"
down_revision: str | None = "0002_inventario"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria tabelas históricas e transforma o saldo atual em snapshot inicial."""
    op.create_table(
        "inventory_snapshots",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "imported_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("products_total", sa.Integer(), nullable=False),
        sa.Column("low_stock_products", sa.Integer(), nullable=False),
        sa.Column("out_of_stock_products", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "products_total >= 0",
            name="ck_inventory_snapshots_products_nonnegative",
        ),
        sa.CheckConstraint(
            "low_stock_products >= 0",
            name="ck_inventory_snapshots_low_nonnegative",
        ),
        sa.CheckConstraint(
            "out_of_stock_products >= 0",
            name="ck_inventory_snapshots_out_nonnegative",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_inventory_snapshots_imported_at", "inventory_snapshots", ["imported_at"]
    )
    op.create_table(
        "inventory_snapshot_items",
        sa.Column("snapshot_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("product_id", sa.String(length=128), nullable=False),
        sa.Column("product_name", sa.String(length=255), nullable=False),
        sa.Column("category", sa.String(length=255), nullable=False),
        sa.Column("quantity_available", sa.Integer(), nullable=False),
        sa.Column("reorder_point", sa.Integer(), nullable=False),
        sa.CheckConstraint("quantity_available >= 0", name="ck_snapshot_quantity_nonnegative"),
        sa.CheckConstraint("reorder_point >= 0", name="ck_snapshot_reorder_nonnegative"),
        sa.ForeignKeyConstraint(
            ["snapshot_id"], ["inventory_snapshots.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("snapshot_id", "product_id"),
    )
    op.create_index(
        "ix_inventory_snapshot_items_product_id", "inventory_snapshot_items", ["product_id"]
    )

    conexao = op.get_bind()
    linhas = (
        conexao.execute(
            sa.text(
                "SELECT product_id, product_name, category, quantity_available, "
                "reorder_point, updated_at FROM inventory_items ORDER BY product_id"
            )
        )
        .mappings()
        .all()
    )
    if not linhas:
        return

    identificador = uuid4()
    alertas_baixos = sum(
        0 < linha["quantity_available"] <= linha["reorder_point"] for linha in linhas
    )
    esgotados = sum(linha["quantity_available"] == 0 for linha in linhas)
    conexao.execute(
        sa.text(
            "INSERT INTO inventory_snapshots "
            "(id, imported_at, products_total, low_stock_products, out_of_stock_products) "
            "VALUES (:id, :imported_at, :products_total, "
            ":low_stock_products, :out_of_stock_products)"
        ),
        {
            "id": identificador,
            "imported_at": max(linha["updated_at"] for linha in linhas),
            "products_total": len(linhas),
            "low_stock_products": alertas_baixos,
            "out_of_stock_products": esgotados,
        },
    )
    conexao.execute(
        sa.text(
            "INSERT INTO inventory_snapshot_items "
            "(snapshot_id, product_id, product_name, category, quantity_available, reorder_point) "
            "VALUES (:snapshot_id, :product_id, :product_name, :category, "
            ":quantity_available, :reorder_point)"
        ),
        [
            {
                "snapshot_id": identificador,
                "product_id": linha["product_id"],
                "product_name": linha["product_name"],
                "category": linha["category"],
                "quantity_available": linha["quantity_available"],
                "reorder_point": linha["reorder_point"],
            }
            for linha in linhas
        ],
    )


def downgrade() -> None:
    """Remove somente o histórico, preservando a tabela do saldo atual."""
    op.drop_index(
        "ix_inventory_snapshot_items_product_id",
        table_name="inventory_snapshot_items",
    )
    op.drop_table("inventory_snapshot_items")
    op.drop_index("ix_inventory_snapshots_imported_at", table_name="inventory_snapshots")
    op.drop_table("inventory_snapshots")
