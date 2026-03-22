from app.services.agent import LaunchPlanningAgent
from app.services.llm import PlannerLLMService
from app.services.rag import RetrievedChunk


class ExplodingLLM:
    def invoke(self, _messages):
        raise AssertionError('structured inputs should not trigger model rewrite')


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


def test_rewrite_campaign_inputs_prefers_local_rules_for_structured_inputs():
    service = PlannerLLMService()
    service._llm = ExplodingLLM()

    rewritten, snapshot = service.rewrite_campaign_inputs(CAMPAIGN)

    assert rewritten['marketing_goal'] != CAMPAIGN['marketing_goal']
    assert snapshot['marketing_goal'].rewritten == rewritten['marketing_goal']


def test_delivery_polish_ignores_summary_length_only():
    service = PlannerLLMService()
    service._llm = None
    report = service.generate_report(CAMPAIGN, SOURCE_CONTEXT, SOURCE_SECTIONS, ['Commute repair'], ['Hint 1'])
    report = report.model_copy(update={'summary': report.summary + ' This is an intentionally extended summary block used to verify that summary length alone no longer triggers a delivery polish review when the supporting evidence and structure are already sufficient.'})

    retrieved_chunks = [
        RetrievedChunk(
            chunk_id='chunk-summary',
            text=' '.join([report.summary, ' '.join(report.audience_insights)]),
            metadata={'source_label': 'brand brief', 'source_type': 'asset'},
            score=0.95,
            vector_score=0.9,
            rerank_score=0.85,
        ),
        RetrievedChunk(
            chunk_id='chunk-titles',
            text=' '.join(report.title_candidates),
            metadata={'source_label': 'angle brief', 'source_type': 'asset'},
            score=0.93,
            vector_score=0.88,
            rerank_score=0.84,
        ),
        RetrievedChunk(
            chunk_id='chunk-cards',
            text=' '.join(' '.join(card.outline) for card in report.note_cards),
            metadata={'source_label': 'note brief', 'source_type': 'asset'},
            score=0.91,
            vector_score=0.86,
            rerank_score=0.82,
        ),
    ]

    agent = LaunchPlanningAgent()

    assert agent._needs_delivery_polish(report, CAMPAIGN, retrieved_chunks) is False
