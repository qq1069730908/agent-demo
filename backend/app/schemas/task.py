from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TaskEventView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    stage: str
    progress: int
    event_type: str
    message: str | None
    created_at: datetime


class TaskEnqueueResponse(BaseModel):
    task_id: str
    task_type: str
    status: str
    progress: int
    current_stage: str
    queue_position: int | None = None
    retry_after_seconds: int | None = None


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_type: str
    target_type: str
    target_id: str
    campaign_id: str | None = None
    status: str
    progress: int
    current_stage: str
    error_message: str | None
    report_id: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime
    available_at: datetime | None = None
    heartbeat_at: datetime | None = None
    lease_expires_at: datetime | None = None
    attempt_count: int = 0
    max_attempts: int = 0
    timeout_seconds: int = 0
    duration_ms: int | None = None
    queue_position: int | None = None
    retry_after_seconds: int | None = None
    can_retry: bool = False
    timeout_hint: bool = False
    timeout_hint_message: str | None = None
    result_payload: dict[str, object] | None = None
    logs: list[TaskEventView] = Field(default_factory=list)
