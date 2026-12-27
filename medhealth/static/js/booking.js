import { apiFetch, getCurrentUser } from './auth.js';

let initialized = false;
let bookingRoot;
let appointmentsRoot;
const state = {
  user: null, epoch: 0, selection: null, reason: '', pending: null,
  submitting: false, bookingMessage: '', bookingError: false,
  items: [], page: 1, total: 0, loading: false, listRequest: 0,
  listMessage: '', listError: false, confirming: null, cancelling: null,
};

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function notice(text, error = false) {
  const node = element('p', text, error ? 'field-error' : 'status');
  node.setAttribute('role', error ? 'alert' : 'status');
  return node;
}

function timeText(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return 'Thời gian chưa xác định';
  return new Intl.DateTimeFormat('vi-VN', {
    timeZone: 'Asia/Bangkok', dateStyle: 'short', timeStyle: 'short',
  }).format(date);
}

function requestKey() {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  return Array.from(bytes, byte => byte.toString(16).padStart(2, '0')).join('');
}

function renderBooking() {
  bookingRoot.replaceChildren();
  if (state.bookingMessage) bookingRoot.append(notice(state.bookingMessage, state.bookingError));
  if (!state.selection) {
    bookingRoot.append(element('p', 'Chọn một khung giờ còn chỗ trong danh sách bác sĩ để đặt khám.', 'empty-state'));
    return;
  }
  const { slot, doctor } = state.selection;
  const selection = element('div', undefined, 'booking-selection');
  const time = element('time', timeText(slot.start_at) + ' (UTC+7)');
  time.dateTime = slot.start_at;
  selection.append(element('strong', doctor.full_name), time);
  if (doctor.facility) selection.append(element('small', doctor.facility, 'secondary-text'));
  bookingRoot.append(selection);
  if (!state.user) {
    const signIn = element('a', 'Đăng nhập để đặt lịch', 'context-link');
    signIn.href = '#auth-heading';
    bookingRoot.append(signIn);
    return;
  }
  const form = element('form');
  if (state.reschedule) {
    const confirm = element('button', 'Xác nhận đổi lịch', 'button-primary');
    confirm.disabled = state.submitting;
    confirm.addEventListener('click', () => void submitReschedule());
    const back = element('button', 'Giữ lịch cũ', 'button-secondary');
    back.disabled = state.submitting;
    back.addEventListener('click', () => {
      state.reschedule = null;
      state.selection = null;
      state.pendingMove = null;
      state.bookingMessage = '';
      renderBooking();
    });
    bookingRoot.append(element('p', 'Đổi lịch ' + state.reschedule.code), confirm, back);
    return;
  }
  const label = element('label', 'Lý do khám (1–500 ký tự)', 'field-title');
  label.htmlFor = 'booking-reason';
  const reason = element('textarea');
  reason.id = 'booking-reason';
  reason.name = 'reason';
  reason.rows = 3;
  reason.required = true;
  reason.maxLength = 500;
  reason.value = state.reason;
  reason.disabled = state.submitting;
  reason.addEventListener('input', () => { state.reason = reason.value; });
  const hint = element('p', 'Chỉ nhập thông tin giả lập cho bản demo.', 'secondary-text');
  hint.id = 'booking-hint';
  reason.setAttribute('aria-describedby', hint.id);
  const submit = element('button', state.submitting ? 'Đang gửi yêu cầu…' : 'Xác nhận đặt lịch', 'button-primary');
  submit.type = 'submit';
  submit.disabled = state.submitting;
  form.append(label, reason, hint, submit);
  form.setAttribute('aria-busy', String(state.submitting));
  form.addEventListener('submit', submitBooking);
  bookingRoot.append(form);
}

