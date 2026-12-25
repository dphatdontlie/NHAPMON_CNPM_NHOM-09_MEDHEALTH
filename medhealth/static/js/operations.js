import { apiFetch, getCurrentUser } from './auth.js';
import { announce, button, field, handleForm, node, selectField } from './workspace-ui.js';

export const labels = {
  pending: 'Chờ xác nhận', confirmed: 'Đã xác nhận', checked_in: 'Đã tiếp nhận',
  in_progress: 'Đang khám', completed: 'Đã khám', cancelled: 'Đã hủy', rejected: 'Từ chối',
};

const encounters = [
  ['Triệu chứng', 'symptoms'], ['Thăm khám', 'findings'], ['Đánh giá', 'assessment'], ['Kế hoạch', 'plan'],
];

async function encounterEditor(container, appointment, notice = '') {
  const path = '/appointments/' + appointment.id + '/encounter';
  let record;
  try {
    ({ encounter: record } = await apiFetch(path));
  } catch (error) {
    if (error.code !== 'ENCOUNTER_NOT_FOUND') throw error;
  }
  const form = node('form', '', 'encounter-form');
  const title = node('h3', 'Bệnh án · ' + appointment.patient_name);
  title.tabIndex = -1;
  const status = announce(notice || (record?.published_at ? 'Bệnh án đã công bố.' : ''));
  for (const [label, key] of encounters) {
    const entry = field(label, key, 'textarea', record?.[key]);
    const input = entry.querySelector('textarea');
    input.maxLength = 1500;
    input.required = key === 'assessment';
    form.append(entry);
  }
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
      await encounterEditor(container, appointment, 'Đã lưu bệnh án nháp.');
    });
  }
  container.replaceChildren(title, form, status);
  title.focus();
  if (record && !record.published_at && appointment.status === 'completed') {
    container.append(button('Công bố bệnh án', async (event) => {
      event.target.disabled = true;
      try {
        await apiFetch('/encounters/' + record.id + '/publish', {
          method: 'POST', body: JSON.stringify({ version: record.version }),
        });
        await encounterEditor(container, appointment, 'Đã công bố bệnh án.');
      } catch (error) {
        status.textContent = error.message;
        event.target.disabled = false;
      }
    }));
  }
}

const visitTime = new Intl.DateTimeFormat('vi-VN', {
  hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Bangkok',
});
const visitDay = new Intl.DateTimeFormat('vi-VN', {
  weekday: 'short', day: '2-digit', month: '2-digit', year: 'numeric', timeZone: 'Asia/Bangkok',
});

