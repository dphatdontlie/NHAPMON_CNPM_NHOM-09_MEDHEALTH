# Kế hoạch giao việc phát triển MedHealth trước vấn đáp 15/12/2026

> Đã bổ sung scaffold dùng chung trên main theo yêu cầu nhóm trưởng. Đọc [bàn giao nền](../FOUNDATION-HANDOFF.md) và README ở root trước; Hải kiểm chứng/cải thiện nền hiện có, không tạo app thứ hai. Các module tính năng vẫn chờ từng thành viên triển khai.

Lập ngày 13/12/2026. Thầy cho phép dùng AI Agent. Mục tiêu của bộ này là để **5 thành viên tự dùng Agent tạo code, chạy kiểm tra và commit phần của mình**, trước ngày vấn đáp. Người soạn chỉ chuẩn bị hướng dẫn; bộ file này không chứa ứng dụng đã triển khai.

## 1. Kết quả nhóm hướng tới

Một Website chạy local với dữ liệu SQLite thật, hoàn thành luồng:

**Đăng ký → đăng nhập → tìm bác sĩ → xem giờ trống → đặt lịch → xem lịch của mình → hủy lịch.**

Đóng/mở trình duyệt hoặc khởi động lại server không được làm mất tài khoản/lịch đã lưu. Không dùng localStorage/JSON tĩnh để giả làm backend/CSDL. Danh mục bác sĩ và slot là dữ liệu seed giả lập; tài khoản và lịch được tạo qua API thật.

### Phạm vi tối thiểu cần đạt (P0)

- Tài khoản bệnh nhân, phiên đăng nhập, đăng xuất; người A không xem/hủy lịch B.
- Danh sách bác sĩ, tìm tên và lọc chuyên khoa, giờ trống theo ngày.
- Đặt một slot còn chỗ; chống gửi lặp và không vượt sức chứa khi đặt đồng thời.
- Danh sách lịch cá nhân; hủy một lịch tương lai đúng chủ sở hữu, cập nhật số chỗ.
- Có thông báo tải/rỗng/lỗi; có hướng dẫn chạy từ clone sạch và bằng chứng kiểm thử.
- Mỗi người có commit code và giải thích được phần đã làm.

### Chưa làm trước vấn đáp nếu P0 chưa xong

Đổi lịch, bệnh án, vai trò bác sĩ/tiếp nhận/quản trị có giao diện riêng, email/push, quên mật khẩu qua email, thanh toán, Mobile/Desktop, deploy public. Có thể giữ trong Product Backlog nhưng không gắn nhãn đã hoàn thành.

Trong bản demo, đặt lịch được **xác nhận ngay**. Chỉ có trạng thái `confirmed` và `cancelled`; đây là phạm vi P0 thu gọn cần ghi vào tài liệu, không âm thầm thay toàn bộ mô hình nghiệp vụ dài hạn. Các quy tắc demo cụ thể nằm trong [hợp đồng chung](hop-dong-chung.md).

## 2. Chia việc: cả 5 người đều viết code

| Người | Phần code chính | File sở hữu | Kết quả tự demo |
| --- | --- | --- | --- |
| Hải | Khung Flask, kết nối/schema/seed CSDL, cách chạy và khởi động frontend | app factory, db/schema, CLI, manifest, JS bootstrap, README | Tạo DB, seed, bật server và mở Web từ clone sạch |
| Thái | Đăng ký/đăng nhập/đăng xuất, phiên và CSRF; form tài khoản | auth API/helper, auth.js, test auth | Tạo tài khoản, sai mật khẩu, login/logout, bảo vệ request |
| Huy | API bác sĩ, chuyên khoa, slot và module tìm kiếm | directory API, directory.js, test directory | Tìm/lọc, xem profile/slot; số chỗ phản ánh lịch thật |
| Hương | HTML/CSS và trạng thái điều hướng; kiểm thử Web | template, CSS, ui.js, test trình duyệt/kịch bản | Luồng người dùng rõ, loading/empty/error; chạy trên trình duyệt |
| Đăng | API đặt/xem/hủy lịch, booking.js và kiểm thử tích hợp | appointment API, booking.js, test booking | Đặt/hủy thật, không vượt chỗ, không truy cập chéo; tích hợp cả nhóm |

Đây là **phân công mới cho phát triển tính năng**, nối tiếp phần tài liệu cũ. Ticket Sprint 0 trước đây vẫn ghi nhận tài liệu/setup, không tự biến thành ticket tính năng. Nhóm đọc Jira thật và chọn/tách công việc phù hợp ở Sprint 1 hoặc sprint phát triển được nhóm thống nhất.

## 3. Đọc theo thứ tự

1. Cả nhóm: [chuẩn bị máy, Git và cách dùng Agent](thao-tac-chung.md).
2. Cả nhóm/Agent: [hợp đồng API, schema, module và DOM](hop-dong-chung.md).
3. Mỗi người mở file đúng mình:
   - [Đăng: đặt/hủy lịch và tích hợp](01-dang.md).
   - [Thái: tài khoản và phiên](02-thai.md).
   - [Huy: bác sĩ và giờ trống](03-huy.md).
   - [Hải: scaffold và CSDL](04-hai.md).
   - [Hương: giao diện và kiểm thử Web](05-huong.md).
4. Đăng/Hải: [quy trình tích hợp và kiểm tra cuối](tich-hop-va-demo.md).

Mỗi file có prompt riêng. Agent phải đọc hợp đồng chung trước khi code. Không chỉ gửi một câu “xây MedHealth hoàn chỉnh”.

