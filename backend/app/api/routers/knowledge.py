from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import desc, select

from app.api.deps import DbSession, get_current_user
from app.db.models import BrandProfile, CampaignKnowledgeSelection, GenerationTask, KnowledgeBase, KnowledgeDocument, KnowledgeFolder, KnowledgeTag, ProjectWorkspace, User
from app.schemas.knowledge import (
    BrandProfileView,
    KnowledgeBaseCreateRequest,
    KnowledgeBaseDetailResponse,
    KnowledgeBaseListResponse,
    KnowledgeBaseToggleRequest,
    KnowledgeBaseTreeResponse,
    KnowledgeDocumentSearchResponse,
    KnowledgeDocumentUpdateRequest,
    KnowledgeDocumentView,
    KnowledgeFolderCreateRequest,
    KnowledgeFolderUpdateRequest,
    KnowledgeFolderView,
    KnowledgePreviewRequest,
    KnowledgePreviewResponse,
    KnowledgeTagCreateRequest,
    KnowledgeTagView,
    ProjectWorkspaceView,
)
from app.schemas.task import TaskEnqueueResponse
from app.schemas.report import RetrievalPreviewHit, RetrievalPreviewResponse
from app.services.asset_parser import AssetParser
from app.services.knowledge import KnowledgeService
from app.services.rag import KnowledgeIndexer, KnowledgeRetriever
from app.services.storage import StorageService
from app.services.tasks import BLOCKING_STATUSES, TASK_TYPE_REINDEX_KNOWLEDGE_BASE, enqueue_reindex_task, get_queue_position, get_retry_after_seconds


router = APIRouter(prefix='/knowledge-bases', tags=['knowledge-bases'])
document_router = APIRouter(prefix='/knowledge-documents', tags=['knowledge-documents'])
folder_router = APIRouter(prefix='/knowledge-folders', tags=['knowledge-folders'])
asset_parser = AssetParser()
knowledge_service = KnowledgeService()
knowledge_indexer = KnowledgeIndexer()
knowledge_retriever = KnowledgeRetriever()
storage_service = StorageService()
logger = logging.getLogger(__name__)


def _load_base(db: DbSession, user: User, knowledge_base_id: str) -> KnowledgeBase:
    knowledge_base = db.get(KnowledgeBase, knowledge_base_id)
    if not knowledge_base or knowledge_base.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Knowledge base not found')
    return knowledge_base


def _load_folder(db: DbSession, user: User, folder_id: str) -> KnowledgeFolder:
    folder = db.get(KnowledgeFolder, folder_id)
    if not folder or folder.knowledge_base.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Knowledge folder not found')
    return folder


def _load_document(db: DbSession, user: User, document_id: str) -> KnowledgeDocument:
    document = db.get(KnowledgeDocument, document_id)
    if not document or document.knowledge_base.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Knowledge document not found')
    return document


def _has_running_generation_task(db: DbSession, knowledge_base_id: str) -> bool:
    task_id = db.execute(
        select(GenerationTask.id)
        .join(CampaignKnowledgeSelection, CampaignKnowledgeSelection.campaign_id == GenerationTask.campaign_id)
        .join(KnowledgeDocument, KnowledgeDocument.id == CampaignKnowledgeSelection.knowledge_document_id)
        .where(
            KnowledgeDocument.knowledge_base_id == knowledge_base_id,
            GenerationTask.status.in_(BLOCKING_STATUSES),
        )
        .limit(1)
    ).scalar_one_or_none()
    return task_id is not None


