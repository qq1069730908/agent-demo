import { API_BASE, DEFAULT_DEMO, QUICK_PROMPTS, RATING_OPTIONS, ROUTES, STAGE_MAP, TEXT } from './demo-config.js';

const state = {
  currentTaskId: '',
  currentTask: null,
  currentReportId: '',
  currentReport: null,
  currentFeedback: { items: [], summary: {} },
  currentKnowledgeBaseId: '',
  currentKnowledgeBaseDetail: null,
  knowledgeTree: [],
  historyItems: [],
  campaignDocs: [],
  selectedDocumentIds: [],
  campaignPickerDraftIds: [],
  campaignPickerOpen: false,
  useKnowledgeEnhancement: false,
  campaignFilters: { baseIds: [], folderId: '', tagIds: [], keyword: '' },
  knowledgeListFilters: { keyword: '', status: 'all', tagId: '' },
  knowledgeDetailFilters: { keyword: '', folderId: '', tagId: '' },
  currentRoute: { page: 'overview', params: new URLSearchParams() },
  feedbackForm: { targetType: 'report', targetKey: 'report', rating: 'useful', comment: '' },
  taskPoller: null,
};

const el = {
  healthPill: document.getElementById('health-pill'),
  navLinks: [...document.querySelectorAll('.nav-link')],
  routeButtons: [...document.querySelectorAll('[data-route]')],
  pageViews: [...document.querySelectorAll('[data-page]')],
  campaignForm: document.getElementById('campaign-form'),
  generateBtn: document.getElementById('generate-btn'),
  demoFillBtn: document.getElementById('demo-fill-btn'),
  campaignKnowledgeToggle: document.getElementById('campaign-knowledge-toggle'),
  openKnowledgePickerBtn: document.getElementById('open-knowledge-picker-btn'),
  clearSelectedDocsBtn: document.getElementById('clear-selected-docs-btn'),
  campaignSelectedSummary: document.getElementById('campaign-selected-summary'),
  campaignDocSearch: document.getElementById('campaign-doc-search'),
  campaignDocSearchBtn: document.getElementById('campaign-doc-search-btn'),
  campaignBaseFilters: document.getElementById('campaign-base-filters'),
  campaignFolderFilter: document.getElementById('campaign-folder-filter'),
  campaignTagFilters: document.getElementById('campaign-tag-filters'),
  campaignDocResults: document.getElementById('campaign-doc-results'),
  campaignPickerModal: document.getElementById('knowledge-picker-modal'),
  campaignPickerCloseTargets: [...document.querySelectorAll('[data-modal-close="knowledge-picker"]')],
  campaignPickerCloseBtn: document.getElementById('knowledge-picker-close'),
  campaignPickerCancelBtn: document.getElementById('knowledge-picker-cancel'),
  campaignPickerConfirmBtn: document.getElementById('knowledge-picker-confirm'),
  campaignPickerSelectedCount: document.getElementById('campaign-picker-selected-count'),
  campaignPickerSelectedList: document.getElementById('campaign-picker-selected-list'),
  knowledgeListView: document.getElementById('knowledge-list-view'),
  knowledgeDetailView: document.getElementById('knowledge-detail-view'),
  knowledgeListSearch: document.getElementById('knowledge-list-search'),
  knowledgeListStatus: document.getElementById('knowledge-list-status'),
  knowledgeListTag: document.getElementById('knowledge-list-tag'),
  knowledgeCreateToggle: document.getElementById('knowledge-create-toggle'),
  knowledgeCreateCancel: document.getElementById('knowledge-create-cancel'),
  knowledgeCreatePanel: document.getElementById('knowledge-create-panel'),
  knowledgeBaseForm: document.getElementById('knowledge-base-form'),
  knowledgeBaseList: document.getElementById('knowledge-base-list'),
  knowledgeBackBtn: document.getElementById('knowledge-back-btn'),
  knowledgeDeleteBtn: document.getElementById('knowledge-delete-btn'),
  knowledgeActiveTitle: document.getElementById('knowledge-active-title'),
  knowledgeActiveMeta: document.getElementById('knowledge-active-meta'),
  knowledgeToggleBtn: document.getElementById('knowledge-toggle-btn'),
  knowledgeReindexBtn: document.getElementById('knowledge-reindex-btn'),
  knowledgeUploadInput: document.getElementById('knowledge-upload-input'),
  knowledgeDocSearch: document.getElementById('knowledge-doc-search'),
  knowledgeDetailFolderFilter: document.getElementById('knowledge-detail-folder-filter'),
  knowledgeDetailTagFilter: document.getElementById('knowledge-detail-tag-filter'),
  knowledgeFolderForm: document.getElementById('knowledge-folder-form'),
  knowledgeFolderParent: document.getElementById('knowledge-folder-parent'),
  knowledgeFolderTree: document.getElementById('knowledge-folder-tree'),
  knowledgeTagForm: document.getElementById('knowledge-tag-form'),
  knowledgeTagList: document.getElementById('knowledge-tag-list'),
  knowledgePreviewQuery: document.getElementById('knowledge-preview-query'),
  knowledgePreviewBtn: document.getElementById('knowledge-preview-btn'),
  knowledgePreviewResults: document.getElementById('knowledge-preview-results'),
  knowledgeDocumentList: document.getElementById('knowledge-document-list'),
  refreshHistoryBtn: document.getElementById('refresh-history-btn'),
  historyList: document.getElementById('history-list'),
  taskProgressValue: document.getElementById('task-progress-value'),
  taskStageLine: document.getElementById('task-stage-line'),
  taskProgressBar: document.getElementById('task-progress-bar'),
  taskErrorBox: document.getElementById('task-error-box'),
  reportTitleBox: document.getElementById('report-title-box'),
  reportSummaryBox: document.getElementById('report-summary-box'),
  openReportBtn: document.getElementById('open-report-btn'),
  reloadReportBtn: document.getElementById('reload-report-btn'),
  openFollowupBtn: document.getElementById('open-followup-btn'),
  reportHeroTitle: document.getElementById('report-hero-title'),
  reportHeroSummary: document.getElementById('report-hero-summary'),
  reportScore: document.getElementById('report-score'),
  reportVersion: document.getElementById('report-version'),
  reportHotspots: document.getElementById('report-hotspots'),
  reportMetricAngles: document.getElementById('report-metric-angles'),
  reportMetricTitles: document.getElementById('report-metric-titles'),
  reportMetricNotes: document.getElementById('report-metric-notes'),
  reportFeedbackCount: document.getElementById('report-feedback-count'),
  reportPrimaryMain: document.getElementById('report-primary-main'),
  reportFeedbackPanel: document.getElementById('report-feedback-panel'),
  reportSecondarySections: document.getElementById('report-secondary-sections'),
  reportTertiarySections: document.getElementById('report-tertiary-sections'),
  reportContextPanel: document.getElementById('report-context-panel'),
  followupReportSelect: document.getElementById('followup-report-select'),
  followupSelectedTitle: document.getElementById('followup-selected-title'),
  followupSelectedSummary: document.getElementById('followup-selected-summary'),
  chatList: document.getElementById('chat-list'),
  followupInput: document.getElementById('followup-input'),
  followupBtn: document.getElementById('followup-btn'),
  overviewBaseCount: document.getElementById('overview-base-count'),
  overviewDocCount: document.getElementById('overview-doc-count'),
  overviewReportCount: document.getElementById('overview-report-count'),
  overviewFeedbackCount: document.getElementById('overview-feedback-count'),
  toast: document.getElementById('toast'),
};

export async function boot() {
  document.title = TEXT.appTitle;
  applyStaticText();
  applyInputCopy();
  bindEvents();
  renderTaskState();
  renderOverviewReportCard();
  renderReport(null);
  renderFollowupSelect();
  renderFollowupSummary();
  await checkHealth();
  await Promise.all([refreshKnowledgeTree(), refreshHistory()]);
  await handleRouteChange();
  window.addEventListener('hashchange', () => {
    void handleRouteChange();
  });
}

function applyStaticText() {
  document.querySelectorAll('[data-text]').forEach((node) => {
    const key = node.dataset.text;
    node.textContent = TEXT[key] || key;
  });
}

function applyInputCopy() {
  if (el.campaignDocSearch) el.campaignDocSearch.placeholder = '???????';
  if (el.knowledgePreviewQuery) el.knowledgePreviewQuery.placeholder = '????? ?? ??';
  if (el.followupInput) el.followupInput.placeholder = '????????????????? 3 ????????';
  if (el.knowledgeFolderForm?.elements?.name) el.knowledgeFolderForm.elements.name.placeholder = '???????';
  if (el.knowledgeTagForm?.elements?.name) el.knowledgeTagForm.elements.name.placeholder = '??????';
  if (el.knowledgeDocSearch) el.knowledgeDocSearch.placeholder = '???????????';
  if (el.openReportBtn) el.openReportBtn.textContent = TEXT.openReportBtn;
}

