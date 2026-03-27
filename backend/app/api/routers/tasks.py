from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from app.api.deps import DbSession, get_current_user
from app.db.models import GenerationTask, TaskEvent, User
from app.schemas.task import TaskEnqueueResponse, TaskEventView, TaskResponse
from app.services.tasks import get_queue_position, get_retry_after_seconds, get_timeout_hint, retry_task


router = APIRouter(prefix='/tasks', tags=['tasks'])


@router.get('/{task_id}', response_model=TaskResponse)
def get_task(task_id: str, db: DbSession, user: User = Depends(get_current_user)) -> TaskResponse:
    task = db.get(GenerationTask, task_id)
    if not task or task.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Task not found')

    logs = (
        db.execute(select(TaskEvent).where(TaskEvent.task_id == task.id).order_by(TaskEvent.created_at.asc()))
        .scalars()
        .all()
    )
    duration_ms = None
    if task.started_at and task.finished_at:
        duration_ms = int((task.finished_at - task.started_at).total_seconds() * 1000)
    timeout_hint, timeout_hint_message = get_timeout_hint(task)

    return TaskResponse(
        id=task.id,
        task_type=task.task_type,
        target_type=task.target_type,
        target_id=task.target_id,
        campaign_id=task.campaign_id,
        status=task.status,
        progress=task.progress,
        current_stage=task.current_stage,
        error_message=task.error_message,
        report_id=task.report_id,
        started_at=task.started_at,
        finished_at=task.finished_at,
        created_at=task.created_at,
        available_at=task.available_at,
        heartbeat_at=task.heartbeat_at,
        lease_expires_at=task.lease_expires_at,
        attempt_count=task.attempt_count,
        max_attempts=task.max_attempts,
        timeout_seconds=task.timeout_seconds,
        duration_ms=duration_ms,
        queue_position=get_queue_position(db, task),
        retry_after_seconds=get_retry_after_seconds(task),
        can_retry=task.status == 'failed',
        timeout_hint=timeout_hint,
        timeout_hint_message=timeout_hint_message,
        result_payload=task.result_payload,
        logs=[TaskEventView.model_validate(item) for item in logs],
    )


@router.post('/{task_id}/retry', response_model=TaskEnqueueResponse)
def retry_failed_task(task_id: str, db: DbSession, user: User = Depends(get_current_user)) -> TaskEnqueueResponse:
    task = db.get(GenerationTask, task_id)
    if not task or task.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Task not found')
    try:
        task = retry_task(db, task=task)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    return TaskEnqueueResponse(
        task_id=task.id,
        task_type=task.task_type,
        status=task.status,
        progress=task.progress,
        current_stage=task.current_stage,
        queue_position=get_queue_position(db, task),
        retry_after_seconds=get_retry_after_seconds(task),
    )
