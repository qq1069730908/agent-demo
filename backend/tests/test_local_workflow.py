import json
import shutil
from pathlib import Path

from app.services.local_workflow import LocalWorkflowRunner


def test_local_workflow_generate_and_refine():
    workspace = Path('backend/tests/.tmp-local-workflow')
    if workspace.exists():
        shutil.rmtree(workspace)
    workspace.mkdir(parents=True, exist_ok=True)

    try:
        case_dir = workspace / 'cases'
        case_dir.mkdir(parents=True, exist_ok=True)
        (case_dir / 'sample-case.md').write_text('油敏肌通勤场景更需要轻薄修护、真实体验和评论区互动。', encoding='utf-8')

        asset_path = workspace / 'brief.txt'
        asset_path.write_text('This brief focuses on oily sensitive skin, commute scenes, and lightweight barrier repair.', encoding='utf-8')

        input_path = workspace / 'campaign.json'
        input_path.write_text(
            json.dumps(
                {
                    'brand_name': 'SkinLab',
                    'product_name': '微晶修护精华',
                    'core_selling_points': '修护屏障，缓解泛红，清爽不黏腻',
                    'target_audience': '25-35 岁油敏肌白领女性',
                    'price_band': '199-299 元',
                    'competitors': '理肤泉、薇诺娜',
                    'marketing_goal': '新品冷启动，提升收藏和私信咨询',
                    'notes': '重点突出夜间修护与通勤维稳场景',
                    'asset_paths': ['brief.txt'],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding='utf-8',
        )

        runner = LocalWorkflowRunner()
        indexed = runner.reindex_case_library(case_dir)
        assert indexed > 0

        result = runner.generate_from_input_file(input_path, output_root=workspace / 'runs')

        assert result.run_dir.exists()
        assert result.report_json_path.exists()
        assert result.report_markdown_path.exists()
        report_data = json.loads(result.report_json_path.read_text(encoding='utf-8'))
        assert report_data['title_candidates']
        assert report_data['note_cards']
        assert report_data['score_summary']['overall_score'] > 0
        assert report_data['input_rewrites']
        assert report_data['retrieval_summary']['total_hits'] >= 1
        assert report_data['evidence_by_section']

        refine = runner.refine_from_report(result.report_json_path, '把方案改得更适合油皮和通勤场景')

        assert refine.output_path.exists()
        assert refine.log_path.exists()
        assert '油皮' in refine.answer or '通勤' in refine.answer
    finally:
        if workspace.exists():
            shutil.rmtree(workspace)