async function submitBooking(event) {
  event.preventDefault();
  if (state.submitting || !state.user || !state.selection) return;
  const reason = state.reason.trim();
  if (!reason || reason.length > 500) {
    state.bookingMessage = 'Vui lòng nhập lý do khám từ 1 đến 500 ký tự.';
    state.bookingError = true;
    renderBooking();
    bookingRoot.querySelector('textarea')?.focus();
    return;
  }
  const slotId = state.selection.slot.id;
  // Keep this key after an uncertain response so retries replay the same intent.
  if (!state.pending || state.pending.slotId !== slotId || state.pending.reason !== reason) {
    state.pending = { slotId, reason, key: requestKey() };
  }
  const pending = { ...state.pending };
  const epoch = state.epoch;
  state.submitting = true;
  state.bookingMessage = '';
  renderBooking();
  try {
    const data = await apiFetch('/appointments', {
      method: 'POST',
      headers: { 'Idempotency-Key': pending.key },
      body: JSON.stringify({ slot_id: pending.slotId, reason: pending.reason }),
    });
    if (epoch !== state.epoch) return;
    const appointment = data.appointment;
    state.pending = null;
    state.selection = null;
    state.reason = '';
    state.bookingError = false;
    state.bookingMessage = appointment.status === 'cancelled'
      ? `Yêu cầu này thuộc lịch ${appointment.code} đã hủy. Chọn lại khung giờ nếu muốn đặt một lịch mới.`
      : `Đã ghi nhận lịch ${appointment.code}. Xem chi tiết tại Lịch của tôi.`;
    state.page = 1;
    emitChanged(appointment.slot_id);
  } catch (error) {
    if (epoch !== state.epoch) return;
    state.bookingError = true;
    state.bookingMessage = !error.status
      ? 'Chưa nhận được phản hồi. Hãy tải lại Lịch của tôi hoặc bấm Xác nhận để gửi lại cùng yêu cầu.'
      : error.fields?.reason || error.message || 'Không thể đặt lịch. Vui lòng kiểm tra và thử lại.';
    if (error.code === 'ALREADY_BOOKED') void loadMine();
    if (['SLOT_FULL', 'SLOT_UNAVAILABLE', 'SLOT_NOT_FOUND'].includes(error.code)) emitChanged(pending.slotId);
  } finally {
    if (epoch === state.epoch) {
      state.submitting = false;
      renderBooking();
    }
  }
}

async function submitReschedule() {
  const appointment = state.reschedule;
  const slotId = state.selection?.slot.id;
  if (!appointment || !slotId || state.submitting) return;
  if (state.pendingMove?.slotId !== slotId) state.pendingMove = { slotId, key: requestKey() };
  const epoch = state.epoch;
  state.submitting = true;
  renderBooking();
  try {
    await apiFetch(`/appointments/${appointment.id}/reschedule`, {
      method: 'POST',
      headers: { 'Idempotency-Key': state.pendingMove.key },
      body: JSON.stringify({ slot_id: slotId, version: appointment.version }),
    });
    if (state.epoch !== epoch) return;
    state.reschedule = state.pendingMove = state.selection = null;
    state.bookingError = false;
    state.bookingMessage = 'Đã đổi lịch ' + appointment.code + '.';
    emitChanged(slotId);
  } catch (error) {
    if (state.epoch !== epoch) return;
    state.bookingError = true;
    state.bookingMessage = error.message;
    if (error.code === 'VERSION_CONFLICT') {
      state.reschedule = state.pendingMove = state.selection = null;
      void loadMine();
    }
  } finally {
    if (state.epoch === epoch) {
      state.submitting = false;
      renderBooking();
    }
  }
}

function emitChanged(slotId) {
  window.dispatchEvent(new CustomEvent('medhealth:appointments-changed', { detail: { slot_id: slotId } }));
}