function bindEvents() {
  el.navLinks.forEach((button) => button.addEventListener('click', () => navigate(button.dataset.route)));
  el.routeButtons.forEach((button) => button.addEventListener('click', () => navigate(button.dataset.route)));
  el.campaignForm?.addEventListener('submit', handleGenerate);
  el.demoFillBtn?.addEventListener('click', fillDemoData);
  el.campaignKnowledgeToggle?.addEventListener('change', handleCampaignKnowledgeToggle);
  el.openKnowledgePickerBtn?.addEventListener('click', openKnowledgePicker);
  el.clearSelectedDocsBtn?.addEventListener('click', clearSelectedDocuments);
  el.campaignDocSearchBtn?.addEventListener('click', refreshCampaignDocumentSearch);
  el.campaignDocSearch?.addEventListener('keydown', (event) => {
    if (event.key === 'Enter') {
      event.preventDefault();
      void refreshCampaignDocumentSearch();
    }
  });
  el.campaignBaseFilters?.addEventListener('click', handleCampaignBaseClick);
  el.campaignTagFilters?.addEventListener('click', handleCampaignTagClick);
  el.campaignFolderFilter?.addEventListener('change', () => {
    state.campaignFilters.folderId = el.campaignFolderFilter.value;
    void refreshCampaignDocumentSearch();
  });
  el.campaignDocResults?.addEventListener('click', handleCampaignDocResultClick);
  el.campaignPickerCloseTargets.forEach((node) => node.addEventListener('click', () => closeKnowledgePicker(false)));
  el.campaignPickerCloseBtn?.addEventListener('click', () => closeKnowledgePicker(false));
  el.campaignPickerCancelBtn?.addEventListener('click', () => closeKnowledgePicker(false));
  el.campaignPickerConfirmBtn?.addEventListener('click', () => closeKnowledgePicker(true));
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && state.campaignPickerOpen) {
      closeKnowledgePicker(false);
    }
  });

  el.knowledgeCreateToggle?.addEventListener('click', () => toggleKnowledgeCreatePanel(true));
  el.knowledgeCreateCancel?.addEventListener('click', () => toggleKnowledgeCreatePanel(false));
  el.knowledgeListSearch?.addEventListener('input', handleKnowledgeListFilterChange);
  el.knowledgeListStatus?.addEventListener('change', handleKnowledgeListFilterChange);
  el.knowledgeListTag?.addEventListener('change', handleKnowledgeListFilterChange);
  el.knowledgeBaseForm?.addEventListener('submit', handleKnowledgeBaseCreate);
  el.knowledgeBaseList?.addEventListener('click', handleKnowledgeBaseListClick);
  el.knowledgeBackBtn?.addEventListener('click', handleKnowledgeBackToList);
  el.knowledgeToggleBtn?.addEventListener('click', handleKnowledgeToggle);
  el.knowledgeReindexBtn?.addEventListener('click', handleKnowledgeReindex);
  el.knowledgeDeleteBtn?.addEventListener('click', handleKnowledgeDelete);
  el.knowledgeUploadInput?.addEventListener('change', handleKnowledgeUpload);
  el.knowledgeDocSearch?.addEventListener('input', () => {
    state.knowledgeDetailFilters.keyword = el.knowledgeDocSearch.value.trim();
    renderKnowledgeDetail();
  });
  el.knowledgeDetailFolderFilter?.addEventListener('change', () => {
    state.knowledgeDetailFilters.folderId = el.knowledgeDetailFolderFilter.value;
    renderKnowledgeDetail();
  });
  el.knowledgeDetailTagFilter?.addEventListener('change', () => {
    state.knowledgeDetailFilters.tagId = el.knowledgeDetailTagFilter.value;
    renderKnowledgeDetail();
  });
  el.knowledgeFolderForm?.addEventListener('submit', handleFolderCreate);
  el.knowledgeFolderTree?.addEventListener('click', handleFolderTreeClick);
  el.knowledgeTagForm?.addEventListener('submit', handleTagCreate);
  el.knowledgePreviewBtn?.addEventListener('click', handleKnowledgePreview);
  el.knowledgeDocumentList?.addEventListener('click', handleKnowledgeDocumentClick);

  el.refreshHistoryBtn?.addEventListener('click', refreshHistory);
  el.historyList?.addEventListener('click', handleHistoryListClick);
  el.reloadReportBtn?.addEventListener('click', () => state.currentReportId && loadReport(state.currentReportId, { navigateTo: false }));
  el.openFollowupBtn?.addEventListener('click', () => navigate('followup'));
  el.reportFeedbackPanel?.addEventListener('submit', handleFeedbackSubmit);
  el.followupReportSelect?.addEventListener('change', handleFollowupSelectChange);
  document.querySelectorAll('[data-prompt-key]').forEach((button) => {
    button.addEventListener('click', () => {
      el.followupInput.value = QUICK_PROMPTS[button.dataset.promptKey] || '';
    });
  });
  el.followupBtn?.addEventListener('click', handleFollowupSubmit);
}

function navigate(route, params = {}) {
  const query = new URLSearchParams();
  Object.entries(params || {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && String(value).trim() !== '') {
      query.set(key, value);
    }
  });
  const nextHash = `#${route}${query.toString() ? `?${query.toString()}` : ''}`;
  if (window.location.hash === nextHash) {
    void handleRouteChange();
    return;
  }
  window.location.hash = nextHash;
}

function getRouteState() {
  const raw = window.location.hash.replace('#', '').trim();
  if (!raw) return { page: 'overview', params: new URLSearchParams() };
  const [pagePart, query = ''] = raw.split('?');
  const page = ROUTES.includes(pagePart) ? pagePart : 'overview';
  return { page, params: new URLSearchParams(query) };
}

async function handleRouteChange() {
  const route = getRouteState();
  state.currentRoute = route;
  renderRoute(route.page);
  if (route.page !== 'campaign' && state.campaignPickerOpen) {
    closeKnowledgePicker(false);
  }
  if (route.page === 'knowledge') {
    await renderKnowledgeRouteState(route.params.get('base') || '');
  }
}

function renderRoute(page) {
  el.navLinks.forEach((item) => item.classList.toggle('is-active', item.dataset.route === page));
  el.pageViews.forEach((view) => view.classList.toggle('is-active', view.dataset.page === page));
}

async function checkHealth() {
  try {
    const response = await request('/health');
    el.healthPill.textContent = response.status === 'ok' ? '?? API ???' : 'API ???';
    el.healthPill.classList.toggle('is-error', response.status !== 'ok');
  } catch (_error) {
    el.healthPill.textContent = 'API ???';
    el.healthPill.classList.add('is-error');
  }
}

async function request(path, options = {}) {
  const config = { method: 'GET', headers: {}, ...options };
  if (config.json) {
    config.headers['Content-Type'] = 'application/json';
    config.body = JSON.stringify(config.json);
    delete config.json;
  }
  if (config.formData) {
    config.body = config.formData;
    delete config.formData;
  }
  const response = await fetch(`${API_BASE}${path}`, config);
  const isJson = response.headers.get('content-type')?.includes('application/json');
  const data = isJson ? await response.json() : await response.text();
  if (!response.ok) {
    throw new Error((data && data.detail) || `?????${response.status}`);
  }
  return data;
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

function formatDate(value) {
  if (!value) return '--';
  return new Date(value).toLocaleString('zh-CN', { hour12: false });
}

function truncateText(value, maxLength = 88) {
  const text = String(value ?? '');
  return text.length > maxLength ? `${text.slice(0, maxLength)}...` : text;
}

function dedupe(values) {
  return [...new Set(values)];
}

function sumFeedback(summary) {
  return Object.values(summary || {}).reduce((total, current) => total + Number(current || 0), 0);
}

function showToast(message, isError = false) {
  el.toast.textContent = message;
  el.toast.classList.toggle('is-error', Boolean(isError));
  el.toast.classList.add('is-visible');
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => el.toast.classList.remove('is-visible'), 2600);
}

function flattenFolderNodes(nodes, depth = 0, baseName = '') {
  return (nodes || []).flatMap((node) => [
    { ...node, depth, label: `${'　'.repeat(depth)}${node.name}`, baseName },
    ...flattenFolderNodes(node.children || [], depth + 1, baseName),
  ]);
}

function flattenFolderDocuments(nodes) {
  return (nodes || []).flatMap((node) => [...(node.documents || []), ...flattenFolderDocuments(node.children || [])]);
}

function getAllDocuments() {
  return state.knowledgeTree.flatMap((item) => [...(item.unfiled_documents || []), ...flattenFolderDocuments(item.folders || [])]);
}

function getDocumentMap() {
  return new Map(getAllDocuments().map((item) => [item.id, item]));
}

function getTreeBase(baseId) {
  return state.knowledgeTree.find((item) => item.knowledge_base.id === baseId) || null;
}

function reconcileSelectedDocuments() {
  const documentMap = getDocumentMap();
  state.selectedDocumentIds = state.selectedDocumentIds.filter((id) => {
    const item = documentMap.get(id);
    return item && item.is_active;
  });
}

function fillDemoData() {
  Object.entries(DEFAULT_DEMO).forEach(([key, value]) => {
    if (el.campaignForm.elements[key]) {
      el.campaignForm.elements[key].value = value;
    }
  });
  showToast('已填入示例数据。');
}

function renderOverviewMetrics() {
  el.overviewBaseCount.textContent = String(state.knowledgeTree.length);
  el.overviewDocCount.textContent = String(getAllDocuments().length);
  el.overviewReportCount.textContent = String(state.historyItems.length);
  el.overviewFeedbackCount.textContent = String(sumFeedback(state.currentFeedback.summary));
}

function renderTaskState(task = state.currentTask) {
  if (!task) {
    el.taskProgressValue.textContent = '0%';
    el.taskStageLine.textContent = '等待创建任务。';
    el.taskProgressBar.style.width = '0%';
    el.taskErrorBox.textContent = '暂无错误提示。';
    return;
  }
  el.taskProgressValue.textContent = `${task.progress || 0}%`;
  const stage = STAGE_MAP[task.current_stage] || task.current_stage || '处理中';
  const status = task.status === 'failed' ? '已失败' : task.status === 'succeeded' ? '已完成' : '进行中';
  el.taskStageLine.textContent = `${status} · ${stage}`;
  el.taskProgressBar.style.width = `${Math.max(0, Math.min(100, task.progress || 0))}%`;
  const lastLog = task.logs?.[task.logs.length - 1]?.message;
  el.taskErrorBox.textContent = task.error_message || lastLog || '暂无错误提示。';
}

function renderOverviewReportCard() {
  if (!state.currentReport) {
    el.reportTitleBox.textContent = '暂未加载报告。';
    el.reportSummaryBox.textContent = '生成任务完成后可在此查看报告摘要。';
    return;
  }
  el.reportTitleBox.textContent = truncateText(state.currentReport.title, 32);
  el.reportSummaryBox.textContent = truncateText(state.currentReport.payload?.summary || '暂无摘要。', 92);
}

