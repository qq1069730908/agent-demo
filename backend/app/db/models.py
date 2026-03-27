from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base



def utcnow() -> datetime:
    return datetime.now(UTC)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class User(TimestampMixin, Base):
    __tablename__ = 'users'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    openid: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    nickname: Mapped[str] = mapped_column(String(64), default='本地工作区')
    avatar_url: Mapped[str | None] = mapped_column(String(512), nullable=True)

    campaigns: Mapped[list[Campaign]] = relationship(back_populates='user')
    tasks: Mapped[list[GenerationTask]] = relationship(back_populates='user')
    reports: Mapped[list[Report]] = relationship(back_populates='user')
    brand_profiles: Mapped[list[BrandProfile]] = relationship(back_populates='user', cascade='all, delete-orphan')
    project_workspaces: Mapped[list[ProjectWorkspace]] = relationship(back_populates='user', cascade='all, delete-orphan')
    knowledge_bases: Mapped[list[KnowledgeBase]] = relationship(back_populates='user', cascade='all, delete-orphan')
    feedback_entries: Mapped[list[ReportFeedback]] = relationship(back_populates='user', cascade='all, delete-orphan')


class Campaign(TimestampMixin, Base):
    __tablename__ = 'campaigns'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    brand_name: Mapped[str] = mapped_column(String(128))
    product_name: Mapped[str] = mapped_column(String(128))
    core_selling_points: Mapped[str] = mapped_column(Text)
    target_audience: Mapped[str] = mapped_column(Text)
    price_band: Mapped[str] = mapped_column(String(128))
    competitors: Mapped[str | None] = mapped_column(Text, nullable=True)
    marketing_goal: Mapped[str] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default='draft')

    user: Mapped[User] = relationship(back_populates='campaigns')
    assets: Mapped[list[Asset]] = relationship(back_populates='campaign', cascade='all, delete-orphan')
    tasks: Mapped[list[GenerationTask]] = relationship(back_populates='campaign', cascade='all, delete-orphan')
    reports: Mapped[list[Report]] = relationship(back_populates='campaign', cascade='all, delete-orphan')
    chat_sessions: Mapped[list[ChatSession]] = relationship(back_populates='campaign', cascade='all, delete-orphan')
    knowledge_documents: Mapped[list[KnowledgeDocument]] = relationship(back_populates='campaign', cascade='all, delete-orphan')
    knowledge_selections: Mapped[list[CampaignKnowledgeSelection]] = relationship(back_populates='campaign', cascade='all, delete-orphan')
    workspace_link: Mapped[CampaignWorkspaceLink | None] = relationship(back_populates='campaign', uselist=False, cascade='all, delete-orphan')


class Asset(TimestampMixin, Base):
    __tablename__ = 'assets'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    campaign_id: Mapped[str] = mapped_column(ForeignKey('campaigns.id'), index=True)
    file_name: Mapped[str] = mapped_column(String(255))
    file_type: Mapped[str] = mapped_column(String(32))
    mime_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    storage_path: Mapped[str] = mapped_column(String(512))
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    parsing_status: Mapped[str] = mapped_column(String(32), default='pending')

    campaign: Mapped[Campaign] = relationship(back_populates='assets')
    knowledge_documents: Mapped[list[KnowledgeDocument]] = relationship(back_populates='asset')


class BrandProfile(TimestampMixin, Base):
    __tablename__ = 'brand_profiles'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    brand_name: Mapped[str] = mapped_column(String(128))
    product_name: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(32), default='active')
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    user: Mapped[User] = relationship(back_populates='brand_profiles')
    project_workspaces: Mapped[list[ProjectWorkspace]] = relationship(back_populates='brand_profile', cascade='all, delete-orphan')
    knowledge_bases: Mapped[list[KnowledgeBase]] = relationship(back_populates='brand_profile', cascade='all, delete-orphan')
    campaign_links: Mapped[list[CampaignWorkspaceLink]] = relationship(back_populates='brand_profile', cascade='all, delete-orphan')


class ProjectWorkspace(TimestampMixin, Base):
    __tablename__ = 'project_workspaces'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    brand_profile_id: Mapped[str] = mapped_column(ForeignKey('brand_profiles.id'), index=True)
    title: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(32), default='active')

    user: Mapped[User] = relationship(back_populates='project_workspaces')
    brand_profile: Mapped[BrandProfile] = relationship(back_populates='project_workspaces')
    knowledge_bases: Mapped[list[KnowledgeBase]] = relationship(back_populates='project_workspace', cascade='all, delete-orphan')
    campaign_links: Mapped[list[CampaignWorkspaceLink]] = relationship(back_populates='project_workspace', cascade='all, delete-orphan')


class CampaignWorkspaceLink(TimestampMixin, Base):
    __tablename__ = 'campaign_workspace_links'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    campaign_id: Mapped[str] = mapped_column(ForeignKey('campaigns.id'), index=True, unique=True)
    brand_profile_id: Mapped[str] = mapped_column(ForeignKey('brand_profiles.id'), index=True)
    project_workspace_id: Mapped[str] = mapped_column(ForeignKey('project_workspaces.id'), index=True)

    campaign: Mapped[Campaign] = relationship(back_populates='workspace_link')
    brand_profile: Mapped[BrandProfile] = relationship(back_populates='campaign_links')
    project_workspace: Mapped[ProjectWorkspace] = relationship(back_populates='campaign_links')


