import logging
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import desc, select

from app.api.deps import DbSession, get_current_user
from app.db.models import ChatMessage, ChatSession, Report, ReportFeedback, ReportVersion, User
from app.schemas.report import (
    ChatMessageView,
    ChatRequest,
    ChatResponse,
    ReportDetailResponse,
    ReportFeedbackItem,
    ReportFeedbackRequest,
    ReportFeedbackSummaryResponse,
    ReportHistoryItem,
    ReportHistoryResponse,
    ReportPayload,
    ReportVersionCreateRequest,
    ReportVersionListResponse,
    ReportVersionView,
)
from app.services.agent import render_report_markdown
from app.services.exporter import ReportExportService
from app.services.knowledge import KnowledgeService
from app.services.llm import PlannerLLMService
from app.services.rag import KnowledgeIndexer
from app.services.storage import StorageService


router = APIRouter(prefix='/reports', tags=['reports'])
planner_llm = PlannerLLMService()
export_service = ReportExportService()
knowledge_service = KnowledgeService()
knowledge_indexer = KnowledgeIndexer()
storage_service = StorageService()
logger = logging.getLogger(__name__)


def _load_report(db: DbSession, user: User, report_id: str) -> Report:
    report = db.get(Report, report_id)
    if not report or report.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Report not found')
    return report


def _list_report_versions(db: DbSession, report_id: str) -> list[ReportVersion]:
    return (
        db.execute(select(ReportVersion).where(ReportVersion.report_id == report_id).order_by(ReportVersion.version_no.asc()))
        .scalars()
        .all()
    )


def _next_version_no(versions: list[ReportVersion]) -> int:
    return (versions[-1].version_no + 1) if versions else 1


def _serialize_report_detail(db: DbSession, report: Report) -> ReportDetailResponse:
    session = (
        db.execute(select(ChatSession).where(ChatSession.report_id == report.id).order_by(ChatSession.created_at.asc()))
        .scalars()
        .first()
    )
    messages = [
        ChatMessageView(role=message.role, content=message.content, created_at=message.created_at)
        for message in (session.messages if session else [])
    ]
    versions = _list_report_versions(db, report.id)
    payload = ReportPayload.model_validate(report.payload)
    payload = payload.model_copy(
        update={
            'feedback_summary': knowledge_service.summarize_feedback(report.feedback_entries),
            'version': versions[-1].version_no if versions else payload.version,
        }
    )
    return ReportDetailResponse(
        id=report.id,
        campaign_id=report.campaign_id,
        title=report.title,
        summary_markdown=report.summary_markdown,
        payload=payload,
        created_at=report.created_at,
        chat_messages=messages,
        latest_version_id=versions[-1].id if versions else None,
        version_count=len(versions),
    )


@router.get('/history', response_model=ReportHistoryResponse)
def list_history(db: DbSession, user: User = Depends(get_current_user)) -> ReportHistoryResponse:
    reports = (
        db.execute(select(Report).where(Report.user_id == user.id).order_by(desc(Report.created_at)))
        .scalars()
        .all()
    )
    items = [
        ReportHistoryItem(
            id=report.id,
            campaign_id=report.campaign_id,
            title=report.title,
            created_at=report.created_at,
            campaign_brand_name=report.campaign.brand_name,
            campaign_product_name=report.campaign.product_name,
        )
        for report in reports
    ]
    return ReportHistoryResponse(items=items)


@router.get('/{report_id}', response_model=ReportDetailResponse)
def get_report(report_id: str, db: DbSession, user: User = Depends(get_current_user)) -> ReportDetailResponse:
    report = _load_report(db, user, report_id)
    return _serialize_report_detail(db, report)


@router.delete('/{report_id}')
def delete_report_project(report_id: str, db: DbSession, user: User = Depends(get_current_user)) -> dict[str, str]:
    report = _load_report(db, user, report_id)
    campaign = report.campaign
    if not campaign or campaign.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Campaign not found')

    private_documents = [item for item in campaign.knowledge_documents if item.campaign_id == campaign.id or item.asset_id is not None]
    asset_paths = [asset.storage_path for asset in campaign.assets]

    try:
        knowledge_indexer.delete_documents(private_documents)
    except Exception:  # pragma: no cover - defensive cleanup safeguard
        logger.exception('Failed to delete vector records while removing report project', extra={'report_id': report_id, 'campaign_id': campaign.id})

    try:
        storage_service.delete_paths(asset_paths)
    except Exception:  # pragma: no cover - defensive cleanup safeguard
        logger.exception('Failed to delete storage files while removing report project', extra={'report_id': report_id, 'campaign_id': campaign.id})

    campaign_id = campaign.id
    db.delete(campaign)
    db.commit()
    return {'status': 'deleted', 'report_id': report_id, 'campaign_id': campaign_id}


@router.get('/{report_id}/versions', response_model=ReportVersionListResponse)
def list_report_versions(report_id: str, db: DbSession, user: User = Depends(get_current_user)) -> ReportVersionListResponse:
    report = _load_report(db, user, report_id)
    versions = _list_report_versions(db, report.id)
    return ReportVersionListResponse(items=[ReportVersionView.model_validate(item) for item in versions])


