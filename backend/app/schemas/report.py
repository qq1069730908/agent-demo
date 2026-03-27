from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AngleCard(BaseModel):
    angle: str
    rationale: str
    talking_points: list[str]


class InputRewriteItem(BaseModel):
    original: str = ''
    rewritten: str = ''


class EvidenceSnippet(BaseModel):
    source_type: str = ''
    source_label: str = ''
    snippet: str = ''


class RetrievalSummary(BaseModel):
    query: str = ''
    asset_hits: list[str] = Field(default_factory=list)
    case_hits: list[str] = Field(default_factory=list)
    context_digest: list[str] = Field(default_factory=list)
    total_hits: int = 0


class NoteScoreBreakdown(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    model_score: float = Field(default=0, ge=0, le=100)
    relevance: float = Field(default=0, ge=0, le=25)
    grounding: float = Field(default=0, ge=0, le=20)
    execution: float = Field(default=0, ge=0, le=20)
    title_hook: float = Field(default=0, ge=0, le=15)
    conversion: float = Field(default=0, ge=0, le=10)
    compliance: float = Field(default=0, ge=0, le=10)
    penalties: float = Field(default=0, ge=0, le=20)
    final_score: float = Field(default=0, ge=0, le=100)
    reasons: list[str] = Field(default_factory=list)


class NoteCard(BaseModel):
    title: str
    hook: str
    outline: list[str]
    call_to_action: str
    score: float = Field(ge=0, le=100)
    score_breakdown: NoteScoreBreakdown | None = None
    citations: list[EvidenceSnippet] = Field(default_factory=list)


class ScheduleSlot(BaseModel):
    phase: str
    timing: str
    focus: str


class ReportScoreSummary(BaseModel):
    overall_score: float = Field(default=0, ge=0, le=100)
    relevance_score: float = Field(default=0, ge=0, le=100)
    execution_score: float = Field(default=0, ge=0, le=100)
    conversion_score: float = Field(default=0, ge=0, le=100)
    compliance_score: float = Field(default=0, ge=0, le=100)
    grounding_score: float = Field(default=0, ge=0, le=100)
    reasoning: list[str] = Field(default_factory=list)


class ReportPayload(BaseModel):
    summary: str
    audience_insights: list[str]
    content_angles: list[AngleCard]
    title_candidates: list[str]
    note_cards: list[NoteCard]
    schedule_suggestions: list[ScheduleSlot]
    risk_notes: list[str]
    context_snapshot: str
    hotspots: list[str] = Field(default_factory=list)
    input_rewrites: dict[str, InputRewriteItem] = Field(default_factory=dict)
    review_notes: list[str] = Field(default_factory=list)
    score_summary: ReportScoreSummary = Field(default_factory=ReportScoreSummary)
    grounding_score: float = Field(default=0, ge=0, le=100)
    retrieval_summary: RetrievalSummary = Field(default_factory=RetrievalSummary)
    evidence_by_section: dict[str, list[EvidenceSnippet]] = Field(default_factory=dict)
    low_score_reasons: list[str] = Field(default_factory=list)
    citations: dict[str, list[EvidenceSnippet]] = Field(default_factory=dict)
    title_citations: dict[str, list[EvidenceSnippet]] = Field(default_factory=dict)
    version: int = 1
    editable_sections: list[str] = Field(default_factory=lambda: ['summary', 'title_candidates', 'note_cards', 'risk_notes'])
    feedback_summary: dict[str, int] = Field(default_factory=dict)


class ChatMessageView(BaseModel):
    role: str
    content: str
    created_at: datetime


class ReportVersionView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    report_id: str
    version_no: int
    source_type: str
    title: str
    summary_markdown: str
    prompt: str | None = None
    editor_note: str | None = None
    created_at: datetime


class ReportDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    campaign_id: str
    title: str
    summary_markdown: str
    payload: ReportPayload
    created_at: datetime
    chat_messages: list[ChatMessageView]
    latest_version_id: str | None = None
    version_count: int = 0
    runtime_metrics: 'ReportRuntimeMetrics' = Field(default_factory=lambda: ReportRuntimeMetrics())


class ReportHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    campaign_id: str
    title: str
    created_at: datetime
    campaign_brand_name: str
    campaign_product_name: str


class ReportHistoryResponse(BaseModel):
    items: list[ReportHistoryItem]


class ChatRequest(BaseModel):
    prompt: str


class ChatResponse(BaseModel):
    report_id: str
    answer: str
    messages: list[ChatMessageView]
    version_id: str | None = None


class ReportVersionListResponse(BaseModel):
    items: list[ReportVersionView]


class ReportVersionCreateRequest(BaseModel):
    source_type: str = 'edited'
    title: str | None = None
    payload: ReportPayload
    editor_note: str | None = None
    prompt: str | None = None


class ReportFeedbackRequest(BaseModel):
    target_type: str = 'report'
    target_key: str = 'report'
    rating: str = 'useful'
    adopted: bool | None = None
    title_usable: bool | None = None
    selected_note_card_key: str | None = None
    needs_rewrite: bool | None = None
    comment: str | None = None
    version_id: str | None = None


class ReportFeedbackItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    report_id: str
    version_id: str | None
    target_type: str
    target_key: str
    rating: str
    adopted: bool | None
    title_usable: bool | None
    selected_note_card_key: str | None
    needs_rewrite: bool | None
    comment: str | None
    created_at: datetime


class ReportFeedbackSignalSummary(BaseModel):
    adopted: dict[str, int] = Field(default_factory=dict)
    title_usable: dict[str, int] = Field(default_factory=dict)
    selected_note_cards: dict[str, int] = Field(default_factory=dict)
    needs_rewrite: dict[str, int] = Field(default_factory=dict)


class ReportRuntimeMetrics(BaseModel):
    retrieval_ms: int | None = None
    generation_ms: int | None = None
    review_ms: int | None = None
    followup_ms: int | None = None
    total_generation_ms: int | None = None
    queue_ms: int | None = None
    cost_status: str = 'pending'


class ReportFeedbackSummaryResponse(BaseModel):
    items: list[ReportFeedbackItem]
    summary: dict[str, int] = Field(default_factory=dict)
    signals: ReportFeedbackSignalSummary = Field(default_factory=ReportFeedbackSignalSummary)


class RetrievalPreviewHit(BaseModel):
    source_type: str
    source_label: str
    score: float
    text: str


class RetrievalPreviewResponse(BaseModel):
    query: str
    items: list[RetrievalPreviewHit]
