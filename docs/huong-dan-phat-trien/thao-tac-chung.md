# Thao tác chung để từng người dùng AI Agent viết tính năng

Đọc [phạm vi](README.md) và [hợp đồng](hop-dong-chung.md) trước. Bộ hướng dẫn dùng stack mặc định nếu nhóm chưa có stack khác được chốt. Không bắt đầu năm scaffold khác nhau.

## 1. Mọi người chuẩn bị máy

1. Đăng nhập GitHub bằng tài khoản cá nhân; repo đúng là `dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH`.
2. Chấp nhận lời mời cộng tác nếu chưa có quyền push. Không dùng mật khẩu/token của Đăng.
3. Cài Git, VS Code và Python phiên bản nhóm chọn từ nguồn chính thức. Windows: nếu `python` mở Microsoft Store, kiểm tra cài đặt/App execution aliases; không coi có tên lệnh là đã có interpreter.
4. Mở PowerShell, chạy `git --version`, `python --version`. Nếu dùng `py`, xem `py --list` và chọn interpreter đúng, ví dụ `py -3.12 -m venv .venv`; sau đó dùng python.exe trong .venv cho mọi lệnh.
5. Trên máy đã có bài, chạy `git status --short`, `git remote -v`, `git branch --show-current` trước. Còn file chưa nộp thì không reset/clean/pull đè. Bản CNPM cũ của Đăng có nháp và lịch sử khác; dùng clone mới để phát triển.
6. Clone vào thư mục mới không trùng:

   ```powershell
   cd "$env:USERPROFILE\Documents"
   git clone https://github.com/dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH.git MedHealth-Feature
   cd MedHealth-Feature
   git status
   ```

   Nếu thư mục tồn tại, kiểm tra hoặc chọn tên khác, không xóa bài cũ.
7. VS Code > File > Open Folder > chọn clone mới. Agent trong app khác cũng phải mở đúng folder này.
8. Cấu hình commit trong đúng repo bằng tên/email của mình:

   ```powershell
   git config --local user.name "TEN THUC CUA MINH"
   git config --local user.email "EMAIL GITHUB CUA MINH"
   ```

   Thay giá trị mẫu. Email phải là email đã xác minh hoặc noreply của chính tài khoản. Đây là tác giả commit, không phải thao tác đăng nhập GitHub.

## 2. Lấy hợp đồng và tạo nhánh

Đăng gửi ZIP hướng dẫn cho nhóm. Giải nén bộ hướng dẫn ở nơi riêng để đọc; không stage toàn bộ tài liệu cá nhân vào PR tính năng. Đăng có thể tạo một PR tài liệu để đưa contract vào repo chung trước scaffold. Không cần mọi người commit lại cùng một hợp đồng.

**Hải bắt đầu trước**: tạo nhánh `feature/hai-bootstrap`, làm PR scaffold và ghi SHA đã merge.

Sau khi scaffold vào main, các thành viên khác chạy trên working tree sạch:

```powershell
git switch main
git pull --ff-only origin main
git switch -c feature/TEN-NHANH-CUA-MINH
```

Tên thật: `feature/thai-auth`, `feature/huy-directory`, `feature/huong-ui`, `feature/dang-booking`. Nếu đã có nhánh thì switch đúng nhánh và xem lịch sử, không tạo/xóa lại.

Không copy cả bản app người khác vào repo mình. Lấy thay đổi qua Git, mỗi Agent chỉ sửa file ownership đã giao. Shared file cần sửa thì báo người giữ file.

## 3. Thứ tự prompt dùng với Agent

### Prompt A: kiểm tra workspace

```text
Tôi là [TÊN], MedHealth nhóm 09, thầy cho phép dùng AI Agent.
Repo đúng: dphatdontlie/NHAPMON_CNPM_NHOM-09_MEDHEALTH.
Jira đúng: medhealth-app.atlassian.net, SCRUM; không dùng site khác.
Hãy đọc AGENTS.md nếu có, git status, remote, nhánh, code/manifest và hợp đồng
docs/huong-dan-phat-trien/hop-dong-chung.md. Nếu hướng dẫn nằm ngoài repo,
tôi sẽ cung cấp đúng file để bạn đọc trước.
Xác nhận stack thực tế và phần scaffold đã merge, file tôi sở hữu, các phụ thuộc.
Không tự đổi stack, schema, endpoint, export hoặc ownership.
Không pull/reset/clean ghi đè working tree có thay đổi; không đổi danh tính Git.
Chưa commit/push/merge/cập nhật Jira cho tới khi tôi yêu cầu.
```

### Prompt B: làm module của mình

Dán prompt trong file cá nhân. Yêu cầu Agent **tạo/sửa code trong workspace**, không chỉ trả đoạn code trong chat. Nếu phụ thuộc chưa có, Agent chỉ chuẩn bị trong module mình, báo test nào bị chặn; không tạo mock giả như đã tích hợp.

### Prompt C: kiểm tra và giải thích

```text
Chạy kiểm tra phù hợp với module vừa sửa, dùng DB test riêng. Đừng reset DB demo.
Nêu lệnh đã chạy, kết quả thật, file/bằng chứng và những test chưa chạy.
Đọc diff để tìm sửa ngoài phạm vi, secret, lỗi quyền/CSRF, đường dẫn import
và các chỗ hardcode ngày/tài khoản. Nếu phát hiện lỗi thì sửa trong phạm vi
rồi chạy lại kiểm tra bị ảnh hưởng. Không chỉ viết test luôn Pass bằng mock.
Giải thích bằng tiếng Việt từng file, luồng request/dữ liệu và 5 câu vấn đáp.
Chưa commit/push. Khi tôi kiểm tra và yêu cầu, commit bằng danh tính hiện tại.
```

