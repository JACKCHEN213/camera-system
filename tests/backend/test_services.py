from datetime import timedelta

import pytest

from backend.app.core.config import Settings
from backend.app.core.rbac import has_permission, permissions_for_roles
from backend.app.core.security import create_access_token, hash_password, verify_access_token, verify_password
from backend.app.services.repository import InMemoryRepository
from backend.app.services.video import MotionDetectionService, StoragePolicyService, VideoStreamService


def test_password_hashing_and_token_roundtrip():
    stored = hash_password("secret-pass")
    assert verify_password("secret-pass", stored)
    assert not verify_password("wrong-pass", stored)

    token = create_access_token("alice", ["viewer"], "secret", ttl_minutes=5)
    payload = verify_access_token(token, "secret")
    assert payload["sub"] == "alice"
    assert payload["roles"] == ["viewer"]

    with pytest.raises(ValueError):
        verify_access_token(token, "other-secret")


def test_rbac_matrix():
    assert has_permission(["admin"], "device:create")
    assert has_permission(["operator"], "stream:control")
    assert not has_permission(["viewer"], "stream:control")
    assert "alarm:read" in permissions_for_roles(["viewer"])


def test_repository_auth_and_device_lifecycle():
    repo = InMemoryRepository()
    assert repo.authenticate("admin", "admin123")["username"] == "admin"
    assert repo.authenticate("admin", "wrong") is None

    device = repo.create_device(
        {
            "name": "Repo Cam",
            "location": "Lab",
            "stream_url": "rtsp://repo.local/live",
            "metadata": {},
            "enabled": True,
        },
        actor="test",
    )
    assert repo.device_status(device["id"])["online"] is True
    assert repo.update_device(device["id"], {"enabled": False}, actor="test")["status"] == "disabled"
    assert repo.delete_device(device["id"], actor="test") is True


def test_video_services(tmp_path):
    settings = Settings(snapshot_dir=tmp_path / "snapshots", recording_dir=tmp_path / "recordings")
    settings.snapshot_dir.mkdir()
    settings.recording_dir.mkdir()

    video = VideoStreamService(settings)
    command = video.ffmpeg_hls_command("rtsp://demo/live", str(tmp_path), "fluent")
    assert command[0] == "ffmpeg"
    assert "index.m3u8" in command[-1]

    snapshot = video.capture_snapshot(7)
    assert snapshot["saved"] is True
    assert (tmp_path / "snapshots").exists()

    storage = StoragePolicyService(Settings(retention_days=30, archive_after_days=7))
    assert storage.plan_for_file(age_days=1, size_mb=10) == "keep"
    assert storage.plan_for_file(age_days=9, size_mb=10) == "archive"
    assert storage.plan_for_file(age_days=31, size_mb=10) == "delete"


def test_motion_detection_without_cv_objects():
    service = MotionDetectionService()
    assert service.detect_motion_score("a", "a") == 0.0
    assert service.detect_motion_score("a", "b") in (1.0, pytest.approx(1.0))
    assert service.should_alarm(0.04)
    assert not service.should_alarm(0.001)

