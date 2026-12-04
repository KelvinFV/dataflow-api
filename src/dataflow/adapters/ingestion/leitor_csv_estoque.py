"""Leitura e validação integral de snapshots de estoque em CSV."""

import csv
import io

from dataflow.domain.estoque import PosicaoEstoque

CAMPOS_OBRIGATORIOS = (
    "product_id",
    "product_name",
    "category",
    "quantity_available",
    "reorder_point",
)
LIMITES_TAMANHO = {"product_id": 128, "product_name": 255, "category": 255}


class ArquivoEstoqueInvalido(ValueError):
    """Erro que impede a importação atômica de um CSV de estoque."""

    def __init__(self, codigo: str, mensagem: str) -> None:
        super().__init__(mensagem)
        self.code = codigo


def _validar_texto(valor: str, campo: str, numero_linha: int) -> str:
    texto = valor.strip()
    if not texto:
        raise ArquivoEstoqueInvalido(
            "empty_required_field",
            f"A linha {numero_linha} não informa o campo obrigatório {campo}.",
        )
    if len(texto) > LIMITES_TAMANHO[campo]:
        raise ArquivoEstoqueInvalido(
            "field_too_long",
            f"O campo {campo} excede o limite de {LIMITES_TAMANHO[campo]} caracteres "
            f"na linha {numero_linha}.",
        )
    return texto


def _validar_inteiro_nao_negativo(valor: str, campo: str, numero_linha: int) -> int:
    texto = valor.strip()
    if not texto or any(caractere < "0" or caractere > "9" for caractere in texto):
        raise ArquivoEstoqueInvalido(
            "invalid_integer",
            f"O campo {campo} deve ser um inteiro maior ou igual a zero na linha {numero_linha}.",
        )
    return int(texto)


def ler_csv_estoque(conteudo: bytes) -> tuple[PosicaoEstoque, ...]:
    """Valida todas as linhas e retorna o snapshot completo do estoque."""
    try:
        texto = conteudo.decode("utf-8-sig")
    except UnicodeDecodeError as erro:
        raise ArquivoEstoqueInvalido(
            "invalid_encoding", "O arquivo deve usar codificação UTF-8."
        ) from erro

    leitor = csv.reader(io.StringIO(texto, newline=""), strict=True)
    try:
        cabecalho_original = next(leitor)
    except StopIteration as erro:
        raise ArquivoEstoqueInvalido("empty_file", "O arquivo CSV de estoque está vazio.") from erro
    except csv.Error as erro:
        raise ArquivoEstoqueInvalido(
            "malformed_csv", "Não foi possível ler o cabeçalho do CSV."
        ) from erro

    cabecalho = [campo.strip() for campo in cabecalho_original]
    if len(cabecalho) != len(set(cabecalho)):
        raise ArquivoEstoqueInvalido("duplicate_column", "O cabeçalho contém colunas duplicadas.")
    ausentes = sorted(set(CAMPOS_OBRIGATORIOS) - set(cabecalho))
    desconhecidos = sorted(set(cabecalho) - set(CAMPOS_OBRIGATORIOS))
    if ausentes or desconhecidos:
        detalhes = []
        if ausentes:
            detalhes.append(f"colunas obrigatórias ausentes: {', '.join(ausentes)}")
        if desconhecidos:
            detalhes.append(f"colunas desconhecidas: {', '.join(desconhecidos)}")
        raise ArquivoEstoqueInvalido(
            "invalid_header", "Cabeçalho inválido; " + "; ".join(detalhes) + "."
        )

    posicoes: list[PosicaoEstoque] = []
    identificadores: set[str] = set()
    try:
        for numero_linha, valores in enumerate(leitor, start=2):
            if not valores or all(not valor.strip() for valor in valores):
                continue
            if len(valores) != len(cabecalho):
                raise ArquivoEstoqueInvalido(
                    "invalid_column_count",
                    f"A linha {numero_linha} possui quantidade de colunas diferente do cabeçalho.",
                )
            registro = dict(zip(cabecalho, valores, strict=True))
            product_id = _validar_texto(registro["product_id"], "product_id", numero_linha)
            if product_id in identificadores:
                raise ArquivoEstoqueInvalido(
                    "duplicate_product_id",
                    f"O produto {product_id} aparece mais de uma vez no snapshot "
                    f"(linha {numero_linha}).",
                )
            identificadores.add(product_id)
            posicoes.append(
                PosicaoEstoque(
                    product_id=product_id,
                    product_name=_validar_texto(
                        registro["product_name"], "product_name", numero_linha
                    ),
                    category=_validar_texto(registro["category"], "category", numero_linha),
                    quantity_available=_validar_inteiro_nao_negativo(
                        registro["quantity_available"], "quantity_available", numero_linha
                    ),
                    reorder_point=_validar_inteiro_nao_negativo(
                        registro["reorder_point"], "reorder_point", numero_linha
                    ),
                )
            )
    except csv.Error as erro:
        raise ArquivoEstoqueInvalido(
            "malformed_csv", "O conteúdo do CSV está malformado."
        ) from erro

    if not posicoes:
        raise ArquivoEstoqueInvalido("empty_inventory", "O CSV deve conter ao menos um produto.")
    return tuple(posicoes)
