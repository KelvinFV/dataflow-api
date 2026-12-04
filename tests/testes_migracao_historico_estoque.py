import importlib.util
import os
from pathlib import Path
from uuid import uuid4

import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine


def teste_migracao_preserva_saldo_atual_e_cria_snapshot_inicial(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = os.environ.get("DATAFLOW_TEST_DATABASE_URL")
    if not url or not url.rsplit("/", maxsplit=1)[-1].startswith("dataflow_test"):
        pytest.fail("Defina DATAFLOW_TEST_DATABASE_URL para o banco isolado de testes.")

    caminho = (
        Path(__file__).parents[1]
        / "migrations"
        / "versions"
        / "0003_historico_estoque.py"
    )
    especificacao = importlib.util.spec_from_file_location("migracao_historico", caminho)
    assert especificacao and especificacao.loader
    migracao = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(migracao)

    mecanismo = create_engine(url)
    conexao = mecanismo.connect()
    transacao = conexao.begin()
    esquema = f"teste_{uuid4().hex}"
    try:
        conexao.exec_driver_sql(f'CREATE SCHEMA "{esquema}"')
        conexao.exec_driver_sql(f'SET LOCAL search_path TO "{esquema}"')
        conexao.exec_driver_sql(
            """
            CREATE TABLE inventory_items (
                product_id VARCHAR(128) PRIMARY KEY,
                product_name VARCHAR(255) NOT NULL,
                category VARCHAR(255) NOT NULL,
                quantity_available INTEGER NOT NULL,
                reorder_point INTEGER NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL
            )
            """
        )
        conexao.execute(
            sa.text(
                "INSERT INTO inventory_items VALUES "
                "('p-1', 'Café', 'Mercearia', 0, 3, '2026-12-01T10:00:00-03:00'), "
                "('p-2', 'Chá', 'Bebidas', 2, 4, '2026-12-02T10:00:00-03:00'), "
                "('p-3', 'Mel', 'Mercearia', 8, 4, '2026-12-03T10:00:00-03:00')"
            )
        )

        operacoes = Operations(MigrationContext.configure(conexao))
        monkeypatch.setattr(migracao, "op", operacoes)
        migracao.upgrade()

        resumo = conexao.execute(
            sa.text(
                "SELECT products_total, low_stock_products, out_of_stock_products "
                "FROM inventory_snapshots"
            )
        ).one()
        itens = conexao.execute(
            sa.text(
                "SELECT product_id, quantity_available "
                "FROM inventory_snapshot_items ORDER BY product_id"
            )
        ).all()
        assert tuple(resumo) == (3, 1, 1)
        assert [(item.product_id, item.quantity_available) for item in itens] == [
            ("p-1", 0),
            ("p-2", 2),
            ("p-3", 8),
        ]

        migracao.downgrade()
        assert conexao.scalar(sa.text("SELECT count(*) FROM inventory_items")) == 3
        assert not sa.inspect(conexao).has_table("inventory_snapshots")
    finally:
        transacao.rollback()
        conexao.close()
        mecanismo.dispose()
