# AquaCare – Repo Môn Kiểm Chứng Phần Mềm

Repo này chứa **cùng code** với repo môn OOSD [`ngnsusinn/aquacare-oosd`](https://github.com/ngnsusinn/aquacare-oosd), **cộng thêm toàn bộ phần kiểm thử**.

## Code đến từ đâu

- Code tính năng **không** viết ở đây. Mỗi thứ 5 lúc 12:00 (giờ Việt Nam), workflow [`sync-from-oosd.yml`](.github/workflows/sync-from-oosd.yml) lấy ảnh chụp nhánh `main` của repo OOSD và ghi vào đây thành **một commit do `github-actions[bot]` đứng tên**. Lịch sử commit của repo OOSD không được kéo sang, nên phần đóng góp ở repo này chỉ tính commit viết test.
- Cần đồng bộ ngoài giờ (ví dụ sau khi sửa lỗi gấp): tab **Actions** → *Sync code from OOSD repo* → **Run workflow**.
- Pull request sửa file ngoài thư mục test sẽ bị workflow [`only-test-files.yml`](.github/workflows/only-test-files.yml) chặn. Lỗi trong code tính năng phải sửa ở repo OOSD.

## Viết test ở đâu

| Loại | Đường dẫn |
|------|-----------|
| Unit test Java (Spring Boot) | `services/<tên-service>/src/test/java/...` |
| Unit test Python (FastAPI) | `services/<tên-service>/tests/...` |
| Unit test firmware (C, chạy trên máy tính) | `firmware/<mcu>/tests/...` |
| Test tích hợp, contract, E2E | `tests/sprint-<số>/<mã-task-jira>/` |
| Kế hoạch, báo cáo Word và bằng chứng từng task | `docs/testing/sprint-<số>/<mã-task-jira>/` |
| Mẫu dùng chung và kết quả tổng hợp | [`docs/testing/`](docs/testing/README.md) |

Mã ca kiểm thử (`TC-*`) lấy từ SRS Phụ lục C.2 trong repo OOSD.

## Thành viên môn Kiểm chứng

Trần Văn Thái, Trần Văn Ngọc Thắng, Trần Hồng Sơn, Trần Duy Tân, Nguyễn Sun Sin.

## Review và merge theo sprint

Xem [danh sách task Sprint 1](tests/sprint-1/README.md). Mỗi sprint kéo dài một tuần theo [lịch của nhóm](docs/workflow.md#3-lịch-một-tuần-một-sprint--thứ-7-đến-thứ-6).

1. **Đầu tuần:** tạo nhánh sprint từ `main`, ví dụ `sprint-1`. Tạo nhánh riêng cho mỗi task Jira từ nhánh sprint, ví dụ `test/OOP-14-web-shell` từ `sprint-1`.
2. **Trong tuần:** mở PR từ nhánh task vào `sprint-1`. Một thành viên khác review ca kiểm thử, kết quả, bằng chứng và CI nếu có. Merge task vào `sprint-1` khi đã được duyệt và các kiểm tra đã đạt.
3. **Sau khi đồng bộ code OOSD:** nếu sprint cần bản mới từ repo test, mở PR `main` → `sprint-1` để cập nhật ảnh chụp code rồi chạy lại các ca liên quan.
4. **Cuối tuần:** trong buổi chốt sprint tối thứ 6, cả nhóm review kết quả trên `sprint-1`, đối chiếu các task đã duyệt, các ca lỗi hoặc bị chặn và việc cần chuyển sprint sau. Cập nhật tổng hợp trong `docs/testing/` rồi mở một PR `sprint-1` → `main`. Chỉ merge PR tổng hợp sau khi cả nhóm chốt kết quả.

Lịch chi tiết, nhãn Jira `kiem-chung` và cách xử lý bug được ghi trong [quy trình hai repo](docs/workflow.md).

## Xử lý lỗi phát hiện khi kiểm thử

Trong **sprint phát hiện lỗi**, người kiểm thử ghi ca `FAILED` vào `test-results.csv` và mô tả lỗi trong `REPORT.docx`. Nhóm không tạo Bug Jira trong sprint này. Khi chốt sprint, mọi lỗi được gom vào [báo cáo tuần](docs/testing/templates/WEEKLY-REPORT-TEMPLATE.docx) và cuộc họp tuần xác nhận người phụ trách từng lỗi.

Đầu **sprint kế tiếp**, Trần Văn Thái (`ThaiDevv`) dựa vào danh sách lỗi trong báo cáo tuần và `REPORT.docx` để tạo task sửa lỗi trên Jira, gắn nhãn `kiem-chung` và liên kết với task tính năng. Người triển khai sửa lỗi trong repo OOSD ngay trong sprint đó. Người kiểm thử chạy lại ca lỗi sau khi đồng bộ bản sửa.

Khi review PR kiểm thử, ưu tiên [quy tắc ghi nhận và bàn giao lỗi](docs/testing/README.md#ghi-nhận-và-bàn-giao-lỗi) nếu mô tả task Jira hoặc [quy trình hai repo](docs/workflow.md) quy định khác về người phụ trách hoặc thời điểm tạo task sửa lỗi.
