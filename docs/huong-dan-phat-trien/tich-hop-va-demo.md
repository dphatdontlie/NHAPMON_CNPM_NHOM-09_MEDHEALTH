# Tích hợp, nghiệm thu P0 và chốt bản vấn đáp

Đăng điều phối, Hải hỗ trợ môi trường, từng người sửa lỗi trong module mình. Chưa có kết quả thực thi khi soạn tài liệu này; các checkbox đều là việc cần làm.

## 1. Thứ tự merge và review

1. **Hợp đồng/phạm vi:** nhóm đọc, Đăng ghi chấp thuận/thay đổi thật. Không bắt đầu 5 stack độc lập.
2. **Hải scaffold:** Huy review schema/helper, một người thử clone; health/HTML/bootstrap tests đạt, merge.
3. **Thái auth và Huy directory:** làm song song từ scaffold. Merge từng PR sau test module. Auth có wrapper/session thật trước khi kết luận booking tích hợp đạt.
4. **Hương UI:** có thể merge shell/CSS sớm khi không xóa roots/export, test layout riêng. Module chưa có phải báo pending, không success giả.
5. **Đăng booking:** Huy review SQL/transaction/capacity, Thái review auth/CSRF/owner; tests đạt rồi merge.
6. **Tích hợp Web:** đối chiếu URL/field/events, Hương chạy browser, sửa ở owner từng module.
7. **Clone sạch:** Hải thử main mới; cả nhóm tự chạy; Đăng chốt SHA sau khi có bằng chứng.

Không squash toàn bộ thành một commit người khác nếu mục tiêu là mở lịch sử cá nhân; giữ link SHA/PR nội dung. Một PR lớn đã trộn nhiều người thì ghi rõ đóng góp, không dựng lại tác giả.

## 2. Reviewer phải kiểm tra gì?

### Mọi PR

- [ ] Đúng repo/nhánh, base main, file ownership hợp lý, không mang cả bản app cũ ghi đè.
- [ ] API/schema/export/DOM đúng contract hoặc có thay đổi đã báo cả nhóm.
- [ ] Không secret, DB, venv, output cá nhân hoặc dữ liệu bệnh nhân thật.
- [ ] Có test phù hợp, kết quả thật và điều kiện/phần chưa chạy.
- [ ] Không tắt CSRF/auth/capacity check để qua demo.
- [ ] PR có cách chạy/kiểm tra và giới hạn rõ.

### Chỉ báo lỗi tích hợp thường gặp

| Hiện tượng | Kiểm tra trước | Owner xử lý |
| --- | --- | --- |
| 404 API | `/api/v1`, blueprint đăng ký, URL wrapper không nhân đôi prefix | Hải + owner API |
| Form gửi toàn 403 | CSRF guest có tạo chưa, cookie cùng host, token rotate login/logout | Thái |
| Login xong mine vẫn 401 | Cookie/session DB/expiry, wrapper credentials, auth event | Thái + Đăng |
| Search kết quả không hiện | Envelope `data.items`, wrapper trả data chứ không full response, root đúng | Huy |
| Click slot không có form | Event payload/target window, listener chỉ init một lần, user state | Huy + Đăng |
| Booking báo lỗi dù request thành công | Chấp nhận 200 replay và 201 mới, parse JSON đúng | Đăng |
| Hủy xong slot vẫn full | Event refresh + query confirmed; không giữ count cũ | Đăng + Huy |
| Đổi user vẫn thấy lịch cũ | Logout event, clear state/DOM và server owner filter | Đăng + Thái |
| DB locked | Transaction đóng/rollback, connection từng request/thread, timeout | Đăng + Hải |
| Test xóa dữ liệu demo | Config test/fixture đang trỏ nhầm DB, dừng test và sửa ngay | Hải + owner test |
| Module JS 404/không import | URL static, type=module, tên export/case, không mở file:// | Hải + Hương |

Không chữa lỗi auth bằng bật CORS wildcard hoặc đưa token vào localStorage khi contract là same-origin cookie.

## 3. Quy trình kiểm tra release

### A. Kiểm tra backend

Trên main sạch đã cài đúng dependencies:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Ghi số passed/failed/skipped thật và SHA. Nếu browser test skip vì chưa có công cụ thì nói rõ, vẫn cần kiểm tra browser thủ công. Test toàn bộ xanh nhưng không có assertion owner/capacity/session vẫn chưa đủ: đối chiếu checklist từng module.

### B. Clone sạch ở folder khác

Không dùng bản working tree đang có thay đổi chưa commit để chứng minh người khác có thể chạy repo.

1. Ghi SHA main đã merge.
2. Clone repo vào một folder mới không trùng.
3. Chọn Python đúng, tạo venv, cài từ manifests, init/seed, bật server đúng README.
4. Mở Web bằng cùng host `127.0.0.1`, kiểm tra health/Console.
5. Làm luồng user A/B ở mục C. Ghi kết quả thật, không copy báo cáo máy khác.