## 4. Chốt stack trong 15 phút đầu

1. Kiểm tra có mã nguồn kế thừa/stack đã được nhóm quyết định chưa.
2. Nếu có, ưu tiên giữ stack đó; Đăng/Hải/Huy điều chỉnh hợp đồng và đường dẫn một lần, báo cả nhóm trước khi chạy Agent. Không tự dịch nửa backend sang stack khác.
3. Nếu chưa có, phương án mặc định: **Python 3.12+ + Flask 3.1.x + SQLite qua sqlite3 + HTML/CSS/JavaScript modules**. Nền đã kiểm chứng trên Python 3.14.1; phiên bản/máy khác cần thử lại. Mỗi máy chọn một interpreter cụ thể.
4. Web và API cùng origin `http://127.0.0.1:5000`, không cần React/Vite/CORS trong P0. Không dùng dịch vụ cloud hoặc API key để demo.
5. Ghi lựa chọn thật vào ADR. Có ý kiến khác thì giải quyết trước scaffold; không để 5 Agent tự chọn riêng.

Phương án này giảm phần cài dependency frontend và cấu hình nhiều server. Flask hỗ trợ mô hình application factory và kết nối SQLite theo request; tham khảo tài liệu chính thức ở cuối hợp đồng chung. Python/Flask vẫn phải được kiểm tra trên từng máy.

## 5. Thứ tự làm để không chờ nhau sai chỗ

| Mốc theo kết quả | Người làm | Điều kiện chuyển mốc |
| --- | --- | --- |
| A. Khóa phạm vi và hợp đồng | Cả nhóm, Đăng điều phối | Stack/API/schema/file ownership đã thống nhất |
| B. Khung chạy được | Hải, Hương phối hợp | Clone → venv → init-db/seed → server → health 200 → HTML mở được |
| C. Làm song song | Thái auth; Huy directory; Hương UI; Đăng booking | Mọi người tạo nhánh từ commit scaffold đã merge |
| D. Backend đọc/phiên ổn định | Review rồi merge Thái/Huy | API đúng contract, test độc lập đạt, không ghi đè shared files |
| E. Đặt lịch + frontend thật | Đăng/Hương tích hợp | Luồng có dữ liệu DB, không mock che phần chưa có |
| F. Kiểm tra và sửa | Cả 5 người | Test P0 đạt, trình duyệt đúng, clone sạch chạy, mỗi người tự mở commit |
| G. Chốt demo | Đăng ghi SHA; từng người tập vấn đáp | Có bản đã chạy, dữ liệu giả, không mở rộng sát giờ |

Đăng có thể code booking song song theo interface auth/db đã định, nhưng test có phiên thật và E2E chỉ kết luận sau khi tích hợp. Hương có thể dựng layout với dữ liệu minh họa tạm, phải gỡ mock ở bản P0. Chưa có endpoint thì hiện “chưa sẵn sàng”, không giả response thành công.

## 6. Lịch đề xuất từ 13 đến 15/12

### Chủ nhật 13/12

- Phiên đầu: chốt stack/phạm vi, chia nhánh, Hải làm scaffold; người khác đọc contract và cho Agent chuẩn bị kế hoạch.
- Ngay sau scaffold: cả nhóm chạy trên máy mình. Sau đó mỗi người triển khai module trong nhánh riêng.
- Cuối buổi: có PR nhỏ, test module, danh sách lỗi thật. Nếu scaffold chưa chạy trên máy người thứ hai, sửa setup trước khi mở rộng.

### Thứ hai 14/12

- Đầu buổi: merge backend auth/directory đã review; hoàn thiện booking và UI nối API.
- Giữa buổi: chạy lại test toàn bộ, kiểm tra chỗ cuối/quyền truy cập/CSRF; sửa lỗi chặn demo.
- Cuối buổi: chạy từ clone sạch, mỗi người chạy Web trên máy mình, chốt commit demo, tập trình bày 5 phút/người.
- Sau khi chốt: chỉ sửa lỗi chặn và regression phần liên quan; không thêm bệnh án/email/Mobile.

### Thứ ba 15/12

Chạy lại bản đã chốt, chuẩn bị dữ liệu ngày tương lai, mở commit và PR cá nhân. Nếu có phần chưa đạt, nói đúng giới hạn. Không đổi stack/cài nâng cấp hàng loạt trước giờ vấn đáp.

Không thể bảo đảm thời gian chỉ bằng kế hoạch. Nếu thiếu thời gian: ưu tiên đăng nhập + tìm bác sĩ + đặt/xem lịch an toàn trước; giữ lỗi bảo mật/tính toàn vẹn là điều kiện chặn, không bỏ kiểm tra để lấy demo giả.

## 7. Khi hoàn thành, dự án ở mức nào?

Nếu P0 đã được triển khai và kiểm chứng, nhóm có **bản Web MVP chạy local với một luồng đặt khám thật**, vượt mức tài liệu chuẩn bị. Chưa phải hệ thống dùng cho bệnh nhân thật hoặc triển khai vận hành y tế. Không có cơ sở để tự ghi một tỷ lệ phần trăm hoàn thành toàn dự án.

## 8. Việc hướng dẫn này đã và chưa làm

Đã soạn phân công, contract, prompt và bước kiểm tra. Sau đó đã chuẩn bị scaffold: xem báo cáo kiểm chứng và trạng thái push ở README/bàn giao nền. Các test nền không chứng minh tính năng đã hoàn thành; chưa chạy test nghiệp vụ hoặc sửa Jira thay thành viên. Mỗi người tự phát triển module bằng tài khoản/workspace của mình.
