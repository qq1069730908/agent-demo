from __future__ import annotations

import json
import re
from collections.abc import Sequence
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import ValidationError

from app.core.config import get_settings
from app.schemas.report import AngleCard, InputRewriteItem, NoteCard, ReportPayload, ScheduleSlot
from app.services.text_utils import bulletize_text, contains_cjk, dedupe_list, normalize_text, safe_truncate, split_phrases


class PlannerLLMService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._llm: ChatOpenAI | None = None
        if self.settings.llm_api_key:
            self._llm = ChatOpenAI(
                model=self.settings.llm_model,
                api_key=self.settings.llm_api_key,
                base_url=self.settings.llm_base_url or 'https://api.deepseek.com',
                temperature=0.4,
            )

    def generate_report(
        self,
        campaign: dict[str, str],
        source_context: str,
        source_context_sections: dict[str, str],
        hotspots: Sequence[str],
        strategy_hints: Sequence[str],
    ) -> ReportPayload:
        if self._llm:
            return self._generate_via_model(campaign, source_context, source_context_sections, hotspots, strategy_hints)
        return self._generate_fallback(campaign, source_context, source_context_sections, hotspots, strategy_hints)

    def has_model(self) -> bool:
        return self._llm is not None

    def rewrite_campaign_inputs(self, campaign: dict[str, str]) -> tuple[dict[str, str], dict[str, InputRewriteItem]]:
        rewritten = self._rewrite_fallback(campaign)
        if self._llm and self._should_use_model_rewrite(campaign):
            model_rewritten = self._rewrite_via_model(campaign)
            if model_rewritten:
                rewritten = model_rewritten
        return rewritten, self._build_rewrite_snapshot(campaign, rewritten)

    def _should_use_model_rewrite(self, campaign: dict[str, str]) -> bool:
        notes = normalize_text(campaign.get('notes', ''))
        audience = normalize_text(campaign.get('target_audience', ''))
        goal = normalize_text(campaign.get('marketing_goal', ''))
        selling_points_raw = normalize_text(campaign.get('core_selling_points', ''))
        selling_points = self._extract_selling_points(selling_points_raw)

        long_fields = sum(1 for item in (notes, audience, goal) if len(item) >= 72)
        structured_notes = (
            notes.count('\u3002')
            + notes.count('.')
            + notes.count('\uff1b')
            + notes.count(';')
            + notes.count('\n')
        )
        dense_notes = len(notes) >= 120 and structured_notes >= 2
        low_structure_selling_points = len(selling_points) <= 1 and len(selling_points_raw) >= 24
        overly_dense_input = sum(len(item) for item in (notes, audience, goal, selling_points_raw)) >= 260

        return long_fields >= 2 or dense_notes or low_structure_selling_points or overly_dense_input

    def review_report(
        self,
        campaign: dict[str, str],
        draft_report: ReportPayload,
        hotspots: Sequence[str],
        strategy_hints: Sequence[str],
        source_context: str,
    ) -> tuple[ReportPayload, list[str]]:
        if self._llm:
            reviewed = self._review_via_model(campaign, draft_report, hotspots, strategy_hints, source_context)
            if reviewed is not None:
                return reviewed
        return self._review_fallback(campaign, draft_report, hotspots, strategy_hints, source_context)

    def revise_report_payload(self, payload: ReportPayload, prompt: str) -> ReportPayload:
        if self._llm:
            messages = [
                SystemMessage(
                    content=(
                        '\u4f60\u662f\u5c0f\u7ea2\u4e66\u65b0\u54c1\u79cd\u8349\u7b56\u5212 Agent\u3002'
                        '\u8bf7\u57fa\u4e8e\u5f53\u524d\u62a5\u544a JSON \u548c\u7528\u6237\u7684\u8ffd\u95ee\uff0c\u5bf9\u62a5\u544a\u505a\u4e00\u6b21\u53ef\u4ea4\u4ed8\u7684\u5b9a\u5411\u6539\u5199\u3002'
                        '\u5fc5\u987b\u8fd4\u56de\u5b8c\u6574\u7684\u62a5\u544a JSON\uff0c\u4e0d\u8981\u8fd4\u56de\u89e3\u91ca\u3001markdown \u6216\u4ee3\u7801\u5757\u3002'
                        '\u4fdd\u7559\u539f\u6709\u7ed3\u6784\uff0c\u53ea\u5bf9 summary\u3001title_candidates\u3001note_cards\u3001risk_notes\u3001review_notes \u505a\u5408\u7406\u66f4\u65b0\u3002'
                    )
                ),
                HumanMessage(
                    content=(
                        '\u5f53\u524d\u62a5\u544a JSON\uff1a\n'
                        f'{payload.model_dump_json(indent=2)}\n\n'
                        f'\u7528\u6237\u8ffd\u95ee\uff1a{prompt}'
                    )
                ),
            ]
            response = self._llm.invoke(messages)
            parsed = self._parse_report_payload(self._coerce_response_text(response.content))
            if parsed is not None:
                return parsed
        return self._revise_fallback(payload, prompt)

    def refine_report(self, payload: ReportPayload, prompt: str) -> str:
        return self.compose_followup_answer(payload, prompt)

    def compose_followup_answer(self, payload: ReportPayload, prompt: str) -> str:
        # Follow-up already revises the payload once. Build the answer locally
        # to avoid a second serial LLM round-trip on every refinement request.
        return self._refine_fallback(payload, prompt)

    def _generate_via_model(
        self,
        campaign: dict[str, str],
        source_context: str,
        source_context_sections: dict[str, str],
        hotspots: Sequence[str],
        strategy_hints: Sequence[str],
    ) -> ReportPayload:
        assert self._llm is not None
        messages = [
            SystemMessage(
                content=(
                    '你是面向小红书美妆护肤商家的新品种草策划 Agent。'
                    '请优先使用中文输出，务必贴近真实商家场景。'
                    '所有建议都要基于给定品牌事实和检索证据，不要脱离证据发散。'
                )
            ),
            HumanMessage(content=self._build_generation_prompt(campaign, source_context, source_context_sections, hotspots, strategy_hints)),
        ]
        response = self._llm.invoke(messages)
        parsed = self._parse_report_payload(self._coerce_response_text(response.content))
        if parsed is not None:
            return parsed
        return self._generate_fallback(campaign, source_context, source_context_sections, hotspots, strategy_hints)

    def _rewrite_via_model(self, campaign: dict[str, str]) -> dict[str, str] | None:
        assert self._llm is not None
        messages = [
            SystemMessage(
                content=(
                    '请把商家输入改写成更适合策略生成模型理解的任务语言。'
                    '保留事实，不要捏造卖点。'
                    '输出一个 JSON 对象，键必须和输入完全一致。'
                )
            ),
            HumanMessage(content=self._build_rewrite_prompt(campaign)),
        ]
        response = self._llm.invoke(messages)
        parsed = self._parse_string_dict(self._coerce_response_text(response.content), campaign.keys())
        if parsed is None:
            return None
        return {key: parsed.get(key, campaign.get(key, '')) for key in campaign}

    def _review_via_model(
        self,
        campaign: dict[str, str],
        draft_report: ReportPayload,
        hotspots: Sequence[str],
        strategy_hints: Sequence[str],
        source_context: str,
    ) -> tuple[ReportPayload, list[str]] | None:
        assert self._llm is not None
        messages = [
            SystemMessage(
                content=(
                    '你在做交付前复核。'
                    '请减少重复、补强具体场景、提高标题和 hook 的可执行性。'
                    '如果证据不足，不要硬编。'
                    '返回一个 JSON 对象，包含 report 和 review_notes。'
                )
            ),
            HumanMessage(content=self._build_review_prompt(campaign, draft_report, hotspots, strategy_hints, source_context)),
        ]
        response = self._llm.invoke(messages)
        return self._parse_review_response(self._coerce_response_text(response.content))

    def _build_generation_prompt(
        self,
        campaign: dict[str, str],
        source_context: str,
        source_context_sections: dict[str, str],
        hotspots: Sequence[str],
        strategy_hints: Sequence[str],
    ) -> str:
        output_template = {
            'summary': 'string',
            'audience_insights': ['string'],
            'content_angles': [
                {
                    'angle': 'string',
                    'rationale': 'string',
                    'talking_points': ['string'],
                }
            ],
            'title_candidates': ['string'],
            'note_cards': [
                {
                    'title': 'string',
                    'hook': 'string',
                    'outline': ['string'],
                    'call_to_action': 'string',
                    'score': 88,
                }
            ],
            'schedule_suggestions': [
                {
                    'phase': 'string',
                    'timing': 'string',
                    'focus': 'string',
                }
            ],
            'risk_notes': ['string'],
            'context_snapshot': 'string',
            'hotspots': ['string'],
        }
        return (
            '请生成一份结构化的小红书新品种草策划方案。\n'
            '只返回一个 JSON 对象，不要输出 markdown、解释或代码块。\n\n'
            f'Campaign: {json.dumps(campaign, ensure_ascii=False)}\n'
            f'Hotspots: {json.dumps(list(hotspots), ensure_ascii=False)}\n'
            f'Strategy hints: {json.dumps(list(strategy_hints), ensure_ascii=False)}\n\n'
            '检索证据：\n'
            f'{source_context}\n\n'
            '要求：\n'
            '1. summary、audience_insights、content_angles、title_candidates、note_cards、schedule_suggestions、risk_notes、context_snapshot、hotspots 都必须存在。\n'
            '2. 标题和选题卡要像真实可执行的小红书种草内容，不要空泛。\n'
            '3. hook 和 outline 要强调场景、人群、卖点与转化动作。\n'
            '4. score 填 0-100 之间的数字。\n\n'
            f'JSON template:\n{json.dumps(output_template, ensure_ascii=False, indent=2)}'
        )

    def _build_rewrite_prompt(self, campaign: dict[str, str]) -> str:
        return (
            '请把下面的商家输入改写成更适合策略生成模型理解的任务语言。\n'
            '保留 brand_name、product_name、price_band 的事实稳定性。\n'
            'core_selling_points 必须保持成 2 到 4 个短语，用中文顿号或逗号分隔，不要改写成一句说明或提示词。\n'
            'target_audience、marketing_goal、notes 需要更具体，带人群限制和使用场景。\n'
            '只输出 JSON。\n\n'
            f'Input campaign:\n{json.dumps(campaign, ensure_ascii=False, indent=2)}'
        )

    def _build_review_prompt(
        self,
        campaign: dict[str, str],
        draft_report: ReportPayload,
        hotspots: Sequence[str],
        strategy_hints: Sequence[str],
        source_context: str,
    ) -> str:
        template = {
            'report': json.loads(draft_report.model_dump_json()),
            'review_notes': ['string'],
        }
        return (
            '请复核当前小红书新品种草方案，并在不改变事实前提下提升交付质量。\n'
            '要求：\n'
            '1. 降低角度和标题重复。\n'
            '2. 让标题和 hook 更具体、更有场景感。\n'
            '3. 让 note card outline 更像可执行脚本。\n'
            '4. 如果检索证据不足，就按风险提示保守表达。\n'
            '5. review_notes 输出 2 到 4 条简短中文说明。\n\n'
            f'Campaign:\n{json.dumps(campaign, ensure_ascii=False, indent=2)}\n\n'
            f'Hotspots: {json.dumps(list(hotspots), ensure_ascii=False)}\n'
            f'Strategy hints: {json.dumps(list(strategy_hints), ensure_ascii=False)}\n\n'
            f'检索证据：\n{source_context}\n\n'
            f'Draft report:\n{draft_report.model_dump_json(indent=2)}\n\n'
            f'Return JSON only:\n{json.dumps(template, ensure_ascii=False, indent=2)}'
        )

    @staticmethod
    def _coerce_response_text(content: object) -> str:
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: list[str] = []
            for item in content:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict):
                    text = item.get('text') or item.get('content') or item.get('value')
                    if text:
                        parts.append(str(text))
                else:
                    parts.append(str(item))
            return '\n'.join(part for part in parts if part)
        return str(content)

    def _parse_report_payload(self, raw_text: str) -> ReportPayload | None:
        for candidate in self._extract_json_candidates(raw_text):
            try:
                return ReportPayload.model_validate(json.loads(candidate))
            except (json.JSONDecodeError, ValidationError, TypeError):
                continue
        return None

    def _parse_review_response(self, raw_text: str) -> tuple[ReportPayload, list[str]] | None:
        for candidate in self._extract_json_candidates(raw_text):
            try:
                data = json.loads(candidate)
            except json.JSONDecodeError:
                continue

            if isinstance(data, dict) and 'report' in data:
                try:
                    payload = ReportPayload.model_validate(data['report'])
                except ValidationError:
                    continue
                notes = [normalize_text(item) for item in data.get('review_notes', []) if normalize_text(item)]
                return payload, notes[:4]

            if isinstance(data, dict):
                try:
                    payload = ReportPayload.model_validate(data)
                except ValidationError:
                    continue
                return payload, []

        return None

    def _parse_string_dict(self, raw_text: str, keys: Any) -> dict[str, str] | None:
        expected_keys = list(keys)
        for candidate in self._extract_json_candidates(raw_text):
            try:
                data = json.loads(candidate)
            except json.JSONDecodeError:
                continue
            if not isinstance(data, dict):
                continue
            parsed: dict[str, str] = {}
            for key in expected_keys:
                value = data.get(key)
                if value is None:
                    continue
                parsed[key] = normalize_text(str(value))
            if parsed:
                return parsed
        return None

    @staticmethod
    def _extract_json_candidates(raw_text: str) -> list[str]:
        candidates = [raw_text.strip()]
        fenced_blocks = re.findall(r'```(?:json)?\s*([\s\S]*?)```', raw_text, flags=re.IGNORECASE)
        candidates.extend(block.strip() for block in fenced_blocks if block.strip())
        object_match = re.search(r'\{[\s\S]*\}', raw_text)
        if object_match:
            candidates.append(object_match.group(0).strip())

        unique: list[str] = []
        seen: set[str] = set()
        for candidate in candidates:
            normalized = candidate.strip()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            if normalized.lower().startswith('json'):
                normalized = normalized[4:].strip()
            unique.append(normalized)
        return unique

    def _build_rewrite_snapshot(
        self,
        original_campaign: dict[str, str],
        rewritten_campaign: dict[str, str],
    ) -> dict[str, InputRewriteItem]:
        tracked_fields = {'core_selling_points', 'target_audience', 'competitors', 'marketing_goal', 'notes'}
        snapshot: dict[str, InputRewriteItem] = {}
        for key, original in original_campaign.items():
            rewritten = rewritten_campaign.get(key, original)
            if key in tracked_fields or rewritten != original:
                snapshot[key] = InputRewriteItem(original=str(original or ''), rewritten=str(rewritten or ''))
        return snapshot


    def _rewrite_fallback(self, campaign: dict[str, str]) -> dict[str, str]:
        rewritten = dict(campaign)
        source_text = ' '.join(str(value or '') for value in campaign.values())
        notes = campaign.get('notes', '').strip()
        selling_points = self._extract_selling_points(campaign.get('core_selling_points', ''))[:4]
        scenes = split_phrases(notes)[:2]
        preferred_scene = '\u3001'.join(scenes) if scenes else '\u901a\u52e4\u3001\u6362\u5b63\u7ef4\u7a33\u3001\u591c\u95f4\u4fee\u62a4'

        if selling_points:
            separator = '\u3001' if contains_cjk(source_text) else ', '
            rewritten['core_selling_points'] = separator.join(selling_points)

        if contains_cjk(source_text):
            rewritten['target_audience'] = (
                f'\u6838\u5fc3\u4eba\u7fa4\u662f {campaign.get("target_audience", "").strip()}\uff0c\u5185\u5bb9\u8868\u8fbe\u8981\u4ece {preferred_scene} \u8fd9\u4e9b\u771f\u5b9e\u4f7f\u7528\u573a\u666f\u5207\u5165\u3002'
            )
            rewritten['marketing_goal'] = (
                f'\u672c\u6b21\u76ee\u6807\u662f {campaign.get("marketing_goal", "").strip()}\uff0c\u5185\u5bb9\u4e2d\u8981\u81ea\u7136\u5e26\u51fa\u6536\u85cf\u3001\u8bc4\u8bba\u3001\u641c\u7d22\u6216\u79c1\u4fe1\u7b49\u8f7b\u8f6c\u5316\u52a8\u4f5c\u3002'
            )
            if campaign.get('competitors'):
                rewritten['competitors'] = (
                    f'\u5bf9\u6bd4\u5bf9\u8c61\u5305\u62ec {campaign.get("competitors", "").strip()}\uff0c\u9700\u8981\u8bf4\u660e\u7528\u6237\u4e3a\u4ec0\u4e48\u4f1a\u5728\u8fd9\u4e9b\u9009\u9879\u4e4b\u95f4\u505a\u9009\u62e9\u3002'
                )
            if notes:
                rewritten['notes'] = f'\u8865\u5145\u8981\u6c42\uff1a{notes}\u3002\u907f\u514d\u5e7f\u544a\u8154\uff0c\u4f18\u5148\u5f3a\u8c03\u771f\u5b9e\u4f53\u9a8c\u548c\u4eba\u7fa4\u9002\u914d\u3002'
        else:
            rewritten['target_audience'] = (
                f'Core audience: {campaign.get("target_audience", "").strip()}. Start from practical scenes such as {preferred_scene}.'
            )
            rewritten['marketing_goal'] = (
                f'Goal: {campaign.get("marketing_goal", "").strip()}. Content should naturally lead to saves, comments, search, or private follow-up.'
            )
            if campaign.get('competitors'):
                rewritten['competitors'] = (
                    f'Comparison set: {campaign.get("competitors", "").strip()}. Clarify substitution logic and why this product wins.'
                )
            if notes:
                rewritten['notes'] = f'Additional notes: {notes}. Avoid generic ad copy and focus on credible experience.'
        return rewritten

    def _review_fallback(
        self,
        campaign: dict[str, str],
        draft_report: ReportPayload,
        hotspots: Sequence[str],
        strategy_hints: Sequence[str],
        source_context: str,
    ) -> tuple[ReportPayload, list[str]]:
        titles = dedupe_list(draft_report.title_candidates)
        reviewed_cards: list[NoteCard] = []
        for index, card in enumerate(draft_report.note_cards):
            title = self._strengthen_title(card.title, campaign, index)
            hook = self._strengthen_hook(card.hook, campaign, hotspots)
            outline = self._clean_outline(card.outline, campaign)
            call_to_action = normalize_text(card.call_to_action) or self._default_call_to_action(campaign)
            reviewed_cards.append(
                card.model_copy(
                    update={
                        'title': title,
                        'hook': hook,
                        'outline': outline,
                        'call_to_action': call_to_action,
                    }
                )
            )
            if title not in titles:
                titles.append(title)

        risk_notes = dedupe_list(draft_report.risk_notes)
        default_risks = [
            '避免绝对化功效表述和医疗化暗示。',
            '尽量补充场景证据和肤感描述，不要只写品牌口号。',
            '让内容持续对准目标人群和营销目标，不要写成泛人群广告。',
        ]
        for item in default_risks:
            if item not in risk_notes:
                risk_notes.append(item)

        review_notes = dedupe_list(
            [
                '已收紧标题和 hook，使切入点更具体、更贴场景。',
                '已压缩重复表达，并把笔记卡大纲改成更接近可执行脚本的结构。',
                '已补强风险提示，避免在证据不足时出现过度承诺。',
                *list(strategy_hints)[:1],
                safe_truncate(source_context, 120),
            ]
        )[:4]

        reviewed = draft_report.model_copy(
            update={
                'title_candidates': titles[:8],
                'note_cards': reviewed_cards[:4],
                'risk_notes': risk_notes[:5],
            }
        )
        return reviewed, review_notes


    def _generate_fallback(
        self,
        campaign: dict[str, str],
        source_context: str,
        source_context_sections: dict[str, str],
        hotspots: Sequence[str],
        strategy_hints: Sequence[str],
    ) -> ReportPayload:
        brand_name = campaign['brand_name']
        product_name = campaign['product_name']
        audience = campaign['target_audience']
        selling_points = self._extract_selling_points(campaign.get('core_selling_points', ''))[:3]
        if not selling_points:
            selling_points = ['\u4fee\u62a4\u5c4f\u969c', '\u6e05\u723d\u80a4\u611f', '\u65e5\u5e38\u7ef4\u7a33']
        hotspot_values = list(hotspots)[:4]
        scene_hints = self._extract_scene_hints(campaign, hotspots)
        primary_scene = scene_hints[0] if scene_hints else '\u901a\u52e4\u4e0e\u6362\u5b63\u7ef4\u7a33'
        secondary_scene = scene_hints[1] if len(scene_hints) > 1 else '\u767d\u5929\u6253\u5e95\u548c\u591c\u95f4\u4fee\u62a4'
        product_anchor = selling_points[0]
        support_anchor = selling_points[1] if len(selling_points) > 1 else selling_points[0]

        audience_insights = [
            f'{audience} \u66f4\u5728\u610f\u80a4\u611f\u662f\u5426\u6e05\u723d\u3001\u573a\u666f\u662f\u5426\u771f\u5b9e\uff0c\u4ee5\u53ca\u5185\u5bb9\u662f\u5426\u50cf\u771f\u5b9e\u5206\u4eab\u800c\u4e0d\u662f\u786c\u5e7f\u3002',
            f'\u5728 {campaign["price_band"]} \u8fd9\u4e2a\u4ef7\u4f4d\u6bb5\uff0c\u7528\u6237\u4f1a\u6a2a\u5411\u5bf9\u6bd4\u7ade\u54c1\u5e76\u5173\u6ce8\u201c\u503c\u4e0d\u503c\u5f97\u6362\u201d\u3002',
            '\u65b0\u54c1\u9636\u6bb5\u66f4\u9002\u5408\u4ece\u75db\u70b9\u3001\u573a\u666f\u548c\u9009\u62e9\u7406\u7531\u5207\u5165\uff0c\u800c\u4e0d\u662f\u5148\u8bb2\u54c1\u724c\u53e3\u53f7\u3002',
        ]

        content_angles = [
            AngleCard(
                angle=f'{point} \u5207\u5165',
                rationale=f'\u56f4\u7ed5\u201c{point}\u201d\u5efa\u7acb\u5185\u5bb9\u4e3b\u7ebf\uff0c\u5e76\u653e\u8fdb\u66f4\u5177\u4f53\u7684\u4f7f\u7528\u573a\u666f\u3002',
                talking_points=[
                    f'{product_name} \u89e3\u51b3\u7684\u5230\u5e95\u662f\u54ea\u4e00\u7c7b\u5177\u4f53\u95ee\u9898\uff1f',
                    '\u4ec0\u4e48\u80a4\u8d28\u3001\u4ec0\u4e48\u573a\u666f\u4e0b\u4f1a\u66f4\u5bb9\u6613\u88ab\u8fd9\u6761\u5185\u5bb9\u6253\u52a8\uff1f',
                    '\u76f8\u6bd4\u6cdb\u6cdb\u79cd\u8349\uff0c\u8fd9\u6761\u5185\u5bb9\u4e3a\u4ec0\u4e48\u66f4\u503c\u5f97\u76f8\u4fe1\uff1f',
                ],
            )
            for point in selling_points
        ]

        title_candidates = [
            f'{primary_scene}\u603b\u8e29\u96f7\u7684\u4eba\uff0c{product_name} \u5148\u770b\u8fd9 3 \u4e2a\u5224\u65ad\u70b9',
            f'\u9884\u7b97 {campaign["price_band"]} \u60f3\u627e\u4fee\u62a4\u7cbe\u534e\uff0c{product_name} \u4e3a\u4ec0\u4e48\u80fd\u8fdb\u5907\u9009',
            f'{product_name} \u4e0d\u5148\u5439\u6210\u5206\uff0c\u5148\u770b {product_anchor} \u5728\u771f\u5b9e\u573a\u666f\u91cc\u591f\u4e0d\u591f\u7a33',
            f'\u6cb9\u654f\u808c\u901a\u52e4\u515a\u600e\u4e48\u6311\u7cbe\u534e\uff1f{product_name} \u8fd9\u6b21\u66f4\u503c\u5f97\u8bb2\u7684\u662f {support_anchor}',
            f'\u6362\u5b63\u5bb9\u6613\u6cdb\u7ea2\u53c8\u6015\u9ecf\u817b\uff0c{product_name} \u9002\u4e0d\u9002\u5408\u5148\u770b\u8fd9\u4efd\u4f7f\u7528\u6e05\u5355',
        ]

        note_cards = [
            NoteCard(
                title=title_candidates[index],
                hook=(
                    f'\u5148\u4e0d\u8bb2\u54c1\u724c\u53e3\u53f7\uff0c\u76f4\u63a5\u56de\u7b54 {audience} \u5728\u201c{primary_scene}\u201d\u91cc\u6700\u5173\u5fc3\u7684\u90a3\u4e2a\u95ee\u9898\uff1a'
                    f'{product_name} \u80fd\u4e0d\u80fd\u628a {selling_points[min(index, len(selling_points) - 1)]} \u8bb2\u5f97\u8db3\u591f\u771f\u5b9e\u3002'
                ),
                outline=[
                    f'\u5148\u8bb2 {audience} \u5728 {primary_scene} \u91cc\u6700\u5bb9\u6613\u9047\u5230\u7684\u75db\u70b9\u548c\u987e\u8651\u3002',
                    f'\u628a {selling_points[min(index, len(selling_points) - 1)]} \u653e\u8fdb {secondary_scene} \u8fd9\u79cd\u66f4\u53ef\u611f\u77e5\u7684\u4f7f\u7528\u573a\u666f\u91cc\u3002',
                    '\u8865\u4e00\u6bb5\u771f\u5b9e\u80a4\u611f\u3001\u4f7f\u7528\u6d41\u7a0b\u6216\u66ff\u6362\u7ade\u54c1\u7684\u7406\u7531\uff0c\u5f3a\u5316\u53ef\u4fe1\u5ea6\u3002',
                    '\u7ed3\u5c3e\u7ed9\u51fa\u6536\u85cf\u3001\u8bc4\u8bba\u6216\u79c1\u4fe1\u627f\u63a5\u52a8\u4f5c\uff0c\u8ba9\u7528\u6237\u77e5\u9053\u4e0b\u4e00\u6b65\u8be5\u600e\u4e48\u505a\u3002',
                ],
                call_to_action='\u53ef\u4ee5\u7559\u8a00\u4f60\u7684\u80a4\u8d28\u548c\u56f0\u6270\uff0c\u6211\u518d\u5e2e\u4f60\u5224\u65ad\u8fd9\u6761\u5185\u5bb9\u5e94\u8be5\u600e\u4e48\u6539\u5f97\u66f4\u8d34\u8fd1\u771f\u5b9e\u9700\u6c42\u3002',
                score=86 - index * 4,
            )
            for index in range(3)
        ]

        schedule_suggestions = [
            ScheduleSlot(phase='\u9884\u70ed', timing='\u7b2c 1-2 \u5929', focus='\u5148\u7528\u771f\u5b9e\u75db\u70b9\u548c\u573a\u666f\u5207\u5165\uff0c\u8ba9\u7528\u6237\u611f\u53d7\u5230\u201c\u8fd9\u4e0d\u662f\u4e00\u6761\u786c\u5e7f\u201d\u3002'),
            ScheduleSlot(phase='\u79cd\u8349', timing='\u7b2c 3-5 \u5929', focus='\u6d4b\u8bd5 2 \u5230 3 \u4e2a\u4e3b\u89d2\u5ea6\uff0c\u89c2\u5bdf\u6536\u85cf\u3001\u8bc4\u8bba\u548c\u641c\u7d22\u53cd\u9988\u3002'),
            ScheduleSlot(phase='\u8f6c\u5316', timing='\u7b2c 6-7 \u5929', focus='\u96c6\u4e2d\u56de\u5e94\u987e\u8651\uff0c\u8865\u8db3\u5bf9\u6bd4\u548c\u79c1\u4fe1\u627f\u63a5\u52a8\u4f5c\u3002'),
        ]

        risk_notes = [
            '\u907f\u514d\u7edd\u5bf9\u5316\u529f\u6548\u3001\u533b\u7597\u5316\u8868\u8fbe\u548c\u201c\u6240\u6709\u4eba\u90fd\u9002\u5408\u201d\u7684\u8bf4\u6cd5\u3002',
            '\u4e0d\u8981\u53ea\u4f9d\u8d56\u54c1\u724c\u7d20\u6750\uff0c\u5c3d\u91cf\u52a0\u5165\u66f4\u5177\u4f53\u7684\u573a\u666f\u548c\u80a4\u611f\u8bc1\u636e\u3002',
            '\u5982\u679c\u6ca1\u6709\u8db3\u591f\u8bc1\u636e\u652f\u6491\uff0c\u5c31\u4e0d\u8981\u5199\u5f97\u50cf\u660e\u786e\u7ed3\u8bba\u3002',
        ]

        summary = (
            f'{brand_name} \u8fd9\u6b21\u66f4\u9002\u5408\u628a {product_name} \u653e\u8fdb\u201c{primary_scene}\u201d\u8fd9\u79cd\u771f\u5b9e\u573a\u666f\u91cc\u8bb2\uff0c'
            f'\u5148\u7528\u201c{product_anchor} + {support_anchor}\u201d\u5efa\u7acb\u53ef\u4fe1\u8ba4\u77e5\uff0c\u518d\u901a\u8fc7\u6536\u85cf\u3001\u641c\u7d22\u548c\u79c1\u4fe1\u52a8\u4f5c\u627f\u63a5\u65b0\u54c1\u51b7\u542f\u52a8\u3002'
        )
        context_snapshot = safe_truncate(
            f'\u54c1\u724c\uff1a{brand_name}\u3002\u4ea7\u54c1\uff1a{product_name}\u3002\u4eba\u7fa4\uff1a{audience}\u3002\u76ee\u6807\uff1a{campaign["marketing_goal"]}\u3002\u8bc1\u636e\uff1a{source_context}',
            220,
        )

        return ReportPayload(
            summary=summary,
            audience_insights=audience_insights,
            content_angles=content_angles,
            title_candidates=title_candidates,
            note_cards=note_cards,
            schedule_suggestions=schedule_suggestions,
            risk_notes=[*risk_notes, *list(strategy_hints)[:1]],
            context_snapshot=context_snapshot,
            hotspots=hotspot_values,
        )

    @classmethod
    def _extract_selling_points(cls, raw_text: str) -> list[str]:
        text = normalize_text(raw_text)
        if not text:
            return []

        text = re.sub('^\\s*\u6838\u5fc3\u5356\u70b9(?:\u805a\u7126)?[:\uff1a]\\s*', '', text, flags=re.IGNORECASE)
        text = re.sub('^\\s*\u56f4\u7ed5\\s+.+?\\s+\u7684\\s*', '', text)
        text = re.sub('\\s*(?:\u5c55\u5f00\u8868\u8fbe|\u4f18\u5148\u5199|\u4f18\u5148\u5f3a\u8c03|\u4f18\u5148\u56f4\u7ed5).*$', '', text)
        text = re.sub(r'^\\s*prioritize\\s+', '', text, flags=re.IGNORECASE)
        text = re.sub(r'\\s+for\\s+.+$', '', text, flags=re.IGNORECASE)

        points: list[str] = []
        for item in split_phrases(text):
            normalized = normalize_text(item)
            lowered = normalized.lower()
            if not normalized or len(normalized) < 2:
                continue
            if any(marker in lowered for marker in cls._instruction_markers()):
                continue
            if normalized not in points:
                points.append(normalized)
        return points[:4]

    @staticmethod
    def _instruction_markers() -> tuple[str, ...]:
        return (
            '\u56f4\u7ed5',
            '\u5c55\u5f00\u8868\u8fbe',
            '\u4f18\u5148\u5199',
            '\u4f18\u5148\u5f3a\u8c03',
            '\u771f\u5b9e\u80a4\u611f',
            '\u4f7f\u7528\u573a\u666f',
            '\u9009\u62e9\u7406\u7531',
            '\u6838\u5fc3\u4eba\u7fa4',
            '\u5185\u5bb9\u8868\u8fbe',
            '\u81ea\u7136\u5e26\u51fa',
            '\u8f7b\u8f6c\u5316\u52a8\u4f5c',
            '\u8865\u5145\u8981\u6c42',
            '\u907f\u514d\u5e7f\u544a\u8154',
            'prioritize',
            'content should',
            'core audience',
            'additional notes',
            'believable use scenes',
        )

    @staticmethod
    def _extract_scene_hints(campaign: dict[str, str], hotspots: Sequence[str]) -> list[str]:
        hints: list[str] = []
        for source in [campaign.get('notes', ''), *hotspots, campaign.get('target_audience', '')]:
            for item in split_phrases(source):
                normalized = normalize_text(item)
                if len(normalized) < 2:
                    continue
                if any(token in normalized for token in ('\u901a\u52e4', '\u6362\u5b63', '\u591c\u95f4', '\u767d\u5929', '\u7a7a\u8c03', '\u529e\u516c\u5ba4', '\u6cb9\u76ae', '\u654f\u611f', '\u6cdb\u7ea2', 'commute', 'seasonal', 'night', 'office')):
                    if normalized not in hints:
                        hints.append(normalized)
                if len(hints) >= 3:
                    return hints
        return hints

    @staticmethod
    def _clean_outline(outline: Sequence[str], campaign: dict[str, str]) -> list[str]:
        cleaned = dedupe_list([normalize_text(item) for item in outline if normalize_text(item)])
        fallback_points = [
            f'先从 {campaign.get("target_audience", "目标人群")} 的真实困扰切入。',
            f'再把 {campaign.get("core_selling_points", campaign.get("product_name", "产品卖点"))} 讲具体。',
            '补一个使用场景和一个更可信的对比理由。',
            '结尾用更轻的收藏、评论或私信引导动作收口。',
        ]
        for item in fallback_points:
            if len(cleaned) >= 4:
                break
            if item not in cleaned:
                cleaned.append(item)
        return cleaned[:5]

    @staticmethod
    def _strengthen_title(title: str, campaign: dict[str, str], index: int) -> str:
        base = normalize_text(title) or campaign.get('product_name', '选题角度')
        product_name = campaign.get('product_name', '').strip()
        if product_name and product_name not in base and len(base) < 38:
            base = f'{product_name}｜{base}'
        if len(base) < 10:
            base = f'{base} · 角度 {index + 1}'
        return base

    @staticmethod
    def _strengthen_hook(hook: str, campaign: dict[str, str], hotspots: Sequence[str]) -> str:
        base = normalize_text(hook)
        audience = campaign.get('target_audience', '目标人群').strip()
        scene_hint = hotspots[0] if hotspots else campaign.get('notes', '').strip()
        if not base:
            base = f'先回答 {audience} 在尝试这款产品前最真实的那个问题。'
        if len(base) < 18:
            suffix = f' 记得把场景拉回到“{scene_hint}”。' if scene_hint else ' 记得把场景和痛点说具体。'
            base = f'{base}{suffix}'
        return base

    @staticmethod
    def _default_call_to_action(campaign: dict[str, str]) -> str:
        if contains_cjk(' '.join(campaign.values())):
            return '引导用户留言自己的肤质、通勤环境或当前困扰，再进一步给出更适配的建议。'
        return 'Invite the audience to comment with skin type, routine, or concern for a more tailored suggestion.'


    def _revise_fallback(self, payload: ReportPayload, prompt: str) -> ReportPayload:
        prompt_text = normalize_text(prompt)
        focus_terms = self._extract_followup_focus_terms(prompt_text)
        focus_label = '、'.join(focus_terms[:2])
        summary = normalize_text(payload.summary)
        summary_updates: list[str] = []
        if focus_label:
            summary_updates.append(f'已把方案收紧到 {focus_label} 相关场景')
        if '标题' in prompt_text:
            summary_updates.append('同步补强标题表达')
        if any(marker in prompt_text for marker in ('重写', '改写', '精简', '压缩', '更像分享', '更口语')):
            summary_updates.append('并压缩重复表述')
        if summary_updates:
            summary = safe_truncate(f"{summary.rstrip('。！？!?')}。{'，'.join(summary_updates)}。", 140)

        updated_titles: list[str] = []
        for title in payload.title_candidates[:5]:
            clean_title = normalize_text(title)
            if focus_label and focus_label not in clean_title and len(clean_title) < 34:
                clean_title = f'{focus_label}\uff5c{clean_title}'
            updated_titles.append(clean_title)

        updated_cards = []
        for card in payload.note_cards:
            outline = dedupe_list(card.outline)
            if focus_label:
                outline = dedupe_list([f'开篇先把 {focus_label} 相关的真实场景和判断点说清楚。', *outline])[:5]
            hook = normalize_text(card.hook)
            if focus_label and focus_label not in hook:
                hook = normalize_text(f'{hook} 先把 {focus_label} 的核心顾虑说具体。')
            updated_cards.append(card.model_copy(update={'hook': hook, 'outline': outline}))

        review_notes = list(payload.review_notes)
        if focus_label:
            review_notes.append(f'已把人群和场景收紧到 {focus_label} 相关表达。')
        if '标题' in prompt_text:
            review_notes.append('已同步补强标题表达，减少泛泛描述。')
        review_notes = dedupe_list(review_notes)[:6]
        return payload.model_copy(
            update={
                'summary': summary,
                'title_candidates': updated_titles or payload.title_candidates,
                'note_cards': updated_cards or payload.note_cards,
                'review_notes': review_notes,
            }
        )

    @staticmethod
    def _extract_followup_focus_terms(prompt_text: str) -> list[str]:
        lowered = prompt_text.lower()
        known_tokens = (
            '通勤',
            '换季',
            '夜间',
            '白天',
            '妆前',
            '急救',
            '油皮',
            '油敏肌',
            '敏感肌',
            '干皮',
            '混油',
            '学生党',
            '宝妈',
            '职场',
            '办公室',
            'oily skin',
            'commute',
            'seasonal',
            'night',
            'office',
        )
        terms: list[str] = []
        for token in known_tokens:
            token_lower = token.lower()
            if token in prompt_text or token_lower in lowered:
                normalized = normalize_text(token)
                if normalized and normalized not in terms:
                    terms.append(normalized)
        if terms:
            return terms[:3]

        for match in re.finditer(r'([\u4e00-\u9fffA-Za-z0-9]{2,8})场景', prompt_text):
            candidate = normalize_text(match.group(1))
            if not candidate:
                continue
            if any(marker in candidate for marker in ('标题', '输出', '修改', '给我', '补一下', '带货视频', '视频')):
                continue
            if candidate not in terms:
                terms.append(candidate)
        return terms[:3]

    def _refine_fallback(self, payload: ReportPayload, prompt: str) -> str:
        top_card = payload.note_cards[0] if payload.note_cards else None
        lead_angle = payload.content_angles[0].angle if payload.content_angles else '当前主角度'
        points = [
            f'调整方向：围绕“{prompt}”重新收紧人群和场景，先把开场语气改得更像真实分享。',
            f'标题优化：优先改《{top_card.title if top_card else "\u5f53\u524d\u4e3b\u6807\u9898"}》，让标题直接点出场景和核心痛点。',
            f'内容补强：在第二段补进“{lead_angle}”对应的解释和对比，让用户更快理解为什么值得看下去。',
            '转化动作：用更轻的收藏、评论、私信引导，不要一上来就写强推销式话术。',
            '风险提醒：避免绝对化功效表达，优先强调体验感、场景和适配性。',
        ]
        return '\n'.join(f'- {item}' for item in points)

    def _format_followup_response(self, raw_text: str) -> str:
        points = bulletize_text(raw_text, max_points=6)
        return '\n'.join(f'- {item}' for item in points)
