# Khởi tạo CSDL AquaCare (7 Schema, 7 Role & `pgvector`)

Tài liệu áp dụng cho task **OOP-3 `[S1-04]`** và đồng bộ cho các task phụ thuộc (`OOP-1`, `OOP-4`, `OOP-5`, `OOP-7`).

## 1. Bản đồ 7 Schema – 7 Role – 7 Biến `.env`

Mỗi microservice kết nối runtime bằng **đúng 1 role riêng**, tuân thủ nghiêm ngặt **`SRS SW-002`** (chỉ `USAGE` trên schema của mình + `SELECT, INSERT, UPDATE, DELETE` trên bảng nghiệp vụ + `USAGE, SELECT` trên sequence; **không** có quyền `CREATE` trên schema nghiệp vụ hay schema `public`, **không** đọc/sửa bảng lịch sử Flyway và **không bao giờ** dùng `postgres` hay Supabase service key trong runtime):

| Microservice | Schema | DB Role (DML-only) | Biến mật khẩu `.env` | `search_path` |
|---|---|---|---|---|
| `svc-identity` | `identity_schema` | `svc_identity` | `DB_PASSWORD_IDENTITY` | `identity_schema` |
| `svc-pond-config` | `pond_config_schema` | `svc_pond_config` | `DB_PASSWORD_POND_CONFIG` | `pond_config_schema` |
| `svc-iot-device` | `iot_device_schema` | `svc_iot_device` | `DB_PASSWORD_IOT_DEVICE` | `iot_device_schema` |
| `svc-feeding-vision` | `feeding_vision_schema` | `svc_feeding_vision` | `DB_PASSWORD_FEEDING_VISION` | `feeding_vision_schema` |
| `svc-ai-rag` | `ai_rag_schema` | `svc_ai_rag` | `DB_PASSWORD_AI_RAG` | `ai_rag_schema, extensions` |
| `svc-commerce-ops` | `commerce_ops_schema` | `svc_commerce_ops` | `DB_PASSWORD_COMMERCE_OPS` | `commerce_ops_schema` |
| `svc-notification` | `notification_schema` | `svc_notification` | `DB_PASSWORD_NOTIFICATION` | `notification_schema` |

### Bảo mật provision mật khẩu (`SCRAM-SHA-256`) & `log_statement=all`
- Entrypoint `db/init/01-init-schemas-roles.sh` tính sẵn verifier `SCRAM-SHA-256` (`4096` vòng PBKDF2-HMAC-SHA256, salt ngẫu nhiên 16 byte từ `/dev/urandom`) ngay **phía client** (đọc từ biến môi trường, không truyền mật khẩu qua tham số CLI) và gỡ bỏ các biến `DB_PASSWORD_*` trước khi gọi `psql` chạy `db/init/sql/init-schemas-roles.sql`.
- `db/init/sql/init-schemas-roles.sql` **từ chối mật khẩu thô** (chỉ chấp nhận chuỗi `SCRAM-SHA-256$...`), nên **mật khẩu thô không bao giờ xuất hiện trong SQL hay server log**.
- Khi chạy bằng superuser (Docker / PostgreSQL tự quản trị), giao dịch còn bật `SET LOCAL log_statement = 'none'` trước khi nạp verifier nên cả verifier cũng không bị ghi vào server log khi bật `log_statement=all`. Trên PostgreSQL quản trị không phải superuser (như Supabase), phần `SET LOCAL log_statement` được bỏ qua an toàn; chỉ chuỗi verifier `SCRAM-SHA-256` đi qua SQL (tương đương `psql \password`), do đó vẫn cần bảo vệ quyền truy cập server log theo chính sách quản trị DB.

### Quy ước Migration Owner & Tách Lịch Sử Flyway (`OOP-4`, `OOP-7`)
- Schema quản trị `flyway_admin` được tạo tách biệt (thu hồi toàn bộ quyền từ `PUBLIC`, `anon`, `authenticated`, `service_role` và cả 7 role `svc_*`) để lưu bảng lịch sử Flyway (`flyway_history_<service>`), tránh để role runtime có quyền sửa version/checksum migration.
- **Quy ước role chạy Flyway (`FLYWAY_USER`):**
  1. Mặc định chạy Flyway bằng **cùng role đã chạy bootstrap** (ví dụ `postgres`), hoặc khai báo `DB_MIGRATOR_ROLE=<ten_role>` khi chạy bootstrap để tự động cấp `USAGE, CREATE` và `ALTER DEFAULT PRIVILEGES FOR ROLE <ten_role>` trên 7 schema + `flyway_admin` (lưu ý: nếu bootstrap user không phải superuser, bootstrap user cần là member của `DB_MIGRATOR_ROLE`).
  2. Mỗi file migration (như `V1__create_telemetry_logs.sql`) vẫn cấp tường minh `GRANT SELECT, INSERT, UPDATE, DELETE` trên bảng nghiệp vụ và `GRANT USAGE, SELECT` trên sequence cho role `svc_*` tương ứng để đảm bảo hoạt động ngay cả khi chạy bằng một role migration độc lập khác, đồng thời thu hồi quyền trên bảng `flyway*` nếu có ai chạy Flyway trong schema dịch vụ.

