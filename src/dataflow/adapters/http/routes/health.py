"""Endpoint de saúde do serviço."""

from typing import TypedDict

from fastapi import APIRouter

router = APIRouter(tags=["health"])


class HealthResponse(TypedDict):
    status: str


@router.get("/health")
def verificar_saude() -> HealthResponse:
    """Informa que o processo HTTP está respondendo."""
    return {"status": "ok"}
