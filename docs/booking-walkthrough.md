# Phần của Đăng: đặt, xem và hủy lịch

Phạm vi: P0 bệnh nhân, trên nhánh feature/dang-booking. Xem [báo cáo kiểm tra](verification/dang-booking.md) để biết điều gì đã/chưa được xác minh.

## 1. Code của phần này

| File | Mục đích |
| --- | --- |
| [appointments.py](../medhealth/appointments.py) | API, validation, transaction, owner và idempotency |
| [booking.js](../medhealth/static/js/booking.js) | Xác nhận đặt, danh sách cá nhân, hủy và trạng thái UI |
| [test_appointments.py](../tests/test_appointments.py) | Test API với SQLite thật và auth adapter chỉ trong test |
| [booking_server.py](../tests/browser/booking_server.py) | Server kiểm thử độc lập, DB tạm, không phải server demo/production |
| [booking_smoke.cjs](../tests/browser/booking_smoke.cjs) | Kiểm tra booking trên Edge với auth adapter và API booking thật |

Không đổi auth.py, directory.py, schema, HTML/CSS hoặc manifests của các thành viên khác. Chỉ bỏ 3 endpoint booking khỏi test placeholder ở test_bootstrap.py và thay bằng test hành vi thật.

## 2. Ba API

- `POST /api/v1/appointments`: JSON `slot_id`, `reason`; cần phiên/CSRF và header `Idempotency-Key`; 201 mới tạo, 200 replay.
- `GET /api/v1/appointments/mine`: lấy owner từ phiên, hỗ trợ page/page_size/status, không nhận user_id để đổi người.
- `POST /api/v1/appointments/{id}/cancel`: chỉ chủ lịch, trước start_at, hủy lặp vẫn 200; không thuộc quyền trả 404.

Thành công dùng `{data: ...}`, lỗi dùng `{error: {code,message,fields}}` như hợp đồng chung. Trạng thái chỉ confirmed/cancelled. Chưa có đổi lịch, bệnh án hoặc tiếp nhận.

## 3. Kể luồng đặt lịch khi vấn đáp

1. Huy phát event slot-selected. booking.js hiển thị bác sĩ, giờ và ô lý do.
2. Người dùng xác nhận; JS tạo một key cho ý định đặt, khóa nút và gọi apiFetch của Thái.
3. API gọi `auth.require_user()` và `auth.require_csrf()`. Danh tính không lấy từ JSON.
4. Validate input rồi `BEGIN IMMEDIATE` để kiểm tra/ghi cùng một giao dịch.
5. Tra user/key trước. Nếu đã có: payload khác thì 409; cùng payload thì trả lại lịch cũ, kể cả lịch đã hủy.
6. Kiểm tra slot, bác sĩ, thời gian, active duplicate và số lịch confirmed so với capacity.
7. Tạo appointment và booking_request cùng transaction. Thành công commit; lỗi rollback cả hai.
8. JS hiển thị mã lịch, phát appointments-changed để list/slot tải lại từ server.

Ví dụ: chỗ cuối đã bị request đầu chiếm nhưng phản hồi bị mất. Khi người dùng gửi lại **cùng key**, server trả lại lịch đã tạo, không tính đó là lần đặt mới và không báo full trước bước replay.

## 4. Luồng hủy

Tra lịch bằng id và owner trong write transaction. Nếu cancelled thì trả nguyên kết quả. Nếu đã đến giờ thì 409. Nếu còn được hủy, chuyển status/cancelled_at; không xóa record và không tăng cột capacity. Huy tính remaining từ số lịch confirmed nên chỗ được trả đúng, kể cả hủy lặp.

## 5. Những lỗi cần giải thích

