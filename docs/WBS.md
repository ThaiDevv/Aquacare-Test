# Cấu Trúc Phân Rã Công Việc (Work Breakdown Structure - WBS)

## Thông Tin Tài Liệu

| Trường thông tin | Giá trị |
|------------------|---------|
| **Tên dự án** | AquaCare – Nền tảng IoT và Thị giác máy tính có thể cấu hình hỗ trợ giám sát, cho ăn thích ứng và quản lý thiết bị trong nuôi trồng thủy sản |
| **Mã tài liệu** | AQUACARE-PM-WBS-2026 |
| **Phiên bản** | 1.2 |
| **Ngày ban hành** | 13/12/2026 |
| **Quy mô nhân sự** | **06 thành viên (`M1` – `M6`)** |
| **Tổng thời gian thực hiện** | **08 tuần** (**8 Sprint Agile Scrum × 1 tuần/Sprint**) |
| **Kiến trúc mục tiêu** | **Microservices** (`api-gateway` + `event-bus` + 7 container dịch vụ cô lập Schema) & Dual-MCU Edge |
| **Tổng quỹ nỗ lực (Effort)** | **1.200 giờ công** (`200 giờ/thành viên` ~ `25 giờ/tuần/thành viên`) |
| **Chuẩn tham chiếu** | PMI PMBOK Guide (Quy tắc 100% – *100% Rule*) & Đồng bộ với [SRS.md](./SRS.md) v1.3, [RACI-matrix.md](./RACI-matrix.md) v1.2 |
| **Thay đổi ở v1.2** | Thêm gói `1.5` (mua sắm linh kiện, bể, cá, camera) vào Sprint 1 và lấy bù giờ từ `5.1`, `6.4`, `7.2`, `8.1` để tổng vẫn đúng `1.200 giờ` và mỗi người vẫn `200 giờ`; cập nhật mô tả các gói theo SRS v1.3 (khóa an toàn STM32, cho ăn khẩn cấp, công nghệ đã chốt). |

---

## 1. Chiến Lược Triển Khai Microservices Trong 8 Tuần Với Chu Kỳ Sprint 1 Tuần

Đề cương đã nộp chia 7 gói × 2 tuần (14 tuần), nhưng học phần thực tế chỉ có **8 tuần**, nên lộ trình được nén lại. Để vẫn đáp ứng tiêu chuẩn **Kiến trúc Microservices** (bo mạch chuẩn hóa Dual-MCU STM32 + ESP32, 7 microservices độc lập dữ liệu, 26 yêu cầu chức năng `FR`, 18 yêu cầu phi chức năng `NFR`, 2 kịch bản ao thực nghiệm và bài báo khoa học), dự án áp dụng hai trụ cột điều hành cốt lõi:

1. **Phân rã Microservices theo hợp đồng trước (*Contract-First & Schema-per-Service*):** Ngay trong **Sprint 1 (Tuần 1)**, nhóm khóa cứng hợp đồng OpenAPI 3.1 (qua `api-gateway`), AsyncAPI 2.6 (qua `mqtt-broker` & `event-bus`), ranh giới 7 schema PostgreSQL cô lập và sơ đồ chân PCB. Từ Sprint 2 trở đi, từng thành viên đóng gói và triển khai Docker container dịch vụ của mình hoàn toàn độc lập kèm bộ giả lập (MQTT Simulator & Mock Event Producer) mà không bị nghẽn chéo mã nguồn.
2. **Nhịp độ Agile Scrum siêu ngắn – 8 Sprint × 1 tuần/Sprint (`Sprint 1` – `Sprint 8`):**
   - Mỗi Sprint kéo dài đúng **01 tuần (thứ 7 → thứ 6)**: làm tính năng ở repo OOSD từ thứ 7 đến thứ 4, *Daily Standup* `15 phút` mỗi ngày, **chốt code 12:00 thứ 5**, kiểm thử ở repo môn Kiểm chứng phần mềm thứ 5 – thứ 6, và **họp chốt sprint trên Jira tối thứ 6** (demo, báo cáo test, phân loại bug, đóng sprint, lập kế hoạch sprint mới, retro; gắn 1-1 với cột mốc `MS-01`..`MS-08`). Quy trình chi tiết: [`workflow.md`](./workflow.md).
   - **Phạm vi giờ công trong WBS:** 1.200 giờ chỉ tính việc của môn OOSD. Việc viết và chạy test thuộc môn Kiểm chứng phần mềm, được theo dõi riêng ở repo test và label Jira `kiem-chung`, không cộng vào bảng này.
   - **Sprint 1 (W1):** Khóa SRS v1.3, kiến trúc 7 Microservices + Gateway (Kong) + Event Bus (RabbitMQ), hợp đồng OpenAPI/AsyncAPI, bản vẽ PCB đầu cắm phân cực và **đặt mua linh kiện, camera, bể, cá thí nghiệm**.
   - **Sprint 2 (W2):** Hàn lắp PCB mẫu; dựng hạ tầng Docker Compose, `api-gateway`, `svc-identity` (JWT/RBAC), khởi tạo `svc-pond-config` & thu thập dữ liệu CV/SOP.
   - **Sprint 3 (W3):** Hoàn tất Firmware STM32/ESP32 cốt lõi (4 cảm biến, 3 rơ-le, lệnh `Disable`, đệm Flash 72h), `svc-iot-device` & UI Card Dashboard `Hide/Disable`.
   - **Sprint 4 (W4):** Hoàn tất Secure OTA Rollback, Media Gateway Live Video WebRTC `<= 2s`, `svc-notification` đa kênh & Storefront khách hàng.
   - **Sprint 5 (W5):** Kiểm chứng `32/32` bảng chân trị **Decoder + OR gate**, mô hình CV v1, cùng `svc-commerce-ops` cho Cổng Admin & Cổng Kho quét mã vạch (Saga).
   - **Sprint 6 (W6):** Khép kín `svc-feeding-vision` (*Micro-bait* 4 bước), `svc-ai-rag` (Time-series ML & RAG Chatbot có Circuit Breaker) & 3 Cổng Nhân sự còn lại.
   - **Sprint 7 (W7):** Kiểm thử hợp đồng dịch vụ (Contract Test), chịu lỗi (Circuit Breaker/Fault Isolation), kiểm thử E2E & chạy thực nghiệm song song 2 kịch bản ao (RAS & Bể ươm).
   - **Sprint 8 (W8):** Tinh chỉnh Observability (`OpenTelemetry` / Healthchecks), xuất bản bộ dữ liệu thực nghiệm, hoàn thiện bài báo khoa học & hồ sơ bảo vệ đồ án.

