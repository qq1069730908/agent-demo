export function createKnowledgeRenderer({ state, el, escapeHtml, formatDate, dedupe, t, format }) {
  function renderKnowledgeListFilters() {
    const tags = dedupe(state.knowledgeTree.flatMap((item) => (item.tags || []).map((tag) => JSON.stringify({ id: tag.id, name: tag.name })))).map((item) => JSON.parse(item));
    if (el.knowledgeListTag) {
      el.knowledgeListTag.innerHTML = [`<option value="">${escapeHtml(t('knowledgeAllTagsOption'))}</option>`]
        .concat(tags.map((tag) => `<option value="${tag.id}">${escapeHtml(tag.name)}</option>`))
        .join('');
      if (tags.every((tag) => tag.id !== state.knowledgeListFilters.tagId)) {
        state.knowledgeListFilters.tagId = '';
      }
      el.knowledgeListTag.value = state.knowledgeListFilters.tagId;
    }
    if (el.knowledgeListStatus) el.knowledgeListStatus.value = state.knowledgeListFilters.status;
    if (el.knowledgeListSearch) el.knowledgeListSearch.value = state.knowledgeListFilters.keyword;
  }

  function filterKnowledgeBases() {
    const keyword = state.knowledgeListFilters.keyword.trim().toLowerCase();
    return state.knowledgeTree.filter((item) => {
      const base = item.knowledge_base;
      if (state.knowledgeListFilters.status === 'active' && !base.is_active) return false;
      if (state.knowledgeListFilters.status === 'inactive' && base.is_active) return false;
      if (state.knowledgeListFilters.tagId && !(item.tags || []).some((tag) => tag.id === state.knowledgeListFilters.tagId)) return false;
      if (!keyword) return true;
      const haystack = [base.name, base.brand_name, base.product_name, base.workspace_title, base.description]
        .filter(Boolean)
        .join(' ')
        .toLowerCase();
      return haystack.includes(keyword);
    });
  }

  function renderKnowledgeBaseList() {
    const items = filterKnowledgeBases();
    const cards = items.map((item) => {
      const base = item.knowledge_base;
      const statusLabel = base.is_active ? t('knowledgeStatusChipEnabled') : t('knowledgeStatusChipDisabled');
      const identityParts = [base.brand_name, base.product_name].filter(Boolean);
      return `
        <article class="knowledge-base-card">
          <div class="knowledge-base-card-top">
            <div>
              <h3>${escapeHtml(base.name)}</h3>
              ${identityParts.length ? `<p>${escapeHtml(identityParts.join(' / '))}</p>` : ''}
            </div>
            <span class="filter-chip ${base.is_active ? 'is-active' : ''}">${escapeHtml(statusLabel)}</span>
          </div>
          <div class="knowledge-base-card-stats">
            <span>${escapeHtml(format('knowledgeStatDocuments', { count: base.document_count }))}</span>
            <span>${escapeHtml(format('knowledgeStatFolders', { count: base.folder_count }))}</span>
            <span>${escapeHtml(format('knowledgeStatTags', { count: base.tag_count }))}</span>
          </div>
          <div class="knowledge-base-card-meta">${escapeHtml(format('knowledgeLastIndexed', { time: formatDate(base.last_indexed_at) }))}</div>
          <div class="knowledge-base-card-actions">
            <button class="secondary-btn fit-btn" type="button" data-base-action="open" data-base-id="${base.id}">${escapeHtml(t('knowledgeOpenDetail'))}</button>
            <button class="danger-btn fit-btn" type="button" data-base-action="delete" data-base-id="${base.id}">${escapeHtml(t('knowledgeDeleteInline'))}</button>
          </div>
        </article>
      `;
    });

    el.knowledgeBaseList.innerHTML = `
      <article class="knowledge-base-card knowledge-base-card--create" data-base-action="create">
        <div class="knowledge-create-mark">+</div>
        <h3>${escapeHtml(t('knowledgeCreateCardTitle'))}</h3>
        <p>${escapeHtml(t('knowledgeCreateCardDescription'))}</p>
        <button class="secondary-btn fit-btn" type="button" data-base-action="create">${escapeHtml(t('knowledgeCreateCardAction'))}</button>
      </article>
      ${cards.join('') || `<div class="empty-state empty-state--large">${escapeHtml(t('knowledgeEmpty'))}</div>`}
    `;
  }

  function renderKnowledgeDetail() {
    const detail = state.currentKnowledgeBaseDetail;
    if (!detail) return;
    const base = detail.knowledge_base;
    el.knowledgeActiveTitle.textContent = base.name;
    const identityParts = [base.brand_name, base.product_name].filter(Boolean);
    const metaParts = [
      identityParts.length ? identityParts.join(' / ') : '',
      format('knowledgeMetaDocuments', { count: detail.documents.length }),
      format('knowledgeMetaFolders', { count: detail.folders.length }),
      format('knowledgeMetaTags', { count: detail.tags.length }),
      format('knowledgeMetaLastIndexed', { time: formatDate(base.last_indexed_at) }),
    ].filter(Boolean);
    el.knowledgeActiveMeta.textContent = metaParts.join(' · ');
    el.knowledgeToggleBtn.textContent = base.is_active ? t('knowledgeToggleDisable') : t('knowledgeToggleEnable');

    if (el.knowledgeDocSearch) el.knowledgeDocSearch.value = state.knowledgeDetailFilters.keyword;
    renderKnowledgeDetailFilters();
    renderKnowledgeFolderTree();
    renderKnowledgeTagList();
    renderKnowledgeDocumentCards();
  }

  function renderKnowledgeDetailFilters() {
    const detail = state.currentKnowledgeBaseDetail;
    if (!detail) return;
    const folderOptions = [`<option value="">${escapeHtml(t('knowledgeAllFoldersOption'))}</option>`, `<option value="__unfiled__">${escapeHtml(t('knowledgeUnfiledOption'))}</option>`]
      .concat(detail.folders.map((folder) => `<option value="${folder.id}">${escapeHtml(folder.name)}</option>`));
    const tagOptions = [`<option value="">${escapeHtml(t('knowledgeAllTagsOption'))}</option>`]
      .concat(detail.tags.map((tag) => `<option value="${tag.id}">${escapeHtml(tag.name)}</option>`));
    el.knowledgeDetailFolderFilter.innerHTML = folderOptions.join('');
    el.knowledgeDetailTagFilter.innerHTML = tagOptions.join('');
    if (!detail.folders.some((folder) => folder.id === state.knowledgeDetailFilters.folderId) && state.knowledgeDetailFilters.folderId !== '__unfiled__') {
      state.knowledgeDetailFilters.folderId = '';
    }
    if (!detail.tags.some((tag) => tag.id === state.knowledgeDetailFilters.tagId)) {
      state.knowledgeDetailFilters.tagId = '';
    }
    el.knowledgeDetailFolderFilter.value = state.knowledgeDetailFilters.folderId;
    el.knowledgeDetailTagFilter.value = state.knowledgeDetailFilters.tagId;

    el.knowledgeFolderParent.innerHTML = [`<option value="">${escapeHtml(t('knowledgeRootOption'))}</option>`]
      .concat(detail.folders.map((folder) => `<option value="${folder.id}">${escapeHtml(folder.name)}</option>`))
      .join('');
  }

  function filterKnowledgeDetailDocuments() {
    const detail = state.currentKnowledgeBaseDetail;
    if (!detail) return [];
    const keyword = state.knowledgeDetailFilters.keyword.trim().toLowerCase();
    return detail.documents.filter((document) => {
      if (state.knowledgeDetailFilters.folderId === '__unfiled__' && document.folder_id) return false;
      if (state.knowledgeDetailFilters.folderId && state.knowledgeDetailFilters.folderId !== '__unfiled__' && document.folder_id !== state.knowledgeDetailFilters.folderId) return false;
      if (state.knowledgeDetailFilters.tagId && !(document.tags || []).some((tag) => tag.id === state.knowledgeDetailFilters.tagId)) return false;
      if (!keyword) return true;
      const haystack = [document.source_label, document.folder_name, document.source_type].filter(Boolean).join(' ').toLowerCase();
      return haystack.includes(keyword);
    });
  }

  function renderKnowledgeDocumentCards() {
    const detail = state.currentKnowledgeBaseDetail;
    const documents = filterKnowledgeDetailDocuments();
    if (!detail) return;
    if (!documents.length) {
      el.knowledgeDocumentList.innerHTML = `<div class="empty-state">${escapeHtml(t('knowledgeDocumentsEmpty'))}</div>`;
      return;
    }

    el.knowledgeDocumentList.innerHTML = documents.map((document) => {
      const folderOptions = [`<option value="">${escapeHtml(t('knowledgeUnfiledOption'))}</option>`]
        .concat(detail.folders.map((folder) => `<option value="${folder.id}" ${folder.id === document.folder_id ? 'selected' : ''}>${escapeHtml(folder.name)}</option>`));
      const tagButtons = (detail.tags || []).map((tag) => {
        const active = (document.tags || []).some((item) => item.id === tag.id);
        return `<button class="doc-tag-chip ${active ? 'is-active' : ''}" type="button" data-tag-id="${tag.id}">${escapeHtml(tag.name)}</button>`;
      }).join('');
      const meta = format('knowledgeDocMeta', {
        sourceType: document.source_type,
        folderName: document.folder_name || t('knowledgeUnfiledOption'),
        chunkCount: document.chunk_count,
      });
      return `
        <article class="doc-card" data-doc-id="${document.id}">
          <div class="doc-card-head">
            <div>
              <div class="doc-card-title">${escapeHtml(document.source_label)}</div>
              <div class="doc-card-meta">${escapeHtml(meta)}</div>
            </div>
            <label class="doc-active-toggle">
              <input class="doc-active-checkbox" type="checkbox" ${document.is_active ? 'checked' : ''} />
              <span>${escapeHtml(document.is_active ? t('knowledgeDocStatusEnabled') : t('knowledgeDocStatusDisabled'))}</span>
            </label>
          </div>
          <div class="doc-card-tools">
            <label>
              <span class="field-label">${escapeHtml(t('knowledgeMoveToFolder'))}</span>
              <select class="text-input text-select doc-folder-select">${folderOptions.join('')}</select>
            </label>
            <div>
              <div class="field-label">${escapeHtml(t('knowledgeTagsLabelInline'))}</div>
              <div class="filter-chip-row doc-tag-group">${tagButtons || `<span class="muted-inline">${escapeHtml(t('knowledgeNoTagsInline'))}</span>`}</div>
            </div>
          </div>
          <div class="doc-card-foot">
            <span class="doc-card-footnote">${escapeHtml(format('knowledgeCreatedAt', { time: formatDate(document.created_at) }))}</span>
            <button class="secondary-btn fit-btn doc-save-btn" type="button">${escapeHtml(t('knowledgeSaveSettings'))}</button>
          </div>
        </article>
      `;
    }).join('');
  }

  function buildFolderTree(folders, parentId = null) {
    return folders
      .filter((folder) => (folder.parent_id || null) === parentId)
      .map((folder) => ({ ...folder, children: buildFolderTree(folders, folder.id) }));
  }

  function renderFolderTreeNodes(nodes) {
    if (!nodes.length) {
      return `<div class="empty-state">${escapeHtml(t('knowledgeFoldersEmpty'))}</div>`;
    }
    return nodes.map((node) => `
      <div class="folder-tree-item">
        <div class="folder-tree-row">
          <span>${escapeHtml(node.name)}</span>
          <div class="folder-tree-actions">
            <button type="button" class="text-btn text-btn--inline" data-folder-action="rename" data-folder-id="${node.id}">${escapeHtml(t('knowledgeRenameAction'))}</button>
            <button type="button" class="text-btn text-btn--inline danger-inline" data-folder-action="delete" data-folder-id="${node.id}">${escapeHtml(t('knowledgeDeleteActionInline'))}</button>
          </div>
        </div>
        ${node.children.length ? `<div class="folder-tree-children">${renderFolderTreeNodes(node.children)}</div>` : ''}
      </div>
    `).join('');
  }

  function renderKnowledgeFolderTree() {
    const detail = state.currentKnowledgeBaseDetail;
    if (!detail) return;
    const tree = buildFolderTree(detail.folders || []);
    el.knowledgeFolderTree.innerHTML = renderFolderTreeNodes(tree);
  }

  function renderKnowledgeTagList() {
    const detail = state.currentKnowledgeBaseDetail;
    if (!detail) return;
    el.knowledgeTagList.innerHTML = (detail.tags || []).length
      ? detail.tags.map((tag) => `<span class="filter-chip">${escapeHtml(tag.name)}</span>`).join('')
      : `<div class="empty-state">${escapeHtml(t('knowledgeTagsEmpty'))}</div>`;
  }

  return {
    renderKnowledgeListFilters,
    renderKnowledgeBaseList,
    renderKnowledgeDetail,
    renderKnowledgeDetailFilters,
    renderKnowledgeDocumentCards,
    renderKnowledgeFolderTree,
    renderKnowledgeTagList,
  };
}
