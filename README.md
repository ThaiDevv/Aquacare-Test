# AquaCare

**Tiếng Việt:** *AquaCare – Nền tảng IoT và Thị giác máy tính có thể cấu hình hỗ trợ giám sát, cho ăn thích ứng và quản lý thiết bị trong nuôi trồng thủy sản*  
**English:** *AquaCare – A Configurable IoT and Computer Vision Platform for Aquaculture Monitoring, Adaptive Feeding, and Device Management*

---

## 1. Tổng Quan Dự Án

**AquaCare** là nền tảng tích hợp phần cứng chuẩn hóa và hệ thống phần mềm đám mây kiến trúc **Microservices** nhằm giải quyết hai bài toán cốt lõi trong nuôi trồng thủy sản hiện đại:
1. **Tính cứng nhắc của thiết bị giám sát truyền thống:** Thay vì hàn cứng chức năng hoặc phát sinh cảnh báo giả trên các cổng cảm biến bỏ trống (buộc phải thuê kỹ sư nhúng sửa mã và nạp lại firmware), AquaCare sử dụng một bo mạch chuẩn hóa vi điều khiển kép (**STM32 + ESP32**) kết hợp giao diện Web dạng thẻ tùy biến, cho phép người nuôi tách biệt rõ thao tác **Ẩn thẻ hiển thị (`Hide`)** và **Tắt lấy mẫu ADC phần cứng từ xa (`Disable`)** ngay trên trình duyệt.
2. **Lãng phí thức ăn và ô nhiễm nước do cho ăn theo giờ cố định:** Thay vì xả cám mù quáng khi nước xấu hoặc cá đã no, AquaCare phối hợp **cổng khóa an toàn tổng hợp từ bảng chân trị (Decoder + OR gate)** với **camera góc nhìn thẳng đứng** để đánh giá phản xạ đói, nhả **mồi thử vi lượng (*Micro-bait*)** xác thực trước bữa chính và xả theo xung kèm **ngắt sớm khi cá no (*Early Satiation Shutoff*)**.

Ngoài ra, hệ thống đảm bảo không mất dữ liệu khi rớt mạng nhờ **bộ đệm Flash không bay hơi (`>= 72 giờ`)**, hỗ trợ cập nhật **Firmware OTA phân vùng kép có tự động Rollback**, phát video trực tiếp độ trễ thấp (`<= 2 giây`), cảnh báo sớm xu hướng nước bằng **Time-series ML**, tư vấn xử lý sự cố qua **Trợ lý kỹ thuật RAG** tiêm số liệu đo thời gian thực, và số hóa toàn diện chuỗi thương mại – vận hành qua **6 cổng giao diện phân quyền RBAC**.

---

## 2. Danh Mục Hồ Sơ Tài Liệu Kỹ Thuật (`docs/`)

Toàn bộ tài liệu phân tích thiết kế hướng đối tượng (OOSD), đặc tả kiến trúc Microservices và kế hoạch quản trị dự án cho nhóm **6 thành viên trong 8 tuần (8 Sprint × 1 tuần)** được lưu trữ tại thư mục [`docs/`](./docs):

