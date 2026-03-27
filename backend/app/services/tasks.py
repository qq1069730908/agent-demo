from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.db.models import (
    Asset,
    Campaign,
    ChatMessage,
    ChatSession,
    GenerationTask,
    KnowledgeBase,
    KnowledgeDocument,
    Report,
    ReportVersion,
    TaskEvent,
)
from app.schemas.report import ReportPayload
from app.services.agent import LaunchPlanningAgent, render_report_markdown
from app.services.asset_parser import AssetParser
from app.services.knowledge import KnowledgeService
from app.services.llm import PlannerLLMService
from app.services.rag import KnowledgeIndexer
from app.services.report_sanitizer import sanitize_report_payload


TASK_TYPE_GENERATE_REPORT = 'generate_report'
TASK_TYPE_FOLLOWUP_REPORT = 'followup_report'
TASK_TYPE_REINDEX_KNOWLEDGE_BASE = 'reindex_knowledge_base'
PENDING_STATUSES = {'queued', 'retrying'}
RUNNING_STATUSES = {'processing'}
TERMINAL_STATUSES = {'succeeded', 'failed'}
BLOCKING_STATUSES = PENDING_STATUSES | RUNNING_STATUSES

knowledge_service = KnowledgeService()
knowledge_indexer = KnowledgeIndexer()
planner_llm = PlannerLLMService()
asset_parser = AssetParser()


class TaskSupersededError(RuntimeError):
    pass


@dataclass(slots=True)
class TaskSnapshot:
    id: str
    user_id: str
    task_type: str
    target_type: str
    target_id: str
    campaign_id: str | None
    payload: dict[str, Any]
    claimed_attempt: int
    max_attempts: int
    timeout_seconds: int


class TaskProgressEmitter:
    def __init__(self, task_id: str, claimed_attempt: int, campaign_id: str | None) -> None:
        self.task_id = task_id
        self.claimed_attempt = claimed_attempt
        self.campaign_id = campaign_id
        self._last_progress = -1
        self._last_stage = ''

    def __call__(self, progress: int, stage: str) -> None:
        should_flush = stage != self._last_stage or progress >= self._last_progress + 8 or progress in {100}
        if not should_flush:
            return
        self._last_progress = progress
        self._last_stage = stage
        _touch_task(
            self.task_id,
            self.claimed_attempt,
            stage=stage,
            progress=progress,
            event_type='progress',
            campaign_status='processing' if self.campaign_id else None,
        )


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _lease_deadline(timeout_seconds: int) -> datetime:
    return _utcnow() + timedelta(seconds=max(timeout_seconds, 30))


def _coerce_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _retry_delay_seconds(attempt_count: int) -> int:
    return min(30, 2 * max(1, attempt_count))


def enqueue_generation_task(db: Session, *, campaign: Campaign, user_id: str) -> GenerationTask:
    task = GenerationTask(
        campaign_id=campaign.id,
        user_id=user_id,
        task_type=TASK_TYPE_GENERATE_REPORT,
        target_type='campaign',
        target_id=campaign.id,
        payload={},
        status='queued',
        progress=0,
        current_stage='queued',
        attempt_count=0,
        max_attempts=3,
        timeout_seconds=900,
        available_at=_utcnow(),
    )
    return _enqueue_task(db, task)


def enqueue_followup_task(db: Session, *, report: Report, user_id: str, prompt: str) -> GenerationTask:
    task = GenerationTask(
        campaign_id=report.campaign_id,
        user_id=user_id,
        task_type=TASK_TYPE_FOLLOWUP_REPORT,
        target_type='report',
        target_id=report.id,
        payload={'prompt': prompt},
        status='queued',
        progress=0,
        current_stage='queued',
        attempt_count=0,
        max_attempts=2,
        timeout_seconds=600,
        available_at=_utcnow(),
        report_id=report.id,
    )
    return _enqueue_task(db, task)


def enqueue_reindex_task(db: Session, *, knowledge_base: KnowledgeBase, user_id: str) -> GenerationTask:
    task = GenerationTask(
        campaign_id=None,
        user_id=user_id,
        task_type=TASK_TYPE_REINDEX_KNOWLEDGE_BASE,
        target_type='knowledge_base',
        target_id=knowledge_base.id,
        payload={},
        status='queued',
        progress=0,
        current_stage='queued',
        attempt_count=0,
        max_attempts=2,
        timeout_seconds=600,
        available_at=_utcnow(),
    )
    return _enqueue_task(db, task)


