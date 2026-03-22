from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.report import RetrievalPreviewResponse


class BrandProfileView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    brand_name: str
    product_name: str
    status: str
    created_at: datetime


class ProjectWorkspaceView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    brand_profile_id: str
    title: str
    status: str
    created_at: datetime


class KnowledgeTagView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    knowledge_base_id: str
    name: str
    created_at: datetime


class KnowledgeFolderView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    knowledge_base_id: str
    parent_id: str | None = None
    name: str
    created_at: datetime


class KnowledgeBaseCreateRequest(BaseModel):
    brand_name: str | None = None
    product_name: str | None = None
    workspace_title: str | None = None
    name: str
    kind: str = 'asset'
    source_type: str = 'brand_material'
    description: str | None = None

class KnowledgeBaseView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    brand_profile_id: str | None = None
    project_workspace_id: str | None = None
    brand_name: str | None = None
    product_name: str | None = None
    workspace_title: str | None = None
    name: str
    kind: str
    source_type: str
    version: int
    status: str
    is_active: bool
    description: str | None = None
    last_indexed_at: datetime | None = None
    created_at: datetime
    document_count: int = 0
    folder_count: int = 0
    tag_count: int = 0


class KnowledgeDocumentView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    knowledge_base_id: str
    knowledge_base_name: str | None = None
    folder_id: str | None = None
    folder_name: str | None = None
    campaign_id: str | None = None
    asset_id: str | None = None
    source_id: str
    source_label: str
    source_type: str
    mime_type: str | None = None
    version: int
    content_hash: str
    parsing_status: str
    chunk_count: int
    is_active: bool
    tags: list[KnowledgeTagView] = Field(default_factory=list)
    created_at: datetime


class KnowledgeFolderNode(BaseModel):
    id: str
    knowledge_base_id: str
    parent_id: str | None = None
    name: str
    children: list['KnowledgeFolderNode'] = Field(default_factory=list)
    documents: list[KnowledgeDocumentView] = Field(default_factory=list)


class KnowledgeBaseTreeItem(BaseModel):
    knowledge_base: KnowledgeBaseView
    tags: list[KnowledgeTagView] = Field(default_factory=list)
    folders: list[KnowledgeFolderNode] = Field(default_factory=list)
    unfiled_documents: list[KnowledgeDocumentView] = Field(default_factory=list)


class KnowledgeBaseDetailResponse(BaseModel):
    knowledge_base: KnowledgeBaseView
    brand_profile: BrandProfileView | None = None
    workspace: ProjectWorkspaceView | None = None
    folders: list[KnowledgeFolderView] = Field(default_factory=list)
    tags: list[KnowledgeTagView] = Field(default_factory=list)
    documents: list[KnowledgeDocumentView] = Field(default_factory=list)


class KnowledgeBaseListResponse(BaseModel):
    items: list[KnowledgeBaseView] = Field(default_factory=list)


class KnowledgeBaseTreeResponse(BaseModel):
    items: list[KnowledgeBaseTreeItem] = Field(default_factory=list)


class KnowledgeBaseToggleRequest(BaseModel):
    is_active: bool


class KnowledgeBaseReindexResponse(BaseModel):
    knowledge_base_id: str
    document_count: int
    chunk_count: int


class KnowledgePreviewRequest(BaseModel):
    query: str
    limit: int = 6
    stage: str = 'general'


class KnowledgePreviewResponse(BaseModel):
    knowledge_base_id: str
    preview: RetrievalPreviewResponse


class KnowledgeFolderCreateRequest(BaseModel):
    name: str
    parent_id: str | None = None


class KnowledgeFolderUpdateRequest(BaseModel):
    name: str | None = None
    parent_id: str | None = None


class KnowledgeTagCreateRequest(BaseModel):
    name: str


class KnowledgeDocumentUpdateRequest(BaseModel):
    folder_id: str | None = None
    tag_ids: list[str] | None = None
    is_active: bool | None = None


class KnowledgeDocumentSearchResponse(BaseModel):
    items: list[KnowledgeDocumentView] = Field(default_factory=list)


KnowledgeFolderNode.model_rebuild()