### Khi Agent không chạy được lệnh

Copy nguyên thông báo lỗi vào chat Agent; không chỉ nói “không được”. Yêu cầu xác định môi trường/Python/venv/port/DB bị khóa. Không chấp nhận sửa bằng xóa DB, force push hoặc tắt toàn bộ kiểm tra quyền/CSRF.

## 4. Tạo môi trường và bật ứng dụng sau scaffold

Các lệnh dưới chỉ có hiệu lực sau khi Hải triển khai contract và ghi README. Chạy từ repo có requirements-dev.txt và medhealth package:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m flask --app medhealth:create_app init-db
.\.venv\Scripts\python.exe -m flask --app medhealth:create_app seed-demo
.\.venv\Scripts\python.exe -m flask --app medhealth:create_app run --host 127.0.0.1 --port 5000
```

Không cần activate venv nên tránh lỗi ExecutionPolicy. Mở `http://127.0.0.1:5000` trong trình duyệt. Dùng thống nhất host này, không đổi qua localhost khi demo cookie. Dừng server bằng Ctrl+C. Nếu port bận, xác định server cũ hoặc thống nhất port khác, không giết process tùy tiện.

Mở terminal thứ hai trong cùng repo để chạy test:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Không tạo `.venv` hoặc cài dependency ở ngoài repo nhầm workspace. `.venv` không push. Thay phiên bản dependency thì Hải cập nhật manifest, cả nhóm cài lại theo file, không mỗi máy một bản tùy ý.

## 5. Cách kiểm tra một tính năng thật

1. UI thao tác → mở DevTools (F12) > Network.
2. Quan sát đúng URL, method, status và JSON. Dữ liệu không chỉ đổi trong biến JS.
3. Reload trang, dữ liệu vẫn đúng. Với tài khoản/lịch, restart server và xem lại để xác nhận persist.
4. Thử trường hợp sai/ngoài quyền bằng test API; UI ẩn nút không chứng minh server chặn.
5. Ghi test đã chạy và lỗi thật trong `docs/verification/ten.md` cùng SHA được thử. Không đưa mật khẩu/token/cookie thật vào ảnh/log công khai.
6. Test vượt sức chứa dùng hai client/connection trong test backend, không chỉ click hai lần cùng một nút.
7. Chrome/Edge xem Console: lỗi JS phải được xử lý. Thất bại API hiển thị chữ rõ, không báo “thành công” vì frontend không parse lỗi.

## 6. Commit, PR và phối hợp

1. Source Control trong VS Code: mở từng diff, stage đúng file của mình. Tránh `git add .` khi có hướng dẫn/bài nháp của cả nhóm.
2. Commit theo thay đổi có ý nghĩa, ví dụ triển khai → kiểm thử/sửa lỗi → tích hợp. Không chia thành commit rỗng để tăng số lượng.
3. Thông điệp gắn ticket Jira đã chọn thật. Nếu chưa có ticket riêng, nhờ Đăng ánh xạ trước, không bịa mã.
4. Push nhánh bằng `git push -u origin TEN-NHANH-THAT`.
5. GitHub > Pull requests > New pull request > base main, compare nhánh mình.
6. PR ghi phạm vi, API/exports, lệnh test, kết quả, ảnh Web và giới hạn; đánh dấu placeholder/test chưa chạy rõ.
7. Người review chạy/đối chiếu contract. Shared-file conflict cần trao đổi, không accept all ours/theirs hoặc force push.
8. Merge nhỏ theo thứ tự trong [hướng dẫn tích hợp](tich-hop-va-demo.md); giữ commit cá nhân để thầy xem.
9. Sau merge, mọi người fetch/cập nhật đúng nhánh có kiểm soát, chạy regression phần bị ảnh hưởng. Không merge các phiên bản scaffold độc lập vào cùng repo.

## 7. Jira

Đăng xác minh site/project và chọn ticket phát triển. Mapping gợi ý: Thái SCRUM-1/5; Huy SCRUM-6/7/21 và phần seed phục vụ demo; Đăng SCRUM-23/24/25 chỉ phần hủy; Hương phối hợp UI trong các US đó, tách subtask nếu workflow cho phép; Hải SCRUM-17 với phạm vi khởi tạo.

Tên/mã trên là tham chiếu lịch sử, phải đọc ticket hiện tại trước sửa. SCRUM-25 gồm đổi/hủy nhưng P0 chỉ hủy, nên chưa đánh dấu hoàn thành toàn US đổi/hủy. SCRUM-18 phân quyền nhiều vai trò cũng chưa hoàn tất chỉ nhờ quyền owner bệnh nhân. Ticket wireframe SCRUM-54 không đồng nghĩa đã triển khai UI; tạo/đính kèm công việc phát triển đúng phạm vi.

## 8. Mỗi người chuẩn bị trình bày

Mở commit code cá nhân, file triển khai, test và màn hình thật. Kể theo mẫu: “Em giao AI …; em kiểm tra …; phát hiện/sửa …; request đi từ … tới …; dữ liệu lưu ở …; phần chưa có là …”.

Thầy có thể chỉ một dòng bất kỳ: hãy đọc tên biến/hàm, giải thích đầu vào/đầu ra và mục đích. Nếu chưa hiểu, dùng Agent giải thích và tự thử trước buổi kiểm tra. Không cần thuộc mọi dòng của nhóm nhưng phải hiểu phần mình.
