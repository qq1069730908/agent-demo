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


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    campaign_id: str
    status: str
    progress: int
    current_stage: str
    error_message: str | None
    report_id: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime
    duration_ms: int | None = None
    logs: list[TaskEventView] = Field(default_factory=list)
