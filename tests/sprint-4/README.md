# Kiểm thử Sprint 4

Nhánh tích hợp là `sprint-4`. Mỗi task có PR riêng vào nhánh này. Cuối sprint nhóm review toàn bộ kết quả trước khi mở PR tổng hợp vào `main`. Xem [quy trình review và merge](../../README-TEST.md#review-và-merge-theo-sprint).

| Task Jira | Phạm vi | Kiểm thử và hồ sơ |
|-----------|---------|--------------------|
| OOP-76 | Unit test Java cho `svc-iot-device` (`UT-IOT-01..10`, `UT-S3-3`, `UT-S4-1`) và `svc-common` (`UT-LIB-01..06`) | [Cách chạy](oop-76/README.md) · [Báo cáo và bằng chứng](../../docs/testing/sprint-4/oop-76/) |

Đặt mã kiểm thử tích hợp/script hỗ trợ trong `tests/sprint-4/<mã-task-jira>/` và hồ sơ tương ứng trong `docs/testing/sprint-4/<mã-task-jira>/`. Unit test Java đặt tại `services/<tên-service>/src/test/java/...`.
