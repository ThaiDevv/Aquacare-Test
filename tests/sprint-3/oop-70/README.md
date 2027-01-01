# Kiểm chứng OOP-44 / OOP-70: Web lưới thẻ kéo thả theo từng ao

Hồ sơ và hướng dẫn kiểm thử độc lập cho **OOP-44** (`ngnsusinn/aquacare-oosd`, nhánh `sprint-3`, PR `#56` của `CamTupn`, commit kiểm thử `13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112`), bao gồm lưới thẻ kéo thả trên máy tính và điện thoại cảm ứng thật, lưu/khôi phục bố cục theo từng ao, xử lý ngoại tuyến/xung đột hai phiên, thẻ 4 cảm biến (`Online`/`Offline`, rớt mạng trình duyệt, màu trạng thái ngưỡng, `Lỗi đầu dò`) và kiểm tra khả năng tiếp cận Lighthouse trên 6 cổng vai trò.

- **Yêu cầu SRS liên quan:** `FR-POND-002`, `FR-MON-001`, `FR-DEV-002`, `UI-003`, `NFR-PORT-001`, `NFR-USA-002`.
- **Đặc tả ca kiểm thử:** `docs/testing/test-cases/POND.md`, `MON.md`, `NFR.md`.
- **Ngoài phạm vi đợt này (không đánh FAILED cho OOP-44):** Ẩn thẻ, Tắt cảm biến và công tắc rơ-le (`OOP-45`); biểu đồ lịch sử (Sprint 4 — bỏ bước 2 trong `TC-MON-02.07`).

## Phạm vi 12 ca kiểm thử

### Nhóm lưới thẻ và bố cục (`POND.md`)
- `TC-POND-03.01` (P1): Thêm thẻ `AERATOR` (5→6 thẻ) và gỡ thẻ `TDS` (6→5 thẻ) trên máy tính `1280×800`; kiểm tra `PUT /api/v1/ponds/{AO-A}/layout` (`204`), `GET /api/v1/ponds/{AO-A}` khớp 5 thẻ và `sensors[TDS].isSamplingEnabled` vẫn là `true`.
- `TC-POND-03.02` (P1): Kéo giãn cạnh phải thẻ `PH` (`w: 3→4`), kéo thẻ `PUMP` lên vị trí `TDS`, lưu `PUT 204`, kiểm tra 0 cặp thẻ giao nhau.
- `TC-POND-03.03` (P1): Chỉnh thẻ trực tiếp bằng cảm ứng trên điện thoại thật (`iPhone OS 18_7`, `Safari 27.3.1`) qua LAN: thêm, gỡ, đổi cỡ, đổi chỗ (`PUT 204` xác nhận trong log Kong), vuốt lên xuống không cuộn ngang, không cắt chữ số, không kéo nhầm thẻ.
- `TC-POND-04.01` (P1): Tải lại trang (`F5`) giữ đúng 100% bố cục độc lập của `AO-A` (`BC-01`, 5 thẻ) và `AO-B` (2 thẻ `TEMP`, `PH`).
- `TC-POND-04.02` (P1): Đăng nhập lại ở trình duyệt thứ hai (**Mozilla Firefox 162.0.1** cửa sổ ẩn danh song song Google Chrome, `1280×800`) hiển thị 100% khớp 5 thẻ `BC-01`.
- `TC-POND-04.03` (P2): Mất mạng trình duyệt (*DevTools Offline*) khi đang lưu bố cục giữ nguyên vị trí mới kèm thông báo chờ đồng bộ (*"Đã lưu tạm trên máy. Sẽ gửi lại khi có mạng."*), khi có mạng tự đồng bộ `PUT 204` và `F5` còn nguyên.
- `TC-POND-04.04` (P3): Hai phiên (Chrome & Edge) sửa bố cục cùng lúc cách nhau 5 giây; phát hiện xung đột, chọn *"Giữ bản của tôi"*, `F5` cả hai phiên khớp đúng lần `PUT 204` sau cùng.