@router.post('/{report_id}/versions', response_model=ReportVersionView)
def create_report_version(
    report_id: str,
    payload: ReportVersionCreateRequest,
    db: DbSession,
    user: User = Depends(get_current_user),
) -> ReportVersionView:
    report = _load_report(db, user, report_id)
    versions = _list_report_versions(db, report.id)
    version_no = _next_version_no(versions)
    next_payload = payload.payload.model_copy(update={'version': version_no})
    title = payload.title or report.title
    markdown = render_report_markdown(next_payload)

    version = ReportVersion(
        report_id=report.id,
        version_no=version_no,
        source_type=payload.source_type,
        title=title,
        payload=next_payload.model_dump(mode='json'),
        summary_markdown=markdown,
        prompt=payload.prompt,
        editor_note=payload.editor_note,
    )
    db.add(version)

    report.title = title
    report.payload = next_payload.model_dump(mode='json')
    report.summary_markdown = markdown
    db.commit()
    db.refresh(version)
    return ReportVersionView.model_validate(version)


@router.post('/{report_id}/chat', response_model=ChatResponse)
def follow_up_report(
    report_id: str,
    payload: ChatRequest,
    db: DbSession,
    user: User = Depends(get_current_user),
) -> ChatResponse:
    report = _load_report(db, user, report_id)

    session = (
        db.execute(select(ChatSession).where(ChatSession.report_id == report.id).order_by(ChatSession.created_at.asc()))
        .scalars()
        .first()
    )
    if not session:
        session = ChatSession(report_id=report.id, campaign_id=report.campaign_id, user_id=user.id)
        db.add(session)
        db.flush()

    user_message = ChatMessage(session_id=session.id, role='user', content=payload.prompt)
    db.add(user_message)

    versions = _list_report_versions(db, report.id)
    version_no = _next_version_no(versions)
    report_payload = ReportPayload.model_validate(report.payload)
    revised_payload = planner_llm.revise_report_payload(report_payload, payload.prompt).model_copy(update={'version': version_no})
    answer = planner_llm.compose_followup_answer(revised_payload, payload.prompt)
    markdown = render_report_markdown(revised_payload)

    version = ReportVersion(
        report_id=report.id,
        version_no=version_no,
        source_type='followup',
        title=report.title,
        payload=revised_payload.model_dump(mode='json'),
        summary_markdown=markdown,
        prompt=payload.prompt,
        editor_note='追问优化版本',
    )
    db.add(version)

    report.payload = revised_payload.model_dump(mode='json')
    report.summary_markdown = markdown

    assistant_message = ChatMessage(session_id=session.id, role='assistant', content=answer)
    db.add(assistant_message)
    db.commit()
    db.refresh(session)
    db.refresh(version)

    messages = [
        ChatMessageView(role=message.role, content=message.content, created_at=message.created_at)
        for message in session.messages
    ]
    return ChatResponse(report_id=report.id, answer=answer, messages=messages, version_id=version.id)


@router.post('/{report_id}/feedback', response_model=ReportFeedbackSummaryResponse)
def add_report_feedback(
    report_id: str,
    payload: ReportFeedbackRequest,
    db: DbSession,
    user: User = Depends(get_current_user),
) -> ReportFeedbackSummaryResponse:
    report = _load_report(db, user, report_id)
    feedback = ReportFeedback(
        report_id=report.id,
        version_id=payload.version_id,
        user_id=user.id,
        target_type=payload.target_type,
        target_key=payload.target_key,
        rating=payload.rating,
        comment=payload.comment,
    )
    db.add(feedback)
    db.commit()
    return list_report_feedback(report_id, db, user)


@router.get('/{report_id}/feedback', response_model=ReportFeedbackSummaryResponse)
def list_report_feedback(report_id: str, db: DbSession, user: User = Depends(get_current_user)) -> ReportFeedbackSummaryResponse:
    report = _load_report(db, user, report_id)
    items = (
        db.execute(select(ReportFeedback).where(ReportFeedback.report_id == report.id).order_by(desc(ReportFeedback.created_at)))
        .scalars()
        .all()
    )
    return ReportFeedbackSummaryResponse(
        items=[ReportFeedbackItem.model_validate(item) for item in items],
        summary=knowledge_service.summarize_feedback(items),
    )


@router.get('/{report_id}/export')
def export_report(
    report_id: str,
    db: DbSession,
    format: str = Query('md', pattern='^(md|json|pdf)$'),
    user: User = Depends(get_current_user),
) -> Response:
    report = _load_report(db, user, report_id)
    payload = ReportPayload.model_validate(report.payload)
    artifact = export_service.export(title=report.title, payload=payload, summary_markdown=report.summary_markdown, format_name=format)
    headers = {'Content-Disposition': f'attachment; filename="{artifact.file_name}"'}
    return Response(content=artifact.data, media_type=artifact.content_type, headers=headers)