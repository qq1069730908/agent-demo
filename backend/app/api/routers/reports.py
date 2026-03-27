import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import desc, select

from app.api.deps import DbSession, get_current_user
from app.db.models import ChatMessage, ChatSession, GenerationTask, Report, ReportFeedback, ReportVersion, TaskEvent, User
from app.schemas.report import (
    ChatMessageView,
    ChatRequest,
    ReportDetailResponse,
    ReportFeedbackItem,
    ReportFeedbackRequest,
    ReportFeedbackSignalSummary,
    ReportFeedbackSummaryResponse,
    ReportHistoryItem,
    ReportHistoryResponse,
    ReportPayload,
    ReportRuntimeMetrics,
    ReportVersionCreateRequest,
    ReportVersionListResponse,
    ReportVersionView,
)
from app.schemas.task import TaskEnqueueResponse
from app.services.agent import render_report_markdown
from app.services.exporter import ReportExportService
from app.services.knowledge import KnowledgeService
from app.services.rag import KnowledgeIndexer
from app.services.report_sanitizer import sanitize_report_payload
from app.services.storage import StorageService
from app.services.tasks import BLOCKING_STATUSES, TASK_TYPE_FOLLOWUP_REPORT, enqueue_followup_task, get_queue_position, get_retry_after_seconds


router = APIRouter(prefix='/reports', tags=['reports'])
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



def _summarize_feedback_signals(items: list[ReportFeedback]) -> ReportFeedbackSignalSummary:
    summary = ReportFeedbackSignalSummary()
    for item in items:
        if item.adopted is not None:
            key = 'yes' if item.adopted else 'no'
            summary.adopted[key] = summary.adopted.get(key, 0) + 1
        if item.title_usable is not None:
            key = 'yes' if item.title_usable else 'no'
            summary.title_usable[key] = summary.title_usable.get(key, 0) + 1
        if item.selected_note_card_key:
            summary.selected_note_cards[item.selected_note_card_key] = summary.selected_note_cards.get(item.selected_note_card_key, 0) + 1
        if item.needs_rewrite is not None:
            key = 'yes' if item.needs_rewrite else 'no'
            summary.needs_rewrite[key] = summary.needs_rewrite.get(key, 0) + 1
    return summary


def _task_duration_ms(task: GenerationTask | None) -> int | None:
    if not task or not task.started_at or not task.finished_at:
        return None
    return max(int((task.finished_at - task.started_at).total_seconds() * 1000), 0)


def _collect_stage_durations(logs: list[TaskEvent], finished_at) -> dict[str, int]:
    stage_durations: dict[str, int] = {}
    if not logs:
        return stage_durations
    for index, item in enumerate(logs):
        next_timestamp = logs[index + 1].created_at if index + 1 < len(logs) else finished_at
        if not next_timestamp:
            continue
        duration_ms = max(int((next_timestamp - item.created_at).total_seconds() * 1000), 0)
        stage_durations[item.stage] = stage_durations.get(item.stage, 0) + duration_ms
    return stage_durations


def _load_runtime_metrics(db: DbSession, report: Report) -> ReportRuntimeMetrics:
    metrics = ReportRuntimeMetrics()

    generate_task = (
        db.execute(
            select(GenerationTask)
            .where(
                GenerationTask.task_type == 'generate_report',
                GenerationTask.report_id == report.id,
            )
            .order_by(desc(GenerationTask.finished_at), desc(GenerationTask.created_at))
        )
        .scalars()
        .first()
    )
    if generate_task:
        generate_logs = (
            db.execute(select(TaskEvent).where(TaskEvent.task_id == generate_task.id).order_by(TaskEvent.created_at.asc()))
            .scalars()
            .all()
        )
        stage_durations = _collect_stage_durations(generate_logs, generate_task.finished_at)
        metrics.retrieval_ms = stage_durations.get('retrieving_context')
        metrics.generation_ms = stage_durations.get('generating_plan')
        review_ms = sum(stage_durations.get(stage, 0) for stage in ('reviewing_plan', 'scoring_plan'))
        metrics.review_ms = review_ms or None
        metrics.total_generation_ms = _task_duration_ms(generate_task)
        if generate_task.started_at:
            metrics.queue_ms = max(int((generate_task.started_at - generate_task.created_at).total_seconds() * 1000), 0)

    followup_task = (
        db.execute(
            select(GenerationTask)
            .where(
                GenerationTask.task_type == 'followup_report',
                GenerationTask.report_id == report.id,
            )
            .order_by(desc(GenerationTask.created_at))
        )
        .scalars()
        .first()
    )
    metrics.followup_ms = _task_duration_ms(followup_task)
    return metrics