function createQueue(root, role) {
  const filter = node('form', '', 'queue-filter');
  const day = field('Ngày khám', 'date', 'date');
  const dayInput = day.querySelector('input');
  const stateFilter = selectField('Trạng thái', 'status', [
    ['', 'Tất cả trạng thái'],
    ...Object.entries(labels),
  ]);
  const stateSelect = stateFilter.querySelector('select');
  stateSelect.setAttribute('aria-label', 'Trạng thái');
  const filters = node('div', '', 'filter-actions');
  const summary = announce();
  const items = node('div', '', 'queue-list');
  const columnHeadings = node('div', '', 'queue-head');
  columnHeadings.setAttribute('aria-hidden', 'true');
  columnHeadings.hidden = true;
  for (const label of ['Giờ khám', 'Bệnh nhân', 'Trạng thái và thao tác']) columnHeadings.append(node('span', label));
  const feedback = announce();
  feedback.dataset.kind = 'error';
  const pagination = node('nav', '', 'list-navigation');
  pagination.setAttribute('aria-label', 'Phân trang lịch khám');
  let requestNumber = 0;
  let page = 1;
  filters.append(button('Lọc lịch khám', null, 'submit'), button('Xóa bộ lọc', () => {
    dayInput.value = '';
    stateSelect.value = '';
    page = 1;
    feedback.textContent = '';
    void load();
  }));
  filter.append(day, stateFilter, filters);
  root.append(filter, feedback, summary, columnHeadings, items, pagination);

  async function load(focusId) {
    const request = ++requestNumber;
    items.setAttribute('aria-busy', 'true');
    columnHeadings.hidden = true;
    summary.textContent = 'Đang tải lịch…';
    items.replaceChildren();
    pagination.replaceChildren();
    const params = new URLSearchParams({ page });
    if (dayInput.value) params.set('date', dayInput.value);
    if (stateSelect.value) params.set('status', stateSelect.value);
    try {
      const data = await apiFetch('/' + role + '/appointments?' + params);
      if (request !== requestNumber) return;
      summary.textContent = data.items.length ? data.items.length + ' lượt khám trên trang ' + page : '';
      columnHeadings.hidden = !data.items.length;
      if (!data.items.length) items.append(node('p', 'Không có lịch trong khoảng đã chọn.', 'empty-state'));
      for (const appointment of data.items) items.append(row(appointment));
      if (page > 1) pagination.append(button('Trang trước', () => { page--; void load(); }));
      if (data.has_more) pagination.append(button('Trang sau', () => { page++; void load(); }));
      if (focusId) items.querySelector('[data-visit-id="' + focusId + '"] h3')?.focus();
    } catch (error) {
      if (request !== requestNumber) return;
      summary.textContent = error.message;
      items.append(button('Tải lại lịch khám', () => void load()));
    } finally {
      if (request === requestNumber) items.setAttribute('aria-busy', 'false');
    }
  }

  function row(appointment) {
    const panel = node('article', '', 'queue-row');
    panel.dataset.visitId = appointment.id;
    const start = new Date(appointment.start_at);
    const timing = node('div');
    const time = node('time', visitTime.format(start), 'queue-time');
    time.dateTime = appointment.start_at;
    timing.append(time, node('p', visitDay.format(start), 'queue-date'));

    const identity = node('div');
    const name = node('h3', appointment.patient_name);
    name.tabIndex = -1;
    identity.append(name);
    if (role === 'reception') identity.append(node('p', appointment.doctor_name, 'secondary-text'));
    identity.append(node('p', appointment.reason), node('p', appointment.code, 'queue-code'));
    const actions = node('div', '', 'queue-item-actions');
    const status = node('p', labels[appointment.status] || appointment.status, 'appointment-status');
    status.dataset.state = appointment.status;
    actions.append(status);
    panel.append(timing, identity, actions);

    async function update(endpoint, values = {}) {
      const controls = [...panel.querySelectorAll('button')].filter((control) => !control.disabled);
      controls.forEach((control) => { control.disabled = true; });
      feedback.textContent = '';
      try {
        await apiFetch('/appointments/' + appointment.id + '/' + endpoint, {
          method: 'POST',
          body: JSON.stringify({ ...values, version: appointment.version }),
        });
        await load(appointment.id);
      } catch (error) {
        feedback.textContent = error.message;
        if (error.code === 'VERSION_CONFLICT') await load(appointment.id);
      } finally {
        controls.forEach((control) => { control.disabled = false; });
      }
    }

    function action(label, endpoint) {
      const control = button(label, () => void update(endpoint));
      control.className = 'button-primary';
      return control;
    }

    if (role === 'reception' && appointment.status === 'pending') {
      actions.append(action('Xác nhận lịch', 'confirm'));
      const details = node('details', '', 'queue-details');
      const form = node('form');
      const reason = field('Lý do từ chối', 'reason', 'text');
      const input = reason.querySelector('input');
      input.maxLength = 500;
      input.required = true;
      const submit = button('Từ chối lịch', null, 'submit');
      submit.className = 'button-danger';
      form.append(reason, submit);
      form.addEventListener('submit', (event) => {
        event.preventDefault();
        void update('reject', { reason: input.value.trim() });
      });
      details.append(node('summary', 'Từ chối yêu cầu'), form);
      panel.append(details);
    }
    if (role === 'reception' && appointment.status === 'confirmed') actions.append(action('Tiếp nhận', 'check-in'));
    if (role === 'doctor' && appointment.status === 'checked_in') {
      const startVisit = action('Bắt đầu khám', 'start');
      const availableAt = Date.parse(appointment.start_at);
      if (availableAt > Date.now()) {
        startVisit.disabled = true;
        const hint = node('small', 'Có thể bắt đầu khi đến giờ hẹn.', 'secondary-text');
        hint.id = 'visit-start-' + appointment.id;
        startVisit.setAttribute('aria-describedby', hint.id);
        actions.append(startVisit, hint);
      } else actions.append(startVisit);
    }
    if (role === 'doctor' && appointment.status === 'in_progress') actions.append(action('Hoàn tất lượt khám', 'complete'));
    if (role === 'doctor' && ['in_progress', 'completed'].includes(appointment.status)) {
      const editor = node('div', '', 'encounter-editor');
      actions.append(button('Mở bệnh án', async (event) => {
        const control = event.currentTarget;
        control.disabled = true;
        editor.replaceChildren(announce('Đang tải bệnh án…'));
        try { await encounterEditor(editor, appointment); }
        catch (error) { editor.replaceChildren(announce(error.message)); }
        finally { control.disabled = false; }
      }));
      panel.append(editor);
    }
    return panel;
  }

  filter.addEventListener('submit', (event) => {
    event.preventDefault();
    page = 1;
    feedback.textContent = '';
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
  const patientSections = document.querySelectorAll('.directory, .booking, .appointments');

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
    const queue = role === 'doctor' ? 'Lịch được phân công' : 'Hàng đợi khám';
    const tabs = role === 'admin' ? extra[role] : {
      [queue]: (root) => createQueue(root, role),
      ...extra[role],
    };
    const controls = Object.entries(tabs || {}).map(([name, render]) => {
      const control = button(name, () => void open(control, render));
      control.setAttribute('aria-pressed', 'false');
      return [control, render];
    });

    async function open(selected, render) {
      const current = ++revision;
      for (const [control] of controls) control.setAttribute('aria-pressed', String(control === selected));
      const content = node('div');
      view.replaceChildren(content);
      try { await render(content); }
      catch (error) { if (revision === current) content.replaceChildren(announce(error.message)); }
    }
    if (controls.length === 1) {
      view.replaceChildren(node('h2', queue));
      const content = node('div');
      view.append(content);
      controls[0][1](content);
    } else if (controls.length) {
      nav.append(...controls.map(([control]) => control));
      void open(...controls[0]);
    }
  }

  window.addEventListener('medhealth:auth-changed', sync);
  sync();
}
