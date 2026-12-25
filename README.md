# MedHealth · Nhóm 09

Bản demo học phần dùng Flask, SQLite và một API cho Web, Mobile PWA của bệnh nhân và Desktop PWA của nhân viên. Bệnh nhân đặt, xem, đổi hoặc hủy lịch. Nhân viên tiếp nhận xác nhận và check-in. Bác sĩ được phân công ghi và công bố bệnh án. Quản trị viên quản lý tài khoản, danh mục, ca khám và báo cáo. Chỉ nhập dữ liệu giả lập.

- [Bảng 44 ticket Jira theo sprint và thành viên](docs/roadmap-jira.md)
- [Kết quả chạy kiểm thử và diễn tập rollback](docs/verification/release-demo.md)
- [Kịch bản demo](docs/demo-walkthrough.md)
- [Thiết kế gốc](docs/architecture.md) và [hợp đồng API dự kiến](docs/api-plan.md)

## Mở nhanh bản demo trên Windows

Giải nén toàn bộ bản source rồi chạy `Start-MedHealth.cmd`. Lần đầu cần Python 3.11 trở lên và kết nối để cài thư viện. Script tạo riêng cơ sở dữ liệu mẫu, mở Web bằng trình duyệt mặc định và in địa chỉ cho Mobile và Desktop. Giữ cửa sổ terminal mở trong lúc sử dụng.

Mở `instance/submission-demo-credentials.json` để xem mật khẩu ngẫu nhiên và bốn tài khoản demo. Bản nộp chỉ cần gói source. Thông tin đăng nhập và dữ liệu tạo trên máy nằm trong thư mục `instance` của máy đó.

## Chạy trên Windows

Mở terminal trong thư mục checkout của bản demo hoặc giải nén bản source. Dùng Python 3.11 trở lên.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m flask --app medhealth init-db
.\.venv\Scripts\python.exe -m flask --app medhealth seed-demo
.\.venv\Scripts\python.exe -m flask --app medhealth run --host 127.0.0.1 --port 5000
```

Mở [Web](http://127.0.0.1:5000/), [Mobile](http://127.0.0.1:5000/mobile) hoặc [Desktop](http://127.0.0.1:5000/desktop). Dùng [Health](http://127.0.0.1:5000/api/v1/health) để xem kết nối và phiên bản lược đồ. Dừng server bằng Ctrl+C.

Nếu dùng lại SQLite từ bản trước, chạy `backup-db <file-mới>` rồi `upgrade-db` thay cho `init-db`. Mặc định tệp SQLite nằm trong `instance/medhealth.sqlite`. Biến `MEDHEALTH_DATABASE` đổi đường dẫn này. Ứng dụng đọc biến ở terminal và không tự nạp `.env`.

## Tài khoản demo và nhắc lịch

Đăng ký các tài khoản giả trên Web. Tài khoản mặc định là bệnh nhân. Chạy các lệnh cấp quyền từ terminal đang trỏ vào cùng SQLite. Trong DB demo trắng, bác sĩ DEMO A có ID 1. Khi dùng DB khác, tra ID trong API danh mục.

```powershell
.\.venv\Scripts\python.exe -m flask --app medhealth set-user-access reception@example.test reception
.\.venv\Scripts\python.exe -m flask --app medhealth set-user-access doctor@example.test doctor --doctor-id 1
.\.venv\Scripts\python.exe -m flask --app medhealth set-user-access admin@example.test admin
.\.venv\Scripts\python.exe -m flask --app medhealth run-reminders
```

Người dùng đăng nhập lại sau khi được đổi quyền. Mỗi lượt `run-reminders` ghi thông báo đến hạn vào hộp thư trong ứng dụng. Dùng bộ lập lịch hệ điều hành để chạy lệnh định kỳ nếu cần chạy liên tục. Tùy chọn nhận nhắc do bệnh nhân bật.

`MEDHEALTH_COOKIE_SECURE=1` dành cho HTTPS. `MEDHEALTH_CHANGE_CUTOFF_MINUTES` điều chỉnh mốc dừng đổi/hủy trước giờ hẹn, mặc định bằng 0. Các biến mẫu ở [tệp cấu hình](.env.example).

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

Các ca kiểm thử dùng SQLite riêng. Xem [hướng dẫn chạy lại Edge và rollback](docs/verification/release-demo.md) để kiểm tra ba giao diện cùng một mã lịch.
