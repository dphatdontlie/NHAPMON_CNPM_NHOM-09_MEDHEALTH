# MedHealth · Nhóm 09

Bản demo học phần dùng Flask, SQLite và một API cho Web, Mobile PWA của bệnh nhân và Desktop PWA của nhân viên. Bệnh nhân đặt, xem, đổi hoặc hủy lịch. Nhân viên tiếp nhận xác nhận và check-in. Bác sĩ được phân công ghi và công bố bệnh án. Quản trị viên quản lý tài khoản, danh mục, ca khám và báo cáo. Chỉ nhập dữ liệu giả lập.

- [Bảng 44 ticket Jira theo sprint và thành viên](docs/roadmap-jira.md)
- [Kết quả chạy kiểm thử và diễn tập rollback](docs/verification/release-demo.md)
- [Kịch bản demo](docs/demo-walkthrough.md)
- [Thiết kế gốc](docs/architecture.md) và [hợp đồng API dự kiến](docs/api-plan.md)

## Thành viên nhóm 09

| Họ và tên | Mã sinh viên | GitHub |
| --- | --- | --- |
| Trần Đức Hoàng Hải | 25S1080046 | `tranduchoanghai2007-creator` |
| Nguyễn Hữu Huy | 25S1080019 | `nhh18032004nh-afk` |
| Hoàng Thị Diễm Hương | 25S1020044 | `htdhuong` |
| Trương Quốc Thái | 25S1080034 | `kingthebest0112-hash` |
| Nguyễn Đăng Phát | 25S1080030 | `dphatdontlie` |

