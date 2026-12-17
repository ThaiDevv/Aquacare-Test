# Kiểm thử CSDL OOP-3: 7 schema, 7 tài khoản và bảng telemetry

`test_oop3_database.py` dựng PostgreSQL 15 có pgvector (`pgvector/pgvector:pg15`) trong Docker. Script chạy `db/init/01-init-schemas-roles.sh` của OOP-3, chạy Flyway V1 của svc-iot-device (`flyway/flyway:10`), rồi kiểm tra:

- 7 schema nghiệp vụ và `flyway_admin`.
- 7 role `svc_*`: chỉ LOGIN, mật khẩu SCRAM-SHA-256, đăng nhập qua TCP, chỉ có quyền USAGE trên schema của chính mình, bị chặn khi truy cập chéo hoặc tạo đối tượng.
- pgvector.
- Bảng `iot_device_schema.telemetry_logs`: cột, index, khóa idempotency, các CHECK.
- Lịch sử Flyway.
- Chạy lại mà không làm đổi dữ liệu (idempotent).
- Từ chối mật khẩu thô trong SQL.

Cần Python 3 (chỉ dùng thư viện chuẩn) và Docker. Mỗi lần chạy dùng một container mới và tự xóa container khi kết thúc. Mật khẩu trong test là giá trị giả.

```bash
AQUACARE_SRC=/path/to/aquacare-oosd python -m unittest discover -s tests/sprint-1/oop-3 -v
```

`AQUACARE_SRC` là thư mục chứa `db/init/` và `services/svc-iot-device/`. Nếu không đặt biến này, script dùng thư mục gốc của repo test. Khi code OOP-3 chưa được đồng bộ sang repo test, phải trỏ biến này tới bản checkout của PR. Nếu thiếu Docker hoặc thiếu code, cả lớp test bị skip và không được ghi là PASSED.

Hồ sơ của lượt chạy: `docs/testing/sprint-1/oop-3/RUN-<ngày>-<số>/`, gồm:

- `unittest.log`
- `test-results.csv`
- `results.json`: kết quả theo ca và theo method.
- `summary.json`
- `environment.json`
- `provenance.json`: hash các file nguồn đã kiểm thử.
- `SHA256SUMS.json`

Báo cáo chính nằm ở `docs/testing/sprint-1/oop-3/REPORT.docx`. Mỗi ca `TC-DB-*` trong CSV ghi tên các method tương ứng ở cột `Test_Steps`.
