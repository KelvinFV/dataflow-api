"""Coordena a validação do CSV e o registro persistente da importação."""

import logging
from dataclasses import dataclass
from hashlib import sha256

from sqlalchemy.orm import Session

from dataflow.adapters.ingestion.leitor_csv_vendas import SalesCsvError, ler_csv_vendas
from dataflow.adapters.persistence.modelos import ImportRun
from dataflow.adapters.persistence.repositorio_importacoes import (
    buscar_importacao_por_hash,
    salvar_importacao,
)

registrador = logging.getLogger("dataflow.importacao")
LIMITE_ARQUIVO_BYTES = 10 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class ImportProcessingResult:
    """Execução de importação armazenada e indicação de conteúdo repetido."""

    run: ImportRun
    duplicate: bool


def processar_e_persistir_csv(
    session: Session, *, content: bytes, filename: str
) -> ImportProcessingResult:
    """Valida um CSV e persiste o resultado uma única vez por hash de conteúdo."""
    content_sha256 = sha256(content).hexdigest()
    existing = buscar_importacao_por_hash(session, content_sha256)
    if existing is not None:
        return ImportProcessingResult(run=existing, duplicate=True)

    try:
        report = ler_csv_vendas(content)
    except SalesCsvError as error:
        run, duplicate = salvar_importacao(
            session,
            content_sha256=content_sha256,
            filename=filename,
            report=None,
            file_error=error,
        )
    else:
        run, duplicate = salvar_importacao(
            session,
            content_sha256=content_sha256,
            filename=filename,
            report=report,
        )

    registrador.info(
        "importacao_processada",
        extra={
            "import_id": str(run.id),
            "status": run.status,
            "rows_seen": run.rows_seen,
            "accepted_rows": run.accepted_rows,
            "rejected_rows": run.rejected_rows,
            "duplicate": duplicate,
        },
    )
    return ImportProcessingResult(run=run, duplicate=duplicate)
