/**
 * task-form.js — New Task / Edit Task view
 * Renders the full TaskCreate form with BTTF styling.
 */

import { createTask, updateTask, getTask } from './api.js';
import { navigate }                         from './router.js';
import { showToast }                        from './ui.js';

// ── Render ──────────────────────────────────────────────────────────────────

/**
 * @param {HTMLElement} container
 * @param {{ taskId?: number }} params - taskId present means edit mode
 */
export async function renderTaskForm(container, params = {}) {
  const isEdit = Boolean(params.taskId);
  let existing = null;

  // Show a loader while we fetch the task (edit mode only)
  container.innerHTML = `
    <div class="page">
      <div class="loader-center"><div class="spinner"></div></div>
    </div>`;

  if (isEdit) {
    try {
      existing = await getTask(params.taskId);
    } catch (err) {
      container.innerHTML = `
        <div class="page">
          <div class="alert alert--error">Failed to load task: ${err.message}</div>
          <a href="#/tasks" class="btn btn--secondary mt-2">← Back to list</a>
        </div>`;
      return;
    }
  }

  // Build form HTML
  container.innerHTML = `
    <div class="page">

      <div class="flex" style="align-items:center;justify-content:space-between;margin-bottom:0.25rem">
        <div>
          <h1 class="section-title">${isEdit ? '✏️ EDIT MISSION' : '⚡ NEW MISSION'}</h1>
          <p class="section-subtitle">${isEdit ? `Updating Task #${params.taskId}` : 'Add a task to the timeline'}</p>
        </div>
        <a href="#/tasks" class="btn btn--ghost btn--sm">← BACK</a>
      </div>

      <div class="card card--glow">
        <div id="form-alert" class="hidden" role="alert" aria-live="polite"></div>

        <form id="task-form" novalidate>

          <!-- Description -->
          <div class="form-group">
            <label for="tf-description">Description *</label>
            <textarea id="tf-description"
                      name="description"
                      placeholder="Describe the mission objective..."
                      required
                      maxlength="2000">${v(existing, 'description')}</textarea>
            <div class="field-hint">Be specific. The future depends on it. (max 2000 chars)</div>
          </div>

          <!-- Module -->
          <div class="form-group">
            <label for="tf-module">Module / Feature Area *</label>
            <input type="text"
                   id="tf-module"
                   name="module"
                   value="${v(existing, 'module')}"
                   placeholder="e.g. Authentication, Time Circuit, Dashboard"
                   maxlength="100"
                   required />
          </div>

          <!-- Estimation, Actual, Points -->
          <div class="form-row form-row--3">
            <div class="form-group">
              <label for="tf-est">Estimated Hours</label>
              <input type="number"
                     id="tf-est"
                     name="estimation_hours"
                     value="${v(existing, 'estimation_hours', '0')}"
                     min="0" step="0.5"
                     placeholder="4.0" />
            </div>
            <div class="form-group">
              <label for="tf-actual">Actual Hours</label>
              <input type="number"
                     id="tf-actual"
                     name="actual_working_hours"
                     value="${v(existing, 'actual_working_hours', '0')}"
                     min="0" step="0.5"
                     placeholder="0.0" />
            </div>
            <div class="form-group">
              <label for="tf-points">Story Points</label>
              <input type="number"
                     id="tf-points"
                     name="points"
                     value="${v(existing, 'points', '0')}"
                     min="0" step="1"
                     placeholder="5" />
            </div>
          </div>

          <!-- Priority, Difficulty, Status -->
          <div class="form-row form-row--3">
            <div class="form-group">
              <label for="tf-priority">Priority</label>
              <select id="tf-priority" name="priority">
                ${priorityOptions(existing?.priority)}
              </select>
            </div>
            <div class="form-group">
              <label for="tf-difficulty">Difficulty</label>
              <select id="tf-difficulty" name="difficulty">
                ${difficultyOptions(existing?.difficulty)}
              </select>
            </div>
            <div class="form-group">
              <label for="tf-status">Status</label>
              <select id="tf-status" name="status">
                ${statusOptions(existing?.status)}
              </select>
            </div>
          </div>

          <!-- Notes -->
          <div class="form-group">
            <label for="tf-notes">Notes / Comments</label>
            <textarea id="tf-notes"
                      name="notes"
                      placeholder="Any additional context, blockers, or observations..."
                      maxlength="5000">${v(existing, 'notes')}</textarea>
          </div>

          <!-- Actions -->
          <div class="flex gap-2" style="flex-wrap:wrap">
            <button type="submit" class="btn btn--primary" id="btn-submit" style="flex:1;min-width:200px">
              ${isEdit ? '✏️ UPDATE MISSION' : '🚀 LAUNCH MISSION'}
            </button>
            <a href="#/tasks" class="btn btn--ghost" style="flex:0">CANCEL</a>
          </div>

        </form>
      </div>
    </div>
  `;

  bindFormEvents(container, isEdit, params.taskId);
}

// ── Events ──────────────────────────────────────────────────────────────────

function bindFormEvents(container, isEdit, taskId) {
  const form  = container.querySelector('#task-form');
  const alert = container.querySelector('#form-alert');

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    clearAlert(alert);

    const data = collectFormData(form);

    // Validation
    if (!data.description.trim()) {
      showAlert(alert, 'error', 'Description is required — what exactly are we building?');
      container.querySelector('#tf-description').focus();
      return;
    }
    if (!data.module.trim()) {
      showAlert(alert, 'error', 'Module / feature area is required.');
      container.querySelector('#tf-module').focus();
      return;
    }

    const btn = container.querySelector('#btn-submit');
    setLoading(btn, true);

    try {
      if (isEdit) {
        await updateTask(taskId, data);
        showToast('success', `✏️ Mission #${taskId} updated!`);
      } else {
        const created = await createTask(data);
        showToast('success', `🚀 Mission #${created.id} launched!`);
      }
      navigate('/tasks');
    } catch (err) {
      showAlert(alert, 'error', err.message || 'Something went wrong. Try again.');
    } finally {
      setLoading(btn, false);
    }
  });
}

