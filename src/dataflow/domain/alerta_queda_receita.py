"""Regra de negócio determinística para alertas de queda de receita."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


@dataclass(frozen=True, slots=True)
class ResultadoAlertaReceita:
    """Resultado da comparação de receita entre dois períodos equivalentes."""

    queda_percentual: Decimal | None
    alerta_acionado: bool


def avaliar_queda_receita(
    *,
    receita_atual: Decimal,
    receita_anterior: Decimal,
    limite_percentual: Decimal,
) -> ResultadoAlertaReceita:
    """Avalia queda percentual sem arredondar o valor usado na decisão."""
    if receita_anterior <= 0:
        return ResultadoAlertaReceita(queda_percentual=None, alerta_acionado=False)
    if receita_atual >= receita_anterior:
        return ResultadoAlertaReceita(
            queda_percentual=Decimal("0.00"), alerta_acionado=False
        )

    queda_exata = (receita_anterior - receita_atual) * Decimal("100") / receita_anterior
    queda_apresentada = queda_exata.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return ResultadoAlertaReceita(
        queda_percentual=queda_apresentada,
        alerta_acionado=queda_exata >= limite_percentual,
    )
