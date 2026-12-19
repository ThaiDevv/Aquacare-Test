# Kiểm thử thủ công OOP-19

Kiểm chứng OOP-5 trên nhánh PR [ngnsusinn/aquacare-oosd#16](https://github.com/ngnsusinn/aquacare-oosd/pull/16). Đối chiếu SHA với cột `Build_Commit` trong [hồ sơ OOP-19](../../../docs/testing/sprint-1/oop-19/). Trần Văn Thái tự thao tác kiểm thử thủ công từng bước trong cửa sổ terminal riêng của từng ca (không dùng script kiểm thử), đọc kết quả rồi lưu ảnh đã cắt và log trước khi chuyển bước.

## Chuẩn bị

- Checkout SHA của PR vào một bản sao cô lập. Dùng Fedora, Docker Engine, Compose, `curl` và image `ghcr.io/astral-sh/ruff:0.11.8`.
- Dùng `ss -ltnp` và `docker ps -a` để kiểm tra 8000, 8443, 8883, 8081–8087 và tên container. PostgreSQL dùng cổng nội bộ 5432 trên mạng Compose.
- Chạy các lệnh Compose với project `aquacare-qa` và profile `local-db`. Giữ checkout chưa có `.env` đến bước kiểm tra cấu hình thiếu trong TC-OOP5-05. Sau đó sao chép `.env.example` và dùng mật khẩu mẫu dành riêng cho môi trường cục bộ.
- Mã TC-OOP5-03 được tách thành ba ca. TC-OOP5-06 tách theo dịch vụ. TC-OOP5-07 tách theo thời điểm DB bị dừng.

## TC-OOP5-01 · Ruff, phiên bản và tệp test

Gõ riêng hai lệnh sau rồi đổi đường dẫn thành `services/svc-ai-rag` và lặp lại. Cả bốn lệnh phải thoát với mã 0.

```sh
docker run --rm -v "$PWD:/work:ro,z" -w /work ghcr.io/astral-sh/ruff:0.11.8 check --no-cache services/svc-feeding-vision
docker run --rm -v "$PWD:/work:ro,z" -w /work ghcr.io/astral-sh/ruff:0.11.8 format --check --no-cache services/svc-feeding-vision
```

Tạo bản sao `services/svc-feeding-vision` bằng `mktemp -d`, thêm tệp `app/qa_lint.py` chỉ chứa `import os`, rồi gắn bản sao tại `/work` cho lệnh `ruff check --no-cache app`. Xác nhận lỗi F401 và mã thoát 1, sau đó xóa bản sao. Đọc hai tệp requirements của mỗi dịch vụ và kiểm tra FastAPI 0.115.12, Uvicorn 0.34.2, asyncpg 0.30.0, httpx 0.28.1 và Ruff 0.11.8 đều dùng `==`. Kiểm tra tệp test được Git theo dõi bằng lệnh sau. Kỳ vọng không có dòng khớp và `rg` thoát 1.

```sh
git ls-files | rg '(^|/)(tests?/|src/test/|test_[^/]+\.py$|[^/]+(_test\.py|Test\.java|\.(spec|test)\.[^.]+)$)'
```

## TC-OOP5-05 · Cấu hình và khởi động Compose

Gõ `docker compose -p aquacare-qa --profile local-db config -q` khi chưa có `.env`. Kỳ vọng lỗi phát sinh ngay và chỉ ra biến thiếu. Sao chép `.env.example` sang `.env`. Gõ lại lệnh cho từng biến sau với cú pháp `TÊN_BIẾN= docker compose -p aquacare-qa --profile local-db config -q`. Mỗi lần phải thoát khác 0 và nêu đúng tên biến.

| Nhóm | Biến |
|---|---|
| RabbitMQ | `RABBITMQ_DEFAULT_USER`, `RABBITMQ_DEFAULT_PASS` |
| Mosquitto | `MQTT_USERNAME`, `MQTT_PASSWORD` |
| PostgreSQL | `DB_HOST`, `POSTGRES_PASSWORD` |
| Role theo dịch vụ | `DB_PASSWORD_IDENTITY`, `DB_PASSWORD_POND_CONFIG`, `DB_PASSWORD_IOT_DEVICE`, `DB_PASSWORD_FEEDING_VISION`, `DB_PASSWORD_AI_RAG`, `DB_PASSWORD_COMMERCE_OPS`, `DB_PASSWORD_NOTIFICATION` |

Gõ `docker compose -p aquacare-qa --profile local-db up -d --build`. Kiểm tra trạng thái bằng `docker compose -p aquacare-qa --profile local-db ps -a`, đọc log hai dịch vụ Python và đối chiếu mật khẩu giả trong `.env`. Kiểm tra `git ls-files -- .env` không in đường dẫn và `git check-ignore .env` in `.env`.

## TC-OOP5-04 · Build độc lập và quyền container

```sh
docker build -t qa-oop19-feeding services/svc-feeding-vision
docker build -t qa-oop19-ai services/svc-ai-rag
```

Với mỗi image, dùng `docker run --rm --entrypoint sh IMAGE -c 'id; stat -c "%u:%g %a %n" /opt/venv /app/app; test ! -w /opt/venv && test ! -w /app/app'`. Kỳ vọng UID 10001, sở hữu tệp 0:0 và mã thoát 0. Với từng container Compose, kiểm tra tùy chọn bảo mật và cổng bằng `docker inspect --format '{{json .HostConfig.SecurityOpt}} {{json .HostConfig.PortBindings}}' CONTAINER`. Kỳ vọng `no-new-privileges:true`, loopback 8084 cho feeding-vision và loopback 8085 cho ai-rag.

## TC-OOP5-02 · Cấu trúc và Settings

Dùng `find` với `-mindepth 1 -maxdepth 1 -type d` trên thư mục `app` mỗi dịch vụ. Kiểm tra có `domain`, `application`, `infrastructure`, `api` và `core`. Mở Python REPL trong từng image bằng `docker run --rm -it --entrypoint python IMAGE`. Gõ `from app.main import app; print([r.path for r in app.app.routes])` và `from app.core.config import Settings; print(Settings.from_env().server_port)`. Kỳ vọng chỉ có route health và cổng tương ứng.

Trong REPL, đặt lần lượt `DB_SSLMODE=bad`, `SERVER_PORT=0`, `DB_PORT=65536`, cặp `DB_POOL_MIN_SIZE=5` và `DB_POOL_MAX_SIZE=1`, `DB_CONNECT_TIMEOUT=0`, `DB_QUERY_TIMEOUT=-1` qua `os.environ`. Sau mỗi nhóm, gọi `Settings.from_env()` và kiểm tra `ValueError` chỉ đúng trường. Xóa biến vừa đặt hoặc dùng REPL mới cho nhóm kế tiếp.

## TC-OOP5-03A–03C · Kiểm tra từng hàm trong Python REPL

- **03A**. Bọc một ASGI app thử trả 200 bằng `CorrelationIdMiddleware`. Gọi từng lần với scope HTTP chứa giá trị ID dài 1 và 128 ký tự, bị thiếu, là byte rỗng, dài 129 ký tự, có byte ngoài ASCII, hoặc CRLF giữa chuỗi. Xem `http.response.start`. ID hợp lệ phải giữ nguyên. ID sinh mới phải có `uuid.UUID(value).version == 4`. Thử thêm app ném `RuntimeError` với ID `qa-error` và đối chiếu 500, header và các trường log JSON theo kế hoạch.
- **03B**. Đặt `app.core.correlation._correlation_id_ctx` thành `qa-context`. Gọi `inject_correlation_headers({})`. Dùng `create_traced_http_client` với `httpx.MockTransport` trả lại header nhận được và thực hiện một GET bằng `asyncio`. Cả hai phải trả ID từ ContextVar. Gọi `build_event_envelope('ThresholdUpdated', {'pondId': 'qa-pond'})` và kiểm tra bốn trường bắt buộc của EventEnvelope. Thử riêng từng khóa dành riêng trong payload và quan sát `ValueError`. Reset ContextVar.
- **03C**. Gọi `_sanitize_error(RuntimeError('connection failed: QA_ONLY_DUMMY_SECRET\\nretry'), 'QA_ONLY_DUMMY_SECRET')`. Xem kết quả chứa `***` và nguyên nhân đã gộp thành một dòng.

## Các ca tích hợp còn lại

| Ca | Thao tác và kết quả cần đối chiếu |
|---|---|
| 06A, 06B | Trên 8084 và 8085, gọi riêng từng đường dẫn với `curl -i`. `/health/live` và `/health/ready` phải trả `200 {"status":"UP"}`. `/docs`, `/redoc` và `/openapi.json` phải trả 404. |
| 07A | Ghi ID và StartedAt của hai container. Dừng `postgres` bằng Compose của lượt chạy. Trên hai cổng, gửi ID riêng đến ready, quan sát 503 DOWN, header giữ ID, log ERROR không có mật khẩu. Live vẫn 200 UP. Start `postgres`, kiểm tra ready 200 UP và ID/StartedAt giữ nguyên. |
| 07B | Dừng `postgres` rồi dùng Compose `up -d --no-deps --force-recreate svc-feeding-vision svc-ai-rag`. Quan sát live 200 UP, ready 503 DOWN. Start `postgres` và kiểm tra ready 200 UP với cùng ID, StartedAt, RestartCount. |
| 08 | Trên mỗi cổng 8084 và 8085, gọi live với `abc123`, thiếu header, và 129 ký tự. Sau đó gõ riêng 20 lệnh `curl -i -H 'X-Correlation-ID: qa-kong-NN'` đến Kong ở cổng 8000. ID lẻ gọi `/api/v1/ponds/qa-pond/feeding/sessions`, ID chẵn gọi `/api/v1/ai/chat`. Sau mỗi lệnh, đối chiếu 404 FastAPI, header và dòng log service/correlationId. |
| 09 | Qua `docker compose -p aquacare-qa --profile local-db exec postgres psql -U postgres`, tạo bảng mẫu trong `feeding_vision_schema`, `ai_rag_schema` và `identity_schema`. Đăng nhập qua TCP bằng từng role, gõ `SELECT current_user;` và `SHOW search_path;`, rồi đọc từng bảng mẫu bằng `SELECT`. Role đọc được schema của mình và bị từ chối khi đọc schema còn lại. AI RAG có `ai_rag_schema, extensions` và `SELECT '[1,2]'::vector <-> '[1,2]'::vector;` trả 0. Xóa bảng mẫu bằng role quản trị khi xong. |
| 10 | Dùng một lệnh đo hiển thị mã HTTP và thời điểm của ready trên 8081–8087 mỗi giây. Từ terminal thứ hai, chạy Compose `up -d --no-deps --force-recreate svc-feeding-vision`. Ghi số lỗi của sáu cổng còn lại và số giây để 8084 trả 200 UP. Kỳ vọng 0 lỗi và thời gian phục hồi tối đa 30 giây. Ghi chế độ HYBRID. |

## Dọn môi trường

Khi đã xác nhận toàn bộ container và volume của project được tạo cho lượt này, gõ `docker compose -p aquacare-qa --profile local-db down -v`. Xóa riêng hai tag build thử và tệp `.env` đã tạo. Lưu bằng chứng cùng CSV riêng của lượt chạy.
