from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from app.api.deps import DbSession, get_current_user
from app.db.models import GenerationTask, TaskEvent, User
from app.schemas.task import TaskEventView, TaskResponse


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

    return TaskResponse(
        id=task.id,
        campaign_id=task.campaign_id,
        status=task.status,
        progress=task.progress,
        current_stage=task.current_stage,
        error_message=task.error_message,
        report_id=task.report_id,
        started_at=task.started_at,
        finished_at=task.finished_at,
        created_at=task.created_at,
        duration_ms=duration_ms,
        logs=[TaskEventView.model_validate(item) for item in logs],
    )