---

## 2. Cơ Cấu Tổ Chức Nhóm 6 Thành Viên Theo Ranh Giới Microservices (`M1` – `M6`)

| Mã TV | Chức danh / Vai trò chuyên môn | Microservices / Phân hệ sở hữu chính | Định mức giờ/Sprint (1 tuần) | Tổng giờ (8 Sprint) |
|-------|--------------------------------|--------------------------------------|------------------------------|---------------------|
| **`M1`** | **Trưởng nhóm & Kiến trúc sư Microservices** (*PM & System Architect*) | Quản trị 8 Sprint 1 tuần, `api-gateway`, `event-bus`, hợp đồng OpenAPI/AsyncAPI, cổng bảng chân trị **Decoder + OR gate**, Observability & bài báo khoa học. | 25 giờ/Sprint | **200 giờ** |
| **`M2`** | **Kỹ sư Phần cứng & Firmware STM32** (*Hardware & STM32 Engineer*) | Thiết kế PCB & đầu cắm phân cực, lắp ráp phần cứng, firmware STM32 (4 kênh ADC, mặt nạ `Disable` kênh, 3 rơ-le, `hardware pulse timeout`), hiệu chuẩn đầu dò. | 25 giờ/Sprint | **200 giờ** |
| **`M3`** | **Kỹ sư IoT ESP32, OTA & `svc-iot-device`** (*ESP32, IoT Service & Media Engineer*) | Firmware ESP32 (MQTTS, Heartbeat, đệm Flash `>= 72h`, Dual-bank OTA Rollback), `mqtt-broker`, container `svc-iot-device` & Media Gateway WebRTC. | 25 giờ/Sprint | **200 giờ** |
| **`M4`** | **Kỹ sư Microservices AI & Thị giác** (*AI, CV & RAG Services Engineer*) | Container `svc-feeding-vision` (Object Detection cá/cám, *Micro-bait* 4 bước) và container `svc-ai-rag` (Time-series ML, `pgvector` SOP & RAG Chatbot). | 25 giờ/Sprint | **200 giờ** |
| **`M5`** | **Kỹ sư Core Microservices & Farmer SPA** (*Core Services & Farmer UI Engineer*) | Container `svc-identity`, `svc-pond-config`, `svc-notification` (cô lập Schema & Outbox), tích hợp API Gateway và giao diện SPA cổng Người nuôi. | 25 giờ/Sprint | **200 giờ** |
| **`M6`** | **Kỹ sư Commerce Microservice & QA Lead** (*Commerce/Ops Service & QA Lead*) | Container `svc-commerce-ops` (Saga đơn hàng/kho/bảo hành), giao diện Storefront + Admin + 4 Cổng Nhân sự, chủ trì Contract/Resilience/E2E Testing (`TC-*`). | 25 giờ/Sprint | **200 giờ** |
| **Tổng** | **Đội ngũ Dự án AquaCare (6 người)** | **Bao phủ 100% Phần cứng – Nhúng – 7 Microservices – SPA – AI – QA** | **150 giờ/Sprint** | **1.200 giờ** |

---

## 3. Sơ Đồ Cây Cấu Trúc Phân Rã Công Việc (WBS Hierarchy Diagram)

Theo **Quy tắc 100% của PMI**, cấp độ 1 của WBS gồm **8 gói công việc lớn** (`1.0` đến `7.0` ánh xạ trực tiếp 7 gói sản phẩm chuyên môn trong đề cương và `8.0` cho công tác quản trị dự án xuyên suốt 8 tuần):

