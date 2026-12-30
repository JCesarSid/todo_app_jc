/**
 * auth.js — Login & Register view
 * Back to the Future themed authentication page.
 */

import { login, register } from './api.js';
import { navigate }        from './router.js';
import { showToast }       from './ui.js';

// ── Render ──────────────────────────────────────────────────────────────────

export function renderAuthPage(container) {
  container.innerHTML = `
    <div class="page page--center">
      <div class="auth-container">

        <!-- Logo -->
        <div class="auth-logo">
          <div class="auth-logo__title">Task&#8202;Tracker</div>
          <div class="auth-logo__year">2015</div>
          <div class="auth-logo__tagline">⚡ Great Scott! Stay on schedule. ⚡</div>
        </div>

        <!-- Card -->
        <div class="card card--auth card--glow">

          <!-- Tab bar -->
          <div class="auth-tabs" role="tablist">
            <button class="auth-tab active"
                    id="tab-login"
                    role="tab"
                    aria-selected="true"
                    aria-controls="panel-login">
              LOGIN
            </button>
            <button class="auth-tab"
                    id="tab-register"
                    role="tab"
                    aria-selected="false"
                    aria-controls="panel-register">
              REGISTER
            </button>
          </div>

          <!-- Alert area -->
          <div id="auth-alert" class="hidden" role="alert" aria-live="polite"></div>

          <!-- Login panel -->
          <div id="panel-login" role="tabpanel" aria-labelledby="tab-login">
            <form id="form-login" novalidate autocomplete="on">
              <div class="form-group">
                <label for="login-username">Username</label>
                <input type="text"
                       id="login-username"
                       name="username"
                       autocomplete="username"
                       placeholder="marty_mcfly"
                       required />
              </div>
              <div class="form-group">
                <label for="login-password">Password</label>
                <input type="password"
                       id="login-password"
                       name="password"
                       autocomplete="current-password"
                       placeholder="••••••••"
                       required />
              </div>
              <button type="submit" class="btn btn--primary btn--lg" id="btn-login">
                <span>🚗 ENGAGE FLUX CAPACITOR</span>
              </button>
            </form>
          </div>

          <!-- Register panel -->
          <div id="panel-register" role="tabpanel" aria-labelledby="tab-register" class="hidden">
            <form id="form-register" novalidate autocomplete="on">
              <div class="form-group">
                <label for="reg-username">Username</label>
                <input type="text"
                       id="reg-username"
                       name="username"
                       autocomplete="username"
                       placeholder="doc_brown"
                       minlength="3"
                       required />
              </div>
              <div class="form-group">
                <label for="reg-email">Email</label>
                <input type="email"
                       id="reg-email"
                       name="email"
                       autocomplete="email"
                       placeholder="doc@hill-valley.com"
                       required />
              </div>
              <div class="form-group">
                <label for="reg-password">Password</label>
                <input type="password"
                       id="reg-password"
                       name="password"
                       autocomplete="new-password"
                       placeholder="••••••••"
                       minlength="8"
                       required />
                <div class="field-hint">Minimum 8 characters. Make it 88 mph strong.</div>
              </div>
              <button type="submit" class="btn btn--primary btn--lg" id="btn-register">
                <span>⚡ CREATE TIME MACHINE</span>
              </button>
            </form>
          </div>

        </div>

        <!-- Bottom caption -->
        <p style="font-family:var(--font-mono);font-size:0.65rem;color:rgba(255,255,255,0.2);text-align:center;letter-spacing:0.1em;">
          Hill Valley, CA &nbsp;|&nbsp; 1.21 gigawatts &nbsp;|&nbsp; 88 mph
        </p>

      </div>
    </div>
  `;

  bindAuthEvents(container);
}

// ── Events ──────────────────────────────────────────────────────────────────

function bindAuthEvents(container) {
  const tabLogin    = container.querySelector('#tab-login');
  const tabRegister = container.querySelector('#tab-register');
  const panelLogin  = container.querySelector('#panel-login');
  const panelReg    = container.querySelector('#panel-register');
  const alert       = container.querySelector('#auth-alert');

  // Tab switching
  tabLogin.addEventListener('click', () => {
    tabLogin.classList.add('active');
    tabRegister.classList.remove('active');
    panelLogin.classList.remove('hidden');
    panelReg.classList.add('hidden');
    clearAlert(alert);
  });

  tabRegister.addEventListener('click', () => {
    tabRegister.classList.add('active');
    tabLogin.classList.remove('active');
    panelReg.classList.remove('hidden');
    panelLogin.classList.add('hidden');
    clearAlert(alert);
  });

  // Login form
  container.querySelector('#form-login').addEventListener('submit', async (e) => {
    e.preventDefault();
    clearAlert(alert);

    const btn      = container.querySelector('#btn-login');
    const username = container.querySelector('#login-username').value.trim();
    const password = container.querySelector('#login-password').value;

    if (!username || !password) {
      showAlert(alert, 'error', 'Username and password are required.');
      return;
    }

    setLoading(btn, true);
    try {
      await login({ username, password });
      showToast('success', '🚗 Roads? Where we\'re going...');
      navigate('/tasks');
    } catch (err) {
      showAlert(alert, 'error', err.message || 'Login failed. Check your credentials.');
    } finally {
      setLoading(btn, false);
    }
  });

  // Register form
  container.querySelector('#form-register').addEventListener('submit', async (e) => {
    e.preventDefault();
    clearAlert(alert);

    const btn      = container.querySelector('#btn-register');
    const username = container.querySelector('#reg-username').value.trim();
    const email    = container.querySelector('#reg-email').value.trim();
    const password = container.querySelector('#reg-password').value;

    if (!username || !email || !password) {
      showAlert(alert, 'error', 'All fields are required.');
      return;
    }
    if (password.length < 8) {
      showAlert(alert, 'error', 'Password must be at least 8 characters.');
      return;
    }

    setLoading(btn, true);
    try {
      await register({ username, email, password });
      showToast('success', '⚡ Account created! Now log in.');
      // Switch to login tab
      tabLogin.click();
      container.querySelector('#login-username').value = username;
    } catch (err) {
      showAlert(alert, 'error', err.message || 'Registration failed. Try a different username.');
    } finally {
      setLoading(btn, false);
    }
  });
}

// ── Helpers ─────────────────────────────────────────────────────────────────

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
    btn.innerHTML = '<span class="spinner" style="width:14px;height:14px;border-width:2px;margin-right:6px"></span> INITIATING...';
  } else {
    btn.innerHTML = btn.dataset.originalText ?? btn.innerHTML;
  }
}
