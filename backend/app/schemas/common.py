from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ApiMessage(BaseModel):
    message: str


class HealthResponse(BaseModel):
    status: str
    app: str
    environment: str
    modules: dict[str, Any]


class OperationLog(BaseModel):
    id: int
    actor: str
    action: str
    resource: str
    detail: str
    created_at: datetime


class Page(BaseModel):
    total: int
    items: list[Any] = Field(default_factory=list)

