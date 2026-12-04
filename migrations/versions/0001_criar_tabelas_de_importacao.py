"""Cria as tabelas de execuções de importação e linhas de venda aceitas."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_importacoes"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Cria as tabelas usadas para persistir importações e linhas aceitas."""
    op.create_table(
        "import_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("rows_seen", sa.Integer(), nullable=False),
        sa.Column("accepted_rows", sa.Integer(), nullable=False),
        sa.Column("rejected_rows", sa.Integer(), nullable=False),
        sa.Column("errors", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('COMPLETED', 'COMPLETED_WITH_ERRORS', 'FAILED')",
            name="ck_import_runs_status",
        ),
        sa.CheckConstraint("rows_seen >= 0", name="ck_import_runs_rows_seen_nonnegative"),
        sa.CheckConstraint("accepted_rows >= 0", name="ck_import_runs_accepted_nonnegative"),
        sa.CheckConstraint("rejected_rows >= 0", name="ck_import_runs_rejected_nonnegative"),
        sa.CheckConstraint(
            "rows_seen = accepted_rows + rejected_rows",
            name="ck_import_runs_row_counts_consistent",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("content_sha256", name="uq_import_runs_content_sha256"),
    )
    op.create_table(
        "sales_lines",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("import_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("row_number", sa.Integer(), nullable=False),
        sa.Column("sale_id", sa.String(length=128), nullable=False),
        sa.Column("order_id", sa.String(length=128), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("product_id", sa.String(length=128), nullable=False),
        sa.Column("product_name", sa.String(length=255), nullable=False),
        sa.Column("category", sa.String(length=255), nullable=False),
        sa.Column("quantity", sa.Numeric(), nullable=False),
        sa.Column("unit_price", sa.Numeric(), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_sales_lines_quantity_positive"),
        sa.CheckConstraint("unit_price > 0", name="ck_sales_lines_unit_price_positive"),
        sa.ForeignKeyConstraint(["import_id"], ["import_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("import_id", "sale_id", name="uq_sales_lines_import_sale"),
    )
    op.create_index("ix_sales_lines_occurred_at", "sales_lines", ["occurred_at"])


def downgrade() -> None:
    """Remove as tabelas de importação."""
    op.drop_index("ix_sales_lines_occurred_at", table_name="sales_lines")
    op.drop_table("sales_lines")
    op.drop_table("import_runs")
