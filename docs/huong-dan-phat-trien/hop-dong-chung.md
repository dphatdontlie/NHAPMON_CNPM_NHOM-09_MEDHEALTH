# Hợp đồng chung cho 5 AI Agent

Phiên bản đề xuất P0 ngày 13/12/2026. **Nhóm xác nhận trước khi scaffold.** Nếu đã có stack/mã kế thừa, sửa một bản chung rồi thông báo tất cả thành viên. Không để mỗi Agent tự đổi schema, URL hoặc tên export.

## 1. Công nghệ và cấu trúc mặc định

Python 3.12+, Flask 3.1.x, SQLite thư viện chuẩn, HTML/CSS/JS modules. Scaffold đã kiểm chứng trên Python 3.14.1 và khóa dependency trong requirements files. Phiên bản/máy khác cần thử lại. Frontend/API cùng server; không tự đổi stack hoặc nâng dependency riêng từng máy.

```text
medhealth/
  __init__.py             Hải: create_app, đăng ký blueprint, xử lý lỗi chung
  config.py               Hải: cấu hình theo môi trường và chế độ test
  db.py                   Hải: get_db/close_db, kết nối từng request
  schema.sql              Hải: schema đã chốt, không ai tự sửa song song
  commands.py             Hải: init-db, seed-demo, xử lý DB đã tồn tại
  auth.py                 Thái: auth_bp và toàn bộ auth/session helpers
  directory.py            Huy: directory_bp
  appointments.py         Đăng: appointments_bp
  templates/index.html    Hương: HTML shell, các root cố định
  static/css/app.css      Hương: style chung, form/list/card/error
  static/js/main.js       Hải: bootstrap các module
  static/js/ui.js         Hương: status/hỗ trợ UI dùng chung
  static/js/auth.js       Thái: form auth, apiFetch, sự kiện auth
  static/js/directory.js  Huy: tìm/lọc bác sĩ, profile và giờ trống
  static/js/booking.js    Đăng: xác nhận đặt, lịch của tôi, hủy
tests/
  conftest.py             Hải: fixture app/test DB/client, seed test
  test_bootstrap.py       Hải
  test_auth.py            Thái
  test_directory.py       Huy
  test_appointments.py    Đăng
  test_web_flow.py        Hương: test trình duyệt nếu đã cấu hình
docs/verification/       Từng người: báo cáo thật, không tự điền Pass
instance/medhealth.sqlite  DB local, được gitignore
requirements.txt         Hải: dependency runtime đã kiểm chứng
requirements-dev.txt     Hải: pytest và công cụ test được thống nhất
.env.example             Hải: chỉ khi app thật sự có đọc các biến đó
README.md                Hải: hướng dẫn thật sau khi chạy
```

`instance/`, `.venv/`, cache, file DB/WAL/SHM và secret không commit. Test tạo DB riêng trong tmp, không dùng DB demo hoặc production. Không đặt `test_*.py` chứa lệnh xóa DB demo.

### Quy tắc sở hữu

- Hải chuẩn bị schema, interface và placeholder đúng tên; thành viên thay nội dung **module mình** sau khi scaffold đã merge. Placeholder phải rõ chưa triển khai, không trả success giả.
- Hương sở hữu HTML/CSS/ui.js; không sửa auth.js/directory.js/booking.js thay người khác nếu chưa thống nhất.
- Thái sở hữu apiFetch trong auth.js; ai cần đổi wrapper phải trao đổi, không tạo ba wrapper khác nhau.
- Shared file cần sửa: báo Hải/Hương rồi merge lần lượt; không copy nguyên bản cũ ghi đè main mới.

## 2. Schema P0

Tên dùng `snake_case` trong DB và JSON để giảm mapping. ID là số nguyên. Timestamp lưu dạng UTC thống nhất `YYYY-MM-DDTHH:MM:SSZ`, timezone-aware khi so sánh. Client hiển thị Asia/Bangkok, query date là ngày tại múi giờ đó.

| Bảng | Trường và ràng buộc |
| --- | --- |
| users | id PK, full_name NOT NULL, email_normalized UNIQUE NOT NULL, password_hash NOT NULL, created_at NOT NULL |
| web_sessions | token_hash PK, user_id nullable FK users, csrf_token NOT NULL, expires_at NOT NULL, created_at NOT NULL |
| specialties | id PK, name NOT NULL, name_search NOT NULL |
| doctors | id PK, specialty_id FK, full_name, name_search, facility, bio, is_active |
| slots | id PK, doctor_id FK, start_at, end_at, capacity INTEGER > 0, is_active; unique(doctor_id,start_at); end_at > start_at |
| appointments | id PK, code UNIQUE, user_id FK, slot_id FK, status CHECK IN ('confirmed','cancelled'), reason, created_at, cancelled_at nullable |
| booking_requests | id PK, user_id FK, request_key, payload_hash, appointment_id FK, created_at; UNIQUE(user_id,request_key) |

