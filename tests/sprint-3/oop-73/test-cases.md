# Đặc tả ca kiểm thử — OOP-73: Kiểm thử ngưỡng cảnh báo và phát hiện vượt ngưỡng (OOP-43)

| Mục | Giá trị |
|---|---|
| Task kiểm thử | OOP-73 (`[Kiểm chứng][S3] Kiểm thử ngưỡng cảnh báo và phát hiện vượt ngưỡng (OOP-43)`) |
| Task tính năng | OOP-43 (`[S3-10] Ngưỡng cảnh báo và phát hiện vượt ngưỡng (TON-01-03)`, PR #57 repo OOSD) |
| Bản build kiểm thử | `ngnsusinn/aquacare-oosd` nhánh `sprint-3`, commit `13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112` (bao gồm merge commit OOP-43 `0c4ad99367657030c912ad9f33c0b76def78597259073d66d15b224c8561846c` + OOP-37 + OOP-41 + OOP-42 + OOP-36) |
| Yêu cầu liên quan | `FR-POND-004`, `FR-MON-002`, `FR-POND-003` |
| Hợp đồng đối chiếu | `contracts/openapi.yaml` (`0.2.4` / `0.2.5`), `contracts/asyncapi.yaml` (`ThresholdUpdated`, `ThresholdBreached`, `ThresholdRecovered`, `SensorMaskChanged`) |
| Ngoài phạm vi (Sprint 4) | Gửi thông báo (`svc-notification`), `GET /api/v1/alerts`, màn hình cài ngưỡng trên web → không chạy `TC-MON-03.06`, `TC-MON-03.12`, `TC-POND-09.05`. Các ca có bước gọi `GET /api/v1/alerts` chỉ kiểm sự kiện trên RabbitMQ `aquacare.events` và ghi rõ bước bỏ qua trong `Notes`. |
| Quyết định V-35 & V-36 | `V-35` và `V-36` đã **chốt một phần ngày 01/01/2027** (người chốt: Trần Văn Thái) trong `docs/testing/TEST-PLAN.md`: `V-35` chốt dải TDS `0–1000 ppm`, nhiệt độ `0–60 °C` theo SRS và mực nước tính bằng phần trăm `0–100` (còn mở: danh sách mã lỗi đầu dò và `value` khi lỗi); `V-36` chốt API đọc ao phải trả lại `notifyChannels` đã lưu (còn mở cho Sprint 4: đưa kênh nhận và tên ao vào sự kiện). |
| Người soạn | Nguyễn Sun Sin (khác người viết OOP-43: Trần Hồng Sơn) |

---

## 1. Danh mục 20 ca kiểm thử trong phạm vi OOP-73

| Nhóm | Mã ca | Tên ca | Mức | Ưu tiên | Nguồn |
|---|---|---|---|:-:|---|
| Lưu & kiểm tra ngưỡng | `TC-POND-08.01` | Hai ao giữ hai bộ ngưỡng khác nhau | INTEGRATION | P1 | `docs/testing/test-cases/POND.md#tc-pond-0801` |
| Lưu & kiểm tra ngưỡng | `TC-POND-08.02` | Cùng một số đo, chỉ ao có ngưỡng hẹp báo động | INTEGRATION | P1 | `docs/testing/test-cases/POND.md#tc-pond-0802` |
| Lưu & kiểm tra ngưỡng | `TC-POND-08.03` | Đổi ngưỡng có hiệu lực mà không khởi động lại | INTEGRATION | P1 | `docs/testing/test-cases/POND.md#tc-pond-0803` |
| Lưu & kiểm tra ngưỡng | `TC-POND-08.05` | Đọc lại được kênh nhận thông báo đã lưu (`v1.1`; `V-36` đã chốt phần liên quan ngày 01/01/2027) | INTEGRATION | P2 | `docs/testing/test-cases/POND.md#tc-pond-0805` |
| Lưu & kiểm tra ngưỡng | `TC-POND-09.01` | Ngưỡng dưới lớn hơn hoặc bằng ngưỡng trên | INTEGRATION | P1 | `docs/testing/test-cases/POND.md#tc-pond-0901` |
| Lưu & kiểm tra ngưỡng | `TC-POND-09.02` | Ngưỡng ngoài dải vật lý của cảm biến | INTEGRATION | P1 | `docs/testing/test-cases/POND.md#tc-pond-0902` |
| Lưu & kiểm tra ngưỡng | `TC-POND-09.03` | Biên ngưỡng mực nước (`v1.1`; `V-35` đã chốt phần liên quan ngày 01/01/2027) | INTEGRATION | P2 | `docs/testing/test-cases/POND.md#tc-pond-0903` |
| Lưu & kiểm tra ngưỡng | `TC-POND-09.04` | Giá trị ngưỡng không phải số | INTEGRATION | P2 | `docs/testing/test-cases/POND.md#tc-pond-0904` |
| Vượt ngưỡng & phục hồi | `TC-MON-03.01` | Vượt ngưỡng đủ lâu thì phát đúng một sự kiện | INTEGRATION | P1 | `docs/testing/test-cases/MON.md#tc-mon-0301` |
| Vượt ngưỡng & phục hồi | `TC-MON-03.02` | Giá trị đúng bằng ngưỡng không phải là vượt | UNIT | P1 | `docs/testing/test-cases/MON.md#tc-mon-0302` |
| Vượt ngưỡng & phục hồi | `TC-MON-03.03` | Vượt ngắn hơn thời gian duy trì thì không báo | UNIT | P1 | `docs/testing/test-cases/MON.md#tc-mon-0303` |
| Vượt ngưỡng & phục hồi | `TC-MON-03.04` | Xuống dưới ngưỡng tối thiểu cũng báo | INTEGRATION | P1 | `docs/testing/test-cases/MON.md#tc-mon-0304` |
| Vượt ngưỡng & phục hồi | `TC-MON-03.05` | Trở lại bình thường thì phát sự kiện phục hồi | INTEGRATION | P1 | `docs/testing/test-cases/MON.md#tc-mon-0305` |
| Vượt ngưỡng & phục hồi | `TC-MON-04.02` | Số đo dao động quanh ngưỡng | INTEGRATION | P1 | `docs/testing/test-cases/MON.md#tc-mon-0402` |
| Kênh ẩn & kênh tắt | `TC-POND-05.03` | Kênh đang ẩn vẫn báo vượt ngưỡng | INTEGRATION | P1 | `docs/testing/test-cases/POND.md#tc-pond-0503` |
| Kênh ẩn & kênh tắt | `TC-POND-06.03` | Kênh đã tắt không còn số đo và không báo giả | INTEGRATION | P1 | `docs/testing/test-cases/POND.md#tc-pond-0603` |
| Kênh ẩn & kênh tắt | `TC-POND-06.04` | Bản tin cũ còn mang kênh đã tắt thì không báo động | INTEGRATION | P1 | `docs/testing/test-cases/POND.md#tc-pond-0604` |
| Kênh ẩn & kênh tắt | `TC-POND-07.03` | Không báo động giả trong lúc chờ đồng bộ | INTEGRATION | P1 | `docs/testing/test-cases/POND.md#tc-pond-0703` |
| Kênh ẩn & kênh tắt | `TC-MON-03.10` | Kênh đã tắt không kích hoạt thông báo | INTEGRATION | P1 | `docs/testing/test-cases/MON.md#tc-mon-0310` |
| Ca viết thêm (AC OOP-43) | `TC-OOP43-01` | Nhận trùng một sự kiện `ThresholdUpdated` không đổi kết quả | INTEGRATION | P1 | Tiêu chí nghiệm thu OOP-43, `NFR-REL-004` |

> **Lưu ý về `TC-MON-03.03`:** Đặc tả `docs/testing/test-cases/MON.md` ghi mức `INTEGRATION` (`LOCAL MT-1`, đồng hồ giả), nhưng OOP-73 thực thi ở mức `UNIT` bằng đồng hồ giả trực tiếp trên `ThresholdEvaluator.evaluateTransition(...)` để kiểm tra chính xác biên giây `holdSeconds=60` (59s/61s và chuỗi 50s–5s–50s reset bộ đếm) không bị nhiễu thời gian thực, do cụm Docker không có cổng tiêm đồng hồ giả và repo test chưa đồng bộ mã Sprint 3/Testcontainers. Luồng tích hợp MQTT → PostgreSQL → RabbitMQ của `holdSeconds=60` đã được kiểm chứng ở `TC-MON-03.01`, `TC-MON-03.05` và `TC-MON-04.02`.

---

## 2. Đặc tả chi tiết ca viết thêm `TC-OOP43-01`

### `TC-OOP43-01` · Nhận trùng một sự kiện `ThresholdUpdated` không đổi kết quả

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-02;TC-POND-08 |
| Requirement_IDs | FR-POND-004;FR-MON-002;NFR-REL-004 | Acceptance Criteria | FR-POND-004: Quy tắc; NFR-REL-004: AC1 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Đoán lỗi; Chuyển trạng thái |

**Preconditions**
- Stack Docker Compose (`postgres`, `event-bus`, `mqtt-broker`, `api-gateway`, `svc-identity`, `svc-pond-config`, `svc-iot-device`) đang khỏe.
- Có ao thử `AO-DUP` gắn MAC `10:20:30:40:50:01` đã đồng bộ bản sao ngưỡng vào `iot_device_schema.threshold_projection`.
- Hàng đợi `svc-iot-device.pond.threshold.updated.dlq` đang rỗng (`0` bản tin).

**Test_Data**
- Sự kiện `ThresholdUpdated` do `PATCH /api/v1/ponds/{AO-DUP}/sensors/PH` phát ra theo `contracts/asyncapi.yaml` với `min = 6.8`, `max = 8.2`, `holdSeconds = 10`, mang `eventId = E_DUP`.
- Hai bản tin phát lại mang **cùng `eventId = E_DUP`**: bản sao 1 giống hệt payload gốc; bản sao 2 cố ý đổi thành `min = 1.0, max = 2.0, holdSeconds = 999` nhưng giữ nguyên `eventId = E_DUP` để chứng minh consumer khử trùng theo `eventId` ở `iot_device_schema.processed_events`.
- Hai mẫu telemetry `pH = 8.5` tại `t0` và `t0 + 11s` (đủ `holdSeconds = 10s`).

**Test_Steps**
1. Gửi `PATCH /api/v1/ponds/{AO-DUP}/sensors/PH` đặt `min = 6.8, max = 8.2, holdSeconds = 10`; bắt sự kiện `ThresholdUpdated` (ghi lại `eventId = E_DUP`) trên `aquacare.events`.
2. Chờ consumer xử lý; truy vấn `iot_device_schema.processed_events` (`COUNT(*) = 1`) và `iot_device_schema.threshold_projection` (`6.8–8.2, holdSeconds = 10`).
3. Publish lại 2 bản tin trùng `eventId = E_DUP` (1 nguyên văn + 1 giả mạo `min = 1.0, max = 2.0, holdSeconds = 999`) lên exchange `aquacare.events`, routing key `pond.threshold.updated`.
4. Truy vấn lại `processed_events`, `threshold_projection` và kiểm tra độ sâu DLQ `svc-iot-device.pond.threshold.updated.dlq`.
5. Gửi 2 mẫu telemetry `pH = 8.5` tại `t0` và `t0 + 11s` qua Mosquitto TLS 8883; kiểm tra sự kiện `ThresholdBreached` trên `aquacare.events`.

**Expected_Result**
- Sau bước 2: `processed_events` có đúng `1` dòng cho `E_DUP`; `threshold_projection` cập nhật `min = 6.8`, `max = 8.2`, `hold_seconds = 10`.
- Sau bước 3–4: `processed_events` vẫn chỉ có đúng `1` dòng cho `E_DUP`; `threshold_projection` **không đổi** (`min = 6.8`, `max = 8.2`, `hold_seconds = 10`); DLQ có `0` bản tin.
- Sau bước 5: phát đúng `1` sự kiện `ThresholdBreached` hợp lệ AsyncAPI với `pondId = AO-DUP`, `channel = PH`, `value = 8.5`, `min = 6.8`, `max = 8.2` (chứng minh bản tin trùng không làm sai lệch ngưỡng đã lưu).

**Bằng chứng:** Log truy vấn `processed_events`, `threshold_projection`, số lượng bản tin DLQ và danh sách sự kiện RabbitMQ.

**Dọn dẹp:** Đưa pH về `7.2` và xóa/đặt lại ao thử.
