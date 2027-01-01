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
# Bắt buộc: cấu hình cặp khóa RSA-2048 cho Kong (JWT_PUBLIC_KEY*) và svc-identity (JWT_PRIVATE_KEY*) trong .env trước khi khởi chạy (xem Mục 2)

# Với DB PostgreSQL mẫu trong .env.example (DB_HOST=postgres, DB_SSLMODE=disable):
# bật profile local-db để tạo container postgres và cho cả 5 Java + 2 Python service chờ postgres healthy
docker compose --profile local-db up -d
docker compose --profile local-db ps
```

> Lưu ý:
> - `api-gateway` sẽ fail-fast nếu thiếu `JWT_PUBLIC_KEY`/`JWT_PUBLIC_KEY_LOCATION` trong `.env`.
> - Với `.env.example`, `JWT_ALLOW_EPHEMERAL_KEY=false`, vì vậy `svc-identity` sẽ fail-fast (`Missing JWT signing key`) nếu chưa cấu hình `JWT_PRIVATE_KEY` hoặc `JWT_PRIVATE_KEY_LOCATION` (xem Mục 2).
> - Nên đổi `RABBITMQ_DEFAULT_PASS` và `MQTT_PASSWORD` trước khi chạy trên môi trường dùng chung. File `.env` đã được đưa vào `.gitignore`.

- **Khi dùng DB mẫu (`--profile local-db`):** `docker compose --profile local-db ps` hiển thị toàn bộ container (hạ tầng, `postgres`, 5 Java service và 2 Python service) ở trạng thái **`(healthy)`** trong vòng ≤ 2 phút.
- **Khi dùng DB ngoài / Supabase (không bật container `postgres`):** cập nhật trong `.env` các biến `DB_HOST=<pooler-host>`, `DB_SSLMODE=require`, `DB_USER_*=svc_<name>.<project-ref>`, đặt `FLYWAY_ENABLED=false` và để trống `FLYWAY_USER`/`FLYWAY_PASSWORD`, sau đó chạy không kèm `--profile local-db`:
  ```bash
  docker compose up -d
  docker compose ps
  ```
- **Nếu chỉ chạy riêng 3 container hạ tầng trong `infra/`** (Kong, RabbitMQ, Mosquitto — không chạy 7 microservice):
  ```bash
  # Nếu khai báo JWT_PUBLIC_KEY trực tiếp trong .env (Cách 1 ở Mục 2):
  docker compose --env-file .env -f infra/docker-compose.yml up -d

  # Nếu mount file khóa công khai qua JWT_PUBLIC_KEY_LOCATION (Cách 2 ở Mục 2 — truyền thêm -f vì cờ -f không tự đọc docker-compose.override.yml):
  docker compose --env-file .env -f infra/docker-compose.yml -f infra/compose.jwt.yml up -d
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