def retry_task(db: Session, *, task: GenerationTask) -> GenerationTask:
    if task.status != 'failed':
        raise ValueError('Only failed tasks can be retried')

    now = _utcnow()
    task.status = 'queued'
    task.progress = 0
    task.current_stage = 'queued'
    task.error_message = None
    task.finished_at = None
    task.available_at = now
    task.heartbeat_at = None
    task.lease_expires_at = None
    task.result_payload = None
    task.max_attempts = max(task.max_attempts, task.attempt_count + 1)
    db.add(TaskEvent(task_id=task.id, stage='queued', progress=0, event_type='manual_retry', message='Task requeued manually'))
    if task.task_type == TASK_TYPE_GENERATE_REPORT and task.campaign_id:
        campaign = db.get(Campaign, task.campaign_id)
        if campaign:
            campaign.status = 'draft'
    db.commit()
    db.refresh(task)
    _maybe_start_inline_runner(task.id)
    return task


def _enqueue_task(db: Session, task: GenerationTask) -> GenerationTask:
    db.add(task)
    db.commit()
    db.refresh(task)
    _maybe_start_inline_runner(task.id)
    return task


def _maybe_start_inline_runner(task_id: str) -> None:
    if not get_settings().run_inline_tasks:
        return
    worker = threading.Thread(target=process_task, args=(task_id,), daemon=True, name=f'task-{task_id[:8]}')
    worker.start()


def process_pending_tasks(limit: int = 1) -> int:
    recovered = recover_stale_tasks(limit=max(limit, 3))
    task_ids = _load_runnable_task_ids(limit)
    for task_id in task_ids:
        process_task(task_id)
    return recovered + len(task_ids)


def recover_stale_tasks(limit: int = 5) -> int:
    now = _utcnow()
    with SessionLocal() as db:
        task_ids = [
            item.id
            for item in db.execute(
                select(GenerationTask)
                .where(
                    GenerationTask.status == 'processing',
                    GenerationTask.lease_expires_at.is_not(None),
                    GenerationTask.lease_expires_at < now,
                )
                .order_by(GenerationTask.lease_expires_at.asc())
                .limit(limit)
            ).scalars().all()
        ]

    recovered = 0
    for task_id in task_ids:
        with SessionLocal() as db:
            task = db.get(GenerationTask, task_id)
            if not task or task.status != 'processing':
                continue
            if task.lease_expires_at and task.lease_expires_at >= _utcnow():
                continue
            message = 'Task heartbeat timed out and will be recovered'
            if task.attempt_count < task.max_attempts:
                task.status = 'retrying'
                task.current_stage = 'retrying'
                task.error_message = message
                task.available_at = _utcnow() + timedelta(seconds=_retry_delay_seconds(task.attempt_count))
                task.heartbeat_at = None
                task.lease_expires_at = None
                db.add(TaskEvent(task_id=task.id, stage='retrying', progress=task.progress, event_type='recovered', message=message))
            else:
                task.status = 'failed'
                task.current_stage = 'failed'
                task.error_message = 'Task heartbeat timed out and retries are exhausted'
                task.finished_at = _utcnow()
                task.heartbeat_at = None
                task.lease_expires_at = None
                db.add(TaskEvent(task_id=task.id, stage='failed', progress=task.progress, event_type='error', message=task.error_message))
                if task.task_type == TASK_TYPE_GENERATE_REPORT and task.campaign_id:
                    campaign = db.get(Campaign, task.campaign_id)
                    if campaign:
                        campaign.status = 'failed'
            db.commit()
            recovered += 1
    return recovered


def _load_runnable_task_ids(limit: int) -> list[str]:
    now = _utcnow()
    with SessionLocal() as db:
        tasks = db.execute(
            select(GenerationTask)
            .where(
                GenerationTask.status.in_(PENDING_STATUSES),
                or_(GenerationTask.available_at.is_(None), GenerationTask.available_at <= now),
            )
            .order_by(GenerationTask.available_at.asc(), GenerationTask.created_at.asc())
            .limit(limit)
        ).scalars().all()
        return [task.id for task in tasks]