async function refreshKnowledgeTree() {
  const data = await request('/knowledge-bases/tree');
  state.knowledgeTree = data.items || [];
  reconcileSelectedDocuments();
  pruneCampaignFilters();
  renderKnowledgeListFilters();
  renderKnowledgeBaseList();
  renderCampaignFilters();
  renderCampaignSelectedSummary();
  renderOverviewMetrics();

  const routeBaseId = state.currentRoute.page === 'knowledge' ? state.currentRoute.params.get('base') || '' : '';
  if (routeBaseId && getTreeBase(routeBaseId)) {
    await loadKnowledgeBaseDetail(routeBaseId, { skipPickerRefresh: true });
  } else if (!routeBaseId) {
    state.currentKnowledgeBaseId = '';
    state.currentKnowledgeBaseDetail = null;
    renderKnowledgeDetail();
  } else {
    navigate('knowledge');
  }

  if (state.campaignPickerOpen) {
    await refreshCampaignDocumentSearch();
  }
}

function reconcileSelectedDocuments() {
  const documentMap = getDocumentMap();
  state.selectedDocumentIds = state.selectedDocumentIds.filter((id) => {
    const item = documentMap.get(id);
    return item && item.is_active;
  });
  state.campaignPickerDraftIds = state.campaignPickerDraftIds.filter((id) => {
    const item = documentMap.get(id);
    return item && item.is_active;
  });
}

function pruneCampaignFilters() {
  const activeBaseIds = state.knowledgeTree.filter((item) => item.knowledge_base.is_active).map((item) => item.knowledge_base.id);
  state.campaignFilters.baseIds = state.campaignFilters.baseIds.filter((id) => activeBaseIds.includes(id));
  if (!state.campaignFilters.baseIds.length) {
    state.campaignFilters.baseIds = [...activeBaseIds];
  }

  const validFolderIds = state.knowledgeTree
    .filter((item) => state.campaignFilters.baseIds.includes(item.knowledge_base.id))
    .flatMap((item) => flattenFolderNodes(item.folders || [], 0, item.knowledge_base.name))
    .map((item) => item.id);
  if (state.campaignFilters.folderId && !validFolderIds.includes(state.campaignFilters.folderId)) {
    state.campaignFilters.folderId = '';
  }

  const validTagIds = dedupe(
    state.knowledgeTree
      .filter((item) => state.campaignFilters.baseIds.includes(item.knowledge_base.id))
      .flatMap((item) => item.tags || [])
      .map((item) => item.id),
  );
  state.campaignFilters.tagIds = state.campaignFilters.tagIds.filter((id) => validTagIds.includes(id));
}

function collectKnowledgeListTags() {
  const tagMap = new Map();
  state.knowledgeTree.forEach((item) => {
    (item.tags || []).forEach((tag) => tagMap.set(tag.id, tag));
  });
  return [...tagMap.values()].sort((left, right) => left.name.localeCompare(right.name, 'zh-CN'));
}

function renderKnowledgeListFilters() {
  const tags = collectKnowledgeListTags();
  el.knowledgeListTag.innerHTML = ['<option value="">????</option>', ...tags.map((tag) => `<option value="${tag.id}" ${state.knowledgeListFilters.tagId === tag.id ? 'selected' : ''}>${escapeHtml(tag.name)}</option>`)].join('');
  el.knowledgeListSearch.value = state.knowledgeListFilters.keyword;
  el.knowledgeListStatus.value = state.knowledgeListFilters.status;
}

function filterKnowledgeTreeItems() {
  const keyword = state.knowledgeListFilters.keyword.trim().toLowerCase();
  const status = state.knowledgeListFilters.status;
  const tagId = state.knowledgeListFilters.tagId;
  return state.knowledgeTree.filter((item) => {
    const base = item.knowledge_base;
    if (status === 'active' && !base.is_active) return false;
    if (status === 'inactive' && base.is_active) return false;
    if (tagId && !(item.tags || []).some((tag) => tag.id === tagId)) return false;
    if (!keyword) return true;
    const haystack = [base.name, base.brand_name, base.product_name, base.description, base.workspace_title].filter(Boolean).join(' ').toLowerCase();
    return haystack.includes(keyword);
  });
}

async function renderKnowledgeRouteState(baseId) {
  const hasBase = Boolean(baseId);
  el.knowledgeListView.hidden = hasBase;
  el.knowledgeDetailView.hidden = !hasBase;
  if (!hasBase) {
    state.currentKnowledgeBaseId = '';
    state.currentKnowledgeBaseDetail = null;
    renderKnowledgeBaseList();
    toggleKnowledgeCreatePanel(false);
    return;
  }
  if (!getTreeBase(baseId)) {
    navigate('knowledge');
    return;
  }
  if (state.currentKnowledgeBaseId !== baseId || !state.currentKnowledgeBaseDetail) {
    await loadKnowledgeBaseDetail(baseId, { skipPickerRefresh: true });
  } else {
    renderKnowledgeDetail();
  }
}

async function loadKnowledgeBaseDetail(baseId, options = {}) {
  if (!baseId) {
    state.currentKnowledgeBaseId = '';
    state.currentKnowledgeBaseDetail = null;
    renderKnowledgeDetail();
    return;
  }
  const detail = await request(`/knowledge-bases/${baseId}`);
  state.currentKnowledgeBaseId = baseId;
  state.currentKnowledgeBaseDetail = detail;
  state.knowledgeDetailFilters = { keyword: '', folderId: '', tagId: '' };
  renderKnowledgeBaseList();
  renderKnowledgeDetail();
  if (!options.skipPickerRefresh && state.campaignPickerOpen) {
    await refreshCampaignDocumentSearch();
  }
}

function renderKnowledgeBaseList() {
  const items = filterKnowledgeTreeItems();
  const createCard = `
    <article class="knowledge-base-card knowledge-base-card--create" data-base-action="create">
      <div class="knowledge-base-card-body">
        <div class="knowledge-create-mark">+</div>
        <h3>?????</h3>
        <p>???????????????????????????</p>
      </div>
    </article>
  `;
  if (!items.length) {
    el.knowledgeBaseList.innerHTML = `${createCard}<article class="knowledge-base-empty"><div class="empty-state">?????????????</div></article>`;
    return;
  }
  el.knowledgeBaseList.innerHTML = [
    createCard,
    ...items.map((item) => {
      const base = item.knowledge_base;
      const statusLabel = base.is_active ? '???' : '???';
      const title = base.brand_name && base.product_name ? `${base.brand_name} / ${base.product_name}` : (base.workspace_title || '?????');
      return `
        <article class="knowledge-base-card" data-base-id="${base.id}">
          <div class="knowledge-base-card-body" data-base-action="open" data-base-id="${base.id}">
            <div class="knowledge-base-card-head">
              <div>
                <h3>${escapeHtml(base.name)}</h3>
                <p>${escapeHtml(title)}</p>
              </div>
              <span class="history-meta-chip ${base.is_active ? '' : 'is-muted'}">${statusLabel}</span>
            </div>
            <div class="knowledge-base-card-summary">${escapeHtml(base.description || '????????')}</div>
            <div class="knowledge-base-card-meta">
              <span>${base.document_count} ???</span>
              <span>${base.folder_count} ????</span>
              <span>${base.tag_count} ???</span>
            </div>
            <div class="knowledge-base-card-foot">?????${escapeHtml(formatDate(base.last_indexed_at || base.created_at))}</div>
          </div>
          <div class="knowledge-base-card-actions">
            <button class="text-btn" type="button" data-base-action="open" data-base-id="${base.id}">????</button>
            <button class="danger-btn" type="button" data-base-action="delete" data-base-id="${base.id}">?????</button>
          </div>
        </article>
      `;
    }),
  ].join('');
}

function renderKnowledgeDetail() {
  const detail = state.currentKnowledgeBaseDetail;
  if (!detail) {
    el.knowledgeActiveTitle.textContent = '??????';
    el.knowledgeActiveMeta.textContent = '????????????????';
    el.knowledgeFolderParent.innerHTML = '<option value="">??????</option>';
    el.knowledgeDetailFolderFilter.innerHTML = '<option value="">?????</option>';
    el.knowledgeDetailTagFilter.innerHTML = '<option value="">????</option>';
    el.knowledgeFolderTree.innerHTML = '<div class="empty-state">??????</div>';
    el.knowledgeTagList.innerHTML = '<div class="empty-state">?????</div>';
    el.knowledgeDocumentList.innerHTML = '<div class="empty-state">?????</div>';
    el.knowledgePreviewResults.innerHTML = '<div class="empty-state">??????????????</div>';
    return;
  }

  const base = detail.knowledge_base;
  const treeBase = getTreeBase(base.id);
  const flatFolders = flattenFolderNodes(treeBase?.folders || [], 0, base.name);
  const folderOptions = ['<option value="">?????</option>', ...flatFolders.map((item) => `<option value="${item.id}" ${state.knowledgeDetailFilters.folderId === item.id ? 'selected' : ''}>${escapeHtml(item.label)}</option>`)].join('');
  const parentOptions = ['<option value="">??????</option>', ...flatFolders.map((item) => `<option value="${item.id}">${escapeHtml(item.label)}</option>`)].join('');
  const tagOptions = ['<option value="">????</option>', ...detail.tags.map((tag) => `<option value="${tag.id}" ${state.knowledgeDetailFilters.tagId === tag.id ? 'selected' : ''}>${escapeHtml(tag.name)}</option>`)].join('');

  el.knowledgeActiveTitle.textContent = base.name;
  el.knowledgeActiveMeta.textContent = [base.brand_name && base.product_name ? `${base.brand_name} / ${base.product_name}` : '', base.workspace_title || '', base.is_active ? '???' : '???', `v${base.version}`].filter(Boolean).join(' ? ');
  el.knowledgeToggleBtn.textContent = base.is_active ? '?????' : '?????';
  el.knowledgeFolderParent.innerHTML = parentOptions;
  el.knowledgeDetailFolderFilter.innerHTML = folderOptions;
  el.knowledgeDetailTagFilter.innerHTML = tagOptions;
  el.knowledgeTagList.innerHTML = detail.tags.length
    ? detail.tags.map((tag) => `<span class="tag">${escapeHtml(tag.name)}</span>`).join('')
    : '<div class="empty-state">?????</div>';
  el.knowledgeFolderTree.innerHTML = (treeBase?.folders || []).length ? renderFolderTree(treeBase.folders) : '<div class="empty-state">??????</div>';

  const documents = detail.documents.filter((doc) => {
    if (state.knowledgeDetailFilters.folderId && doc.folder_id !== state.knowledgeDetailFilters.folderId) return false;
    if (state.knowledgeDetailFilters.tagId && !(doc.tags || []).some((tag) => tag.id === state.knowledgeDetailFilters.tagId)) return false;
    const keyword = state.knowledgeDetailFilters.keyword.trim().toLowerCase();
    if (!keyword) return true;
    const haystack = [doc.source_label, doc.folder_name, ...(doc.tags || []).map((tag) => tag.name)].filter(Boolean).join(' ').toLowerCase();
    return haystack.includes(keyword);
  });

  el.knowledgeDocumentList.innerHTML = documents.length
    ? documents.map((item) => renderDocumentCard(item, flatFolders, detail.tags)).join('')
    : '<div class="empty-state">????????????</div>';
  if (!el.knowledgePreviewResults.innerHTML.trim()) {
    el.knowledgePreviewResults.innerHTML = '<div class="empty-state">??????????????</div>';
  }
}

