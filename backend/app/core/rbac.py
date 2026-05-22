from __future__ import annotations


ROLE_PERMISSIONS: dict[str, set[str]] = {
    "admin": {
        "device:create",
        "device:delete",
        "device:manage",
        "device:operate",
        "device:read",
        "device:share",
        "logs:read",
        "playback:export",
        "playback:read",
        "stream:control",
        "user:create",
        "user:delete",
        "user:manage",
        "user:read",
        "alarm:ack",
        "alarm:read",
    },
    "operator": {
        "device:operate",
        "device:read",
        "playback:export",
        "playback:read",
        "stream:control",
        "alarm:ack",
        "alarm:read",
    },
    "viewer": {
        "device:read",
        "playback:read",
        "alarm:read",
    },
}


def permissions_for_roles(roles: list[str]) -> set[str]:
    permissions: set[str] = set()
    for role in roles:
        permissions.update(ROLE_PERMISSIONS.get(role, set()))
    return permissions


def has_permission(roles: list[str], permission: str) -> bool:
    return permission in permissions_for_roles(roles)


def list_roles() -> dict[str, list[str]]:
    return {role: sorted(permissions) for role, permissions in ROLE_PERMISSIONS.items()}

