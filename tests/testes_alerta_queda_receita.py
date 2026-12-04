from decimal import Decimal

from dataflow.domain.alerta_queda_receita import avaliar_queda_receita


def teste_aciona_alerta_quando_queda_atinge_o_limite() -> None:
    resultado = avaliar_queda_receita(
        receita_atual=Decimal("80"),
        receita_anterior=Decimal("100"),
        limite_percentual=Decimal("20"),
    )

    assert resultado.queda_percentual == Decimal("20.00")
    assert resultado.alerta_acionado is True


def teste_nao_aciona_alerta_quando_queda_fica_abaixo_do_limite() -> None:
    resultado = avaliar_queda_receita(
        receita_atual=Decimal("80.01"),
        receita_anterior=Decimal("100"),
        limite_percentual=Decimal("20"),
    )

    assert resultado.queda_percentual == Decimal("19.99")
    assert resultado.alerta_acionado is False


def teste_nao_calcula_percentual_quando_periodo_anterior_nao_tem_receita() -> None:
    resultado = avaliar_queda_receita(
        receita_atual=Decimal("0"),
        receita_anterior=Decimal("0"),
        limite_percentual=Decimal("20"),
    )

    assert resultado.queda_percentual is None
    assert resultado.alerta_acionado is False


def teste_queda_total_de_receita_corresponde_a_cem_por_cento() -> None:
    resultado = avaliar_queda_receita(
        receita_atual=Decimal("0"),
        receita_anterior=Decimal("12.50"),
        limite_percentual=Decimal("20"),
    )

    assert resultado.queda_percentual == Decimal("100.00")
    assert resultado.alerta_acionado is True


def teste_crescimento_nao_gera_queda() -> None:
    resultado = avaliar_queda_receita(
        receita_atual=Decimal("120"),
        receita_anterior=Decimal("100"),
        limite_percentual=Decimal("20"),
    )

    assert resultado.queda_percentual == Decimal("0.00")
    assert resultado.alerta_acionado is False
