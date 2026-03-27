import { API_BASE, DEFAULT_DEMO, QUICK_PROMPTS, RATING_OPTIONS, STAGE_MAP, TEXT, createCopyRuntime } from './demo-config.js?v=20260324i';
import { createViewState, getActivePage as getViewActivePage, getActiveReportTab as getViewActiveReportTab, getReportCardsPage, getRouteParam, hasOpenModal, isModalOpen, isPageActive, setModalOpen, setReportCardsPage, syncViewStateFromRoute } from './demo-view-state.js?v=20260324i';
import { openCampaignPickerModal, closeCampaignPickerModal } from './demo-campaign-page.js?v=20260324i';
import { createCampaignRenderer } from './demo-campaign-render.js?v=20260324i';
import { handleFollowupRoute } from './demo-followup-page.js?v=20260324i';
import { createKnowledgeRenderer } from './demo-knowledge-render.js?v=20260324i';
import { handleKnowledgeRoute, resetKnowledgeSelection, showKnowledgeDetailView, showKnowledgeListView, toggleKnowledgeCreateModal } from './demo-knowledge-page.js?v=20260324i';
import { handleReportRoute } from './demo-report-page.js?v=20260324i';
import { createReportRenderer } from './demo-report-render.js?v=20260324i';
import { DEFAULT_REPORT_TAB, navigateToRoute, readRouteState, resolveReportTab } from './demo-router.js?v=20260324i';
import { renderActivePage, renderReportTabs, syncModalBodyClass } from './demo-ui-render.js?v=20260324i';

const BUILD_VERSION = '20260324i';

const REPORT_CARDS_PER_PAGE = 1;

const state = {
  currentTaskId: '',
  currentTask: null,
  currentReportId: '',
  currentReport: null,
  currentFeedback: { items: [], summary: {}, signals: {} },
  currentKnowledgeBaseId: '',
  currentKnowledgeBaseDetail: null,
  knowledgeTree: [],
  historyItems: [],
  campaignDocs: [],
  selectedDocumentIds: [],
  campaignPickerDraftIds: [],
  useKnowledgeEnhancement: false,
  campaignFilters: { baseIds: [], folderId: '', tagIds: [], keyword: '' },
  knowledgeListFilters: { keyword: '', status: 'all', tagId: '' },
  knowledgeDetailFilters: { keyword: '', folderId: '', tagId: '' },
  view: createViewState(),
  taskPoller: null,
  toastTimer: null,
  followupSubmitting: false,
};

