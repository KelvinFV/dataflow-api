import pytest

from dataflow.adapters.ingestion.leitor_csv_estoque import ArquivoEstoqueInvalido, ler_csv_estoque
from dataflow.domain.estoque import EstadoAlertaEstoque, classificar_estoque


def teste_classifica_saldo_esgotado_baixo_e_regular() -> None:
    assert classificar_estoque(0, 5) is EstadoAlertaEstoque.ESGOTADO
    assert classificar_estoque(5, 5) is EstadoAlertaEstoque.ESTOQUE_BAIXO
    assert classificar_estoque(6, 5) is None


def teste_le_csv_com_bom_e_zeros_a_esquerda() -> None:
    conteudo = (
        "\ufeffproduct_id,product_name,category,quantity_available,reorder_point\n"
        "p-1,Café,Mercearia,007,010\n"
    ).encode()

    posicoes = ler_csv_estoque(conteudo)

    assert len(posicoes) == 1
    assert (posicoes[0].quantity_available, posicoes[0].reorder_point) == (7, 10)


@pytest.mark.parametrize(
    "linha,codigo",
    [
        ("p-1,Café,Mercearia,-1,5", "invalid_integer"),
        ("p-1,Café,Mercearia,1.5,5", "invalid_integer"),
        ("p-1,Café,Mercearia,+1,5", "invalid_integer"),
    ],
)
def teste_rejeita_saldos_que_nao_sao_inteiros_nao_negativos(linha: str, codigo: str) -> None:
    conteudo = (
        "product_id,product_name,category,quantity_available,reorder_point\n" + linha + "\n"
    ).encode()

    with pytest.raises(ArquivoEstoqueInvalido) as erro:
        ler_csv_estoque(conteudo)

    assert erro.value.code == codigo


def teste_rejeita_produtos_duplicados_no_mesmo_snapshot() -> None:
    conteudo = (
        "product_id,product_name,category,quantity_available,reorder_point\n"
        "p-1,Café,Mercearia,1,5\n"
        "p-1,Café especial,Mercearia,2,5\n"
    ).encode()

    with pytest.raises(ArquivoEstoqueInvalido) as erro:
        ler_csv_estoque(conteudo)

    assert erro.value.code == "duplicate_product_id"
