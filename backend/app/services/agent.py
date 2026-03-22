from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.schemas.report import EvidenceSnippet, InputRewriteItem, NoteCard, NoteScoreBreakdown, ReportPayload, ReportScoreSummary, RetrievalSummary
from app.services.hotspots import HotspotService
from app.services.llm import PlannerLLMService
from app.services.rag import ContextComposer, KnowledgeRetriever, RetrievedChunk
from app.services.text_utils import collect_keywords, contains_cjk, dedupe_list, normalize_text, overlap_count, safe_truncate

ProgressCallback = Callable[[int, str], None]


class WorkflowState(TypedDict, total=False):
    campaign: dict[str, str]
    campaign_id: str
    normalized_campaign: dict[str, str]
    input_rewrites: dict[str, InputRewriteItem]
    asset_texts: list[str]
    knowledge_base_ids: list[str]
    knowledge_document_ids: list[str]
    retrieval_query: str
    rag_context: str
    rag_context_sections: dict[str, str]
    retrieval_summary: dict[str, object]
    retrieved_chunks: list[RetrievedChunk]
    hotspots: list[str]
    strategy_hints: list[str]
    draft_report: ReportPayload
    review_notes: list[str]
    final_report: ReportPayload


class LaunchPlanningAgent:
    def __init__(self, progress_callback: ProgressCallback | None = None) -> None:
        self.progress_callback = progress_callback or (lambda _progress, _stage: None)
        self.hotspot_service = HotspotService()
        self.llm_service = PlannerLLMService()
        self.retriever = KnowledgeRetriever()
        self.context_composer = ContextComposer()
        self.workflow = self._build_workflow()

    def generate(
        self,
        campaign: dict[str, str],
        asset_texts: list[str],
        campaign_id: str | None = None,
        knowledge_base_ids: list[str] | None = None,
        knowledge_document_ids: list[str] | None = None,
    ) -> ReportPayload:
        initial_state: WorkflowState = {
            'campaign': campaign,
            'campaign_id': campaign_id or '',
            'asset_texts': asset_texts,
            'knowledge_base_ids': knowledge_base_ids or [],
            'knowledge_document_ids': knowledge_document_ids or [],
        }
        result = self.workflow.invoke(initial_state)
        return result['final_report']

    def _build_workflow(self):
        workflow = StateGraph(WorkflowState)
        workflow.add_node('validate_input', self._validate_input)
        workflow.add_node('rewrite_input', self._rewrite_input)
        workflow.add_node('build_query', self._build_query)
        workflow.add_node('retrieve_context', self._retrieve_context)
        workflow.add_node('enrich_hotspots', self._enrich_hotspots)
        workflow.add_node('map_strategy', self._map_strategy)
        workflow.add_node('generate_plan', self._generate_plan)
        workflow.add_node('review_plan', self._review_plan)
        workflow.add_node('score_plan', self._score_plan)
        workflow.add_node('finalize_report', self._finalize_report)

        workflow.add_edge(START, 'validate_input')
        workflow.add_edge('validate_input', 'rewrite_input')
        workflow.add_edge('rewrite_input', 'build_query')
        workflow.add_edge('build_query', 'retrieve_context')
        workflow.add_edge('retrieve_context', 'enrich_hotspots')
        workflow.add_edge('enrich_hotspots', 'map_strategy')
        workflow.add_edge('map_strategy', 'generate_plan')
        workflow.add_edge('generate_plan', 'review_plan')
        workflow.add_edge('review_plan', 'score_plan')
        workflow.add_edge('score_plan', 'finalize_report')
        workflow.add_edge('finalize_report', END)
        return workflow.compile()

    def _validate_input(self, state: WorkflowState) -> WorkflowState:
        self.progress_callback(10, 'validating_input')
        campaign = state['campaign']
        required_fields = [
            'brand_name',
            'product_name',
            'core_selling_points',
            'target_audience',
            'price_band',
            'marketing_goal',
        ]
        missing = [field for field in required_fields if not normalize_text(campaign.get(field, ''))]
        if missing:
            raise ValueError(f"Missing required campaign fields: {', '.join(missing)}")
        return {}

    def _rewrite_input(self, state: WorkflowState) -> WorkflowState:
        self.progress_callback(18, 'rewriting_input')
        normalized_campaign, input_rewrites = self.llm_service.rewrite_campaign_inputs(state['campaign'])
        return {'normalized_campaign': normalized_campaign, 'input_rewrites': input_rewrites}

    def _build_query(self, state: WorkflowState) -> WorkflowState:
        self.progress_callback(28, 'building_query')
        campaign = state.get('normalized_campaign', state['campaign'])
        query = self.retriever.build_query(campaign, state.get('hotspots', []))
        return {'retrieval_query': query}

    def _retrieve_context(self, state: WorkflowState) -> WorkflowState:
        self.progress_callback(40, 'retrieving_context')
        campaign = state.get('normalized_campaign', state['campaign'])
        asset_hits, case_hits = self.retriever.retrieve(
            query=state['retrieval_query'],
            campaign=campaign,
            campaign_id=state.get('campaign_id') or None,
            hotspots=state.get('hotspots', []),
            runtime_asset_texts=state.get('asset_texts', []),
            allowed_knowledge_base_ids=state.get('knowledge_base_ids', []),
            allowed_knowledge_document_ids=state.get('knowledge_document_ids', []),
        )
        bundle = self.context_composer.compose(state['retrieval_query'], asset_hits, case_hits)
        return {
            'rag_context': bundle['context_block'],
            'rag_context_sections': bundle['context_sections'],
            'retrieval_summary': bundle['retrieval_summary'],
            'retrieved_chunks': bundle['retrieved_chunks'],
        }

    def _enrich_hotspots(self, state: WorkflowState) -> WorkflowState:
        self.progress_callback(52, 'enriching_hotspots')
        campaign = state.get('normalized_campaign', state['campaign'])
        keywords = [
            campaign.get('product_name', ''),
            campaign.get('target_audience', ''),
            campaign.get('core_selling_points', ''),
            campaign.get('notes', ''),
            campaign.get('marketing_goal', ''),
        ]
        hotspots = self.hotspot_service.get_hotspots([item for item in keywords if item])
        return {'hotspots': hotspots}

    def _map_strategy(self, state: WorkflowState) -> WorkflowState:
        self.progress_callback(62, 'mapping_strategy')
        campaign = state.get('normalized_campaign', state['campaign'])
        strategy_hints = [
            f"优先从 {campaign['target_audience']} 的具体痛点切入，而不是先讲品牌口号。",
            f"把卖点放进 {campaign['price_band']} 这个价格带的比较语境里，让用户知道为什么值得考虑。",
            f"因为目标是 {campaign['marketing_goal']}，所以内容里要带更轻的收藏、评论、搜索或私信承接动作。",
        ]
        if campaign.get('competitors'):
            strategy_hints.append(f"至少留一个和 {campaign['competitors']} 对比的判断点，帮助用户形成替换理由。")
        return {'strategy_hints': strategy_hints}

    def _generate_plan(self, state: WorkflowState) -> WorkflowState:
        self.progress_callback(78, 'generating_plan')
        campaign = state.get('normalized_campaign', state['campaign'])
        draft = self.llm_service.generate_report(
            campaign=campaign,
            source_context=state.get('rag_context', '暂无检索证据。'),
            source_context_sections=state.get('rag_context_sections', {}),
            hotspots=state.get('hotspots', []),
            strategy_hints=state.get('strategy_hints', []),
        )
        return {'draft_report': draft}

    def _review_plan(self, state: WorkflowState) -> WorkflowState:
        self.progress_callback(86, 'reviewing_plan')
        campaign = state.get('normalized_campaign', state['campaign'])
        hotspots = state.get('hotspots', [])
        sanitized = self._sanitize_report(state['draft_report'], campaign, hotspots)
        retrieved_chunks = state.get('retrieved_chunks', [])
        grounding_coverage = self._estimate_grounding_coverage(sanitized, retrieved_chunks)

        review_reasons: list[str] = []
        if self._has_duplicate_problem(sanitized):
            review_reasons.append('当前草稿的标题或角度重复偏多，需要进一步压缩。')
        if grounding_coverage < 0.58:
            review_reasons.append('当前草稿对检索证据的利用度明显偏低，需要补强落地表达。')
        if len(sanitized.content_angles) < 2 or len(sanitized.note_cards) < 2:
            review_reasons.append('关键模块数量明显不足，需要补足到可交付的基础结构。')
        if any(len(dedupe_list(card.outline)) < 3 for card in sanitized.note_cards[:2]):
            review_reasons.append('核心笔记卡大纲仍不完整，需要补齐到可执行结构。')

        if (
            not review_reasons
            and self.llm_service.has_model()
            and self._needs_delivery_polish(sanitized, campaign, retrieved_chunks)
        ):
            review_reasons.append('当前草稿仍存在明显的证据或结构缺口，需要补一轮交付修正。')

        if review_reasons:
            reviewed_report, review_notes = self.llm_service.review_report(
                campaign=campaign,
                draft_report=sanitized,
                hotspots=hotspots,
                strategy_hints=state.get('strategy_hints', []),
                source_context=state.get('rag_context', '暂无检索证据。'),
            )
            reviewed_report = self._sanitize_report(reviewed_report, campaign, hotspots)
            return {'draft_report': reviewed_report, 'review_notes': dedupe_list([*review_reasons, *review_notes])[:4]}

        return {'draft_report': sanitized, 'review_notes': dedupe_list(review_reasons)[:4]}


    def _needs_delivery_polish(
        self,
        report: ReportPayload,
        campaign: dict[str, str],
        retrieved_chunks: Sequence[RetrievedChunk],
    ) -> bool:
        product_name = normalize_text(campaign.get('product_name', ''))
        top_titles = [normalize_text(title) for title in report.title_candidates[:3] if normalize_text(title)]
        top_cards = [card for card in report.note_cards[:2] if normalize_text(card.title)]
        grounding_coverage = self._estimate_grounding_coverage(report, retrieved_chunks)

        if grounding_coverage < 0.52:
            return True
        if len(top_titles) < 3 or len(top_cards) < 2:
            return True
        if any(len(dedupe_list(card.outline)) < 3 for card in top_cards):
            return True
        if any(len(normalize_text(card.hook)) < 14 for card in top_cards):
            return True
        if product_name and grounding_coverage < 0.62 and not any(product_name in title for title in top_titles):
            return True
        return False

    def _score_plan(self, state: WorkflowState) -> WorkflowState:
        self.progress_callback(92, 'scoring_plan')
        campaign = state.get('normalized_campaign', state['campaign'])
        hotspots = state.get('hotspots', [])
        retrieved_chunks = state.get('retrieved_chunks', [])
        draft = self._sanitize_report(state['draft_report'], campaign, hotspots)
        ranked_titles = self._rank_title_candidates(self._dedupe_titles(draft.title_candidates), campaign, hotspots)

        scored_cards: list[NoteCard] = []
        for index, card in enumerate(draft.note_cards):
            evidence = self.context_composer.select_supporting_chunks(
                ' '.join([card.title, card.hook, ' '.join(card.outline), card.call_to_action]),
                retrieved_chunks,
                limit=2,
            )
            breakdown = self._score_note_card(campaign=campaign, hotspots=hotspots, card=card, evidence=evidence, index=index)
            scored_cards.append(
                card.model_copy(
                    update={
                        'score': breakdown.final_score,
                        'score_breakdown': breakdown,
                        'citations': self._to_evidence_snippets(evidence, limit=2),
                    }
                )
            )

        scored_cards.sort(key=lambda item: item.score, reverse=True)
        evidence_by_section = self._build_section_evidence(draft, retrieved_chunks)
        title_citations = self._build_title_citations(ranked_titles[:6], retrieved_chunks)
        top_cards = scored_cards[:3]
        grounding_score = self._build_grounding_score(evidence_by_section, top_cards, retrieved_chunks)
        low_score_reasons = self._build_low_score_reasons(top_cards, draft, grounding_score)
        score_summary = self._build_report_score_summary(top_cards, draft, grounding_score, low_score_reasons)
        citations = self._build_payload_citations(draft, retrieved_chunks, evidence_by_section)

        final = draft.model_copy(
            update={
                'title_candidates': ranked_titles[:6],
                'note_cards': top_cards,
                'score_summary': score_summary,
                'input_rewrites': state.get('input_rewrites', {}),
                'review_notes': state.get('review_notes', []),
                'grounding_score': grounding_score,
                'retrieval_summary': RetrievalSummary.model_validate(state.get('retrieval_summary', {})),
                'evidence_by_section': evidence_by_section,
                'low_score_reasons': low_score_reasons,
                'citations': citations,
                'title_citations': title_citations,
                'version': max(1, getattr(draft, 'version', 1)),
                'editable_sections': ['summary', 'title_candidates', 'note_cards', 'risk_notes'],
            }
        )
        return {'draft_report': final}

    def _finalize_report(self, state: WorkflowState) -> WorkflowState:
        self.progress_callback(100, 'completed')
        return {'final_report': state['draft_report']}

    @staticmethod
    def _dedupe_titles(titles: Sequence[str]) -> list[str]:
        return dedupe_list(titles)

    def _rank_title_candidates(self, titles: Sequence[str], campaign: dict[str, str], hotspots: Sequence[str]) -> list[str]:
        return sorted(
            self._dedupe_titles(titles),
            key=lambda title: self._title_rank_score(title, campaign, hotspots),
            reverse=True,
        )

    def _title_rank_score(self, title: str, campaign: dict[str, str], hotspots: Sequence[str]) -> float:
        title_text = title.lower()
        keyword_hits = sum(1 for keyword in self._collect_keywords(campaign, hotspots)[:12] if keyword in title_text)
        hotspot_hits = sum(1 for hotspot in hotspots if hotspot and hotspot.lower() in title_text)
        length_score = 9.0 if 10 <= len(title.strip()) <= 28 else 6.0
        scenario_bonus = 4.0 if any(token in title_text for token in self._scene_tokens()) else 0.0
        specificity_bonus = 3.0 if campaign.get('product_name', '').lower() in title_text else 0.0
        return length_score + keyword_hits * 2.6 + hotspot_hits * 1.6 + scenario_bonus + specificity_bonus

    def _sanitize_report(self, report: ReportPayload, campaign: dict[str, str], hotspots: Sequence[str]) -> ReportPayload:
        summary = normalize_text(report.summary)
        if not summary:
            summary = f"{campaign.get('product_name', '这款产品')} 更适合从具体痛点和真实场景切入，再逐步展开成可执行的小红书种草方案。"

        content_angles = self._dedupe_angles(report.content_angles)
        note_cards = [self._repair_note_card(card, campaign, hotspots, index) for index, card in enumerate(report.note_cards)]
        risk_notes = dedupe_list(report.risk_notes)
        if not risk_notes:
            risk_notes = [
                '避免绝对化功效表述和医疗化暗示。',
                '优先使用真实场景和肤感证据，而不是泛泛口号。',
            ]
        else:
            for extra in [
                '避免绝对化功效表述和医疗化暗示。',
                '内容表达持续对准目标人群和营销目标，不要写成泛人群广告。',
            ]:
                if extra not in risk_notes:
                    risk_notes.append(extra)

        title_candidates = self._dedupe_titles(report.title_candidates or [card.title for card in note_cards])
        hotspots_clean = dedupe_list(list(report.hotspots) or list(hotspots))
        audience_insights = dedupe_list(report.audience_insights)[:5]
        context_snapshot = normalize_text(report.context_snapshot)
        if not context_snapshot:
            context_snapshot = (
                f"品牌：{campaign.get('brand_name', '-')}。产品：{campaign.get('product_name', '-')}。"
                f"人群：{campaign.get('target_audience', '-')}。目标：{campaign.get('marketing_goal', '-')}。"
            )

        context_snapshot = safe_truncate(context_snapshot, 220)

        return report.model_copy(
            update={
                'summary': summary,
                'audience_insights': audience_insights,
                'content_angles': content_angles[:4],
                'title_candidates': title_candidates[:8],
                'note_cards': note_cards[:4],
                'risk_notes': risk_notes[:5],
                'hotspots': hotspots_clean[:6],
                'context_snapshot': context_snapshot,
            }
        )

    def _repair_note_card(self, card: NoteCard, campaign: dict[str, str], hotspots: Sequence[str], index: int) -> NoteCard:
        title = self._strengthen_title(card.title, campaign, index)
        hook = self._strengthen_hook(card.hook, campaign, hotspots)
        outline = self._repair_outline(card.outline, campaign)
        call_to_action = normalize_text(card.call_to_action) or self._default_call_to_action(campaign)
        return card.model_copy(
            update={
                'title': title,
                'hook': hook,
                'outline': outline,
                'call_to_action': call_to_action,
            }
        )

    def _repair_outline(self, outline: Sequence[str], campaign: dict[str, str]) -> list[str]:
        cleaned = dedupe_list([normalize_text(item) for item in outline if normalize_text(item)])
        fallback_points = [
            f"先讲 {campaign.get('target_audience', '目标人群')} 当下最在意的具体问题。",
            f"再把 {campaign.get('core_selling_points', campaign.get('product_name', '核心卖点'))} 放进可感知的场景里。",
            '补一个对比点或体验点，让理由更可信。',
            '结尾用更轻的收藏、评论或私信动作收口。',
        ]
        for item in fallback_points:
            if len(cleaned) >= 4:
                break
            if item not in cleaned:
                cleaned.append(item)
        return cleaned[:5]

    def _dedupe_angles(self, angles: Sequence) -> list:
        unique = []
        seen: set[str] = set()
        for angle in angles:
            key = normalize_text(getattr(angle, 'angle', '')).lower()
            if not key or key in seen:
                continue
            seen.add(key)
            talking_points = dedupe_list(getattr(angle, 'talking_points', []))
            if len(talking_points) < 3:
                for extra in [
                    '明确这一角度对应的具体痛点。',
                    '补一个可被感知的使用场景和信任理由。',
                    '说明用户为什么会在这个时间点被打动。',
                ]:
                    if len(talking_points) >= 3:
                        break
                    if extra not in talking_points:
                        talking_points.append(extra)
            unique.append(angle.model_copy(update={'talking_points': talking_points[:4]}))
        return unique

    def _score_note_card(
        self,
        campaign: dict[str, str],
        hotspots: Sequence[str],
        card: NoteCard,
        evidence: Sequence[RetrievedChunk],
        index: int,
    ) -> NoteScoreBreakdown:
        combined_text = ' '.join([card.title, card.hook, ' '.join(card.outline), card.call_to_action])
        combined_lower = combined_text.lower()
        campaign_keywords = self._collect_keywords(campaign, hotspots)
        keyword_hits = sum(1 for keyword in campaign_keywords if keyword and keyword in combined_lower)
        hotspot_hits = sum(1 for hotspot in hotspots if hotspot and hotspot.lower() in combined_lower)

        relevance = min(25.0, 8.0 + keyword_hits * 2.2 + hotspot_hits * 1.4)

        evidence_hits = 0
        evidence_details: list[str] = []
        for item in evidence:
            item_keywords = collect_keywords(item.text, item.metadata.get('source_label', ''), limit=16)
            matches = overlap_count(combined_text, item_keywords)
            if matches > 0:
                evidence_hits += matches
                evidence_details.append(item.metadata.get('source_label', '证据'))
        grounding = min(20.0, 4.0 + min(10.0, evidence_hits * 2.2) + (4.0 if evidence else 0.0))

        outline_points = [item for item in card.outline if normalize_text(item)]
        execution = 6.0
        execution += 6.0 if 3 <= len(outline_points) <= 5 else 3.0
        execution += 4.0 if normalize_text(card.call_to_action) else 0.0
        execution += 4.0 if len(set(point.lower() for point in outline_points)) == len(outline_points) else 1.0
        execution = min(20.0, execution)

        title_length = len(card.title.strip())
        hook_length = len(card.hook.strip())
        title_hook = 6.0
        title_hook += 4.0 if 10 <= title_length <= 28 else 2.0
        title_hook += 3.0 if 18 <= hook_length <= 56 else 1.0
        title_hook += 2.0 if any(token in combined_lower for token in self._scene_tokens()) else 0.0
        title_hook = min(15.0, title_hook)

        conversion = 0.0
        if any(token in combined_lower for token in self._conversion_tokens()):
            conversion += 6.0
        if normalize_text(card.call_to_action):
            conversion += 2.0
        if any(token in combined_lower for token in self._scene_tokens()):
            conversion += 2.0
        conversion = min(10.0, conversion)

        compliance_penalty = 0.0
        if any(token in combined_lower for token in self._risk_tokens()):
            compliance_penalty += 4.0
        compliance_penalty += min(3.0, self._generic_token_hits(combined_lower) * 1.5)
        if index >= 2 and title_length < 12:
            compliance_penalty += 1.0
        compliance = max(0.0, 10.0 - compliance_penalty)

        final_score = round(min(96.0, relevance + grounding + execution + title_hook + conversion + compliance), 1)

        reasons: list[str] = []
        if relevance >= 18:
            reasons.append('与目标人群、卖点和热点词的贴合度较高。')
        else:
            reasons.append('与目标人群或卖点的绑定还不够紧，可以再收窄表达。')
        if grounding >= 14 and evidence_details:
            reasons.append(f"已能被检索证据支撑，主要落在：{'、'.join(dedupe_list(evidence_details)[:2])}。")
        else:
            reasons.append('证据落地度偏弱，建议补更多可验证的场景或体验描述。')
        if execution >= 16:
            reasons.append('结构完整，已经比较接近可执行的笔记脚本。')
        if compliance < 8:
            reasons.append('存在泛化或过度承诺风险，发布前要再收一轮表述。')

        return NoteScoreBreakdown(
            model_score=float(card.score),
            relevance=round(relevance, 1),
            grounding=round(grounding, 1),
            execution=round(execution, 1),
            title_hook=round(title_hook, 1),
            conversion=round(conversion, 1),
            compliance=round(compliance, 1),
            penalties=round(compliance_penalty, 1),
            final_score=final_score,
            reasons=dedupe_list(reasons)[:4],
        )


    def _to_evidence_snippets(self, chunks: Sequence[RetrievedChunk], limit: int = 2) -> list[EvidenceSnippet]:
        return [
            EvidenceSnippet(
                source_type=item.metadata.get('source_type', ''),
                source_label=item.metadata.get('source_label', ''),
                snippet=safe_truncate(item.text, 110),
            )
            for item in list(chunks)[:limit]
        ]

    def _build_title_citations(
        self,
        titles: Sequence[str],
        retrieved_chunks: Sequence[RetrievedChunk],
    ) -> dict[str, list[EvidenceSnippet]]:
        mapping: dict[str, list[EvidenceSnippet]] = {}
        for title in titles:
            selected = self.context_composer.select_supporting_chunks(title, list(retrieved_chunks), limit=2)
            snippets = self._to_evidence_snippets(selected, limit=2)
            if snippets:
                mapping[title] = snippets
        return mapping

    def _build_payload_citations(
        self,
        report: ReportPayload,
        retrieved_chunks: Sequence[RetrievedChunk],
        evidence_by_section: dict[str, list[EvidenceSnippet]],
    ) -> dict[str, list[EvidenceSnippet]]:
        citations: dict[str, list[EvidenceSnippet]] = {
            'sections': [item for values in evidence_by_section.values() for item in values][:6],
        }
        summary_hits = self.context_composer.select_supporting_chunks(report.summary, list(retrieved_chunks), limit=2)
        risk_hits = self.context_composer.select_supporting_chunks(' '.join(report.risk_notes), list(retrieved_chunks), limit=2)
        title_hits = self.context_composer.select_supporting_chunks(' '.join(report.title_candidates), list(retrieved_chunks), limit=2)
        if summary_hits:
            citations['summary'] = self._to_evidence_snippets(summary_hits, limit=2)
        if title_hits:
            citations['titles'] = self._to_evidence_snippets(title_hits, limit=2)
        if risk_hits:
            citations['risk_notes'] = self._to_evidence_snippets(risk_hits, limit=2)
        return citations

    def _build_section_evidence(
        self,
        report: ReportPayload,
        retrieved_chunks: Sequence[RetrievedChunk],
    ) -> dict[str, list[EvidenceSnippet]]:
        if not retrieved_chunks:
            return {}

        section_texts = {
            '人群洞察': ' '.join(report.audience_insights),
            '内容角度': ' '.join(
                f"{item.angle} {item.rationale} {' '.join(item.talking_points)}" for item in report.content_angles
            ),
            '标题候选': ' '.join(report.title_candidates),
            '选题卡': ' '.join(
                ' '.join([card.title, card.hook, ' '.join(card.outline), card.call_to_action]) for card in report.note_cards
            ),
            '发布节奏': ' '.join(f"{item.phase} {item.timing} {item.focus}" for item in report.schedule_suggestions),
            '风险提示': ' '.join(report.risk_notes),
        }

        evidence_map: dict[str, list[EvidenceSnippet]] = {}
        for section, text in section_texts.items():
            selected = self.context_composer.select_supporting_chunks(text, list(retrieved_chunks), limit=3)
            snippets: list[EvidenceSnippet] = []
            for item in selected:
                snippets.append(
                    EvidenceSnippet(
                        source_type=item.metadata.get('source_type', ''),
                        source_label=item.metadata.get('source_label', ''),
                        snippet=safe_truncate(item.text, 110),
                    )
                )
            if snippets:
                evidence_map[section] = snippets
        return evidence_map

    def _build_grounding_score(
        self,
        evidence_by_section: dict[str, list[EvidenceSnippet]],
        cards: Sequence[NoteCard],
        retrieved_chunks: Sequence[RetrievedChunk],
    ) -> float:
        if not retrieved_chunks:
            return 0.0
        section_coverage = min(100.0, len([value for value in evidence_by_section.values() if value]) / 6 * 100.0)
        if not cards:
            return round(section_coverage, 1)
        note_grounding = sum((card.score_breakdown.grounding / 20.0) * 100 for card in cards if card.score_breakdown) / max(1, len(cards))
        return round(section_coverage * 0.45 + note_grounding * 0.55, 1)

    def _build_low_score_reasons(
        self,
        cards: Sequence[NoteCard],
        report: ReportPayload,
        grounding_score: float,
    ) -> list[str]:
        reasons: list[str] = []
        if grounding_score < 70:
            reasons.append('检索证据的利用度还不够高，建议补充更具体的素材或案例。')
        if any(card.score_breakdown and card.score_breakdown.conversion < 6 for card in cards):
            reasons.append('部分笔记卡的收藏、评论或私信承接动作还不够明确。')
        if any(card.score_breakdown and card.score_breakdown.compliance < 8 for card in cards):
            reasons.append('部分表达仍有泛化或过度承诺风险，需要再收紧。')
        if len(dedupe_list(report.title_candidates)) < min(4, len(report.title_candidates)):
            reasons.append('标题候选的差异度还不够高，建议拉开角度和表达策略。')
        if len(report.schedule_suggestions) < 3:
            reasons.append('发布时间和执行建议还不够完整。')
        return dedupe_list(reasons)[:4]

    def _build_report_score_summary(
        self,
        cards: Sequence[NoteCard],
        report: ReportPayload,
        grounding_score: float,
        low_score_reasons: Sequence[str],
    ) -> ReportScoreSummary:
        if not cards:
            return ReportScoreSummary(grounding_score=grounding_score, reasoning=list(low_score_reasons))

        breakdowns = [card.score_breakdown for card in cards if card.score_breakdown is not None]
        if not breakdowns:
            overall = round(sum(card.score for card in cards) / len(cards), 1)
            return ReportScoreSummary(overall_score=overall, grounding_score=grounding_score, reasoning=list(low_score_reasons))

        note_average = round(sum(card.score for card in cards) / len(cards), 1)
        relevance_score = round(sum(self._normalize_score(item.relevance, 25.0) for item in breakdowns) / len(breakdowns), 1)
        execution_score = round(
            sum(self._normalize_score(item.execution + item.title_hook, 35.0) for item in breakdowns) / len(breakdowns),
            1,
        )
        conversion_score = round(sum(self._normalize_score(item.conversion, 10.0) for item in breakdowns) / len(breakdowns), 1)
        compliance_score = round(sum(self._normalize_score(item.compliance, 10.0) for item in breakdowns) / len(breakdowns), 1)
        diversity_score = self._score_diversity(report)
        schedule_score = self._score_schedule(report)

        overall_score = round(
            note_average * 0.55
            + diversity_score * 0.15
            + schedule_score * 0.10
            + grounding_score * 0.10
            + compliance_score * 0.10,
            1,
        )

        reasoning: list[str] = []
        if relevance_score >= 82:
            reasoning.append('人群、卖点与热点词之间的绑定已经比较清晰。')
        else:
            reasoning.append('建议继续压缩表述，让人群、卖点和场景的关系更直接。')
        if execution_score >= 80:
            reasoning.append('当前标题、hook 和大纲已经接近可直接转成内容脚本。')
        else:
            reasoning.append('标题和大纲还可以继续提炼，让每张卡片更像真实可执行内容。')
        if grounding_score >= 75:
            reasoning.append('方案已经较好地利用了上传素材和案例证据。')
        else:
            reasoning.append('当前方案对检索证据的利用还不够充分。')
        reasoning.extend(list(low_score_reasons)[:2])

        return ReportScoreSummary(
            overall_score=overall_score,
            relevance_score=relevance_score,
            execution_score=execution_score,
            conversion_score=conversion_score,
            compliance_score=compliance_score,
            grounding_score=grounding_score,
            reasoning=dedupe_list(reasoning)[:6],
        )

    @staticmethod
    def _normalize_score(value: float, max_value: float) -> float:
        if max_value <= 0:
            return 0.0
        return max(0.0, min(100.0, value / max_value * 100.0))

    @staticmethod
    def _strengthen_title(title: str, campaign: dict[str, str], index: int) -> str:
        base = normalize_text(title) or campaign.get('product_name', '选题角度')
        product_name = campaign.get('product_name', '').strip()
        if product_name and product_name not in base and len(base) < 42:
            base = f'{product_name}｜{base}'
        if len(base) < 10:
            base = f'{base} · 角度 {index + 1}'
        return base

    @staticmethod
    def _strengthen_hook(hook: str, campaign: dict[str, str], hotspots: Sequence[str]) -> str:
        base = normalize_text(hook)
        audience = campaign.get('target_audience', '目标人群').strip()
        scene_hint = next((item for item in hotspots if item), '') or campaign.get('notes', '').strip()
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

    def _collect_keywords(self, campaign: dict[str, str], hotspots: Sequence[str]) -> list[str]:
        return collect_keywords(
            campaign.get('product_name', ''),
            campaign.get('core_selling_points', ''),
            campaign.get('target_audience', ''),
            campaign.get('marketing_goal', ''),
            campaign.get('notes', ''),
            *hotspots,
            limit=20,
        )

    @staticmethod
    def _scene_tokens() -> tuple[str, ...]:
        return (
            'commute', 'seasonal', 'night', 'compare', 'before', 'after', 'scenario', 'experience',
            '通勤', '换季', '夜间', '对比', '场景', '体验', '早晚', '白天',
        )

    @staticmethod
    def _conversion_tokens() -> tuple[str, ...]:
        return (
            'save', 'comment', 'share', 'search', 'dm', 'private message',
            '收藏', '评论', '分享', '搜索', '私信', '留言',
        )

    @staticmethod
    def _risk_tokens() -> tuple[str, ...]:
        return (
            'cure', 'medical', '100%', 'guaranteed', 'perfect for everyone', 'zero irritation',
            '根治', '药用', '医疗', '100%', '绝对', '零刺激', '包治',
        )

    @staticmethod
    def _generic_token_hits(combined_text: str) -> int:
        generic_tokens = (
            'best', 'amazing', 'all skin', 'must buy', 'generic',
            '全肤质', '人人都适合', '必买', '神器', '非常好',
        )
        return sum(1 for token in generic_tokens if token in combined_text)

    def _score_diversity(self, report: ReportPayload) -> float:
        title_ratio = len(dedupe_list(report.title_candidates)) / max(1, len(report.title_candidates))
        angle_ratio = len(dedupe_list([item.angle for item in report.content_angles])) / max(1, len(report.content_angles))
        note_ratio = len(dedupe_list([item.title for item in report.note_cards])) / max(1, len(report.note_cards))
        return round((title_ratio * 45 + angle_ratio * 35 + note_ratio * 20), 1)

    def _score_schedule(self, report: ReportPayload) -> float:
        if not report.schedule_suggestions:
            return 0.0
        complete = sum(
            1 for item in report.schedule_suggestions if normalize_text(item.phase) and normalize_text(item.timing) and normalize_text(item.focus)
        )
        ratio = complete / max(1, len(report.schedule_suggestions))
        count_bonus = min(1.0, len(report.schedule_suggestions) / 3)
        return round((ratio * 70 + count_bonus * 30), 1)

    def _estimate_grounding_coverage(self, report: ReportPayload, retrieved_chunks: Sequence[RetrievedChunk]) -> float:
        if not retrieved_chunks:
            return 0.0
        sections = [
            report.summary,
            ' '.join(report.audience_insights),
            ' '.join(report.title_candidates),
            ' '.join(' '.join(card.outline) for card in report.note_cards),
        ]
        hits = 0
        for section in sections:
            selected = self.context_composer.select_supporting_chunks(section, list(retrieved_chunks), limit=2)
            if selected and any(overlap_count(section, collect_keywords(item.text, item.metadata.get('source_label', ''), limit=16)) > 0 for item in selected):
                hits += 1
        return hits / max(1, len(sections))

    @staticmethod
    def _report_changed(original: ReportPayload, sanitized: ReportPayload) -> bool:
        return original.model_dump(mode='json') != sanitized.model_dump(mode='json')

    def _has_duplicate_problem(self, report: ReportPayload) -> bool:
        return len(dedupe_list(report.title_candidates)) < len(report.title_candidates) or len(dedupe_list([item.angle for item in report.content_angles])) < len(report.content_angles)