function renderFolderTree(nodes) {
  return nodes
    .map(
      (node) => `
        <div class="folder-item">
          <div class="folder-head">
            <div>
              <div class="doc-card-title">${escapeHtml(node.name)}</div>
              <div class="folder-meta">${(node.documents || []).length} ???</div>
            </div>
            <div class="history-actions">
              <button type="button" class="folder-action" data-folder-action="rename" data-folder-id="${node.id}">???</button>
              <button type="button" class="folder-action danger-btn" data-folder-action="delete" data-folder-id="${node.id}">??</button>
            </div>
          </div>
          ${(node.children || []).length ? `<div class="folder-children">${renderFolderTree(node.children)}</div>` : ''}
        </div>
      `,
    )
    .join('');
}

function renderDocumentCard(doc, flatFolders, tags) {
  const docTagIds = new Set((doc.tags || []).map((item) => item.id));
  const folderOptions = ['<option value="">???</option>', ...flatFolders.map((item) => `<option value="${item.id}" ${doc.folder_id === item.id ? 'selected' : ''}>${escapeHtml(item.label)}</option>`)].join('');
  const tagButtons = tags.length
    ? tags.map((tag) => `<button type="button" class="filter-chip doc-tag-chip ${docTagIds.has(tag.id) ? 'is-active' : ''}" data-doc-id="${doc.id}" data-tag-id="${tag.id}">${escapeHtml(tag.name)}</button>`).join('')
    : '<span class="muted-copy">????</span>';
  return `
    <article class="doc-card" data-doc-id="${doc.id}">
      <div class="doc-card-head">
        <div>
          <div class="doc-card-title">${escapeHtml(doc.source_label)}</div>
          <div class="doc-card-meta">
            ${doc.folder_name ? `<span class="history-meta-chip">${escapeHtml(doc.folder_name)}</span>` : ''}
            <span class="history-meta-chip">v${doc.version}</span>
            <span class="history-meta-chip">${doc.chunk_count} chunks</span>
            <span class="history-meta-chip">${doc.is_active ? '???' : '???'}</span>
          </div>
        </div>
      </div>
      <div class="doc-card-controls">
        <label>
          <span class="field-label">???</span>
          <select class="text-input text-select doc-folder-select">${folderOptions}</select>
        </label>
        <div>
          <div class="field-label">??</div>
          <div class="doc-card-tags">${tagButtons}</div>
        </div>
        <label class="field-label">
          <input type="checkbox" class="doc-active-checkbox" ${doc.is_active ? 'checked' : ''} />
          ${doc.is_active ? '???' : '???'}
        </label>
      </div>
      <div class="doc-card-foot">
        <div class="doc-card-footnote">${escapeHtml(doc.mime_type || doc.source_type || '')}</div>
        <button type="button" class="doc-save-btn" data-doc-id="${doc.id}">????</button>
      </div>
    </article>
  `;
}

function renderCampaignSelectedSummary() {
  if (!state.useKnowledgeEnhancement) {
    el.campaignSelectedSummary.textContent = '????????????????????????';
    el.openKnowledgePickerBtn.disabled = true;
    el.clearSelectedDocsBtn.disabled = true;
    return;
  }
  el.openKnowledgePickerBtn.disabled = false;
  el.clearSelectedDocsBtn.disabled = !state.selectedDocumentIds.length;
  const documentMap = getDocumentMap();
  const docs = state.selectedDocumentIds.map((id) => documentMap.get(id)).filter(Boolean);
  if (!docs.length) {
    el.campaignSelectedSummary.textContent = '????????????????????';
    return;
  }
  const groups = new Map();
  docs.forEach((doc) => {
    const key = doc.knowledge_base_name || '??????';
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(doc.source_label);
  });
  el.campaignSelectedSummary.innerHTML = [...groups.entries()]
    .map(([baseName, labels]) => `<div class="key-line"><div class="key-line-title">${escapeHtml(baseName)}</div><div>${labels.map((item) => escapeHtml(item)).join(' / ')}</div></div>`)
    .join('');
}

function renderCampaignPickerSelectedSummary() {
  const documentMap = getDocumentMap();
  const docs = state.campaignPickerDraftIds.map((id) => documentMap.get(id)).filter(Boolean);
  el.campaignPickerSelectedCount.textContent = String(docs.length);
  if (!docs.length) {
    el.campaignPickerSelectedList.innerHTML = '<div class="muted-block">??????????</div>';
    return;
  }
  el.campaignPickerSelectedList.innerHTML = docs
    .map((doc) => `<div class="key-line"><div class="key-line-title">${escapeHtml(doc.knowledge_base_name || '???')}</div><div>${escapeHtml(doc.source_label)}</div></div>`)
    .join('');
}

function renderCampaignFilters() {
  const activeBases = state.knowledgeTree.filter((item) => item.knowledge_base.is_active);
  el.campaignBaseFilters.innerHTML = activeBases.length
    ? activeBases
        .map((item) => `<button type="button" class="filter-chip ${state.campaignFilters.baseIds.includes(item.knowledge_base.id) ? 'is-active' : ''}" data-base-id="${item.knowledge_base.id}">${escapeHtml(item.knowledge_base.name)}</button>`)
        .join('')
    : '<div class="muted-block">????????</div>';

  const folders = activeBases
    .filter((item) => state.campaignFilters.baseIds.includes(item.knowledge_base.id))
    .flatMap((item) => flattenFolderNodes(item.folders || [], 0, item.knowledge_base.name));
  el.campaignFolderFilter.innerHTML = ['<option value="">?????</option>', ...folders.map((item) => `<option value="${item.id}" ${state.campaignFilters.folderId === item.id ? 'selected' : ''}>${escapeHtml(item.baseName)} / ${escapeHtml(item.label)}</option>`)].join('');

  const tags = dedupe(
    activeBases
      .filter((item) => state.campaignFilters.baseIds.includes(item.knowledge_base.id))
      .flatMap((item) => item.tags || [])
      .map((item) => item.id),
  )
    .map((id) => activeBases.flatMap((item) => item.tags || []).find((item) => item.id === id))
    .filter(Boolean);
  el.campaignTagFilters.innerHTML = tags.length
    ? tags.map((tag) => `<button type="button" class="filter-chip ${state.campaignFilters.tagIds.includes(tag.id) ? 'is-active' : ''}" data-tag-id="${tag.id}">${escapeHtml(tag.name)}</button>`).join('')
    : '<div class="muted-block">?????</div>';
}

async function refreshCampaignDocumentSearch() {
  state.campaignFilters.keyword = el.campaignDocSearch.value.trim();
  if (!state.knowledgeTree.length || !state.campaignFilters.baseIds.length) {
    state.campaignDocs = [];
    renderCampaignDocResults();
    renderCampaignPickerSelectedSummary();
    return;
  }
  const params = new URLSearchParams();
  state.campaignFilters.baseIds.forEach((id) => params.append('knowledge_base_ids', id));
  if (state.campaignFilters.folderId) params.append('folder_ids', state.campaignFilters.folderId);
  state.campaignFilters.tagIds.forEach((id) => params.append('tag_ids', id));
  if (state.campaignFilters.keyword) params.append('keyword', state.campaignFilters.keyword);
  params.append('active_only', 'true');
  const data = await request(`/knowledge-documents/search?${params.toString()}`);
  state.campaignDocs = data.items || [];
  renderCampaignDocResults();
  renderCampaignPickerSelectedSummary();
}

function renderCampaignDocResults() {
  if (!state.campaignDocs.length) {
    el.campaignDocResults.innerHTML = '<div class="empty-state">??????????????</div>';
    return;
  }
  el.campaignDocResults.innerHTML = state.campaignDocs
    .map((doc) => {
      const selected = state.campaignPickerDraftIds.includes(doc.id);
      return `
        <article class="doc-card ${selected ? 'is-selected' : ''}">
          <div class="doc-card-head">
            <div>
              <div class="doc-card-title">${escapeHtml(doc.source_label)}</div>
              <div class="doc-card-meta">
                <span class="history-meta-chip">${escapeHtml(doc.knowledge_base_name || '')}</span>
                ${doc.folder_name ? `<span class="history-meta-chip">${escapeHtml(doc.folder_name)}</span>` : ''}
                <span class="history-meta-chip">v${doc.version}</span>
              </div>
            </div>
            <button type="button" class="secondary-btn fit-btn select-doc-btn" data-doc-id="${doc.id}">${selected ? '????' : '????'}</button>
          </div>
          <div class="doc-card-tags">${(doc.tags || []).map((tag) => `<span class="tag">${escapeHtml(tag.name)}</span>`).join('') || '<span class="muted-copy">????</span>'}</div>
        </article>
      `;
    })
    .join('');
}

