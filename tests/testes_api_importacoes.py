import os
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from dataflow.adapters.persistence.banco_dados import obter_sessao
from dataflow.adapters.persistence.modelos import Base, ImportedSalesLine, ImportRun
from dataflow.main import app


@pytest.fixture
def cliente() -> Iterator[tuple[TestClient, Session]]:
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

    def substituir_sessao() -> Iterator[Session]:
        yield sessao

    app.dependency_overrides[obter_sessao] = substituir_sessao
    with TestClient(app) as test_client:
        yield test_client, sessao
    app.dependency_overrides.clear()
    sessao.close()
    transacao.rollback()
    conexao.close()
    Base.metadata.drop_all(mecanismo)
    mecanismo.dispose()


def teste_importa_arquivo_consulta_e_reenvia_sem_duplicar(
    cliente: tuple[TestClient, Session],
) -> None:
    test_client, sessao = cliente
    conteudo = (
        "sale_id,order_id,occurred_at,product_id,product_name,category,quantity,unit_price\n"
        "item-api,pedido-api,2026-11-01T10:00:00-03:00,produto-api,Café,Mercearia,2,10.50\n"
    ).encode()

    primeira = test_client.post(
        "/api/v1/imports", files={"arquivo": ("vendas.csv", conteudo, "text/csv")}
    )

    assert primeira.status_code == 201
    resumo = primeira.json()
    assert resumo["status"] == "COMPLETED"
    assert (resumo["rows_seen"], resumo["accepted_rows"], resumo["rejected_rows"]) == (1, 1, 0)
    assert test_client.get(f"/api/v1/imports/{resumo['id']}").json()["id"] == resumo["id"]
    assert test_client.get(f"/api/v1/imports/{resumo['id']}/errors").json()["errors"] == []

    reenvio = test_client.post(
        "/api/v1/imports", files={"arquivo": ("outro-nome.csv", conteudo, "text/csv")}
    )

    assert reenvio.status_code == 200
    assert reenvio.json()["duplicate"] is True
    assert reenvio.json()["id"] == resumo["id"]
    assert sessao.scalar(select(func.count()).select_from(ImportRun)) == 1
    assert sessao.scalar(select(func.count()).select_from(ImportedSalesLine)) == 1


def teste_importacao_parcial_disponibiliza_erros_por_linha(
    cliente: tuple[TestClient, Session],
) -> None:
    test_client, _ = cliente
    conteudo = (
        "sale_id,order_id,occurred_at,product_id,product_name,category,quantity,unit_price\n"
        "item-ok,pedido-1,2026-11-01T10:00:00-03:00,p-1,Café,Mercearia,1,2.00\n"
        "item-ruim,pedido-2,2026-11-01T10:00:00-03:00,p-2,Chá,Bebidas,zero,3.00\n"
    ).encode()

    resposta = test_client.post(
        "/api/v1/imports", files={"arquivo": ("parcial.csv", conteudo, "text/csv")}
    )

    assert resposta.status_code == 201
    assert resposta.json()["status"] == "COMPLETED_WITH_ERRORS"
    assert resposta.json()["accepted_rows"] == 1
    assert resposta.json()["rejected_rows"] == 1
    erros = test_client.get(f"/api/v1/imports/{resposta.json()['id']}/errors").json()["errors"]
    assert erros[0]["field"] == "quantity"
    assert erros[0]["code"] == "invalid_number"


def teste_arquivo_com_cabecalho_invalido_fica_persistido_como_falha(
    cliente: tuple[TestClient, Session],
) -> None:
    test_client, _ = cliente
    resposta = test_client.post(
        "/api/v1/imports",
        files={"arquivo": ("invalido.csv", b"a,b\n1,2\n", "text/csv")},
    )

    assert resposta.status_code == 201
    assert resposta.json()["status"] == "FAILED"
    erros = test_client.get(f"/api/v1/imports/{resposta.json()['id']}/errors").json()["errors"]
    assert erros[0]["row_number"] is None
    assert erros[0]["code"] == "invalid_header"


def teste_limite_de_upload_e_consulta_de_id_inexistente(
    cliente: tuple[TestClient, Session],
) -> None:
    test_client, _ = cliente
    id_inexistente = "00000000-0000-0000-0000-000000000000"

    consulta = test_client.get(f"/api/v1/imports/{id_inexistente}")
    grande = test_client.post(
        "/api/v1/imports",
        files={"arquivo": ("grande.csv", b"x" * (10 * 1024 * 1024 + 1), "text/csv")},
    )

    assert consulta.status_code == 404
    assert grande.status_code == 413


