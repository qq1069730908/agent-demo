import { API_BASE, DEFAULT_DEMO, QUICK_PROMPTS, RATING_OPTIONS, ROUTES, STAGE_MAP, TEXT } from './demo-config.js?v=20260322bd';

const BUILD_VERSION = '20260322bd';

const REPORT_TABS = ['overview', 'cards', 'evidence', 'feedback'];
const REPORT_CARDS_PER_PAGE = 1;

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
  knowledgeCreateOpen: false,
  useKnowledgeEnhancement: false,
  campaignFilters: { baseIds: [], folderId: '', tagIds: [], keyword: '' },
  knowledgeListFilters: { keyword: '', status: 'all', tagId: '' },
  knowledgeDetailFilters: { keyword: '', folderId: '', tagId: '' },
  currentRoute: { page: 'overview', params: new URLSearchParams() },
  taskPoller: null,
  toastTimer: null,
  followupSubmitting: false,
  reportCardsPage: 1,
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
  knowledgeCreateModal: document.getElementById('knowledge-create-modal'),
  knowledgeCreateCloseTargets: [...document.querySelectorAll('[data-modal-close="knowledge-create"]')],
  knowledgeCreateCloseBtn: document.getElementById('knowledge-create-close'),
  knowledgeCreateCancel: document.getElementById('knowledge-create-cancel'),
  knowledgeBaseForm: document.getElementById('knowledge-base-form'),
  knowledgeBaseNameInput: document.getElementById('knowledge-base-name-input'),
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
  reportShell: document.getElementById('report-shell'),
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
  reportTabButtons: [...document.querySelectorAll('[data-report-tab]')],
  reportTabPanels: [...document.querySelectorAll('[data-report-tab-panel]')],
  reportPrimaryMain: document.getElementById('report-primary-main'),
  reportOverviewSide: document.getElementById('report-overview-side'),
  reportCardsSections: document.getElementById('report-cards-sections'),
  reportEvidenceSections: document.getElementById('report-evidence-sections'),
  reportFeedbackPanel: document.getElementById('report-feedback-panel'),
  reportFeedbackSections: document.getElementById('report-feedback-sections'),
  reportContextPanel: document.getElementById('report-context-panel'),
  followupReportSelect: document.getElementById('followup-report-select'),
  chatList: document.getElementById('chat-list'),
  followupForm: document.getElementById('followup-form'),
  followupInput: document.getElementById('followup-input'),
  followupStatus: document.getElementById('followup-status'),
  followupBtn: document.getElementById('followup-btn'),
  overviewBaseCount: document.getElementById('overview-base-count'),
  overviewDocCount: document.getElementById('overview-doc-count'),
  overviewReportCount: document.getElementById('overview-report-count'),
  overviewFeedbackCount: document.getElementById('overview-feedback-count'),
  toast: document.getElementById('toast'),
};

export async function boot() {
  document.title = t('appTitle');
  applyStaticText();
  applyInputCopy();
  bindEvents();
  renderTaskState();
  renderOverviewReportCard();
  renderReport(null);
  renderFollowupSelect();
  renderFollowupSummary();
  renderCampaignSelectedSummary();
  renderCampaignPickerSelectedSummary();
  renderKnowledgeBaseList();
  renderOverviewMetrics();
  await checkHealth();
  await Promise.all([
    refreshKnowledgeTree().catch((error) => {
      console.error(error);
      renderKnowledgeBaseList();
      renderOverviewMetrics();
      showToast('\u77e5\u8bc6\u5e93\u5217\u8868\u52a0\u8f7d\u5931\u8d25\uff0c\u4ecd\u53ef\u5148\u521b\u5efa\u77e5\u8bc6\u5e93\u3002', true);
    }),
    refreshHistory().catch((error) => {
      console.error(error);
      renderHistory();
      renderFollowupSelect();
      renderOverviewMetrics();
      showToast('\u65b9\u6848\u5217\u8868\u52a0\u8f7d\u5931\u8d25\uff0c\u53ef\u7a0d\u540e\u91cd\u8bd5\u3002', true);
    }),
  ]);
  await handleRouteChange();
  window.addEventListener('hashchange', () => {
    void handleRouteChange();
  });
  window.addEventListener('popstate', () => {
    void handleRouteChange();
  });
}

function t(key, fallback = '') {
  if (Object.prototype.hasOwnProperty.call(TEXT, key)) {
    return TEXT[key];
  }
  return fallback || key;
}

function applyStaticText() {
  document.querySelectorAll('[data-text]').forEach((node) => {
    const key = node.dataset.text;
    node.textContent = t(key);
  });
}

function applyInputCopy() {
  if (el.campaignDocSearch) el.campaignDocSearch.placeholder = '\u641c\u7d22\u77e5\u8bc6\u5e93\u6587\u4ef6';
  if (el.knowledgePreviewQuery) el.knowledgePreviewQuery.placeholder = '\u4f8b\u5982\uff1a\u901a\u52e4 \u7ef4\u7a33 \u8f7b\u8584';
  if (el.followupInput) el.followupInput.placeholder = '\u4f8b\u5982\uff1a\u6539\u6210\u66f4\u9002\u5408\u6cb9\u76ae\u901a\u52e4\u573a\u666f\uff0c\u518d\u8865 3 \u4e2a\u66f4\u79cd\u8349\u7684\u6807\u9898';
  if (el.knowledgeFolderForm?.elements?.name) el.knowledgeFolderForm.elements.name.placeholder = '\u8f93\u5165\u6587\u4ef6\u5939\u540d\u79f0';
  if (el.knowledgeTagForm?.elements?.name) el.knowledgeTagForm.elements.name.placeholder = '\u8f93\u5165\u6807\u7b7e\u540d\u79f0';
  if (el.knowledgeBaseNameInput) el.knowledgeBaseNameInput.placeholder = '\u8f93\u5165\u77e5\u8bc6\u5e93\u540d\u79f0';
  if (el.knowledgeDocSearch) el.knowledgeDocSearch.placeholder = '\u641c\u7d22\u5f53\u524d\u77e5\u8bc6\u5e93\u6587\u4ef6';
  if (el.knowledgeListSearch) el.knowledgeListSearch.placeholder = '\u641c\u7d22\u77e5\u8bc6\u5e93\u540d\u79f0 / \u54c1\u724c / \u4ea7\u54c1';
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
    renderCampaignFilters();
    refreshCampaignDocumentSearch();
  });
  el.campaignDocResults?.addEventListener('click', handleCampaignDocResultClick);
  el.campaignPickerCloseTargets.forEach((node) => node.addEventListener('click', () => closeKnowledgePicker(false)));
  el.campaignPickerCloseBtn?.addEventListener('click', () => closeKnowledgePicker(false));
  el.campaignPickerCancelBtn?.addEventListener('click', () => closeKnowledgePicker(false));
  el.campaignPickerConfirmBtn?.addEventListener('click', () => closeKnowledgePicker(true));
  document.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape') return;
    if (state.campaignPickerOpen) {
      closeKnowledgePicker(false);
      return;
    }
    if (state.knowledgeCreateOpen) {
      toggleKnowledgeCreatePanel(false);
    }
  });

  el.knowledgeCreateToggle?.addEventListener('click', () => toggleKnowledgeCreatePanel(true));
  el.knowledgeCreateCloseTargets.forEach((node) => node.addEventListener('click', () => toggleKnowledgeCreatePanel(false)));
  el.knowledgeCreateCloseBtn?.addEventListener('click', () => toggleKnowledgeCreatePanel(false));
  el.knowledgeCreateCancel?.addEventListener('click', () => toggleKnowledgeCreatePanel(false));
  el.knowledgeListSearch?.addEventListener('input', handleKnowledgeListFilterChange);
  el.knowledgeListStatus?.addEventListener('change', handleKnowledgeListFilterChange);
  el.knowledgeListTag?.addEventListener('change', handleKnowledgeListFilterChange);
  el.knowledgeBaseForm?.addEventListener('submit', handleKnowledgeBaseCreate);
  el.knowledgeBaseList?.addEventListener('click', handleKnowledgeBaseListClick);
  el.knowledgeBackBtn?.addEventListener('click', handleKnowledgeBackToList);
  el.knowledgeDeleteBtn?.addEventListener('click', handleKnowledgeDelete);
  el.knowledgeToggleBtn?.addEventListener('click', handleKnowledgeToggle);
  el.knowledgeReindexBtn?.addEventListener('click', handleKnowledgeReindex);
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

  el.refreshHistoryBtn?.addEventListener('click', () => void refreshHistory());
  el.historyList?.addEventListener('click', handleHistoryListClick);
  el.openReportBtn?.addEventListener('click', () => {
    if (state.currentReportId) {
      navigate('report');
    } else {
      showToast('当前还没有可查看的报告。', true);
    }
  });
  el.reloadReportBtn?.addEventListener('click', () => {
    if (state.currentReportId) {
      void loadReport(state.currentReportId, { navigateTo: false });
    } else {
      showToast('当前还没有可加载的报告。', true);
    }
  });
  el.reportTabButtons.forEach((button) => button.addEventListener('click', () => {
    const tab = button.dataset.reportTab || 'overview';
    const reportId = state.currentRoute.params.get('report') || state.currentReportId || state.historyItems[0]?.id || '';
    navigate('report', reportId ? { report: reportId, tab } : { tab });
  }));
  el.reportCardsSections?.addEventListener('click', handleReportCardPagerClick);
  if (el.openFollowupBtn) {
    el.openFollowupBtn.onclick = handleOpenFollowupClick;
  }
  window.__demoHandleOpenFollowup = handleOpenFollowupClick;
  window.__demoRefreshAfterFollowup = async (reportId) => {
    try {
      if (reportId) {
        await loadReport(reportId, { navigateTo: false });
      }
      await refreshHistory();
      renderFollowupSummary();
    } catch (_error) {}
  };
  el.reportFeedbackPanel?.addEventListener('submit', (event) => {
    if (typeof window.__demoHandleFeedbackSubmit === 'function') {
      void window.__demoHandleFeedbackSubmit(event);
    }
  });
  el.followupReportSelect?.addEventListener('change', handleFollowupSelectChange);
  document.querySelectorAll('[data-prompt-key]').forEach((button) => {
    button.addEventListener('click', () => {
      el.followupInput.value = QUICK_PROMPTS[button.dataset.promptKey] || '';
    });
  });
  if (el.followupBtn) {
    el.followupBtn.onclick = handleFollowupButtonClick;
  }
  el.followupForm?.addEventListener('submit', handleFollowupButtonClick);
  window.__demoHandleFollowupSubmit = handleFollowupButtonClick;
  window.__demoHandleFollowupProbe = (event) => {
    event?.preventDefault?.();
    markFollowupDebug('\u70b9\u51fb\u63d0\u4ea4');
  };

  document.addEventListener('click', (event) => {
    const followupOpenTarget = event.target.closest('#open-followup-btn');
    if (followupOpenTarget) {
      handleOpenFollowupClick(event);
      return;
    }
    const followupSubmitTarget = event.target.closest('#followup-btn');
    if (followupSubmitTarget) {
      handleFollowupButtonClick(event);
    }
  });
}

