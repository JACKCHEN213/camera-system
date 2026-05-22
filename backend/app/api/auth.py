from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from backend.app.api.dependencies import get_current_user, get_repo, get_settings
from backend.app.core.rbac import permissions_for_roles
from backend.app.core.security import create_access_token
from backend.app.schemas.auth import LoginRequest, PermissionCheck, PermissionResult, TokenResponse, UserOut
from backend.app.schemas.common import ApiMessage
from backend.app.services.repository import InMemoryRepository


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, repo: InMemoryRepository = Depends(get_repo), settings=Depends(get_settings)):
    user = repo.authenticate(payload.username, payload.password, payload.otp_code)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_access_token(
        subject=user["username"],
        roles=user["roles"],
        secret=settings.auth_secret,
        ttl_minutes=settings.auth_token_ttl_minutes,
    )
    repo.add_log(user["username"], "auth.login", f"user:{user['id']}", "登录系统")
    return TokenResponse(access_token=token, user=UserOut(**user), permissions=sorted(permissions_for_roles(user["roles"])))


@router.post("/logout", response_model=ApiMessage)
def logout(user=Depends(get_current_user), repo: InMemoryRepository = Depends(get_repo)):
    repo.add_log(user["username"], "auth.logout", f"user:{user['id']}", "退出登录")
    return ApiMessage(message="ok")


@router.get("/me", response_model=UserOut)
def me(user=Depends(get_current_user)):
    return UserOut(**user)


@router.post("/verify", response_model=PermissionResult)
def verify_permission(payload: PermissionCheck, user=Depends(get_current_user)):
    permissions = sorted(permissions_for_roles(user["roles"]))
    return PermissionResult(allowed=payload.permission in permissions, permissions=permissions)