function fillDemoData() {
  Object.entries(DEFAULT_DEMO).forEach(([key, value]) => {
    if (el.campaignForm.elements[key]) {
      el.campaignForm.elements[key].value = value;
    }
  });
  showToast('????????');
}

async function handleGenerate(event) {
  event.preventDefault();
  const payload = {
    brand_name: el.campaignForm.elements.brand_name.value.trim(),
    product_name: el.campaignForm.elements.product_name.value.trim(),
    core_selling_points: el.campaignForm.elements.core_selling_points.value.trim(),
    target_audience: el.campaignForm.elements.target_audience.value.trim(),
    price_band: el.campaignForm.elements.price_band.value.trim(),
    competitors: el.campaignForm.elements.competitors.value.trim(),
    marketing_goal: el.campaignForm.elements.marketing_goal.value.trim(),
    notes: el.campaignForm.elements.notes.value.trim(),
    knowledge_document_ids: state.useKnowledgeEnhancement ? state.selectedDocumentIds : [],
  };
  try {
    el.generateBtn.disabled = true;
    el.generateBtn.textContent = '??????...';
    const campaign = await request('/campaigns', { method: 'POST', json: payload });
    const task = await request(`/campaigns/${campaign.id}/generate`, { method: 'POST' });
    state.currentTaskId = task.task_id;
    state.currentTask = task;
    renderTaskState(task);
    navigate('overview');
    startTaskPolling(task.task_id);
    showToast('???????????????');
  } catch (error) {
    showToast(error.message, true);
  } finally {
    el.generateBtn.disabled = false;
    el.generateBtn.textContent = TEXT.generateBtn;
  }
}

function startTaskPolling(taskId) {
  window.clearInterval(state.taskPoller);
  state.taskPoller = window.setInterval(async () => {
    try {
      const task = await request(`/tasks/${taskId}`);
      state.currentTask = task;
      renderTaskState(task);
      if (task.status === 'succeeded') {
        window.clearInterval(state.taskPoller);
        await refreshHistory();
        if (task.report_id) {
          await loadReport(task.report_id, { navigateTo: true });
        }
        showToast('??????');
      }
      if (task.status === 'failed') {
        window.clearInterval(state.taskPoller);
        showToast(task.error_message || '???????', true);
      }
    } catch (error) {
      window.clearInterval(state.taskPoller);
      showToast(error.message, true);
    }
  }, 900);
}

function handleCampaignKnowledgeToggle() {
  state.useKnowledgeEnhancement = Boolean(el.campaignKnowledgeToggle.checked);
  if (!state.useKnowledgeEnhancement) {
    state.selectedDocumentIds = [];
    state.campaignPickerDraftIds = [];
    closeKnowledgePicker(false);
  }
  renderCampaignSelectedSummary();
}

function openKnowledgePicker() {
  if (!state.useKnowledgeEnhancement) return;
  if (!state.knowledgeTree.filter((item) => item.knowledge_base.is_active).length) {
    showToast('??????????????????????', true);
    navigate('knowledge');
    return;
  }
  state.campaignPickerDraftIds = [...state.selectedDocumentIds];
  state.campaignPickerOpen = true;
  el.campaignPickerModal.hidden = false;
  document.body.classList.add('modal-open');
  void refreshCampaignDocumentSearch();
  renderCampaignPickerSelectedSummary();
}

function closeKnowledgePicker(shouldCommit) {
  if (shouldCommit) {
    state.selectedDocumentIds = dedupe([...state.campaignPickerDraftIds]);
    renderCampaignSelectedSummary();
  }
  state.campaignPickerOpen = false;
  el.campaignPickerModal.hidden = true;
  document.body.classList.remove('modal-open');
}

function clearSelectedDocuments() {
  state.selectedDocumentIds = [];
  state.campaignPickerDraftIds = [];
  renderCampaignSelectedSummary();
}

function handleCampaignBaseClick(event) {
  const button = event.target.closest('[data-base-id]');
  if (!button) return;
  const baseId = button.dataset.baseId;
  state.campaignFilters.baseIds = state.campaignFilters.baseIds.includes(baseId)
    ? state.campaignFilters.baseIds.filter((item) => item !== baseId)
    : dedupe([...state.campaignFilters.baseIds, baseId]);
  pruneCampaignFilters();
  renderCampaignFilters();
  void refreshCampaignDocumentSearch();
}

function handleCampaignTagClick(event) {
  const button = event.target.closest('[data-tag-id]');
  if (!button) return;
  const tagId = button.dataset.tagId;
  state.campaignFilters.tagIds = state.campaignFilters.tagIds.includes(tagId)
    ? state.campaignFilters.tagIds.filter((item) => item !== tagId)
    : dedupe([...state.campaignFilters.tagIds, tagId]);
  renderCampaignFilters();
  void refreshCampaignDocumentSearch();
}

function handleCampaignDocResultClick(event) {
  const button = event.target.closest('.select-doc-btn');
  if (!button) return;
  const docId = button.dataset.docId;
  state.campaignPickerDraftIds = state.campaignPickerDraftIds.includes(docId)
    ? state.campaignPickerDraftIds.filter((item) => item !== docId)
    : dedupe([...state.campaignPickerDraftIds, docId]);
  renderCampaignDocResults();
  renderCampaignPickerSelectedSummary();
}

function toggleKnowledgeCreatePanel(show) {
  el.knowledgeCreatePanel.hidden = !show;
}

function handleKnowledgeListFilterChange() {
  state.knowledgeListFilters.keyword = el.knowledgeListSearch.value.trim();
  state.knowledgeListFilters.status = el.knowledgeListStatus.value;
  state.knowledgeListFilters.tagId = el.knowledgeListTag.value;
  renderKnowledgeBaseList();
}

async function handleKnowledgeBaseCreate(event) {
  event.preventDefault();
  const form = event.currentTarget;
  try {
    const response = await request('/knowledge-bases', {
      method: 'POST',
      json: {
        brand_name: form.elements.brand_name.value.trim(),
        product_name: form.elements.product_name.value.trim(),
        name: form.elements.name.value.trim(),
        kind: form.elements.kind.value,
        source_type: form.elements.source_type.value.trim(),
        description: form.elements.description.value.trim(),
      },
    });
    form.reset();
    toggleKnowledgeCreatePanel(false);
    await refreshKnowledgeTree();
    navigate('knowledge', { base: response.knowledge_base.id });
    showToast('????????');
  } catch (error) {
    showToast(error.message, true);
  }
}

async function deleteKnowledgeBase(baseId) {
  try {
    await request(`/knowledge-bases/${baseId}`, { method: 'DELETE' });
    if (state.currentKnowledgeBaseId === baseId) {
      state.currentKnowledgeBaseId = '';
      state.currentKnowledgeBaseDetail = null;
      navigate('knowledge');
    }
    await refreshKnowledgeTree();
    showToast('???????');
  } catch (error) {
    showToast(error.message, true);
  }
}

function handleKnowledgeBaseListClick(event) {
  const actionNode = event.target.closest('[data-base-action]');
  if (!actionNode) return;
  const action = actionNode.dataset.baseAction;
  const baseId = actionNode.dataset.baseId;
  if (action === 'create') {
    toggleKnowledgeCreatePanel(true);
    return;
  }
  if (action === 'open' && baseId) {
    navigate('knowledge', { base: baseId });
    return;
  }
  if (action === 'delete' && baseId) {
    if (!window.confirm('????????????????????????????????????????')) {
      return;
    }
    void deleteKnowledgeBase(baseId);
  }
}

function handleKnowledgeBackToList() {
  navigate('knowledge');
}

async function handleKnowledgeDelete() {
  if (!state.currentKnowledgeBaseId) return;
  if (!window.confirm('????????????????????????????????????????')) {
    return;
  }
  await deleteKnowledgeBase(state.currentKnowledgeBaseId);
}

async function handleKnowledgeToggle() {
  if (!state.currentKnowledgeBaseDetail) return;
  const nextState = !state.currentKnowledgeBaseDetail.knowledge_base.is_active;
  try {
    await request(`/knowledge-bases/${state.currentKnowledgeBaseId}/toggle`, {
      method: 'POST',
      json: { is_active: nextState },
    });
    await refreshKnowledgeTree();
    showToast(nextState ? '???????' : '???????');
  } catch (error) {
    showToast(error.message, true);
  }
}

async function handleKnowledgeReindex() {
  if (!state.currentKnowledgeBaseId) return;
  try {
    const result = await request(`/knowledge-bases/${state.currentKnowledgeBaseId}/reindex`, { method: 'POST' });
    await refreshKnowledgeTree();
    showToast(`???????? ${result.chunk_count} ? chunk?`);
  } catch (error) {
    showToast(error.message, true);
  }
}

async function handleKnowledgeUpload(event) {
  const files = [...(event.target.files || [])];
  if (!files.length || !state.currentKnowledgeBaseId) return;
  const formData = new FormData();
  files.forEach((file) => formData.append('files', file));
  try {
    await request(`/knowledge-bases/${state.currentKnowledgeBaseId}/documents`, { method: 'POST', formData });
    event.target.value = '';
    await refreshKnowledgeTree();
    showToast('????????????');
  } catch (error) {
    showToast(error.message, true);
  }
}

async function handleFolderCreate(event) {
  event.preventDefault();
  if (!state.currentKnowledgeBaseId) return;
  const form = event.currentTarget;
  try {
    await request(`/knowledge-bases/${state.currentKnowledgeBaseId}/folders`, {
      method: 'POST',
      json: {
        name: form.elements.name.value.trim(),
        parent_id: form.elements.parent_id.value || null,
      },
    });
    form.reset();
    await refreshKnowledgeTree();
    showToast('???????');
  } catch (error) {
    showToast(error.message, true);
  }
}

