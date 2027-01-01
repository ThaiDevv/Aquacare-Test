# Đặc tả ca kiểm thử — OOP-68: Kiểm thử ESP32 WiFi, MQTTS và Heartbeat (OOP-33)

| Mục | Giá trị |
|---|---|
| Task kiểm thử | OOP-68 (`[Kiểm chứng][S3] Kiểm thử ESP32: WiFi, MQTTS và heartbeat (OOP-33)`) |
| Task tính năng | OOP-33 (`[S2-11] ESP32 kết nối WiFi, MQTTS và gửi heartbeat`, PR #44) |
| Commit firmware mốc (OOSD) | `de6df9e225449b9ed178376460c9b84062af8eaa` (merge `91b1967754c49d3dc78c0795f1155e7bf367af9d0e39957b68ed30f0d507d7a3`, đồng bộ `c8ebeb858651c3f369fee49fa7140b4b7d30f5cdb1622e28011057513ca07519`) |
| Phiên bản firmware | `esp32-0.1.0` (`ESP32-S3-N16R8`) |
| Yêu cầu liên quan | `FR-DEV-002`, `FR-MON-001`, `NFR-SEC-001`, `SW-ENV-004`, `COM-001`, `COM-002`, `CON-MICRO-003`, `NFR-REL-003` |
| Quyết định liên quan | V-14 (chốt 27/12/2026: giữ mốc 90 giây, chấp nhận báo Offline chậm tối đa 5 giây → **≤ 95 giây**; trạng thái chỉ dựa vào heartbeat) |
| Ngoài phạm vi | UART với STM32 (OOP-39), nhận lệnh, lưu đệm khi mất mạng, OTA, trang cài WiFi cho khách (OOP-53) |
| Người soạn | Nguyễn Sun Sin (khác người viết OOP-33: Trần Văn Thái / Trần Văn Ngọc Thắng) |
| Trạng thái rà soát ca mới | Chờ người rà soát duyệt (`PENDING`) |

---

## 1. Danh mục tổng hợp ca kiểm thử trong OOP-68

| Mã ca | Tên ca | Mức | Cách chạy | Ưu tiên | Cần bo thật | Nguồn |
|---|---|---|---|:-:|:-:|---|
| `TC-INFRA-06.01` | Hồi quy: chứng chỉ TLS của cổng 8883 | INTEGRATION | AUTOMATED | P1 | Không | `docs/testing/test-cases/INFRA.md#tc-infra-0601` |
| `TC-OOP33-BROKER-01` | Broker Mosquitto OOP-33: tài khoản theo MAC, ACL cô lập, SAN mở rộng và tiêu cực TLS/Auth | INTEGRATION | AUTOMATED | P1 | Không | Tiêu chí OOP-33 (`de6df9e`), `NFR-SEC-001`, `contracts/asyncapi.yaml` |
| `UT-FW-CORE` | Unit test firmware C++ trên máy tính (`UT-FW-01`..`06`, `UT-FW-08`..`10`): hợp đồng, NVS, CLI, Web Portal, bảo mật TLS/CA, auth backoff, NTP guard, WiFi SoftAP | UNIT | AUTOMATED | P1 | Không | `firmware/esp32-iot/`, `contracts/asyncapi.yaml`, `README-TEST.md` |
| `UT-FW-HB-EDGE` | Unit test giá trị biên chu kỳ heartbeat khi `hb_sec=15` và TLS handshake kéo dài 3 giây (`UT-FW-07`) | UNIT | AUTOMATED | P1 | Không | `contracts/asyncapi.yaml` (15–30s), `TC-OOP33-02` |
| `TC-DEV-04.02` | Rút nguồn bo thật, web báo Offline trong 95 giây | SYSTEM | MANUAL | P1 | **Có** | `docs/testing/test-cases/DEV.md#tc-dev-0402`, V-14 |
| `TC-OOP33-01` | Bo thật hiện Online trên web, số đo vào đúng ao | SYSTEM | MANUAL | P1 | **Có** | Tiêu chí nghiệm thu OOP-33, `FR-MON-001`, `FR-DEV-002` |
| `TC-OOP33-02` | Theo dõi 10 phút, khoảng cách giữa hai heartbeat luôn từ 15 đến 30 giây, bản tin đúng `contracts/asyncapi.yaml` | SYSTEM | HYBRID | P1 | **Có** | Tiêu chí nghiệm thu OOP-33, `FR-DEV-002`, `contracts/asyncapi.yaml` |
| `TC-OOP33-03` | Sai mật khẩu MQTT, sai CA, sai tên miền đều không kết nối được, bo không treo | SYSTEM | HYBRID | P1 | **Có** | Tiêu chí nghiệm thu OOP-33, `NFR-SEC-001` |
| `TC-OOP33-04` | Tắt bật WiFi 5 lần, 5/5 lần tự nối lại, ghi thời gian từng lần | SYSTEM | HYBRID | P1 | **Có** | Tiêu chí nghiệm thu OOP-33, `FR-DEV-002` |
| `TC-OOP33-05` | Đổi WiFi không cần nạp lại firmware | SYSTEM | MANUAL | P2 | **Có** | Tiêu chí nghiệm thu OOP-33 |

> **Cảnh báo an toàn điện (áp dụng cho mọi ca dùng bo ESP32-S3 thật):** Chỉ cấp nguồn bằng cổng USB máy tính hoặc adapter 1 (5V), **tháo hoàn toàn adapter 2**. Không nối bơm, máy sục khí, máy cho ăn hay bất kỳ tải AC/DC công suất nào. Không đưa mật khẩu WiFi, mật khẩu MQTT hay chứng chỉ/khóa riêng vào git, log hoặc ảnh chụp.

---

## 2. Hai ca tham chiếu từ bộ ca chuẩn

### 2.1. `TC-INFRA-06.01` · Hồi quy: chứng chỉ TLS của cổng 8883
Thực hiện đúng theo `docs/testing/test-cases/INFRA.md#tc-infra-0601` với 4 biến thể (A: đúng CA + `localhost`; B: đúng CA + `khong-co.example` phân giải qua `--add-host`; C: không đưa CA; D: kết nối không TLS vào cổng `8883`). Chạy tự động bởi `tests/sprint-3/oop-68/run_infra06_and_broker_oop33.py`.

### 2.2. `TC-DEV-04.02` · Rút nguồn bo thật
Thực hiện đúng theo `docs/testing/test-cases/DEV.md#tc-dev-0402` và quyết định **V-14**: rút nguồn USB / adapter 1 đủ 3 lần (không nối tải), bấm giờ tới khi web chuyển `Offline`, cắm lại chờ `Online`. Đạt khi cả 3/3 lần báo `Offline` trong **≤ 95 giây** và có cảnh báo mất kết nối.

---

## 3. Năm ca kiểm thử viết thêm từ tiêu chí nghiệm thu của OOP-33

### `TC-OOP33-01` · Bo thật hiện Online trên web, số đo vào đúng ao

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MON-01;TC-DEV-04 |
| Requirement_IDs | FR-MON-001;FR-DEV-002;NFR-SEC-001 | Acceptance Criteria | FR-MON-001: AC1; FR-DEV-002: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 3 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ thiết bị | Kỹ thuật thiết kế | Phân vùng tương đương |

> **Cảnh báo an toàn.** Chỉ cấp nguồn bo ESP32-S3 qua USB hoặc adapter 1; tháo adapter 2; không nối bơm, sục khí, máy cho ăn.

**Preconditions**
- Bo ESP32-S3-N16R8 đã nạp firmware `esp32-0.1.0` từ commit OOP-33 (`de6df9e225449b9ed178376460c9b84062af8eaa`).
- Hệ thống AquaCare (Mosquitto TLS 8883, `svc-pond-config`, `svc-iot-device`, Kong, Web) đang chạy khỏe.
- Broker có tài khoản MAC của bo trong `MQTT_NODE_ACCOUNTS` và SAN khớp địa chỉ broker trong `MQTT_TLS_EXTRA_SAN`.
- Có 2 ao thuộc cùng người dùng: `AO-A` đã gắn đúng MAC thật của bo (`XX:XX:XX:XX:XX:XX`), `AO-B` gắn MAC giả lập khác (hoặc chưa gắn MAC).

**Test_Data**
- Cấu hình trên bo: WiFi 2.4 GHz ổn định, `mqttHost=<BROKER_HOST>`, `mqttPort=8883`, `mqttUser=""` (mặc định dùng MAC 12-hex), `tlsMode=ca`, `caCertPem=<ca.crt>`, `dataMode=sim` (vì STM32 UART thuộc OOP-39 ngoài phạm vi), `telSec=5`, `hbSec=20`.

**Test_Steps**
1. Cấp nguồn USB/adapter 1 cho bo ESP32-S3 và mở Serial Monitor 115200 baud.
2. Quan sát log boot xác nhận WiFi kết nối, NTP đồng bộ, TLS 8883 xác minh CA thành công và bo gửi heartbeat + telemetry.
3. Mở giao diện Web AquaCare đăng nhập bằng tài khoản chủ ao, mở đồng thời `AO-A` và `AO-B`.
4. Theo dõi tối thiểu 60 giây: đối chiếu trạng thái thiết bị (`Online`), giá trị 4 kênh (`PH`, `TDS`, `TEMP`, `LEVEL`) trên `AO-A` với log `[MQTT] TX telemetry` từ Serial của bo, đồng thời kiểm tra `AO-B` và bảng `iot_device_schema.telemetry_logs`.

**Expected_Result**
- Serial log hiển thị kết nối MQTTS 8883 với `tls=ca`, username là đúng MAC 12-hex của bo, đồng bộ giờ NTP trước khi gửi số đo.
- Trên giao diện Web: `AO-A` hiển thị trạng thái `Online` trong vòng ≤ 30 giây sau khi bo kết nối MQTT; các số đo (`PH`, `TDS`, `TEMP`, `LEVEL`) cập nhật theo thời gian thực khớp giá trị bo vừa gửi.
- Trong `iot_device_schema.telemetry_logs`: bản ghi mới của MAC bo đều có `logical_pond_id = AO-A`; **0 bản ghi** bị ghi nhầm sang `AO-B`.

**Bằng chứng:** Ảnh chụp Web `AO-A` (Online + số đo), ảnh `AO-B` không nhận nhầm số đo, Serial log đã che mật khẩu, kết quả truy vấn DB `telemetry_logs` và `device_runtime_states`.

**Dọn dẹp:** Ghi lại thời điểm kết thúc, giữ cấu hình bo cho ca `TC-OOP33-02`.

---

### `TC-OOP33-02` · Theo dõi 10 phút, khoảng cách giữa hai heartbeat luôn từ 15 đến 30 giây, bản tin đúng `contracts/asyncapi.yaml`

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-04 |
| Requirement_IDs | FR-DEV-002 | Acceptance Criteria | FR-DEV-002: AC1 |
| Test_Level | SYSTEM | Test_Type | CONTRACT;RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 3 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ thiết bị | Kỹ thuật thiết kế | Giá trị biên; Phân tích thống kê |

> **Cảnh báo an toàn.** Chỉ cấp nguồn bo ESP32-S3 qua USB hoặc adapter 1; tháo adapter 2; không nối tải.

**Preconditions**
- Bo ESP32-S3 thật đang online trên Mosquitto TLS 8883 ở trạng thái ổn định (kế tiếp `TC-OOP33-01`).
- Chu kỳ heartbeat cấu hình mặc định `hb_sec = 20` (chạy thêm lượt kiểm tra biên `hb_sec = 15` nếu đủ thời gian).

**Test_Data**
- Thời lượng theo dõi liên tục: **600 giây (10 phút)**.
- Schema đối chiếu: `contracts/asyncapi.yaml` (`aquacare/nodes/{mac}/heartbeat`, QoS 0, `MqttHeartbeat`: required `[uptimeSec, fwVersion]`, `uptimeSec` integer ≥ 0, `fwVersion` string dài 1..64, `rssi` integer tùy chọn).

**Test_Steps**
1. Chạy script `tests/sprint-3/oop-68/hardware_verifier.py heartbeat-watch --mac <MAC> --duration 600 ...` lắng nghe topic `aquacare/nodes/<MAC>/heartbeat` bằng tài khoản giám sát service.
2. Giữ bo chạy liên tục không tác động trong suốt 10 phút (600 giây).
3. Kiểm tra bảng thống kê sinh ra: tổng số gói nhận được, `min_delta_sec`, `max_delta_sec`, danh sách vi phạm ngoài `[15, 30]` giây, độ đơn điệu `uptimeSec` và kết quả kiểm schema từng bản tin.

**Expected_Result**
- Nhận tối thiểu 19 bản tin heartbeat trong 10 phút (với `hb_sec = 20`, kỳ vọng ~29–30 bản tin).
- **100% khoảng cách thời gian** giữa hai bản tin heartbeat liên tiếp thỏa `15.0 <= delta_sec <= 30.0` giây (0 vi phạm).
- **100% bản tin** hợp lệ với schema `MqttHeartbeat` trong `contracts/asyncapi.yaml`: có `uptimeSec` (số nguyên không âm, tăng dần đều), `fwVersion == "esp32-0.1.0"`, `rssi` là số nguyên âm hợp lệ, gửi với `QoS = 0` và `retain = false`.

**Bằng chứng:** Tệp JSON/CSV danh sách toàn bộ bản tin heartbeat có timestamp ISO-8601 và `delta_sec`, log thực thi `hardware_verifier.py`.

**Dọn dẹp:** Dừng script giám sát sau đủ 600 giây.

---

### `TC-OOP33-03` · Sai mật khẩu MQTT, sai CA, sai tên miền đều không kết nối được, bo không treo

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | NFR-SEC-001;FR-DEV-002 | Acceptance Criteria | NFR-SEC-001: AC1 |
| Test_Level | SYSTEM | Test_Type | SECURITY;RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 3 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ thiết bị | Kỹ thuật thiết kế | Phân vùng tương đương; Đoán lỗi |

> **Cảnh báo an toàn.** Chỉ cấp nguồn bo ESP32-S3 qua USB hoặc adapter 1; tháo adapter 2; không nối tải.

**Preconditions**
- Bo ESP32-S3 thật đang online bình thường ở cấu hình `tls=ca` đúng.
- Mở Serial Monitor 115200 baud và có thể gõ lệnh `status` (hoặc gọi `GET /api/status`).
- Có sẵn 1 chứng chỉ CA giả tự sinh khác chuỗi (không ký chứng chỉ broker) và 1 tên miền/IP không khớp SAN của broker (ví dụ một tên miền phân giải về cùng IP broker nhưng không có trong SAN).

**Test_Data**
- Biến thể A (Sai mật khẩu MQTT): giữ đúng CA + host + port 8883 + user MAC, đổi `mqttPass` thành mật khẩu sai.
- Biến thể B (Sai CA): giữ đúng host + port 8883 + user/pass đúng, thay `caCertPem` bằng CA giả tự sinh khác chuỗi (và thử thêm `caCertPem` rỗng với `tls=ca`).
- Biến thể C (Sai tên miền / lệch SAN): giữ đúng `caCertPem` + user/pass đúng, đặt `mqttHost` tới tên miền phân giải về IP broker nhưng không nằm trong SAN của `server.crt`.

**Test_Steps**
1. Áp dụng lần lượt từng biến thể A, B, C qua Serial CLI / Web Portal.
2. Ở mỗi biến thể, quan sát Serial log và broker log trong tối thiểu 60 giây.
3. Trong lúc bo đang báo lỗi kết nối ở mỗi biến thể, gõ lệnh `status` trên Serial CLI và gọi `GET /api/status` (có xác thực) để kiểm tra khả năng phản hồi, `uptimeSec` tiếp tục tăng (không watchdog reset / panic / treo).
4. Khôi phục cấu hình đúng sau mỗi biến thể và xác nhận bo nối lại được ngay.

**Expected_Result**
- Biến thể A (sai mật khẩu): broker từ chối (`CONNACK` bad credentials / not authorized); bo không kết nối được, log `auth rejected`, backoff 30s, đèn đỏ nhấp nháy, **không treo** (`status` và `/api/status` phản hồi bình thường, không reset).
- Biến thể B (sai CA và thiếu CA): TLS handshake thất bại ở bước xác minh chứng chỉ (hoặc chặn ngay khi thiếu CA với thông báo `TLS=ca nhưng chưa có CA PEM, chưa kết nối`), bo **không tự hạ xuống `insecure`**, không kết nối được, backoff tăng dần tối đa 30s, **không treo**.
- Biến thể C (sai tên miền / lệch SAN): TLS handshake thất bại do lỗi xác minh hostname/SAN, bo không kết nối được, **không treo**.
- Sau khi khôi phục cấu hình đúng: bo tự kết nối lại MQTTS và gửi heartbeat bình thường mà không cần nạp lại firmware.

**Bằng chứng:** Serial log (đã che toàn bộ mật khẩu và chứng chỉ riêng), Mosquitto broker log cho cả 3 biến thể, kết quả lệnh `status` chứng minh `uptimeSec` liên tục không reset.

**Dọn dẹp:** Khôi phục cấu hình MQTT/CA đúng và xác nhận bo Online trở lại.

---

### `TC-OOP33-04` · Tắt bật WiFi 5 lần, 5/5 lần tự nối lại, ghi thời gian từng lần

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-04 |
| Requirement_IDs | FR-DEV-002 | Acceptance Criteria | FR-DEV-002: AC1 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 3 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ thiết bị | Kỹ thuật thiết kế | Chuyển trạng thái |

> **Cảnh báo an toàn.** Chỉ cấp nguồn bo ESP32-S3 qua USB hoặc adapter 1; tháo adapter 2; không nối tải.

**Preconditions**
- Bo ESP32-S3 thật đang kết nối vào **điểm phát WiFi riêng** (Mobile Hotspot hoặc Router riêng có thể tắt/bật độc lập) và đang gửi heartbeat ổn định lên Mosquitto TLS 8883.
- Chạy đồng thời Serial log có timestamp và `hardware_verifier.py wifi-flap --cycles 5 ...`.

**Test_Data**
- 5 chu kỳ tắt/bật điểm phát WiFi riêng (mỗi lần tắt tối thiểu 20 giây để bảo đảm mất kết nối hoàn toàn, sau đó bật lại; thử ít nhất 1 lần tắt > 35 giây để kiểm tra luôn trường hợp SoftAP fallback tự đóng sau khi nối lại).

**Test_Steps**
1. Bắt đầu chu kỳ `i` (`i = 1..5`): tắt điểm phát WiFi riêng, ghi mốc `T_off_i`, xác nhận Serial log báo `[WIFI] Disconnected.`.
2. Chờ tối thiểu 20 giây (ở chu kỳ 5 chờ 35 giây), sau đó bật lại điểm phát WiFi riêng và ghi mốc `T_on_i`.
3. Không bấm nút reset, không rút nguồn bo. Đo mốc `T_wifi_i` (Serial báo `[WIFI] Connected!`) và `T_mqtt_i` (broker nhận được heartbeat mới đầu tiên sau khi bật WiFi).
4. Tính `dt_wifi_i = T_wifi_i - T_on_i` và `dt_mqtt_i = T_mqtt_i - T_on_i`. Chờ nhận đủ 2 heartbeat ổn định trước khi chuyển chu kỳ tiếp theo.
5. Lặp đủ 5 lần.

**Expected_Result**
- **5/5 lần** bo tự kết nối lại WiFi và tự nối lại MQTTS gửi heartbeat mà **không cần khởi động lại thủ công hay rút cắm nguồn**.
- Không xảy ra panic/reboot (giá trị `uptimeSec` tăng liên tục xuyên suốt 5 chu kỳ).
- Ghi đầy đủ bảng thời gian nối lại WiFi (`dt_wifi_i`) và nối lại MQTTS (`dt_mqtt_i`) cho cả 5 lần.

**Bằng chứng:** Bảng 5 lần đo thời gian, Serial log có timestamp (đã che mật khẩu), JSON log từ `hardware_verifier.py wifi-flap`.

**Dọn dẹp:** Giữ điểm phát WiFi bật ổn định sau chu kỳ 5.

---

### `TC-OOP33-05` · Đổi WiFi không cần nạp lại firmware

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | FR-DEV-002;NFR-SEC-001 | Acceptance Criteria | FR-DEV-002: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL;USABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 3 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ thiết bị | Kỹ thuật thiết kế | Chuyển trạng thái |

> **Cảnh báo an toàn.** Chỉ cấp nguồn bo ESP32-S3 qua USB hoặc adapter 1; tháo adapter 2; không nối tải.

**Preconditions**
- Bo ESP32-S3 thật đang kết nối vào mạng WiFi A (`SSID_A`) và gửi heartbeat bình thường lên broker TLS 8883.
- Có sẵn mạng WiFi B (`SSID_B`, 2.4 GHz, mật khẩu khác WiFi A) cũng truy cập được tới broker Mosquitto 8883.
- Đã ghi nhận mật khẩu trang cài đặt riêng của bo từ Serial log (không lưu vào git/báo cáo).

**Test_Data**
- Biến thể 1 (Web Portal qua LAN hoặc SoftAP giữ nút `BOOT` ≥ 3s): đổi `wifi_ssid = SSID_B`, `wifi_pass = <PASS_B>`, nhấn `Lưu & Áp dụng`.
- Biến thể 2 (Khởi động lại bo để kiểm bền vững NVS): rút cắm nguồn hoặc bấm `Khởi động lại`, xác nhận bo tự kết nối thẳng vào `SSID_B`.

**Test_Steps**
1. Mở trang cấu hình trên bo (`http://<IP_A>/` đăng nhập Digest `admin` + mật khẩu riêng của bo, hoặc giữ nút `BOOT` ≥ 3 giây để vào SoftAP `http://192.168.4.1/`).
2. Nhập tên và mật khẩu WiFi B (`SSID_B`), giữ nguyên cấu hình MQTT TLS và nhấn `Lưu & Áp dụng` (không dùng `arduino-cli upload` / không nạp lại firmware).
3. Quan sát Serial log xác nhận bo lưu NVS, ngắt WiFi A, kết nối WiFi B (nhận IP mới `IP_B`) và tự nối lại MQTTS 8883 gửi heartbeat.
4. Gọi `hardware_verifier.py check-portal --url http://<IP_B>/api/status --expected-ssid <SSID_B>` xác nhận SSID mới và kiểm tra response không chứa mật khẩu WiFi/MQTT/Portal.
5. Khởi động lại bo (`POST /reboot` hoặc rút/cắm nguồn USB), chờ bo boot lại và xác nhận bo tự động kết nối `SSID_B` + MQTTS 8883.

**Expected_Result**
- Bo chuyển từ `SSID_A` sang `SSID_B` và gửi lại heartbeat/telemetry thành công **mà không nạp lại firmware**.
- Sau khi khởi động lại (power cycle), cấu hình `SSID_B` vẫn tồn tại bền vững trong NVS và bo tự kết nối vào `SSID_B`.
- Endpoint `/api/status` phản hồi JSON hợp lệ có `wifiSsid == SSID_B`, `mqttConnected == true`, header `Cache-Control: no-store`, và **không lộ** mật khẩu WiFi/MQTT/Portal.

**Bằng chứng:** Ảnh chụp trang cấu hình/kết quả `/save` (đã che mật khẩu), Serial log đổi WiFi và sau khi reboot (đã che mật khẩu), đầu ra JSON của `hardware_verifier.py check-portal`.

**Dọn dẹp:** Đổi lại về WiFi thử nghiệm mặc định nếu cần cho các đợt test sau.

---

## 4. Ca kiểm thử bổ sung thực thi được ngay không cần bo thật

### 4.1. `TC-OOP33-BROKER-01` · Kiểm chứng broker Mosquitto OOP-33 (tài khoản theo MAC, ACL, SAN, tiêu cực TLS/Auth)
- **Mục tiêu:** Kiểm chứng toàn bộ thay đổi phía broker của commit OOP-33 (`de6df9e`): `infra/mosquitto/docker-entrypoint.sh`, `infra/mosquitto/mosquitto.conf`, `.env.example`, `infra/docker-compose.yml`.
- **Kiểm tra:**
  1. Chặn kết nối anonymous (`allow_anonymous false`).
  2. Chặn sai mật khẩu với tài khoản MAC (`CONNACK` từ chối).
  3. Chặn sai CA (tự sinh CA giả khác chuỗi → TLS handshake fail).
  4. Kiểm chứng `MQTT_TLS_EXTRA_SAN`: chấp nhận DNS/IP nằm trong SAN, từ chối DNS ngoài SAN.
  5. Ma trận ACL theo MAC (`441BF6FDCA24` vs `552CA7EDDB35` vs `svc_iot_qa`):
     - Bo `MAC-A` publish 4 topic của chính mình (`telemetry`, `heartbeat`, `offline-sync`, `ack`) → **4/4 tới service** và hợp lệ theo `contracts/asyncapi.yaml`.
     - Service publish `commands` cho `MAC-A` → **tới `MAC-A`, không rò sang `MAC-B`**.
     - `MAC-A` publish vào 4 topic của `MAC-B` → **0/4 tới service**.
     - `MAC-A` publish vào `commands` của chính mình → **0 tin tới bo**.
     - `MAC-A` subscribe `commands` của `MAC-B` và `aquacare/nodes/#` → **0 tin rò rỉ**.
  6. Validation `MQTT_NODE_ACCOUNTS` sai định dạng (MAC chữ thường, thiếu mật khẩu, độ dài sai) → entrypoint thoát mã `1` với thông báo lỗi rõ ràng.

### 4.2. Bộ Unit Test firmware C++ trên máy tính (`firmware/esp32-iot/tests/`)
Gồm 10 mục `UT-FW-01`..`UT-FW-10` biên dịch trực tiếp các tệp thật trong `firmware/esp32-iot/` bằng GCC C++17 trên máy tính (không sửa mã sản phẩm, dùng đồng hồ giả, không `sleep`), chia thành 2 dòng kết quả:
- **`UT-FW-CORE`** (`UT-FW-01`..`06`, `UT-FW-08`..`10`): hợp đồng `protocol_contract.h`, NVS `config_store.cpp`, `serial_cli.cpp`, `portal_web.cpp`, bảo mật TLS/CA + auth backoff + NTP guard + heartbeat bình thường + `uart_bridge.cpp` + WiFi SoftAP fallback.
- **`UT-FW-HB-EDGE`** (`UT-FW-07`): kiểm chứng giá trị biên chu kỳ heartbeat khi cấu hình `hb_sec = 15` (biên dưới hợp lệ theo `contracts/asyncapi.yaml`) và TLS handshake + subscribe kéo dài `3000 ms` — đối chiếu trực tiếp yêu cầu `15 <= delta <= 30` giây.