| Tài liệu | Phiên bản | Chuẩn áp dụng | Nội dung chính |
|----------|-----------|---------------|----------------|
| [**`docs/SRS.md`**](./docs/SRS.md) | `v1.2` | IEEE Std 830-1998 & Microservices | Đặc tả chính thức 33 giao diện ngoài, **24 Yêu cầu chức năng (`FR`)**, **18 Yêu cầu phi chức năng (`NFR`)**, 8 Ràng buộc thiết kế, cô lập 7 Schema CSDL, **14 sơ đồ Mermaid** và Ma trận Truy vết (RTM). |
| [**`docs/requirements-analysis.md`**](./docs/requirements-analysis.md) | `v1.2` | OOSD / DDD & INVEST | Phân tích miền bài toán, 6 nhóm tác nhân, quy tắc `Hide` vs `Disable`, bảng chân trị an toàn 5 biến ($2^5 = 32$ tổ hợp), phân rã 7 Microservices, 20 User Stories và ma trận rủi ro. |
| [**`docs/WBS.md`**](./docs/WBS.md) | `v1.1` | PMI PMBOK (*100% Rule*) | Cấu trúc phân rã 8 gói công việc lớn / 29 hạng mục thực thi, phân bổ chuẩn **1.200 giờ công** (`200 giờ/thành viên`), sơ đồ Đường găng và 8 mốc nghiệm thu qua **8 Sprint 1 tuần**. |
| [**`docs/RACI-matrix.md`**](./docs/RACI-matrix.md) | `v1.1` | PMI RACI Governance | Ma trận phân quyền trách nhiệm (`R`, `A`, `C`, `I`) đồng bộ 1-1 với 29 gói việc WBS cho 6 thành viên (`M1` – `M6`) & Cố vấn (`GVHD`), nghi thức Scrum hàng tuần và SLA xử lý ách tắc. |
| [**`docs/validation-report.md`**](./docs/validation-report.md) | `v1.2` | IEEE 830 / SMART / INVEST | Báo cáo kiểm định độ đầy đủ (**100%**), điểm chất lượng (**95.0% – Excellent**), kiểm tra tiêu chuẩn Microservices và tính nhất quán trên toàn bộ 18 sơ đồ Mermaid. |

---

## 3. Tính Năng & Điểm Nhấn Kỹ Thuật Cốt Lõi

- **Phần cứng chuẩn hóa Dual-MCU & An toàn đấu nối:** Tích hợp **STM32** (đọc ADC thời gian thực, đóng cắt rơ-le) và **ESP32** (WiFi/MQTTS, bộ đệm Flash, OTA) với 4 cổng cảm biến nước (**pH, TDS, Nhiệt độ, Mực nước**) và 3 rơ-le (**Máy bơm, Máy sục khí, Máy cho ăn**) sử dụng **đầu cắm phân cực (polarized connectors)** chống cắm ngược và chống chập mạch. Mỗi ao gắn kết 1-1 với bo mạch qua **địa chỉ MAC**.
- **Dashboard dạng thẻ & Cơ chế kép `Hide` so với `Disable`:**
  - **`Hide` (Ẩn thẻ giao diện):** Chỉ ẩn widget trên màn hình người dùng; phần cứng vẫn đọc cảm biến, lưu lịch sử và kích hoạt cảnh báo ngầm bình thường.
  - **`Disable` (Vô hiệu hóa kênh phần cứng):** Phát sự kiện bất đồng bộ qua `svc-iot-device` gửi lệnh MQTT xuống STM32 để dừng quét ADC trên kênh trống, loại bỏ 100% cảnh báo giả mà không cần nạp lại firmware.
- **Cho ăn thích ứng 4 giai đoạn khép kín:**
  1. *Cổng khóa an toàn bảng chân trị:* Tổng hợp và kiểm chứng vét cạn `32/32` tổ hợp đầu vào (Nhiệt độ, pH, độ tĩnh máy bơm, khung giờ/cooldown, hạn mức ngày) theo kiến trúc **Bộ giải mã 5-to-32 và Cổng OR**.
  2. *Đánh giá phản xạ đói bằng thị giác:* Camera thẳng đứng đo mật độ tụ đàn và hành vi gom mặt nước tại vùng ăn.
  3. *Xác thực bằng mồi thử vi lượng (`Micro-bait`):* Nhả vài viên thức ăn thử; nếu cá thờ ơ thì hủy ngay chu trình để giữ sạch nước, nếu cá đớp mạnh mới vào bữa chính.
  4. *Xả theo xung & Ngắt sớm khi cá no:* Nhả từng đợt ngắn kèm `hardware pulse timeout` an toàn trên STM32; tự ngắt sớm ngay khi đàn cá tản ra hoặc viên thức ăn dư tích tụ trên mặt nước.