async function handleFolderTreeClick(event) {
  const button = event.target.closest('[data-folder-action]');
  if (!button) return;
  const folderId = button.dataset.folderId;
  const action = button.dataset.folderAction;
  try {
    if (action === 'rename') {
      const nextName = window.prompt('??????????');
      if (!nextName) return;
      await request(`/knowledge-folders/${folderId}`, { method: 'PATCH', json: { name: nextName.trim() } });
      showToast('????????');
    }
    if (action === 'delete') {
      const confirmed = window.confirm('????????????????');
      if (!confirmed) return;
      await request(`/knowledge-folders/${folderId}`, { method: 'DELETE' });
      showToast('???????');
    }
    await refreshKnowledgeTree();
  } catch (error) {
    showToast(error.message, true);
  }
}

async function handleTagCreate(event) {
  event.preventDefault();
  if (!state.currentKnowledgeBaseId) return;
  try {
    await request(`/knowledge-bases/${state.currentKnowledgeBaseId}/tags`, {
      method: 'POST',
      json: { name: event.currentTarget.elements.name.value.trim() },
    });
    event.currentTarget.reset();
    await refreshKnowledgeTree();
    showToast('??????');
  } catch (error) {
    showToast(error.message, true);
  }
}

async function handleKnowledgePreview() {
  if (!state.currentKnowledgeBaseId || !el.knowledgePreviewQuery.value.trim()) return;
  try {
    const result = await request(`/knowledge-bases/${state.currentKnowledgeBaseId}/preview`, {
      method: 'POST',
      json: { query: el.knowledgePreviewQuery.value.trim(), limit: 6, stage: 'general' },
    });
    const items = result.preview.items || [];
    el.knowledgePreviewResults.innerHTML = items.length
      ? items
          .map((item) => `<article class="preview-hit"><div class="doc-card-title">${escapeHtml(item.source_label)}</div><p>${escapeHtml(item.text)}</p><div class="doc-card-footnote">score ${Number(item.score || 0).toFixed(3)}</div></article>`)
          .join('')
      : '<div class="empty-state">???????</div>';
  } catch (error) {
    showToast(error.message, true);
  }
}

async function handleKnowledgeDocumentClick(event) {
  const tagButton = event.target.closest('.doc-tag-chip');
  if (tagButton) {
    tagButton.classList.toggle('is-active');
    return;
  }
  const saveButton = event.target.closest('.doc-save-btn');
  if (!saveButton) return;
  const article = saveButton.closest('[data-doc-id]');
  const docId = article.dataset.docId;
  const folderId = article.querySelector('.doc-folder-select')?.value || null;
  const isActive = Boolean(article.querySelector('.doc-active-checkbox')?.checked);
  const tagIds = [...article.querySelectorAll('.doc-tag-chip.is-active')].map((item) => item.dataset.tagId);
  try {
    await request(`/knowledge-documents/${docId}`, {
      method: 'PATCH',
      json: { folder_id: folderId, tag_ids: tagIds, is_active: isActive },
    });
    await refreshKnowledgeTree();
    showToast('????????');
  } catch (error) {
    showToast(error.message, true);
  }
}

async function refreshHistory() {

  const data = await request('/reports/history');
  state.historyItems = data.items || [];
  renderHistory();
  renderFollowupSelect();
  renderOverviewMetrics();
}

function renderHistory() {
  if (!state.historyItems.length) {
    el.historyList.innerHTML = '<div class="empty-state">暂无历史方案。</div>';
    return;
  }
  el.historyList.innerHTML = state.historyItems
    .map((item) => `
      <article class="history-item">
        <div class="history-head">
          <div>
            <h3>${escapeHtml(item.title)}</h3>
            <div class="history-meta">
              <span class="history-meta-chip">${escapeHtml(item.campaign_brand_name)}</span>
              <span class="history-meta-chip">${escapeHtml(item.campaign_product_name)}</span>
              <span class="history-meta-chip">${formatDate(item.created_at)}</span>
            </div>
          </div>
          <div class="history-actions">
            <button type="button" class="history-action" data-history-action="open" data-report-id="${item.id}">打开报告</button>
            <button type="button" class="history-action" data-history-action="followup" data-report-id="${item.id}">追问优化</button>
            <button type="button" class="history-action danger-btn" data-history-action="delete" data-report-id="${item.id}">删除</button>
          </div>
        </div>
      </article>
    `)
    .join('');
}

async function handleGenerate(event) {
  event.preventDefault();
  if (!state.selectedDocumentIds.length) {
    showToast('请至少选择一份知识库文件。', true);
    return;
  }
  const payload = {
    brand_name: el.campaignForm.elements.brand_name.value.trim(),
    product_name: el.campaignForm.elements.product_name.value.trim(),
    core_selling_points: el.campaignForm.elements.core_selling_points.value.trim(),
    target_audience: el.campaignForm.elements.target_audience.value.trim(),
    price_band: el.campaignForm.elements.price_band.value.trim(),
    competitors: el.campaignForm.elements.competitors.value.trim(),
    marketing_goal: el.campaignForm.elements.marketing_goal.value.trim(),
    notes: el.campaignForm.elements.notes.value.trim(),
    knowledge_document_ids: state.selectedDocumentIds,
  };
  try {
    el.generateBtn.disabled = true;
    el.generateBtn.textContent = '正在创建任务...';
    const campaign = await request('/campaigns', { method: 'POST', json: payload });
    const task = await request(`/campaigns/${campaign.id}/generate`, { method: 'POST' });
    state.currentTaskId = task.task_id;
    state.currentTask = task;
    renderTaskState(task);
    navigate('overview');
    startTaskPolling(task.task_id);
    showToast('任务已创建，正在进入生成流程。');
  } catch (error) {
    showToast(error.message, true);
  } finally {
    el.generateBtn.disabled = false;
    el.generateBtn.textContent = TEXT.generateBtn;
  }
}

function startTaskPolling(taskId) {
  window.clearInterval(state.taskPoller);
  state.taskPoller = window.setInterval(async () => {
    try {
      const task = await request(`/tasks/${taskId}`);
      state.currentTask = task;
      renderTaskState(task);
      if (task.status === 'succeeded') {
        window.clearInterval(state.taskPoller);
        await refreshHistory();
        if (task.report_id) {
          await loadReport(task.report_id, { navigateTo: true });
        }
        showToast('报告已生成。');
      }
      if (task.status === 'failed') {
        window.clearInterval(state.taskPoller);
        showToast(task.error_message || '任务执行失败。', true);
      }
    } catch (error) {
      window.clearInterval(state.taskPoller);
      showToast(error.message, true);
    }
  }, 900);
}

function handleCampaignBaseClick(event) {
  const button = event.target.closest('[data-base-id]');
  if (!button) return;
  const baseId = button.dataset.baseId;
  state.campaignFilters.baseIds = state.campaignFilters.baseIds.includes(baseId)
    ? state.campaignFilters.baseIds.filter((item) => item !== baseId)
    : dedupe([...state.campaignFilters.baseIds, baseId]);
  renderCampaignFilters();
  refreshCampaignDocumentSearch();
}

function handleCampaignTagClick(event) {
  const button = event.target.closest('[data-tag-id]');
  if (!button) return;
  const tagId = button.dataset.tagId;
  state.campaignFilters.tagIds = state.campaignFilters.tagIds.includes(tagId)
    ? state.campaignFilters.tagIds.filter((item) => item !== tagId)
    : dedupe([...state.campaignFilters.tagIds, tagId]);
  renderCampaignFilters();
  refreshCampaignDocumentSearch();
}

function handleCampaignDocResultClick(event) {
  const button = event.target.closest('.select-doc-btn');
  if (!button) return;
  const docId = button.dataset.docId;
  state.selectedDocumentIds = state.selectedDocumentIds.includes(docId)
    ? state.selectedDocumentIds.filter((item) => item !== docId)
    : dedupe([...state.selectedDocumentIds, docId]);
  renderCampaignDocResults();
  renderCampaignSelectedSummary();
}

async function handleKnowledgeBaseCreate(event) {
  event.preventDefault();
  const form = event.currentTarget;
  try {
    const response = await request('/knowledge-bases', {
      method: 'POST',
      json: {
        brand_name: form.elements.brand_name.value.trim(),
        product_name: form.elements.product_name.value.trim(),
        name: form.elements.name.value.trim(),
        kind: form.elements.kind.value,
        source_type: form.elements.source_type.value.trim(),
        description: form.elements.description.value.trim(),
      },
    });
    form.reset();
    state.currentKnowledgeBaseId = response.knowledge_base.id;
    await refreshKnowledgeTree();
    showToast('知识库创建成功。');
  } catch (error) {
    showToast(error.message, true);
  }
}

function handleKnowledgeBaseListClick(event) {
  const button = event.target.closest('[data-base-id]');
  if (!button) return;
  loadKnowledgeBaseDetail(button.dataset.baseId);
}

async function handleKnowledgeToggle() {
  if (!state.currentKnowledgeBaseDetail) return;
  const nextState = !state.currentKnowledgeBaseDetail.knowledge_base.is_active;
  try {
    await request(`/knowledge-bases/${state.currentKnowledgeBaseId}/toggle`, {
      method: 'POST',
      json: { is_active: nextState },
    });
    await refreshKnowledgeTree();
    showToast(nextState ? '知识库已启用。' : '知识库已停用。');
  } catch (error) {
    showToast(error.message, true);
  }
}

async function handleKnowledgeReindex() {
  if (!state.currentKnowledgeBaseId) return;
  try {
    const result = await request(`/knowledge-bases/${state.currentKnowledgeBaseId}/reindex`, { method: 'POST' });
    await refreshKnowledgeTree();
    showToast(`重建完成，共写入 ${result.chunk_count} 个 chunk。`);
  } catch (error) {
    showToast(error.message, true);
  }
}

