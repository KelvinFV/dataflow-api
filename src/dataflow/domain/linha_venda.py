"""Core representation of a validated sales line."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class SalesLine:
    """A single validated product line belonging to a sales order."""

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
    def line_revenue(self) -> Decimal:
        """Return the line revenue without rounding away source precision."""
        return self.quantity * self.unit_price