```mermaid
flowchart TD
    Root["0.0 DỰ ÁN AQUACARE MICROSERVICES<br/>(8 Sprint × 1 Tuần | 6 Thành viên | 1.200 Giờ công)"]

    W1["1.0 Kiến trúc Microservices,<br/>Hợp đồng API, PCB & Mua sắm<br/>(S1 | 148h)"]
    W2["2.0 Phần cứng Chuẩn hóa &<br/>Firmware Nhúng Cốt lõi<br/>(S2–S3 | 176h)"]
    W3["3.0 Secure OTA, Media GW<br/>& svc-iot-device OTA<br/>(S3–S4 | 114h)"]
    W4["4.0 Core Microservices,<br/>Dashboard & Storefront<br/>(S2–S4 | 152h)"]
    W5["5.0 AI Microservices:<br/>svc-feeding-vision & svc-ai-rag<br/>(S2, S5–S6 | 216h)"]
    W6["6.0 svc-commerce-ops &<br/>5 Cổng Admin/Nhân sự<br/>(S5–S6 | 116h)"]
    W7["7.0 Kiểm thử Contract/E2E,<br/>Thực nghiệm 2 Ao & Bài báo<br/>(S7–S8 | 186h)"]
    W8["8.0 Quản trị 8 Sprint 1 Tuần,<br/>Docker CI/CD & Observability<br/>(S1–S8 | 92h)"]

    Root --> W1
    Root --> W2
    Root --> W3
    Root --> W4
    Root --> W5
    Root --> W6
    Root --> W7
    Root --> W8

    W1 --> W1_1["1.1 Phân tích & Đặc tả SRS v1.2"]
    W1 --> W1_2["1.2 Bounded Contexts & 7 DB Schemas"]
    W1 --> W1_3["1.3 Hợp đồng OpenAPI, AsyncAPI & MQTT"]
    W1 --> W1_4["1.4 Sơ đồ mạch PCB & Đầu cắm"]
    W1 --> W1_5["1.5 Mua linh kiện, camera,<br/>bể & cá thí nghiệm"]

    W2 --> W2_1["2.1 Hàn lắp PCB Dual-MCU"]
    W2 --> W2_2["2.2 STM32: 4 Cảm biến, 3 Relay<br/>& Khóa an toàn cục bộ"]
    W2 --> W2_3["2.3 Liên kết MCU & Lệnh Disable"]
    W2 --> W2_4["2.4 ESP32 Flash 72h & svc-iot-device"]

    W3 --> W3_1["3.1 Bootloader OTA & Rollback"]
    W3 --> W3_2["3.2 OTA Micro-API & UI Kích hoạt"]
    W3 --> W3_3["3.3 Camera IP & WebRTC Gateway"]

    W4 --> W4_1["4.1 API Gateway, svc-identity & Đa Ao"]
    W4 --> W4_2["4.2 svc-pond-config & Card Hide/Disable"]
    W4 --> W4_3["4.3 svc-notification & Biểu đồ Lịch sử"]
    W4 --> W4_4["4.4 Storefront & Phiếu Bảo hành"]

    W5 --> W5_1["5.1 Dữ liệu CV & Kho Vector SOP"]
    W5 --> W5_2["5.2 Bảng chân trị Decoder + OR<br/>(Cloud & STM32)"]
    W5 --> W5_3["5.3 svc-feeding-vision Micro-bait"]
    W5 --> W5_4["5.4 svc-ai-rag: Time-series ML"]
    W5 --> W5_5["5.5 svc-ai-rag: Chatbot & Circuit Breaker"]

    W6 --> W6_1["6.1 svc-commerce-ops & Cổng Admin"]
    W6 --> W6_2["6.2 Cổng Kho Quét Mã & Saga Event"]
    W6 --> W6_3["6.3 Cổng KTV Giao lắp & Bảo trì"]
    W6 --> W6_4["6.4 Cổng CSKH & Kiểm định<br/>phân quyền DB role"]

    W7 --> W7_1["7.1 Kiểm thử Contract, Fault & E2E"]
    W7 --> W7_2["7.2 Thực nghiệm Ao RAS & Bể Ươm"]
    W7 --> W7_3["7.3 Dataset, Bài báo & Đồ án"]

    W8 --> W8_1["8.1 Điều phối 8 Sprint 1 Tuần"]
    W8 --> W8_2["8.2 Docker CI/CD & OpenTelemetry"]
```

---

## 4. Bảng Phân Rã Công Việc Chi Tiết & Phân Bổ Nguồn Lực (WBS Dictionary & Effort Allocation)

Bảng dưới đây quy định toàn bộ **30 gói công việc thực thi (Work Packages cấp lá)** với đầu ra bàn giao cụ thể, liên kết yêu cầu SRS, mốc tuần, tiền đề phụ thuộc và số giờ công phân bổ chính xác cho từng thành viên `M1` – `M6`:

