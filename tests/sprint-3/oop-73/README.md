# OOP-73 — Bộ kiểm thử ngưỡng cảnh báo và phát hiện vượt ngưỡng (OOP-43)

Thư mục này chứa đặc tả ca viết thêm, unit test Java và bộ kiểm thử tích hợp Docker Compose cho task **OOP-73** (kiểm chứng độc lập tính năng **OOP-43** — `[S3-10] Ngưỡng cảnh báo và phát hiện vượt ngưỡng`).

- **Yêu cầu SRS liên quan:** `FR-POND-004`, `FR-MON-002`, `FR-POND-003`.
- **Ngoài phạm vi (Sprint 4):** gửi cảnh báo (`svc-notification`), `GET /api/v1/alerts`, màn hình cài ngưỡng trên web → không chạy `TC-MON-03.06`, `TC-MON-03.12`, `TC-POND-09.05`.
- **Quy tắc bảo mật:** Không hardcode mật khẩu hoặc JWT thật; toàn bộ bí mật tạm thời sinh động trong RAM và bị che (`***REDACTED***`) trước khi ghi log.

## Cấu trúc tệp

| Đường dẫn | Mục đích |
|---|---|
| `tests/sprint-3/oop-73/test-cases.md` | Danh mục 20 ca kiểm thử trong OOP-73 và đặc tả chi tiết ca viết thêm `TC-OOP43-01`. |
| `tests/sprint-3/oop-73/unit/com/aquacare/iotdevice/application/ThresholdEvaluatorUnitTest.java` | Unit test thuần đồng hồ giả gọi trực tiếp `ThresholdEvaluator.evaluateTransition(...)` cho `TC-MON-03.02` (6 giá trị biên) và `TC-MON-03.03` (3 chuỗi thời gian duy trì A/B/C). *(Sẽ chuyển sang `services/svc-iot-device/src/test/java/com/aquacare/iotdevice/application/` khi repo test đồng bộ mã Sprint 3 có `ThresholdEvaluator` và `spring-boot-starter-test`.)* |
| `tests/sprint-3/oop-73/run_unit_tests.py` | Biên dịch và chạy `ThresholdEvaluatorUnitTest.java` trực tiếp trên lớp `ThresholdEvaluator` của `svc-iot-device` bằng container Maven/JDK 21, xuất log + JSON kết quả và trả mã thoát khác `0` nếu có ca thất bại. |
| `tests/sprint-3/oop-73/run_oop43_integration.py` | Chạy đủ 18 ca tích hợp (`TC-POND-05.03`, `06.03`, `06.04`, `07.03`, `08.01..03`, `08.05`, `09.01..04`, `TC-MON-03.01`, `03.04`, `03.05`, `03.10`, `04.02`, `TC-OOP43-01`) qua Kong + `svc-identity` + `svc-pond-config` + `svc-iot-device` + RabbitMQ + Mosquitto TLS 8883 + PostgreSQL 15. |
| `tests/sprint-3/oop-73/generate_artifacts.py` | Tổng hợp kết quả unit + integration thành `test-results.csv` (UTF-8 BOM, CRLF, 27 cột) và `SHA256SUMS.json` (tính trên byte chuẩn hóa LF cho tệp văn bản để khớp Git blob). |
| `tests/sprint-3/oop-73/build_report.py` | Sinh báo cáo Word đơn sắc `docs/testing/sprint-3/oop-73/REPORT.docx` từ `docs/testing/templates/TEST-REPORT-TEMPLATE.docx`. |

## Cách chạy

### 1. Chạy Unit Test (`TC-MON-03.02`, `TC-MON-03.03`)

> **Ghi chú mức kiểm thử của `TC-MON-03.03`:** `docs/testing/test-cases/MON.md` ghi `TC-MON-03.03` ở mức `INTEGRATION` (`LOCAL MT-1`, đồng hồ giả), nhưng OOP-73 chạy ở mức `UNIT` bằng đồng hồ giả gọi trực tiếp `ThresholdEvaluator.evaluateTransition(...)`. Lý do: ca cần kiểm tra chính xác biên giây của `holdSeconds=60` (59s/61s và chuỗi 50s → về 7.2 trong 5s → vượt tiếp 50s reset bộ đếm) mà không bị nhiễu trễ thời gian thực; hàm `evaluateTransition(...)` là hàm thuần nhận mốc `Instant` trực tiếp, cụm Docker không có cổng tiêm đồng hồ giả và repo test chưa đồng bộ mã Sprint 3/Testcontainers. Luồng tích hợp đầy đủ `MQTT → PostgreSQL → RabbitMQ` của `holdSeconds=60` đã được kiểm chứng ở `TC-MON-03.01`, `TC-MON-03.05` và `TC-MON-04.02`.

```powershell
python tests/sprint-3/oop-73/run_unit_tests.py `
  --oosd-root <đường-dẫn-mã-OOSD-chứa-OOP-43> `
  --out-dir docs/testing/sprint-3/oop-73/RUN-OOP-73-20270101-01/UNIT
```

### 2. Chạy bộ tích hợp Docker Compose (18 ca `INTEGRATION`)

> **Cảnh báo phá hủy dữ liệu (`cleanup_all_ponds`):** Script `tests/sprint-3/oop-73/run_oop43_integration.py` đăng nhập bằng tài khoản khách mẫu (`customer@aquacare.local`) và gọi `cleanup_all_ponds()` để **xóa toàn bộ các ao hiện có của tài khoản khách mẫu trước khi chạy test (và xóa lại trong bước dọn dẹp sau khi chạy xong)**. Tuyệt đối **không** chạy script này trên môi trường dùng chung hoặc cơ sở dữ liệu có dữ liệu ao cần giữ; chỉ chạy trên stack Docker Compose cục bộ cô lập dành riêng cho kiểm thử.

Yêu cầu stack Docker Compose (`postgres`, `event-bus`, `mqtt-broker`, `api-gateway`, `svc-identity`, `svc-pond-config`, `svc-iot-device`) đang chạy khỏe (có cổng RabbitMQ Management `127.0.0.1:15672` cho test).

```powershell
python tests/sprint-3/oop-73/run_oop43_integration.py `
  --env-file <đường-dẫn-.env-của-stack> `
  --out-dir docs/testing/sprint-3/oop-73/RUN-OOP-73-20270101-01/INTEGRATION `
  --test-run-id RUN-OOP-73-20270101-01 `
  --build-commit 13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112
```

### 3. Sinh CSV, SHA-256 và `REPORT.docx`

```powershell
python tests/sprint-3/oop-73/generate_artifacts.py `
  --run-dir docs/testing/sprint-3/oop-73/RUN-OOP-73-20270101-01 `
  --test-run-id RUN-OOP-73-20270101-01 `
  --build-commit 13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112
python tests/sprint-3/oop-73/build_report.py `
  --template docs/testing/templates/TEST-REPORT-TEMPLATE.docx `
  --run-dir docs/testing/sprint-3/oop-73/RUN-OOP-73-20270101-01 `
  --output docs/testing/sprint-3/oop-73/REPORT.docx
```
