from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select

from app.api.deps import DbSession, get_current_user
from app.db.models import Asset, BrandProfile, Campaign, CampaignKnowledgeSelection, GenerationTask, ProjectWorkspace, User
from app.schemas.campaign import AssetResponse, CampaignCreate, CampaignResponse
from app.schemas.task import TaskEnqueueResponse
from app.services.asset_parser import AssetParser
from app.services.knowledge import KnowledgeService
from app.services.rag import KnowledgeIndexer
from app.services.storage import StorageService
from app.services.tasks import BLOCKING_STATUSES, TASK_TYPE_GENERATE_REPORT, enqueue_generation_task, get_queue_position, get_retry_after_seconds


router = APIRouter(prefix='/campaigns', tags=['campaigns'])
storage_service = StorageService()
asset_parser = AssetParser()
knowledge_indexer = KnowledgeIndexer()
knowledge_service = KnowledgeService()



def _load_user_campaign(db: DbSession, user: User, campaign_id: str) -> Campaign:
    campaign = db.get(Campaign, campaign_id)
    if not campaign or campaign.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Campaign not found')
    return campaign


@router.post('', response_model=CampaignResponse)
def create_campaign(
    payload: CampaignCreate,
    db: DbSession,
    user: User = Depends(get_current_user),
) -> CampaignResponse:
    campaign = Campaign(user_id=user.id, **payload.model_dump(exclude={'workspace_title', 'knowledge_document_ids'}))
    db.add(campaign)
    db.flush()

    selected_documents = knowledge_service.load_documents_for_user(
        db,
        user_id=user.id,
        document_ids=list(dict.fromkeys(payload.knowledge_document_ids)),
    )
    if payload.knowledge_document_ids and len(selected_documents) != len(set(payload.knowledge_document_ids)):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Some knowledge documents were not found')
    inactive_documents = [item.source_label for item in selected_documents if not item.is_active]
    if inactive_documents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f'Inactive knowledge documents cannot be selected: {", ".join(inactive_documents[:3])}',
        )

    link = knowledge_service.ensure_workspace_for_campaign(
        db,
        user_id=user.id,
        campaign=campaign,
        workspace_title=payload.workspace_title,
    )
    knowledge_service.replace_campaign_selections(db, campaign=campaign, documents=selected_documents)
    db.commit()
    db.refresh(campaign)
    return CampaignResponse(
        id=campaign.id,
        brand_name=campaign.brand_name,
        product_name=campaign.product_name,
        core_selling_points=campaign.core_selling_points,
        target_audience=campaign.target_audience,
        price_band=campaign.price_band,
        competitors=campaign.competitors,
        marketing_goal=campaign.marketing_goal,
        notes=campaign.notes,
        status=campaign.status,
        created_at=campaign.created_at,
        brand_profile_id=link.brand_profile_id,
        project_workspace_id=link.project_workspace_id,
        selected_document_count=len(selected_documents),
    )


@router.post('/{campaign_id}/assets', response_model=list[AssetResponse])
async def upload_assets(
    campaign_id: str,
    db: DbSession,
    files: list[UploadFile] = File(...),
    user: User = Depends(get_current_user),
) -> list[AssetResponse]:
    campaign = _load_user_campaign(db, user, campaign_id)
    link = knowledge_service.ensure_workspace_for_campaign(db, user_id=user.id, campaign=campaign)
    brand_profile = db.get(BrandProfile, link.brand_profile_id)
    workspace = db.get(ProjectWorkspace, link.project_workspace_id)
    knowledge_base = knowledge_service.ensure_knowledge_base(
        db,
        user_id=user.id,
        brand_profile=brand_profile,
        project_workspace=workspace,
        name=f'{campaign.brand_name} / {campaign.product_name} 品牌知识库',
        kind='asset',
        source_type='brand_material',
        description='收纳该 campaign 的品牌素材、brief 与补充文档。',
    )

    existing_selection_ids = {
        item.knowledge_document_id
        for item in db.execute(
            select(CampaignKnowledgeSelection).where(CampaignKnowledgeSelection.campaign_id == campaign.id)
        ).scalars().all()
    }

    assets: list[AssetResponse] = []
    for upload in files:
        content = await upload.read()
        storage_path = storage_service.save_campaign_file(campaign.id, upload.filename or 'asset', content)
        parsed = asset_parser.parse(upload.filename or 'asset', content)
        asset = Asset(
            campaign_id=campaign.id,
            file_name=upload.filename or 'asset',
            file_type=parsed.file_type,
            mime_type=upload.content_type,
            storage_path=storage_path,
            extracted_text=parsed.extracted_text,
            parsing_status=parsed.parsing_status,
        )
        db.add(asset)
        db.flush()
        knowledge_document_id: str | None = None
        if parsed.parsing_status == 'parsed' and parsed.extracted_text:
            document = knowledge_service.register_asset_document(
                db,
                knowledge_base=knowledge_base,
                campaign=campaign,
                asset=asset,
                parsed_text=parsed.extracted_text,
            )
            chunk_count = knowledge_indexer.index_asset_text(
                campaign_id=campaign.id,
                source_id=asset.id,
                source_label=asset.file_name,
                text=parsed.extracted_text,
                extra_metadata={
                    'knowledge_base_id': knowledge_base.id,
                    'knowledge_document_id': document.id,
                    'brand_profile_id': brand_profile.id,
                    'project_workspace_id': workspace.id,
                    'version': document.version,
                    'is_active': 'true',
                },
            )
            document.chunk_count = chunk_count
            knowledge_document_id = document.id
            knowledge_base.last_indexed_at = asset.created_at
            if document.id not in existing_selection_ids:
                db.add(CampaignKnowledgeSelection(campaign_id=campaign.id, knowledge_document_id=document.id))
                existing_selection_ids.add(document.id)
        assets.append(
            AssetResponse(
                id=asset.id,
                file_name=asset.file_name,
                file_type=asset.file_type,
                mime_type=asset.mime_type,
                parsing_status=asset.parsing_status,
                extracted_text=asset.extracted_text,
                knowledge_document_id=knowledge_document_id,
            )
        )
    db.commit()
    return assets


@router.post('/{campaign_id}/generate', response_model=TaskEnqueueResponse)
def generate_campaign_report(
    campaign_id: str,
    db: DbSession,
    user: User = Depends(get_current_user),
) -> TaskEnqueueResponse:
    campaign = _load_user_campaign(db, user, campaign_id)
    existing_processing_task = db.execute(
        select(GenerationTask).where(
            GenerationTask.task_type == TASK_TYPE_GENERATE_REPORT,
            GenerationTask.target_id == campaign_id,
            GenerationTask.status.in_(BLOCKING_STATUSES),
        )
    ).scalar_one_or_none()
    if existing_processing_task:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='A generation task is already running')

    task = enqueue_generation_task(db, campaign=campaign, user_id=user.id)
    return TaskEnqueueResponse(
        task_id=task.id,
        task_type=task.task_type,
        status=task.status,
        progress=task.progress,
        current_stage=task.current_stage,
        queue_position=get_queue_position(db, task),
        retry_after_seconds=get_retry_after_seconds(task),
    )
