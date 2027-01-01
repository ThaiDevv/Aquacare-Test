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
- Kong API Gateway và các dịch vụ đang chạy. OOP-26 cung cấp đăng nhập, OOP-28 quản lý ao và MAC, OOP-29 cung cấp trạng thái thiết bị, OOP-37 lưu bố cục theo ao và OOP-38 cung cấp dữ liệu thời gian thực cho bốn kênh.

Môi trường phát triển đã sử dụng: Node.js 24, npm 11 và Java 24.

## 3. Cài đặt và khởi động

Thực hiện tại thư mục `web/`.

```powershell
npm ci
if (!(Test-Path .env.local)) { Copy-Item .env.example .env.local }
npm run dev
```

Mở đường dẫn Vite in ra trong terminal, thường là http://localhost:5173. Nếu đã cài thư viện và cấu hình Kong, chỉ cần chạy `npm run dev` trong `web/`.

## 4. Cấu hình môi trường

File `.env.local`:

```dotenv
VITE_KONG_BASE_URL=http://localhost:8000
```

Cổng `8000` là ví dụ cho Kong của dự án. Nếu bộ Docker cục bộ ánh xạ Kong ra cổng `18080`, có thể đặt biến trong cùng cửa sổ PowerShell trước khi chạy Vite:

```powershell
$env:VITE_KONG_BASE_URL = "http://127.0.0.1:18080"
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

`/` là trang chủ giới thiệu cho người chưa đăng nhập, và đưa người đã đăng nhập đến cổng theo vai trò. Chưa đăng nhập mà mở đường dẫn khác thì được đưa về `/login`. Đăng ký người nuôi tại `/register`.

Sau khi đăng nhập, mở cổng của vai trò khác sẽ hiện cảnh báo quyền truy cập. Đường dẫn không tồn tại hiển thị trang 404.

### OOP-30 · Đăng nhập và quản lý ao (Sprint 2)

Phạm vi gồm UI-001 và UI-002 theo FR-AUTH-001 và FR-POND-001. Cổng quản trị và nhân sự chỉ hiển thị khung theo vai trò.

UI-001 dùng dịch vụ danh tính qua Kong. Trình duyệt giữ access token trong bộ nhớ và refresh token trong `sessionStorage` theo tab. Ứng dụng làm mới phiên trước khi access token hết hạn và khi tải lại trang. Nếu phiên hết hạn, người dùng được đưa về `/login`. Dịch vụ phía máy chủ phải kiểm tra vai trò và quyền sở hữu ao.

UI-002 dành cho người nuôi. Tại `/farmer`, chọn **Tạo ao**, nhập tên, mô hình nuôi và địa chỉ MAC của bo. Chọn một ao để sửa hồ sơ, gỡ hoặc gắn bo. Trên điện thoại, chạm tên ao hiện tại để mở danh sách rồi chọn ao khác. Danh sách hiển thị **Chưa gắn bo** cho ao chưa có thiết bị và **Chưa rõ** khi chưa nhận được trạng thái hợp lệ.

Khi gỡ bo, web gửi MAC đã xác nhận qua `DELETE /ponds/{pondId}/mac/{expectedMac}`. Cần triển khai phiên bản `svc-pond-config` hỗ trợ endpoint này trước hoặc cùng lúc với web. Nếu liên kết thay đổi (409), web tải lại hồ sơ và yêu cầu xác nhận lại. Web không tự chuyển sang lệnh gỡ chỉ có mã ao.

Khi nhập MAC, dùng 12 ký tự hệ thập lục phân, có thể phân cách từng cặp bằng dấu hai chấm. Nếu trùng MAC, kiểm tra bo đã gắn ở ao khác chưa. Nếu MAC lạ, đối chiếu mã trên bo với danh mục thiết bị. Khi mất kết nối lúc lưu và chưa rõ kết quả, kết nối lại rồi tải lại danh sách trước khi thử lại.

### Bảng điều khiển ao (UI-003)

Tại `/farmer`, người nuôi theo dõi pH, nhiệt độ (°C), tổng chất rắn hòa tan (TDS, ppm) và mực nước (%) của ao đang chọn. Thẻ **Kết nối** hiển thị trạng thái bo. Gỡ thẻ chỉ thay đổi bố cục, cảm biến vẫn lấy mẫu.

- Dashboard dùng xanh navy và trắng. Mũi tên chỉ hướng vượt ngưỡng. Viền đứt kèm dấu chấm than báo lỗi đầu dò.
- Trên điện thoại và máy tính bảng, chạm tên ao hiện tại rồi chọn ao trong danh sách. Chỉ màn hình rộng từ 1024 px mới có thanh tên ao cuộn ngang khi thiếu chỗ. Có thể mở **Tất cả ao** để chuyển ao. Từ 5 ao, danh sách hỗ trợ tìm theo tên và lọc theo trạng thái.
- Chọn **Tùy chỉnh** rồi chạm vào một thẻ. Kéo cạnh phải để đổi chiều rộng, cạnh dưới để đổi chiều cao hoặc góc dưới bên phải để đổi cả hai. Thẻ ghim cần được bỏ ghim trước khi kéo. Dùng **Nhỏ**, **Rộng** hoặc **Lớn** để đổi kích thước. Chọn **Gỡ thẻ** để bỏ thẻ khỏi bố cục. Khi còn thẻ chưa hiển thị, nút **Thêm thẻ** mở danh sách để thêm lại.
- Trên máy tính, kéo trực tiếp thẻ. Trên điện thoại, kéo tay nắm sáu chấm và vuốt thân thẻ để cuộn trang. Cũng có thể chọn thẻ, nhấn **Đổi chỗ** rồi chạm thẻ đích, hoặc dùng các phím mũi tên trên thẻ được chọn.
- **Ghim** đưa một cảm biến lên đầu và đặt các cảm biến khác cạnh nó, hoặc bên dưới trên màn hình hẹp. Chọn **Bỏ ghim** để thu các cảm biến về cỡ nhỏ. Bấm **Hoàn tác** để trở về bố cục ngay trước thao tác. Thẻ ghim giữ vị trí đến khi bỏ ghim, chọn cỡ mới, gỡ thẻ hoặc ghim cảm biến khác.
- **Xếp gọn** xuất hiện khi có khoảng trống có thể lấp. **Về mặc định** đặt lại bảy thẻ. **Hủy** bỏ các thay đổi chưa lưu. Chọn **Lưu bố cục** trước khi chuyển sang ao khác.

#### OOP-45 · Điều khiển cảm biến và thiết bị (UI-004, UI-007)

Trên thẻ cảm biến, bấm **•••** để mở cài đặt khi không chỉnh bố cục.

- **Ẩn thẻ** chỉ đổi hiển thị của kênh trong ao. Cảm biến đang bật tiếp tục lấy mẫu và ghi dữ liệu. Nếu nhiều thẻ cùng hiển thị một kênh, tất cả cùng ẩn. Trong **Thẻ ẩn**, chọn tên kênh rồi **Hiện thẻ** để khôi phục. Muốn bỏ riêng một thẻ, dùng **Tùy chỉnh → Gỡ thẻ**.
- **Tắt cảm biến** yêu cầu bo ngừng đo. Chọn **Bật cảm biến** để lấy mẫu lại. Khi bo offline, web vẫn gửi cấu hình đến máy chủ và hiển thị **Pending Sync** trong lúc chờ bo đồng bộ. Nếu chính trình duyệt mất mạng, web báo lỗi gửi.
- Khi tắt pH hoặc nhiệt độ, đọc hồ sơ an toàn cho ăn mới trước khi chọn **Xác nhận tắt**. `NO_PH` bỏ kiểm tra pH, `NO_TEMP` bỏ kiểm tra nhiệt độ và `NO_TEMP_NO_PH` bỏ cả hai. Chọn **Hủy** hoặc nhấn Esc để thoát mà không gửi yêu cầu.
- Trên thẻ **Máy bơm** hoặc **Sục khí**, chạm công tắc để gửi lệnh. Khi **Đang chuyển**, công tắc giữ vị trí cũ. Bo offline thì không thể gửi lệnh. Nếu sau 3 giây chưa có ACK, web báo **Không phản hồi**. Kiểm tra thiết bị trước khi thử lại vì ACK có thể đến muộn.

Web dùng `PATCH /ponds/{pondId}/sensors/{channel}` cho từng thay đổi riêng và `POST /ponds/{pondId}/relays/{relay}` cho rơ-le qua Kong. Mỗi thao tác có một `Idempotency-Key`. HTTP 202 chỉ xác nhận đã nhận lệnh. Web lấy trạng thái ban đầu từ `device_status` và đối chiếu `command_result` theo ao, MAC, rơ-le và mã lệnh trên WebSocket của ao.

Khi thử với [bộ giả lập OOP-36](../tools/node-simulator/README.md), dùng ao thử và MAC tương ứng. So sánh số đo trước và sau khi ẩn thẻ, hủy tắt pH rồi kiểm tra không có PATCH. Tắt kênh khi bo offline rồi nối lại để đối chiếu mặt nạ. Thử cả hai công tắc với ACK bình thường, `--no-ack` và `--ack-delay 4`.

#### Dữ liệu và đồng bộ

- Các thẻ dùng chung WebSocket với danh sách ao. Mỗi kênh theo dõi thời điểm nhận mẫu riêng. Sau 12 giây thiếu mẫu mới, thẻ ẩn số cũ. Khi nhận mã lỗi trong `faults`, thẻ hiện **Lỗi đầu dò** và mã lỗi đến khi có mẫu hợp lệ mới hoặc mẫu hết hạn.
- Web đọc bố cục bằng `GET /api/v1/ponds/{pondId}` và gửi mảng `WidgetCard` bằng `PUT /api/v1/ponds/{pondId}/layout` (204). Lưới mặc định có 4 cột. Trên máy tính, lưới rộng giữ tọa độ đã lưu. Thẻ hẹp tách đơn vị khỏi số đo và hàng tự tăng chiều cao để hiện cảnh báo, mã lỗi và giờ đo. Nếu lưới quá rộng, cuộn ngang bên trong lưới. Mở tùy chỉnh rồi lưu khi chưa sửa sẽ không gửi PUT. Các cỡ Nhỏ, Rộng, Lớn lần lượt chiếm 1×1, 2×1, 2×2. Thao tác **Ghim** lưu loại thẻ `PINNED_SENSOR` ở (0, 0), cỡ 2×3, giữ nguyên mã cảm biến và ID. Thẻ `SENSOR` ở cùng vị trí vẫn cho phép kéo và đổi cỡ. Bố cục cũ chưa phân biệt hai trường hợp, nên cần ghim lại nếu muốn khóa vị trí. Màn hình hẹp hiển thị 2 cột. Chỉ khi chỉnh và lưu trên điện thoại, web mới ghi bố cục 2 cột theo đúng ô thả, kể cả ô trống.
- Khi API chi tiết ao trả 503, web tiếp tục hiển thị thẻ và ngưỡng từ danh sách ao nếu có. Chọn **Thử lại** để tải chi tiết trước khi chỉnh bố cục.
- Thẻ **Kết nối** dùng `lastHeartbeatAt` từ `device_status` để hiển thị lần liên lạc cuối của bo theo giờ Việt Nam. Thời gian này độc lập với lúc trình duyệt nhận số đo.
- Dải đo của nguyên mẫu gồm pH 0–14, nhiệt độ 0–60 °C, TDS 0–1.000 ppm và mực nước 0–100%. Ngoài dải đo, thẻ hiện **Lỗi đầu dò**. Trong dải đo nhưng vượt ngưỡng của ao, thẻ vẫn hiện số kèm cảnh báo.
- Khi mất mạng sau khi mở ao, web lưu bản gốc và bản đang chờ gửi trong `localStorage` theo máy chủ, tài khoản và ao. Bản tạm không chứa token. Nếu bộ nhớ đầy, giữ trang đang mở, giải phóng dung lượng rồi nhấn **Lưu bố cục** lần nữa. Khi chưa ghi được bản tạm, tải lại trang sẽ mất thay đổi. Web đối chiếu lại với máy chủ khi có mạng, khi mở lại ao hoặc khi chọn **Thử lại**.
- Nếu bố cục đã thay đổi ở phiên khác, chọn **Dùng bản máy chủ** để bỏ bản tạm hoặc **Giữ bản của tôi** để ghi đè. Web Locks giúp các tab cùng nguồn lần lượt lưu trên trình duyệt có hỗ trợ. API chưa kiểm tra phiên bản nên hai thiết bị cùng đọc một bản rồi ghi đồng thời vẫn có thể ghi đè nhau.

## 6. Cấu trúc mã nguồn

```text
web/
├── public/              # favicon
├── src/
│   ├── api/
│   │   ├── generated/
│   │   ├── client.ts
│   │   └── gateway.ts
│   ├── assets/          # font và ảnh, nguồn ở images/CREDITS.md
│   ├── components/
│   │   ├── common/      # logo, dải tiêu đề trang
│   │   └── water/       # cá, sóng, bọt nước
│   ├── config/
│   ├── features/
│   │   ├── access/      # đăng nhập, đăng ký, quản lý ao
│   │   ├── dashboard/  # lưới thẻ, kéo thả và đồng bộ bố cục
│   │   ├── home/        # trang chủ
│   │   ├── pond/        # WebSocket và dữ liệu cảm biến
│   │   └── portals/     # khung cổng nhân sự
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