Một user chỉ có tối đa một appointment `confirmed` cho cùng slot. Hải/Đăng dùng partial unique index hoặc cơ chế tương đương với kiểm tra trong transaction; lịch đã cancelled không chặn đặt lại nếu còn điều kiện.

Không cho client tự gửi owner `user_id`. Doctor được suy từ slot, không lưu riêng bác sĩ mâu thuẫn với slot. Bảng bệnh án chưa triển khai ở P0. Đây là schema rút gọn, không ghi đè ERD dài hạn mà không giải thích phạm vi.

### Kết nối và transaction

- `get_db()` trả sqlite3.Connection riêng cho request, sqlite3.Row, foreign_keys=ON, busy_timeout hữu hạn (đề xuất 5000ms). Cấu hình WAL khi khởi tạo DB nếu phù hợp môi trường local.
- Chọn chế độ transaction tường minh, ví dụ kết nối `isolation_level=None` và `BEGIN IMMEDIATE` cho giao dịch ghi. Không phối hợp autocommit mơ hồ khiến BEGIN chạy trong transaction khác.
- Đặt/hủy bắt đầu write transaction, kiểm tra và ghi bên trong cùng transaction, commit hoặc rollback khi lỗi. Mỗi connection chỉ dùng trong thread sở hữu nó; test cạnh tranh dùng connection/client riêng.
- DB bận quá timeout phải có lỗi có kiểm soát, không lộ stack trace. Không retry vô hạn.
- Capacity tính từ số lịch `confirmed`; `cancelled` không chiếm chỗ. Slot quá khứ luôn không đặt được.

## 3. Quy tắc demo để nhóm xác nhận

- Email trim/lowercase khi so sánh; kiểm tra định dạng hợp lý tại server.
- Mật khẩu bản demo 8–128 ký tự; hash bằng Werkzeug, không tự mã hóa/băm một lần SHA thuần. Đây là chính sách demo mới đề xuất, phải ghi rõ khi nhóm chốt.
- Tên 1–100 ký tự sau trim; lý do khám 1–500 ký tự, chỉ dữ liệu giả lập.
- Bệnh nhân đặt lịch được xác nhận ngay; hủy đúng chủ và chỉ trước `start_at`. Hủy lặp trả cùng trạng thái, không hoàn chỗ hai lần.
- Slot thuộc bác sĩ đang hoạt động, còn hoạt động, tương lai và chưa đầy mới đặt được.
- Khung thời gian không giao nhau của cùng bệnh nhân: **chưa đưa vào P0**; demo nêu rõ giới hạn này. Chống cùng slot trùng là bắt buộc.
- Seed ít nhất 3 chuyên khoa, 6 bác sĩ giả, khung giờ của 3 ngày tương lai; mỗi bác sĩ có nhiều khung, ít nhất một slot capacity=1 để test. Không đặt ngày cố định đã qua vào 15/12.
- Thời lượng phiên demo đề xuất 8 giờ. Không dùng “remember me” trong P0.

## 4. Phiên đăng nhập và CSRF

Để logout vô hiệu phiên ở server, không chỉ xóa cờ trong JS:

1. Cookie `medhealth_sid` chứa token ngẫu nhiên đủ mạnh, chỉ lưu hash token ở `web_sessions`. Không tự tạo JWT ở P0.
2. Cookie HttpOnly, SameSite=Lax, Path=/; Secure bật khi HTTPS, chỉ tắt trong cấu hình local HTTP được ghi rõ. Không trả token phiên trong JSON hoặc localStorage.
3. `GET /api/v1/auth/csrf` lấy/tạo session khách, trả `csrf_token` và cookie; session cũng lưu CSRF token tương ứng.
4. Tất cả POST/PATCH/DELETE API kiểm tra `X-CSRF-Token`, kể cả login/register/logout. Invalid/missing trả 403 `CSRF_INVALID`.
5. Login thành công hủy session khách/cũ, tạo token phiên + CSRF mới. Response trả user và csrf_token mới, cookie được set lại. Logout vô hiệu session đã đăng nhập, tạo session khách mới và trả csrf_token mới.
6. `/auth/me` xác minh token hash, hết hạn và user. Thiếu/hết phiên trả 401; frontend chuyển về trạng thái khách.
7. DB session hết hạn không dùng lại được. Rate limit login thất bại cơ bản theo session/IP với ngưỡng cấu hình và test; không coi đây là bảo vệ production đầy đủ.

Helper trong `medhealth/auth.py` do Thái cung cấp:

