# Kiểm chứng `OOP-71`: Web Hide/Disable và công tắc bơm, sục khí (`OOP-45`)

Hướng dẫn lặp lại thủ công 7 ca kiểm thử P1 của task `OOP-71` cho tính năng `OOP-45` (PR `#61` của `CamTupn`, merge commit `d9aa23f07ad10e3ba0364b20789cfe9c4ee2fb705a35e714bca858531ee0a218` lấy thẳng từ nhánh `sprint-3` của `ngnsusinn/aquacare-oosd` do chưa đồng bộ về repo kiểm thử).

- **Yêu cầu SRS liên quan:** `FR-POND-003`, `FR-DEV-001`, `NFR-USA-002`, `UI-004`, `UI-007`.
- **Hồ sơ kết quả và bằng chứng:** [`docs/testing/sprint-3/oop-71/RUN-20270101-01/`](../../../docs/testing/sprint-3/oop-71/RUN-20270101-01/) và [`REPORT.docx`](../../../docs/testing/sprint-3/oop-71/REPORT.docx).
- **Bộ request Bruno (không chứa mật khẩu/token thật):** [`bruno/`](bruno/).

## 1. Chuẩn bị môi trường (MT-2 / LOCAL)

1. Checkout đúng commit `d9aa23f07ad10e3ba0364b20789cfe9c4ee2fb705a35e714bca858531ee0a218` vào thư mục ngoài repo (`~/.cache/aquacare-test/d9aa23f07ad1`).
2. Tạo `.env` tạm bằng mật khẩu giả lập và cặp khóa RSA-2048 tạm (`SEED_USERS_ENABLED=true`, `MQTT_NODE_ACCOUNTS=A1B2C3D4E5F6:sim-dev-pass,B1B2C3D4E5F6:sim-dev-pass`).
3. Dựng stack bằng Docker Compose với tên project riêng `-p aquacare-qa` (các dịch vụ: `postgres`, `event-bus`, `mqtt-broker`, `api-gateway`, `svc-identity`, `svc-pond-config`, `svc-iot-device`, `svc-feeding-vision`), xác nhận toàn bộ `healthy`, cổng `8081–8084` trả `200`, Kong (`8000`) trả `401` khi thiếu JWT.
4. Tạo ao `AO-A` (`RAS`, gắn `MAC-A = A1:B2:C3:D4:E5:F6`) bằng tài khoản `TK-A` (`customer@aquacare.local`), đặt ngưỡng thử (`PH` 6.5–8.5, `TEMP` 26–32, `TDS` 100–400, `LEVEL` 60–95). Nếu tạo ao mới với UUID khác, thay UUID ao trong URL của bộ request Bruno.
5. Chạy web dev trong `web/` (`VITE_KONG_BASE_URL=http://localhost:8000`, `npm ci && npm run dev`) tại `http://localhost:5173`, và chạy bộ giả lập `tools/node-simulator/simulator.py` với `SD-TOT` (`--ph 7.2 --tds 350 --temp 28.0 --level 80 --interval 5 --heartbeat 15`).

## 2. Cách lặp lại 7 ca kiểm thử thủ công

### `TC-POND-05.04` — Ẩn thẻ trên web và hiện lại
1. Mở `http://localhost:5173/login` trong Firefox, đăng nhập `TK-A`, mở `AO-A`.
2. Bấm `•••` trên thẻ `TDS` → bấm **Ẩn thẻ**; kiểm tra thẻ biến mất khỏi lưới chính trong ≤ 3 giây và xuất hiện ở hàng **Thẻ ẩn**.
3. Bấm nút `TDS` ở hàng **Thẻ ẩn** và mở chế độ **Tùy chỉnh** để kiểm tra thông tin trạng thái ẩn vẫn lấy mẫu.
4. Mở collection [`bruno/`](bruno/) trong Bruno, gửi `01 Đăng nhập TK-A` (điền mật khẩu thử, không bấm Lưu), dán `accessToken` vào tab Auth của `TC-POND-05.04 Telemetry TDS`, thêm `from=<mốc lúc ẩn>&to=<mốc sau>` và bấm Send (web Sprint 3 chưa có trang biểu đồ lịch sử thuộc Sprint 4).
5. Quay lại Firefox, bấm nút `TDS` ở hàng **Thẻ ẩn** → bấm **Hiện thẻ**, kiểm tra thẻ trở lại với số đo mới nhất.

### `TC-POND-10.01` — Hộp thoại nêu đúng rủi ro
1. Bấm `•••` trên thẻ `Nhiệt độ` (`TEMP`) → **Tắt cảm biến** → kiểm tra hộp thoại nêu chuyển sang `NO_TEMP` và không còn kiểm tra nhiệt độ trước khi xả → bấm **Hủy**.
2. Lặp lại cho `Độ pH` (`PH`) → kiểm tra hộp thoại nêu `NO_PH` và pH → bấm **Hủy**.
3. Lặp lại cho `TDS` và `Mực nước` (`LEVEL`) → kiểm tra không có hộp thoại cổng an toàn cho ăn → sau đó bật lại `TDS` và `LEVEL`.

