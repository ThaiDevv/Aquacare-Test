# Hướng Dẫn Triển Khai AquaCare Lên VPS Có Tên Miền & TLS (`[S3-14]`)

Tài liệu triển khai môi trường production của AquaCare trên **VPS Ubuntu (2 vCPU, 8 GB RAM)** với tên miền quản lý trên **Cloudflare** (tách 2 tên miền Web & API + 1 tên miền MQTT), chứng chỉ công khai **Let's Encrypt** tự gia hạn cho cả **Kong 3.8** và **Mosquitto 2**, tuân thủ các ràng buộc `CON-MICRO-002`, `NFR-SEC-003`, `NFR-MAINT-003` và `OOP-27` (Kong kiểm JWT RS256 trước khi mở ra Internet).

---

## 1. Kiến Trúc Mạng & Phân Tách Tên Miền

Hệ thống chỉ mở ra Internet đúng **3 cổng dịch vụ** ngoài SSH:

| Cổng công khai | Thành phần tiếp nhận | Tên miền | Mục đích |
|---|---|---|---|
| `80/tcp` | `aquacare-acme-http` (`nginx:1.27-alpine`) | `app.<domain>`, `api.<domain>`, `mqtt.<domain>` | Phục vụ `/.well-known/acme-challenge/` gia hạn Let's Encrypt (HTTP-01) và chuyển hướng `301` HTTP → HTTPS cho Web/API |
| `443/tcp` | `aquacare-api-gateway` (`kong:3.8`, chấm dứt TLS trực tiếp) | `app.<domain>` (Web SPA) và `api.<domain>` (REST + WSS) | Dùng chứng chỉ SAN Let's Encrypt chung cho cả 2 tên miền; route `/` của `app.<domain>` đi vào container `web` nội bộ; route `/api/v1/*` và `/ws/v1/*` chỉ nhận host `api.<domain>` |
| `8883/tcp` | `aquacare-mqtt-broker` (`eclipse-mosquitto:2.0`) | `mqtt.<domain>` | MQTT over TLS 1.2+ cho bo mạch ESP32 và `tools/node-simulator` dùng chứng chỉ Let's Encrypt |

Mọi cổng nội bộ (`1883` Mosquitto plain, `5432` PostgreSQL, `5672`/`15672` RabbitMQ, `8081`–`8087` 7 microservices, `80` của `web`) **chỉ tồn tại trong mạng bridge `aquacare-net`**, không publish ra host.

```mermaid
flowchart LR
    User["Trình duyệt 4G / Internet"] -->|"HTTPS 443 (app.domain)"| Kong
    User -->|"HTTPS/WSS 443 (api.domain)"| Kong
    Sim["Bo mạch / node-simulator"] -->|"MQTTS 8883 (mqtt.domain)"| MQTT
    LE["Let's Encrypt CA"] -->|"HTTP-01 80"| ACME

    subgraph VPS["VPS Ubuntu (UFW: SSH, 80, 443, 8883)"]
        ACME["acme-http (:80)"]
        Kong["Kong 3.8 (:443 TLS)\nJWT RS256 + CORS + Rate Limit"]
        MQTT["Mosquitto 2 (:8883 TLS)\nACL theo MAC"]

        subgraph Net["Docker internal network: aquacare-net (không mở port ra host)"]
            Web["web (Nginx SPA :80)"]
            SVCs["7 Microservices\n5 Java (:8081-8083,8086-8087)\n2 Python (:8084-8085)"]
            RMQ["RabbitMQ (:5672/:15672)"]
            PG["PostgreSQL 15 + pgvector (:5432)"]
        end
    end

    Kong -->|"host=app.domain"| Web
    Kong -->|"host=api.domain"| SVCs
    MQTT <-->|"1883 nội bộ"| SVCs
    SVCs <--> RMQ
    SVCs <--> PG
```

---

## 2. Lựa Chọn Cơ Sở Dữ Liệu & Đo RAM Thực Tế

### 2.1 Quyết định chọn PostgreSQL 15 trên VPS thay vì Supabase