| Tình huống | Hành vi |
| --- | --- |
| Hai người đặt chỗ cuối | Một request thành công, request sau thấy đầy dưới khóa ghi |
| Hai key khác của cùng người/cùng slot | Chặn active duplicate, không tạo hai confirmed |
| Key cũ nhưng reason/slot khác | IDEMPOTENCY_CONFLICT, không sửa lịch cũ |
| Người B gọi hủy ID của A | 404; không trả lý do hay thông tin riêng của A |
| Mất phản hồi sau khi server commit | JS giữ key/payload trong bộ nhớ để gửi lại; người dùng cũng có thể tải Lịch của tôi |
| Logout/đổi người lúc request đang tải | Epoch của UI đổi; response cũ bị bỏ qua, không render dữ liệu người trước |
| Chuỗi HTML trong reason | Render textContent, không chạy như HTML/JS |
| SQLite bận quá timeout | 503 DATABASE_BUSY từ xử lý lỗi chung, không ghi dữ liệu nửa chừng |

Key UI nằm trong bộ nhớ trang, không lưu lý do/token trong localStorage. Reload làm mất key tạm, nhưng có thể phục hồi lịch qua Mine; active duplicate ở server vẫn chặn tạo hai lịch cùng slot/user.

## 6. Phụ thuộc phần của Thái/Huy/Hương

- Thái: require_user trả row có id; require_csrf chặn sai token; apiFetch trả **data** và giữ header Idempotency-Key, có error.status/code/fields.
- Huy: slot-selected detail `{slot,doctor}`, slot.id là integer, start_at ISO có timezone; nghe appointments-changed để refresh số chỗ.
- Hương: giữ booking-root/appointments-root; styling cho các classes chung và form/card. Module booking không ghi đè HTML/CSS toàn trang.
- Hải: giữ transaction mode/schema/helper như hợp đồng; không tự reset DB khi chạy test/cài app.

**Auth thực hiện tại còn placeholder.** Chạy app bình thường chưa đặt lịch thật qua đăng nhập được cho đến khi ghép phần Thái. Không thêm X-Test-User vào production để vượt chặn.

## 7. Tự chạy kiểm thử

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_appointments.py -q
.\.venv\Scripts\python.exe -m pytest -q
```

Fixture test dùng SQLite thật trong tmp; chỉ thay 2 helper danh tính/CSRF bằng adapter test để kiểm tra logic booking độc lập. Đạt test ở đây không chứng minh login/session/CSRF production đã đúng; cần E2E sau khi Thái tích hợp.

Browser smoke là tùy chọn, cần Node.js, Playwright và Microsoft Edge. Không cần các công cụ này để chạy app hoặc pytest. Có thể cài Playwright vào thư mục công cụ tạm, không đổi dependency runtime của nhóm:

```powershell
$browserTools = Join-Path $env:TEMP 'medhealth-browser-tools'
npm install --prefix $browserTools playwright
$env:NODE_PATH = Join-Path $browserTools 'node_modules'
node tests/browser/booking_smoke.cjs
```

Script khởi chạy server riêng trên cổng ngẫu nhiên, DB tạm, auth adapter chỉ trong process kiểm thử. Nó không gọi server demo đang chạy và không xóa DB demo. Ảnh chụp nằm trong thư mục tạm. Nếu Node/Edge/Playwright chưa có thì báo chưa chạy browser, không gọi đó là test đạt.

## 8. Tập nói 3 phút

Trước khi dùng mẫu dưới, tự chạy test, mở code và demo phần mình. Chỉnh lời kể theo việc đã thực hiện thật; không nhận các bước do Agent tự chạy là mình đã thao tác nếu chưa làm lại.

“Em phụ trách booking API và JS. AI hỗ trợ viết bản đầu; em kiểm chứng bằng test SQLite, cạnh tranh chỗ cuối và browser. Ở hàm create_appointment, danh tính lấy qua helper auth, key được tra trước capacity trong transaction. Cancel chỉ đổi trạng thái, không cộng sức chứa. JS giữ key khi chưa nhận được phản hồi và bỏ response cũ khi đổi tài khoản. Phần đăng nhập thật của bạn Thái vẫn cần ghép và chạy lại E2E.”

Sau câu giới thiệu, mở chính hàm/test và giải thích bằng dữ liệu giả. Không cần học thuộc nguyên văn; phải tự chỉ được một input, một output, một lỗi và một bằng chứng kiểm tra.
