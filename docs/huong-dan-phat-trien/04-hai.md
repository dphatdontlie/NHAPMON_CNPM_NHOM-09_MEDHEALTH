# Hải: dựng khung chạy được cho cả nhóm

Nhánh: `feature/hai-bootstrap`. Đây là việc cần hoàn thành trước để người khác code trên cùng nền. Đọc [hợp đồng chung](hop-dong-chung.md), không tự làm auth/directory/booking đầy đủ thay các thành viên.

## 1. Sản phẩm bạn phải giao

- App factory Flask, API health và route `/` mở HTML.
- SQLite schema, kết nối/request, CLI init/seed và test DB riêng.
- Khung frontend modules/HTML roots đúng contract.
- Manifest có phiên bản đã kiểm chứng, `.gitignore`, README chạy được trên máy thứ hai.
- PR scaffold nhỏ, không có secret/DB/venv, log test và SHA.

## 2. Thao tác từng bước

1. Cùng Huy/Đăng xác nhận có code kế thừa/stack khác không. Có thì dùng phương án chốt, sửa contract một lần trước code. Chưa có thì theo Flask/SQLite mặc định.
2. Clone đúng repo vào folder mới, cấu hình tên/email cá nhân theo [thao tác chung](thao-tac-chung.md).
3. Trên main sạch tạo `git switch -c feature/hai-bootstrap`.
4. Đưa hợp đồng cho Agent đọc; yêu cầu liệt kê cấu trúc và API helper trước khi tạo file.
5. Giao Agent scaffold theo prompt ở mục 4. Kiểm tra nó không chọn React/Node backend khác stack.
6. Tạo venv, cài dependency bằng interpreter trong venv. Cài runtime/dev cần thiết; khóa phiên bản thực đã chạy, không nâng mọi thư viện cũ tự động.
7. Agent tạo schema theo contract, có constraints/index; chưa cho CLI xóa DB đang có dữ liệu. `init-db` nếu DB đã tồn tại phải từ chối reset hoặc xử lý an toàn và hướng dẫn rõ.
8. `seed-demo` tạo dữ liệu giả 3 chuyên khoa, 6 bác sĩ, slot ngày tương lai theo Asia/Bangkok rồi lưu UTC. Gọi seed lại không nhân đôi cùng dữ liệu hoặc xóa lịch người dùng; nếu reset cần một lệnh riêng và xác nhận DB demo.
9. App factory đăng ký blueprint. Tạo placeholder export đúng tên để app chạy, nhưng endpoint chưa triển khai trả 501/có thông báo rõ thay vì fake success. Ghi test/placeholder nào chờ người khác thay.
10. Tạo HTML skeleton roots, JS main imports và init exports đúng contract. Hương thay HTML/CSS sau; không tranh sửa index/main giữa các nhánh khi đang tích hợp.
11. Chạy health 200, mở `/` và kiểm tra không lỗi import/JS. DB chưa có thì báo hướng dẫn init rõ.
12. Tạo fixture `app`, `client`, `db_path` cho pytest; mỗi test cô lập, `tmp_path`, không trỏ instance DB demo. Test seed ngày tương lai, FK, schema, health và app factory cấu hình test.
13. Trao đổi Thái về helper lỗi/auth để không có import vòng. `auth.py` placeholder chưa triển khai chỉ đúng chữ ký, test auth chưa được tính đạt.
14. Nhờ một thành viên clone **nhánh scaffold** và chạy đúng README. Ghi OS/Python, SHA và kết quả thật; không chờ đến đêm cuối mới xác minh máy thứ hai.
15. Stage file code/setup của mình, đọc diff. Commit theo việc thật, ví dụ `SCRUM-17: dựng Flask và SQLite demo`; push nhánh.
16. Mở PR, Đăng/Huy review schema và chạy lại. Merge xong gửi SHA cùng lệnh setup cho cả nhóm. Thông báo: “bắt đầu tạo nhánh tính năng từ main sau SHA …”.

## 3. Test tối thiểu

- Factory tạo app với DB test tùy chỉnh, không truy cập DB demo.
- Health trả JSON contract 200.
- FK chặn appointment tham chiếu user/slot không tồn tại; slot capacity <=0 bị từ chối.
- Seed có bác sĩ/chuyên khoa và slot tương lai; gọi lại không nhân đôi.
- Init không drop dữ liệu hiện có âm thầm.
- Homepage có roots và load module không 404.
- Timestamp dùng một định dạng UTC, filter ngày địa phương có dữ liệu.

Các test này chưa chứng minh auth/booking hoạt động. Ghi rõ khác nhau giữa bootstrap đã chạy và endpoint còn 501.

## 4. Prompt cho Agent

```text
Tôi là Hải, triển khai scaffold MedHealth trên feature/hai-bootstrap.
Đọc hướng dẫn chung và hop-dong-chung.md, kiểm tra đúng repo, working tree,
stack/code kế thừa trước. Nếu chưa có stack khác, thực hiện phương án đã được
nhóm xác nhận: Python + Flask + SQLite + HTML/CSS/JS cùng origin.

Chỉ làm file Hải sở hữu: app factory/config/db/schema/commands, manifests,
fixtures/bootstrap tests, main.js, README/.gitignore và skeleton được thỏa thuận.
Tạo auth/directory/booking placeholder đúng exports/blueprint, không fake success
và không triển khai toàn bộ phần thành viên khác. Ghi rõ pending.

Schema đúng contract: users, web_sessions, specialties, doctors, slots,
appointments, booking_requests; constraints FK/unique/check/partial index.
Kết nối sqlite riêng từng request, transaction tường minh phù hợp BEGIN IMMEDIATE,
busy_timeout và xử lý DB bận. Test dùng DB tmp riêng.
CLI init-db không drop DB có sẵn; seed-demo dữ liệu giả và slot tương lai,
chạy lặp không nhân đôi. Cấu hình bảo vệ secret/DB/venv không bị commit.

Scaffold initAuth/initDirectory/initBooking và HTML roots đúng hợp đồng để
các thành viên thay module riêng. Chạy pytest bootstrap, health và kiểm tra Web.
Viết README từ lệnh thật đã chạy; freeze dependency hợp lý, không đổi stack.
Tạo docs/verification/hai-bootstrap.md ghi kết quả thật và placeholder/test pending.
Không commit/push/merge trước khi tôi đọc diff và yêu cầu. Báo việc cần phối hợp.
```

## 5. Bàn giao và vấn đáp

Bạn tự làm từ terminal mới: venv → install → init → seed → run → health/Web. Giải thích app factory là tạo app từ cấu hình; SQLite là file dữ liệu trên máy server; clone không tự có DB vì DB đã gitignore; seed là dữ liệu giả để thử. Chỉ đúng file schema/kết nối và một test bảo vệ DB demo.

Nếu thầy hỏi “tại sao máy khác chạy được?”, mở README và bằng chứng đã thử trên máy thứ hai. Nếu chưa thử, nói đúng chưa xác minh. Nếu hỏi “thành viên khác làm gì?”, chỉ module ownership, không nhận phần auth/booking do bạn scaffold rỗng là chức năng hoàn tất.
