import { getCurrentUser } from './auth.js';

const roles = {
  reception: {
    label: 'Tiếp nhận',
    title: 'Bàn tiếp nhận',
    description: 'Xác nhận lịch hẹn và ghi nhận bệnh nhân đã đến.',
  },
  doctor: {
    label: 'Bác sĩ',
    title: 'Lịch khám của tôi',
    description: 'Lịch hẹn được phân công và bệnh án ngoại trú.',
  },
  admin: {
    label: 'Quản trị',
    title: 'Quản trị phòng khám',
    description: 'Quản lý danh mục, ca khám, tài khoản và báo cáo.',
  },
};

const patient = {
  label: 'Cổng bệnh nhân',
  title: 'Đặt lịch khám',
  description: 'Chọn bác sĩ, xem giờ còn chỗ và đặt lịch khám.',
};

export function initWorkspace() {
  const surface = document.body.dataset.surface;
  const menu = document.getElementById('workspace-nav');
  const accounts = [document.getElementById('workspace-account'), document.getElementById('patient-account')];
  const today = document.getElementById('workspace-today');
  const now = new Date();
  const dateFormat = new Intl.DateTimeFormat('vi-VN', {
    weekday: 'long', day: '2-digit', month: '2-digit', timeZone: 'Asia/Bangkok',
  });
  today.dateTime = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Bangkok' }).format(now);
  today.textContent = dateFormat.format(now);
  today.title = 'Ngày hiện tại theo giờ Việt Nam';

  function updateLocation() {
    const localLinks = Array.from(menu.querySelectorAll('a[href^="#"]'));
    const active = window.location.hash
      ? localLinks.find((link) => link.hash === window.location.hash)
      : localLinks[0];
    for (const link of localLinks) {
      if (link === active) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    }
  }

  function sync() {
    const user = getCurrentUser();
    const staff = Object.hasOwn(roles, user?.role);
    const staffSpace = surface === 'desktop' || staff;
    const mobileStaff = surface === 'mobile' && staff;
    const content = staff ? roles[user.role] : staffSpace ? {
      label: 'Nhân viên y tế',
      title: 'Bàn nghiệp vụ',
      description: user ? 'Mở cổng bệnh nhân để xem lịch và hồ sơ của bạn.' : 'Đăng nhập bằng tài khoản nhân viên để mở bàn làm việc.',
    } : patient;
    document.body.dataset.space = staffSpace ? 'staff' : 'patient';
    document.body.dataset.signedIn = String(Boolean(user));
    document.getElementById('space-label').textContent = content.label;
    document.getElementById('workspace-title').textContent = content.title;
    document.getElementById('workspace-description').textContent = mobileStaff
      ? 'Mở bàn làm việc để xử lý lịch và hồ sơ.'
      : content.description;
    document.title = 'MedHealth · ' + content.title;
    for (const account of accounts) {
      account.textContent = user?.full_name || 'Đăng nhập';
      account.title = user ? 'Tài khoản của ' + user.full_name : '';
    }

    let links;
    if (staffSpace) {
      links = [
        ...(staff && !mobileStaff ? [['Bàn làm việc', '#operations']] : []),
        ...(mobileStaff ? [['Mở bàn làm việc', '/desktop']] : []),
        ['Tài khoản', '#auth-heading'],
        ...(!staff ? [['Cổng bệnh nhân', '/']] : []),
      ];
    } else {
      links = [
        ['Tìm bác sĩ', '#directory-heading'],
        ['Lịch của tôi', '#appointments-heading'],
        ...(user ? [['Hồ sơ và thông báo', '#patient-tools-title']] : []),
        ...(surface === 'web' ? [['Bàn nhân viên', '/desktop']] : []),
      ];
    }

    menu.replaceChildren(...links.map(([label, url]) => {
      const link = document.createElement('a');
      link.textContent = label;
      link.href = url;
      return link;
    }));
    updateLocation();
  }

  window.addEventListener('hashchange', updateLocation);
  window.addEventListener('medhealth:auth-changed', sync);
  sync();
}
