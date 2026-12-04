"""Ponto de entrada da API HTTP DataFlow."""

from fastapi import FastAPI

from dataflow.adapters.http.routes.health import router as health_router

app = FastAPI(
    title="DataFlow API",
    description="API para ingestao e analise de dados de vendas.",
    version="0.1.0",
)

app.include_router(health_router)
