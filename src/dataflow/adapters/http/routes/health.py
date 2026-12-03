"""Service health endpoint."""

from typing import TypedDict

from fastapi import APIRouter

router = APIRouter(tags=["health"])


class HealthResponse(TypedDict):
    status: str


@router.get("/health")
def health_check() -> HealthResponse:
    """Report that the HTTP process is responding."""
    return {"status": "ok"}