def run_worker_forever() -> None:
    settings = get_settings()
    while True:
        processed = process_pending_tasks(limit=3)
        if processed == 0:
            time.sleep(settings.worker_poll_interval_seconds)


def process_task(task_id: str) -> None:
    snapshot = _claim_task(task_id)
    if not snapshot:
        return

    try:
        if snapshot.task_type == TASK_TYPE_GENERATE_REPORT:
            result = _process_generate_report(snapshot)
        elif snapshot.task_type == TASK_TYPE_FOLLOWUP_REPORT:
            result = _process_followup_report(snapshot)
        elif snapshot.task_type == TASK_TYPE_REINDEX_KNOWLEDGE_BASE:
            result = _process_reindex_knowledge_base(snapshot)
        else:
            raise ValueError(f'Unsupported task type: {snapshot.task_type}')
        _mark_task_succeeded(snapshot, result)
    except TaskSupersededError:
        return
    except Exception as exc:  # pragma: no cover - exercised via API tests and worker runtime
        _mark_task_exception(snapshot, str(exc))


def _claim_task(task_id: str) -> TaskSnapshot | None:
    with SessionLocal() as db:
        task = db.get(GenerationTask, task_id)
        if not task or task.status not in PENDING_STATUSES:
            return None

        now = _utcnow()
        task.status = 'processing'
        task.current_stage = 'starting'
        task.progress = max(task.progress, 1)
        task.started_at = task.started_at or now
        task.finished_at = None
        task.attempt_count += 1
        task.available_at = now
        task.heartbeat_at = now
        task.lease_expires_at = _lease_deadline(task.timeout_seconds)
        task.error_message = None

        if task.task_type == TASK_TYPE_GENERATE_REPORT and task.campaign_id:
            campaign = db.get(Campaign, task.campaign_id)
            if campaign:
                campaign.status = 'processing'

        event_type = 'started' if task.attempt_count == 1 else 'retry_started'
        db.add(TaskEvent(task_id=task.id, stage='starting', progress=task.progress, event_type=event_type, message=f'Task attempt {task.attempt_count} started'))
        db.commit()
        return TaskSnapshot(
            id=task.id,
            user_id=task.user_id,
            task_type=task.task_type,
            target_type=task.target_type,
            target_id=task.target_id,
            campaign_id=task.campaign_id,
            payload=dict(task.payload or {}),
            claimed_attempt=task.attempt_count,
            max_attempts=task.max_attempts,
            timeout_seconds=task.timeout_seconds,
        )


def _task_is_current(task: GenerationTask | None, claimed_attempt: int) -> bool:
    return bool(task and task.status == 'processing' and task.attempt_count == claimed_attempt)


def _touch_task(
    task_id: str,
    claimed_attempt: int,
    *,
    stage: str,
    progress: int,
    event_type: str,
    message: str | None = None,
    campaign_status: str | None = None,
) -> None:
    with SessionLocal() as db:
        task = db.get(GenerationTask, task_id)
        if not _task_is_current(task, claimed_attempt):
            return
        task.progress = max(task.progress, progress)
        task.current_stage = stage
        task.heartbeat_at = _utcnow()
        task.lease_expires_at = _lease_deadline(task.timeout_seconds)
        if campaign_status and task.campaign_id:
            campaign = db.get(Campaign, task.campaign_id)
            if campaign:
                campaign.status = campaign_status
        db.add(TaskEvent(task_id=task.id, stage=stage, progress=task.progress, event_type=event_type, message=message))
        db.commit()


def _mark_task_succeeded(snapshot: TaskSnapshot, result_payload: dict[str, Any]) -> None:
    with SessionLocal() as db:
        task = db.get(GenerationTask, snapshot.id)
        if not _task_is_current(task, snapshot.claimed_attempt):
            return
        task.status = 'succeeded'
        task.progress = 100
        task.current_stage = 'completed'
        task.error_message = None
        task.finished_at = _utcnow()
        task.heartbeat_at = task.finished_at
        task.lease_expires_at = None
        task.result_payload = result_payload
        if isinstance(result_payload, dict) and result_payload.get('report_id'):
            task.report_id = str(result_payload['report_id'])
        db.add(TaskEvent(task_id=task.id, stage='completed', progress=100, event_type='completed', message='Task completed'))
        if task.task_type == TASK_TYPE_GENERATE_REPORT and task.campaign_id:
            campaign = db.get(Campaign, task.campaign_id)
            if campaign:
                campaign.status = 'completed'
        db.commit()


