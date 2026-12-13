# Thái: làm tài khoản và phiên thật

Nhánh: `feature/thai-auth`. Tham chiếu Jira lịch sử SCRUM-1/5; Đăng xác nhận ticket thực trước cập nhật. Bạn chuyển từ viết yêu cầu sang code form + API + kiểm thử tài khoản.

## 1. File và giao diện bạn sở hữu

`medhealth/auth.py`, `static/js/auth.js`, `tests/test_auth.py`, `docs/verification/thai-auth.md`. Không tự sửa schema/app factory/HTML shell của người khác. Nếu contract không đủ, trao đổi Hải/Đăng trước khi thay.

Bạn cung cấp `auth_bp`, `require_user`, `require_csrf`, `issue_session` và frontend exports `initAuth`, `apiFetch`, `getCurrentUser` đúng [contract](hop-dong-chung.md). Module directory/booking sẽ dùng wrapper của bạn.

## 2. Làm lần lượt

1. Đợi scaffold merge; trên clone sạch cập nhật main, tạo `feature/thai-auth`, chạy health trước. Nếu môi trường lỗi, gửi Hải log, chưa viết một app khác để né lỗi.
2. Dùng Agent đọc schema/session/JSON contract và helper lỗi chung.
3. Triển khai endpoint csrf/session khách trước; kiểm thử cookie HttpOnly, session hash trong DB, CSRF thiếu/sai không được mutation.
4. Triển khai đăng ký: validate input, chuẩn hóa email, hash mật khẩu Werkzeug, giao dịch tạo user; email trùng 409, không tạo bản ghi dư. Không tự login sau register theo contract.
5. Triển khai login: thông báo chung sai email/mật khẩu; session mới/CSRF mới, vô hiệu session cũ; không lưu plaintext/hash trong response.
6. Triển khai me/logout: kiểm tra DB session và hết hạn; logout thu hồi token ở server, không chỉ xóa JS/cookie. Session khách mới để form vẫn gửi được sau logout.
7. Thêm giới hạn thử login thất bại có ngưỡng cấu hình, kiểm thử đạt ngưỡng 429 và cách reset trong fixture. Không rate limit test làm hỏng phiên demo của cả nhóm.
8. Viết `apiFetch`: credentials same-origin, JSON, CSRF header với POST, parse envelope, lỗi có code/status/fields; không tự thử lại đặt lịch làm phát sinh request mới. Lấy CSRF khi cần; cập nhật token sau login/logout.
9. Form register/login/logout chỉ render trong `#auth-root`; label và lỗi theo trường. Bấm gửi khóa nút đang xử lý, lỗi giữ dữ liệu phù hợp, không giữ mật khẩu trong log/storage.
10. `initAuth` tải CSRF, gọi me nếu có; khách 401 là trạng thái bình thường, không hiển thị như server sập. Phát `medhealth:auth-changed` khi user thay đổi.
11. Tự mở Web: đăng ký user A → login → F12 Network xem request/response → reload vẫn login → logout → gọi lại API cần user bị chặn. Đừng lấy ảnh chứa password/cookie.
12. Tạo user B để Đăng test owner. Test bằng fixture tự tạo user, không phụ thuộc dữ liệu user thật trong DB demo.
13. Chạy `tests/test_auth.py`, sửa lỗi, ghi lệnh/kết quả; nhờ Đăng thử apiFetch và require_user bằng booking trước khi merge.
14. Commit code + test + báo cáo thuộc phần mình; push `feature/thai-auth`, PR vào main, Đăng/Hải review. Không đóng ticket đăng nhập khi helper/session còn fake.

## 3. Ca kiểm thử bắt buộc

| Ca | Mong đợi |
| --- | --- |
| Register đúng | 201, DB có 1 user, hash khác mật khẩu, không có mật khẩu trong response |
| Email khác hoa/thường nhưng trùng | 409, không tạo thêm user |
| Thiếu/sai trường; password ngoài 8–128 theo chính sách chốt | 400 với lỗi field phù hợp |
| Login đúng | user và CSRF mới; cookie mới; token cũ không còn được xác thực |
| Login sai | 401 chung, không phân biệt tài khoản tồn tại |
| Quá ngưỡng thử sai | 429 theo cấu hình được ghi rõ |
| Me thiếu/hết phiên | 401; không trả user của request trước |
| POST thiếu/sai CSRF | 403, không tạo user/login/booking side effect |
| Logout rồi dùng lại token cũ | Không truy cập tài nguyên private; không chỉ kiểm tra cookie client đã bị xóa |
| Logout rồi đăng nhập lại | Lấy CSRF mới và hoạt động bình thường |

## 4. Prompt AI Agent

```text
Tôi là Thái, feature/thai-auth, MedHealth. Scaffold đã merge tại [SHA THẬT].
Đọc git status, schema, error helpers, hợp đồng P0; chỉ sửa auth.py/auth.js,
test_auth.py và báo cáo của tôi. Không tự chọn JWT/React hoặc đổi schema.

Làm csrf, register, login, me, logout đúng endpoint/envelope. Cookie sid ngẫu
nhiên HttpOnly/SameSite, DB chỉ giữ token_hash; hết hạn/thu hồi ở server.
CSRF kiểm tra cho tất cả mutations kể cả login/register/logout; rotate sid/CSRF
sau login/logout. Dùng Werkzeug hash mật khẩu, validate server, email unique
chuẩn hóa, lỗi login chung và rate limit demo có test/config.

Làm require_user/require_csrf/issue_session đúng interface để booking dùng.
JS export initAuth/apiFetch/getCurrentUser đúng contract; apiFetch same-origin,
csrf/header/envelope/error nhất quán, không auto-retry booking. Render form chỉ
trong auth-root, dữ liệu textContent, không lưu token/password localStorage,
phát auth-changed và xử lý khách 401 bình thường khi khởi tạo.

Viết test thực với SQLite tmp và Flask client: đăng ký/email trùng, login sai,
session fixation/rotate, hết hạn, CSRF và logout token cũ. Chạy test và nếu có
browser thì kiểm tra form thật. Ghi kết quả thực trong docs/verification/thai-auth.md,
không tự ghi Pass khi chưa chạy. Không commit/push trước khi tôi yêu cầu.
Sau đó giải thích luồng đăng nhập và hỏi tôi các câu vấn đáp theo code đã viết.
```

## 5. Bạn phải trình bày được

- Gõ mật khẩu trong form → API kiểm tra/hash verify → tạo session → cookie → request tiếp theo server tra session. Chỉ vị trí thật trong code.
- Hash mật khẩu khác mã hóa có thể giải ngược; không dùng MD5/SHA thuần cho password.
- Cookie HttpOnly JS không đọc được nhưng trình duyệt gửi theo request phù hợp; không tự đọc cookie token bằng JS.
- CSRF khác xác thực: người đã login vẫn cần kiểm tra nguồn yêu cầu mutation phù hợp; token CSRF không thay kiểm tra owner.
- Frontend validate giúp UX; server vẫn validate vì request có thể gửi trực tiếp.
- Giới hạn demo là bệnh nhân; chưa có đầy đủ quản trị/bác sĩ/tiếp nhận.

Mở commit mình, một request Network và một test logout token cũ. Không đọc danh sách endpoint thay cho minh họa chạy thật.
