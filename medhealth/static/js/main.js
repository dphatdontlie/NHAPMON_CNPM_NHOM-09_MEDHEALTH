import { initAuth } from './auth.js';
import { initDirectory } from './directory.js';
import { initBooking } from './booking.js';
import { reportPanel } from './report-ui.js';
import { accountsPanel, catalogPanel } from './admin-ui.js';
import { schedulePanel } from './schedule-ui.js';
import { initOperations } from './operations.js';
import { initPatientTools } from './patient.js';
import { initWorkspace } from './workspace.js';
import { setGlobalStatus } from './ui.js';

async function bootstrap() {
  const response = await fetch('/api/v1/health', { credentials: 'same-origin' });
  if (!response.ok) throw new Error('Không thể kết nối với MedHealth.');
  const { data } = await response.json();
  if (!data.database_initialized) {
    setGlobalStatus('Chạy init-db và seed-demo để chuẩn bị cơ sở dữ liệu, rồi tải lại trang.', 'error');
    return;
  }

  if (data.database_upgrade_required) {
    setGlobalStatus('Chạy upgrade-db để cập nhật cơ sở dữ liệu hiện có, rồi tải lại trang.', 'error');
    return;
  }

  await initAuth();
  initWorkspace();
  const results = await Promise.allSettled([
    Promise.resolve().then(initDirectory),
    Promise.resolve().then(initBooking),
    Promise.resolve().then(initPatientTools),
    Promise.resolve().then(() => initOperations({
      reception: { 'Quản lý ca khám': schedulePanel },
      admin: {
        'Danh mục bác sĩ': catalogPanel,
        'Tài khoản người dùng': accountsPanel,
        'Báo cáo lịch khám': reportPanel,
        'Quản lý ca khám': schedulePanel,
      },
    })),
  ]);
  if (results.some((result) => result.status === 'rejected')) {
    setGlobalStatus('Có phần chưa tải được. Vui lòng tải lại trang.', 'error');
    return;
  }
  setGlobalStatus('');
}

bootstrap().catch(() => {
  setGlobalStatus('Không thể khởi động MedHealth. Kiểm tra kết nối rồi tải lại trang.', 'error');
});

if ('serviceWorker' in navigator && document.body.dataset.surface !== 'web') {
  navigator.serviceWorker.register('/medhealth-sw.js', { scope: '/' }).catch(() => {});
}
