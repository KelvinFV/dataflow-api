"""Rotas HTTP de indicadores de vendas."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from dataflow.adapters.http.esquemas import RespostaErroAPI, RespostaIndicadores
from dataflow.adapters.persistence.banco_dados import obter_sessao
from dataflow.adapters.persistence.repositorio_indicadores import (
    NOME_FUSO_HORARIO,
    consultar_indicadores,
)

router = APIRouter(prefix="/api/v1/metrics", tags=["metrics"])


@router.get(
    "",
    response_model=RespostaIndicadores,
    responses={422: {"model": RespostaErroAPI, "description": "Período ou filtros inválidos."}},
)
def consultar_metricas(
    start_date: date = Query(..., description="Data inicial inclusiva (AAAA-MM-DD)."),
    end_date: date = Query(..., description="Data final inclusiva (AAAA-MM-DD)."),
    product_id: str | None = Query(
        None, min_length=1, description="Filtra por identificador do produto."
    ),
    category: str | None = Query(None, min_length=1, description="Filtra por categoria."),
    sessao: Session = Depends(obter_sessao),
) -> RespostaIndicadores:
    """Retorna indicadores agregados de vendas para um período e filtros."""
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

    indicadores = consultar_indicadores(
        sessao,
        data_inicial=start_date,
        data_final=end_date,
        identificador_produto=product_id.strip() if product_id is not None else None,
        categoria=category.strip() if category is not None else None,
    )
    return RespostaIndicadores(
        start_date=start_date,
        end_date=end_date,
        time_zone=NOME_FUSO_HORARIO,
        **indicadores,
    )
