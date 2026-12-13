# Đăng: triển khai đặt/hủy lịch và tích hợp

Nhánh: `feature/dang-booking`. Bạn không chỉ quản lý: bạn trực tiếp dùng Agent viết module nghiệp vụ chính và kiểm tra nó. Jira tham chiếu SCRUM-23/24 và phần hủy của SCRUM-25, phải đọc ticket thật trước khi cập nhật; chưa triển khai đổi lịch thì chưa đóng toàn bộ SCRUM-25.

## 1. Sản phẩm bạn sở hữu

- `medhealth/appointments.py`: POST đặt, GET mine, POST cancel.
- `static/js/booking.js`: xác nhận đặt, danh sách lịch và hủy.
- `tests/test_appointments.py`: owner, capacity, idempotency, concurrency.
- `docs/verification/dang-booking.md` và bản chốt demo chung.

Bạn review PR cả nhóm nhưng không tạo/đổi tác giả code người khác. Giữ thời gian cho phần booking của mình; các module khác để đúng người xử lý.

## 2. Việc đầu buổi cho nhóm trưởng

1. Gửi cả nhóm [README phát triển](README.md) và [contract](hop-dong-chung.md), yêu cầu mỗi người đọc phần mình.
2. Xác nhận stack/mã kế thừa. Nếu chấp nhận phương án mặc định, ghi quyết định vào ADR/biên bản thật và chốt không đổi giữa chừng.
3. Hải làm scaffold trước, các bạn khác chuẩn bị theo contract. Merge scaffold sau kiểm tra máy thứ hai; thông báo SHA.
4. Tạo bảng nhóm với 5 nhánh, PR, kết quả test, phụ thuộc. Không cần tạo thêm nhiều công cụ quản lý mới.
5. Chọn ticket/subtask phát triển trong Jira đúng MedHealth. Phân biệt ticket tài liệu cũ với công việc code mới và phần US chưa làm.

## 3. Bạn dùng Agent triển khai từng bước

1. Trên clone main sạch sau scaffold: `git switch -c feature/dang-booking`.
2. Agent đọc schema, transaction mode, auth helpers và contract. Yêu cầu giải thích dependency đang có/placeholder trước khi code.
3. Làm GET mine: dùng require_user, query theo user lấy từ session. Không nhận user_id từ query để đổi chủ. Trả appointment JSON có doctor/slot/status, pagination contract.
4. Làm POST booking: auth + CSRF + validate, slot_id số nguyên, reason 1–500 theo chính sách nhóm chốt, Idempotency-Key bắt buộc độ dài hợp lý.
5. Mở BEGIN IMMEDIATE; xem request key cũ trước capacity. Nếu cùng user/key/payload thì trả cùng lịch; khác payload trả 409. Kiểm tra slot tương lai/active/doctor active, active duplicate và chỗ còn; insert appointment và booking_request cùng transaction, commit.
6. Mã lịch phải unique và không dựa vào số ngẫu nhiên dễ trùng mà không xử lý collision; có thể dựa vào ID sau insert theo cách đã chốt. Không dùng client timestamp làm định danh chủ sở hữu.
7. Mọi lỗi rollback. Bắt unique/constraint theo ngữ nghĩa; không catch mọi lỗi rồi trả 200 hoặc “hết chỗ” cho tất cả lỗi server.
8. Làm POST cancel: tra lịch theo id **và owner**, ngoài quyền trả 404; nếu đã cancelled trả trạng thái hiện tại; nếu confirmed và chưa đến start_at thì chuyển cancelled trong transaction. Không xóa bản ghi/key hoặc tự cộng capacity.
9. Sau auth merge, test thật với hai user. Trước đó có thể viết test fixture theo contract nhưng không tính tích hợp đạt nếu auth vẫn stub.
10. JS booking lắng nghe slot-selected, render xác nhận bằng dữ liệu slot/doctor và nhập reason. Khách nhìn thấy yêu cầu đăng nhập, không gửi booking dưới tài khoản tự gán.
11. Khi người dùng xác nhận, tạo một Idempotency-Key cho **một ý định đặt**; khóa nút khi request đang chạy. Lỗi mạng chưa rõ kết quả thì giữ key/payload để retry; người dùng chọn slot/sửa reason thành ý định mới thì tạo key mới. Không tạo key mới tự động sau timeout rồi đặt trùng.
12. Success hiển thị mã/trạng thái và phát appointments-changed để refresh DB-backed lists; POST replay 200 cũng xem là thành công, không chỉ chấp nhận 201.
13. Mine tải khi đăng nhập, xóa khi logout. Hủy có xác nhận và trạng thái đang xử lý; thành công refresh slot/list qua API, không chỉ xóa card trên frontend.
14. Viết/chạy test ở mục 4. Thử trình duyệt qua Network, reload và restart server để xem persist. Không reset DB khi test cạnh tranh.
15. Stage module/test/report đúng mình, commit/push `feature/dang-booking`; nhờ Huy/Thái review transaction/auth. Bạn cũng cần reviewer.
16. Sau merge toàn bộ, chuyển sang quy trình [tích hợp](tich-hop-va-demo.md), chạy lại từ clone sạch và chốt SHA demo.

