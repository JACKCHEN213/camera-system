from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import create_app


def make_client() -> TestClient:
    return TestClient(create_app())


def login(client: TestClient, username: str = "admin", password: str = "admin123") -> dict:
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    payload = response.json()
    assert payload["access_token"]
    return {"Authorization": f"Bearer {payload['access_token']}"}


def test_health_and_auth_flow():
    client = make_client()
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    missing = client.get("/api/devices")
    assert missing.status_code == 401

    headers = login(client)
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["username"] == "admin"

    check = client.post("/api/auth/verify", headers=headers, json={"permission": "device:create"})
    assert check.status_code == 200
    assert check.json()["allowed"] is True


def test_public_pages_are_split_between_login_and_app():
    client = make_client()

    root = client.get("/")
    assert root.status_code == 200
    assert 'id="loginForm"' in root.text
    assert 'id="videoGrid"' not in root.text

    login_page = client.get("/login")
    assert login_page.status_code == 200
    assert 'id="loginForm"' in login_page.text

    app_page = client.get("/app")
    assert app_page.status_code == 200
    assert 'class="app-page"' in app_page.text
    assert 'id="videoGrid"' in app_page.text
    assert 'id="loginModal"' not in app_page.text


def test_device_crud_and_share():
    client = make_client()
    headers = login(client)

    create = client.post(
        "/api/devices",
        headers=headers,
        json={
            "name": "测试摄像头",
            "location": "测试区",
            "device_type": "camera",
            "protocol": "RTSP",
            "stream_url": "rtsp://example.local/live",
            "metadata": {"channel": 9},
            "enabled": True,
        },
    )
    assert create.status_code == 201
    device = create.json()
    assert device["status"] == "online"

    status = client.get(f"/api/devices/{device['id']}/status", headers=headers)
    assert status.status_code == 200
    assert status.json()["online"] is True

    update = client.patch(f"/api/devices/{device['id']}", headers=headers, json={"enabled": False})
    assert update.status_code == 200
    assert update.json()["status"] == "disabled"

    share = client.post(
        f"/api/devices/{device['id']}/share",
        headers=headers,
        json={"target_user_id": 2, "permissions": ["view", "operate"]},
    )
    assert share.status_code == 200
    assert share.json()["permissions"] == ["view", "operate"]

    delete = client.delete(f"/api/devices/{device['id']}", headers=headers)
    assert delete.status_code == 200


def test_stream_controls_and_snapshot():
    client = make_client()
    headers = login(client)

    devices = client.get("/api/devices", headers=headers).json()
    device_id = devices[0]["id"]

    layouts = client.get("/api/streams/layouts", headers=headers)
    assert layouts.status_code == 200
    assert 9 in layouts.json()["layouts"]

    ptz = client.post(f"/api/streams/{device_id}/ptz", headers=headers, json={"direction": "left", "speed": 4})
    assert ptz.status_code == 200
    assert ptz.json()["accepted"] is True

    quality = client.post(f"/api/streams/{device_id}/quality", headers=headers, json={"profile": "hd"})
    assert quality.status_code == 200
    assert quality.json()["detail"]["profile"] == "hd"

    zoom = client.post(f"/api/streams/{device_id}/zoom", headers=headers, json={"zoom": 2.5})
    assert zoom.status_code == 200

    talk = client.post(f"/api/streams/{device_id}/talk", headers=headers, json={"enabled": True, "codec": "opus"})
    assert talk.status_code == 200

    snapshot = client.post(f"/api/streams/{device_id}/snapshot", headers=headers, json={})
    assert snapshot.status_code == 200
    snapshot_path = Path(snapshot.json()["local_path"])
    assert snapshot_path.exists()


def test_playback_alarm_logs_and_users():
    client = make_client()
    headers = login(client)

    videos = client.get("/api/playback/videos?bucket=day", headers=headers)
    assert videos.status_code == 200
    video_id = videos.json()[0]["id"]

    marker = client.post(
        f"/api/playback/videos/{video_id}/markers",
        headers=headers,
        json={"label": "测试标记", "offset_seconds": 12},
    )
    assert marker.status_code == 200

    export = client.post(
        f"/api/playback/videos/{video_id}/export",
        headers=headers,
        json={"start_offset_seconds": 0, "format": "mp4"},
    )
    assert export.status_code == 200
    assert export.json()["status"] == "queued"

    create_user = client.post(
        "/api/users",
        headers=headers,
        json={
            "username": "viewer01",
            "password": "Viewer123",
            "display_name": "观察员01",
            "roles": ["viewer"],
        },
    )
    assert create_user.status_code == 201
    user_id = create_user.json()["id"]

    update_user = client.patch(f"/api/users/{user_id}", headers=headers, json={"is_active": False})
    assert update_user.status_code == 200
    assert update_user.json()["is_active"] is False

    alarms = client.get("/api/alarms", headers=headers)
    assert alarms.status_code == 200
    alarm_id = alarms.json()[0]["id"]

    ack = client.patch(f"/api/alarms/{alarm_id}", headers=headers, json={"acknowledged": True})
    assert ack.status_code == 200
    assert ack.json()["acknowledged"] is True

    logs = client.get("/api/logs", headers=headers)
    assert logs.status_code == 200
    assert len(logs.json()) >= 1


def test_operator_permission_boundary():
    client = make_client()
    headers = login(client, "operator", "operator123")

    can_read = client.get("/api/devices", headers=headers)
    assert can_read.status_code == 200

    cannot_create_user = client.post(
        "/api/users",
        headers=headers,
        json={
            "username": "baduser",
            "password": "BadUser123",
            "display_name": "Bad",
            "roles": ["viewer"],
        },
    )
    assert cannot_create_user.status_code == 403
