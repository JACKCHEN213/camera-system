from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class UserOut(BaseModel):
    id: int
    username: str
    display_name: str
    roles: list[str]
    is_active: bool
    two_factor_enabled: bool
    created_at: datetime


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)
    roles: list[str] = Field(default_factory=lambda: ["viewer"])
    two_factor_enabled: bool = False


class UserUpdate(BaseModel):
    display_name: str | None = None
    roles: list[str] | None = None
    is_active: bool | None = None
    two_factor_enabled: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)


class LoginRequest(BaseModel):
    username: str
    password: str
    otp_code: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    permissions: list[str]


class PermissionCheck(BaseModel):
    permission: str


class PermissionResult(BaseModel):
    allowed: bool
    permissions: list[str]