async function handleKnowledgeUpload(event) {
  const files = [...(event.target.files || [])];
  if (!files.length || !state.currentKnowledgeBaseId) return;
  const formData = new FormData();
  files.forEach((file) => formData.append('files', file));
  try {
    await request(`/knowledge-bases/${state.currentKnowledgeBaseId}/documents`, { method: 'POST', formData });
    event.target.value = '';
    await refreshKnowledgeTree();
    showToast('文件已上传并加入知识库。');
  } catch (error) {
    showToast(error.message, true);
  }
}

async function handleFolderCreate(event) {
  event.preventDefault();
  if (!state.currentKnowledgeBaseId) return;
  const form = event.currentTarget;
  try {
    await request(`/knowledge-bases/${state.currentKnowledgeBaseId}/folders`, {
      method: 'POST',
      json: {
        name: form.elements.name.value.trim(),
        parent_id: form.elements.parent_id.value || null,
      },
    });
    form.reset();
    await refreshKnowledgeTree();
    showToast('文件夹已创建。');
  } catch (error) {
    showToast(error.message, true);
  }
}

async function handleFolderTreeClick(event) {
  const button = event.target.closest('[data-folder-action]');
  if (!button) return;
  const folderId = button.dataset.folderId;
  const action = button.dataset.folderAction;
  try {
    if (action === 'rename') {
      const nextName = window.prompt('请输入新的文件夹名称');
      if (!nextName) return;
      await request(`/knowledge-folders/${folderId}`, { method: 'PATCH', json: { name: nextName.trim() } });
      showToast('文件夹已重命名。');
    }
    if (action === 'delete') {
      const confirmed = window.confirm('只允许删除空文件夹，确认继续吗？');
      if (!confirmed) return;
      await request(`/knowledge-folders/${folderId}`, { method: 'DELETE' });
      showToast('文件夹已删除。');
    }
    await refreshKnowledgeTree();
  } catch (error) {
    showToast(error.message, true);
  }
}

async function handleTagCreate(event) {
  event.preventDefault();
  if (!state.currentKnowledgeBaseId) return;
  try {
    await request(`/knowledge-bases/${state.currentKnowledgeBaseId}/tags`, {
      method: 'POST',
      json: { name: event.currentTarget.elements.name.value.trim() },
    });
    event.currentTarget.reset();
    await refreshKnowledgeTree();
    showToast('标签已创建。');
  } catch (error) {
    showToast(error.message, true);
  }
}

async function handleKnowledgePreview() {
  if (!state.currentKnowledgeBaseId || !el.knowledgePreviewQuery.value.trim()) return;
  try {
    const result = await request(`/knowledge-bases/${state.currentKnowledgeBaseId}/preview`, {
      method: 'POST',
      json: { query: el.knowledgePreviewQuery.value.trim(), limit: 6, stage: 'general' },
    });
    const items = result.preview.items || [];
    el.knowledgePreviewResults.innerHTML = items.length
      ? items
          .map((item) => `<article class="preview-hit"><div class="doc-card-title">${escapeHtml(item.source_label)}</div><p>${escapeHtml(item.text)}</p><div class="doc-card-footnote">score ${Number(item.score || 0).toFixed(3)}</div></article>`)
          .join('')
      : '<div class="empty-state">暂无命中结果。</div>';
  } catch (error) {
    showToast(error.message, true);
  }
}

async function handleKnowledgeDocumentClick(event) {
  const tagButton = event.target.closest('.doc-tag-chip');
  if (tagButton) {
    tagButton.classList.toggle('is-active');
    return;
  }
  const saveButton = event.target.closest('.doc-save-btn');
  if (!saveButton) return;
  const article = saveButton.closest('[data-doc-id]');
  const docId = article.dataset.docId;
  const folderId = article.querySelector('.doc-folder-select')?.value || null;
  const isActive = Boolean(article.querySelector('.doc-active-checkbox')?.checked);
  const tagIds = [...article.querySelectorAll('.doc-tag-chip.is-active')].map((item) => item.dataset.tagId);
  try {
    await request(`/knowledge-documents/${docId}`, {
      method: 'PATCH',
      json: { folder_id: folderId, tag_ids: tagIds, is_active: isActive },
    });
    await refreshKnowledgeTree();
    showToast('文档设置已保存。');
  } catch (error) {
    showToast(error.message, true);
  }
}

async function handleHistoryListClick(event) {
  const button = event.target.closest('[data-history-action]');
  if (!button) return;
  const reportId = button.dataset.reportId;
  const action = button.dataset.historyAction;
  if (action === 'open') {
    await loadReport(reportId, { navigateTo: true });
    return;
  }
  if (action === 'followup') {
    await loadReport(reportId, { navigateTo: false });
    navigate('followup');
    return;
  }
  if (action === 'delete') {
    const confirmed = window.confirm('删除后将清空这条方案链路对应的报告、任务和活动数据，确认继续吗？');
    if (!confirmed) return;
    try {
      await request(`/reports/${reportId}`, { method: 'DELETE' });
      if (state.currentReportId === reportId) {
        state.currentReportId = '';
        state.currentReport = null;
        state.currentFeedback = { items: [], summary: {} };
        renderReport(null);
        renderOverviewReportCard();
      }
      await refreshHistory();
      showToast('方案已删除。');
    } catch (error) {
      showToast(error.message, true);
    }
  }
}

async function loadReport(reportId, options = {}) {
  const report = await request(`/reports/${reportId}`);
  state.currentReportId = reportId;
  state.currentReport = report;
  await refreshFeedback(reportId);
  renderReport(report);
  renderOverviewReportCard();
  renderFollowupSelect();
  renderFollowupSummary();
  renderOverviewMetrics();
  if (options.navigateTo !== false) {
    navigate('report');
  }
}

async function refreshFeedback(reportId) {
  if (!reportId) {
    state.currentFeedback = { items: [], summary: {} };
    return;
  }
  const feedback = await request(`/reports/${reportId}/feedback`);
  state.currentFeedback = feedback;
}

function renderReport(report) {
  if (!report) {
    el.reportHeroTitle.textContent = '暂未加载报告。';
    el.reportHeroSummary.textContent = '生成任务完成后可在此查看报告摘要。';
    el.reportScore.textContent = '0';
    el.reportVersion.textContent = '--';
    el.reportHotspots.innerHTML = '';
    el.reportMetricAngles.textContent = '0';
    el.reportMetricTitles.textContent = '0';
    el.reportMetricNotes.textContent = '0';
    el.reportFeedbackCount.textContent = '0';
    el.reportPrimaryMain.innerHTML = '<article class="primary-showcase"><h3>等待报告</h3><p>完成一次生成任务后，这里会展示最佳 note card、标题候选和切入角度。</p></article>';
    el.reportFeedbackPanel.innerHTML = '<article class="feedback-card"><div class="feedback-block-title">反馈面板</div><p>请先加载一份报告，再提交使用反馈。</p></article>';
    el.reportSecondarySections.innerHTML = '';
    el.reportTertiarySections.innerHTML = '';
    el.reportContextPanel.innerHTML = '<summary>原始上下文</summary><div class="muted-block">暂未加载报告。</div>';
    return;
  }

  const payload = report.payload || {};
  const bestNote = payload.note_cards?.[0] || null;
  const feedbackCount = sumFeedback(state.currentFeedback.summary);

  el.reportHeroTitle.textContent = report.title;
  el.reportHeroSummary.textContent = payload.summary || '暂无摘要。';
  el.reportScore.textContent = Math.round(payload.score_summary?.overall_score || payload.grounding_score || 0);
  el.reportVersion.textContent = `版本 ${payload.version || 1} · 共 ${report.version_count || 1} 个版本`;
  el.reportHotspots.innerHTML = (payload.hotspots || []).map((item) => `<span class="tag">${escapeHtml(item)}</span>`).join('');
  el.reportMetricAngles.textContent = String((payload.content_angles || []).length);
  el.reportMetricTitles.textContent = String((payload.title_candidates || []).length);
  el.reportMetricNotes.textContent = String((payload.note_cards || []).length);
  el.reportFeedbackCount.textContent = String(feedbackCount);

  el.reportPrimaryMain.innerHTML = [
    renderBestNote(bestNote),
    renderTitleCandidates(payload),
    renderAngleSection(payload),
  ].join('');

  el.reportFeedbackPanel.innerHTML = renderFeedbackPanel(report, payload);

  el.reportSecondarySections.innerHTML = [
    renderListSection('人群洞察', payload.audience_insights || []),
    renderScheduleSection(payload.schedule_suggestions || []),
    renderListSection('风险提示', payload.risk_notes || []),
  ].join('');

  el.reportTertiarySections.innerHTML = [
    renderScoreReasonSection(payload),
    renderLowScoreSection(payload),
    renderRetrievalSection(payload),
    renderEvidenceSection(payload),
    renderFeedbackSummarySection(),
    renderVersionSection(report, payload),
  ].join('');

  el.reportContextPanel.innerHTML = `
    <summary>原始上下文与输入改写</summary>
    <div class="section-block">
      <h3>上下文快照</h3>
      <p>${escapeHtml(payload.context_snapshot || '暂无上下文快照。')}</p>
    </div>
    <div class="section-block">
      <h3>输入改写</h3>
      <div class="key-line-list">
        ${Object.entries(payload.input_rewrites || {}).map(([key, item]) => `
          <div class="key-line">
            <div class="key-line-title">${escapeHtml(key)}</div>
            <div>${escapeHtml(item.rewritten || item.original || '--')}</div>
          </div>
        `).join('') || '<div class="muted-block">暂无输入改写记录。</div>'}
      </div>
    </div>
  `;
}

