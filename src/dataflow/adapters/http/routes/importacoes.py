"""Rotas HTTP para importar arquivos e consultar seus resultados."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from dataflow.adapters.http.esquemas import (
    ErroValidacao,
    ImportacaoCriada,
    ListaErrosImportacao,
    RespostaErroAPI,
    ResumoImportacao,
)
from dataflow.adapters.ingestion.processamento_importacao import (
    LIMITE_ARQUIVO_BYTES,
    processar_e_persistir_csv,
)
from dataflow.adapters.persistence.banco_dados import obter_sessao
from dataflow.adapters.persistence.modelos import ImportRun
from dataflow.adapters.persistence.repositorio_importacoes import buscar_importacao_por_id

router = APIRouter(prefix="/api/v1/imports", tags=["imports"])


def _montar_resumo(execucao: ImportRun) -> ResumoImportacao:
    """Converte o modelo persistido no contrato público de resumo."""
    return ResumoImportacao.model_validate(execucao)


@router.post(
    "",
    response_model=ImportacaoCriada,
    status_code=status.HTTP_201_CREATED,
    responses={
        200: {"model": ImportacaoCriada, "description": "O mesmo conteúdo já foi importado."},
        413: {"model": RespostaErroAPI, "description": "O arquivo excede 10 MiB."},
        422: {"model": RespostaErroAPI, "description": "O campo de arquivo é obrigatório."},
    },
)
async def importar_arquivo_csv(
    resposta: Response,
    arquivo: UploadFile = File(
        ...,
        description=(
            "CSV de vendas em UTF-8, até 10 MiB. Cabeçalho: sale_id, order_id, occurred_at, "
            "product_id, product_name, category, quantity, unit_price."
        ),
    ),
    sessao: Session = Depends(obter_sessao),
) -> ImportacaoCriada:
    """Valida um arquivo CSV, registra o resultado e evita reenvio duplicado."""
    conteudo = await arquivo.read(LIMITE_ARQUIVO_BYTES + 1)
    if len(conteudo) > LIMITE_ARQUIVO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="O arquivo excede o limite de 10 MiB.",
        )

    resultado = await run_in_threadpool(
        processar_e_persistir_csv,
        sessao,
        content=conteudo,
        filename=arquivo.filename or "arquivo.csv",
    )
    resposta.status_code = status.HTTP_200_OK if resultado.duplicate else status.HTTP_201_CREATED
    return ImportacaoCriada(
        **_montar_resumo(resultado.run).model_dump(),
        duplicate=resultado.duplicate,
    )


@router.get(
    "/{import_id}",
    response_model=ResumoImportacao,
    responses={404: {"model": RespostaErroAPI, "description": "Importação não encontrada."}},
)
def consultar_importacao(
    import_id: UUID,
    sessao: Session = Depends(obter_sessao),
) -> ResumoImportacao:
    """Consulta o estado e as contagens de uma execução de importação."""
    execucao = buscar_importacao_por_id(sessao, import_id)
    if execucao is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Importação não encontrada.",
        )
    return _montar_resumo(execucao)


@router.get(
    "/{import_id}/errors",
    response_model=ListaErrosImportacao,
    responses={404: {"model": RespostaErroAPI, "description": "Importação não encontrada."}},
)
def consultar_erros_importacao(
    import_id: UUID,
    sessao: Session = Depends(obter_sessao),
) -> ListaErrosImportacao:
    """Lista os erros de validação de uma execução de importação."""
    execucao = buscar_importacao_por_id(sessao, import_id)
    if execucao is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Importação não encontrada.",
        )
    return ListaErrosImportacao(
        import_id=execucao.id,
        errors=[ErroValidacao.model_validate(erro) for erro in execucao.errors],
    )
