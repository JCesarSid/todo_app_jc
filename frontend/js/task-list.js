/**
 * task-list.js — Task List view
 * Paginated grid of tasks with filters, inline status update, edit and delete.
 */

import { getTasks, patchTask, deleteTask } from './api.js';
import { navigate }                         from './router.js';
import { showToast, openConfirmModal }      from './ui.js';

// ── State ───────────────────────────────────────────────────────────────────
let currentFilters = { module: '', priority: '', status: '', page: 1, page_size: 12 };
let isLoading      = false;

// ── Render ──────────────────────────────────────────────────────────────────

export async function renderTaskList(container) {
  // Build the page shell (filters + grid area)
  container.innerHTML = `
    <div class="page page--wide">

      <!-- Header -->
      <div class="flex" style="align-items:center;justify-content:space-between;margin-bottom:0.25rem">
        <div>
          <h1 class="section-title">⚡ THE TIMELINE</h1>
          <p class="section-subtitle">Your mission log — Hill Valley HQ</p>
        </div>
        <a href="#/new" class="btn btn--primary">🚀 NEW MISSION</a>
      </div>

      <!-- Summary bar -->
      <div id="summary-bar" class="summary-bar"></div>

      <!-- Filters -->
      <div class="task-filters" id="filters-panel">
        <div class="form-group">
          <label for="f-module">Module</label>
          <input type="text" id="f-module" placeholder="e.g. Auth" value="${currentFilters.module}" />
        </div>
        <div class="form-group">
          <label for="f-priority">Priority</label>
          <select id="f-priority">
            <option value="">All priorities</option>
            <option value="low"      ${currentFilters.priority==='low'?'selected':''}>🟢 Low</option>
            <option value="medium"   ${currentFilters.priority==='medium'?'selected':''}>🟡 Medium</option>
            <option value="high"     ${currentFilters.priority==='high'?'selected':''}>🟠 High</option>
            <option value="critical" ${currentFilters.priority==='critical'?'selected':''}>🔴 Critical</option>
          </select>
        </div>
        <div class="form-group">
          <label for="f-status">Status</label>
          <select id="f-status">
            <option value="">All statuses</option>
            <option value="todo"        ${currentFilters.status==='todo'?'selected':''}>📋 To Do</option>
            <option value="in_progress" ${currentFilters.status==='in_progress'?'selected':''}>⚡ In Progress</option>
            <option value="in_review"   ${currentFilters.status==='in_review'?'selected':''}>🔍 In Review</option>
            <option value="done"        ${currentFilters.status==='done'?'selected':''}>✅ Done</option>
            <option value="cancelled"   ${currentFilters.status==='cancelled'?'selected':''}>❌ Cancelled</option>
          </select>
        </div>
        <div class="filter-actions">
          <button class="btn btn--secondary btn--sm" id="btn-apply-filter">APPLY</button>
          <button class="btn btn--ghost btn--sm" id="btn-clear-filter">CLEAR</button>
        </div>
      </div>

      <!-- Tasks grid area -->
      <div id="tasks-area"></div>

      <!-- Pagination -->
      <div id="pagination-area"></div>

    </div>
  `;

  bindFilterEvents(container);
  await loadTasks(container);
}

// ── Data loading ─────────────────────────────────────────────────────────────

async function loadTasks(container) {
  if (isLoading) return;
  isLoading = true;

  const area = container.querySelector('#tasks-area');
  area.innerHTML = `<div class="loader-center"><div class="spinner"></div></div>`;

  try {
    const result = await getTasks(currentFilters);
    renderSummary(container, result);
    renderGrid(container, result);
    renderPagination(container, result);
  } catch (err) {
    area.innerHTML = `
      <div class="alert alert--error" style="margin-top:1rem">
        ⚠️ Failed to load tasks: ${err.message}
      </div>`;
  } finally {
    isLoading = false;
  }
}

// ── Summary bar ──────────────────────────────────────────────────────────────

function renderSummary(container, result) {
  const bar = container.querySelector('#summary-bar');
  if (!bar || !result.items) { bar && (bar.innerHTML = ''); return; }

  const items = result.items;
  const counts = {
    total:       result.total,
    todo:        items.filter(t => t.status === 'todo').length,
    in_progress: items.filter(t => t.status === 'in_progress').length,
    done:        items.filter(t => t.status === 'done').length,
    critical:    items.filter(t => t.priority === 'critical').length,
  };

  bar.innerHTML = `
    <div class="summary-item">
      <span class="summary-item__count">${result.total}</span>
      <span class="summary-item__label">Total</span>
    </div>
    <div class="summary-item">
      <span class="summary-item__count" style="color:var(--neon-white)">${counts.todo}</span>
      <span class="summary-item__label">To Do</span>
    </div>
    <div class="summary-item">
      <span class="summary-item__count" style="color:var(--neon-blue);text-shadow:var(--glow-blue)">${counts.in_progress}</span>
      <span class="summary-item__label">In Progress</span>
    </div>
    <div class="summary-item">
      <span class="summary-item__count" style="color:var(--neon-green);text-shadow:var(--glow-green)">${counts.done}</span>
      <span class="summary-item__label">Done</span>
    </div>
    <div class="summary-item">
      <span class="summary-item__count" style="color:var(--neon-red);text-shadow:var(--glow-red)">${counts.critical}</span>
      <span class="summary-item__label">Critical</span>
    </div>
  `;
}