| Mã WBS | Tên công việc & Nội dung thực hiện theo chuẩn Microservices | Sản phẩm bàn giao (Deliverable) | Liên kết SRS | Sprint (Tuần) | Phụ thuộc | M1 (h) | M2 (h) | M3 (h) | M4 (h) | M5 (h) | M6 (h) | Tổng (h) |
|--------|-------------------------------------------------------------|---------------------------------|--------------|:-------------:|-----------|-------:|-------:|-------:|-------:|-------:|-------:|---------:|
| **1.0** | **Gói 1: Kiến trúc Microservices, Hợp đồng API/Event, PCB & Mua sắm** | **SRS v1.3, 7 DB Schemas, OpenAPI, PCB & Vật tư** | **Toàn bộ** | **S1 (W1)** | **–** | **38** | **32** | **26** | **12** | **26** | **14** | **148** |
| `1.1` | Khảo sát nghiệp vụ, phân tích Bounded Contexts & biên soạn SRS IEEE 830 | `requirements-analysis.md`, `SRS.md` v1.3 | BO-01..06 | S1 (W1) | – | 16 | 4 | 4 | 4 | 6 | 6 | **40** |
| `1.2` | Thiết kế OOSD/UML (use case, activity, sơ đồ lớp từng service, sequence, ERD) & phân tách 7 Schema + DB role riêng + Outbox | Bộ sơ đồ UML trong SRS Phụ lục B, SQL Migration 7 Schemas & `GRANT` | CON-MICRO-001 | S1 (W1) | `1.1` | 12 | 0 | 0 | 4 | 16 | 4 | **36** |
| `1.3` | Đặc tả hợp đồng OpenAPI 3.1 (`api-gateway`), AsyncAPI (`event-bus` & MQTT) | `contracts/openapi.yaml`, `contracts/asyncapi.yaml` & IoT Simulator | COM-001..006 | S1 (W1) | `1.1` | 6 | 6 | 14 | 0 | 4 | 0 | **30** |
| `1.4` | Thiết kế mạch nguyên lý, PCB chuẩn hóa STM32+ESP32 & đầu cắm phân cực | Bản vẽ Schematic/Gerber & Đặc tả an toàn chân | HW-001..007 | S1 (W1) | `1.1` | 2 | 18 | 6 | 0 | 0 | 0 | **26** |
| `1.5` | Lập danh mục & đặt mua linh kiện (STM32, ESP32, 4 cảm biến, rơ-le, đầu cắm phân cực), camera IP, máy cho ăn, 2 bể kính & cá thí nghiệm; dựng bể thử để thu dữ liệu CV từ Tuần 2 | Danh mục vật tư (BOM) có giá, đơn đặt hàng & bể thử đã có cá | D-004, A-002 | S1 (W1) | `1.1` | 2 | 4 | 2 | 4 | 0 | 4 | **16** |
| **2.0** | **Gói 2: Phần cứng Dual-MCU, Firmware Cốt lõi & `svc-iot-device`** | **Node IoT & Container Ingestion chạy ổn định** | **FR-DEV-001..002** | **S2–S3** | **`1.3, 1.4`** | **4** | **92** | **68** | **0** | **8** | **4** | **176** |
| `2.1` | Gia công, hàn lắp 02+ bộ PCB STM32+ESP32, bấm đầu cắm phân cực & đo nguồn | 02+ Node phần cứng chuẩn hóa đạt chuẩn an toàn | CON-HW-001..002 | S2 (W2) | `1.4` | 0 | 28 | 12 | 0 | 0 | 4 | **44** |
| `2.2` | Lập trình STM32 đọc 4 cảm biến (pH, TDS, Nhiệt, Mực nước), 3 Rơ-le có timeout xung & khóa an toàn cục bộ cho máy cho ăn | Firmware STM32 HAL/ADC/Relay/Interlock v1.0 | HW-001..005, FR-FEED-004, FR-DEV-004 | S2–S3 | `2.1` | 0 | 32 | 4 | 0 | 0 | 0 | **36** |
| `2.3` | Giao tiếp UART/SPI CRC STM32<->ESP32, hẹn giờ cục bộ & lệnh tắt ADC từ xa (`Disable`) | Mô-đun điều khiển mặt nạ kênh ADC & Timer cục bộ | FR-POND-003, FR-DEV-001 | S3 (W3) | `1.3, 2.2` | 4 | 24 | 16 | 0 | 0 | 0 | **44** |
| `2.4` | ESP32 MQTTS, đệm vòng Flash `>= 72h` & container `svc-iot-device` (Spring Boot) đồng bộ lũy đẳng, so ngưỡng phát `ThresholdBreached`, WebSocket live | Firmware ESP32 & Docker `svc-iot-device` v1.0 | FR-DEV-002, FR-MON-001, FR-MON-002, NFR-REL-002 | S2–S3 | `1.3, 2.1` | 0 | 8 | 36 | 0 | 8 | 0 | **52** |
| **3.0** | **Gói 3: Cập nhật OTA An toàn & Tích hợp Camera Trực tiếp** | **Hệ thống Secure OTA & Live WebRTC** | **FR-DEV-003, FR-FEED-005** | **S3–S4** | **`2.3, 2.4`** | **4** | **20** | **60** | **6** | **20** | **4** | **114** |
| `3.1` | Xây dựng Bootloader phân vùng kép (Dual-bank OTA), kiểm tra SHA-256 & tự động Rollback | Cơ chế OTA nhúng vượt qua kiểm thử mất điện/lỗi băm | FR-DEV-003, NFR-REL-003 | S3–S4 | `2.4` | 4 | 16 | 28 | 0 | 0 | 0 | **48** |
| `3.2` | Mở rộng API phát hành Firmware trên `svc-iot-device` qua Gateway & UI kích hoạt OTA | Micro-API phát hành OTA & màn hình cập nhật từ xa | FR-DEV-003, NFR-SEC-003 | S4 (W4) | `3.1, 4.1` | 0 | 0 | 8 | 0 | 12 | 4 | **24** |
| `3.3` | Lắp gá Camera IP góc thẳng đứng & tích hợp Media Gateway (RTSP sang WebRTC/LL-HLS) | Container Media Gateway phát Live Video `<= 2.0s` | FR-FEED-005, NFR-PERF-002 | S3–S4 | `1.2` | 0 | 4 | 24 | 6 | 8 | 0 | **42** |
| **4.0** | **Gói 4: Core Microservices, Dashboard Dạng Thẻ & Storefront** | **Gateway, 3 Core Services & Farmer SPA** | **FR-AUTH-*, FR-POND-*, FR-MON-001..002** | **S2–S4** | **`1.2, 1.3`** | **10** | **0** | **4** | **0** | **90** | **48** | **152** |
| `4.1` | Dựng `api-gateway` (Kong), container `svc-identity` (Spring Boot + Spring Security, JWT RS256/Argon2id/RBAC), khung React/TS & đa ao gắn MAC | Docker `api-gateway`, `svc-identity` & SPA Shell | FR-AUTH-001, FR-POND-001 | S2 (W2) | `1.2` | 6 | 0 | 0 | 0 | 24 | 10 | **40** |
| `4.2` | Xây dựng container `svc-pond-config` (Outbox Event) & Card Dashboard `Hide` vs `Disable` | Docker `svc-pond-config` & lưới thẻ động kéo thả | FR-POND-002, FR-POND-003 | S3 (W3) | `4.1, 2.3` | 4 | 0 | 0 | 0 | 30 | 4 | **38** |
| `4.3` | Xây dựng container `svc-notification` (tiêu thụ `ThresholdBreached`, Retry/DLQ), màn hình cài ngưỡng & biểu đồ lịch sử | Docker `svc-notification` đa kênh & Chart UI | FR-POND-004, FR-MON-001..002 | S3–S4 | `4.1, 2.4` | 0 | 0 | 4 | 0 | 28 | 6 | **38** |
| `4.4` | Giao diện Storefront danh mục gói thiết bị, giỏ hàng, đặt đơn & gửi phiếu bảo hành | Giao diện Storefront & Trung tâm bảo hành KH | FR-COM-001, FR-COM-002 | S4 (W4) | `4.1` | 0 | 0 | 0 | 0 | 8 | 28 | **36** |
| **5.0** | **Gói 5: Cụm AI Microservices (`svc-feeding-vision` & `svc-ai-rag`)** | **2 Container AI, Bảng chân trị & Micro-bait** | **FR-FEED-001..004, FR-FEED-006, FR-MON-003..004** | **S2, S5–S6** | **`3.3, 4.3`** | **34** | **14** | **8** | **132** | **18** | **10** | **216** |
| `5.1` | Thu thập, gán nhãn tập ảnh/video đàn cá – viên thức ăn & nhúng SOP vào `ai_rag_schema` | Tập dữ liệu huấn luyện có nhãn & `pgvector` SOPs | SW-004 | S2, S4 | `1.2, 1.5` | 4 | 6 | 0 | 28 | 0 | 6 | **44** |
| `5.2` | Sinh mặt nạ minterm cho 4 hồ sơ an toàn & kiểm thử đơn vị đủ `4 × 32 = 128` dòng bảng chân trị **Decoder + OR gate** trên bản Python (cloud) và bản C (STM32) | Mô-đun Safety Interlock 2 bản cài, đạt 128/128 dòng & kiểm bất biến `0x80808080` | FR-FEED-001..002, FR-DEV-004, CON-ARCH-001 | S5 (W5) | `4.3` | 20 | 8 | 0 | 10 | 0 | 4 | **42** |
| `5.3` | Đóng gói `svc-feeding-vision` (FastAPI): mô hình CV cá/cám, thử mồi *Micro-bait*, xả xung ngắt sớm, lệnh tay/hẹn giờ qua cổng an toàn & Cho ăn khẩn cấp | Docker `svc-feeding-vision` điều phối 4 bước ăn & 3 nguồn lệnh khác | FR-FEED-003, FR-FEED-004, FR-FEED-006, FR-DEV-001 | S5–S6 | `3.3, 5.1, 5.2` | 6 | 0 | 8 | 46 | 6 | 0 | **66** |
| `5.4` | Xây dựng mô-đun Time-series ML trong `svc-ai-rag` tiêu thụ sự kiện dự báo xu hướng nước | Pipeline dự báo bất thường phát `WaterTrendWarning` | FR-MON-003 | S5–S6 | `4.3` | 0 | 0 | 0 | 28 | 6 | 0 | **34** |
| `5.5` | Hoàn thiện RAG Chatbot trong `svc-ai-rag` gọi API nội bộ có Circuit Breaker lấy số liệu ao | Docker `svc-ai-rag` & UI Chatbot có trích dẫn SOP | FR-MON-004, NFR-REL-004 | S6 (W6) | `4.3, 5.1` | 4 | 0 | 0 | 20 | 6 | 0 | **30** |
| **6.0** | **Gói 6: Microservice `svc-commerce-ops` & 5 Cổng Admin/Nhân sự** | **Container Commerce Saga & 5 Cổng Nội bộ** | **FR-ADM-001, FR-OPS-001..004** | **S5–S6** | **`4.4`** | **14** | **4** | **0** | **0** | **18** | **80** | **116** |
| `6.1` | Xây dựng container `svc-commerce-ops` & Cổng Admin (duyệt đơn, kho Serial, Analytics) | Docker `svc-commerce-ops` & Admin Console | FR-ADM-001 | S5 (W5) | `4.4` | 8 | 0 | 0 | 0 | 6 | 22 | **36** |
| `6.2` | Xây dựng Cổng Nhân viên Kho quét mã vạch Serial/MAC & phát sự kiện Saga `SerialPacked` | Giao diện quét mã đóng gói & đồng bộ Saga Event | FR-OPS-001, CON-MICRO-001 | S5 (W5) | `6.1` | 0 | 4 | 0 | 0 | 4 | 22 | **30** |
| `6.3` | Xây dựng Cổng KTV Giao lắp di động (`DeviceInstalled` Saga) & Cổng KTV Bảo trì | 02 Cổng kỹ thuật hiện trường & đồng bộ MAC hợp lệ | FR-OPS-002, FR-OPS-003 | S6 (W6) | `6.1, 6.2` | 0 | 0 | 0 | 0 | 4 | 24 | **28** |
| `6.4` | Xây dựng Cổng Nhân viên CSKH & kiểm thử phân quyền (RBAC trong service, DB role chỉ `GRANT` schema của mình) | Cổng Support Staff & Biên bản kiểm định phân quyền | FR-OPS-004, NFR-SEC-002 | S6 (W6) | `6.1` | 6 | 0 | 0 | 0 | 4 | 12 | **22** |
| **7.0** | **Gói 7: Kiểm thử Contract/Resilience/E2E, Thực nghiệm 2 Ao & Bài báo** | **Hệ thống Nghiệm thu, Dataset & Bài báo** | **Toàn bộ TC-*, NFR-REL-004** | **S7–S8** | **`3.0, 5.0, 6.0`** | **38** | **30** | **28** | **42** | **14** | **34** | **186** |
| `7.1` | Tích hợp toàn hệ thống, sửa lỗi theo báo cáo kiểm thử của repo môn Kiểm chứng, diễn tập chịu lỗi Circuit Breaker, đệm Flash 72h, OTA & hiệu chuẩn | Hệ thống tích hợp chạy ổn định, các Bug `kiem-chung` mức cao đã đóng | Phụ lục C.2, NFR-REL-004 | S7 (W7) | `3.2, 5.3, 6.4` | 8 | 14 | 14 | 8 | 6 | 20 | **70** |
| `7.2` | Triển khai vận hành đồng thời **02 kịch bản ao** (Hệ thống RAS & Bể ươm giống) trên cụm Microservices | 02 mô hình ao thực nghiệm chạy ổn định (`0` sửa code) | NFR-MAINT-001, Sản phẩm f.2 | S7–S8 | `7.1` | 8 | 12 | 10 | 12 | 4 | 8 | **54** |
| `7.3` | Xuất bộ dữ liệu thực nghiệm (video + log cảm biến), hoàn thiện bài báo khoa học & hồ sơ đồ án | Empirical Dataset, Scientific Manuscript & Capstone Docs | Sản phẩm f.5 | S8 (W8) | `7.2` | 22 | 4 | 4 | 22 | 4 | 6 | **62** |
| **8.0** | **Gói 8: Quản trị 8 Sprint 1 Tuần, Docker CI/CD & Observability** | **Hồ sơ 8 Sprint, CI/CD & OpenTelemetry** | **CON-METH-001, NFR-MAINT-003** | **S1–S8** | **Xuyên suốt** | **58** | **8** | **6** | **8** | **6** | **6** | **92** |
| `8.1` | Điều phối **8 Sprint × 1 tuần** (Planning, Daily, Review, Retro hằng tuần) & quản lý WBS/RACI | Biên bản 8 Sprint, Weekly Burn-down & Báo cáo mốc | CON-METH-001 | S1–S8 | – | 34 | 4 | 4 | 4 | 4 | 4 | **54** |
| `8.2` | Quản trị multi-service Docker CI/CD, Healthchecks, `X-Correlation-ID` Tracing & kiểm soát CR | Pipeline build độc lập 7 services & Dashboard giám sát | NFR-MAINT-002..003 | S1–S8 | – | 24 | 4 | 2 | 4 | 2 | 2 | **38** |
| **TỔNG** | **TOÀN DỰ ÁN AQUACARE (8 GÓI LỚN / 30 CÔNG VIỆC LÁ)** | **100% Phần cứng, 7 Microservices, SPA & Bài báo** | **26 FR + 18 NFR** | **S1–S8** | — | **200** | **200** | **200** | **200** | **200** | **200** | **1.200** |

