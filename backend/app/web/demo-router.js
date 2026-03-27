import { ROUTES } from './demo-config.js?v=20260324b';

export const DEFAULT_ROUTE_PAGE = 'overview';
export const DEFAULT_REPORT_TAB = 'overview';
const REPORT_TABS = ['overview', 'cards', 'evidence', 'feedback'];

export function buildRouteHash(page, params = {}) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && String(value).trim() !== '') {
      query.set(key, value);
    }
  });
  return `#${page}${query.toString() ? `?${query.toString()}` : ''}`;
}

export function readRouteState(hash = window.location.hash) {
  const raw = String(hash || '').replace(/^#/, '').trim();
  if (!raw) return { page: DEFAULT_ROUTE_PAGE, params: new URLSearchParams() };
  const [pagePart, query = ''] = raw.split('?');
  const page = ROUTES.includes(pagePart) ? pagePart : DEFAULT_ROUTE_PAGE;
  return { page, params: new URLSearchParams(query) };
}

export function resolveReportTab(routeOrParams) {
  const params = routeOrParams instanceof URLSearchParams
    ? routeOrParams
    : routeOrParams?.params instanceof URLSearchParams
      ? routeOrParams.params
      : new URLSearchParams();
  const tab = params.get('tab') || DEFAULT_REPORT_TAB;
  return REPORT_TABS.includes(tab) ? tab : DEFAULT_REPORT_TAB;
}

export function navigateToRoute(page, params = {}, onRouteChange) {
  const nextHash = buildRouteHash(page, params);
  if (window.location.hash === nextHash) {
    onRouteChange?.();
    return;
  }
  window.location.hash = nextHash;
  window.setTimeout(() => {
    onRouteChange?.();
  }, 0);
}
