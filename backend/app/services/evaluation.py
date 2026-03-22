from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from statistics import mean

from pydantic import BaseModel, Field

from app.services.agent import LaunchPlanningAgent


class EvaluationScenario(BaseModel):
    name: str
    campaign: dict[str, str]
    asset_texts: list[str] = Field(default_factory=list)


@dataclass
class EvaluationResult:
    output_json: Path
    output_markdown: Path
    summary: dict[str, float | int]


class EvaluationService:
    def evaluate_dataset(self, dataset_path: Path, output_dir: Path) -> EvaluationResult:
        dataset = json.loads(dataset_path.read_text(encoding='utf-8'))
        scenarios = [EvaluationScenario.model_validate(item) for item in dataset]
        output_dir.mkdir(parents=True, exist_ok=True)

        rows: list[dict[str, object]] = []
        for scenario in scenarios:
            report = LaunchPlanningAgent().generate(
                campaign=scenario.campaign,
                asset_texts=scenario.asset_texts,
                campaign_id=f'eval-{scenario.name}',
            )
            rows.append(
                {
                    'name': scenario.name,
                    'overall_score': report.score_summary.overall_score,
                    'grounding_score': report.grounding_score,
                    'title_count': len(report.title_candidates),
                    'note_card_count': len(report.note_cards),
                    'risk_count': len(report.risk_notes),
                    'low_score_reasons': report.low_score_reasons,
                }
            )

        summary = {
            'scenario_count': len(rows),
            'avg_overall_score': round(mean(float(item['overall_score']) for item in rows), 2) if rows else 0.0,
            'avg_grounding_score': round(mean(float(item['grounding_score']) for item in rows), 2) if rows else 0.0,
            'avg_title_count': round(mean(float(item['title_count']) for item in rows), 2) if rows else 0.0,
            'avg_note_card_count': round(mean(float(item['note_card_count']) for item in rows), 2) if rows else 0.0,
        }

        json_path = output_dir / 'evaluation-summary.json'
        md_path = output_dir / 'evaluation-summary.md'
        json_path.write_text(json.dumps({'summary': summary, 'rows': rows}, ensure_ascii=False, indent=2), encoding='utf-8')
        md_lines = [
            '# \u79bb\u7ebf\u8bc4\u6d4b\u6458\u8981',
            '',
            f"- \u573a\u666f\u6570\uff1a{summary['scenario_count']}",
            f"- \u5e73\u5747\u7efc\u5408\u5206\uff1a{summary['avg_overall_score']}",
            f"- \u5e73\u5747\u8bc1\u636e\u843d\u5730\u5206\uff1a{summary['avg_grounding_score']}",
            f"- \u5e73\u5747\u6807\u9898\u6570\u91cf\uff1a{summary['avg_title_count']}",
            f"- \u5e73\u5747\u7b14\u8bb0\u5361\u6570\u91cf\uff1a{summary['avg_note_card_count']}",
            '',
            '## \u573a\u666f\u7ed3\u679c',
        ]
        md_lines.extend(
            f"- {item['name']}: overall={item['overall_score']}, grounding={item['grounding_score']}, low_score_reasons={len(item['low_score_reasons'])}"
            for item in rows
        )
        md_path.write_text('\n'.join(md_lines), encoding='utf-8')
        return EvaluationResult(output_json=json_path, output_markdown=md_path, summary=summary)
