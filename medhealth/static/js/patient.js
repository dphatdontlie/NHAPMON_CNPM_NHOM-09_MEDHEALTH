import { apiFetch, getCurrentUser } from './auth.js';
import { announce, button, field, handleForm, node } from './workspace-ui.js';

async function profilePanel(root) {
  const { profile } = await apiFetch('/me/patient-profile');
  const form = node('form');
  const status = announce();
  form.append(
    field('Ngày sinh', 'birth_date', 'date', profile.birth_date),
    field('Số điện thoại', 'phone', 'tel', profile.phone),
    field('Địa chỉ', 'address', 'text', profile.address),
    button('Lưu hồ sơ', null, 'submit'),
  );
  handleForm(form, status, async (values) => {
    await apiFetch('/me/patient-profile', { method: 'PATCH', body: JSON.stringify(values) });
    status.textContent = 'Đã lưu hồ sơ.';
  });
  root.replaceChildren(node('p', profile.full_name + ' · ' + profile.email), form, status);
}

export function initPatientTools() {
  const element = document.getElementById('patient-tools');
  const result = document.getElementById('patient-tool-content');
  let revision = 0;
  const panels = { 'Hồ sơ cá nhân': profilePanel };

  async function open(name) {
    const request = ++revision;
    const content = node('div');
    result.replaceChildren(announce('Đang tải…'));
    try {
      await panels[name](content);
      if (revision === request) result.replaceChildren(content);
    } catch (error) {
      if (revision === request) result.replaceChildren(announce(error.message));
    }
  }

  document.getElementById('patient-tool-nav').append(...Object.keys(panels).map(
    (name) => button(name, () => void open(name)),
  ));
  function sync() {
    ++revision;
    result.replaceChildren();
    element.hidden = getCurrentUser()?.role !== 'patient' || document.body.dataset.surface === 'desktop';
  }
  window.addEventListener('medhealth:auth-changed', sync);
  sync();
}
