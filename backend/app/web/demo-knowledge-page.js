export function resetKnowledgeSelection(state) {
  state.currentKnowledgeBaseId = '';
  state.currentKnowledgeBaseDetail = null;
}

export function showKnowledgeListView(elements) {
  elements.knowledgeListView.hidden = false;
  elements.knowledgeDetailView.hidden = true;
}

export function showKnowledgeDetailView(elements) {
  elements.knowledgeListView.hidden = true;
  elements.knowledgeDetailView.hidden = false;
}

export function toggleKnowledgeCreateModal({
  forceVisible,
  viewState,
  elements,
  setModalOpen,
  syncModalBodyState,
  focusNameInput,
}) {
  if (!elements.knowledgeCreateModal) return;

  setModalOpen(viewState, 'knowledgeCreateOpen', forceVisible);
  elements.knowledgeCreateModal.hidden = !forceVisible;
  if (forceVisible) {
    focusNameInput?.();
  } else {
    elements.knowledgeBaseForm?.reset?.();
  }
  syncModalBodyState();
}

export async function handleKnowledgeRoute({
  baseId,
  hasTreeBase,
  loadKnowledgeBaseDetail,
  state,
  elements,
  renderKnowledgeListFilters,
  renderKnowledgeBaseList,
}) {
  if (baseId && hasTreeBase(baseId)) {
    await loadKnowledgeBaseDetail(baseId);
    return;
  }

  resetKnowledgeSelection(state);
  showKnowledgeListView(elements);
  renderKnowledgeListFilters();
  renderKnowledgeBaseList();
}
