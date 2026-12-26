# Kiểm chứng OOP-28 / OOP-48: `svc-pond-config` — hồ sơ ao và gắn MAC 1-1

Bộ kiểm thử tích hợp tự động độc lập cho **OOP-28** (PR `ngnsusinn/aquacare-oosd#33`, commit `f7d31d7759676228e5d2421f977405badc9128493758b926cc79642cb9c4de9e`), kiểm chứng REST API `/api/v1/ponds`, 5 bảng trong `pond_config_schema`, ràng buộc duy nhất `uq_ponds_device_mac` / `fk_ponds_device_mac`, cô lập quyền role DB `svc_pond_config`, xác thực JWT RS256 / RBAC / cô lập chủ ao và độ tin cậy `OutboxRelay` sang RabbitMQ (`aquacare.events`), đối chiếu `contracts/openapi.yaml`, `contracts/asyncapi.yaml` (OOP-25) và SRS `FR-POND-001` (`TC-POND-01`, `TC-POND-02`), `NFR-SEC-004` (`TC-NFR-08`).

## Phạm vi kiểm thử (9 nhóm ca / 17 biến thể)

- `TC-OOP28-01`: Migration Flyway V1/V2, `/health/live` & `/health/ready` (`200 UP`), đủ 5 bảng & 2 ràng buộc, 10 MAC mẫu `INSTALLED`, cô lập quyền role runtime `svc_pond_config` (`permission denied` khi `CREATE TABLE` hoặc đọc schema khác).
- `TC-OOP28-02`: Tạo 2 hồ sơ ao khác loại (`RAS` + `A1:B2:C3:D4:E5:F6`, `NURSERY` + `B1:B2:C3:D4:E5:F6`) trên cùng tài khoản A: `201 Created` + `Location`, 4 `sensor_configs` + 3 `actuator_configs` đúng ngưỡng và chế độ mặc định theo từng loại ao.
- `TC-OOP28-03`: `PATCH` hợp lệ (`rtsp://`, `https://`) trả `200` giữ nguyên `deviceMac`; từ chối `javascript:`/`file://` trả `422`; `DELETE` trả `204`, `GET` lại `404`, cascade xóa 0 dòng trong 3 bảng cấu hình, phát đúng 1 `MacUnbound` + 1 audit `MAC_UNBOUND`.
- `TC-OOP28-04A`, `TC-OOP28-04B`: Gỡ (`DELETE /mac`) và gắn lại (`PUT /mac`) MAC 1-1 kèm `X-Correlation-ID` cố định, kiểm chứng payload `MacUnbound`/`MacBound` + `SensitiveActionPerformed` và tính lũy đẳng gọi lặp lần 2 (`204`, 0 sự kiện mới).
- `TC-OOP28-05A`, `TC-OOP28-05B`, `TC-OOP28-05C`: Từ chối `422` theo schema `Error` trên cả `POST` và `PUT` với MAC sai định dạng, MAC ngoài danh mục (`FF:EE:DD:CC:BB:AA`) và MAC có `lifecycle_status` là `IN_STOCK`/`MAINTENANCE`.
- `TC-OOP28-06A`, `TC-OOP28-06B`, `TC-OOP28-06C`: Từ chối `409 Conflict` khi tạo ao trùng MAC, gắn MAC đang thuộc ao khác vào ao chưa có MAC, hoặc gắn đè MAC lên ao đã có bo mạch.
- `TC-OOP28-07A`, `TC-OOP28-07B`: Đồng bộ 2 luồng (`threading.Barrier`) gửi đồng thời `POST /api/v1/ponds` (`AA:BB:CC:DD:EE:01`) và `PUT /mac` (`AA:BB:CC:DD:EE:02`) trên PostgreSQL thật: đúng 1 thành công (`201`/`204`) và 1 `409`, đúng 1 dòng trong `ponds`, đúng 1 `MacBound` + 1 audit.
- `TC-OOP28-08A`, `TC-OOP28-08B`, `TC-OOP28-08C`: Kiểm soát JWT (`401` khi thiếu/hết hạn/sai chữ ký/thiếu `exp`/refresh/step-up), RBAC (`403` cho `ADMIN`/`SUPPORT`) và cô lập dữ liệu giữa 2 `CUSTOMER` (`403` cho mọi thao tác chéo ao và MAC thuộc chủ khác).
- `TC-OOP28-09`: Độ tin cậy `OutboxRelay` khi tạm dừng RabbitMQ (`204`, `PENDING` + `retry_count` tăng + `next_retry_at` lùi backoff) và phục hồi trong `<= 60s` (`PUBLISHED` + `published_at`, nhận đúng 1 sự kiện MAC + 1 audit không trùng lặp, không restart `svc-pond-config`).

Ngoài phạm vi đợt này (không đánh `FAILED` cho OOP-28): Hide/Disable kênh cảm biến & bố cục thẻ dashboard (Sprint 3, `OOP-37`), nhập kho/tiêu thụ `DeviceProvisioned` (Sprint 5), đồng bộ ánh xạ MAC phía `svc-iot-device` (`OOP-29`) và giao diện web danh sách ao (`OOP-30`).

## Yêu cầu và cách chạy

- Docker Engine + Docker Compose v2, OpenSSL, Python 3.10+ (không cần cài thêm gói pip ngoài).
- Các cổng `8082`, `5432`, `5672` trống trước khi chạy.

```bash
python tests/sprint-2/oop-48/run_oop28_verification.py \
  --source /path/to/aquacare-oosd-pr33 \
  --sha f7d31d7759676228e5d2421f977405badc9128493758b926cc79642cb9c4de9e \
  --evidence docs/testing/sprint-2/oop-48/RUN-20261226-01 \
  --run-id RUN-20261226-01 \
  --tester "Trần Duy Tân" \
  --environment LOCAL
```

## Hồ sơ bàn giao & CI

- Nhật ký thực thi CSV (27 cột, UTF-8 BOM, CRLF) và bằng chứng: `docs/testing/sprint-2/oop-48/RUN-20261226-01/`
- Báo cáo Word đơn sắc: `docs/testing/sprint-2/oop-48/REPORT.docx`
- CI GitHub Actions tự động: `.github/workflows/oop28-verification.yml`
