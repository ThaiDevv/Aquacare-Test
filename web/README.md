# AquaCare — Web Frontend

Nền tảng IoT và Thị giác máy tính hỗ trợ giám sát, cho ăn thích ứng và quản lý thiết bị trong nuôi trồng thủy sản.

## 1. Công nghệ sử dụng

- React 18.3.1
- TypeScript 5.7.3 (strict mode)
- Vite 6
- React Router 7
- OpenAPI Generator CLI 2.44.1
- OpenAPI Generator 7.14.0 (typescript-fetch)
- CSS thuần, hỗ trợ responsive
- Kong API Gateway

## 2. Yêu cầu môi trường

- Node.js và npm tương thích với các dependencies trong package.json.
- Java để chạy OpenAPI Generator.
- Kong API Gateway để kiểm thử kết nối backend.

Môi trường phát triển đã sử dụng: Node.js 24, npm 11 và Java 24.

## 3. Cài đặt và khởi động

Thực hiện tại thư mục `web/`.

```powershell
npm ci
Copy-Item .env.example .env.local
npm run gen:api
npm run dev
```

Truy cập http://localhost:5173.

## 4. Cấu hình môi trường

File `.env.local`:

```dotenv
VITE_KONG_BASE_URL=http://localhost:8000
```

Mọi kết nối REST API và WebSocket phải sử dụng địa chỉ Kong được khai báo qua biến môi trường, không gọi trực tiếp cổng của microservices.

- REST Base Path: `/api/v1`
- WebSocket: `/ws/v1/ponds/{pondId}/live`

Nếu thiếu hoặc sai cấu hình Kong, ứng dụng hiển thị thông báo lỗi khi khởi động.

Không commit `.env.local` lên repository.

## 5. Các cổng chức năng

| Route | Cổng |
|---|---|
| /farmer | Người nuôi |
| /admin | Quản trị |
| /warehouse | Kho |
| /installation | KTV lắp đặt |
| /maintenance | KTV bảo trì |
| /support | CSKH |

Route `/` chuyển hướng về `/farmer`.

Các đường dẫn không tồn tại hiển thị trang 404.

## 6. Cấu trúc mã nguồn

```text
web/
├── src/
│   ├── api/
│   │   ├── generated/
│   │   ├── client.ts
│   │   └── gateway.ts
│   ├── components/
│   ├── config/
│   ├── layouts/
│   ├── pages/
│   ├── routes/
│   ├── styles/
│   ├── App.tsx
│   └── main.tsx
├── .env.example
├── openapitools.json
├── package.json
└── package-lock.json
```

## 7. API Client và Contract-First

Hợp đồng REST API được định nghĩa tại `contracts/openapi.yaml`.

Khi hợp đồng thay đổi, chạy:

```powershell
npm run gen:api
npm run typecheck
npm run build
```

Không sửa thủ công các file trong `src/api/generated/`.

REST API Client được khởi tạo tập trung tại `src/api/client.ts`.

Các module frontend sử dụng client tương ứng:

```typescript
import { api } from '../api/client';

const ponds = await api.pondConfig.getPonds();
```

Đường dẫn import cần điều chỉnh theo vị trí file sử dụng.

Module `src/api/gateway.ts` cung cấp các hàm xây dựng URL REST và WebSocket từ cấu hình Kong.

## 8. Kiểm tra chất lượng

```powershell
npm run typecheck
npm run build
npm run lint
npm audit
npm audit --omit=dev
```

## 9. Kết quả kiểm thử OOP-8

- Khởi động ứng dụng thành công.
- Hiển thị 6 cổng chức năng.
- TypeScript strict, typecheck và production build thành công.
- ESLint không báo lỗi.
- Responsive tại 400px, kiểm tra không cuộn ngang trên trang KTV lắp đặt.
- Menu điều hướng mobile hoạt động.
- Route không tồn tại hiển thị trang 404.
- Thiếu biến môi trường Kong hiển thị lỗi rõ ràng.
- Sinh thành công API Client từ hợp đồng OpenAPI.
- REST Client gửi request qua Kong Gateway.
- Contract-First: thay đổi kiểu PondCreate.pondName từ string sang integer, sinh lại client và xác nhận build báo lỗi TS2322. Sau khi khôi phục hợp đồng, build thành công.
- npm audit ghi nhận 0 vulnerabilities tại thời điểm kiểm thử.

Kiểm thử Gateway nhận HTTP 503 từ Kong do dịch vụ đích chưa sẵn sàng. Kết quả này xác nhận request đi qua Gateway, không phải kiểm thử thành công nghiệp vụ backend.

## 10. Phạm vi Sprint 1

OOP-8 xây dựng nền tảng frontend dùng chung cho các sprint tiếp theo.

Đăng nhập, phân quyền và nội dung nghiệp vụ chi tiết của từng cổng chưa thuộc phạm vi nhiệm vụ này.

## 11. OOP-9 • Thẻ pH trên trang ao

### Kết nối qua Kong

