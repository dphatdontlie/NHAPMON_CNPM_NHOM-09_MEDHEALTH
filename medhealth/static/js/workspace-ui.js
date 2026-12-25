export function node(tag, content = '', className = '') {
  const item = document.createElement(tag);
  item.textContent = content;
  if (className) item.className = className;
  return item;
}

export function button(label, action, type = 'button') {
  const item = node('button', label, type === 'submit' ? 'button-primary' : 'button-secondary');
  item.type = type;
  if (action) item.addEventListener('click', action);
  return item;
}

export function field(label, name, type = 'text', value = '') {
  const container = node('label', label, 'form-field');
  const control = document.createElement(type === 'textarea' ? 'textarea' : 'input');
  if (type !== 'textarea') control.type = type;
  control.name = name;
  if (type === 'checkbox') control.checked = Boolean(value);
  else control.value = value ?? '';
  container.append(control);
  return container;
}

export function selectField(label, name, options, current) {
  const container = node('label', label, 'form-field');
  const select = document.createElement('select');
  select.name = name;
  select.append(...options.map(([value, title]) => new Option(title, value)));
  if (current != null) select.value = String(current);
  container.append(select);
  return container;
}

export function announce(message = '') {
  const item = node('p', message, 'status');
  item.setAttribute('role', 'status');
  return item;
}

export function handleForm(form, status, action) {
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const submit = form.querySelector('button[type="submit"]');
    if (submit?.disabled) return;
    if (submit) submit.disabled = true;
    status.textContent = 'Đang lưu…';
    try {
      await action(Object.fromEntries(new FormData(form)));
    } catch (error) {
      status.textContent = error.message;
    } finally {
      if (submit) submit.disabled = false;
    }
  });
}

export function localTime(value) {
  return new Intl.DateTimeFormat('vi-VN', {
    dateStyle: 'short', timeStyle: 'short', timeZone: 'Asia/Bangkok',
  }).format(new Date(value));
}
