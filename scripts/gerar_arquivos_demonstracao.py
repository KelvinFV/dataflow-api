"""Gera amostras determinísticas de vendas e posição de estoque."""

import csv
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

PASTA_EXEMPLOS = Path(__file__).resolve().parents[1] / "exemplos"
CATEGORIAS = (
    "Mercearia",
    "Bebidas",
    "Casa",
    "Acessórios",
    "Presentes",
    "Papelaria",
    "Beleza",
    "Livros",
    "Pet",
    "Jardinagem",
)
NOMES_PRODUTOS = (
    (
        "Café especial",
        "Chocolate 70% cacau",
        "Chá de folhas",
        "Biscoito artesanal",
        "Mel silvestre",
    ),
    ("Suco integral", "Café em cápsulas", "Chá gelado", "Xarope de baunilha", "Água com gás"),
    (
        "Caneca de cerâmica",
        "Pote hermético",
        "Jarra de vidro",
        "Bandeja de madeira",
        "Vela aromática",
    ),
    ("Filtro de papel", "Infusor de inox", "Colher medidora", "Moedor manual", "Garrafa térmica"),
    (
        "Caixa para presente",
        "Sacola reutilizável",
        "Cartão comemorativo",
        "Kit degustação",
        "Laço decorativo",
    ),
    (
        "Caderno pautado",
        "Caneta esferográfica",
        "Marcador de texto",
        "Bloco adesivo",
        "Estojo compacto",
    ),
    (
        "Sabonete vegetal",
        "Creme hidratante",
        "Óleo corporal",
        "Escova de bambu",
        "Máscara facial",
    ),
    (
        "Contos brasileiros",
        "Guia de jardinagem",
        "Receitas de família",
        "Introdução ao café",
        "Caderno de viagens",
    ),
    (
        "Brinquedo para gatos",
        "Petisco natural",
        "Guia retrátil",
        "Pote para ração",
        "Manta para pets",
    ),
    (
        "Vaso de cerâmica",
        "Kit de sementes",
        "Pá de jardinagem",
        "Regador compacto",
        "Luvas de cultivo",
    ),
)


def _criar_catalogo() -> list[dict[str, str | int | Decimal]]:
    produtos = []
    for indice, (categoria, nomes) in enumerate(zip(CATEGORIAS, NOMES_PRODUTOS, strict=True)):
        for posicao, nome in enumerate(nomes, start=1):
            numero = indice * len(nomes) + posicao
            limite = 5 + numero % 6
            if numero <= 10:
                disponivel = 0 if numero in {2, 5, 9} else max(0, limite - (1 + numero % 3))
            elif numero in {13, 27, 42}:
                disponivel = limite
            else:
                disponivel = limite + 2 + numero % 8

            produtos.append(
                {
                    "product_id": f"SKU-AMPLIADO-{numero:03}",
                    "product_name": nome,
                    "category": categoria,
                    "unit_price": Decimal("9.90") + Decimal(numero) * Decimal("1.25"),
                    "quantity_available": disponivel,
                    "reorder_point": limite,
                }
            )
    return produtos


def _gerar_csv_vendas(produtos: list[dict[str, str | int | Decimal]]) -> Decimal:
    caminho = PASTA_EXEMPLOS / "vendas_exemplo_ampliado.csv"
    colunas = (
        "sale_id",
        "order_id",
        "occurred_at",
        "product_id",
        "product_name",
        "category",
        "quantity",
        "unit_price",
    )
    receita_total = Decimal("0")
    fuso = timezone(timedelta(hours=-3))

    with caminho.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=colunas)
        escritor.writeheader()
        for numero_pedido in range(1, 51):
            indice_pedido = numero_pedido - 1
            dia = 1 + indice_pedido * 4 // 50
            pedido_no_dia = sum(
                1 for anterior in range(indice_pedido) if 1 + anterior * 4 // 50 == dia
            )
            inicio = datetime(2026, 12, dia, 9, 0, tzinfo=fuso) + timedelta(
                minutes=30 * pedido_no_dia
            )
            for indice_item in range(4):
                indice_produto = (indice_pedido * 4 + indice_item) % len(produtos)
                produto = produtos[indice_produto]
                quantidade = 1 + (numero_pedido + indice_produto + indice_item) % 4
                valor_unitario = produto["unit_price"]
                receita_total += quantidade * valor_unitario
                escritor.writerow(
                    {
                        "sale_id": f"VEN-AMPLIADA-{numero_pedido:03}-{indice_item + 1:02}",
                        "order_id": f"PED-AMPLIADO-{numero_pedido:03}",
                        "occurred_at": (inicio + timedelta(minutes=5 * indice_item)).isoformat(),
                        "product_id": produto["product_id"],
                        "product_name": produto["product_name"],
                        "category": produto["category"],
                        "quantity": quantidade,
                        "unit_price": f"{valor_unitario:.2f}",
                    }
                )
    return receita_total


def _gerar_csv_estoque(produtos: list[dict[str, str | int | Decimal]]) -> int:
    caminho = PASTA_EXEMPLOS / "estoque_exemplo.csv"
    colunas = ("product_id", "product_name", "category", "quantity_available", "reorder_point")

    with caminho.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=colunas)
        escritor.writeheader()
        for produto in produtos:
            escritor.writerow({coluna: produto[coluna] for coluna in colunas})

    return sum(produto["quantity_available"] <= produto["reorder_point"] for produto in produtos)


def gerar_arquivos_demonstracao() -> None:
    """Gera as amostras ampliadas sem alterar o CSV original de vendas."""
    produtos = _criar_catalogo()
    receita = _gerar_csv_vendas(produtos)
    alertas = _gerar_csv_estoque(produtos)
    print(f"Produtos gerados: {len(produtos)}")
    print("Vendas geradas: 200 linhas em 50 pedidos, entre 2026-12-01 e 2026-12-04")
    print(f"Receita do arquivo ampliado: R$ {receita:.2f}")
    print(f"Produtos no limite ou abaixo dele: {alertas}")


if __name__ == "__main__":
    gerar_arquivos_demonstracao()