Ở thư mục `web`, chạy `npm ci` khi chưa cài phụ thuộc. Đặt `VITE_KONG_BASE_URL` bằng địa chỉ gốc của Kong trong `.env.local` hoặc PowerShell rồi chạy `npm run dev`. Dùng HTTPS ngoài môi trường cục bộ.

Mở `/farmer/ponds` hoặc `/farmer/ponds/<UUID>`. Nhập UUID và token rồi chọn **Kết nối với ao**. Bản dev có hai nút điền nhanh theo ánh xạ mặc định trong `svc-iot-device/application.yml`. Chỉ ao có thiết bị đang phát mới hiện mẫu.

| Ao | MAC | UUID |
| --- | --- | --- |
| 01 | `A1B2C3D4E5F6` | `11111111-1111-4111-8111-111111111111` |
| 02 | `B1B2C3D4E5F6` | `22222222-2222-4222-8222-222222222222` |

Trình duyệt mở `/ws/v1/ponds/{pondId}/live` qua `buildWebSocketUrl`. Sau mỗi lần mở, bản tin đầu tiên là `{"type":"auth","token":"<token>"}`. OOP-7 ở Sprint 1 mới kiểm tra token là chuỗi có nội dung trong 10 giây đầu, chưa xác minh chữ ký JWT hoặc quyền trên ao. Chỉ dùng dữ liệu giả và token thử như `demo-oop9` trong môi trường cục bộ. Form giữ token trong bộ nhớ. Không đưa token thật vào URL, mã nguồn hay biến VITE.

Ví dụ bản tin WebSocket theo `TelemetryIngestor.livePayload` của OOP-7.

```json
{"type":"telemetry","pondId":"11111111-1111-4111-8111-111111111111","deviceMac":"A1B2C3D4E5F6","seq":42,"recordedAt":"2026-12-19T16:00:00Z","readings":{"PH":7.42,"TEMP":28}}
```

- Thẻ lấy giờ từ `recordedAt` theo GMT+7, hiển thị pH với hai chữ số thập phân. Thẻ bỏ qua ao khác, bản ghi bù, mẫu cũ hơn và bản tin không có pH hay lỗi pH.
- Nếu có `faults.PH` khác rỗng, thẻ ưu tiên mã lỗi dù số đo hợp lệ. Nếu `readings.PH` ngoài 0–14 hoặc sai kiểu, thẻ báo lỗi và ẩn số, dấu chỉ mức. OOP-7 loại giá trị MQTT sai kiểu trước khi phát WebSocket. Dùng mock để gửi chuỗi trực tiếp tới giao diện.
- Khi socket mở, thẻ chờ mẫu pH đầu tiên vì OOP-7 chưa gửi xác nhận auth. OOP-6 mặc định gửi mỗi 5 giây. Sau 12 giây thiếu pH, thẻ báo **Chưa có mẫu mới**, ẩn số và tiếp tục lắng nghe. Thời gian giữ lại là lúc đo mẫu hợp lệ gần nhất.
- Khi socket đóng hoặc gặp lỗi, thẻ báo **Mất kết nối** rồi thử lại sau 0,5 / 1 / 2 / 4 giây, tối đa 4 giây mỗi lần. Giới hạn chờ mở socket là 4,5 giây. Mã 1007, 1008, 4401 hoặc 4403 yêu cầu kiểm tra ao hay token. Để thử khôi phục, dừng rồi khởi động lại `svc-iot-device` trong môi trường demo, giữ nguyên tab.
- OOP-7 chưa có heartbeat ở tầng ứng dụng trên WebSocket. Mốc 5 giây áp dụng cho ca dừng dịch vụ làm đóng kết nối. Mạng im lặng mà socket vẫn mở cần thêm tín hiệu từ server để phát hiện chắc chắn trong 5 giây.

### Chạy độc lập bằng WebSocket giả

Từ `web`, chạy `npm run dev:mock`. Mở URL **Ao mô phỏng** do terminal in ra. Vite và WebSocket giả chạy trên loopback, dùng cùng hook và định dạng bản tin với chế độ Kong. Chế độ này phát mỗi giây và đặt biến môi trường riêng cho tiến trình.

Nhập từng lệnh vào terminal đang chạy mock rồi nhấn Enter.

| Lệnh | Hiệu ứng |
| --- | --- |
| `8.25`, `0`, `14` | Phát ngay giá trị mới và giữ mức này mỗi giây |
| `-1`, `15`, `abc` | Lỗi pH, bỏ số và dấu chỉ mức |
| `fault` | Gửi `faults.PH = PROBE_FAULT` cùng pH 7.42 |
| `off` | Đóng socket và từ chối kết nối lại |
| `silent` | Giữ socket mở và dừng phát, mock báo mất kết nối sau 4,5 giây |
| `on` | Phát lại trạng thái trước đó, kể cả lỗi |
| `auto` | Bật lại mô phỏng, xóa lỗi và tự thay đổi pH |

Dùng Ctrl+C để thoát. Để thử ngắt kết nối mà vẫn giữ Vite, dùng `off`.
