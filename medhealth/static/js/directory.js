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

function localDate() {
  const parts = new Intl.DateTimeFormat('en', {
    year: 'numeric', month: '2-digit', day: '2-digit', timeZone: 'Asia/Bangkok',
  }).formatToParts();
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
  const form = element('form');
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
  const profile = element('div');
  results.setAttribute('aria-live', 'polite');
  const searchStatus = element('p', '', 'status');
  searchStatus.setAttribute('role', 'status');
  specialty.append(new Option('Tất cả chuyên khoa', ''));
  form.append(labeled('Tên bác sĩ', query), labeled('Chuyên khoa', specialty), labeled('Cơ sở khám', facility), filter, clear);
  root.replaceChildren(form, searchStatus, results, profile);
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
    announce(results, 'Đang tìm bác sĩ…');
    const params = new URLSearchParams({ ...filters, page });
    try {
      const data = await apiFetch('/doctors?' + params);
      if (request !== latestSearch) return;
      results.replaceChildren();
      if (!data.items.length) announce(results, 'Không tìm thấy bác sĩ.');
      for (const doctor of data.items) {
        const card = element('article', '', 'card');
        const open = button('Xem hồ sơ và giờ khám');
        open.setAttribute('aria-label', open.textContent + ' của ' + doctor.full_name);
        open.addEventListener('click', () => selectDoctor(doctor.id));
        card.append(element('h3', doctor.full_name), element('p', doctor.specialty_name), open);
        results.append(card);
      }
      const previous = button('Trang trước');
      const next = button('Trang tiếp');
      previous.addEventListener('click', () => search(page - 1));
      next.addEventListener('click', () => search(page + 1));
      if (page > 1) results.append(previous);
      if (page * data.page_size < data.total) results.append(next);
    } catch (error) {
      if (request !== latestSearch) return;
      announce(results, error.message);
      const retry = button('Thử lại');
      retry.addEventListener('click', () => search(page));
      results.append(retry);
    }
  }

  async function selectDoctor(id) {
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
      profile.replaceChildren(
        heading, element('p', doctor.specialty_name), element('p', doctor.facility),
        element('p', doctor.bio), labeled('Ngày khám', day), slots,
      );
      heading.focus();
      let latestSlots = 0;

      async function loadSlots(selectedId) {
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
      await loadSlots();
    } catch (error) {
      if (selection !== latestSelection) return;
      announce(profile, error.message);
      const retry = button('Thử lại');
      retry.addEventListener('click', () => selectDoctor(id));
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