def _mark_task_exception(snapshot: TaskSnapshot, error_message: str) -> None:
    safe_message = (error_message or 'Task failed unexpectedly')[:1000]
    with SessionLocal() as db:
        task = db.get(GenerationTask, snapshot.id)
        if not _task_is_current(task, snapshot.claimed_attempt):
            return

        now = _utcnow()
        if task.attempt_count < task.max_attempts:
            delay_seconds = _retry_delay_seconds(task.attempt_count)
            task.status = 'retrying'
            task.current_stage = 'retrying'
            task.error_message = safe_message
            task.available_at = now + timedelta(seconds=delay_seconds)
            task.heartbeat_at = None
            task.lease_expires_at = None
            db.add(
                TaskEvent(
                    task_id=task.id,
                    stage='retrying',
                    progress=task.progress,
                    event_type='retry_scheduled',
                    message=f'{safe_message} | retry in {delay_seconds}s',
                )
            )
        else:
            task.status = 'failed'
            task.current_stage = 'failed'
            task.error_message = safe_message
            task.finished_at = now
            task.heartbeat_at = None
            task.lease_expires_at = None
            db.add(TaskEvent(task_id=task.id, stage='failed', progress=task.progress, event_type='error', message=safe_message))
            if task.task_type == TASK_TYPE_GENERATE_REPORT and task.campaign_id:
                campaign = db.get(Campaign, task.campaign_id)
                if campaign:
                    campaign.status = 'failed'
        db.commit()


def _process_generate_report(snapshot: TaskSnapshot) -> dict[str, Any]:
    progress_emitter = TaskProgressEmitter(snapshot.id, snapshot.claimed_attempt, snapshot.campaign_id)
    progress_emitter(5, 'preparing_inputs')

    with SessionLocal() as db:
        task = db.get(GenerationTask, snapshot.id)
        campaign = db.get(Campaign, snapshot.target_id)
        if not campaign:
            raise ValueError('Campaign not found')
        if not _task_is_current(task, snapshot.claimed_attempt):
            raise TaskSupersededError()
        knowledge_service.ensure_workspace_for_campaign(db, user_id=snapshot.user_id, campaign=campaign)
        _, knowledge_base_ids, knowledge_document_ids = knowledge_service.get_campaign_scope(db, campaign.id)
        asset_texts = [] if knowledge_document_ids else _load_asset_texts(db, campaign.id)

    agent = LaunchPlanningAgent(progress_callback=progress_emitter)
    payload = agent.generate(
        campaign={
            'brand_name': campaign.brand_name,
            'product_name': campaign.product_name,
            'core_selling_points': campaign.core_selling_points,
            'target_audience': campaign.target_audience,
            'price_band': campaign.price_band,
            'competitors': campaign.competitors or '',
            'marketing_goal': campaign.marketing_goal,
            'notes': campaign.notes or '',
        },
        asset_texts=asset_texts,
        campaign_id=campaign.id,
        knowledge_base_ids=knowledge_base_ids,
        knowledge_document_ids=knowledge_document_ids,
    )

    with SessionLocal() as db:
        task = db.get(GenerationTask, snapshot.id)
        campaign = db.get(Campaign, snapshot.target_id)
        if not campaign:
            raise ValueError('Campaign not found')
        if not _task_is_current(task, snapshot.claimed_attempt):
            raise TaskSupersededError()
        latest_payload = payload.model_copy(update={'version': 1})
        report = Report(
            campaign_id=campaign.id,
            user_id=snapshot.user_id,
            title=f"{campaign.product_name} 小红书新品种草方案",
            payload=latest_payload.model_dump(mode='json'),
            summary_markdown=render_report_markdown(latest_payload),
        )
        db.add(report)
        db.flush()

        version = ReportVersion(
            report_id=report.id,
            version_no=1,
            source_type='initial',
            title=report.title,
            payload=latest_payload.model_dump(mode='json'),
            summary_markdown=report.summary_markdown,
            editor_note='初始生成版本',
        )
        db.add(version)
        db.add(ChatSession(report_id=report.id, campaign_id=campaign.id, user_id=snapshot.user_id))
        db.commit()
        return {'report_id': report.id, 'version_id': version.id, 'title': report.title}