### C. Kịch bản demo chuẩn 5–8 phút

1. Chỉ README, mã phiên bản, server đang chạy; nói đây là local MVP dùng dữ liệu giả lập.
2. Đăng ký user A mới, thử thiếu email/sai mật khẩu rồi login đúng.
3. Tìm bác sĩ theo tên/chuyên khoa, chọn ngày tương lai và slot còn chỗ.
4. Nhập lý do giả, xác nhận đặt; chỉ request Network và mã lịch.
5. Mở lịch của tôi, reload: lịch còn.
6. Logout, login user B: không thấy lịch A. API owner test là bằng chứng không thể hủy chéo.
7. Login A, hủy lịch tương lai; xem trạng thái cancelled và chỗ trống được tải lại.
8. Mở backend test cho chỗ cuối/idempotency; không cần live thao tác cạnh tranh khó lặp trước thầy.
9. Mở commit nội dung từng người, phân biệt module, test và kết quả review.

Nếu muốn tránh đăng ký trùng khi tập nhiều lần, dùng email demo mới có hậu tố riêng và ghi nguồn dữ liệu giả. Không reset DB đang chứa bằng chứng mà không thống nhất.

## 4. Điều kiện đạt bản P0

- [ ] Web/API cùng server, dữ liệu user/lịch nằm trong SQLite thật.
- [ ] Register/login/logout/session/CSRF hoạt động và có test.
- [ ] Search/filter/detail/slots đọc DB, hiển thị tải/rỗng/lỗi.
- [ ] Đặt lịch nguyên tử, idempotency, chỗ cuối không overbook.
- [ ] Mine đúng owner; cancel đúng điều kiện, lặp không sai capacity.
- [ ] Logout/login B không lộ dữ liệu A; token cũ bị thu hồi tại server.
- [ ] Không có mock runtime giả success hoặc console/import error chặn luồng.
- [ ] Clone sạch cài/chạy theo README; mỗi người có kết quả máy mình.
- [ ] Code/test/report của 5 người có commit và PR đã review.
- [ ] Phần chưa triển khai được ghi đúng; không đóng US toàn phần nếu mới làm một lát cắt.

Nếu mục bảo vệ dữ liệu/capacity/session chưa đạt thì ghi lỗi chặn, sửa hoặc giới hạn demo rõ; không gọi đạt P0.

## 5. Báo cáo kết quả để nhóm điền sau khi chạy

Tạo `docs/verification/release-demo.md` trên nhánh tích hợp được review. Mẫu:

```text
Ngày/giờ kiểm tra:
Người thực hiện:
Commit SHA:
OS/Python/venv/dependency:
Lệnh cài và khởi động đã chạy:
Backend test: passed / failed / skipped (thực tế)
Browser: thủ công hay tự động; browser/version
Các bước E2E đã thực hiện và kết quả:
Kiểm tra persist sau restart:
Owner/capacity/idempotency/session: test hoặc bằng chứng nào
Máy thành viên đã thử và vướng mắc:
Giới hạn và lỗi còn mở:
Link PR/commit code 5 thành viên:
```

Không điền trước các trường này như kết quả đã xảy ra. Bằng chứng có thể là output lệnh, ảnh UI không chứa secret, video ngắn/trace trong môi trường test; tránh commit log khổng lồ hoặc cookie/session thật.

## 6. Nếu đến tối 14/12 vẫn chưa xong

1. Dừng mở rộng; phân loại lỗi chặn và phần có thể hoãn.
2. Người nào sửa lỗi module người đó, Đăng xử lý tích hợp, Hải giữ môi trường ổn định.
3. Chưa có browser tự động thì chạy thủ công có ghi kết quả; không mất cả buổi cài công cụ chỉ để có báo cáo đẹp.
4. Không hoàn tất full P0 thì chốt một phần chạy thật và ghi rõ thiếu hủy hoặc UI nào; vẫn giữ auth/owner/integrity cho phần được demo. Không fake endpoint hoặc trả success hardcode để lấp chỗ.
5. Mỗi người tập đúng commit code đã làm và phần chưa xong. Thầy cho phép AI không đồng nghĩa kết quả Agent không cần kiểm tra.

## 7. Buổi vấn đáp

Mỗi người mở commit mình, chạy hoặc chỉ phần app tương ứng, giải thích một hàm/test. Khi bị hỏi sâu, dùng code đang có để phân tích thay vì học thuộc tên công nghệ. Có thể nói rõ AI hỗ trợ tạo code, mình quyết định/đối chiếu/kiểm thử thế nào. Chỉ nhận phần mình đã hiểu và thực hiện.