// ── Helpers ─────────────────────────────────────────────────────────────────

/** Safe value accessor with optional fallback */
function v(obj, key, fallback = '') {
  if (!obj) return fallback;
  const val = obj[key];
  return val != null ? val : fallback;
}

function collectFormData(form) {
  const fd = new FormData(form);
  return {
    description:           fd.get('description') ?? '',
    module:                fd.get('module') ?? '',
    estimation_hours:      parseFloat(fd.get('estimation_hours') ?? '0') || 0,
    actual_working_hours:  parseFloat(fd.get('actual_working_hours') ?? '0') || 0,
    points:                parseInt(fd.get('points') ?? '0', 10) || 0,
    priority:              fd.get('priority') ?? 'medium',
    difficulty:            fd.get('difficulty') ?? 'medium',
    status:                fd.get('status') ?? 'todo',
    notes:                 fd.get('notes') || null,
  };
}

function priorityOptions(selected = 'medium') {
  const opts = [
    { value: 'low',      label: '🟢 Low' },
    { value: 'medium',   label: '🟡 Medium' },
    { value: 'high',     label: '🟠 High' },
    { value: 'critical', label: '🔴 Critical' },
  ];
  return opts.map(o =>
    `<option value="${o.value}" ${o.value === selected ? 'selected' : ''}>${o.label}</option>`
  ).join('');
}

function difficultyOptions(selected = 'medium') {
  const opts = [
    { value: 'easy',   label: '⚡ Easy' },
    { value: 'medium', label: '🔧 Medium' },
    { value: 'hard',   label: '💥 Hard' },
    { value: 'expert', label: '🚀 Expert' },
  ];
  return opts.map(o =>
    `<option value="${o.value}" ${o.value === selected ? 'selected' : ''}>${o.label}</option>`
  ).join('');
}

function statusOptions(selected = 'todo') {
  const opts = [
    { value: 'todo',        label: '📋 To Do' },
    { value: 'in_progress', label: '⚡ In Progress' },
    { value: 'in_review',   label: '🔍 In Review' },
    { value: 'done',        label: '✅ Done' },
    { value: 'cancelled',   label: '❌ Cancelled' },
  ];
  return opts.map(o =>
    `<option value="${o.value}" ${o.value === selected ? 'selected' : ''}>${o.label}</option>`
  ).join('');
}

function showAlert(el, type, msg) {
  el.className = `alert alert--${type}`;
  el.textContent = msg;
  el.classList.remove('hidden');
}

function clearAlert(el) {
  el.classList.add('hidden');
  el.textContent = '';
}

function setLoading(btn, loading) {
  btn.disabled = loading;
  if (loading) {
    btn.dataset.originalText = btn.innerHTML;
    btn.innerHTML = '<span class="spinner" style="width:14px;height:14px;border-width:2px;margin-right:6px"></span> TRANSMITTING...';
  } else {
    btn.innerHTML = btn.dataset.originalText ?? btn.innerHTML;
  }
}