### Giao diện

Màu, bo góc và nhịp chuyển động khai báo thành biến CSS ở đầu `src/styles/global.css`. Dùng lại các biến này, không ghi mã màu mới trong từng trang.

- `<Wave>` vẽ mép sóng giữa hai vùng màu. `<Swimmers>` thả đàn cá và bọt nước vào vùng chứa nó. Đặt vùng cá bơi tách khỏi chữ và số đo.
- Mọi chuyển động đều tắt khi hệ điều hành bật chế độ giảm chuyển động (`prefers-reduced-motion`).
- Trang chủ mô tả phạm vi theo SRS, gồm cả phần chưa xây xong. Số đo và ao thử cho ăn trên trang là minh họa, không gửi lệnh tới thiết bị.
- Ảnh lấy từ Wikimedia Commons, phải giữ ghi công ở chân trang chủ. Khi đổi ảnh, sửa cả `src/assets/images/CREDITS.md` và `src/features/home/credits.ts`.

## 7. API Client và Contract-First

Hợp đồng REST API được định nghĩa tại `contracts/openapi.yaml`.

Khi hợp đồng thay đổi, chạy:

```powershell
npm run gen:api
npm run typecheck
npm run build
```

Không sửa thủ công các file trong `src/api/generated/`.

Client dùng chung nằm ở `src/api/client.ts`. `src/features/access/session.ts` dùng trực tiếp `IdentityApi` và `PondConfigApi` được sinh từ hợp đồng OpenAPI 0.2.3. Module này quản lý token, gửi Bearer token cho yêu cầu cần xác thực và dùng chung một lần làm mới phiên khi nhiều yêu cầu cùng trả về 401. Khi gặp lỗi mạng hoặc 503, ứng dụng giữ refresh token để thử lại. Việc gia hạn phiên giữ nguyên các WebSocket đang mở. Khi kết nối lại, mỗi ao dùng access token mới nhất.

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

### Kiểm thử bảng điều khiển

Để kiểm tra với dịch vụ thật, dùng tài khoản người nuôi và bo hoặc simulator có MAC đã gắn với ao.

1. Kéo thẻ bằng tay nắm trên điện thoại, đổi cỡ rồi lưu. Tải lại, chuyển ao và đăng nhập trên thiết bị khác để đối chiếu từng bố cục.
2. Chuyển DevTools sang Offline sau khi mở ao. Lưu thay đổi, bật mạng lại và kiểm tra web tự gửi bố cục.
3. Sửa cùng một ao ở hai tab. Lưu tab thứ nhất, sau đó lưu thay đổi khác ở tab thứ hai. Kiểm tra cảnh báo trước khi ghi đè.
4. Gửi `faults.PH` với mã `OPEN_CIRCUIT`. Kiểm tra thẻ pH ẩn số cũ, các kênh khác vẫn cập nhật và thẻ pH phục hồi khi có mẫu hợp lệ.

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
