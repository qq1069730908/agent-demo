from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    Asset,
    BrandProfile,
    Campaign,
    CampaignKnowledgeSelection,
    CampaignWorkspaceLink,
    KnowledgeBase,
    KnowledgeDocument,
    KnowledgeDocumentTag,
    KnowledgeFolder,
    KnowledgeTag,
    ProjectWorkspace,
    ReportFeedback,
)
from app.schemas.knowledge import KnowledgeBaseTreeItem, KnowledgeDocumentView, KnowledgeFolderNode, KnowledgeTagView


class KnowledgeService:
    def ensure_workspace_for_campaign(
        self,
        db: Session,
        *,
        user_id: str,
        campaign: Campaign,
        workspace_title: str | None = None,
    ) -> CampaignWorkspaceLink:
        link = db.execute(select(CampaignWorkspaceLink).where(CampaignWorkspaceLink.campaign_id == campaign.id)).scalar_one_or_none()
        if link:
            return link

        brand_profile = self.ensure_brand_profile(db, user_id=user_id, brand_name=campaign.brand_name, product_name=campaign.product_name)
        workspace = self.ensure_project_workspace(
            db,
            user_id=user_id,
            brand_profile=brand_profile,
            title=workspace_title or f'{campaign.brand_name} / {campaign.product_name} 项目空间',
        )
        link = CampaignWorkspaceLink(
            campaign_id=campaign.id,
            brand_profile_id=brand_profile.id,
            project_workspace_id=workspace.id,
        )
        db.add(link)
        db.flush()
        self.ensure_knowledge_base(
            db,
            user_id=user_id,
            brand_profile=brand_profile,
            project_workspace=workspace,
            name=f'{campaign.brand_name} / {campaign.product_name} 品牌知识库',
            kind='asset',
            source_type='brand_material',
            description='收纳该 campaign 的品牌素材、brief 与补充文档。',
        )
        return link

    def ensure_brand_profile(self, db: Session, *, user_id: str, brand_name: str, product_name: str) -> BrandProfile:
        profile = db.execute(
            select(BrandProfile).where(
                BrandProfile.user_id == user_id,
                BrandProfile.brand_name == brand_name,
                BrandProfile.product_name == product_name,
            )
        ).scalar_one_or_none()
        if profile:
            return profile
        profile = BrandProfile(user_id=user_id, brand_name=brand_name, product_name=product_name)
        db.add(profile)
        db.flush()
        return profile

    def ensure_project_workspace(
        self,
        db: Session,
        *,
        user_id: str,
        brand_profile: BrandProfile,
        title: str,
    ) -> ProjectWorkspace:
        workspace = db.execute(
            select(ProjectWorkspace).where(
                ProjectWorkspace.user_id == user_id,
                ProjectWorkspace.brand_profile_id == brand_profile.id,
                ProjectWorkspace.title == title,
            )
        ).scalar_one_or_none()
        if workspace:
            return workspace
        workspace = ProjectWorkspace(user_id=user_id, brand_profile_id=brand_profile.id, title=title)
        db.add(workspace)
        db.flush()
        return workspace

    def ensure_knowledge_base(
        self,
        db: Session,
        *,
        user_id: str,
        brand_profile: BrandProfile | None,
        project_workspace: ProjectWorkspace | None,
        name: str,
        kind: str,
        source_type: str,
        description: str | None = None,
    ) -> KnowledgeBase:
        query = select(KnowledgeBase).where(
            KnowledgeBase.user_id == user_id,
            KnowledgeBase.name == name,
            KnowledgeBase.kind == kind,
        )
        if brand_profile is not None:
            query = query.where(KnowledgeBase.brand_profile_id == brand_profile.id)
        else:
            query = query.where(KnowledgeBase.brand_profile_id.is_(None))
        if project_workspace is not None:
            query = query.where(KnowledgeBase.project_workspace_id == project_workspace.id)
        else:
            query = query.where(KnowledgeBase.project_workspace_id.is_(None))

        knowledge_base = db.execute(query.order_by(desc(KnowledgeBase.created_at))).scalar_one_or_none()
        if knowledge_base:
            return knowledge_base

        knowledge_base = KnowledgeBase(
            user_id=user_id,
            brand_profile_id=brand_profile.id if brand_profile else None,
            project_workspace_id=project_workspace.id if project_workspace else None,
            name=name,
            kind=kind,
            source_type=source_type,
            description=description,
            is_active=True,
        )
        db.add(knowledge_base)
        db.flush()
        return knowledge_base

    def ensure_default_case_base(self, db: Session, *, user_id: str) -> KnowledgeBase:
        return self.ensure_knowledge_base(
            db,
            user_id=user_id,
            brand_profile=None,
            project_workspace=None,
            name='默认案例知识库',
            kind='case',
            source_type='case_library',
            description='沉淀通用热点案例、标题范式和内容结构参考。',
        )

    def load_documents_for_user(self, db: Session, *, user_id: str, document_ids: list[str]) -> list[KnowledgeDocument]:
        if not document_ids:
            return []
        documents = (
            db.execute(
                select(KnowledgeDocument)
                .join(KnowledgeBase, KnowledgeDocument.knowledge_base_id == KnowledgeBase.id)
                .options(
                    selectinload(KnowledgeDocument.folder),
                    selectinload(KnowledgeDocument.tag_links).selectinload(KnowledgeDocumentTag.tag),
                    selectinload(KnowledgeDocument.knowledge_base),
                )
                .where(
                    KnowledgeDocument.id.in_(document_ids),
                    KnowledgeBase.user_id == user_id,
                )
            )
            .scalars()
            .all()
        )
        deduped = {document.id: document for document in documents}
        return [deduped[item] for item in document_ids if item in deduped]

    def replace_campaign_selections(self, db: Session, *, campaign: Campaign, documents: list[KnowledgeDocument]) -> None:
        db.query(CampaignKnowledgeSelection).filter(CampaignKnowledgeSelection.campaign_id == campaign.id).delete(synchronize_session=False)
        seen: set[str] = set()
        for document in documents:
            if document.id in seen:
                continue
            seen.add(document.id)
            db.add(CampaignKnowledgeSelection(campaign_id=campaign.id, knowledge_document_id=document.id))
        db.flush()

    def get_campaign_scope(self, db: Session, campaign_id: str) -> tuple[CampaignWorkspaceLink | None, list[str], list[str]]:
        link = db.execute(select(CampaignWorkspaceLink).where(CampaignWorkspaceLink.campaign_id == campaign_id)).scalar_one_or_none()
        if not link:
            return None, [], []

        selected_documents = (
            db.execute(
                select(KnowledgeDocument)
                .join(CampaignKnowledgeSelection, CampaignKnowledgeSelection.knowledge_document_id == KnowledgeDocument.id)
                .join(KnowledgeBase, KnowledgeDocument.knowledge_base_id == KnowledgeBase.id)
                .where(
                    CampaignKnowledgeSelection.campaign_id == campaign_id,
                    KnowledgeDocument.is_active.is_(True),
                    KnowledgeBase.is_active.is_(True),
                )
            )
            .scalars()
            .all()
        )
        selected_document_ids = [item.id for item in selected_documents]
        selected_base_ids = sorted({item.knowledge_base_id for item in selected_documents})
        if selected_document_ids:
            return link, selected_base_ids, selected_document_ids

        base_ids = [
            item.id
            for item in db.execute(
                select(KnowledgeBase).where(
                    KnowledgeBase.is_active.is_(True),
                    (
                        (KnowledgeBase.brand_profile_id == link.brand_profile_id)
                        | (KnowledgeBase.project_workspace_id == link.project_workspace_id)
                        | ((KnowledgeBase.kind == 'case') & (KnowledgeBase.project_workspace_id.is_(None)))
                    ),
                )
            )
            .scalars()
            .all()
        ]
        return link, base_ids, []

    def register_asset_document(
        self,
        db: Session,
        *,
        knowledge_base: KnowledgeBase,
        campaign: Campaign,
        asset: Asset,
        parsed_text: str,
    ) -> KnowledgeDocument:
        content_hash = hashlib.sha1(parsed_text.encode('utf-8')).hexdigest()
        latest = db.execute(
            select(KnowledgeDocument)
            .where(
                KnowledgeDocument.knowledge_base_id == knowledge_base.id,
                KnowledgeDocument.source_id == asset.id,
            )
            .order_by(desc(KnowledgeDocument.version))
        ).scalars().first()
        if latest and latest.content_hash == content_hash and latest.is_active:
            return latest

        existing = db.execute(
            select(KnowledgeDocument).where(
                KnowledgeDocument.knowledge_base_id == knowledge_base.id,
                KnowledgeDocument.source_id == asset.id,
                KnowledgeDocument.is_active.is_(True),
            )
        ).scalars().all()
        for item in existing:
            item.is_active = False

        document = KnowledgeDocument(
            knowledge_base_id=knowledge_base.id,
            campaign_id=campaign.id,
            asset_id=asset.id,
            source_id=asset.id,
            source_label=asset.file_name,
            source_type='asset',
            mime_type=asset.mime_type,
            version=(latest.version + 1) if latest else 1,
            content_hash=content_hash,
            parsing_status=asset.parsing_status,
            chunk_count=0,
            is_active=True,
        )
        knowledge_base.version = max(knowledge_base.version, document.version)
        knowledge_base.last_indexed_at = datetime.now(UTC)
        db.add(document)
        db.flush()
        return document

    def register_external_document(
        self,
        db: Session,
        *,
        knowledge_base: KnowledgeBase,
        source_id: str,
        source_label: str,
        source_type: str,
        mime_type: str | None,
        parsing_status: str,
        parsed_text: str,
    ) -> KnowledgeDocument:
        content_hash = hashlib.sha1(parsed_text.encode('utf-8')).hexdigest()
        latest = db.execute(
            select(KnowledgeDocument)
            .where(
                KnowledgeDocument.knowledge_base_id == knowledge_base.id,
                KnowledgeDocument.source_id == source_id,
            )
            .order_by(desc(KnowledgeDocument.version))
        ).scalars().first()
        if latest and latest.content_hash == content_hash and latest.is_active:
            return latest

        document = KnowledgeDocument(
            knowledge_base_id=knowledge_base.id,
            campaign_id=None,
            asset_id=None,
            source_id=source_id,
            source_label=source_label,
            source_type=source_type,
            mime_type=mime_type,
            version=(latest.version + 1) if latest else 1,
            content_hash=content_hash,
            parsing_status=parsing_status,
            chunk_count=0,
            is_active=True,
        )
        knowledge_base.version = max(knowledge_base.version, document.version)
        knowledge_base.last_indexed_at = datetime.now(UTC)
        db.add(document)
        db.flush()
        return document

    def sync_case_documents(self, db: Session, *, knowledge_base: KnowledgeBase, case_dir: Path) -> tuple[int, list[KnowledgeDocument]]:
        case_dir = case_dir.resolve()
        documents: list[KnowledgeDocument] = []
        for path in sorted(case_dir.rglob('*')):
            if path.is_dir() or path.suffix.lower() not in {'.txt', '.md'}:
                continue
            text = path.read_text(encoding='utf-8')
            document = self.register_external_document(
                db,
                knowledge_base=knowledge_base,
                source_id=str(path.resolve()),
                source_label=path.stem,
                source_type='case',
                mime_type='text/markdown' if path.suffix.lower() == '.md' else 'text/plain',
                parsing_status='parsed',
                parsed_text=text,
            )
            documents.append(document)
        return len(documents), documents

    def ensure_folder(
        self,
        db: Session,
        *,
        knowledge_base: KnowledgeBase,
        name: str,
        parent: KnowledgeFolder | None = None,
    ) -> KnowledgeFolder:
        folder = db.execute(
            select(KnowledgeFolder).where(
                KnowledgeFolder.knowledge_base_id == knowledge_base.id,
                KnowledgeFolder.parent_id == (parent.id if parent else None),
                KnowledgeFolder.name == name,
            )
        ).scalar_one_or_none()
        if folder:
            return folder
        folder = KnowledgeFolder(knowledge_base_id=knowledge_base.id, parent_id=parent.id if parent else None, name=name)
        db.add(folder)
        db.flush()
        return folder

    def ensure_tag(self, db: Session, *, knowledge_base: KnowledgeBase, name: str) -> KnowledgeTag:
        tag = db.execute(
            select(KnowledgeTag).where(
                KnowledgeTag.knowledge_base_id == knowledge_base.id,
                KnowledgeTag.name == name,
            )
        ).scalar_one_or_none()
        if tag:
            return tag
        tag = KnowledgeTag(knowledge_base_id=knowledge_base.id, name=name)
        db.add(tag)
        db.flush()
        return tag

    def update_document(
        self,
        db: Session,
        *,
        document: KnowledgeDocument,
        folder: KnowledgeFolder | None,
        tag_ids: list[str] | None,
        is_active: bool | None,
    ) -> KnowledgeDocument:
        if folder is not None or document.folder_id is not None:
            document.folder_id = folder.id if folder else None
        if is_active is not None:
            document.is_active = is_active
        if tag_ids is not None:
            self.replace_document_tags(db, document=document, tag_ids=tag_ids)
        db.flush()
        return document

    def replace_document_tags(self, db: Session, *, document: KnowledgeDocument, tag_ids: list[str]) -> None:
        db.query(KnowledgeDocumentTag).filter(KnowledgeDocumentTag.knowledge_document_id == document.id).delete(synchronize_session=False)
        seen: set[str] = set()
        for tag_id in tag_ids:
            if tag_id in seen:
                continue
            seen.add(tag_id)
            db.add(KnowledgeDocumentTag(knowledge_document_id=document.id, knowledge_tag_id=tag_id))
        db.flush()

    def serialize_document(self, document: KnowledgeDocument) -> KnowledgeDocumentView:
        return KnowledgeDocumentView(
            id=document.id,
            knowledge_base_id=document.knowledge_base_id,
            knowledge_base_name=document.knowledge_base.name if document.knowledge_base else None,
            folder_id=document.folder_id,
            folder_name=document.folder.name if document.folder else None,
            campaign_id=document.campaign_id,
            asset_id=document.asset_id,
            source_id=document.source_id,
            source_label=document.source_label,
            source_type=document.source_type,
            mime_type=document.mime_type,
            version=document.version,
            content_hash=document.content_hash,
            parsing_status=document.parsing_status,
            chunk_count=document.chunk_count,
            is_active=document.is_active,
            tags=[KnowledgeTagView.model_validate(link.tag) for link in document.tag_links if link.tag],
            created_at=document.created_at,
        )

    def build_tree_item(self, knowledge_base: KnowledgeBase) -> KnowledgeBaseTreeItem:
        documents = [self.serialize_document(item) for item in sorted(knowledge_base.documents, key=lambda doc: doc.created_at, reverse=True)]
        folders = sorted(knowledge_base.folders, key=lambda item: (item.parent_id or '', item.name.lower()))
        folder_nodes: dict[str, KnowledgeFolderNode] = {
            folder.id: KnowledgeFolderNode(
                id=folder.id,
                knowledge_base_id=folder.knowledge_base_id,
                parent_id=folder.parent_id,
                name=folder.name,
            )
            for folder in folders
        }
        roots: list[KnowledgeFolderNode] = []
        for folder in folders:
            node = folder_nodes[folder.id]
            if folder.parent_id and folder.parent_id in folder_nodes:
                folder_nodes[folder.parent_id].children.append(node)
            else:
                roots.append(node)

        unfiled_documents: list[KnowledgeDocumentView] = []
        for document in documents:
            if document.folder_id and document.folder_id in folder_nodes:
                folder_nodes[document.folder_id].documents.append(document)
            else:
                unfiled_documents.append(document)

        return KnowledgeBaseTreeItem(
            knowledge_base=self.serialize_base(knowledge_base),
            tags=[KnowledgeTagView.model_validate(item) for item in sorted(knowledge_base.tags, key=lambda tag: tag.name.lower())],
            folders=roots,
            unfiled_documents=unfiled_documents,
        )

    def serialize_base(self, base: KnowledgeBase) -> 'KnowledgeBaseView':
        from app.schemas.knowledge import KnowledgeBaseView

        return KnowledgeBaseView(
            id=base.id,
            brand_profile_id=base.brand_profile_id,
            project_workspace_id=base.project_workspace_id,
            brand_name=base.brand_profile.brand_name if base.brand_profile else None,
            product_name=base.brand_profile.product_name if base.brand_profile else None,
            workspace_title=base.project_workspace.title if base.project_workspace else None,
            name=base.name,
            kind=base.kind,
            source_type=base.source_type,
            version=base.version,
            status=base.status,
            is_active=base.is_active,
            description=base.description,
            last_indexed_at=base.last_indexed_at,
            created_at=base.created_at,
            document_count=len(base.documents),
            folder_count=len(base.folders),
            tag_count=len(base.tags),
        )

    def list_tree(self, db: Session, *, user_id: str) -> list[KnowledgeBaseTreeItem]:
        bases = (
            db.execute(
                select(KnowledgeBase)
                .options(
                    selectinload(KnowledgeBase.brand_profile),
                    selectinload(KnowledgeBase.project_workspace),
                    selectinload(KnowledgeBase.documents).selectinload(KnowledgeDocument.folder),
                    selectinload(KnowledgeBase.documents).selectinload(KnowledgeDocument.knowledge_base),
                    selectinload(KnowledgeBase.documents).selectinload(KnowledgeDocument.tag_links).selectinload(KnowledgeDocumentTag.tag),
                    selectinload(KnowledgeBase.folders),
                    selectinload(KnowledgeBase.tags),
                )
                .where(KnowledgeBase.user_id == user_id)
                .order_by(desc(KnowledgeBase.created_at))
            )
            .scalars()
            .all()
        )
        return [self.build_tree_item(base) for base in bases]

    def search_documents(
        self,
        db: Session,
        *,
        user_id: str,
        knowledge_base_ids: list[str],
        folder_ids: list[str],
        tag_ids: list[str],
        keyword: str | None,
        active_only: bool,
    ) -> list[KnowledgeDocument]:
        query = (
            select(KnowledgeDocument)
            .join(KnowledgeBase, KnowledgeDocument.knowledge_base_id == KnowledgeBase.id)
            .options(
                selectinload(KnowledgeDocument.folder),
                selectinload(KnowledgeDocument.knowledge_base),
                selectinload(KnowledgeDocument.tag_links).selectinload(KnowledgeDocumentTag.tag),
            )
            .where(KnowledgeBase.user_id == user_id)
            .order_by(desc(KnowledgeDocument.created_at))
        )
        if knowledge_base_ids:
            query = query.where(KnowledgeDocument.knowledge_base_id.in_(knowledge_base_ids))
        if folder_ids:
            query = query.where(KnowledgeDocument.folder_id.in_(folder_ids))
        if active_only:
            query = query.where(KnowledgeDocument.is_active.is_(True), KnowledgeBase.is_active.is_(True))
        documents = db.execute(query).scalars().all()
        if tag_ids:
            documents = [item for item in documents if {link.knowledge_tag_id for link in item.tag_links} & set(tag_ids)]
        if keyword:
            lowered = keyword.lower()
            documents = [
                item
                for item in documents
                if lowered in item.source_label.lower()
                or lowered in (item.folder.name.lower() if item.folder else '')
                or any(lowered in link.tag.name.lower() for link in item.tag_links if link.tag)
            ]
        return documents

    def summarize_feedback(self, feedback_entries: list[ReportFeedback]) -> dict[str, int]:
        summary: dict[str, int] = {}
        for item in feedback_entries:
            summary[item.rating] = summary.get(item.rating, 0) + 1
        return summary