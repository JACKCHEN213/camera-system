from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from typing import Any

from backend.app.core.security import hash_password, verify_password


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class InMemoryRepository:
    """Small repository used for local development and tests.

    Production deployments should replace this with an async MySQL repository
    behind the same method names.
    """

    def __init__(self) -> None:
        self.users: dict[int, dict[str, Any]] = {}
        self.devices: dict[int, dict[str, Any]] = {}
        self.shares: dict[int, dict[str, Any]] = {}
        self.videos: dict[int, dict[str, Any]] = {}
        self.markers: dict[int, list[dict[str, Any]]] = {}
        self.alarms: dict[int, dict[str, Any]] = {}
        self.logs: dict[int, dict[str, Any]] = {}
        self._counters = {
            "users": 0,
            "devices": 0,
            "shares": 0,
            "videos": 0,
            "alarms": 0,
            "logs": 0,
        }
        self.seed()

    def _next_id(self, bucket: str) -> int:
        self._counters[bucket] += 1
        return self._counters[bucket]

    def seed(self) -> None:
        if self.users:
            return
        admin_id = self._next_id("users")
        self.users[admin_id] = {
            "id": admin_id,
            "username": "admin",
            "password_hash": hash_password("admin123"),
            "display_name": "系统管理员",
            "roles": ["admin"],
            "is_active": True,
            "two_factor_enabled": False,
            "created_at": utcnow(),
        }
        operator_id = self._next_id("users")
        self.users[operator_id] = {
            "id": operator_id,
            "username": "operator",
            "password_hash": hash_password("operator123"),
            "display_name": "值班员",
            "roles": ["operator"],
            "is_active": True,
            "two_factor_enabled": False,
            "created_at": utcnow(),
        }
        samples = [
            ("北门摄像头", "园区北门", "rtsp://demo.local/north-gate"),
            ("仓库通道", "一号仓库", "rtsp://demo.local/warehouse"),
            ("停车场A区", "地下停车场", "rtsp://demo.local/parking-a"),
            ("办公楼大厅", "办公楼一层", "rtsp://demo.local/lobby"),
            ("机房入口", "数据中心", "rtsp://demo.local/idc-door"),
            ("周界围栏", "园区西侧", "rtsp://demo.local/fence-west"),
        ]
        for index, (name, location, stream_url) in enumerate(samples, start=1):
            self.create_device(
                {
                    "name": name,
                    "location": location,
                    "device_type": "camera",
                    "protocol": "RTSP",
                    "stream_url": stream_url,
                    "username": "viewer",
                    "password": "******",
                    "metadata": {"channel": index, "vendor": "DemoCam"},
                    "enabled": True,
                },
                actor="seed",
            )
        for device_id in list(self.devices)[:4]:
            started = utcnow() - timedelta(hours=device_id * 2)
            video_id = self._next_id("videos")
            self.videos[video_id] = {
                "id": video_id,
                "device_id": device_id,
                "started_at": started,
                "ended_at": started + timedelta(minutes=35),
                "duration_seconds": 2100,
                "storage_path": f"storage/recordings/device-{device_id}/sample-{video_id}.mp4",
                "size_mb": 128.5 + device_id,
                "encrypted": True,
                "tags": ["motion"],
            }
        alarm_id = self._next_id("alarms")
        self.alarms[alarm_id] = {
            "id": alarm_id,
            "device_id": 2,
            "alarm_type": "motion",
            "severity": "medium",
            "message": "仓库通道检测到持续移动目标",
            "snapshot_path": None,
            "acknowledged": False,
            "created_at": utcnow(),
        }
        self.add_log("system", "seed", "system", "初始化演示数据")

    @staticmethod
    def public_user(user: dict[str, Any]) -> dict[str, Any]:
        item = deepcopy(user)
        item.pop("password_hash", None)
        return item

    def authenticate(self, username: str, password: str, otp_code: str | None = None) -> dict[str, Any] | None:
        user = next((item for item in self.users.values() if item["username"] == username), None)
        if not user or not user["is_active"]:
            return None
        if not verify_password(password, user["password_hash"]):
            return None
        if user.get("two_factor_enabled") and otp_code != "000000":
            return None
        return self.public_user(user)

    def get_user(self, user_id: int) -> dict[str, Any] | None:
        user = self.users.get(user_id)
        return self.public_user(user) if user else None

    def get_user_by_username(self, username: str) -> dict[str, Any] | None:
        user = next((item for item in self.users.values() if item["username"] == username), None)
        return self.public_user(user) if user else None

    def list_users(self) -> list[dict[str, Any]]:
        return [self.public_user(user) for user in self.users.values()]

    def create_user(self, payload: dict[str, Any], actor: str) -> dict[str, Any]:
        if any(user["username"] == payload["username"] for user in self.users.values()):
            raise ValueError("Username already exists")
        user_id = self._next_id("users")
        user = {
            "id": user_id,
            "username": payload["username"],
            "password_hash": hash_password(payload["password"]),
            "display_name": payload["display_name"],
            "roles": payload.get("roles", ["viewer"]),
            "is_active": True,
            "two_factor_enabled": payload.get("two_factor_enabled", False),
            "created_at": utcnow(),
        }
        self.users[user_id] = user
        self.add_log(actor, "user.create", f"user:{user_id}", payload["username"])
        return self.public_user(user)

    def update_user(self, user_id: int, payload: dict[str, Any], actor: str) -> dict[str, Any] | None:
        user = self.users.get(user_id)
        if not user:
            return None
        for field in ("display_name", "roles", "is_active", "two_factor_enabled"):
            if payload.get(field) is not None:
                user[field] = payload[field]
        if payload.get("password"):
            user["password_hash"] = hash_password(payload["password"])
        self.add_log(actor, "user.update", f"user:{user_id}", "更新用户资料")
        return self.public_user(user)

    def delete_user(self, user_id: int, actor: str) -> bool:
        existed = self.users.pop(user_id, None) is not None
        if existed:
            self.add_log(actor, "user.delete", f"user:{user_id}", "删除用户")
        return existed

    def list_devices(self) -> list[dict[str, Any]]:
        return [deepcopy(device) for device in self.devices.values()]

    def get_device(self, device_id: int) -> dict[str, Any] | None:
        device = self.devices.get(device_id)
        return deepcopy(device) if device else None

    def create_device(self, payload: dict[str, Any], actor: str) -> dict[str, Any]:
        device_id = self._next_id("devices")
        now = utcnow()
        device = {
            "id": device_id,
            "name": payload["name"],
            "location": payload.get("location", "未分组"),
            "device_type": payload.get("device_type", "camera"),
            "protocol": payload.get("protocol", "RTSP"),
            "stream_url": payload["stream_url"],
            "username": payload.get("username"),
            "password": payload.get("password"),
            "metadata": payload.get("metadata", {}),
            "enabled": payload.get("enabled", True),
            "status": "online" if payload.get("enabled", True) else "disabled",
            "created_at": now,
            "updated_at": now,
        }
        self.devices[device_id] = device
        self.add_log(actor, "device.create", f"device:{device_id}", payload["name"])
        return deepcopy(device)

    def update_device(self, device_id: int, payload: dict[str, Any], actor: str) -> dict[str, Any] | None:
        device = self.devices.get(device_id)
        if not device:
            return None
        for key, value in payload.items():
            if value is not None:
                device[key] = value
        device["status"] = "online" if device.get("enabled") else "disabled"
        device["updated_at"] = utcnow()
        self.add_log(actor, "device.update", f"device:{device_id}", "更新设备配置")
        return deepcopy(device)

    def delete_device(self, device_id: int, actor: str) -> bool:
        existed = self.devices.pop(device_id, None) is not None
        if existed:
            self.add_log(actor, "device.delete", f"device:{device_id}", "删除设备")
        return existed

    def share_device(self, device_id: int, target_user_id: int, permissions: list[str], actor: str) -> dict[str, Any]:
        if device_id not in self.devices:
            raise KeyError("Device not found")
        if target_user_id not in self.users:
            raise KeyError("User not found")
        share_id = self._next_id("shares")
        share = {
            "id": share_id,
            "device_id": device_id,
            "target_user_id": target_user_id,
            "permissions": permissions,
            "created_at": utcnow(),
        }
        self.shares[share_id] = share
        self.add_log(actor, "device.share", f"device:{device_id}", f"share to user:{target_user_id}")
        return deepcopy(share)

    def device_status(self, device_id: int) -> dict[str, Any] | None:
        if device_id not in self.devices:
            return None
        return {
            "device_id": device_id,
            "online": self.devices[device_id].get("status") == "online",
            "latency_ms": 28 + device_id * 3,
            "bitrate_kbps": 1200 + device_id * 190,
            "last_seen": utcnow(),
        }

    def list_videos(self, device_id: int | None = None) -> list[dict[str, Any]]:
        videos = [deepcopy(video) for video in self.videos.values()]
        if device_id:
            videos = [video for video in videos if video["device_id"] == device_id]
        return videos

    def add_marker(self, video_id: int, label: str, offset_seconds: int, actor: str) -> dict[str, Any] | None:
        if video_id not in self.videos:
            return None
        marker = {"label": label, "offset_seconds": offset_seconds, "created_at": utcnow(), "created_by": actor}
        self.markers.setdefault(video_id, []).append(marker)
        self.videos[video_id].setdefault("tags", []).append(label)
        self.add_log(actor, "video.marker", f"video:{video_id}", label)
        return marker

    def export_video(self, video_id: int, payload: dict[str, Any], actor: str) -> dict[str, Any] | None:
        if video_id not in self.videos:
            return None
        export_id = f"exp-{video_id}-{int(utcnow().timestamp())}"
        self.add_log(actor, "video.export", f"video:{video_id}", payload.get("format", "mp4"))
        return {
            "video_id": video_id,
            "export_id": export_id,
            "status": "queued",
            "download_url": f"/api/playback/exports/{export_id}",
        }

    def list_alarms(self, acknowledged: bool | None = None) -> list[dict[str, Any]]:
        alarms = [deepcopy(alarm) for alarm in self.alarms.values()]
        if acknowledged is not None:
            alarms = [alarm for alarm in alarms if alarm["acknowledged"] == acknowledged]
        return alarms

    def update_alarm(self, alarm_id: int, acknowledged: bool, actor: str) -> dict[str, Any] | None:
        alarm = self.alarms.get(alarm_id)
        if not alarm:
            return None
        alarm["acknowledged"] = acknowledged
        self.add_log(actor, "alarm.update", f"alarm:{alarm_id}", f"ack={acknowledged}")
        return deepcopy(alarm)

    def create_alarm(self, payload: dict[str, Any]) -> dict[str, Any]:
        alarm_id = self._next_id("alarms")
        alarm = {
            "id": alarm_id,
            "device_id": payload["device_id"],
            "alarm_type": payload.get("alarm_type", "motion"),
            "severity": payload.get("severity", "medium"),
            "message": payload["message"],
            "snapshot_path": payload.get("snapshot_path"),
            "acknowledged": False,
            "created_at": utcnow(),
        }
        self.alarms[alarm_id] = alarm
        return deepcopy(alarm)

    def add_log(self, actor: str, action: str, resource: str, detail: str) -> dict[str, Any]:
        log_id = self._next_id("logs")
        log = {
            "id": log_id,
            "actor": actor,
            "action": action,
            "resource": resource,
            "detail": detail,
            "created_at": utcnow(),
        }
        self.logs[log_id] = log
        return deepcopy(log)

    def list_logs(self) -> list[dict[str, Any]]:
        return sorted((deepcopy(log) for log in self.logs.values()), key=lambda item: item["id"], reverse=True)

