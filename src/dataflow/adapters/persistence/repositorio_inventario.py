"""Persistência do snapshot atual e consulta de alertas de estoque."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from dataflow.adapters.persistence.modelos import (
    InventarioProduto,
    ItemSnapshotInventario,
    SnapshotInventario,
)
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
    estados = [
        classificar_estoque(posicao.quantity_available, posicao.reorder_point)
        for posicao in posicoes
    ]
    snapshot = SnapshotInventario(
        products_total=len(posicoes),
        low_stock_products=sum(
            estado is not None and estado.value == "LOW_STOCK" for estado in estados
        ),
        out_of_stock_products=sum(
            estado is not None and estado.value == "OUT_OF_STOCK" for estado in estados
        ),
        items=[
            ItemSnapshotInventario(
                product_id=posicao.product_id,
                product_name=posicao.product_name,
                category=posicao.category,
                quantity_available=posicao.quantity_available,
                reorder_point=posicao.reorder_point,
            )
            for posicao in posicoes
        ],
    )
    sessao.add(snapshot)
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

    return ResultadoImportacaoEstoque(
        produtos_importados=len(posicoes),
        alertas=sum(estado is not None for estado in estados),
        esgotados=sum(estado is not None and estado.value == "OUT_OF_STOCK" for estado in estados),
    )


def consultar_historico_snapshots(
    sessao: Session, *, limite: int, deslocamento: int
) -> dict[str, object]:
    """Lista snapshots recentes com paginação e totais globais."""
    total = sessao.scalar(select(func.count()).select_from(SnapshotInventario)) or 0
    itens = sessao.scalars(
        select(SnapshotInventario)
        .order_by(SnapshotInventario.imported_at.desc(), SnapshotInventario.id.desc())
        .limit(limite)
        .offset(deslocamento)
    ).all()
    return {
        "items": [
            {
                "id": item.id,
                "imported_at": item.imported_at,
                "products_total": item.products_total,
                "low_stock_products": item.low_stock_products,
                "out_of_stock_products": item.out_of_stock_products,
            }
            for item in itens
        ],
        "total": total,
        "limit": limite,
        "offset": deslocamento,
    }


def consultar_detalhe_snapshot(
    sessao: Session, identificador: UUID, *, product_id: str | None = None
) -> dict[str, object] | None:
    """Consulta um snapshot e suas posições, opcionalmente filtradas por produto."""
    snapshot = sessao.get(SnapshotInventario, identificador)
    if snapshot is None:
        return None

    consulta = select(ItemSnapshotInventario).where(
        ItemSnapshotInventario.snapshot_id == snapshot.id
    )
    contagem = select(func.count()).select_from(ItemSnapshotInventario).where(
        ItemSnapshotInventario.snapshot_id == snapshot.id
    )
    if product_id is not None:
        consulta = consulta.where(ItemSnapshotInventario.product_id == product_id)
        contagem = contagem.where(ItemSnapshotInventario.product_id == product_id)
    itens = sessao.scalars(consulta.order_by(ItemSnapshotInventario.product_id)).all()
    return {
        "id": snapshot.id,
        "imported_at": snapshot.imported_at,
        "products_total": snapshot.products_total,
        "low_stock_products": snapshot.low_stock_products,
        "out_of_stock_products": snapshot.out_of_stock_products,
        "total_items": sessao.scalar(contagem) or 0,
        "items": [
            {
                "product_id": item.product_id,
                "product_name": item.product_name,
                "category": item.category,
                "quantity_available": item.quantity_available,
                "reorder_point": item.reorder_point,
                "status": (
                    classificar_estoque(item.quantity_available, item.reorder_point).value
                    if classificar_estoque(item.quantity_available, item.reorder_point) is not None
                    else "IN_STOCK"
                ),
            }
            for item in itens
        ],
    }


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
