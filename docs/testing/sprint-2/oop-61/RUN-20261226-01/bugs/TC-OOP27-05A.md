# TC-OOP27-05A · Chủ ao nhận HTTP 404 khi đọc telemetry REST

- Task kiểm chứng OOP-61, task nguồn OOP-27.
- Build `ac557bac3e36b2b7724b5deb1b6dfb44fa96d7f5647cfb91e86fc295c43b17d1`, PR #39.
- Môi trường LOCAL. Kong `127.0.0.1:8000`, dữ liệu và JWT RS256 dành riêng cho QA.

## Tái hiện

1. Nạp mẫu pH cho Ao QA 01 (`11111111-1111-4111-8111-111111111111`) và chuẩn bị JWT của tài khoản CUSTOMER sở hữu ao.
2. Trong Bruno, gửi `TC-OOP27-05A pond` để xác nhận token và hồ sơ. Phản hồi là HTTP 200 cho Ao QA 01.
3. Gửi `TC-OOP27-05A telemetry` hai lần với cùng JWT. Kiểm tra mã HTTP và JSON.

## Kết quả

- Mong đợi theo OOP-61 và OpenAPI `GET /ponds/{pondId}/telemetry`. HTTP 200 với dữ liệu telemetry của ao.
- Thực tế. Cả hai lần trả HTTP 404 Not Found với đường dẫn telemetry trong JSON, không trả mẫu.
- Telemetry trực tiếp vẫn đến trình duyệt trong 08A. Trong 05B, CUSTOMER sở hữu ao khác bị chặn với HTTP 403. Cần bổ sung hoặc xác nhận mốc triển khai handler REST trước khi quy nguyên nhân cho lớp phân quyền.

## Bằng chứng

- [Hồ sơ ao trả 200](../TC-OOP27-05A/01-owner-pond.png)
- [Telemetry trả 404 lần đầu](../TC-OOP27-05A/02-owner-telemetry.png)
- [Telemetry trả 404 khi thử lại](../TC-OOP27-05A/03-owner-telemetry-retry.png)
- [WebSocket nhận mẫu pH](../TC-OOP27-08A/02-live-ph.png)