---

## 5. Tiến Độ Tổng Thể 8 Sprint (1 Tuần/Sprint) & Sơ Đồ Đường Găng

### 5.1 Ma Trận Tiến Độ Theo 8 Sprint Liên Tiếp (Mỗi Sprint = 1 Tuần)

| Gói WBS | Tên gói công việc | Sprint 1 (W1) | Sprint 2 (W2) | Sprint 3 (W3) | Sprint 4 (W4) | Sprint 5 (W5) | Sprint 6 (W6) | Sprint 7 (W7) | Sprint 8 (W8) | Chủ trì chính |
|---------|-------------------|:-------------:|:-------------:|:-------------:|:-------------:|:-------------:|:-------------:|:-------------:|:-------------:|---------------|
| **1.0** | Kiến trúc Microservices, 7 Schemas, OpenAPI, PCB & Mua sắm | `[████████]` | | | | | | | | `M1` (cùng `M2, M3, M5`) |
| **2.0** | Hàn lắp PCB Dual-MCU, Firmware & `svc-iot-device` | | `[████████]` | `[████████]` | | | | | | `M2, M3` |
| **3.0** | Cập nhật Secure OTA & Media Gateway WebRTC | | | `[████░░░░]` | `[████████]` | | | | | `M3` (cùng `M2, M5`) |
| **4.0** | Gateway, `svc-identity/pond/notif`, Dashboard & Store | | `[██████░░]` | `[████████]` | `[████████]` | | | | | `M5` (cùng `M6`) |
| **5.0** | Cụm AI Services (`svc-feeding-vision` & `svc-ai-rag`) | | `[████░░░░]` | | `[███░░░░░]` | `[████████]` | `[████████]` | | | `M4` (cùng `M1`) |
| **6.0** | `svc-commerce-ops` Saga & 5 Cổng Admin/Nhân sự | | | | | `[████████]` | `[████████]` | | | `M6` (cùng `M5`) |
| **7.0** | Kiểm thử Contract/Fault/E2E, Thực nghiệm 2 Ao & Bài báo | | | | | | | `[████████]` | `[████████]` | `M6, M1` (toàn nhóm) |
| **8.0** | Quản trị 8 Sprint 1 Tuần, Docker CI/CD & Tracing | `[▓▓▓▓▓▓▓▓]` | `[▓▓▓▓▓▓▓▓]` | `[▓▓▓▓▓▓▓▓]` | `[▓▓▓▓▓▓▓▓]` | `[▓▓▓▓▓▓▓▓]` | `[▓▓▓▓▓▓▓▓]` | `[▓▓▓▓▓▓▓▓]` | `[▓▓▓▓▓▓▓▓]` | `M1` |