## 4. Test bắt buộc, dùng DB test riêng

| Ca | Điều kiện đạt |
| --- | --- |
| Đặt hợp lệ | 201, đúng owner/slot, một lịch, remaining giảm một |
| Không có user/CSRF sai | 401/403, không có insert |
| Slot quá khứ/đầy/inactive | Lỗi đúng code, DB không đổi |
| Hai request đồng thời chỗ cuối | Hai client/connection/user riêng, barrier để cạnh tranh; chỉ một confirmed, request còn lại full/controlled conflict |
| Cùng user/key/payload gửi lại | 200 cùng ID, không có lịch thứ hai |
| Cùng key nhưng payload khác | 409, lịch cũ không bị đổi |
| Hai key khác nhau của cùng user cùng slot | Không tạo hai confirmed; một request bị ALREADY_BOOKED |
| Xem mine | A chỉ thấy lịch A, total đúng; B không xuất hiện |
| Hủy lịch người khác | 404, trạng thái và chỗ không đổi |
| Hủy đúng chủ trước giờ | cancelled, remaining tính lại tăng đúng một |
| Hủy lặp | Kết quả ổn định, không over-increment capacity |
| Hủy sau giờ | 409, không đổi |
| Replay key cũ sau khi lịch bị hủy | Trả lịch cũ cancelled, không tạo booking mới; đặt lại cần key mới |
| Restart DB/app | Dữ liệu user/lịch vẫn đọc được sau khởi động, không tự seed reset |

Test cạnh tranh phải tạo Flask test client/DB connection riêng mỗi thread/process; không truyền chung SQLite connection sang thread khác. Nếu gặp locked/busy, xem transaction và timeout, không tắt test để báo đạt.

## 5. Prompt cho Agent của bạn

```text
Tôi là Đăng, nhóm trưởng nhưng trực tiếp làm feature/dang-booking.
Repo MedHealth nhóm 09. Đọc status, scaffold, contract P0, auth helpers, DB mode.
Chỉ sửa appointments.py/booking.js/test_appointments.py và báo cáo phần tôi.
Không đổi schema/auth wrapper/HTML shell nếu chưa phối hợp Hải/Thái/Hương.

Làm POST appointments, GET appointments/mine, POST id/cancel đúng JSON/API.
Auth và CSRF trước side effect, owner từ session, lịch người khác trả 404.
BEGIN IMMEDIATE và rollback phù hợp connection mode; capacity/active duplicate
kiểm tra trong cùng transaction. Idempotency lookup trước kiểm tra chỗ,
unique(user,key), payload canonical hash, request+appointment insert nguyên tử.
Hủy idempotent trước giờ, không xóa lịch hoặc tăng cột capacity.

JS initBooking nhận slot-selected; dùng apiFetch của Thái. Form xác nhận,
lịch mine, hủy, lỗi/tải/rỗng rõ. Giữ request key khi lỗi mạng chưa rõ kết quả,
key mới chỉ cho ý định mới; success/replay refresh qua appointments-changed.
Logout xóa dữ liệu người cũ. Không fake DB bằng localStorage.

Test thực SQLite tmp: capacity cuối đồng thời bằng hai client/connection,
owner A/B, CSRF, replay/payload conflict, active duplicate, cancel lặp/quá giờ,
persist. Chạy test, ghi kết quả thật và phần chưa tích hợp do dependency.
Không giảm kiểm tra an toàn để lấy demo. Chưa commit/push cho đến khi tôi yêu cầu.
Giải thích transaction/idempotency/owner theo code và vấn đáp tôi từng câu.
```

## 6. Vấn đáp bạn cần trả lời

- Một click đặt lịch đi qua JS wrapper, session/CSRF, transaction, DB, JSON và render ở đâu?
- Tại sao disable nút chưa đủ chống trùng? Request có thể gửi lại hoặc từ hai client; server phải bảo vệ.
- Idempotency key có phải user_id không? Không; nó định danh một ý định gửi, phạm vi theo user, không thay quyền owner.
- Tại sao phải kiểm tra key cũ trước chỗ còn? Request đã thành công trước đó cần replay dù slot hiện đã đầy.
- Hủy làm gì trong CSDL? Chuyển trạng thái và thời điểm, không xóa lịch; số chỗ là phép tính từ confirmed.
- App đã làm tới đâu? Một luồng bệnh nhân local, chưa các nghiệp vụ khám/bệnh án/đổi lịch hoặc vai trò khác.

Mở một test chỗ cuối, commit chứa module và thao tác demo đặt/hủy thật. Vai trò nhóm trưởng thể hiện thêm qua review/tích hợp, không thay cho code cá nhân.
