"""Consultas agregadas de indicadores sobre as linhas de venda persistidas."""

from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import Date, cast, func, select
from sqlalchemy.orm import Session

from dataflow.adapters.persistence.modelos import ImportedSalesLine

FUSO_HORARIO = ZoneInfo("America/Sao_Paulo")
NOME_FUSO_HORARIO = "America/Sao_Paulo"


def _montar_condicoes_periodo(
    *,
    data_inicial: date,
    data_final: date,
    identificador_produto: str | None,
    categoria: str | None,
) -> list[Any]:
    inicio = datetime.combine(data_inicial, time.min, tzinfo=FUSO_HORARIO)
    fim_exclusivo = datetime.combine(
        data_final + timedelta(days=1), time.min, tzinfo=FUSO_HORARIO
    )
    condicoes = [
        ImportedSalesLine.occurred_at >= inicio,
        ImportedSalesLine.occurred_at < fim_exclusivo,
    ]
    if identificador_produto is not None:
        condicoes.append(ImportedSalesLine.product_id == identificador_produto)
    if categoria is not None:
        condicoes.append(ImportedSalesLine.category == categoria)
    return condicoes


def consultar_receita_periodo(
    sessao: Session,
    *,
    data_inicial: date,
    data_final: date,
    identificador_produto: str | None = None,
    categoria: str | None = None,
) -> Decimal:
    """Calcula a receita total no período local inclusivo e com filtros aplicados."""
    condicoes = _montar_condicoes_periodo(
        data_inicial=data_inicial,
        data_final=data_final,
        identificador_produto=identificador_produto,
        categoria=categoria,
    )
    receita = func.coalesce(
        func.sum(ImportedSalesLine.quantity * ImportedSalesLine.unit_price), Decimal("0")
    )
    return sessao.scalar(select(receita).where(*condicoes))


def consultar_indicadores(
    sessao: Session,
    *,
    data_inicial: date,
    data_final: date,
    identificador_produto: str | None = None,
    categoria: str | None = None,
) -> dict[str, Any]:
    """Agrega vendas no intervalo local inclusivo e aplica filtros dimensionais."""
    condicoes = _montar_condicoes_periodo(
        data_inicial=data_inicial,
        data_final=data_final,
        identificador_produto=identificador_produto,
        categoria=categoria,
    )

    receita = func.coalesce(
        func.sum(ImportedSalesLine.quantity * ImportedSalesLine.unit_price), Decimal("0")
    )
    quantidade = func.coalesce(func.sum(ImportedSalesLine.quantity), Decimal("0"))
    pedidos = func.count(func.distinct(ImportedSalesLine.order_id))

    resumo = sessao.execute(
        select(receita.label("revenue"), quantidade.label("quantity"), pedidos.label("orders"))
        .where(*condicoes)
    ).one()
    evolucao = sessao.execute(
        select(
            cast(func.timezone(NOME_FUSO_HORARIO, ImportedSalesLine.occurred_at), Date).label(
                "dia"
            ),
            receita.label("revenue"),
            quantidade.label("quantity"),
            pedidos.label("orders"),
        )
        .where(*condicoes)
        .group_by("dia")
        .order_by("dia")
    ).all()
    produtos = sessao.execute(
        select(
            ImportedSalesLine.product_id,
            ImportedSalesLine.product_name,
            receita.label("revenue"),
            quantidade.label("quantity"),
            pedidos.label("orders"),
        )
        .where(*condicoes)
        .group_by(ImportedSalesLine.product_id, ImportedSalesLine.product_name)
        .order_by(receita.desc(), ImportedSalesLine.product_id)
    ).all()
    categorias = sessao.execute(
        select(
            ImportedSalesLine.category,
            receita.label("revenue"),
            quantidade.label("quantity"),
            pedidos.label("orders"),
        )
        .where(*condicoes)
        .group_by(ImportedSalesLine.category)
        .order_by(receita.desc(), ImportedSalesLine.category)
    ).all()

    receita_total = resumo.revenue
    pedidos_distintos = resumo.orders
    ticket_medio = (
        receita_total / pedidos_distintos if pedidos_distintos else None
    )

    return {
        "summary": {
            "revenue": receita_total,
            "distinct_orders": pedidos_distintos,
            "average_order_value": ticket_medio,
            "total_quantity": resumo.quantity,
        },
        "daily_evolution": [
            {
                "date": linha.dia,
                "revenue": linha.revenue,
                "distinct_orders": linha.orders,
                "quantity": linha.quantity,
            }
            for linha in evolucao
        ],
        "by_product": [
            {
                "product_id": linha.product_id,
                "product_name": linha.product_name,
                "revenue": linha.revenue,
                "distinct_orders": linha.orders,
                "quantity": linha.quantity,
            }
            for linha in produtos
        ],
        "by_category": [
            {
                "category": linha.category,
                "revenue": linha.revenue,
                "distinct_orders": linha.orders,
                "quantity": linha.quantity,
            }
            for linha in categorias
        ],
    }