// ── Task grid ─────────────────────────────────────────────────────────────────

function renderGrid(container, result) {
  const area = container.querySelector('#tasks-area');

  if (!result.items || result.items.length === 0) {
    area.innerHTML = `
      <div class="empty-state">
        <span class="empty-state__icon">🚗</span>
        <div class="empty-state__title">No missions found</div>
        <p class="empty-state__text">
          The timeline is empty.<br>
          <a href="#/new" style="color:var(--neon-orange)">Launch your first mission →</a>
        </p>
      </div>`;
    return;
  }

  const cards = result.items.map(task => taskCardHTML(task)).join('');
  area.innerHTML = `<div class="task-grid">${cards}</div>`;

  // Bind card events
  bindCardEvents(container, area);
}

// ── Task card HTML ────────────────────────────────────────────────────────────

function taskCardHTML(task) {
  const statusLabel = {
    todo:        '📋 Todo',
    in_progress: '⚡ In Progress',
    in_review:   '🔍 In Review',
    done:        '✅ Done',
    cancelled:   '❌ Cancelled',
  };

  const createdAt  = formatDate(task.created_at);
  const isCritical = task.priority === 'critical';

  return `
    <div class="task-card task-card--${task.status} ${isCritical ? 'task-card--critical' : ''}"
         data-task-id="${task.id}">

      <div class="task-card__header">
        <span class="task-card__module">${escHtml(task.module)}</span>
        <span class="task-card__id">#${task.id}</span>
      </div>

      <p class="task-card__description">${escHtml(task.description)}</p>

      <div class="task-card__badges">
        <span class="badge badge--${task.status}">${statusLabel[task.status] ?? task.status}</span>
        <span class="badge badge--${task.priority}">${capitalize(task.priority)}</span>
        <span class="badge badge--${task.difficulty}">${capitalize(task.difficulty)}</span>
      </div>

      <div class="task-card__stats">
        <div class="task-stat">
          <span class="task-stat__label">Est. hrs</span>
          <span class="task-stat__value">${task.estimation_hours ?? 0}</span>
        </div>
        <div class="task-stat">
          <span class="task-stat__label">Actual hrs</span>
          <span class="task-stat__value">${task.actual_working_hours ?? 0}</span>
        </div>
        <div class="task-stat">
          <span class="task-stat__label">Points</span>
          <span class="task-stat__value">${task.points ?? 0}</span>
        </div>
      </div>

      ${task.notes
        ? `<div class="task-card__notes">${escHtml(task.notes)}</div>`
        : ''}

      <div class="task-card__footer">
        <span class="task-card__date">${createdAt}</span>

        <div class="task-card__actions">
          <!-- Quick status change -->
          <select class="status-select" data-action="status" aria-label="Change status">
            ${statusOptionsInline(task.status)}
          </select>

          <!-- Edit -->
          <button class="btn btn--secondary btn--sm"
                  data-action="edit"
                  title="Edit task">✏️</button>

          <!-- Delete -->
          <button class="btn btn--danger btn--sm"
                  data-action="delete"
                  title="Delete task">🗑️</button>
        </div>
      </div>
    </div>
  `;
}

function statusOptionsInline(selected) {
  const opts = [
    { value: 'todo',        label: '📋 Todo' },
    { value: 'in_progress', label: '⚡ In Prog.' },
    { value: 'in_review',   label: '🔍 Review' },
    { value: 'done',        label: '✅ Done' },
    { value: 'cancelled',   label: '❌ Cancel' },
  ];
  return opts.map(o =>
    `<option value="${o.value}" ${o.value === selected ? 'selected' : ''}>${o.label}</option>`
  ).join('');
}

// ── Card events ───────────────────────────────────────────────────────────────

