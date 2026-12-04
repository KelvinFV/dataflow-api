"""Representação central de uma linha de venda validada."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class SalesLine:
    """Uma linha de produto validada que pertence a um pedido de venda."""

    row_number: int
    sale_id: str
    order_id: str
    occurred_at: datetime
    product_id: str
    product_name: str
    category: str
    quantity: Decimal
    unit_price: Decimal

    @property
    def receita_linha(self) -> Decimal:
        """Calcula a receita da linha sem descartar a precisão de origem."""
        return self.quantity * self.unit_price
