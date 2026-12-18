# Kiểm chứng OOP-4 / OOP-18: Khuôn Spring Boot 3 và 5 dịch vụ Java

Bộ kiểm thử độc lập cho **OOP-4** (PR `ngnsusinn/aquacare-oosd#15`, đã merge vào `sprint-1` tại commit `9a9bc347982384e206ab3200fc2aa97513c567d02a24add2079ca4ea2bbe714b`), kiểm chứng POM cha Maven multi-module (`services/pom.xml`), module dùng chung `services/svc-common`, 5 dịch vụ Java (`svc-identity:8081`, `svc-pond-config:8082`, `svc-iot-device:8083`, `svc-commerce-ops:8086`, `svc-notification:8087`), Dockerfile multi-stage, `services/docker-compose.java.yml`, `.env.example` và `docker-compose.yml` gốc.

Đối chiếu `SRS CON-TECH-001`, `CON-MICRO-001`, `CON-MICRO-002`, `SW-002`, `SW-ENV-008`, `NFR-MAINT-002` (`TC-NFR-15`), `NFR-MAINT-003` (`TC-MICRO-03`, `TC-MICRO-04`) và Phụ lục `B.5.2`.

## Phạm vi kiểm thử (10 nhóm ca / 12 bản ghi)

- `TC-OOP4-01`: Build `mvn -B -q package` (trong `maven:3.9.9-eclipse-temurin-21-alpine` trên bản sao tạm), chạy `checkstyle:check` từ từng module con (6/6, 0 violations), thử âm tính chèn `import java.util.*;` (fail ở pha `validate`), xác nhận `aquacare-oosd` chứa 0 file test.
- `TC-OOP4-02`: Cấu trúc 5 dịch vụ, port/schema/role/`flyway_history_svc_*`, 4 package tầng (`domain`, `application`, `infrastructure`, `api`) theo `SRS B.5.2`, chưa có endpoint nghiệp vụ hay Spring Security.
- `TC-OOP4-03A`, `TC-OOP4-03B`, `TC-OOP4-03C`: Unit test JUnit 5 tại `services/svc-common/src/test/java/com/aquacare/common/` (`CorrelationIdFilterTest`, `DatabaseReadinessHealthIndicatorTest`, `FlywayEnvEnvironmentPostProcessorTest`).
- `TC-OOP4-04`: Build multi-stage 5 image (JRE-only không chứa `mvn`), `uid=10001(aquacare)`, `no-new-privileges:true`, `/app/app.jar` `root:root 444` không ghi đè được, PID 1 có `-Xmx256m` và `-XX:+ExitOnOutOfMemoryError`, cổng host chỉ mở `127.0.0.1`.
- `TC-OOP4-05`: Fail-fast `docker compose --profile local-db config` khi thiếu `.env` và khi bỏ trống/unset từng biến bắt buộc; khởi chạy sạch 9/9 container `(healthy)`; 0 lộ mật khẩu trong `docker logs`; 0 file bí mật trong Git.
- `TC-OOP4-06`: `/health/live`, `/health/ready` trả `200 {"status":"UP"}` và `/health` trả `200` `status=UP` kèm `groups` (`show-details: never`, 0 `components`/`details`); `/env`, `/beans`, `/actuator`, `/actuator/health`, `/health/metrics`, `/metrics`, `/info` trả `404`.
- `TC-OOP4-07`: Dừng `aquacare-postgres` → 5/5 `/health/ready` trả `503 DOWN` (giữ `X-Correlation-ID`, log JSON `ERROR` không lộ mật khẩu), `/health/live` vẫn `200 UP`; bật lại Postgres → 5/5 tự phục hồi `200 UP`, 0 restart container.
- `TC-OOP4-08`: Truy vết `X-Correlation-ID` (`abc123` / thiếu / rỗng / sai >128 hoặc có khoảng trắng) và 24 giao dịch qua Kong (`http://127.0.0.1:8000`: 20 giao dịch `GET /api/v1/alerts` → `svc-notification` + 4 dịch vụ còn lại) trả `404` từ Spring Boot (không phải `502`/`503`) và khớp 24/24 log JSON `logstash` (`service` + `correlationId`).
- `TC-OOP4-09`: `svc-iot-device` tự chạy `V1__create_telemetry_logs.sql`; đủ 5 bảng `flyway_admin.flyway_history_svc_*` (`V1 success=t` ở `svc-iot-device`, 4 dịch vụ còn lại tạo bảng 0 dòng hoặc 1 dòng `BASELINE` version 0 tùy thứ tự khởi động, 0 lỗi); ma trận 5×5 quyền schema + TCP SCRAM với 5 role `svc_*` (lỗi `42501` khi đọc chéo schema hoặc `flyway_admin`); chế độ `FLYWAY_ENABLED=false` (để trống `FLYWAY_USER`/`FLYWAY_PASSWORD`) recreate 5/5 container với 0 log `FlywayExecutor`/`DbMigrate` và vẫn đạt `200 UP`.
- `TC-OOP4-10`: `docker compose --profile local-db up -d --no-deps --force-recreate svc-identity` trong khi probe `/health/ready` 4 dịch vụ còn lại mỗi 1s: 0 lỗi, `svc-identity` phục hồi `200 UP` trong `<= 30s`.

