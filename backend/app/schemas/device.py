from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class DeviceBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    location: str = Field(default="未分组", max_length=120)
    device_type: str = Field(default="camera", max_length=40)
    protocol: str = Field(default="RTSP", max_length=20)
    stream_url: str = Field(min_length=5, max_length=500)
    username: str | None = None
    password: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class DeviceCreate(DeviceBase):
    enabled: bool = True


class DeviceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    location: str | None = Field(default=None, max_length=120)
    device_type: str | None = Field(default=None, max_length=40)
    protocol: str | None = Field(default=None, max_length=20)
    stream_url: str | None = Field(default=None, min_length=5, max_length=500)
    username: str | None = None
    password: str | None = None
    enabled: bool | None = None
    metadata: dict[str, Any] | None = None


class DeviceOut(DeviceBase):
    id: int
    enabled: bool
    status: str
    created_at: datetime
    updated_at: datetime


class DeviceShareRequest(BaseModel):
    target_user_id: int
    permissions: list[str] = Field(default_factory=lambda: ["view"])


class DeviceShareOut(BaseModel):
    id: int
    device_id: int
    target_user_id: int
    permissions: list[str]
    created_at: datetime


class DeviceStatus(BaseModel):
    device_id: int
    online: bool
    latency_ms: int
    bitrate_kbps: int
    last_seen: datetime