---

## 2. Chạy trên PostgreSQL 15 Docker (máy dev)

Image **`pgvector/pgvector:pg15`** tự động chạy `db/init/01-init-schemas-roles.sh` khi khởi tạo **volume dữ liệu mới** (và bỏ qua thư mục con `db/init/sql/`). Với volume mới, file env **bắt buộc** có `POSTGRES_PASSWORD` (và tùy chọn `POSTGRES_USER`, `POSTGRES_DB`) bên cạnh 7 biến `DB_PASSWORD_*` (để trống `DATABASE_URL` khi khởi tạo volume cục bộ):

```yaml
services:
  postgres:
    image: pgvector/pgvector:pg15
    env_file:
      - ../.env.postgres # Hoặc .env sau khi PR #4 (.gitignore) đã merge
    volumes:
      - ./db/init:/docker-entrypoint-initdb.d:ro
      - pgdata:/var/lib/postgresql/data
```

> `db/init/.gitattributes` khóa chuẩn xuống dòng `LF` cho `*.sh`, `*.sql`, `.env.example` ngay trong `db/init/` để tránh lỗi `CRLF` khi clone trên Windows.

---

## 3. Chạy trên Supabase PostgreSQL (Idempotent, không cần cài `psql` trên Windows)

> **Lưu ý bảo vệ bí mật trước khi PR #4 (`OOP-1`, chứa `.gitignore` gốc cho `.env.*`) được merge:**
> Hãy lưu file bí mật **bên ngoài working tree của repo** (ví dụ `../.env.supabase`, cùng cấp với thư mục `aquacare-oosd/`) để tuyệt đối không có nguy cơ commit nhầm vào Git.

1. Sao chép `db/init/.env.example` ra `../.env.supabase` (ngoài repo), điền `DATABASE_URL` của Supabase Session Pooler cổng `5432` (`sslmode=require`), 7 biến `DB_PASSWORD_*` và tùy chọn `DB_MIGRATOR_ROLE` nếu dùng role migrate riêng.
2. Chạy script khởi tạo qua Docker `pgvector/pgvector:pg15` (chạy lại lần 2 không lỗi):

```powershell
docker run --rm --env-file ../.env.supabase `
  -v "${PWD}/db/init:/db/init:ro" `
  pgvector/pgvector:pg15 `
  sh /db/init/01-init-schemas-roles.sh
```

---

## 4. Chạy Flyway V1 (`iot_device_schema.telemetry_logs`)

Migration nằm tại `services/svc-iot-device/src/main/resources/db/migration/V1__create_telemetry_logs.sql`. Khai báo `FLYWAY_URL`, `FLYWAY_USER` (cùng role chạy bootstrap hoặc `DB_MIGRATOR_ROLE`), `FLYWAY_PASSWORD` trong `../.env.supabase` để không truyền mật khẩu trên dòng lệnh, và lưu bảng lịch sử vào schema quản trị `flyway_admin`:

```powershell
docker run --rm --env-file ../.env.supabase `
  -v "${PWD}/services/svc-iot-device/src/main/resources/db/migration:/flyway/sql:ro" `
  flyway/flyway:10 `
  -schemas="flyway_admin" `
  -defaultSchema="flyway_admin" `
  -table="flyway_history_svc_iot_device" `
  migrate