def render_report_markdown(payload: ReportPayload) -> str:
    retrieval_summary = payload.retrieval_summary
    context_digest = retrieval_summary.context_digest if hasattr(retrieval_summary, 'context_digest') else retrieval_summary.get('context_digest', [])

    lines = [
        '# 新品种草方案包',
        '',
        f'## 核心摘要\n{payload.summary}',
        '',
    ]

    if payload.score_summary.overall_score:
        lines.extend(
            [
                '## 评分摘要',
                f'- 综合评分：{payload.score_summary.overall_score}',
                f'- 相关性：{payload.score_summary.relevance_score}',
                f'- 可执行性：{payload.score_summary.execution_score}',
                f'- 转化引导：{payload.score_summary.conversion_score}',
                f'- 合规风险：{payload.score_summary.compliance_score}',
                f'- 证据落地度：{payload.grounding_score}',
                '',
            ]
        )

    if payload.low_score_reasons:
        lines.extend(['## 低分原因提示', *[f'- {item}' for item in payload.low_score_reasons], ''])

    if payload.review_notes:
        lines.extend(['## 复核优化说明', *[f'- {item}' for item in payload.review_notes], ''])

    if context_digest:
        lines.extend(['## 检索增强摘要', *[f'- {item}' for item in context_digest], ''])

    lines.extend(['## 人群洞察', *[f'- {item}' for item in payload.audience_insights], ''])
    lines.append('## 内容角度')
    for angle in payload.content_angles:
        lines.append(f'- {angle.angle}：{angle.rationale}')
    lines.extend(['', '## 标题候选'])
    lines.extend([f'- {title}' for title in payload.title_candidates])
    lines.extend(['', '## 发布节奏建议'])
    lines.extend([f'- {slot.phase} / {slot.timing}：{slot.focus}' for slot in payload.schedule_suggestions])
    lines.extend(['', '## 风险提示'])
    lines.extend([f'- {item}' for item in payload.risk_notes])

    if payload.evidence_by_section:
        lines.append('')
        lines.append('## 分区证据')
        for section, snippets in payload.evidence_by_section.items():
            lines.append(f'### {section}')
            for snippet in snippets:
                lines.append(f'- [{snippet.source_type}] {snippet.source_label}：{snippet.snippet}')
            lines.append('')

    return '\n'.join(lines)