Ngoài phạm vi đợt này (không đánh `FAILED` cho `OOP-4`): endpoint REST nghiệp vụ (Sprint 2+), Spring Security / JWT / RBAC (Sprint 2), tích hợp RabbitMQ / MQTT trong Java (`OOP-7`, Sprint 2+), Supabase Cloud thật, đo bao phủ nghiệp vụ `>= 80%`.

> Lưu ý: `services/svc-common/pom.xml` trong `aquacare-oosd` chưa khai báo `spring-boot-starter-test`, nên runner và CI chỉ thêm dependency `<scope>test</scope>` trong **bản sao tạm** khi chạy JUnit 5 để không sửa mã nguồn sản phẩm.

## Cách chạy

Cần Python 3.10+ (chỉ thư viện chuẩn), Docker Engine + Docker Compose v2, và các cổng `8000`, `8443`, `8883`, `8081`, `8082`, `8083`, `8086`, `8087` trống.

```bash
python tests/sprint-1/oop-18/run_oop04_verification.py \
  --source /path/to/aquacare-oosd \
  --sha 9a9bc347982384e206ab3200fc2aa97513c567d02a24add2079ca4ea2bbe714b \
  --branch sprint-1 \
  --evidence docs/testing/sprint-1/oop-18/RUN-20261218-01 \
  --run-id RUN-20261218-01 \
  --tester "Trần Hồng Sơn" \
  --environment LOCAL
```

Tạo báo cáo Word đơn sắc từ kết quả lượt chạy:

```bash
python tests/sprint-1/oop-18/build_report.py \
  --evidence docs/testing/sprint-1/oop-18/RUN-20261218-01 \
  --output docs/testing/sprint-1/oop-18/REPORT.docx
```

Sau khi code `OOP-4` đồng bộ vào nhánh `main` của `Aquacare-Test`, bỏ `--source` (hoặc đặt `--source .`) để chạy retest trực tiếp từ repo test và ghi `RUN-*` mới:

```bash
python tests/sprint-1/oop-18/run_oop04_verification.py \
  --sha <commit-sha-moi> \
  --branch main \
  --evidence docs/testing/sprint-1/oop-18/RUN-<YYYYMMDD>-02 \
  --run-id RUN-<YYYYMMDD>-02 \
  --tester "Trần Hồng Sơn" \
  --environment LOCAL
```

## Hồ sơ & CI

- Bằng chứng lượt chạy: `docs/testing/sprint-1/oop-18/RUN-<YYYYMMDD>-<NN>/` (`test-results.csv` 27 cột UTF-8 BOM CRLF, `unittest.log`, `maven-build.log`, `checkstyle-negative.log`, `junit-svc-common.log`, `compose-build.log`, `containers.log`, `inspect-snapshots.json`, `json-logs-sample.jsonl`, `results.json`, `summary.json`, `environment.json`, `provenance.json`, `SHA256SUMS.json`).
- Báo cáo chính: `docs/testing/sprint-1/oop-18/REPORT.docx`.
- CI GitHub Actions: `.github/workflows/oop04-verification.yml` (checkout `ngnsusinn/aquacare-oosd` với `--object-format=sha256`, chặn `skipped`, tải artifact `oop04-verification-evidence`).
