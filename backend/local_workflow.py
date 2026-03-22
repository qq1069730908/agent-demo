from __future__ import annotations

import argparse
from pathlib import Path

from app.services.evaluation import EvaluationService
from app.services.local_workflow import LocalWorkflowRunner


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Run the XHS launch planner locally.')
    subparsers = parser.add_subparsers(dest='command', required=True)

    generate = subparsers.add_parser('generate', help='Generate a report from a local campaign JSON file.')
    generate.add_argument('--input', required=True, help='Path to the local campaign JSON file.')
    generate.add_argument('--output-dir', help='Optional output directory for generated artifacts.')

    refine = subparsers.add_parser('refine', help='Refine an existing local report with a follow-up prompt.')
    refine.add_argument('--report', required=True, help='Path to a generated report.json file.')
    refine.add_argument('--prompt', required=True, help='Follow-up prompt used to refine the report.')

    reindex = subparsers.add_parser('reindex-cases', help='Reindex the local hotspot case library for RAG retrieval.')
    reindex.add_argument('--case-dir', help='Optional case-library directory. Defaults to configured RAG_CASE_LIBRARY_DIR.')

    evaluate = subparsers.add_parser('evaluate', help='Run an offline evaluation dataset through the agent.')
    evaluate.add_argument('--dataset', required=True, help='Path to the evaluation dataset JSON file.')
    evaluate.add_argument('--output-dir', required=True, help='Directory for evaluation artifacts.')

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    runner = LocalWorkflowRunner()

    if args.command == 'generate':
        result = runner.generate_from_input_file(
            Path(args.input),
            output_root=Path(args.output_dir) if args.output_dir else None,
        )
        print('本地工作流执行完成。')
        print(f'运行目录: {result.run_dir}')
        print(f'JSON 结果: {result.report_json_path}')
        print(f'Markdown 结果: {result.report_markdown_path}')
        print(f'核心摘要: {result.report.summary}')
        return

    if args.command == 'refine':
        result = runner.refine_from_report(Path(args.report), args.prompt)
        print('追问优化完成。')
        print(f'输出文件: {result.output_path}')
        print(f'追问日志: {result.log_path}')
        print(result.answer)
        return

    if args.command == 'reindex-cases':
        count = runner.reindex_case_library(Path(args.case_dir) if args.case_dir else None)
        print('案例库重建完成。')
        print(f'已写入 chunk 数: {count}')
        return

    if args.command == 'evaluate':
        service = EvaluationService()
        result = service.evaluate_dataset(Path(args.dataset), Path(args.output_dir))
        print('离线评测完成。')
        print(f'JSON 结果: {result.output_json}')
        print(f'Markdown 结果: {result.output_markdown}')
        print(f"平均综合分: {result.summary['avg_overall_score']}")
        return

    parser.error('Unsupported command')


if __name__ == '__main__':
    main()