Danh sách họ tên và mã sinh viên lấy từ [README nhóm trong PR #6](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/pull/6/files).

## Phân công và đóng góp

Cột phân công ghi phạm vi theo Jira. Cột đóng góp dẫn tới commit hoặc PR có tác giả tương ứng. Tên nhánh và Assignee chỉ thể hiện phạm vi phụ trách.

| Thành viên | Phân công theo Jira | Đóng góp có bằng chứng GitHub |
| --- | --- | --- |
| Hải | Thiết lập repo và CI ([SCRUM-17](https://medhealth-app.atlassian.net/browse/SCRUM-17)), tìm bác sĩ và lịch cá nhân ([SCRUM-6](https://medhealth-app.atlassian.net/browse/SCRUM-6), [SCRUM-24](https://medhealth-app.atlassian.net/browse/SCRUM-24)). | Tài liệu setup, quy trình đóng góp và cấu hình repo trong [commit cf91718](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/commit/cf91718). Commit dựng Flask và SQLite [f1e398d](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/commit/f1e398d) thuộc [PR #11 đang mở](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/pull/11). |
| Huy | Kiến trúc, ERD và API ([SCRUM-16](https://medhealth-app.atlassian.net/browse/SCRUM-16)), tiếp nhận và quản trị tài khoản ([SCRUM-26](https://medhealth-app.atlassian.net/browse/SCRUM-26), [SCRUM-38](https://medhealth-app.atlassian.net/browse/SCRUM-38)). | Tài liệu kiến trúc, ERD và hợp đồng API trong [PR #8 đã merge](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/pull/8). |
| Hương | Wireframe và ca kiểm thử ([SCRUM-54](https://medhealth-app.atlassian.net/browse/SCRUM-54)), tài khoản và luồng Mobile ([SCRUM-1](https://medhealth-app.atlassian.net/browse/SCRUM-1), [SCRUM-5](https://medhealth-app.atlassian.net/browse/SCRUM-5), [SCRUM-41](https://medhealth-app.atlassian.net/browse/SCRUM-41), [SCRUM-42](https://medhealth-app.atlassian.net/browse/SCRUM-42)). | Năm wireframe và bảng test case trong [PR #9 đang mở](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/pull/9). |
| Thái | Yêu cầu, use case ([SCRUM-15](https://medhealth-app.atlassian.net/browse/SCRUM-15)), đặt lịch và màn hình bác sĩ ([SCRUM-23](https://medhealth-app.atlassian.net/browse/SCRUM-23), [SCRUM-27](https://medhealth-app.atlassian.net/browse/SCRUM-27)). | Tài liệu yêu cầu và sơ đồ use case trong [PR #7 đã merge](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/pull/7). |
| Đăng | Điều phối backlog ([SCRUM-53](https://medhealth-app.atlassian.net/browse/SCRUM-53)), phân quyền và kiểm thử đồng bộ ([SCRUM-18](https://medhealth-app.atlassian.net/browse/SCRUM-18), [SCRUM-46](https://medhealth-app.atlassian.net/browse/SCRUM-46)). | Tài liệu review backlog trong [commit 40f9a2d](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/commit/40f9a2d). Tài khoản nhóm trưởng mở các [PR triển khai và tích hợp #12–#19](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/pulls?q=is%3Apr+is%3Amerged), có hỗ trợ AI. |

Xem [bảng lộ trình Jira](docs/roadmap-jira.md) để đối chiếu đủ 44 ticket. Các PR #13–#19 mang tác giả GitHub `dphatdontlie` và ghi nhận phạm vi triển khai có AI hỗ trợ.

## Mở nhanh bản demo trên Windows

Giải nén toàn bộ bản source rồi chạy `Start-MedHealth.cmd`. Lần đầu cần Python 3.11 trở lên và kết nối để cài thư viện. Script tạo riêng cơ sở dữ liệu mẫu, mở Web bằng trình duyệt mặc định và in địa chỉ cho Mobile và Desktop. Giữ cửa sổ terminal mở trong lúc sử dụng.

Mở `instance/submission-demo-credentials.json` để xem mật khẩu ngẫu nhiên và bốn tài khoản demo. Bản nộp chỉ cần gói source. Thông tin đăng nhập và dữ liệu tạo trên máy nằm trong thư mục `instance` của máy đó.

## Chạy trên Windows

Mở terminal trong thư mục checkout của bản demo hoặc giải nén bản source. Dùng Python 3.11 trở lên.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m flask --app medhealth init-db
.\.venv\Scripts\python.exe -m flask --app medhealth seed-demo
.\.venv\Scripts\python.exe -m flask --app medhealth run --host 127.0.0.1 --port 5000
```

Mở [Web](http://127.0.0.1:5000/), [Mobile](http://127.0.0.1:5000/mobile) hoặc [Desktop](http://127.0.0.1:5000/desktop). Dùng [Health](http://127.0.0.1:5000/api/v1/health) để xem kết nối và phiên bản lược đồ. Dừng server bằng Ctrl+C.

Nếu dùng lại SQLite từ bản trước, chạy `backup-db <file-mới>` rồi `upgrade-db` thay cho `init-db`. Mặc định tệp SQLite nằm trong `instance/medhealth.sqlite`. Biến `MEDHEALTH_DATABASE` đổi đường dẫn này. Ứng dụng đọc biến ở terminal và không tự nạp `.env`.

## Tài khoản demo và nhắc lịch

Đăng ký các tài khoản giả trên Web. Tài khoản mặc định là bệnh nhân. Chạy các lệnh cấp quyền từ terminal đang trỏ vào cùng SQLite. Trong DB demo trắng, bác sĩ DEMO A có ID 1. Khi dùng DB khác, tra ID trong API danh mục.

```powershell
.\.venv\Scripts\python.exe -m flask --app medhealth set-user-access reception@example.test reception
.\.venv\Scripts\python.exe -m flask --app medhealth set-user-access doctor@example.test doctor --doctor-id 1
.\.venv\Scripts\python.exe -m flask --app medhealth set-user-access admin@example.test admin
.\.venv\Scripts\python.exe -m flask --app medhealth run-reminders
```

Người dùng đăng nhập lại sau khi được đổi quyền. Mỗi lượt `run-reminders` ghi thông báo đến hạn vào hộp thư trong ứng dụng. Dùng bộ lập lịch hệ điều hành để chạy lệnh định kỳ nếu cần chạy liên tục. Tùy chọn nhận nhắc do bệnh nhân bật.

`MEDHEALTH_COOKIE_SECURE=1` dành cho HTTPS. `MEDHEALTH_CHANGE_CUTOFF_MINUTES` điều chỉnh mốc dừng đổi/hủy trước giờ hẹn, mặc định bằng 0. Các biến mẫu ở [tệp cấu hình](.env.example).

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

Các ca kiểm thử dùng SQLite riêng. Xem [hướng dẫn chạy lại Edge và rollback](docs/verification/release-demo.md) để kiểm tra ba giao diện cùng một mã lịch.
