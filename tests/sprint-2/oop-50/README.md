# Kiểm thử thủ công OOP-50 — `svc-identity`: đăng nhập, JWT và 6 vai trò (OOP-26)

Hướng dẫn tái hiện thủ công 10 ca kiểm thử (`TC-OOP26-01` đến `TC-OOP26-10`) cho bản triển khai [PR #35](https://github.com/ngnsusinn/aquacare-oosd/pull/35) của `OOP-26` tại commit `b760fdd1f1b99b5517326fc80b01ff472777aef2bfb27ee94b8683c276290f0b`.

- Báo cáo tổng hợp: [REPORT.docx](../../../docs/testing/sprint-2/oop-50/REPORT.docx)
- Hồ sơ lượt chạy: [RUN-20261225-01](../../../docs/testing/sprint-2/oop-50/RUN-20261225-01/)

## 1. Chuẩn bị môi trường cô lập

1. Clone repo `ngnsusinn/aquacare-oosd` vào thư mục tạm ngoài repo kiểm thử và checkout đúng commit:

   ```bash
   SHA=b760fdd1f1b99b5517326fc80b01ff472777aef2bfb27ee94b8683c276290f0b
   git clone --no-checkout https://github.com/ngnsusinn/aquacare-oosd.git ~/.cache/aquacare-test/b760fdd1f1b9
   cd ~/.cache/aquacare-test/b760fdd1f1b9
   git fetch origin "$SHA" && git checkout --detach "$SHA"
   ```

2. Sinh cặp khóa RSA-2048 dành riêng cho kiểm thử (giữ ngoài Git):

   ```bash
   mkdir -p ~/.cache/aquacare-test/b760fdd1f1b9-qa-keys
   openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out ~/.cache/aquacare-test/b760fdd1f1b9-qa-keys/jwt-private.pem
   openssl rsa -pubout -in ~/.cache/aquacare-test/b760fdd1f1b9-qa-keys/jwt-private.pem -out ~/.cache/aquacare-test/b760fdd1f1b9-qa-keys/jwt-public.pem
   ```

3. Sao chép `.env.example` thành `.env`, điền mật khẩu giả lập, nạp `JWT_PRIVATE_KEY` / `JWT_PUBLIC_KEY` (dạng inline `\n`), đặt `SEED_USERS_ENABLED=true`, `SEED_USER_PASSWORD=<mật khẩu giả lập >= 8 ký tự>`, `AUDIT_CONSUMER_ENABLED=true`, `LOGIN_MAX_FAILED_ATTEMPTS=5`, `LOGIN_LOCKOUT_SECONDS=900`.
4. Dựng PostgreSQL 15 (`local-db`), RabbitMQ 3.13 và `svc-identity` trong project Compose riêng:

   ```bash
   docker compose -p aquacare-qa --profile local-db up -d --build postgres event-bus svc-identity
   curl -fsS http://127.0.0.1:8081/health/ready
   ```

   Mong đợi: `{"status":"UP"}` (HTTP 200).

## 2. Tóm tắt các bước thủ công theo ca

| Mã ca | Thao tác chính | Tiêu chí đạt |
|---|---|---|
| `TC-OOP26-01` | Gọi `POST /api/v1/auth/login` cho cả 6 tài khoản seed (`customer`, `admin`, `warehouse`, `delivery`, `maintenance`, `support@aquacare.local`), xác minh chữ ký RS256 bằng khóa công khai kiểm thử và đối chiếu claim với UUID DB. | Cả 6 trả 200; `role` khớp; chữ ký RS256 `Verified OK`; `sub` khớp DB; `token_type=ACCESS`; `exp - iat = 900`. |
| `TC-OOP26-02` | Gọi `GET /api/v1/auth/me` với access token 6 vai trò; gọi thiếu `Authorization`; gọi với JWT RS256 đã hết hạn (`exp < now`). | 6 vai trò trả 200 đúng `id`/`email`/`role`; thiếu token và token hết hạn trả 401 `UNAUTHORIZED`. |
| `TC-OOP26-03` | Đăng ký `tc03-hash@aquacare.test`, đăng nhập, truy vấn `identity_schema.users` và `identity_schema.refresh_tokens`. | `password_hash` bắt đầu bằng `$argon2id$`; `token_hash` khớp SHA-256 64 ký tự hex thường của refresh token; không lưu dạng rõ; `expires_at - created_at = 7 days` (604800s). |
| `TC-OOP26-04` | Đăng ký email mới `tc04-new@aquacare.test` (kiểm tra response/DB/JWT); gửi thêm `"role":"ADMIN"` cho `tc04-role@aquacare.test`; đăng ký lại `tc04-new@aquacare.test`. | Đăng ký hợp lệ trả 201 `CUSTOMER`; gửi `role` trả 422 `UNKNOWN_FIELD` và 0 bản ghi DB; trùng email trả 409 `EMAIL_ALREADY_EXISTS`. |
| `TC-OOP26-05` | Tạo 2 fixture `tc05-active` (`locked=false`) và `tc05-locked` (`locked=true`); thử sai mật khẩu trên `tc05-active` và đúng mật khẩu trên `tc05-locked`. | Tương ứng trả 401 `INVALID_CREDENTIALS` và 401 `ACCOUNT_LOCKED`; không cấp token; khớp schema `Error`. |
| `TC-OOP26-06` | Tạo `tc06-lockout@aquacare.test`, thử sai 5 lần liên tiếp; thử đúng mật khẩu khi đang khóa; cập nhật `locked_until = NOW() - INTERVAL '1 second'` trên fixture DB để mô phỏng hết khóa rồi đăng nhập lại. | Lần 1–4 trả 401; lần 5 trả 429 `TOO_MANY_ATTEMPTS` kèm `Retry-After` dương; đúng mật khẩu khi đang khóa vẫn 429; sau hết khóa trả 200. |
| `TC-OOP26-07` | Refresh `RT1` lấy `(AT2, RT2)`; dùng lại `RT1`; gọi `POST /api/v1/auth/logout` với `(AT2, RT2)`; refresh bằng `RT2`; tạo fixture refresh token hết hạn (`expires_at = NOW() - 1 minute`) và refresh. | Refresh hợp lệ trả 200 kèm cặp mới; dùng lại `RT1` trả 401; logout trả 204; refresh sau logout và bằng token hết hạn trả 401 `INVALID_TOKEN`. |
| `TC-OOP26-08` | Gọi `POST /api/v1/auth/step-up` cho `CUSTOMER` + `EMERGENCY_FEED` và `ADMIN` + `OTA_RELEASE`; thử sai mật khẩu; thử cặp sai vai trò/mục đích; dùng `stepUpToken` gọi `GET /api/v1/auth/me`. | Hợp lệ trả 200, `expiresInSeconds=120`, `token_type=STEP_UP`, `exp - iat = 120`; sai mật khẩu 401; sai cặp vai trò/mục đích 403; `/auth/me` bằng `stepUpToken` trả 401. |
| `TC-OOP26-09` | Tạo 1 lượt login đúng và 1 lượt sai kèm `X-Correlation-ID` riêng; kiểm tra `identity_schema.audit_logs`; kết nối DB bằng quyền `svc_identity` thử `UPDATE`, `DELETE`, `TRUNCATE`. | Có 2 dòng `LOGIN` khớp `correlation_id` và `detail`; cả 3 thao tác sửa/xóa bị từ chối (`permission denied`); 2 dòng mẫu nguyên vẹn. |
| `TC-OOP26-10` | Phát 2 lần cùng một sự kiện `SensitiveActionPerformed` hợp lệ (`eventType: "SensitiveActionPerformed"`) lên `aquacare.events` / `audit.sensitive-action.performed`; phát 1 bản tin lỗi; kiểm tra DB và `svc-identity.audit.sensitive-action.performed.dlq`. | Sự kiện hợp lệ gửi 2 lần chỉ tạo 1 dòng `audit_logs` theo `event_id`; bản tin lỗi vào DLQ và không thêm dòng audit. |

## 3. Dọn môi trường sau khi chạy

```bash
cd ~/.cache/aquacare-test/b760fdd1f1b9
docker compose -p aquacare-qa --profile local-db down -v
```
