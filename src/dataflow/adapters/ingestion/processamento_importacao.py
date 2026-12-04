"""Coordinate CSV validation and durable import registration."""

from dataclasses import dataclass
from hashlib import sha256

from sqlalchemy.orm import Session

from dataflow.adapters.ingestion.leitor_csv_vendas import SalesCsvError, read_sales_csv
from dataflow.adapters.persistence.modelos import ImportRun
from dataflow.adapters.persistence.repositorio_importacoes import (
    find_import_by_hash,
    save_import,
)


@dataclass(frozen=True, slots=True)
class ImportProcessingResult:
    """Stored import execution and whether this content was already imported."""

    run: ImportRun
    duplicate: bool


def process_and_persist_csv(
    session: Session, *, content: bytes, filename: str
) -> ImportProcessingResult:
    """Validate a CSV and persist its outcome exactly once by content hash."""
    content_sha256 = sha256(content).hexdigest()
    existing = find_import_by_hash(session, content_sha256)
    if existing is not None:
        return ImportProcessingResult(run=existing, duplicate=True)

    try:
        report = read_sales_csv(content)
    except SalesCsvError as error:
        run, duplicate = save_import(
            session,
            content_sha256=content_sha256,
            filename=filename,
            report=None,
            file_error=error,
        )
    else:
        run, duplicate = save_import(
            session,
            content_sha256=content_sha256,
            filename=filename,
            report=report,
        )

    return ImportProcessingResult(run=run, duplicate=duplicate)
