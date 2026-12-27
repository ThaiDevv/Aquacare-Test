# AquaCare Python AI Microservices Scaffold (`OOP-5` / `[S1-06]`)

Khuôn FastAPI (Python 3.11, Uvicorn, `asyncpg`, `httpx`, `ruff`) thống nhất nền tảng với 5 dịch vụ Java (`OOP-4`), tích hợp sẵn với Kong (`OOP-1`) và CSDL 7 schema / 7 role DML-only (`OOP-3`):

| Service | Port (`Kong` / loopback) | DB Schema | Runtime DB Role (`OOP-3`) | `search_path` | SRS B.5.2 |
|---|---|---|---|---|---|
| `svc-feeding-vision` | `8084` | `feeding_vision_schema` | `svc_feeding_vision` | Mặc định theo role DB (`DB_SEARCH_PATH` tùy chọn) | B.5.2 (4) |
| `svc-ai-rag` | `8085` | `ai_rag_schema` | `svc_ai_rag` | Mặc định theo role DB (`DB_SEARCH_PATH` tùy chọn, gồm `pgvector`) | B.5.2 (5) |

Các thành phần nền giống hệt bên Java (`OOP-4`):
- **Health probes:**
  - `GET /health/live` → luôn trả `200 {"status":"UP"}` khi tiến trình còn sống (kể cả khi mất DB).
  - `GET /health/ready` → kiểm tra `SELECT 1` trên pool `asyncpg` bằng role DML-only riêng của schema mình; trả `200 {"status":"UP"}` khi DB sẵn sàng và `503 {"status":"DOWN"}` kèm log JSON `level=ERROR` rõ ràng (có `correlationId`, không lộ mật khẩu) khi DB không kết nối được.
- **Quy ước `X-Correlation-ID` (`app/core/correlation.py`):**
  - Middleware ASGI `CorrelationIdMiddleware`: dùng lại header `X-Correlation-ID` hợp lệ nếu có, tự sinh UUID v4 nếu thiếu/không hợp lệ, gắn vào `ContextVar`, trả lại trong mọi response header (kể cả `503`), và ghi log JSON (`@timestamp`, `level`, `logger_name`, `service`, `correlationId`, `message`) cho mỗi request.
  - Chuyển tiếp khi gọi dịch vụ khác hoặc phát sự kiện: `inject_correlation_headers(...)`, `create_traced_http_client(...)` (`httpx.AsyncClient` tự gắn `X-Correlation-ID`), và `build_event_envelope(...)` (đúng chuẩn `EventEnvelope` của `contracts/asyncapi.yaml`).
- **Phân quyền dùng chung (`OOP-27` / `app/core/security.py`):** Cả 2 dịch vụ Python tự xác minh chữ ký/hạn RS256 JWT (`PyJWT` + `cryptography`, hỗ trợ `JWT_PUBLIC_KEY` / `JWT_PUBLIC_KEY_LOCATION` / `JWT_JWK_SET_URI` + `JWT_ISSUER`), kiểm tra 6 vai trò (`require_roles`, `AuthEnforcementMiddleware`) và kiểm quyền chủ ao (`PondOwnershipVerifier`, `require_pond_owner`, gọi `POND_CONFIG_BASE_URL` fail-closed, chuyển tiếp `X-Correlation-ID`). Các đường dẫn `/health/live` và `/health/ready` giữ công khai cho healthcheck.
- **Dockerfile multi-stage (`python:3.11-slim`):**
  - Cố định phiên bản thư viện trong `requirements.txt` (`==`), build context khép kín trong từng thư mục dịch vụ (khớp trực tiếp với CI `OOP-2`).
  - Chạy bằng user non-root `uid=10001` (`aquacare`), có `HEALTHCHECK` gọi `/health/ready`.

---

## 1. Kiểm tra lint bằng `ruff`

```bash
# Cài ruff cố định phiên bản (requirements-dev.txt) hoặc chạy qua Docker
docker run --rm -v "${PWD}/services:/workspace" -w /workspace \
  ghcr.io/astral-sh/ruff:0.11.8 check --no-cache svc-feeding-vision svc-ai-rag

docker run --rm -v "${PWD}/services:/workspace" -w /workspace \
  ghcr.io/astral-sh/ruff:0.11.8 format --check --no-cache svc-feeding-vision svc-ai-rag
```

---

## 2. Chạy 2 container trong Docker Compose

File `docker-compose.yml` ở thư mục gốc đã `include` `services/docker-compose.python.yml`.

```bash
cp .env.example .env
# Điền thông số PostgreSQL (Supabase hoặc container postgres OOP-3 trên mạng aquacare-net)
docker compose up -d --build
docker compose ps
```

Các cổng `8084`, `8085` chỉ mở trên `127.0.0.1` (loopback) để kiểm thử cục bộ; Kong truy cập nội bộ qua `http://svc-feeding-vision:8084` và `http://svc-ai-rag:8085` trên `aquacare-net`.

---

## 3. Kiểm tra nhanh tiêu chí nghiệm thu

```bash
# 1. Health live & ready
curl -i http://127.0.0.1:8084/health/live
curl -i http://127.0.0.1:8084/health/ready
curl -i http://127.0.0.1:8085/health/live
curl -i http://127.0.0.1:8085/health/ready

# 2. X-Correlation-ID: gửi abc123 -> trả đúng abc123; không gửi -> tự sinh UUID
curl -i -H "X-Correlation-ID: abc123" http://127.0.0.1:8084/health/ready
curl -i http://127.0.0.1:8085/health/live

# 3. Kiểm tra non-root user và log JSON có correlationId
docker exec aquacare-svc-feeding-vision id
docker exec aquacare-svc-ai-rag id
docker logs --tail 20 aquacare-svc-feeding-vision
```
