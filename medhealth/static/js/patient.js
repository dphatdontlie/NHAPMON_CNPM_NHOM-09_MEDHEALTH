import { apiFetch, getCurrentUser } from './auth.js';
import { announce, button, field, handleForm, localTime, node } from './workspace-ui.js';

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

function paged(root, fetchPage, renderRows) {
  const results = node('div');
  const nav = node('nav');
  let revision = 0;
  let page = 1;
  root.append(results, nav);

  async function load(next = page) {
    page = next;
    const request = ++revision;
    results.replaceChildren(announce('Đang tải…'));
    nav.replaceChildren();
    try {
      const data = await fetchPage(page);
      if (request !== revision) return;
      results.replaceChildren();
      renderRows(results, data, load);
      if (page > 1) nav.append(button('Trang trước', () => void load(page - 1)));
      if (data.has_more) nav.append(button('Trang sau', () => void load(page + 1)));
    } catch (error) {
      if (request === revision) results.replaceChildren(announce(error.message));
    }
  }
  return load;
}

async function historyPanel(root) {
  const filter = node('form');
  const detail = node('div');
  let selected = {};
  filter.append(field('Từ ngày', 'from', 'date'), field('Đến ngày', 'to', 'date'), button('Lọc lịch sử', null, 'submit'));
  root.append(filter);
  const load = paged(root, (page) => apiFetch('/me/encounters?' + new URLSearchParams({ ...selected, page })),
    (results, data) => {
      detail.replaceChildren();
      if (!data.items.length) results.append(node('p', 'Chưa có bệnh án đã công bố.'));
      for (const item of data.items) {
        const row = node('article', '', 'card');
        row.append(node('h3', item.doctor_name), node('p', item.code + ' · ' + localTime(item.start_at)));
        row.append(button('Xem bệnh án', async () => {
          const content = announce('Đang tải bệnh án…');
          detail.replaceChildren(content);
          try {
            const { encounter } = await apiFetch('/encounters/' + item.id);
            if (!detail.contains(content)) return;
            const title = node('h3', 'Bệnh án ' + item.code);
            title.tabIndex = -1;
            detail.replaceChildren(title);
            for (const [label, key] of [['Triệu chứng', 'symptoms'], ['Thăm khám', 'findings'],
              ['Đánh giá', 'assessment'], ['Kế hoạch', 'plan']]) {
              detail.append(node('h4', label), node('p', encounter[key] || '—'));
            }
            if (encounter.follow_up_at) detail.append(node('p', 'Tái khám dự kiến · ' + localTime(encounter.follow_up_at)));
            title.focus();
          } catch (error) {
            content.textContent = error.message;
          }
        }));
        results.append(row);
      }
    });
  root.append(detail);
  filter.addEventListener('submit', (event) => {
    event.preventDefault();
    selected = Object.fromEntries([...new FormData(filter)].filter(([, value]) => value));
    void load(1);
  });
  await load();
}

async function inboxPanel(root) {
  const toggle = field('Chỉ thông báo chưa đọc', 'unread', 'checkbox');
  root.append(toggle);
  const load = paged(root, (page) => apiFetch('/me/notifications?' + new URLSearchParams({
    page, unread_only: toggle.querySelector('input').checked ? '1' : '0',
  })), (results, data, refresh) => {
    results.append(announce(data.unread + ' thông báo chưa đọc'));
    if (!data.items.length) results.append(node('p', 'Không có thông báo để hiển thị.'));
    for (const item of data.items) {
      const row = node('article', '', 'card');
      const status = announce(localTime(item.created_at));
      row.append(node('p', item.message), status);
      if (!item.read_at) {
        row.append(button('Đánh dấu đã đọc', async (event) => {
          event.target.disabled = true;
          try { await apiFetch('/me/notifications/' + item.id + '/read', { method: 'POST' }); await refresh(); }
          catch (error) { status.textContent = error.message; event.target.disabled = false; }
        }));
      }
      results.append(row);
    }
  });
  toggle.querySelector('input').addEventListener('change', () => void load(1));
  await load();
}

async function reminderPanel(root) {
  const settings = await apiFetch('/me/notification-preferences');
  const form = node('form');
  const time = field('Số phút báo trước', 'lead_minutes', 'number', settings.lead_minutes);
  const input = time.querySelector('input');
  input.min = 5;
  input.max = 10080;
  input.required = true;
  const status = announce();
  form.append(field('Nhận nhắc lịch và tái khám', 'enabled', 'checkbox', settings.enabled),
    time, button('Lưu tùy chọn', null, 'submit'));
  handleForm(form, status, async ({ enabled, lead_minutes }) => {
    await apiFetch('/me/notification-preferences', {
      method: 'PATCH', body: JSON.stringify({ enabled: Boolean(enabled), lead_minutes: Number(lead_minutes) }),
    });
    status.textContent = 'Đã lưu tùy chọn nhắc nhở.';
  });
  root.append(form, status);
}

export function initPatientTools() {
  const element = document.getElementById('patient-tools');
  const result = document.getElementById('patient-tool-content');
  let revision = 0;
  const panels = {
    'Hồ sơ cá nhân': profilePanel,
    'Lịch sử khám': historyPanel,
    'Thông báo': inboxPanel,
    'Tùy chọn nhắc nhở': reminderPanel,
  };

  async function open(name) {
    const request = ++revision;
    for (const control of controls) control.setAttribute('aria-pressed', String(control.textContent === name));
    const content = node('div');
    result.replaceChildren(announce('Đang tải…'));
    try {
      await panels[name](content);
      if (revision === request) result.replaceChildren(content);
    } catch (error) {
      if (revision === request) result.replaceChildren(announce(error.message));
    }
  }

  const controls = Object.keys(panels).map((name) => button(name, () => void open(name)));
  document.getElementById('patient-tool-nav').append(...controls);
  function sync() {
    ++revision;
    for (const control of controls) control.setAttribute('aria-pressed', 'false');
    result.replaceChildren();
    element.hidden = getCurrentUser()?.role !== 'patient' || document.body.dataset.surface === 'desktop';
  }
  window.addEventListener('medhealth:auth-changed', sync);
  sync();
}
