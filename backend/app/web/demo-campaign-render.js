export function createCampaignRenderer({ state, el, escapeHtml, truncateText, dedupe, getAllDocumentsFromTree, getSelectedDocuments, t, format }) {
  function renderCampaignFilters() {
    const activeBases = state.knowledgeTree.filter((item) => item.knowledge_base.is_active);
    state.campaignFilters.baseIds = state.campaignFilters.baseIds.filter((baseId) => activeBases.some((item) => item.knowledge_base.id === baseId));

    el.campaignBaseFilters.innerHTML = activeBases.length
      ? activeBases.map((item) => {
          const active = state.campaignFilters.baseIds.includes(item.knowledge_base.id);
          return `<button class="filter-chip ${active ? 'is-active' : ''}" type="button" data-base-id="${item.knowledge_base.id}">${escapeHtml(item.knowledge_base.name)}</button>`;
        }).join('')
      : `<div class="empty-state">${escapeHtml(t('campaignNoActiveBases'))}</div>`;

    const docs = getAllDocumentsFromTree().filter((item) => item.base_is_active && (!state.campaignFilters.baseIds.length || state.campaignFilters.baseIds.includes(item.knowledge_base.id)));
    const folders = dedupe(docs.filter((item) => item.folder_id).map((item) => JSON.stringify({ id: item.folder_id, name: item.folder_name }))).map((item) => JSON.parse(item));
    el.campaignFolderFilter.innerHTML = [`<option value="">${escapeHtml(t('campaignAllFolders'))}</option>`, `<option value="__unfiled__">${escapeHtml(t('folderUnfiled'))}</option>`]
      .concat(folders.map((folder) => `<option value="${folder.id}">${escapeHtml(folder.name)}</option>`))
      .join('');
    if (![...folders.map((item) => item.id), '', '__unfiled__'].includes(state.campaignFilters.folderId)) {
      state.campaignFilters.folderId = '';
    }
    el.campaignFolderFilter.value = state.campaignFilters.folderId;

    const tags = dedupe(docs.flatMap((item) => (item.tags || []).map((tag) => JSON.stringify({ id: tag.id, name: tag.name })))).map((item) => JSON.parse(item));
    state.campaignFilters.tagIds = state.campaignFilters.tagIds.filter((tagId) => tags.some((tag) => tag.id === tagId));
    el.campaignTagFilters.innerHTML = tags.length
      ? tags.map((tag) => {
          const active = state.campaignFilters.tagIds.includes(tag.id);
          return `<button class="filter-chip ${active ? 'is-active' : ''}" type="button" data-tag-id="${tag.id}">${escapeHtml(tag.name)}</button>`;
        }).join('')
      : `<div class="empty-state">${escapeHtml(t('campaignNoTagsInScope'))}</div>`;
  }

  function searchCampaignDocuments() {
    const keyword = state.campaignFilters.keyword.trim().toLowerCase();
    return getAllDocumentsFromTree().filter((document) => {
      if (!document.base_is_active || !document.is_active) return false;
      if (state.campaignFilters.baseIds.length && !state.campaignFilters.baseIds.includes(document.knowledge_base_id)) return false;
      if (state.campaignFilters.folderId === '__unfiled__' && document.folder_id) return false;
      if (state.campaignFilters.folderId && state.campaignFilters.folderId !== '__unfiled__' && document.folder_id !== state.campaignFilters.folderId) return false;
      if (state.campaignFilters.tagIds.length && !state.campaignFilters.tagIds.every((tagId) => (document.tags || []).some((tag) => tag.id === tagId))) return false;
      if (!keyword) return true;
      const haystack = [document.source_label, document.knowledge_base_name, document.folder_name, document.brand_name, document.product_name]
        .filter(Boolean)
        .join(' ')
        .toLowerCase();
      return haystack.includes(keyword);
    });
  }

  function renderCampaignSelectedSummary() {
    el.openKnowledgePickerBtn.disabled = !state.useKnowledgeEnhancement;
    el.clearSelectedDocsBtn.disabled = !state.useKnowledgeEnhancement || !state.selectedDocumentIds.length;
    if (!state.useKnowledgeEnhancement) {
      el.campaignSelectedSummary.textContent = t('campaignEnhancementOff');
      return;
    }
    const selected = getSelectedDocuments();
    if (!selected.length) {
      el.campaignSelectedSummary.textContent = t('campaignNoSelection');
      return;
    }
    const groups = Object.values(selected.reduce((acc, item) => {
      acc[item.knowledge_base_id] ||= { name: item.knowledge_base_name, items: [] };
      acc[item.knowledge_base_id].items.push(item);
      return acc;
    }, {}));
    el.campaignSelectedSummary.innerHTML = groups.map((group) => `
      <div class="key-line">
        <div class="key-line-title">${escapeHtml(group.name)}</div>
        <div>${group.items.map((item) => escapeHtml(item.source_label)).join('、')}</div>
      </div>
    `).join('');
  }

  function renderCampaignPickerSelectedSummary() {
    const draftSet = new Set(state.campaignPickerDraftIds);
    const selected = getAllDocumentsFromTree().filter((item) => draftSet.has(item.id));
    el.campaignPickerSelectedCount.textContent = String(selected.length);
    el.campaignPickerSelectedList.innerHTML = selected.length
      ? selected.map((item) => `
          <div class="key-line key-line--compact">
            <div class="key-line-title">${escapeHtml(item.knowledge_base_name)}</div>
            <div class="key-line-copy">${escapeHtml(item.source_label)}</div>
          </div>
        `).join('')
      : `<div class="empty-state">${escapeHtml(t('campaignPickerNoSelection'))}</div>`;
  }

  function renderCampaignDocResults() {
    const selectedSet = new Set(state.campaignPickerDraftIds);
    if (!state.campaignDocs.length) {
      el.campaignDocResults.innerHTML = `<div class="empty-state empty-state--large">${escapeHtml(t('campaignNoAvailableDocuments'))}</div>`;
      return;
    }
    el.campaignDocResults.innerHTML = state.campaignDocs.map((document) => {
      const active = selectedSet.has(document.id);
      const meta = format('campaignDocMeta', {
        knowledgeBaseName: document.knowledge_base_name,
        folderName: document.folder_name || t('folderUnfiled'),
        chunkCount: document.chunk_count,
      });
      return `
        <article class="doc-card doc-card--picker">
          <div class="doc-card-head">
            <div>
              <div class="doc-card-title">${escapeHtml(document.source_label)}</div>
              <div class="doc-card-meta">${escapeHtml(meta)}</div>
            </div>
            <button class="secondary-btn fit-btn select-doc-btn ${active ? 'is-active' : ''}" type="button" data-doc-id="${document.id}">${escapeHtml(active ? t('campaignDocSelected') : t('campaignDocSelect'))}</button>
          </div>
          <p class="doc-card-footnote">${escapeHtml(document.brand_name || '')}${document.product_name ? ` / ${escapeHtml(document.product_name)}` : ''}</p>
          <div class="filter-chip-row">${(document.tags || []).map((tag) => `<span class="filter-chip">${escapeHtml(tag.name)}</span>`).join('')}</div>
        </article>
      `;
    }).join('');
  }

  return {
    searchCampaignDocuments,
    renderCampaignFilters,
    renderCampaignSelectedSummary,
    renderCampaignPickerSelectedSummary,
    renderCampaignDocResults,
  };
}
