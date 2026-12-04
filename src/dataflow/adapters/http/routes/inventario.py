"""Rotas HTTP para importar snapshots e consultar alertas de estoque."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from dataflow.adapters.http.esquemas import (
    DetalheSnapshotEstoque,
    ItemAlertaEstoque,
    ListaAlertasEstoque,
    ListaHistoricoEstoque,
    RespostaErroAPI,
    ResultadoImportacaoEstoque,
)
from dataflow.adapters.ingestion.leitor_csv_estoque import (
    ArquivoEstoqueInvalido,
    ler_csv_estoque,
)
from dataflow.adapters.ingestion.processamento_importacao import LIMITE_ARQUIVO_BYTES
from dataflow.adapters.persistence.banco_dados import obter_sessao
from dataflow.adapters.persistence.repositorio_inventario import (
    consultar_alertas_estoque,
    consultar_detalhe_snapshot,
    consultar_historico_snapshots,
    consultar_resumo_estoque,
    substituir_snapshot_estoque,
)

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.put(
    "",
    response_model=ResultadoImportacaoEstoque,
    responses={
        413: {"model": RespostaErroAPI, "description": "O arquivo excede 10 MiB."},
        422: {"model": RespostaErroAPI, "description": "CSV vazio ou inválido."},
    },
)
async def substituir_inventario(
    arquivo: UploadFile = File(
        ...,
        description=(
            "CSV UTF-8 com o snapshot completo, até 10 MiB. Cabeçalho: product_id, product_name, "
            "category, quantity_available, reorder_point."
        ),
    ),
    sessao: Session = Depends(obter_sessao),
) -> ResultadoImportacaoEstoque:
    """Valida e substitui atomicamente todo o snapshot atual de estoque."""
    conteudo = await arquivo.read(LIMITE_ARQUIVO_BYTES + 1)
    if len(conteudo) > LIMITE_ARQUIVO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="O arquivo excede o limite de 10 MiB.",
        )

    try:
        posicoes = ler_csv_estoque(conteudo)
    except ArquivoEstoqueInvalido as erro:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": erro.code, "message": str(erro)},
        ) from erro

    resultado = await run_in_threadpool(
        substituir_snapshot_estoque,
        sessao,
        posicoes=posicoes,
    )
    return ResultadoImportacaoEstoque(
        products_imported=resultado.produtos_importados,
        low_stock_products=resultado.alertas - resultado.esgotados,
        out_of_stock_products=resultado.esgotados,
    )


@router.get(
    "/history",
    response_model=ListaHistoricoEstoque,
    responses={422: {"model": RespostaErroAPI, "description": "Paginação inválida."}},
)
def listar_historico_estoque(
    limit: int = Query(20, ge=1, le=100, description="Snapshots por página (máximo 100)."),
    offset: int = Query(0, ge=0, description="Quantidade de registros a ignorar."),
    sessao: Session = Depends(obter_sessao),
) -> ListaHistoricoEstoque:
    """Lista importações de estoque recentes com paginação."""
    return ListaHistoricoEstoque.model_validate(
        consultar_historico_snapshots(sessao, limite=limit, deslocamento=offset)
    )


@router.get(
    "/history/snapshots/{snapshot_id}",
    response_model=DetalheSnapshotEstoque,
    responses={
        404: {"model": RespostaErroAPI, "description": "Snapshot não encontrado."},
        422: {"model": RespostaErroAPI, "description": "Identificador inválido."},
    },
)
def consultar_snapshot_historico(
    snapshot_id: UUID,
    product_id: str | None = Query(
        None,
        min_length=1,
        description="Filtra a posição histórica por produto.",
    ),
    sessao: Session = Depends(obter_sessao),
) -> DetalheSnapshotEstoque:
    """Consulta a composição preservada de um snapshot específico."""
    detalhe = consultar_detalhe_snapshot(sessao, snapshot_id, product_id=product_id)
    if detalhe is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Snapshot não encontrado.",
        )
    return DetalheSnapshotEstoque.model_validate(detalhe)


@router.get(
    "/alerts",
    response_model=ListaAlertasEstoque,
    responses={422: {"model": RespostaErroAPI, "description": "Filtros inválidos."}},
)
def consultar_alertas(
    product_id: str | None = Query(
        None, min_length=1, description="Filtra por identificador do produto."
    ),
    category: str | None = Query(None, min_length=1, description="Filtra por categoria."),
    sessao: Session = Depends(obter_sessao),
) -> ListaAlertasEstoque:
    """Lista produtos com saldo menor ou igual ao limite mínimo configurado."""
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

    itens = consultar_alertas_estoque(
        sessao,
        identificador_produto=product_id.strip() if product_id is not None else None,
        categoria=category.strip() if category is not None else None,
    )
    snapshot_total, produtos_monitorados, atualizado_em = consultar_resumo_estoque(
        sessao,
        identificador_produto=product_id.strip() if product_id is not None else None,
        categoria=category.strip() if category is not None else None,
    )
    produtos_esgotados = sum(item["status"] == "OUT_OF_STOCK" for item in itens)
    return ListaAlertasEstoque(
        snapshot_available=snapshot_total > 0,
        products_monitored=produtos_monitorados,
        snapshot_updated_at=atualizado_em,
        total_alerts=len(itens),
        out_of_stock_products=produtos_esgotados,
        low_stock_products=len(itens) - produtos_esgotados,
        items=[ItemAlertaEstoque.model_validate(item) for item in itens],
    )
