# Kiểm chứng bản nền MedHealth

Ngày thực hiện: 13/12/2026. Phạm vi: scaffold, SQLite, placeholders và trang khởi động; chưa kiểm chứng chức năng tài khoản/đặt lịch.

## Môi trường

- Windows, Python 3.14.1 trong .venv.
- Flask 3.1.3, Werkzeug 3.1.9, pytest 9.2.0; manifest ghi dependency cụ thể.
- Base main từ commit `2068eed66cfb4c22544d3cdd7651d4c69cd468e8` của repo chính.
- Checkout làm việc riêng để không ghi đè bản nháp CNPM cũ.

## Lệnh và kết quả thật

| Kiểm tra | Kết quả |
| --- | --- |
| python -m pytest -q | 26 passed, lần chạy cuối trước ghi báo cáo: 1.89s |
| python -m pip check | No broken requirements found |
| python -m compileall -q medhealth | Thành công |
| CLI init-db trên DB mới | Tạo schema; không tạo tài khoản sẵn |
| CLI seed-demo lần đầu | 3 chuyên khoa, 6 bác sĩ, 36 slot tương lai |
| CLI seed-demo lại cùng ngày | 0 slot mới, không nhân đôi |
| git diff --check | Không lỗi whitespace; Git có cảnh báo chuyển LF/CRLF theo cấu hình máy |

Đã clone lại commit code `de74fff` vào thư mục tạm sạch, tạo venv mới và cài từ requirements-dev.txt. Kết quả: **26 passed in 2.19s**, init-db thành công, seed-demo tạo 36 slot. Đây là kiểm tra clone trên cùng máy, không thay cho xác nhận trên máy của các thành viên khác.

Lần chạy CLI ban đầu gặp lỗi encode tiếng Việt do console Windows cp1252. Đã chuyển thông báo CLI sang ASCII, chạy lại seed và pytest thành công. Nội dung API/UI vẫn hiển thị tiếng Việt qua UTF-8.

## Test nền bao phủ gì?

- Factory không tự tạo/reset DB; health không coi file SQLite trống là đã init.
- Schema, foreign key, capacity/time check, active duplicate và idempotency-key unique theo user.
- Seed ngày tương lai theo UTC+7, repeatable, giữ user/lịch/capacity đã có.
- Write transaction commit/rollback, từ chối transaction lồng.
- Hai writer dùng connection riêng: writer thứ hai gặp SQLITE_BUSY đúng khi writer đầu còn giữ khóa, sau đó transaction đầu commit.
- HTML roots, static assets và JSON lỗi HTTP có Allow header cho 405.
- **12 trường hợp endpoint placeholder trả 501**, không tạo user/lịch.

Test writer/constraints không chứng minh booking chống overbook đã triển khai; logic capacity/idempotency/owner còn do Đăng làm. 12 ca placeholder phải được thay bằng test hành vi tương ứng khi module được triển khai, giữ các test nền còn lại.

## Trình duyệt

Đã chạy Microsoft Edge headless bằng Playwright với server Flask local tại cổng kiểm tra 5089:

- Viewport 1280px và 390px: status hiện server hoạt động, bốn vùng module ghi chưa triển khai.
- Không có JavaScript page error, asset HTTP lỗi hoặc tràn ngang ở hai viewport.
- Mô phỏng health API 503: status hiển thị lỗi, không báo thành công.
- Đã xem ảnh chụp desktop/mobile để kiểm tra chữ và bố cục skeleton. Đây không phải UI nghiệp vụ hoàn chỉnh.

Smoke script/browser runtime là công cụ xác minh bên ngoài, chưa thêm dependency Playwright vào project. Thành viên muốn tự động hóa Web phải thống nhất dev dependency và môi trường DB test; README không yêu cầu cài browser để chạy test nền.

## Chưa xác minh / chưa triển khai

Auth/CSRF/session, API bác sĩ, booking/cancel, UI nghiệp vụ, E2E đặt khám, các máy thành viên khác, Python khác 3.14.1, CI và deploy public. Không có test Pass giả cho các phần này và chưa cập nhật ticket Done.