class KnowledgeBase(TimestampMixin, Base):
    __tablename__ = 'knowledge_bases'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    brand_profile_id: Mapped[str | None] = mapped_column(ForeignKey('brand_profiles.id'), nullable=True, index=True)
    project_workspace_id: Mapped[str | None] = mapped_column(ForeignKey('project_workspaces.id'), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    kind: Mapped[str] = mapped_column(String(32), default='asset')
    source_type: Mapped[str] = mapped_column(String(32), default='brand_material')
    version: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(32), default='active')
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_indexed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates='knowledge_bases')
    brand_profile: Mapped[BrandProfile | None] = relationship(back_populates='knowledge_bases')
    project_workspace: Mapped[ProjectWorkspace | None] = relationship(back_populates='knowledge_bases')
    documents: Mapped[list[KnowledgeDocument]] = relationship(back_populates='knowledge_base', cascade='all, delete-orphan')
    folders: Mapped[list[KnowledgeFolder]] = relationship(back_populates='knowledge_base', cascade='all, delete-orphan')
    tags: Mapped[list[KnowledgeTag]] = relationship(back_populates='knowledge_base', cascade='all, delete-orphan')


class KnowledgeFolder(TimestampMixin, Base):
    __tablename__ = 'knowledge_folders'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    knowledge_base_id: Mapped[str] = mapped_column(ForeignKey('knowledge_bases.id'), index=True)
    parent_id: Mapped[str | None] = mapped_column(ForeignKey('knowledge_folders.id'), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(255))

    knowledge_base: Mapped[KnowledgeBase] = relationship(back_populates='folders')
    parent: Mapped[KnowledgeFolder | None] = relationship(remote_side='KnowledgeFolder.id', back_populates='children')
    children: Mapped[list[KnowledgeFolder]] = relationship(back_populates='parent', cascade='all, delete-orphan')
    documents: Mapped[list[KnowledgeDocument]] = relationship(back_populates='folder')


class KnowledgeTag(TimestampMixin, Base):
    __tablename__ = 'knowledge_tags'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    knowledge_base_id: Mapped[str] = mapped_column(ForeignKey('knowledge_bases.id'), index=True)
    name: Mapped[str] = mapped_column(String(128))

    knowledge_base: Mapped[KnowledgeBase] = relationship(back_populates='tags')
    document_links: Mapped[list[KnowledgeDocumentTag]] = relationship(back_populates='tag', cascade='all, delete-orphan')


class KnowledgeDocument(TimestampMixin, Base):
    __tablename__ = 'knowledge_documents'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    knowledge_base_id: Mapped[str] = mapped_column(ForeignKey('knowledge_bases.id'), index=True)
    folder_id: Mapped[str | None] = mapped_column(ForeignKey('knowledge_folders.id'), nullable=True, index=True)
    campaign_id: Mapped[str | None] = mapped_column(ForeignKey('campaigns.id'), nullable=True, index=True)
    asset_id: Mapped[str | None] = mapped_column(ForeignKey('assets.id'), nullable=True, index=True)
    source_id: Mapped[str] = mapped_column(String(255), index=True)
    source_label: Mapped[str] = mapped_column(String(255))
    source_type: Mapped[str] = mapped_column(String(32), default='asset')
    mime_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    content_hash: Mapped[str] = mapped_column(String(64), index=True)
    parsing_status: Mapped[str] = mapped_column(String(32), default='parsed')
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    knowledge_base: Mapped[KnowledgeBase] = relationship(back_populates='documents')
    folder: Mapped[KnowledgeFolder | None] = relationship(back_populates='documents')
    campaign: Mapped[Campaign | None] = relationship(back_populates='knowledge_documents')
    asset: Mapped[Asset | None] = relationship(back_populates='knowledge_documents')
    tag_links: Mapped[list[KnowledgeDocumentTag]] = relationship(back_populates='document', cascade='all, delete-orphan')
    selection_links: Mapped[list[CampaignKnowledgeSelection]] = relationship(back_populates='knowledge_document', cascade='all, delete-orphan')


class KnowledgeDocumentTag(TimestampMixin, Base):
    __tablename__ = 'knowledge_document_tags'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    knowledge_document_id: Mapped[str] = mapped_column(ForeignKey('knowledge_documents.id'), index=True)
    knowledge_tag_id: Mapped[str] = mapped_column(ForeignKey('knowledge_tags.id'), index=True)

    document: Mapped[KnowledgeDocument] = relationship(back_populates='tag_links')
    tag: Mapped[KnowledgeTag] = relationship(back_populates='document_links')


