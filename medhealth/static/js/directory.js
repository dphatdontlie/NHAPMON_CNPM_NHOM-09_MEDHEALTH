import { apiFetch } from './auth.js';

const timeFormat = new Intl.DateTimeFormat('vi-VN', {
  hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Bangkok',
});

function element(tag, text = '', className = '') {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}

function localDate(value = new Date()) {
  const parts = new Intl.DateTimeFormat('en', {
    year: 'numeric', month: '2-digit', day: '2-digit', timeZone: 'Asia/Bangkok',
  }).formatToParts(value);
  const date = Object.fromEntries(parts.map(({ type, value }) => [type, value]));
  return [date.year, date.month, date.day].join('-');
}

function labeled(label, input) {
  const container = element('label', label, 'form-field');
  container.append(input);
  return container;
}

function button(text) {
  const node = element('button', text, 'button-secondary');
  node.type = 'button';
  return node;
}

function announce(region, message) {
  region.replaceChildren(element('p', message, 'status'));
}

export function initDirectory() {
  const root = document.getElementById('directory-root');
  const form = element('form', '', 'directory-filters');
  const query = element('input');
  query.type = 'search';
  query.maxLength = 100;
  const specialty = element('select');
  const facility = element('input');
  facility.type = 'search';
  facility.maxLength = 150;
  const filter = element('button', 'Tìm bác sĩ', 'button-primary');
  const clear = button('Xóa bộ lọc');
  const results = element('div');
  const summary = element('p', '', 'directory-summary status');
  summary.setAttribute('role', 'status');
  const profile = element('div', '', 'directory-profile');
  profile.id = 'doctor-profile';
  const nameField = labeled('Tên bác sĩ', query);
  nameField.classList.add('search-name');
  const actions = element('div', '', 'filter-actions');
  actions.append(filter, clear);
  const searchStatus = element('p', '', 'status');
  searchStatus.setAttribute('role', 'status');
  specialty.append(new Option('Tất cả chuyên khoa', ''));
  form.append(nameField, labeled('Chuyên khoa', specialty), labeled('Cơ sở khám', facility), actions);
  root.replaceChildren(form, searchStatus, profile, summary, results);
  let latestSearch = 0;
  let latestSelection = 0;
  let refreshSlots;
  let filters = {};

  async function listSpecialties() {
    try {
      const { items } = await apiFetch('/specialties');
      specialty.append(...items.map((item) => new Option(item.name, item.id)));
    } catch (error) {
      searchStatus.textContent = 'Không thể tải chuyên khoa. ' + error.message;
    }
  }

  async function search(page = 1) {
    const request = ++latestSearch;
    ++latestSelection;
    refreshSlots = undefined;
    profile.replaceChildren();
    summary.textContent = 'Đang tìm bác sĩ…';
    results.replaceChildren();
    const params = new URLSearchParams({ ...filters, page });
    try {
      const data = await apiFetch('/doctors?' + params);
      if (request !== latestSearch) return;
      results.replaceChildren();
      summary.textContent = data.total ? data.total + ' bác sĩ' : 'Không tìm thấy bác sĩ.';
      for (const doctor of data.items) {
        const card = element('article', '', 'doctor-row');
        const identity = element('div');
        const open = button('Xem hồ sơ và giờ khám');
        open.setAttribute('aria-label', open.textContent + ' của ' + doctor.full_name);
        open.setAttribute('aria-controls', 'doctor-profile');
        open.addEventListener('click', () => selectDoctor(doctor.id, open));
        identity.append(element('h3', doctor.full_name), element('p', doctor.specialty_name),
          element('p', doctor.facility, 'secondary-text'));
        card.append(identity, open);
        results.append(card);
      }
      const previous = button('Trang trước');
      const next = button('Trang tiếp');
      previous.addEventListener('click', () => search(page - 1));
      next.addEventListener('click', () => search(page + 1));
      if (page > 1 || page * data.page_size < data.total) {
        const pagination = element('nav', '', 'list-navigation');
        pagination.setAttribute('aria-label', 'Phân trang bác sĩ');
        if (page > 1) pagination.append(previous);
        if (page * data.page_size < data.total) pagination.append(next);
        results.append(pagination);
      }
    } catch (error) {
      if (request !== latestSearch) return;
      summary.textContent = error.message;
      const retry = button('Thử lại');
      retry.addEventListener('click', () => search(page));
      results.append(retry);
    }
  }

  async function selectDoctor(id, trigger) {
    const selection = ++latestSelection;
    refreshSlots = undefined;
    announce(profile, 'Đang mở hồ sơ bác sĩ…');
    try {
      const { doctor } = await apiFetch('/doctors/' + id);
      if (selection !== latestSelection) return;
      const heading = element('h3', doctor.full_name);
      heading.tabIndex = -1;
      const day = element('input');
      day.type = 'date';
      day.min = localDate();
      day.value = day.min;
      const slots = element('div');
      slots.setAttribute('aria-live', 'polite');
      const close = button('Đóng hồ sơ');
      close.addEventListener('click', () => {
        ++latestSelection;
        refreshSlots = undefined;
        profile.replaceChildren();
        trigger?.focus();
      });
      const info = element('div');
      info.append(heading, element('p', doctor.specialty_name + ' · ' + doctor.facility, 'secondary-text'));
      const header = element('div', '', 'appointment-head');
      header.append(info, close);
      profile.replaceChildren(header);
      if (doctor.bio) profile.append(element('p', doctor.bio));
      profile.append(labeled('Ngày khám', day), slots);
      heading.focus();
      let latestSlots = 0;

      async function loadSlots(selectedId, tryTomorrow = false) {
        const request = ++latestSlots;
        const date = day.value;
        if (!date) {
          announce(slots, 'Chọn một ngày để xem giờ khám.');
          return;
        }
        announce(slots, 'Đang tải giờ khám…');
        try {
          const data = await apiFetch('/doctors/' + id + '/slots?' + new URLSearchParams({ date }));
          if (selection !== latestSelection || request !== latestSlots) return;
          if (tryTomorrow && !data.items.some((slot) => slot.is_bookable)) {
            day.value = localDate(new Date(Date.now() + 86400000));
            return loadSlots();
          }
          slots.replaceChildren();
          if (!data.items.some((slot) => slot.is_bookable)) {
            announce(slots, data.items.length ? 'Không còn giờ trống trong ngày.' : 'Bác sĩ không có lịch ngày này.');
          }
          for (const slot of data.items) {
            const time = timeFormat.format(new Date(slot.start_at));
            const availability = slot.is_bookable ? 'Còn ' + slot.remaining + ' chỗ'
              : (Date.parse(slot.start_at) <= Date.now() ? 'Đã qua' : 'Hết chỗ');
            const choose = button(time + ' · ' + availability);
            choose.classList.add('slot-button');
            choose.disabled = !slot.is_bookable;
            choose.addEventListener('click', () => loadSlots(slot.id));
            slots.append(choose);
          }
          if (selectedId !== undefined) {
            const slot = data.items.find((item) => item.id === selectedId);
            if (slot?.is_bookable) {
              window.dispatchEvent(new CustomEvent('medhealth:slot-selected', { detail: { slot, doctor } }));
            } else {
              slots.prepend(element('p', 'Giờ vừa chọn không còn trống.', 'status'));
            }
          }
        } catch (error) {
          if (selection !== latestSelection || request !== latestSlots) return;
          announce(slots, error.message);
          const retry = button('Thử lại');
          retry.addEventListener('click', () => loadSlots());
          slots.append(retry);
        }
      }

      refreshSlots = loadSlots;
      day.addEventListener('change', () => loadSlots());
      await loadSlots(undefined, true);
    } catch (error) {
      if (selection !== latestSelection) return;
      announce(profile, error.message);
      const retry = button('Thử lại');
      retry.addEventListener('click', () => selectDoctor(id, trigger));
      profile.append(retry);
    }
  }

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    filters = { q: query.value.trim() };
    if (specialty.value) filters.specialty_id = specialty.value;
    if (facility.value.trim()) filters.facility = facility.value.trim();
    search();
  });
  clear.addEventListener('click', () => {
    form.reset();
    filters = {};
    search();
  });
  window.addEventListener('medhealth:appointments-changed', () => refreshSlots?.());
  listSpecialties();
  search();
}
