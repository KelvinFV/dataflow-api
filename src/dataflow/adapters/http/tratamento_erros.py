"""Conversão padronizada de exceções para respostas HTTP da API."""

from collections.abc import Mapping

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from dataflow.adapters.http.esquemas import (
    CampoErroAPI,
    DetalheErroAPI,
    RespostaErroAPI,
)

CODIGOS_HTTP = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    409: "conflict",
    413: "file_too_large",
    422: "invalid_request",
}


def configurar_tratadores_erros(aplicacao: FastAPI) -> None:
    """Registra os tratadores usados por todas as rotas HTTP."""

    @aplicacao.exception_handler(StarletteHTTPException)
    async def tratar_excecao_http(
        requisicao: Request, erro: StarletteHTTPException
    ) -> JSONResponse:
        del requisicao
        detalhe = erro.detail
        if isinstance(detalhe, Mapping) and "code" in detalhe and "message" in detalhe:
            codigo = str(detalhe["code"])
            mensagem = str(detalhe["message"])
        else:
            codigo = CODIGOS_HTTP.get(erro.status_code, "http_error")
            mensagem = str(detalhe)

        resposta = RespostaErroAPI(detail=DetalheErroAPI(code=codigo, message=mensagem))
        return JSONResponse(
            status_code=erro.status_code,
            content=resposta.model_dump(mode="json"),
            headers=erro.headers,
        )

    @aplicacao.exception_handler(RequestValidationError)
    async def tratar_erro_validacao(
        requisicao: Request, erro: RequestValidationError
    ) -> JSONResponse:
        del requisicao
        campos_invalidos = [
            CampoErroAPI(
                field=".".join(str(parte) for parte in item["loc"]),
                code=item["type"],
                message="Campo obrigatório." if item["type"] == "missing" else "Valor inválido.",
            )
            for item in erro.errors()
        ]
        resposta = RespostaErroAPI(
            detail=DetalheErroAPI(
                code="invalid_request",
                message="A requisição possui parâmetros inválidos.",
                errors=campos_invalidos,
            )
        )
        return JSONResponse(status_code=422, content=resposta.model_dump(mode="json"))
