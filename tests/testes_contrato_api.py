from fastapi.testclient import TestClient

from dataflow.main import app


def teste_validacao_de_parametros_retorna_envelope_padronizado() -> None:
    with TestClient(app) as cliente:
        resposta = cliente.get("/api/v1/metrics?start_date=2026-12-01")

    assert resposta.status_code == 422
    assert resposta.json() == {
        "detail": {
            "code": "invalid_request",
            "message": "A requisição possui parâmetros inválidos.",
            "errors": [
                {
                    "field": "query.end_date",
                    "code": "missing",
                    "message": "Campo obrigatório.",
                }
            ],
        }
    }


def teste_openapi_documenta_respostas_e_exemplos_dos_contratos() -> None:
    documento = app.openapi()
    operacao_importacao = documento["paths"]["/api/v1/imports"]["post"]
    operacao_metricas = documento["paths"]["/api/v1/metrics"]["get"]
    esquemas = documento["components"]["schemas"]

    assert {"200", "201", "413", "422"} <= set(operacao_importacao["responses"])
    assert "422" in operacao_metricas["responses"]
    assert "examples" in esquemas["RespostaIndicadores"]
    assert "examples" in esquemas["ImportacaoCriada"]
    assert "examples" in esquemas["RespostaErroAPI"]


def teste_rota_inexistente_retorna_envelope_padronizado() -> None:
    with TestClient(app) as cliente:
        resposta = cliente.get("/rota-inexistente")

    assert resposta.status_code == 404
    assert resposta.json() == {
        "detail": {
            "code": "not_found",
            "message": "Not Found",
            "errors": [],
        }
    }