### Nhóm thẻ cảm biến, trạng thái và khả năng tiếp cận (`MON.md`, `NFR.md`)
- `TC-MON-01.04` (P1): Huy hiệu `Online` → dừng bộ giả lập 100 giây → chuyển `Offline` kèm giờ bản tin cuối chính xác → bật lại bộ giả lập → tự về `Online` không cần tải lại trang.
- `TC-MON-01.05` (P2): Tắt mạng trình duyệt 30 giây (*DevTools Offline*) rồi bật lại không `F5`, kiểm tra báo mất kết nối trực tiếp và mở lại WebSocket gửi `auth`. *(Đợt chạy `RUN-20270101-01` phát hiện lỗi thật ở `usePondPh.ts`, ghi nhận `FAILED` theo quy ước Sprint 3).*
- `TC-MON-01.09` (P2): Màu trạng thái theo ngưỡng (`pH 7.2 / 8.6 / 12.0`). *(Ghi nhận `BLOCKED` do vấn đề `V-38` chưa chốt ranh giới `Cảnh báo` và `Nguy hiểm`; đã chụp đủ 3 trạng thái thực tế).*
- `TC-MON-02.07` (P1): Gửi 10 gói `faults: {"PH":"OUT_OF_RANGE"}` → thẻ pH hiển thị `Lỗi đầu dò` (`OUT_OF_RANGE`), 3 thẻ còn lại vẫn hiện số đo; gửi 5 gói tốt → thẻ pH phục hồi số đo (bỏ bước 2 biểu đồ theo phạm vi Sprint 3).
- `TC-NFR-13.02` (P3): Chạy Lighthouse Accessibility trực tiếp trên từng tab đã đăng nhập đủ 6 cổng `/farmer`, `/admin`, `/warehouse`, `/installation`, `/maintenance`, `/support` (`disableStorageReset=true`, xác nhận `finalDisplayedUrl` đúng từng cổng, mục tiêu ≥ 90 điểm).

## Quy trình chuẩn bị và thực hiện

1. Checkout cô lập mã sản phẩm `ngnsusinn/aquacare-oosd` nhánh `sprint-3` tại commit `13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112` (đã gồm OOP-30, OOP-36, OOP-37, OOP-38 và OOP-44).
2. Sinh `.env` tạm bằng giá trị ngẫu nhiên cục bộ (`SEED_USERS_ENABLED=true`, `KONG_CORS_ORIGINS` và `WS_ALLOWED_ORIGIN_PATTERNS` cho phép `localhost:5173` và IP LAN của máy thử, tài khoản MQTT cho `A1B2C3D4E5F6` và `B1B2C3D4E5F6`).
3. Khởi chạy stack 7 container (`postgres`, `event-bus`, `mqtt-broker`, `api-gateway`, `svc-identity`, `svc-pond-config`, `svc-iot-device`) bằng Docker Compose và xác nhận `7/7 healthy`.
4. Tạo 2 ao dưới tài khoản `customer@aquacare.local`: `AO-A` (`A1:B2:C3:D4:E5:F6`, `RAS`) và `AO-B` (`B1:B2:C3:D4:E5:F6`, `NURSERY`). Chạy 2 bộ giả lập TLS (`tools/node-simulator/simulator.py`) gửi đủ 4 kênh (`PH`, `TDS`, `TEMP`, `LEVEL`).
5. Khởi chạy web Vite tại `http://localhost:5173` (và qua LAN cho điện thoại thật ở `TC-POND-03.03`), thực hiện 12 ca kiểm thử và đối chiếu REST API (`GET /api/v1/ponds/{AO-A}`) qua Kong/Postman.
6. Dọn sạch toàn bộ stack Docker (`docker compose --profile local-db down -v --remove-orphans`) sau khi hoàn tất.

## Tái sinh hồ sơ CSV và báo cáo Word

```bash
python tests/sprint-3/oop-70/build_artifacts.py
```

## Hồ sơ bàn giao

- Nhật ký thực thi CSV (27 cột, UTF-8 BOM, CRLF) và toàn bộ ảnh/log/Lighthouse: `docs/testing/sprint-3/oop-70/RUN-20270101-01/`
- Báo cáo Word đơn sắc (từ mẫu `TEST-REPORT-TEMPLATE.docx`): `docs/testing/sprint-3/oop-70/REPORT.docx`
- Quy ước ghi nhận lỗi Sprint 3: ghi `FAILED` trong CSV và mô tả trong mục lỗi còn mở của `REPORT.docx`; **không tạo Bug Jira** trong Sprint 3 (tạo đầu Sprint 4).
