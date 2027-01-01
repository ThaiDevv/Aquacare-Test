# Đặc tả 5 ca kiểm thử bổ sung cho OOP-36 (Task QA: OOP-72)

Tài liệu này mô tả chi tiết 5 ca kiểm thử viết thêm từ tiêu chí nghiệm thu của **OOP-36** (`[S3-13] Nâng cấp bộ giả lập nhận lệnh, trả ACK và gửi bù`), bổ sung cho 3 ca có sẵn (`TC-INFRA-08.01`, `TC-INFRA-08.02`, `TC-INFRA-08.03`) trong [`docs/testing/test-cases/INFRA.md`](../../../docs/testing/test-cases/INFRA.md#tc-infra-08).

| Mục | Giá trị |
|---|---|
| Phiên bản đặc tả | 1.0 (01/01/2027) |
| Yêu cầu liên quan | `FR-DEV-001`, `FR-DEV-002`, `FR-POND-003`, `SYS-INT-001`, `COM-001`, `COM-002`, `COM-003` |
| Hợp đồng đối chiếu | `contracts/asyncapi.yaml` (`MqttTelemetry`, `MqttHeartbeat`, `MqttOfflineBatch`, `MqttRelay`, `MqttSetMask`, `MqttAck`) |
| Thủ tục MQTT | [TT-18](../../../docs/testing/test-cases/README.md#tt-18) kết hợp Postman Desktop (MQTT v5) |
| Ngoài phạm vi | Lệnh cho ăn (`FEEDER`, Sprint 5); mô phỏng tải 500 node (Sprint 7) |

## Danh mục 5 ca viết thêm

| Mã | Tên | Mức | Cách chạy | Ưu tiên | Sprint |
|---|---|---|---|---|---|
| `TC-OOP36-01` | `SET_MASK` tắt một kênh thì telemetry không còn kênh đó; giữ nguyên mặt nạ sau restart | INTEGRATION | MANUAL | P1 | Sprint 3 |
| `TC-OOP36-02` | Mất mạng 30 phút rồi nối lại, gửi bù đủ bản ghi, không trùng `seq`, thứ tự cũ trước | INTEGRATION | MANUAL | P1 | Sprint 3 |
| `TC-OOP36-03` | Mất mạng khi đang gửi bù, dừng đột ngột rồi chạy lại, không mất và không trùng bản ghi | INTEGRATION | MANUAL | P1 | Sprint 3 |
| `TC-OOP36-04` | Ba tham số giả lỗi hoạt động (`--no-ack`, `--ack-delay`, `--repeat-batch`) | INTEGRATION | MANUAL | P2 | Sprint 3 |
| `TC-OOP36-05` | Chạy hai bo giả lập cùng lúc, lệnh và số đo không lẫn nhau | INTEGRATION | MANUAL | P2 | Sprint 3 |

---

## Chi tiết từng ca kiểm thử

### TC-OOP36-01 · `SET_MASK` tắt một kênh và giữ mặt nạ sau khởi động lại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | FR-POND-003 |
| Requirement_IDs | FR-POND-003;FR-DEV-001;COM-002 | Acceptance Criteria | OOP-36 AC: SET_MASK & lưu trạng thái |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |

**Preconditions**
- Mosquitto (`deploy/docker-compose.yml`) đang chạy tại `127.0.0.1:1883`.
- Postman MQTT v5 đã kết nối bằng tài khoản `svc-iot-device`, đã subscribe `aquacare/nodes/+/telemetry`, `ack`, `offline-sync`, `heartbeat`.
- Bo giả lập `A1B2C3D4E5F6` đang chạy với mặt nạ mặc định `adcMask = 15` (đủ 4 kênh `PH`, `TDS`, `TEMP`, `LEVEL`).

**Test_Data**
- Payload [`payloads/set-mask-13-no-tds.json`](payloads/set-mask-13-no-tds.json): `{"cmd":"SET_MASK","adcMask":13,"commandId":"oop72-m1"}` (`13 = 0b1101`: bật `PH`, `TEMP`, `LEVEL`, tắt `TDS`).

**Test_Steps**
1. Trong Postman MQTT, gửi lệnh `SET_MASK` (`adcMask: 13`, `commandId: "oop72-m1"`) vào topic `aquacare/nodes/A1B2C3D4E5F6/commands` (QoS 1).
2. Quan sát ACK trên `aquacare/nodes/A1B2C3D4E5F6/ack` và ít nhất 3 bản tin `telemetry` tiếp theo.
3. Dừng hẳn tiến trình `simulator.py` của `A1B2C3D4E5F6` rồi khởi chạy lại cùng MAC (không xóa `.state/A1B2C3D4E5F6.json`).
4. Quan sát `heartbeat` mới (`uptimeSec: 0`) và ít nhất 5 bản tin `telemetry` mới sau khi restart, đối chiếu tệp `.state/A1B2C3D4E5F6.json`.

**Expected_Result**
- Nhận ACK `{"commandId":"oop72-m1","status":"APPLIED"}` đúng schema `MqttAck`.
- Toàn bộ bản tin `telemetry` sau lệnh chỉ gồm 3 kênh `PH`, `TEMP`, `LEVEL`, không còn `TDS`.
- Sau khi dừng và khởi động lại, `heartbeat` reset `uptimeSec: 0`, `.state/A1B2C3D4E5F6.json` giữ `"mask": 13`, và mọi bản tin `telemetry` mới vẫn không có `TDS`.

---

### TC-OOP36-02 · Mất mạng 30 phút rồi nối lại, gửi bù đủ bản ghi, không trùng `seq`, cũ trước

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | FR-DEV-002 |
| Requirement_IDs | FR-DEV-002;COM-001;COM-003 | Acceptance Criteria | OOP-36 AC: Offline-sync 30 phút |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY;CONTRACT |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |

**Preconditions**
- Mosquitto đang chạy tại `127.0.0.1:1883`; Postman MQTT đã subscribe `aquacare/nodes/+/offline-sync` và `telemetry`.
- Thư mục `.state` không có dữ liệu tồn của `B1B2C3D4E5F6`.

**Test_Data**
- `--mac B1B2C3D4E5F6 --drop-after 0 --drop 1800 --interval 5 --count 360 --seq-start 200000` (30 phút thực = 1800 giây, chu kỳ 5 giây = 360 bản ghi).

**Test_Steps**
1. Bắt đầu ghi log TT-18 trên `aquacare/nodes/B1B2C3D4E5F6/#` và giữ Postman MQTT đang lắng nghe.
2. Khởi chạy `simulator.py` với bộ tham số mất mạng 1800 giây (`30` phút) ở trên.
3. Chờ hết 30 phút để bo tự kết nối lại và đẩy toàn bộ lô `offline-sync`.
4. Kiểm tra trong Postman và log TT-18: tổng số lô, tổng số bản ghi, tính duy nhất của `seq`, thứ tự `recordedAt`, schema `MqttOfflineBatch`, và trạng thái `.state/B1B2C3D4E5F6.json`.

**Expected_Result**
- Nhận đủ **360/360** bản ghi trên topic `aquacare/nodes/B1B2C3D4E5F6/offline-sync` (8 lô: `7 × 50 + 1 × 10`), đúng schema `MqttOfflineBatch`.
- `seq` liên tục không trùng (`200000..200359`), `recordedAt` tăng dần từ cũ nhất đến mới nhất phủ đủ mốc 30 phút, `0` bản ghi rò sang `telemetry`, hàng đợi `.state` trống sau khi hoàn tất.

---

### TC-OOP36-03 · Mất mạng khi đang gửi bù, dừng đột ngột rồi chạy lại, không mất và không trùng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | FR-DEV-002 |
| Requirement_IDs | FR-DEV-002;COM-003 | Acceptance Criteria | OOP-36 AC: Khôi phục gửi bù sau gián đoạn |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |

**Preconditions**
- Mosquitto đang chạy tại `127.0.0.1:1883`; Postman MQTT đang lắng nghe; `.state/A1B2C3D4E5F6.json` sạch.

**Test_Data**
- 60 mẫu ngoại tuyến (`seq 410000..410059`), `--batch-size 2` (30 lô), ngắt mạng giữa chừng (`--drop-after 0.03 --drop 30`) và dừng đột ngột tiến trình (`kill`).

**Test_Steps**
1. Tạo 60 bản ghi ngoại tuyến lưu đệm vào `.state/A1B2C3D4E5F6.json` khi bo đang mất mạng, sau đó dừng trước khi gửi bù.
2. Khởi chạy gửi bù với `--batch-size 2 --drop-after 0.03 --drop 30` để bo mất kết nối ngay giữa chừng lúc đang gửi các lô đầu, rồi **kill đột ngột** tiến trình; chụp trạng thái `.state/A1B2C3D4E5F6.json`.
3. Khởi chạy lại `simulator.py` với cùng MAC để gửi nốt phần còn lại.
4. Đối chiếu toàn bộ các lô `offline-sync` trong Postman và log TT-18 từ bước 2 + bước 3.

**Expected_Result**
- Ở bước 2, một phần lô đầu được gửi lên broker và phần bản ghi chưa xác nhận vẫn còn nguyên trong `.state/A1B2C3D4E5F6.json`.
- Ở bước 3, bo tự gửi tiếp đúng các lô còn lại theo thứ tự cũ trước đến khi `.state` về `0` bản ghi.
- Tổng hợp bước 2 + bước 3: đủ **60/60** `seq` (`410000..410059`), **0 mất**, **0 trùng**.

---

### TC-OOP36-04 · Ba tham số giả lỗi hoạt động (`--no-ack`, `--ack-delay`, `--repeat-batch`)

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | FR-DEV-001;FR-DEV-002 |
| Requirement_IDs | FR-DEV-001;FR-DEV-002;SYS-INT-001 | Acceptance Criteria | OOP-36 AC: Chế độ giả lỗi |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;RELIABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |

**Preconditions**
- Mosquitto đang chạy tại `127.0.0.1:1883`; Postman MQTT đang kết nối và lắng nghe.

**Test_Data**
- Biến thể `04A` (`--no-ack`): `{"cmd":"RELAY","relay":"PUMP","on":true,"commandId":"oop72-noack-1"}`.
- Biến thể `04B` (`--ack-delay 3 --interval 1`): `{"cmd":"RELAY","relay":"AERATOR","on":true,"commandId":"oop72-delay-1"}`.
- Biến thể `04C` (`--repeat-batch`): `--drop-after 0 --drop 3 --interval 0.5 --count 6 --batch-size 3 --repeat-batch --seq-start 500000`.

**Test_Steps**
1. (`04A`) Chạy bo `A1B2C3D4E5F6` với `--no-ack`; gửi lệnh `oop72-noack-1` trong Postman; kiểm tra tab nhận (5 giây) và `.state/A1B2C3D4E5F6.json`.
2. (`04B`) Chạy bo `A1B2C3D4E5F6` với `--ack-delay 3 --interval 1`; gửi lệnh `oop72-delay-1` trong Postman; đo khoảng thời gian giữa mốc gửi lệnh và mốc nhận ACK, đồng thời kiểm tra `telemetry` vẫn về đều trong 3 giây chờ.
3. (`04C`) Chạy bo `A1B2C3D4E5F6` với `--repeat-batch --batch-size 3 --count 6`; kiểm tra các lô `offline-sync` trong Postman và log TT-18.

**Expected_Result**
- `04A`: Không có bản tin ACK nào được gửi cho `oop72-noack-1`, nhưng trạng thái trong `.state` đã cập nhật `relays.PUMP = true` và ghi nhận `oop72-noack-1`.
- `04B`: ACK `{"commandId":"oop72-delay-1","status":"APPLIED"}` về trễ `>= 3.0s` sau khi gửi lệnh, trong lúc chờ các mẫu `telemetry` vẫn phát đều không bị chặn.
- `04C`: Mỗi lô `offline-sync` (`500000..500002` và `500003..500005`) được phát đúng **2 lần** với cùng `batchId` và cùng mảng `records` (tổng 4 tin cho 2 lô).

---

### TC-OOP36-05 · Chạy hai bo giả lập cùng lúc, lệnh và số đo không lẫn nhau

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | FR-DEV-001;FR-POND-003 |
| Requirement_IDs | FR-DEV-001;FR-POND-003;COM-001;COM-002 | Acceptance Criteria | OOP-36 AC: Cô lập nhiều bo song song |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;SECURITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |

**Preconditions**
- Mosquitto đang chạy tại `127.0.0.1:1883`; Postman MQTT đang kết nối và subscribe `aquacare/nodes/+/telemetry` và `aquacare/nodes/+/ack`.
- `.state` sạch cho cả hai MAC `A1B2C3D4E5F6` và `B1B2C3D4E5F6`.

**Test_Data**
- Bo A (`A1B2C3D4E5F6`): `--interval 3 --ph 6.5 --seq-start 600000`.
- Bo B (`B1B2C3D4E5F6`): `--interval 3 --ph 8.5 --seq-start 700000`.
- Hai lệnh gửi riêng cho Bo A: `{"cmd":"SET_MASK","adcMask":5,"commandId":"oop72-2bo-m1"}` và `{"cmd":"RELAY","relay":"PUMP","on":true,"commandId":"oop72-2bo-r1"}`.

**Test_Steps**
1. Khởi chạy đồng thời Bo A và Bo B trong hai tiến trình riêng.
2. Trong Postman MQTT, gửi lần lượt 2 lệnh trên chỉ vào topic `aquacare/nodes/A1B2C3D4E5F6/commands`.
3. Quan sát trong 10 giây các bản tin trên `telemetry` và `ack` của cả hai bo, đồng thời kiểm tra 2 tệp `.state/A1B2C3D4E5F6.json` và `.state/B1B2C3D4E5F6.json`.

**Expected_Result**
- Chỉ `aquacare/nodes/A1B2C3D4E5F6/ack` trả 2 ACK `APPLIED`; `B1B2C3D4E5F6/ack` không phát ACK nào.
- `A1B2C3D4E5F6/telemetry` mang `PH = 6.5`, chỉ còn 2 kênh `PH`, `TEMP` (`seq 6000xx`); `.state` của Bo A có `mask = 5`, `PUMP = true`.
- `B1B2C3D4E5F6/telemetry` giữ `PH = 8.5` và đủ 4 kênh `PH`, `TDS`, `TEMP`, `LEVEL` (`seq 7000xx`); `.state` của Bo B giữ nguyên `mask = 15`, `PUMP = false`, `commands = []`.
