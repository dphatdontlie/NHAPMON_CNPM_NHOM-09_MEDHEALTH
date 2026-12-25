import { apiFetch } from './auth.js';
import { announce, button, field, handleForm, localTime, node, selectField } from './workspace-ui.js';

function localInput(time) {
  return time ? new Date(Date.parse(time) + 7 * 3600000).toISOString().slice(0, 16) : '';
}

export async function schedulePanel(root) {
  const [slots, doctors] = await Promise.all(['/schedule/slots', '/doctors?page_size=50'].map((url) => apiFetch(url)));
  const list = node('div');
  const editor = node('div');
  const feedback = announce();
  const options = doctors.items.map((item) => [item.id, item.full_name]);
  root.replaceChildren(feedback, button('Tạo ca khám', () => showForm()), editor, list);
  if (!slots.items.length) list.append(node('p', 'Chưa có ca khám sắp tới.'));
  for (const slot of slots.items) {
    const row = node('article', '', 'card');
    row.append(node('h3', slot.full_name),
      node('p', localTime(slot.start_at) + ' · ' + slot.capacity + ' chỗ · ' + (slot.is_active ? 'Đang mở' : 'Đã đóng')),
      button('Sửa ca khám', () => showForm(slot)));
    list.append(row);
  }

  function showForm(slot) {
    const form = node('form');
    const status = announce();
    form.append(selectField('Bác sĩ', 'doctor_id', options, slot?.doctor_id),
      field('Bắt đầu (giờ Việt Nam)', 'start_at', 'datetime-local', localInput(slot?.start_at)),
      field('Kết thúc (giờ Việt Nam)', 'end_at', 'datetime-local', localInput(slot?.end_at)),
      field('Số chỗ', 'capacity', 'number', slot?.capacity || 1),
      field('Nhận lịch', 'is_active', 'checkbox', slot?.is_active ?? true),
      button('Lưu ca khám', null, 'submit'));
    for (const input of form.querySelectorAll('input:not([type=checkbox])')) input.required = true;
    handleForm(form, status, async (values) => {
      const payload = {
        doctor_id: Number(values.doctor_id), capacity: Number(values.capacity), is_active: Boolean(values.is_active),
        start_at: values.start_at + ':00+07:00', end_at: values.end_at + ':00+07:00',
      };
      if (slot) payload.version = slot.version;
      await apiFetch('/schedule/slots' + (slot ? '/' + slot.id : ''), {
        method: slot ? 'PATCH' : 'POST', body: JSON.stringify(payload),
      });
      await schedulePanel(root);
      root.querySelector('[role=status]').textContent = 'Đã lưu ca khám.';
    });
    editor.replaceChildren(form, status);
    form.querySelector('select').focus();
  }
}
