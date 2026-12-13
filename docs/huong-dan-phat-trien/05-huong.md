# Hương: giao diện Web hoạt động và kiểm thử trình duyệt

Nhánh: `feature/huong-ui`. Wireframe/test case cũ là đầu vào, không phải ứng dụng đang chạy. Bạn sẽ viết HTML/CSS/ui.js, phối hợp module frontend của các bạn khác và kiểm thử luồng thật.

## 1. File sở hữu

`medhealth/templates/index.html`, `static/css/app.css`, `static/js/ui.js`, `tests/test_web_flow.py` nếu công cụ browser đã thống nhất, `docs/verification/huong-web.md`. Không sửa auth.js/directory.js/booking.js thay người phụ trách mà chưa trao đổi.

## 2. Các bước triển khai

1. Từ scaffold đã merge, clone/cập nhật main sạch và tạo `feature/huong-ui`. Chạy app qua Flask, mở `http://127.0.0.1:5000`, không dùng Live Server.
2. Đọc contract HTML roots/module/events, 5 wireframe và requirements P0. Giữ bố cục đơn giản để xem được trên laptop khi vấn đáp.
3. Cho Agent dựng shell: tên MedHealth, nav, status, vùng auth, tìm bác sĩ, đặt lịch và lịch của tôi. Mỗi module render riêng root; không tạo một `app.js` khổng lồ ghi đè các module của bạn khác.
4. Có `lang=vi`, title, label, landmark, heading đúng; focus nhìn thấy, dùng button/input native, form submit bằng Enter. Không chặn zoom hoặc giấu lỗi chỉ bằng màu.
5. CSS dùng classes contract, form/cards/slot/status cùng quy ước. Đề xuất một màu nhấn và nền trung tính; không mất thời gian làm landing page quảng cáo không liên quan.
6. ui.js export setGlobalStatus(message,kind), dùng textContent và aria-live thích hợp; không đưa token, SQL hay stack trace vào thông báo.
7. Phối hợp Thái về form auth; Huy về card/filter/slot; Đăng về confirmation/mine/cancel. Mọi DOM root và event giữ đúng contract để Agent các bạn không phải sửa main.js/HTML song song.
8. Dữ liệu minh họa tạm chỉ để xem layout phải gắn rõ trạng thái và bỏ khỏi runtime bản demo. Bản hoàn tất gọi API thật, lỗi endpoint không được thay bằng success mock.
9. Làm layout 360px và laptop: không tràn ngang, nút dễ bấm, text wrap, loading khóa đúng nút, lỗi giữ thông tin có ích. Không cần tất cả kiểu animation hoặc dark mode trước vấn đáp.
10. Lắng nghe auth state để nav hiển thị hợp lý qua cách đã thống nhất. Kiểm tra không còn tên/lịch A khi logout rồi login B. Dữ liệu private được booking module xóa; nếu lỗi, báo đúng người sửa.
11. Khi backend ổn định, chạy checklist ở mục 3. F12 > Network/Console: request đúng, không 404 module, không lỗi JS, không báo thành công khi response lỗi.
12. Nếu Agent có Playwright/browser tool, yêu cầu chạy trên app/test DB tách biệt. Nếu thiếu công cụ, bạn tự thao tác và chụp bằng chứng. Không dùng ảnh wireframe làm ảnh app đã chạy.
13. Nếu thêm Playwright Python, phối hợp Hải cập nhật dependency/dev và cài browser theo tài liệu chính thức. Không để import missing làm toàn test suite hỏng âm thầm; test chưa thể chạy phải báo skipped/blocked rõ, không tính Pass.
14. Test tự động nên chạy app với config/DB temp, không dùng tài khoản hay DB demo đang mở của nhóm. Không reset dữ liệu để setup một test trình duyệt trên server thật đang demo.
15. Cập nhật bảng test-case tương ứng bằng kết quả thật. Ca bệnh án/email ngoài P0 giữ Not run/ngoài phạm vi, không chạy app đặt lịch rồi đánh dấu cả 24 ca đạt.
16. Stage HTML/CSS/ui.js/test/report, commit `triển khai layout và trạng thái Web ...` với mã ticket thật Đăng giao; push/PR. Thái review đúng yêu cầu, Đăng/Hải chạy lại sau merge.

## 3. Checklist Web bạn tự thao tác

