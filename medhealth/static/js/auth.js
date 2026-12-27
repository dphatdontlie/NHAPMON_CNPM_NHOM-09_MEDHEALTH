let user = null;
let csrfToken;
let csrfRequest;
let sessionVersion = 0;

function setUser(nextUser) {
  user = nextUser;
  window.dispatchEvent(new CustomEvent('medhealth:auth-changed', { detail: { user } }));
}

export function getCurrentUser() {
  return user;
}

async function csrf() {
  if (csrfToken) return csrfToken;
  if (!csrfRequest) {
    csrfRequest = apiFetch('/auth/csrf').finally(() => { csrfRequest = undefined; });
  }
  const data = await csrfRequest;
  return data.csrf_token;
}

export async function apiFetch(path, options = {}) {
  const version = sessionVersion;
  const method = (options.method || 'GET').toUpperCase();
  const headers = new Headers(options.headers);
  if (options.body !== undefined && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  if (['POST', 'PATCH', 'DELETE', 'PUT'].includes(method)) {
    headers.set('X-CSRF-Token', await csrf());
    if (version !== sessionVersion) throw new Error('Phiên đã thay đổi. Vui lòng thử lại.');
  }

  const response = await fetch('/api/v1' + path, { ...options, method, headers, credentials: 'same-origin' });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const failure = payload.error || {};
    if (version === sessionVersion) {
      if (failure.code === 'AUTH_REQUIRED' && user) {
        csrfToken = undefined;
        sessionVersion++;
        setUser(null);
      }
      if (failure.code === 'CSRF_INVALID') csrfToken = undefined;
    }
    const error = new Error(failure.message || 'Không thể xử lý yêu cầu.');
    Object.assign(error, { status: response.status, code: failure.code, fields: failure.fields || {} });
    throw error;
  }

  const data = payload.data;
  if (version === sessionVersion && data?.csrf_token) csrfToken = data.csrf_token;
  if (path === '/auth/login' || path === '/auth/logout') {
    sessionVersion++;
    setUser(data.user || null);
  }
  return data;
}

function render(root, registering = false, notice = '', email = '') {
  root.replaceChildren();
  const status = document.createElement('p');
  status.className = 'status';
  status.setAttribute('role', 'status');
  status.textContent = notice;

  if (user) {
    const name = document.createElement('p');
    name.textContent = user.full_name;
    const logout = document.createElement('button');
    logout.type = 'button';
    logout.textContent = 'Đăng xuất';
    logout.addEventListener('click', async () => {
      logout.disabled = true;
      try {
        await apiFetch('/auth/logout', { method: 'POST' });
      } catch (error) {
        status.textContent = error.message;
      } finally {
        logout.disabled = false;
      }
    });
    const session = document.createElement('div');
    session.className = 'account-session';
    session.append(name, logout, status);
    root.append(session);
    return;
  }

  const form = document.createElement('form');
  const fields = [
    ...(registering ? [['full_name', 'Họ tên', 'text', 'name']] : []),
    ['email', 'Email', 'email', 'username'],
    ['password', 'Mật khẩu', 'password', registering ? 'new-password' : 'current-password'],
    ...(registering ? [['password_confirmation', 'Xác nhận mật khẩu', 'password', 'new-password']] : []),
  ];
  const errors = new Map();
  for (const [name, title, type, autocomplete] of fields) {
    const label = document.createElement('label');
    label.className = 'form-field';
    label.textContent = title;
    const input = document.createElement('input');
    input.name = name;
    input.type = type;
    input.required = true;
    input.autocomplete = autocomplete;
    if (name === 'email') input.value = email;
    input.maxLength = { full_name: 100, email: 254, password: 128, password_confirmation: 128 }[name];
    if (registering && name.startsWith('password')) input.minLength = 8;
    const error = document.createElement('small');
    error.id = 'auth-error-' + name;
    error.className = 'field-error';
    input.setAttribute('aria-describedby', error.id);
    errors.set(name, { input, error });
    label.append(input, error);
    form.append(label);
  }
  const submit = document.createElement('button');
  submit.className = 'button-primary';
  submit.textContent = registering ? 'Đăng ký' : 'Đăng nhập';
  const toggle = document.createElement('button');
  toggle.type = 'button';
  toggle.className = 'button-secondary';
  toggle.textContent = registering ? 'Đã có tài khoản' : 'Tạo tài khoản';
  toggle.addEventListener('click', () => {
    render(root, !registering, '', form.elements.email.value);
    root.querySelector('input').focus();
  });
  form.append(submit, toggle);
  root.append(form, status);

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    submit.disabled = toggle.disabled = true;
    status.textContent = '';
    for (const { input, error } of errors.values()) {
      input.removeAttribute('aria-invalid');
      error.textContent = '';
    }
    const values = Object.fromEntries(new FormData(form));
    try {
      await apiFetch(registering ? '/auth/register' : '/auth/login', {
        method: 'POST',
        body: JSON.stringify(values),
      });
      if (registering) {
        render(root, false, 'Đã tạo tài khoản. Bạn có thể đăng nhập.', values.email.trim());
        root.querySelector('input[name="password"]').focus();
      }
    } catch (failure) {
      status.textContent = failure.message;
      for (const [name, message] of Object.entries(failure.fields || {})) {
        const field = errors.get(name);
        if (!field) continue;
        field.input.setAttribute('aria-invalid', 'true');
        field.error.textContent = message;
      }
      form.querySelector('[aria-invalid]')?.focus();
    } finally {
      submit.disabled = toggle.disabled = false;
    }
  });
}

export async function initAuth() {
  const root = document.getElementById('auth-root');
  try {
    const data = await apiFetch('/auth/me');
    setUser(data.user);
  } catch (error) {
    if (error.status !== 401) render(root, false, error.message);
  }
  if (!root.querySelector('form')) render(root);
  window.addEventListener('medhealth:auth-changed', () => render(root));
}
