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
- Java chỉ cần khi sinh lại API client bằng OpenAPI Generator.
- Kong API Gateway và các dịch vụ đang chạy. OOP-26 cung cấp đăng nhập, OOP-28 quản lý ao và MAC, OOP-29 cung cấp trạng thái thiết bị và luồng pH.

Môi trường phát triển đã sử dụng: Node.js 24, npm 11 và Java 24.

## 3. Cài đặt và khởi động

Thực hiện tại thư mục `web/`.

```powershell
npm ci
if (!(Test-Path .env.local)) { Copy-Item .env.example .env.local }
npm run dev
```

Mở đường dẫn Vite in ra trong terminal, thường là http://localhost:5173/login. Nếu đã cài thư viện và cấu hình Kong, chỉ cần chạy `npm run dev` trong `web/`.

## 4. Cấu hình môi trường

File `.env.local`:

```dotenv
VITE_KONG_BASE_URL=http://localhost:8000
```

Cổng `8000` là ví dụ cho Kong của dự án. Nếu bộ Docker cục bộ ánh xạ Kong ra cổng `18030`, có thể đặt biến trong cùng cửa sổ PowerShell trước khi chạy Vite:

```powershell
$env:VITE_KONG_BASE_URL = "http://127.0.0.1:18030"
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Chỉ đặt địa chỉ gốc của Kong, không thêm `/api/v1`. Khởi động lại Vite sau khi thay đổi cấu hình. Biến đã đặt trong PowerShell có ưu tiên cao hơn `.env.local`. Để dùng lại cấu hình trong file, chạy `Remove-Item Env:VITE_KONG_BASE_URL -ErrorAction SilentlyContinue` trước khi khởi động Vite.

Mọi kết nối REST API và WebSocket phải sử dụng địa chỉ Kong được khai báo qua biến môi trường, không gọi trực tiếp cổng của microservices.

- REST Base Path: `/api/v1`
- WebSocket: `/ws/v1/ponds/{pondId}/live`

Nếu thiếu URL hoặc URL sai định dạng, ứng dụng hiển thị lỗi khi khởi động. Nếu URL hợp lệ nhưng sai cổng hoặc dịch vụ chưa chạy, trang đăng nhập có thể mở được nhưng yêu cầu API sẽ thất bại.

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

Từ Sprint 2, `/` đưa người chưa đăng nhập đến `/login`, người đã đăng nhập đến cổng theo vai trò. Đăng ký người nuôi tại `/register`.

Sau khi đăng nhập, mở cổng của vai trò khác sẽ hiện cảnh báo quyền truy cập. Đường dẫn không tồn tại hiển thị trang 404.

### OOP-30 · Đăng nhập và quản lý ao (Sprint 2)

Phạm vi gồm UI-001 và UI-002 theo FR-AUTH-001 và FR-POND-001. Cổng quản trị và nhân sự chỉ hiển thị khung theo vai trò.

UI-001 dùng dịch vụ danh tính qua Kong. Trình duyệt giữ access token trong bộ nhớ và refresh token trong `sessionStorage` theo tab. Ứng dụng làm mới phiên trước khi access token hết hạn và khi tải lại trang. Nếu phiên hết hạn, người dùng được đưa về `/login`. Dịch vụ phía máy chủ phải kiểm tra vai trò và quyền sở hữu ao.

UI-002 dành cho người nuôi. Tại `/farmer`, chọn **Tạo ao**, nhập tên, mô hình nuôi và địa chỉ MAC của bo. Chọn một ao để sửa hồ sơ, gỡ hoặc gắn bo. Trên điện thoại có thể dùng **Chuyển nhanh**. Danh sách hiển thị **Chưa gắn bo** cho ao chưa có thiết bị và **Chưa rõ** khi chưa nhận được trạng thái hợp lệ.

Khi gỡ bo, web gửi MAC đã xác nhận qua `DELETE /ponds/{pondId}/mac/{expectedMac}`. Cần triển khai phiên bản `svc-pond-config` hỗ trợ endpoint này trước hoặc cùng lúc với web. Nếu liên kết thay đổi (409), web tải lại hồ sơ và yêu cầu xác nhận lại. Web không tự chuyển sang lệnh gỡ chỉ có mã ao.

Khi nhập MAC, dùng 12 ký tự hệ thập lục phân, có thể phân cách từng cặp bằng dấu hai chấm. Nếu trùng MAC, kiểm tra bo đã gắn ở ao khác chưa. Nếu MAC lạ, đối chiếu mã trên bo với danh mục thiết bị. Khi mất kết nối lúc lưu và chưa rõ kết quả, kết nối lại rồi tải lại danh sách trước khi thử lại.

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
│   ├── features/
│   │   ├── access/
│   │   └── pond/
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

Client dùng chung nằm ở `src/api/client.ts`. Với OOP-30, `src/features/access/session.ts` dùng trực tiếp `IdentityApi` và `PondConfigApi` được sinh từ hợp đồng OpenAPI 0.2.2. Module này quản lý token, gửi Bearer token cho yêu cầu cần xác thực và dùng chung một lần làm mới phiên khi nhiều yêu cầu cùng trả về 401. Khi gặp lỗi mạng hoặc 503, ứng dụng giữ refresh token để thử lại. Việc gia hạn phiên giữ nguyên các WebSocket đang mở. Khi kết nối lại, mỗi ao dùng access token mới nhất.

Ví dụ lấy danh sách ao sau khi đăng nhập, từ `src/features/access/Ponds.tsx`:

```typescript
import { listPonds } from './session';

