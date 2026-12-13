# Ma Trận Phân Công Trách Nhiệm (RACI Matrix)

## Thông Tin Tài Liệu

| Trường thông tin | Giá trị |
|------------------|---------|
| **Tên dự án** | AquaCare – Nền tảng IoT và Thị giác máy tính có thể cấu hình hỗ trợ giám sát, cho ăn thích ứng và quản lý thiết bị trong nuôi trồng thủy sản |
| **Mã tài liệu** | AQUACARE-PM-RACI-2026 |
| **Phiên bản** | 1.2 |
| **Ngày ban hành** | 13/12/2026 |
| **Quy mô đội ngũ** | **06 thành viên cốt lõi (`M1` – `M6`)** + Cố vấn học thuật (`GVHD`) |
| **Khung thời gian áp dụng** | **08 tuần** (**8 Sprint Agile Scrum × 1 tuần/Sprint**) |
| **Kiến trúc hệ thống** | **Microservices** (`api-gateway`, `event-bus`, 7 container dịch vụ cô lập Schema) & Dual-MCU Edge |
| **Tài liệu liên kết** | Đồng bộ 1-1 với [WBS.md](./WBS.md) v1.2 và [SRS.md](./SRS.md) v1.3 |

---

## 1. Quy Ước Mô Hình RACI & Nguyên Tắc Quản Trị

### 1.1 Định nghĩa các mức trách nhiệm
- **`R` – Responsible (Trực tiếp thực thi):** Thành viên trực tiếp thực hiện công việc kỹ thuật/nghiệp vụ để tạo ra sản phẩm bàn giao. Một công việc có thể có một hoặc nhiều thành viên cùng đóng vai trò `R`.
- **`A` – Accountable (Chịu trách nhiệm giải trình cuối cùng & Phê duyệt nội bộ):** Người chịu trách nhiệm cao nhất về tính đúng đắn, chất lượng và hạn chót của đầu việc đó, có quyền ký duyệt hoàn thành (*Definition of Done*).
- **`A/R` – Accountable & Responsible (Chủ trì kiêm Trực tiếp thực thi chính):** Áp dụng trong mô hình nhóm kỹ thuật tinh gọn 6 người khi trưởng phân hệ vừa là người trực tiếp xây dựng mô-đun hạt nhân vừa chịu trách nhiệm giải trình đầu ra của gói việc đó.
- **`C` – Consulted (Tham vấn hai chiều):** Thành viên có chuyên môn liên đới được hỏi ý kiến, cùng thống nhất hợp đồng giao diện (API, MQTT Payload, Sơ đồ chân cắm) hoặc rà soát chéo (*Code/Hardware Review*) trước khi chốt.
- **`I` – Informed (Được thông báo một chiều):** Thành viên hoặc bên liên quan được cập nhật kết quả/trạng thái sau khi đầu việc hoàn tất hoặc thay đổi phiên bản.

### 1.2 Ba Quy Tắc Vàng Bắt Buộc Trong Dự Án 8 Tuần
1. **Quy tắc Duy nhất một `A` (Exactly-One-Accountable Rule):** Mỗi dòng công việc chỉ có **duy nhất 01 người** mang chữ `A` (dạng `A` hoặc `A/R`) để triệt tiêu tình trạng đùn đẩy trách nhiệm hoặc nghẽn phê duyệt kép khi chạy nước rút 8 tuần.
2. **Quy tắc Tối thiểu một `R` (At-Least-One-Responsible Rule):** Không có đầu việc nào chỉ có người duyệt mà thiếu người trực tiếp thực thi.
3. **Quy tắc Tham vấn Tinh gọn (Lean Consultation Rule):** Chỉ gán `C` cho những thành viên có giao diện tích hợp trực tiếp với đầu việc đó nhằm giữ thời gian phản hồi review kỹ thuật không quá `12 giờ` làm việc.

---

## 2. Hồ Sơ Vai Trò Nhóm 6 Thành Viên & Cố Vấn (`M1` – `M6` & `GVHD`)

