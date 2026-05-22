from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status

from backend.app.api.dependencies import get_repo, require_permission
from backend.app.schemas.video import PtzCommand, QualityCommand, SnapshotResponse, StreamCommandResult, TalkCommand, ZoomCommand
from backend.app.services.repository import InMemoryRepository


router = APIRouter(prefix="/streams", tags=["streams"])


def _ensure_device(repo: InMemoryRepository, device_id: int) -> None:
    if not repo.get_device(device_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")


@router.get("/layouts")
def layouts(user=Depends(require_permission("device:read"))):
    return {"layouts": [1, 2, 4, 6, 9], "default": 4}


@router.post("/{device_id}/ptz", response_model=StreamCommandResult)
def ptz(
    device_id: int,
    payload: PtzCommand,
    request: Request,
    repo: InMemoryRepository = Depends(get_repo),
    user=Depends(require_permission("stream:control")),
):
    _ensure_device(repo, device_id)
    detail = request.app.state.video_service.control_ptz(device_id, payload.direction, payload.speed)
    repo.add_log(user["username"], "stream.ptz", f"device:{device_id}", f"{payload.direction}:{payload.speed}")
    return StreamCommandResult(device_id=device_id, command="ptz", accepted=True, detail=detail)


@router.post("/{device_id}/quality", response_model=StreamCommandResult)
def quality(
    device_id: int,
    payload: QualityCommand,
    request: Request,
    repo: InMemoryRepository = Depends(get_repo),
    user=Depends(require_permission("stream:control")),
):
    _ensure_device(repo, device_id)
    detail = request.app.state.video_service.switch_quality(device_id, payload.profile)
    repo.add_log(user["username"], "stream.quality", f"device:{device_id}", payload.profile)
    return StreamCommandResult(device_id=device_id, command="quality", accepted=True, detail=detail)


@router.post("/{device_id}/zoom", response_model=StreamCommandResult)
def zoom(
    device_id: int,
    payload: ZoomCommand,
    request: Request,
    repo: InMemoryRepository = Depends(get_repo),
    user=Depends(require_permission("stream:control")),
):
    _ensure_device(repo, device_id)
    detail = request.app.state.video_service.set_zoom(device_id, payload.zoom)
    repo.add_log(user["username"], "stream.zoom", f"device:{device_id}", str(payload.zoom))
    return StreamCommandResult(device_id=device_id, command="zoom", accepted=True, detail=detail)


@router.post("/{device_id}/snapshot", response_model=SnapshotResponse)
def snapshot(
    device_id: int,
    request: Request,
    repo: InMemoryRepository = Depends(get_repo),
    user=Depends(require_permission("stream:control")),
):
    _ensure_device(repo, device_id)
    result = request.app.state.video_service.capture_snapshot(device_id)
    repo.add_log(user["username"], "stream.snapshot", f"device:{device_id}", result["local_path"])
    return SnapshotResponse(**result)


@router.post("/{device_id}/talk", response_model=StreamCommandResult)
def talk(
    device_id: int,
    payload: TalkCommand,
    request: Request,
    repo: InMemoryRepository = Depends(get_repo),
    user=Depends(require_permission("stream:control")),
):
    _ensure_device(repo, device_id)
    detail = request.app.state.video_service.set_talkback(device_id, payload.enabled, payload.codec)
    repo.add_log(user["username"], "stream.talk", f"device:{device_id}", f"enabled={payload.enabled}")
    return StreamCommandResult(device_id=device_id, command="talk", accepted=True, detail=detail)

