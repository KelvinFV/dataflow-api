"""Esquemas de entrada e saída da API."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ErroValidacao(BaseModel):
    """Problema de validação encontrado em um arquivo importado."""

    row_number: int | None
    field: str | None
    code: str
    message: str


class ResumoImportacao(BaseModel):
    """Resumo persistido de uma execução de importação."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    filename: str
    status: str
    rows_seen: int
    accepted_rows: int
    rejected_rows: int
    created_at: datetime
    completed_at: datetime | None


class ImportacaoCriada(ResumoImportacao):
    """Resposta de criação, incluindo a indicação de reenvio idempotente."""

    duplicate: bool


class ListaErrosImportacao(BaseModel):
    """Erros de validação associados a uma execução."""

    import_id: UUID
    errors: list[ErroValidacao]