def _process_followup_report(snapshot: TaskSnapshot) -> dict[str, Any]:
    prompt = str(snapshot.payload.get('prompt') or '').strip()
    if not prompt:
        raise ValueError('Prompt is required')

    _touch_task(snapshot.id, snapshot.claimed_attempt, stage='followup_prepare', progress=10, event_type='progress')
    with SessionLocal() as db:
        task = db.get(GenerationTask, snapshot.id)
        report = db.get(Report, snapshot.target_id)
        if not report:
            raise ValueError('Report not found')
        if not _task_is_current(task, snapshot.claimed_attempt):
            raise TaskSupersededError()
        versions = (
            db.execute(select(ReportVersion).where(ReportVersion.report_id == report.id).order_by(ReportVersion.version_no.asc()))
            .scalars()
            .all()
        )
        version_no = (versions[-1].version_no + 1) if versions else 1
        campaign_snapshot = _campaign_snapshot(report.campaign)
        report_payload = ReportPayload.model_validate(report.payload)
        report_payload = sanitize_report_payload(report_payload, campaign_snapshot, report_payload.hotspots)

    _touch_task(snapshot.id, snapshot.claimed_attempt, stage='followup_revise', progress=45, event_type='progress')
    revised_payload = sanitize_report_payload(
        planner_llm.revise_report_payload(report_payload, prompt).model_copy(update={'version': version_no}),
        campaign_snapshot,
        report_payload.hotspots,
    )
    answer = planner_llm.compose_followup_answer(revised_payload, prompt)
    markdown = render_report_markdown(revised_payload)

    with SessionLocal() as db:
        task = db.get(GenerationTask, snapshot.id)
        report = db.get(Report, snapshot.target_id)
        if not report:
            raise ValueError('Report not found')
        if not _task_is_current(task, snapshot.claimed_attempt):
            raise TaskSupersededError()

        session = (
            db.execute(select(ChatSession).where(ChatSession.report_id == report.id).order_by(ChatSession.created_at.asc()))
            .scalars()
            .first()
        )
        if not session:
            session = ChatSession(report_id=report.id, campaign_id=report.campaign_id, user_id=snapshot.user_id)
            db.add(session)
            db.flush()

        db.add(ChatMessage(session_id=session.id, role='user', content=prompt))
        version = ReportVersion(
            report_id=report.id,
            version_no=version_no,
            source_type='followup',
            title=report.title,
            payload=revised_payload.model_dump(mode='json'),
            summary_markdown=markdown,
            prompt=prompt,
            editor_note='追问优化版本',
        )
        db.add(version)
        report.payload = revised_payload.model_dump(mode='json')
        report.summary_markdown = markdown
        db.add(ChatMessage(session_id=session.id, role='assistant', content=answer))
        db.commit()
        return {'report_id': report.id, 'version_id': version.id, 'answer': answer}


def _process_reindex_knowledge_base(snapshot: TaskSnapshot) -> dict[str, Any]:
    _touch_task(snapshot.id, snapshot.claimed_attempt, stage='reindex_prepare', progress=5, event_type='progress')
    with SessionLocal() as db:
        task = db.get(GenerationTask, snapshot.id)
        knowledge_base = db.get(KnowledgeBase, snapshot.target_id)
        if not knowledge_base:
            raise ValueError('Knowledge base not found')
        if not _task_is_current(task, snapshot.claimed_attempt):
            raise TaskSupersededError()
        document_ids = [
            item.id
            for item in db.execute(
                select(KnowledgeDocument)
                .where(KnowledgeDocument.knowledge_base_id == knowledge_base.id)
                .order_by(KnowledgeDocument.created_at.asc())
            ).scalars().all()
        ]

    chunk_total = 0
    total_documents = max(1, len(document_ids))
    for index, document_id in enumerate(document_ids, start=1):
        with SessionLocal() as db:
            task = db.get(GenerationTask, snapshot.id)
            knowledge_base = db.get(KnowledgeBase, snapshot.target_id)
            document = db.get(KnowledgeDocument, document_id)
            if not knowledge_base or not document:
                continue
            if not _task_is_current(task, snapshot.claimed_attempt):
                raise TaskSupersededError()
            chunk_count = _reindex_document(db, knowledge_base, document)
            document.chunk_count = chunk_count
            knowledge_base.last_indexed_at = _utcnow()
            db.commit()
            chunk_total += chunk_count
        progress = min(95, 10 + int((index / total_documents) * 80))
        _touch_task(
            snapshot.id,
            snapshot.claimed_attempt,
            stage='reindex_documents',
            progress=progress,
            event_type='progress',
            message=f'{index}/{len(document_ids)} documents reindexed',
        )

    with SessionLocal() as db:
        task = db.get(GenerationTask, snapshot.id)
        knowledge_base = db.get(KnowledgeBase, snapshot.target_id)
        if not knowledge_base:
            raise ValueError('Knowledge base not found')
        if not _task_is_current(task, snapshot.claimed_attempt):
            raise TaskSupersededError()
        knowledge_base.last_indexed_at = _utcnow()
        db.commit()
        return {
            'knowledge_base_id': knowledge_base.id,
            'document_count': len(document_ids),
            'chunk_count': chunk_total,
        }


