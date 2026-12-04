import os
from collections.abc import Iterator
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from dataflow.adapters.persistence.banco_dados import obter_sessao
from dataflow.adapters.persistence.modelos import Base, ImportedSalesLine, ImportRun
from dataflow.main import app


@pytest.fixture
def cliente_com_vendas() -> Iterator[TestClient]:
    url = os.environ.get("DATAFLOW_TEST_DATABASE_URL")
    if not url:
        pytest.fail("Defina DATAFLOW_TEST_DATABASE_URL para o banco isolado de testes.")
    if not url.rsplit("/", maxsplit=1)[-1].startswith("dataflow_test"):
        pytest.fail("Os testes só podem usar um banco cujo nome comece com dataflow_test.")

    mecanismo = create_engine(url)
    Base.metadata.create_all(mecanismo)
    conexao = mecanismo.connect()
    transacao = conexao.begin()
    sessao = Session(bind=conexao, join_transaction_mode="create_savepoint", expire_on_commit=False)
    execucao = ImportRun(
        content_sha256=uuid4().hex + uuid4().hex,
        filename="vendas_teste.csv",
        status="COMPLETED",
        rows_seen=4,
        accepted_rows=4,
        rejected_rows=0,
        errors=[],
        completed_at=datetime.fromisoformat("2026-11-04T12:00:00+00:00"),
    )
    sessao.add(execucao)
    sessao.flush()
    linhas = [
        (
            "item-fora",
            "pedido-fora",
            "2026-11-01T00:30:00+00:00",
            "cafe",
            "Café",
            "Mercearia",
            "10",
            "10",
        ),
        (
            "item-1",
            "pedido-a",
            "2026-11-01T00:00:00-03:00",
            "cafe",
            "Café",
            "Mercearia",
            "2",
            "10",
        ),
        (
            "item-2",
            "pedido-a",
            "2026-11-01T23:00:00-03:00",
            "cafe",
            "Café",
            "Mercearia",
            "3",
            "10",
        ),
        (
            "item-3",
            "pedido-b",
            "2026-11-02T00:00:00-03:00",
            "filtro",
            "Filtro",
            "Acessórios",
            "1",
            "7",
        ),
    ]
    sessao.add_all(
        ImportedSalesLine(
            import_id=execucao.id,
            row_number=indice,
            sale_id=sale_id,
            order_id=order_id,
            occurred_at=datetime.fromisoformat(ocorrido_em),
            product_id=product_id,
            product_name=product_name,
            category=categoria,
            quantity=Decimal(quantidade),
            unit_price=Decimal(preco),
        )
        for indice, (
            sale_id,
            order_id,
            ocorrido_em,
            product_id,
            product_name,
            categoria,
            quantidade,
            preco,
        ) in enumerate(linhas, start=1)
    )
    sessao.flush()

    def substituir_sessao() -> Iterator[Session]:
        yield sessao

    app.dependency_overrides[obter_sessao] = substituir_sessao
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        sessao.close()
        transacao.rollback()
        conexao.close()
        Base.metadata.drop_all(mecanismo)
        mecanismo.dispose()


def teste_retorna_resumo_e_agrupamentos_com_datas_locais_inclusivas(
    cliente_com_vendas: TestClient,
) -> None:
    resposta = cliente_com_vendas.get(
        "/api/v1/metrics",
        params={"start_date": "2026-11-01", "end_date": "2026-11-02"},
    )

    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados["time_zone"] == "America/Sao_Paulo"
    assert Decimal(str(dados["summary"]["revenue"])) == Decimal("57")
    assert dados["summary"]["distinct_orders"] == 2
    assert Decimal(str(dados["summary"]["average_order_value"])) == Decimal("28.5")
    assert Decimal(str(dados["summary"]["total_quantity"])) == Decimal("6")
    assert [dia["date"] for dia in dados["daily_evolution"]] == [
        "2026-11-01",
        "2026-11-02",
    ]
    assert dados["daily_evolution"][0]["distinct_orders"] == 1
    assert dados["by_product"][0]["product_id"] == "cafe"
    assert Decimal(str(dados["by_product"][0]["revenue"])) == Decimal("50")
    assert dados["by_category"][0]["category"] == "Mercearia"
    assert Decimal(str(dados["by_category"][0]["quantity"])) == Decimal("5")