### 5.2 Sơ Đồ Mạng Phụ Thuộc & Đường Găng Qua 8 Sprint 1 Tuần (Critical Path Flow)

Đường găng (Critical Path – tô đậm nét liền) trải qua 8 Sprint 1 tuần, đảm bảo mỗi cuối tuần đều có bản dựng container microservices và firmware tích hợp sẵn sàng nghiệm thu:

```mermaid
flowchart LR
    subgraph S1["Sprint 1 (W1)"]
        CP1["1.1–1.5: SRS, 7 Schemas, OpenAPI,<br/>Bản vẽ PCB & Đặt mua vật tư"]
    end

    subgraph S2["Sprint 2 (W2)"]
        CP2["2.1: Hàn lắp PCB<br/>& Đầu cắm phân cực"]
        P41["4.1: API Gateway,<br/>svc-identity & Đa ao"]
        P51["5.1: Dữ liệu CV<br/>& pgvector SOP"]
    end

    subgraph S3["Sprint 3 (W3)"]
        CP3["2.2–2.4: Firmware Cốt lõi,<br/>svc-iot-device & Flash 72h"]
        P42["4.2: svc-pond-config &<br/>Card UI Hide/Disable"]
    end

    subgraph S4["Sprint 4 (W4)"]
        CP4["3.1–3.3: OTA Rollback<br/>& WebRTC Media GW"]
        P43["4.3–4.4: svc-notification<br/>& Storefront KH"]
    end

    subgraph S5["Sprint 5 (W5)"]
        CP5["5.2: Bảng chân trị Decoder + OR<br/>(4 hồ sơ × 32 = 128 dòng)"]
        P61["6.1–6.2: svc-commerce-ops,<br/>Admin & Kho Quét Mã"]
    end

    subgraph S6["Sprint 6 (W6)"]
        CP6["5.3: svc-feeding-vision<br/>Micro-bait 4 bước"]
        P54["5.4–5.5: svc-ai-rag<br/>(ML & RAG Chatbot)"]
        P63["6.3–6.4: Cổng Giao lắp,<br/>Bảo trì & CSKH"]
    end

    subgraph S7["Sprint 7 (W7)"]
        CP7["7.1: Contract/Fault/E2E<br/>& Khởi chạy 2 Ao mẫu"]
    end

    subgraph S8["Sprint 8 (W8)"]
        CP8["7.2–7.3: Chốt Dataset,<br/>Observability & Bài báo"]
    end

    CP1 ==> CP2 ==> CP3 ==> CP4 ==> CP6 ==> CP7 ==> CP8
    CP1 --> P41 --> P42 --> P43 --> CP5 ==> CP6
    CP1 --> P51 --> CP6
    P43 --> P54 --> CP7
    P43 --> P61 --> P63 --> CP7
```