```

Quy ước `idempotency_key` cho bản tin trực tiếp (`OOP-7`): `{mac}:{seq}:{channel_code}`.

---

## 5. Kiểm chứng nhanh AC #1–#5 trên Supabase (An toàn, không xóa dữ liệu thật)

> Các khối lệnh bên dưới dùng PowerShell here-string (`@' ... '@`) truyền qua `stdin` (`docker run -i`) kèm `tr -d '\r'` để copy-paste chạy trực tiếp trên **Windows PowerShell 5.1 / PowerShell 7** mà không bị lỗi escape nháy đơn hay `CRLF`.

1. **Kiểm tra 7 schema nghiệp vụ, `flyway_admin`, 7 role, `pgvector`, quyền `CREATE` hiệu lực trên `public` và bảng `telemetry_logs` (AC #1–#3):**

```powershell
@'
set -eu
DB_URL="$(printf '%s' "$DATABASE_URL" | tr -d '\r')"
psql -v ON_ERROR_STOP=1 "$DB_URL" \
  -c "SELECT extname, extversion, extnamespace::regnamespace AS schema FROM pg_extension WHERE extname = 'vector';" \
  -c "SELECT nspname FROM pg_namespace WHERE (nspname LIKE '%_schema' AND nspname <> 'information_schema') OR nspname = 'flyway_admin' ORDER BY 1;" \
  -c "SELECT rolname, rolcanlogin, rolsuper, rolinherit, has_schema_privilege(rolname, 'public', 'CREATE') AS can_create_public, has_schema_privilege(rolname, 'flyway_admin', 'USAGE') AS can_use_flyway_admin FROM pg_roles WHERE rolname LIKE 'svc_%' ORDER BY 1;" \
  -c "\d iot_device_schema.telemetry_logs"
'@ | docker run -i --rm --env-file ../.env.supabase pgvector/pgvector:pg15 sh -c "tr -d '\r' | sh -s"
```

2. **Kiểm thử 2 ca lỗi AC #5 bằng role `svc_iot_device` (truyền mật khẩu qua `PGPASSWORD` + `PGSSLMODE=require` để hỗ trợ mọi ký tự đặc biệt `@ : / # % ?`, dùng key `gen_random_uuid()` trong giao dịch luôn `ROLLBACK` nên tuyệt đối không xóa dữ liệu sẵn có):**

Thay `<project-ref>` và `<pooler-host>` theo thông số Supabase của bạn:

```powershell
@'
set -eu
export PGPASSWORD="$(printf '%s' "$DB_PASSWORD_IOT_DEVICE" | tr -d '\r')"
export PGSSLMODE=require
IOT_HOST="<pooler-host>"
IOT_USER="svc_iot_device.<project-ref>"

# Ca 5.1: Đọc chéo identity_schema phải bị permission denied
if psql -v ON_ERROR_STOP=1 -h "$IOT_HOST" -p 5432 -U "$IOT_USER" -d postgres \
  -c "SELECT 1 FROM identity_schema.nonexistent;" 2>&1; then
  echo "FAIL: cross-schema read unexpectedly succeeded"; exit 1
else
  echo "PASS: cross-schema read denied as expected"
fi

# Ca 5.2: Trùng idempotency_key với key riêng mỗi lần chạy, luôn ROLLBACK (không đụng dữ liệu cũ)
psql -v ON_ERROR_STOP=1 -h "$IOT_HOST" -p 5432 -U "$IOT_USER" -d postgres <<'SQL'
BEGIN;
DO $$
DECLARE
    v_key  TEXT := 'VERIFY-' || gen_random_uuid()::text || ':1:PH';
    v_pond UUID := gen_random_uuid();
    v_cnt  INT;
BEGIN
    INSERT INTO iot_device_schema.telemetry_logs
        (device_mac, logical_pond_id, channel_code, measured_value, idempotency_key, recorded_at)
    VALUES ('AA:BB:CC:DD:EE:FF', v_pond, 'PH', 7.25, v_key, NOW());

    BEGIN
        INSERT INTO iot_device_schema.telemetry_logs
            (device_mac, logical_pond_id, channel_code, measured_value, idempotency_key, recorded_at)
        VALUES ('AA:BB:CC:DD:EE:FF', v_pond, 'PH', 7.30, v_key, NOW());
        RAISE EXCEPTION 'FAIL: duplicate idempotency_key was unexpectedly accepted';
    EXCEPTION WHEN unique_violation THEN
        RAISE NOTICE 'PASS: duplicate idempotency_key rejected (SQLSTATE 23505)';
    END;

    SELECT count(*) INTO v_cnt
      FROM iot_device_schema.telemetry_logs
     WHERE idempotency_key = v_key;
    IF v_cnt <> 1 THEN
        RAISE EXCEPTION 'FAIL: expected 1 inserted row for %, got %', v_key, v_cnt;
    END IF;
END $$;
ROLLBACK;
SQL
'@ | docker run -i --rm --env-file ../.env.supabase pgvector/pgvector:pg15 sh -c "tr -d '\r' | sh -s"
```