def _load_asset_texts(db: Session, campaign_id: str) -> list[str]:
    assets = db.execute(select(Asset).where(Asset.campaign_id == campaign_id)).scalars().all()
    return [asset.extracted_text or '' for asset in assets if asset.parsing_status == 'parsed']


def _campaign_snapshot(campaign: Campaign | None) -> dict[str, str]:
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


def _reindex_document(db: Session, knowledge_base: KnowledgeBase, document: KnowledgeDocument) -> int:
    parsed_text = ''
    source_id = document.id
    if document.asset_id:
        asset = db.get(Asset, document.asset_id)
        parsed_text = asset.extracted_text if asset else ''
        source_id = asset.id if asset else document.id
    else:
        file_path = Path(document.source_id)
        if file_path.exists():
            parsed = asset_parser.parse(file_path.name, file_path.read_bytes())
            parsed_text = parsed.extracted_text
    if not parsed_text:
        return 0

    metadata = {
        'knowledge_base_id': knowledge_base.id,
        'knowledge_document_id': document.id,
        'brand_profile_id': knowledge_base.brand_profile_id or '',
        'project_workspace_id': knowledge_base.project_workspace_id or '',
        'version': document.version,
        'is_active': str(document.is_active).lower(),
        'folder_id': document.folder_id or '',
        'folder_name': document.folder.name if document.folder else '',
        'tag_names': '|'.join(sorted(link.tag.name for link in document.tag_links if link.tag)),
        'knowledge_base_name': knowledge_base.name,
    }
    if knowledge_base.kind == 'case':
        return knowledge_indexer.index_case_text(
            source_id=source_id,
            source_label=document.source_label,
            text=parsed_text,
            extra_metadata=metadata,
        )
    return knowledge_indexer.index_asset_text(
        campaign_id=document.campaign_id or '',
        source_id=source_id,
        source_label=document.source_label,
        text=parsed_text,
        extra_metadata=metadata,
    )


def get_queue_position(db: Session, task: GenerationTask) -> int | None:
    if task.status not in PENDING_STATUSES:
        return None
    available_at = task.available_at or task.created_at
    ahead = db.execute(
        select(func.count())
        .select_from(GenerationTask)
        .where(
            GenerationTask.id != task.id,
            GenerationTask.status.in_(PENDING_STATUSES),
            or_(GenerationTask.available_at < available_at, (GenerationTask.available_at == available_at) & (GenerationTask.created_at < task.created_at)),
        )
    ).scalar_one()
    return int(ahead) + 1


def get_retry_after_seconds(task: GenerationTask) -> int | None:
    if task.status != 'retrying' or not task.available_at:
        return None
    available_at = _coerce_utc(task.available_at)
    return max(0, int((available_at - _utcnow()).total_seconds()))


def get_timeout_hint(task: GenerationTask) -> tuple[bool, str | None]:
    if task.status != 'processing' or not task.timeout_seconds:
        return False, None
    reference_time = _coerce_utc(task.heartbeat_at or task.started_at or task.created_at)
    elapsed = (_utcnow() - reference_time).total_seconds()
    if elapsed <= task.timeout_seconds:
        return False, None
    overdue_seconds = int(elapsed - task.timeout_seconds)
    return True, f'Task is taking longer than expected ({overdue_seconds}s over the timeout window). Recovery will be attempted automatically.'