function renderMine() {
  appointmentsRoot.replaceChildren();
  appointmentsRoot.setAttribute('aria-busy', String(state.loading));
  if (!state.user) {
    appointmentsRoot.append(element('p', 'Đăng nhập để xem lịch hẹn của bạn.', 'empty-state'));
    return;
  }
  if (state.listMessage) appointmentsRoot.append(notice(state.listMessage, state.listError));
  if (state.loading) {
    appointmentsRoot.append(element('p', 'Đang tải lịch hẹn…', 'loading-state'));
    return;
  }
  if (state.listError) {
    const retry = element('button', 'Tải lại lịch của tôi', 'button-secondary');
    retry.type = 'button';
    retry.addEventListener('click', () => { void loadMine(); });
    appointmentsRoot.append(retry);
    return;
  }
  const refresh = element('button', 'Làm mới lịch hẹn', 'button-secondary');
  refresh.type = 'button';
  refresh.disabled = state.cancelling !== null;
  refresh.addEventListener('click', async () => {
    const epoch = state.epoch;
    await loadMine();
    if (epoch === state.epoch) appointmentsRoot.querySelector('[data-refresh-appointments]')?.focus();
  });
  refresh.dataset.refreshAppointments = '';
  appointmentsRoot.append(refresh);
  if (!state.items.length) appointmentsRoot.append(element('p', 'Chưa có lịch hẹn trên trang này.', 'empty-state'));
  for (const appointment of state.items) {
    const card = element('article', undefined, 'card');
    const heading = element('header', undefined, 'appointment-head');
    heading.append(element('h3', appointment.doctor_name));
    const timing = element('p', `${timeText(appointment.start_at)} đến ${timeText(appointment.end_at)} (UTC+7)`, 'appointment-meta');
    const code = element('p', `Mã lịch: ${appointment.code}`, 'appointment-meta');
    const statusLabel = {
      pending: 'Chờ xác nhận', confirmed: 'Đã xác nhận', cancelled: 'Đã hủy',
      rejected: 'Từ chối', checked_in: 'Đã tiếp nhận', in_progress: 'Đang khám', completed: 'Đã khám',
    };
    const status = element('p', `Trạng thái: ${statusLabel[appointment.status] || appointment.status}`, 'appointment-status');
    status.dataset.state = appointment.status;
    heading.append(status);
    card.append(heading, timing, element('p', `${appointment.specialty_name} · ${appointment.facility}`), code);
    if (appointment.decision_reason) card.append(element('p', appointment.decision_reason));
    const detail = element('div');
    const showDetail = element('button', 'Chi tiết lịch', 'button-secondary');
    showDetail.type = 'button';
    showDetail.addEventListener('click', async () => {
      showDetail.disabled = true;
      try {
        const data = await apiFetch('/appointments/' + appointment.id);
        detail.replaceChildren();
        if (!data.changes.length) detail.append(element('p', 'Lịch chưa từng được đổi hoặc hủy.'));
        for (const change of data.changes) {
          const label = change.action === 'cancelled' ? 'Hủy' : 'Đổi khung giờ';
          detail.append(element('p', [label, timeText(change.created_at), change.reason].filter(Boolean).join(' · ')));
        }
      } catch (error) { detail.replaceChildren(notice(error.message, true)); }
      finally { showDetail.disabled = false; }
    });
    const actions = element('div', undefined, 'appointment-actions');
    actions.append(showDetail);
    card.append(element('p', `Lý do: ${appointment.reason}`), actions, detail);
    if (['pending', 'confirmed'].includes(appointment.status) && new Date(appointment.start_at).getTime() > Date.now()) {
      if (state.confirming === appointment.id) {
        detail.append(element('p', 'Bạn muốn hủy lịch hẹn này?'));
        const confirm = element('button', state.cancelling === appointment.id ? 'Đang hủy…' : 'Xác nhận hủy lịch', 'button-danger');
        confirm.type = 'button';
        confirm.disabled = state.cancelling !== null;
        confirm.dataset.confirmId = String(appointment.id);
        confirm.addEventListener('click', () => { void cancelAppointment(appointment); });
        const back = element('button', 'Giữ lịch', 'button-secondary');
        back.type = 'button';
        back.disabled = state.cancelling !== null;
        back.addEventListener('click', () => {
          state.confirming = null;
          renderMine();
          appointmentsRoot.querySelector(`[data-cancel-id="${appointment.id}"]`)?.focus();
        });
        actions.append(confirm, back);
      } else {
        const cancel = element('button', 'Hủy lịch', 'button-secondary');
        cancel.type = 'button';
        cancel.disabled = state.cancelling !== null;
        cancel.dataset.cancelId = String(appointment.id);
        cancel.addEventListener('click', () => {
          state.confirming = appointment.id;
          renderMine();
          appointmentsRoot.querySelector(`[data-confirm-id="${appointment.id}"]`)?.focus();
        });
        const move = element('button', 'Đổi lịch', 'button-secondary');
        move.type = 'button';
        move.addEventListener('click', () => {
          state.reschedule = appointment;
          state.selection = null;
          state.pendingMove = null;
          state.bookingError = false;
          state.bookingMessage = 'Chọn khung giờ mới cho lịch ' + appointment.code + '.';
          renderBooking();
          document.getElementById('directory-heading')?.focus();
        });
        actions.append(move, cancel);
      }
    }
    appointmentsRoot.append(card);
  }
  const navigation = element('nav', undefined, 'list-navigation');
  navigation.setAttribute('aria-label', 'Phân trang lịch hẹn');
  const previous = element('button', 'Trang trước', 'button-secondary');
  previous.type = 'button';
  previous.disabled = state.page === 1;
  previous.addEventListener('click', () => { state.page -= 1; void loadMine(); });
  const next = element('button', 'Trang sau', 'button-secondary');
  next.type = 'button';
  next.disabled = state.page * 10 >= state.total;
  next.addEventListener('click', () => { state.page += 1; void loadMine(); });
  navigation.append(previous, element('span', ` Trang ${state.page} · ${state.total} lịch `), next);
  appointmentsRoot.append(navigation);
}

