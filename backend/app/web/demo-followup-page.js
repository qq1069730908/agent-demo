import { getRouteReportId } from './demo-report-page.js?v=20260324e';

export async function handleFollowupRoute({
  route,
  currentReport,
  currentReportId,
  historyItems,
  followupReportSelect,
  setFollowupStatus,
  statusText,
  renderFollowupSelect,
  renderFollowupSummary,
  loadReport,
}) {
  setFollowupStatus(statusText);
  renderFollowupSelect();

  const reportId = getRouteReportId(route, currentReportId, historyItems);
  if (!reportId) {
    renderFollowupSummary();
    return;
  }

  followupReportSelect.value = reportId;
  if (!currentReport || currentReportId !== reportId) {
    await loadReport(reportId, { navigateTo: false });
    return;
  }

  renderFollowupSummary();
}
