"""Regras de domínio para posição atual de estoque."""

from dataclasses import dataclass
from enum import StrEnum


class EstadoAlertaEstoque(StrEnum):
    """Estados usados na apresentação de alertas de estoque."""

    ESGOTADO = "OUT_OF_STOCK"
    ESTOQUE_BAIXO = "LOW_STOCK"


@dataclass(frozen=True, slots=True)
class PosicaoEstoque:
    """Saldo atual e limite de reposição de um produto."""

    product_id: str
    product_name: str
    category: str
    quantity_available: int
    reorder_point: int


def classificar_estoque(
    quantidade_disponivel: int, limite_minimo: int
) -> EstadoAlertaEstoque | None:
    """Classifica o estoque quando o saldo está no limite ou abaixo dele."""
    if quantidade_disponivel == 0:
        return EstadoAlertaEstoque.ESGOTADO
    if quantidade_disponivel <= limite_minimo:
        return EstadoAlertaEstoque.ESTOQUE_BAIXO
    return None