def teste_importa_snapshot_e_consulta_alertas_com_filtros(
    cliente: tuple[TestClient, Session],
) -> None:
    test_client, _ = cliente
    conteudo = (
        "product_id,product_name,category,quantity_available,reorder_point\n"
        "p-1,Café,Mercearia,0,5\n"
        "p-2,Chá,Bebidas,3,3\n"
        "p-3,Mel,Mercearia,8,4\n"
    ).encode()

    importacao = test_client.put(
        "/api/v1/inventory", files={"arquivo": ("estoque.csv", conteudo, "text/csv")}
    )
    alertas = test_client.get("/api/v1/inventory/alerts")
    filtrados = test_client.get("/api/v1/inventory/alerts?category=Mercearia")

    assert importacao.status_code == 200
    assert importacao.json() == {
        "products_imported": 3,
        "low_stock_products": 1,
        "out_of_stock_products": 1,
    }
    historico = test_client.get("/api/v1/inventory/history")
    assert historico.status_code == 200
    assert historico.json()["total"] == 1
    snapshot = historico.json()["items"][0]
    assert snapshot["products_total"] == 3
    detalhe = test_client.get(f"/api/v1/inventory/history/snapshots/{snapshot['id']}")
    assert detalhe.status_code == 200
    assert detalhe.json()["total_items"] == 3
    assert [item["status"] for item in detalhe.json()["items"]] == [
        "OUT_OF_STOCK",
        "LOW_STOCK",
        "IN_STOCK",
    ]
    filtro_historico = test_client.get(
        f"/api/v1/inventory/history/snapshots/{snapshot['id']}?product_id=p-2"
    )
    assert filtro_historico.json()["total_items"] == 1
    assert filtro_historico.json()["items"][0]["product_id"] == "p-2"
    assert alertas.json()["snapshot_available"] is True
    assert alertas.json()["products_monitored"] == 3
    assert alertas.json()["total_alerts"] == 2
    assert [item["status"] for item in alertas.json()["items"]] == ["OUT_OF_STOCK", "LOW_STOCK"]
    assert filtrados.json()["products_monitored"] == 2
    assert filtrados.json()["total_alerts"] == 1


def teste_snapshot_invalido_preserva_estoque_anterior(
    cliente: tuple[TestClient, Session],
) -> None:
    test_client, _ = cliente
    valido = (
        "product_id,product_name,category,quantity_available,reorder_point\n"
        "p-1,Café,Mercearia,2,5\n"
    ).encode()
    invalido = (
        "product_id,product_name,category,quantity_available,reorder_point\np-2,Chá,Bebidas,-1,5\n"
    ).encode()
    test_client.put("/api/v1/inventory", files={"arquivo": ("estoque.csv", valido, "text/csv")})

    resposta = test_client.put(
        "/api/v1/inventory", files={"arquivo": ("estoque-invalido.csv", invalido, "text/csv")}
    )

    assert resposta.status_code == 422
    assert test_client.get("/api/v1/inventory/alerts").json()["items"][0]["product_id"] == "p-1"
    assert test_client.get("/api/v1/inventory/history").json()["total"] == 1


def teste_historico_pagina_e_responde_nao_encontrado_para_snapshot_inexistente(
    cliente: tuple[TestClient, Session],
) -> None:
    test_client, _ = cliente
    for saldo in ("2", "1", "0"):
        conteudo = (
            "product_id,product_name,category,quantity_available,reorder_point\n"
            f"p-1,Café,Mercearia,{saldo},5\n"
        ).encode()
        test_client.put(
            "/api/v1/inventory", files={"arquivo": ("estoque.csv", conteudo, "text/csv")}
        )

    primeira_pagina = test_client.get("/api/v1/inventory/history?limit=2&offset=0")
    segunda_pagina = test_client.get("/api/v1/inventory/history?limit=2&offset=2")
    inexistente = test_client.get(
        "/api/v1/inventory/history/snapshots/00000000-0000-0000-0000-000000000000"
    )

    assert primeira_pagina.json()["total"] == 3
    assert len(primeira_pagina.json()["items"]) == 2
    assert len(segunda_pagina.json()["items"]) == 1
    datas = [item["imported_at"] for item in primeira_pagina.json()["items"]]
    assert datas[0] >= datas[1]
    assert inexistente.status_code == 404


def teste_consulta_sem_snapshot_distingue_filtro_sem_resultado(
    cliente: tuple[TestClient, Session],
) -> None:
    test_client, _ = cliente

    resposta = test_client.get("/api/v1/inventory/alerts?category=Mercearia")

    assert resposta.status_code == 200
    assert resposta.json()["snapshot_available"] is False
    assert resposta.json()["products_monitored"] == 0
