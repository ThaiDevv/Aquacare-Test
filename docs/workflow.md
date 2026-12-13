# Quy Trình Làm Việc Với Hai Repo (OOSD và Kiểm Chứng Phần Mềm)

| Trường thông tin | Giá trị |
|------------------|---------|
| **Phiên bản** | 1.0 |
| **Ngày ban hành** | 13/12/2026 |
| **Áp dụng cho** | Cả 8 Sprint của dự án AquaCare |
| **Liên quan** | [WBS.md](./WBS.md) (giờ công từng việc), [RACI-matrix.md](./RACI-matrix.md) (ai chịu trách nhiệm), [`docs/test-repo-setup/`](./test-repo-setup) (file cấu hình cho repo test) |

---

## 1. Hai Môn, Hai Repo, Một Bộ Code

| | Repo OOSD | Repo Test |
|---|-----------|-----------|
| **Môn học** | Phân tích & thiết kế hướng đối tượng (OOSD) | Kiểm chứng phần mềm |
| **Địa chỉ** | <https://github.com/ngnsusinn/aquacare-oosd> | <https://github.com/ThaiDevv/Aquacare-Test> |
| **Chứa gì** | Tài liệu, hợp đồng API, **code tính năng** (firmware, 7 service, web) | **Cùng code tính năng** (do bot đồng bộ) **+ toàn bộ test**: unit test, contract test, test tích hợp, E2E, kế hoạch và báo cáo kiểm thử |
| **Ai đóng góp** | 6 thành viên | 5 thành viên học môn Kiểm chứng (tất cả trừ Nguyễn Phúc Cẩm Tú) |
| **Đóng góp thể hiện qua** | Commit code tính năng và tài liệu | Commit test; commit code do bot đứng tên nên **không** tính cho ai |
| **Không được có** | Bất kỳ file test nào | Sửa code tính năng (bị CI chặn) |

**Vì sao làm vậy:** thầy mỗi môn xem biểu đồ đóng góp (*Contributors*) trên repo của môn mình. Nếu repo test kéo nguyên lịch sử commit của repo OOSD sang, người viết nhiều code tính năng sẽ trông như đóng góp nhiều cho môn Kiểm chứng. Vì vậy repo test chỉ nhận **ảnh chụp code** mỗi tuần, gói trong một commit do bot đứng tên. Lịch sử commit của repo test chỉ còn commit viết test của từng người.

---

## 2. Năm Quy Tắc Bắt Buộc

1. **Code tính năng chỉ sửa ở repo OOSD.** Kể cả khi sửa lỗi do test phát hiện.
2. **Test chỉ viết ở repo test**, trong các thư mục `tests/`, `src/test/` (Java), `docs/testing/`. Repo OOSD không chứa file test.
3. **Không tự test tính năng của chính mình.** Người viết tính năng và người test tính năng đó phải là hai người khác nhau (Mục 6).
4. **Mọi commit và nhánh đều có mã Jira**, ví dụ nhánh `feature/OOP-12-hide-disable`, commit `OOP-12: thêm API Disable kênh cảm biến`.
5. **Email trong `git config user.email` phải là email đã gắn với tài khoản GitHub của mình.** Nếu không, GitHub không tính commit đó cho bạn ở cả hai repo. Kiểm tra bằng `git config user.email` trước commit đầu tiên.

---

## 3. Lịch Một Tuần (Một Sprint = Thứ 7 Đến Thứ 6)