| Mã vai trò | Họ tên | Chức danh trong dự án | Phạm vi chịu trách nhiệm giải trình (`A`) cốt lõi |
|------------|-----------------------------|-----------------------|---------------------------------------------------|
| **`M1`** | Trần Văn Thái (Trưởng nhóm) | **Trưởng nhóm & Kiến trúc sư Microservices** (*PM & System Architect*) | Kiến trúc 7 Microservices, `api-gateway` & `event-bus`, hợp đồng OpenAPI/AsyncAPI, bảng chân trị **Decoder + OR gate**, điều phối **8 Sprint × 1 tuần**, thực nghiệm 2 ao & bài báo khoa học. |
| **`M2`** | *Chốt tại Sprint Planning 1* | **Kỹ sư Phần cứng & Firmware STM32** (*Hardware & STM32 Engineer*) | Lắp ráp bo mạch PCB chuẩn hóa & đầu cắm phân cực, firmware STM32 đọc 4 cảm biến, mặt nạ `Disable` kênh ADC, điều khiển 3 rơ-le & `hardware pulse timeout`. |
| **`M3`** | *Chốt tại Sprint Planning 1* | **Kỹ sư IoT ESP32, OTA & `svc-iot-device`** (*ESP32, IoT Service & Media Engineer*) | Kết nối ESP32 MQTTS, Heartbeat, đệm Flash `>= 72h`, container `svc-iot-device` đồng bộ lũy đẳng, Bootloader Dual-bank OTA Rollback & Media Gateway WebRTC. |
| **`M4`** | *Chốt tại Sprint Planning 1* | **Kỹ sư Microservices AI & Thị giác** (*AI, CV & RAG Services Engineer*) | Container `svc-feeding-vision` (CV cá/viên thức ăn, *Micro-bait* 4 bước) và container `svc-ai-rag` (Time-series ML, `pgvector` SOP & RAG Chatbot có Circuit Breaker). |
| **`M5`** | *Chốt tại Sprint Planning 1* | **Kỹ sư Core Microservices & Farmer SPA** (*Core Services & Farmer UI Engineer*) | Container `svc-identity`, `svc-pond-config`, `svc-notification` (cô lập Schema & Outbox), API phát hành OTA và giao diện SPA cổng Người nuôi (`Hide/Disable`, Chart). |
| **`M6`** | *Chốt tại Sprint Planning 1* | **Kỹ sư Commerce Microservice & QA Lead** (*Commerce/Ops Service & QA Lead*) | Container `svc-commerce-ops` (Saga đơn hàng/kho/bảo hành), UI Storefront + Admin + 4 Cổng Nhân sự, chủ trì kiểm thử Contract, Fault Isolation & E2E (`TC-*`). |
| **`GVHD`** | Giảng viên hướng dẫn | **Cố vấn Học thuật & Hội đồng Thẩm định** (*Academic Advisor*) | Tham vấn định hướng kiến trúc Microservices/phương pháp nghiên cứu tại các mốc lớn và nghiệm thu chất lượng học thuật của đồ án / bài báo. |

