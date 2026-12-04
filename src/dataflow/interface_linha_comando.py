"""Interface de linha de comando para importar arquivos de vendas."""

import argparse
import sys
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

from dataflow.adapters.ingestion.processamento_importacao import (
    LIMITE_ARQUIVO_BYTES,
    processar_e_persistir_csv,
)
from dataflow.adapters.persistence.banco_dados import SessionLocal
from dataflow.infrastructure.logging import configurar_logging


def _criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dataflow",
        description="Importa arquivos CSV de vendas para o DataFlow.",
    )
    comandos = parser.add_subparsers(dest="comando", required=True)
    importar = comandos.add_parser("importar", help="Importa e valida um arquivo CSV.")
    importar.add_argument("arquivo", type=Path, help="Caminho para o arquivo CSV de vendas.")
    return parser


def _imprimir_erros(erros: list[dict[str, object]]) -> None:
    if not erros:
        return
    print("Erros encontrados:")
    for erro in erros:
        linha = erro.get("row_number")
        campo = erro.get("field")
        local = f"linha {linha}" if linha is not None else "arquivo"
        if campo:
            local += f", campo {campo}"
        print(f"- {local}: {erro.get('message', 'Erro de validação.')}")


def executar() -> None:
    """Executa o comando solicitado e termina com o código de saída correspondente."""
    configurar_logging()
    argumentos = _criar_parser().parse_args()
    arquivo: Path = argumentos.arquivo

    try:
        if arquivo.stat().st_size > LIMITE_ARQUIVO_BYTES:
            print("Erro: o arquivo excede o limite de 10 MiB.", file=sys.stderr)
            raise SystemExit(1)
        with arquivo.open("rb") as fluxo:
            conteudo = fluxo.read(LIMITE_ARQUIVO_BYTES + 1)
    except OSError:
        print(f"Erro: não foi possível ler o arquivo '{arquivo}'.", file=sys.stderr)
        raise SystemExit(1) from None

    if len(conteudo) > LIMITE_ARQUIVO_BYTES:
        print("Erro: o arquivo excede o limite de 10 MiB.", file=sys.stderr)
        raise SystemExit(1)

    try:
        with SessionLocal() as sessao:
            resultado = processar_e_persistir_csv(
                sessao,
                content=conteudo,
                filename=arquivo.name,
            )
    except SQLAlchemyError:
        print("Erro: não foi possível processar o arquivo no banco de dados.", file=sys.stderr)
        raise SystemExit(1) from None

    execucao = resultado.run
    print(f"Importação: {execucao.id}")
    print(f"Arquivo: {execucao.filename}")
    print(f"Estado: {execucao.status}")
    print(f"Linhas lidas: {execucao.rows_seen}")
    print(f"Linhas aceitas: {execucao.accepted_rows}")
    print(f"Linhas rejeitadas: {execucao.rejected_rows}")
    print(f"Duplicada: {'sim' if resultado.duplicate else 'não'}")
    _imprimir_erros(execucao.errors)

    if resultado.duplicate:
        raise SystemExit(0)
    if execucao.status == "COMPLETED_WITH_ERRORS":
        raise SystemExit(2)
    raise SystemExit(1 if execucao.status == "FAILED" else 0)


if __name__ == "__main__":
    executar()
