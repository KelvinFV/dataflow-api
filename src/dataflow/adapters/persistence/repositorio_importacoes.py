"""Operações de persistência das execuções de importação de arquivos."""

from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import PureWindowsPath
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from dataflow.adapters.ingestion.leitor_csv_vendas import SalesCsvError, SalesCsvReport
from dataflow.adapters.persistence.modelos import ImportRun, ImportStatus, ImportedSalesLine
from dataflow.domain.linha_venda import SalesLine


def buscar_importacao_por_hash(session: Session, content_sha256: str) -> ImportRun | None:
    """Busca uma importação existente pelo hash exato do conteúdo do arquivo."""
    return session.scalar(
        select(ImportRun).where(ImportRun.content_sha256 == content_sha256)
    )


def buscar_importacao_por_id(session: Session, import_id: UUID) -> ImportRun | None:
    """Busca uma execução de importação pelo identificador."""
    return session.get(ImportRun, import_id)


def salvar_importacao(
    session: Session,
    *,
    content_sha256: str,
    filename: str,
    report: SalesCsvReport | None,
    file_error: SalesCsvError | None = None,
) -> tuple[ImportRun, bool]:
    """Persiste uma importação e suas linhas aceitas de forma atômica.

    Retorna a execução armazenada e informa se ela já existia. A restrição
    única de SHA-256 trata chamadas concorrentes para o mesmo conteúdo.
    """
    if (report is None) == (file_error is None):
        raise ValueError("Informe exatamente um resultado: report ou file_error.")

    existing = buscar_importacao_por_hash(session, content_sha256)
    if existing is not None:
        return existing, True

    if file_error is not None:
        status = ImportStatus.FAILED
        errors: list[dict[str, Any]] = [
            {
                "row_number": None,
                "field": None,
                "code": file_error.code,
                "message": str(file_error),
            }
        ]
        rows_seen = accepted_rows = rejected_rows = 0
        lines: tuple[SalesLine, ...] = ()
    else:
        assert report is not None
        status = (
            ImportStatus.COMPLETED_WITH_ERRORS
            if report.issues
            else ImportStatus.COMPLETED
        )
        errors = [asdict(issue) for issue in report.issues]
        rows_seen = report.rows_seen
        accepted_rows = report.linhas_aceitas
        rejected_rows = report.rejected_rows
        lines = report.lines

    safe_filename = PureWindowsPath(filename.replace("/", "\\")).name[:255] or "arquivo.csv"
    run = ImportRun(
        content_sha256=content_sha256,
        filename=safe_filename,
        status=status.value,
        rows_seen=rows_seen,
        accepted_rows=accepted_rows,
        rejected_rows=rejected_rows,
        errors=errors,
        completed_at=datetime.now(UTC),
    )
    session.add(run)

    try:
        session.flush()
        session.add_all(
            ImportedSalesLine(
                import_id=run.id,
                row_number=line.row_number,
                sale_id=line.sale_id,
                order_id=line.order_id,
                occurred_at=line.occurred_at,
                product_id=line.product_id,
                product_name=line.product_name,
                category=line.category,
                quantity=line.quantity,
                unit_price=line.unit_price,
            )
            for line in lines
        )
        session.commit()
        return run, False
    except IntegrityError:
        session.rollback()
        existing = buscar_importacao_por_hash(session, content_sha256)
        if existing is not None:
            return existing, True
        raise
    except Exception:
        session.rollback()
        raise
