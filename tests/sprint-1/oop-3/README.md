# Kiểm chứng OOP-15 / OOP-3: CSDL 7 schema, 7 tài khoản và bảng telemetry

Task kiểm chứng [OOP-15](https://tranvanthai20062-1779090911683.atlassian.net/browse/OOP-15) (label `kiem-chung`) cho OOP-3. Code được kiểm thử nằm ở `ngnsusinn/aquacare-oosd#11`, đã merge vào nhánh `sprint-1` của repo đó ở commit `3ad5d030888e6b7faaeb7962e672d8e649e43f598e52fec3cc10f8368948fb32`.

`test_oop3_database.py` dựng PostgreSQL 15 có pgvector (`pgvector/pgvector:pg15`) trong Docker. Script chạy `db/init/01-init-schemas-roles.sh` của OOP-3, chạy Flyway V1 của svc-iot-device (`flyway/flyway:10`), rồi kiểm tra 10 ca `TC-DB-01` đến `TC-DB-10` (20 method):

- 7 schema nghiệp vụ và `flyway_admin`.
- 7 role `svc_*`: chỉ LOGIN, mật khẩu SCRAM-SHA-256, đăng nhập qua TCP, chỉ có quyền USAGE trên schema của chính mình, bị chặn khi truy cập chéo hoặc tạo đối tượng. SQL bootstrap từ chối mật khẩu thô.
- pgvector.
- Bảng `iot_device_schema.telemetry_logs`: cột, index, khóa idempotency, đủ 4 kênh `PH`, `TDS`, `TEMP`, `LEVEL`, các CHECK (kênh lạ, `NaN`, `Infinity`, `-Infinity`, MAC rỗng hoặc toàn khoảng trắng).
- Lịch sử Flyway nằm trong `flyway_admin` và role dịch vụ không đọc được.
- Chạy lại bootstrap và Flyway không lỗi, bản ghi telemetry đã có giữ nguyên.
- Ranh giới phạm vi: `PUBLIC` không có quyền trên các schema dịch vụ, không có khóa ngoại giữa các schema, và sprint này chỉ có bảng `telemetry_logs` (`device_runtime_states`, `threshold_projection` làm ở sprint sau).
- Bật `log_statement=all` rồi chạy lại bootstrap: log server không chứa mật khẩu hay verifier SCRAM.
- Chạy Flyway bằng `DB_MIGRATOR_ROLE` riêng trên một database mới: bảng do migrator sở hữu, role dịch vụ vẫn ghi được dữ liệu. Bootstrap từ chối dùng role dịch vụ làm migrator.

## Cách chạy

Cần Python 3 (chỉ dùng thư viện chuẩn) và Docker. Mỗi lần chạy dùng một container mới và tự xóa container khi kết thúc. Mật khẩu trong test là giá trị giả.

```bash
AQUACARE_SRC=/path/to/aquacare-oosd python -m unittest discover -s tests/sprint-1/oop-3 -v
```

`AQUACARE_SRC` là thư mục chứa `db/init/` và `services/svc-iot-device/`. Nếu không đặt biến này, script dùng thư mục gốc của repo test. Khi code OOP-3 chưa được đồng bộ sang repo test, trỏ biến này tới bản checkout `aquacare-oosd`. Nếu thiếu Docker hoặc thiếu code, cả lớp test bị skip và không được ghi là PASSED.

Trên Linux bật SELinux (`/sys/fs/selinux/enforce` bằng `1`, ví dụ Fedora), script tự thêm nhãn `z` vào hai bind mount để container đọc được `db/init` và thư mục migration.

## CI

`.github/workflows/oop03-verification.yml` chạy bộ test trên `ubuntu-latest` khi PR đổi `tests/sprint-1/oop-3/`. Mặc định workflow lấy nhánh `sprint-1` của `aquacare-oosd`. Có thể chạy tay (`workflow_dispatch`) với ref khác. Workflow báo lỗi nếu test bị skip, và tải log cùng SHA nguồn lên artifact `oop03-verification-evidence`.

## Hồ sơ

Mỗi lượt chạy lưu ở `docs/testing/sprint-1/oop-3/RUN-<ngày>-<số>/`, gồm:

- `unittest.log`
- `test-results.csv`
- `results.json`: kết quả theo ca và theo method.
- `summary.json`
- `environment.json`
- `provenance.json`: hash các file nguồn đã kiểm thử.
- `SHA256SUMS.json`

Báo cáo chính nằm ở `docs/testing/sprint-1/oop-3/REPORT.docx`. Mỗi ca `TC-DB-*` trong CSV ghi tên các method tương ứng ở cột `Test_Steps`.
