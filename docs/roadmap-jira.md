# Lộ trình MedHealth và tiến độ theo thành viên

Đối chiếu ngày 25/12/2026 với [backlog Jira](https://medhealth-app.atlassian.net/jira/software/projects/SCRUM/boards/1/backlog) và [GitHub Issues](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/issues). Bảng bên dưới dùng trường Assignee hiện tại của Jira và chứa 44 ticket trong Sprint 0–6. Sau cập nhật, Jira hiển thị 43 ticket In Progress và SCRUM-53 Done. Phiên Jira của nhóm trưởng đã chuyển 38 ticket có bằng chứng triển khai hoặc kiểm thử local sang In Progress. Cột bằng chứng mô tả mã và kiểm thử local, còn review và nghiệm thu của nhóm được xác nhận riêng.

| Thành viên | Tài khoản GitHub | Nhánh làm việc theo ticket |
| --- | --- | --- |
| Phát Đăng Nguyễn | `dphatdontlie` | `jira/*/dang-*` |
| Diễm Hương Hoàng Thị | `htdhuong` | `jira/*/huong-*` |
| Thái Trương | `kingthebest0112-hash` | `jira/*/thai-*` |
| Nguyễn Hữu Huy | `nhh18032004nh-afk` | `jira/*/huy-*` |
| Trần Đức Hoàng Hải | `tranduchoanghai2007-creator` | `jira/*/hai-*` |

Các nhánh là bản nháp do Codex chuẩn bị, ghi mã ticket trong commit và giữ danh tính Git hiện tại. Nhánh sau có thể dựa trên nhánh trước để dùng API, schema hoặc UI chung. Kiểm tra phần riêng bằng `git show <sha>` thay vì tính toàn bộ commit tổ tiên của một nhánh cho thành viên đó. Thành viên phụ trách review, tự kiểm thử, giải thích và ghi nhận phần họ thực sự đóng góp bằng tài khoản của mình.

| Sprint | Jira | Người phụ trách | Hạng mục | Bằng chứng hoặc việc chờ |
| --- | --- | --- | --- | --- |
| 0 | [SCRUM-15](https://medhealth-app.atlassian.net/browse/SCRUM-15) | Thái | SRS, use case, quy tắc nghiệp vụ | Tài liệu Sprint 0 ở `docs/requirements.md`, PR #7. Nhóm review SRS theo ứng dụng hiện tại. |
| 0 | [SCRUM-16](https://medhealth-app.atlassian.net/browse/SCRUM-16) | Huy | ERD, kiến trúc, hợp đồng API | PR #8 và `docs/api-plan.md` là thiết kế dự kiến. Lược đồ chạy thật nằm ở `medhealth/schema.sql` và `medhealth/migrations/`. |
| 0 | [SCRUM-17](https://medhealth-app.atlassian.net/browse/SCRUM-17) | Hải | Repo, môi trường và CI | `fc8b345` và PR #11. Đã chạy local, GitHub Actions và xác nhận cài trên 5 máy đang chờ. |
| 0 | [SCRUM-53](https://medhealth-app.atlassian.net/browse/SCRUM-53) | Đăng | Backlog, ưu tiên, điểm và phân công | Jira hiển thị Done. Có bảng đối chiếu này; Jira vẫn là nguồn của Assignee. |
| 0 | [SCRUM-54](https://medhealth-app.atlassian.net/browse/SCRUM-54) | Hương | Wireframe và test case ban đầu | PR #9 và các ca kiểm thử Sprint 2. Cần nhóm xác nhận wireframe cuối. |
| 1 | [SCRUM-1](https://medhealth-app.atlassian.net/browse/SCRUM-1) | Hương | Đăng ký | `622bb90` và browser smoke. |
| 1 | [SCRUM-5](https://medhealth-app.atlassian.net/browse/SCRUM-5) | Hương | Đăng nhập, đăng xuất, phiên | `622bb90`, test phiên, thu hồi và vai trò. |
| 1 | [SCRUM-6](https://medhealth-app.atlassian.net/browse/SCRUM-6) | Hải | Tìm và lọc bác sĩ | `33b3d17` và `tests/test_directory.py`. |
| 1 | [SCRUM-7](https://medhealth-app.atlassian.net/browse/SCRUM-7) | Thái | Hồ sơ bác sĩ | API và giao diện ở bản tích hợp `90a35e0`. Thái đối chiếu thông tin khám theo use case. |
| 1 | [SCRUM-18](https://medhealth-app.atlassian.net/browse/SCRUM-18) | Đăng | Phân quyền và chủ sở hữu | `b198302`; ca 401, 403 và 404 đối với đối tượng riêng có trong `tests/test_release_workflows.py`. |
| 1 | [SCRUM-19](https://medhealth-app.atlassian.net/browse/SCRUM-19) | Huy | Danh mục chuyên khoa và bác sĩ | `02a9ac4`, `fe3b57a`. |
| 1 | [SCRUM-20](https://medhealth-app.atlassian.net/browse/SCRUM-20) | Hương | Tạo, sửa ca khám và số chỗ | `bfb115a`, `caf46e2`. |
| 1 | [SCRUM-21](https://medhealth-app.atlassian.net/browse/SCRUM-21) | Đăng | Tra cứu giờ còn chỗ | API từ bản tích hợp `90a35e0`, browser smoke và `tests/test_directory.py`. |
| 1 | [SCRUM-22](https://medhealth-app.atlassian.net/browse/SCRUM-22) | Đăng | Kiểm thử danh mục và lịch | `tests/test_directory.py` và browser smoke `a673365`. |
| 2 | [SCRUM-23](https://medhealth-app.atlassian.net/browse/SCRUM-23) | Thái | Đặt lịch và chống đặt trùng | `23ee1a4`, test tranh chỗ và browser test mất phản hồi. |
| 2 | [SCRUM-24](https://medhealth-app.atlassian.net/browse/SCRUM-24) | Hải | Danh sách và chi tiết lịch của tôi | `9d9c63e`, `85fec3b`. |
| 2 | [SCRUM-25](https://medhealth-app.atlassian.net/browse/SCRUM-25) | Hải | Hủy và đổi lịch | `9d9c63e`, `85fec3b`. Hạn mặc định là thời điểm bắt đầu ca, cấu hình được. |
| 2 | [SCRUM-26](https://medhealth-app.atlassian.net/browse/SCRUM-26) | Huy | Xác nhận, từ chối và tiếp nhận | `be14a7b`; đã thử xác nhận và tiếp nhận qua giao diện Desktop. |
| 2 | [SCRUM-27](https://medhealth-app.atlassian.net/browse/SCRUM-27) | Thái | Lịch bác sĩ và hoàn tất khám | `227c934`, `c252e12`. |
| 2 | [SCRUM-28](https://medhealth-app.atlassian.net/browse/SCRUM-28) | Hương | Kiểm thử vòng đời lịch | `fa27b18`, test phiên thật và chuyển trạng thái. |
| 3 | [SCRUM-29](https://medhealth-app.atlassian.net/browse/SCRUM-29) | Thái | Hồ sơ bệnh nhân | `e6e941b`, ca chống thay đổi vai trò bằng API hồ sơ. |
| 3 | [SCRUM-30](https://medhealth-app.atlassian.net/browse/SCRUM-30) | Hải | Bệnh án lượt khám được phân công | `2320b7a`, kiểm tra nháp, hoàn tất khám và công bố. |
| 3 | [SCRUM-31](https://medhealth-app.atlassian.net/browse/SCRUM-31) | Đăng | Lịch sử và chi tiết bệnh án | `fbc60ad`, ca người khác không đọc được. |
| 3 | [SCRUM-32](https://medhealth-app.atlassian.net/browse/SCRUM-32) | Hải | Nhật ký truy cập dữ liệu sức khỏe | `2320b7a` và audit đọc hồ sơ/lịch sử. |
| 3 | [SCRUM-33](https://medhealth-app.atlassian.net/browse/SCRUM-33) | Huy | Sao lưu và khôi phục | `7ddec8e`, `ec0c37a`; đã diễn tập rollback riêng. |
| 3 | [SCRUM-34](https://medhealth-app.atlassian.net/browse/SCRUM-34) | Hương | Kiểm thử quyền và toàn vẹn bệnh án | `fa27b18`, kiểm tra trước/sau công bố và phân công bác sĩ. |
| 4 | [SCRUM-35](https://medhealth-app.atlassian.net/browse/SCRUM-35) | Đăng | Tùy chọn nhắc nhở | `1c3e5f1`, giao diện ở `fd7d867`. |
| 4 | [SCRUM-36](https://medhealth-app.atlassian.net/browse/SCRUM-36) | Huy | Nhắc lịch khám và tái khám | `7697a0d`, `eb70885`. Kênh demo là trong ứng dụng, lệnh scheduler chạy một lượt. |
| 4 | [SCRUM-37](https://medhealth-app.atlassian.net/browse/SCRUM-37) | Hải | Thông báo và đánh dấu đã đọc | `8e3d452`, test phạm vi chủ sở hữu và đọc lặp. |
| 4 | [SCRUM-38](https://medhealth-app.atlassian.net/browse/SCRUM-38) | Huy | Quản trị tài khoản | `a6ad746`, `fe3b57a`. Có kiểm tra quản trị viên cuối và vô hiệu phiên. |
| 4 | [SCRUM-39](https://medhealth-app.atlassian.net/browse/SCRUM-39) | Thái | Thống kê lịch khám | `fc2ea12`, `477b189`. |
| 4 | [SCRUM-40](https://medhealth-app.atlassian.net/browse/SCRUM-40) | Huy | Kiểm thử nhắc nhở và quản trị | `ec0c37a`; test số thông báo, lịch hiệu lực và quyền. |
| 5 | [SCRUM-41](https://medhealth-app.atlassian.net/browse/SCRUM-41) | Hương | Kiến trúc Mobile/Desktop và API chung | `7cc8f20`, dùng PWA. Ma trận vai trò và API trong báo cáo kiểm chứng. |
| 5 | [SCRUM-42](https://medhealth-app.atlassian.net/browse/SCRUM-42) | Hương | Mobile đăng nhập và hồ sơ | `7cc8f20`, browser smoke chạy đăng nhập thật. |
| 5 | [SCRUM-43](https://medhealth-app.atlassian.net/browse/SCRUM-43) | Đăng | Mobile tìm, đặt và theo dõi | `a673365`, đối chiếu cùng mã lịch xuyên ba giao diện. |
| 5 | [SCRUM-44](https://medhealth-app.atlassian.net/browse/SCRUM-44) | Thái | Mobile lịch sử và thông báo | `fd7d867`. |
| 5 | [SCRUM-45](https://medhealth-app.atlassian.net/browse/SCRUM-45) | Thái | Desktop tiếp nhận | `c252e12`, browser smoke xác nhận và check-in. Đang chờ cài ứng dụng trên thiết bị thật. |
| 5 | [SCRUM-46](https://medhealth-app.atlassian.net/browse/SCRUM-46) | Đăng | Đóng gói và kiểm thử đồng bộ | `a673365`, source build theo SHA và bundle. Kiểm tra cài đặt trên thiết bị thật đang chờ. |
| 6 | [SCRUM-47](https://medhealth-app.atlassian.net/browse/SCRUM-47) | Hải | UAT và xử lý lỗi chặn | Có kiểm thử tự động và kịch bản demo. UAT có người dùng nghiệm thu đang chờ. |
| 6 | [SCRUM-48](https://medhealth-app.atlassian.net/browse/SCRUM-48) | Huy | Bảo mật truy cập và cấu hình phát hành | Ca phân quyền, CSRF, vô hiệu phiên đã chạy local. Rà soát cấu hình trên môi trường học phần đang chờ. |
| 6 | [SCRUM-49](https://medhealth-app.atlassian.net/browse/SCRUM-49) | Đăng | Hiệu năng và khả năng sử dụng | Đã đo API local và hai chiều rộng trên Edge. Chưa có số đo qua mạng và phản hồi người dùng thật. |
| 6 | [SCRUM-50](https://medhealth-app.atlassian.net/browse/SCRUM-50) | Hương | Triển khai demo và rollback | `a16f6a3`, rollback cách ly đã đạt. URL môi trường học phần đang chờ. |
| 6 | [SCRUM-51](https://medhealth-app.atlassian.net/browse/SCRUM-51) | Hải | Báo cáo, sơ đồ và hướng dẫn | README, tài liệu Sprint 0, bảng này và báo cáo kiểm chứng. |
| 6 | [SCRUM-52](https://medhealth-app.atlassian.net/browse/SCRUM-52) | Thái | Demo, release notes và retrospective | Kịch bản ở `docs/demo-walkthrough.md`. Retrospective cần nhóm thực hiện và ghi kết quả thật. |

## Đối chiếu GitHub

- GitHub [#2](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/issues/2) gán Huy, trong khi SCRUM-1 và SCRUM-5 gán Hương. Tách bằng chứng theo Assignee Jira trong bảng này.
- GitHub [#3](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/issues/3) gán Hương. Jira chia tìm/lọc cho Hải, hồ sơ bác sĩ cho Thái và quản trị danh mục cho Huy.
- GitHub [#4](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/issues/4) khớp SCRUM-20/21/22. GitHub [#5](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/issues/5) khớp SCRUM-23 và trạng thái chờ xác nhận.
- PBI-05–08 ở [GitHub #1](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/issues/1) lần lượt được truy vết sang SCRUM-26, SCRUM-24, SCRUM-25 và SCRUM-35–37. Có thể tách thành Issues riêng khi nhóm cập nhật tracker, dùng các tiêu chí đã có trên Jira và giữ liên kết hai chiều.
- GitHub [PR #12](https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH/pull/12) chứa đóng góp được ghi dưới Đăng và là nền đã tích hợp. Các phần mới của SCRUM-23–25 giữ người phụ trách hiện tại trong Jira mà không đổi tác giả PR hoặc commit cũ.

Xem [kết quả kiểm thử](verification/release-demo.md) và [kịch bản trình bày](demo-walkthrough.md).


## Thiết kế giao diện theo phần phụ trách

| Thành viên | Nhánh giao diện | Phần thay đổi |
| --- | --- | --- |
| Hương | `jira/ui/huong-workspace-shell` | Điều hướng theo quyền, đăng nhập và bố cục dùng chung trên nhiều chiều rộng |
| Hải | `jira/ui/hai-directory-and-history` | Bộ lọc bác sĩ, hồ sơ bác sĩ và cách đọc trạng thái lịch cá nhân |
| Đăng | `jira/ui/dang-booking-selection` | Luồng chọn giờ và xác nhận đặt khám |
| Huy | `jira/ui/huy-reception-and-admin` | Hàng đợi tiếp nhận, trạng thái, lý do từ chối và điều hướng quản trị |
| Thái | `jira/ui/thai-clinical-records` | Giao diện bác sĩ, biểu mẫu bệnh án và điều hướng hồ sơ bệnh nhân |

Các nhánh là bản thiết kế triển khai có AI hỗ trợ theo phân công. Nhóm có thể kiểm tra lại bốn vai trò và kích thước 360, 768, 1280 px qua `tests/browser/release_smoke.cjs`.