@pytest.mark.parametrize(
    ("filtros", "receita", "pedidos", "produto", "categoria"),
    [
        ({"product_id": "cafe"}, "50", 1, "cafe", "Mercearia"),
        ({"category": "Acessórios"}, "7", 1, "filtro", "Acessórios"),
        ({"product_id": "cafe", "category": "Mercearia"}, "50", 1, "cafe", "Mercearia"),
    ],
)
def teste_filtros_dimensionais_aplicam_se_a_toda_a_resposta(
    cliente_com_vendas: TestClient,
    filtros: dict[str, str],
    receita: str,
    pedidos: int,
    produto: str,
    categoria: str,
) -> None:
    resposta = cliente_com_vendas.get(
        "/api/v1/metrics",
        params={"start_date": "2026-11-01", "end_date": "2026-11-02", **filtros},
    )

    dados = resposta.json()
    assert resposta.status_code == 200
    assert Decimal(str(dados["summary"]["revenue"])) == Decimal(receita)
    assert dados["summary"]["distinct_orders"] == pedidos
    assert {linha["product_id"] for linha in dados["by_product"]} == {produto}
    assert {linha["category"] for linha in dados["by_category"]} == {categoria}


def teste_periodo_sem_vendas_retorna_zeros_e_listas_vazias(
    cliente_com_vendas: TestClient,
) -> None:
    resposta = cliente_com_vendas.get(
        "/api/v1/metrics",
        params={"start_date": "2026-11-03", "end_date": "2026-11-03"},
    )

    dados = resposta.json()
    assert resposta.status_code == 200
    assert dados["summary"] == {
        "revenue": "0",
        "distinct_orders": 0,
        "average_order_value": None,
        "total_quantity": "0",
    }
    assert dados["daily_evolution"] == []
    assert dados["by_product"] == []
    assert dados["by_category"] == []


def teste_rejeita_periodo_invertido_e_filtro_vazio(
    cliente_com_vendas: TestClient,
) -> None:
    periodo = cliente_com_vendas.get(
        "/api/v1/metrics",
        params={"start_date": "2026-11-02", "end_date": "2026-11-01"},
    )
    filtro = cliente_com_vendas.get(
        "/api/v1/metrics",
        params={"start_date": "2026-11-01", "end_date": "2026-11-02", "category": "   "},
    )

    assert periodo.status_code == 422
    assert filtro.status_code == 422


def teste_alerta_compara_periodos_de_mesma_duracao_no_fuso_local(
    cliente_com_vendas: TestClient,
) -> None:
    resposta = cliente_com_vendas.get(
        "/api/v1/alerts",
        params={"start_date": "2026-11-01", "end_date": "2026-11-02"},
    )

    dados = resposta.json()
    assert resposta.status_code == 200
    assert dados["comparison_start_date"] == "2026-10-30"
    assert dados["comparison_end_date"] == "2026-10-31"
    assert Decimal(str(dados["current_revenue"])) == Decimal("57")
    assert Decimal(str(dados["previous_revenue"])) == Decimal("100")
    assert Decimal(str(dados["decline_percentage"])) == Decimal("43.00")
    assert Decimal(str(dados["threshold_percentage"])) == Decimal("20")
    assert dados["alert_triggered"] is True


def teste_alerta_aplica_filtros_e_nao_calcula_quando_nao_ha_base_comparativa(
    cliente_com_vendas: TestClient,
) -> None:
    sem_base = cliente_com_vendas.get(
        "/api/v1/alerts",
        params={
            "start_date": "2026-11-01",
            "end_date": "2026-11-02",
            "category": "Acessórios",
        },
    )
    filtros_invalidos = cliente_com_vendas.get(
        "/api/v1/alerts",
        params={"start_date": "2026-11-02", "end_date": "2026-11-01"},
    )

    assert sem_base.status_code == 200
    assert sem_base.json()["current_revenue"] == "7"
    assert sem_base.json()["previous_revenue"] == "0"
    assert sem_base.json()["decline_percentage"] is None
    assert sem_base.json()["alert_triggered"] is False
    assert filtros_invalidos.status_code == 422


def teste_alerta_aciona_quando_receita_atual_zera(
    cliente_com_vendas: TestClient,
) -> None:
    resposta = cliente_com_vendas.get(
        "/api/v1/alerts",
        params={"start_date": "2026-11-03", "end_date": "2026-11-03"},
    )

    dados = resposta.json()
    assert resposta.status_code == 200
    assert Decimal(str(dados["previous_revenue"])) == Decimal("7")
    assert Decimal(str(dados["current_revenue"])) == Decimal("0")
    assert Decimal(str(dados["decline_percentage"])) == Decimal("100.00")
    assert dados["alert_triggered"] is True