def _campaign_snapshot(report: Report) -> dict[str, str]:
    campaign = report.campaign
    if not campaign:
        return {}
    return {
        'brand_name': campaign.brand_name,
        'product_name': campaign.product_name,
        'core_selling_points': campaign.core_selling_points,
        'target_audience': campaign.target_audience,
        'price_band': campaign.price_band,
        'competitors': campaign.competitors or '',
        'marketing_goal': campaign.marketing_goal,
        'notes': campaign.notes or '',
    }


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
    payload = sanitize_report_payload(payload, _campaign_snapshot(report), payload.hotspots)
    payload = payload.model_copy(
        update={
            'feedback_summary': knowledge_service.summarize_feedback(report.feedback_entries),
            'version': versions[-1].version_no if versions else payload.version,
        }
    )
    summary_markdown = render_report_markdown(payload)
    return ReportDetailResponse(
        id=report.id,
        campaign_id=report.campaign_id,
        title=report.title,
        summary_markdown=summary_markdown,
        payload=payload,
        created_at=report.created_at,
        chat_messages=messages,
        latest_version_id=versions[-1].id if versions else None,
        version_count=len(versions),
        runtime_metrics=_load_runtime_metrics(db, report),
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
    next_payload = sanitize_report_payload(next_payload, _campaign_snapshot(report), next_payload.hotspots)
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


@router.post('/{report_id}/chat', response_model=TaskEnqueueResponse)
def follow_up_report(
    report_id: str,
    payload: ChatRequest,
    db: DbSession,
    user: User = Depends(get_current_user),
) -> TaskEnqueueResponse:
    report = _load_report(db, user, report_id)
    existing_task = db.execute(
        select(GenerationTask).where(
            GenerationTask.task_type == TASK_TYPE_FOLLOWUP_REPORT,
            GenerationTask.target_id == report.id,
            GenerationTask.status.in_(BLOCKING_STATUSES),
        )
    ).scalar_one_or_none()
    if existing_task:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='A follow-up task is already running')

    task = enqueue_followup_task(db, report=report, user_id=user.id, prompt=payload.prompt)
    return TaskEnqueueResponse(
        task_id=task.id,
        task_type=task.task_type,
        status=task.status,
        progress=task.progress,
        current_stage=task.current_stage,
        queue_position=get_queue_position(db, task),
        retry_after_seconds=get_retry_after_seconds(task),
    )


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
        adopted=payload.adopted,
        title_usable=payload.title_usable,
        selected_note_card_key=payload.selected_note_card_key,
        needs_rewrite=payload.needs_rewrite,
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
        signals=_summarize_feedback_signals(items),
    )


@router.get('/{report_id}/export')
def export_report(
    report_id: str,
    db: DbSession,
    format: str = Query('md', pattern='^(md|json|pdf|brief|onepage)$'),
    user: User = Depends(get_current_user),
) -> Response:
    report = _load_report(db, user, report_id)
    payload = ReportPayload.model_validate(report.payload)
    payload = sanitize_report_payload(payload, _campaign_snapshot(report), payload.hotspots)
    summary_markdown = render_report_markdown(payload)
    artifact = export_service.export(
        title=report.title,
        payload=payload,
        summary_markdown=summary_markdown,
        format_name=format,
        brand_name=report.campaign.brand_name if report.campaign else None,
        product_name=report.campaign.product_name if report.campaign else None,
    )
    headers = {'Content-Disposition': f'attachment; filename="{artifact.file_name}"'}
    return Response(content=artifact.data, media_type=artifact.content_type, headers=headers)
