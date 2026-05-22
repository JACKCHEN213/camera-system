from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BASE_DIR.parent


@dataclass
class Settings:
    app_name: str = "Intelligent Video Surveillance Platform"
    environment: str = "development"
    auth_secret: str = "change-me-in-production"
    auth_token_ttl_minutes: int = 480
    database_url: str = "mysql+aiomysql://surv:surv@127.0.0.1:3306/surveillance"
    cors_origins: list[str] = field(default_factory=lambda: ["*"])
    storage_root: Path = BASE_DIR / "storage"
    snapshot_dir: Path = BASE_DIR / "storage" / "snapshots"
    recording_dir: Path = BASE_DIR / "storage" / "recordings"
    recording_mode: str = "motion"
    retention_days: int = 30
    archive_after_days: int = 7
    enabled_plugins: list[str] = field(default_factory=lambda: ["motion_detection", "rtsp_gateway"])
    quality_profiles: dict[str, dict[str, Any]] = field(
        default_factory=lambda: {
            "fluent": {"width": 640, "height": 360, "bitrate": "700k"},
            "standard": {"width": 1280, "height": 720, "bitrate": "1800k"},
            "hd": {"width": 1920, "height": 1080, "bitrate": "3600k"},
        }
    )


def _load_structured_file(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    if path.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml  # type: ignore
        except Exception as exc:  # pragma: no cover - depends on optional dependency
            raise RuntimeError(f"YAML config requires PyYAML: {path}") from exc
        data = yaml.safe_load(text) or {}
        if not isinstance(data, dict):
            raise ValueError(f"YAML config must contain an object: {path}")
        return data
    raise ValueError(f"Unsupported config file type: {path}")


def _coerce_path(value: str | Path) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = (PROJECT_DIR / path).resolve()
    return path


def load_settings(config_dir: str | Path | None = None) -> Settings:
    config_path = Path(config_dir) if config_dir else BASE_DIR / "config"
    raw: dict[str, Any] = {}
    for filename in ("app.json", "app.yaml", "app.yml"):
        raw.update(_load_structured_file(config_path / filename))

    env_database = os.getenv("SURVEILLANCE_DATABASE_URL")
    env_secret = os.getenv("SURVEILLANCE_AUTH_SECRET")
    if env_database:
        raw["database_url"] = env_database
    if env_secret:
        raw["auth_secret"] = env_secret

    valid_fields = {item.name for item in fields(Settings)}
    settings = Settings(**{key: value for key, value in raw.items() if key in valid_fields})
    settings.storage_root = _coerce_path(settings.storage_root)
    settings.snapshot_dir = _coerce_path(settings.snapshot_dir)
    settings.recording_dir = _coerce_path(settings.recording_dir)
    settings.snapshot_dir.mkdir(parents=True, exist_ok=True)
    settings.recording_dir.mkdir(parents=True, exist_ok=True)
    return settings


def load_modules(config_dir: str | Path | None = None) -> dict[str, Any]:
    config_path = Path(config_dir) if config_dir else BASE_DIR / "config"
    modules = _load_structured_file(config_path / "modules.json")
    if not modules:
        modules = {
            "slots": {
                "video_ingest": ["rtsp_gateway", "http_stream_gateway"],
                "analytics": ["motion_detection"],
                "notification": ["browser_push"],
            }
        }
    return modules
