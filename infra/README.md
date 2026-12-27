# Hạ tầng Docker Compose – AquaCare (`infra/`)

Hạ tầng dùng chung cho toàn bộ 7 microservices và các buổi demo trong 8 tuần, gồm 3 thành phần cốt lõi:

| Service | Container | Image | Cổng mở ra host | Cổng nội bộ (`aquacare-net`) | Vai trò |
|---------|-----------|-------|-----------------|------------------------------|---------|
| `api-gateway` | `aquacare-api-gateway` | `kong:3.8` (DB-less) | `127.0.0.1:8000` (HTTP/WS local dev), `8443` (HTTPS/WSS mạng ngoài) | `8100` (status) | Cổng vào duy nhất cho Web SPA (REST `/api/v1/*`, WebSocket `/ws/v1/*`), tự sinh `X-Correlation-ID` |
| `event-bus` | `aquacare-event-bus` | `rabbitmq:3.13-management-alpine` | **Không mở** | `5672` (AMQP), `15672` (Management) | Trục sự kiện bất đồng bộ (`RABBITMQ_NODENAME=rabbit@event-bus`), tự tạo topic exchange `aquacare.events` trong `RABBITMQ_DEFAULT_VHOST` |
| `mqtt-broker` | `aquacare-mqtt-broker` | `eclipse-mosquitto:2.0` (custom build có `openssl`) | `8883` (MQTT over TLS 1.2+) | `1883` (MQTT nội bộ) | Broker IoT cho bo mạch ESP32 và `svc-iot-device`, bắt buộc xác thực user/pass |