function bindCardEvents(container, gridArea) {
  // Event delegation on the grid
  gridArea.addEventListener('change', async (e) => {
    const el = e.target;
    if (el.dataset.action !== 'status') return;

    const card   = el.closest('[data-task-id]');
    const taskId = Number(card?.dataset.taskId);
    const status = el.value;
    if (!taskId) return;

    el.disabled = true;
    try {
      await patchTask(taskId, { status });
      showToast('success', `Status updated → ${status.replace('_', ' ')}`);
      // Update card class
      card.className = card.className.replace(/task-card--\S+/g, '').trim();
      card.classList.add(`task-card--${status}`);
      // Update badge
      const badge = card.querySelector('.badge--todo, .badge--in_progress, .badge--in_review, .badge--done, .badge--cancelled');
      if (badge) {
        badge.className = `badge badge--${status}`;
        const labels = { todo:'📋 Todo', in_progress:'⚡ In Progress', in_review:'🔍 In Review', done:'✅ Done', cancelled:'❌ Cancelled' };
        badge.textContent = labels[status] ?? status;
      }
    } catch (err) {
      showToast('error', `Failed: ${err.message}`);
      // Revert
      el.value = el.dataset.prev ?? el.value;
    } finally {
      el.disabled = false;
    }
  });

  gridArea.addEventListener('click', async (e) => {
    const btn    = e.target.closest('[data-action]');
    if (!btn) return;
    const action = btn.dataset.action;
    const card   = btn.closest('[data-task-id]');
    const taskId = Number(card?.dataset.taskId);
    if (!taskId) return;

    if (action === 'edit') {
      navigate(`/edit/${taskId}`);
    }

    if (action === 'delete') {
      const confirmed = await openConfirmModal({
        title:   '⚠️ DELETE MISSION',
        message: `Are you sure you want to erase mission #${taskId} from the timeline? This cannot be undone.`,
        danger:  true,
      });
      if (!confirmed) return;

      btn.disabled = true;
      try {
        await deleteTask(taskId);
        showToast('success', `Mission #${taskId} erased.`);
        card.style.transition = 'opacity 0.3s, transform 0.3s';
        card.style.opacity    = '0';
        card.style.transform  = 'scale(0.95)';
        setTimeout(() => {
          card.remove();
          // Reload summary
          loadTasks(container);
        }, 320);
      } catch (err) {
        showToast('error', `Failed to delete: ${err.message}`);
        btn.disabled = false;
      }
    }
  });
}

// ── Pagination ────────────────────────────────────────────────────────────────

function renderPagination(container, result) {
  const area = container.querySelector('#pagination-area');
  const total = result.total ?? 0;
  const ps    = currentFilters.page_size;
  const page  = currentFilters.page;
  const pages = Math.ceil(total / ps);

  if (pages <= 1) { area.innerHTML = ''; return; }

  const prevDisabled = page <= 1;
  const nextDisabled = page >= pages;

  area.innerHTML = `
    <div class="pagination">
      <button class="btn btn--ghost btn--sm"
              id="btn-prev"
              ${prevDisabled ? 'disabled' : ''}>
        ← PREV
      </button>
      <span class="pagination__info">
        Page ${page} of ${pages} &nbsp;·&nbsp; ${total} missions
      </span>
      <button class="btn btn--ghost btn--sm"
              id="btn-next"
              ${nextDisabled ? 'disabled' : ''}>
        NEXT →
      </button>
    </div>`;

  area.querySelector('#btn-prev')?.addEventListener('click', () => {
    currentFilters.page--;
    loadTasks(container);
  });

  area.querySelector('#btn-next')?.addEventListener('click', () => {
    currentFilters.page++;
    loadTasks(container);
  });
}

// ── Filter events ─────────────────────────────────────────────────────────────

function bindFilterEvents(container) {
  container.querySelector('#btn-apply-filter').addEventListener('click', () => {
    currentFilters.module   = container.querySelector('#f-module').value.trim();
    currentFilters.priority = container.querySelector('#f-priority').value;
    currentFilters.status   = container.querySelector('#f-status').value;
    currentFilters.page     = 1;
    loadTasks(container);
  });

  container.querySelector('#btn-clear-filter').addEventListener('click', () => {
    container.querySelector('#f-module').value   = '';
    container.querySelector('#f-priority').value = '';
    container.querySelector('#f-status').value   = '';
    currentFilters = { module: '', priority: '', status: '', page: 1, page_size: 12 };
    loadTasks(container);
  });

  // Submit on Enter in module field
  container.querySelector('#f-module').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') container.querySelector('#btn-apply-filter').click();
  });
}

// ── Utils ─────────────────────────────────────────────────────────────────────

function escHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function capitalize(str) {
  if (!str) return '';
  return str.charAt(0).toUpperCase() + str.slice(1);
}

function formatDate(iso) {
  if (!iso) return '';
  try {
    return new Date(iso).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
  } catch { return iso; }
}
