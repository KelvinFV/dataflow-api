"""Rotas HTTP de alertas determinísticos de vendas."""

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from dataflow.adapters.http.esquemas import RespostaAlertaReceita
from dataflow.adapters.persistence.banco_dados import obter_sessao
from dataflow.adapters.persistence.repositorio_indicadores import (
    NOME_FUSO_HORARIO,
    consultar_receita_periodo,
)
from dataflow.domain.alerta_queda_receita import avaliar_queda_receita
from dataflow.infrastructure.configuracao import settings

router = APIRouter(prefix="/api/v1/alerts", tags=["alerts"])


@router.get("", response_model=RespostaAlertaReceita)
def consultar_alerta_queda_receita(
    start_date: date = Query(..., description="Data inicial inclusiva (AAAA-MM-DD)."),
    end_date: date = Query(..., description="Data final inclusiva (AAAA-MM-DD)."),
    product_id: str | None = Query(None, min_length=1, description="Filtra por identificador do produto."),
    category: str | None = Query(None, min_length=1, description="Filtra por categoria."),
    sessao: Session = Depends(obter_sessao),
) -> RespostaAlertaReceita:
    """Compara a receita do período com a janela anterior de mesma duração."""
    if start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="start_date deve ser menor ou igual a end_date.",
        )
    if product_id is not None and not product_id.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="product_id não pode conter apenas espaços.",
        )
    if category is not None and not category.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="category não pode conter apenas espaços.",
        )
    if product_id is not None and not product_id.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="product_id não pode conter apenas espaços.",
        )
    if category is not None and not category.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="category não pode conter apenas espaços.",
        )

    duracao = end_date - start_date + timedelta(days=1)
    comparison_end_date = start_date - timedelta(days=1)
    comparison_start_date = comparison_end_date - (duracao - timedelta(days=1))
    produto_filtrado = product_id.strip() if product_id is not None else None
    categoria_filtrada = category.strip() if category is not None else None
    argumentos = {
        "identificador_produto": produto_filtrado,
        "categoria": categoria_filtrada,
    }
    receita_atual = consultar_receita_periodo(
        sessao,
        data_inicial=start_date,
        data_final=end_date,
        **argumentos,
    )
    receita_anterior = consultar_receita_periodo(
        sessao,
        data_inicial=comparison_start_date,
        data_final=comparison_end_date,
        **argumentos,
    )
    resultado = avaliar_queda_receita(
        receita_atual=receita_atual,
        receita_anterior=receita_anterior,
        limite_percentual=settings.alerta_queda_receita_percentual,
    )

    return RespostaAlertaReceita(
        start_date=start_date,
        end_date=end_date,
        comparison_start_date=comparison_start_date,
        comparison_end_date=comparison_end_date,
        time_zone=NOME_FUSO_HORARIO,
        product_id=produto_filtrado,
        category=categoria_filtrada,
        current_revenue=receita_atual,
        previous_revenue=receita_anterior,
        decline_percentage=resultado.queda_percentual,
        threshold_percentage=settings.alerta_queda_receita_percentual,
        alert_triggered=resultado.alerta_acionado,
    )
