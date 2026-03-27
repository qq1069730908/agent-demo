export function createReportRenderer({
  state,
  el,
  escapeHtml,
  formatDate,
  truncateText,
  sumFeedback,
  getReportCardsPage,
  setReportCardsPage,
  RATING_OPTIONS,
  renderReportTabState,
  reportCardsPerPage,
  t,
  format,
}) {
  const SCORE_BREAKDOWN_KEYS = {
    model_score: 'scoreFieldModelScore',
    relevance: 'scoreFieldRelevance',
    grounding: 'scoreFieldGrounding',
    execution: 'scoreFieldExecution',
    title_hook: 'scoreFieldTitleHook',
    conversion: 'scoreFieldConversion',
    compliance: 'scoreFieldCompliance',
    penalties: 'scoreFieldPenalties',
    final_score: 'scoreFieldFinalScore',
    reasons: 'scoreFieldReasons',
    brand_name: 'fieldBrandName',
    product_name: 'fieldProductName',
    core_selling_points: 'fieldSellingPoints',
    target_audience: 'fieldAudience',
    price_band: 'fieldPrice',
    competitors: 'fieldCompetitors',
    marketing_goal: 'fieldGoal',
    notes: 'fieldNotes',
  };

  const EVIDENCE_SECTION_KEYS = {
    sections: 'reportEvidenceSectionStrategy',
    summary: 'reportEvidenceSectionSummary',
    titles: 'reportEvidenceSectionTitles',
    risk_notes: 'reportEvidenceSectionRiskNotes',
  };

  function getRoleLabel(role) {
    return role === 'assistant' ? t('roleAssistant') : t('roleUser');
  }

  function renderListSection(title, items) {
    return `
      <article class="section-block">
        <h3>${escapeHtml(title)}</h3>
        ${items.length ? `<ul>${items.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>` : `<div class="empty-state">${escapeHtml(t('reportEmptyContent'))}</div>`}
      </article>
    `;
  }

  function renderScheduleSection(items) {
    return `
      <article class="section-block">
        <h3>${escapeHtml(t('reportScheduleTitle'))}</h3>
        ${items.length ? items.map((item) => `
          <div class="key-line">
            <div class="key-line-title">${escapeHtml(item.phase || '--')}</div>
            <div>${escapeHtml(item.timing || '--')} · ${escapeHtml(item.focus || '--')}</div>
          </div>
        `).join('') : `<div class="empty-state">${escapeHtml(t('reportScheduleEmpty'))}</div>`}
      </article>
    `;
  }

  function renderCitationList(items, title = t('reportCitationDefaultTitle')) {
    if (!items.length) return '';
    return `
      <details class="citation-group">
        <summary class="citation-summary">${escapeHtml(title)}（${items.length}）</summary>
        <div class="citation-list">
          ${items.map((item) => `
            <div class="citation-item">
              <strong>${escapeHtml(item.source_label || item.source_type || t('reportCitationFallbackSource'))}</strong>
              <p>${escapeHtml(item.snippet || '')}</p>
            </div>
          `).join('')}
        </div>
      </details>
    `;
  }

  function formatScoreBreakdownLabel(key) {
    return t(SCORE_BREAKDOWN_KEYS[key], key);
  }

  function formatScoreValue(value) {
    const num = Number(value || 0);
    if (!Number.isFinite(num)) return '0';
    return Number.isInteger(num) ? String(num) : num.toFixed(1).replace(/\.0$/, '');
  }

  function getScoreDimensionBlueprints() {
    return [
      { key: 'relevance', label: t('scoreFieldRelevance'), description: t('reportDimensionRelevanceDesc'), max: 25 },
      { key: 'grounding', label: t('scoreFieldGrounding'), description: t('reportDimensionGroundingDesc'), max: 20 },
      { key: 'execution', label: t('scoreFieldExecution'), description: t('reportDimensionExecutionDesc'), max: 20 },
      { key: 'title_hook', label: t('scoreFieldTitleHook'), description: t('reportDimensionTitleHookDesc'), max: 15 },
      { key: 'conversion', label: t('scoreFieldConversion'), description: t('reportDimensionConversionDesc'), max: 10 },
      { key: 'compliance', label: t('scoreFieldCompliance'), description: t('reportDimensionComplianceDesc'), max: 10 },
    ];
  }

  function renderBestNote(note) {
    if (!note) {
      return `<article class="primary-showcase primary-showcase--empty"><div class="section-tag">${escapeHtml(t('reportBestContentTag'))}</div><h3>${escapeHtml(t('reportBestNoteEmptyTitle'))}</h3><p>${escapeHtml(t('reportBestNoteEmptyDescription'))}</p></article>`;
    }
    return `
      <article class="primary-showcase primary-showcase--hero">
        <div class="section-tag">${escapeHtml(t('reportBestNoteTag'))}</div>
        <h3>${escapeHtml(note.title)}</h3>
        <p>${escapeHtml(note.hook || '')}</p>
        ${(note.outline || []).length ? `<ul>${note.outline.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>` : `<div class="empty-state">${escapeHtml(t('reportOutlineEmpty'))}</div>`}
        <div class="key-line-list">
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('reportActionGuide'))}</div><div>${escapeHtml(note.call_to_action || '--')}</div></div>
        </div>
        ${renderNoteScoreSection(note)}
        ${renderCitationList(note.citations || [], t('reportCardCitationTitle'))}
      </article>
    `;
  }

  function renderTitleCandidates(payload) {
    const titles = (payload.title_candidates || []).slice(0, 6);
    return `
      <article class="section-block section-block--dense">
        <h3>${escapeHtml(t('reportTitleCandidatesTitle'))}</h3>
        ${titles.length ? `<ul>${titles.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>` : `<div class="empty-state">${escapeHtml(t('reportTitleCandidatesEmpty'))}</div>`}
      </article>
    `;
  }

  function renderAngleSection(payload) {
    const items = payload.content_angles || [];
    return `
      <article class="section-block section-block--dense">
        <h3>${escapeHtml(t('reportAnglesTitle'))}</h3>
        ${items.length ? items.map((item) => `
          <div class="key-line">
            <div class="key-line-title">${escapeHtml(item.angle || '--')}</div>
            <div>${escapeHtml(item.rationale || '--')}</div>
          </div>
        `).join('') : `<div class="empty-state">${escapeHtml(t('reportAnglesEmpty'))}</div>`}
      </article>
    `;
  }

  function formatRuntimeDuration(value) {
    const ms = Number(value);
    if (!Number.isFinite(ms) || ms < 0) return t('runtimeUnavailable');
    if (ms < 1000) return `${Math.round(ms)} ms`;
    const seconds = ms / 1000;
    if (seconds < 60) return `${seconds.toFixed(seconds >= 10 ? 0 : 1)} s`;
    const minutes = Math.floor(seconds / 60);
    const remainSeconds = Math.round(seconds % 60);
    return `${minutes}m ${remainSeconds}s`;
  }

  function renderRuntimeMetricsSection(report) {
    const metrics = report.runtime_metrics || {};
    return `
      <article class="section-block section-block--dense">
        <h3>${escapeHtml(t('runtimePanelTitle'))}</h3>
        <div class="key-line-list">
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('runtimeRetrievalLabel'))}</div><div>${escapeHtml(formatRuntimeDuration(metrics.retrieval_ms))}</div></div>
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('runtimeGenerationLabel'))}</div><div>${escapeHtml(formatRuntimeDuration(metrics.generation_ms))}</div></div>
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('runtimeReviewLabel'))}</div><div>${escapeHtml(formatRuntimeDuration(metrics.review_ms))}</div></div>
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('runtimeFollowupLabel'))}</div><div>${escapeHtml(formatRuntimeDuration(metrics.followup_ms))}</div></div>
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('runtimeTotalLabel'))}</div><div>${escapeHtml(formatRuntimeDuration(metrics.total_generation_ms))}</div></div>
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('runtimeQueueLabel'))}</div><div>${escapeHtml(formatRuntimeDuration(metrics.queue_ms))}</div></div>
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('runtimeCostLabel'))}</div><div>${escapeHtml(t('runtimeCostPending'))}</div></div>
        </div>
      </article>
    `;
  }

  function renderOverviewSupport(report, payload) {
    return [
      renderListSection(t('reportAudienceInsightsTitle'), payload.audience_insights || []),
      renderScheduleSection(payload.schedule_suggestions || []),
      renderListSection(t('reportRiskNotesTitle'), payload.risk_notes || []),
      renderRuntimeMetricsSection(report),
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
            <h4>${escapeHtml(t('reportDimensionScoreTitle'))}</h4>
            <p class="section-note">${escapeHtml(t('reportDimensionScoreCompactDescription'))}</p>
          </div>
          <div class="score-radar-total score-radar-total--compact">
            <span>${escapeHtml(t('scoreFieldFinalScore'))}</span>
            <strong>${formatScoreValue(breakdown.final_score ?? note.score ?? 0)}</strong>
            <small>${escapeHtml(format('reportScoreSummary', { modelScore: formatScoreValue(breakdown.model_score || note.score || 0), penalties: formatScoreValue(breakdown.penalties || 0) }))}</small>
          </div>
        </div>
        <div class="score-radar-layout score-radar-layout--compact">
          <div class="score-radar-figure">${buildRadarSvg(dimensions)}</div>
          <div class="score-radar-explain score-radar-explain--compact">
            ${dimensions.map((dimension) => `
              <article class="score-dimension-card score-dimension-card--compact">
                <div class="score-dimension-head">
                  <h4>${escapeHtml(dimension.label)}</h4>
                  <span>${formatScoreValue(dimension.score)} / ${dimension.max}</span>
                </div>
                <p>${escapeHtml(dimension.description)}</p>
              </article>
            `).join('')}
          </div>
        </div>
        <div class="note-score-meta key-line-list note-score-meta-grid">
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('scoreFieldModelScore'))}</div><div>${formatScoreValue(breakdown.model_score || note.score || 0)}</div></div>
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('scoreFieldPenalties'))}</div><div>${formatScoreValue(breakdown.penalties || 0)}</div></div>
        </div>
        ${reasons.length ? `<div class="score-radar-reasons"><h4>${escapeHtml(t('scoreFieldReasons'))}</h4><ul>${reasons.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul></div>` : ''}
      </section>
    `;
  }

  function renderNoteCardMatrix(noteCards, startIndex = 0) {
    if (!noteCards.length) {
      return `<div class="empty-state">${escapeHtml(t('reportNoteCardsEmpty'))}</div>`;
    }
    return `<div class="note-card-grid note-card-grid--paged">${noteCards.map((note, index) => `
        <article class="section-block">
          <div class="section-tag">${escapeHtml(format('reportNoteCardLabel', { index: startIndex + index + 1 }))}</div>
          <h3>${escapeHtml(note.title || format('reportNoteCardLabel', { index: startIndex + index + 1 }))}</h3>
          <p>${escapeHtml(note.hook || t('reportNoteHookEmpty'))}</p>
          ${(note.outline || []).length ? `<ul>${note.outline.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>` : `<div class="empty-state">${escapeHtml(t('reportOutlineEmpty'))}</div>`}
          <div class="key-line-list">
            <div class="key-line"><div class="key-line-title">${escapeHtml(t('reportActionGuide'))}</div><div>${escapeHtml(note.call_to_action || '--')}</div></div>
          </div>
          ${renderNoteScoreSection(note)}
          ${renderCitationList(note.citations || [], t('reportCardCitationTitle'))}
        </article>
      `).join('')}</div>`;
  }

  function renderAllNoteCards(payload) {
    const noteCards = payload.note_cards || [];
    const totalCards = noteCards.length;
    const totalPages = Math.max(1, Math.ceil(totalCards / reportCardsPerPage));
    const currentPage = Math.min(getReportCardsPage(), totalPages);
    setReportCardsPage(currentPage);
    const startIndex = (currentPage - 1) * reportCardsPerPage;
    const pageCards = noteCards.slice(startIndex, startIndex + reportCardsPerPage);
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
            <h3>${escapeHtml(t('reportAllNoteCardsTitle'))}</h3>
            <p class="section-note">${escapeHtml(format('reportAllNoteCardsSummary', { totalCards, currentPage, totalPages, perPage: reportCardsPerPage }))}</p>
          </div>
          ${totalPages > 1 ? `
            <div class="note-card-pager-controls">
              <button class="secondary-btn fit-btn" type="button" data-note-page-nav="prev" ${currentPage === 1 ? 'disabled' : ''}>${escapeHtml(t('pagerPrev'))}</button>
              <div class="note-card-page-list">${pageButtons}</div>
              <button class="secondary-btn fit-btn" type="button" data-note-page-nav="next" ${currentPage === totalPages ? 'disabled' : ''}>${escapeHtml(t('pagerNext'))}</button>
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
      return content && !/[?？]{3,}/.test(content);
    });
    return `
      <article class="section-block">
        <h3>${escapeHtml(t('reportFollowupRecordsTitle'))}</h3>
        ${messages.length ? messages.slice(-6).reverse().map((item) => `
          <div class="feedback-record">
            <strong>${escapeHtml(getRoleLabel(item.role))}</strong>
            <p>${escapeHtml(item.content || '')}</p>
          </div>
        `).join('') : `<div class="empty-state">${escapeHtml(t('followupHistoryEmpty'))}</div>`}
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
      <svg class="score-radar-svg" viewBox="0 0 ${size} ${size}" aria-label="${escapeHtml(t('reportScoreRadarAriaLabel'))}" role="img">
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
            <h3>${escapeHtml(t('reportDimensionScoreTitle'))}</h3>
            <p class="section-note">${escapeHtml(t('reportDimensionScoreFullDescription'))}</p>
          </div>
          <div class="score-radar-total">
            <span>${escapeHtml(t('scoreFieldFinalScore'))}</span>
            <strong>${Math.round(overallScore)}</strong>
            <small>${escapeHtml(format('reportScoreSummary', {
              modelScore: Math.round(summary.model_score || fallbackModelScore || 0),
              penalties: Number(summary.penalties || fallbackPenalties || 0).toFixed(1),
            }))}</small>
          </div>
        </div>
        <div class="score-radar-layout">
          <div class="score-radar-figure">${buildRadarSvg(dimensions)}</div>
          <div class="score-radar-explain">
            ${dimensions.map((dimension) => `
              <article class="score-dimension-card">
                <div class="score-dimension-head">
                  <h4>${escapeHtml(dimension.label)}</h4>
                  <span>${formatScoreValue(dimension.score)} / ${dimension.max}</span>
                </div>
                <p>${escapeHtml(dimension.description)}</p>
              </article>
            `).join('')}
          </div>
        </div>
        ${reasons.length ? `
          <div class="score-radar-reasons">
            <h4>${escapeHtml(t('scoreFieldReasons'))}</h4>
            <ul>${reasons.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>
          </div>
        ` : ''}
      </article>
    `;
  }

  function renderLowScoreSection(payload) {
    const reasons = payload.low_score_reasons || [];
    if (!reasons.length) return '';
    return renderListSection(t('reportNeedOptimizationTitle'), reasons);
  }

  function renderRetrievalSection(payload) {
    const summary = payload.retrieval_summary || {};
    const assetHits = Array.isArray(summary.asset_hits) ? summary.asset_hits.join(', ') : '';
    const caseHits = Array.isArray(summary.case_hits) ? summary.case_hits.join(', ') : '';
    return `
      <article class="section-block">
        <h3>${escapeHtml(t('reportRetrievalSummaryTitle'))}</h3>
        <div class="key-line-list">
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('reportRetrievalQueryLabel'))}</div><div>${escapeHtml(summary.query || '--')}</div></div>
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('reportRetrievalAssetHitsLabel'))}</div><div>${escapeHtml(assetHits || t('reportNoneShort'))}</div></div>
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('reportRetrievalCaseHitsLabel'))}</div><div>${escapeHtml(caseHits || t('reportNoneShort'))}</div></div>
        </div>
        ${summary.context_digest?.length ? `<ul>${summary.context_digest.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>` : `<div class="empty-state">${escapeHtml(t('reportRetrievalEmpty'))}</div>`}
      </article>
    `;
  }

  function buildEvidenceGroups(payload) {
    const groups = [];
    const evidenceBySection = payload.evidence_by_section || {};
    Object.entries(evidenceBySection).forEach(([section, items]) => {
      if (Array.isArray(items) && items.length) {
        groups.push({ title: format('reportEvidenceTitleTemplate', { section }), items });
      }
    });
    const citations = payload.citations || {};
    Object.entries(citations).forEach(([key, items]) => {
      if (Array.isArray(items) && items.length) {
        groups.push({ title: t(EVIDENCE_SECTION_KEYS[key], format('reportEvidenceFallbackTitle', { key })), items });
      }
    });
    const titleCitations = payload.title_citations || {};
    Object.entries(titleCitations).slice(0, 3).forEach(([title, items]) => {
      if (Array.isArray(items) && items.length) {
        groups.push({ title: format('reportEvidenceTitleByHeadline', { title }), items });
      }
    });
    return groups;
  }

  function renderEvidenceSection(payload) {
    const groups = buildEvidenceGroups(payload);
    return `
      <article class="section-block">
        <h3>${escapeHtml(t('reportEvidenceCollectionTitle'))}</h3>
        ${groups.length ? groups.map((group) => renderCitationList(group.items, group.title)).join('') : `<div class="empty-state">${escapeHtml(t('reportEvidenceCollectionEmpty'))}</div>`}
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

  function formatFeedbackTargetLabel(targetKey) {
    if (targetKey === 'report') return t('feedbackTargetReport');
    const titleMatch = String(targetKey || '').match(/^title_candidates\[(\d+)\]$/);
    if (titleMatch) {
      return format('feedbackTargetTitle', { index: Number(titleMatch[1]) + 1 });
    }
    const noteMatch = String(targetKey || '').match(/^note_cards\[(\d+)\]$/);
    if (noteMatch) {
      return format('feedbackTargetNoteCard', { index: Number(noteMatch[1]) + 1 });
    }
    const riskMatch = String(targetKey || '').match(/^risk_notes\[(\d+)\]$/);
    if (riskMatch) {
      return format('feedbackTargetRiskNote', { index: Number(riskMatch[1]) + 1 });
    }
    return String(targetKey || t('feedbackTargetReport'));
  }

  function renderFeedbackSignalGroup(title, counts, labels = {}) {
    const entries = Object.entries(counts || {}).filter(([, count]) => Number(count || 0) > 0);
    if (!entries.length) return '';
    return `
      <div class="key-line-list">
        <div class="key-line"><div class="key-line-title">${escapeHtml(title)}</div><div class="filter-chip-row">${entries.map(([key, count]) => `<span class="feedback-chip">${escapeHtml(labels[key] || key)} ${count}</span>`).join('')}</div></div>
      </div>
    `;
  }

  function renderFeedbackRecordSignals(item) {
    const chips = [];
    if (item.adopted !== null && item.adopted !== undefined) {
      chips.push(`${t('feedbackAdoptedLabel')} ${item.adopted ? t('feedbackBooleanYes') : t('feedbackBooleanNo')}`);
    }
    if (item.title_usable !== null && item.title_usable !== undefined) {
      chips.push(`${t('feedbackTitleUsableLabel')} ${item.title_usable ? t('feedbackBooleanYes') : t('feedbackBooleanNo')}`);
    }
    if (item.selected_note_card_key) {
      chips.push(`${t('feedbackSelectedNoteCardLabel')} ${formatFeedbackTargetLabel(item.selected_note_card_key)}`);
    }
    if (item.needs_rewrite !== null && item.needs_rewrite !== undefined) {
      chips.push(`${t('feedbackNeedsRewriteLabel')} ${item.needs_rewrite ? t('feedbackBooleanYes') : t('feedbackBooleanNo')}`);
    }
    if (!chips.length) return '';
    return `<div class="filter-chip-row">${chips.map((chip) => `<span class="feedback-chip">${escapeHtml(chip)}</span>`).join('')}</div>`;
  }

  function renderFeedbackSummarySection() {
    const items = state.currentFeedback.items || [];
    const summary = state.currentFeedback.summary || {};
    const signals = state.currentFeedback.signals || {};
    return `
      <article class="section-block">
        <h3>${escapeHtml(t('feedbackSummaryTitle'))}</h3>
        <div class="filter-chip-row">
          ${RATING_OPTIONS.map((option) => `<span class="feedback-chip ${option.value === 'useful' ? 'is-strong' : ''}">${escapeHtml(option.label)} ${summary[option.value] || 0}</span>`).join('')}
        </div>
        ${renderFeedbackSignalGroup(t('feedbackAdoptedLabel'), signals.adopted, { yes: t('feedbackBooleanYes'), no: t('feedbackBooleanNo') })}
        ${renderFeedbackSignalGroup(t('feedbackTitleUsableLabel'), signals.title_usable, { yes: t('feedbackBooleanYes'), no: t('feedbackBooleanNo') })}
        ${renderFeedbackSignalGroup(t('feedbackNeedsRewriteLabel'), signals.needs_rewrite, { yes: t('feedbackBooleanYes'), no: t('feedbackBooleanNo') })}
        ${renderFeedbackSignalGroup(t('feedbackSelectedNoteCardLabel'), signals.selected_note_cards, Object.fromEntries(Object.keys(signals.selected_note_cards || {}).map((key) => [key, formatFeedbackTargetLabel(key)])))}
        ${items.length ? items.slice(0, 4).map((item) => `
          <div class="feedback-record">
            <strong>${escapeHtml(formatFeedbackTargetLabel(item.target_key))}</strong>
            ${renderFeedbackRecordSignals(item)}
            <p>${escapeHtml(item.comment || t('feedbackDefaultComment'))}</p>
          </div>
        `).join('') : `<div class="empty-state">${escapeHtml(t('feedbackHistoryEmpty'))}</div>`}
      </article>
    `;
  }

  function renderVersionSection(report, payload) {
    return `
      <article class="section-block">
        <h3>${escapeHtml(t('versionInfoTitle'))}</h3>
        <div class="key-line-list">
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('versionCurrentLabel'))}</div><div>${payload.version || 1}</div></div>
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('versionCountLabel'))}</div><div>${report.version_count || 1}</div></div>
          <div class="key-line"><div class="key-line-title">${escapeHtml(t('versionCreatedAtLabel'))}</div><div>${formatDate(report.created_at)}</div></div>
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
    const targets = [{ value: 'report::report', label: t('feedbackTargetReport') }];
    (payload.title_candidates || []).slice(0, 6).forEach((_, index) => {
      targets.push({ value: `title_candidate::title_candidates[${index}]`, label: format('feedbackTargetTitle', { index: index + 1 }) });
    });
    (payload.note_cards || []).slice(0, 4).forEach((_, index) => {
      targets.push({ value: `note_card::note_cards[${index}]`, label: format('feedbackTargetNoteCard', { index: index + 1 }) });
    });
    (payload.risk_notes || []).slice(0, 4).forEach((_, index) => {
      targets.push({ value: `risk_note::risk_notes[${index}]`, label: format('feedbackTargetRiskNote', { index: index + 1 }) });
    });
    return targets;
  }

  function buildFeedbackSelectedNoteCardOptions(payload) {
    const options = [{ value: '', label: t('feedbackSelectedNoteCardEmpty') }];
    (payload.note_cards || []).slice(0, 6).forEach((_, index) => {
      options.push({ value: `note_cards[${index}]`, label: format('feedbackTargetNoteCard', { index: index + 1 }) });
    });
    return options;
  }

  function renderFeedbackPanel(report, payload) {
    const targets = buildFeedbackTargetOptions(payload);
    const noteCardOptions = buildFeedbackSelectedNoteCardOptions(payload);
    return `
      <article class="feedback-card">
        <div class="feedback-block-title">${escapeHtml(t('feedbackPanelTitle'))}</div>
        <p>${escapeHtml(t('feedbackPanelDescription'))}</p>
        <form class="feedback-form">
          <label>
            <span class="field-label">${escapeHtml(t('feedbackTargetLabel'))}</span>
            <select class="text-input text-select" name="target">
              ${targets.map((item) => `<option value="${item.value}">${escapeHtml(item.label)}</option>`).join('')}
            </select>
          </label>
          <label>
            <span class="field-label">${escapeHtml(t('feedbackResultLabel'))}</span>
            <select class="text-input text-select" name="rating">
              ${RATING_OPTIONS.map((item) => `<option value="${item.value}">${escapeHtml(item.label)}</option>`).join('')}
            </select>
          </label>
          <label>
            <span class="field-label">${escapeHtml(t('feedbackAdoptedLabel'))}</span>
            <select class="text-input text-select" name="adopted">
              <option value="">${escapeHtml(t('feedbackBooleanUnset'))}</option>
              <option value="true">${escapeHtml(t('feedbackBooleanYes'))}</option>
              <option value="false">${escapeHtml(t('feedbackBooleanNo'))}</option>
            </select>
          </label>
          <label>
            <span class="field-label">${escapeHtml(t('feedbackTitleUsableLabel'))}</span>
            <select class="text-input text-select" name="title_usable">
              <option value="">${escapeHtml(t('feedbackBooleanUnset'))}</option>
              <option value="true">${escapeHtml(t('feedbackBooleanYes'))}</option>
              <option value="false">${escapeHtml(t('feedbackBooleanNo'))}</option>
            </select>
          </label>
          <label>
            <span class="field-label">${escapeHtml(t('feedbackSelectedNoteCardLabel'))}</span>
            <select class="text-input text-select" name="selected_note_card_key">
              ${noteCardOptions.map((item) => `<option value="${item.value}">${escapeHtml(item.label)}</option>`).join('')}
            </select>
          </label>
          <label>
            <span class="field-label">${escapeHtml(t('feedbackNeedsRewriteLabel'))}</span>
            <select class="text-input text-select" name="needs_rewrite">
              <option value="">${escapeHtml(t('feedbackBooleanUnset'))}</option>
              <option value="true">${escapeHtml(t('feedbackBooleanYes'))}</option>
              <option value="false">${escapeHtml(t('feedbackBooleanNo'))}</option>
            </select>
          </label>
          <label>
            <span class="field-label">${escapeHtml(t('feedbackCommentLabel'))}</span>
            <textarea class="text-area compact-area" name="comment" placeholder="${escapeHtml(t('feedbackCommentPlaceholder'))}"></textarea>
          </label>
          <div class="action-row action-row--tight">
            <button class="primary-btn fit-btn" type="submit">${escapeHtml(t('feedbackCreateLabel'))}</button>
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
    const raw = (candidates[0] || t('reportSummaryFallback')).replace(/\s+/g, ' ').trim();
    if (!raw) return t('reportSummaryFallback');
    const sentences = raw.split(/(?<=[\u3002\uff01\uff1f!?])/).map((item) => item.trim()).filter(Boolean);
    let picked = '';
    for (const sentence of sentences) {
      if ((picked + sentence).length > 280 && picked) break;
      picked += sentence;
      if (picked.length >= 220 && /[\u3002\uff01\uff1f!?]$/.test(sentence)) break;
    }
    const summary = (picked || sentences.slice(0, 3).join('') || raw).trim() || t('reportSummaryFallback');
    return raw.length > summary.length ? `${summary}…` : summary;
  }

  function renderReport(report) {
    const isEmpty = !report;
    el.reportShell?.classList.toggle('is-empty', isEmpty);
    renderReportTabState();

    if (!report) {
      el.reportHeroTitle.textContent = t('reportEmptyTitle');
      el.reportHeroSummary.textContent = t('reportEmptyHeroDescription');
      el.reportScore.textContent = '0';
      el.reportVersion.textContent = t('reportVersionPending');
      el.reportHotspots.innerHTML = '';
      el.reportMetricAngles.textContent = '0';
      el.reportMetricTitles.textContent = '0';
      el.reportMetricNotes.textContent = '0';
      el.reportFeedbackCount.textContent = '0';
      el.reportPrimaryMain.innerHTML = `<article class="primary-showcase primary-showcase--empty"><div class="section-tag">${escapeHtml(t('reportOverviewEmptyTag'))}</div><h3>${escapeHtml(t('reportOverviewEmptyTitle'))}</h3><p>${escapeHtml(t('reportOverviewEmptyDescription'))}</p></article>`;
      el.reportOverviewSide.innerHTML = `<article class="section-block"><h3>${escapeHtml(t('reportOverviewExplainTitle'))}</h3><div class="empty-state">${escapeHtml(t('reportOverviewExplainEmpty'))}</div></article>`;
      el.reportCardsSections.innerHTML = `<article class="section-block"><h3>${escapeHtml(t('reportTabCards'))}</h3><div class="empty-state">${escapeHtml(t('reportNoteCardsEmpty'))}</div></article>`;
      el.reportEvidenceSections.innerHTML = `<article class="section-block"><h3>${escapeHtml(t('reportEvidenceAndBasisTitle'))}</h3><div class="empty-state">${escapeHtml(t('reportEvidenceAndBasisEmpty'))}</div></article>`;
      el.reportFeedbackPanel.innerHTML = `<article class="feedback-card feedback-card--empty"><div class="feedback-block-title">${escapeHtml(t('reportFeedbackPanelEmptyTitle'))}</div><p>${escapeHtml(t('reportFeedbackPanelEmptyDescription'))}</p></article>`;
      el.reportFeedbackSections.innerHTML = `<article class="section-block"><h3>${escapeHtml(t('reportFeedbackAndVersionTitle'))}</h3><div class="empty-state">${escapeHtml(t('reportFeedbackAndVersionEmpty'))}</div></article>`;
      el.reportContextPanel.open = false;
      el.reportContextPanel.innerHTML = `<summary>${escapeHtml(t('reportContextSummary'))}</summary><div class="muted-block">${escapeHtml(t('reportContextEmpty'))}</div>`;
      return;
    }

    const payload = report.payload || {};
    const bestNote = payload.note_cards?.[0] || null;
    const feedbackCount = sumFeedback(state.currentFeedback.summary);

    el.reportHeroTitle.textContent = report.title;
    el.reportHeroSummary.textContent = getReportHeroSummary(report, payload);
    el.reportScore.textContent = String(Math.round(payload.score_summary?.overall_score || payload.grounding_score || 0));
    el.reportVersion.textContent = format('reportVersionText', { version: payload.version || 1, count: report.version_count || 1 });
    el.reportHotspots.innerHTML = (payload.hotspots || []).map((item) => `<span class="tag">${escapeHtml(item)}</span>`).join('');
    el.reportMetricAngles.textContent = String((payload.content_angles || []).length);
    el.reportMetricTitles.textContent = String((payload.title_candidates || []).length);
    el.reportMetricNotes.textContent = String((payload.note_cards || []).length);
    el.reportFeedbackCount.textContent = String(feedbackCount);

    el.reportPrimaryMain.innerHTML = renderBestNote(bestNote);
    el.reportOverviewSide.innerHTML = [
      renderTitleCandidates(payload),
      renderAngleSection(payload),
      renderOverviewSupport(report, payload),
    ].join('');
    el.reportCardsSections.innerHTML = renderAllNoteCards(payload);
    el.reportEvidenceSections.innerHTML = renderEvidenceCollection(report, payload);
    el.reportFeedbackPanel.innerHTML = renderFeedbackPanel(report, payload);
    el.reportFeedbackSections.innerHTML = renderFeedbackCollection(report, payload);

    const rewrites = Object.entries(payload.input_rewrites || {});
    el.reportContextPanel.open = false;
    el.reportContextPanel.innerHTML = `
      <summary>${escapeHtml(t('reportContextSummary'))}</summary>
      <div class="section-block">
        <h3>${escapeHtml(t('reportContextSnapshotTitle'))}</h3>
        <p>${escapeHtml(payload.context_snapshot || t('reportContextSnapshotEmpty'))}</p>
      </div>
      <div class="section-block">
        <h3>${escapeHtml(t('reportInputRewriteTitle'))}</h3>
        ${rewrites.length ? rewrites.map(([key, item]) => `
          <div class="key-line">
            <div class="key-line-title">${escapeHtml(formatScoreBreakdownLabel(key))}</div>
            <div>${escapeHtml(item.rewritten || item.original || '--')}</div>
          </div>
        `).join('') : `<div class="muted-block">${escapeHtml(t('reportInputRewriteEmpty'))}</div>`}
      </div>
    `;
  }

  return { renderReport };
}
