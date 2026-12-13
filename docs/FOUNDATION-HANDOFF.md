# Bắt đầu từ phần nền MedHealth

Nền được AI hỗ trợ chuẩn bị; không phải code tính năng do 5 thành viên đã thực hiện. Mọi người đọc README, chạy nền và test trên máy mình.

## Lấy cùng phiên bản

Đăng review nhánh codex/foundation và merge vào main khi nhóm chấp nhận. Các thành viên tạo nhánh tính năng từ SHA nền đã merge, không từ main cũ chỉ có tài liệu. Có thể clone nhánh nền để thử trước merge, nhưng ghi rõ nhánh/SHA đang thử.

## Interface đã có

- create_app(test_config=None); config DATABASE và TESTING cho fixtures.
- get_db(): connection theo request; thiếu DB trả APIError 503 và hướng dẫn init.
- write_transaction(connection=None): BEGIN IMMEDIATE/commit/rollback; không lồng transaction.
- APIError(status, code, message, fields=None): lỗi JSON chuẩn.
- utc_text(datetime): bắt buộc timezone; normalize_search(text): bỏ dấu và xử lý đ.
- auth_bp/directory_bp/appointments_bp đã đăng ký URL; endpoint nghiệp vụ trả 501.
- Auth helpers, apiFetch chưa có hành vi thật. Không dùng như đã có session.
- main.js gọi initAuth → initDirectory → initBooking; roots/exports đúng hợp đồng.
- Schema có PK/FK/check/index; **capacity liên user vẫn cần kiểm tra bằng transaction trong booking**.

## Prompt thêm trước prompt cá nhân

```text
Repo đã có nền Flask/SQLite. Không tạo lại app/đổi stack.
Đọc README, FOUNDATION-HANDOFF, tests/conftest.py và hợp đồng P0.
Kiểm tra branch/status/remote. Chỉ thay placeholder module tôi sở hữu.
URL tôi triển khai phải chuyển từ test 501 sang test hành vi thật; giữ test
health/schema/seed/transaction khác. Không fake success để ghép UI.
Ghi đúng test đã chạy và module còn pending. Chưa commit/push trước khi tôi review.
```

Đọc prompt chi tiết theo tên trong `docs/huong-dan-phat-trien/`.

| Người | Điểm bắt đầu |
| --- | --- |
| Hải | Thử clone sạch, hỗ trợ 5 máy, review seed/config/schema. Không scaffold app thứ hai; chỉ commit cải thiện có thật. |
| Thái | Thay auth.py/auth.js; web_sessions chưa có phiên, cần triển khai CSRF/login/logout thật. Chuyển 5 URL auth khỏi test 501. |
| Huy | Thay directory.py/directory.js; dữ liệu seed/normalize đã có, tính remaining từ DB. Chuyển 4 URL directory khỏi test 501. |
| Đăng | Thay appointments.py/booking.js; auth còn stub thì chưa kết luận tích hợp đạt. Chuyển 3 URL booking khỏi test 501, test owner/capacity/idempotency thật. |
| Hương | Thay HTML/CSS skeleton, giữ roots/exports; phối hợp JS owner. Chạy browser sau tích hợp, dùng DB test riêng khi tự động hóa. |

## Điều chỉnh so với hướng dẫn trước

- Nền được kiểm tra trên Python 3.14.1; Python 3.12+ được đề xuất hỗ trợ, máy khác tự chạy lại. Không ghi đã test mọi phiên bản.
- requirements có phiên bản cụ thể đã cài thành công.
- Không tạo tài khoản mẫu; auth chưa có. Dữ liệu seed chỉ bác sĩ/chuyên khoa/slot giả lập.
- Không có reset-db tự động. init từ chối file hiện có; pytest dùng tmp DB.
- Chưa có CI hoặc deploy production; không tự chuyển ticket Done thay cho thành viên.