const ponds = await listPonds();
```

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

Đăng nhập bằng tài khoản người nuôi, chọn ao đã gắn bo tại `/farmer` hoặc mở `/farmer/ponds/<UUID>`. Ứng dụng dùng token của phiên hiện tại. Danh sách ao và thẻ pH dùng chung một WebSocket cho mỗi ao đã gắn bo. Trạng thái Online/Offline lấy từ bản tin `device_status` của OOP-29.

Trình duyệt mở `/ws/v1/ponds/{pondId}/live` qua `buildWebSocketUrl`. Sau mỗi lần mở, bản tin đầu tiên là `{"type":"auth","token":"<token>"}`. Chỉ dùng tài khoản thử cục bộ cho đến khi dịch vụ WebSocket xác minh JWT và quyền trên ao. Không đưa token thật vào URL, mã nguồn hay biến VITE.

Ví dụ bản tin WebSocket theo `TelemetryIngestor.livePayload` của OOP-7.

```json
{"type":"telemetry","pondId":"11111111-1111-4111-8111-111111111111","deviceMac":"A1B2C3D4E5F6","seq":42,"recordedAt":"2026-12-19T16:00:00Z","readings":{"PH":7.42,"TEMP":28}}
```

- Thẻ lấy giờ từ `recordedAt` theo GMT+7, hiển thị pH với hai chữ số thập phân. Thẻ bỏ qua ao khác, bản ghi bù, mẫu cũ hơn và bản tin không có pH hay lỗi pH.
- Nếu có `faults.PH` khác rỗng, thẻ ưu tiên mã lỗi dù số đo hợp lệ. Nếu `readings.PH` ngoài 0–14 hoặc sai kiểu, thẻ báo lỗi và ẩn số, dấu chỉ mức. OOP-7 loại giá trị MQTT sai kiểu trước khi phát WebSocket. Dùng mock để gửi chuỗi trực tiếp tới giao diện.
- Khi socket mở, thẻ chờ mẫu pH đầu tiên vì OOP-7 chưa gửi xác nhận auth. OOP-6 mặc định gửi mỗi 5 giây. Sau 12 giây thiếu pH, thẻ báo **Chưa có mẫu mới**, ẩn số và tiếp tục lắng nghe. Thời gian giữ lại là lúc đo mẫu hợp lệ gần nhất.
- Khi socket đóng hoặc gặp lỗi, thẻ báo **Mất kết nối** rồi thử lại sau 0,5 / 1 / 2 / 4 giây, tối đa 4 giây mỗi lần. Giới hạn chờ mở socket là 4,5 giây. Mã 1007, 1008, 4401 hoặc 4403 yêu cầu kiểm tra ao hay token. Để thử khôi phục, dừng rồi khởi động lại `svc-iot-device` trong môi trường demo, giữ nguyên tab.
- OOP-7 chưa có heartbeat ở tầng ứng dụng trên WebSocket. Mốc 5 giây áp dụng cho ca dừng dịch vụ làm đóng kết nối. Mạng im lặng mà socket vẫn mở cần thêm tín hiệu từ server để phát hiện chắc chắn trong 5 giây.

### Chạy độc lập bằng WebSocket giả (riêng OOP-9)

Chế độ này chỉ mở thẻ pH của Sprint 1. Để đăng nhập và quản lý ao qua Kong, chạy `npm run dev`.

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
