from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable

import requests

from app.core.config import get_settings
from app.db.models import KnowledgeDocument
from app.services.text_utils import collect_keywords, dedupe_list, normalize_text, overlap_count, safe_truncate


@dataclass
class ChunkRecord:
    chunk_id: str
    text: str
    vector: list[float]
    metadata: dict[str, str]
    content_hash: str


@dataclass
class RetrievedChunk:
    chunk_id: str
    text: str
    metadata: dict[str, str]
    score: float
    vector_score: float
    rerank_score: float


class Chunker:
    def __init__(self, chunk_size: int, chunk_overlap: int) -> None:
        self.chunk_size = max(32, chunk_size)
        self.chunk_overlap = max(0, min(chunk_overlap, self.chunk_size // 2))

    def chunk_text(self, text: str, metadata: dict[str, str]) -> list[dict[str, Any]]:
        normalized = normalize_text(text)
        if not normalized:
            return []

        content_hash = hashlib.sha1(normalized.encode('utf-8')).hexdigest()
        chunks: list[dict[str, Any]] = []
        start = 0
        step = max(1, self.chunk_size - self.chunk_overlap)
        chunk_index = 0

        while start < len(normalized):
            snippet = normalized[start : start + self.chunk_size].strip()
            if snippet:
                chunk_id = hashlib.sha1(f'{content_hash}:{chunk_index}'.encode('utf-8')).hexdigest()
                chunks.append(
                    {
                        'chunk_id': chunk_id,
                        'text': snippet,
                        'metadata': {
                            **metadata,
                            'chunk_index': str(chunk_index),
                        },
                        'content_hash': content_hash,
                    }
                )
            if start + self.chunk_size >= len(normalized):
                break
            start += step
            chunk_index += 1

        return chunks


class EmbeddingProvider:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.dimension = 256

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        if self.settings.embed_provider.lower() == 'zhipu' and self.settings.embed_api_key:
            try:
                return self._embed_via_zhipu(texts)
            except Exception:
                pass

        return [self._fallback_embedding(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        vectors = self.embed_texts([text])
        return vectors[0] if vectors else self._fallback_embedding(text)

    def _embed_via_zhipu(self, texts: list[str]) -> list[list[float]]:
        base_url = self.settings.embed_base_url.rstrip('/')
        response = requests.post(
            f'{base_url}/embeddings',
            headers={
                'Authorization': f'Bearer {self.settings.embed_api_key}',
                'Content-Type': 'application/json',
            },
            json={
                'model': self.settings.embed_model,
                'input': texts,
            },
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()
        data = payload.get('data') or []
        vectors = [list(map(float, item.get('embedding', []))) for item in data]
        if len(vectors) != len(texts) or not all(vectors):
            raise ValueError('Invalid embedding response from provider')
        return vectors

    def _fallback_embedding(self, text: str) -> list[float]:
        buckets = [0.0] * self.dimension
        for token in collect_keywords(text, limit=128):
            digest = hashlib.sha1(token.encode('utf-8')).digest()
            for offset in range(0, min(len(digest), 16), 2):
                bucket = digest[offset] % self.dimension
                sign = 1.0 if digest[offset + 1] % 2 == 0 else -1.0
                buckets[bucket] += sign
        norm = math.sqrt(sum(value * value for value in buckets)) or 1.0
        return [round(value / norm, 6) for value in buckets]


class LocalVectorStore:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.root = self.settings.rag_index_dir
        self.root.mkdir(parents=True, exist_ok=True)

    def collection_path(self, collection: str) -> Path:
        return self.root / f'{collection}.json'

    def load(self, collection: str) -> list[dict[str, Any]]:
        path = self.collection_path(collection)
        if not path.exists():
            return []
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
        except json.JSONDecodeError:
            return []
        if isinstance(payload, dict):
            return list(payload.get('items', []))
        if isinstance(payload, list):
            return payload
        return []

    def save(self, collection: str, items: list[dict[str, Any]]) -> None:
        path = self.collection_path(collection)
        payload = {
            'collection': collection,
            'updated_at': datetime.now(UTC).isoformat(),
            'items': items,
        }
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')

    def replace(self, collection: str, items: list[dict[str, Any]]) -> None:
        self.save(collection, items)

    def upsert(self, collection: str, records: list[ChunkRecord], source_id: str | None = None) -> int:
        if not records:
            return 0

        items = self.load(collection)
        incoming_hash = records[0].content_hash
        incoming_campaign = records[0].metadata.get('campaign_id', '')
        incoming_kind = records[0].metadata.get('source_kind', '')
        incoming_base = records[0].metadata.get('knowledge_base_id', '')
        incoming_doc = records[0].metadata.get('knowledge_document_id', '')

        if source_id:
            items = [item for item in items if item.get('metadata', {}).get('source_id') != source_id]

        if incoming_campaign and incoming_hash and any(
            item.get('content_hash') == incoming_hash
            and item.get('metadata', {}).get('campaign_id') == incoming_campaign
            and item.get('metadata', {}).get('source_kind') == incoming_kind
            and item.get('metadata', {}).get('knowledge_base_id', '') == incoming_base
            and item.get('metadata', {}).get('knowledge_document_id', '') == incoming_doc
            for item in items
        ):
            return 0

        existing_ids = {item.get('chunk_id') for item in items}
        appended = 0
        for record in records:
            if record.chunk_id in existing_ids:
                continue
            items.append(asdict(record))
            existing_ids.add(record.chunk_id)
            appended += 1

        self.save(collection, items)
        return appended

    def delete_records(self, collection: str, predicate: Callable[[dict[str, Any]], bool]) -> int:
        items = self.load(collection)
        kept = [item for item in items if not predicate(item)]
        removed = len(items) - len(kept)
        if removed:
            self.save(collection, kept)
        return removed


class KnowledgeIndexer:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.chunker = Chunker(self.settings.rag_chunk_size, self.settings.rag_chunk_overlap)
        self.embedding_provider = EmbeddingProvider()
        self.store = LocalVectorStore()

    def index_asset_text(
        self,
        *,
        campaign_id: str,
        source_id: str,
        source_label: str,
        text: str,
        extra_metadata: dict[str, str] | None = None,
    ) -> int:
        if not self.settings.rag_enabled:
            return 0
        metadata = {
            'source_type': 'asset',
            'source_kind': 'campaign_asset' if campaign_id else 'knowledge_asset',
            'campaign_id': campaign_id,
            'source_id': source_id,
            'source_label': source_label,
            **self._stringify_metadata(extra_metadata),
        }
        return self._index_documents('asset', text, metadata)

    def index_case_text(
        self,
        *,
        source_id: str,
        source_label: str,
        text: str,
        extra_metadata: dict[str, str] | None = None,
    ) -> int:
        if not self.settings.rag_enabled:
            return 0
        metadata = {
            'source_type': 'case',
            'source_kind': 'case_library',
            'campaign_id': '',
            'source_id': source_id,
            'source_label': source_label,
            **self._stringify_metadata(extra_metadata),
        }
        return self._index_documents('case', text, metadata)

    def reindex_case_directory(self, case_dir: Path | None = None, extra_metadata: dict[str, str] | None = None) -> int:
        directory = (case_dir or self.settings.rag_case_library_dir).resolve()
        directory.mkdir(parents=True, exist_ok=True)

        items: list[dict[str, Any]] = []
        total = 0
        metadata_patch = self._stringify_metadata(extra_metadata)
        for path in sorted(directory.rglob('*')):
            if path.is_dir() or path.suffix.lower() not in {'.txt', '.md'}:
                continue
            text = path.read_text(encoding='utf-8')
            metadata = {
                'source_type': 'case',
                'source_kind': 'case_library',
                'campaign_id': '',
                'source_id': str(path.resolve()),
                'source_label': path.stem,
                **metadata_patch,
            }
            chunks = self._build_records(text, metadata)
            items.extend(asdict(record) for record in chunks)
            total += len(chunks)

        self.store.replace('case', items)
        return total

    def delete_documents(self, documents: list[KnowledgeDocument]) -> int:
        if not documents:
            return 0
        document_ids = {item.id for item in documents}
        source_ids = {item.asset_id or item.id for item in documents}
        removed = 0
        removed += self.store.delete_records(
            'asset',
            lambda item: item.get('metadata', {}).get('knowledge_document_id') in document_ids
            or item.get('metadata', {}).get('source_id') in source_ids,
        )
        removed += self.store.delete_records(
            'case',
            lambda item: item.get('metadata', {}).get('knowledge_document_id') in document_ids
            or item.get('metadata', {}).get('source_id') in source_ids,
        )
        return removed

    def _index_documents(self, collection: str, text: str, metadata: dict[str, str]) -> int:
        records = self._build_records(text, metadata)
        if not records:
            return 0
        return self.store.upsert(collection, records, source_id=metadata.get('source_id'))

    def _build_records(self, text: str, metadata: dict[str, str]) -> list[ChunkRecord]:
        chunks = self.chunker.chunk_text(text, metadata)
        if not chunks:
            return []
        vectors = self.embedding_provider.embed_texts([item['text'] for item in chunks])
        records: list[ChunkRecord] = []
        for item, vector in zip(chunks, vectors, strict=True):
            records.append(
                ChunkRecord(
                    chunk_id=item['chunk_id'],
                    text=item['text'],
                    vector=vector,
                    metadata=item['metadata'],
                    content_hash=item['content_hash'],
                )
            )
        return records

    @staticmethod
    def _stringify_metadata(extra_metadata: dict[str, str] | None) -> dict[str, str]:
        if not extra_metadata:
            return {}
        return {str(key): str(value) for key, value in extra_metadata.items() if value is not None}


class KnowledgeRetriever:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.embedding_provider = EmbeddingProvider()
        self.store = LocalVectorStore()
        self.chunker = Chunker(self.settings.rag_chunk_size, self.settings.rag_chunk_overlap)

    def build_query(self, campaign: dict[str, str], hotspots: list[str]) -> str:
        fields = [
            campaign.get('product_name', ''),
            campaign.get('target_audience', ''),
            campaign.get('core_selling_points', ''),
            campaign.get('marketing_goal', ''),
            campaign.get('notes', ''),
            *hotspots[:3],
        ]
        phrases = dedupe_list(fields)
        return ' | '.join(phrases)

    def retrieve(
        self,
        *,
        query: str,
        campaign: dict[str, str],
        campaign_id: str | None = None,
        hotspots: list[str] | None = None,
        runtime_asset_texts: list[str] | None = None,
        allowed_knowledge_base_ids: list[str] | None = None,
        allowed_knowledge_document_ids: list[str] | None = None,
    ) -> tuple[list[RetrievedChunk], list[RetrievedChunk]]:
        if not self.settings.rag_enabled:
            return [], []

        hotspots = hotspots or []
        query_vector = self.embedding_provider.embed_query(query)
        keywords = collect_keywords(
            query,
            campaign.get('product_name', ''),
            campaign.get('target_audience', ''),
            campaign.get('core_selling_points', ''),
            campaign.get('marketing_goal', ''),
            campaign.get('notes', ''),
            *hotspots,
            limit=28,
        )

        asset_items = self._load_items('asset', allowed_knowledge_base_ids, allowed_knowledge_document_ids)
        if campaign_id:
            asset_items = [item for item in asset_items if item.get('metadata', {}).get('campaign_id') in {'', campaign_id}]
        if runtime_asset_texts:
            runtime_items = self._build_runtime_items(runtime_asset_texts, campaign_id or 'runtime')
            asset_items.extend(runtime_items)

        case_items = self._load_items('case', allowed_knowledge_base_ids, allowed_knowledge_document_ids)
        asset_hits = self._search_items(asset_items, query_vector, keywords, self.settings.rag_top_k_asset, stage='note_cards')
        case_hits = self._search_items(case_items, query_vector, keywords, self.settings.rag_top_k_case, stage='titles')
        return asset_hits, case_hits

    def preview(
        self,
        *,
        query: str,
        knowledge_base_ids: list[str] | None = None,
        limit: int = 6,
        stage: str = 'general',
    ) -> list[RetrievedChunk]:
        query_vector = self.embedding_provider.embed_query(query)
        keywords = collect_keywords(query, limit=18)
        items = [*self._load_items('asset', knowledge_base_ids, None), *self._load_items('case', knowledge_base_ids, None)]
        return self._search_items(items, query_vector, keywords, limit=limit, stage=stage)

    def _load_items(
        self,
        collection: str,
        allowed_knowledge_base_ids: list[str] | None,
        allowed_knowledge_document_ids: list[str] | None,
    ) -> list[dict[str, Any]]:
        items = self.store.load(collection)
        return [item for item in items if self._is_item_available(item, allowed_knowledge_base_ids, allowed_knowledge_document_ids)]

    @staticmethod
    def _is_item_available(
        item: dict[str, Any],
        allowed_knowledge_base_ids: list[str] | None,
        allowed_knowledge_document_ids: list[str] | None,
    ) -> bool:
        metadata = item.get('metadata', {}) or {}
        if metadata.get('is_active', 'true').lower() in {'false', '0'}:
            return False
        if allowed_knowledge_document_ids:
            doc_id = metadata.get('knowledge_document_id', '')
            return doc_id in set(allowed_knowledge_document_ids)
        if allowed_knowledge_base_ids is None:
            return True
        knowledge_base_id = metadata.get('knowledge_base_id', '')
        if not knowledge_base_id:
            return metadata.get('source_kind') == 'runtime_asset'
        return knowledge_base_id in allowed_knowledge_base_ids

    def _build_runtime_items(self, texts: list[str], campaign_id: str) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for index, text in enumerate(texts):
            metadata = {
                'source_type': 'asset',
                'source_kind': 'runtime_asset',
                'campaign_id': campaign_id,
                'source_id': f'runtime-{campaign_id}-{index}',
                'source_label': f'运行时素材 {index + 1}',
                'is_active': 'true',
            }
            chunks = self.chunker.chunk_text(text, metadata)
            if not chunks:
                continue
            vectors = self.embedding_provider.embed_texts([item['text'] for item in chunks])
            for chunk, vector in zip(chunks, vectors, strict=True):
                items.append({
                    'chunk_id': chunk['chunk_id'],
                    'text': chunk['text'],
                    'vector': vector,
                    'metadata': chunk['metadata'],
                    'content_hash': chunk['content_hash'],
                })
        return items

    def _search_items(
        self,
        items: list[dict[str, Any]],
        query_vector: list[float],
        keywords: list[str],
        limit: int,
        stage: str = 'general',
    ) -> list[RetrievedChunk]:
        if not items:
            return []

        prelim: list[dict[str, Any]] = []
        for item in items:
            vector = item.get('vector') or []
            if not vector:
                continue
            text = item.get('text', '')
            metadata = item.get('metadata', {}) or {}
            metadata_text = ' '.join(
                [
                    metadata.get('source_label', ''),
                    metadata.get('folder_name', ''),
                    metadata.get('tag_names', '').replace('|', ' '),
                    metadata.get('knowledge_base_name', ''),
                ]
            )
            vector_score = cosine_similarity(query_vector, vector)
            lexical_score = min(1.0, overlap_count(text, keywords) * 0.11 + overlap_count(metadata_text, keywords) * 0.09)
            preliminary_score = round(vector_score * 0.74 + lexical_score * 0.26, 6)
            prelim.append(
                {
                    'item': item,
                    'vector_score': vector_score,
                    'lexical_score': lexical_score,
                    'preliminary_score': preliminary_score,
                }
            )

        prelim.sort(key=lambda value: value['preliminary_score'], reverse=True)
        candidates = prelim[: max(limit * 4, limit + 6)]
        stage_keywords = dedupe_list([*keywords, *self._stage_keywords(stage)])

        ranked: list[RetrievedChunk] = []
        for candidate in candidates:
            item = candidate['item']
            text = item.get('text', '')
            metadata = item.get('metadata', {}) or {}
            metadata_text = ' '.join(
                [
                    metadata.get('source_label', ''),
                    metadata.get('folder_name', ''),
                    metadata.get('tag_names', '').replace('|', ' '),
                    metadata.get('knowledge_base_name', ''),
                ]
            )
            rerank_overlap = overlap_count(text, stage_keywords) + overlap_count(metadata_text, stage_keywords)
            rerank_score = min(1.0, rerank_overlap * 0.07 + candidate['lexical_score'] * 0.42)
            final_score = round(candidate['preliminary_score'] * 0.52 + rerank_score * 0.48, 6)
            ranked.append(
                RetrievedChunk(
                    chunk_id=item.get('chunk_id', ''),
                    text=text,
                    metadata={str(key): str(value) for key, value in metadata.items()},
                    score=final_score,
                    vector_score=candidate['vector_score'],
                    rerank_score=rerank_score,
                )
            )

        ranked.sort(key=lambda item: item.score, reverse=True)
        return ranked[:limit]

    @staticmethod
    def _stage_keywords(stage: str) -> list[str]:
        mapping = {
            'audience': ['人群', '痛点', '肤质', '通勤', '换季', '场景'],
            'angles_titles': ['标题', '钩子', '场景', '对比', '搜索', '收藏'],
            'titles': ['标题', '钩子', '收藏', '搜索', '场景', '对比'],
            'note_cards': ['大纲', '步骤', '体验', '对比', '转化', '评论'],
            'risk': ['风险', '合规', '绝对化', '医疗化', '夸大'],
        }
        return mapping.get(stage, [])


class ContextComposer:
    def __init__(self) -> None:
        self.settings = get_settings()

    def compose(
        self,
        query: str,
        asset_hits: list[RetrievedChunk],
        case_hits: list[RetrievedChunk],
    ) -> dict[str, Any]:
        combined = self._dedupe_chunks([*asset_hits, *case_hits])
        digest: list[str] = []
        lines = ['以下是本次生成可直接引用的检索证据，请优先基于这些素材输出方案。', '', '核心召回证据']

        top_hits = combined[: self.settings.rag_top_k_asset + self.settings.rag_top_k_case]
        for index, item in enumerate(top_hits, start=1):
            source_label = item.metadata.get('source_label', '未知来源')
            source_type = '素材' if item.metadata.get('source_type') == 'asset' else '案例'
            snippet = safe_truncate(item.text, 140)
            lines.append(f'{index}. [{source_type}] {source_label}: {snippet}')
            digest.append(f'{source_type} {source_label}：{snippet}')

        stage_queries = {
            'audience': f'{query} 人群 痛点 场景',
            'angles_titles': f'{query} 角度 标题 钩子 对比 搜索 收藏',
            'note_cards': f'{query} 大纲 步骤 场景 对比 转化 评论',
            'risk': f'{query} 风险 合规 绝对化 医疗化 夸大',
        }
        context_sections: dict[str, str] = {}
        purpose_hits: dict[str, list[RetrievedChunk]] = {}
        title_map = {
            'audience': '人群洞察证据',
            'angles_titles': '角度与标题证据',
            'note_cards': '选题卡证据',
            'risk': '风险提示证据',
        }
        for stage, stage_query in stage_queries.items():
            hits = self.select_supporting_chunks(stage_query, combined, limit=3)
            purpose_hits[stage] = hits
            if not hits:
                context_sections[stage] = '暂无明确证据，请保守表达。'
                continue
            section_lines = [f'[{title_map[stage]}]']
            for item in hits:
                source_label = item.metadata.get('source_label', '未知来源')
                snippet = safe_truncate(item.text, 110)
                section_lines.append(f'- {source_label}: {snippet}')
                digest.append(f'{title_map[stage]} 来自 {source_label}：{snippet}')
            lines.extend(['', *section_lines])
            context_sections[stage] = '\n'.join(section_lines)

        context_block = '\n'.join(lines)[: self.settings.rag_context_char_limit]
        return {
            'context_block': context_block,
            'context_sections': context_sections,
            'retrieved_chunks': combined,
            'retrieval_summary': {
                'query': query,
                'asset_hits': [f"{item.metadata.get('source_label', '素材')}: {safe_truncate(item.text, 80)}" for item in asset_hits],
                'case_hits': [f"{item.metadata.get('source_label', '案例')}: {safe_truncate(item.text, 80)}" for item in case_hits],
                'context_digest': dedupe_list(digest)[:6],
                'total_hits': len(combined),
            },
        }

    def select_supporting_chunks(
        self,
        section_text: str,
        retrieved_chunks: list[RetrievedChunk],
        limit: int = 3,
    ) -> list[RetrievedChunk]:
        keywords = collect_keywords(section_text, limit=18)
        ranked = sorted(
            retrieved_chunks,
            key=lambda item: (
                overlap_count(item.text, keywords),
                overlap_count(' '.join([item.metadata.get('source_label', ''), item.metadata.get('folder_name', ''), item.metadata.get('tag_names', '')]), keywords),
                item.score,
            ),
            reverse=True,
        )
        selected = [item for item in ranked if overlap_count(item.text, keywords) > 0][:limit]
        if selected:
            return selected
        return ranked[:limit]

    @staticmethod
    def _dedupe_chunks(items: list[RetrievedChunk]) -> list[RetrievedChunk]:
        unique: list[RetrievedChunk] = []
        seen: set[str] = set()
        for item in items:
            if item.chunk_id in seen:
                continue
            seen.add(item.chunk_id)
            unique.append(item)
        return unique


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right:
        return 0.0
    size = min(len(left), len(right))
    dot = sum(left[index] * right[index] for index in range(size))
    left_norm = math.sqrt(sum(value * value for value in left[:size])) or 1.0
    right_norm = math.sqrt(sum(value * value for value in right[:size])) or 1.0
    return max(0.0, dot / (left_norm * right_norm))