| Tên | Hợp đồng |
| --- | --- |
| `auth_bp` | Blueprint auth; URL đầy đủ thống nhất bên dưới |
| `require_user()` | Trả user sqlite3.Row nếu hợp lệ; nếu không phát sinh lỗi JSON 401 qua helper chung |
| `require_csrf()` | Xác minh header/session; lỗi JSON 403, không tạo side effect trước kiểm tra |
| `issue_session(user_id=None)` | Tạo và trả dữ liệu session/CSRF; response/cookie do auth handler quản lý rõ |

Hải và Thái chốt helper lỗi chung trong scaffold. Tránh import vòng: auth dùng db.py; directory không import app factory; appointments dùng db/auth helpers; factory chỉ đăng ký blueprint.

## 5. JSON và API

### Envelope

Success: `{ "data": ... }`. Error: `{ "error": { "code": "...", "message": "...", "fields": {} } }`.

Danh sách: `data.items`, `data.total`, `data.page`, `data.page_size`. Page mặc định 1, page_size 10, tối đa 50; query không hợp lệ trả 400. Ngoài page hiện có trả items rỗng và total đúng.

| Method + path | Người làm | Input | Output chính / mã |
| --- | --- | --- | --- |
| GET /api/v1/health | Hải | Không | 200 data.status='ok', không secret |
| GET /api/v1/auth/csrf | Thái | Cookie nếu có | 200 data.csrf_token, cookie khi tạo phiên |
| POST /api/v1/auth/register | Thái | full_name,email,password; CSRF | 201 data.user{id,full_name,email}; chưa tự login; 400 sai, 409 EMAIL_EXISTS |
| POST /api/v1/auth/login | Thái | email,password; CSRF | 200 data.user và data.csrf_token mới; 401 INVALID_CREDENTIALS, 429 thử sai quá ngưỡng |
| GET /api/v1/auth/me | Thái | Cookie | 200 data.user hoặc 401 AUTH_REQUIRED |
| POST /api/v1/auth/logout | Thái | Cookie và CSRF | 200 data.csrf_token mới; phiên cũ bị vô hiệu |
| GET /api/v1/specialties | Huy | Không | 200 data.items[{id,name}] |
| GET /api/v1/doctors | Huy | q,specialty_id,page,page_size | 200 danh sách chuẩn, bác sĩ active |
| GET /api/v1/doctors/{id} | Huy | ID | 200 data.doctor{id,full_name,specialty_id,specialty_name,facility,bio}; 404 không active/không tồn tại |
| GET /api/v1/doctors/{id}/slots | Huy | date=YYYY-MM-DD (Asia/Bangkok), bắt buộc | 200 data.items[{id,doctor_id,start_at,end_at,capacity,remaining,is_bookable}]; 400 date sai, 404 bác sĩ |
| POST /api/v1/appointments | Đăng | slot_id,reason; CSRF; Idempotency-Key | 201 data.appointment; retry cùng key/payload 200 cùng appointment_id |
| GET /api/v1/appointments/mine | Đăng | Cookie; page,page_size; status tùy chọn | 200 danh sách chỉ owner |
| POST /api/v1/appointments/{id}/cancel | Đăng | Cookie và CSRF | 200 data.appointment; lặp hủy vẫn 200; 404 ngoài quyền; 409 đã đến giờ |

Appointment JSON thống nhất: `id, code, doctor_id, doctor_name, specialty_name, facility, slot_id, start_at, end_at, status, reason, created_at, cancelled_at`. Không chứa password/hash/token.

### Lỗi đặt/hủy bắt buộc

`AUTH_REQUIRED` 401; `CSRF_INVALID` 403; `VALIDATION_ERROR` 400; `SLOT_NOT_FOUND` 404; `SLOT_UNAVAILABLE` 409 (inactive/quá khứ); `SLOT_FULL` 409; `ALREADY_BOOKED` 409; `IDEMPOTENCY_CONFLICT` 409 (key cũ, payload khác); `APPOINTMENT_NOT_FOUND` 404 kể cả không thuộc owner; `CANCEL_TOO_LATE` 409; lỗi DB bận được kiểm soát 503 `DATABASE_BUSY`.

### Thứ tự đặt lịch nguyên tử

Xác thực + CSRF + validate → BEGIN IMMEDIATE → tra booking_requests theo user/key → nếu đã có và payload trùng trả cùng kết quả, không tạo lại (kể cả lịch đã hủy thì trả trạng thái hiện tại) → nếu key/payload khác trả 409 → kiểm tra slot/owner active duplicate/capacity → tạo appointment + booking_request cùng transaction → commit. Lỗi rollback, không giữ reservation dở dang. Key cho request mới sau hủy phải mới.

