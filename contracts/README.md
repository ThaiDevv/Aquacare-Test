# Hợp đồng giao tiếp (Contract-First)

| File | Chuẩn | Nội dung |
|------|-------|----------|
| [`openapi.yaml`](./openapi.yaml) | OpenAPI 3.1 | REST Bắc – Nam: SPA → `api-gateway` (Kong) → 7 microservices. Trường `x-service` cho biết service nhận request. |
| [`asyncapi.yaml`](./asyncapi.yaml) | AsyncAPI 2.6 | Sự kiện miền trên RabbitMQ (exchange `aquacare.events`, routing key = tên channel) và các topic MQTT giữa `svc-iot-device` và bo mạch. |

Đây là **bản khung Sprint 1 (v0.1.0)**: đã có đủ đường dẫn, sự kiện và lược đồ chính để các thành viên làm song song, nhưng chi tiết từng trường sẽ còn được bổ sung trong các Sprint sau. Mọi thay đổi hợp đồng đi theo quy trình Change Request ở `docs/SRS.md` Phụ lục D.2.

## Kiểm tra hợp lệ

```bash
# OpenAPI (đang đạt: 0 lỗi, còn vài cảnh báo văn phong như thiếu license)
npx @redocly/cli@1.25.0 lint contracts/openapi.yaml

# AsyncAPI (đang đạt: parse thành công, 0 lỗi; còn cảnh báo thiếu messageId tùy chọn)
npx @asyncapi/cli validate contracts/asyncapi.yaml
```

## Ba quy tắc cần nhớ

1. Chỉ `svc-iot-device` được publish vào `aquacare/nodes/{mac}/commands` (ACL của Mosquitto).
2. Mọi lệnh máy cho ăn đều đi qua sự kiện `feeding.pulse.requested` và mang `commandId` để bo mạch chống lặp.
3. Consumer xử lý lũy đẳng theo `eventId`; sự kiện lỗi chuyển vào DLQ `<service>.<event>.dlq`.
