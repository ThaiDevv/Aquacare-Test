# Kiểm chứng `OOP-62`: `svc-pond-config` — Hide/Disable và lưu bố cục thẻ (`OOP-37`)

Hướng dẫn chạy lặp lại bộ kiểm chứng độc lập cho task `OOP-62` (bản sản phẩm `ngnsusinn/aquacare-oosd` PR `#53`, merge commit `c6b0396cf13d0fe9630692921784f6b6f2e19442300a9e17d95ed2fbecaca2ef`).

- Hồ sơ kết quả và bằng chứng: [`docs/testing/sprint-3/oop-62/`](../../../docs/testing/sprint-3/oop-62/)
- Kế hoạch kiểm thử: [`docs/testing/sprint-3/oop-62/ke-hoach.json`](../../../docs/testing/sprint-3/oop-62/ke-hoach.json)
- Bộ request Postman (không chứa secret): [`postman/OOP-62-pond-config.postman_collection.json`](postman/OOP-62-pond-config.postman_collection.json)
- CI Workflow: [`.github/workflows/oop62-verification.yml`](../../../.github/workflows/oop62-verification.yml)

## Phạm vi

- **Trong phạm vi:** `PATCH /api/v1/ponds/{pondId}/sensors/{channel}` (`Hide`/`Show`, `Disable`/`Enable`, `confirmSafetyProfileChange`, `Idempotency-Key` theo Flyway V4, Outbox → RabbitMQ → Audit `svc-identity`, kiểm tra quyền `403`/`404`, bất biến `audit_logs`), `PUT /api/v1/ponds/{pondId}/layout` & `GET /api/v1/ponds/{pondId}` (Flyway V3), Maven Checkstyle, `@redocly/cli` lint OpenAPI và gọi thực tế client TypeScript sinh lại (`PondConfigApi`).
- **Ngoài phạm vi (không đánh `FAILED`):** gửi lệnh `SET_MASK` xuống bo mạch và ACK (`OOP-41`), ngưỡng cảnh báo và `notifyChannels` (`OOP-43`), giao diện kéo thả Dashboard (`OOP-44`), giao diện Hide/Disable (`OOP-45`).

## Cách chạy độc lập

1. Checkout đúng commit từ `ngnsusinn/aquacare-oosd` (repo SHA-256) vào thư mục ngoài repo test:

```bash
git init --object-format=sha256 /tmp/oosd-pr53
git -C /tmp/oosd-pr53 remote add origin https://github.com/ngnsusinn/aquacare-oosd.git
git -C /tmp/oosd-pr53 fetch --depth 1 origin c6b0396cf13d0fe9630692921784f6b6f2e19442300a9e17d95ed2fbecaca2ef
git -C /tmp/oosd-pr53 checkout --detach FETCH_HEAD
```

2. Khởi động stack Docker cô lập (không chạm container `aquacare-*` khác):

```bash
mkdir -p /tmp/oop62-stack
mvn -B -f /tmp/oosd-pr53/services/pom.xml -pl svc-pond-config -am -DskipTests validate | tee /tmp/oop62-stack/maven-checkstyle.log
python tests/sprint-3/oop-62/bootstrap_stack.py --source /tmp/oosd-pr53 --stack-dir /tmp/oop62-stack
docker compose -p aquacare-oop62 -f /tmp/oop62-stack/docker-compose.oop62.yml --env-file /tmp/oop62-stack/.env up -d --build --wait
```

3. Chạy bộ kiểm chứng 11 ca:

```bash
python tests/sprint-3/oop-62/run_oop62_verification.py \
  --source /tmp/oosd-pr53 \
  --stack-dir /tmp/oop62-stack \
  --plan docs/testing/sprint-3/oop-62/ke-hoach.json \
  --evidence docs/testing/sprint-3/oop-62/RUN-YYYYMMDD-01 \
  --sha c6b0396cf13d0fe9630692921784f6b6f2e19442300a9e17d95ed2fbecaca2ef \
  --run-id RUN-YYYYMMDD-01
```

4. *(Tùy chọn)* Nhập `postman/OOP-62-pond-config.postman_collection.json` vào Postman, điền JWT và UUID ao tạm để kiểm chứng trực quan qua `http://127.0.0.1:18000/api/v1`, và mở RabbitMQ Management UI tại `http://127.0.0.1:15673/`.

5. Sinh báo cáo `REPORT.docx` và đồng bộ `test-results.csv` / `SHA256SUMS.json`:

```bash
python tests/sprint-3/oop-62/build_visual_report.py \
  --template docs/testing/templates/TEST-REPORT-TEMPLATE.docx \
  --run-dir docs/testing/sprint-3/oop-62/RUN-YYYYMMDD-01 \
  --out docs/testing/sprint-3/oop-62/REPORT.docx \
  --version v1.0
```

6. Dọn dẹp stack cô lập:

```bash
docker compose -p aquacare-oop62 -f /tmp/oop62-stack/docker-compose.oop62.yml down -v
```
