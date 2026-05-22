from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.app.api.dependencies import get_repo, require_permission
from backend.app.schemas.common import OperationLog
from backend.app.schemas.video import AlarmOut, AlarmUpdate
from backend.app.services.repository import InMemoryRepository


router = APIRouter(tags=["alarms"])


@router.get("/alarms", response_model=list[AlarmOut])
def list_alarms(
    acknowledged: bool | None = Query(default=None),
    repo: InMemoryRepository = Depends(get_repo),
    user=Depends(require_permission("alarm:read")),
):
    return [AlarmOut(**alarm) for alarm in repo.list_alarms(acknowledged)]


@router.patch("/alarms/{alarm_id}", response_model=AlarmOut)
def update_alarm(
    alarm_id: int,
    payload: AlarmUpdate,
    repo: InMemoryRepository = Depends(get_repo),
    user=Depends(require_permission("alarm:ack")),
):
    alarm = repo.update_alarm(alarm_id, payload.acknowledged, actor=user["username"])
    if not alarm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alarm not found")
    return AlarmOut(**alarm)


@router.get("/logs", response_model=list[OperationLog])
def list_logs(repo: InMemoryRepository = Depends(get_repo), user=Depends(require_permission("logs:read"))):
    return [OperationLog(**log) for log in repo.list_logs()]

