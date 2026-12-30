/**
 * router.js — Hash-based SPA router
 * Routes: #/auth, #/tasks, #/new, #/edit/:id
 *
 * Views are loaded lazily (dynamic import) to keep startup fast.
 */

import { tokens } from './api.js';

// ── Route definitions ─────────────────────────────────────────────────────────

const ROUTES = [
  { pattern: /^\/auth$/,          view: () => import('./auth.js'),      public: true  },
  { pattern: /^\/tasks$/,         view: () => import('./task-list.js'), public: false },
  { pattern: /^\/new$/,           view: () => import('./task-form.js'), public: false },
  { pattern: /^\/edit\/(\d+)$/,   view: () => import('./task-form.js'), public: false },
];

// ── Navigation helper ─────────────────────────────────────────────────────────

/**
 * Navigate to a hash route programmatically.
 * @param {string} path - e.g. '/tasks', '/new', '/edit/5'
 */
export function navigate(path) {
  window.location.hash = `#${path}`;
}

// ── Router init ───────────────────────────────────────────────────────────────

/**
 * Bootstrap the router. Call once on DOMContentLoaded.
 * @param {HTMLElement} appContainer - The root #app element
 */
export function initRouter(appContainer) {
  // Handle hash changes
  window.addEventListener('hashchange', () => handleRoute(appContainer));

  // Handle initial load
  const hash = window.location.hash;
  if (!hash || hash === '#' || hash === '#/') {
    // Default route: auth if not logged in, tasks otherwise
    navigate(tokens.isLoggedIn() ? '/tasks' : '/auth');
  } else {
    handleRoute(appContainer);
  }
}

// ── Route handler ─────────────────────────────────────────────────────────────

async function handleRoute(appContainer) {
  const hash = window.location.hash;
  // Strip leading '#'
  const path = hash.startsWith('#') ? hash.slice(1) : hash || '/';

  // Match route
  let matched = null;
  let params  = {};

  for (const route of ROUTES) {
    const m = path.match(route.pattern);
    if (m) {
      matched = route;
      // Capture groups become positional params
      if (m[1]) params.taskId = Number(m[1]);
      break;
    }
  }

  // No match → redirect
  if (!matched) {
    navigate(tokens.isLoggedIn() ? '/tasks' : '/auth');
    return;
  }

  // Auth guard
  if (!matched.public && !tokens.isLoggedIn()) {
    navigate('/auth');
    return;
  }

  // Redirect logged-in user away from auth page
  if (matched.public && tokens.isLoggedIn() && path === '/auth') {
    navigate('/tasks');
    return;
  }

  // Render the view
  try {
    // Scroll to top on navigation
    window.scrollTo({ top: 0, behavior: 'instant' });

    const module = await matched.view();

    // Each view module exposes a render* function
    if (module.renderAuthPage)  { module.renderAuthPage(appContainer); }
    if (module.renderTaskList)  { module.renderTaskList(appContainer); }
    if (module.renderTaskForm)  { module.renderTaskForm(appContainer, params); }
  } catch (err) {
    console.error('[Router] Failed to render view:', err);
    appContainer.innerHTML = `
      <div style="display:flex;align-items:center;justify-content:center;min-height:60vh;padding:2rem">
        <div class="alert alert--error" style="max-width:500px;text-align:center">
          <strong>⚠️ Flux Capacitor Overload</strong><br><br>
          Something went wrong loading this page.<br>
          <a href="#/tasks" style="color:var(--neon-orange)">← Return to the timeline</a>
        </div>
      </div>`;
  }

  // Update nav button active states
  updateNavActive(path);
}

// ── Nav active state ──────────────────────────────────────────────────────────

function updateNavActive(path) {
  document.querySelectorAll('[data-nav]').forEach(btn => {
    const navPath = btn.dataset.nav;
    btn.classList.toggle('active', path.startsWith(navPath));
  });
}
