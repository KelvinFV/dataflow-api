"""Esquemas de entrada e saída da API."""

from datetime import date, datetime
from decimal import Decimal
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


class ResultadoImportacaoEstoque(BaseModel):
    """Resumo do snapshot completo de estoque substituído."""

    products_imported: int
    low_stock_products: int
    out_of_stock_products: int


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
