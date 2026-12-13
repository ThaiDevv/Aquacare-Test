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
| Test tích hợp, contract, E2E | `tests/...` |
| Kế hoạch, ca kiểm thử, báo cáo tuần | `docs/testing/...` |

Mã ca kiểm thử (`TC-*`) lấy từ SRS Phụ lục C.2 trong repo OOSD.

## Thành viên môn Kiểm chứng

Trần Văn Thái, Trần Văn Ngọc Thắng, Trần Hồng Sơn, Trần Duy Tân, Nguyễn Sun Sin.

## Quy trình

Lịch tuần, quy ước Jira (label `kiem-chung`) và cách xử lý bug: xem `docs/workflow.md` trong repo OOSD. File này sẽ có ở đây sau khi pull request [#1](https://github.com/ngnsusinn/aquacare-oosd/pull/1) được merge vào `main` của repo OOSD và đồng bộ sang.