> **Ràng buộc bảo mật (SRS `CON-MICRO-002`, `NFR-SEC-003`):**
> - Web chỉ đi qua Kong; cổng HTTP `8000` chỉ bind vào `127.0.0.1` phục vụ phát triển cục bộ (**yêu cầu Docker Engine 28+** để cô lập loopback trên mạng L2 theo [tài liệu Docker](https://docs.docker.com/engine/network/port-publishing/#publishing-ports)). Mọi truy cập từ máy khác / mạng công cộng phải đi qua **HTTPS/WSS (`8443`)**. Nếu chạy trên máy demo dùng Docker cũ hơn 28.0 hoặc muốn tắt hẳn HTTP, hãy dùng Compose override để chỉ mở cổng `8443`.
> - Các cổng nội bộ (RabbitMQ `5672`/`15672`, Kong Admin/Status, Mosquitto `1883`) **không** mở ra máy chủ host.

---

## 1. Khởi chạy nhanh (≤ 5 lệnh)

Yêu cầu: **Docker Engine 28+** kèm **Docker Compose v2** (`docker compose version`).

Chạy tại **thư mục gốc của repo**:

```bash
git clone https://github.com/ngnsusinn/aquacare-oosd.git
cd aquacare-oosd
cp .env.example .env
# Bắt buộc: cấu hình khóa công khai RSA-2048 cho Kong (JWT_PUBLIC_KEY hoặc JWT_PUBLIC_KEY_LOCATION) trong .env trước khi khởi chạy (xem Mục 2)
docker compose up -d
docker compose ps
```

> Lưu ý: `api-gateway` sẽ fail-fast nếu thiếu `JWT_PUBLIC_KEY`/`JWT_PUBLIC_KEY_LOCATION` trong `.env`. Đồng thời nên đổi `RABBITMQ_DEFAULT_PASS` và `MQTT_PASSWORD` trước khi chạy trên môi trường dùng chung. File `.env` đã được đưa vào `.gitignore`.

Khi thành công, `docker compose ps` hiển thị cả 3 container ở trạng thái **`(healthy)`** trong vòng ≤ 2 phút.

Nếu chạy trực tiếp file trong `infra/` từ thư mục gốc:

```bash
docker compose --env-file .env -f infra/docker-compose.yml up -d
```

---

## 2. Bảng định tuyến & Bảo mật Kong (`infra/kong/kong.yml.template`)

Định tuyến khớp 1-1 với trường `x-service` trong [`contracts/openapi.yaml`](../contracts/openapi.yaml) và kênh WebSocket live. Khi khởi động, `infra/kong/docker-entrypoint.sh` kiểm tra fail-fast các biến `JWT_ISSUER`, `JWT_PUBLIC_KEY` (hoặc `JWT_PUBLIC_KEY_LOCATION`), `KONG_CORS_ORIGINS` (từ chối `*`), `KONG_RATE_LIMIT_MINUTE`, `KONG_AUTH_RATE_LIMIT_MINUTE` rồi render ra `/tmp/kong.rendered.yml` và chạy `kong config parse`.

| Đường dẫn qua Kong | Yêu cầu JWT ở Kong | Upstream nội bộ (`aquacare-net`) | Dịch vụ đích |
|--------------------|--------------------|----------------------------------|--------------|
| `POST /api/v1/auth/(register\|login\|refresh)` | **Công khai** (rate limit chặt hơn: `KONG_AUTH_RATE_LIMIT_MINUTE`) | `http://svc-identity:8081` | `svc-identity` |
| `/api/v1/auth/*` (còn lại: `/me`, `/logout`, `/step-up`, ...) | **Bắt buộc RS256 JWT** | `http://svc-identity:8081` | `svc-identity` |
| `GET /api/v1/packages`, `GET /api/v1/packages/{packageId}` | **Công khai** | `http://svc-commerce-ops:8086` | `svc-commerce-ops` |
| `/api/v1/packages*` (ghi/sửa/xóa), `/api/v1/orders*`, `/api/v1/warehouse*`, `/api/v1/tickets*` | **Bắt buộc RS256 JWT** | `http://svc-commerce-ops:8086` | `svc-commerce-ops` |
| `/api/v1/ponds`, `/api/v1/ponds/{pondId}`, `.../layout`, `.../sensors/{channel}`, `.../devices` | **Bắt buộc RS256 JWT** | `http://svc-pond-config:8082` | `svc-pond-config` |
| `/api/v1/ponds/{pondId}/telemetry`, `/api/v1/ponds/{pondId}/relays/*`, `/api/v1/devices/*` | **Bắt buộc RS256 JWT** | `http://svc-iot-device:8083` | `svc-iot-device` |
| `WS/WSS /ws/v1/ponds/{pondId}/live` | Xác thực **RS256 JWT + chủ ao** qua gói tin đầu tiên tại `svc-iot-device` | `http://svc-iot-device:8083` | `svc-iot-device` |
| `/api/v1/ponds/{pondId}/feeding/*` | **Bắt buộc RS256 JWT** | `http://svc-feeding-vision:8084` | `svc-feeding-vision` |
| `/api/v1/ai/*` | **Bắt buộc RS256 JWT** | `http://svc-ai-rag:8085` | `svc-ai-rag` |
| `/api/v1/alerts/*` | **Bắt buộc RS256 JWT** | `http://svc-notification:8087` | `svc-notification` |

**Thiết lập khóa công khai RSA-2048 cho JWT (OOP-26 + OOP-27):**
- Tạo cặp khóa ngoài thư mục Git (tuyệt đối không commit `*.pem` / `*.key`):
  ```bash
  openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out jwt-private.pem
  openssl rsa -pubout -in jwt-private.pem -out jwt-public.pem
  ```
- Khai báo theo một trong hai cách trong `.env`:
  - **Cách 1 (PEM trên 1 dòng):** đặt `JWT_PUBLIC_KEY="-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----"`.
  - **Cách 2 (Mount file chỉ đọc & dùng đường dẫn *trong container*):** không điền đường dẫn trên máy host vào `.env` (Kong sẽ báo không đọc được file). Hãy mount file PEM chỉ đọc qua `docker-compose.override.yml` rồi trỏ `JWT_PUBLIC_KEY_LOCATION` tới đường dẫn bên trong container:
    ```yaml
    # docker-compose.override.yml (ví dụ local, không commit file khóa)
    services:
      api-gateway:
        volumes:
          - ./secrets/jwt-public.pem:/run/secrets/jwt-public.pem:ro
    ```
    ```env
    # .env
    JWT_PUBLIC_KEY=
    JWT_PUBLIC_KEY_LOCATION=/run/secrets/jwt-public.pem
    ```
- **Phòng thủ nhiều lớp (`SRS NFR-SEC-001`, `NFR-SEC-002`):** Kong kiểm chữ ký RS256, hạn `exp`, `iss`, giới hạn tần suất (`rate-limiting`) và CORS chặt theo `KONG_CORS_ORIGINS`; đồng thời **mọi microservice Java & Python đều tự xác minh lại JWT, vai trò (6 roles) và quyền chủ ao (`owner_user_id == sub`)**.

---

## 3. Kiểm tra nhanh sau khi khởi động

```bash
# 1. Xem trạng thái healthcheck của 3 container
docker compose ps

# 2. Kiểm tra exchange aquacare.events đã được RabbitMQ tự tạo trong vhost cấu hình (type: topic, durable: true)
docker compose exec event-bus sh -c 'su-exec rabbitmq rabbitmqctl list_exchanges -p "${RABBITMQ_DEFAULT_VHOST:-/}" name type durable'

# 3. Kiểm tra route không tồn tại (local HTTP hoặc HTTPS) -> Kong trả 404
curl -i http://127.0.0.1:8000/api/v1/not-found
curl -ik https://127.0.0.1:8443/api/v1/not-found

# 4. Kiểm tra bảo vệ JWT: route bảo vệ (/api/v1/alerts) thiếu JWT -> Kong trả 401; route công khai (/api/v1/packages) khi service chưa chạy -> Kong trả 502/503 (không treo)
curl -i http://127.0.0.1:8000/api/v1/alerts
curl -i http://127.0.0.1:8000/api/v1/packages

# 5. Kiểm tra Mosquitto TLS + xác thực từ bên trong container
docker compose exec mqtt-broker sh -c 'mosquitto_sub -h 127.0.0.1 -p 8883 --cafile /mosquitto/certs/ca.crt -u "$MQTT_USERNAME" -P "$MQTT_PASSWORD" -t "\$SYS/broker/version" -C 1 -W 3'
```

---

## 4. Lưu ý vận hành RabbitMQ & Mosquitto TLS

### 4.1 Bền vững dữ liệu RabbitMQ (`rabbit@event-bus`) và xử lý volume cũ

- `event-bus` cố định `hostname: event-bus` và `RABBITMQ_NODENAME=rabbit@event-bus` để thư mục Mnesia trong volume `rabbitmq-data` luôn ổn định khi chạy `docker compose down && docker compose up -d` hoặc `docker compose up -d --force-recreate` (queue `durable` và message `persistent` được nạp lại đầy đủ).
- Healthcheck kiểm tra broker đã khởi chạy xong (`check_running`), listener AMQP/Management đã nhận kết nối (`check_port_connectivity`) và exchange `aquacare.events` đã tồn tại trong `RABBITMQ_DEFAULT_VHOST`.
- **Nếu đã khởi chạy volume `rabbitmq-data` từ phiên bản trước khi cố định tên node** (dữ liệu nằm trong thư mục `mnesia/rabbit@<container-id-cũ>`):
  - **Môi trường dev (không cần giữ message cũ):** xóa volume cũ để khởi tạo sạch dưới `rabbit@event-bus`:
    ```bash
    docker compose rm -sf event-bus
    docker volume rm aquacare_rabbitmq-data
    docker compose up -d event-bus
    ```
  - **Cần giữ lại định nghĩa/queue từ volume cũ:** chạy tạm container cũ với đúng `RABBITMQ_NODENAME=rabbit@<hostname-cũ>` (xem tên thư mục trong `/var/lib/rabbitmq/mnesia/`), xuất cấu hình bằng `rabbitmqctl export_definitions /tmp/backup.json`, sau đó reset volume như trên và nạp lại bằng `rabbitmqctl import_definitions`.

### 4.2 Chứng chỉ TLS của Mosquitto cho client ngoài host / ESP32

- **Giới hạn mặc định (local dev):** Trên lần chạy đầu tiên, `mqtt-broker` tự sinh cặp Dev CA và chứng chỉ máy chủ trong volume `mosquitto-certs` với SAN mặc định `DNS:localhost,DNS:mqtt-broker,IP:127.0.0.1`. Chứng chỉ mặc định này **chỉ khớp** cho kết nối cục bộ hoặc trong mạng nội bộ Docker (`mqtt-broker`).
- **Kết nối từ máy khác / ESP32 qua IP LAN hoặc DNS demo:** khai báo thêm SAN trong `.env` (phân tách bằng dấu phẩy theo định dạng `DNS:<host>` và/hoặc `IP:<addr>`), sau đó dựng lại/khởi động lại `mqtt-broker`:
  ```env
  MQTT_TLS_EXTRA_SAN=DNS:mqtt.aquacare.local,IP:192.168.1.50
  ```
  ```bash
  docker compose up -d --build mqtt-broker
  ```
  Entrypoint sẽ tự cấp lại `server.crt` kèm SAN mới bằng **cùng Dev CA** (`ca.crt`), sau đó trích xuất `ca.crt` để nạp vào kho tin cậy của client / ESP32:
  ```bash
  docker compose cp mqtt-broker:/mosquitto/certs/ca.crt ./mosquitto-ca.crt
  ```
  > **Bảo mật:** Luôn giữ nguyên xác minh chứng chỉ và tên máy chủ (hostname verification) trên client/ESP32; **không** tắt kiểm tra TLS (`--insecure`).
- **Triển khai dùng chứng chỉ do CA thật cấp (ngoài local dev):** mount thư mục chứa sẵn `ca.crt`, `server.crt`, `server.key` (không đặt `ca.key`) ở chế độ chỉ đọc vào `/mosquitto/certs:ro` qua file Compose override. Khi phát hiện bộ chứng chỉ gắn ngoài, entrypoint sẽ sử dụng trực tiếp mà không ghi đè.
  - Nếu chứng chỉ gắn ngoài chỉ có SAN DNS (không có `127.0.0.1`), healthcheck (`infra/mosquitto/healthcheck.sh`) vẫn giữ xác minh TLS đầy đủ trên cổng `8883` bằng cách tự nhận diện SAN từ `server.crt` hoặc xác minh đích danh theo biến `MQTT_TLS_HEALTHCHECK_HOST` (ví dụ `MQTT_TLS_HEALTHCHECK_HOST=mqtt.review.test`), kết hợp kiểm tra xác thực MQTT.

---

## 5. Dừng và dọn dẹp

```bash
# Dừng container (giữ dữ liệu volume, bao gồm queue/message bền vững của RabbitMQ)
docker compose down

# Dừng và xóa toàn bộ volume (reset sạch như máy mới)
docker compose down -v
```
