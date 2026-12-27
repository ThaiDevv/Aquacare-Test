# Kiểm chứng OOP-1 / OOP-17: Hạ tầng Docker Compose (Kong, RabbitMQ, Mosquitto)

Bộ kiểm thử độc lập cho **OOP-1** (PR `ngnsusinn/aquacare-oosd#4`, đồng bộ trên nhánh `sprint-1`), kiểm thử hạ tầng Docker Compose dùng chung (`docker-compose.yml`, `infra/`, `.env.example`, `.gitignore`) gồm Kong API Gateway 3.8 (DB-less), RabbitMQ 3.13 Event Bus và Eclipse Mosquitto 2.0 TLS, đối chiếu `contracts/openapi.yaml` (20 đường dẫn / 23 operation), `contracts/asyncapi.yaml` cùng các yêu cầu SRS `SW-001`, `SW-003`, `SW-ENV-004`, `COM-001`, `COM-004`, `COM-005`, `CON-MICRO-002`, `NFR-SEC-001` (`TC-NFR-05`), `NFR-SEC-003` (`TC-NFR-07`), `NFR-MAINT-002` (`TC-NFR-15`) và `NFR-MAINT-003` (`TC-MICRO-03`, `TC-MICRO-04`).

## Phạm vi kiểm thử (10 nhóm ca / 14 biến thể)

- `TC-OOP1-01`: Khởi chạy sạch Docker Compose (`<= 5` lệnh, 3 container đạt `healthy` trong `<= 2` phút) và phục hồi `healthy` sau `docker compose restart`.
- `TC-OOP1-02`: Cô lập cổng host (`127.0.0.1:8000`, `8443`, `8883`; `KONG_ADMIN_LISTEN=off`, không expose `8001`/`8100`; RabbitMQ `5672`/`15672` và Mosquitto `1883` chỉ nội bộ) trên mạng bridge `aquacare-net`.
- `TC-OOP1-03`: Fail-fast `docker compose config` khi thiếu `.env` và bỏ trống/bỏ hẳn từng biến `RABBITMQ_DEFAULT_USER`, `RABBITMQ_DEFAULT_PASS`, `MQTT_USERNAME`, `MQTT_PASSWORD`; kiểm tra `.gitignore` và không lộ `.env`/`*.key`/`*.pem` trong Git.
- `TC-OOP1-04`: Đối chiếu tĩnh 100% 20 đường dẫn / 23 operation trong `contracts/openapi.yaml` (`x-service`) và kênh WebSocket `/ws/v1/ponds/{pondId}/live` với `infra/kong/kong.yml` (`regex_priority`, `strip_path: false`, `kong config parse`).
- `TC-OOP1-05A`, `TC-OOP1-05B`: Định tuyến thực tế 23 REST operation (HTTP 8000 & HTTPS 8443 = 46 yêu cầu) và WebSocket (WS/WSS) qua Kong tới 7 mock upstream (`svc-identity:8081` .. `svc-notification:8087`).
- `TC-OOP1-06`: Plugin `X-Correlation-ID` (tự sinh UUID đồng nhất upstream/downstream và giữ nguyên header tùy chỉnh) và CORS preflight cho React SPA (`Origin: http://localhost:5173`, đủ 5 header SPA, expose `X-Correlation-ID`).
- `TC-OOP1-07`: Xử lý lỗi Kong (`404` route lạ trên 8000/8443; `502`/`503` không treo khi upstream tắt; tự phân giải lại DNS theo `KONG_DNS_NOT_FOUND_TTL=1` trả `200` không cần restart Kong).
- `TC-OOP1-08A`, `TC-OOP1-08B`, `TC-OOP1-08C`: RabbitMQ Event Bus — exchange `aquacare.events` (`topic`, `durable=true`, `auto_delete=false`) định tuyến `device.telemetry.ingested`; xác thực tài khoản `.env`, chặn `guest:guest` và mật khẩu sai (`401`), `list_users` không có `guest`, `definitions.generated.json` quyền `0600` băm `rabbit_password_hashing_sha256`; bền vững queue durable và message persistent (`delivery_mode=2`) trên `rabbit@event-bus` sau `docker compose down && docker compose up -d`.
- `TC-OOP1-09A`, `TC-OOP1-09B`: Mosquitto TLS 1.2+ cổng `8883`, xác minh CA (thất bại khi thiếu CA), SAN (`DNS:localhost`, `DNS:mqtt-broker`, `IP:127.0.0.1`), chặn anonymous/sai mật khẩu, pub/sub QoS 1, `/mosquitto/data/passwd` quyền `0600` đã băm; cổng nội bộ `1883` trong `aquacare-net`; `MQTT_TLS_EXTRA_SAN` cấp lại `server.crt` giữ nguyên Dev CA và fail-fast khi SAN sai định dạng.
- `TC-OOP1-10`: Mount `/mosquitto/certs:ro` với chứng chỉ CA gắn ngoài (DNS-only SAN, không có `ca.key`) + `MQTT_TLS_HEALTHCHECK_HOST` — không ghi đè chứng chỉ ngoài, bỏ qua `MQTT_TLS_EXTRA_SAN`, `healthcheck.sh` đạt `exit=0`.

Ngoài phạm vi đợt này (không đánh `FAILED` cho OOP-1): ACL Mosquitto theo địa chỉ MAC thiết bị (`OOP-6` / `OOP-16`), plugin xác thực chữ ký JWT trên Kong (Sprint 2 cùng `svc-identity`), MediaMTX streaming gateway (Sprint 4) và tích hợp thực tế với 7 microservice sản phẩm.

## Yêu cầu và cách chạy

- Docker Engine 28+ kèm Docker Compose v2 (`docker compose version`), Python 3.10+ và `pyyaml`.
- Các cổng `8000`, `8443`, `8883` trống và không có container `aquacare-*` đang chạy.
- Bản checkout cô lập của `ngnsusinn/aquacare-oosd` (nhánh `sprint-1` đã merge PR #4).

Chạy bộ kiểm thử và xuất đầy đủ bằng chứng + CSV:

```bash
python tests/sprint-1/oop-17/run_oop01_verification.py \
  --source /path/to/aquacare-oosd \
  --sha <full-commit-sha> \
  --branch sprint-1 \
  --evidence docs/testing/sprint-1/oop-17/RUN-<YYYYMMDD>-01 \
  --run-id RUN-<YYYYMMDD>-01 \
  --tester "Trần Duy Tân" \
  --environment LOCAL
```

## Hồ sơ bàn giao

- Nhật ký thực thi CSV (UTF-8 BOM, CRLF, đủ 27 cột) và bằng chứng: `docs/testing/sprint-1/oop-17/<Test_Run_ID>/`
- Báo cáo kiểm thử Word đơn sắc: `docs/testing/sprint-1/oop-17/REPORT.docx`
- Không sửa mã sản phẩm và không sửa trực tiếp `docs/testing/test-results.csv` chung trong PR task.
