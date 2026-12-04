import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from dataflow.adapters.persistence.modelos import Base, ImportRun
from dataflow.interface_linha_comando import executar


@pytest.fixture
def preparar_banco_teste(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    import os

    url = os.environ.get("DATAFLOW_TEST_DATABASE_URL")
    if not url:
        pytest.fail("Defina DATAFLOW_TEST_DATABASE_URL para o banco isolado de testes.")
    if not url.rsplit("/", maxsplit=1)[-1].startswith("dataflow_test"):
        pytest.fail("Os testes só podem usar um banco cujo nome comece com dataflow_test.")

    mecanismo = create_engine(url)
    Base.metadata.create_all(mecanismo)
    conexao = mecanismo.connect()
    transacao = conexao.begin()

    def criar_sessao() -> Session:
        return Session(bind=conexao, join_transaction_mode="create_savepoint", expire_on_commit=False)

    monkeypatch.setattr("dataflow.interface_linha_comando.SessionLocal", criar_sessao)
    try:
        yield
    finally:
        transacao.rollback()
        conexao.close()
        Base.metadata.drop_all(mecanismo)
        mecanismo.dispose()


def _executar_importacao(monkeypatch: pytest.MonkeyPatch, arquivo: Path) -> None:
    monkeypatch.setattr(sys, "argv", ["dataflow", "importar", str(arquivo)])
    executar()


def teste_importa_arquivo_e_reconhece_reenvio_duplicado(
    preparar_banco_teste: None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    arquivo = tmp_path / "vendas.csv"
    arquivo.write_text(
        "sale_id,order_id,occurred_at,product_id,product_name,category,quantity,unit_price\n"
        "item-cli,pedido-cli,2026-11-01T10:00:00-03:00,prod-cli,Café,Mercearia,2,10.50\n",
        encoding="utf-8",
    )

    with pytest.raises(SystemExit) as primeira:
        _executar_importacao(monkeypatch, arquivo)
    assert primeira.value.code == 0
    assert "Estado: COMPLETED" in capsys.readouterr().out

    with pytest.raises(SystemExit) as reenvio:
        _executar_importacao(monkeypatch, arquivo)
    assert reenvio.value.code == 0
    assert "Duplicada: sim" in capsys.readouterr().out


def teste_importacao_parcial_retorna_codigo_de_saida_do_aviso(
    preparar_banco_teste: None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    arquivo = tmp_path / "parcial.csv"
    arquivo.write_text(
        "sale_id,order_id,occurred_at,product_id,product_name,category,quantity,unit_price\n"
        "item-cli,pedido-cli,2026-11-01T10:00:00-03:00,prod-cli,Café,Mercearia,zero,10.50\n",
        encoding="utf-8",
    )

    with pytest.raises(SystemExit) as saida:
        _executar_importacao(monkeypatch, arquivo)

    assert saida.value.code == 2
    assert "Estado: COMPLETED_WITH_ERRORS" in capsys.readouterr().out


def teste_arquivo_estruturalmente_invalido_retorna_codigo_de_falha(
    preparar_banco_teste: None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    arquivo = tmp_path / "invalido.csv"
    arquivo.write_text("coluna\nvalor\n", encoding="utf-8")

    with pytest.raises(SystemExit) as saida:
        _executar_importacao(monkeypatch, arquivo)

    assert saida.value.code == 1
    assert "Estado: FAILED" in capsys.readouterr().out


def teste_rejeita_arquivo_acima_do_limite_sem_persistir(
    preparar_banco_teste: None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    arquivo = tmp_path / "grande.csv"
    arquivo.write_bytes(b"x" * (10 * 1024 * 1024 + 1))

    with pytest.raises(SystemExit) as saida:
        _executar_importacao(monkeypatch, arquivo)

    assert saida.value.code == 1
    assert "limite de 10 MiB" in capsys.readouterr().err
