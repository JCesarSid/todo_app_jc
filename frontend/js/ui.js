/**
 * ui.js — Shared UI utilities
 * Toast notifications and confirmation modal.
 */

// ── Toast ────────────────────────────────────────────────────────────────────

let toastContainer = null;

function getToastContainer() {
  if (!toastContainer) {
    toastContainer = document.createElement('div');
    toastContainer.className = 'toast-container';
    toastContainer.setAttribute('aria-live', 'polite');
    toastContainer.setAttribute('aria-atomic', 'false');
    document.body.appendChild(toastContainer);
  }
  return toastContainer;
}

/**
 * Show a toast notification.
 * @param {'success'|'error'|'info'} type
 * @param {string} message
 * @param {number} duration - ms before auto-dismiss (default 3000)
 */
export function showToast(type, message, duration = 3000) {
  const container = getToastContainer();
  const toast = document.createElement('div');
  toast.className = `toast toast--${type}`;
  toast.textContent = message;
  toast.setAttribute('role', 'status');

  container.appendChild(toast);

  setTimeout(() => {
    toast.style.animation = 'fadeOut 0.4s ease forwards';
    setTimeout(() => toast.remove(), 400);
  }, duration);
}

// ── Confirm Modal ─────────────────────────────────────────────────────────────

/**
 * Opens a confirmation dialog and returns a Promise<boolean>.
 * @param {{ title?: string, message: string, danger?: boolean, confirmLabel?: string, cancelLabel?: string }} opts
 * @returns {Promise<boolean>}
 */
export function openConfirmModal({ title = 'Confirm', message, danger = false, confirmLabel, cancelLabel } = {}) {
  return new Promise((resolve) => {
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.setAttribute('role', 'dialog');
    overlay.setAttribute('aria-modal', 'true');
    overlay.setAttribute('aria-labelledby', 'modal-title');

    const confirmText = confirmLabel ?? (danger ? '🗑️ DELETE' : '✅ CONFIRM');
    const cancelText  = cancelLabel  ?? 'CANCEL';

    overlay.innerHTML = `
      <div class="modal" style="max-width:420px">
        <h2 class="modal__title" id="modal-title">${title}</h2>
        <p style="font-family:var(--font-body);font-size:0.95rem;color:rgba(255,255,255,0.7);line-height:1.5;margin-bottom:1.75rem">
          ${message}
        </p>
        <div class="flex gap-2" style="justify-content:flex-end">
          <button class="btn btn--ghost" id="modal-cancel">${cancelText}</button>
          <button class="btn ${danger ? 'btn--danger' : 'btn--primary'}" id="modal-confirm">${confirmText}</button>
        </div>
      </div>
    `;

    document.body.appendChild(overlay);

    const cleanup = (result) => {
      overlay.style.animation = 'none';
      overlay.style.opacity = '0';
      overlay.style.transition = 'opacity 0.15s';
      setTimeout(() => overlay.remove(), 150);
      resolve(result);
    };

    overlay.querySelector('#modal-confirm').addEventListener('click', () => cleanup(true));
    overlay.querySelector('#modal-cancel').addEventListener('click',  () => cleanup(false));

    // Close on backdrop click
    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) cleanup(false);
    });

    // Close on Escape
    const handleKey = (e) => {
      if (e.key === 'Escape') { document.removeEventListener('keydown', handleKey); cleanup(false); }
    };
    document.addEventListener('keydown', handleKey);

    // Focus confirm button
    overlay.querySelector('#modal-confirm').focus();
  });
}

// ── Live clock ────────────────────────────────────────────────────────────────

/**
 * Starts a live clock in the given element.
 * @param {HTMLElement} el
 */
export function startClock(el) {
  const tick = () => {
    const now = new Date();
    const hh  = String(now.getHours()).padStart(2, '0');
    const mm  = String(now.getMinutes()).padStart(2, '0');
    const ss  = String(now.getSeconds()).padStart(2, '0');
    el.textContent = `${hh}:${mm}:${ss}`;
  };
  tick();
  return setInterval(tick, 1000);
}
