from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, Header, HTTPException, Request, status

from backend.app.core.rbac import has_permission
from backend.app.core.security import verify_access_token
from backend.app.services.repository import InMemoryRepository


def get_repo(request: Request) -> InMemoryRepository:
    return request.app.state.repo


def get_settings(request: Request):
    return request.app.state.settings


def get_current_user(
    request: Request,
    authorization: str | None = Header(default=None),
    repo: InMemoryRepository = Depends(get_repo),
):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = verify_access_token(token, request.app.state.settings.auth_secret)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    user = repo.get_user_by_username(payload["sub"])
    if not user or not user["is_active"]:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Inactive user")
    return user


def require_permission(permission: str) -> Callable:
    def dependency(user=Depends(get_current_user)):
        if not has_permission(user["roles"], permission):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Missing permission: {permission}")
        return user

    return dependency

