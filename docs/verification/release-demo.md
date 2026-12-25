# Kiểm chứng bản demo MedHealth

## Phiên bản và kiến trúc

Dùng cùng một Flask API và SQLite cho [Web](http://127.0.0.1:5000/), [Mobile](http://127.0.0.1:5000/mobile) và [Desktop](http://127.0.0.1:5000/desktop). Mobile dành cho bệnh nhân. Desktop có màn hình tiếp nhận, bác sĩ và quản trị theo quyền. Mobile và Desktop dùng PWA để chia sẻ giao diện, phiên cùng origin và hợp đồng API. Trên thiết bị hỗ trợ, mở đúng đường dẫn rồi dùng chức năng cài trang web thành ứng dụng của trình duyệt. Thiết bị khác cần truy cập máy chủ qua HTTPS để dùng service worker. Các thao tác nghiệp vụ cần kết nối. Thông báo demo đến hộp thư trong ứng dụng.

| Màn hình | Vai trò | API chính |
| --- | --- | --- |
| Tài khoản | Bốn vai trò | /api/v1/auth |
| Tìm và đặt khám | Khách tìm, bệnh nhân đặt | /api/v1/doctors, /api/v1/appointments |
| Hồ sơ, lịch sử và thông báo | Bệnh nhân sở hữu dữ liệu | /api/v1/me |
| Bàn tiếp nhận | Tiếp nhận | /api/v1/reception/appointments |
| Bàn bác sĩ và bệnh án | Bác sĩ được phân công | /api/v1/doctor/appointments, /api/v1/encounters |
| Danh mục, ca và báo cáo | Quản trị hoặc tiếp nhận theo thao tác | /api/v1/admin, /api/v1/schedule, /api/v1/reports |

## Kết quả đã chạy

| Kiểm tra | Kết quả |
| --- | --- |
| Pytest trên Windows, Python 3.11.9, SQLite tạm | 78 ca đạt, gồm atomics, retry, quyền tài khoản, vòng đời lịch, công bố bệnh án, khôi phục và nhắc lịch |
| Edge headless, 360 và 1280 px, đăng nhập thật | Mobile đăng ký và đặt lịch, Desktop xác nhận và tiếp nhận, Web và Mobile đọc đúng mã và trạng thái, thông báo xuất hiện ở Mobile |
| Mất phản hồi đặt lịch | Hai lần gửi dùng cùng khóa, SQLite chỉ có một lịch |
| Quyền và phiên | Bệnh nhân gọi API tiếp nhận nhận 403. Sau đăng xuất, API tiếp nhận trả 401. Ca pytest kiểm tra bệnh nhân khác, bác sĩ khác và nhân viên tiếp nhận không đọc bệnh án trái quyền |
| Tài nguyên trình duyệt | Hai manifest dùng đúng đường dẫn khởi động, service worker hoạt động, không có lỗi JavaScript trong các bước tự động |
| Rollback cách ly | Tạo dữ liệu từ `90a35e0`, sao lưu, nâng lược đồ, khôi phục vào tệp mới và kiểm tra đăng nhập cùng danh mục trên mã cũ |
| Đo API danh mục | Flask test client, 6 bác sĩ, 20 lượt làm nóng, 200 yêu cầu trên 4 thread cùng máy, p50 6,48 ms và p95 33,68 ms |

Chưa có số đo qua mạng hoặc kiểm thử người dùng trên thiết bị thật. Kiểm tra trên Edge xác nhận tài nguyên PWA và luồng dùng chung API. Kiểm thử cài ứng dụng trên điện thoại thật, UAT có người ký xác nhận, mã chạy trên môi trường học phần và review từng thành viên được ghi riêng trong [bảng tiến độ](../roadmap-jira.md).

## Chạy lại

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
$env:PYTHONPATH = (Get-Location).Path
.\.venv\Scripts\python.exe tests/rollback_demo.py
```

Kiểm thử rollback dùng snapshot mã nguồn `90a35e0` trong Git bundle. Kiểm thử trình duyệt dùng Playwright và Edge đã cài, với dữ liệu SQLite tạm. Có thể dùng Chromium do Playwright cung cấp bằng cách đặt biến `MEDHEALTH_BROWSER_CHANNEL` thành `chromium` và cài trình duyệt Playwright trước.

```powershell
npm install --prefix .venv/browser-check --no-audit --no-fund --no-package-lock playwright
$env:NODE_PATH = (Resolve-Path '.venv/browser-check/node_modules').Path
node tests/browser/release_smoke.cjs
```

## Diễn tập nâng cấp và rollback

1. Ghi SHA mã nguồn đang dùng bằng `git rev-parse HEAD`. Chạy `backup-db <file-mới>` trước khi nâng cấp.
2. Chạy `upgrade-db` bằng mã mới. Kiểm tra `/api/v1/health` báo `database_upgrade_required=false` rồi thử một bệnh nhân, một tài khoản tiếp nhận và một bác sĩ.
3. Khi rollback, dừng tiến trình dùng SQLite. Dùng `restore-demo-db <backup> <file-mới>` và chạy mã cũ trong checkout riêng với `MEDHEALTH_DATABASE` trỏ vào bản phục hồi.
4. Kiểm tra đăng nhập lại và dữ liệu. Bản sao trước migration phản ánh đúng thời điểm sao lưu. Giữ tệp đang chạy để đối soát các thay đổi phát sinh sau thời điểm đó.
