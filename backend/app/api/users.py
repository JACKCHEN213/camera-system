from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from backend.app.api.dependencies import get_repo, require_permission
from backend.app.core.rbac import list_roles
from backend.app.schemas.auth import UserCreate, UserOut, UserUpdate
from backend.app.schemas.common import ApiMessage
from backend.app.services.repository import InMemoryRepository


router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
def list_users(repo: InMemoryRepository = Depends(get_repo), user=Depends(require_permission("user:read"))):
    return [UserOut(**item) for item in repo.list_users()]


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreate, repo: InMemoryRepository = Depends(get_repo), user=Depends(require_permission("user:create"))):
    try:
        created = repo.create_user(payload.dict(), actor=user["username"])
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return UserOut(**created)


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    repo: InMemoryRepository = Depends(get_repo),
    user=Depends(require_permission("user:manage")),
):
    updated = repo.update_user(user_id, payload.dict(exclude_unset=True), actor=user["username"])
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserOut(**updated)


@router.delete("/{user_id}", response_model=ApiMessage)
def delete_user(user_id: int, repo: InMemoryRepository = Depends(get_repo), user=Depends(require_permission("user:delete"))):
    if not repo.delete_user(user_id, actor=user["username"]):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return ApiMessage(message="deleted")


@router.get("/roles/matrix")
def roles_matrix(user=Depends(require_permission("user:read"))):
    return list_roles()