| Thời gian | Repo | Việc | Ai |
|-----------|------|------|----|
| **Thứ 7 → Thứ 4** | OOSD | Làm tính năng của sprint theo Jira (label `oosd`). Mỗi tính năng: tạo nhánh → mở pull request → **một thành viên khác review** → merge vào `main`. | Người được giao tính năng |
| **Thứ 4 tối** | Repo test | Người test đọc yêu cầu (FR/NFR, tiêu chí nghiệm thu, ca `TC-*` trong SRS Phụ lục C.2) và viết sẵn ca kiểm thử, chưa cần code chạy được. | Người được giao test |
| **Thứ 5, 12:00** | OOSD → Test | **Chốt code.** Bot tự đồng bộ ảnh chụp `main` của repo OOSD sang repo test. Pull request merge sau giờ này tính cho sprint sau. | Bot (tự động) |
| **Thứ 5 chiều → Thứ 6** | Test | Viết và chạy test, ghi kết quả. Lỗi tìm thấy → tạo **Bug** trên Jira (label `kiem-chung`), link tới task tính năng, giao cho người viết tính năng. | 5 thành viên môn Kiểm chứng |
| **Thứ 6, trước buổi họp** | OOSD → Test | *(Không bắt buộc)* Lỗi nhỏ sửa kịp thì sửa ở repo OOSD, rồi chạy tay workflow đồng bộ để test lại. | Người viết tính năng |
| **Thứ 6 tối** | Jira | **Họp chốt sprint** (Mục 5.3). | Cả nhóm |

**Lưu ý khối lượng:** lịch này dồn việc test vào chiều thứ 5 và thứ 6. Nếu tính năng trễ quá giờ chốt thì người test không còn gì để test. Người viết tính năng cần ưu tiên merge phần lõi trước thứ 4, phần trang trí làm sau.

---

## 4. Đồng Bộ Code Sang Repo Test

### 4.1 Cách hoạt động

File [`sync-from-oosd.yml`](./test-repo-setup/sync-from-oosd.yml) chạy trên GitHub Actions của repo test, vào **12:00 thứ 5** (có thể bấm chạy tay):

1. Clone nhánh `main` của repo OOSD **không kèm lịch sử** (`--depth 1`), rồi xóa thư mục `.git` của bản clone.
2. Chép đè toàn bộ code sang repo test bằng `rsync --checksum --delete`. Các đường dẫn test (`tests/`, `src/test/`, `docs/testing/`, `.github/`, `README-TEST.md`) **không bao giờ bị ghi đè hay xóa**.
3. Tạo **một commit** do `github-actions[bot]` đứng tên, nội dung `sync: code từ aquacare-oosd@<mã commit>`, rồi push.

File [`only-test-files.yml`](./test-repo-setup/only-test-files.yml) chặn mọi pull request vào repo test có sửa file ngoài các đường dẫn test.

Logic đồng bộ đã được chạy thử trên máy với dữ liệu giả: file tính năng được cập nhật, file bị xóa bên OOSD cũng bị xóa bên test, mọi file test được giữ nguyên. Lần thử đầu phát hiện rsync bỏ qua file cùng kích thước và cùng giờ sửa, nên đã thêm `--checksum`.

### 4.2 Các bước tạo repo test (làm một lần)

1. Repo test đã tạo: `ThaiDevv/Aquacare-Test` (đang trống, công khai). Giữ nguyên như vậy, **không** dùng nút *Fork* hay *Import repository*, vì cả hai đều kéo theo lịch sử commit.
2. Thêm 4 thành viên còn lại của môn Kiểm chứng (Thắng, Sơn, Tân, Sin) làm collaborator có quyền *Write*. Không cần thêm Cẩm Tú.
3. Commit đầu tiên chỉ gồm 2 file workflow ở trên (đặt vào `.github/workflows/`) và file `README-TEST.md` giới thiệu repo.
4. Vào **Settings → Actions → General → Workflow permissions**, chọn *Read and write permissions* để bot push được.
5. Vào tab **Actions**, chạy tay *Sync code from OOSD repo* một lần để lấy code về.
6. Nếu bật bảo vệ nhánh `main` (bắt buộc PR), phải cho GitHub Actions được bỏ qua quy tắc đó, nếu không bot sẽ không push được.

---

## 5. Jira

### 5.1 Một project, phân biệt bằng label

Dùng chung board **OOP** hiện có.

