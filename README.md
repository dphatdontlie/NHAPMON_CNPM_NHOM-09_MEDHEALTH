# MedHealth · Nền tảng phát triển nhóm 09

Khung Web Flask + SQLite cho học phần Nhập môn Công nghệ phần mềm. Đây là bản nền để 5 thành viên tiếp tục phát triển, chưa phải ứng dụng đặt khám hoàn chỉnh.

## Đã có và còn thiếu

Đã có app factory, SQLite schema/transaction helper, seed dữ liệu giả, health API, HTML roots/JS exports, xử lý lỗi JSON, fixtures và kiểm thử nền. Tài khoản, bác sĩ, đặt/hủy lịch và UI nghiệp vụ đang là **placeholder trả 501 NOT_IMPLEMENTED**. Không tạo tài khoản/mật khẩu mẫu hay dữ liệu bệnh nhân thật.

## Chạy trên Windows

Đã kiểm chứng bằng Python 3.14.1 trên Windows. Project dùng Python 3.12+; các phiên bản/máy khác cần tự chạy test. SQLite đi kèm Python; không cần server CSDL riêng hoặc Node.js/npm.

```powershell
git clone --branch codex/foundation https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH.git MedHealth-Feature
cd MedHealth-Feature
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m flask --app medhealth:create_app init-db
.\.venv\Scripts\python.exe -m flask --app medhealth:create_app seed-demo
.\.venv\Scripts\python.exe -m flask --app medhealth:create_app run --host 127.0.0.1 --port 5000
```

Clone nhánh chỉ dùng khi đã push; sau khi nền được merge thì clone main. Nếu folder đã tồn tại, kiểm tra hoặc chọn folder khác, không xóa bài cũ. Máy có nhiều Python: kiểm tra `py --list`, có thể dùng `py -3.14 -m venv .venv` theo phiên bản thực đã cài. Các lệnh sau luôn dùng python.exe trong .venv, không cần activate/đổi ExecutionPolicy.

Mở **http://127.0.0.1:5000**. Health: **http://127.0.0.1:5000/api/v1/health**. Dừng server bằng Ctrl+C. Server này chỉ để phát triển local, chưa deploy public.

## Dữ liệu demo

- DB mặc định `instance/medhealth.sqlite` không commit Git.
- `init-db` từ chối nếu file tồn tại, không drop/reset khi khởi động app.
- `seed-demo`: 3 chuyên khoa, 6 bác sĩ DEMO, 36 slot trong 3 ngày tương lai theo Asia/Bangkok, lưu UTC; có slot capacity=1 để test sau này.
- Seed lại cùng ngày không nhân đôi; sang ngày khác bổ sung cửa sổ tương lai. Giữ user/lịch và capacity/trạng thái đã có.
- Schema chưa tự chống overbooking giữa nhiều user; module Đăng phải kiểm tra capacity trong transaction.
- Test dùng DB tmp riêng, không xóa/reset DB demo.

## Cấu hình

App đọc biến môi trường, **không tự load `.env`**. `.env.example` là hướng dẫn, không cần secret/cloud key để chạy nền.

```powershell
$env:MEDHEALTH_DATABASE = 'C:\duong-dan-rieng\demo.sqlite'
```

Đặt trước init/seed/run nếu dùng DB khác. `MEDHEALTH_COOKIE_SECURE=1` dành cho HTTPS, 0 cho local HTTP. Cookie config là interface chờ Thái triển khai, hiện chưa có phiên thật. Không commit DB/token/mật khẩu.

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

Fixtures: app/client/DB riêng và seeded_app. `write_transaction()` mở BEGIN IMMEDIATE, commit/rollback rõ, không transaction lồng nhau. Không chia sẻ connection giữa thread.

**Khi thay placeholder:** 12 ca trong `test_feature_stubs_explicitly_return_501_without_side_effect` chỉ kiểm chứng nền. Thành viên loại URL của module mình khỏi bảng test placeholder và thay bằng test tính năng thật; không xóa health/schema/seed/transaction tests. Khi hết placeholder, bỏ riêng test placeholder. Không báo success giả để suite xanh.

## Ai làm tiếp?

| Người | Phần sở hữu | Nhánh tính năng |
| --- | --- | --- |
| Hải | Factory/config/db/schema/CLI/main.js, môi trường | Nhánh kiểm chứng/cải thiện nền |
| Thái | auth.py, auth.js, test_auth.py | feature/thai-auth |
| Huy | directory.py, directory.js, test_directory.py | feature/huy-directory |
| Đăng | appointments.py, booking.js, test_appointments.py | feature/dang-booking |
| Hương | index.html, app.css, ui.js, browser tests | feature/huong-ui |

Scaffold được chuẩn bị bằng AI hỗ trợ trên nhánh chung, không tạo commit giả dưới tên từng thành viên. Hải vẫn tự kiểm chứng/cải thiện môi trường; mỗi người tự làm và commit module bằng danh tính mình.

- [Bắt đầu và prompt bàn giao](docs/FOUNDATION-HANDOFF.md).
- [Kế hoạch 5 người](docs/huong-dan-phat-trien/README.md), [hợp đồng chung](docs/huong-dan-phat-trien/hop-dong-chung.md).
- [Báo cáo kiểm chứng nền](docs/verification/foundation.md).
- [Yêu cầu](docs/requirements.md), [kiến trúc dài hạn](docs/architecture.md), [API dài hạn](docs/api-plan.md).

P0 rút gọn thành bệnh nhân và lịch confirmed/cancelled. Tài liệu cũ là định hướng dài hạn; dùng hợp đồng P0 cho code và ghi rõ phần thu hẹp. Chưa hoàn thành bệnh án/đổi lịch/phân quyền nhiều vai trò.

Repo chuẩn: https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH. Jira: https://medhealth-app.atlassian.net, SCRUM, board 1. Đọc AGENTS.md trước thao tác remote.
