from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CampaignCreate(BaseModel):
    brand_name: str
    product_name: str
    core_selling_points: str
    target_audience: str
    price_band: str
    competitors: str | None = None
    marketing_goal: str
    notes: str | None = None
    workspace_title: str | None = None
    knowledge_document_ids: list[str] = Field(default_factory=list)


class CampaignResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    brand_name: str
    product_name: str
    core_selling_points: str
    target_audience: str
    price_band: str
    competitors: str | None
    marketing_goal: str
    notes: str | None
    status: str
    created_at: datetime
    brand_profile_id: str | None = None
    project_workspace_id: str | None = None
    selected_document_count: int = 0


class AssetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    file_name: str
    file_type: str
    mime_type: str | None
    parsing_status: str
    extracted_text: str | None
    knowledge_document_id: str | None = None


class GenerateTaskResponse(BaseModel):
    task_id: str
    status: str
    progress: int
    current_stage: str