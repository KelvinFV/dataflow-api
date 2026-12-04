"""Esquemas de entrada e saída da API."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CampoErroAPI(BaseModel):
    """Campo inválido identificado durante a validação da requisição."""

    field: str
    code: str
    message: str


class DetalheErroAPI(BaseModel):
    """Detalhe uniforme de um erro HTTP da API."""

    code: str
    message: str
    errors: list[CampoErroAPI] = Field(default_factory=list)


class RespostaErroAPI(BaseModel):
    """Envelope HTTP usado para erros de domínio e validação."""

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "detail": {
                        "code": "invalid_request",
                        "message": "A requisição possui campos inválidos.",
                        "errors": [
                            {
                                "field": "query.start_date",
                                "code": "missing",
                                "message": "Campo obrigatório.",
                            }
                        ],
                    }
                }
            ]
        }
    )

    detail: DetalheErroAPI


class ErroValidacao(BaseModel):
    """Problema de validação encontrado em um arquivo importado."""

    row_number: int | None
    field: str | None
    code: str
    message: str

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "row_number": 3,
                    "field": "quantity",
                    "code": "invalid_number",
                    "message": "O valor deve ser um número positivo.",
                }
            ]
        }
    )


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

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "id": "a1b2c3d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d",
                    "filename": "vendas.csv",
                    "status": "COMPLETED",
                    "rows_seen": 2,
                    "accepted_rows": 2,
                    "rejected_rows": 0,
                    "created_at": "2026-12-04T14:30:00Z",
                    "completed_at": "2026-12-04T14:30:01Z",
                    "duplicate": False,
                }
            ]
        }
    )


class ListaErrosImportacao(BaseModel):
    """Erros de validação associados a uma execução."""

    import_id: UUID
    errors: list[ErroValidacao]


class ResumoIndicadores(BaseModel):
    """Indicadores consolidados para o período e filtros consultados."""

    revenue: Decimal
    distinct_orders: int
    average_order_value: Decimal | None
    total_quantity: Decimal


class IndicadorDiario(BaseModel):
    """Indicadores de vendas agrupados por dia no fuso local da API."""

    date: date
    revenue: Decimal
    distinct_orders: int
    quantity: Decimal


class DesempenhoProduto(BaseModel):
    """Indicadores agrupados por produto."""

    product_id: str
    product_name: str
    revenue: Decimal
    distinct_orders: int
    quantity: Decimal


class DesempenhoCategoria(BaseModel):
    """Indicadores agrupados por categoria."""

    category: str
    revenue: Decimal
    distinct_orders: int
    quantity: Decimal


class RespostaIndicadores(BaseModel):
    """Resposta completa da consulta de indicadores de vendas."""

    start_date: date
    end_date: date
    time_zone: str
    summary: ResumoIndicadores
    daily_evolution: list[IndicadorDiario]
    by_product: list[DesempenhoProduto]
    by_category: list[DesempenhoCategoria]

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "start_date": "2026-12-01",
                    "end_date": "2026-12-04",
                    "time_zone": "America/Sao_Paulo",
                    "summary": {
                        "revenue": "29.90",
                        "distinct_orders": 1,
                        "average_order_value": "29.90",
                        "total_quantity": "2",
                    },
                    "daily_evolution": [
                        {
                            "date": "2026-12-01",
                            "revenue": "29.90",
                            "distinct_orders": 1,
                            "quantity": "2",
                        }
                    ],
                    "by_product": [
                        {
                            "product_id": "SKU-001",
                            "product_name": "Café especial",
                            "revenue": "29.90",
                            "distinct_orders": 1,
                            "quantity": "2",
                        }
                    ],
                    "by_category": [
                        {
                            "category": "Mercearia",
                            "revenue": "29.90",
                            "distinct_orders": 1,
                            "quantity": "2",
                        }
                    ],
                }
            ]
        }
    )


class RespostaAlertaReceita(BaseModel):
    """Resultado da regra de alerta de queda entre dois períodos."""

    start_date: date
    end_date: date
    comparison_start_date: date
    comparison_end_date: date
    time_zone: str
    product_id: str | None
    category: str | None
    current_revenue: Decimal
    previous_revenue: Decimal
    decline_percentage: Decimal | None
    threshold_percentage: Decimal
    alert_triggered: bool

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "start_date": "2026-12-01",
                    "end_date": "2026-12-04",
                    "comparison_start_date": "2026-11-27",
                    "comparison_end_date": "2026-11-30",
                    "time_zone": "America/Sao_Paulo",
                    "product_id": None,
                    "category": None,
                    "current_revenue": "20887.50",
                    "previous_revenue": "25000.00",
                    "decline_percentage": "16.45",
                    "threshold_percentage": "20",
                    "alert_triggered": False,
                }
            ]
        }
    )


class ResultadoImportacaoEstoque(BaseModel):
    """Resumo do snapshot completo de estoque substituído."""

    products_imported: int
    low_stock_products: int
    out_of_stock_products: int

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "products_imported": 50,
                    "low_stock_products": 10,
                    "out_of_stock_products": 3,
                }
            ]
        }
    )


class ItemAlertaEstoque(BaseModel):
    """Produto cujo saldo atual alcançou o limite mínimo."""

    product_id: str
    product_name: str
    category: str
    quantity_available: int
    reorder_point: int
    status: str
    updated_at: datetime


class ListaAlertasEstoque(BaseModel):
    """Alertas atuais de estoque após a aplicação dos filtros."""

    snapshot_available: bool
    products_monitored: int
    snapshot_updated_at: datetime | None
    total_alerts: int
    out_of_stock_products: int
    low_stock_products: int
    items: list[ItemAlertaEstoque]


class ResumoSnapshotEstoque(BaseModel):
    """Contagens principais de uma importação histórica de estoque."""

    id: UUID
    imported_at: datetime
    products_total: int
    low_stock_products: int
    out_of_stock_products: int


class ListaHistoricoEstoque(BaseModel):
    """Página ordenada do histórico de snapshots de estoque."""

    items: list[ResumoSnapshotEstoque]
    total: int
    limit: int
    offset: int


class ItemSnapshotEstoque(BaseModel):
    """Posição histórica de um produto em um snapshot."""

    product_id: str
    product_name: str
    category: str
    quantity_available: int
    reorder_point: int
    status: str


class DetalheSnapshotEstoque(ResumoSnapshotEstoque):
    """Snapshot completo com as posições históricas dos produtos."""

    total_items: int
    items: list[ItemSnapshotEstoque]