const { t, format } = createCopyRuntime(TEXT);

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
  taskRetryBtn: document.getElementById('task-retry-btn'),
  reportTitleBox: document.getElementById('report-title-box'),
  reportSummaryBox: document.getElementById('report-summary-box'),
  reportShell: document.getElementById('report-shell'),
  openReportBtn: document.getElementById('open-report-btn'),
  reloadReportBtn: document.getElementById('reload-report-btn'),
  reportExportMarkdownBtn: document.getElementById('report-export-md-btn'),
  reportExportPdfBtn: document.getElementById('report-export-pdf-btn'),
  reportExportBriefBtn: document.getElementById('report-export-brief-btn'),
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
  applyStaticAttributes();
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
  syncReportExportButtons();
  await checkHealth();
  await Promise.all([
    refreshKnowledgeTree().catch((error) => {
      console.error(error);
      renderKnowledgeBaseList();
      renderOverviewMetrics();
      showToast(t('knowledgeTreeLoadFailed'), true);
    }),
    refreshHistory().catch((error) => {
      console.error(error);
      renderHistory();
      renderFollowupSelect();
      renderOverviewMetrics();
      showToast(t('historyLoadFailed'), true);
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

function getRoleLabel(role) {
  return role === 'assistant' ? t('roleAssistant') : t('roleUser');
}

function getReportTabLabel(tab) {
  const keys = { overview: 'reportTabOverview', cards: 'reportTabCards', evidence: 'reportTabEvidence', feedback: 'reportTabFeedback' };
  return t(keys[tab] || 'reportTabOverview');
}

function getReportExportTypeLabel(formatName) {
  const keys = {
    md: 'reportExportMarkdownLabel',
    pdf: 'reportExportPdfLabel',
    brief: 'reportExportBriefLabel',
  };
  return t(keys[formatName] || 'reportExportMarkdownLabel');
}

function applyStaticText() {
  document.querySelectorAll('[data-text]').forEach((node) => {
    const key = node.dataset.text;
    node.textContent = t(key);
  });
}

function applyStaticAttributes() {
  document.querySelectorAll('[data-placeholder]').forEach((node) => {
    const key = node.dataset.placeholder;
    node.setAttribute('placeholder', t(key));
  });
  document.querySelectorAll('[data-aria-label]').forEach((node) => {
    const key = node.dataset.ariaLabel;
    node.setAttribute('aria-label', t(key));
  });
}

function renderFollowupError(error) {
  if (!state.currentReport) return;
  el.chatList.innerHTML = `<div class="empty-state">${escapeHtml(format('followupChatError', { message: error.message || t('genericRetryLater') }))}</div>`;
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
    if (isModalOpen(state.view, 'campaignPickerOpen')) {
      closeKnowledgePicker(false);
      return;
    }
    if (isModalOpen(state.view, 'knowledgeCreateOpen')) {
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
  el.taskRetryBtn?.addEventListener('click', handleTaskRetry);
  el.openReportBtn?.addEventListener('click', () => {
    if (state.currentReportId) {
      navigate('report');
    } else {
      showToast(t('reportNoViewable'), true);
    }
  });
  el.reloadReportBtn?.addEventListener('click', () => {
    if (state.currentReportId) {
      void loadReport(state.currentReportId, { navigateTo: false });
    } else {
      showToast(t('reportNoLoadable'), true);
    }
  });
  el.reportExportMarkdownBtn?.addEventListener('click', () => {
    void handleReportExport('md');
  });
  el.reportExportPdfBtn?.addEventListener('click', () => {
    void handleReportExport('pdf');
  });
  el.reportExportBriefBtn?.addEventListener('click', () => {
    void handleReportExport('brief');
  });
  el.reportTabButtons.forEach((button) => button.addEventListener('click', () => {
    const tab = button.dataset.reportTab || 'overview';
    const reportId = getRouteParam(state.view, 'report') || state.currentReportId || state.historyItems[0]?.id || '';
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
    markFollowupDebug(t('followupDebugStageClickSubmit'));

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
  navigateToRoute(route, params, () => {
    void handleRouteChange();
  });
}

function getRouteState() {
  return readRouteState(window.location.hash);
}

async function handleRouteChange() {
  const route = getRouteState();
  syncViewStateFromRoute(state.view, route, resolveReportTab(route));
  renderRoute();
  if (route.page !== 'campaign' && isModalOpen(state.view, 'campaignPickerOpen')) {
    closeKnowledgePicker(false);
  }
  if (route.page !== 'knowledge' && isModalOpen(state.view, 'knowledgeCreateOpen')) {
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
    await handleReportRoute({
      route,
      currentReport: state.currentReport,
      currentReportId: state.currentReportId,
      historyItems: state.historyItems,
      renderReportTabState,
      loadReport,
      renderReport,
    });
    return;
  }
  if (route.page === 'followup') {
    await handleFollowupRoute({
      route,
      currentReport: state.currentReport,
      currentReportId: state.currentReportId,
      historyItems: state.historyItems,
      followupReportSelect: el.followupReportSelect,
      setFollowupStatus,
      statusText: format('followupDebugEntered', { version: BUILD_VERSION }),
      renderFollowupSelect,
      renderFollowupSummary,
      loadReport,
    });
  }
}

function renderRoute(page = getViewActivePage(state.view)) {
  renderActivePage(el.navLinks, el.pageViews, page);
}

function getActiveReportTab() {
  return getViewActiveReportTab(state.view);
}

function renderReportTabState() {
  const activeTab = getActiveReportTab();
  renderReportTabs(el.reportTabButtons, el.reportTabPanels, activeTab);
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
    throw new Error(format('requestFailed', { status: response.status, detail }));
  }
  return data;
}

async function requestBlob(path, options = {}) {
  const config = { method: 'GET', headers: {}, ...options };
  const response = await fetch(`${API_BASE}${path}`, config);
  if (!response.ok) {
    const isJson = response.headers.get('content-type')?.includes('application/json');
    const data = isJson ? await response.json() : await response.text();
    const detail = typeof data === 'string' ? data : data.detail || data.message || JSON.stringify(data);
    throw new Error(format('requestFailed', { status: response.status, detail }));
  }
  return {
    blob: await response.blob(),
    fileName: parseDownloadFileName(response),
  };
}

function parseDownloadFileName(response) {
  const disposition = response.headers.get('content-disposition') || '';
  const encodedMatch = disposition.match(/filename\*=UTF-8''([^;]+)/i);
  if (encodedMatch?.[1]) {
    try {
      return decodeURIComponent(encodedMatch[1]);
    } catch (_error) {}
  }
  const fallbackMatch = disposition.match(/filename="?([^";]+)"?/i);
  return fallbackMatch?.[1] || '';
}

function downloadBlob(blob, fileName) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = fileName || 'report';
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function parseOptionalBoolean(rawValue) {
  if (rawValue === 'true') return true;
  if (rawValue === 'false') return false;
  return null;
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

function getReportExportButton(formatName) {
  if (formatName === 'md') return el.reportExportMarkdownBtn;
  if (formatName === 'pdf') return el.reportExportPdfBtn;
  if (formatName === 'brief') return el.reportExportBriefBtn;
  return null;
}

function syncReportExportButtons() {
  const hasReport = Boolean(state.currentReportId);
  [el.reportExportMarkdownBtn, el.reportExportPdfBtn, el.reportExportBriefBtn].forEach((button) => {
    if (!button) return;
    button.disabled = !hasReport;
  });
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

const TASK_TYPE_LABEL_KEYS = {
  generate_report: 'taskTypeGenerateReport',
  followup_report: 'taskTypeFollowupReport',
  reindex_knowledge_base: 'taskTypeReindexKnowledgeBase',
};

function normalizeTask(task) {
  if (!task) return null;
  return { ...task, id: task.id || task.task_id || '' };
}

function setCurrentTask(task) {
  const normalized = normalizeTask(task);
  state.currentTaskId = normalized?.id || '';
  state.currentTask = normalized;
  renderTaskState(normalized);
}

function isTaskActive(task) {
  return Boolean(task && ['queued', 'retrying', 'processing'].includes(task.status));
}

function getTaskStageLabel(task) {
  if (!task) return t('taskProcessing');
  return STAGE_MAP[task.current_stage] || task.current_stage || t('taskProcessing');
}

function getTaskTypeLabel(task) {
  if (!task) return '';
  return t(TASK_TYPE_LABEL_KEYS[task.task_type] || 'taskTitle');
}

function buildTaskStageLine(task) {
  if (!task) return t('taskWaiting');
  const parts = [getTaskTypeLabel(task), getTaskStageLabel(task)];
  if (task.status === 'retrying' && task.retry_after_seconds != null) {
    parts.push(format('taskRetryAfter', { seconds: task.retry_after_seconds }));
  } else if (['queued', 'retrying'].includes(task.status) && task.queue_position) {
    parts.push(format('taskQueuePosition', { position: task.queue_position }));
  }
  return parts.filter(Boolean).join(' | ');
}

function buildTaskHint(task) {
  if (!task) return t('taskNoError');
  if (task.error_message) return task.error_message;
  if (task.timeout_hint) return t('taskTimeoutHint');
  if (task.can_retry) return t('taskCanRetryHint');
  if (task.status === 'retrying' && task.retry_after_seconds != null) {
    return format('taskRetryAfterHint', { seconds: task.retry_after_seconds });
  }
  if (['queued', 'retrying'].includes(task.status) && task.queue_position) {
    return format('taskQueuePositionHint', { position: task.queue_position });
  }
  return t('taskNoError');
}

function setFollowupSubmittingState(isSubmitting) {
  state.followupSubmitting = isSubmitting;
  if (!el.followupBtn) return;
  el.followupBtn.disabled = isSubmitting;
  el.followupBtn.textContent = isSubmitting ? t('followupSubmitting') : t('followupBtn');
}

function isCurrentKnowledgeReindexTask(task) {
  return Boolean(
    task
    && task.task_type === 'reindex_knowledge_base'
    && isTaskActive(task)
    && task.target_id === state.currentKnowledgeBaseId
  );
}

function syncTaskActionButtons(task = state.currentTask) {
  if (el.taskRetryBtn) {
    const canRetry = Boolean(task?.can_retry);
    el.taskRetryBtn.hidden = !canRetry;
    el.taskRetryBtn.disabled = !canRetry;
  }
  if (el.knowledgeReindexBtn) {
    const running = isCurrentKnowledgeReindexTask(task);
    el.knowledgeReindexBtn.disabled = running;
    el.knowledgeReindexBtn.textContent = running ? t('knowledgeReindexRunning') : t('knowledgeReindexBtn');
  }
}

async function handleTaskSuccess(task) {
  if (task.task_type === 'generate_report') {
    await refreshHistory();
    if (task.report_id) {
      await loadReport(task.report_id, { navigateTo: true });
    }
    showToast(t('reportGeneratedToast'));
    return;
  }

  if (task.task_type === 'followup_report') {
    const reportId = task.report_id || task.result_payload?.report_id || task.target_id;
    setFollowupSubmittingState(false);
    if (el.followupInput) {
      el.followupInput.value = '';
    }
    if (reportId) {
      await loadReport(reportId, { navigateTo: false });
    }
    renderFollowupSummary();
    await refreshHistory();
    setFollowupStatus(t('followupGenerated'));
    showToast(t('followupGenerated'));
    return;
  }

  if (task.task_type === 'reindex_knowledge_base') {
    await refreshKnowledgeTree();
    if (state.currentKnowledgeBaseId === task.target_id) {
      await loadKnowledgeBaseDetail(task.target_id);
    }
    const chunkCount = Number(task.result_payload?.chunk_count || 0);
    showToast(format('knowledgeReindexDone', { chunkCount }));
  }
}

function handleTaskFailure(task) {
  const message = task.error_message || t('taskFailedFallback');
  if (task.task_type === 'followup_report') {
    setFollowupSubmittingState(false);
    setFollowupStatus(message, true);
    if (state.currentReport) {
      renderFollowupError({ message });
    }
  }
  showToast(message, true);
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
      folder_name: t('folderUnfiled'),
      folder_path: t('folderUnfiled'),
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

const {
  renderKnowledgeListFilters,
  renderKnowledgeBaseList,
  renderKnowledgeDetail,
  renderKnowledgeDetailFilters,
  renderKnowledgeDocumentCards,
  renderKnowledgeFolderTree,
  renderKnowledgeTagList,
} = createKnowledgeRenderer({
  state,
  el,
  escapeHtml,
  formatDate,
  dedupe,
  t,
  format,
});


const {
  searchCampaignDocuments,
  renderCampaignFilters,
  renderCampaignSelectedSummary,
  renderCampaignPickerSelectedSummary,
  renderCampaignDocResults,
} = createCampaignRenderer({
  state,
  el,
  escapeHtml,
  truncateText,
  dedupe,
  getAllDocumentsFromTree,
  getSelectedDocuments,
  t,
  format,
});


const { renderReport } = createReportRenderer({
  state,
  el,
  escapeHtml,
  formatDate,
  truncateText,
  sumFeedback,
  getReportCardsPage: () => getReportCardsPage(state.view),
  setReportCardsPage: (nextPage) => setReportCardsPage(state.view, nextPage),
  RATING_OPTIONS,
  renderReportTabState,
  reportCardsPerPage: REPORT_CARDS_PER_PAGE,
  t,
  format,
});
async function refreshKnowledgeTree() {
  const data = await request('/knowledge-bases/tree');
  state.knowledgeTree = data.items || [];
  reconcileSelectedDocuments();
  renderKnowledgeListFilters();
  renderKnowledgeBaseList();
  renderCampaignFilters();
  renderOverviewMetrics();

  const routeBaseId = isPageActive(state.view, 'knowledge') ? getRouteParam(state.view, 'base') : '';
  if (routeBaseId) {
    if (getTreeBase(routeBaseId)) {
      await loadKnowledgeBaseDetail(routeBaseId);
    } else if (isPageActive(state.view, 'knowledge')) {
      navigate('knowledge');
    }
  }
}

function syncModalBodyState() {
  syncModalBodyClass(document.body, hasOpenModal(state.view));
}

function toggleKnowledgeCreatePanel(forceVisible) {
  toggleKnowledgeCreateModal({
    forceVisible,
    viewState: state.view,
    elements: el,
    setModalOpen,
    syncModalBodyState,
    focusNameInput: () => window.setTimeout(() => el.knowledgeBaseNameInput?.focus(), 20),
  });
}

async function renderKnowledgeRouteState(baseId) {
  await handleKnowledgeRoute({
    baseId,
    hasTreeBase: (nextBaseId) => Boolean(getTreeBase(nextBaseId)),
    loadKnowledgeBaseDetail,
    state,
    elements: el,
    renderKnowledgeListFilters,
    renderKnowledgeBaseList,
  });
}

async function loadKnowledgeBaseDetail(baseId) {
  const detail = await request(`/knowledge-bases/${baseId}`);
  state.currentKnowledgeBaseId = baseId;
  state.currentKnowledgeBaseDetail = detail;
  showKnowledgeDetailView(el);
  renderKnowledgeDetail();
  syncTaskActionButtons();
}

async function handleKnowledgeBaseCreate(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const name = form.elements.name.value.trim();
  if (!name) {
    showToast(t('knowledgeBaseNameRequired'), true);
    el.knowledgeBaseNameInput?.focus();
    return;
  }

  const submitButton = document.getElementById('knowledge-create-submit');
  if (submitButton?.disabled) return;

  try {
    if (submitButton) {
      submitButton.disabled = true;
      submitButton.textContent = t('knowledgeCreating');
    }
    const response = await request('/knowledge-bases', {
      method: 'POST',
      json: { name },
    });
    await refreshKnowledgeTree();
    toggleKnowledgeCreatePanel(false);
    navigate('knowledge', { base: response.knowledge_base.id });
    showToast(t('knowledgeCreatedToast'));

  } catch (error) {
    if (state.currentReport) {
      renderFollowupError(error);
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
    if (!window.confirm(t('knowledgeDeleteConfirm'))) {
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
    showToast(t('knowledgeDeleted'));

  } catch (error) {
    if (state.currentReport) {
      renderFollowupError(error);
    }
    showToast(error.message, true);
  }
}

function handleKnowledgeBackToList() {
  resetKnowledgeSelection(state);
  showKnowledgeListView(el);
  renderKnowledgeListFilters();
  renderKnowledgeBaseList();
  navigate('knowledge');
}

async function handleKnowledgeDelete() {
  if (!state.currentKnowledgeBaseId) return;
  if (!window.confirm(t('knowledgeDeleteAllConfirm'))) {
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
    showToast(nextState ? t('knowledgeEnabledToast') : t('knowledgeDisabledToast'));

  } catch (error) {
    if (state.currentReport) {
      renderFollowupError(error);
    }
    showToast(error.message, true);
  }
}

async function handleKnowledgeReindex() {
  if (!state.currentKnowledgeBaseId) return;
  try {
    const task = normalizeTask(await request(`/knowledge-bases/${state.currentKnowledgeBaseId}/reindex`, { method: 'POST' }));
    setCurrentTask(task);
    syncTaskActionButtons(task);
    startTaskPolling(task.id);
    showToast(buildTaskStageLine(task));
  } catch (error) {
    if (state.currentReport) {
      renderFollowupError(error);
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
    showToast(t('knowledgeUploadDone'));

  } catch (error) {
    if (state.currentReport) {
      renderFollowupError(error);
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
    showToast(t('folderCreated'));

  } catch (error) {
    if (state.currentReport) {
      renderFollowupError(error);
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
      const nextName = window.prompt(t('folderRenamePrompt'));

      if (!nextName) return;
      await request(`/knowledge-folders/${folderId}`, { method: 'PATCH', json: { name: nextName.trim() } });
      showToast(t('folderRenamed'));

    }
    if (action === 'delete') {
      if (!window.confirm(t('folderDeleteConfirm'))) return;
      await request(`/knowledge-folders/${folderId}`, { method: 'DELETE' });
      showToast(t('folderDeleted'));

    }
    await refreshKnowledgeTree();
    await loadKnowledgeBaseDetail(state.currentKnowledgeBaseId);
  } catch (error) {
    if (state.currentReport) {
      renderFollowupError(error);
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
    showToast(t('tagCreated'));

  } catch (error) {
    if (state.currentReport) {
      renderFollowupError(error);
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
            <div class="doc-card-footnote">${escapeHtml(format('previewScore', { score: Number(item.score || 0).toFixed(3) }))}</div>
          </article>
        `).join('')
      : `<div class="empty-state">${escapeHtml(t('previewEmpty'))}</div>`;
  } catch (error) {
    if (state.currentReport) {
      renderFollowupError(error);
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
    showToast(t('docSettingsSaved'));

  } catch (error) {
    if (state.currentReport) {
      renderFollowupError(error);
    }
    showToast(error.message, true);
  }
}

async function handleTaskRetry() {
  if (!state.currentTask?.can_retry) return;
  const previousTask = state.currentTask;
  try {
    if (el.taskRetryBtn) {
      el.taskRetryBtn.disabled = true;
    }
    const task = normalizeTask(await request(`/tasks/${previousTask.id}/retry`, { method: 'POST' }));
    setCurrentTask(task);
    if (task.task_type === 'followup_report') {
      setFollowupSubmittingState(true);
      setFollowupStatus(buildTaskStageLine(task));
    }
    syncTaskActionButtons(task);
    startTaskPolling(task.id);
    showToast(buildTaskStageLine(task));
  } catch (error) {
    syncTaskActionButtons(previousTask);
    showToast(error.message, true);
  }
}


async function refreshCampaignDocumentSearch() {
  state.campaignFilters.keyword = el.campaignDocSearch.value.trim();
  state.campaignDocs = searchCampaignDocuments();
  renderCampaignDocResults();
  renderCampaignPickerSelectedSummary();
}

function openKnowledgePicker() {
  if (!state.useKnowledgeEnhancement) {
    showToast(t('campaignNeedEnhancement'), true);
    return;
  }
  if (!state.knowledgeTree.filter((item) => item.knowledge_base.is_active).length) {
    showToast(t('campaignNeedBasesToast'), true);
    navigate('knowledge');
    return;
  }
  void openCampaignPickerModal({
    state,
    viewState: state.view,
    elements: el,
    setModalOpen,
    syncModalBodyState,
    renderCampaignFilters,
    refreshCampaignDocumentSearch,
  });
}

function closeKnowledgePicker(shouldCommit) {
  closeCampaignPickerModal({
    shouldCommit,
    state,
    dedupe,
    viewState: state.view,
    elements: el,
    setModalOpen,
    syncModalBodyState,
    renderCampaignSelectedSummary,
  });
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
    el.generateBtn.textContent = t('generateTaskCreating');
    const campaign = await request('/campaigns', { method: 'POST', json: payload });
    const task = normalizeTask(await request(`/campaigns/${campaign.id}/generate`, { method: 'POST' }));
    setCurrentTask(task);
    navigate('overview');
    startTaskPolling(task.id);
    showToast(t('taskCreatedEntering'));

  } catch (error) {
    if (state.currentReport) {
      renderFollowupError(error);
    }
    showToast(error.message, true);
  } finally {
    el.generateBtn.disabled = false;
    el.generateBtn.textContent = t('generateBtn');
  }
}

function stopTaskPolling() {
  window.clearInterval(state.taskPoller);
  state.taskPoller = null;
}

function startTaskPolling(taskId) {
  stopTaskPolling();
  let polling = false;

  const tick = async () => {
    if (polling) return;
    polling = true;
    try {
      const task = normalizeTask(await request(`/tasks/${taskId}`));
      setCurrentTask(task);

      if (task.task_type === 'followup_report' && isTaskActive(task)) {
        setFollowupSubmittingState(true);
        setFollowupStatus(buildTaskStageLine(task));
      }

      if (task.status === 'succeeded') {
        stopTaskPolling();
        await handleTaskSuccess(task);
        return;
      }

      if (task.status === 'failed') {
        stopTaskPolling();
        handleTaskFailure(task);
      }
    } catch (error) {
      stopTaskPolling();
      if (state.currentTask?.task_type === 'followup_report') {
        setFollowupSubmittingState(false);
      }
      syncTaskActionButtons(state.currentTask);
      showToast(error.message, true);
    } finally {
      polling = false;
    }
  };

  void tick();
  state.taskPoller = window.setInterval(() => {
    void tick();
  }, 900);
}

function renderTaskState(task = state.currentTask) {
  const currentTask = normalizeTask(task);
  if (!currentTask) {
    el.taskProgressValue.textContent = '0%';
    el.taskStageLine.textContent = t('taskWaiting');
    el.taskProgressBar.style.width = '0%';
    el.taskErrorBox.textContent = t('taskNoError');
    syncTaskActionButtons(null);
    return;
  }
  el.taskProgressValue.textContent = `${currentTask.progress || 0}%`;
  el.taskStageLine.textContent = buildTaskStageLine(currentTask);
  el.taskProgressBar.style.width = `${currentTask.progress || 0}%`;
  el.taskErrorBox.textContent = buildTaskHint(currentTask);
  syncTaskActionButtons(currentTask);
}


function renderOverviewMetrics() {
  el.overviewBaseCount.textContent = String(state.knowledgeTree.length);
  el.overviewDocCount.textContent = String(getAllDocumentsFromTree().length);
  el.overviewReportCount.textContent = String(state.historyItems.length);
  el.overviewFeedbackCount.textContent = String(sumFeedback(state.currentFeedback.summary));
}

function renderOverviewReportCard() {
  if (!state.currentReport) {
    el.reportTitleBox.textContent = t('reportTitleEmpty');
    el.reportSummaryBox.textContent = t('reportSummaryHint');
    return;
  }
  el.reportTitleBox.textContent = state.currentReport.title;
  el.reportSummaryBox.textContent = state.currentReport.payload?.summary || t('reportSummaryEmpty');
}

async function handleReportExport(formatName) {
  if (!state.currentReportId) {
    showToast(t('reportNoLoadable'), true);
    return;
  }

  const button = getReportExportButton(formatName);
  const exportLabel = getReportExportTypeLabel(formatName);
  if (button?.dataset.loading === 'true') return;

  try {
    if (button) {
      button.disabled = true;
      button.dataset.loading = 'true';
    }
    showToast(format('reportExporting', { type: exportLabel }));
    const { blob, fileName } = await requestBlob(`/reports/${state.currentReportId}/export?format=${encodeURIComponent(formatName)}`);
    const extension = formatName === 'brief' ? 'html' : formatName;
    downloadBlob(blob, fileName || `report.${extension}`);
    showToast(format('reportExportDone', { type: exportLabel }));
  } catch (error) {
    showToast(error?.message || format('reportExportFailed', { type: exportLabel }), true);
  } finally {
    if (button) {
      button.dataset.loading = 'false';
    }
    syncReportExportButtons();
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
    el.historyList.innerHTML = `<div class="empty-state">${escapeHtml(t('historyEmpty'))}</div>`;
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
          <button type="button" class="history-action" data-history-action="open" data-report-id="${item.id}">${escapeHtml(t('historyActionOpen'))}</button>
          <button type="button" class="history-action" data-history-action="followup" data-report-id="${item.id}">${escapeHtml(t('historyActionFollowup'))}</button>
          <button type="button" class="history-action danger-btn" data-history-action="delete" data-report-id="${item.id}">${escapeHtml(t('historyActionDelete'))}</button>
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
    if (!window.confirm(t('historyDeleteConfirm'))) {
      return;
    }
    try {
      await request(`/reports/${reportId}`, { method: 'DELETE' });
      if (state.currentReportId === reportId) {
        state.currentReportId = '';
        state.currentReport = null;
        state.currentFeedback = { items: [], summary: {}, signals: {} };
        renderReport(null);
        syncReportExportButtons();
        renderOverviewReportCard();
      }
      await refreshHistory();
      showToast(t('historyDeleted'));

    } catch (error) {
      showToast(error.message, true);
    }
  }
}

async function loadReport(reportId, options = {}) {
  const report = await request(`/reports/${reportId}`);
  state.currentReportId = reportId;
  state.currentReport = report;
  setReportCardsPage(state.view, 1);
  await refreshFeedback(reportId);
  renderReport(report);
  syncReportExportButtons();
  renderOverviewReportCard();
  renderFollowupSelect();
  renderFollowupSummary();
  renderOverviewMetrics();
  if (options.navigateTo !== false) {
    const activeTab = isPageActive(state.view, 'report') ? getActiveReportTab() : DEFAULT_REPORT_TAB;
    el.reportTabButtons.forEach((button) => {
      const tab = button.dataset.reportTab || 'overview';
      button.textContent = getReportTabLabel(tab);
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
    setReportCardsPage(state.view, Math.min(Math.max(nextPage, 1), totalPages));
  } else if (navButton?.dataset.notePageNav === 'prev') {
    setReportCardsPage(state.view, Math.max(1, getReportCardsPage(state.view) - 1));
  } else if (navButton?.dataset.notePageNav === 'next') {
    setReportCardsPage(state.view, Math.min(totalPages, getReportCardsPage(state.view) + 1));
  }
  renderReport(state.currentReport);
  renderReportTabState();
}

async function refreshFeedback(reportId) {
  if (!reportId) {
    state.currentFeedback = { items: [], summary: {}, signals: {} };
    return;
  }
  state.currentFeedback = await request(`/reports/${reportId}/feedback`);
}

async function handleFeedbackSubmit(event) {
  event?.preventDefault?.();
  const form = event?.target?.closest?.('form');
  if (!form) return;
  if (!state.currentReportId) {
    showToast(t('feedbackNeedReport'), true);
    return;
  }
  const formData = new FormData(form);
  const rawTarget = String(formData.get('target') || 'report::report');
  const [targetType, targetKey] = rawTarget.includes('::') ? rawTarget.split('::') : ['report', rawTarget];
  const rating = String(formData.get('rating') || 'useful');
  const adopted = parseOptionalBoolean(String(formData.get('adopted') || ''));
  const titleUsable = parseOptionalBoolean(String(formData.get('title_usable') || ''));
  const selectedNoteCardKey = String(formData.get('selected_note_card_key') || '').trim();
  const needsRewrite = parseOptionalBoolean(String(formData.get('needs_rewrite') || ''));
  const comment = String(formData.get('comment') || '').trim();
  try {
    const response = await request(`/reports/${state.currentReportId}/feedback`, {
      method: 'POST',
      json: {
        target_type: targetType || 'report',
        target_key: targetKey || 'report',
        rating,
        adopted,
        title_usable: titleUsable,
        selected_note_card_key: selectedNoteCardKey || null,
        needs_rewrite: needsRewrite,
        comment: comment || null,
        version_id: null,
      },
    });
    state.currentFeedback = response;
    renderOverviewMetrics();
    if (state.currentReport) {
      renderReport(state.currentReport);
    }
    showToast(t('feedbackSubmitted'));

    form.reset();
  } catch (error) {
    showToast(error?.message || t('feedbackSubmitFailed'), true);
  }
}

window.__demoHandleFeedbackSubmit = handleFeedbackSubmit;

function renderFollowupSelect() {
  const currentId = state.currentReportId || state.historyItems[0]?.id || '';
  el.followupReportSelect.innerHTML = [`<option value="">${escapeHtml(t('followupSelectPlaceholder'))}</option>`]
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
  setFollowupStatus(format('followupDebugStatus', { version: BUILD_VERSION, stage, suffix }), isError);
}

function renderFollowupPending(prompt) {
  const safePrompt = escapeHtml(prompt || '');
  el.chatList.innerHTML = `
    <article class="chat-item chat-item--user">
      <div class="chat-role">${escapeHtml(getRoleLabel('user'))}</div>
      <div class="chat-content">${safePrompt}</div>
    </article>
    <article class="chat-item chat-item--assistant">
      <div class="chat-role">${escapeHtml(getRoleLabel('assistant'))}</div>
      <div class="chat-content">${escapeHtml(t('followupSubmittingStatus'))}</div>
    </article>
  `;
}

function renderFollowupSummary() {
  const messages = (state.currentReport?.chat_messages || []).filter((item) => !/[??]{3,}/.test(String(item.content || '')));
  if (!state.currentReport) {
    setFollowupStatus('');
    el.chatList.innerHTML = `<div class="empty-state">${escapeHtml(t('followupSummaryEmpty'))}</div>`;
    return;
  }
  setFollowupStatus('');
  el.chatList.innerHTML = messages.length
    ? messages.map((item) => `
        <article class="chat-item chat-item--${item.role}">
          <div class="chat-role">${escapeHtml(getRoleLabel(item.role))}</div>
          <div class="chat-content">${escapeHtml(item.content)}</div>
          <div class="doc-card-footnote">${formatDate(item.created_at)}</div>
        </article>
      `).join('')
    : `<div class="empty-state">${escapeHtml(t('followupHistoryEmpty'))}</div>`;
}

async function handleFollowupSelectChange() {
  const reportId = el.followupReportSelect.value;
  if (!reportId) {
    state.currentReportId = '';
    state.currentReport = null;
    state.currentFeedback = { items: [], summary: {}, signals: {} };
    syncReportExportButtons();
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
  markFollowupDebug(t('followupDebugStageOpenPage'), reportId ? format('followupDebugDetailReportId', { reportId }) : t('followupDebugNoReportId'));

  navigate('followup', reportId ? { report: reportId } : {});
}

function handleFollowupButtonClick(event) {
  event?.preventDefault();
  event?.stopPropagation();
  const reportId = state.currentReportId || el.followupReportSelect?.value || '';
  const promptLength = el.followupInput?.value.trim().length || 0;
  markFollowupDebug(t('followupDebugStagePrepareSubmit'), format('followupDebugDetailPromptLength', { reportId: reportId || '-', length: promptLength }));
  if (state.followupSubmitting) {
    markFollowupDebug(t('followupDebugStageBlocked'), t('followupDebugBusy'), true);
    return;
  }
  void handleFollowupSubmit();
}

async function handleFollowupSubmit() {
  const prompt = el.followupInput.value.trim();
  const reportId = state.currentReportId || el.followupReportSelect.value;
  if (!reportId) {
    showToast(t('followupNeedReport'), true);
    return;
  }
  if (!prompt) {
    showToast(t('followupNeedPrompt'), true);
    return;
  }
  try {
    setFollowupSubmittingState(true);
    if (!state.currentReport || state.currentReportId !== reportId) {
      await loadReport(reportId, { navigateTo: false });
    }
    renderFollowupPending(prompt);
    const task = normalizeTask(await request(`/reports/${reportId}/chat`, {
      method: 'POST',
      json: { prompt },
    }));
    setCurrentTask(task);
    setFollowupStatus(buildTaskStageLine(task));
    startTaskPolling(task.id);

  } catch (error) {
    setFollowupSubmittingState(false);
    if (state.currentReport) {
      renderFollowupError(error);
    }
    showToast(error.message, true);
  }
}



