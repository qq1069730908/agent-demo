import { boot } from './demo-runtime-v2.js?v=20260322bd';

void ['navKnowledge', 'feedbackCreateLabel'];


window.__followupDirectBusy = false;

window.__followupDirectProbe = (stage = 'click') => {
  const status = document.getElementById('followup-status');
  if (!status) return;
  status.hidden = false;
  status.classList.remove('is-error');
  status.textContent = `\u6d4f\u89c8\u5668\u5df2\u6355\u83b7${stage}\u4e8b\u4ef6...`;
};

window.__followupDirectSubmit = async (event) => {
  event?.preventDefault?.();
  event?.stopPropagation?.();
  if (window.__followupDirectBusy) return false;
  const status = document.getElementById('followup-status');
  const button = document.getElementById('followup-btn');
  const input = document.getElementById('followup-input');
  const select = document.getElementById('followup-report-select');
  const chatList = document.getElementById('chat-list');
  const reportId = (select?.value || '').trim();
  const prompt = (input?.value || '').trim();
  if (status) {
    status.hidden = false;
    status.classList.remove('is-error');
    status.textContent = `\u5df2\u6536\u5230\u63d0\u4ea4\uff0creportId=${reportId || '\u7a7a'}\uff0c\u8f93\u5165\u957f\u5ea6=${prompt.length}`;
  }
  if (!reportId) {
    if (status) {
      status.hidden = false;
      status.classList.add('is-error');
      status.textContent = '\u8bf7\u5148\u9009\u62e9\u4e00\u4efd\u62a5\u544a\u3002';
    }
    return false;
  }
  if (!prompt) {
    if (status) {
      status.hidden = false;
      status.classList.add('is-error');
      status.textContent = '\u8bf7\u8f93\u5165\u8981\u7ee7\u7eed\u4f18\u5316\u7684\u65b9\u5411\u3002';
    }
    return false;
  }
  try {
    window.__followupDirectBusy = true;
    if (button) {
      button.disabled = true;
      button.textContent = '\u6b63\u5728\u751f\u6210\u8ffd\u95ee\u7248\u672c...';
    }
    if (status) {
      status.hidden = false;
      status.classList.remove('is-error');
      status.textContent = '\u6b63\u5728\u751f\u6210\u8ffd\u95ee\u7248\u672c\uff0c\u8bf7\u7a0d\u5019...';
    }
    const response = await fetch(`/reports/${reportId}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ prompt }),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.detail || data.message || '\u8ffd\u95ee\u4f18\u5316\u5931\u8d25');
    }
    if (chatList) {
      const messages = Array.isArray(data.messages) ? data.messages : [];
      chatList.innerHTML = messages.length
        ? messages.map((item) => `\n          <article class="chat-item ${item.role === 'assistant' ? 'is-assistant' : 'is-user'}">\n            <div class="chat-role">${item.role === 'assistant' ? '\u7cfb\u7edf' : '\u7528\u6237'}</div>\n            <div class="chat-body">${String(item.content || '').replace(/[&<>\"]/g, (m) => ({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}[m]))}</div>\n            <div class="chat-time">${String(item.created_at || '')}</div>\n          </article>`).join('')
        : '<div class="empty-state">\u6682\u65e0\u8ffd\u95ee\u8bb0\u5f55\u3002</div>';
    }
    if (input) input.value = '';
    if (status) {
      status.hidden = false;
      status.classList.remove('is-error');
      status.textContent = '\u5df2\u751f\u6210\u65b0\u7684\u8ffd\u95ee\u7248\u672c\u3002';
    }
    if (typeof window.__demoRefreshAfterFollowup === 'function') {
      try { await window.__demoRefreshAfterFollowup(reportId); } catch {}
    }
  } catch (error) {
    if (status) {
      status.hidden = false;
      status.classList.add('is-error');
      status.textContent = error?.message || '\u8ffd\u95ee\u4f18\u5316\u5931\u8d25';
    }
  } finally {
    window.__followupDirectBusy = false;
    if (button) {
      button.disabled = false;
      button.textContent = '\u5f00\u59cb\u8ffd\u95ee\u4f18\u5316';
    }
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
  banner.textContent = `页面初始化失败：${error?.message || error}`;
  document.body.appendChild(banner);
});


