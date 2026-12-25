import { apiFetch, getCurrentUser } from './auth.js';
import { announce, button, field, handleForm, localTime, node } from './workspace-ui.js';

export const labels = {
  pending: 'Chờ xác nhận', confirmed: 'Đã xác nhận', checked_in: 'Đã tiếp nhận',
  in_progress: 'Đang khám', completed: 'Đã khám', cancelled: 'Đã hủy', rejected: 'Từ chối',
};

const encounters = [
  ['Triệu chứng', 'symptoms'], ['Thăm khám', 'findings'], ['Đánh giá', 'assessment'], ['Kế hoạch', 'plan'],
];

async function encounterEditor(container, appointment) {
  const path = '/appointments/' + appointment.id + '/encounter';
  let record;
  try {
    ({ encounter: record } = await apiFetch(path));
  } catch (error) {
    if (error.code !== 'ENCOUNTER_NOT_FOUND') throw error;
  }
  const form = node('form');
  const status = announce(record?.published_at ? 'Bệnh án đã công bố.' : '');
  for (const [label, key] of encounters) form.append(field(label, key, 'textarea', record?.[key]));
  const followUp = field('Tái khám dự kiến (giờ Việt Nam)', 'follow_up_at', 'datetime-local');
  if (record?.follow_up_at) {
    followUp.querySelector('input').value = new Date(Date.parse(record.follow_up_at) + 7 * 3600000).toISOString().slice(0, 16);
  }
  form.append(followUp);
  if (record?.published_at) {
    for (const control of form.querySelectorAll('input, textarea')) control.readOnly = true;
  } else {
    form.append(button('Lưu bệnh án nháp', null, 'submit'));
    handleForm(form, status, async (values) => {
      values.follow_up_at = values.follow_up_at ? values.follow_up_at + ':00+07:00' : null;
      if (record) values.version = record.version;
      await apiFetch(path, { method: 'PUT', body: JSON.stringify(values) });
      await encounterEditor(container, appointment);
    });
  }
  container.replaceChildren(form, status);
  if (record && !record.published_at && appointment.status === 'completed') {
    container.append(button('Công bố bệnh án', async (event) => {
      event.target.disabled = true;
      try {
        await apiFetch('/encounters/' + record.id + '/publish', {
          method: 'POST', body: JSON.stringify({ version: record.version }),
        });
        await encounterEditor(container, appointment);
      } catch (error) {
        status.textContent = error.message;
        event.target.disabled = false;
      }
    }));
  }
}

function createQueue(root, role) {
  const filter = node('form');
  const day = field('Ngày khám', 'date', 'date');
  const items = node('div');
  const feedback = announce();
  const navigation = node('nav');
  navigation.setAttribute('aria-label', 'Phân trang hàng đợi');
  let requestNumber = 0;
  let page = 1;
  filter.append(day, button('Lọc theo ngày', null, 'submit'));
  root.append(filter, feedback, items, navigation);

  async function load() {
    const request = ++requestNumber;
    items.replaceChildren(announce('Đang tải lịch…'));
    navigation.replaceChildren();
    const date = day.querySelector('input').value;
    const params = new URLSearchParams({ page });
    if (date) params.set('date', date);
    try {
      const data = await apiFetch('/' + role + '/appointments?' + params);
      if (request !== requestNumber) return;
      items.replaceChildren();
      for (const appointment of data.items) items.append(card(appointment));
      if (!data.items.length) items.append(node('p', 'Không có lịch trong khoảng đã chọn.'));
      if (page > 1) navigation.append(button('Trang trước', () => { page--; void load(); }));
      if (data.has_more) navigation.append(button('Trang sau', () => { page++; void load(); }));
    } catch (error) {
      if (request === requestNumber) items.replaceChildren(announce(error.message));
    }
  }

  function card(appointment) {
    const panel = node('article', '', 'card');
    const reason = field('Lý do từ chối', 'reason', 'text');
    reason.querySelector('input').maxLength = 500;
    panel.append(
      node('h3', appointment.patient_name),
      node('p', [appointment.code, appointment.doctor_name, localTime(appointment.start_at)].join(' · ')),
      node('p', labels[appointment.status]),
      node('p', appointment.reason),
    );
    function action(label, endpoint, rejected = false) {
      return button(label, async (event) => {
        event.target.disabled = true;
        const body = { version: appointment.version };
        if (rejected) body.reason = reason.querySelector('input').value;
        feedback.textContent = '';
        try {
          await apiFetch('/appointments/' + appointment.id + '/' + endpoint, { method: 'POST', body: JSON.stringify(body) });
          await load();
        } catch (error) {
          feedback.textContent = error.message;
          event.target.disabled = false;
          if (error.code === 'VERSION_CONFLICT') await load();
        }
      });
    }

    if (role === 'reception' && appointment.status === 'pending') {
      panel.append(action('Xác nhận lịch', 'confirm'), reason, action('Từ chối lịch', 'reject', true));
    }
    if (role === 'reception' && appointment.status === 'confirmed') panel.append(action('Tiếp nhận', 'check-in'));
    if (role === 'doctor' && appointment.status === 'checked_in') panel.append(action('Bắt đầu khám', 'start'));
    if (role === 'doctor' && appointment.status === 'in_progress') panel.append(action('Hoàn tất lượt khám', 'complete'));
    if (role === 'doctor' && ['in_progress', 'completed'].includes(appointment.status)) {
      const editor = node('div');
      panel.append(button('Mở bệnh án', async () => {
        try { await encounterEditor(editor, appointment); }
        catch (error) { editor.replaceChildren(announce(error.message)); }
      }), editor);
    }
    return panel;
  }

  filter.addEventListener('submit', (event) => {
    event.preventDefault();
    page = 1;
    void load();
  });
  void load();
}

export function initOperations(extra = {}) {
  const region = document.getElementById('operations');
  const nav = document.getElementById('operations-nav');
  const view = document.getElementById('operations-content');
  const desktop = document.body.dataset.surface === 'desktop';
  const mobile = document.body.dataset.surface === 'mobile';
  const patientSections = document.querySelectorAll('.directory, .booking, .appointments, .patient-link');

  function sync() {
    const role = getCurrentUser()?.role;
    const staff = role && role !== 'patient';
    for (const section of patientSections) section.hidden = desktop || Boolean(staff);
    region.hidden = !desktop && (!staff || mobile);
    nav.replaceChildren();
    view.replaceChildren();

    if (region.hidden) return;
    if (!staff) {
      view.append(announce('Đăng nhập tài khoản nhân viên để mở bàn nghiệp vụ.'));
      return;
    }

    let revision = 0;
    const tabs = { ...extra[role] };
    if (role !== 'admin') tabs['Hàng đợi khám'] = (root) => createQueue(root, role);
    async function open(name) {
      const current = ++revision;
      const content = node('div');
      view.replaceChildren(content);
      try { await tabs[name](content); }
      catch (error) { if (revision === current) content.replaceChildren(announce(error.message)); }
    }
    const names = Object.keys(tabs);
    nav.append(...names.map((name) => button(name, () => void open(name))));
    if (names.length) void open(role !== 'admin' ? 'Hàng đợi khám' : names[0]);
  }

  window.addEventListener('medhealth:auth-changed', sync);
  sync();
}