| Loại issue | Label | Dùng cho | Người nhận |
|------------|-------|----------|------------|
| Story / Task | `oosd` | Một tính năng hoặc việc tài liệu của môn OOSD, gắn mã FR/NFR tương ứng | Người viết tính năng |
| Task (kiểm thử) | `kiem-chung` | Viết và chạy test cho một Story; link *"tests"* tới Story đó; ghi mã `TC-*` của SRS | Người test (khác người viết) |
| Bug | `kiem-chung` | Lỗi phát hiện khi test; link tới Story bị lỗi | Người viết tính năng (sửa ở repo OOSD) |

Mỗi thầy lọc theo label của môn mình, ví dụ JQL `project = OOP AND labels = kiem-chung`.

### 5.2 Định nghĩa "xong"

- **Story `oosd` xong** khi: đã merge vào `main` trước giờ chốt, có người review, đúng hợp đồng trong `contracts/`, và task test liên kết đã chạy (đạt hoặc có Bug được ghi nhận).
- **Task `kiem-chung` xong** khi: test đã merge vào repo test, chạy được trong CI, kết quả (đạt/không đạt, số ca) ghi vào báo cáo tuần trong `docs/testing/`.

### 5.3 Buổi họp tối thứ 6 (khoảng 60–90 phút)

1. **Demo tính năng** đã merge trong tuần (10 phút mỗi người, tối đa).
2. **Báo cáo kiểm thử**: số ca chạy, số ca đạt, danh sách Bug mới.
3. **Phân loại Bug**: sửa ngay sprint sau, hay để lại (ghi lý do).
4. **Đóng sprint trên Jira**; việc chưa xong chuyển sang sprint sau.
5. **Lập kế hoạch sprint mới**: chọn Story theo WBS, giao người viết; tạo task test tương ứng, giao người test theo Mục 6.
6. **Retro nhanh** (5 phút): một điều làm tốt, một điều cần sửa.

---

## 6. Ai Test Tính Năng Của Ai

Nguyên tắc: người test **khác** người viết, và nên là người có kỹ năng gần với tính năng đó.

**Người test:** 5 thành viên học môn Kiểm chứng: Trần Văn Thái, Trần Văn Ngọc Thắng, Trần Hồng Sơn, Trần Duy Tân, Nguyễn Sun Sin. **Nguyễn Phúc Cẩm Tú** không học môn này nên không viết test và không commit vào repo test; tính năng Cẩm Tú viết vẫn phải được một trong 5 người trên test.

Bảng ghép cặp điền sau khi nhóm chốt ai giữ vai trò `M2`–`M6` (ô "Người test" không được là chính người viết, cũng không được là Cẩm Tú):

| Người viết tính năng | Mảng | Người test chính | Người test phụ |
|----------------------|------|------------------|----------------|
| `M1` | Gateway, Event Bus, bảng chân trị | | |
| `M2` | Firmware STM32 | | |
| `M3` | Firmware ESP32, `svc-iot-device`, camera | | |
| `M4` | `svc-feeding-vision`, `svc-ai-rag` | | |
| `M5` | `svc-identity`, `svc-pond-config`, `svc-notification`, giao diện người nuôi | | |
| `M6` | `svc-commerce-ops`, cửa hàng, 5 cổng nhân sự | | |

---

## 7. Xử Lý Lỗi Tìm Thấy Khi Test

1. Người test tạo **Bug** (label `kiem-chung`) ghi: bước tái hiện, kết quả mong đợi, kết quả thực tế, mã `TC-*`, link tới test đang fail trong repo test.
2. Người viết tính năng sửa ở **repo OOSD** trên nhánh `fix/OOP-xx-...`, commit có mã Bug.
3. Sau lần đồng bộ kế tiếp (tự động thứ 5, hoặc chạy tay), người test chạy lại test và đóng Bug nếu đạt.
4. **Không** sửa code tính năng trực tiếp trong repo test, kể cả lỗi một dòng.
