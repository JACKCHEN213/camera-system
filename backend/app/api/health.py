from __future__ import annotations

from fastapi import APIRouter, Request

from backend.app.schemas.common import HealthResponse


router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse)
def health(request: Request):
    settings = request.app.state.settings
    return HealthResponse(
        status="ok",
        app=settings.app_name,
        environment=settings.environment,
        modules=request.app.state.modules,
    )


@router.get("/modules")
def modules(request: Request):
    return request.app.state.modules

