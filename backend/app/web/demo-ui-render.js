export function renderActivePage(navLinks, pageViews, activePage) {
  navLinks.forEach((item) => item.classList.toggle('is-active', item.dataset.route === activePage));
  pageViews.forEach((view) => view.classList.toggle('is-active', view.dataset.page === activePage));
}

export function renderReportTabs(reportTabButtons, reportTabPanels, activeTab) {
  reportTabButtons.forEach((button) => {
    button.classList.toggle('is-active', button.dataset.reportTab === activeTab);
  });
  reportTabPanels.forEach((panel) => {
    panel.classList.toggle('hidden', panel.dataset.reportTabPanel !== activeTab);
  });
}

export function syncModalBodyClass(body, hasModalOpen) {
  body.classList.toggle('modal-open', hasModalOpen);
}
