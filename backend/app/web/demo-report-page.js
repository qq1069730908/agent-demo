export function getRouteReportId(route, fallbackReportId, historyItems = []) {
  return route?.params?.get?.('report') || fallbackReportId || historyItems[0]?.id || '';
}

export async function handleReportRoute({
  route,
  currentReport,
  currentReportId,
  historyItems,
  renderReportTabState,
  loadReport,
  renderReport,
}) {
  renderReportTabState();

  const reportId = getRouteReportId(route, currentReportId, historyItems);
  if (!reportId) {
    renderReport(null);
    return;
  }

  if (!currentReport || currentReportId !== reportId) {
    await loadReport(reportId, { navigateTo: false });
    return;
  }

  renderReport(currentReport);
}