| Bước | Thao tác | Điều cần quan sát |
| --- | --- | --- |
| 1 | Mở Web trên cửa sổ mới | Không lỗi import/JS, có trạng thái khách và bác sĩ |
| 2 | Gửi form thiếu email/sai định dạng | Lỗi tại trường, không tạo tài khoản |
| 3 | Đăng ký user A demo, login sai rồi đúng | Lỗi chung khi sai; thành công hiện đúng user |
| 4 | Tìm tên/lọc chuyên khoa, query không khớp | List đúng, empty rõ; reset lọc hoạt động |
| 5 | Xem profile, chọn ngày/slot | Slot đầy/quá khứ không chọn, thông tin bác sĩ đúng |
| 6 | Chọn slot còn chỗ, nhập reason và đặt | Một mã lịch, Mine có lịch, slot refresh số chỗ |
| 7 | Reload trang | Vẫn dữ liệu/phiên theo thiết kế, không mất lịch |
| 8 | Hủy lịch tương lai, thao tác lại | cancelled ổn định, chỗ không tăng vượt capacity |
| 9 | Logout rồi login B | Không còn dữ liệu private A; B không xem/hủy A |
| 10 | Mô phỏng lỗi mạng rồi khôi phục | Có lỗi/Thử lại; không success giả hoặc đặt trùng |
| 11 | Tab/Enter qua form/nút; thu nhỏ màn hình | Focus/label rõ, không mất nút hoặc tràn ngang |
| 12 | Restart server rồi đăng nhập/xem lịch | Dữ liệu đã lưu còn, không bị seed reset |

Kiểm tra capacity đồng thời do Đăng chạy backend test, bạn đối chiếu UI xử lý lỗi SLOT_FULL. Không cần tạo thủ công hàng trăm request bằng tay.

## 4. Prompt AI Agent

```text
Tôi là Hương, feature/huong-ui. Đọc contract P0, HTML skeleton và wireframes
của MedHealth, kiểm tra branch/status trước khi sửa.
Chỉ sửa index.html/app.css/ui.js, test trình duyệt và báo cáo phần tôi.
Giữ roots, export setGlobalStatus, events và ownership đúng contract.
Không tạo SPA/framework khác, không gộp hoặc viết đè auth/directory/booking JS.

Làm giao diện ứng dụng đặt khám thực dụng: auth, tìm bác sĩ, slots, xác nhận,
mine/cancel theo module của các bạn. Label/focus/keyboard/aria-live, loading,
empty,error và mobile/laptop rõ. Dùng textContent cho nội dung động, không
đưa implementation/secret vào UI. Bản cuối dùng API thật, không mock che endpoint lỗi.
Phối hợp class/markup nếu module khác cần sửa, báo người sở hữu trước.

Sau tích hợp, kiểm tra browser toàn luồng register/login/search/book/mine/cancel,
reload/logout/user B, network error, console và layout. Nếu có browser tool,
chạy trên app/DB test tách biệt; chưa có thì hướng dẫn tôi thao tác thủ công,
ghi chưa chạy tự động. Có thể viết test_web_flow.py khi phụ thuộc đã được Hải
chấp thuận, không làm test suite lỗi vì công cụ chưa cài hoặc reset DB demo.
Ghi docs/verification/huong-web.md: môi trường/SHA/bước/kết quả/bằng chứng thật.
Không coi wireframe là app, không tự ghi tất cả test Pass. Chưa commit/push.
```

## 5. Vấn đáp

- Wireframe cũ khác Web hiện tại thế nào? Chỉ code HTML/CSS/JS đang chạy và API request thật.
- File nào của bạn, file nào của Thái/Huy/Đăng? Chỉ root/module và cách event kết nối chúng.
- Vì sao chọn cùng origin? Giảm cấu hình cookie/CORS trong demo; frontend vẫn gọi backend thật.
- Trạng thái lỗi khác empty thế nào? Empty là request thành công không có kết quả, lỗi là không lấy được kết quả; hành động xử lý khác nhau.
- Bạn kiểm thử thật gì? Mở báo cáo, SHA và ảnh/trace phù hợp, nói rõ ca chưa chạy.
- Làm sao biết dữ liệu lưu thật? Reload/restart rồi gọi API vẫn thấy; xác minh thêm bằng test/backend, không chỉ ảnh màn hình.
