# Kiểm thử thủ công OOP-61

[Task kiểm chứng OOP-61](https://tranvanthai20062-1779090911683.atlassian.net/browse/OOP-61) xác minh [OOP-27](https://tranvanthai20062-1779090911683.atlassian.net/browse/OOP-27) trên merge commit `ac557bac3e36b2b7724b5deb1b6dfb44fa96d7f5647cfb91e86fc295c43b17d1` của PR #39 tại repo `ngnsusinn/aquacare-oosd`. Dùng `contracts/openapi.yaml` tại commit đó và mục COM-004 trong SRS.

## Chuẩn bị

1. Checkout đúng commit trong một thư mục riêng. Dùng `.env.example` để dựng stack Docker Compose với profile `local-db`. Chọn project, tên container, tên mạng, volume và cổng riêng nếu máy đã có AquaCare. Giữ Kong ở `127.0.0.1:8000` và cổng trực tiếp của các service ở `8081–8087` để dùng collection.
2. Tạo cặp khóa RS256 cục bộ. Cấu hình cùng issuer và khóa công khai cho Kong và các service. Bật seed sáu role của Identity và tạo thêm một CUSTOMER. Mỗi CUSTOMER sở hữu một ao QA. Các request mẫu dùng UUID `11111111-1111-4111-8111-111111111111` cho ao cần kiểm tra.
3. Nạp dữ liệu telemetry giả cho hai ao. Phát mẫu pH lên MQTT trong stack QA khi cần kiểm tra WebSocket trực tiếp. Chuẩn bị ID đơn, gói thiết bị và phiếu khi build có handler tương ứng.
4. Mở [collection Bruno](bruno/opencollection.yml). Đặt các biến `token_*` trong môi trường cục bộ của Bruno hoặc dán vào tab Auth của bản sao riêng. Dùng token QA tương ứng cho sáu vai trò, CUSTOMER thứ hai, JWT hết hạn, JWT dùng khóa ký QA khác và JWT có issuer khác. Ảnh và tệp trong repo chỉ dùng dữ liệu QA; che token trong GUI và log.
5. Mở Firefox tại `http://localhost:5173/farmer/ponds` với web chạy ở chế độ thường và trỏ về Kong QA. Mở Network, bật Disable Cache và dùng bộ lọc WS khi cần đọc handshake hay mã đóng.

## Trình tự thao tác

| Ca | Thao tác |
| --- | --- |
| TC-OOP27-01A/B | Gửi từng request cùng mã trong Bruno. Đọc mã HTTP và body. Đối chiếu 5 API công khai với log Identity và Commerce Ops theo `oop61-public-*`. |
| TC-OOP27-02A–D | Gửi `GET /auth/me` với từng mẫu JWT. So mã HTTP và trường `code`, `message` trong JSON lỗi. |
| TC-OOP27-03A–C | Gửi trực tiếp tới từng service trên cổng trong request. So `X-Correlation-ID` trên tab Headers phản hồi với `correlationId` trong body và giá trị đầu vào. |
| TC-OOP27-04A–C | Gửi các request theo role trong Bruno. Kiểm tra quyền của từng phương thức và đường dẫn với hợp đồng và rule Sprint 2. Đối chiếu hành vi nghiệp vụ khi có handler và dữ liệu QA. |
| TC-OOP27-05A–D | Gửi lần lượt request hồ sơ, telemetry và feeding theo role. Với 05D, xác nhận kết quả trước khi dừng `svc-pond-config` trong stack QA, lúc dịch vụ gián đoạn và sau khi khởi động lại. |
| TC-OOP27-06A/B | Đo lần lượt 21 request login và 121 request `GET /auth/me` có Bearer. Mỗi nhóm dùng bộ đếm sạch và hoàn tất trong một cửa sổ phút. Đọc chỉ số và HTTP 429 ở lần cuối, rồi gửi một lần sau khi sang phút mới. |
| TC-OOP27-07A–D | Mở Headers trong Bruno để đối chiếu preflight của ba origin. Với 07D, chạy thêm một container Kong dùng cấu hình `KONG_CORS_ORIGINS=*` và kiểm mã thoát của entrypoint. |
| TC-OOP27-08A–G | Dùng trang theo dõi ao trong Firefox, chọn Ao 01, dán JWT QA và bấm **Kết nối với ao**. Với bản tin thiếu token hoặc trường hợp không gửi bản tin đầu, dùng client WebSocket tương tác. Quan sát số bản tin telemetry, thời gian và mã đóng. |
| TC-OOP27-09A/B | Mở cùng trang theo dõi ao từ origin ngoài danh sách và origin dự án. Bấm kết nối và đối chiếu mã HTTP handshake trong Network. |
