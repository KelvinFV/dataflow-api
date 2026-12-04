"""Ponto de entrada da API HTTP DataFlow."""

from fastapi import FastAPI

from dataflow.adapters.http.routes.alertas import router as alertas_router
from dataflow.adapters.http.routes.health import router as health_router
from dataflow.adapters.http.routes.importacoes import router as importacoes_router
from dataflow.adapters.http.routes.indicadores import router as indicadores_router
from dataflow.adapters.http.routes.inventario import router as inventario_router
from dataflow.adapters.http.tratamento_erros import configurar_tratadores_erros
from dataflow.infrastructure.logging import configurar_logging

configurar_logging()

app = FastAPI(
    title="DataFlow API",
    description="API para ingestão e análise de dados de vendas.",
    version="0.1.0",
)

app.include_router(health_router)
app.include_router(inventario_router)
app.include_router(importacoes_router)
app.include_router(indicadores_router)
app.include_router(alertas_router)
configurar_tratadores_erros(app)