def _serialize_base_detail(db: DbSession, knowledge_base: KnowledgeBase) -> KnowledgeBaseDetailResponse:
    brand_profile = db.get(BrandProfile, knowledge_base.brand_profile_id) if knowledge_base.brand_profile_id else None
    workspace = db.get(ProjectWorkspace, knowledge_base.project_workspace_id) if knowledge_base.project_workspace_id else None
    documents = (
        db.execute(
            select(KnowledgeDocument)
            .where(KnowledgeDocument.knowledge_base_id == knowledge_base.id)
            .order_by(desc(KnowledgeDocument.created_at))
        )
        .scalars()
        .all()
    )
    folders = (
        db.execute(select(KnowledgeFolder).where(KnowledgeFolder.knowledge_base_id == knowledge_base.id).order_by(KnowledgeFolder.name.asc()))
        .scalars()
        .all()
    )
    tags = db.execute(select(KnowledgeTag).where(KnowledgeTag.knowledge_base_id == knowledge_base.id).order_by(KnowledgeTag.name.asc())).scalars().all()
    return KnowledgeBaseDetailResponse(
        knowledge_base=knowledge_service.serialize_base(knowledge_base),
        brand_profile=BrandProfileView.model_validate(brand_profile) if brand_profile else None,
        workspace=ProjectWorkspaceView.model_validate(workspace) if workspace else None,
        folders=[KnowledgeFolderView.model_validate(item) for item in folders],
        tags=[KnowledgeTagView.model_validate(item) for item in tags],
        documents=[knowledge_service.serialize_document(item) for item in documents],
    )


def _reindex_document(db: DbSession, knowledge_base: KnowledgeBase, document: KnowledgeDocument) -> int:
    parsed_text = ''
    source_id = document.id
    if document.asset_id:
        from app.db.models import Asset

        asset = db.get(Asset, document.asset_id)
        parsed_text = asset.extracted_text if asset else ''
        source_id = asset.id if asset else document.id
    else:
        file_path = Path(document.source_id)
        if file_path.exists():
            parsed = asset_parser.parse(file_path.name, file_path.read_bytes())
            parsed_text = parsed.extracted_text
    if not parsed_text:
        return 0

    metadata = {
        'knowledge_base_id': knowledge_base.id,
        'knowledge_document_id': document.id,
        'brand_profile_id': knowledge_base.brand_profile_id or '',
        'project_workspace_id': knowledge_base.project_workspace_id or '',
        'version': document.version,
        'is_active': str(document.is_active).lower(),
        'folder_id': document.folder_id or '',
        'folder_name': document.folder.name if document.folder else '',
        'tag_names': '|'.join(sorted(link.tag.name for link in document.tag_links if link.tag)),
        'knowledge_base_name': knowledge_base.name,
    }
    if knowledge_base.kind == 'case':
        return knowledge_indexer.index_case_text(
            source_id=source_id,
            source_label=document.source_label,
            text=parsed_text,
            extra_metadata=metadata,
        )
    return knowledge_indexer.index_asset_text(
        campaign_id=document.campaign_id or '',
        source_id=source_id,
        source_label=document.source_label,
        text=parsed_text,
        extra_metadata=metadata,
    )


@router.get('', response_model=KnowledgeBaseListResponse)
def list_knowledge_bases(db: DbSession, user: User = Depends(get_current_user)) -> KnowledgeBaseListResponse:
    bases = (
        db.execute(select(KnowledgeBase).where(KnowledgeBase.user_id == user.id).order_by(desc(KnowledgeBase.created_at)))
        .scalars()
        .all()
    )
    return KnowledgeBaseListResponse(items=[knowledge_service.serialize_base(base) for base in bases])


@router.get('/tree', response_model=KnowledgeBaseTreeResponse)
def knowledge_base_tree(db: DbSession, user: User = Depends(get_current_user)) -> KnowledgeBaseTreeResponse:
    return KnowledgeBaseTreeResponse(items=knowledge_service.list_tree(db, user_id=user.id))