function renderBestNote(note) {
  if (!note) {
    return '<article class="primary-showcase"><h3>最佳 Note Card</h3><p>当前报告还没有生成 note card。</p></article>';
  }
  return `
    <article class="primary-showcase">
      <div class="section-tag">最佳 Note Card</div>
      <h3>${escapeHtml(note.title)}</h3>
      <p>${escapeHtml(note.hook)}</p>
      <ul>
        ${(note.outline || []).map((item) => `<li>${escapeHtml(item)}</li>`).join('')}
      </ul>
      <div class="key-line-list">
        <div class="key-line"><div class="key-line-title">CTA</div><div>${escapeHtml(note.call_to_action || '--')}</div></div>
        <div class="key-line"><div class="key-line-title">得分</div><div>${Math.round(note.score || 0)}</div></div>
      </div>
      ${renderCitationGroup(note.citations || [])}
    </article>
  `;
}

function renderTitleCandidates(payload) {
  const items = payload.title_candidates || [];
  const citations = payload.title_citations || {};
  return `
    <article class="section-block">
      <h3>标题候选</h3>
      <ul>
        ${items.map((item) => `<li>${escapeHtml(item)}</li>`).join('') || '<li>暂无标题候选。</li>'}
      </ul>
      ${items[0] && citations[items[0]] ? renderCitationGroup(citations[items[0]]) : ''}
    </article>
  `;
}

function renderAngleSection(payload) {
  const angles = payload.content_angles || [];
  return `
    <article class="section-block">
      <h3>核心切入角度</h3>
      ${angles.length ? angles.map((item) => `
        <div class="key-line">
          <div class="key-line-title">${escapeHtml(item.angle)}</div>
          <div>${escapeHtml(item.rationale)}</div>
        </div>
      `).join('') : '<div class="muted-block">暂无切入角度。</div>'}
    </article>
  `;
}

function renderListSection(title, items) {
  return `
    <article class="section-block">
      <h3>${title}</h3>
      <ul>
        ${items.length ? items.map((item) => `<li>${escapeHtml(item)}</li>`).join('') : '<li>暂无内容。</li>'}
      </ul>
    </article>
  `;
}

function renderScheduleSection(items) {
  return `
    <article class="section-block">
      <h3>发布节奏</h3>
      ${items.length ? items.map((item) => `
        <div class="key-line">
          <div class="key-line-title">${escapeHtml(item.phase)}</div>
          <div>${escapeHtml(item.timing)} · ${escapeHtml(item.focus)}</div>
        </div>
      `).join('') : '<div class="muted-block">暂无发布节奏建议。</div>'}
    </article>
  `;
}

function renderScoreReasonSection(payload) {
  const reasons = payload.score_summary?.reasoning || [];
  return renderListSection('评分解释', reasons);
}

function renderLowScoreSection(payload) {
  return renderListSection('低分原因', payload.low_score_reasons || []);
}

function renderRetrievalSection(payload) {
  const summary = payload.retrieval_summary || {};
  const lines = [
    `检索 query：${summary.query || '--'}`,
    `命中文档：${summary.total_hits || 0} 条`,
    ...(summary.context_digest || []),
  ];
  return renderListSection('检索增强摘要', lines);
}

function renderEvidenceSection(payload) {
  const blocks = Object.entries(payload.evidence_by_section || {});
  return `
    <article class="section-block">
      <h3>分区证据</h3>
      ${blocks.length ? blocks.map(([key, items]) => `
        <div class="key-line">
          <div class="key-line-title">${escapeHtml(key)}</div>
          <div>${(items || []).map((item) => `${escapeHtml(item.source_label)}：${escapeHtml(truncateText(item.snippet, 54))}`).join(' / ')}</div>
        </div>
      `).join('') : '<div class="muted-block">暂无证据摘要。</div>'}
    </article>
  `;
}

function renderFeedbackSummarySection() {
  const summary = state.currentFeedback.summary || {};
  return `
    <article class="section-block">
      <h3>反馈汇总</h3>
      <div class="filter-chip-row">
        ${RATING_OPTIONS.map((item) => `<span class="feedback-chip">${item.label} ${summary[item.value] || 0}</span>`).join('')}
      </div>
    </article>
  `;
}

function renderVersionSection(report, payload) {
  return `
    <article class="section-block">
      <h3>版本信息</h3>
      <div class="key-line-list">
        <div class="key-line"><div class="key-line-title">当前版本</div><div>${payload.version || 1}</div></div>
        <div class="key-line"><div class="key-line-title">版本总数</div><div>${report.version_count || 1}</div></div>
        <div class="key-line"><div class="key-line-title">创建时间</div><div>${formatDate(report.created_at)}</div></div>
      </div>
    </article>
  `;
}

function renderCitationGroup(items) {
  if (!items.length) return '';
  return `
    <div class="key-line-list">
      ${items.map((item) => `<div class="citation-item"><strong>${escapeHtml(item.source_label || item.source_type || '证据')}</strong><span>${escapeHtml(truncateText(item.snippet, 88))}</span></div>`).join('')}
    </div>
  `;
}

function renderFeedbackPanel(report, payload) {
  const targetOptions = [
    { value: 'report::report', label: '整份报告' },
    ...(payload.title_candidates || []).slice(0, 5).map((item) => ({ value: `title::${item}`, label: `标题：${item}` })),
    ...(payload.note_cards || []).slice(0, 3).map((item) => ({ value: `note_card::${item.title}`, label: `Note Card：${item.title}` })),
    ...(payload.risk_notes || []).slice(0, 3).map((item) => ({ value: `risk_note::${item}`, label: `风险提示：${item}` })),
  ];

  return `
    <article class="feedback-card">
      <div class="feedback-block-title">反馈面板</div>
      <p>对整份报告、标题、note card 或风险提示提交使用反馈。</p>
      <form id="feedback-form" class="stack-form">
        <label>
          <span class="field-label">反馈对象</span>
          <select class="text-input text-select" name="target">
            ${targetOptions.map((item) => `<option value="${escapeHtml(item.value)}">${escapeHtml(item.label)}</option>`).join('')}
          </select>
        </label>
        <label>
          <span class="field-label">评分</span>
          <select class="text-input text-select" name="rating">
            ${RATING_OPTIONS.map((item) => `<option value="${item.value}">${item.label}</option>`).join('')}
          </select>
        </label>
        <label>
          <span class="field-label">备注</span>
          <textarea class="text-area compact-area" name="comment" placeholder="可选填写具体原因，例如太泛、太硬广或不够像真实测评。"></textarea>
        </label>
        <button class="primary-btn fit-btn" type="submit" data-report-id="${report.id}">提交反馈</button>
      </form>
      <div class="feedback-block-title">最近反馈</div>
      <div class="key-line-list">
        ${(state.currentFeedback.items || []).slice(0, 6).map((item) => `
          <div class="feedback-record">
            <strong>${escapeHtml(item.target_type)} · ${escapeHtml(item.rating)}</strong>
            <span>${escapeHtml(item.comment || '未填写备注')}</span>
          </div>
        `).join('') || '<div class="muted-block">暂无反馈记录。</div>'}
      </div>
    </article>
  `;
}

async function handleFeedbackSubmit(event) {
  event.preventDefault();
  const form = event.target.closest('#feedback-form');
  if (!form || !state.currentReportId) return;
  const [targetType, targetKey] = form.elements.target.value.split('::');
  try {
    await request(`/reports/${state.currentReportId}/feedback`, {
      method: 'POST',
      json: {
        target_type: targetType,
        target_key: targetKey,
        rating: form.elements.rating.value,
        comment: form.elements.comment.value.trim(),
      },
    });
    await refreshFeedback(state.currentReportId);
    renderReport(state.currentReport);
    renderOverviewMetrics();
    showToast('反馈已提交。');
  } catch (error) {
    showToast(error.message, true);
  }
}

function renderFollowupSelect() {
  el.followupReportSelect.innerHTML = ['<option value="">请选择报告</option>', ...state.historyItems.map((item) => `<option value="${item.id}" ${item.id === state.currentReportId ? 'selected' : ''}>${escapeHtml(item.title)}</option>`)].join('');
}

function renderFollowupSummary() {
  if (!state.currentReport) {
    el.followupSelectedTitle.textContent = '未选择报告';
    el.followupSelectedSummary.textContent = '请先从方案库或报告中心选择一份报告。';
    renderFollowupChat();
    return;
  }
  el.followupSelectedTitle.textContent = state.currentReport.title;
  el.followupSelectedSummary.textContent = truncateText(state.currentReport.payload?.summary || '暂无摘要。', 120);
  renderFollowupChat(state.currentReport.chat_messages || []);
}

function renderFollowupChat(messages = []) {
  el.chatList.innerHTML = messages.length
    ? messages.map((item) => `<article class="chat-item"><strong>${item.role === 'assistant' ? 'Agent' : '你'}</strong><p>${escapeHtml(item.content)}</p></article>`).join('')
    : '<div class="empty-state">选择报告后可在这里继续追问优化。</div>';
}

async function handleFollowupSelectChange() {
  if (!el.followupReportSelect.value) {
    state.currentReportId = '';
    state.currentReport = null;
    state.currentFeedback = { items: [], summary: {} };
    renderFollowupSummary();
    return;
  }
  await loadReport(el.followupReportSelect.value, { navigateTo: false });
  navigate('followup');
}

async function handleFollowupSubmit() {
  if (!state.currentReportId || !el.followupInput.value.trim()) return;
  try {
    el.followupBtn.disabled = true;
    el.followupBtn.textContent = '正在优化...';
    const result = await request(`/reports/${state.currentReportId}/chat`, {
      method: 'POST',
      json: { prompt: el.followupInput.value.trim() },
    });
    el.followupInput.value = '';
    await loadReport(state.currentReportId, { navigateTo: false });
    renderFollowupChat(result.messages || []);
    showToast('追问优化已完成。');
  } catch (error) {
    showToast(error.message, true);
  } finally {
    el.followupBtn.disabled = false;
    el.followupBtn.textContent = TEXT.followupBtn;
  }
}
