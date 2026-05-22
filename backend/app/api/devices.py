from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from backend.app.api.dependencies import get_repo, require_permission
from backend.app.schemas.common import ApiMessage
from backend.app.schemas.device import DeviceCreate, DeviceOut, DeviceShareOut, DeviceShareRequest, DeviceStatus, DeviceUpdate
from backend.app.services.repository import InMemoryRepository


router = APIRouter(prefix="/devices", tags=["devices"])


@router.get("", response_model=list[DeviceOut])
def list_devices(repo: InMemoryRepository = Depends(get_repo), user=Depends(require_permission("device:read"))):
    return [DeviceOut(**item) for item in repo.list_devices()]


@router.post("", response_model=DeviceOut, status_code=status.HTTP_201_CREATED)
def create_device(payload: DeviceCreate, repo: InMemoryRepository = Depends(get_repo), user=Depends(require_permission("device:create"))):
    return DeviceOut(**repo.create_device(payload.dict(), actor=user["username"]))


@router.get("/{device_id}", response_model=DeviceOut)
def get_device(device_id: int, repo: InMemoryRepository = Depends(get_repo), user=Depends(require_permission("device:read"))):
    device = repo.get_device(device_id)
    if not device:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
    return DeviceOut(**device)


@router.patch("/{device_id}", response_model=DeviceOut)
def update_device(
    device_id: int,
    payload: DeviceUpdate,
    repo: InMemoryRepository = Depends(get_repo),
    user=Depends(require_permission("device:manage")),
):
    device = repo.update_device(device_id, payload.dict(exclude_unset=True), actor=user["username"])
    if not device:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
    return DeviceOut(**device)


@router.delete("/{device_id}", response_model=ApiMessage)
def delete_device(device_id: int, repo: InMemoryRepository = Depends(get_repo), user=Depends(require_permission("device:delete"))):
    if not repo.delete_device(device_id, actor=user["username"]):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
    return ApiMessage(message="deleted")


@router.get("/{device_id}/status", response_model=DeviceStatus)
def device_status(device_id: int, repo: InMemoryRepository = Depends(get_repo), user=Depends(require_permission("device:read"))):
    status_payload = repo.device_status(device_id)
    if not status_payload:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
    return DeviceStatus(**status_payload)


@router.post("/{device_id}/share", response_model=DeviceShareOut)
def share_device(
    device_id: int,
    payload: DeviceShareRequest,
    repo: InMemoryRepository = Depends(get_repo),
    user=Depends(require_permission("device:share")),
):
    try:
        share = repo.share_device(device_id, payload.target_user_id, payload.permissions, actor=user["username"])
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return DeviceShareOut(**share)