@router.post('', response_model=KnowledgeBaseDetailResponse)
def create_knowledge_base(
    payload: KnowledgeBaseCreateRequest,
    db: DbSession,
    user: User = Depends(get_current_user),
) -> KnowledgeBaseDetailResponse:
    name = payload.name.strip()
    brand_name = (payload.brand_name or '').strip()
    product_name = (payload.product_name or '').strip()
    workspace_title = (payload.workspace_title or '').strip()
    description = (payload.description or '').strip() or None

    brand_profile = None
    workspace = None
    if brand_name or product_name or workspace_title:
        effective_brand = brand_name or name
        effective_product = product_name or '通用'
        brand_profile = knowledge_service.ensure_brand_profile(
            db,
            user_id=user.id,
            brand_name=effective_brand,
            product_name=effective_product,
        )
        workspace = knowledge_service.ensure_project_workspace(
            db,
            user_id=user.id,
            brand_profile=brand_profile,
            title=workspace_title or f'{effective_brand} / {effective_product} 项目空间',
        )

    knowledge_base = knowledge_service.ensure_knowledge_base(
        db,
        user_id=user.id,
        brand_profile=brand_profile,
        project_workspace=workspace,
        name=name,
        kind=payload.kind,
        source_type=payload.source_type,
        description=description,
    )
    db.commit()
    db.refresh(knowledge_base)
    return _serialize_base_detail(db, knowledge_base)

@router.get('/{knowledge_base_id}', response_model=KnowledgeBaseDetailResponse)
def get_knowledge_base(knowledge_base_id: str, db: DbSession, user: User = Depends(get_current_user)) -> KnowledgeBaseDetailResponse:
    return _serialize_base_detail(db, _load_base(db, user, knowledge_base_id))


@router.delete('/{knowledge_base_id}')
def delete_knowledge_base(knowledge_base_id: str, db: DbSession, user: User = Depends(get_current_user)) -> dict[str, str]:
    knowledge_base = _load_base(db, user, knowledge_base_id)
    if _has_running_generation_task(db, knowledge_base.id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='Knowledge base is referenced by a running task')

    documents = db.execute(select(KnowledgeDocument).where(KnowledgeDocument.knowledge_base_id == knowledge_base.id)).scalars().all()
    removable_paths = [document.source_id for document in documents if document.source_id and not document.asset_id]

    try:
        knowledge_indexer.delete_documents(documents)
    except Exception:  # pragma: no cover - cleanup safeguard
        logger.exception('Failed to delete vector records for knowledge base', extra={'knowledge_base_id': knowledge_base.id})

    try:
        storage_service.delete_paths(removable_paths)
    except Exception:  # pragma: no cover - cleanup safeguard
        logger.exception('Failed to delete storage files for knowledge base', extra={'knowledge_base_id': knowledge_base.id})

    db.delete(knowledge_base)
    db.commit()
    return {'status': 'deleted', 'knowledge_base_id': knowledge_base.id}


@router.post('/{knowledge_base_id}/documents', response_model=list[KnowledgeDocumentView])
async def upload_knowledge_documents(
    knowledge_base_id: str,
    db: DbSession,
    files: list[UploadFile] = File(...),
    user: User = Depends(get_current_user),
) -> list[KnowledgeDocumentView]:
    knowledge_base = _load_base(db, user, knowledge_base_id)
    documents: list[KnowledgeDocumentView] = []
    bucket = f'knowledge-{knowledge_base.id}'
    for upload in files:
        content = await upload.read()
        storage_path = storage_service.save_bucket_file(bucket, upload.filename or 'document', content)
        parsed = asset_parser.parse(upload.filename or 'document', content)
        document = knowledge_service.register_external_document(
            db,
            knowledge_base=knowledge_base,
            source_id=storage_path,
            source_label=upload.filename or Path(storage_path).name,
            source_type='case' if knowledge_base.kind == 'case' else 'asset',
            mime_type=upload.content_type,
            parsing_status=parsed.parsing_status,
            parsed_text=parsed.extracted_text,
        )
        chunk_count = _reindex_document(db, knowledge_base, document)
        document.chunk_count = chunk_count
        knowledge_base.last_indexed_at = datetime.now(UTC)
        documents.append(knowledge_service.serialize_document(document))
    db.commit()
    return documents