function navigate(route, params = {}) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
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
  window.setTimeout(() => {
    void handleRouteChange();
  }, 0);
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
  if (route.page !== 'knowledge' && state.knowledgeCreateOpen) {
    toggleKnowledgeCreatePanel(false);
  }
  if (route.page === 'overview' || route.page === 'knowledge') {
    try {
      await refreshKnowledgeTree();
    } catch (error) {
      console.error(error);
      renderKnowledgeListFilters();
      renderKnowledgeBaseList();
      renderOverviewMetrics();
    }
  }
  if (['overview', 'history', 'report', 'followup'].includes(route.page) && !state.historyItems.length) {
    try {
      await refreshHistory();
    } catch (error) {
      console.error(error);
      renderHistory();
      renderFollowupSelect();
      renderOverviewMetrics();
    }
  }
  if (route.page === 'knowledge') {
    await renderKnowledgeRouteState(route.params.get('base') || '');
    return;
  }
  if (route.page === 'report') {
    renderReportTabState(route.params);
    const reportId = route.params.get('report') || state.currentReportId || state.historyItems[0]?.id || '';
    if (reportId) {
      if (!state.currentReport || state.currentReportId !== reportId) {
        await loadReport(reportId, { navigateTo: false });
      } else {
        renderReport(state.currentReport);
      }
    } else {
      renderReport(null);
    }
    return;
  }
  if (route.page === 'followup') {
    setFollowupStatus(`\u5df2\u8fdb\u5165\u8ffd\u95ee\u9875 \u00b7 ${BUILD_VERSION}`);
    renderFollowupSelect();
    const initialReportId = route.params.get('report') || state.currentReportId || state.historyItems[0]?.id || '';
    if (initialReportId) {
      el.followupReportSelect.value = initialReportId;
      if (!state.currentReport || state.currentReportId !== initialReportId) {
        await loadReport(initialReportId, { navigateTo: false });
      } else {
        renderFollowupSummary();
      }
    } else {
      renderFollowupSummary();
    }
  }
}

function renderRoute(page) {
  el.navLinks.forEach((item) => item.classList.toggle('is-active', item.dataset.route === page));
  el.pageViews.forEach((view) => view.classList.toggle('is-active', view.dataset.page === page));
}

function getActiveReportTab(params = state.currentRoute.params) {
  const tab = params?.get('tab') || 'overview';
  return REPORT_TABS.includes(tab) ? tab : 'overview';
}

function renderReportTabState(params = state.currentRoute.params) {
  const activeTab = getActiveReportTab(params);
  el.reportTabButtons.forEach((button) => {
    button.classList.toggle('is-active', button.dataset.reportTab === activeTab);
  });
  el.reportTabPanels.forEach((panel) => {
    panel.classList.toggle('hidden', panel.dataset.reportTabPanel !== activeTab);
  });
}

async function checkHealth() {
  try {
    const response = await request('/health');
    el.healthPill.textContent = response.status === 'ok' ? t('healthConnected') : t('healthDisconnected');
    el.healthPill.classList.toggle('is-error', response.status !== 'ok');
  } catch (_error) {
    el.healthPill.textContent = t('healthDisconnected');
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
    const detail = typeof data === 'string' ? data : data.detail || data.message || JSON.stringify(data);
    throw new Error(`?????${response.status} ${detail}`);
  }
  return data;
}

function showToast(message, isError = false) {
  if (!el.toast) return;
  el.toast.textContent = message;
  el.toast.classList.toggle('is-error', isError);
  el.toast.classList.add('is-visible');
  window.clearTimeout(state.toastTimer);
  state.toastTimer = window.setTimeout(() => {
    el.toast.classList.remove('is-visible');
  }, 2600);
}

function fillDemoData() {
  if (!el.campaignForm) return;
  Object.entries(DEFAULT_DEMO).forEach(([key, value]) => {
    if (el.campaignForm.elements[key]) {
      el.campaignForm.elements[key].value = value;
    }
  });
}