> Danh sách 6 thành viên kèm MSSV nằm ở [README](../README.md#7-thành-viên-nhóm). Ngoài `M1` là trưởng nhóm, việc gán `M2`–`M6` cho từng người sẽ được chốt ở buổi Sprint Planning đầu tiên và cập nhật vào bảng trên.

### Sơ Đồ Luồng Phối Hợp Theo Ranh Giới Microservices Giữa 6 Thành Viên

```mermaid
flowchart LR
    M1["M1: PM & Microservices Arch<br/>(Gateway, Event Bus, 8 Sprints)"]
    M2["M2: Hardware & STM32<br/>(PCB phân cực, ADC, Relay)"]
    M3["M3: ESP32, svc-iot-device<br/>& Media GW (Flash, OTA, WebRTC)"]
    M4["M4: svc-feeding-vision &<br/>svc-ai-rag (CV, ML, RAG)"]
    M5["M5: svc-identity/pond/notif<br/>& Farmer SPA (Hide/Disable)"]
    M6["M6: svc-commerce-ops, 5 Staff<br/>Portals & Contract/E2E QA"]

    M1 <-->|"OpenAPI / AsyncAPI & CI/CD"| M3
    M1 <-->|"Bảng chân trị Decoder+OR & Bài báo"| M4
    M1 <-->|"API Gateway & 7 Isolated Schemas"| M5
    M1 <-->|"Contract Test & Fault Isolation"| M6
    M1 <-->|"Tiến độ Sprint 1 Tuần"| M2

    M2 <-->|"Giao tiếp UART/SPI CRC<br/>& Dual-MCU OTA"| M3
    M3 <-->|"Domain Events (Mask, Alert)<br/>& WebRTC Token"| M5
    M3 -->|"Khung hình Camera &<br/>Internal Snapshot API"| M4
    M4 <-->|"Events Dự báo ML &<br/>Gateway API RAG"| M5
    M5 <-->|"Saga Events (DeviceProvisioned)<br/>& Shared UI Kit"| M6
    M6 -->|"Kiểm thử Chịu lỗi & 2 Bể mẫu"| M2
```

---

## 3. Ma Trận RACI Chi Tiết Theo 30 Gói Công Việc WBS (8 Sprint × 1 Tuần)

| Mã WBS | Hạng mục công việc & Sản phẩm bàn giao (Chuẩn Microservices) | Sprint | `M1` (PM/Arch) | `M2` (HW/STM32) | `M3` (ESP32/IoT) | `M4` (AI Svcs) | `M5` (Core/Farmer) | `M6` (Biz/QA) | `GVHD` (Cố vấn) |
|--------|--------------------------------------------------------------|:------:|:--------------:|:---------------:|:----------------:|:--------------:|:------------------:|:-------------:|:---------------:|
| **1.0** | **GÓI 1: KIẾN TRÚC MICROSERVICES, HỢP ĐỒNG API/EVENT & PCB** | **S1** | | | | | | | |
| `1.1` | Khảo sát nghiệp vụ, Bounded Contexts & Đặc tả SRS IEEE 830 v1.3 | S1 | **A/R** | C | C | C | R | R | C |
| `1.2` | Thiết kế OOSD/UML (use case, activity, lớp từng service) & 7 Schema + DB role riêng | S1 | **A/R** | I | I | C | R | C | I |
| `1.3` | Đặc tả hợp đồng OpenAPI (`api-gateway`), AsyncAPI (`event-bus` & MQTT) | S1 | **A** | C | R | I | C | I | I |
| `1.4` | Thiết kế mạch nguyên lý PCB chuẩn hóa & Đầu cắm phân cực | S1 | **A** | R | C | I | I | I | C |
| `1.5` | Mua linh kiện, camera, máy cho ăn, bể kính & cá thí nghiệm; dựng bể thử | S1 | C | **A/R** | R | R | I | R | I |
| **2.0** | **GÓI 2: PHẦN CỨNG DUAL-MCU, FIRMWARE & `svc-iot-device`** | **S2–S3** | | | | | | | |
| `2.1` | Gia công, hàn lắp PCB Dual-MCU, bấm đầu phân cực & đo an toàn | S2 | I | **A/R** | R | I | I | C | I |
| `2.2` | Lập trình STM32 đọc 4 cảm biến, 3 Rơ-le có `hardware pulse timeout` & khóa an toàn cục bộ | S2–S3 | I | **A/R** | C | I | I | I | I |
| `2.3` | Giao tiếp UART/SPI CRC, Timer cục bộ & lệnh tắt ADC từ xa (`Disable`) | S3 | C | **A/R** | R | I | I | I | I |
| `2.4` | ESP32 MQTTS, đệm Flash `>= 72h` & container `svc-iot-device` (đồng bộ bù, so ngưỡng, WebSocket) | S2–S3 | I | C | **A/R** | I | C | I | I |
| **3.0** | **GÓI 3: CẬP NHẬT FIRMWARE OTA & TÍCH HỢP CAMERA TRỰC TIẾP** | **S3–S4** | | | | | | | |
| `3.1` | Xây dựng Bootloader Dual-bank OTA, kiểm tra SHA-256 & Rollback | S3–S4 | C | R | **A/R** | I | I | I | I |
| `3.2` | Mở rộng API phát hành OTA qua Gateway & UI kích hoạt cập nhật | S4 | I | I | C | I | **A/R** | C | I |
| `3.3` | Lắp Camera IP góc thẳng đứng & container Media Gateway WebRTC | S3–S4 | I | C | **A/R** | C | R | I | I |
| **4.0** | **GÓI 4: CORE MICROSERVICES, DASHBOARD DẠNG THẺ & STOREFRONT** | **S2–S4** | | | | | | | |
| `4.1` | Dựng `api-gateway`, container `svc-identity` (JWT/RBAC) & Đa ao gắn MAC | S2 | C | I | I | I | **A/R** | R | I |
| `4.2` | Container `svc-pond-config` (Outbox) & Card Dashboard `Hide/Disable` | S3 | C | I | I | I | **A/R** | C | I |
| `4.3` | Container `svc-notification` (Retry/DLQ), màn hình cài ngưỡng & Biểu đồ lịch sử | S3–S4 | I | I | C | I | **A/R** | C | I |
| `4.4` | Giao diện Storefront đặt mua gói thiết bị & Trung tâm bảo hành KH | S4 | I | I | I | I | C | **A/R** | I |
| **5.0** | **GÓI 5: CỤM AI MICROSERVICES (`svc-feeding-vision` & `svc-ai-rag`)** | **S2, S5–S6** | | | | | | | |
| `5.1` | Thu thập, gán nhãn dữ liệu CV cá/hạt cám & nhúng `pgvector` SOPs | S2, S4 | C | C | I | **A/R** | I | C | I |
| `5.2` | Kiểm chứng `128` dòng bảng chân trị **Decoder + OR** (4 hồ sơ an toàn) trên bản cloud & bản STM32 | S5 | **A/R** | C | I | R | I | C | C |
| `5.3` | Container `svc-feeding-vision`: CV, *Micro-bait*, xả xung, lệnh tay/hẹn giờ & Cho ăn khẩn cấp | S5–S6 | C | I | C | **A/R** | C | I | I |
| `5.4` | Mô-đun Time-series ML trong `svc-ai-rag` dự báo sớm xu hướng nước | S5–S6 | I | I | I | **A/R** | C | I | I |
| `5.5` | RAG Chatbot trong `svc-ai-rag` gọi API nội bộ có Circuit Breaker lấy số liệu ao | S6 | C | I | I | **A/R** | C | I | I |
| **6.0** | **GÓI 6: MICROSERVICE `svc-commerce-ops` & 5 CỔNG ADMIN/NHÂN SỰ** | **S5–S6** | | | | | | | |
| `6.1` | Container `svc-commerce-ops` & Cổng Admin (Đơn, Kho Serial, Analytics) | S5 | C | I | I | I | C | **A/R** | I |
| `6.2` | Cổng Nhân viên Kho quét mã vạch Serial/MAC & phát sự kiện Saga `SerialPacked` | S5 | I | C | I | I | C | **A/R** | I |
| `6.3` | Cổng KTV Giao lắp (`DeviceInstalled` Saga) & Cổng KTV Bảo trì | S6 | I | I | I | I | C | **A/R** | I |
| `6.4` | Cổng Nhân viên CSKH & Kiểm định phân quyền (RBAC trong service, DB role) | S6 | C | I | I | I | C | **A/R** | I |
| **7.0** | **GÓI 7: KIỂM THỬ CONTRACT/FAULT/E2E, THỰC NGHIỆM 2 AO & BÀI BÁO** | **S7–S8** | | | | | | | |
| `7.1` | Tích hợp hệ thống, sửa lỗi theo báo cáo kiểm thử, diễn tập Fault Isolation (`NFR-REL-004`) & Hiệu chuẩn | S7 | C | R | R | R | R | **A/R** | I |
| `7.2` | Vận hành thực nghiệm đồng thời 2 kịch bản ao (RAS & Bể ươm giống) | S7–S8 | **A/R** | R | R | R | C | R | C |
| `7.3` | Đóng gói Dataset thực nghiệm, Bài báo khoa học & Hồ sơ bảo vệ đồ án | S8 | **A/R** | C | C | R | C | C | C |
| **8.0** | **GÓI 8: QUẢN TRỊ 8 SPRINT 1 TUẦN, DOCKER CI/CD & OBSERVABILITY** | **S1–S8** | | | | | | | |
| `8.1` | Điều phối **8 Sprint × 1 tuần**, theo dõi WBS & Báo cáo tiến độ hàng tuần | S1–S8 | **A/R** | R | R | R | R | R | I |
| `8.2` | Quản trị Docker CI/CD 7 services, Healthcheck, `X-Correlation-ID` & CR | S1–S8 | **A/R** | C | C | C | C | C | I |

---

## 4. Ma Trận RACI Cho Nghi Thức Scrum 1 Tuần & Quản Trị Microservices (Governance RACI)

Bên cạnh 30 gói công việc sản xuất sản phẩm, bảng dưới đây phân định quyền hạn trong chu kỳ **Sprint 1 tuần (`Sprint 1` – `Sprint 8`)** và kiểm soát phát hành container:

| Hoạt động Quản trị / Nghi thức Scrum 1 Tuần | Tần suất | `M1` | `M2` | `M3` | `M4` | `M5` | `M6` | `GVHD` |
|---------------------------------------------|----------|:----:|:----:|:----:|:----:|:----:|:----:|:------:|
| **Họp chốt sprint & Lập kế hoạch sprint mới trên Jira (60–90 phút)** | Tối thứ 6 hằng tuần (`S1..S8`) | **A/R** | R | R | R | R | R | I |
| **Đồng bộ Nhanh Hằng ngày (Daily Standup – 15 phút)** | Hằng ngày (thứ 7 – thứ 5) | **A/R** | R | R | R | R | R | I |
| **Chốt code repo OOSD & đồng bộ sang repo test** | 12:00 thứ 5 hằng tuần | **A** | C | C | C | C | R | I |
| **Phê duyệt Đóng băng 7 DB Schemas, Hợp đồng Event & PCB (`MS-01`)** | Cuối Sprint 1 (W1) | **A** | R | R | I | R | I | C |
| **Phê duyệt Phát hành Gói Firmware OTA lên `svc-iot-device`** | Sprint 4 – Sprint 8 | C | C | **A/R** | I | R | C | I |
| **Sprint Review, Demo Container & Retrospective (`MS-01..MS-06`)** | Cuối mỗi tuần (`S1` đến `S6`) | **A/R** | R | R | R | R | R | C |
| **Ký Xác nhận Vượt qua Kiểm thử Cô lập Lỗi & E2E (`MS-07`)** | Cuối Sprint 7 (W7) | C | C | C | C | C | **A/R** | I |
| **Nghiệm thu Toàn bộ Đồ án & Bản thảo Bài báo Khoa học (`MS-08`)** | Cuối Sprint 8 (W8) | R | R | R | R | R | R | **A** |

---

## 5. Kiểm Định Cân Bằng Trách Nhiệm Theo Cột Dọc & Hàng Ngang (RACI Audit)

### 5.1 Thống Kê Phân Bổ Vai Trò Trên 30 Đầu Việc WBS

| Thành viên / Vai trò | Số đầu việc giữ `A` thuần | Số đầu việc giữ `A/R` | Số đầu việc giữ `R` thuần | Tổng đầu việc chịu trách nhiệm `A` | Tổng đầu việc trực tiếp làm `R` | Số lần Tham vấn `C` | Số lần Thông báo `I` | Tổng dòng kiểm đối | Quỹ giờ WBS |
|----------------------|:-------------------------:|:---------------------:|:-------------------------:|:----------------------------------:|:-------------------------------:|:-------------------:|:--------------------:|:------------------:|:-----------:|
| **`M1` (PM & System Arch)** | 2 | 7 | 0 | **9** | **7** | 11 | 10 | 30 / 30 | **200h** |
| **`M2` (Hardware & STM32)** | 0 | 4 | 5 | **4** | **9** | 9 | 12 | 30 / 30 | **200h** |
| **`M3` (ESP32, OTA & Media)** | 0 | 3 | 7 | **3** | **10** | 8 | 12 | 30 / 30 | **200h** |
| **`M4` (AI, CV & RAG)** | 0 | 4 | 6 | **4** | **10** | 4 | 16 | 30 / 30 | **200h** |
| **`M5` (Core Svcs & Farmer UI)** | 0 | 4 | 5 | **4** | **9** | 13 | 8 | 30 / 30 | **200h** |
| **`M6` (Ops UI & QA Lead)** | 0 | 6 | 5 | **6** | **11** | 9 | 10 | 30 / 30 | **200h** |
| **`GVHD` (Cố vấn Học thuật)** | 0 | 0 | 0 | **0** *(1 ở mốc MS-08)* | **0** | 5 | 25 | 30 / 30 | — |
| **Cộng ngang toàn ma trận** | **2** | **28** | **28** | **30 (Đúng 1 `A`/dòng)** | **56 lượt thực thi** | **59** | **93** | **Hợp lệ** | **1.200h** |

### 5.2 Nhận Xét Kiểm Định Cân Bằng Tải
- **Tuân thủ quy tắc hàng ngang:** Cả `30/30` dòng công việc WBS đều có đúng **01 người chịu trách nhiệm giải trình (`A`)** (`2 + 28 = 30`) và ít nhất 01 người thực thi (`R`). Các số liệu trong bảng trên được đếm lại bằng script từ Mục 3, không ước lượng tay.
- **Phân quyền tự chủ theo chuyên môn sâu:** Không dồn toàn bộ chữ `A` lên vai Trưởng nhóm `M1`. Thay vào đó, mỗi thành viên từ `M2` đến `M6` đều làm chủ giải trình (`A/R`) từ **3 đến 6 gói công việc cốt lõi** đúng sở trường của mình (`M2` làm chủ mạch & STM32; `M3` làm chủ ESP32, Flash, OTA & Streaming; `M4` làm chủ AI/CV/RAG; `M5` làm chủ Cloud & Dashboard Người nuôi; `M6` làm chủ Storefront, 5 Cổng Vận hành & Kiểm thử E2E).
- **Vai trò kết nối tích hợp rõ nét:** `M5` có số lượt tham vấn cao nhất (`C = 13`) do sở hữu nhóm dịch vụ lõi (`svc-identity`, `svc-pond-config`, `svc-notification`) và đầu mối tích hợp `api-gateway` / `event-bus` với `svc-iot-device` (`M3`), `svc-ai-rag` (`M4`) và `svc-commerce-ops` (`M6`).

---

## 6. Quy Trình Phối Hợp Giao Tiếp & Leo Thang Xử Lý Ách Tắc (Escalation Protocol)

Trong lịch trình rút gọn **8 tuần**, mọi vướng mắc kỹ thuật liên thành viên được xử lý theo khung thời gian phản hồi cứng (SLA nội bộ):

1. **Mức 1 – Phối hợp trực tiếp giữa `R` và `C` (Trong vòng `<= 4 giờ`):** Khi phát sinh sai lệch dữ liệu giữa hai phân hệ (ví dụ định dạng JSON lệnh `Disable` kênh ADC giữa `M5` và `M3/M2`, hoặc tọa độ khung hình vùng ăn giữa `M3` và `M4`), hai thành viên trực tiếp mở phiên gỡ lỗi chung dựa trên tài liệu hợp đồng giao thức `WBS 1.2 / 1.3`.
2. **Mức 2 – Giải quyết bởi Người giữ vai trò `A` của gói việc (Trong vòng `<= 12 giờ`):** Nếu chưa thống nhất được phương án kỹ thuật, thành viên giữ vai trò `A` của gói việc đó ra quyết định chốt phương án khả thi nhất trong phạm vi yêu cầu SRS hiện hành.
3. **Mức 3 – Điều phối cấp Dự án tại Daily Standup bởi `M1` (Trong vòng `<= 24 giờ`):** Nếu một đầu việc thuộc Đường găng (Critical Path – xem Mục 5.2 của [WBS.md](./WBS.md)) có nguy cơ trễ quá `1 ngày`, Trưởng nhóm `M1` điều động nhân sự hỗ trợ chéo ngay trong Sprint đó hoặc kích hoạt phương án dự phòng phần cứng/giả lập.
4. **Mức 4 – Tham vấn `GVHD` (Tại buổi họp tuần hoặc khẩn cấp):** Áp dụng khi cần phê duyệt Phiếu Yêu cầu Thay đổi (Change Request) ảnh hưởng đến mục tiêu cốt lõi (`Must`) hoặc điều chỉnh thiết kế thí nghiệm trên 2 kịch bản ao mẫu.