@router.post('/{knowledge_base_id}/folders', response_model=KnowledgeFolderView)
def create_knowledge_folder(
    knowledge_base_id: str,
    payload: KnowledgeFolderCreateRequest,
    db: DbSession,
    user: User = Depends(get_current_user),
) -> KnowledgeFolderView:
    knowledge_base = _load_base(db, user, knowledge_base_id)
    parent = None
    if payload.parent_id:
        parent = _load_folder(db, user, payload.parent_id)
        if parent.knowledge_base_id != knowledge_base.id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Parent folder must belong to the same knowledge base')
    folder = knowledge_service.ensure_folder(db, knowledge_base=knowledge_base, name=payload.name.strip(), parent=parent)
    db.commit()
    db.refresh(folder)
    return KnowledgeFolderView.model_validate(folder)


@router.post('/{knowledge_base_id}/tags', response_model=KnowledgeTagView)
def create_knowledge_tag(
    knowledge_base_id: str,
    payload: KnowledgeTagCreateRequest,
    db: DbSession,
    user: User = Depends(get_current_user),
) -> KnowledgeTagView:
    knowledge_base = _load_base(db, user, knowledge_base_id)
    tag = knowledge_service.ensure_tag(db, knowledge_base=knowledge_base, name=payload.name.strip())
    db.commit()
    db.refresh(tag)
    return KnowledgeTagView.model_validate(tag)


@router.post('/{knowledge_base_id}/toggle', response_model=KnowledgeBaseDetailResponse)
def toggle_knowledge_base(
    knowledge_base_id: str,
    payload: KnowledgeBaseToggleRequest,
    db: DbSession,
    user: User = Depends(get_current_user),
) -> KnowledgeBaseDetailResponse:
    knowledge_base = _load_base(db, user, knowledge_base_id)
    knowledge_base.is_active = payload.is_active
    knowledge_base.status = 'active' if payload.is_active else 'inactive'
    for document in knowledge_base.documents:
        document.is_active = payload.is_active
        _reindex_document(db, knowledge_base, document)
    db.commit()
    db.refresh(knowledge_base)
    return _serialize_base_detail(db, knowledge_base)


@router.post('/{knowledge_base_id}/reindex', response_model=TaskEnqueueResponse)
def reindex_knowledge_base(knowledge_base_id: str, db: DbSession, user: User = Depends(get_current_user)) -> TaskEnqueueResponse:
    knowledge_base = _load_base(db, user, knowledge_base_id)
    existing_task = db.execute(
        select(GenerationTask).where(
            GenerationTask.task_type == TASK_TYPE_REINDEX_KNOWLEDGE_BASE,
            GenerationTask.target_id == knowledge_base.id,
            GenerationTask.status.in_(BLOCKING_STATUSES),
        )
    ).scalar_one_or_none()
    if existing_task:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='A reindex task is already running')

    task = enqueue_reindex_task(db, knowledge_base=knowledge_base, user_id=user.id)
    return TaskEnqueueResponse(
        task_id=task.id,
        task_type=task.task_type,
        status=task.status,
        progress=task.progress,
        current_stage=task.current_stage,
        queue_position=get_queue_position(db, task),
        retry_after_seconds=get_retry_after_seconds(task),
    )


@router.post('/{knowledge_base_id}/preview', response_model=KnowledgePreviewResponse)
def preview_knowledge_base(
    knowledge_base_id: str,
    payload: KnowledgePreviewRequest,
    db: DbSession,
    user: User = Depends(get_current_user),
) -> KnowledgePreviewResponse:
    knowledge_base = _load_base(db, user, knowledge_base_id)
    hits = knowledge_retriever.preview(
        query=payload.query,
        knowledge_base_ids=[knowledge_base.id],
        limit=payload.limit,
        stage=payload.stage,
    )
    preview = RetrievalPreviewResponse(
        query=payload.query,
        items=[
            RetrievalPreviewHit(
                source_type=item.metadata.get('source_type', ''),
                source_label=item.metadata.get('source_label', ''),
                score=item.score,
                text=item.text,
            )
            for item in hits
        ],
    )
    return KnowledgePreviewResponse(knowledge_base_id=knowledge_base.id, preview=preview)


