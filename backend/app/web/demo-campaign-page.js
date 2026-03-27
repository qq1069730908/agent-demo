export function openCampaignPickerModal({
  state,
  viewState,
  elements,
  setModalOpen,
  syncModalBodyState,
  renderCampaignFilters,
  refreshCampaignDocumentSearch,
}) {
  state.campaignPickerDraftIds = [...state.selectedDocumentIds];
  setModalOpen(viewState, 'campaignPickerOpen', true);
  elements.campaignPickerModal.hidden = false;
  syncModalBodyState();
  renderCampaignFilters();
  return refreshCampaignDocumentSearch();
}

export function closeCampaignPickerModal({
  shouldCommit,
  state,
  dedupe,
  viewState,
  elements,
  setModalOpen,
  syncModalBodyState,
  renderCampaignSelectedSummary,
}) {
  if (shouldCommit) {
    state.selectedDocumentIds = dedupe([...state.campaignPickerDraftIds]);
    renderCampaignSelectedSummary();
  }

  setModalOpen(viewState, 'campaignPickerOpen', false);
  elements.campaignPickerModal.hidden = true;
  syncModalBodyState();
}
