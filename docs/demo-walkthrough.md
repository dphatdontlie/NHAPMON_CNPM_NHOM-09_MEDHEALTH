# Kịch bản demo MedHealth

Dùng dữ liệu giả lập và chạy server theo [README](../README.md). Đặt trình duyệt Web và Mobile dùng cùng tài khoản bệnh nhân. Mở Desktop trong cửa sổ trình duyệt riêng để dùng phiên tiếp nhận.

1. Bệnh nhân mở Mobile, tìm Bác sĩ DEMO A và chọn ngày mai. Chọn ca còn một chỗ, nhập lý do giả lập rồi tạo lịch. Ghi mã lịch và trạng thái Chờ xác nhận.
2. Web mở Lịch của tôi và đối chiếu mã. Desktop mở Hàng đợi khám, xác nhận lịch rồi tiếp nhận. Web và Mobile tải lại để đối chiếu cùng mã và trạng thái Đã tiếp nhận. Mở Thông báo để thấy trạng thái mới.
3. Với lịch tương lai khác, dùng nút Đổi lịch và chọn giờ mới. Kiểm tra giờ cũ, giờ mới và lịch sử thay đổi. Hủy lịch và xác nhận ca được trả chỗ.
4. Sau giờ bắt đầu thực tế, dùng tài khoản bác sĩ đã gắn đúng hồ sơ. Bắt đầu lượt khám, lưu bệnh án nháp, hoàn tất và công bố. Tài khoản bệnh nhân xem nội dung trong Lịch sử khám. Kiểm thử tự động dùng dữ liệu tạm để kiểm chứng chuyển thời gian mà không phải đợi buổi demo.
5. Dùng tài khoản quản trị kiểm tra danh mục, ca khám, quyền tài khoản và báo cáo tổng hợp. Đối chiếu [kết quả kiểm thử](verification/release-demo.md) cho ca truy cập sai vai trò và các thao tác đồng thời.

## Khi thầy xem phần của từng thành viên

Mở [bảng Jira–commit](roadmap-jira.md). Mỗi người chọn một ticket do mình phụ trách, chỉ rõ file họ đã review hoặc chỉnh và tự chạy ca kiểm thử tương ứng. Các commit có mã SCRUM và ghi nguồn AI hỗ trợ để phân biệt với phần đóng góp thực tế của nhóm.

## Ghi chú bản demo

Bản hiện tại bổ sung vai trò, ca khám, xác nhận/tiếp nhận, đổi lịch có giao dịch, bệnh án được công bố, thông báo trong ứng dụng và quản trị. Ba bề mặt dùng cùng API và một SQLite. Bản source ghi SHA trong tên gói. Khi mở từ Git bundle, dùng `git rev-parse HEAD` để đối chiếu chính xác.

Sau buổi demo, cả nhóm ghi những gì vận hành được, lỗi còn lại, một cải tiến ưu tiên và người nhận việc. Kết quả retrospective được ghi theo buổi họp thực tế.
