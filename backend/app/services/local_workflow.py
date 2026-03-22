from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from pydantic import Field

from app.core.config import get_settings
from app.schemas.campaign import CampaignCreate
from app.schemas.report import ReportPayload
from app.services.agent import LaunchPlanningAgent, render_report_markdown
from app.services.asset_parser import AssetParser
from app.services.llm import PlannerLLMService
from app.services.rag import KnowledgeIndexer


class LocalWorkflowInput(CampaignCreate):
    asset_paths: list[str] = Field(default_factory=list)


@dataclass
class LocalWorkflowResult:
    run_dir: Path
    input_snapshot_path: Path
    assets_snapshot_path: Path
    report_json_path: Path
    report_markdown_path: Path
    manifest_path: Path
    report: ReportPayload


@dataclass
class LocalRefineResult:
    output_path: Path
    log_path: Path
    answer: str


class LocalWorkflowRunner:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.asset_parser = AssetParser()
        self.llm_service = PlannerLLMService()
        self.knowledge_indexer = KnowledgeIndexer()

    def generate_from_input_file(self, input_path: Path, output_root: Path | None = None) -> LocalWorkflowResult:
        input_path = input_path.resolve()
        payload = LocalWorkflowInput.model_validate(json.loads(input_path.read_text(encoding='utf-8')))
        resolved_assets = self._resolve_asset_paths(payload.asset_paths, input_path.parent)
        parsed_assets = self._parse_assets(resolved_assets)
        local_campaign_id = self._build_local_campaign_id(payload, input_path)

        for index, item in enumerate(parsed_assets):
            if item['parsing_status'] != 'parsed' or not item['extracted_text']:
                continue
            self.knowledge_indexer.index_asset_text(
                campaign_id=local_campaign_id,
                source_id=f"{local_campaign_id}-{index}",
                source_label=item['file_name'],
                text=item['extracted_text'],
            )

        progress_events: list[dict[str, object]] = []

        def emit_progress(progress: int, stage: str) -> None:
            progress_events.append(
                {
                    'progress': progress,
                    'stage': stage,
                    'recorded_at': datetime.now(UTC).isoformat(),
                }
            )

        agent = LaunchPlanningAgent(progress_callback=emit_progress)
        report = agent.generate(
            campaign=payload.model_dump(exclude={'asset_paths'}),
            asset_texts=[item['extracted_text'] for item in parsed_assets if item['parsing_status'] == 'parsed'],
            campaign_id=local_campaign_id,
        )

        run_dir = self._build_run_dir(payload.brand_name, payload.product_name, output_root)
        run_dir.mkdir(parents=True, exist_ok=True)

        normalized_input = payload.model_dump()
        normalized_input['asset_paths'] = [str(path) for path in resolved_assets]

        input_snapshot_path = run_dir / 'input.json'
        assets_snapshot_path = run_dir / 'parsed_assets.json'
        report_json_path = run_dir / 'report.json'
        report_markdown_path = run_dir / 'report.md'
        manifest_path = run_dir / 'manifest.json'

        input_snapshot_path.write_text(json.dumps(normalized_input, ensure_ascii=False, indent=2), encoding='utf-8')
        assets_snapshot_path.write_text(json.dumps(parsed_assets, ensure_ascii=False, indent=2), encoding='utf-8')
        report_json_path.write_text(json.dumps(report.model_dump(mode='json'), ensure_ascii=False, indent=2), encoding='utf-8')
        report_markdown_path.write_text(render_report_markdown(report), encoding='utf-8')
        manifest_path.write_text(
            json.dumps(
                {
                    'created_at': datetime.now(UTC).isoformat(),
                    'run_dir': str(run_dir),
                    'input_file': str(input_path),
                    'llm_model': self.settings.llm_model if self.settings.llm_api_key else 'fallback-template',
                    'asset_count': len(parsed_assets),
                    'progress_events': progress_events,
                    'campaign_id': local_campaign_id,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding='utf-8',
        )

        return LocalWorkflowResult(
            run_dir=run_dir,
            input_snapshot_path=input_snapshot_path,
            assets_snapshot_path=assets_snapshot_path,
            report_json_path=report_json_path,
            report_markdown_path=report_markdown_path,
            manifest_path=manifest_path,
            report=report,
        )

    def refine_from_report(self, report_json_path: Path, prompt: str) -> LocalRefineResult:
        report_json_path = report_json_path.resolve()
        payload = ReportPayload.model_validate(json.loads(report_json_path.read_text(encoding='utf-8')))
        answer = self.llm_service.refine_report(payload, prompt)

        timestamp = datetime.now().strftime('%Y%m%d-%H%M%S')
        output_path = report_json_path.parent / f'refine-{timestamp}.md'
        log_path = report_json_path.parent / 'followups.jsonl'

        output_path.write_text(f'# 追问优化\n\n## Prompt\n{prompt}\n\n## Answer\n{answer}\n', encoding='utf-8')
        with log_path.open('a', encoding='utf-8') as file:
            file.write(
                json.dumps(
                    {
                        'created_at': datetime.now(UTC).isoformat(),
                        'prompt': prompt,
                        'answer': answer,
                    },
                    ensure_ascii=False,
                )
            )
            file.write('\n')

        return LocalRefineResult(output_path=output_path, log_path=log_path, answer=answer)

    def reindex_case_library(self, case_dir: Path | None = None) -> int:
        return self.knowledge_indexer.reindex_case_directory(case_dir)

    def _resolve_asset_paths(self, asset_paths: list[str], base_dir: Path) -> list[Path]:
        resolved: list[Path] = []
        for item in asset_paths:
            path = Path(item)
            if not path.is_absolute():
                path = (base_dir / path).resolve()
            if not path.exists():
                raise FileNotFoundError(f'Asset not found: {path}')
            resolved.append(path)
        return resolved

    def _parse_assets(self, asset_paths: list[Path]) -> list[dict[str, str]]:
        parsed_assets: list[dict[str, str]] = []
        for path in asset_paths:
            parsed = self.asset_parser.parse(path.name, path.read_bytes())
            parsed_assets.append(
                {
                    'file_name': path.name,
                    'source_path': str(path),
                    'file_type': parsed.file_type,
                    'parsing_status': parsed.parsing_status,
                    'extracted_text': parsed.extracted_text,
                }
            )
        return parsed_assets

    def _build_run_dir(self, brand_name: str, product_name: str, output_root: Path | None) -> Path:
        root = (output_root or self.settings.local_runs_dir).resolve()
        timestamp = datetime.now().strftime('%Y%m%d-%H%M%S')
        safe_name = self._sanitize_name(f'{brand_name}-{product_name}')
        return root / f'{timestamp}-{safe_name}'

    @staticmethod
    def _sanitize_name(value: str) -> str:
        cleaned = ''.join(char if char.isalnum() else '-' for char in value.strip())
        cleaned = '-'.join(part for part in cleaned.split('-') if part)
        return cleaned[:48] or 'run'

    @staticmethod
    def _build_local_campaign_id(payload: LocalWorkflowInput, input_path: Path) -> str:
        raw = f"{input_path.resolve()}::{payload.brand_name}::{payload.product_name}"
        return f"local-{hashlib.sha1(raw.encode('utf-8')).hexdigest()[:16]}"
