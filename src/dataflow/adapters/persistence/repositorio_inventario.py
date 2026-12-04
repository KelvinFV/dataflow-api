"""Persistência do snapshot atual e consulta de alertas de estoque."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from dataflow.adapters.persistence.modelos import InventarioProduto
from dataflow.domain.estoque import PosicaoEstoque, classificar_estoque


@dataclass(frozen=True, slots=True)
class ResultadoImportacaoEstoque:
    """Contagens calculadas após substituir o snapshot de estoque."""

    produtos_importados: int
    alertas: int
    esgotados: int


def substituir_snapshot_estoque(
    sessao: Session, posicoes: tuple[PosicaoEstoque, ...]
) -> ResultadoImportacaoEstoque:
    """Substitui todos os saldos em uma única transação."""
    sessao.execute(delete(InventarioProduto))
    sessao.add_all(
        InventarioProduto(
            product_id=posicao.product_id,
            product_name=posicao.product_name,
            category=posicao.category,
            quantity_available=posicao.quantity_available,
            reorder_point=posicao.reorder_point,
        )
        for posicao in posicoes
    )

    try:
        sessao.commit()
    except Exception:
        sessao.rollback()
        raise

    estados = [
        classificar_estoque(posicao.quantity_available, posicao.reorder_point)
        for posicao in posicoes
    ]
    return ResultadoImportacaoEstoque(
        produtos_importados=len(posicoes),
        alertas=sum(estado is not None for estado in estados),
        esgotados=sum(estado is not None and estado.value == "OUT_OF_STOCK" for estado in estados),
    )


def consultar_alertas_estoque(
    sessao: Session,
    *,
    identificador_produto: str | None = None,
    categoria: str | None = None,
) -> list[dict[str, object]]:
    """Retorna saldos no limite ou abaixo dele, com os filtros dimensionais."""
    consulta = select(InventarioProduto).where(
        InventarioProduto.quantity_available <= InventarioProduto.reorder_point
    )
    if identificador_produto is not None:
        consulta = consulta.where(InventarioProduto.product_id == identificador_produto)
    if categoria is not None:
        consulta = consulta.where(InventarioProduto.category == categoria)
    consulta = consulta.order_by(
        InventarioProduto.quantity_available.asc(), InventarioProduto.product_id.asc()
    )

    itens = sessao.scalars(consulta).all()
    return [
        {
            "product_id": item.product_id,
            "product_name": item.product_name,
            "category": item.category,
            "quantity_available": item.quantity_available,
            "reorder_point": item.reorder_point,
            "status": classificar_estoque(item.quantity_available, item.reorder_point).value,
            "updated_at": item.updated_at,
        }
        for item in itens
    ]


def consultar_resumo_estoque(
    sessao: Session,
    *,
    identificador_produto: str | None = None,
    categoria: str | None = None,
) -> tuple[int, int, datetime | None]:
    """Retorna a quantidade monitorada e a atualização mais recente."""
    consulta = select(
        func.count(InventarioProduto.product_id), func.max(InventarioProduto.updated_at)
    ).select_from(InventarioProduto)
    if identificador_produto is not None:
        consulta = consulta.where(InventarioProduto.product_id == identificador_produto)
    if categoria is not None:
        consulta = consulta.where(InventarioProduto.category == categoria)
    quantidade, atualizado_em = sessao.execute(consulta).one()
    total_snapshot = sessao.scalar(select(func.count(InventarioProduto.product_id))) or 0
    return total_snapshot, quantidade, atualizado_em
