const DEFAULT_ACTIVE_PAGE = 'overview';
const DEFAULT_REPORT_TAB = 'overview';

export function createViewState() {
  return {
    route: { page: DEFAULT_ACTIVE_PAGE, params: new URLSearchParams() },
    page: { active: DEFAULT_ACTIVE_PAGE },
    modals: { campaignPickerOpen: false, knowledgeCreateOpen: false },
    report: { activeTab: DEFAULT_REPORT_TAB, cardsPage: 1 },
  };
}

export function syncViewStateFromRoute(viewState, route, activeTab) {
  viewState.route = route;
  viewState.page.active = route.page;
  viewState.report.activeTab = activeTab || DEFAULT_REPORT_TAB;
}

export function getActivePage(viewState) {
  return viewState?.page?.active || DEFAULT_ACTIVE_PAGE;
}

export function isPageActive(viewState, page) {
  return getActivePage(viewState) === page;
}

export function getRoute(viewState) {
  return viewState?.route || { page: DEFAULT_ACTIVE_PAGE, params: new URLSearchParams() };
}

export function getRouteParam(viewState, key) {
  return getRoute(viewState).params?.get?.(key) || '';
}

export function getActiveReportTab(viewState) {
  return viewState?.report?.activeTab || DEFAULT_REPORT_TAB;
}

export function getReportCardsPage(viewState) {
  return Math.max(1, Number(viewState?.report?.cardsPage) || 1);
}

export function isModalOpen(viewState, modalKey) {
  return Boolean(viewState?.modals?.[modalKey]);
}

export function setModalOpen(viewState, modalKey, nextValue) {
  viewState.modals[modalKey] = Boolean(nextValue);
}

export function openModal(viewState, modalKey) {
  setModalOpen(viewState, modalKey, true);
}

export function closeModal(viewState, modalKey) {
  setModalOpen(viewState, modalKey, false);
}

export function hasOpenModal(viewState) {
  return Object.values(viewState?.modals || {}).some(Boolean);
}

export function setReportCardsPage(viewState, nextPage) {
  viewState.report.cardsPage = Math.max(1, Number(nextPage) || 1);
}