**Thiết lập cặp khóa RSA-2048 (PKCS#8) cho JWT (OOP-26 + OOP-27):**
- Tạo cặp khóa ngoài Git (hoặc trong thư mục `./secrets/` với `*.pem` đã nằm trong `.gitignore`; tuyệt đối không commit `*.pem` / `*.key`) và phân quyền đọc đúng UID container (`svc-identity` và các microservice chạy bằng **UID `10001:10001`** `aquacare`; Kong chạy bằng UID `1000` chỉ đọc khóa công khai):
  ```bash
  mkdir -p ./secrets
  openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out ./secrets/jwt-private.pem
  openssl rsa -pubout -in ./secrets/jwt-private.pem -out ./secrets/jwt-public.pem
  # Bảo đảm UID 10001 của svc-identity đọc được khóa ký mà không mở rộng quyền cho user khác:
  sudo chown root:10001 ./secrets/jwt-private.pem && sudo chmod 0640 ./secrets/jwt-private.pem
  # (Nếu chạy local Linux không dùng sudo: setfacl -m u:10001:r ./secrets/jwt-private.pem)
  chmod 0644 ./secrets/jwt-public.pem
  ```
  > Lưu ý trên Linux: `openssl genpkey` mặc định tạo `jwt-private.pem` với quyền `0600` thuộc user host, nên cần cấp quyền đọc cho UID `10001` (`chown root:10001` + `0640` hoặc `setfacl -m u:10001:r`) để `svc-identity` đọc được `/run/secrets/jwt-private.pem`.
- Khai báo theo một trong hai cách trong `.env`:
  - **Cách 1 (PEM trên 1 dòng):** đặt `JWT_PUBLIC_KEY="-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----"` (cho Kong và 7 microservice) và `JWT_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----"` (cho `svc-identity` vì `.env.example` đặt `JWT_ALLOW_EPHEMERAL_KEY=false`).
  - **Cách 2 (Mount file chỉ đọc & dùng đường dẫn *trong container*):** không điền đường dẫn trên máy host vào `.env` (Kong và các microservice sẽ báo `FileNotFoundError` / không đọc được file). Khi chạy đầy đủ từ thư mục gốc với DB mẫu (`docker compose --profile local-db up -d`; hoặc `docker compose up -d` khi nối DB ngoài đã đổi `DB_HOST`), cả `api-gateway`, 5 Java service và 2 Python service (`svc-feeding-vision`, `svc-ai-rag`) đều nhận `JWT_PUBLIC_KEY_LOCATION`, đồng thời riêng `svc-identity` cần thêm `JWT_PRIVATE_KEY_LOCATION` (vì `.env.example` tắt khóa tạm `JWT_ALLOW_EPHEMERAL_KEY=false`, nếu bỏ trống thì `RsaKeyLoader.load` báo `Missing JWT signing key`). Hãy mount `jwt-public.pem:ro` cho toàn bộ các service và mount `jwt-private.pem:ro` **cho riêng `svc-identity`** qua `docker-compose.override.yml`, rồi trỏ cả hai biến location tới đường dẫn bên trong container (dùng tiền tố `file:` để tương thích đồng thời Kong, Java Spring và Python):
    ```yaml
    # docker-compose.override.yml (ví dụ local chạy tại thư mục gốc, không commit file khóa)
    x-jwt-public-volume: &jwt-public-volume
      volumes:
        - ./secrets/jwt-public.pem:/run/secrets/jwt-public.pem:ro

    services:
      api-gateway:
        <<: *jwt-public-volume
      svc-identity:
        volumes:
          - ./secrets/jwt-public.pem:/run/secrets/jwt-public.pem:ro
          - ./secrets/jwt-private.pem:/run/secrets/jwt-private.pem:ro
      svc-pond-config:
        <<: *jwt-public-volume
      svc-iot-device:
        <<: *jwt-public-volume
      svc-commerce-ops:
        <<: *jwt-public-volume
      svc-notification:
        <<: *jwt-public-volume
      svc-feeding-vision:
        <<: *jwt-public-volume
      svc-ai-rag:
        <<: *jwt-public-volume
    ```
    ```env
    # .env
    JWT_PUBLIC_KEY=
    JWT_PUBLIC_KEY_LOCATION=file:/run/secrets/jwt-public.pem
    JWT_PRIVATE_KEY=
    JWT_PRIVATE_KEY_LOCATION=file:/run/secrets/jwt-private.pem
    ```
    ```bash
    # Khởi chạy toàn bộ hệ thống với PostgreSQL mẫu trong .env.example (DB_HOST=postgres):
    docker compose --profile local-db up -d

    # Hoặc nếu đã cấu hình DB ngoài / Supabase (DB_HOST != postgres, DB_SSLMODE=require, FLYWAY_ENABLED=false):
    docker compose up -d
    ```
  - **Khi chỉ chạy riêng 3 container hạ tầng (`-f infra/docker-compose.yml`) với Cách 2:** khi truyền cờ `-f`, Docker Compose **không** tự đọc `docker-compose.override.yml` ở thư mục gốc (nên `api-gateway` sẽ nhận `JWT_PUBLIC_KEY_LOCATION` mà thiếu mount `/run/secrets/jwt-public.pem` và dừng ngay). Hãy đặt riêng khối `api-gateway` trong file `infra/compose.jwt.yml` (không commit; đường dẫn tương đối tính từ `infra/` là `../secrets/jwt-public.pem`) và truyền rõ cả hai cờ `-f`:
    ```yaml
    # infra/compose.jwt.yml (ví dụ local khi chạy riêng infra/, không commit)
    services:
      api-gateway:
        volumes:
          - ../secrets/jwt-public.pem:/run/secrets/jwt-public.pem:ro
    ```
    ```bash
    # Chạy tại thư mục gốc của repo (chỉ cần JWT_PUBLIC_KEY_LOCATION trong .env):
    docker compose --env-file .env -f infra/docker-compose.yml -f infra/compose.jwt.yml up -d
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
# Dừng container khi chạy cùng PostgreSQL mẫu (--profile local-db), giữ dữ liệu volume
docker compose --profile local-db down

# Dừng container khi chạy với DB ngoài (không có profile local-db)
docker compose down

# Dừng khi chỉ chạy riêng 3 container hạ tầng trong infra/
docker compose --env-file .env -f infra/docker-compose.yml down

# Dừng và xóa toàn bộ volume (reset sạch như máy mới)
docker compose --profile local-db down -v
```
