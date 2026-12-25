const { chromium } = require('playwright');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const assert = require('node:assert/strict');
const { mkdir, mkdtemp, rm } = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');

const password = 'demo-password-medhealth';

async function login(page, email) {
  const account = page.locator('#auth-root');
  await account.getByLabel('Email', { exact: true }).fill(email);
  await account.getByLabel('Mật khẩu', { exact: true }).fill(password);
  await account.getByRole('button', { name: 'Đăng nhập', exact: true }).click();
  await account.getByRole('button', { name: 'Đăng xuất', exact: true }).waitFor();
}

async function smoke(browser, { port, first_slot: firstSlot }) {
  const base = 'http://127.0.0.1:' + port;
  const errors = [];
  const mobile = await browser.newPage({ viewport: { width: 360, height: 800 }, isMobile: true, hasTouch: true });
  const desktop = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  for (const page of [mobile, desktop]) page.on('pageerror', (error) => errors.push(error.message));

  await mobile.goto(base + '/mobile');
  const account = mobile.locator('#auth-root');
  await account.getByRole('button', { name: 'Tạo tài khoản' }).click();
  await account.getByLabel('Họ tên', { exact: true }).fill('Bệnh nhân Demo');
  await account.getByLabel('Email', { exact: true }).fill('patient@example.test');
  await account.getByLabel('Mật khẩu', { exact: true }).fill(password);
  await account.getByLabel('Xác nhận mật khẩu', { exact: true }).fill(password);
  await account.getByRole('button', { name: 'Đăng ký', exact: true }).click();
  await account.getByText('Đã tạo tài khoản. Bạn có thể đăng nhập.').waitFor();
  await login(mobile, 'patient@example.test');
  const doctor = mobile.getByRole('button', { name: 'Xem hồ sơ và giờ khám của Bác sĩ DEMO A' });
  await mobile.getByLabel('Tên bác sĩ').fill('BAC SI DEMO A');
  await mobile.getByRole('button', { name: 'Tìm bác sĩ', exact: true }).click();
  await doctor.click();
  const day = new Date(Date.parse(firstSlot) + 7 * 3600000).toISOString().slice(0, 10);
  await mobile.getByLabel('Ngày khám').fill(day);
  await mobile.getByRole('button', { name: /Còn 1 chỗ/ }).click();
  await mobile.getByLabel('Lý do khám (1–500 ký tự)').fill('Luồng demo ba giao diện');

  const keys = [];
  await mobile.route('**/api/v1/appointments', async (route) => {
    keys.push(route.request().headers()['idempotency-key']);
    if (keys.length === 1) {
      await route.fetch();
      await route.abort('failed');
    } else await route.continue();
  });
  const submit = mobile.getByRole('button', { name: 'Xác nhận đặt lịch', exact: true });
  await submit.click();
  await mobile.getByText(/Chưa nhận được phản hồi/).waitFor();
  await submit.click();
  await mobile.getByText(/Đã ghi nhận lịch/).waitFor();
  assert.equal(keys.length, 2);
  assert.equal(keys[0], keys[1]);
  const mine = await (await mobile.request.get(base + '/api/v1/appointments/mine')).json();
  assert.equal(mine.data.total, 1);
  const { code } = mine.data.items[0];

  await desktop.goto(base + '/desktop');
  await login(desktop, 'reception@example.test');
  const queue = desktop.locator('#operations-content article').filter({ hasText: code });
  await queue.getByRole('button', { name: 'Xác nhận lịch', exact: true }).click();
  await queue.getByRole('button', { name: 'Tiếp nhận', exact: true }).click();
  await queue.getByText('Đã tiếp nhận', { exact: true }).waitFor();
  await desktop.getByRole('heading', { name: 'Bàn tiếp nhận', exact: true }).waitFor();
  assert.equal(await desktop.getByRole('button', { name: 'Hàng đợi khám', exact: true }).getAttribute('aria-pressed'), 'true');

  const doctorPage = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  doctorPage.on('pageerror', (error) => errors.push(error.message));
  await doctorPage.goto(base + '/desktop');
  await login(doctorPage, 'doctor@example.test');
  await doctorPage.getByRole('heading', { name: 'Lịch khám của tôi', exact: true }).waitFor();
  const assigned = doctorPage.locator('#operations-content article').filter({ hasText: code });
  const startVisit = assigned.getByRole('button', { name: 'Bắt đầu khám', exact: true });
  await startVisit.waitFor();
  assert.equal(await startVisit.isDisabled(), true);
  await assigned.getByText('Có thể bắt đầu khi đến giờ hẹn.').waitFor();
  await doctorPage.getByRole('combobox', { name: 'Trạng thái', exact: true }).selectOption('pending');
  await doctorPage.getByRole('button', { name: 'Lọc lịch khám', exact: true }).click();
  await doctorPage.getByText('Không có lịch trong khoảng đã chọn.', { exact: true }).waitFor();
  assert.equal(await assigned.count(), 0);
  await doctorPage.getByRole('combobox', { name: 'Trạng thái', exact: true }).selectOption('checked_in');
  await doctorPage.getByRole('button', { name: 'Lọc lịch khám', exact: true }).click();
  await assigned.getByText('Đã tiếp nhận', { exact: true }).waitFor();

  assert.equal(await doctorPage.getByRole('button', { name: 'Tiếp nhận', exact: true }).count(), 0);
  assert.equal(await doctorPage.locator('.directory').isVisible(), false);

  const adminPage = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  adminPage.on('pageerror', (error) => errors.push(error.message));
  await adminPage.goto(base + '/desktop');
  await login(adminPage, 'admin@example.test');
  await adminPage.getByRole('heading', { name: 'Quản trị phòng khám', exact: true }).waitFor();
  await adminPage.getByRole('button', { name: 'Tài khoản người dùng', exact: true }).click();
  await adminPage.getByRole('button', { name: 'Tìm tài khoản', exact: true }).waitFor();
  await adminPage.getByRole('button', { name: 'Báo cáo lịch khám', exact: true }).click();
  await adminPage.getByRole('heading', { name: /Số lịch từ/ }).waitFor();
  assert.equal(await adminPage.getByRole('button', { name: 'Báo cáo lịch khám', exact: true }).getAttribute('aria-pressed'), 'true');

  const web = await browser.newPage({
    viewport: { width: 1280, height: 900 }, storageState: await mobile.context().storageState(),
  });
  web.on('pageerror', (error) => errors.push(error.message));
  await web.goto(base);
  const visit = web.locator('#appointments-root article').filter({ hasText: code });
  await visit.getByText('Trạng thái: Đã tiếp nhận', { exact: true }).waitFor();
  await mobile.reload();
  await mobile.locator('#appointments-root article').filter({ hasText: code })
    .getByText('Trạng thái: Đã tiếp nhận', { exact: true }).waitFor();
  await mobile.getByRole('button', { name: 'Thông báo', exact: true }).click();
  await mobile.getByText('Đã tiếp nhận lịch ' + code + '.', { exact: true }).waitFor();

  const checks = [
    [mobile, '/static/mobile.webmanifest', '/mobile'],
    [desktop, '/static/desktop.webmanifest', '/desktop'],
  ];
  for (const [page, manifest, startUrl] of checks) {
    assert.equal(await page.locator('link[rel=manifest]').getAttribute('href'), manifest);
    assert.equal((await (await page.request.get(base + manifest)).json()).start_url, startUrl);
    await page.waitForFunction(() => navigator.serviceWorker.controller !== null);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
  }
  for (const page of [mobile, desktop, doctorPage, adminPage]) {
    for (const width of [360, 768, 1280]) {
      await page.setViewportSize({ width, height: 900 });
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, 'Overflow at ' + width);
    }
  }

  const screenshotDirectory = process.env.MEDHEALTH_UI_SCREENSHOTS;
  if (screenshotDirectory) {
    await mkdir(screenshotDirectory, { recursive: true });
    await mobile.setViewportSize({ width: 390, height: 900 });
    await mobile.evaluate(() => window.scrollTo(0, 0));
    await doctorPage.screenshot({ path: path.join(screenshotDirectory, 'medhealth-bac-si.png') });
    await mobile.screenshot({ path: path.join(screenshotDirectory, 'medhealth-benh-nhan-mobile.png') });
  }

  const excluded = await mobile.request.get(base + '/api/v1/reception/appointments');
  assert.equal(excluded.status(), 403);
  await desktop.locator('#auth-root').getByRole('button', { name: 'Đăng xuất' }).click();
  await desktop.getByText('Đăng nhập tài khoản nhân viên để mở bàn nghiệp vụ.').waitFor();
  const expired = await desktop.request.get(base + '/api/v1/reception/appointments');
  assert.equal(expired.status(), 401);

  assert.deepEqual(errors, []);
  console.log('PASS: Mobile placed, Desktop confirmed and checked in, Web and Mobile read the same appointment. Network replay, four roles, clinical status filters, manifests, workers and 360/768/1280 widths passed.');
}

async function main() {
  const databaseDir = await mkdtemp(path.join(os.tmpdir(), 'medhealth-release-'));
  const repo = path.resolve(__dirname, '../..');
  const python = process.env.MEDHEALTH_TEST_PYTHON || path.join(repo, '.venv',
    process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
  let log = '';
  const server = spawn(python, ['-X', 'utf8', path.join(__dirname, 'release_server.py'), path.join(databaseDir, 'test.sqlite')], { cwd: repo });
  const exited = once(server, 'exit');
  server.stderr.on('data', (chunk) => { log += chunk; });
  let browser;
  try {
    const [chunk] = await once(server.stdout, 'data', { signal: AbortSignal.timeout(15000) });
    const ready = JSON.parse(String(chunk));
    browser = await chromium.launch({ channel: process.env.MEDHEALTH_BROWSER_CHANNEL || 'msedge' });
    await smoke(browser, ready);
  } catch (error) {
    process.stderr.write(log);
    throw error;
  } finally {
    if (browser) await browser.close();
    server.kill();
    await exited;
    await rm(databaseDir, { force: true, recursive: true });
  }
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
