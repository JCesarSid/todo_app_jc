/**
 * api.js — BTTF Todo App API Client
 * Handles all communication with the FastAPI backend.
 * Token storage and automatic refresh are managed here.
 */

const BASE_URL = '/api/v1';

// ── Token storage ──────────────────────────────────────────────────────────

export const tokens = {
  get access()  { return localStorage.getItem('access_token'); },
  get refresh() { return localStorage.getItem('refresh_token'); },

  set(accessToken, refreshToken) {
    localStorage.setItem('access_token',  accessToken);
    localStorage.setItem('refresh_token', refreshToken);
  },

  clear() {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
  },

  isLoggedIn() {
    return Boolean(this.access);
  },
};

// ── Core fetch wrapper ─────────────────────────────────────────────────────

/**
 * Low-level fetch with JSON handling and uniform error shape.
 * @param {string} path - API path (e.g. '/auth/login')
 * @param {RequestInit} options - Standard fetch options
 * @param {boolean} withAuth - Attach Bearer token (default true)
 * @returns {Promise<any>} Parsed JSON response
 */
async function request(path, options = {}, withAuth = true) {
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers ?? {}),
  };

  if (withAuth && tokens.access) {
    headers['Authorization'] = `Bearer ${tokens.access}`;
  }

  const res = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers,
  });

  // Try to parse JSON even on error responses (FastAPI detail format)
  let data = null;
  const contentType = res.headers.get('content-type') ?? '';
  if (contentType.includes('application/json')) {
    data = await res.json();
  } else {
    data = await res.text();
  }

  if (!res.ok) {
    // If token expired, attempt one refresh cycle
    if (res.status === 401 && withAuth && tokens.refresh) {
      const refreshed = await refreshAccessToken();
      if (refreshed) {
        return request(path, options, true); // retry once
      }
    }

    const message =
      (data && data.detail)
        ? (typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail))
        : `HTTP ${res.status}`;

    const err = new Error(message);
    err.status = res.status;
    err.data = data;
    throw err;
  }

  return data;
}

// ── Auth ───────────────────────────────────────────────────────────────────

/**
 * POST /auth/register
 */
export async function register({ username, email, password }) {
  return request('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ username, email, password }),
  }, false);
}

/**
 * POST /auth/login  →  stores tokens
 */
export async function login({ username, password }) {
  const data = await request('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  }, false);

  tokens.set(data.access_token, data.refresh_token);
  return data;
}

/**
 * POST /auth/refresh  →  updates access token
 * @returns {boolean} true if succeeded
 */
async function refreshAccessToken() {
  try {
    const data = await request('/auth/refresh', {
      method: 'POST',
      body: JSON.stringify({ refresh_token: tokens.refresh }),
    }, false);
    tokens.set(data.access_token, data.refresh_token ?? tokens.refresh);
    return true;
  } catch {
    tokens.clear();
    return false;
  }
}

/**
 * Logout — clear tokens locally.
 */
export function logout() {
  tokens.clear();
}

// ── Tasks ──────────────────────────────────────────────────────────────────

/**
 * GET /tasks  — list with optional filters + pagination
 * @param {{ module?, priority?, status?, page?, page_size? }} params
 */
export async function getTasks(params = {}) {
  const qs = new URLSearchParams();
  if (params.module)    qs.set('module',    params.module);
  if (params.priority)  qs.set('priority',  params.priority);
  if (params.status)    qs.set('status',    params.status);
  if (params.page)      qs.set('page',      String(params.page));
  if (params.page_size) qs.set('page_size', String(params.page_size));

  const query = qs.toString() ? `?${qs}` : '';
  return request(`/tasks${query}`);
}

/**
 * GET /tasks/:id
 */
export async function getTask(id) {
  return request(`/tasks/${id}`);
}

/**
 * POST /tasks
 */
export async function createTask(payload) {
  return request('/tasks', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

/**
 * PUT /tasks/:id — full update
 */
export async function updateTask(id, payload) {
  return request(`/tasks/${id}`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  });
}

/**
 * PATCH /tasks/:id — partial update (status, hours, notes)
 */
export async function patchTask(id, payload) {
  return request(`/tasks/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });
}

/**
 * DELETE /tasks/:id
 */
export async function deleteTask(id) {
  return request(`/tasks/${id}`, { method: 'DELETE' });
}
