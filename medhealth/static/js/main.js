import { initAuth } from './auth.js';
import { initDirectory } from './directory.js';
import { initBooking } from './booking.js';
import { setGlobalStatus } from './ui.js';

async function bootstrap() {
  const response = await fetch('/api/v1/health', { credentials: 'same-origin' });
  if (!response.ok) throw new Error('Health check thất bại.');
  const { data } = await response.json();
  await initAuth();
  await initDirectory();
  await initBooking();
  const databaseMessage = data.database_initialized
    ? 'Schema dữ liệu đã được khởi tạo.'
    : 'Chưa khởi tạo dữ liệu: chạy init-db, rồi seed-demo.';
  setGlobalStatus(`Server hoạt động. ${databaseMessage} Các module tính năng chưa triển khai.`);
}

bootstrap().catch((error) => setGlobalStatus(error.message, 'error'));
