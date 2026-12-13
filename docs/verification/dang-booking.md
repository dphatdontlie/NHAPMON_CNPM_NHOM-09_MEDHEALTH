# Kiểm chứng module đặt/hủy lịch của Đăng

Ngày: 13/12/2026. Nhánh phát triển: `feature/dang-booking`, dựa trên main `c49c27d`. Code và kiểm tra tự động được thực hiện với AI hỗ trợ theo yêu cầu của Đăng. Báo cáo này không khẳng định Đăng đã tự thao tác tất cả các bước; cần tự chạy và đọc code trước vấn đáp.

## Phần đã triển khai

- POST tạo lịch với auth/CSRF helpers theo hợp đồng, validation server, owner từ phiên, kiểm tra slot/doctor/thời gian/capacity.
- Transaction BEGIN IMMEDIATE bao trùm lookup idempotency, kiểm tra và insert lịch + request record; lỗi rollback.
- GET mine chỉ owner, filter confirmed/cancelled, pagination/total, thứ tự ổn định. Count và page đọc cùng snapshot.
- POST cancel chỉ owner, trước giờ hẹn; hủy lặp ổn định; không xóa lịch hoặc tăng capacity.
- booking.js: chọn slot, xác nhận, giữ key khi phản hồi chưa chắc chắn, danh sách/phân trang, bước xác nhận hủy, refresh event, dọn dữ liệu khi logout và chống response cũ sau đổi account.
- Render dữ liệu bằng textContent, trạng thái tải/rỗng/lỗi, giới hạn input và bảo vệ input lớn/sai kiểu.

## Kết quả thực tế

| Kiểm tra | Kết quả |
| --- | --- |
| `.venv/Scripts/python.exe -m pytest -q` | **78 passed in 7.09s** ở lần chạy hoàn tất bộ API test |
| Bộ test nền | Giữ lại health/schema/seed/transaction; bỏ riêng 3 URL booking khỏi bảng 501 |
| Test API booking | SQLite tmp thật; identity/CSRF adapter riêng trong fixture để cô lập auth đang thiếu |
| Cạnh tranh 2 người vào chỗ cuối | 1 lịch confirmed, 1 kết quả SLOT_FULL, không vượt capacity |
| Cùng user/key đồng thời | Một lần tạo 201, một lần replay 200, cùng appointment ID |
| Hai key khác cùng user/slot | Một lần tạo, lần khác ALREADY_BOOKED |
| Hủy đồng thời/lặp | Cùng trạng thái và cancelled_at, không tạo/hủy thêm bản ghi |
| Lỗi ghi booking_requests | Trigger test tạo lỗi, cả appointment/request rollback |
| DB bận | 503 DATABASE_BUSY có kiểm soát, không insert dở dang |
| Owner/filter/pagination/input | Đạt các ca trong test_appointments.py, bao gồm ID quá lớn và dữ liệu Unicode không hợp lệ |
| pip check | No broken requirements found |

SQLite tmp và auth adapter được tạo lại theo fixture; không reset hoặc ghi DB demo. Test `AUTH_REQUIRED`/`CSRF_INVALID` chứng minh booking gọi guard và không ghi khi guard từ chối, **không chứng minh guard production của Thái đã hoạt động đúng**.

## Trình duyệt: subsystem booking

Chạy `tests/browser/booking_smoke.cjs` bằng Microsoft Edge headless với Python 3.14.1, Node.js 24 và Playwright công cụ trên máy kiểm tra. App/booking API dùng Flask + SQLite tạm thật. Auth Python và auth.js được thay bằng adapter chỉ trong harness/process/browser test; không sửa auth.py hoặc thêm bypass vào app thực.

Đã kiểm tra:

1. Ban đầu đọc Mine từ DB rỗng.
2. Server tạo lịch nhưng phản hồi bị mất giả lập; gửi lại dùng cùng Idempotency-Key và chỉ có một lịch.
3. Chuỗi giống HTML/script trong reason hiển thị như chữ, không tạo element img hoặc chạy script.
4. Reload vẫn thấy lịch đã lưu.
5. Mở xác nhận hủy, chọn Giữ lịch; sau đó hủy thật, trạng thái cancelled.
6. Chọn lại slot sau hủy, ý định mới có key mới và tạo lịch mới.
7. Chuyển account khi request Mine của account trước bị giữ; trả response muộn không làm lộ/hiện lại dữ liệu cũ.
8. Account B gọi hủy ID của A nhận 404.
9. Logout xóa nội dung private trên UI.
10. Viewport 1280px/390px không tràn ngang; không có pageerror JS. Đã xem ảnh chụp giao diện để kiểm tra chữ/bố cục module.

Đây là kiểm tra booking subsystem, không phải E2E đăng ký/login thật. Toàn bộ luồng auth + directory + booking cần kiểm tra lại khi ghép các module của nhóm.

## Phạm vi thay đổi

Các file booking backend/frontend, test booking, browser harness, tài liệu giải thích và báo cáo này. `tests/test_bootstrap.py` chỉ bỏ các endpoint đã chuyển sang test hành vi. Không sửa module Thái/Huy, schema/manifest của Hải hoặc HTML/CSS/ui.js của Hương.

## Việc nhóm cần kiểm tra khi ghép

- Thái: helpers trả row id và guard đúng; apiFetch trả data, giữ header Idempotency-Key, CSRF, cookie và error fields; 401 phát auth-changed như contract.
- Huy: slot-selected đúng payload; refresh số chỗ từ DB sau appointments-changed.
- Hương: CSS/form/layout cuối cùng, cập nhật banner scaffold chung khi tính năng sẵn sàng.
- Hải: shared schema/transaction helper không bị thay đổi không tương thích; kiểm tra test nền khi merge các PR.
- Đăng: chạy demo login thật, thử A/B, reload/restart và cập nhật báo cáo bằng kết quả thực tế sau tích hợp.

Chưa có đổi lịch, bệnh án, toàn bộ RBAC, deployment public hoặc kiểm tra production. Không chuyển toàn bộ SCRUM-25 (đổi/hủy) hay SCRUM-18 nhiều vai trò sang Done chỉ từ module này.