async function loadMine() {
  if (!state.user || (state.user.role && state.user.role !== 'patient')) { renderMine(); return; }
  const epoch = state.epoch;
  const requestId = ++state.listRequest;
  state.loading = true;
  state.listError = false;
  state.listMessage = '';
  renderMine();
  try {
    const data = await apiFetch(`/appointments/mine?page=${state.page}&page_size=10`);
    if (epoch !== state.epoch || requestId !== state.listRequest) return;
    state.items = data.items;
    state.total = data.total;
  } catch (error) {
    if (epoch !== state.epoch || requestId !== state.listRequest) return;
    state.items = [];
    state.total = 0;
    state.listError = true;
    state.listMessage = error.message || 'Không tải được lịch hẹn. Vui lòng thử lại.';
  } finally {
    if (epoch === state.epoch && requestId === state.listRequest) {
      state.loading = false;
      renderMine();
    }
  }
}

async function cancelAppointment(appointment) {
  if (state.cancelling !== null || !state.user) return;
  const epoch = state.epoch;
  state.cancelling = appointment.id;
  renderMine();
  try {
    await apiFetch(`/appointments/${appointment.id}/cancel`, {
      method: 'POST', body: JSON.stringify({ version: appointment.version }),
    });
    if (epoch !== state.epoch) return;
    state.confirming = null;
    emitChanged(appointment.slot_id);
  } catch (error) {
    if (epoch !== state.epoch) return;
    state.listError = true;
    state.listMessage = error.message || 'Chưa xác định kết quả hủy. Hãy tải lại lịch của tôi.';
  } finally {
    if (epoch === state.epoch) {
      state.cancelling = null;
      renderMine();
    }
  }
}

export async function initBooking() {
  if (initialized) return;
  bookingRoot = document.getElementById('booking-root');
  appointmentsRoot = document.getElementById('appointments-root');
  if (!bookingRoot || !appointmentsRoot) throw new Error('Thiếu vùng giao diện đặt lịch.');
  initialized = true;
  state.user = getCurrentUser();
  window.addEventListener('medhealth:slot-selected', (event) => {
    if (state.submitting) return;
    const { slot, doctor } = event.detail || {};
    if (!slot || !doctor || !Number.isSafeInteger(slot.id) || slot.id < 1 || slot.is_bookable === false) return;
    state.selection = { slot: { ...slot }, doctor: { ...doctor } };
    state.reason = '';
    state.pending = null;
    state.bookingMessage = '';
    renderBooking();
    bookingRoot.querySelector('textarea')?.focus();
  });
  window.addEventListener('medhealth:auth-changed', (event) => {
    const previousId = state.user?.id;
    state.user = event.detail?.user || null;
    state.epoch += 1;
    state.listRequest += 1;
    state.items = [];
    state.total = 0;
    state.page = 1;
    state.reason = '';
    state.pending = null;
    state.submitting = false;
    state.loading = false;
    state.confirming = null;
    state.cancelling = null;
    state.reschedule = null;
    state.pendingMove = null;
    state.bookingMessage = '';
    state.listMessage = '';
    state.listError = false;
    if (previousId && previousId !== state.user?.id) state.selection = null;
    renderBooking();
    renderMine();
    if (state.user) void loadMine();
  });
  window.addEventListener('medhealth:appointments-changed', () => { if (state.user) void loadMine(); });
  renderBooking();
  renderMine();
  if (state.user) await loadMine();
}