- **AI Dự báo & Trợ lý Kỹ thuật RAG theo Ngữ cảnh:** Dự báo quỹ đạo suy giảm chất lượng nước sớm bằng mô hình chuỗi thời gian; Chatbot RAG truy xuất sổ tay quy trình chuẩn (**SOP**) trên `pgvector` kết hợp tự động tiêm thông số đo hiện tại của ao vào hội thoại.
- **Thương mại Điện tử & 6 Cổng Vai trò Chuyên biệt:** Bao gồm Cổng Người nuôi/Cửa hàng trực tuyến, Cổng Quản trị viên (Admin), Cổng Nhân viên Kho (quét mã vạch Serial/MAC đóng gói đơn), Cổng KTV Giao lắp hiện trường, Cổng KTV Bảo trì (nhật ký sửa chữa bảo hành) và Cổng Nhân viên CSKH.

---

## 4. Kiến Trúc Microservices & Ngăn Xếp Công Nghệ

### 4.1 Sơ Đồ Kiến Trúc Tổng Thể

Hệ thống tuân thủ tiêu chuẩn **Microservices hướng sự kiện (Event-Driven Microservices)**: ứng dụng Web chỉ đi qua điểm vào duy nhất **`api-gateway`**; mỗi dịch vụ trong **7 container microservices** sở hữu lược đồ cơ sở dữ liệu cô lập riêng (**`Schema/Database-per-Service`**), giao tiếp bất đồng bộ qua **`event-bus`** theo mẫu **Transactional Outbox & Choreography Saga**, tích hợp **Circuit Breaker**, **Idempotency** và truy vết phân tán **`X-Correlation-ID` (OpenTelemetry)**.

```mermaid
flowchart TB
    subgraph EdgeLayer["Tầng Biên Tại Ao Nuôi (Pond Edge)"]
        Node["Bo mạch Dual-MCU (STM32 + ESP32 + Flash 72h)"]
        Cam["Camera IP Góc nhìn thẳng đứng & Toàn cảnh"]
    end

    subgraph AccessLayer["Tầng Giao Diện & Cổng Điều Phối"]
        SPA["Ứng dụng Web SPA React + TypeScript (6 Cổng Vai trò)"]
        GW["API Gateway / BFF (JWT, Rate Limit, Circuit Breaker)"]
        Media["Media Streaming Gateway (RTSP sang WebRTC / LL-HLS)"]
        MQTT["MQTT Broker (TLS 8883)"]
        Bus[["Domain Event Bus (Outbox & Choreography Saga)"]]
    end

    subgraph Microservices["Cụm 7 Container Microservices Độc Lập Dữ Liệu"]
        S1["svc-identity (identity_schema)"]
        S2["svc-pond-config (pond_config_schema)"]
        S3["svc-iot-device (iot_device_schema)"]
        S4["svc-feeding-vision (feeding_vision_schema)"]
        S5["svc-ai-rag (ai_rag_schema + pgvector)"]
        S6["svc-commerce-ops (commerce_ops_schema)"]
        S7["svc-notification (notification_schema)"]
    end

    SPA <--> GW
    SPA <--> Media
    Cam --> Media
    Media --> S4
    Node <--> MQTT
    MQTT <--> S3

    GW --> S1 & S2 & S3 & S4 & S5 & S6 & S7
    S2 & S3 & S4 & S5 & S6 <--> Bus
    Bus --> S7
    S5 -.->|"Internal Snapshot API (Circuit Breaker)"| S3
```

### 4.2 Ngăn Xếp Công Nghệ (Tech Stack)

