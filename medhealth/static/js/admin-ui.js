import { apiFetch } from './auth.js';
import { announce, button, field, handleForm, node, selectField } from './workspace-ui.js';

const roles = [
  ['patient', 'Bệnh nhân'], ['doctor', 'Bác sĩ'], ['reception', 'Tiếp nhận'], ['admin', 'Quản trị'],
];

export async function accountsPanel(root) {
  const doctors = await apiFetch('/admin/doctors');
  const doctorOptions = [['', 'Không liên kết'], ...doctors.items.map((doctor) => [doctor.id, doctor.full_name])];
  const searchForm = node('form', '', 'queue-filter');
  searchForm.append(field('Tên hoặc email', 'q'), button('Tìm tài khoản', null, 'submit'));
  const list = node('div');
  const nav = node('nav');
  root.append(searchForm, list, nav);
  let page = 1;
  let query = '';
  let revision = 0;

  async function load() {
    const request = ++revision;
    list.replaceChildren(announce('Đang tải tài khoản…'));
    nav.replaceChildren();
    try {
      const data = await apiFetch('/admin/users?' + new URLSearchParams({ page, q: query }));
      if (request !== revision) return;
      list.replaceChildren();
      for (const user of data.items) list.append(accountCard(user));
      if (!data.items.length) list.append(node('p', 'Không tìm thấy tài khoản.'));
      if (page > 1) nav.append(button('Trang trước', () => { page--; void load(); }));
      if (data.has_more) nav.append(button('Trang sau', () => { page++; void load(); }));
    } catch (error) {
      if (request === revision) list.replaceChildren(announce(error.message));
    }
  }

  function accountCard(user) {
    const card = node('article', '', 'card');
    const form = node('form');
    const status = announce();
    const role = selectField('Vai trò', 'role', roles, user.role);
    const doctor = selectField('Hồ sơ bác sĩ', 'doctor_id', doctorOptions, user.doctor_id);
    const sync = () => { doctor.hidden = role.querySelector('select').value !== 'doctor'; };
    role.querySelector('select').addEventListener('change', sync);
    sync();
    form.append(role, doctor, field('Đang hoạt động', 'active', 'checkbox', user.active), button('Lưu quyền', null, 'submit'));
    handleForm(form, status, async (values) => {
      await apiFetch('/admin/users/' + user.id, {
        method: 'PATCH', body: JSON.stringify({
          role: values.role, active: Boolean(values.active),
          doctor_id: values.role === 'doctor' ? Number(values.doctor_id) || null : null,
        }),
      });
      status.textContent = 'Đã lưu quyền. Tài khoản này cần đăng nhập lại.';
    });
    card.append(node('h3', user.full_name), node('p', user.email), form, status);
    return card;
  }

  searchForm.addEventListener('submit', (event) => {
    event.preventDefault();
    query = new FormData(searchForm).get('q');
    page = 1;
    void load();
  });
  await load();
}

export async function catalogPanel(root, message = '') {
  const [specialties, doctors] = await Promise.all(['/specialties', '/admin/doctors'].map((path) => apiFetch(path)));
  const options = specialties.items.map((specialty) => [specialty.id, specialty.name]);
  const edit = node('div');
  const status = announce(message);
  const specialtyList = node('div', '', 'catalog-specialties');
  const doctorList = node('div');
  const heading = (name, label, action) => {
    const header = node('div', '', 'appointment-head');
    header.append(node('h3', name), button(label, action));
    return header;
  };
  root.replaceChildren(status, heading('Chuyên khoa', 'Thêm chuyên khoa', () => specialtyForm()),
    specialtyList, heading('Bác sĩ', 'Thêm bác sĩ', () => doctorForm()), edit, doctorList);
  for (const specialty of specialties.items) {
    specialtyList.append(button(specialty.name, () => specialtyForm(specialty)));
  }
  for (const doctor of doctors.items) {
    const card = node('article', '', 'card');
    card.append(node('h4', doctor.full_name), node('p', doctor.specialty_name + ' · ' + doctor.facility),
      node('p', doctor.is_active ? 'Đang hoạt động' : 'Đã ngừng hoạt động'),
      button('Sửa hồ sơ bác sĩ', () => doctorForm(doctor)));
    doctorList.append(card);
  }

  function editor(kind, id, fields, serialize) {
    const form = node('form');
    const progress = announce();
    form.append(...fields, button('Lưu', null, 'submit'));
    handleForm(form, progress, async (values) => {
      await apiFetch('/admin/' + kind + (id ? '/' + id : ''), {
        method: id ? 'PATCH' : 'POST', body: JSON.stringify(serialize(values)),
      });
      await catalogPanel(root, 'Đã lưu thay đổi.');
    });
    edit.replaceChildren(form, progress);
    form.querySelector('input, select')?.focus();
  }

  function specialtyForm(specialty) {
    editor('specialties', specialty?.id, [field('Tên chuyên khoa', 'name', 'text', specialty?.name)], (values) => values);
  }

  function doctorForm(doctor) {
    editor('doctors', doctor?.id, [
      field('Tên bác sĩ', 'full_name', 'text', doctor?.full_name),
      field('Cơ sở khám', 'facility', 'text', doctor?.facility),
      field('Giới thiệu', 'bio', 'textarea', doctor?.bio),
      selectField('Chuyên khoa', 'specialty_id', options, doctor?.specialty_id),
      field('Đang hoạt động', 'is_active', 'checkbox', doctor?.is_active ?? true),
    ], (values) => ({ ...values, specialty_id: Number(values.specialty_id), is_active: Boolean(values.is_active) }));
  }
}
