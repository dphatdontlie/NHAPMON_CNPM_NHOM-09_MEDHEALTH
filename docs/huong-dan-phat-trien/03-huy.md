# Huy: tìm bác sĩ và xem giờ trống bằng dữ liệu thật

Nhánh: `feature/huy-directory`. Tham chiếu SCRUM-6/7/21, Đăng xác nhận phạm vi/owner trên Jira. Đây là phần triển khai nối tiếp kiến trúc bạn đã làm.

## 1. File sở hữu

`medhealth/directory.py`, `static/js/directory.js`, `tests/test_directory.py`, `docs/verification/huy-directory.md`. CSDL/seed do Hải sở hữu; nếu cần đổi data/schema thì trao đổi, không tạo JSON riêng làm nguồn dữ liệu thay SQLite.

## 2. Các bước

1. Sau scaffold, tạo nhánh từ main sạch, chạy app/health và kiểm tra DB đã seed. Không mang bản ERD cũ ghi đè schema P0 đã chốt.
2. Agent đọc contract, db helper, dữ liệu seed và auth.apiFetch interface.
3. Implement GET specialties, doctors, doctor detail, doctor slots đúng URL/envelope.
4. Search tên: trim query, Unicode normalize và xử lý `đ/Đ` rõ; name_search được seed chuẩn hóa cùng quy tắc, không chỉ SQLite LOWER cho tiếng Việt. Filter chuyên khoa bằng ID; SQL parameters, không ghép chuỗi request vào SQL.
5. Pagination validate số nguyên/range, total là số kết quả sau filter trước phân trang. Query rỗng vẫn trả danh sách active, không 500.
6. Doctor detail chỉ active; bác sĩ không tồn tại/ngừng hoạt động trả 404 theo contract.
7. Slot date hiểu theo Asia/Bangkok, đổi biên ngày sang UTC để query; tránh lọc sai do lấy substring ngày UTC. Validation ngày sai →400.
8. Số chỗ từ DB: capacity - số appointment confirmed. `remaining` không âm; is_bookable kiểm tra bác sĩ, slot, thời gian và chỗ. Slot đầy/quá khứ có trạng thái rõ nếu được hiển thị, không phát sự kiện chọn.
9. JS `initDirectory` render form search/filter và danh sách trong directory-root, dùng apiFetch. Có tải/rỗng/lỗi và Thử lại, không hardcode danh mục riêng khác DB.
10. Click doctor tải detail và slot. Click slot bookable phát event `medhealth:slot-selected` với `{slot,doctor}`; không tự tạo booking endpoint hoặc form tài khoản trong module mình.
11. Khi nhận `medhealth:appointments-changed`, tải lại slot để thấy chỗ mới sau đặt/hủy. Không chỉ cộng/trừ số chỗ trên JS rồi coi là dữ liệu thật.
12. Với search liên tiếp, ngăn response request cũ đè kết quả mới (AbortController hoặc request sequence). Listener đăng ký một lần, không nhân đôi sau mỗi render.
13. Mở Web và test: tìm có dấu/không dấu, đổi chuyên khoa, trang không có kết quả, detail sai ID, date sai. Dùng Network để thấy API thật.
14. Sau khi Đăng merge booking, đặt chỗ cuối rồi refresh directory xác nhận is_bookable/remaining đúng; hủy thì chỗ hồi lại.
15. Chạy test_directory trên DB tmp, ghi kết quả, PR vào main. Stage đúng module/test/report của mình; Hương review layout, Đăng review API contract, Hải review dữ liệu/SQL.

## 3. Test module

- Chuyên khoa seed và bác sĩ active xuất hiện; bác sĩ inactive không xuất hiện.
- Tên giả có dấu được tìm bằng query có/không dấu/khác hoa thường theo quy tắc chọn.
- Filter kết hợp + pagination: total/items đúng, không lặp do JOIN appointment.
- ID/date/page sai trả lỗi hợp lệ; query SQL-looking không làm thay đổi DB hoặc lộ lỗi SQL.
- Slot hết chỗ/đã qua không bookable; bác sĩ inactive không có detail công khai.
- Lịch cancelled không chiếm chỗ; confirmed có chiếm chỗ.
- Ngày địa phương gần biên UTC được lọc đúng.

Không cần viết test đo hiệu năng tải lớn trước vấn đáp nếu chưa có mục tiêu; ưu tiên đúng dữ liệu và tích hợp.

## 4. Prompt Agent

```text
Tôi là Huy, feature/huy-directory. Đọc contract P0 và scaffold hiện có.
Chỉ triển khai directory.py/directory.js/test_directory.py và báo cáo phần tôi.
Không sửa schema/seed/app factory/HTML shell nếu chưa trao đổi người sở hữu.

API thật đọc SQLite: specialties, doctors search q+specialty_id+pagination,
doctor detail, slots theo ngày Asia/Bangkok và remaining từ appointments confirmed.
Validate query; SQL parameterized; normalize tiếng Việt có/không dấu thống nhất
với name_search; không hardcode JSON làm nguồn thay DB. Bác sĩ inactive không
được nhận đặt, slot đầy/quá khứ is_bookable=false.

JS export initDirectory, dùng apiFetch của auth.js, render chỉ directory-root.
Tải/rỗng/lỗi rõ, profile và chọn date/slot, phát slot-selected đúng payload.
Nghe appointments-changed để refresh API, tránh listener trùng và response search
cũ đè kết quả mới. Render textContent, không chèn HTML từ dữ liệu không escape.

Viết test SQLite tmp cho filter, pagination/total, Unicode, date UTC boundary,
slot đầy/quá khứ/hủy và input sai. Chạy test, kiểm tra trình duyệt nếu có.
Ghi docs/verification/huy-directory.md với lệnh và kết quả thật. Không commit/push
đến khi tôi yêu cầu; báo rõ phụ thuộc chưa sẵn sàng, không fake tích hợp.
```

## 5. Vấn đáp bạn tự tập

- Chỉ một request tìm bác sĩ từ form → API → SQL → JSON → card.
- Vì sao query parameter không ghép SQL? Tách dữ liệu người dùng khỏi cú pháp SQL.
- Vì sao dùng name_search? Unicode/có dấu không được SQLite LOWER tự giải quyết đầy đủ theo nhu cầu tìm kiếm.
- remaining tính thế nào? Dùng lịch confirmed trong DB; cancelled không chiếm chỗ; server booking vẫn kiểm tra lại vì dữ liệu UI có thể cũ.
- UTC/ngày địa phương khác nhau ra sao? Ví dụ nửa đêm địa phương có thể thuộc ngày UTC trước; dùng khoảng thời gian đúng timezone.
- Vì sao API slot còn chỗ mà đặt vẫn lỗi full? Người khác có thể vừa đặt, transaction lúc xác nhận là quyết định cuối.

Mở một test slot capacity=1, một request filter và code xử lý event refresh. Nói đúng phần nào mới là thiết kế trước đây và phần nào nay đã được triển khai.
