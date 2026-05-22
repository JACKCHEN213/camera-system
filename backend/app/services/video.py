from __future__ import annotations

import base64
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.app.core.config import Settings


TRANSPARENT_PIXEL = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAFgwJ/"
    "l0wG3QAAAABJRU5ErkJggg=="
)


class VideoStreamService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def ffmpeg_hls_command(self, input_url: str, output_dir: str, profile: str = "standard") -> list[str]:
        quality = self.settings.quality_profiles.get(profile, self.settings.quality_profiles["standard"])
        return [
            "ffmpeg",
            "-rtsp_transport",
            "tcp",
            "-i",
            input_url,
            "-vf",
            f"scale={quality['width']}:{quality['height']}",
            "-b:v",
            quality["bitrate"],
            "-f",
            "hls",
            "-hls_time",
            "2",
            "-hls_list_size",
            "6",
            str(Path(output_dir) / "index.m3u8"),
        ]

    def control_ptz(self, device_id: int, direction: str, speed: int) -> dict[str, Any]:
        return {"device_id": device_id, "direction": direction, "speed": speed, "transport": "ONVIF"}

    def switch_quality(self, device_id: int, profile: str) -> dict[str, Any]:
        return {"device_id": device_id, "profile": profile, "settings": self.settings.quality_profiles[profile]}

    def set_zoom(self, device_id: int, zoom: float) -> dict[str, Any]:
        return {"device_id": device_id, "zoom": zoom}

    def set_talkback(self, device_id: int, enabled: bool, codec: str) -> dict[str, Any]:
        return {"device_id": device_id, "enabled": enabled, "codec": codec}

    def capture_snapshot(self, device_id: int, cloud_backup: bool = True) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        filename = f"device-{device_id}-{int(now.timestamp())}.png"
        path = self.settings.snapshot_dir / filename
        path.write_bytes(base64.b64decode(TRANSPARENT_PIXEL))
        return {
            "device_id": device_id,
            "saved": True,
            "local_path": str(path),
            "cloud_backup": cloud_backup,
            "created_at": now,
        }


class MotionDetectionService:
    def detect_motion_score(self, previous_frame: Any, current_frame: Any) -> float:
        if not hasattr(previous_frame, "shape") or not hasattr(current_frame, "shape"):
            if previous_frame == current_frame:
                return 0.0
            return 1.0
        try:
            import cv2  # type: ignore
            import numpy as np  # type: ignore
        except Exception:
            if previous_frame == current_frame:
                return 0.0
            return 1.0

        prev_gray = cv2.cvtColor(previous_frame, cv2.COLOR_BGR2GRAY)
        curr_gray = cv2.cvtColor(current_frame, cv2.COLOR_BGR2GRAY)
        diff = cv2.absdiff(prev_gray, curr_gray)
        _, thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
        score = float(np.count_nonzero(thresh)) / float(thresh.size)
        return score

    def should_alarm(self, motion_score: float, threshold: float = 0.025) -> bool:
        return motion_score >= threshold


class StoragePolicyService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def plan_for_file(self, age_days: int, size_mb: float) -> str:
        if age_days >= self.settings.retention_days:
            return "delete"
        if age_days >= self.settings.archive_after_days or size_mb > 1024:
            return "archive"
        return "keep"
