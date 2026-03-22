from app.services.agent import LaunchPlanningAgent
from app.services.rag import KnowledgeIndexer


CAMPAIGN = {
    'brand_name': 'SkinLab',
    'product_name': 'Barrier Serum',
    'core_selling_points': 'Repair barrier, calm redness, lightweight texture',
    'target_audience': '25-35 oily-sensitive office workers',
    'price_band': '199-299 RMB',
    'competitors': 'La Roche-Posay, Winona',
    'marketing_goal': 'Launch awareness, saves, and private-message inquiry',
    'notes': 'Focus on commute and seasonal recovery scenes',
}


def test_agent_generates_enriched_payload():
    indexer = KnowledgeIndexer()
    indexer.reindex_case_directory()
    indexer.index_asset_text(
        campaign_id='campaign-test',
        source_id='asset-1',
        source_label='brief.txt',
        text='The brief emphasizes oily-sensitive skin, commute recovery, practical conversion cues, and lightweight repair texture.',
    )

    agent = LaunchPlanningAgent()
    report = agent.generate(
        campaign=CAMPAIGN,
        asset_texts=['The brief emphasizes oily-sensitive skin, commute recovery, and practical launch conversion cues.'],
        campaign_id='campaign-test',
    )

    assert report.note_cards
    assert report.score_summary.overall_score > 0
    assert report.grounding_score > 0
    assert report.review_notes is not None
    assert report.input_rewrites
    assert report.retrieval_summary.total_hits >= 1
    assert report.evidence_by_section
    assert report.note_cards[0].score_breakdown is not None
    assert report.note_cards[0].score_breakdown.final_score == report.note_cards[0].score