---

## 6. Cột Mốc Nghiệm Thu Cuối Mỗi Sprint 1 Tuần (`MS-01` – `MS-08`) & Biểu Đồ Phân Bổ Tải

### 6.1 Danh Mục 8 Cột Mốc Nghiệm Thu Gắn 1-1 Với 8 Sprint

| Mã mốc | Kết thúc Sprint | Tên cột mốc nghiệm thu (Weekly Sprint Demo Gate) | Tiêu chí hoàn thành bắt buộc (Exit Criteria) |
|--------|-----------------|--------------------------------------------------|----------------------------------------------|
| **MS-01** | Cuối Sprint 1 (W1) | **Microservices Contract & PCB Design Freeze** | Nhóm thống nhất SRS v1.3, 7 schema PostgreSQL cô lập, hợp đồng OpenAPI/AsyncAPI, bản vẽ PCB đầu cắm phân cực; đã đặt mua đủ vật tư và bể thử đã có cá. |
| **MS-02** | Cuối Sprint 2 (W2) | **Gateway, `svc-identity` Container & Prototype PCB Up** | Bo mạch mẫu cấp nguồn ổn định; Docker `api-gateway` + `svc-identity` xác thực JWT 6 vai trò & tạo hồ sơ ao gắn MAC. |
| **MS-03** | Cuối Sprint 3 (W3) | **`svc-iot-device`, `svc-pond-config` & Flash Sync Ready** | STM32 đọc 4 cảm biến/3 rơ-le; lệnh `Disable` qua Event Bus dừng kênh ADC; đồng bộ bù Flash lũy đẳng hoạt động. |
| **MS-04** | Cuối Sprint 4 (W4) | **Secure OTA, Live WebRTC & `svc-notification` Live** | OTA Rollback thành công; Live Video `<= 2s`; `svc-notification` gửi cảnh báo đa kênh có DLQ; xong Storefront đặt hàng. |
| **MS-05** | Cuối Sprint 5 (W5) | **Truth Table `32/32` & `svc-commerce-ops` Admin/Kho** | Đạt `128/128` dòng bảng chân trị (4 hồ sơ an toàn × 32 tổ hợp) trên cả bản cloud và bản STM32; khóa an toàn cục bộ chặn được lệnh publish thẳng vào MQTT; Cổng Admin duyệt đơn & Cổng Kho quét mã vạch phát sự kiện Saga. |
| **MS-06** | Cuối Sprint 6 (W6) | **All 7 Microservices & All 6 Role Portals Complete** | Hoàn tất container `svc-feeding-vision` (*Micro-bait*), `svc-ai-rag` (ML + RAG có Circuit Breaker) và đủ 6 cổng giao diện. |
| **MS-07** | Cuối Sprint 7 (W7) | **Fault Isolation Passed & Dual-Pond Live Validation** | Đạt kiểm thử tắt thử container phụ trợ mà không đứt IoT (`NFR-REL-004`); 2 ao (RAS & Bể ươm) chạy song song với `0` sửa code. |
| **MS-08** | Cuối Sprint 8 (W8) | **Final Release, Empirical Dataset & Capstone Defense** | Đầy đủ Healthcheck/OpenTelemetry trên 7 services, bàn giao phần cứng, tập dữ liệu thực nghiệm, bài báo khoa học & đồ án. |

