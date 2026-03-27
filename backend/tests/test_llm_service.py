import json
from types import SimpleNamespace

from app.services.llm import PlannerLLMService


class DummyLLM:
    def __init__(self, content):
        self._content = content

    def invoke(self, _messages):
        return SimpleNamespace(content=self._content)


class ExplodingLLM:
    def invoke(self, _messages):
        raise AssertionError('compose_followup_answer should not invoke the model')


CAMPAIGN = {
    'brand_name': 'SkinLab',
    'product_name': 'Barrier Serum',
    'core_selling_points': 'Repair barrier, reduce redness, light texture',
    'target_audience': 'Oily sensitive office workers',
    'price_band': '199-299 RMB',
    'competitors': 'Competitor A, Competitor B',
    'marketing_goal': 'Launch awareness and saves',
    'notes': 'Focus on commute and seasonal repair scenes',
}

SOURCE_CONTEXT = 'Retrieved evidence: oily-sensitive office workers care about lightweight barrier repair, commute recovery, and believable comparison cues.'
SOURCE_SECTIONS = {
    'audience': 'office workers care about lightweight barrier repair',
    'angles_titles': 'commute recovery and believable comparison cues',
    'note_cards': 'need practical hooks and conversion actions',
    'risk': 'avoid medical claims and exaggerated promises',
}

CHINESE_CAMPAIGN = {
    'brand_name': '肤研实验室',
    'product_name': '屏障修护精华',
    'core_selling_points': '修护屏障，缓解泛红，清爽轻薄不黏腻',
    'target_audience': '25-35 岁油敏肌职场女性',
    'price_band': '199-299 元',
    'competitors': '理肤泉，薇诺娜',
    'marketing_goal': '提升收藏和私信咨询',
    'notes': '通勤和换季维稳场景',
}


def generate(service: PlannerLLMService, campaign: dict[str, str], hotspots: list[str], hints: list[str]):
    return service.generate_report(campaign, SOURCE_CONTEXT, SOURCE_SECTIONS, hotspots, hints)


def test_generate_report_parses_json_response():
    service = PlannerLLMService()
    payload = {
        'summary': 'A practical launch plan for the new serum.',
        'audience_insights': ['Insight 1', 'Insight 2', 'Insight 3'],
        'content_angles': [
            {
                'angle': 'Commute repair angle',
                'rationale': 'Tie the product to daily commute skin stress.',
                'talking_points': ['Point 1', 'Point 2', 'Point 3'],
            },
            {
                'angle': 'Sensitive skin angle',
                'rationale': 'Explain why it works for sensitive skin.',
                'talking_points': ['Point 1', 'Point 2', 'Point 3'],
            },
            {
                'angle': 'Texture angle',
                'rationale': 'Show light texture and fast absorption.',
                'talking_points': ['Point 1', 'Point 2', 'Point 3'],
            },
        ],
        'title_candidates': ['Title 1', 'Title 2', 'Title 3'],
        'note_cards': [
            {'title': 'Title 1', 'hook': 'Hook 1', 'outline': ['A', 'B', 'C'], 'call_to_action': 'CTA 1', 'score': 88},
            {'title': 'Title 2', 'hook': 'Hook 2', 'outline': ['A', 'B', 'C'], 'call_to_action': 'CTA 2', 'score': 84},
            {'title': 'Title 3', 'hook': 'Hook 3', 'outline': ['A', 'B', 'C'], 'call_to_action': 'CTA 3', 'score': 80},
        ],
        'schedule_suggestions': [
            {'phase': 'Preheat', 'timing': 'Day 1', 'focus': 'Seed awareness'},
            {'phase': 'Seeding', 'timing': 'Day 3', 'focus': 'Push hero angles'},
            {'phase': 'Conversion', 'timing': 'Day 6', 'focus': 'Answer objections'},
        ],
        'risk_notes': ['Risk 1', 'Risk 2', 'Risk 3'],
        'context_snapshot': 'Snapshot',
        'hotspots': ['Hotspot 1', 'Hotspot 2'],
    }
    service._llm = DummyLLM(f"```json\n{json.dumps(payload)}\n```")

    result = generate(service, CAMPAIGN, ['Hotspot 1'], ['Hint 1'])

    assert result.summary == payload['summary']
    assert result.note_cards[0].title == 'Title 1'
    assert len(result.content_angles) == 3