function formatDate(value) {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '—';
  return date.toLocaleString('zh-CN', { hour12: false });
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

function truncateText(value, maxLength = 120) {
  const text = String(value ?? '').replace(/\s+/g, ' ').trim();
  if (!text) return '';
  return text.length > maxLength ? `${text.slice(0, maxLength).trimEnd()}...` : text;
}

function dedupe(values) {
  return [...new Set(values.filter(Boolean))];
}

function sumFeedback(summary) {
  return Object.values(summary || {}).reduce((total, value) => total + Number(value || 0), 0);
}
function flattenFolderDocuments(folder, base, parentPath = []) {
  const path = [...parentPath, folder.name];
  const docs = (folder.documents || []).map((document) => ({
    ...document,
    knowledge_base_id: base.knowledge_base.id,
    knowledge_base_name: base.knowledge_base.name,
    brand_name: base.knowledge_base.brand_name || '',
    product_name: base.knowledge_base.product_name || '',
    folder_id: folder.id,
    folder_name: folder.name,
    folder_path: path.join(' / '),
    base_is_active: base.knowledge_base.is_active,
  }));
  return docs.concat(...(folder.children || []).map((child) => flattenFolderDocuments(child, base, path)));
}

function getAllDocumentsFromTree() {
  return state.knowledgeTree.flatMap((item) => {
    const unfiled = (item.unfiled_documents || []).map((document) => ({
      ...document,
      knowledge_base_id: item.knowledge_base.id,
      knowledge_base_name: item.knowledge_base.name,
      brand_name: item.knowledge_base.brand_name || '',
      product_name: item.knowledge_base.product_name || '',
      folder_id: '',
      folder_name: '未归档',
      folder_path: '未归档',
      base_is_active: item.knowledge_base.is_active,
    }));
    const folderDocs = (item.folders || []).flatMap((folder) => flattenFolderDocuments(folder, item));
    return [...unfiled, ...folderDocs];
  });
}

function getTreeBase(baseId) {
  return state.knowledgeTree.find((item) => item.knowledge_base.id === baseId) || null;
}

function getSelectedDocuments() {
  const selected = new Set(state.selectedDocumentIds);
  return getAllDocumentsFromTree().filter((item) => selected.has(item.id));
}

function reconcileSelectedDocuments() {
  const validIds = new Set(getAllDocumentsFromTree().map((item) => item.id));
  state.selectedDocumentIds = state.selectedDocumentIds.filter((item) => validIds.has(item));
  state.campaignPickerDraftIds = state.campaignPickerDraftIds.filter((item) => validIds.has(item));
  renderCampaignSelectedSummary();
  renderCampaignPickerSelectedSummary();
}

async function refreshKnowledgeTree() {
  const data = await request('/knowledge-bases/tree');
  state.knowledgeTree = data.items || [];
  reconcileSelectedDocuments();
  renderKnowledgeListFilters();
  renderKnowledgeBaseList();
  renderCampaignFilters();
  renderOverviewMetrics();

  const routeBaseId = state.currentRoute.page === 'knowledge' ? state.currentRoute.params.get('base') || '' : '';
  if (routeBaseId) {
    if (getTreeBase(routeBaseId)) {
      await loadKnowledgeBaseDetail(routeBaseId);
    } else if (state.currentRoute.page === 'knowledge') {
      navigate('knowledge');
    }
  }
}

function renderKnowledgeListFilters() {
  const tags = dedupe(state.knowledgeTree.flatMap((item) => (item.tags || []).map((tag) => JSON.stringify({ id: tag.id, name: tag.name })))).map((item) => JSON.parse(item));
  if (el.knowledgeListTag) {
    el.knowledgeListTag.innerHTML = ['<option value="">全部标签</option>']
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

function syncModalBodyState() {
  document.body.classList.toggle('modal-open', state.campaignPickerOpen || state.knowledgeCreateOpen);
}

function toggleKnowledgeCreatePanel(forceVisible) {
  if (!el.knowledgeCreateModal) return;
  state.knowledgeCreateOpen = Boolean(forceVisible);
  el.knowledgeCreateModal.hidden = !forceVisible;
  if (forceVisible) {
    window.setTimeout(() => el.knowledgeBaseNameInput?.focus(), 20);
  } else {
    el.knowledgeBaseForm?.reset();
  }
  syncModalBodyState();
}

function renderKnowledgeBaseList() {
  const items = filterKnowledgeBases();
  const cards = items.map((item) => {
    const base = item.knowledge_base;
    const statusLabel = base.is_active ? '已启用' : '已停用';
    const identityParts = [base.brand_name, base.product_name].filter(Boolean);
    return `
      <article class="knowledge-base-card">
        <div class="knowledge-base-card-top">
          <div>
            <h3>${escapeHtml(base.name)}</h3>
            ${identityParts.length ? `<p>${escapeHtml(identityParts.join(' / '))}</p>` : ''}
          </div>
          <span class="filter-chip ${base.is_active ? 'is-active' : ''}">${statusLabel}</span>
        </div>
        <div class="knowledge-base-card-stats">
          <span>文档 ${base.document_count}</span>
          <span>文件夹 ${base.folder_count}</span>
          <span>标签 ${base.tag_count}</span>
        </div>
        <div class="knowledge-base-card-meta">最近索引：${formatDate(base.last_indexed_at)}</div>
        <div class="knowledge-base-card-actions">
          <button class="secondary-btn fit-btn" type="button" data-base-action="open" data-base-id="${base.id}">进入详情</button>
          <button class="danger-btn fit-btn" type="button" data-base-action="delete" data-base-id="${base.id}">删除知识库</button>
        </div>
      </article>
    `;
  });

  el.knowledgeBaseList.innerHTML = `
    <article class="knowledge-base-card knowledge-base-card--create" data-base-action="create">
      <div class="knowledge-create-mark">+</div>
      <h3>创建知识库</h3>
      <p>沉淀品牌资料、案例与结构化文档。</p>
      <button class="secondary-btn fit-btn" type="button" data-base-action="create">开始创建</button>
    </article>
    ${cards.join('') || '<div class="empty-state empty-state--large">当前还没有知识库，先创建一个本地知识库。</div>'}
  `;
}

async function renderKnowledgeRouteState(baseId) {
  if (baseId && getTreeBase(baseId)) {
    await loadKnowledgeBaseDetail(baseId);
    return;
  }
  state.currentKnowledgeBaseId = '';
  state.currentKnowledgeBaseDetail = null;
  el.knowledgeListView.hidden = false;
  el.knowledgeDetailView.hidden = true;
  renderKnowledgeListFilters();
  renderKnowledgeBaseList();
}

async function loadKnowledgeBaseDetail(baseId) {
  const detail = await request(`/knowledge-bases/${baseId}`);
  state.currentKnowledgeBaseId = baseId;
  state.currentKnowledgeBaseDetail = detail;
  el.knowledgeListView.hidden = true;
  el.knowledgeDetailView.hidden = false;
  renderKnowledgeDetail();
}

function renderKnowledgeDetail() {
  const detail = state.currentKnowledgeBaseDetail;
  if (!detail) return;
  const base = detail.knowledge_base;
  el.knowledgeActiveTitle.textContent = base.name;
  const identityParts = [base.brand_name, base.product_name].filter(Boolean);
  const metaParts = [
    identityParts.length ? identityParts.join(' / ') : '',
    `${detail.documents.length} 个文件`,
    `${detail.folders.length} 个文件夹`,
    `${detail.tags.length} 个标签`,
    `最近索引 ${formatDate(base.last_indexed_at)}`,
  ].filter(Boolean);
  el.knowledgeActiveMeta.textContent = metaParts.join(' · ');
  el.knowledgeToggleBtn.textContent = base.is_active ? '停用知识库' : '启用知识库';

  if (el.knowledgeDocSearch) el.knowledgeDocSearch.value = state.knowledgeDetailFilters.keyword;
  renderKnowledgeDetailFilters();
  renderKnowledgeFolderTree();
  renderKnowledgeTagList();
  renderKnowledgeDocumentCards();
}

function renderKnowledgeDetailFilters() {
  const detail = state.currentKnowledgeBaseDetail;
  if (!detail) return;
  const folderOptions = ['<option value="">全部文件夹</option>', '<option value="__unfiled__">未归档</option>']
    .concat(detail.folders.map((folder) => `<option value="${folder.id}">${escapeHtml(folder.name)}</option>`));
  const tagOptions = ['<option value="">全部标签</option>']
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

  el.knowledgeFolderParent.innerHTML = ['<option value="">根目录</option>']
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
    el.knowledgeDocumentList.innerHTML = '<div class="empty-state">当前筛选条件下没有文件。</div>';
    return;
  }

  el.knowledgeDocumentList.innerHTML = documents.map((document) => {
    const folderOptions = ['<option value="">未归档</option>']
      .concat(detail.folders.map((folder) => `<option value="${folder.id}" ${folder.id === document.folder_id ? 'selected' : ''}>${escapeHtml(folder.name)}</option>`));
    const tagButtons = (detail.tags || []).map((tag) => {
      const active = (document.tags || []).some((item) => item.id === tag.id);
      return `<button class="doc-tag-chip ${active ? 'is-active' : ''}" type="button" data-tag-id="${tag.id}">${escapeHtml(tag.name)}</button>`;
    }).join('');

    return `
      <article class="doc-card" data-doc-id="${document.id}">
        <div class="doc-card-head">
          <div>
            <div class="doc-card-title">${escapeHtml(document.source_label)}</div>
            <div class="doc-card-meta">${escapeHtml(document.source_type)} · ${escapeHtml(document.folder_name || '未归档')} · ${document.chunk_count} 个 chunk</div>
          </div>
          <label class="doc-active-toggle">
            <input class="doc-active-checkbox" type="checkbox" ${document.is_active ? 'checked' : ''} />
            <span>${document.is_active ? '已启用' : '已停用'}</span>
          </label>
        </div>
        <div class="doc-card-tools">
          <label>
            <span class="field-label">移动到文件夹</span>
            <select class="text-input text-select doc-folder-select">${folderOptions.join('')}</select>
          </label>
          <div>
            <div class="field-label">标签</div>
            <div class="filter-chip-row doc-tag-group">${tagButtons || '<span class="muted-inline">当前没有标签</span>'}</div>
          </div>
        </div>
        <div class="doc-card-foot">
          <span class="doc-card-footnote">创建于 ${formatDate(document.created_at)}</span>
          <button class="secondary-btn fit-btn doc-save-btn" type="button">保存设置</button>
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
    return '<div class="empty-state">当前还没有文件夹。</div>';
  }
  return nodes.map((node) => `
    <div class="folder-tree-item">
      <div class="folder-tree-row">
        <span>${escapeHtml(node.name)}</span>
        <div class="folder-tree-actions">
          <button type="button" class="text-btn text-btn--inline" data-folder-action="rename" data-folder-id="${node.id}">重命名</button>
          <button type="button" class="text-btn text-btn--inline danger-inline" data-folder-action="delete" data-folder-id="${node.id}">删除</button>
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
    : '<div class="empty-state">当前还没有标签。</div>';
}

async function handleKnowledgeBaseCreate(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const name = form.elements.name.value.trim();
  if (!name) {
    showToast('\u8bf7\u8f93\u5165\u77e5\u8bc6\u5e93\u540d\u79f0\u3002', true);
    el.knowledgeBaseNameInput?.focus();
    return;
  }

  const submitButton = document.getElementById('knowledge-create-submit');
  if (submitButton?.disabled) return;

  try {
    if (submitButton) {
      submitButton.disabled = true;
      submitButton.textContent = '\u521b\u5efa\u4e2d...';
    }
    const response = await request('/knowledge-bases', {
      method: 'POST',
      json: { name },
    });
    await refreshKnowledgeTree();
    toggleKnowledgeCreatePanel(false);
    navigate('knowledge', { base: response.knowledge_base.id });
    showToast('\u77e5\u8bc6\u5e93\u5df2\u521b\u5efa\u3002');
  } catch (error) {
    if (state.currentReport) {
      el.chatList.innerHTML = `<div class="empty-state">\u8ffd\u95ee\u4f18\u5316\u5931\u8d25\uff1a${escapeHtml(error.message || '\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002')}</div>`;
    }
    showToast(error.message, true);
  } finally {
    if (submitButton) {
      submitButton.disabled = false;
      submitButton.textContent = t('knowledgeCreateBtn');
    }
  }
}

function handleKnowledgeListFilterChange() {
  state.knowledgeListFilters.keyword = el.knowledgeListSearch.value.trim();
  state.knowledgeListFilters.status = el.knowledgeListStatus.value;
  state.knowledgeListFilters.tagId = el.knowledgeListTag.value;
  renderKnowledgeBaseList();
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
    void loadKnowledgeBaseDetail(baseId);
    navigate('knowledge', { base: baseId });
    return;
  }
  if (action === 'delete' && baseId) {
    if (!window.confirm('删除知识库会移除该库的文件、文件夹、标签和索引，且无法恢复，确认继续吗？')) {
      return;
    }
    void deleteKnowledgeBase(baseId);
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
    showToast('知识库已删除。');
  } catch (error) {
    if (state.currentReport) {
      el.chatList.innerHTML = `<div class="empty-state">\u8ffd\u95ee\u4f18\u5316\u5931\u8d25\uff1a${escapeHtml(error.message || '\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002')}</div>`;
    }
    showToast(error.message, true);
  }
}

function handleKnowledgeBackToList() {
  state.currentKnowledgeBaseId = '';
  state.currentKnowledgeBaseDetail = null;
  el.knowledgeListView.hidden = false;
  el.knowledgeDetailView.hidden = true;
  renderKnowledgeListFilters();
  renderKnowledgeBaseList();
  navigate('knowledge');
}

async function handleKnowledgeDelete() {
  if (!state.currentKnowledgeBaseId) return;
  if (!window.confirm('删除知识库会移除该库的全部文件、文件夹、标签和索引，且无法恢复，确认继续吗？')) {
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
    await loadKnowledgeBaseDetail(state.currentKnowledgeBaseId);
    showToast(nextState ? '知识库已启用。' : '知识库已停用。');
  } catch (error) {
    if (state.currentReport) {
      el.chatList.innerHTML = `<div class="empty-state">\u8ffd\u95ee\u4f18\u5316\u5931\u8d25\uff1a${escapeHtml(error.message || '\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002')}</div>`;
    }
    showToast(error.message, true);
  }
}

async function handleKnowledgeReindex() {
  if (!state.currentKnowledgeBaseId) return;
  try {
    const result = await request(`/knowledge-bases/${state.currentKnowledgeBaseId}/reindex`, { method: 'POST' });
    await refreshKnowledgeTree();
    await loadKnowledgeBaseDetail(state.currentKnowledgeBaseId);
    showToast(`重建完成，共写入 ${result.chunk_count} 个 chunk。`);
  } catch (error) {
    if (state.currentReport) {
      el.chatList.innerHTML = `<div class="empty-state">\u8ffd\u95ee\u4f18\u5316\u5931\u8d25\uff1a${escapeHtml(error.message || '\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002')}</div>`;
    }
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
    await loadKnowledgeBaseDetail(state.currentKnowledgeBaseId);
    showToast('文件已上传并写入知识库。');
  } catch (error) {
    if (state.currentReport) {
      el.chatList.innerHTML = `<div class="empty-state">\u8ffd\u95ee\u4f18\u5316\u5931\u8d25\uff1a${escapeHtml(error.message || '\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002')}</div>`;
    }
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
    await loadKnowledgeBaseDetail(state.currentKnowledgeBaseId);
    showToast('文件夹已创建。');
  } catch (error) {
    if (state.currentReport) {
      el.chatList.innerHTML = `<div class="empty-state">\u8ffd\u95ee\u4f18\u5316\u5931\u8d25\uff1a${escapeHtml(error.message || '\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002')}</div>`;
    }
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
      if (!window.confirm('只允许删除空文件夹，确认继续吗？')) return;
      await request(`/knowledge-folders/${folderId}`, { method: 'DELETE' });
      showToast('文件夹已删除。');
    }
    await refreshKnowledgeTree();
    await loadKnowledgeBaseDetail(state.currentKnowledgeBaseId);
  } catch (error) {
    if (state.currentReport) {
      el.chatList.innerHTML = `<div class="empty-state">\u8ffd\u95ee\u4f18\u5316\u5931\u8d25\uff1a${escapeHtml(error.message || '\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002')}</div>`;
    }
    showToast(error.message, true);
  }
}

async function handleTagCreate(event) {
  event.preventDefault();
  if (!state.currentKnowledgeBaseId) return;
  const form = event.currentTarget;
  try {
    await request(`/knowledge-bases/${state.currentKnowledgeBaseId}/tags`, {
      method: 'POST',
      json: { name: form.elements.name.value.trim() },
    });
    form.reset();
    await refreshKnowledgeTree();
    await loadKnowledgeBaseDetail(state.currentKnowledgeBaseId);
    showToast('标签已创建。');
  } catch (error) {
    if (state.currentReport) {
      el.chatList.innerHTML = `<div class="empty-state">\u8ffd\u95ee\u4f18\u5316\u5931\u8d25\uff1a${escapeHtml(error.message || '\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002')}</div>`;
    }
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
      ? items.map((item) => `
          <article class="preview-hit">
            <div class="doc-card-title">${escapeHtml(item.source_label)}</div>
            <p>${escapeHtml(item.text)}</p>
            <div class="doc-card-footnote">相关度 ${Number(item.score || 0).toFixed(3)}</div>
          </article>
        `).join('')
      : '<div class="empty-state">当前查询暂无命中结果。</div>';
  } catch (error) {
    if (state.currentReport) {
      el.chatList.innerHTML = `<div class="empty-state">\u8ffd\u95ee\u4f18\u5316\u5931\u8d25\uff1a${escapeHtml(error.message || '\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002')}</div>`;
    }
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
    await loadKnowledgeBaseDetail(state.currentKnowledgeBaseId);
    showToast('文档设置已保存。');
  } catch (error) {
    if (state.currentReport) {
      el.chatList.innerHTML = `<div class="empty-state">\u8ffd\u95ee\u4f18\u5316\u5931\u8d25\uff1a${escapeHtml(error.message || '\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002')}</div>`;
    }
    showToast(error.message, true);
  }
}

function renderCampaignFilters() {
  const activeBases = state.knowledgeTree.filter((item) => item.knowledge_base.is_active);
  state.campaignFilters.baseIds = state.campaignFilters.baseIds.filter((baseId) => activeBases.some((item) => item.knowledge_base.id === baseId));

  el.campaignBaseFilters.innerHTML = activeBases.length
    ? activeBases.map((item) => {
        const active = state.campaignFilters.baseIds.includes(item.knowledge_base.id);
        return `<button class="filter-chip ${active ? 'is-active' : ''}" type="button" data-base-id="${item.knowledge_base.id}">${escapeHtml(item.knowledge_base.name)}</button>`;
      }).join('')
    : '<div class="empty-state">当前没有可用知识库。</div>';

  const docs = getAllDocumentsFromTree().filter((item) => item.base_is_active && (!state.campaignFilters.baseIds.length || state.campaignFilters.baseIds.includes(item.knowledge_base_id)));
  const folders = dedupe(docs.filter((item) => item.folder_id).map((item) => JSON.stringify({ id: item.folder_id, name: item.folder_name }))).map((item) => JSON.parse(item));
  el.campaignFolderFilter.innerHTML = ['<option value="">全部文件夹</option>', '<option value="__unfiled__">未归档</option>']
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
    : '<div class="empty-state">当前筛选范围下没有标签。</div>';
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
    el.campaignSelectedSummary.textContent = '未启用知识库增强。';
    return;
  }
  const selected = getSelectedDocuments();
  if (!selected.length) {
    el.campaignSelectedSummary.textContent = '已启用知识库增强，但尚未选择文件。';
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
    : '<div class="empty-state">当前还没有选择文件。</div>';
}

function renderCampaignDocResults() {
  const selectedSet = new Set(state.campaignPickerDraftIds);
  if (!state.campaignDocs.length) {
    el.campaignDocResults.innerHTML = '<div class="empty-state empty-state--large">当前筛选条件下没有可用文件。</div>';
    return;
  }
  el.campaignDocResults.innerHTML = state.campaignDocs.map((document) => {
    const active = selectedSet.has(document.id);
    return `
      <article class="doc-card doc-card--picker">
        <div class="doc-card-head">
          <div>
            <div class="doc-card-title">${escapeHtml(document.source_label)}</div>
            <div class="doc-card-meta">${escapeHtml(document.knowledge_base_name)} · ${escapeHtml(document.folder_name || '未归档')} · ${document.chunk_count} 个 chunk</div>
          </div>
          <button class="secondary-btn fit-btn select-doc-btn ${active ? 'is-active' : ''}" type="button" data-doc-id="${document.id}">${active ? '已选择' : '选择'}</button>
        </div>
        <p class="doc-card-footnote">${escapeHtml(document.brand_name || '')} ${document.product_name ? `/ ${escapeHtml(document.product_name)}` : ''}</p>
        <div class="filter-chip-row">${(document.tags || []).map((tag) => `<span class="filter-chip">${escapeHtml(tag.name)}</span>`).join('')}</div>
      </article>
    `;
  }).join('');
}

async function refreshCampaignDocumentSearch() {
  state.campaignFilters.keyword = el.campaignDocSearch.value.trim();
  state.campaignDocs = searchCampaignDocuments();
  renderCampaignDocResults();
  renderCampaignPickerSelectedSummary();
}

function openKnowledgePicker() {
  if (!state.useKnowledgeEnhancement) {
    showToast('请先开启知识库增强。', true);
    return;
  }
  if (!state.knowledgeTree.filter((item) => item.knowledge_base.is_active).length) {
    showToast('当前没有可用知识库，请先创建知识库并上传文件。', true);
    navigate('knowledge');
    return;
  }
  state.campaignPickerDraftIds = [...state.selectedDocumentIds];
  state.campaignPickerOpen = true;
  el.campaignPickerModal.hidden = false;
  syncModalBodyState();
  renderCampaignFilters();
  void refreshCampaignDocumentSearch();
}

function closeKnowledgePicker(shouldCommit) {
  if (shouldCommit) {
    state.selectedDocumentIds = dedupe([...state.campaignPickerDraftIds]);
    renderCampaignSelectedSummary();
  }
  state.campaignPickerOpen = false;
  el.campaignPickerModal.hidden = true;
  syncModalBodyState();
}

function clearSelectedDocuments() {
  state.selectedDocumentIds = [];
  state.campaignPickerDraftIds = [];
  renderCampaignSelectedSummary();
  renderCampaignPickerSelectedSummary();
  renderCampaignDocResults();
}

function handleCampaignKnowledgeToggle() {
  state.useKnowledgeEnhancement = Boolean(el.campaignKnowledgeToggle.checked);
  if (!state.useKnowledgeEnhancement) {
    state.selectedDocumentIds = [];
    state.campaignPickerDraftIds = [];
    closeKnowledgePicker(false);
    renderCampaignSelectedSummary();
    return;
  }
  renderCampaignSelectedSummary();
  openKnowledgePicker();
}

function handleCampaignBaseClick(event) {
  const button = event.target.closest('[data-base-id]');
  if (!button) return;
  const baseId = button.dataset.baseId;
  state.campaignFilters.baseIds = state.campaignFilters.baseIds.includes(baseId)
    ? state.campaignFilters.baseIds.filter((item) => item !== baseId)
    : dedupe([...state.campaignFilters.baseIds, baseId]);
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
    if (state.currentReport) {
      el.chatList.innerHTML = `<div class="empty-state">\u8ffd\u95ee\u4f18\u5316\u5931\u8d25\uff1a${escapeHtml(error.message || '\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002')}</div>`;
    }
    showToast(error.message, true);
  } finally {
    el.generateBtn.disabled = false;
    el.generateBtn.textContent = t('generateBtn');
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

function renderTaskState(task = state.currentTask) {
  if (!task) {
    el.taskProgressValue.textContent = '0%';
    el.taskStageLine.textContent = '等待创建任务。';
    el.taskProgressBar.style.width = '0%';
    el.taskErrorBox.textContent = '暂无错误提示。';
    return;
  }
  el.taskProgressValue.textContent = `${task.progress || 0}%`;
  el.taskStageLine.textContent = STAGE_MAP[task.current_stage] || task.current_stage || '处理中';
  el.taskProgressBar.style.width = `${task.progress || 0}%`;
  el.taskErrorBox.textContent = task.error_message || '暂无错误提示。';
}

function renderOverviewMetrics() {
  el.overviewBaseCount.textContent = String(state.knowledgeTree.length);
  el.overviewDocCount.textContent = String(getAllDocumentsFromTree().length);
  el.overviewReportCount.textContent = String(state.historyItems.length);
  el.overviewFeedbackCount.textContent = String(sumFeedback(state.currentFeedback.summary));
}

function renderOverviewReportCard() {
  if (!state.currentReport) {
    el.reportTitleBox.textContent = '暂未加载报告。';
    el.reportSummaryBox.textContent = '生成任务完成后可在此查看报告摘要。';
    return;
  }
  el.reportTitleBox.textContent = state.currentReport.title;
  el.reportSummaryBox.textContent = state.currentReport.payload?.summary || '暂无摘要。';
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
  el.historyList.innerHTML = state.historyItems.map((item) => `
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
  `).join('');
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
    navigate('followup', reportId ? { report: reportId } : {});
    return;
  }
  if (action === 'delete') {
    if (!window.confirm('删除后将清空这条方案链路对应的报告、任务和活动数据，确认继续吗？')) {
      return;
    }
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
  state.reportCardsPage = 1;
  await refreshFeedback(reportId);
  renderReport(report);
  renderOverviewReportCard();
  renderFollowupSelect();
  renderFollowupSummary();
  renderOverviewMetrics();
  if (options.navigateTo !== false) {
    const activeTab = state.currentRoute.page === 'report' ? getActiveReportTab() : 'overview';
    el.reportTabButtons.forEach((button) => {
      const tab = button.dataset.reportTab || 'overview';
      const labels = { overview: '\u6982\u89c8', cards: '\u7b14\u8bb0\u5361', evidence: '\u8bc1\u636e', feedback: '\u53cd\u9988' };
      button.textContent = labels[tab] || button.textContent;
    });
    navigate('report', { report: reportId, tab: activeTab });
  }
}

function handleReportCardPagerClick(event) {
  if (!state.currentReport) return;
  const pageButton = event.target.closest('[data-note-page]');
  const navButton = event.target.closest('[data-note-page-nav]');
  if (!pageButton && !navButton) return;
  const totalCards = (state.currentReport.payload?.note_cards || []).length;
  const totalPages = Math.max(1, Math.ceil(totalCards / REPORT_CARDS_PER_PAGE));
  if (pageButton) {
    const nextPage = Number(pageButton.dataset.notePage || 1);
    if (!Number.isFinite(nextPage)) return;
    state.reportCardsPage = Math.min(Math.max(nextPage, 1), totalPages);
  } else if (navButton?.dataset.notePageNav === 'prev') {
    state.reportCardsPage = Math.max(1, (state.reportCardsPage || 1) - 1);
  } else if (navButton?.dataset.notePageNav === 'next') {
    state.reportCardsPage = Math.min(totalPages, (state.reportCardsPage || 1) + 1);
  }
  renderReport(state.currentReport);
  renderReportTabState();
}

async function refreshFeedback(reportId) {
  if (!reportId) {
    state.currentFeedback = { items: [], summary: {} };
    return;
  }
  state.currentFeedback = await request(`/reports/${reportId}/feedback`);
}

async function handleFeedbackSubmit(event) {
  event?.preventDefault?.();
  const form = event?.target?.closest?.('form');
  if (!form) return;
  if (!state.currentReportId) {
    showToast('\u8bf7\u5148\u52a0\u8f7d\u4e00\u4efd\u62a5\u544a\u3002', true);
    return;
  }
  const formData = new FormData(form);
  const rawTarget = String(formData.get('target') || 'report::report');
  const [targetType, targetKey] = rawTarget.includes('::') ? rawTarget.split('::') : ['report', rawTarget];
  const rating = String(formData.get('rating') || 'useful');
  const comment = String(formData.get('comment') || '').trim();
  try {
    const response = await request(`/reports/${state.currentReportId}/feedback`, {
      method: 'POST',
      json: {
        target_type: targetType || 'report',
        target_key: targetKey || 'report',
        rating,
        comment: comment || null,
        version_id: null,
      },
    });
    state.currentFeedback = response;
    renderOverviewMetrics();
    if (state.currentReport) {
      renderReport(state.currentReport);
    }
    showToast('\u53cd\u9988\u5df2\u63d0\u4ea4\u3002');
    form.reset();
  } catch (error) {
    showToast(error?.message || '\u63d0\u4ea4\u53cd\u9988\u5931\u8d25', true);
  }
}

window.__demoHandleFeedbackSubmit = handleFeedbackSubmit;

function renderListSection(title, items) {
  return `
    <article class="section-block">
      <h3>${escapeHtml(title)}</h3>
      ${items.length ? `<ul>${items.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>` : '<div class="empty-state">暂无内容。</div>'}
    </article>
  `;
}

function renderScheduleSection(items) {
  return `
    <article class="section-block">
      <h3>发布时间建议</h3>
      ${items.length ? items.map((item) => `
        <div class="key-line">
          <div class="key-line-title">${escapeHtml(item.phase || '--')}</div>
          <div>${escapeHtml(item.timing || '--')} · ${escapeHtml(item.focus || '--')}</div>
        </div>
      `).join('') : '<div class="empty-state">暂无发布时间建议。</div>'}
    </article>
  `;
}

function renderCitationList(items, title = '引用证据') {
  if (!items.length) return '';
  return `
    <details class="citation-group">
      <summary class="citation-summary">${escapeHtml(title)}（${items.length}）</summary>
      <div class="citation-list">
        ${items.map((item) => `
          <div class="citation-item">
            <strong>${escapeHtml(item.source_label || item.source_type || '资料片段')}</strong>
            <p>${escapeHtml(item.snippet || '')}</p>
          </div>
        `).join('')}
      </div>
    </details>
  `;
}

function formatScoreBreakdownLabel(key) {
  const map = {
    model_score: '模型基础分',
    relevance: '相关性',
    grounding: '证据落地度',
    execution: '执行性',
    title_hook: '标题与钩子',
    conversion: '转化性',
    compliance: '合规性',
    penalties: '扣分项',
    final_score: '最终分',
    reasons: '评分说明',
    brand_name: '品牌名',
    product_name: '产品名',
    core_selling_points: '核心卖点',
    target_audience: '目标人群',
    price_band: '价格带',
    competitors: '竞品信息',
    marketing_goal: '营销目标',
    notes: '补充说明',
  };
  return map[key] || key;
}

function formatScoreValue(value) {
  const num = Number(value || 0);
  if (!Number.isFinite(num)) return '0';
  return Number.isInteger(num) ? String(num) : num.toFixed(1).replace(/\.0$/, '');
}

function getScoreDimensionBlueprints() {
  return [
    { key: 'relevance', label: '\u76f8\u5173\u6027', description: '\u662f\u5426\u7d27\u6263\u76ee\u6807\u4eba\u7fa4\u3001\u5356\u70b9\u548c\u573a\u666f\uff0c\u50cf\u5728\u89e3\u51b3\u771f\u5b9e\u95ee\u9898\u3002', max: 25 },
    { key: 'grounding', label: '\u8bc1\u636e\u843d\u5730\u5ea6', description: '\u662f\u5426\u771f\u6b63\u7528\u5230\u4e86\u77e5\u8bc6\u5e93\u548c\u68c0\u7d22\u8bc1\u636e\uff0c\u800c\u4e0d\u662f\u51ed\u7a7a\u53d1\u6325\u3002', max: 20 },
    { key: 'execution', label: '\u6267\u884c\u6027', description: '\u7ed3\u6784\u662f\u5426\u5b8c\u6574\uff0c\u80fd\u5426\u76f4\u63a5\u62c6\u6210\u7b14\u8bb0\u3001\u53e3\u64ad\u6216\u53d1\u5e03\u52a8\u4f5c\u3002', max: 20 },
    { key: 'title_hook', label: '\u6807\u9898\u4e0e\u94a9\u5b50', description: '\u6807\u9898\u662f\u5426\u6709\u70b9\u51fb\u52a8\u673a\uff0c\u5f00\u5934\u662f\u5426\u80fd\u5feb\u901f\u6293\u4f4f\u7528\u6237\u3002', max: 15 },
    { key: 'conversion', label: '\u8f6c\u5316\u6027', description: '\u662f\u5426\u6709\u6e05\u6670\u7684\u6536\u85cf\u3001\u8bc4\u8bba\u3001\u641c\u7d22\u6216\u79c1\u4fe1\u52a8\u4f5c\u5f15\u5bfc\u3002', max: 10 },
    { key: 'compliance', label: '\u5408\u89c4\u6027', description: '\u8868\u8fbe\u662f\u5426\u514b\u5236\uff0c\u662f\u5426\u89c4\u907f\u7edd\u5bf9\u5316\u548c\u8fc7\u5ea6\u627f\u8bfa\u98ce\u9669\u3002', max: 10 },
  ];
}

function renderBestNote(note) {
  if (!note) {
    return '<article class="primary-showcase primary-showcase--empty"><div class="section-tag">\u6700\u4f73\u5185\u5bb9</div><h3>\u6682\u65e0\u6700\u4f73\u7b14\u8bb0\u5361</h3><p>\u5f53\u524d\u62a5\u544a\u8fd8\u6ca1\u6709\u53ef\u5c55\u793a\u7684\u6700\u4f73\u5185\u5bb9\uff0c\u8bf7\u5148\u751f\u6210\u6216\u5207\u6362\u62a5\u544a\u3002</p></article>';
  }
  return `
    <article class="primary-showcase primary-showcase--hero">
      <div class="section-tag">\u6700\u4f73\u7b14\u8bb0\u5361</div>
      <h3>${escapeHtml(note.title)}</h3>
      <p>${escapeHtml(note.hook || '')}</p>
      ${(note.outline || []).length ? `<ul>${note.outline.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>` : '<div class="empty-state">\u6682\u65e0\u7ed3\u6784\u5316\u63d0\u7eb2\u3002</div>'}
      <div class="key-line-list">
        <div class="key-line"><div class="key-line-title">\u884c\u52a8\u5f15\u5bfc</div><div>${escapeHtml(note.call_to_action || '--')}</div></div>
      </div>
      ${renderNoteScoreSection(note)}
      ${renderCitationList(note.citations || [], '\u672c\u5361\u7247\u5f15\u7528\u8bc1\u636e')}
    </article>
  `;
}

function renderTitleCandidates(payload) {
  const titles = (payload.title_candidates || []).slice(0, 6);
  return `
    <article class="section-block section-block--dense">
      <h3>\u6807\u9898\u5019\u9009</h3>
      ${titles.length ? `<ul>${titles.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>` : '<div class="empty-state">\u6682\u65e0\u6807\u9898\u5019\u9009\u3002</div>'}
    </article>
  `;
}

function renderAngleSection(payload) {
  const items = payload.content_angles || [];
  return `
    <article class="section-block section-block--dense">
      <h3>\u5207\u5165\u89d2\u5ea6</h3>
      ${items.length ? items.map((item) => `
        <div class="key-line">
          <div class="key-line-title">${escapeHtml(item.angle || '--')}</div>
          <div>${escapeHtml(item.rationale || '--')}</div>
        </div>
      `).join('') : '<div class="empty-state">\u6682\u65e0\u5207\u5165\u89d2\u5ea6\u3002</div>'}
    </article>
  `;
}

function renderOverviewSupport(payload) {
  return [
    renderListSection('\u4eba\u7fa4\u6d1e\u5bdf', payload.audience_insights || []),
    renderScheduleSection(payload.schedule_suggestions || []),
    renderListSection('\u98ce\u9669\u63d0\u793a', payload.risk_notes || []),
  ].join('');
}

function getNoteScoreDimensions(note) {
  const breakdown = note.score_breakdown || {};
  return getScoreDimensionBlueprints().map((item) => ({
    ...item,
    score: Number(breakdown[item.key] || 0),
  }));
}

function renderNoteScoreSection(note) {
  const breakdown = note.score_breakdown || {};
  const dimensions = getNoteScoreDimensions(note);
  const reasons = Array.isArray(breakdown.reasons)
    ? breakdown.reasons
    : String(breakdown.reasons || '').trim()
      ? [String(breakdown.reasons).trim()]
      : [];
  if (!dimensions.some((item) => item.score)) return '';
  return `
    <section class="note-score-card score-radar-card score-radar-card--compact">
      <div class="score-radar-head">
        <div>
          <h4>\u7ef4\u5ea6\u8bc4\u5206</h4>
          <p class="section-note">\u7528\u96f7\u8fbe\u56fe\u5448\u73b0\u5f53\u524d\u7b14\u8bb0\u5361\u5728\u76f8\u5173\u6027\u3001\u8bc1\u636e\u3001\u6267\u884c\u4e0e\u8f6c\u5316\u4e0a\u7684\u8868\u73b0\u3002</p>
        </div>
        <div class="score-radar-total score-radar-total--compact">
          <span>\u6700\u7ec8\u5206</span>
          <strong>${formatScoreValue(breakdown.final_score ?? note.score ?? 0)}</strong>
          <small>\u6a21\u578b\u57fa\u7840\u5206 ${formatScoreValue(breakdown.model_score || note.score || 0)} \u00b7 \u6263\u5206\u9879 ${formatScoreValue(breakdown.penalties || 0)}</small>
        </div>
      </div>
      <div class="score-radar-layout score-radar-layout--compact">
        <div class="score-radar-figure">${buildRadarSvg(dimensions)}</div>
        <div class="score-radar-explain score-radar-explain--compact">
          ${dimensions.map((dimension) => `
            <article class="score-dimension-card score-dimension-card--compact">
              <div class="score-dimension-head">
                <h4>${dimension.label}</h4>
                <span>${formatScoreValue(dimension.score)} / ${dimension.max}</span>
              </div>
              <p>${dimension.description}</p>
            </article>
          `).join('')}
        </div>
      </div>
      <div class="note-score-meta key-line-list note-score-meta-grid">
        <div class="key-line"><div class="key-line-title">\u6a21\u578b\u57fa\u7840\u5206</div><div>${formatScoreValue(breakdown.model_score || note.score || 0)}</div></div>
        <div class="key-line"><div class="key-line-title">\u6263\u5206\u9879</div><div>${formatScoreValue(breakdown.penalties || 0)}</div></div>
      </div>
      ${reasons.length ? `<div class="score-radar-reasons"><h4>\u8bc4\u5206\u8bf4\u660e</h4><ul>${reasons.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul></div>` : ''}
    </section>
  `;
}

function renderNoteCardMatrix(noteCards, startIndex = 0) {
  if (!noteCards.length) {
    return '<div class="empty-state">\u6682\u65e0\u7b14\u8bb0\u5361\u5185\u5bb9\u3002</div>';
  }
  return `<div class="note-card-grid note-card-grid--paged">${noteCards.map((note, index) => `
      <article class="section-block">
        <div class="section-tag">\u7b14\u8bb0\u5361 ${startIndex + index + 1}</div>
        <h3>${escapeHtml(note.title || `\u7b14\u8bb0\u5361 ${startIndex + index + 1}`)}</h3>
        <p>${escapeHtml(note.hook || '\u6682\u65e0\u5f00\u5934\u94a9\u5b50\u3002')}</p>
        ${(note.outline || []).length ? `<ul>${note.outline.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>` : '<div class="empty-state">\u6682\u65e0\u7ed3\u6784\u5316\u63d0\u7eb2\u3002</div>'}
        <div class="key-line-list">
          <div class="key-line"><div class="key-line-title">\u884c\u52a8\u5f15\u5bfc</div><div>${escapeHtml(note.call_to_action || '--')}</div></div>
        </div>
        ${renderNoteScoreSection(note)}
        ${renderCitationList(note.citations || [], '\u672c\u5361\u7247\u5f15\u7528\u8bc1\u636e')}
      </article>
    `).join('')}</div>`;
}

function renderAllNoteCards(payload) {
  const noteCards = payload.note_cards || [];
  const totalCards = noteCards.length;
  const totalPages = Math.max(1, Math.ceil(totalCards / REPORT_CARDS_PER_PAGE));
  const currentPage = Math.min(Math.max(state.reportCardsPage || 1, 1), totalPages);
  state.reportCardsPage = currentPage;
  const startIndex = (currentPage - 1) * REPORT_CARDS_PER_PAGE;
  const pageCards = noteCards.slice(startIndex, startIndex + REPORT_CARDS_PER_PAGE);
  const pageButtons = totalPages > 1
    ? Array.from({ length: totalPages }, (_, index) => {
        const page = index + 1;
        return `<button class="note-card-page-btn ${page === currentPage ? 'is-active' : ''}" type="button" data-note-page="${page}">${page}</button>`;
      }).join('')
    : '';
  return `
    <article class="section-block section-block--full">
      <div class="note-card-pager-head">
        <div>
          <h3>\u5168\u90e8\u7b14\u8bb0\u5361</h3>
          <p class="section-note">\u5171 ${totalCards} \u5f20\u7b14\u8bb0\u5361\uff0c\u5f53\u524d\u7b2c ${currentPage} / ${totalPages} \u9875\uff0c\u6bcf\u9875\u663e\u793a 1 \u5f20\u3002</p>
        </div>
        ${totalPages > 1 ? `
          <div class="note-card-pager-controls">
            <button class="secondary-btn fit-btn" type="button" data-note-page-nav="prev" ${currentPage === 1 ? 'disabled' : ''}>\u4e0a\u4e00\u5f20</button>
            <div class="note-card-page-list">${pageButtons}</div>
            <button class="secondary-btn fit-btn" type="button" data-note-page-nav="next" ${currentPage === totalPages ? 'disabled' : ''}>\u4e0a\u4e00\u5f20</button>
          </div>
        ` : ''}
      </div>
      ${renderNoteCardMatrix(pageCards, startIndex)}
    </article>
  `;
}

function renderFeedbackHistorySection(report) {
  const messages = (report.chat_messages || []).filter((item) => {
    const content = String(item.content || '').trim();
    return content && !/[?\uff1f]{3,}/.test(content);
  });
  return `
    <article class="section-block">
      <h3>\u8ffd\u95ee\u8bb0\u5f55</h3>
      ${messages.length ? messages.slice(-6).reverse().map((item) => `
        <div class="feedback-record">
          <strong>${item.role === 'assistant' ? '\u7cfb\u7edf' : '\u7528\u6237'}</strong>
          <p>${escapeHtml(item.content || '')}</p>
        </div>
      `).join('') : '<div class="empty-state">\u6682\u65e0\u8ffd\u95ee\u8bb0\u5f55\u3002</div>'}
    </article>
  `;
}

function getScoreDimensions(payload) {
  const summary = payload.score_summary || {};
  return getScoreDimensionBlueprints().map((item) => ({
    ...item,
    score: Number(item.key === 'grounding' ? (payload.grounding_score || summary.grounding_score || 0) : (summary[`${item.key}_score`] || 0)),
  }));
}

function buildRadarSvg(dimensions) {
  const size = 280;
  const center = size / 2;
  const radius = 92;
  const levels = 4;
  const points = dimensions.map((dimension, index) => {
    const angle = (-Math.PI / 2) + (index * Math.PI * 2 / dimensions.length);
    const ratio = Math.max(0, Math.min(1, dimension.max ? dimension.score / dimension.max : 0));
    const x = center + Math.cos(angle) * radius * ratio;
    const y = center + Math.sin(angle) * radius * ratio;
    const labelX = center + Math.cos(angle) * (radius + 28);
    const labelY = center + Math.sin(angle) * (radius + 28);
    const outerX = center + Math.cos(angle) * radius;
    const outerY = center + Math.sin(angle) * radius;
    return { x, y, labelX, labelY, outerX, outerY, label: dimension.label };
  });
  const polygon = points.map((point) => `${point.x},${point.y}`).join(' ');
  const grids = Array.from({ length: levels }, (_, idx) => {
    const ratio = (idx + 1) / levels;
    const coords = dimensions.map((_, pointIndex) => {
      const angle = (-Math.PI / 2) + (pointIndex * Math.PI * 2 / dimensions.length);
      const x = center + Math.cos(angle) * radius * ratio;
      const y = center + Math.sin(angle) * radius * ratio;
      return `${x},${y}`;
    }).join(' ');
    return `<polygon points="${coords}" class="radar-grid" />`;
  }).join('');
  const axes = points.map((point) => `<line x1="${center}" y1="${center}" x2="${point.outerX}" y2="${point.outerY}" class="radar-axis" />`).join('');
  const labels = points.map((point) => `<text x="${point.labelX}" y="${point.labelY}" text-anchor="middle" dominant-baseline="middle" class="radar-label">${escapeHtml(point.label)}</text>`).join('');
  const dots = points.map((point) => `<circle cx="${point.x}" cy="${point.y}" r="4" class="radar-dot" />`).join('');
  return `
    <svg class="score-radar-svg" viewBox="0 0 ${size} ${size}" aria-label="\u8bc4\u5206\u96f7\u8fbe\u56fe" role="img">
      ${grids}
      ${axes}
      <polygon points="${polygon}" class="radar-fill" />
      <polyline points="${polygon}" class="radar-stroke" />
      ${dots}
      ${labels}
    </svg>
  `;
}

function renderScoreReasonSection(payload) {
  const summary = payload.score_summary || {};
  const dimensions = getScoreDimensions(payload);
  const reasons = Array.isArray(summary.reasoning) ? summary.reasoning : [];
  const noteBreakdowns = (payload.note_cards || []).map((item) => item.score_breakdown || {});
  const fallbackModelScore = noteBreakdowns.find((item) => Number.isFinite(Number(item.model_score)))?.model_score || 0;
  const fallbackPenalties = noteBreakdowns.find((item) => Number.isFinite(Number(item.penalties)))?.penalties || 0;
  const overallScore = Number(summary.overall_score || payload.grounding_score || 0);
  return `
    <article class="section-block score-radar-card">
      <div class="score-radar-head">
        <div>
          <h3>\u7ef4\u5ea6\u8bc4\u5206</h3>
          <p class="section-note">\u4ece\u76f8\u5173\u6027\u3001\u8bc1\u636e\u843d\u5730\u5ea6\u3001\u6267\u884c\u6027\u3001\u6807\u9898\u4e0e\u94a9\u5b50\u3001\u8f6c\u5316\u6027\u3001\u5408\u89c4\u6027\u516d\u4e2a\u7ef4\u5ea6\u770b\u8fd9\u4efd\u65b9\u6848\u3002</p>
        </div>
        <div class="score-radar-total">
          <span>\u6700\u7ec8\u5206</span>
          <strong>${Math.round(overallScore)}</strong>
          <small>\u6a21\u578b\u57fa\u7840\u5206 ${Math.round(summary.model_score || fallbackModelScore || 0)} \u00b7 \u6263\u5206\u9879 ${Number(summary.penalties || fallbackPenalties || 0).toFixed(1)}</small>
        </div>
      </div>
      <div class="score-radar-layout">
        <div class="score-radar-figure">${buildRadarSvg(dimensions)}</div>
        <div class="score-radar-explain">
          ${dimensions.map((dimension) => `
            <article class="score-dimension-card">
              <div class="score-dimension-head">
                <h4>${dimension.label}</h4>
                <span>${formatScoreValue(dimension.score)} / ${dimension.max}</span>
              </div>
              <p>${dimension.description}</p>
            </article>
          `).join('')}
        </div>
      </div>
      ${reasons.length ? `
        <div class="score-radar-reasons">
          <h4>\u8bc4\u5206\u8bf4\u660e</h4>
          <ul>${reasons.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>
        </div>
      ` : ''}
    </article>
  `;
}

function renderLowScoreSection(payload) {
  const reasons = payload.low_score_reasons || [];
  if (!reasons.length) return '';
  return renderListSection('\u9700\u8981\u7ee7\u7eed\u4f18\u5316\u7684\u5730\u65b9', reasons);
}

function renderRetrievalSection(payload) {
  const summary = payload.retrieval_summary || {};
  const assetHits = Array.isArray(summary.asset_hits) ? summary.asset_hits.join('\u3001') : '';
  const caseHits = Array.isArray(summary.case_hits) ? summary.case_hits.join('\u3001') : '';
  return `
    <article class="section-block">
      <h3>\u68c0\u7d22\u589e\u5f3a\u6458\u8981</h3>
      <div class="key-line-list">
        <div class="key-line"><div class="key-line-title">\u68c0\u7d22\u95ee\u9898</div><div>${escapeHtml(summary.query || '--')}</div></div>
        <div class="key-line"><div class="key-line-title">\u7d20\u6750\u547d\u4e2d</div><div>${escapeHtml(assetHits || '\u6682\u65e0')}</div></div>
        <div class="key-line"><div class="key-line-title">\u6848\u4f8b\u547d\u4e2d</div><div>${escapeHtml(caseHits || '\u6682\u65e0')}</div></div>
      </div>
      ${summary.context_digest?.length ? `<ul>${summary.context_digest.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>` : '<div class="empty-state">\u6682\u65e0\u68c0\u7d22\u6458\u8981\u3002</div>'}
    </article>
  `;
}

function buildEvidenceGroups(payload) {
  const groups = [];
  const evidenceBySection = payload.evidence_by_section || {};
  Object.entries(evidenceBySection).forEach(([section, items]) => {
    if (Array.isArray(items) && items.length) {
      groups.push({ title: `${section}\u5f15\u7528\u8bc1\u636e`, items });
    }
  });
  const citations = payload.citations || {};
  const sectionLabels = {
    sections: '\u6574\u4f53\u7b56\u7565\u8bc1\u636e',
    summary: '\u6458\u8981\u8bc1\u636e',
    titles: '\u6807\u9898\u8bc1\u636e',
    risk_notes: '\u98ce\u9669\u63d0\u793a\u8bc1\u636e',
  };
  Object.entries(citations).forEach(([key, items]) => {
    if (Array.isArray(items) && items.length) {
      groups.push({ title: sectionLabels[key] || `${key}\u8bc1\u636e`, items });
    }
  });
  const titleCitations = payload.title_citations || {};
  Object.entries(titleCitations).slice(0, 3).forEach(([title, items]) => {
    if (Array.isArray(items) && items.length) {
      groups.push({ title: `\u6807\u9898\u300a${title}\u300b\u5f15\u7528\u8bc1\u636e`, items });
    }
  });
  return groups;
}

function renderEvidenceSection(payload) {
  const groups = buildEvidenceGroups(payload);
  return `
    <article class="section-block">
      <h3>\u5f15\u7528\u8bc1\u636e</h3>
      ${groups.length ? groups.map((group) => renderCitationList(group.items, group.title)).join('') : '<div class="empty-state">\u5f53\u524d\u62a5\u544a\u6682\u672a\u6574\u7406\u51fa\u53ef\u5c55\u793a\u7684\u5f15\u7528\u8bc1\u636e\u3002</div>'}
    </article>
  `;
}

function renderEvidenceCollection(report, payload) {
  return [
    renderScoreReasonSection(payload),
    renderRetrievalSection(payload),
    renderEvidenceSection(payload),
    renderLowScoreSection(payload),
  ].filter(Boolean).join('');
}

function renderFeedbackSummarySection() {
  const items = state.currentFeedback.items || [];
  const summary = state.currentFeedback.summary || {};
  return `
    <article class="section-block">
      <h3>\u53cd\u9988\u6c47\u603b</h3>
      <div class="filter-chip-row">
        ${RATING_OPTIONS.map((option) => `<span class="feedback-chip ${option.value === 'useful' ? 'is-strong' : ''}">${option.label} ${summary[option.value] || 0}</span>`).join('')}
      </div>
      ${items.length ? items.slice(0, 4).map((item) => `<div class="feedback-record"><strong>${escapeHtml(item.target_key)}</strong><p>${escapeHtml(item.comment || '\u5df2\u63d0\u4ea4\u53cd\u9988\u3002')}</p></div>`).join('') : '<div class="empty-state">\u6682\u65e0\u53cd\u9988\u8bb0\u5f55\u3002</div>'}
    </article>
  `;
}

function renderVersionSection(report, payload) {
  return `
    <article class="section-block">
      <h3>\u7248\u672c\u4fe1\u606f</h3>
      <div class="key-line-list">
        <div class="key-line"><div class="key-line-title">\u5f53\u524d\u7248\u672c</div><div>${payload.version || 1}</div></div>
        <div class="key-line"><div class="key-line-title">\u7248\u672c\u6570\u91cf</div><div>${report.version_count || 1}</div></div>
        <div class="key-line"><div class="key-line-title">\u751f\u6210\u65f6\u95f4</div><div>${formatDate(report.created_at)}</div></div>
      </div>
    </article>
  `;
}

function renderFeedbackCollection(report, payload) {
  return [
    renderFeedbackSummarySection(),
    renderVersionSection(report, payload),
    renderFeedbackHistorySection(report),
  ].join('');
}

function buildFeedbackTargetOptions(payload) {
  const targets = [{ value: 'report::report', label: '\u6574\u4efd\u62a5\u544a' }];
  (payload.title_candidates || []).slice(0, 6).forEach((_, index) => {
    targets.push({ value: `title_candidate::title_candidates[${index}]`, label: `\u6807\u9898 ${index + 1}` });
  });
  (payload.note_cards || []).slice(0, 4).forEach((_, index) => {
    targets.push({ value: `note_card::note_cards[${index}]`, label: `\u7b14\u8bb0\u5361 ${index + 1}` });
  });
  (payload.risk_notes || []).slice(0, 4).forEach((_, index) => {
    targets.push({ value: `risk_note::risk_notes[${index}]`, label: `\u98ce\u9669\u63d0\u793a ${index + 1}` });
  });
  return targets;
}

function renderFeedbackPanel(report, payload) {
  const targets = buildFeedbackTargetOptions(payload);
  return `
    <article class="feedback-card">
      <div class="feedback-block-title">\u63d0\u4ea4\u53cd\u9988</div>
      <p>\u5bf9\u6574\u4efd\u62a5\u544a\u3001\u6807\u9898\u3001\u7b14\u8bb0\u5361\u6216\u98ce\u9669\u63d0\u793a\u8fdb\u884c\u8bb0\u5f55\uff0c\u4fbf\u4e8e\u540e\u7eed\u7ee7\u7eed\u4f18\u5316\u3002</p>
      <form class="feedback-form">
        <label>
          <span class="field-label">\u53cd\u9988\u5bf9\u8c61</span>
          <select class="text-input text-select" name="target">
            ${targets.map((item) => `<option value="${item.value}">${escapeHtml(item.label)}</option>`).join('')}
          </select>
        </label>
        <label>
          <span class="field-label">\u53cd\u9988\u7ed3\u679c</span>
          <select class="text-input text-select" name="rating">
            ${RATING_OPTIONS.map((item) => `<option value="${item.value}">${escapeHtml(item.label)}</option>`).join('')}
          </select>
        </label>
        <label>
          <span class="field-label">\u8865\u5145\u8bf4\u660e</span>
          <textarea class="text-area compact-area" name="comment" placeholder="\u8bb0\u5f55\u4f60\u89c9\u5f97\u53ef\u7528\u3001\u592a\u6cdb\u3001\u592a\u786c\u5e7f\u6216\u8fd8\u9700\u8981\u7ee7\u7eed\u4f18\u5316\u7684\u5730\u65b9\u3002"></textarea>
        </label>
        <div class="action-row action-row--tight">
          <button class="primary-btn fit-btn" type="submit">\u63d0\u4ea4\u53cd\u9988</button>
        </div>
      </form>
    </article>
  `;
}

function stripMarkdownToText(value) {
  return String(value || '')
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/`([^`]+)`/g, '$1')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, ' ')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/^#{1,6}\s+/gm, '')
    .replace(/[>*_~|-]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function getReportHeroSummary(report, payload) {
  const candidates = [
    stripMarkdownToText(report?.summary_markdown || ''),
    String(payload?.summary || '').trim(),
    String(payload?.context_snapshot || '').trim(),
  ].filter(Boolean);
  const raw = (candidates[0] || '\u6682\u65e0\u62a5\u544a\u6458\u8981\u3002').replace(/\s+/g, ' ').trim();
  if (!raw) return '\u6682\u65e0\u62a5\u544a\u6458\u8981\u3002';
  const sentences = raw.split(/(?<=[\u3002\uff01\uff1f!?])/).map((item) => item.trim()).filter(Boolean);
  let picked = '';
  for (const sentence of sentences) {
    if ((picked + sentence).length > 280 && picked) break;
    picked += sentence;
    if (picked.length >= 220 && /[\u3002\uff01\uff1f!?]$/.test(sentence)) break;
  }
  const summary = (picked || sentences.slice(0, 3).join('') || raw).trim() || '\u6682\u65e0\u62a5\u544a\u6458\u8981\u3002';
  return raw.length > summary.length ? `${summary}\u2026` : summary;
}

function renderReport(report) {
  const isEmpty = !report;
  el.reportShell?.classList.toggle('is-empty', isEmpty);
  renderReportTabState();

  if (!report) {
    el.reportHeroTitle.textContent = '\u6682\u65e0\u62a5\u544a';
    el.reportHeroSummary.textContent = '\u751f\u6210\u4efb\u52a1\u5b8c\u6210\u540e\uff0c\u53ef\u4ee5\u5728\u8fd9\u91cc\u67e5\u770b\u65b9\u6848\u6982\u89c8\u3001\u8bc1\u636e\u4e0e\u53cd\u9988\u3002';
    el.reportScore.textContent = '0';
    el.reportVersion.textContent = '\u5c1a\u672a\u751f\u6210';
    el.reportHotspots.innerHTML = '';
    el.reportMetricAngles.textContent = '0';
    el.reportMetricTitles.textContent = '0';
    el.reportMetricNotes.textContent = '0';
    el.reportFeedbackCount.textContent = '0';
    el.reportPrimaryMain.innerHTML = '<article class="primary-showcase primary-showcase--empty"><div class="section-tag">\u6982\u89c8</div><h3>\u6682\u65e0\u53ef\u5c55\u793a\u5185\u5bb9</h3><p>\u8bf7\u5148\u751f\u6210\u4e00\u4efd\u65b9\u6848\uff0c\u7cfb\u7edf\u4f1a\u5728\u8fd9\u91cc\u5c55\u793a\u6700\u4f73\u7b14\u8bb0\u5361\u548c\u91cd\u70b9\u8f93\u51fa\u3002</p></article>';
    el.reportOverviewSide.innerHTML = '<article class="section-block"><h3>\u6982\u89c8\u8bf4\u660e</h3><div class="empty-state">\u5f53\u524d\u6ca1\u6709\u62a5\u544a\u6570\u636e\u3002</div></article>';
    el.reportCardsSections.innerHTML = '<article class="section-block"><h3>\u7b14\u8bb0\u5361</h3><div class="empty-state">\u6682\u65e0\u7b14\u8bb0\u5361\u5185\u5bb9\u3002</div></article>';
    el.reportEvidenceSections.innerHTML = '<article class="section-block"><h3>\u8bc1\u636e\u4e0e\u4f9d\u636e</h3><div class="empty-state">\u6682\u65e0\u53ef\u5c55\u793a\u8bc1\u636e\u3002</div></article>';
    el.reportFeedbackPanel.innerHTML = '<article class="feedback-card feedback-card--empty"><div class="feedback-block-title">\u53cd\u9988\u9762\u677f</div><p>\u8bf7\u5148\u52a0\u8f7d\u4e00\u4efd\u62a5\u544a\uff0c\u518d\u63d0\u4ea4\u53cd\u9988\u3002</p></article>';
    el.reportFeedbackSections.innerHTML = '<article class="section-block"><h3>\u53cd\u9988\u4e0e\u7248\u672c</h3><div class="empty-state">\u6682\u65e0\u53cd\u9988\u6216\u8ffd\u95ee\u8bb0\u5f55\u3002</div></article>';
    el.reportContextPanel.open = false;
    el.reportContextPanel.innerHTML = '<summary>\u539f\u59cb\u4e0a\u4e0b\u6587\u4e0e\u8f93\u5165\u6539\u5199</summary><div class="muted-block">\u5f53\u524d\u6ca1\u6709\u53ef\u5c55\u793a\u5185\u5bb9\u3002</div>';
    return;
  }

  const payload = report.payload || {};
  const bestNote = payload.note_cards?.[0] || null;
  const feedbackCount = sumFeedback(state.currentFeedback.summary);

  el.reportHeroTitle.textContent = report.title;
  el.reportHeroSummary.textContent = getReportHeroSummary(report, payload);
  el.reportScore.textContent = String(Math.round(payload.score_summary?.overall_score || payload.grounding_score || 0));
  el.reportVersion.textContent = `\u7248\u672c ${payload.version || 1} \u00b7 \u5171 ${report.version_count || 1} \u4e2a\u7248\u672c`;
  el.reportHotspots.innerHTML = (payload.hotspots || []).map((item) => `<span class="tag">${escapeHtml(item)}</span>`).join('');
  el.reportMetricAngles.textContent = String((payload.content_angles || []).length);
  el.reportMetricTitles.textContent = String((payload.title_candidates || []).length);
  el.reportMetricNotes.textContent = String((payload.note_cards || []).length);
  el.reportFeedbackCount.textContent = String(feedbackCount);

  el.reportPrimaryMain.innerHTML = renderBestNote(bestNote);
  el.reportOverviewSide.innerHTML = [
    renderTitleCandidates(payload),
    renderAngleSection(payload),
    renderOverviewSupport(payload),
  ].join('');
  el.reportCardsSections.innerHTML = renderAllNoteCards(payload);
  el.reportEvidenceSections.innerHTML = renderEvidenceCollection(report, payload);
  el.reportFeedbackPanel.innerHTML = renderFeedbackPanel(report, payload);
  el.reportFeedbackSections.innerHTML = renderFeedbackCollection(report, payload);

  const rewrites = Object.entries(payload.input_rewrites || {});
  el.reportContextPanel.open = false;
  el.reportContextPanel.innerHTML = `
    <summary>\u539f\u59cb\u4e0a\u4e0b\u6587\u4e0e\u8f93\u5165\u6539\u5199</summary>
    <div class="section-block">
      <h3>\u4e0a\u4e0b\u6587\u5feb\u7167</h3>
      <p>${escapeHtml(payload.context_snapshot || '\u6682\u65e0\u4e0a\u4e0b\u6587\u6458\u8981\u3002')}</p>
    </div>
    <div class="section-block">
      <h3>\u8f93\u5165\u6539\u5199</h3>
      ${rewrites.length ? rewrites.map(([key, item]) => `
        <div class="key-line">
          <div class="key-line-title">${escapeHtml(formatScoreBreakdownLabel(key))}</div>
          <div>${escapeHtml(item.rewritten || item.original || '--')}</div>
        </div>
      `).join('') : '<div class="muted-block">\u5f53\u524d\u6ca1\u6709\u989d\u5916\u8f93\u5165\u6539\u5199\u3002</div>'}
    </div>
  `;
}

function renderFollowupSelect() {
  const currentId = state.currentReportId || state.historyItems[0]?.id || '';
  el.followupReportSelect.innerHTML = ['<option value="">请选择报告</option>']
    .concat(state.historyItems.map((item) => `<option value="${item.id}">${escapeHtml(item.title)}</option>`))
    .join('');
  el.followupReportSelect.value = currentId;
}

function setFollowupStatus(message = '', isError = false) {
  if (!el.followupStatus) return;
  if (!message) {
    el.followupStatus.hidden = true;
    el.followupStatus.textContent = '';
    el.followupStatus.classList.remove('is-error');
    return;
  }
  el.followupStatus.hidden = false;
  el.followupStatus.textContent = message;
  el.followupStatus.classList.toggle('is-error', isError);
}

function markFollowupDebug(stage, detail = '', isError = false) {
  const suffix = detail ? `?${detail}` : '';
  setFollowupStatus(`\u8c03\u8bd5 \u00b7 ${BUILD_VERSION} \u00b7 ${stage}${suffix}`, isError);
}

function renderFollowupPending(prompt) {
  const safePrompt = escapeHtml(prompt || '');
  el.chatList.innerHTML = `
    <article class="chat-item chat-item--user">
      <div class="chat-role">\u7528\u6237</div>
      <div class="chat-content">${safePrompt}</div>
    </article>
    <article class="chat-item chat-item--assistant">
      <div class="chat-role">\u7cfb\u7edf</div>
      <div class="chat-content">\u6b63\u5728\u751f\u6210\u8ffd\u95ee\u7248\u672c\uff0c\u8bf7\u7a0d\u5019...</div>
    </article>
  `;
}

function renderFollowupSummary() {
  const messages = (state.currentReport?.chat_messages || []).filter((item) => !/[??]{3,}/.test(String(item.content || '')));
  if (!state.currentReport) {
    setFollowupStatus('');
    el.chatList.innerHTML = '<div class="empty-state">\u8bf7\u5148\u9009\u62e9\u4e00\u4efd\u62a5\u544a\uff0c\u518d\u8f93\u5165\u8981\u7ee7\u7eed\u4f18\u5316\u7684\u65b9\u5411\u3002</div>';
    return;
  }
  setFollowupStatus('');
  el.chatList.innerHTML = messages.length
    ? messages.map((item) => `
        <article class="chat-item chat-item--${item.role}">
          <div class="chat-role">${item.role === 'assistant' ? '\u7cfb\u7edf' : '\u7528\u6237'}</div>
          <div class="chat-content">${escapeHtml(item.content)}</div>
          <div class="doc-card-footnote">${formatDate(item.created_at)}</div>
        </article>
      `).join('')
    : '<div class="empty-state">\u5f53\u524d\u8fd8\u6ca1\u6709\u8ffd\u95ee\u8bb0\u5f55\u3002</div>';
}

async function handleFollowupSelectChange() {
  const reportId = el.followupReportSelect.value;
  if (!reportId) {
    state.currentReportId = '';
    state.currentReport = null;
    state.currentFeedback = { items: [], summary: {} };
    renderFollowupSummary();
    return;
  }
  await loadReport(reportId, { navigateTo: false });
  renderFollowupSummary();
}

function handleOpenFollowupClick(event) {
  event?.preventDefault();
  event?.stopPropagation();
  const reportId = state.currentReportId || el.followupReportSelect?.value || state.historyItems[0]?.id || '';
  markFollowupDebug('\u6253\u5f00\u8ffd\u95ee\u9875', reportId ? `reportId=${reportId}` : '\u672a\u53d6\u5230 reportId');
  navigate('followup', reportId ? { report: reportId } : {});
}

function handleFollowupButtonClick(event) {
  event?.preventDefault();
  event?.stopPropagation();
  const reportId = state.currentReportId || el.followupReportSelect?.value || '';
  const promptLength = el.followupInput?.value.trim().length || 0;
  markFollowupDebug('\u51c6\u5907\u63d0\u4ea4', `reportId=${reportId || '-'}, \u8f93\u5165\u957f\u5ea6=${promptLength}`);
  if (state.followupSubmitting) {
    markFollowupDebug('\u63d0\u4ea4\u88ab\u62e6\u622a', '\u5f53\u524d\u6b63\u5728\u751f\u6210\u4e2d', true);
    return;
  }
  void handleFollowupSubmit();
}

async function handleFollowupSubmit() {
  const prompt = el.followupInput.value.trim();
  const reportId = state.currentReportId || el.followupReportSelect.value;
  if (!reportId) {
    showToast('请先选择一份报告。', true);
    return;
  }
  if (!prompt) {
    showToast('请输入要继续优化的方向。', true);
    return;
  }
  try {
    state.followupSubmitting = true;
    el.followupBtn.disabled = true;
    el.followupBtn.textContent = '正在生成追问版本...';
    if (!state.currentReport || state.currentReportId !== reportId) {
      await loadReport(reportId, { navigateTo: false });
    }
    const response = await request(`/reports/${reportId}/chat`, {
      method: 'POST',
      json: { prompt },
    });
    markFollowupDebug('\u63d0\u4ea4\u6210\u529f', `messages=${(response.messages || []).length}`);
    if (state.currentReport) {
      state.currentReport.chat_messages = response.messages || [];
    }
    renderFollowupSummary();
    el.followupInput.value = '';
    await loadReport(reportId, { navigateTo: false });
    renderFollowupSummary();
    await refreshHistory();
    showToast('已生成新的追问版本。');
  } catch (error) {
    if (state.currentReport) {
      el.chatList.innerHTML = `<div class="empty-state">\u8ffd\u95ee\u4f18\u5316\u5931\u8d25\uff1a${escapeHtml(error.message || '\u8bf7\u7a0d\u540e\u91cd\u8bd5\u3002')}</div>`;
    }
    showToast(error.message, true);
  } finally {
    state.followupSubmitting = false;
    el.followupBtn.disabled = false;
    el.followupBtn.textContent = t('followupBtn');
  }
}