### 6.2 Biểu Đồ Tỷ Trọng Giờ Công Theo Gói Công Việc WBS

```mermaid
xychart-beta
    title "Phân bổ 1.200 Giờ công theo 8 Gói WBS (Nhóm 6 Thành viên - 8 Tuần)"
    x-axis ["WBS 1.0", "WBS 2.0", "WBS 3.0", "WBS 4.0", "WBS 5.0", "WBS 6.0", "WBS 7.0", "WBS 8.0"]
    y-axis "Giờ công (Person-Hours)" 0 --> 240
    bar [148, 176, 114, 152, 216, 116, 186, 92]
```

---

## 7. Kiểm Soát Rủi Ro Tiến Độ Trong Kế Hoạch Rút Gọn 8 Tuần

1. **Chậm giao linh kiện hoặc lỗi mạch PCB ở Tuần 2:** Đặt mua ngay trong Tuần 1 (`WBS 1.5`), ưu tiên nơi bán giao trong 2–3 ngày. Ngoài ra, nhóm phần cứng (`M2, M3`) chuẩn bị song song một bộ mạch ghép mô-đun phát triển chuẩn (STM32 DevKit + ESP32 DevKit trên đế nối phân cực) ngay trong Tuần 2 để việc lập trình Firmware, OTA và thử nghiệm cảm biến không bị trễ dù chờ phôi PCB hoàn thiện.
2. **Nghẽn tích hợp giữa Web/AI và Bo mạch vật lý ở Tuần 3–5:** Ngay từ `WBS 1.3` (Tuần 1), `M3` và `M5` cung cấp script giả lập MQTT Node phát telemetry mẫu và nhận lệnh `ACK` giống hệt phần cứng thật, giúp `M4, M5, M6` phát triển và kiểm thử sớm toàn bộ UI/AI độc lập.
3. **Quá tải viết báo cáo khoa học vào phút chót ở Tuần 8:** `M1` và `M4` khởi tạo khung bản thảo bài báo khoa học và kịch bản ghi log dữ liệu thực nghiệm ngay từ Tuần 5–6 để Tuần 7–8 chỉ tập trung đổ số liệu đo đạc từ 2 bể mẫu vào bảng kết quả.
4. **Khối lượng `25 giờ/tuần/người` quá nặng khi học song song môn khác:** Nếu đến cuối Sprint 4 mà burn-down trễ quá 15%, nhóm cắt theo thứ tự ưu tiên `Should`/`Could`: `FR-MON-004` (RAG Chatbot) → `FR-MON-003` (dự báo ML) → `FR-OPS-004` (Cổng CSKH) → `FR-DEV-003` (OTA, giữ nạp qua cáp) → `NFR-PERF-003` (thử tải). Các yêu cầu `Must` của cho ăn an toàn (`FR-FEED-001..004`, `FR-FEED-006`, `FR-DEV-001`, `FR-DEV-004`) không được cắt.