def test_generate_report_falls_back_on_invalid_json():
    service = PlannerLLMService()
    service._llm = DummyLLM('not a json payload')

    result = generate(service, CAMPAIGN, ['Hotspot 1'], ['Hint 1'])

    assert result.title_candidates
    assert result.note_cards


def test_rewrite_campaign_inputs_fallback_builds_model_ready_copy():
    service = PlannerLLMService()
    service._llm = None

    rewritten, snapshot = service.rewrite_campaign_inputs(CAMPAIGN)

    assert rewritten['marketing_goal'] != CAMPAIGN['marketing_goal']
    assert rewritten['target_audience'] != CAMPAIGN['target_audience']
    assert snapshot['marketing_goal'].original == CAMPAIGN['marketing_goal']
    assert snapshot['marketing_goal'].rewritten == rewritten['marketing_goal']


def test_review_report_fallback_returns_review_notes():
    service = PlannerLLMService()
    service._llm = None
    draft = generate(service, CAMPAIGN, ['Commute repair'], ['Hint 1'])

    reviewed, notes = service.review_report(CAMPAIGN, draft, ['Commute repair'], ['Hint 1'], SOURCE_CONTEXT)

    assert notes
    assert reviewed.note_cards
    assert reviewed.risk_notes
    assert len(reviewed.note_cards[0].outline) >= 3


def test_refine_report_outputs_bullets():
    service = PlannerLLMService()
    service._llm = None
    draft = generate(service, CAMPAIGN, ['Commute repair'], ['Hint 1'])

    answer = service.refine_report(draft, '改得更适合油皮通勤场景')

    assert answer.startswith('- ')
    assert '通勤' in answer or '油皮' in answer


def test_compose_followup_answer_avoids_second_model_call():
    service = PlannerLLMService()
    service._llm = None
    draft = generate(service, CAMPAIGN, ['Commute repair'], ['Hint 1'])
    service._llm = ExplodingLLM()

    answer = service.compose_followup_answer(draft, '???????????')

    assert answer.startswith('- ')


def test_rewrite_campaign_inputs_fallback_keeps_selling_points_as_phrases():
    service = PlannerLLMService()
    service._llm = None

    rewritten, _ = service.rewrite_campaign_inputs(CHINESE_CAMPAIGN)

    assert '围绕' not in rewritten['core_selling_points']
    assert '展开表达' not in rewritten['core_selling_points']
    assert '修护屏障' in rewritten['core_selling_points']


def test_generate_report_fallback_avoids_instructional_summary_text():
    service = PlannerLLMService()
    service._llm = None

    rewritten, _ = service.rewrite_campaign_inputs(CHINESE_CAMPAIGN)
    result = generate(service, rewritten, ['通勤维稳'], ['Hint 1'])

    assert '先用 围绕' not in result.summary
    assert '展开表达' not in result.summary
    assert all('围绕' not in title for title in result.title_candidates)


def test_revise_report_fallback_does_not_leak_followup_instruction_text():
    service = PlannerLLMService()
    service._llm = None
    draft = generate(service, CHINESE_CAMPAIGN, ['通勤维稳'], ['Hint 1'])

    revised = service.revise_report_payload(
        draft,
        '改成油皮场景 | 给我修改后的符合抖音场景的标题 | 补一下3个适合抖音带货视频的标题',
    )

    joined_titles = ' '.join(revised.title_candidates)
    joined_outlines = ' '.join(' '.join(card.outline) for card in revised.note_cards)
    joined_hooks = ' '.join(card.hook for card in revised.note_cards)
    joined_review_notes = ' '.join(revised.review_notes)

    assert '给我修改后的符合抖音场景的标题' not in joined_titles
    assert '补一下3个适合抖音带货视频的标题' not in joined_titles
    assert '同时补足：' not in joined_hooks
    assert '优先补充与' not in joined_outlines
    assert '本轮追问重点补强' not in revised.summary
    assert '已根据追问补强' not in joined_review_notes