Reason được trim và payload hash lấy JSON canonical của slot_id/reason đã chuẩn hóa. Hai user có thể dùng chuỗi key giống nhau nhưng là request khác. Giữ idempotency records trong bản demo, chưa có job dọn tự động.

## 6. Hợp đồng frontend

### HTML shell của Hương

`index.html` có title/lang=vi, nav và vùng: `#auth-root`, `#directory-root`, `#booking-root`, `#appointments-root`, `#global-status`. Mỗi root chỉ do module được giao render. Nav không được hiển thị nội dung riêng của người cũ sau logout.

| Module | Exports | Trách nhiệm |
| --- | --- | --- |
| auth.js (Thái) | `initAuth()`, `apiFetch(path, options={})`, `getCurrentUser()` | Form register/login/logout, lấy CSRF/cookie, trạng thái user, fetch wrapper |
| directory.js (Huy) | `initDirectory()` | Render danh sách/filter/profile/slot trong directory-root, phát slot-selected |
| booking.js (Đăng) | `initBooking()` | Render xác nhận ở booking-root, lịch/hủy ở appointments-root |
| ui.js (Hương) | `setGlobalStatus(message,kind='info')` | textContent, aria-live, thông báo chung; không chứa API nghiệp vụ |
| main.js (Hải) | Bootstrap async | Khởi tạo auth trước, rồi directory và booking; catch lỗi có thông báo |

`apiFetch` gọi `/api/v1` + path, `credentials:'same-origin'`, JSON theo contract; tự lấy CSRF nếu chưa có khi gửi mutation, set header; parse envelope; success trả **data**, error throw object/Error có `status,code,message,fields`. Wrapper cập nhật CSRF khi login/logout. Không tự retry POST booking vô điều kiện. Nếu 401, cập nhật user=null và phát auth-changed; không redirect vòng lặp hoặc đọc cookie HttpOnly bằng JS.

Events dùng `window.dispatchEvent(new CustomEvent(...))`:

- `medhealth:auth-changed`, detail `{user: userObjectOrNull}`.
- `medhealth:slot-selected`, detail `{slot,doctor}`; click slot bookable mới phát.
- `medhealth:appointments-changed`, detail `{slot_id}`; directory refresh số chỗ từ server, booking refresh danh sách.

Mỗi module đăng ký listener một lần. Sau login booking tải lịch; sau logout xóa dữ liệu riêng. Huy hiển thị slot chưa login vẫn được; Đăng nhắc đăng nhập trước xác nhận, không cố gửi request dưới danh tính giả.

Vì initAuth chạy trước khi các module khác đăng ký listener, initBooking phải đọc getCurrentUser() ngay khi khởi tạo để xử lý phiên đã đăng nhập, rồi mới dựa vào auth-changed cho các thay đổi tiếp theo. Không chờ một event khởi tạo đã phát trước đó.

CSS classes chung: `form-field`, `field-error`, `button-primary`, `button-secondary`, `card`, `status`, `empty-state`, `loading-state`, `slot-button`. Dùng element native, label, keyboard/focus; báo lỗi bằng chữ, không chỉ màu. Render dữ liệu người dùng bằng textContent, không ghép innerHTML không escape.

## 7. Các lệnh Hải phải triển khai và kiểm chứng

Đây là **hợp đồng lệnh dự kiến**, chỉ dùng được sau PR scaffold; không nói hiện đã có.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m flask --app medhealth:create_app init-db
.\.venv\Scripts\python.exe -m flask --app medhealth:create_app seed-demo
.\.venv\Scripts\python.exe -m flask --app medhealth:create_app run --host 127.0.0.1 --port 5000
```

Terminal khác chạy `.\.venv\Scripts\python.exe -m pytest -q`. requirements-dev phải bao gồm runtime (ví dụ `-r requirements.txt`). CLI init-db không tự drop dữ liệu hiện có; reset cần cờ rõ và chỉ trên DB demo, không chạy khi đang test concurrence/demo thật.

Từng module có test DB tách biệt. Rate limit/reset fixtures không làm ảnh hưởng DB demo. Frontend phải được mở qua Flask, không double-click HTML thành `file://` và không dùng Live Server khác port.

## 8. Tài liệu chính thức để Agent kiểm tra

- [Flask: installation](https://flask.palletsprojects.com/en/stable/installation/).
- [Flask: application setup](https://flask.palletsprojects.com/en/stable/tutorial/factory/).
- [Flask: SQLite theo request](https://flask.palletsprojects.com/en/stable/tutorial/database/).
- [Python sqlite3 và transaction control](https://docs.python.org/3/library/sqlite3.html).

Không coi ví dụ trong tài liệu là bộ auth production đã hoàn thiện. Các quyết định ở đây là contract demo của nhóm; sau khi chạy phải ghi kết quả thực tế và giới hạn.
