"""Modelos SQLAlchemy para execuções de importação e linhas de venda aceitas."""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PostgreSQLUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Classe-base dos modelos SQLAlchemy."""


class ImportStatus(StrEnum):
    """Estados finais de uma execução síncrona de importação."""

    COMPLETED = "COMPLETED"
    COMPLETED_WITH_ERRORS = "COMPLETED_WITH_ERRORS"
    FAILED = "FAILED"


class ImportRun(Base):
    """Tentativa de envio identificada de forma única pelo hash do arquivo."""

    __tablename__ = "import_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('COMPLETED', 'COMPLETED_WITH_ERRORS', 'FAILED')",
            name="ck_import_runs_status",
        ),
        CheckConstraint("rows_seen >= 0", name="ck_import_runs_rows_seen_nonnegative"),
        CheckConstraint("accepted_rows >= 0", name="ck_import_runs_accepted_nonnegative"),
        CheckConstraint("rejected_rows >= 0", name="ck_import_runs_rejected_nonnegative"),
        CheckConstraint(
            "rows_seen = accepted_rows + rejected_rows",
            name="ck_import_runs_row_counts_consistent",
        ),
    )

    id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    content_sha256: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    rows_seen: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    accepted_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rejected_rows: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    errors: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    sales_lines: Mapped[list["ImportedSalesLine"]] = relationship(
        back_populates="import_run", cascade="all, delete-orphan"
    )


class ImportedSalesLine(Base):
    """Linha aceita do CSV mantida para análises futuras."""

    __tablename__ = "sales_lines"
    __table_args__ = (
        UniqueConstraint("import_id", "sale_id", name="uq_sales_lines_import_sale"),
        CheckConstraint("quantity > 0", name="ck_sales_lines_quantity_positive"),
        CheckConstraint("unit_price > 0", name="ck_sales_lines_unit_price_positive"),
    )

    id: Mapped[UUID] = mapped_column(PostgreSQLUUID(as_uuid=True), primary_key=True, default=uuid4)
    import_id: Mapped[UUID] = mapped_column(
        PostgreSQLUUID(as_uuid=True),
        ForeignKey("import_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    sale_id: Mapped[str] = mapped_column(String(128), nullable=False)
    order_id: Mapped[str] = mapped_column(String(128), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    product_id: Mapped[str] = mapped_column(String(128), nullable=False)
    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(255), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(), nullable=False)

    import_run: Mapped[ImportRun] = relationship(back_populates="sales_lines")


class InventarioProduto(Base):
    """Último saldo informado para cada produto no snapshot completo."""

    __tablename__ = "inventory_items"
    __table_args__ = (
        CheckConstraint("quantity_available >= 0", name="ck_inventory_quantity_nonnegative"),
        CheckConstraint("reorder_point >= 0", name="ck_inventory_reorder_point_nonnegative"),
    )

    product_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(255), nullable=False)
    quantity_available: Mapped[int] = mapped_column(Integer, nullable=False)
    reorder_point: Mapped[int] = mapped_column(Integer, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