Với cấu hình **VPS Ubuntu 2 vCPU, 8 GB RAM**, nhóm chọn **chạy PostgreSQL 15 (`pgvector/pgvector:pg15`) ngay trên VPS** (`DB_MODE=vps`, bật `--profile local-db`):

| Tiêu chí | PostgreSQL 15 trên VPS (Đã chọn) | Supabase Managed |
|---|---|---|
| **Độ trễ mạng** | < 1 ms trong `aquacare-net` (cùng máy, ổn định cho ingestion telemetry) | 20–60 ms qua Internet (tùy region) |
| **Cô lập mạng (AC #5)** | Cổng `5432` hoàn toàn nội bộ Docker, không tiếp xúc Internet | Phải kết nối ra pooler công khai trên Internet |
| **Tính sẵn sàng cho demo** | Không bị giới hạn free-tier hay tự pause sau 7 ngày không hoạt động | Gói miễn phí có thể pause hoặc giới hạn connection pool |
| **Tài nguyên RAM** | Tốn thêm ~150–250 MB RAM (rất nhỏ so với tổng 8 GB RAM của VPS) | Giảm ~200 MB RAM trên VPS |
| **Khởi tạo 7 schema / 7 role** | Tự động chạy `db/init/01-init-schemas-roles.sh` ngay khi tạo volume | Phải chạy tay script bootstrap từ ngoài |

> **Lưu ý sao lưu:** Backup định kỳ `pg_dump` thuộc phạm vi task **S7-04** (Out of Scope của S3-14). Nếu về sau muốn chuyển sang Supabase, chỉ cần đổi `DB_MODE=external`, cập nhật `DB_HOST` / `DB_SSLMODE=require` / `DB_USER_*` trong `/etc/aquacare/vps.env` và `FLYWAY_URL` trong `/etc/aquacare/migration.env` mà **không cần đổi schema hay mã nguồn**.

### 2.2 Đo RAM thực tế của toàn bộ container

Kết quả đo trực tiếp bằng `docker stats --no-stream` và `free -h` trên VPS thực tế của nhóm (**GCP Ubuntu 24.04 LTS, 2 vCPU, 8 GB RAM — `7.7 GiB` khả dụng, đủ 13/13 container `(healthy)`**):

| Container | RAM thực tế đo được (`docker stats`) |
|---|---|
| `aquacare-svc-identity` | `307.2 MiB` |
| `aquacare-svc-iot-device` | `285.6 MiB` |
| `aquacare-svc-pond-config` | `284.0 MiB` |
| `aquacare-svc-commerce-ops` | `249.8 MiB` |
| `aquacare-svc-notification` | `215.8 MiB` |
| `aquacare-api-gateway` (Kong 3.8) | `176.1 MiB` |
| `aquacare-event-bus` (RabbitMQ 3.13) | `138.4 MiB` |
| `aquacare-postgres` (PostgreSQL 15 + pgvector) | `44.13 MiB` |
| `aquacare-svc-ai-rag` (Python FastAPI) | `41.29 MiB` |
| `aquacare-svc-feeding-vision` (Python FastAPI) | `39.05 MiB` |
| `aquacare-mqtt-broker` (Mosquitto 2) | `3.48 MiB` |
| `aquacare-acme-http` (Nginx ACME) | `3.21 MiB` |
| `aquacare-web` (Nginx SPA production) | `3.15 MiB` |
| **Tổng 13 container** | **~1.79 GiB** |
| **Toàn bộ VPS (`free -h`)** | **Used: `2.6 GiB` / Total: `7.7 GiB` — Còn dư `5.2 GiB` available** |

Lệnh kiểm tra lại bất kỳ lúc nào trên VPS:

```bash
docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.MemPerc}}"
free -h
```

---

## 3. Cấu Hình DNS Trên Cloudflare

Trong trang quản trị **Cloudflare → DNS → Records**, tạo **3 bản ghi `A`** trỏ về IPv4 công khai của VPS:

| Type | Name | IPv4 address | Proxy status | Ghi chú |
|---|---|---|---|---|
| `A` | `app` | `<IP_VPS>` | **DNS only (Mây xám)** | Giao diện Web production (`https://app.<domain>`) |
| `A` | `api` | `<IP_VPS>` | **DNS only (Mây xám)** | Kong API + WebSocket (`https://api.<domain>`, `wss://api.<domain>`) |
| `A` | `mqtt` | `<IP_VPS>` | **DNS only (Mây xám)** | Mosquitto TLS (`tls://mqtt.<domain>:8883`) |

> **Tại sao cả 3 bản ghi đều đặt `DNS only` (Mây xám)?**
> 1. **Cloudflare Proxy (Mây cam) không hỗ trợ cổng MQTT `8883`** — để Mây cam sẽ khiến `mqtt.<domain>:8883` không kết nối được.
> 2. Để Mây xám cho `app.<domain>` và `api.<domain>` đảm bảo trình duyệt kết nối thẳng tới **chứng chỉ Let's Encrypt của Kong**, xác thực Let's Encrypt HTTP-01 qua cổng `80` không bị Cloudflare chặn/redirect, và kiểm thử gia hạn (AC #4) nhìn thấy trực tiếp serial chứng chỉ mới từ Kong.

Kiểm tra DNS đã trỏ đúng IP VPS trước khi cấp chứng chỉ:

```bash
dig +short app.<domain> api.<domain> mqtt.<domain>
```

---

## 4. Cài Đặt VPS Ubuntu Từ Đầu

SSH vào VPS Ubuntu (`22.04` / `24.04`) và chạy các bước sau:

### 4.1 Cài Docker Engine 28+, Docker Compose v2, Certbot & công cụ cơ bản

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg git openssl ufw certbot

# Cài Docker chính chủ (Docker Engine 28+ và docker compose plugin)
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Bắt buộc: bật tự khởi động Docker khi VPS reboot (AC #3)
sudo systemctl enable --now docker.service containerd.service
docker --version
docker compose version
```

### 4.2 Cấu hình tường lửa UFW (chỉ mở SSH, 80, 443, 8883)

> **Cảnh báo:** Luôn chạy `ufw allow OpenSSH` (hoặc cổng SSH tùy chỉnh nếu bạn đã đổi) **trước** khi `ufw enable` để tránh tự khóa SSH.

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 8883/tcp
sudo ufw enable
sudo ufw status verbose
```

Nếu nhà cung cấp VPS có **Cloud Firewall / Security Group** ở bảng điều khiển web, chỉ mở đúng 4 cổng tương tự (`SSH`, `80/tcp`, `443/tcp`, `8883/tcp`).

### 4.3 Clone mã nguồn

Sau khi OOP-51 được merge vào `sprint-3`, clone nhánh này để có sẵn các script khởi tạo VPS. Nếu đã phát hành bản cần cài, thay `--branch sprint-3` bằng `--branch <tag-phát-hành>` và dùng cùng tag ở Bước 4. Khi đó có thể bỏ qua phần tạo tag ở Bước 3.

```bash
sudo mkdir -p /opt/aquacare
sudo chown "$USER:$USER" /opt/aquacare
git clone --branch sprint-3 https://github.com/ngnsusinn/aquacare-oosd.git /opt/aquacare
cd /opt/aquacare
```

---

## 5. Khởi Tạo Bí Mật, Cấp Chứng Chỉ & Triển Khai

### Bước 1: Sinh bí mật, cặp khóa JWT RS256 và file `.env` ngoài thư mục Git

Toàn bộ bí mật chỉ nằm trong `/etc/aquacare/` (`chmod 0600`), **không nằm trong repo Git** và **không có mật khẩu mặc định**:

```bash
sudo ./deploy/vps/scripts/init-vps-secrets.sh \
  --web-domain app.<domain> \
  --api-domain api.<domain> \
  --mqtt-domain mqtt.<domain> \
  --email <email-cua-ban> \
  --node-macs A1B2C3D4E5F6
```

Script tự tạo:
- `/etc/aquacare/secrets/jwt/jwt-private.pem` (`root:10001`, `0640` — chỉ mount vào `svc-identity`)
- `/etc/aquacare/secrets/jwt/jwt-public.pem` (`root:root`, `0644` — mount `:ro` vào Kong & 7 microservices)
- `/etc/aquacare/vps.env` (`0600` — biến runtime, `FLYWAY_ENABLED=false`, **không có `FLYWAY_USER`/`FLYWAY_PASSWORD`**)
- `/etc/aquacare/migration.env` (`0600` — **chỉ** dùng cho container tạm `flyway/flyway:10 --rm` trong `migrate.sh`)

> **Lưu ý nếu cần cấp tài khoản cho nhiều bo mạch / bộ giả lập:** truyền thêm MAC vào `--node-macs A1B2C3D4E5F6,B1B2C3D4E5F6` hoặc sửa `MQTT_NODE_ACCOUNTS` trong `/etc/aquacare/vps.env` (mật khẩu tối thiểu 12 ký tự) rồi chạy lại `deploy.sh`.

### Bước 2: Cấp chứng chỉ Let's Encrypt cho Kong và Mosquitto

```bash
sudo ./deploy/vps/scripts/issue-certs.sh
```

Script sẽ:
1. Bật container `aquacare-acme-http` trên cổng `80`.
2. Cấp chứng chỉ SAN `aquacare-web-api` cho `app.<domain>` + `api.<domain>` và chứng chỉ `aquacare-mqtt` cho `mqtt.<domain>` qua HTTP-01, gắn `--deploy-hook /opt/aquacare/deploy/vps/scripts/sync-certs.sh`.
3. Đồng bộ chứng chỉ đã giải symlink (`cp -L`) với quyền đúng UID (`root:1000` cho Kong, `root:1883` cho Mosquitto kèm kho Root CA hệ thống làm `ca.crt` để `infra/mosquitto/healthcheck.sh` xác minh chuỗi CA hợp lệ).
4. Bật `certbot.timer` tự gia hạn định kỳ.

### Bước 3: Build & phát hành phiên bản Docker images bằng GitHub Actions (GHCR)

Thay vì build trực tiếp trên VPS (tốn CPU/RAM và thời gian biên dịch Maven/Node), workflow [`.github/workflows/publish-images.yml`](../../.github/workflows/publish-images.yml) tự động build toàn bộ **10 Docker images** (`linux/amd64`, gồm 7 microservice, `aquacare-web`, `aquacare-mqtt-broker` và `aquacare-postgres` đóng gói sẵn SQL khởi tạo `db/init` theo từng commit) và đẩy lên **GitHub Container Registry (`ghcr.io/<owner>/aquacare-*`)** kèm tag phiên bản + tag commit bất biến (`sha-<7 ký tự>`):

- Tự động chạy khi push vào `main`, `sprint-*`, khi gắn tag phiên bản `v*` (ví dụ `v0.3.0`), hoặc chạy tay qua `workflow_dispatch`.
- Riêng `web` dùng cơ chế tiêm cấu hình lúc khởi động (`/env-config.js` qua `VITE_KONG_BASE_URL`), nên **1 ảnh build sẵn duy nhất** trên GHCR chạy được trên bất kỳ tên miền VPS nào mà không cần build lại trên server.
- Riêng `aquacare-postgres` đóng gói sẵn đúng hai tệp đã commit (`db/init/01-init-schemas-roles.sh` và `db/init/sql/init-schemas-roles.sql`), không bind-mount thư mục `db/init` từ host VPS nên tệp SQL chưa track không thể lọt vào volume mới.
- **Quy tắc bất biến tag phát hành:** mỗi lần sửa đổi và phát hành bản mới, **bắt buộc nâng cấp lên tag version mới** chưa tồn tại trong Git (ví dụ `v0.3.0` → `v0.3.1` → `v0.3.2`), tuyệt đối **không** sửa (`git tag -f`) hoặc dùng lại tag cũ để tránh kéo nhầm build/image cũ.

Gắn **tag phát hành mới** (chưa tồn tại trong Git) trên revision đã có `aquacare-postgres` từ máy local để kích hoạt GitHub Actions phát hành đủ 10 image (không dùng lại tag cũ `v0.3.0-s3-14` vì tag đó đã trỏ tới `8d7e36a` — bản phát hành 9 image còn bind-mount `db/init`):

```bash
git tag v0.3.0
git push origin v0.3.0
```

Đợi workflow **Publish Docker Images (GHCR)** trên tab **Actions** của GitHub xanh cả 10 image.

*(Nếu các package trên GHCR đang để Private, đăng nhập GHCR 1 lần duy nhất trên VPS bằng Personal Access Token có quyền `read:packages` — hoặc chuyển 10 package sang Public trên GitHub UI):*

```bash
echo "<GITHUB_PAT_read_packages>" | sudo docker login ghcr.io -u <github-username> --password-stdin
```

### Bước 4: Pull images và triển khai toàn bộ hệ thống (không build trên VPS)

Dùng **cùng tag phát hành mới** vừa đẩy lên GHCR ở Bước 3 (nếu VPS đã `git clone` trước khi gắn/push tag ở Bước 3, có thể thêm `--update` để fetch tag mới về `/opt/aquacare` ngay từ đầu):

```bash
sudo bash deploy/vps/scripts/deploy.sh --tag v0.3.0
```

Script tự động thực hiện:
1. Chạy `validate-env.sh --check-certs` trên giá trị thực tế sau khi Docker Compose phân tích (dừng ngay và in tên biến nếu thiếu/sai, còn mật khẩu mặc định kể cả có inline comment, hoặc sai role DB `svc_*`).
2. Đồng bộ đúng **cùng một Git revision** cho cấu hình Compose/Kong/Mosquitto, SQL bootstrap (`aquacare-postgres`), SQL Flyway và toàn bộ Docker images (đối chiếu cả Git ref lẫn đủ 10/10 label OCI `org.opencontainers.image.revision` khi `DB_MODE=vps`, hoặc 9/9 khi `DB_MODE=external`, không build trên VPS).
3. Đảm bảo `aquacare-postgres` (mạng nội bộ, không mở `5432`) ở trạng thái `healthy`.
4. Chạy `migrate.sh --validate-only` (read-only) trên SQL của revision đích để **chặn rollback nếu schema CSDL không tương thích**, rồi mới chuyển revision và chạy Flyway migration qua container tạm `flyway/flyway:10 --rm` bằng `/etc/aquacare/migration.env`.
5. Khởi chạy toàn bộ stack với `up -d --no-build` (Container `web` tự tiêm `https://api.<domain>` vào `/env-config.js`).
6. Chờ toàn bộ container chuyển sang `(healthy)`, kiểm chứng không container microservice nào giữ `FLYWAY_USER`/`FLYWAY_PASSWORD` hay sai `DB_USER`, và **chỉ sau khi thành công mới lưu `IMAGE_TAG` mới vào `/etc/aquacare/vps.env`**.

### Bước 5: Cập nhật phiên bản mới hoặc Rollback đồng bộ revision

```bash
cd /opt/aquacare
# Fetch Git mới nhất và đồng bộ cấu hình + SQL + image đúng phiên bản v0.3.1
sudo bash deploy/vps/scripts/deploy.sh --update --tag v0.3.1

# Rollback đồng bộ cấu hình, SQL và image về commit/tag trước đó (không dùng --skip-migrate để giữ bước chặn rollback khi schema không tương thích)
sudo bash deploy/vps/scripts/deploy.sh --tag sha-<7-ky-tu-cu>
```

> **Điều kiện & giới hạn khi rollback về bản cũ còn bind-mount `db/init` (với `DB_MODE=vps`):**
>
> - Từ revision chuyển sang image `aquacare-postgres` đóng gói sẵn, thư mục `db/init/` có thêm/cập nhật các tệp build image (`Dockerfile`, `.dockerignore`, `.gitattributes`).
> - Khi rollback từ bản mới về một revision cũ **còn bind-mount host `./db/init:/docker-entrypoint-initdb.d:ro,z`** (dùng `pgvector/pgvector:pg15`, ví dụ `sha-334cde9` trở về trước):
>   - **Khi `aquacare-postgres` đang chạy** (trạng thái rollback thông thường trên VPS): Bước 5 không khởi động lại container DB từ thư mục host, nên lệnh `deploy.sh --tag sha-<7-ky-tu-cu>` đi tiếp bình thường qua bước Flyway `--validate-only`, chuyển Git và dựng lại stack.
>   - **Khi `aquacare-postgres` đang dừng:** Bước 5 sẽ chủ động dừng trước bước khởi động PostgreSQL và Flyway kể cả khi repo sạch và hai tệp khởi tạo (`01-init-schemas-roles.sh`, `sql/init-schemas-roles.sql`) không đổi, vì `deploy.sh` dùng `diff -rq` so toàn bộ thư mục `db/init/` (gồm cả `Dockerfile`, `.dockerignore`, `.gitattributes`) nhằm giữ nguyên kiểm tra ngăn mọi tệp/SQL ngoài Git lọt vào `/docker-entrypoint-initdb.d`.
>
> **Cách khôi phục an toàn (giữ nguyên kiểm tra ngăn SQL ngoài Git):**
>
> 1. **Trường hợp volume `postgres-data` đã có dữ liệu nhưng container `aquacare-postgres` đang dừng:**
>    - Kiểm tra `git status --ignored -- db/init` phải trống (không có tệp ngoài Git/bị ignore).
>    - Bật lại `aquacare-postgres` trước (không bind-mount `db/init` từ host và không chạy lại init SQL trên volume đã khởi tạo) rồi đợi trạng thái `healthy`:
>      ```bash
>      # Nếu container chỉ đang stopped:
>      sudo docker start aquacare-postgres
>
>      # Nếu container đã bị xóa nhưng còn volume postgres-data (chạy từ revision hiện tại):
>      sudo docker compose --env-file /etc/aquacare/vps.env \
>        -f docker-compose.yml -f docker-compose.vps.yml \
>        --profile local-db up -d --no-build postgres
>
>      docker inspect -f '{{.State.Health.Status}}' aquacare-postgres
>      ```
>    - Sau khi `aquacare-postgres` ở trạng thái `healthy`, chạy lại lệnh rollback `sudo bash deploy/vps/scripts/deploy.sh --tag sha-<7-ky-tu-cu>` (không dùng `--skip-migrate`).
> 2. **Trường hợp khởi tạo từ đầu trên volume `postgres-data` mới với revision cũ còn bind-mount `db/init`:**
>    - Đảm bảo repo sạch và `git status --ignored -- db/init` trống.
>    - Chuyển working tree về đúng revision cũ trước để `db/init/` trên host khớp hoàn toàn với revision đích rồi kiểm tra lại trước khi triển khai:
>      ```bash
>      git checkout --detach <commit-cu>
>      git status --ignored -- db/init
>      sudo bash deploy/vps/scripts/deploy.sh --tag sha-<7-ky-tu-cu>
>      ```

---

## 6. Checklist Kiểm Thử Nghiệm Thu (Đủ 5 Acceptance Criteria)

### AC 1 — Mở web bằng tên miền từ mạng 4G, đăng nhập được, không cảnh báo chứng chỉ
1. Tắt Wi-Fi trên điện thoại, bật **4G/5G** và mở `https://app.<domain>`.
2. Kiểm tra ổ khóa HTTPS hợp lệ (Issuer: Let's Encrypt), không có cảnh báo trình duyệt.
3. Đăng ký tài khoản mới hoặc đăng nhập (yêu cầu đi tới `https://api.<domain>/api/v1/auth/...`), xác nhận vào được trang chủ và tải lại trang ở đường dẫn sâu (vd `/farmer/ponds`) không bị 404.

### AC 2 — Bộ giả lập ở mạng ngoài gửi số đo qua cổng 8883, số đo hiện trên web
1. Lấy mật khẩu MAC đã sinh trên VPS:
   ```bash
   sudo grep '^MQTT_NODE_ACCOUNTS=' /etc/aquacare/vps.env
   ```
2. Trên web (`https://app.<domain>`), tạo ao và gắn MAC `A1B2C3D4E5F6` (nhớ dùng đúng MAC đã có trong `provisioned_mac_projection` / `MQTT_NODE_ACCOUNTS`).
3. Từ máy cá nhân (mạng ngoài VPS), chạy bộ giả lập qua TLS cổng `8883`:
   ```bash
   cd tools/node-simulator
   pip install -r requirements.txt
   export MQTT_PASSWORD="<mật_khẩu_MAC_lấy_ở_bước_1>"
   python simulator.py --mac A1B2C3D4E5F6 --host mqtt.<domain> --port 8883 --tls
   ```
4. **Xác nhận hiển thị pH trên trang ao:** kiểm tra log `simulator.py` hiển thị `Đã kết nối MQTTS (TLS) mqtt.<domain>:8883`; đồng thời mở trang ao trên web (`https://app.<domain>/farmer/ponds`), xác nhận bo chuyển trạng thái `Online` và thẻ **pH** (`PhCard`) cập nhật giá trị live (giao diện `Ponds.tsx` và `telemetry.ts` hiện mới hiển thị kênh `PH`).
5. **Xác nhận đủ 4 kênh qua WSS** bằng cách mở **DevTools → Network → WS**, chọn kết nối `wss://api.<domain>/ws/v1/ponds/<pondId>/live` và đối chiếu `seq`, `readings` trong frame `telemetry` với dòng `Giả lập seq=...` của `simulator.py`. Khi cả bốn kênh được bật, `readings` gồm `PH`, `TDS`, `TEMP` và `LEVEL`.

### AC 3 — Khởi động lại VPS, hệ thống tự chạy lại không cần thao tác
```bash
sudo reboot
```
Đợi 1–2 phút **không SSH vào thao tác gì**, sau đó:
- Mở lại `https://app.<domain>` từ mạng 4G và đăng nhập lại.
- Chạy `simulator.py` gửi 1 bản tin qua `mqtt.<domain>:8883` và kiểm tra số đo lên web.
- (Kiểm tra lại trên VPS) `docker compose --env-file /etc/aquacare/vps.env -f docker-compose.yml -f docker-compose.vps.yml --profile local-db ps` hiển thị tất cả container `Up (healthy)`.

### AC 4 — Chạy thử gia hạn, Kong và Mosquitto dùng chứng chỉ mới
```bash
# 1. Ghi lại serial chứng chỉ TRƯỚC khi gia hạn
echo | openssl s_client -connect app.<domain>:443 -servername app.<domain> 2>/dev/null | openssl x509 -noout -serial -dates
echo | openssl s_client -connect api.<domain>:443 -servername api.<domain> 2>/dev/null | openssl x509 -noout -serial -dates
echo | openssl s_client -connect mqtt.<domain>:8883 -servername mqtt.<domain> 2>/dev/null | openssl x509 -noout -serial -dates

# 2. Chạy thử gia hạn (chỉ chạy 1 lần để tránh đụng rate-limit 5 bản trùng/tuần của Let's Encrypt)
sudo certbot renew --force-renewal

# 3. Kiểm tra lại serial SAU khi gia hạn -> cả Kong (443) và Mosquitto (8883) đều đổi sang serial mới
echo | openssl s_client -connect app.<domain>:443 -servername app.<domain> 2>/dev/null | openssl x509 -noout -serial -dates
echo | openssl s_client -connect api.<domain>:443 -servername api.<domain> 2>/dev/null | openssl x509 -noout -serial -dates
echo | openssl s_client -connect mqtt.<domain>:8883 -servername mqtt.<domain> 2>/dev/null | openssl x509 -noout -serial -dates
```

### AC 5 — Các trường hợp lỗi bắt buộc

1. **Quét cổng từ mạng ngoài không thấy `1883`, `5432`, `5672`, `15672` (và các cổng microservice):**
   ```bash
   nmap -Pn -p 22,80,443,1883,5432,5672,8000,8081-8087,8883,15672 <IP_VPS>
   # Kỳ vọng: chỉ 22 (hoặc cổng SSH), 80, 443, 8883 ở trạng thái open;
   # 1883, 5432, 5672, 15672, 8000, 8081-8087 đều filtered hoặc closed.
   ```
   Kiểm tra ngay trên VPS:
   ```bash
   sudo ss -tulpn | grep -E 'LISTEN'
   ```

2. **Client kiểm bằng CA khác không kết nối được MQTT:**
   ```bash
   openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj "/CN=Fake-CA" \
     -keyout /tmp/fake-ca.key -out /tmp/fake-ca.crt
   python tools/node-simulator/simulator.py \
     --mac A1B2C3D4E5F6 --host mqtt.<domain> --port 8883 --tls \
     --ca-cert /tmp/fake-ca.crt --password "<mat_khau_MAC>" --count 1
   # Kỳ vọng: báo lỗi xác minh chứng chỉ TLS (CERTIFICATE_VERIFY_FAILED) và thoát mã 3
   rm -f /tmp/fake-ca.key /tmp/fake-ca.crt
   ```

3. **Trang ở tên miền khác gọi API bị CORS chặn & WebSocket bị từ chối:**
   ```bash
   # Preflight & GET từ tên miền lạ -> KHÔNG được trả Access-Control-Allow-Origin: https://evil.example
   curl -i -X OPTIONS \
     -H "Origin: https://evil.example" \
     -H "Access-Control-Request-Method: GET" \
     "https://api.<domain>/api/v1/packages"

   curl -i -H "Origin: https://evil.example" "https://api.<domain>/api/v1/packages"

   # So sánh với đúng tên miền web -> PHẢI trả Access-Control-Allow-Origin: https://app.<domain>
   curl -i -H "Origin: https://app.<domain>" "https://api.<domain>/api/v1/packages"

   # WebSocket từ tên miền lạ -> trả 403 Forbidden
   curl -i -N \
     -H "Connection: Upgrade" -H "Upgrade: websocket" \
     -H "Sec-WebSocket-Version: 13" -H "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==" \
     -H "Origin: https://evil.example" \
     "https://api.<domain>/ws/v1/ponds/00000000-0000-0000-0000-000000000000/live"
   ```

4. **Thiếu biến môi trường hoặc còn mật khẩu mặc định thì script dừng và báo tên biến:**
   ```bash
   # Thử bằng bản copy tạm (không sửa file thật)
   sudo cp /etc/aquacare/vps.env /tmp/test-bad.env
   sudo sed -i 's/^MQTT_PASSWORD=.*/MQTT_PASSWORD=change_me_mqtt_password/' /tmp/test-bad.env
   sudo sed -i '/^RABBITMQ_DEFAULT_PASS=/d' /tmp/test-bad.env
   sudo ./deploy/vps/scripts/validate-env.sh --env-file /tmp/test-bad.env --skip-file-checks
   # Kỳ vọng: thoát mã 1 và in rõ:
   #   ERROR [RABBITMQ_DEFAULT_PASS]: thiếu biến môi trường bắt buộc...
   #   ERROR [MQTT_PASSWORD]: còn mật khẩu mặc định/placeholder...
   sudo rm -f /tmp/test-bad.env
   ```

5. **Container service không giữ tài khoản migration:**
   ```bash
   for c in aquacare-svc-identity aquacare-svc-pond-config aquacare-svc-iot-device \
            aquacare-svc-commerce-ops aquacare-svc-notification \
            aquacare-svc-feeding-vision aquacare-svc-ai-rag; do
     echo "=== $c ==="
     docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$c" | grep -E '^FLYWAY' || echo "(không có biến FLYWAY)"
   done
   # Kỳ vọng: chỉ thấy FLYWAY_ENABLED=false và FLYWAY_HISTORY_SCHEMA=flyway_admin;
   # tuyệt đối KHÔNG có FLYWAY_USER, FLYWAY_PASSWORD, FLYWAY_URL.
   ```
