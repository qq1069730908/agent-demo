from __future__ import annotations

import threading
import time
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.db.models import Asset, Campaign, ChatSession, GenerationTask, Report, ReportVersion, TaskEvent
from app.schemas.report import ReportPayload
from app.services.agent import LaunchPlanningAgent, render_report_markdown
from app.services.knowledge import KnowledgeService


class ProgressEmitter:
    def __init__(self, task_id: str, campaign_id: str) -> None:
        self.task_id = task_id
        self.campaign_id = campaign_id
        self._last_progress = -1
        self._last_stage = ''

    def __call__(self, progress: int, stage: str) -> None:
        should_flush = stage != self._last_stage or progress >= self._last_progress + 8 or progress in {100}
        if not should_flush:
            return

        self._last_progress = progress
        self._last_stage = stage
        with SessionLocal() as inner_db:
            inner_task = inner_db.get(GenerationTask, self.task_id)
            inner_campaign = inner_db.get(Campaign, self.campaign_id)
            if not inner_task:
                return
            inner_task.status = 'processing'
            inner_task.progress = progress
            inner_task.current_stage = stage
            if inner_campaign:
                inner_campaign.status = 'processing'
            inner_db.add(TaskEvent(task_id=self.task_id, stage=stage, progress=progress, event_type='progress'))
            inner_db.commit()


knowledge_service = KnowledgeService()


def enqueue_generation_task(db: Session, task: GenerationTask) -> None:
    db.add(task)
    db.commit()
    db.refresh(task)
    if get_settings().run_inline_tasks:
        worker = threading.Thread(target=process_task, args=(task.id,), daemon=True, name=f'generation-{task.id[:8]}')
        worker.start()


def process_pending_tasks(limit: int = 1) -> int:
    processed = 0
    with SessionLocal() as db:
        tasks = (
            db.execute(
                select(GenerationTask)
                .where(GenerationTask.status == 'queued')
                .order_by(GenerationTask.created_at.asc())
                .limit(limit)
            )
            .scalars()
            .all()
        )
        task_ids = [task.id for task in tasks]
    for task_id in task_ids:
        process_task(task_id)
        processed += 1
    return processed


def run_worker_forever() -> None:
    settings = get_settings()
    while True:
        processed = process_pending_tasks(limit=3)
        if processed == 0:
            time.sleep(settings.worker_poll_interval_seconds)


def process_task(task_id: str) -> None:
    with SessionLocal() as db:
        task = db.get(GenerationTask, task_id)
        if not task or task.status not in {'queued', 'processing'}:
            return

        campaign = db.get(Campaign, task.campaign_id)
        if not campaign:
            _mark_failed(db, task, 'Campaign not found')
            return

        task.status = 'processing'
        task.current_stage = 'starting'
        task.progress = max(task.progress, 1)
        task.started_at = task.started_at or datetime.now(UTC)
        campaign.status = 'processing'
        db.add(TaskEvent(task_id=task.id, stage='starting', progress=task.progress, event_type='started'))
        db.commit()

        try:
            progress_emitter = ProgressEmitter(task.id, campaign.id)
            knowledge_service.ensure_workspace_for_campaign(db, user_id=task.user_id, campaign=campaign)
            _, knowledge_base_ids, knowledge_document_ids = knowledge_service.get_campaign_scope(db, campaign.id)
            asset_texts = [] if knowledge_document_ids else _load_asset_texts(db, campaign.id)
            db.commit()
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
            _persist_report(db, task, campaign, payload)
        except Exception as exc:
            _mark_failed(db, task, str(exc))


def _load_asset_texts(db: Session, campaign_id: str) -> list[str]:
    assets = db.execute(select(Asset).where(Asset.campaign_id == campaign_id)).scalars().all()
    return [asset.extracted_text or '' for asset in assets if asset.parsing_status == 'parsed']


def _persist_report(db: Session, task: GenerationTask, campaign: Campaign, payload: ReportPayload) -> None:
    latest_payload = payload.model_copy(update={'version': 1})
    report = Report(
        campaign_id=campaign.id,
        user_id=task.user_id,
        title=f'{campaign.product_name} \u5c0f\u7ea2\u4e66\u65b0\u54c1\u79cd\u8349\u65b9\u6848',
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
        editor_note='\u521d\u59cb\u751f\u6210\u7248\u672c',
    )
    db.add(version)

    session = ChatSession(report_id=report.id, campaign_id=campaign.id, user_id=task.user_id)
    db.add(session)

    task.status = 'succeeded'
    task.progress = 100
    task.current_stage = 'completed'
    task.finished_at = datetime.now(UTC)
    task.report_id = report.id
    campaign.status = 'completed'
    db.add(TaskEvent(task_id=task.id, stage='completed', progress=100, event_type='completed', message=f'\u62a5\u544a {report.id} \u5df2\u751f\u6210'))
    db.commit()


def _mark_failed(db: Session, task: GenerationTask, error_message: str) -> None:
    task.status = 'failed'
    task.current_stage = 'failed'
    task.error_message = error_message[:1000]
    task.finished_at = datetime.now(UTC)
    campaign = db.get(Campaign, task.campaign_id)
    if campaign:
        campaign.status = 'failed'
    db.add(TaskEvent(task_id=task.id, stage='failed', progress=task.progress, event_type='error', message=task.error_message))
    db.commit()