class CampaignKnowledgeSelection(TimestampMixin, Base):
    __tablename__ = 'campaign_knowledge_selections'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    campaign_id: Mapped[str] = mapped_column(ForeignKey('campaigns.id'), index=True)
    knowledge_document_id: Mapped[str] = mapped_column(ForeignKey('knowledge_documents.id'), index=True)

    campaign: Mapped[Campaign] = relationship(back_populates='knowledge_selections')
    knowledge_document: Mapped[KnowledgeDocument] = relationship(back_populates='selection_links')


class GenerationTask(TimestampMixin, Base):
    __tablename__ = 'generation_tasks'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    campaign_id: Mapped[str | None] = mapped_column(ForeignKey('campaigns.id'), nullable=True, index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    task_type: Mapped[str] = mapped_column(String(32), default='generate_report', index=True)
    target_type: Mapped[str] = mapped_column(String(32), default='campaign')
    target_id: Mapped[str] = mapped_column(String(36), index=True)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    result_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default='queued', index=True)
    progress: Mapped[int] = mapped_column(Integer, default=0)
    current_stage: Mapped[str] = mapped_column(String(64), default='queued')
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=900)
    available_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    report_id: Mapped[str | None] = mapped_column(ForeignKey('reports.id'), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    campaign: Mapped[Campaign | None] = relationship(back_populates='tasks')
    user: Mapped[User] = relationship(back_populates='tasks')
    report_link: Mapped[Report | None] = relationship(foreign_keys=[report_id])
    events: Mapped[list[TaskEvent]] = relationship(back_populates='task', cascade='all, delete-orphan')


class TaskEvent(Base):
    __tablename__ = 'task_events'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    task_id: Mapped[str] = mapped_column(ForeignKey('generation_tasks.id'), index=True)
    stage: Mapped[str] = mapped_column(String(64))
    progress: Mapped[int] = mapped_column(Integer, default=0)
    event_type: Mapped[str] = mapped_column(String(32), default='progress')
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    task: Mapped[GenerationTask] = relationship(back_populates='events')


class Report(TimestampMixin, Base):
    __tablename__ = 'reports'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    campaign_id: Mapped[str] = mapped_column(ForeignKey('campaigns.id'), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    title: Mapped[str] = mapped_column(String(255))
    payload: Mapped[dict] = mapped_column(JSON)
    summary_markdown: Mapped[str] = mapped_column(Text)

    campaign: Mapped[Campaign] = relationship(back_populates='reports')
    user: Mapped[User] = relationship(back_populates='reports')
    chat_sessions: Mapped[list[ChatSession]] = relationship(back_populates='report', cascade='all, delete-orphan')
    versions: Mapped[list[ReportVersion]] = relationship(back_populates='report', cascade='all, delete-orphan')
    feedback_entries: Mapped[list[ReportFeedback]] = relationship(back_populates='report', cascade='all, delete-orphan')


class ReportVersion(TimestampMixin, Base):
    __tablename__ = 'report_versions'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    report_id: Mapped[str] = mapped_column(ForeignKey('reports.id'), index=True)
    version_no: Mapped[int] = mapped_column(Integer, default=1)
    source_type: Mapped[str] = mapped_column(String(32), default='initial')
    title: Mapped[str] = mapped_column(String(255))
    payload: Mapped[dict] = mapped_column(JSON)
    summary_markdown: Mapped[str] = mapped_column(Text)
    prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    editor_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    report: Mapped[Report] = relationship(back_populates='versions')
    feedback_entries: Mapped[list[ReportFeedback]] = relationship(back_populates='version')


class ReportFeedback(TimestampMixin, Base):
    __tablename__ = 'report_feedback'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    report_id: Mapped[str] = mapped_column(ForeignKey('reports.id'), index=True)
    version_id: Mapped[str | None] = mapped_column(ForeignKey('report_versions.id'), nullable=True, index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    target_type: Mapped[str] = mapped_column(String(32), default='report')
    target_key: Mapped[str] = mapped_column(String(255), default='report')
    rating: Mapped[str] = mapped_column(String(32), default='useful')
    adopted: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    title_usable: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    selected_note_card_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    needs_rewrite: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    report: Mapped[Report] = relationship(back_populates='feedback_entries')
    version: Mapped[ReportVersion | None] = relationship(back_populates='feedback_entries')
    user: Mapped[User] = relationship(back_populates='feedback_entries')


class ChatSession(TimestampMixin, Base):
    __tablename__ = 'chat_sessions'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    report_id: Mapped[str] = mapped_column(ForeignKey('reports.id'), index=True)
    campaign_id: Mapped[str] = mapped_column(ForeignKey('campaigns.id'), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)

    report: Mapped[Report] = relationship(back_populates='chat_sessions')
    campaign: Mapped[Campaign] = relationship(back_populates='chat_sessions')
    messages: Mapped[list[ChatMessage]] = relationship(
        back_populates='session',
        cascade='all, delete-orphan',
        order_by='ChatMessage.created_at',
    )


class ChatMessage(Base):
    __tablename__ = 'chat_messages'

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id: Mapped[str] = mapped_column(ForeignKey('chat_sessions.id'), index=True)
    role: Mapped[str] = mapped_column(String(16))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    session: Mapped[ChatSession] = relationship(back_populates='messages')