@folder_router.patch('/{folder_id}', response_model=KnowledgeFolderView)
def update_knowledge_folder(
    folder_id: str,
    payload: KnowledgeFolderUpdateRequest,
    db: DbSession,
    user: User = Depends(get_current_user),
) -> KnowledgeFolderView:
    folder = _load_folder(db, user, folder_id)
    updates = payload.model_dump(exclude_unset=True)
    if 'name' in updates and updates['name']:
        folder.name = updates['name'].strip()
    if 'parent_id' in updates:
        parent = None
        parent_id = updates['parent_id']
        if parent_id:
            parent = _load_folder(db, user, parent_id)
            if parent.knowledge_base_id != folder.knowledge_base_id:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Parent folder must belong to the same knowledge base')
            if parent.id == folder.id:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Folder cannot be parent of itself')
        folder.parent_id = parent.id if parent else None
    db.commit()
    db.refresh(folder)
    return KnowledgeFolderView.model_validate(folder)


@folder_router.delete('/{folder_id}')
def delete_knowledge_folder(folder_id: str, db: DbSession, user: User = Depends(get_current_user)) -> dict[str, str]:
    folder = _load_folder(db, user, folder_id)
    has_children = db.execute(select(KnowledgeFolder).where(KnowledgeFolder.parent_id == folder.id)).scalar_one_or_none()
    has_documents = db.execute(select(KnowledgeDocument).where(KnowledgeDocument.folder_id == folder.id)).scalar_one_or_none()
    if has_children or has_documents:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='Only empty folders can be deleted')
    db.delete(folder)
    db.commit()
    return {'status': 'deleted', 'folder_id': folder_id}


@document_router.get('/search', response_model=KnowledgeDocumentSearchResponse)
def search_knowledge_documents(
    db: DbSession,
    user: User = Depends(get_current_user),
    knowledge_base_ids: list[str] = Query(default=[]),
    folder_ids: list[str] = Query(default=[]),
    tag_ids: list[str] = Query(default=[]),
    keyword: str | None = Query(default=None),
    active_only: bool = Query(default=True),
) -> KnowledgeDocumentSearchResponse:
    documents = knowledge_service.search_documents(
        db,
        user_id=user.id,
        knowledge_base_ids=knowledge_base_ids,
        folder_ids=folder_ids,
        tag_ids=tag_ids,
        keyword=keyword,
        active_only=active_only,
    )
    return KnowledgeDocumentSearchResponse(items=[knowledge_service.serialize_document(item) for item in documents])


@document_router.patch('/{document_id}', response_model=KnowledgeDocumentView)
def update_knowledge_document(
    document_id: str,
    payload: KnowledgeDocumentUpdateRequest,
    db: DbSession,
    user: User = Depends(get_current_user),
) -> KnowledgeDocumentView:
    document = _load_document(db, user, document_id)
    updates = payload.model_dump(exclude_unset=True)
    folder = document.folder
    if 'folder_id' in updates:
        folder = None
        if updates['folder_id']:
            folder = _load_folder(db, user, updates['folder_id'])
            if folder.knowledge_base_id != document.knowledge_base_id:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Folder must belong to the same knowledge base')
    if 'tag_ids' in updates and updates['tag_ids'] is not None:
        valid_tags = db.execute(
            select(KnowledgeTag).where(
                KnowledgeTag.id.in_(updates['tag_ids']),
                KnowledgeTag.knowledge_base_id == document.knowledge_base_id,
            )
        ).scalars().all()
        if len(valid_tags) != len(set(updates['tag_ids'])):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Some tags do not belong to this knowledge base')
    knowledge_service.update_document(
        db,
        document=document,
        folder=folder,
        tag_ids=updates.get('tag_ids'),
        is_active=updates.get('is_active'),
    )
    _reindex_document(db, document.knowledge_base, document)
    db.commit()
    db.refresh(document)
    return knowledge_service.serialize_document(document)