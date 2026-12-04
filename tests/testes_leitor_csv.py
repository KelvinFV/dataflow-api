from decimal import Decimal
from pathlib import Path

import pytest

from dataflow.adapters.ingestion.leitor_csv_vendas import (
    SalesCsvError,
    ler_csv_vendas,
)

CABECALHO = "sale_id,order_id,occurred_at,product_id,product_name,category,quantity,unit_price\n"


def _linha(sale_id: str = "item-1", quantidade: str = "2", preco: str = "10.50") -> str:
    return (
        f"{sale_id},pedido-1,2026-11-01T10:00:00-03:00,produto-1,Café,Mercearia,"
        f"{quantidade},{preco}\n"
    )


def teste_le_csv_valido_e_preserva_valores_decimais() -> None:
    relatorio = ler_csv_vendas((CABECALHO + _linha()).encode())

    assert relatorio.rows_seen == 1
    assert relatorio.linhas_aceitas == 1
    assert relatorio.rejected_rows == 0
    assert relatorio.lines[0].quantity == Decimal("2")
    assert relatorio.lines[0].unit_price == Decimal("10.50")


def teste_rejeita_linha_invalida_sem_descartar_linhas_validas() -> None:
    conteudo = CABECALHO + _linha("item-bom") + _linha("item-ruim", "zero")

    relatorio = ler_csv_vendas(conteudo.encode())

    assert relatorio.rows_seen == 2
    assert relatorio.linhas_aceitas == 1
    assert relatorio.rejected_rows == 1
    assert relatorio.issues[0].code == "invalid_number"


def teste_rejeita_sale_id_duplicado_na_ocorrencia_posterior() -> None:
    relatorio = ler_csv_vendas((CABECALHO + _linha() + _linha()).encode())

    assert relatorio.linhas_aceitas == 1
    assert relatorio.rejected_rows == 1
    assert relatorio.issues[0].code == "duplicate_sale_id"


@pytest.mark.parametrize(
    ("conteudo", "codigo"),
    [
        (b"", "empty_file"),
        (b"\xff", "invalid_encoding"),
        (b"nome,outra\na,b\n", "invalid_header"),
        (b'sale_id,"coluna\n', "malformed_csv"),
    ],
)
def teste_rejeita_arquivo_estruturalmente_invalido(conteudo: bytes, codigo: str) -> None:
    with pytest.raises(SalesCsvError) as erro:
        ler_csv_vendas(conteudo)

    assert erro.value.code == codigo


def teste_fixture_profissional_tem_totais_conhecidos() -> None:
    caminho = Path(__file__).parents[1] / "exemplos" / "vendas_exemplo.csv"
    relatorio = ler_csv_vendas(caminho.read_bytes())

    assert relatorio.rows_seen == 60
    assert relatorio.linhas_aceitas == 60
    assert relatorio.rejected_rows == 0
    assert len({linha.order_id for linha in relatorio.lines}) == 20
    assert len({linha.product_id for linha in relatorio.lines}) == 15
    assert len({linha.category for linha in relatorio.lines}) == 6
    assert sum(
        (linha.quantity * linha.unit_price for linha in relatorio.lines), Decimal("0")
    ) == Decimal("3328.55")
