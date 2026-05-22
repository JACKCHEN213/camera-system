from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.app.api.dependencies import get_repo, require_permission
from backend.app.schemas.video import ExportRequest, ExportResponse, VideoFileOut, VideoMarkerRequest
from backend.app.services.repository import InMemoryRepository


router = APIRouter(prefix="/playback", tags=["playback"])


@router.get("/videos", response_model=list[VideoFileOut])
def list_videos(
    device_id: int | None = Query(default=None),
    bucket: str = Query(default="day", pattern="^(day|week|month|year)$"),
    repo: InMemoryRepository = Depends(get_repo),
    user=Depends(require_permission("playback:read")),
):
    _ = bucket
    return [VideoFileOut(**video) for video in repo.list_videos(device_id=device_id)]


@router.post("/videos/{video_id}/markers")
def add_marker(
    video_id: int,
    payload: VideoMarkerRequest,
    repo: InMemoryRepository = Depends(get_repo),
    user=Depends(require_permission("playback:read")),
):
    marker = repo.add_marker(video_id, payload.label, payload.offset_seconds, actor=user["username"])
    if marker is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")
    return marker


@router.post("/videos/{video_id}/export", response_model=ExportResponse)
def export_video(
    video_id: int,
    payload: ExportRequest,
    repo: InMemoryRepository = Depends(get_repo),
    user=Depends(require_permission("playback:export")),
):
    export = repo.export_video(video_id, payload.dict(), actor=user["username"])
    if export is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")
    return ExportResponse(**export)

