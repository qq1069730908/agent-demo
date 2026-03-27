import { createCopyRuntime, TEXT } from './demo-config.js?v=20260324i';
import { boot } from './demo-runtime-v2.js?v=20260324i';

const { t, format } = createCopyRuntime(TEXT);

void ['navKnowledge', 'feedbackCreateLabel'];

window.__followupDirectBusy = false;

window.__followupDirectProbe = (stage = 'click') => {
  const status = document.getElementById('followup-status');
  if (!status) return;
  status.hidden = false;
  status.classList.remove('is-error');
  status.textContent = format('followupStatusCaptured', { stage });
};

window.__followupDirectSubmit = async (event) => {
  event?.preventDefault?.();
  event?.stopPropagation?.();
  if (window.__followupDirectBusy) return false;

  const status = document.getElementById('followup-status');
  if (typeof window.__demoHandleFollowupSubmit === 'function') {
    window.__followupDirectBusy = true;
    try {
      window.__demoHandleFollowupSubmit(event);
    } finally {
      window.__followupDirectBusy = false;
    }
    return false;
  }

  if (status) {
    status.hidden = false;
    status.classList.add('is-error');
    status.textContent = t('followupOptimizeFailed');
  }
  return false;
};

window.__followupPointerSubmit = (event) => {
  window.__followupDirectProbe('pointerdown');
  if (window.__followupDirectBusy) return false;
  setTimeout(() => {
    void window.__followupDirectSubmit(event);
  }, 0);
  return false;
};

boot().catch((error) => {
  console.error(error);
  const existing = document.getElementById('boot-error-banner');
  if (existing) existing.remove();
  const banner = document.createElement('div');
  banner.id = 'boot-error-banner';
  banner.style.cssText = 'position:fixed;left:24px;right:24px;top:24px;z-index:99999;padding:16px 20px;border-radius:18px;background:#fff1f2;border:1px solid rgba(190,24,93,.12);color:#9f1239;font:600 14px/1.6 "Segoe UI",sans-serif;box-shadow:0 24px 60px rgba(15,23,42,.12)';
  banner.textContent = format('bootError', { error: error?.message || error });
  document.body.appendChild(banner);
});