### `TC-POND-10.02` — Hủy hộp thoại thì không có gì thay đổi
1. Mở DevTools → tab **Network** (bật **Disable Cache**) trong Firefox; mở Terminal theo dõi MQTT (`commands` bằng tài khoản MAC `A1B2C3D4E5F6`, `ack` bằng `aquacare_iot`) và hàng đợi RabbitMQ `qa.feed`.
2. Bấm `•••` trên thẻ `Nhiệt độ` → **Tắt cảm biến** → bấm **Hủy**, chờ ≥ 10 giây.
3. Kiểm tra tab Network không có `PATCH`, gửi `TC-POND-10.02 Pond Detail` (`TEMP.isSamplingEnabled = true`) và `TC-POND-10.02 Feeding Profile` trong Bruno, kiểm tra Terminal có 0 lệnh `SET_MASK` / 0 sự kiện `SensorMaskChanged`, và truy vấn `identity_schema.audit_logs` (0 dòng `SAFETY_PROFILE_CHANGED` mới).

### `TC-OOP45-03` — Thẻ đã ẩn và cảm biến đã tắt hiển thị khác nhau; kênh đang ẩn vẫn ghi lịch sử
1. Mở `•••` thẻ `TDS`, xác nhận hai nút **Ẩn thẻ** và **Tắt cảm biến** tách biệt kèm chú giải, bấm **Ẩn thẻ**.
2. Mở `•••` thẻ `Mực nước` (`LEVEL`), bấm **Tắt cảm biến**, chờ đồng bộ và so sánh hiển thị trên bảng chính lẫn chế độ **Tùy chỉnh**.
3. Chờ ≥ 20 giây, gửi `TC-OOP45-03 Telemetry TDS` và `TC-OOP45-03 Telemetry LEVEL` (với `from` sau thời điểm tắt) trong Bruno, đồng thời đối chiếu số dòng mới trong `iot_device_schema.telemetry_logs`.
4. Khôi phục hiện lại `TDS` và bật lại `LEVEL`.

### `TC-OOP45-01` — Tắt cảm biến khi bo offline hiện Pending Sync; bo nối lại thì thẻ hiện đang tắt
1. Dừng bộ giả lập `GL-NODE` trên 90–100 giây tới khi thẻ **Kết nối** trên web hiện `Offline`.
2. Mở tab Network trong Firefox, mở `•••` thẻ `TDS` → bấm **Tắt cảm biến**, kiểm tra `PATCH` trả `200`, `syncStatus = PENDING_SYNC`, và thẻ `TDS` hiện `Chờ đồng bộ (Pending Sync)`.
3. Mở Terminal theo dõi MQTT (`commands` + `ack`) và khởi động lại `GL-NODE` cho `MAC-A`.
4. Chờ tối đa 60 giây (không bấm lại trên web), xác nhận có 1 lệnh `SET_MASK` (`adcMask = 13`) + ACK `APPLIED` và thẻ `TDS` tự đổi sang `Đã tắt / Ngừng lấy mẫu`. Sau đó bật lại `TDS`.

### `TC-DEV-01.02` — Công tắc trên web có trạng thái chờ rồi mới đổi
1. Chạy `GL-NODE` với cờ `--ack-delay 2`; mở DevTools Network và Terminal theo dõi MQTT.
2. Quay video màn hình, bấm công tắc **Máy bơm** để bật, thử bấm thêm trong lúc đang chờ (`Đang chuyển…`), xác nhận không sinh lệnh thừa và chỉ đổi sang `Đang chạy` sau ACK 2 giây.
3. Bấm công tắc **Máy bơm** để tắt, xác nhận vào `Đang chuyển…` rồi đổi sang `Đang dừng` sau ACK 2 giây.

### `TC-OOP45-02` — Không có ACK thì công tắc hiện không phản hồi và về trạng thái đã xác nhận gần nhất
1. Chạy `GL-NODE` với cờ `--no-ack`; mở DevTools Network và Terminal theo dõi MQTT.
2. Quay video màn hình, bấm công tắc thiết bị (**Máy bơm** / **Sục khí**), quan sát 5 giây.
3. Xác nhận `POST /api/v1/ponds/{AO-A}/relays/{relay}` trả `202` ngay (không có `504`), MQTT có lệnh `RELAY` nhưng 0 `ack`, công tắc sau ~3 giây tự về trạng thái đã xác nhận gần nhất kèm `Không phản hồi / Nhấn công tắc để thử lại`.
