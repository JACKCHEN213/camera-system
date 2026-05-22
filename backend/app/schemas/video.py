from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class PtzCommand(BaseModel):
    direction: str = Field(pattern="^(up|down|left|right|home|stop)$")
    speed: int = Field(default=3, ge=1, le=8)


class QualityCommand(BaseModel):
    profile: str = Field(pattern="^(fluent|standard|hd)$")


class ZoomCommand(BaseModel):
    zoom: float = Field(ge=1.0, le=8.0)


class TalkCommand(BaseModel):
    enabled: bool
    codec: str = "opus"


class StreamCommandResult(BaseModel):
    device_id: int
    command: str
    accepted: bool
    detail: dict[str, Any] = Field(default_factory=dict)


class SnapshotResponse(BaseModel):
    device_id: int
    saved: bool
    local_path: str
    cloud_backup: bool
    created_at: datetime


class VideoFileOut(BaseModel):
    id: int
    device_id: int
    started_at: datetime
    ended_at: datetime
    duration_seconds: int
    storage_path: str
    size_mb: float
    encrypted: bool
    tags: list[str] = Field(default_factory=list)


class VideoMarkerRequest(BaseModel):
    label: str = Field(min_length=1, max_length=80)
    offset_seconds: int = Field(ge=0)


class ExportRequest(BaseModel):
    start_offset_seconds: int = Field(default=0, ge=0)
    end_offset_seconds: int | None = Field(default=None, ge=1)
    format: str = Field(default="mp4", pattern="^(mp4|mkv|mov)$")


class ExportResponse(BaseModel):
    video_id: int
    export_id: str
    status: str
    download_url: str


class AlarmOut(BaseModel):
    id: int
    device_id: int
    alarm_type: str
    severity: str
    message: str
    snapshot_path: str | None = None
    acknowledged: bool
    created_at: datetime


class AlarmUpdate(BaseModel):
    acknowledged: bool

