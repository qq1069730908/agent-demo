import json
from pathlib import Path

from app.core.config import get_settings
from app.services.rag import Chunker, ContextComposer, KnowledgeIndexer, KnowledgeRetriever


def test_chunker_respects_size_and_overlap():
    chunker = Chunker(chunk_size=50, chunk_overlap=10)
    chunks = chunker.chunk_text('a' * 140, {'source_type': 'asset', 'source_kind': 'test', 'campaign_id': 'c1', 'source_id': 's1', 'source_label': 'label'})

    assert len(chunks) >= 3
    assert all(len(item['text']) <= 120 for item in chunks)
    assert chunks[0]['content_hash'] == chunks[1]['content_hash']


def test_indexer_dedupes_same_campaign_content():
    settings = get_settings()
    settings.rag_index_dir.mkdir(parents=True, exist_ok=True)
    indexer = KnowledgeIndexer()
    text = '油敏肌通勤人群在意轻薄修护、泛红缓解和真实体验。'

    first = indexer.index_asset_text(campaign_id='campaign-1', source_id='asset-1', source_label='brief.txt', text=text)
    second = indexer.index_asset_text(campaign_id='campaign-1', source_id='asset-2', source_label='brief-copy.txt', text=text)

    assert first > 0
    assert second == 0


def test_retriever_prefers_matching_asset_and_case_sources():
    settings = get_settings()
    case_file = settings.rag_case_library_dir / 'commute-case.md'
    case_file.write_text('# 通勤案例\n\n油敏肌通勤场景需要轻薄修护、真实体验和评论区互动。', encoding='utf-8')

    indexer = KnowledgeIndexer()
    indexer.reindex_case_directory()
    indexer.index_asset_text(
        campaign_id='campaign-2',
        source_id='asset-1',
        source_label='brief.txt',
        text='This brief focuses on oily-sensitive commuters who need lightweight barrier repair and realistic conversion cues.',
    )

    retriever = KnowledgeRetriever()
    asset_hits, case_hits = retriever.retrieve(
        query='Barrier Serum oily-sensitive commute repair saves and comments',
        campaign={
            'product_name': 'Barrier Serum',
            'target_audience': 'oily-sensitive commuters',
            'core_selling_points': 'barrier repair, lightweight texture',
            'marketing_goal': 'saves and comments',
            'notes': 'commute repair',
        },
        campaign_id='campaign-2',
        hotspots=['commute repair'],
    )

    assert asset_hits
    assert case_hits
    assert asset_hits[0].metadata['source_label'] == 'brief.txt'

    composer = ContextComposer()
    bundle = composer.compose('Barrier Serum commute repair', asset_hits, case_hits)
    assert bundle['retrieval_summary']['total_hits'] >= 2
    assert 'brief.txt' in json.dumps(bundle['retrieval_summary'], ensure_ascii=False)

