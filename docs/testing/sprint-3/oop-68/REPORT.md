# AQUACARE — BÁO CÁO KẾT QUẢ KIỂM THỬ

**Hạng mục được kiểm thử:** `[Kiểm chứng][S3] Kiểm thử ESP32: WiFi, MQTTS và heartbeat (OOP-33)`

| Kiểm soát tài liệu | Thông tin |
|---|---|
| Mã tài liệu / task | `RPT-OOP-68` / Task tính năng: `OOP-33` / Task kiểm thử: `OOP-68` |
| Phiên bản / ngày lập | `1.2` / `01/01/2027` (`+07:00`) |
| Đợt kiểm thử / sprint | `RUN-OOP-68-20270101-01` / `Sprint 3` |
| Người lập / người thực hiện | Nguyễn Sun Sin (kiểm thử độc lập — khác người viết OOP-33: Trần Văn Thái, Trần Văn Ngọc Thắng); công cụ tự động: `run_infra06_and_broker_oop33.py`, `run_host_tests.py` |
| Người rà soát / trạng thái | Trần Văn Thái / `PENDING` (đã cập nhật theo review PR #34 ngày `01/01/2027`, chờ rà soát lại) |

---

## 1. Kết luận kiểm thử

Trong đợt chạy `RUN-OOP-68-20270101-01`, toàn bộ phần kiểm thử **không cần bo phần cứng** đã được thực thi đầy đủ trên mã nguồn và broker thật của commit OOP-33 (`de6df9e225449b9ed178376460c9b84062af8eaa`, firmware `esp32-0.1.0`):

- **Hạ tầng và Broker Mosquitto TLS/ACL (`TC-INFRA-06.01`, `TC-OOP33-BROKER-01`):** **Đạt 2/2 ca**. Cổng 8883 xác minh chặt chẽ chứng chỉ CA và tên máy chủ/SAN, từ chối thiếu CA và plain TCP, chặn anonymous/sai mật khẩu/sai CA giả, cô lập hoàn toàn quyền publish/subscribe theo địa chỉ MAC 12 ký tự hex viết hoa và từ chối cấu hình `MQTT_NODE_ACCOUNTS` sai định dạng.
- **Unit test firmware C++ trên máy tính (`UT-FW-CORE`, `UT-FW-HB-EDGE`):** Biên dịch và thực thi trực tiếp mã nguồn sản phẩm `firmware/esp32-iot/` bằng GCC 13.2.1 (`-std=c++17`) mà không sửa mã sản phẩm. Nhóm cốt lõi `UT-FW-CORE` đạt **9/9 mục** (`UT-FW-01`..`06`, `UT-FW-08`..`10`). Nhóm biên `UT-FW-HB-EDGE` (`UT-FW-07`) **KHÔNG ĐẠT (`FAILED`)**, phát hiện lỗi thực tế tại `firmware/esp32-iot/esp32-iot.ino:669` (`now` chụp tại dòng 644 trước `gMqtt.connect()` dòng 660 và `gMqtt.subscribe()` dòng 665) khiến khoảng cách giữa hai bản tin heartbeat đầu tiên giảm xuống `11,8 giây` (< `15 giây`) khi cấu hình biên `hb_sec = 15s` và quá trình TLS handshake + subscribe kéo dài `3,2 giây`.
- **Kiểm thử trên bo ESP32-S3 thật (`TC-DEV-04.02`, `TC-OOP33-01`..`TC-OOP33-05`):** **Bị chặn (`BLOCKED`) 6/6 ca** do máy kiểm thử hiện không có bo mạch ESP32-S3 thật kết nối USB (kết quả dò thiết bị `Win32_PnPEntity` chỉ có cổng Bluetooth Serial và Realtek RealManage, không có cầu nối USB-UART/JTAG) và chưa có điểm phát WiFi riêng. Đã hoàn thiện đặc tả đầy đủ 5 ca viết thêm (`TC-OOP33-01`..`05`) cùng bộ script đo tự động (`tests/sprint-3/oop-68/hardware_verifier.py`) để chạy ngay khi có bo.

| Tổng số | PASSED | FAILED | BLOCKED | SKIPPED | NOT_RUN |
|---:|---:|---:|---:|---:|---:|
| **10** | **3** | **1** | **6** | **0** | **0** |

- **Tỷ lệ đạt** = `PASSED / (PASSED + FAILED) × 100%` = `3 / 4 × 100%` = **75,0%**.
- **Tỷ lệ đã kết luận** = `(PASSED + FAILED) / Tổng số × 100%` = `4 / 10 × 100%` = **40,0%**.
- **Tỷ lệ bị chặn (`BLOCKED`)** = `6 / 10 × 100%` = **60,0%** (toàn bộ là 6 ca bắt buộc bo ESP32-S3 thật).
- **Quyết định đề xuất:** **Chưa đủ điều kiện nghiệm thu hoàn chỉnh trên phần cứng thật**; đủ điều kiện **bàn giao hồ sơ đợt 1 (chốt có điều kiện cho phạm vi hạ tầng/broker và unit test firmware)** để rà soát PR trong Sprint 3, chuyển 6 ca phần cứng sang lượt chạy lại khi cấp đủ bo ESP32-S3 thật và gom lỗi `UT-FW-07` vào báo cáo tuần để tạo task sửa lỗi đầu Sprint 4. Báo cáo này chỉ xác nhận phạm vi đã thực thi và không suy ra firmware đã sẵn sàng production.

---

## 2. Phạm vi và căn cứ

### Trong phạm vi
- Kiểm thử độc lập phần kết nối WiFi, MQTT over TLS cổng 8883, tài khoản & ACL theo MAC trên Mosquitto, gửi heartbeat và cấu hình động không cần nạp lại firmware của **OOP-33** (`[S2-11] ESP32 kết nối WiFi, MQTTS và gửi heartbeat`, PR #44 repo OOSD).
- 2 ca từ bộ ca chuẩn: `TC-INFRA-06.01` (`docs/testing/test-cases/INFRA.md`) và `TC-DEV-04.02` (`docs/testing/test-cases/DEV.md`).
- 5 ca viết thêm từ tiêu chí nghiệm thu của OOP-33: `TC-OOP33-01`, `TC-OOP33-02`, `TC-OOP33-03`, `TC-OOP33-04`, `TC-OOP33-05` (đặc tả chi tiết tại [tests/sprint-3/oop-68/test-cases.md](../../../../tests/sprint-3/oop-68/test-cases.md)).
- Kiểm thử tích hợp phần broker Mosquitto OOP-33 (`TC-OOP33-BROKER-01`) và 10 mục unit test firmware C++ trên máy tính (`UT-FW-01`..`10` đặt tại [firmware/esp32-iot/tests/](../../../../firmware/esp32-iot/tests/) theo `README-TEST.md`).

### Ngoài phạm vi
- Giao tiếp UART với STM32 (OOP-39), nhận và thực thi lệnh rơ-le/máy cho ăn, lưu đệm Flash/PSRAM khi mất mạng, cập nhật OTA.
- Trang cài đặt WiFi dành cho khách hàng (OOP-53).

### Căn cứ và quy định áp dụng
- Yêu cầu SRS: `FR-DEV-002`, `FR-MON-001`, `NFR-SEC-001`, `SW-ENV-004`, `COM-001`, `COM-002`, `CON-MICRO-003`, `NFR-REL-003`.
- Hợp đồng: `contracts/asyncapi.yaml` (`aquacare/nodes/{mac}/{telemetry,heartbeat,offline-sync,commands,ack}`, `MqttHeartbeat` 15–30 giây QoS 0, `MqttTelemetry` QoS 1).
- Quyết định **V-14** (chốt 27/12/2026): giữ mốc phát hiện Offline 90 giây, chấp nhận báo chậm tối đa 5 giây → **≤ 95 giây**; trạng thái Online/Offline chỉ dựa vào heartbeat.
- Quy định an toàn cho phần cứng thật: chỉ cấp nguồn bằng USB hoặc adapter 1, tháo adapter 2, không nối bơm/sục khí/máy cho ăn.
- Quy định bàn giao Sprint 3 (`docs/testing/README.md`, `README-TEST.md`): không sửa mã sản phẩm, không sửa `docs/testing/test-results.csv` chung, không đưa mật khẩu hay chứng chỉ riêng vào git/log/ảnh, không tạo Bug Jira trong sprint phát hiện lỗi.

### Lịch sử sửa đổi

| Phiên bản | Ngày | Người sửa | Nội dung thay đổi |
|---|---|---|---|
| `1.0` | `01/01/2027` | Nguyễn Sun Sin | Lập báo cáo đợt chạy đầu tiên `RUN-OOP-68-20270101-01` trên PR #34. |
| `1.1` | `01/01/2027` | Nguyễn Sun Sin | Khắc phục 2 điểm review vòng 1 PR #34 của Trần Văn Thái: bổ sung [REPORT.docx](REPORT.docx) từ `TEST-REPORT-TEMPLATE.docx`, bổ sung người theo dõi/Sprint 4/dẫn chiếu `EXE-OOP-68-20270101-01-0004` & tham số `--out-dir` vào lệnh tái hiện; sửa `run_host_tests.py` trả mã thoát khác `0` (`1`) khi test C++ thất bại và chạy xác minh lại. |
| `1.2` | `01/01/2027` | Nguyễn Sun Sin | Khắc phục review vòng 2 PR #34 của Trần Văn Thái: đính chính số dòng nguồn `firmware/esp32-iot/esp32-iot.ino` (`644`/`660`/`665`/`669` và `598–601`) trong báo cáo, CSV và mã test (giữ nguyên các tệp log `UT-FW` cũ), ghi rõ lý do đính chính và lý do lượt chạy lại lúc 15:14 ghi đè dòng CSV vào `Notes`; siết chặt số bản tin tối thiểu của `hardware_verifier.py heartbeat-watch` theo `TC-OOP33-02` và bổ sung lệnh con `offline-watch` cho `TC-DEV-04.02`. |

---

## 3. Build, môi trường và phương pháp

| Thành phần | Cấu hình thực tế |
|---|---|
| Build / commit | Commit OOSD OOP-33: `de6df9e225449b9ed178376460c9b84062af8eaa` (PR #44 merge commit: `91b1967754c49d3dc78c0795f1155e7bf367af9d0e39957b68ed30f0d507d7a3`; ảnh chụp đồng bộ trong `Aquacare-Test`: `c8ebeb858651c3f369fee49fa7140b4b7d30f5cdb1622e28011057513ca07519`). Phiên bản firmware: `esp32-0.1.0` (`ESP32-S3-N16R8`). |
| Môi trường / dữ liệu | `LOCAL` (MT-1/MT-2) cho 4 ca tự động (`TC-INFRA-06.01`, `TC-OOP33-BROKER-01`, `UT-FW-CORE`, `UT-FW-HB-EDGE`); `QA` (MT-3) cho 6 ca phần cứng (`BLOCKED`). Dữ liệu thử nghiệm dùng 2 MAC giả lập (`441BF6FDCA24`, `552CA7EDDB35`) và mật khẩu sinh ngẫu nhiên trong RAM, không dùng bí mật thật. |
| Nền tảng / công cụ | Windows 11 (AMD64); Docker Engine `29.10.2`; Eclipse Mosquitto `2.0` (build từ `infra/mosquitto/`); Python `3.15.3` (`paho-mqtt`, `PyYAML`); Docker Alpine `3.20` với `g++ (Alpine 13.2.1_git20240309) 13.2.1`. |
| Phụ thuộc / cấu hình | Broker Mosquitto cô lập trên Docker network riêng, ánh xạ cổng `127.0.0.1:<ephemeral> -> 8883`, bật `MQTT_NODE_ACCOUNTS` (2 MAC) và `MQTT_TLS_EXTRA_SAN=DNS:mqtt-qa.aquacare.local,IP:127.0.0.1`. Chứng chỉ CA công khai trích xuất vào thư mục tạm ngoài repo và tự xóa ngay sau khi chạy xong. |
| Thời gian / thực hiện | `TC-INFRA-06.01` & `TC-OOP33-BROKER-01`: `2027-01-01T14:32:14+07:00` → `14:32:50+07:00`; `UT-FW` (xác minh lại mã thoát runner): `2027-01-01T15:14:41+07:00` → `15:14:52+07:00` (`run_rc=1`); tự động (`AUTOMATED`) cho phần hạ tầng/broker & unit test C++; thủ công/kết hợp (`MANUAL`/`HYBRID`) cho phần bo thật (hiện `BLOCKED`). |

### Phương pháp thực thi và kiểm soát bảo mật
1. **Kiểm chứng TLS và ACL Mosquitto (`tests/sprint-3/oop-68/run_infra06_and_broker_oop33.py`):**
   - Stage tệp từ `infra/mosquitto/` vào thư mục tạm (chuẩn hóa LF cho `*.sh`/`mosquitto.conf` khi build trên Windows mà không sửa tệp gốc trong repo), build image tạm và chạy container chờ `healthy`.
   - Thực thi đủ 4 biến thể của `TC-INFRA-06.01` bằng `mosquitto_pub`, `paho-mqtt` và raw TCP MQTT CONNECT (để xác minh rõ listener 8883 từ chối plain TCP vì `mosquitto_pub` 2.0 tự bật TLS trên cổng 8883).
   - Thực thi 7 hạng mục kiểm chứng phần broker của OOP-33 (`TC-OOP33-BROKER-01`). Mọi mật khẩu động được thay thế thành `***REDACTED***` trước khi ghi log; container/network/image tạm luôn được dọn sạch trong khối `finally`.
2. **Unit test firmware C++ trên máy tính (`firmware/esp32-iot/tests/run_host_tests.py`):**
   - Biên dịch trực tiếp mã nguồn sản phẩm (`config_store.cpp`, `uart_bridge.cpp`, `serial_cli.cpp`, `portal_web.cpp` và `esp32-iot.ino`) bằng `g++ -std=c++17 -Wall -Wextra` kết hợp bộ mock tối thiểu trong `firmware/esp32-iot/tests/mocks/` và đồng hồ giả cố định (`mock_hw::g_millis`, không dùng `sleep`, không gọi mạng thật).
   - Kết quả mong đợi lấy trực tiếp từ `contracts/asyncapi.yaml` và tiêu chí nghiệm thu OOP-33 (không chép từ mã nguồn).
3. **Kiểm tra phần cứng (`generate_artifacts.py`):**
   - Truy vấn `Win32_PnPEntity` ghi lại toàn bộ cổng COM/Serial hiện diện tại thời điểm kiểm thử (`HARDWARE-BLOCKER/serial-probe.log`) làm bằng chứng khách quan cho trạng thái `BLOCKED` của 6 ca cần bo ESP32-S3 thật.

---

## 4. Kết quả theo ca kiểm thử

### 4.1. Bảng kết quả tổng hợp (khớp 1:1 với `test-results.csv`)

| Mã ca / `Execution_ID` | Yêu cầu | Dữ liệu và kỳ vọng | Kết quả thực tế | Trạng thái / Bằng chứng |
|---|---|---|---|---|
| `TC-INFRA-06.01`<br>`EXE-OOP-68-20270101-01-0001` | `SW-ENV-004`; `COM-001`; `COM-002`; `NFR-SEC-001`; `CON-MICRO-003` | 4 biến thể trên cổng 8883: A (đúng CA + `localhost`) gửi được; B (đúng CA + `khong-co.example` qua `--add-host`) lỗi hostname; C (TLS không CA) lỗi chứng chỉ; D (plain TCP) không kết nối được. | 4/4 biến thể đạt: A `exit=0` và subscriber nhận được bản tin; B `exit=14` (`host name verification failed`); C `exit=14` (`certificate verify failed`, paho `SSLCertVerificationError`); D `exit=14`, paho không nối được, raw plain-TCP bị từ chối (`wrong version number` trong broker log). | **PASSED**<br>`EV-01`, `EV-02` |
| `TC-OOP33-BROKER-01`<br>`EXE-OOP-68-20270101-01-0002` | `NFR-SEC-001`; `FR-DEV-002`; `FR-MON-001`; `COM-001`; `COM-002` | 7 hạng mục: chặn anonymous, chặn sai mật khẩu MAC, chặn CA giả, xác minh `MQTT_TLS_EXTRA_SAN`, cô lập ACL giữa 2 MAC (`441BF6FDCA24` vs `552CA7EDDB35`), hợp đồng 4 payload AsyncAPI, validation `MQTT_NODE_ACCOUNTS`. | 7/7 hạng mục đạt: chặn anonymous & sai mật khẩu (`rc=5`); chặn CA giả (`CERTIFICATE_VERIFY_FAILED`); chấp nhận DNS trong SAN và từ chối DNS ngoài SAN; `MAC-A` publish đủ 4 topic của mình và nhận lệnh của mình, 0 tin rò chéo MAC/self-command/wildcard; 4/4 payload hợp lệ `contracts/asyncapi.yaml`; entrypoint từ chối 3/3 mẫu `MQTT_NODE_ACCOUNTS` sai dạng. | **PASSED**<br>`EV-03`, `EV-04`, `EV-05` |
| `UT-FW-CORE`<br>`EXE-OOP-68-20270101-01-0003` | `FR-DEV-002`; `FR-MON-001`; `NFR-SEC-001` | 9 mục unit test C++ (`UT-FW-01`..`06`, `UT-FW-08`..`10`) biên dịch trực tiếp mã `firmware/esp32-iot/` đạt toàn bộ assertion. | 9/9 mục đạt (`compile_rc=0`): hợp đồng topic/CRC-16/TLS mode, NVS mặc định `tls=ca` & clamp `15..30s` & `portal_pass` bền vững, CLI đổi WiFi & che mật khẩu `***`, Portal Digest Auth & `/api/status` `no-store` không lộ mật khẩu & chống XSS, thiếu CA không hạ `insecure` & backoff 30s/mũ, heartbeat 600s (`hb_sec=20s`) đạt 100%, UART CRC-16, WiFi SoftAP fallback 15s/30s/180s, NTP guard. | **PASSED**<br>`EV-06`, `EV-07` |
| `UT-FW-HB-EDGE`<br>`EXE-OOP-68-20270101-01-0004` | `FR-DEV-002` | Giá trị biên `hb_sec = 15s` (biên dưới hợp lệ trong `contracts/asyncapi.yaml`) khi TLS handshake mất `3000 ms` + subscribe `200 ms`: khoảng cách giữa HB#1 và HB#2 phải nằm trong `[15,0; 30,0]` giây. | **Không đạt:** HB#1 gửi tại `13200 ms`, HB#2 gửi tại `25000 ms` → `delta = 11,8 giây` (< `15,0 giây`). Nguyên nhân: `esp32-iot.ino:669` gán `gLastHeartbeatMs = now` (chụp tại dòng 644 trước `gMqtt.connect()` dòng 660 và `gMqtt.subscribe()` dòng 665) thay vì `millis()` sau khi `publishHeartbeat()` xong. | **FAILED**<br>`EV-06`, `EV-07` |
| `TC-DEV-04.02`<br>`EXE-OOP-68-20270101-01-0005` | `FR-DEV-002`; `NFR-REL-003`; `FR-MON-002` | Rút nguồn USB/adapter 1 bo thật 3 lần; web báo `Offline` cả 3/3 lần trong ≤ 95 giây (V-14). | Chưa thể thực thi do không có bo ESP32-S3 thật kết nối máy kiểm thử. | **BLOCKED**<br>`EV-08` |
| `TC-OOP33-01`<br>`EXE-OOP-68-20270101-01-0006` | `FR-MON-001`; `FR-DEV-002`; `NFR-SEC-001` | Bo thật hiện `Online` trên Web trong ≤ 30 giây, số đo 4 kênh khớp Serial log và lưu vào đúng `AO-A`, 0 bản ghi lẫn sang `AO-B`. | Chưa thể thực thi do không có bo ESP32-S3 thật kết nối máy kiểm thử. | **BLOCKED**<br>`EV-08` |
| `TC-OOP33-02`<br>`EXE-OOP-68-20270101-01-0007` | `FR-DEV-002` | Theo dõi bo thật 10 phút (`600s`): 100% khoảng cách hai heartbeat liên tiếp thuộc `[15, 30]` giây và 100% bản tin đúng `contracts/asyncapi.yaml`. | Chưa thể thực thi trên bo thật. Đã chuẩn bị sẵn `hardware_verifier.py heartbeat-watch`. Lưu ý rủi ro biên `hb_sec = 15s` đã phát hiện ở `UT-FW-07`. | **BLOCKED**<br>`EV-08` |
| `TC-OOP33-03`<br>`EXE-OOP-68-20270101-01-0008` | `NFR-SEC-001`; `FR-DEV-002` | Sai mật khẩu MQTT, sai CA (và thiếu CA), sai tên miền/SAN trên bo thật đều không kết nối được, không hạ `insecure`, bo không treo/reset. | Chưa thể thực thi trên bo thật để xác minh watchdog/không treo phần cứng. Phần broker đã đạt ở `TC-OOP33-BROKER-01` và logic firmware đã đạt ở `UT-FW-05`. | **BLOCKED**<br>`EV-08` |
| `TC-OOP33-04`<br>`EXE-OOP-68-20270101-01-0009` | `FR-DEV-002` | Tắt bật điểm phát WiFi riêng 5 lần; 5/5 lần bo tự nối lại WiFi + MQTTS không cần reset, ghi thời gian từng lần. | Chưa thể thực thi do không có bo ESP32-S3 thật và điểm phát WiFi riêng. Đã chuẩn bị sẵn `hardware_verifier.py wifi-flap`. | **BLOCKED**<br>`EV-08` |
| `TC-OOP33-05`<br>`EXE-OOP-68-20270101-01-0010` | `FR-DEV-002`; `NFR-SEC-001` | Đổi WiFi trên bo thật không cần nạp lại firmware, bền vững qua reboot, `/api/status` không lộ mật khẩu. | Chưa thể thực thi do không có bo ESP32-S3 thật. Logic NVS/CLI/Portal đã đạt ở `UT-FW-02`, `UT-FW-03`, `UT-FW-04`; đã chuẩn bị sẵn `hardware_verifier.py check-portal`. | **BLOCKED**<br>`EV-08` |

### 4.2. Chi tiết 10 mục Unit Test firmware C++ (`firmware/esp32-iot/tests/test_esp32_oop33.cpp`)

| Mã | Nhóm CSV | Nội dung kiểm | Kết quả |
|---|---|---|---|
| `UT-FW-01` | `UT-FW-CORE` | `protocol_contract.h`: hằng số, 5 topic MQTT, `parseTlsMode`, `parseDataMode`, `crc16Ccitt("123456789")==0x29B1`, `isValidSafetyMintermMask` | **PASSED** |
| `UT-FW-02` | `UT-FW-CORE` | `config_store.cpp`: mặc định `tlsMode=VerifyCA`, port 8883, clamp biên `hb_sec` (`5→15`, `90→30`), `portal_pass` 10 ký tự bền vững qua `reset()`, lưu `seq` | **PASSED** |
| `UT-FW-03` | `UT-FW-CORE` | `serial_cli.cpp`: `set wifi` hỗ trợ khoảng trắng, từ chối `hb=14`/`31` và `port=0`, che mật khẩu WiFi/MQTT thành `***` trên CLI và `status` | **PASSED** |
| `UT-FW-04` | `UT-FW-CORE` | `portal_web.cpp`: LAN bắt buộc Digest Auth (`401`), `/api/status` có `no-store` và không rò mật khẩu, `/save` đổi WiFi & cảnh báo thiếu CA, chống XSS, bảo vệ trùng dải `192.168.4.x` | **PASSED** |
| `UT-FW-05` | `UT-FW-CORE` | `esp32-iot.ino`: `tls=ca` thiếu CA không gọi `connect()` và không hạ `setInsecure()`; user mặc định là MAC 12-hex; auth backoff `30s` vẫn tự thử lại; TLS backoff mũ `2→4→8→16→30s` không nhầm `rc` cũ | **PASSED** |
| `UT-FW-06` | `UT-FW-CORE` | `esp32-iot.ino`: chạy 600 giây (`hb_sec=20s`, handshake `0,5s`) — gửi đủ 29–32 gói QoS 0, `retain=false`, đúng schema `MqttHeartbeat`, `uptimeSec` đơn điệu, 100% `delta ∈ [15, 30]s` | **PASSED** |
| `UT-FW-07` | `UT-FW-HB-EDGE` | `esp32-iot.ino`: giá trị biên `hb_sec=15s` với TLS handshake `3,0s` + subscribe `0,2s` → đo `HB#1@13200ms`, `HB#2@25000ms` (`delta = 11,8s < 15s`) | **FAILED** |
| `UT-FW-08` | `UT-FW-CORE` | `uart_bridge.cpp`: xác minh khung CRC-16 đúng/sai, tương thích JSON thuần, chống tràn dòng > 2048 byte | **PASSED** |
| `UT-FW-09` | `UT-FW-CORE` | `esp32-iot.ino`: `pollWifi()` gọi `reconnect()` ở 15s, bật SoftAP fallback ở 30s, tự đóng SoftAP sau 180s không có hoạt động khi WiFi phục hồi | **PASSED** |
| `UT-FW-10` | `UT-FW-CORE` | `esp32-iot.ino`: NTP guard không gửi telemetry giả năm 1970 khi chưa có NTP nhưng vẫn gửi heartbeat; sau khi có NTP gửi telemetry `recordedAt` ISO 8601 UTC (`Z`) | **PASSED** |

---

## 5. Lỗi, phụ thuộc và kiểm thử lại

### 5.1. Lỗi sản phẩm phát hiện (`FAILED`)

> Theo quy định Sprint 3 (`docs/testing/README.md` và mô tả OOP-68), **không tạo Bug trên Jira trong sprint này**; lỗi được ghi nhận tại đây để Test Lead gom vào báo cáo tuần 3 và tạo task sửa lỗi ở repo `aquacare-oosd` vào đầu Sprint 4.

| Mã tạm / Loại | Liên kết | Ảnh hưởng và nguyên nhân đã xác minh | Hướng xử lý / Kiểm thử lại |
|---|---|---|---|
| **Lỗi #1 (Sản phẩm — `FAILED`)** | Task tính năng: `OOP-33`<br>Ca: `UT-FW-HB-EDGE` (`UT-FW-07`)<br>CSV: [`EXE-OOP-68-20270101-01-0004`](RUN-OOP-68-20270101-01/test-results.csv)<br>Log: [execution.log](RUN-OOP-68-20270101-01/UT-FW/execution.log), [evidence.json](RUN-OOP-68-20270101-01/UT-FW/evidence.json), [results.json](RUN-OOP-68-20270101-01/UT-FW/results.json) | **Tái hiện:** Chạy `python firmware/esp32-iot/tests/run_host_tests.py --out-dir docs/testing/sprint-3/oop-68/RUN-OOP-68-20270101-01/UT-FW` (chương trình test C++ và runner cùng thoát mã `1`). Cấu hình `hb_sec = 15` (giá trị biên hợp lệ theo `contracts/asyncapi.yaml`: 15–30s), mô phỏng TLS RSA-2048 handshake 3,0s + subscribe 0,2s.<br>**Kết quả thực tế:** `HB#1` phát ở `13200 ms`, `HB#2` phát ở `25000 ms`, khoảng cách chỉ còn **`11,8 giây` < `15,0 giây`** (lệch `contracts/asyncapi.yaml` và tiêu chí `TC-OOP33-02`). Ngay cả với mặc định `hb_sec = 20s`, nếu mạng yếu khiến TLS handshake (timeout 8s) + subscribe mất > 5s thì cặp heartbeat đầu tiên cũng tụt dưới 15s.<br>**Nguyên nhân gốc:** Trong `firmware/esp32-iot/esp32-iot.ino:644` biến `now = millis()` được chụp **trước** hai lệnh mạng blocking `gMqtt.connect(...)` (dòng 660) và `gMqtt.subscribe(...)` (dòng 665), sau đó dòng 669 gán `gLastHeartbeatMs = now;` thay vì `gLastHeartbeatMs = millis();` sau `publishHeartbeat()`. *(Các tệp log `UT-FW` gốc được giữ nguyên; lý do đính chính số dòng nguồn đã ghi trong cột `Notes` của CSV).* | **Trạng thái:** giữ `FAILED` (không tạo Bug trong Sprint 3).<br>**Người theo dõi:** Nguyễn Sun Sin (QA phụ trách OOP-68; chuyển Test Lead Trần Văn Thái gom vào báo cáo tuần 3 để tạo task sửa lỗi ở repo `aquacare-oosd`).<br>**Sprint xử lý:** **Sprint 4** (đổi dòng 669 thành `gLastHeartbeatMs = millis();`).<br>**Kiểm thử lại:** sau khi đồng bộ bản sửa, chạy lại `python firmware/esp32-iot/tests/run_host_tests.py --out-dir docs/testing/sprint-3/oop-68/<RUN_MỚI>/UT-FW` (kỳ vọng mã thoát `0` và `delta >= 15,0s`), ghi dòng CSV mới tham chiếu `EXE-OOP-68-20270101-01-0004`. |

### 5.2. Lưu ý và rủi ro phát hiện qua rà soát tĩnh (ghi nhận để theo dõi khi chạy bo thật / Sprint 4)

1. **Rủi ro trễ nối lại MQTT khi tắt/bật WiFi ngắn (`TC-OOP33-04`) — `firmware/esp32-iot/esp32-iot.ino:598–601`:** Khi `pollWifi()` phát hiện mất WiFi (`!connected && gWifiWasConnected`), firmware chỉ in log và không chủ động gọi `gMqtt.disconnect()`. Nếu mạng WiFi tắt/bật nhanh (10–20s), phiên TCP/TLS cũ có thể ở trạng thái half-open khiến `gMqtt.connected()` vẫn tạm thời trả `true` lúc WiFi vừa nối lại, làm chậm việc khôi phục MQTTS cho tới khi keepalive/publish kế tiếp báo lỗi.
2. **Nhạy khoảng trắng trong `MQTT_NODE_ACCOUNTS` — `infra/mosquitto/docker-entrypoint.sh:23`:** Khác với `MQTT_TLS_EXTRA_SAN` có `sed` bỏ khoảng trắng đầu/cuối mỗi phần tử, vòng lặp phân tách `MQTT_NODE_ACCOUNTS` không trim khoảng trắng; nếu người vận hành viết `MAC1:pass1, MAC2:pass2` (có dấu cách sau dấu phẩy) thì container broker sẽ thoát mã 1.
3. **Cảnh báo biên dịch GCC `-Wformat-truncation` — `firmware/esp32-iot/esp32-iot.ino:131`:** `formatIsoUtcNow()` dùng `char buf[32]` với `snprintf(..., "%04d-...", ...)` phát sinh cảnh báo biên dịch (xem `UT-FW/execution.log`); an toàn với giá trị `tm` hợp lệ nhưng nên chuẩn hóa kiểu/kích thước buffer để build sạch cảnh báo.
4. **CRLF trên Windows khi build `infra/mosquitto/`:** Khi clone/checkout trên Windows với `core.autocrlf=true`, `docker-entrypoint.sh` và `healthcheck.sh` bị chuyển sang CRLF dẫn tới lỗi `exec /usr/local/bin/docker-entrypoint.sh: no such file or directory` nếu build Docker trực tiếp mà không chuẩn hóa LF (nên thêm `*.sh text eol=lf` trong `.gitattributes` ở repo OOSD).

### 5.3. Phụ thuộc bị chặn (`BLOCKED`) và điều kiện chạy lại

- **Phạm vi bị chặn:** 6 ca phần cứng `TC-DEV-04.02`, `TC-OOP33-01`, `TC-OOP33-02`, `TC-OOP33-03`, `TC-OOP33-04`, `TC-OOP33-05` (`EXE-OOP-68-20270101-01-0005` .. `0010`).
- **Nguyên nhân:** Thiếu thiết bị vật lý tại máy kiểm thử — không có bo ESP32-S3-N16R8 cắm USB (xác minh bằng `HARDWARE-BLOCKER/serial-probe.log`) và chưa có điểm phát WiFi riêng để tắt/bật độc lập. Đây là **thiếu môi trường phần cứng**, không phải lỗi công cụ kiểm thử.
- **Điều kiện cần để tiếp tục:**
  1. Bàn giao 01 bo ESP32-S3-N16R8 đã nạp firmware `esp32-0.1.0` từ commit OOP-33 (`de6df9e225449b9ed178376460c9b84062af8eaa`) cùng cáp USB/adapter 1 (không nối tải, tháo adapter 2).
  2. Chuẩn bị 01 điểm phát WiFi 2.4 GHz riêng (hotspot/router) và 01 WiFi phụ `SSID_B` cho `TC-OOP33-05`, cùng hệ thống AquaCare (Mosquitto TLS 8883, `svc-pond-config`, `svc-iot-device`, Kong, Web) đang chạy.
  3. Chạy lại bằng hướng dẫn trong [tests/sprint-3/oop-68/README.md](../../../../tests/sprint-3/oop-68/README.md) và `tests/sprint-3/oop-68/hardware_verifier.py`, ghi dòng `Execution_ID` mới vào đợt chạy kế tiếp.

---

## 6. Bằng chứng và khả năng truy vết

Mọi tệp bằng chứng nằm trong thư mục `docs/testing/sprint-3/oop-68/RUN-OOP-68-20270101-01/` và đã được băm SHA-256 trong `SHA256SUMS.json`. Tất cả mật khẩu động đã được che (`***REDACTED***`), không có khóa riêng hay chứng chỉ mật nào trong repo.

| Mã | Tệp / Nguồn / Thời điểm | Nội dung xác nhận |
|---|---|---|
| `EV-01` | [RUN-OOP-68-20270101-01/TC-INFRA-06.01/execution.log](RUN-OOP-68-20270101-01/TC-INFRA-06.01/execution.log)<br>`2027-01-01T14:32:14+07:00` → `14:32:33+07:00` | Nhật ký chạy `mosquitto_pub`, `paho-mqtt`, raw TCP probe và metadata chứng chỉ công khai (subject, issuer, SAN, SHA-256 fingerprint) cho 4 biến thể A/B/C/D của `TC-INFRA-06.01`. |
| `EV-02` | [RUN-OOP-68-20270101-01/TC-INFRA-06.01/evidence.json](RUN-OOP-68-20270101-01/TC-INFRA-06.01/evidence.json)<br>`2027-01-01T14:32:33+07:00` | Dữ liệu có cấu trúc toàn bộ mã thoát, stdout/stderr và kết luận 4 biến thể `TC-INFRA-06.01`. |
| `EV-03` | [RUN-OOP-68-20270101-01/TC-OOP33-BROKER-01/execution.log](RUN-OOP-68-20270101-01/TC-OOP33-BROKER-01/execution.log)<br>`2027-01-01T14:32:33+07:00` → `14:32:50+07:00` | Tóm tắt 7/7 hạng mục đạt của `TC-OOP33-BROKER-01` (anonymous, sai mật khẩu, sai CA, SAN mở rộng, ma trận ACL 2 MAC, AsyncAPI contract, validation entrypoint). |
| `EV-04` | [RUN-OOP-68-20270101-01/TC-OOP33-BROKER-01/evidence.json](RUN-OOP-68-20270101-01/TC-OOP33-BROKER-01/evidence.json)<br>`2027-01-01T14:32:50+07:00` | Chi tiết ma trận ACL, mã lý do CONNACK (`rc=5`), lỗi TLS (`SSLCertVerificationError`), kiểm định 4 payload AsyncAPI và 3 mẫu `MQTT_NODE_ACCOUNTS` sai dạng. |
| `EV-05` | [RUN-OOP-68-20270101-01/TC-OOP33-BROKER-01/mosquitto.log](RUN-OOP-68-20270101-01/TC-OOP33-BROKER-01/mosquitto.log)<br>`2027-01-01T14:32:50+07:00` | Nhật ký Mosquitto broker (đã lọc bí mật) xác nhận các kết nối hợp lệ theo MAC, từ chối `not authorised`, `unknown ca` và `wrong version number` (plain TCP trên 8883). |
| `EV-06` | [RUN-OOP-68-20270101-01/UT-FW/execution.log](RUN-OOP-68-20270101-01/UT-FW/execution.log)<br>`2027-01-01T15:14:41+07:00` → `15:14:52+07:00` | Nhật ký biên dịch `g++ -std=c++17` (`compile_rc=0`) và kết quả chạy 10 mục `UT-FW-01`..`10` (9 PASSED, 1 FAILED ở `UT-FW-07`, `run_rc=1`). |
| `EV-07` | [RUN-OOP-68-20270101-01/UT-FW/evidence.json](RUN-OOP-68-20270101-01/UT-FW/evidence.json); [results.json](RUN-OOP-68-20270101-01/UT-FW/results.json)<br>`2027-01-01T15:14:52+07:00` | JSON chi tiết từng mục unit test, phiên bản trình biên dịch và thông số đo `HB#1@13200ms, HB#2@25000ms -> delta=11.8s` của `UT-FW-07`. |
| `EV-08` | [RUN-OOP-68-20270101-01/HARDWARE-BLOCKER/serial-probe.log](RUN-OOP-68-20270101-01/HARDWARE-BLOCKER/serial-probe.log); [environment.json](RUN-OOP-68-20270101-01/environment.json)<br>`2027-01-01T15:14:52+07:00` | Kết quả dò cổng `Win32_PnPEntity` chứng minh không có bo ESP32-S3 kết nối USB tại máy kiểm thử; thông tin build/môi trường đầy đủ. |
| `EV-09` | [RUN-OOP-68-20270101-01/test-results.csv](RUN-OOP-68-20270101-01/test-results.csv); [SHA256SUMS.json](RUN-OOP-68-20270101-01/SHA256SUMS.json)<br>`2027-01-01T20:33:23+07:00` | Nhật ký thực thi CSV 10 dòng chuẩn 27 cột (UTF-8 BOM, CRLF, đã cập nhật số dòng `esp32-iot.ino` và `Notes` theo review PR #34) và bảng mã băm SHA-256 kiểm toàn vẹn toàn bộ 11 tệp bằng chứng. |

---

## 7. Điều kiện chốt và bàn giao

### Đối chiếu tiêu chí hoàn tất của OOP-68
- [x] **Tính độc lập người test:** Người thực hiện kiểm thử (Nguyễn Sun Sin) khác hoàn toàn người viết OOP-33 (Trần Văn Thái, Trần Văn Ngọc Thắng).
- [x] **Không sửa mã sản phẩm và không sửa CSV chung:** Chỉ thêm tệp trong `docs/testing/sprint-3/oop-68/`, `tests/sprint-3/oop-68/` và `firmware/esp32-iot/tests/`; tệp `docs/testing/test-results.csv` chung giữ nguyên.
- [x] **An toàn & bảo mật dữ liệu:** Không có mật khẩu MQTT, mật khẩu WiFi hay chứng chỉ/khóa riêng trong git, log hoặc tệp JSON.
- [x] **Bàn giao hồ sơ & mã test đúng vị trí:** CSV + bằng chứng tại `docs/testing/sprint-3/oop-68/RUN-OOP-68-20270101-01/`, báo cáo Word chuẩn mẫu tại [REPORT.docx](REPORT.docx) (kèm bản Markdown đồng bộ `REPORT.md`), mã test tích hợp & đặc tả 5 ca mới tại `tests/sprint-3/oop-68/`, unit test firmware C++ tại `firmware/esp32-iot/tests/` theo `README-TEST.md`.
- [x] **Xử lý ca lỗi đúng quy trình Sprint 3:** Ghi `FAILED` trong CSV (`EXE-OOP-68-20270101-01-0004`) và mô tả chi tiết lỗi `UT-FW-07` kèm người theo dõi và Sprint 4 tại mục 5, không tạo Bug Jira trong sprint này.
- [ ] **Chưa hoàn tất phần cứng thật (phần còn mở):** 6 ca `TC-DEV-04.02`, `TC-OOP33-01`..`TC-OOP33-05` đang `BLOCKED` do chưa có bo ESP32-S3-N16R8 thật và điểm phát WiFi riêng. Cần cấp thiết bị để chạy lượt `RUN-OOP-68-<ngày>-02` nhằm kết luận phần hệ thống trên bo thật.

| Mục rà soát | Thông tin ghi nhận |
|---|---|
| Đề xuất của người lập | **Chốt có điều kiện** cho hồ sơ đợt 1 (`RUN-OOP-68-20270101-01`) để duyệt PR #34 vào `sprint-3`; giữ mở phần kiểm thử trên bo thật (`6 ca BLOCKED`) sang lượt chạy khi có bo ESP32-S3, và tạo task sửa lỗi `esp32-iot.ino:669` (`UT-FW-07`) đầu Sprint 4. |
| Kết quả rà soát | `PENDING` |
| Người rà soát / thời điểm | Trần Văn Thái (đã gửi lại bản `v1.2` sau khi khắc phục review vòng 2 ngày `01/01/2027`; chưa phê duyệt) |
| Ý kiến / điều kiện còn mở | Đã đính chính số dòng nguồn `esp32-iot.ino` (`644`/`660`/`665`/`669` và `598–601`, giữ nguyên log `UT-FW` gốc), ghi rõ lý do đính chính và lý do ghi đè lượt 15:14 vào `Notes` của CSV, siết chặt ngưỡng số bản tin tối thiểu của `hardware_verifier.py heartbeat-watch` theo `TC-OOP33-02` và bổ sung lệnh `offline-watch` cho `TC-DEV-04.02`. Chờ rà soát lại hồ sơ `v1.2` và kế hoạch bàn giao bo ESP32-S3 thật. |

---

## Phụ lục và tài liệu tham chiếu

- Đặc tả 5 ca viết thêm và ca tích hợp broker: [tests/sprint-3/oop-68/test-cases.md](../../../../tests/sprint-3/oop-68/test-cases.md)
- Hướng dẫn chạy lại (không bo & có bo): [tests/sprint-3/oop-68/README.md](../../../../tests/sprint-3/oop-68/README.md)
- Hướng dẫn và mã unit test firmware C++: [firmware/esp32-iot/tests/README.md](../../../../firmware/esp32-iot/tests/README.md)
- Bộ ca chuẩn tham chiếu: [docs/testing/test-cases/INFRA.md](../../test-cases/INFRA.md#tc-infra-0601), [docs/testing/test-cases/DEV.md](../../test-cases/DEV.md#tc-dev-0402)
- Quy ước ghi nhận kết quả và xử lý lỗi: [docs/testing/README.md](../../README.md), [README-TEST.md](../../../../README-TEST.md)
- Hợp đồng bất đồng bộ đối chiếu: [contracts/asyncapi.yaml](../../../../contracts/asyncapi.yaml)