| Tầng hệ thống | Công nghệ & Chuẩn kỹ thuật |
|---------------|----------------------------|
| **Frontend Web** | React 18+, TypeScript 5+ (`strict mode`), Responsive Grid Dashboard, WebRTC/HTML5 Player, Barcode Scanner |
| **API Gateway & Microservices** | Docker Containers (Stateless), API Gateway (JWT Verify, Rate Limiting, Circuit Breaker), OpenAPI 3.1 |
| **Truyền thông & Event Bus** | MQTT over TLS (QoS 1, độ trễ `< 1s`), AsyncAPI 2.6 Domain Event Bus (Outbox/Saga, Retry & DLQ), WebSocket (`WSS`) |
| **Cơ sở dữ liệu & Vector Store** | Supabase / PostgreSQL 15+ phân tách **7 Schema cô lập** (*Schema-per-Service*), Row-Level Security (RLS), `pgvector` |
| **Thị giác, AI & Video** | Python 3.11+, FastAPI, PyTorch/ONNX (Object Detection cá & hạt cám, Time-series Anomaly ML, RAG Pipeline), MediaMTX/WebRTC |
| **Phần cứng & Firmware Nhúng** | STM32 + ESP32 (C11/C++17), Tổng hợp logic **Decoder + OR gate**, LittleFS/Ring-buffer Flash, Dual-bank Secure OTA |
| **DevOps & Observability** | Multi-service CI/CD, Contract Testing, Healthcheck (`/health/live`, `/health/ready`), Structured JSON Logs, OpenTelemetry |

---

## 5. Định Hướng Cấu Trúc Kho Mã Nguồn (Repository Layout)

```text
aquacare-oosd/
├── docs/                           # Hồ sơ Phân tích, SRS, WBS, RACI & Kiểm định chất lượng
│   ├── requirements-analysis.md    # Phân tích yêu cầu, Bounded Contexts & 20 User Stories
│   ├── SRS.md                      # Đặc tả SRS chuẩn IEEE 830 & Microservices (24 FR, 18 NFR)
│   ├── WBS.md                      # Phân rã công việc 8 Sprint × 1 tuần (1.200 giờ công)
│   ├── RACI-matrix.md              # Ma trận phân quyền trách nhiệm cho nhóm 6 thành viên
│   └── validation-report.md        # Báo cáo kiểm định chất lượng theo bộ checklist chuẩn
├── contracts/                      # (Sprint 1) Đặc tả hợp đồng OpenAPI 3.1 & AsyncAPI 2.6
├── gateway/                        # (Sprint 2) Cấu hình API Gateway, Auth Middleware & Routing
├── services/                       # (Sprint 2–6) Cụm 7 Container Microservices độc lập
│   ├── svc-identity/               # Xác thực JWT, RBAC 6 vai trò & Audit Logs
│   ├── svc-pond-config/            # Hồ sơ đa ao gắn MAC, Widget Layout, Hide vs Disable
│   ├── svc-iot-device/             # MQTT Ingestion, Đồng bộ bù Flash, Lệnh Rơ-le & OTA
│   ├── svc-feeding-vision/         # Cổng bảng chân trị Decoder+OR, CV Cá/Cám & Micro-bait
│   ├── svc-ai-rag/                 # Dự báo chuỗi thời gian ML & Trợ lý kỹ thuật RAG
│   ├── svc-commerce-ops/           # Storefront, Kho Serial/MAC, Saga Đơn hàng & 4 Cổng Staff
│   └── svc-notification/           # Cảnh báo đa kênh (Web Push, Email, Messaging) & DLQ
├── web-app/                        # (Sprint 2–6) Ứng dụng SPA React + TypeScript đa cổng vai trò
├── firmware/                       # (Sprint 2–4) Mã nguồn nhúng C/C++ cho Dual-MCU
│   ├── stm32-core/                 # Đọc 4 kênh ADC, mặt nạ Disable, 3 Rơ-le & Pulse Timeout
│   └── esp32-iot/                  # WiFi/MQTTS, Heartbeat, Bộ đệm vòng Flash 72h & Dual-bank OTA
├── deploy/                         # Docker Compose, Migration 7 Schemas & Cấu hình Observability
└── README.md                       # Tài liệu tổng quan dự án
```

---

## 6. Đội Ngũ 6 Thành Viên & Lộ Trình 8 Sprint (1 Tuần/Sprint)

### 6.1 Phân Vai Chuyên Môn Nhóm 6 Người (`1.200 Giờ Công`)

| Mã | Vai trò chuyên môn | Phạm vi phụ trách chính | Quỹ giờ |
|----|--------------------|-------------------------|--------:|
| **`M1`** | **PM & Microservices Architect** | Điều phối 8 Sprint, `api-gateway`, `event-bus`, hợp đồng OpenAPI/AsyncAPI, bảng chân trị **Decoder + OR**, bài báo KH. | 200h |
| **`M2`** | **Hardware & STM32 Engineer** | Thiết kế/lắp ráp PCB chuẩn hóa & đầu cắm phân cực, firmware STM32 (4 ADC, mặt nạ `Disable`, 3 rơ-le), hiệu chuẩn cảm biến. | 200h |
| **`M3`** | **ESP32, OTA & `svc-iot-device`** | Firmware ESP32 (MQTTS, đệm Flash `>= 72h`, Dual-bank OTA Rollback), `mqtt-broker`, `svc-iot-device` & Media Gateway WebRTC. | 200h |
| **`M4`** | **AI, CV & RAG Services Engineer** | Container `svc-feeding-vision` (CV cá/cám, *Micro-bait* 4 bước) và container `svc-ai-rag` (Time-series ML & RAG Chatbot). | 200h |
| **`M5`** | **Core Microservices & Farmer SPA** | Container `svc-identity`, `svc-pond-config`, `svc-notification` (cô lập Schema & Outbox) và giao diện SPA Người nuôi. | 200h |
| **`M6`** | **Commerce Service & QA Lead** | Container `svc-commerce-ops` (Saga), Storefront + Admin + 4 Cổng Nhân sự, chủ trì Contract/Fault/E2E Testing & 2 bể mẫu. | 200h |

### 6.2 Các Cột Mốc Bàn Giao Hàng Tuần (`8 Sprint × 1 Tuần`)

| Sprint | Tuần | Cột mốc | Sản phẩm bàn giao trọng tâm cuối mỗi tuần |
|:------:|:----:|:-------:|-------------------------------------------|
| **Sprint 1** | W1 | `MS-01` | Khóa SRS v1.2, 7 Schema PostgreSQL cô lập, hợp đồng OpenAPI/AsyncAPI và xuất bản vẽ PCB đầu cắm phân cực. |
| **Sprint 2** | W2 | `MS-02` | Hàn lắp PCB mẫu; khởi chạy Docker `api-gateway`, `svc-identity` (JWT/RBAC 6 vai trò), đa ao gắn MAC & thu dữ liệu AI. |
| **Sprint 3** | W3 | `MS-03` | Hoàn tất Firmware STM32/ESP32 cốt lõi, đồng bộ bù Flash `>= 72h` trên `svc-iot-device`, `svc-pond-config` & Card UI `Hide/Disable`. |
| **Sprint 4** | W4 | `MS-04` | Hoàn tất Secure OTA có Rollback, phát Live Camera WebRTC `<= 2s`, `svc-notification` đa kênh có DLQ & Storefront khách hàng. |
| **Sprint 5** | W5 | `MS-05` | Đạt `32/32` test bảng chân trị **Decoder + OR gate**, mô hình CV v1, cùng `svc-commerce-ops` cho Cổng Admin & Kho quét mã vạch. |
| **Sprint 6** | W6 | `MS-06` | Hoàn tất toàn bộ 7 Microservices (`svc-feeding-vision` *Micro-bait*, `svc-ai-rag` ML + RAG) và đủ 6 cổng giao diện vai trò. |
| **Sprint 7** | W7 | `MS-07` | Vượt qua kiểm thử cô lập lỗi phân tán (`NFR-REL-004`) và vận hành thực nghiệm song song **Ao tuần hoàn RAS** & **Bể ươm giống** (`0` sửa code). |
| **Sprint 8** | W8 | `MS-08` | Hoàn thiện Healthcheck/OpenTelemetry, đóng gói bộ dữ liệu thực nghiệm, bản thảo bài báo nghiên cứu khoa học & hồ sơ bảo vệ đồ án. |
