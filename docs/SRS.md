# Đặc Tả Yêu Cầu Phần Mềm (Software Requirements Specification - SRS)

## Thông Tin Tài Liệu

| Trường thông tin | Giá trị |
|------------------|---------|
| **Tên dự án (Tiếng Việt)** | AquaCare – Nền tảng IoT và Thị giác máy tính có thể cấu hình hỗ trợ giám sát, cho ăn thích ứng và quản lý thiết bị trong nuôi trồng thủy sản |
| **Tên dự án (Tiếng Anh)** | AquaCare – A Configurable IoT and Computer Vision Platform for Aquaculture Monitoring, Adaptive Feeding, and Device Management |
| **Mã tài liệu** | AQUACARE-OOSD-SRS-2026 |
| **Phiên bản tài liệu** | 1.2 |
| **Ngày ban hành** | 12/12/2026 |
| **Nhóm tác giả** | Nhóm Phát triển Dự án AquaCare (6 thành viên `M1` – `M6` / OOSD & Microservices Team) |
| **Chuẩn áp dụng** | IEEE Std 830-1998 & Tiêu chuẩn Kiến trúc Microservices (DDD Bounded Contexts, Database-per-Service, Event-Driven) |
| **Trạng thái** | Bản thảo hoàn chỉnh chờ phê duyệt (Under Review) |

## Lịch Sử Sửa Đổi

| Phiên bản | Ngày | Tác giả | Mô tả thay đổi |
|-----------|------|---------|----------------|
| 1.0 | 12/12/2026 | Nhóm Dự án AquaCare | Khởi tạo đặc tả SRS hoàn chỉnh lần đầu theo chuẩn IEEE 830 dựa trên Đề cương Dự án AquaCare (Mục 3.1 & 3.2). |
| 1.1 | 12/12/2026 | Nhóm Dự án AquaCare | Tối ưu hóa lộ trình triển khai hoàn thành trong **8 tuần** cho nhóm **6 thành viên**, đồng bộ với WBS và Ma trận RACI. |
| 1.2 | 12/12/2026 | Nhóm Dự án AquaCare | Chuẩn hóa toàn bộ kiến trúc hệ thống theo tiêu chuẩn **Microservices** (API Gateway, Event Bus, 7 dịch vụ vi mô độc lập dữ liệu *Schema/Database-per-Service*, Saga/Outbox, Circuit Breaker, OpenTelemetry) và chuyển chu kỳ Agile Scrum sang **8 Sprint × 1 tuần/Sprint**. |

---

# 1. Giới Thiệu (Introduction)

## 1.1 Mục Đích (Purpose)

Tài liệu Đặc tả Yêu cầu Phần mềm (SRS) này quy định toàn diện và chính xác các yêu cầu chức năng (Functional Requirements), yêu cầu phi chức năng (Non-Functional Requirements), giao diện tích hợp phần cứng – phần mềm – AI và các ràng buộc thiết kế cho nền tảng **AquaCare**. Tài liệu là cơ sở kỹ thuật thống nhất cho các đối tượng độc giả sau:

- **Nhóm phát triển phần mềm Web & Cloud Microservices:** Triển khai ứng dụng SPA React/TypeScript, cổng **API Gateway**, trục sự kiện **Domain Event Bus** và **7 dịch vụ vi mô độc lập dữ liệu** (*Database/Schema-per-Service* trên hạ tầng Supabase/PostgreSQL), cổng Media Gateway và hệ thống phân quyền RBAC 6 vai trò.
- **Nhóm kỹ sư Hệ thống Nhúng (Embedded Firmware):** Lập trình firmware C/C++ trên bo mạch chuẩn hóa tích hợp vi điều khiển kép STM32 và ESP32, thực thi lấy mẫu ADC có thể bật/tắt từ xa, bộ đệm Flash ngoại tuyến, cổng an toàn bảng chân trị và cập nhật OTA.
- **Nhóm kỹ sư Thị giác Máy tính & Trí tuệ Nhân tạo (AI/CV Engineers):** Xây dựng các microservice suy luận độc lập cho phát hiện đàn cá và viên thức ăn, thuật toán cho ăn thích ứng thử mồi vi lượng, mô hình dự báo bất thường chuỗi thời gian và trợ lý kỹ thuật RAG.
- **Nhóm Đảm bảo Chất lượng (QA/Testing Team):** Thiết kế kịch bản kiểm thử đơn vị, kiểm thử hợp đồng dịch vụ (*Contract Testing*), kiểm thử chịu lỗi phân tán (*Fault Isolation*) và nghiệm thu trên 2 mô hình ao thực nghiệm (hệ thống tuần hoàn RAS và bể ươm giống phụ trợ).
- **Giảng viên hướng dẫn, Hội đồng thẩm định và Chủ đầu tư / Chủ trại nuôi:** Đối chiếu phạm vi bàn giao, nghiệm thu tính năng hàng tuần và quản lý thay đổi trong suốt **8 tuần phát triển (8 Sprint Agile Scrum × 1 tuần/Sprint)**.

## 1.2 Phạm Vi (Scope)

### 1.2.1 Tên Sản Phẩm
**AquaCare** (*Nền tảng IoT và Thị giác máy tính có thể cấu hình hỗ trợ giám sát, cho ăn thích ứng và quản lý thiết bị trong nuôi trồng thủy sản*).

### 1.2.2 Mô Tả Sản Phẩm
AquaCare là một hệ thống tích hợp phần cứng chuẩn hóa và phần mềm đám mây có khả năng cấu hình linh hoạt cho đa dạng mô hình nuôi trồng thủy sản (từ bể cá cảnh, bể ươm giống đến ao nuôi cá thương phẩm và hệ thống nuôi tuần hoàn RAS). Hệ thống kết hợp một bo mạch điều khiển chuẩn hóa dùng hai vi điều khiển (**STM32 + ESP32**) có 4 cổng cảm biến nước phân cực (**pH, TDS, nhiệt độ nước, mực nước**) và 3 rơ-le điều khiển (**máy bơm nước, máy sục khí, máy cho ăn tự động**) với một nền tảng Web thống nhất.

Trên tầng phần mềm, AquaCare cung cấp bảng điều khiển dạng thẻ (card-based dashboard) cho phép người nuôi tùy biến giao diện, tách biệt rõ thao tác **Ẩn thẻ hiển thị (`Hide`)** và **Vô hiệu hóa lấy mẫu phần cứng (`Disable`)** ngay trên web mà không cần nạp lại firmware. Hệ thống phối hợp camera góc nhìn thẳng đứng và thông số môi trường nước để vận hành chu trình **cho ăn thích ứng 4 giai đoạn** (cổng khóa an toàn tổng hợp từ bảng chân trị Decoder + OR gate, đánh giá phản xạ đói bằng thị giác máy tính, thử mồi vi lượng *micro-bait*, và xả xung kèm ngắt sớm khi cá no). Ngoài ra, nền tảng tích hợp phát video trực tiếp độ trễ thấp, lưu đệm dữ liệu vào bộ nhớ Flash khi mất mạng, cập nhật firmware OTA an toàn, dự báo suy giảm chất lượng nước bằng học máy chuỗi thời gian, trợ lý kỹ thuật RAG bám sát số liệu đo trực tiếp, cùng hệ thống thương mại điện tử và các cổng vận hành chuyên biệt cho Quản trị viên, Nhân viên kho, Kỹ thuật viên giao lắp, Kỹ thuật viên bảo trì và Nhân viên hỗ trợ khách hàng.

### 1.2.3 Mục Tiêu Hệ Thống (Objectives)
- **BO-01 – Chuẩn hóa phần cứng, mềm hóa cấu hình:** Phục vụ nhiều loại hình ao/bể khác nhau bằng một thiết kế bo mạch Dual-MCU duy nhất, cho phép bật/tắt kênh cảm biến và chỉnh ngưỡng cảnh báo từ xa trong vòng dưới 2 giây mà không cần can thiệp mã nguồn nhúng.
- **BO-02 – Triệt tiêu cảnh báo giả từ cổng trống:** Loại bỏ 100% cảnh báo sai và dữ liệu nhiễu trên các cổng cảm biến không lắp đặt thông qua cơ chế `Disable` phần cứng độc lập với cơ chế `Hide` giao diện.
- **BO-03 – Tự động hóa cho ăn chính xác và an toàn sinh học:** Đảm bảo 100% các lần xả thức ăn tuân thủ bảng chân trị an toàn môi trường nước và hạn mức ngày, đồng thời giảm thiểu lượng thức ăn dư thừa chìm đáy nhờ xác thực mồi thử vi lượng và ngắt sớm khi cá no.
- **BO-04 – Đảm bảo tính liên tục dữ liệu và bảo trì không chạm:** Bảo toàn 100% bản ghi đo đạc trong dung lượng bộ đệm Flash khi đứt kết nối WiFi và hỗ trợ nâng cấp firmware OTA từ xa với cơ chế tự động quay lui (rollback) khi gặp lỗi.
- **BO-05 – Cảnh báo dự phòng và hỗ trợ kỹ thuật theo ngữ cảnh:** Cung cấp cảnh báo sớm trước khi thông số nước vượt ngưỡng nguy hiểm bằng học máy chuỗi thời gian và giải đáp kỹ thuật dựa trên tài liệu SOP kết hợp chỉ số telemetry thời gian thực của ao.
- **BO-06 – Quản trị khép kín vòng đời thương mại và dịch vụ thiết bị:** Liên kết xuyên suốt từ đơn đặt hàng trực tuyến, đối soát mã vạch xuất kho, giao lắp đặt hiện trường đến xử lý phiếu bảo trì/bảo hành và chăm sóc khách hàng.

### 1.2.4 Lợi Ích Đem Lại (Benefits)
- **Tiết kiệm chi phí thức ăn và bảo vệ môi trường nước:** Ngăn chặn tình trạng xả cám khi cá không ăn hoặc khi nước không thuận lợi cho tiêu hóa, hạn chế phân hủy hữu cơ sinh khí độc và giảm tỷ lệ chuyển đổi thức ăn (FCR).
- **Giảm chi phí kỹ thuật và mở rộng quy mô dễ dàng:** Hộ nuôi tự cấu hình hệ thống trên trình duyệt web/điện thoại mà không tốn chi phí thuê kỹ sư nhúng nạp lại firmware mỗi khi thay đổi mô hình nuôi.
- **Nâng cao năng suất quản lý doanh nghiệp cung cấp thiết bị:** Chuẩn hóa một dây chuyền sản xuất PCB duy nhất và kiểm soát chặt chẽ từng số serial/MAC thiết bị qua các cổng nghiệp vụ chuyên môn hóa.

## 1.3 Định Nghĩa, Từ Viết Tắt và Thuật Ngữ (Definitions, Acronyms, and Abbreviations)

| Thuật ngữ / Từ viết tắt | Định nghĩa chi tiết |
|-------------------------|---------------------|
| **ADC** | *Analog-to-Digital Converter* – Bộ chuyển đổi tín hiệu tương tự sang số trên vi điều khiển STM32 dùng để đọc điện áp từ cảm biến nước. |
| **Disable (Vô hiệu hóa cảm biến)** | Thao tác gửi lệnh điều khiển qua mạng xuống bo mạch IoT để dừng hoàn toàn việc lấy mẫu ADC và tắt kiểm tra cảnh báo trên kênh cảm biến tương ứng. |
| **Hide (Ẩn thẻ hiển thị)** | Thao tác chỉ ẩn thẻ widget khỏi bố cục giao diện dashboard của người dùng, trong khi phần cứng vẫn tiếp tục lấy mẫu, lưu dữ liệu và kích hoạt cảnh báo nếu đã cấu hình. |
| **MAC Address** | *Media Access Control Address* – Địa chỉ định danh phần cứng duy nhất (48-bit) của giao diện mạng ESP32 dùng để gắn kết (binding) 1-1 một bo mạch với một hồ sơ ao nuôi. |
| **MCU / Dual-MCU** | *Microcontroller Unit* – Vi điều khiển; trong AquaCare là kiến trúc kết hợp STM32 (đo lường/điều khiển thời gian thực) và ESP32 (kết nối mạng, Flash buffer, OTA). |
| **Micro-bait (Mồi thử vi lượng)** | Một lượng thức ăn cực nhỏ (vài viên cám) được máy cho ăn nhả ra trước bữa chính nhằm kiểm chứng phản xạ đớp mồi thực tế của đàn cá qua camera. |
| **MQTT** | *Message Queuing Telemetry Transport* – Giao thức truyền thông điệp IoT nhẹ theo mô hình Publish/Subscribe dùng để trao đổi dữ liệu cảm biến và lệnh điều khiển độ trễ thấp. |
| **OTA** | *Over-The-Air* – Cơ chế tải và nạp bản cập nhật firmware từ xa qua kết nối mạng không dây mà không cần tháo lắp thiết bị vật lý. |
| **Polarized Connector** | Đầu cắm phân cực cơ học chỉ cho phép cắm theo một chiều đúng duy nhất, ngăn ngừa đấu ngược cực gây đoản mạch (short circuit). |
| **RAG** | *Retrieval-Augmented Generation* – Kỹ thuật kết hợp truy xuất tri thức vector từ tài liệu hướng dẫn chuẩn (SOP) và dữ liệu đo thời gian thực để sinh câu trả lời tư vấn chính xác. |
| **RAS** | *Recirculating Aquaculture System* – Hệ thống nuôi trồng thủy sản tuần hoàn kiểm soát chặt chẽ các chỉ số chất lượng nước. |
| **RBAC** | *Role-Based Access Control* – Cơ chế kiểm soát truy cập dựa trên vai trò người dùng. |
| **SRS** | *Software Requirements Specification* – Tài liệu Đặc tả Yêu cầu Phần mềm. |
| **TDS** | *Total Dissolved Solids* – Tổng chất rắn hòa tan / chỉ số phản ánh độ dẫn điện và mức độ sạch của nước nuôi. |

*(Danh mục đầy đủ các thuật ngữ chuyên ngành được trình bày chi tiết tại Phụ lục A).*

## 1.4 Tài Liệu Tham Chiếu (References)

| Mã tham chiếu | Tên tài liệu | Phiên bản | Ngày / Nguồn ban hành |
|---------------|--------------|-----------|-----------------------|
| **REF-001** | IEEE Std 830-1998: *IEEE Recommended Practice for Software Requirements Specifications* | 1998 | Institute of Electrical and Electronics Engineers (IEEE) |
| **REF-002** | Đề cương Dự án AquaCare (Mục 3.1 & 3.2: *Main Proposal Content – Context, Proposed Solutions, Requirements, Deliverables & Tasks*) | 1.0 | Nhóm Dự án AquaCare, 2026 |
| **REF-003** | Tài liệu Phân tích Yêu cầu Hệ thống AquaCare ([requirements-analysis.md](file:///home/ngnsusinn/coding/aquacare-oosd/docs/requirements-analysis.md)) | 1.2 | Nhóm Dự án AquaCare, 12/12/2026 |
| **REF-004** | Cấu trúc Phân rã Công việc 8 Sprint × 1 Tuần ([WBS.md](file:///home/ngnsusinn/coding/aquacare-oosd/docs/WBS.md)) | 1.1 | Nhóm Dự án AquaCare (6 thành viên), 12/12/2026 |
| **REF-005** | Ma trận Phân công Trách nhiệm RACI ([RACI-matrix.md](file:///home/ngnsusinn/coding/aquacare-oosd/docs/RACI-matrix.md)) | 1.1 | Nhóm Dự án AquaCare (6 thành viên), 12/12/2026 |
| **REF-006** | Đặc tả Giao thức MQTT v3.1.1 / v5.0 OASIS Standard & OpenAPI 3.1 / AsyncAPI 2.6 Specification | Current | OASIS & Linux Foundation |
| **REF-007** | Tài liệu Kỹ thuật Supabase / PostgreSQL (Multi-Schema Isolation, Auth, Realtime & `pgvector`) | Current | Supabase & PostgreSQL Docs |
| **REF-008** | Hướng dẫn Tiêu chuẩn Khả năng Tiếp cận Nội dung Web (WCAG) & Chuẩn OpenTelemetry | 2.1 AA / v1.x | W3C & CNCF |

## 1.5 Tổng Quan Tài Liệu (Overview)

Tài liệu SRS này được tổ chức thành 3 chương chính và 4 phụ lục theo đúng cấu trúc chuẩn IEEE 830:
- **Chương 1 – Giới thiệu:** Xác định mục đích, phạm vi, mục tiêu định lượng, thuật ngữ viết tắt và tài liệu tham chiếu.
- **Chương 2 – Mô tả tổng quan:** Trình bày bức tranh toàn cảnh về ngữ cảnh hệ thống, các giao diện phần cứng/phần mềm/truyền thông, tóm tắt chức năng, đặc điểm của 6 nhóm người dùng, ràng buộc, giả định và phụ thuộc.
- **Chương 3 – Yêu cầu chi tiết:** Đặc tả tường minh toàn bộ yêu cầu giao diện bên ngoài (`UI`, `HW`, `SW`, `COM`), yêu cầu chức năng (`FR`) có tiêu chí nghiệm thu đo lường được, yêu cầu phi chức năng (`NFR`), ràng buộc thiết kế (`CON`) và các yêu cầu cơ sở dữ liệu/pháp lý.
- **Các Phụ lục (A, B, C, D):** Bao gồm bảng thuật ngữ mở rộng, bộ mô hình phân tích & thiết kế hướng đối tượng OOSD bằng Mermaid (DFD, ERD, State Machine, Use Case, Domain Class, Sequence), Ma trận Truy vết Yêu cầu (RTM) và quy trình quản lý thay đổi.

---

# 2. Mô Tả Tổng Quan (Overall Description)

## 2.1 Bối Cảnh Sản Phẩm (Product Perspective)

### 2.1.1 Ngữ Cảnh Hệ Thống Theo Kiến Trúc Microservices (System Context)

AquaCare vận hành trên kiến trúc **Microservices hướng sự kiện (Event-Driven Microservices Architecture)** kết hợp thiết bị biên Dual-MCU. Tầng biên tại trại nuôi gồm bo mạch STM32 + ESP32 và Camera IP. Trên tầng đám mây, ứng dụng Web React/TypeScript giao tiếp duy nhất qua **API Gateway (`api-gateway`)** tới **7 dịch vụ vi mô độc lập dữ liệu** (`svc-identity`, `svc-pond-config`, `svc-iot-device`, `svc-feeding-vision`, `svc-ai-rag`, `svc-commerce-ops`, `svc-notification`), được kết nối lỏng lẻo qua **Domain Event Bus** để đảm bảo cô lập lỗi, mở rộng độc lập và phát triển song song theo chu kỳ **1 tuần/Sprint**.

```mermaid
flowchart TB
    subgraph PondEdge["Tầng Biên Tại Ao Nuôi (Pond Edge Layer)"]
        Sensors["4 Cảm biến nước<br/>(pH, TDS, Nhiệt độ, Mực nước)"]
        Actuators["3 Cơ cấu chấp hành<br/>(Bơm, Sục khí, Máy cho ăn)"]
        Node["Bo mạch chuẩn hóa AquaCare<br/>(STM32 + ESP32 + Flash Buffer)"]
        IPCam["Camera IP Góc nhìn thẳng đứng<br/>& Toàn cảnh ao nuôi"]
        Sensors -->|"Tín hiệu Analog/Digital<br/>(Đầu cắm phân cực)"| Node
        Node -->|"Đóng/cắt Relay"| Actuators
    end

    subgraph CloudMicro["Nền Tảng Đám Mây Microservices AquaCare (Containerized Platform)"]
        WebApp["Ứng dụng Web SPA React + TypeScript<br/>(6 Cổng giao diện theo vai trò)"]
        APIGW["API Gateway / BFF<br/>(Auth Verify, Routing, Rate Limit, Circuit Breaker)"]
        EventBus["Domain Event Bus<br/>(Async Events, Outbox & Saga)"]
        MQTTBroker["MQTT Broker<br/>(TLS Port 8883)"]
        MediaGW["Media Streaming Gateway<br/>(RTSP sang WebRTC/LL-HLS)"]

        SvcAuth["svc-identity<br/>(identity_schema)"]
        SvcPond["svc-pond-config<br/>(pond_config_schema)"]
        SvcIoT["svc-iot-device<br/>(iot_device_schema)"]
        SvcFeed["svc-feeding-vision<br/>(feeding_vision_schema)"]
        SvcAI["svc-ai-rag<br/>(ai_rag_schema + pgvector)"]
        SvcBiz["svc-commerce-ops<br/>(commerce_ops_schema)"]
        SvcNotif["svc-notification<br/>(notification_schema)"]
    end

    subgraph ExternalSvc["Dịch Vụ Bên Ngoài"]
        NotifyExt["Cổng Gửi Thông báo Ngoài<br/>(Web Push, SMTP Email, Messaging API)"]
        LLMProvider["Dịch vụ LLM & Embedding API<br/>(Phục vụ RAG Chatbot)"]
    end

    subgraph HumanUsers["Các Tác Nhân Người Dùng"]
        Farmer["Khách hàng / Người nuôi"]
        Admin["Quản trị viên"]
        Staff["Nhân sự Vận hành<br/>(Kho, Giao lắp, Bảo trì, CSKH)"]
    end

    Farmer <-->|"HTTPS / WSS"| WebApp
    Admin <-->|"HTTPS / WSS"| WebApp
    Staff <-->|"HTTPS / WSS"| WebApp
    WebApp <-->|"REST / WebSocket"| APIGW
    WebApp <-->|"WebRTC / LL-HLS"| MediaGW

    APIGW --> SvcAuth
    APIGW --> SvcPond
    APIGW --> SvcIoT
    APIGW --> SvcFeed
    APIGW --> SvcAI
    APIGW --> SvcBiz
    APIGW --> SvcNotif

    Node <-->|"MQTTS / HTTPS OTA"| MQTTBroker
    MQTTBroker <--> SvcIoT
    IPCam -->|"RTSP H.264"| MediaGW
    MediaGW -->|"Khung hình vùng ăn"| SvcFeed

    SvcPond <--> EventBus
    SvcIoT <--> EventBus
    SvcFeed <--> EventBus
    SvcAI <--> EventBus
    SvcBiz <--> EventBus
    EventBus --> SvcNotif

    SvcAI <-->|"Internal REST/gRPC<br/>(Circuit Breaker)"| SvcIoT
    SvcAI <--> LLMProvider
    SvcNotif --> NotifyExt
    NotifyExt -->|"Cảnh báo tức thời"| Farmer
```

### 2.1.2 Giao Diện Hệ Thống (System Interfaces)

| Mã giao diện | Hệ thống / Thành phần kết nối | Mô tả chức năng trao đổi | Giao thức |
|--------------|-------------------------------|--------------------------|-----------|
| **SYS-INT-001** | Bo mạch IoT AquaCare <-> `svc-iot-device` | Truyền bản ghi cảm biến, heartbeat, đồng bộ lô dữ liệu bù từ Flash, nhận lệnh rơ-le và mặt nạ `Disable` kênh ADC qua MQTT Broker. | MQTT over TLS (Port 8883) |
| **SYS-INT-002** | Kho Lưu trữ Gói OTA (`svc-iot-device`) | Phân phối tệp nhị phân firmware đã ký số và thông tin phiên bản/mã băm SHA-256 xuống ESP32/STM32. | HTTPS REST |
| **SYS-INT-003** | Camera IP <-> Media Gateway <-> `svc-feeding-vision` | Thu nhận luồng RTSP, chuyển mã sang WebRTC/LL-HLS độ trễ thấp trên trình duyệt và trích xuất khung hình vùng ăn cho mô hình CV. | RTSP -> WebRTC / LL-HLS |
| **SYS-INT-004** | SPA React/TS <-> `api-gateway` <-> 7 Microservices | Điểm vào thống nhất định tuyến mọi yêu cầu nghiệp vụ, kiểm tra JWT, giới hạn lưu lượng và gắn mã vết phân tán `X-Correlation-ID`. | HTTPS REST / gRPC / WSS |
| **SYS-INT-005** | Giao tiếp Bất đồng bộ Liên Dịch vụ (`event-bus`) | Truyền phát sự kiện miền (*Outbox & Choreography Saga*) giữa `svc-pond-config`, `svc-iot-device`, `svc-feeding-vision`, `svc-ai-rag`, `svc-commerce-ops` và `svc-notification`. | Async Event Bus (AMQP / Redis Streams) |
| **SYS-INT-006** | `svc-notification` & `svc-ai-rag` <-> Dịch vụ Ngoài | Gửi cảnh báo đa kênh (Web Push, SMTP, Messaging) và gọi API mô hình ngôn ngữ/embedding phục vụ trợ lý RAG. | HTTPS Webhook / SMTP |

### 2.1.3 Giao Diện Người Dùng (User Interfaces)

Ứng dụng Web AquaCare được phát triển dưới dạng Single Page Application (SPA) đáp ứng đa thiết bị (Responsive Web Design):
- **Độ phân giải màn hình hỗ trợ:** Tối ưu đầy đủ cho màn hình máy tính để bàn (`1280x720` đến `2560x1440`) và thiết bị di động/máy tính bảng ngoài hiện trường (`360x640` đến `1024x1366`).
- **Trình duyệt hỗ trợ:** Các phiên bản hiện hành (2 phiên bản chính gần nhất) của Google Chrome, Microsoft Edge, Mozilla Firefox và Apple Safari (macOS/iOS).
- **Tiêu chuẩn khả năng tiếp cận & trải nghiệm:** Tuân thủ nguyên tắc WCAG 2.1 Mức AA về độ tương phản màu sắc cho môi trường ánh sáng chói ngoài ao, kích thước vùng chạm tối thiểu `44x44 px` trên di động, hiển thị rõ ràng trạng thái phần cứng mà không yêu cầu người dùng có kiến thức lập trình.

### 2.1.4 Giao Diện Phần Cứng (Hardware Interfaces)

- **Kiến trúc vi điều khiển kép (Dual-MCU Standardized PCB):**
  - **STM32:** Đảm nhiệm lấy mẫu ADC chính xác cho các kênh cảm biến đang bật, thực thi khóa an toàn cục bộ và xuất tín hiệu điều khiển đóng/cắt rơ-le cách ly quang.
  - **ESP32:** Đảm nhiệm kết nối WiFi 2.4 GHz, duy trì phiên MQTT/TLS, lưu trữ hệ thống tệp bộ đệm Flash không bay hơi và quản lý quy trình tải/nạp OTA.
- **4 cổng cảm biến chuyên dụng (Polarized Sensor Ports):** (1) Cổng cảm biến pH, (2) Cổng cảm biến độ dẫn điện TDS, (3) Cổng cảm biến nhiệt độ nước chống thấm, (4) Cổng cảm biến mực nước. Tất cả sử dụng đầu cắm phân cực chống cắm ngược và chống ngắn mạch.
- **3 cổng rơ-le điều khiển tải (Polarized Relay Outputs):** Điều khiển đóng/cắt (1) Máy bơm nước, (2) Máy sục khí/quạt nước, (3) Động cơ máy cho ăn tự động.
- **Camera giám sát & máy quét mã vạch:** Camera IP ngoài trời (chuẩn chống nước IP66 trở lên) lắp thẳng đứng phía trên vùng cho ăn; cổng nhân viên kho hỗ trợ đầu đọc mã vạch USB HID hoặc quét mã qua camera thiết bị di động.

### 2.1.5 Giao Diện Phần Mềm (Software Interfaces)

| Mã giao diện | Thành phần phần mềm | Phiên bản khuyến nghị | Mục đích tích hợp trong Kiến trúc Microservices |
|--------------|---------------------|-----------------------|------------------------------------------------|
| **SW-ENV-001** | React & TypeScript | React 18+, TS 5+ | Xây dựng ứng dụng SPA kiểu mạnh giao tiếp thống nhất qua `api-gateway` cho cả 6 cổng vai trò. |
| **SW-ENV-002** | API Gateway & Docker Runtime | Docker 24+, Envoy/Kong/NGINX | Đóng gói độc lập 7 container microservices, định tuyến tập trung, Rate Limiting và Healthcheck. |
| **SW-ENV-003** | Supabase / PostgreSQL (Multi-Schema) | PostgreSQL 15+, `pgvector` | Cô lập lược đồ dữ liệu riêng cho từng microservice (*Schema-per-Service*), xác thực JWT, Realtime và kho vector SOP. |
| **SW-ENV-004** | MQTT Broker & Domain Event Bus | EMQX/Mosquitto + Redis Streams/RabbitMQ | Điều phối thông điệp IoT độ trễ `< 1s` và trục sự kiện bất đồng bộ (*Outbox / Saga*) giữa các microservices. |
| **SW-ENV-005** | Media Gateway (MediaMTX / WebRTC) | WebRTC / LL-HLS | Chuyển tiếp luồng camera IP sang trình duyệt độ trễ `<= 2s` và cấp luồng ảnh cho `svc-feeding-vision`. |
| **SW-ENV-006** | Microservices AI (`svc-feeding-vision`, `svc-ai-rag`) | Python 3.11+, FastAPI, PyTorch/ONNX | Container dịch vụ độc lập thực thi nhận diện cá/hạt cám, dự báo chuỗi thời gian ML và pipeline RAG. |
| **SW-ENV-007** | Toolchain Nhúng STM32 & ESP-IDF | C11 / C++17 | Phát triển firmware thời gian thực, mặt nạ ADC động, bộ đệm Flash và Dual-bank OTA bootloader. |

### 2.1.6 Giao Diện Truyền Thông (Communications Interfaces)

- **Giao thức mạng:** MQTT over TLS (telemetry, heartbeat, lệnh rơ-le, lệnh `Disable`/`Enable` kênh ADC), HTTPS RESTful API qua `api-gateway` (giao tiếp Bắc – Nam giữa Web và hệ thống), gRPC / Internal REST có Circuit Breaker & Async Event Bus (giao tiếp Đông – Tây giữa 7 microservices), WebSocket Secure `WSS` (đồng bộ trạng thái dashboard tức thời), RTSP/WebRTC (luồng video trực tiếp), UART/SPI có kiểm tra CRC (nội bộ STM32 <-> ESP32).
- **Định dạng dữ liệu & Hợp đồng giao diện:** Đặc tả hợp đồng dịch vụ trước khi lập trình (*Contract-First*) bằng **OpenAPI 3.1** (cho REST) và **AsyncAPI 2.6** (cho MQTT & Domain Events); truyền kèm header `X-Correlation-ID` và `Idempotency-Key` xuyên suốt các lệnh gọi dịch vụ.
- **Bảo mật truyền thông:** Mã hóa TLS 1.2/1.3 trên mọi kết nối bên ngoài; xác thực chữ ký JWT tại `api-gateway` kết hợp kiểm tra quyền chi tiết tại từng microservice và thông tin xác thực riêng gắn với địa chỉ MAC cho từng node IoT.

### 2.1.7 Ràng Buộc Bộ Nhớ & Lưu Trữ (Memory Constraints)

- **Bộ nhớ vi điều khiển nhúng:** Firmware ESP32 phải bố trí bảng phân vùng (Partition Table) hỗ trợ tối thiểu 2 khe ứng dụng OTA (`ota_0`, `ota_1`) để đảm bảo khôi phục an toàn (rollback) và dành phân vùng Flash không bay hơi riêng tối thiểu `1 MB` cho bộ đệm dữ liệu cảm biến khi mất mạng (lưu được tối thiểu 72 giờ đo đạc ở chu kỳ lấy mẫu chuẩn).
- **Tài nguyên tính toán biên:** Vi điều khiển STM32 và ESP32 không chạy các mô hình học sâu nặng để bảo toàn dung lượng RAM và khả năng phản hồi thời gian thực.

### 2.1.8 Chế Độ Vận Hành & Yêu Cầu Lắp Đặt Hiện Trường (Operations & Site Adaptation)

- **Các chế độ vận hành của Node IoT:** (1) *Trực tuyến chuẩn (Normal Online)*, (2) *Ngoại tuyến lưu đệm (Offline Buffering – vẫn duy trì hẹn giờ cục bộ và khóa an toàn phần cứng)*, (3) *Đồng bộ bù sau kết nối (Reconnection Batch Sync)*, và (4) *Cập nhật & Tự kiểm tra OTA (OTA Flashing & Self-test Rollback)*.
- **Yêu cầu thích ứng hiện trường:** Hộp điều khiển đặt tại ao phải sử dụng đầu cắm phân cực cho toàn bộ dây cảm biến và tải rơ-le; camera thị giác phục vụ cho ăn thích ứng phải được gá lắp hướng thẳng đứng từ trên xuống (`overhead vertical mount`) bao quát trọn vùng rải thức ăn cố định.

## 2.2 Chức Năng Sản Phẩm (Product Functions)

### Tổng Hợp Các Nhóm Tính Năng Cấp Cao

| Mã tính năng | Tên nhóm tính năng | Mô tả tóm tắt |
|--------------|--------------------|---------------|
| **F-001** | Quản lý đa hồ sơ ao & Gắn kết phần cứng | Tạo, sửa, xóa nhiều hồ sơ ao dưới một tài khoản và liên kết 1-1 mỗi ao với một bo mạch qua địa chỉ MAC. |
| **F-002** | Dashboard dạng thẻ tùy biến & Cơ chế `Hide` vs `Disable` | Thêm, xóa, đổi kích thước, sắp xếp thẻ widget; tách biệt ẩn thẻ giao diện (`Hide`) với lệnh ngắt lấy mẫu ADC phần cứng (`Disable`). |
| **F-003** | Giám sát chất lượng nước & Cảnh báo đa kênh | Hiển thị số liệu thời gian thực, trạng thái kết nối, biểu đồ lịch sử (pH, TDS, nhiệt độ, mực nước) và gửi cảnh báo tức thời qua Web/Email/Messaging. |
| **F-004** | Dự báo xu hướng nước bằng ML & Trợ lý RAG | Phân tích quỹ đạo chuỗi thời gian để cảnh báo sớm suy giảm chất lượng nước; tư vấn kỹ thuật qua chatbot RAG có tiêm dữ liệu cảm biến trực tiếp. |
| **F-005** | Cho ăn thích ứng 4 giai đoạn qua Thị giác & Cổng bảng chân trị | Kiểm tra khóa an toàn tổng hợp từ bảng chân trị Decoder + OR gate, đánh giá độ đói qua camera thẳng đứng, thử mồi vi lượng *micro-bait* và xả xung ngắt sớm khi cá no. |
| **F-006** | Phát trực tuyến Camera giám sát ao độ trễ thấp | Truyền hình ảnh trực tiếp từ camera IP ngoài ao lên trình duyệt web thông qua Media Gateway. |
| **F-007** | Điều khiển thiết bị tự động & Đồng bộ ngoại tuyến | Điều khiển 3 rơ-le (bơm, sục khí, máy cho ăn) thủ công hoặc theo lịch hẹn giờ; giám sát heartbeat và lưu đệm Flash khi rớt WiFi. |
| **F-008** | Quản lý và Cập nhật Firmware OTA an toàn | Cho phép Admin phát hành gói firmware và người dùng kích hoạt cập nhật từ xa kèm cơ chế kiểm tra toàn vẹn & tự động rollback. |
| **F-009** | Cửa hàng thiết bị trực tuyến & Yêu cầu bảo hành | Hỗ trợ khách hàng xem gói phần cứng, đặt mua trực tuyến, theo dõi đơn hàng và tạo phiếu yêu cầu bảo trì/bảo hành. |
| **F-010** | Hệ thống Cổng quản trị & 4 Cổng nghiệp vụ nhân sự | Giao diện chuyên biệt cho Admin, Nhân viên kho (quét mã vạch), Kỹ thuật viên giao lắp, Kỹ thuật viên bảo trì và Nhân viên CSKH. |

### Sơ Đồ Tổng Quan Chức Năng Theo Tác Nhân (High-Level Use Case Summary)

```mermaid
flowchart LR
    Farmer["Khách hàng / Người nuôi"]
    Admin["Quản trị viên"]
    Warehouse["Nhân viên kho"]
    Delivery["KTV Giao lắp"]
    Maint["KTV Bảo trì"]
    Support["Nhân viên CSKH"]

    subgraph AquaCare["Hệ Thống Nền Tảng AquaCare"]
        UC1["Cấu hình đa ao nuôi & Gắn mã MAC"]
        UC2["Tùy biến thẻ Dashboard, Hide thẻ & Disable cảm biến"]
        UC3["Giám sát Telemetry, Dự báo ML & Hỏi đáp RAG Chatbot"]
        UC4["Vận hành Cho ăn thích ứng 4 bước & Xem Live Camera"]
        UC5["Điều khiển Bơm/Sục khí/Máy ăn & Cập nhật OTA"]
        UC6["Đặt mua gói thiết bị & Gửi phiếu bảo hành"]
        UC7["Duyệt đơn, Quản lý Serial/OTA & Phân công nhân sự"]
        UC8["Quét mã vạch đóng gói thiết bị theo đơn"]
        UC9["Theo dõi giao hàng & Nghiệm thu lắp đặt tại ao"]
        UC10["Xử lý phiếu sửa chữa & Ghi nhật ký bảo trì"]
        UC11["Tiếp nhận & Giải đáp yêu cầu hỗ trợ khách hàng"]
    end

    Farmer --> UC1
    Farmer --> UC2
    Farmer --> UC3
    Farmer --> UC4
    Farmer --> UC5
    Farmer --> UC6

    Admin --> UC7
    Warehouse --> UC8
    Delivery --> UC9
    Maint --> UC10
    Support --> UC11
```

## 2.3 Đặc Điểm Người Dùng (User Characteristics)

### 2.3.1 Phân Lớp Người Dùng (User Classes)

| Nhóm người dùng | Mô tả trách nhiệm & Mục đích sử dụng | Trình độ kỹ thuật | Tần suất sử dụng |
|-----------------|--------------------------------------|-------------------|------------------|
| **Khách hàng / Người nuôi (`Customer / Farmer`)** | Chủ hộ nuôi cá cảnh, trại ươm giống hoặc trang trại cá thương phẩm; giám sát nước, cấu hình thẻ cảm biến, vận hành cho ăn, mua thiết bị và yêu cầu bảo trì. | Phổ thông (quen dùng smartphone/web cơ bản, không biết lập trình nhúng) | Hằng ngày / Liên tục nhiều lần trong ngày |
| **Quản trị viên (`Administrator`)** | Quản lý toàn bộ vận hành thương mại, tồn kho mã định danh thiết bị, phân công nhân sự, xuất bản gói firmware OTA và giám sát chỉ số hệ thống. | Cao (quản trị hệ thống & vận hành kỹ thuật) | Hằng ngày |
| **Nhân viên kho (`Warehouse Staff`)** | Chuẩn bị hàng hóa, quét mã vạch/serial thiết bị đối chiếu chính xác với đơn đặt hàng trước khi đóng gói xuất kho. | Trung bình (thao tác thiết bị quét mã và giao diện kho) | Hằng ngày theo ca xuất kho |
| **Kỹ thuật viên giao lắp (`Delivery Technician`)** | Vận chuyển thiết bị tới trại nuôi, lắp đặt bo mạch đầu cắm phân cực và camera, kiểm tra kết nối và cập nhật trạng thái lắp đặt. | Trung bình – Khá (hiểu biết điện dân dụng/IoT hiện trường, dùng web di động) | Hằng ngày ngoài hiện trường |
| **Kỹ thuật viên bảo trì (`Maintenance Technician`)** | Chẩn đoán lỗi phần cứng/cảm biến, thực hiện sửa chữa hoặc đổi trả bảo hành và cập nhật hồ sơ kỹ thuật trên phiếu bảo trì. | Cao (chuyên môn điện tử, cảm biến và thiết bị nhúng) | Theo phát sinh phiếu yêu cầu |
| **Nhân viên CSKH (`Support Representative`)** | Tư vấn sản phẩm, giải đáp thắc mắc vận hành, tiếp nhận phản ánh và điều phối phiếu hỗ trợ của khách hàng. | Trung bình (kỹ năng nghiệp vụ hỗ trợ & tra cứu hệ thống) | Hằng ngày trong giờ trực |

### 2.3.2 Chân Dung Người Dùng Điển Hình (User Personas)

**Chân dung 1: Anh Minh – Chủ trại nuôi cá thương phẩm & hệ thống tuần hoàn RAS**
- **Vai trò:** Người nuôi quy mô thương mại (quản lý 4 ao nuôi có gắn đủ 4 cảm biến và máy cho ăn tự động).
- **Mục tiêu:** Giảm hao hụt thức ăn viên đắt tiền, phát hiện sớm nguy cơ sập chất lượng nước ban đêm và kiểm tra ao từ xa qua video trực tiếp trên điện thoại.
- **Điểm đau (Pain Points):** Máy cho ăn hẹn giờ cũ vẫn xả cám khi trời mưa lạnh làm cá bỏ ăn và thối nước; WiFi ngoài ao đôi khi chập chờn làm mất lịch sử đo.
- **Kỹ năng kỹ thuật:** Sử dụng thành thạo ứng dụng web trên điện thoại nhưng không thể tự can thiệp mạch điện hay nạp code vi điều khiển.

**Chân dung 2: Chị Lan – Chủ cơ sở ươm giống và bể cá cảnh cao cấp**
- **Vai trò:** Người nuôi bể ươm quy mô vừa (chỉ cần theo dõi sát pH và nhiệt độ nước, không lắp cảm biến TDS và mực nước).
- **Mục tiêu:** Có một giao diện gọn sạch chỉ hiện đúng pH và nhiệt độ, không bị báo động giả từ các cổng cảm biến bỏ trống.
- **Điểm đau (Pain Points):** Các bộ đo đa chỉ tiêu trên thị trường liên tục kêu báo động lỗi trên cổng không cắm đầu dò và phải gọi thợ sửa firmware mới tắt được.
- **Kỹ năng kỹ thuật:** Phổ thông, ưu tiên thao tác bật/tắt trực quan bằng nút gạt trên màn hình.

**Chân dung 3: Anh Tuấn – Nhân viên kho kiêm Điều phối kỹ thuật thiết bị**
- **Vai trò:** Nhân sự vận hành nội bộ sử dụng cổng Kho và phối hợp cùng Quản trị viên.
- **Mục tiêu:** Gắn đúng số serial/MAC của từng bo mạch Dual-MCU vào từng đơn khách hàng bằng thao tác quét mã nhanh, tránh nhầm lẫn khi bảo hành về sau.
- **Điểm đau (Pain Points):** Ghi chép mã MAC thủ công bằng sổ sách dễ sai ký tự thập lục phân (`0-9, A-F`), gây lỗi khi khách hàng kích hoạt ao nuôi.
- **Kỹ năng kỹ thuật:** Trung bình, thao tác nhanh trên trình duyệt máy tính kết hợp máy quét mã vạch.

## 2.4 Các Ràng Buộc (Constraints)

### 2.4.1 Ràng Buộc Quy Chuẩn & An Toàn (Regulatory & Safety Requirements)
- **An toàn điện – nước hiện trường:** Tất cả các cổng cảm biến và ngõ ra rơ-le trên bo mạch phải sử dụng đầu cắm phân cực (polarized connectors) và tài liệu đặc tả chân cắm rõ ràng nhằm ngăn chặn đấu sai cực hoặc chập điện trong môi trường ẩm ướt của trại thủy sản.
- **Bảo vệ dữ liệu cá nhân & tài khoản:** Thông tin định danh khách hàng, địa chỉ trại nuôi, đơn hàng và luồng video camera riêng tư của từng trại phải được cô lập quyền truy cập nghiêm ngặt giữa các tài khoản.

### 2.4.2 Ràng Buộc Kỹ Thuật (Technical Constraints)
- **Chuẩn hóa phần cứng cố định:** Mọi cấu hình ao nuôi phải vận hành trên cùng một thiết kế bo mạch Dual-MCU (STM32 + ESP32) giới hạn tối đa **4 cổng cảm biến nước** (pH, TDS, nhiệt độ, mực nước) và **3 rơ-le điều khiển** (máy bơm, sục khí, máy cho ăn).
- **Kiến trúc Microservices & Cô lập dữ liệu bắt buộc:** Tầng Backend phải được phân tách thành các dịch vụ vi mô đóng gói container độc lập giao tiếp qua **API Gateway** và **Domain Event Bus**; mỗi microservice sở hữu lược đồ CSDL riêng biệt (*Schema/Database-per-Service* trên nền Supabase/PostgreSQL), nghiêm cấm truy vấn SQL `JOIN` trực tiếp xuyên qua bảng dữ liệu của dịch vụ khác.
- **Ngăn xếp công nghệ bắt buộc:** Frontend xây dựng bằng **React và TypeScript**; hạ tầng dữ liệu, Auth, Realtime và Vector Store sử dụng **Supabase/PostgreSQL**; Firmware nhúng phát triển bằng **C/C++** giao tiếp qua **MQTT**; các microservice AI (`svc-feeding-vision`, `svc-ai-rag`) phải thực thi trên máy chủ chuyên dụng thay vì chạy trên vi điều khiển.
- **Kiến trúc tổng hợp logic an toàn:** Cổng khóa liên động an toàn trước khi cho ăn bắt buộc phải được tổng hợp và kiểm chứng tự động từ bảng chân trị vét cạn dựa trên kiến trúc **Bộ giải mã và Cổng HOẶC (Decoder and OR-gate architecture)**, không được viết chuỗi rẽ nhánh thủ công thiếu kiểm chứng.

### 2.4.3 Ràng Buộc Kinh Doanh, Nhân Sự & Tiến Độ (Business & Resource Constraints)
- **Thời gian thực hiện & Chu kỳ Sprint 1 tuần:** Toàn bộ hệ thống phần cứng, firmware, cụm 7 microservices, nền tảng web, mô hình AI, kiểm thử trên 2 kịch bản ao thực nghiệm và hồ sơ nghiên cứu khoa học phải hoàn thành trọn vẹn trong **8 tuần**, tổ chức thành **8 Sprint Agile Scrum liên tiếp (mỗi Sprint kéo dài đúng 1 tuần)** bởi đội ngũ **6 thành viên (`M1` – `M6`)** với tổng quỹ nỗ lực 1.200 giờ công.
- **Phạm vi bàn giao thực nghiệm:** Hệ thống phải chứng minh khả năng vận hành đồng thời tối thiểu **02 kịch bản ao mẫu khác nhau** (01 hệ thống tuần hoàn RAS và 01 bể ươm giống phụ trợ có cấu hình cảm biến và lịch cho ăn khác nhau) trên cùng một nền tảng Web duy nhất.

## 2.5 Giả Định và Phụ Thuộc (Assumptions and Dependencies)

### Các Giả Định (Assumptions)

| Mã giả định | Nội dung giả định | Tác động nếu giả định không đúng |
|-------------|-------------------|----------------------------------|
| **A-001** | Khu vực lắp đặt tại trại nuôi có nguồn điện lưới/dự phòng ổn định cho bo mạch, máy bơm, sục khí, máy cho ăn và có phủ sóng WiFi 2.4 GHz (dù có thể gián đoạn tạm thời). | Nếu mất điện hoàn toàn và không có UPS, các cơ cấu chấp hành và camera sẽ ngừng hoạt động (hệ thống đám mây chỉ phát hiện được trạng thái mất heartbeat). |
| **A-002** | Camera giám sát vùng cho ăn được lắp đặt cố định theo phương thẳng đứng từ trên xuống, có đủ ánh sáng tự nhiên hoặc đèn chiếu sáng ban ngày trong khung giờ cho ăn. | Nếu góc lắp quá nghiêng hoặc thiếu sáng nghiêm trọng, độ chính xác phát hiện mật độ đàn cá và hạt mồi thử vi lượng sẽ suy giảm. |
| **A-003** | Người nuôi sử dụng loại thức ăn viên nổi (floating pellets) hoặc thức ăn có thời gian nổi đủ lâu trong giai đoạn thử mồi vi lượng và xả xung. | Nếu dùng thức ăn chìm tức thì, camera bề mặt không thể đếm chính xác lượng thức ăn dư tích tụ trên mặt nước (chỉ đánh giá được qua chuyển động quẫy đớp của đàn cá). |
| **A-004** | Các đầu dò cảm biến hóa lý (đặc biệt là đầu dò điện cực pH và TDS) được hiệu chuẩn định kỳ theo quy trình hướng dẫn SOP đi kèm sản phẩm. | Sai số trôi điện cực vật lý theo thời gian có thể làm lệch giá trị đo thực tế dù mạch ADC và phần mềm hoạt động chính xác. |

### Các Phụ Thuộc (Dependencies)

| Mã phụ thuộc | Thành phần phụ thuộc | Loại phụ thuộc | Tác động tới hệ thống |
|--------------|----------------------|----------------|-----------------------|
| **D-001** | Dịch vụ đám mây Supabase (PostgreSQL, Auth, Realtime, `pgvector`) | Hạ tầng Đám mây bên thứ ba | Ảnh hưởng trực tiếp đến xác thực người dùng, lưu trữ dữ liệu lịch sử, đồng bộ UI thời gian thực và truy vấn tri thức RAG. |
| **D-002** | Hạ tầng Media Gateway & Máy chủ GPU/CPU Suy luận AI | Hạ tầng Máy chủ chuyên dụng | Quyết định độ trễ phát video trực tiếp và tốc độ phản hồi của thuật toán cho ăn thích ứng bằng thị giác máy tính. |
| **D-003** | Dịch vụ LLM / Embedding API và Cổng gửi Email/Messaging | Dịch vụ API bên ngoài | Cần thiết để sinh câu trả lời ngôn ngữ tự nhiên cho chatbot RAG và chuyển phát cảnh báo ngoài trình duyệt (Email/Tin nhắn). |
| **D-004** | Nguồn cung linh kiện phần cứng (STM32, ESP32, cảm biến nước, đầu cắm phân cực, Camera IP) | Phần cứng vật lý | Cần hoàn tất gia công, lắp ráp và tích hợp ở Gói công việc 2–3 (**Sprint 2 – Sprint 4 / Tuần 2–4**) để kịp phục vụ thử nghiệm cho ăn thích ứng và kiểm chứng 2 kịch bản ao ở Sprint 5–8. |

---

# 3. Yêu Cầu Chi Tiết (Specific Requirements)

## 3.1 Yêu Cầu Giao Diện Bên Ngoài (External Interface Requirements)

### 3.1.1 Giao Diện Người Dùng (User Interfaces)

| Mã UI | Màn hình / Thành phần giao diện | Mô tả chi tiết yêu cầu giao diện |
|-------|---------------------------------|----------------------------------|
| **UI-001** | Trang Đăng nhập, Đăng ký & Điều hướng Vai trò | Biểu mẫu xác thực tài khoản và tự động điều hướng người dùng tới đúng cổng giao diện theo vai trò RBAC sau khi đăng nhập. |
| **UI-002** | Giao diện Quản lý Danh sách Ao & Gắn kết MAC | Cho phép người nuôi tạo/sửa hồ sơ nhiều ao, nhập hoặc quét địa chỉ MAC của bo mạch điều khiển và chuyển đổi nhanh giữa các ao. |
| **UI-003** | Bảng Điều khiển Dạng thẻ Tùy biến (Modular Card Dashboard) | Lưới hiển thị các thẻ widget cảm biến (pH, TDS, nhiệt độ, mực nước, trạng thái kết nối) và công tắc thiết bị; hỗ trợ thêm, xóa, thay đổi kích thước (resize) và kéo thả sắp xếp vị trí thẻ. |
| **UI-004** | Bảng Điều khiển Kép `Hide` vs `Disable` & Cài đặt Cảnh báo | Cung cấp hai nút tác vụ tách biệt rõ ràng kèm nhãn giải thích: **Ẩn thẻ (`Hide`)** và **Tắt cảm biến phần cứng (`Disable`)**, đi kèm biểu mẫu cài đặt ngưỡng min/max và kênh thông báo độc lập cho từng thông số. |
| **UI-005** | Màn hình Biểu đồ Lịch sử & Cảnh báo Dự báo ML | Biểu đồ chuỗi thời gian tương tác (theo giờ/ngày/tuần), đánh dấu các vùng dữ liệu đồng bộ bù từ offline và hiển thị dải dự báo xu hướng suy giảm chất lượng nước. |
| **UI-006** | Màn hình Cho ăn Thích ứng & Xem Video Trực tiếp | Khung phát video trực tiếp độ trễ thấp tích hợp lớp phủ (overlay) trạng thái vùng cho ăn, bảng cấu hình hạn mức/khung giờ/thời gian nghỉ và thanh tiến trình 4 bước cho ăn thích ứng. |
| **UI-007** | Bảng Điều khiển Thiết bị, Hẹn giờ & Cập nhật OTA | Công tắc bật/tắt thủ công có phản hồi trạng thái chạy thực tế cho bơm, sục khí, máy cho ăn; trình lập lịch hẹn giờ và nút kích hoạt nâng cấp firmware OTA kèm thanh tiến độ. |
| **UI-008** | Cửa sổ Trợ lý Kỹ thuật RAG Chatbot | Khung hội thoại trực tuyến hiển thị ngữ cảnh thông số hiện tại của ao đang chọn, trả lời tư vấn xử lý sự cố kèm trích dẫn quy trình SOP. |
| **UI-009** | Cửa hàng Thiết bị Trực tuyến & Trung tâm Bảo hành | Trang danh mục gói phần cứng AquaCare, giỏ hàng, đặt mua trực tuyến, theo dõi tiến độ giao lắp và biểu mẫu gửi phiếu yêu cầu bảo trì/bảo hành. |
| **UI-010** | Cổng Nhân viên Kho (Warehouse Portal) | Giao diện danh sách đơn chờ đóng gói tích hợp ô nhận tín hiệu máy quét mã vạch/camera để đối chiếu và gắn mã serial/MAC thiết bị vào đơn hàng. |
| **UI-011** | Cổng Kỹ thuật viên Giao lắp & Bảo trì (Field & Maintenance Portals) | Giao diện tối ưu di động cho KTV Giao lắp cập nhật nhiệm vụ lắp đặt tại ao và cho KTV Bảo trì ghi nhận chẩn đoán, nhật ký sửa chữa theo phiếu. |
| **UI-012** | Cổng Chăm sóc Khách hàng & Cổng Quản trị viên (Support & Admin Portals) | Giao diện xử lý hội thoại/phiếu hỗ trợ cho CSKH; bảng điều khiển tổng hợp duyệt đơn, quản lý kho serial, phát hành tệp nhị phân OTA, phân công nhân sự và thống kê cho Admin. |

### 3.1.2 Giao Diện Phần Cứng (Hardware Interfaces)

| Mã HW | Giao diện phần cứng | Mô tả kỹ thuật chi tiết |
|-------|---------------------|-------------------------|
| **HW-001** | Giao diện Cảm biến pH | Cổng đo điện áp tương tự trở kháng cao kết nối tới kênh ADC của STM32 thông qua đầu cắm phân cực 3/4 chân chống cắm ngược, dải đo `0.00 – 14.00 pH`. |
| **HW-002** | Giao diện Cảm biến Độ dẫn điện TDS | Cổng đo tín hiệu tương tự bù nhiệt kết nối kênh ADC của STM32 qua đầu cắm phân cực, dải đo `0 – 2000 ppm` (hoặc mở rộng theo hệ số đầu dò). |
| **HW-003** | Giao diện Cảm biến Nhiệt độ Nước | Cổng giao tiếp kỹ thuật số 1-Wire / Analog chống thấm kết nối STM32 qua đầu cắm phân cực, dải đo `0.0 °C – 60.0 °C`. |
| **HW-004** | Giao diện Cảm biến Mực nước | Cổng đo mực nước (siêu âm chống nước / áp suất / phao tuyến tính) kết nối STM32 qua đầu cắm phân cực, phản ánh chiều cao hoặc phần trăm mực nước ao/bể. |
| **HW-005** | Cụm 3 Ngõ ra Rơ-le Điều khiển | 3 kênh rơ-le cách ly quang trên bo mạch do STM32 điều khiển thông qua đầu nối nguồn phân cực cho **Máy bơm nước**, **Máy sục khí** và **Máy cho ăn tự động**. |
| **HW-006** | Liên kết Nội bộ STM32 <-> ESP32 | Đường truyền nối tiếp tốc độ cao (UART/SPI) truyền khung dữ liệu đo đạc, mặt nạ bật/tắt kênh ADC, trạng thái rơ-le và luồng nạp firmware có mã kiểm tra lỗi CRC16/CRC32. |
| **HW-007** | Bộ nhớ Flash Không bay hơi (Non-volatile Flash) | Vùng nhớ Flash tích hợp trên mô-đun ESP32 dùng lưu cấu hình bền vững, phân vùng OTA kép và bộ đệm vòng lưu bản ghi telemetry khi mất WiFi. |
| **HW-008** | Camera IP Giám sát & Thị giác | Camera IP độ phân giải tối thiểu `1080p @ 15–30 fps`, kết nối mạng LAN/WiFi, cung cấp luồng hình ảnh thẳng đứng vùng cho ăn và góc quan sát ao. |

### 3.1.3 Giao Diện Phần Mềm (Software Interfaces)

| Mã SW | Giao diện phần mềm | Mô tả tích hợp chi tiết trong hệ sinh thái Microservices |
|-------|--------------------|---------------------------------------------------------|
| **SW-001** | Cổng API Gateway (`api-gateway`) | Cổng định tuyến Bắc – Nam duy nhất cho ứng dụng Web; kiểm tra chữ ký JWT, kiểm soát Rate Limit, kích hoạt Circuit Breaker và gắn `X-Correlation-ID`. |
| **SW-002** | Hạ tầng Supabase PostgreSQL (7 Isolated Schemas) | Cung cấp 7 schema dữ liệu cô lập tương ứng 7 microservices (`identity_schema`, `pond_config_schema`, `iot_device_schema`, `feeding_vision_schema`, `ai_rag_schema`, `commerce_ops_schema`, `notification_schema`) kèm RLS. |
| **SW-003** | Trục Sự kiện Miền (`event-bus`) & Realtime Push | Phân phối sự kiện bất đồng bộ theo chuẩn AsyncAPI giữa các microservices (*Transactional Outbox / Saga*) và đẩy cập nhật WebSocket tức thời lên trình duyệt. |
| **SW-004** | Kho Tri thức Vector (`pgvector` thuộc `svc-ai-rag`) | Lưu trữ vector embedding của sổ tay vận hành thủy sản (SOPs) độc quyền bên trong `ai_rag_schema` phục vụ truy vấn ngữ nghĩa cho trợ lý RAG. |
| **SW-005** | Dịch vụ Thị giác & Cho ăn (`svc-feeding-vision`) | Nhận luồng khung hình từ Media Gateway, thực thi bảng chân trị Decoder + OR gate, chạy nhận diện cá/viên thức ăn và điều phối xung cho ăn qua `svc-iot-device`. |
| **SW-006** | Dịch vụ Dự báo ML & RAG (`svc-ai-rag`) | Tiêu thụ luồng sự kiện telemetry để dự báo xu hướng suy giảm chất lượng nước; gọi API nội bộ sang `svc-iot-device` lấy snapshot số liệu ao tiêm vào hội thoại LLM. |
| **SW-007** | Media Streaming Gateway API | Chuyển đổi luồng RTSP của camera IP sang WebRTC / Low-Latency HLS có xác thực token phiên cấp bởi `api-gateway` / `svc-pond-config`. |

### 3.1.4 Giao Diện Truyền Thông (Communications Interfaces)

| Mã COM | Giao diện truyền thông | Mô tả đặc tả giao thức |
|--------|------------------------|------------------------|
| **COM-001** | Kênh Telemetry & Heartbeat MQTT | Chủ đề phân cấp theo địa chỉ MAC (`aquacare/nodes/{mac}/telemetry`, `aquacare/nodes/{mac}/heartbeat`) kết nối vào `svc-iot-device`, mã hóa TLS, QoS 1 cho mẫu đo. |
| **COM-002** | Kênh Lệnh Điều khiển & Cấu hình MQTT | Chủ đề `aquacare/nodes/{mac}/commands` và `aquacare/nodes/{mac}/ack` với QoS 1 xác nhận hai chiều cho lệnh rơ-le, mặt nạ `Disable` kênh ADC và lệnh OTA. |
| **COM-003** | Kênh Đồng bộ Dữ liệu Ngoại tuyến MQTT/HTTPS | Truyền lô bản ghi lưu đệm từ Flash (`aquacare/nodes/{mac}/offline-sync`) kèm `recorded_at` và `Idempotency-Key` chống trùng lặp tại `svc-iot-device`. |
| **COM-004** | Giao thức Gateway Bắc – Nam (HTTPS & WSS) | HTTPS (TLS 1.3, chuẩn OpenAPI 3.1) cho mọi yêu cầu từ SPA qua `api-gateway` và `WSS` cho kênh cập nhật trạng thái trực tuyến. |
| **COM-005** | Giao thức Đông – Tây Liên Microservices (gRPC/REST & Event Bus) | Gọi đồng bộ nội bộ có Timeout/Circuit Breaker và truyền thông điệp sự kiện bất đồng bộ (AsyncAPI) có đính kèm `X-Correlation-ID` để truy vết phân tán. |
| **COM-006** | Giao thức Truyền tải Video & Tải Gói OTA | WebRTC / LL-HLS cho luồng camera trực tiếp độ trễ `<= 2s`; HTTPS GET hỗ trợ `HTTP Range` và xác thực mã băm SHA-256 cho gói nhị phân OTA. |

---

## 3.2 Yêu Cầu Chức Năng (Functional Requirements)

> **Quy ước mức độ ưu tiên (MoSCoW):** **Must (Bắt buộc)** – Cốt lõi để hệ thống vận hành thành công; **Should (Nên có)** – Quan trọng, gia tăng giá trị lớn; **Could (Có thể có)** – Tiện ích bổ sung. Từ khóa **"Hệ thống phải..."** tương ứng với mệnh lệnh bắt buộc `"The system shall..."` theo chuẩn IEEE 830.

---

### 3.2.1 Phân Hệ Định Danh & Phân Quyền Truy Cập (Authentication & RBAC)

#### FR-AUTH-001: Xác Thực Người Dùng và Phân Quyền Truy Cập Theo Vai Trò

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-AUTH-001 |
| **Mô tả** | Hệ thống phải xác thực danh tính người dùng bằng mã thông báo phiên bảo mật (JWT) và thực thi phân quyền truy cập dựa trên vai trò (RBAC) tách biệt nghiêm ngặt giữa 6 vai trò: Khách hàng/Người nuôi, Quản trị viên, Nhân viên kho, Kỹ thuật viên giao lắp, Kỹ thuật viên bảo trì và Nhân viên hỗ trợ khách hàng. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c, 3.2.d (Security & RBAC) |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Thông tin đăng nhập của người dùng (Email/Tên đăng nhập và Mật khẩu) hoặc JWT phiên hiện hành.
- Đường dẫn tài nguyên hoặc yêu cầu gọi API kèm vai trò của tài khoản.

**Xử lý (Processing):**
1. Xác minh thông tin đăng nhập thông qua dịch vụ Supabase Auth và cấp phát cặp Access Token / Refresh Token có gắn thuộc tính vai trò (`role`).
2. Kiểm tra quyền của vai trò trên cả tầng định tuyến giao diện React lẫn tầng chính sách cơ sở dữ liệu (Row-Level Security) trước khi trả dữ liệu hoặc thực thi thao tác.
3. Ghi nhận nhật ký kiểm toán (audit log) đối với các thao tác nhạy cảm (phát hành OTA, thay đổi phân quyền, gắn kết mã MAC).

**Đầu ra (Outputs):**
- Phiên đăng nhập hợp lệ và chuyển hướng tới đúng cổng giao diện tương ứng với vai trò người dùng.

**Xử lý lỗi (Error Handling):**
- Thông tin đăng nhập sai hoặc tài khoản bị khóa: Trả về mã lỗi `401 Unauthorized` kèm thông báo rõ ràng, giới hạn tần suất thử sai liên tiếp.
- Truy cập trái phép sang cổng của vai trò khác hoặc dữ liệu ao của khách hàng khác: Từ chối ngay lập tức với mã `403 Forbidden`.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Người dùng thuộc mỗi vai trò trong 6 vai trò chỉ nhìn thấy và gọi được API thuộc phạm vi nghiệp vụ được cấp phép.
- [ ] Khách hàng A không thể đọc dữ liệu cảm biến, luồng video hay điều khiển thiết bị thuộc ao nuôi của Khách hàng B trong 100% các phép thử truy cập chéo.

---

### 3.2.2 Phân Hệ Cấu Hình Ao Nuôi & Quản Lý Dashboard Dạng Thẻ (Pond Configuration & Dashboard Management)

#### FR-POND-001: Quản Lý Đa Hồ Sơ Ao Nuôi và Gắn Kết Bo Mạch Qua Địa Chỉ MAC

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-POND-001 |
| **Mô tả** | Hệ thống phải cho phép một tài khoản người nuôi tạo, chỉnh sửa, lưu trữ nhiều hồ sơ ao nuôi và gắn kết duy nhất mỗi hồ sơ ao với một bo mạch điều khiển phần cứng thông qua địa chỉ MAC của thiết bị. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c (Pond configuration) – Liên kết BO-01 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Thông tin hồ sơ ao: Tên ao/bể, loại mô hình nuôi (bể cá cảnh, bể ươm giống, ao thương phẩm, hệ thống RAS), thể tích/diện tích, đối tượng nuôi, thông tin luồng Camera IP (nếu có).
- Địa chỉ MAC phần cứng chuẩn định dạng `XX:XX:XX:XX:XX:XX` (hoặc mã QR trên nhãn bo mạch).

**Xử lý (Processing):**
1. Kiểm tra tính hợp lệ cú pháp của địa chỉ MAC và đối chiếu với danh mục thiết bị đã đăng ký trong kho phần cứng của hệ thống.
2. Xác minh địa chỉ MAC chưa bị gắn kết đồng thời vào một hồ sơ ao đang hoạt động khác.
3. Tạo bản ghi liên kết 1-1 giữa `pond_id` và `device_mac`, đồng thời khởi tạo cấu hình mặc định cho 4 kênh cảm biến và 3 kênh rơ-le.

**Đầu ra (Outputs):**
- Hồ sơ ao nuôi mới được kích hoạt trên danh sách ao của người dùng và sẵn sàng nhận dữ liệu MQTT từ địa chỉ MAC tương ứng.

**Xử lý lỗi (Error Handling):**
- Địa chỉ MAC sai định dạng hoặc không tồn tại trong danh mục thiết bị chính hãng: Hiển thị thông báo lỗi cụ thể và từ chối gắn kết.
- Địa chỉ MAC đang được gắn với một ao khác: Thông báo xung đột gắn kết và yêu cầu gỡ liên kết cũ hoặc xác minh quyền sở hữu trước khi chuyển đổi.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Một tài khoản khách hàng tạo và chuyển đổi mượt mà giữa tối thiểu 2 hồ sơ ao khác nhau (ví dụ: Ao tuần hoàn RAS và Bể ươm giống).
- [ ] Hệ thống ngăn chặn 100% trường hợp hai hồ sơ ao đang hoạt động gắn trùng cùng một địa chỉ MAC tại cùng một thời điểm.

---

#### FR-POND-002: Tùy Biến Bố Cục Thẻ Widget Trên Bảng Điều Khiển Chính

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-POND-002 |
| **Mô tả** | Hệ thống phải cho phép người dùng thêm, xóa, thay đổi kích thước và sắp xếp lại vị trí các thẻ widget hiển thị chỉ số cảm biến và công tắc điều khiển thiết bị trên bảng điều khiển chính của từng ao nuôi. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.a, 3.2.b, 3.2.c (Card-based dashboard) – Liên kết BO-01, BO-02 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Thao tác thêm/xóa thẻ từ thư viện widget của ao, thao tác kéo thả vị trí `(x, y)` và kéo giãn kích thước `(w, h)` trên lưới giao diện.

**Xử lý (Processing):**
1. Cập nhật cấu trúc bố cục lưới động (grid layout) theo kích thước màn hình hiện tại (Desktop/Mobile) mà không làm chồng lấn các thẻ.
2. Lưu trữ bền vững cấu hình bố cục JSON của từng hồ sơ ao lên cơ sở dữ liệu Supabase gắn với tài khoản người dùng.

**Đầu ra (Outputs):**
- Giao diện dashboard cập nhật tức thời theo bố cục mới và giữ nguyên bố cục này trong các lần đăng nhập tiếp theo trên mọi thiết bị.

**Xử lý lỗi (Error Handling):**
- Lỗi kết nối mạng khi đang lưu bố cục: Giữ tạm cấu hình trên bộ nhớ trình duyệt, thông báo trạng thái chờ đồng bộ và cho phép thử lưu lại.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Người dùng có thể thêm mới, gỡ bỏ, thay đổi kích thước và kéo thả đổi chỗ bất kỳ thẻ cảm biến hoặc thẻ công tắc thiết bị nào.
- [ ] Sau khi tải lại trang (F5) hoặc đăng nhập lại, bố cục thẻ của từng ao được khôi phục chính xác 100% như lần lưu gần nhất.

---

#### FR-POND-003: Cơ Chế Kép Tách Biệt Giữa Ẩn Thẻ Giao Diện (`Hide`) và Vô Hiệu Hóa Lấy Mẫu Phần Cứng (`Disable`)

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-POND-003 |
| **Mô tả** | Hệ thống phải cung cấp hai cơ chế điều khiển độc lập cho từng kênh cảm biến: (1) **Ẩn thẻ (`Hide`)** chỉ ẩn widget khỏi màn hình dashboard trong khi phần cứng vẫn tiếp tục lấy mẫu và duy trì cảnh báo an toàn đã cài đặt; và (2) **Vô hiệu hóa cảm biến (`Disable`)** gửi lệnh mạng xuống vi điều khiển để dừng hoàn toàn việc đọc ADC trên kênh đó mà không cần nạp lại firmware. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.a, 3.2.b, 3.2.c (Dual Hide vs Disable mechanism) – Liên kết BO-01, BO-02 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Mã hồ sơ ao (`pond_id`), mã kênh cảm biến (`PH`, `TDS`, `TEMP`, `LEVEL`) và lệnh chuyển trạng thái từ người dùng: `HIDE_WIDGET` / `SHOW_WIDGET` hoặc `DISABLE_SENSOR` / `ENABLE_SENSOR`.

**Xử lý (Processing):**
1. **Nếu là thao tác `Hide` / `Show`:** Chỉ cập nhật cờ `is_hidden` trong cấu hình hiển thị UI trên Cloud; tuyệt đối không gửi lệnh ngắt ADC xuống bo mạch; luồng thu nhận dữ liệu và bộ kiểm tra ngưỡng cảnh báo vẫn giữ nguyên hoạt động.
2. **Nếu là thao tác `Disable` / `Enable`:**
   - Cập nhật trạng thái mong muốn của kênh và phát bản tin lệnh cấu hình MQTT QoS 1 tới ESP32 của bo mạch.
   - ESP32 chuyển lệnh qua UART/SPI xuống STM32 để cập nhật thanh ghi mặt nạ lấy mẫu (ADC channel sampling mask), dừng đọc kênh bị `Disable` và phản hồi bản tin xác nhận (`ACK`) lên Cloud.
   - Trên Cloud, tạm dừng bộ kiểm tra cảnh báo vượt ngưỡng cho kênh đã bị `Disable` để triệt tiêu cảnh báo giả.

**Đầu ra (Outputs):**
- Trạng thái hiển thị thẻ và trạng thái lấy mẫu phần cứng (`Đang đo` / `Đang ẩn thẻ - vẫn đo ngầm` / `Đã tắt lấy mẫu phần cứng`) được phản ánh rõ ràng trên giao diện cấu hình ao.

**Xử lý lỗi (Error Handling):**
- Bo mạch đang ngoại tuyến khi người dùng bấm `Disable`: Hệ thống chuyển kênh sang trạng thái `Chờ đồng bộ lệnh (Pending Sync)`, tạm tắt cảnh báo giả trên Cloud ngay lập tức và tự động đẩy lệnh xuống bo mạch ngay khi thiết bị kết nối lại.
- Người dùng cố tình `Disable` kênh cảm biến bắt buộc đang được gắn làm điều kiện khóa an toàn cho chế độ Cho ăn thích ứng (như pH hoặc Nhiệt độ): Hệ thống hiển thị hộp thoại cảnh báo tác động rõ ràng và yêu cầu xác nhận hoặc chuyển chế độ cho ăn phù hợp trước khi áp dụng.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Khi một cảm biến ở trạng thái `Hide`, thẻ biến mất khỏi dashboard chính nhưng dữ liệu mới vẫn tiếp tục ghi vào biểu đồ lịch sử và cảnh báo vượt ngưỡng vẫn kích hoạt bình thường.
- [ ] Khi một cảm biến ở trạng thái `Disable` (kể cả khi cổng vật lý không cắm đầu dò), STM32 ngừng gửi giá trị đo của kênh đó sau khi nhận `ACK` và không phát sinh bất kỳ cảnh báo giả nào.

---

#### FR-POND-004: Cấu Hình Ngưỡng Cảnh Báo và Thông Báo Độc Lập Theo Từng Chỉ Số

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-POND-004 |
| **Mô tả** | Hệ thống phải cho phép người dùng thiết lập ngưỡng giới hạn an toàn tối thiểu/tối đa và tùy chọn bật/tắt kênh nhận thông báo cảnh báo một cách độc lập cho từng thông số chất lượng nước trên mỗi ao nuôi. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.a, 3.2.c (Independent alert notification settings) – Liên kết BO-01, BO-02 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Ngưỡng dưới (`min_threshold`), ngưỡng trên (`max_threshold`), độ trễ chống dao động (`hysteresis` / thời gian duy trì vượt ngưỡng) và tùy chọn kênh nhận cảnh báo (Web Notification, Email, Messaging) cho từng chỉ số (`PH`, `TDS`, `TEMP`, `LEVEL`).

**Xử lý (Processing):**
1. Kiểm tra ràng buộc logic miền giá trị vật lý (ví dụ: `0 <= pH_min < pH_max <= 14`, `temp_min < temp_max`).
2. Lưu cấu hình ngưỡng riêng biệt cho từng `pond_id` và áp dụng ngay cho luồng đánh giá cảnh báo thời gian thực cũng như thông số đầu vào của bảng chân trị khóa an toàn cho ăn.

**Đầu ra (Outputs):**
- Cấu hình ngưỡng cảnh báo có hiệu lực tức thời mà không cần khởi động lại thiết bị nhúng.

**Xử lý lỗi (Error Handling):**
- Giá trị ngưỡng dưới lớn hơn hoặc bằng ngưỡng trên, hoặc nằm ngoài dải đo vật lý của cảm biến: Báo lỗi kiểm tra dữ liệu tại chỗ (inline validation) và không cho lưu.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Hai ao nuôi dưới cùng một tài khoản có thể lưu và vận hành hai bộ ngưỡng pH và nhiệt độ hoàn toàn khác nhau.
- [ ] Người dùng có thể bật cảnh báo qua Email cho pH nhưng chỉ bật cảnh báo trên Web cho mực nước một cách độc lập.

---

### 3.2.3 Phân Hệ Giám Sát Chất Lượng Nước, Dự Báo Học Máy & Trợ Lý Kỹ Thuật RAG

#### FR-MON-001: Hiển Thị Telemetry Thời Gian Thực, Trạng Thái Kết Nối và Biểu Đồ Lịch Sử

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-MON-001 |
| **Mô tả** | Hệ thống phải hiển thị số liệu đo đạc thời gian thực, trạng thái kết nối trực tuyến/ngoại tuyến của bo mạch và biểu đồ lịch sử theo mốc thời gian cho các chỉ số pH, TDS, nhiệt độ nước và mực nước. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.c (Water quality monitoring) – Liên kết BO-02, BO-04 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Bản ghi dữ liệu cảm biến từ MQTT Broker lưu vào Supabase và bộ lọc khoảng thời gian xem lịch sử của người dùng (1 giờ, 24 giờ, 7 ngày, 30 ngày hoặc khoảng tùy chọn).

**Xử lý (Processing):**
1. Đẩy bản ghi mới nhất qua kênh WebSocket (Supabase Realtime) lên các thẻ cảm biến đang hiển thị trên trình duyệt.
2. Cập nhật huy hiệu trạng thái kết nối thiết bị (`Online` / `Offline` kèm thời điểm nhận bản tin cuối cùng).
3. Truy vấn chuỗi dữ liệu lịch sử (đã gộp cả dữ liệu trực tuyến lẫn dữ liệu đồng bộ bù từ bộ đệm Flash) để dựng biểu đồ đường tương tác.

**Đầu ra (Outputs):**
- Giá trị số hiện thời có mã màu trạng thái (An toàn / Cảnh báo / Nguy hiểm), chỉ báo kết nối thiết bị và biểu đồ biến thiên theo thời gian.

**Xử lý lỗi (Error Handling):**
- Giá trị cảm biến báo lỗi phần cứng đầu dò (out-of-range / sensor fault code từ STM32): Hiển thị trạng thái `Lỗi đầu dò` thay vì vẽ giá trị nhiễu cực đoan làm sai lệch tỷ lệ biểu đồ.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Số liệu mới từ bo mạch hiển thị lên dashboard của người dùng với độ trễ truyền thông dưới 1 giây trong điều kiện mạng bình thường.
- [ ] Biểu đồ lịch sử hỗ trợ thu phóng, xem giá trị chi tiết tại từng điểm thời gian cho cả 4 thông số nước.

---

#### FR-MON-002: Phát Cảnh Báo Tức Thời Đa Kênh Khi Vượt Ngưỡng Hoặc Mất Kết Nối

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-MON-002 |
| **Mô tả** | Hệ thống phải gửi cảnh báo tức thời qua thông báo trình duyệt web, thư điện tử (Email) hoặc kênh nhắn tin (Messaging) khi bất kỳ chỉ số nước đang hoạt động nào vượt ra ngoài ngưỡng an toàn, khi mô hình học máy phát hiện xu hướng suy giảm nguy hiểm, hoặc khi thiết bị mất tín hiệu heartbeat. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c – Liên kết BO-02, BO-04, BO-05 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Dữ liệu telemetry mới, sự kiện cảnh báo xu hướng từ mô-đun ML, hoặc sự kiện quá hạn heartbeat của thiết bị; cấu hình ngưỡng và kênh nhận thông báo của chủ ao.

**Xử lý (Processing):**
1. Đối chiếu giá trị đo của các kênh đang `Enabled` với ngưỡng `[min, max]` đã cài đặt (kể cả các kênh đang ở chế độ `Hide`).
2. Áp dụng cơ chế chống bão thông báo (cooldown/deduplication) để không gửi lặp hàng trăm tin nhắn liên tục cho cùng một sự cố chưa khắc phục.
3. Ghi bản ghi sự kiện vào lịch sử cảnh báo và kích hoạt gửi đồng thời qua các kênh đã đăng ký (Web Notification, Email, Messaging).

**Đầu ra (Outputs):**
- Thông báo cảnh báo nêu rõ: Tên ao, thông số gặp sự cố, giá trị hiện tại so với ngưỡng an toàn, thời điểm phát sinh và gợi ý kiểm tra nhanh.

**Xử lý lỗi (Error Handling):**
- Một kênh gửi bên ngoài (ví dụ SMTP hoặc Messaging API) gặp lỗi tạm thời: Hệ thống vẫn hiển thị cảnh báo Web tức thời, ghi nhận trạng thái lỗi gửi và tự động thử lại (retry với exponential backoff) tối đa 3 lần.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Cảnh báo Web xuất hiện trong vòng 3 giây và lệnh gửi Email/Messaging được phát đi trong vòng 10 giây kể từ khi hệ thống ghi nhận điểm dữ liệu vượt ngưỡng.
- [ ] Các kênh cảm biến đã chuyển sang trạng thái `Disable` không kích hoạt bất kỳ thông báo cảnh báo vượt ngưỡng nào.

---

#### FR-MON-003: Dự Báo Xu Hướng Suy Giảm Chất Lượng Nước Bằng Học Máy Chuỗi Thời Gian

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-MON-003 |
| **Mô tả** | Hệ thống phải phân tích quỹ đạo biến thiên lịch sử của các thông số cảm biến bằng mô hình học máy chuỗi thời gian trên máy chủ chuyên dụng để phát cảnh báo sớm trước khi các chỉ số chất lượng nước vượt qua ngưỡng an toàn tới hạn. |
| **Độ ưu tiên** | Should (P2 - High) |
| **Nguồn gốc** | Đề cương Mục 3.2.a, 3.2.b, 3.2.c, 3.2.e (Time-series ML water trend forecasting) – Liên kết BO-05 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Chuỗi dữ liệu lịch sử gần nhất của các kênh cảm biến đang bật (pH, TDS, nhiệt độ, mực nước) và ngưỡng an toàn của ao tương ứng.

**Xử lý (Processing):**
1. Tiền xử lý chuỗi thời gian (làm trơn nhiễu ngắn hạn, nội suy khoảng trống nhỏ) trên máy chủ suy luận AI.
2. Chạy mô hình dự báo chuỗi thời gian / phát hiện bất thường để ước lượng quỹ đạo thông số trong khung dự báo ngắn hạn tiếp theo.
3. Nếu quỹ đạo dự báo có xác suất vượt ngưỡng an toàn cao hơn ngưỡng tin cậy quy định (dù giá trị tức thời vẫn đang nằm trong vùng an toàn), sinh sự kiện **Cảnh báo sớm xu hướng (Early Trend Warning)**.

**Đầu ra (Outputs):**
- Đường/dải xu hướng dự báo trên biểu đồ giám sát và bản tin cảnh báo sớm gửi tới người nuôi qua hệ thống cảnh báo đa kênh.

**Xử lý lỗi (Error Handling):**
- Ao mới khởi tạo chưa tích lũy đủ độ dài cửa sổ dữ liệu lịch sử tối thiểu: Hiển thị trạng thái `Đang thu thập dữ liệu cơ sở cho mô hình dự báo` thay vì đưa ra dự báo thiếu tin cậy.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Mô hình chạy hoàn toàn trên máy chủ chuyên dụng, không tiêu tốn tài nguyên CPU/RAM của vi điều khiển STM32/ESP32.
- [ ] Khi đưa vào chuỗi dữ liệu thử nghiệm có xu hướng suy giảm liên tục tiến về ngưỡng nguy hiểm, hệ thống phát cảnh báo sớm trước thời điểm giá trị thực chạm ngưỡng tới hạn.

---

#### FR-MON-004: Trợ Lý Kỹ Thuật Chatbot RAG Tích Hợp Ngữ Cảnh Telemetry Thời Gian Thực

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-MON-004 |
| **Mô tả** | Hệ thống phải cung cấp trợ lý hội thoại tương tác (Chatbot) tự động tiêm các chỉ số cảm biến hiện thời của ao nuôi đang chọn vào ngữ cảnh hội thoại và truy xuất kho tài liệu quy trình vận hành chuẩn (SOP) bằng kỹ thuật RAG để đưa ra khuyến nghị xử lý kỹ thuật sát thực tế. |
| **Độ ưu tiên** | Should (P2 - High) |
| **Nguồn gốc** | Đề cương Mục 3.2.a, 3.2.b, 3.2.c, 3.2.e (RAG technical assistant) – Liên kết BO-05 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Câu hỏi ngôn ngữ tự nhiên của người nuôi và mã ao nuôi đang chọn (`pond_id`).
- Bản ghi telemetry mới nhất, danh sách kênh đang bật/tắt, trạng thái các rơ-le của ao đó và kho vector SOP trên Supabase `pgvector`.

**Xử lý (Processing):**
1. Dịch vụ `svc-ai-rag` gọi API nội bộ sang `svc-iot-device` và `svc-pond-config` (có cơ chế Circuit Breaker & bản sao đệm sự kiện gần nhất, tuyệt đối không truy vấn SQL trực tiếp sang schema của dịch vụ khác) để trích xuất bức tranh trạng thái hiện thời của ao (giá trị pH, nhiệt độ, TDS, mực nước hiện tại, cảnh báo đang mở, trạng thái máy bơm/sục khí).
2. Nhúng (embed) truy vấn kết hợp tình trạng thông số ao để tìm kiếm các đoạn hướng dẫn kỹ thuật/SOP liên quan nhất từ kho `pgvector` thuộc `ai_rag_schema`.
3. Tổng hợp câu trả lời tư vấn dựa chặt chẽ trên nguồn tài liệu tham chiếu và số liệu thực tế của ao, kèm trích dẫn mục tài liệu SOP.

**Đầu ra (Outputs):**
- Câu trả lời hướng dẫn khắc phục từng bước hiển thị trong cửa sổ chat kèm thông tin thông số ao đã dùng để phân tích và nguồn tham chiếu.

**Xử lý lỗi (Error Handling):**
- Câu hỏi nằm ngoài phạm vi nuôi trồng thủy sản/vận hành thiết bị AquaCare hoặc không có tài liệu SOP đối chứng: Trợ lý thông báo rõ giới hạn tri thức để tránh bịa đặt thông tin (hallucination) và đề xuất chuyển phiếu cho Nhân viên hỗ trợ kỹ thuật.
- Ao đang mất kết nối thiết bị: Chatbot ghi chú rõ đang phân tích dựa trên bản ghi đo gần nhất tại thời điểm trước khi rớt mạng.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Trong 100% phiên hỏi đáp khi đã chọn ao, prompt ngữ cảnh của hệ thống có chứa chính xác các giá trị cảm biến mới nhất của ao đó mà người dùng không cần gõ tay lại số liệu.
- [ ] Câu trả lời hiển thị kèm trích dẫn tài liệu hướng dẫn chuẩn (SOP/Reference Manual) từ cơ sở dữ liệu vector.

---

### 3.2.4 Phân Hệ Cho Ăn Thích Ứng Bằng Thị Giác Máy Tính & Giám Sát Video Trực Tiếp

#### FR-FEED-001: Cấu Hình Hạn Mức Thức Ăn Ngày, Khung Giờ và Thời Gian Nghỉ Bắt Buộc Giữa Các Bữa

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-FEED-001 |
| **Mô tả** | Hệ thống phải cho phép người nuôi cấu hình tổng hạn mức thức ăn tối đa trong ngày, các khung giờ được phép cho ăn, lượng thức ăn mỗi xung/bữa và khoảng thời gian nghỉ bắt buộc (compulsory cooldown interval) giữa hai lần cho ăn liên tiếp cho từng ao nuôi. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c (Adaptive feeding configuration) – Liên kết BO-03 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Hạn mức ngày $Q_{\text{daily\_max}}$ (gam hoặc tổng thời gian/số xung xả đã hiệu chuẩn), danh sách khung giờ cho ăn `[start_time, end_time]`, thời gian nghỉ tối thiểu giữa hai bữa $T_{\text{cooldown}}$ (phút) và cấu hình thời lượng xung mồi thử / xung xả chính.

**Xử lý (Processing):**
1. Kiểm tra tính hợp lệ của các khung giờ (không chồng chéo mâu thuẫn, giá trị hạn mức và thời gian nghỉ lớn hơn 0).
2. Lưu cấu hình cho ao nuôi và đồng bộ các tham số hạn mức/khóa thời gian với bộ điều phối cho ăn thích ứng.

**Đầu ra (Outputs):**
- Lịch và hạn mức cho ăn có hiệu lực, hiển thị lượng thức ăn đã dùng trong ngày ($Q_{\text{used}} / Q_{\text{daily\_max}}$) và thời gian đếm ngược tới lần cho ăn hợp lệ tiếp theo.

**Xử lý lỗi (Error Handling):**
- Khung giờ kết thúc nhỏ hơn giờ bắt đầu hoặc hạn mức âm/bằng 0: Từ chối lưu và chỉ rõ trường nhập liệu sai.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Người dùng thiết lập và cập nhật được hạn mức ngày, nhiều khung giờ trong ngày và thời gian nghỉ bắt buộc cho riêng từng ao nuôi.
- [ ] Bộ đếm lượng thức ăn tích lũy trong ngày tự động đặt lại (reset) đúng mốc `00:00` theo múi giờ trại nuôi và lưu vết lịch sử tiêu thụ theo ngày.

---

#### FR-FEED-002: Khóa Liên Động An Toàn và Kiểm Tra Hạn Mức Tổng Hợp Tự Động Từ Bảng Chân Trị (Decoder + OR Gate)

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-FEED-002 |
| **Mô tả** | Trước khi xả thức ăn, hệ thống phải đánh giá đồng thời các điều kiện an toàn gồm nhiệt độ nước, độ pH, trạng thái hoạt động gần đây của máy bơm, khung giờ cùng thời gian nghỉ bắt buộc và hạn mức tích lũy hằng ngày thông qua mô-đun cổng an toàn được tổng hợp và kiểm chứng tự động từ bảng chân trị vét cạn theo kiến trúc Bộ giải mã và Cổng HOẶC (Decoder and OR-gate architecture). |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.e (Safety interlock & quota check via truth table – Decoder & OR gate) – Liên kết BO-03 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Vector 5 biến nhị phân trạng thái $(X_4, X_3, X_2, X_1, X_0)$ gồm: `TEMP_OK`, `PH_OK`, `PUMP_QUIET`, `WINDOW_COOLDOWN_OK`, `QUOTA_OK`.

**Xử lý (Processing):**
1. Chuẩn hóa các phép đo hiện thời và trạng thái hệ thống thành vector nhị phân 5-bit (tương ứng $2^5 = 32$ tổ hợp đầu vào của bảng chân trị).
2. Giải mã vector đầu vào qua khối logic tương đương **Bộ giải mã 5-sang-32 (5-to-32 Decoder)** để kích hoạt duy nhất một đường minterm $m_k$ ($k \in \{0..31\}$) và tổng hợp đầu ra cho phép $F_{\text{safe}}$ qua **Cổng OR** trên tập minterm được phép.
3. Nếu $F_{\text{safe}} = 0$, chặn tuyệt đối lệnh kích hoạt rơ-le máy cho ăn và ghi rõ mã tổ hợp minterm cùng nguyên nhân chặn vào nhật ký phiên cho ăn.

**Đầu ra (Outputs):**
- Tín hiệu quyết định cổng an toàn `ALLOW (1)` để chuyển sang bước đánh giá thị giác hoặc `BLOCK (0)` kèm mã nguyên nhân chi tiết trên dashboard.

**Xử lý lỗi (Error Handling):**
- Dữ liệu cảm biến pH hoặc Nhiệt độ quá cũ (stale telemetry do đứt kết nối vượt ngưỡng an toàn): Gán mặc định biến an toàn tương ứng về `0` (*fail-safe closed*) để ngăn xả thức ăn mù khi không rõ chất lượng nước.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Bộ kiểm thử đơn vị tự động quét vét cạn toàn bộ 100% các dòng tổ hợp của bảng chân trị ($32/32$ trường hợp) và xác nhận kết quả đầu ra khớp tuyệt đối với đặc tả thiết kế, không có bất kỳ nhánh bỏ sót nào.
- [ ] Khi bất kỳ một điều kiện nào vi phạm (ví dụ máy bơm vừa chạy làm động mặt nước, pH vượt ngưỡng, hoặc đã hết hạn mức ngày), máy cho ăn bị khóa 100%.

---

#### FR-FEED-003: Đánh Giá Phản Xạ Đói Qua Camera Thẳng Đứng và Xác Thực Bằng Mồi Thử Vi Lượng (`Micro-bait Verification`)

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-FEED-003 |
| **Mô tả** | Khi cổng an toàn bảng chân trị cho phép, hệ thống phải phân tích luồng hình ảnh từ camera thẳng đứng để đánh giá mật độ tụ đàn và hành vi gom mặt nước của cá trong một cửa sổ thời gian, sau đó nhả một lượng mồi thử vi lượng (vài viên thức ăn) và quan sát phản ứng tiêu thụ trước khi quyết định cấp khẩu phần ăn chính. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.a, 3.2.b, 3.2.c (Vision hunger reflex & Micro-bait verification) – Liên kết BO-03 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Chuỗi khung hình thời gian thực từ camera góc nhìn thẳng đứng tại vùng cho ăn và tín hiệu `ALLOW` từ `FR-FEED-002`.

**Xử lý (Processing):**
1. **Đánh giá phản xạ đói sơ bộ:** Mô hình thị giác trên máy chủ AI theo dõi chuyển động đàn cá qua cửa sổ thời gian quan sát để tính chỉ số mật độ tụ đàn (schooling density) và hoạt động mặt nước. Nếu chưa đạt ngưỡng tụ đàn, hoãn chu trình cho ăn.
2. **Phát lệnh mồi thử vi lượng (`Micro-bait`):** Nếu đàn cá có dấu hiệu tụ tập, gửi lệnh MQTT kích hoạt rơ-le máy cho ăn trong một xung cực ngắn để thả vài viên mồi thử.
3. **Quan sát xác thực:** Phân tích phản ứng mặt nước và tốc độ biến mất của viên mồi thử trong cửa sổ xác nhận ngắn:
   - Nếu cá lao tới đớp và tiêu thụ mồi nhanh chóng -> Xác nhận cá thực sự đói (`APPETITE_CONFIRMED`) -> Chuyển sang `FR-FEED-004`.
   - Nếu cá bỏ qua mồi thử, viên cám trôi nổi không được ăn -> Hủy ngay chu trình cho ăn (`CYCLE_ABORTED`) để bảo vệ độ sạch của nước.

**Đầu ra (Outputs):**
- Quyết định `PROCEED_PRIMARY_MEAL` hoặc `ABORT_NO_APPETITE` kèm bản ghi nhật ký chỉ số hoạt động thị giác và ảnh chụp/thống kê phiên thử mồi.

**Xử lý lỗi (Error Handling):**
- Mất luồng hình ảnh từ camera thẳng đứng hoặc khung hình bị che khuất/tối đen bất thường: Tự động hủy chế độ cho ăn thích ứng bằng thị giác, thông báo lỗi camera cho người nuôi và không tự ý xả khẩu phần lớn.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Trường hợp cá chỉ bơi ngang qua ngẫu nhiên nhưng không ăn mồi thử vi lượng, hệ thống hủy chu trình 100% và không xả khẩu phần bữa chính.
- [ ] Trường hợp cá phản ứng đớp mồi thử mạnh vượt ngưỡng xác nhận, hệ thống tự động chuyển sang giai đoạn xả bữa chính.

---

#### FR-FEED-004: Xả Thức Ăn Theo Xung Ngắn Kèm Cơ Chế Ngắt Sớm Khi Cá No

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-FEED-004 |
| **Mô tả** | Sau khi xác nhận cá thèm ăn qua mồi thử vi lượng, hệ thống phải xả khẩu phần ăn chính thành từng đợt xung ngắn xen kẽ thời gian chờ tiêu thụ, và phải lập tức dừng xả sớm nếu camera phát hiện đàn cá đã tản ra hoặc viên thức ăn dư bắt đầu tích tụ trên mặt nước. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c (Pulsed dispensing with early satiation shutoff) – Liên kết BO-03 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Trạng thái `APPETITE_CONFIRMED` từ `FR-FEED-003`, luồng khung hình vùng cho ăn liên tục sau mỗi xung xả và hạn mức khẩu phần còn lại của bữa/ngày.

**Xử lý (Processing):**
1. Phát lệnh kích hoạt máy cho ăn theo từng xung định lượng ngắn, mỗi xung cách nhau một khoảng nghỉ ngắn để cá tiêu thụ viên thức ăn.
2. Sau mỗi xung, mô hình phát hiện đối tượng đánh giá đồng thời: (a) mật độ đàn cá còn duy trì tại vùng ăn và (b) số lượng/tỷ lệ viên thức ăn dư (residual pellets) còn nổi tích tụ trên mặt nước, đồng thời kiểm tra lại điều kiện an toàn và hạn mức tích lũy.
3. Ngắt chu trình cho ăn ngay lập tức (`EARLY_SATIATION_SHUTOFF`) khi xảy ra bất kỳ điều kiện nào sau đây: đàn cá tản ra dưới ngưỡng duy trì, số viên thức ăn dư vượt ngưỡng cho phép, chạm hạn mức bữa/ngày, hoặc người dùng bấm dừng khẩn cấp.
4. Cộng lượng thức ăn thực tế đã xả vào tổng tiêu thụ trong ngày $Q_{\text{used}}$ và kích hoạt bộ đếm thời gian nghỉ bắt buộc (`cooldown`).

**Đầu ra (Outputs):**
- Lệnh dừng máy cho ăn an toàn, báo cáo kết thúc bữa ăn (số xung đã xả, khối lượng ước tính, lý do kết thúc: *Đủ khẩu phần* hay *Ngắt sớm do cá đã no*).

**Xử lý lỗi (Error Handling):**
- Mất kết nối mạng giữa máy chủ AI và bo mạch đúng lúc đang trong bữa ăn: Trên STM32/ESP32 mỗi lệnh xả xung đều có **thời lượng tự ngắt phần cứng tối đa (hardware pulse timeout)** độc lập — rơ-le máy cho ăn tự động ngắt ngay khi hết một xung ngắn (vài giây), tuyệt đối không bao giờ bị treo ở trạng thái xả liên tục.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Thức ăn được nhả theo từng đợt ngắt quãng đúng cấu hình thay vì xả ồ ạt một lần.
- [ ] Khi phát hiện thức ăn thừa tích tụ hoặc đàn cá tản khỏi vùng cho ăn, hệ thống dừng các xung tiếp theo ngay trong chu kỳ đánh giá hiện hành.
- [ ] Khi ngắt mạng đột ngột giữa xung xả, rơ-le máy cho ăn trên bo mạch tự động đóng ngắt an toàn khi hết thời lượng xung đơn lẻ.

---

#### FR-FEED-005: Phát Trực Tuyến Video Giám Sát Ao Nuôi Độ Trễ Thấp Trên Trình Duyệt

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-FEED-005 |
| **Mô tả** | Hệ thống phải phát trực tuyến luồng video thời gian thực độ trễ thấp từ camera IP lắp đặt trên ao nuôi trực tiếp ngay bên trong giao diện trình duyệt web của người nuôi. |
| **Độ ưu tiên** | Must (P2 - High) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c, 3.2.e (Live overview camera streaming) – Liên kết BO-03 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Luồng RTSP từ Camera IP đã gắn với hồ sơ ao và phiên xem hợp lệ của chủ sở hữu ao trên trình duyệt web.

**Xử lý (Processing):**
1. Xác thực quyền truy cập luồng camera của người dùng đối với `pond_id`.
2. Thiết lập kết nối qua Media Gateway (ưu tiên WebRTC, dự phòng LL-HLS) để truyền video trực tiếp tới trình phát HTML5 trên ứng dụng React mà không cần cài đặt plugin ngoài.

**Đầu ra (Outputs):**
- Hình ảnh video trực tiếp của ao nuôi hiển thị mượt mà trên cả máy tính và trình duyệt di động.

**Xử lý lỗi (Error Handling):**
- Camera IP mất nguồn hoặc mất kết nối RTSP: Khung phát hiển thị thông báo `Không nhận được tín hiệu Camera` kèm thời điểm kết nối thành công gần nhất và nút thử kết nối lại.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Người nuôi xem được hình ảnh trực tiếp của ao ngay trong trình duyệt Chrome/Edge/Safari mà không cần cài phần mềm thứ ba.
- [ ] Độ trễ hiển thị video đầu-cuối qua WebRTC trong điều kiện mạng ổn định đạt không quá 2 giây.

---

### 3.2.5 Phân Hệ Tự Động Hóa Thiết Bị, Đồng Bộ Ngoại Tuyến & Quản Lý Firmware OTA

#### FR-DEV-001: Điều Khiển Cơ Cấu Chấp Hành Thủ Công và Theo Bộ Hẹn Giờ Tự Động

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-DEV-001 |
| **Mô tả** | Hệ thống phải cho phép người nuôi điều khiển bật/tắt máy bơm nước, máy sục khí và máy cho ăn tự động theo chế độ thủ công hoặc thông qua các bộ hẹn giờ tự động, đồng thời hiển thị chính xác trạng thái vận hành thực tế theo thời gian thực trên giao diện. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.a, 3.2.c (Device automation) – Liên kết BO-01, BO-03 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Thao tác gạt công tắc Bật/Tắt thủ công hoặc biểu mẫu lịch hẹn giờ (giờ bật, thời lượng chạy, các ngày lặp lại trong tuần) cho từng rơ-le (`PUMP`, `AERATOR`, `FEEDER`).

**Xử lý (Processing):**
1. Đối với lệnh thủ công: Gửi bản tin lệnh MQTT QoS 1 xuống node IoT; hiển thị trạng thái trung gian `Đang chuyển trạng thái...` cho đến khi STM32 đóng/cắt rơ-le và gửi bản tin xác nhận trạng thái thực tế (`ACK`) ngược về Cloud.
2. Đối với lịch hẹn giờ: Đồng bộ bảng lịch hẹn giờ xuống bộ nhớ của node IoT để thiết bị vẫn tự động bật/tắt sục khí hoặc bơm đúng giờ ngay cả khi mất kết nối Internet tạm thời.

**Đầu ra (Outputs):**
- Rơ-le vật lý đóng/cắt đúng lệnh, giao diện cập nhật trạng thái thực tế (`Đang chạy` / `Đang dừng`) và ghi nhật ký vận hành thiết bị.

**Xử lý lỗi (Error Handling):**
- Không nhận được `ACK` từ bo mạch sau khoảng timeout `3 giây`: Hoàn trả trạng thái hiển thị thực tế trên công tắc, thông báo `Thiết bị không phản hồi lệnh` để người nuôi không hiểu lầm thiết bị đã bật.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Độ trễ từ lúc người dùng bấm công tắc trên web đến khi rơ-le phản hồi trạng thái mới lên màn hình đạt dưới 1 giây trong điều kiện mạng chuẩn.
- [ ] Bộ hẹn giờ đã đồng bộ vẫn thực thi đúng lịch đóng/cắt rơ-le cục bộ khi rút cáp mạng/tắt WiFi thử nghiệm.

---

#### FR-DEV-002: Giám Sát Heartbeat, Lưu Đệm Bộ Nhớ Flash Ngoại Tuyến và Đồng Bộ Bù Khi Tái Kết Nối

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-DEV-002 |
| **Mô tả** | Hệ thống phải duy trì tín hiệu heartbeat định kỳ từ node vi điều khiển lên đám mây để phát hiện sớm sự cố mất nguồn hoặc rớt mạng, đồng thời phải lưu đệm các bản ghi đo đạc cảm biến vào bộ nhớ Flash không bay hơi trên bo mạch trong suốt thời gian mất WiFi và tự động đồng bộ toàn bộ bản ghi đã lưu lên máy chủ đám mây ngay khi kết nối phục hồi. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.a, 3.2.b, 3.2.c, 3.2.d (Network resilience & onboard flash buffering) – Liên kết BO-04 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Gói tin `heartbeat` định kỳ từ ESP32 (mặc định mỗi 15–30 giây) và các mẫu đo cảm biến thu từ STM32 trong thời gian mất kết nối MQTT.

**Xử lý (Processing):**
1. **Giám sát Heartbeat:** Máy chủ theo dõi dấu thời gian nhận heartbeat cuối cùng của mỗi MAC; nếu quá ngưỡng mất tín hiệu (ví dụ 90 giây), đánh dấu thiết bị `OFFLINE` và kích hoạt cảnh báo theo `FR-MON-002`.
2. **Lưu đệm Flash cục bộ:** Khi ESP32 phát hiện mất kết nối WiFi/MQTT, mọi bản ghi đo của các kênh đang `Enabled` được gắn dấu thời gian thực và ghi tuần tự vào bộ đệm vòng trên Flash không bay hơi.
3. **Đồng bộ bù khi tái kết nối:** Ngay khi thiết lập lại phiên MQTT, ESP32 đọc các lô bản ghi tồn đọng trong Flash đẩy lên Cloud theo thứ tự FIFO mà không làm nghẽn bản tin thời gian thực hiện tại; sau khi nhận `ACK` lưu thành công từ Cloud cho từng lô, giải phóng con trỏ vùng nhớ tương ứng.

**Đầu ra (Outputs):**
- Dữ liệu đo trong khoảng thời gian mất mạng được chèn đúng vị trí thời gian gốc (`recorded_at`) trên cơ sở dữ liệu và lấp đầy liền mạch biểu đồ lịch sử của ao nuôi.

**Xử lý lỗi (Error Handling):**
- Mất mạng kéo dài vượt quá tổng dung lượng phân vùng đệm Flash: Bộ đệm vòng tự động ghi đè lên các bản ghi cũ nhất để ưu tiên bảo toàn dữ liệu gần hiện tại nhất mà không làm treo firmware, đồng thời gắn cờ cảnh báo tràn bộ đệm trong gói đồng bộ.
- Gói tin đồng bộ bị gửi lặp do mạng chập chờn lúc vừa kết nối lại: Backend khử trùng lặp (deduplication) dựa trên khóa tổ hợp `(device_mac, recorded_at, sequence_id)`.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Khi ngắt WiFi của bo mạch trong 30 phút rồi bật lại, 100% các bản ghi đo đạc trong 30 phút đó được đồng bộ đầy đủ lên biểu đồ lịch sử mà không bị trùng lặp hay sai lệch thứ tự thời gian.
- [ ] Khi ngắt nguồn bo mạch, dashboard chuyển trạng thái sang `Offline` ngay khi vượt quá ngưỡng timeout heartbeat quy định.

---

#### FR-DEV-003: Phát Hành và Cập Nhật Firmware Từ Xa An Toàn Qua Mạng (Secure OTA Update)

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-DEV-003 |
| **Mô tả** | Hệ thống phải cho phép Quản trị viên đăng tải và xuất bản các gói nhị phân firmware OTA đã xác thực, đồng thời cho phép người nuôi kích hoạt cập nhật firmware cho thiết bị trực tiếp từ giao diện ứng dụng với cơ chế kiểm tra toàn vẹn và tự động khôi phục an toàn (rollback) nếu quá trình nạp hoặc khởi động mới thất bại. |
| **Độ ưu tiên** | Should (P2 - High) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c, 3.2.d (Secure OTA firmware updates with rollback safety) – Liên kết BO-01, BO-04 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Tệp nhị phân firmware (`.bin`), số hiệu phiên bản Semantic Versioning (ví dụ `v1.2.0`), vi điều khiển đích (`ESP32` / `STM32`), ghi chú phát hành do Admin tải lên; lệnh xác nhận cập nhật từ người dùng cho một ao cụ thể.

**Xử lý (Processing):**
1. Khi Admin xuất bản bản dựng mới, hệ thống tính toán và lưu mã băm toàn vẹn SHA-256 / chữ ký số và thông báo có bản cập nhật mới trên các thiết bị đang chạy phiên bản cũ.
2. Khi người dùng bấm kích hoạt cập nhật, hệ thống kiểm tra thiết bị đang `Online` và không đang ở giữa xung xả thức ăn, sau đó gửi lệnh OTA kèm URL HTTPS và mã băm xác thực xuống ESP32.
3. Thiết bị tải firmware vào phân vùng OTA dự phòng (inactive partition), kiểm tra khớp mã băm SHA-256, chuyển cờ khởi động thử nghiệm và thực hiện tự kiểm tra (self-test kết nối MQTT & giao tiếp STM32). Nếu đạt, chốt phân vùng mới và báo cáo phiên bản mới lên giao diện.

**Đầu ra (Outputs):**
- Tiến trình cập nhật (`Đang tải` -> `Đang kiểm tra toàn vẹn` -> `Đang khởi động lại` -> `Hoàn tất`) hiển thị trực tiếp trên ứng dụng web và thiết bị chạy phiên bản firmware mới.

**Xử lý lỗi (Error Handling):**
- Tệp tải về bị hỏng mã băm do rớt mạng hoặc mất điện giữa lúc tải: Hủy ngay việc chuyển phân vùng boot, giữ nguyên firmware hiện hành và báo lỗi `Tải gói cập nhật chưa hoàn tất – Thiết bị vẫn an toàn ở phiên bản cũ`.
- Bản firmware mới gặp lỗi treo (watchdog reset) hoặc không kết nối lại được sau khi khởi động: Bootloader tự động quay lui (rollback) về phân vùng firmware ổn định trước đó và gửi mã lỗi chẩn đoán về hệ thống.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Quản trị viên tải lên được bản firmware mới và người nuôi kích hoạt nâng cấp thành công từ xa ngay trên trình duyệt mà không cần cắm cáp nạp vật lý.
- [ ] Khi giả lập tệp firmware sai mã băm hoặc lỗi khởi động, thiết bị tự động giữ nguyên / rollback về phiên bản ổn định cũ và tiếp tục vận hành bình thường 100%.

---

### 3.2.6 Phân Hệ Thương Mại Điện Tử & Quy Trình Vận Hành Nhân Sự (E-Commerce & Staff Workflows)

#### FR-COM-001: Duyệt Danh Mục Gói Thiết Bị và Đặt Mua Hàng Trực Tuyến

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-COM-001 |
| **Mô tả** | Hệ thống phải cho phép khách hàng duyệt danh mục các gói phần cứng AquaCare và phụ kiện cảm biến/camera, xem thông số kỹ thuật, thêm vào giỏ hàng và đặt đơn mua trực tuyến trên cổng cửa hàng. |
| **Độ ưu tiên** | Must (P2 - High) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c (Online storefront & hardware package ordering) – Liên kết BO-06 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Lựa chọn gói sản phẩm/số lượng của khách hàng, thông tin người nhận, địa chỉ trại lắp đặt, phương thức thanh toán và ghi chú khảo sát ao.

**Xử lý (Processing):**
1. Hiển thị danh mục các gói phần cứng (ví dụ: Gói Cơ bản Bể ươm pH + Nhiệt độ, Gói Toàn diện Ao thương phẩm 4 cảm biến + Camera thị giác) kèm số lượng tồn kho khả dụng.
2. Kiểm tra dữ liệu địa chỉ giao lắp, tính tổng chi phí đơn hàng, khởi tạo đơn hàng ở trạng thái `Chờ duyệt (Pending Approval)` và thông báo cho cổng Quản trị viên.

**Đầu ra (Outputs):**
- Mã đơn đặt hàng duy nhất và trang theo dõi trạng thái vòng đời đơn hàng (`Chờ duyệt` -> `Đang đóng gói kho` -> `Đang giao & lắp đặt` -> `Hoàn tất`).

**Xử lý lỗi (Error Handling):**
- Sản phẩm vừa hết tồn kho tại thời điểm chốt đơn: Thông báo số lượng khả dụng thực tế và ngăn tạo đơn vượt tồn kho trừ khi cho phép đặt trước theo cấu hình Admin.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Khách hàng hoàn tất được toàn bộ luồng xem chi tiết gói thiết bị, thêm vào giỏ, đặt đơn và tra cứu trạng thái đơn hàng trong tài khoản cá nhân.

---

#### FR-COM-002: Gửi Yêu Cầu Bảo Trì Kỹ Thuật và Bảo Hành Thiết Bị

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-COM-002 |
| **Mô tả** | Hệ thống phải cho phép khách hàng tạo và theo dõi các phiếu yêu cầu bảo trì kỹ thuật hoặc bảo hành gắn trực tiếp với thiết bị/ao nuôi đã mua ngay trên giao diện khách hàng. |
| **Độ ưu tiên** | Must (P2 - High) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c (Technical maintenance or warranty requests) – Liên kết BO-06 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Thiết bị / mã serial / ao nuôi gặp sự cố, phân loại sự cố (lỗi đầu dò cảm biến, lỗi rơ-le, lỗi kết nối bo mạch, lỗi camera), mô tả triệu chứng và hình ảnh đính kèm.

**Xử lý (Processing):**
1. Xác minh thiết bị thuộc quyền sở hữu của khách hàng và kiểm tra thời hạn hiệu lực bảo hành dựa trên ngày nghiệm thu đơn hàng.
2. Khởi tạo phiếu kỹ thuật (`Service Ticket`) ở trạng thái `Mới tạo`, tự động đính kèm thông tin chẩn đoán gần nhất của node (trạng thái heartbeat, phiên bản firmware) và chuyển tới hàng đợi điều phối của Admin / Bộ phận Bảo trì.

**Đầu ra (Outputs):**
- Mã phiếu bảo trì/bảo hành và dòng thời gian cập nhật tiến độ xử lý cho khách hàng.

**Xử lý lỗi (Error Handling):**
- Thiếu thông tin mô tả bắt buộc hoặc tệp ảnh vượt dung lượng quy định: Báo lỗi cụ thể trên biểu mẫu trước khi gửi.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Khách hàng gửi được phiếu bảo hành gắn đúng mã thiết bị của mình và xem được mọi cập nhật trạng thái từ kỹ thuật viên bảo trì.

---

#### FR-OPS-001: Quy Trình Nhân Viên Kho Quét Mã Vạch Định Danh Thiết Bị Khi Đóng Gói Đơn Hàng

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-OPS-001 |
| **Mô tả** | Hệ thống phải cung cấp giao diện nghiệp vụ chuyên biệt cho Nhân viên kho để quét mã vạch hoặc mã định danh phần cứng (Serial/MAC) của từng thiết bị đối chiếu chính xác với các hạng mục trong đơn hàng đã duyệt trước khi xác nhận đóng gói xuất kho. |
| **Độ ưu tiên** | Must (P2 - High) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c (Warehouse staff barcode scanning against orders) – Liên kết BO-06 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Mã đơn hàng đã được Admin duyệt và chuỗi ký tự mã vạch/QR (chứa Serial Number / MAC Address) thu từ súng quét mã vạch hoặc camera.

**Xử lý (Processing):**
1. Tra cứu mã serial vừa quét trong kho thiết bị: kiểm tra đúng chủng loại sản phẩm trong đơn hàng và đang ở trạng thái `Sẵn sàng trong kho (In Stock)`.
2. Liên kết mã serial/MAC của bo mạch và phụ kiện vào chi tiết đơn hàng của khách hàng đó.
3. Chỉ khi đủ 100% số lượng hạng mục phần cứng trong đơn đã được quét khớp, hệ thống mới mở khóa nút `Hoàn tất đóng gói & Bàn giao giao lắp`.

**Đầu ra (Outputs):**
- Biên bản đóng gói điện tử gắn danh sách mã Serial/MAC chính xác với đơn hàng và chuyển trạng thái kho của các thiết bị đó sang `Đã xuất theo đơn`.

**Xử lý lỗi (Error Handling):**
- Quét nhầm loại sản phẩm không có trong đơn, hoặc quét mã serial đã xuất cho đơn hàng khác / đang lỗi: Phát âm báo & cảnh báo đỏ tức thời trên màn hình kho, từ chối ghi nhận mã sai.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Nhân viên kho không thể chốt hoàn tất đóng gói nếu chưa quét đủ và đúng chủng loại các thiết bị có định danh serial trong đơn hàng.
- [ ] Mỗi mã serial/MAC sau khi quét xuất kho được gắn chính xác với hồ sơ đơn hàng của khách hàng để tra cứu bảo hành và kích hoạt ao.

---

#### FR-OPS-002: Quy Trình Kỹ Thuật Viên Giao Hàng Theo Dõi và Nghiệm Thu Lắp Đặt Hiện Trường

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-OPS-002 |
| **Mô tả** | Hệ thống phải cung cấp bảng nhiệm vụ cho Kỹ thuật viên giao hàng và lắp đặt để theo dõi lộ trình giao thiết bị, thực hiện danh mục kiểm tra lắp đặt tại trại nuôi và ghi nhận hoàn tất bàn giao hiện trường. |
| **Độ ưu tiên** | Must (P2 - High) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c (Delivery personnel field installation tracking) – Liên kết BO-06 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Nhiệm vụ giao lắp được phân công, cập nhật trạng thái di chuyển, checklist lắp đặt (đấu nối đầu cắm phân cực, định vị camera thẳng đứng, kết nối WiFi nhận heartbeat đầu tiên) và xác nhận bàn giao.

**Xử lý (Processing):**
1. Hiển thị danh sách nhiệm vụ giao lắp được gán cho kỹ thuật viên kèm địa chỉ, liên hệ khách hàng và danh sách serial thiết bị đã đóng gói từ kho.
2. Ghi nhận từng bước tiến độ (`Đang vận chuyển` -> `Đang lắp đặt tại ao` -> `Đã nghiệm thu bàn giao`) và kích hoạt mốc bắt đầu tính bảo hành cho thiết bị khi hoàn tất bàn giao.

**Đầu ra (Outputs):**
- Hồ sơ hoàn tất lắp đặt hiện trường, đơn hàng chuyển sang trạng thái `Hoàn tất` và thiết bị sẵn sàng vận hành trên tài khoản khách hàng.

**Xử lý lỗi (Error Handling):**
- Giao hàng hoặc lắp đặt thất bại (khách hẹn lại hoặc thiếu hạ tầng WiFi/điện tại ao): Cho phép chuyển trạng thái `Tạm hoãn / Cần xử lý lại` kèm ghi chú nguyên nhân bắt buộc để Admin và CSKH điều phối.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Kỹ thuật viên giao lắp xem được danh sách công việc được giao trên trình duyệt di động và cập nhật trọn vẹn quy trình từ nhận hàng tại kho đến nghiệm thu lắp đặt tại ao.

---

#### FR-OPS-003: Quy Trình Kỹ Thuật Viên Bảo Trì Tiếp Nhận và Ghi Nhật Ký Sửa Chữa

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-OPS-003 |
| **Mô tả** | Hệ thống phải cung cấp cổng làm việc cho Kỹ thuật viên bảo trì để tiếp nhận các phiếu sửa chữa/bảo hành được phân công, tra cứu lịch sử thiết bị, ghi nhận kết quả chẩn đoán, linh kiện thay thế và đóng phiếu kỹ thuật sau khi khắc phục. |
| **Độ ưu tiên** | Must (P2 - High) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c (Maintenance technicians repair logging) – Liên kết BO-06 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Phiếu bảo trì được phân công, nội dung chẩn đoán nguyên nhân gốc, biện pháp xử lý (hiệu chuẩn lại cảm biến, thay đầu dò, đổi bo mạch mới và cập nhật mã MAC thay thế nếu có) và trạng thái xử lý.

**Xử lý (Processing):**
1. Hiển thị chi tiết phiếu sự cố của khách hàng kèm lịch sử bảo hành và thông tin firmware/kết nối của serial thiết bị.
2. Lưu nhật ký sửa chữa theo trình tự thời gian; nếu có đổi bo mạch bảo hành mới, hỗ trợ cập nhật liên kết serial/MAC mới sang hồ sơ ao của khách hàng mà không làm mất lịch sử dữ liệu nước cũ của ao.

**Đầu ra (Outputs):**
- Biên bản hoàn tất sửa chữa lưu vào vòng đời thiết bị và thông báo hoàn thành gửi tới khách hàng để xác nhận nghiệm thu.

**Xử lý lỗi (Error Handling):**
- Kỹ thuật viên cố gắng đóng phiếu ở trạng thái `Đã khắc phục` khi chưa nhập nguyên nhân chẩn đoán và nội dung xử lý: Hệ thống yêu cầu điền đầy đủ biên bản kỹ thuật trước khi đóng.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Toàn bộ quá trình từ lúc tiếp nhận phiếu, cập nhật chẩn đoán, ghi nhận sửa chữa đến khi hoàn tất được lưu vết đầy đủ theo từng số serial thiết bị.

---

#### FR-OPS-004: Quy Trình Nhân Viên Hỗ Trợ Xử Lý Yêu Cầu Tư Vấn Khách Hàng

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-OPS-004 |
| **Mô tả** | Hệ thống phải cung cấp giao diện cho Nhân viên hỗ trợ khách hàng (Support Staff) để tiếp nhận, phân loại, phản hồi các câu hỏi/khiếu nại của khách hàng và chuyển tuyến thành phiếu kỹ thuật bảo trì khi phát hiện lỗi phần cứng. |
| **Độ ưu tiên** | Should (P3 - Medium) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c (Support staff handling customer inquiries) – Liên kết BO-06 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Yêu cầu tư vấn/hỗ trợ từ khách hàng và nội dung phản hồi hoặc lệnh chuyển tuyến (escalate) của nhân viên hỗ trợ.

**Xử lý (Processing):**
1. Quản lý hàng đợi yêu cầu hỗ trợ theo trạng thái (`Chờ phản hồi`, `Đang xử lý`, `Đã chuyển kỹ thuật`, `Đã giải quyết`).
2. Cho phép nhân viên hỗ trợ tra cứu nhanh trạng thái đơn hàng và phiếu bảo hành của khách hàng đó để trả lời chính xác, hoặc khởi tạo phiếu chuyển sang bộ phận Bảo trì/Giao lắp khi cần can thiệp hiện trường.

**Đầu ra (Outputs):**
- Lịch sử trao đổi phản hồi đồng bộ tới tài khoản khách hàng và chỉ số thời gian xử lý phiếu hỗ trợ.

**Xử lý lỗi (Error Handling):**
- Hai nhân viên hỗ trợ mở cùng một phiếu mới đồng thời: Áp dụng cơ chế nhận phiếu (claim/lock ticket) để tránh trả lời chồng chéo.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Nhân viên CSKH tiếp nhận, trả lời được yêu cầu của khách hàng và chuyển tuyến thành công trường hợp lỗi thiết bị sang hàng đợi bảo trì.

---

#### FR-ADM-001: Cổng Quản Trị Duyệt Đơn Hàng, Quản Lý Kho Serial, Phân Công Nhân Sự và Phân Tích Vận Hành

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-ADM-001 |
| **Mô tả** | Hệ thống phải cung cấp cổng quản trị tổng hợp cho phép Quản trị viên xét duyệt đơn đặt hàng, quản lý danh mục tồn kho số serial/MAC thiết bị, phân công nhiệm vụ cho nhân sự các bộ phận và theo dõi bảng thống kê phân tích vận hành toàn nền tảng. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c (Admin order review, serial inventory, staff assignment & analytics) – Liên kết BO-06 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Quyết định duyệt/từ chối đơn hàng, tệp hoặc biểu mẫu nhập lô serial/MAC phần cứng mới sản xuất, thao tác gán nhân sự phụ trách đơn giao lắp/phiếu bảo trì và bộ lọc thời gian báo cáo.

**Xử lý (Processing):**
1. **Quản lý đơn hàng & Phân công:** Duyệt đơn hợp lệ để đẩy sang hàng đợi Nhân viên kho (`FR-OPS-001`), gán Kỹ thuật viên giao lắp cho đơn đã đóng gói và gán Kỹ thuật viên bảo trì cho phiếu bảo hành.
2. **Quản lý kho định danh Serial/MAC:** Đăng ký các bo mạch Dual-MCU mới xuất xưởng kèm địa chỉ MAC duy nhất và theo dõi trạng thái vòng đời (`Trong kho` -> `Đã đóng gói` -> `Đang hoạt động tại ao` -> `Đang bảo trì`).
3. **Phân tích vận hành (Operational Analytics):** Tổng hợp số liệu thời gian thực về tổng số ao/node đang trực tuyến, tỷ lệ phiên bản firmware OTA, doanh số đơn hàng và tiến độ xử lý phiếu bảo trì/hỗ trợ.

**Đầu ra (Outputs):**
- Luồng công việc được điều phối xuyên suốt tới 4 cổng nhân sự và bảng biểu phân tích vận hành trực quan cho Quản trị viên.

**Xử lý lỗi (Error Handling):**
- Nhập lô thiết bị mới có chứa địa chỉ MAC hoặc số Serial bị trùng lặp với bản ghi đã tồn tại trong CSDL: Chặn bản ghi trùng, chỉ rõ dòng lỗi để Admin kiểm tra lại nhãn phần cứng.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Quản trị viên thực hiện trọn vẹn luồng: nhập kho mã MAC mới -> duyệt đơn hàng của khách -> phân công giao lắp -> phân công xử lý phiếu bảo trì -> xem biểu đồ thống kê tổng hợp trên cổng Admin.

---

## 3.3 Yêu Cầu Phi Chức Năng (Non-Functional Requirements)

### 3.3.1 Yêu Cầu Hiệu Năng (Performance Requirements)

#### NFR-PERF-001: Độ Trễ Truyền Thông Dữ Liệu Cảm Biến và Lệnh Điều Khiển Thời Gian Thực

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-PERF-001 |
| **Mô tả** | Hệ thống phải truyền tải các bản ghi telemetry cảm biến và các gói lệnh điều khiển rơ-le / lệnh bật tắt kênh cảm biến qua giao thức IoT nhẹ (MQTT) với độ trễ đầu-cuối dưới 1 giây trong điều kiện mạng hoạt động bình thường. |
| **Chỉ số đo lường (Metric)** | Độ trễ truyền thông 2 chiều phần trăm thứ 95 (`P95 End-to-End IoT Messaging Latency`). |
| **Mục tiêu định lượng (Target)** | `< 1.0 giây` (từ thời điểm phát lệnh trên Web đến khi nhận `ACK` từ bo mạch, hoặc từ lúc ESP32 phát mẫu đo đến khi cập nhật lên UI). |
| **Độ ưu tiên** | Must (P1) |

#### NFR-PERF-002: Độ Trễ Phát Video Trực Tiếp và Tách Tải Suy Luận AI Trên Máy Chủ Chuyên Dụng

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-PERF-002 |
| **Mô tả** | Hệ thống phải thực thi toàn bộ tác vụ suy luận thị giác máy tính nặng và dự báo chuỗi thời gian trên hạ tầng máy chủ chuyên dụng để không ảnh hưởng tới tốc độ phản hồi của vi điều khiển, đồng thời duy trì độ trễ phát video trực tiếp thấp trên trình duyệt. |
| **Chỉ số đo lường (Metric)** | Độ trễ luồng video WebRTC; tốc độ xử lý khung hình thị giác vùng cho ăn; thời gian phản hồi truy vấn bảng điều khiển Web. |
| **Mục tiêu định lượng (Target)** | Độ trễ video WebRTC `<= 2.0 giây`; suy luận CV vùng cho ăn `>= 5 FPS` (độ trễ mỗi khung `< 200 ms`); tải trang/biểu đồ lịch sử 24h `< 2.0 giây`; phản hồi câu trả lời đầu tiên của RAG Chatbot `< 5.0 giây`. |
| **Độ ưu tiên** | Must (P1) |

#### NFR-PERF-003: Thông Lượng và Khả Năng Chịu Tải Đồng Thời

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-PERF-003 |
| **Mô tả** | Hệ thống đám mây phải xử lý ổn định kết nối đồng thời từ nhiều node IoT gửi dữ liệu liên tục và nhiều phiên người dùng truy cập trên các cổng vai trò mà không bị nghẽn hàng đợi thông điệp. |
| **Chỉ số đo lường (Metric)** | Số node IoT kết nối đồng thời, thông lượng bản tin MQTT và số người dùng Web đồng thời. |
| **Mục tiêu định lượng (Target)** | Hỗ trợ tối thiểu `500 node IoT` kết nối MQTT đồng thời (`>= 100 bản tin/giây`) và `200 người dùng Web` hoạt động đồng thời với tỷ lệ lỗi request `< 0.1%`. |
| **Độ ưu tiên** | Should (P2) |

#### NFR-PERF-004: Giới Hạn Sử Dụng Tài Nguyên Trên Vi Điều Khiển Nhúng

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-PERF-004 |
| **Mô tả** | Firmware chạy trên STM32 và ESP32 phải duy trì mức tiêu thụ CPU và bộ nhớ RAM trong ngưỡng an toàn nhằm đảm bảo vòng lặp đọc ADC và điều khiển rơ-le không bị trễ nhịp (jitter) hoặc tràn ngăn xếp. |
| **Chỉ số đo lường (Metric)** | Tỷ lệ chiếm dụng SRAM đỉnh và tải CPU trung bình trên STM32 và ESP32. |
| **Mục tiêu định lượng (Target)** | Sử dụng SRAM `< 75%` tổng dung lượng khả dụng; tải CPU trung bình `< 65%` khi bật đủ cả 4 kênh cảm biến và duy trì phiên MQTT TLS. |
| **Độ ưu tiên** | Must (P1) |

---

### 3.3.2 Yêu Cầu Bảo Mật (Security Requirements)

#### NFR-SEC-001: Xác Thực Đa Tầng Cho Người Dùng và Thiết Bị IoT

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-SEC-001 |
| **Mô tả** | Hệ thống phải xác thực mọi phiên làm việc trên Web bằng mã thông báo JWT có thời hạn ngắn kết hợp Refresh Token, đồng thời yêu cầu thông tin xác thực thiết bị riêng biệt gắn với địa chỉ MAC cho mỗi bo mạch khi kết nối vào MQTT Broker. |
| **Phân loại** | Authentication (Xác thực) |
| **Độ ưu tiên** | Must (P1) |

#### NFR-SEC-002: Kiểm Soát Truy Cập Theo Vai Trò (RBAC) và Cô Lập Dữ Liệu Tầng CSDL

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-SEC-002 |
| **Mô tả** | Hệ thống phải áp dụng ranh giới phân quyền rõ ràng tách biệt Khách hàng, Quản trị viên và 4 bộ phận Nhân sự (Kho, Giao lắp, Bảo trì, CSKH) bằng chính sách Row-Level Security (RLS) trực tiếp trên cơ sở dữ liệu Supabase. |
| **Phân loại** | Authorization (Phân quyền) |
| **Độ ưu tiên** | Must (P1) |

#### NFR-SEC-003: Mã Hóa Truyền Thông và Xác Thực Toàn Vẹn Gói Cập Nhật OTA

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-SEC-003 |
| **Mô tả** | Hệ thống phải mã hóa 100% lưu lượng truyền thông qua mạng công cộng bằng giao thức TLS 1.2/1.3 (HTTPS, WSS, MQTTS), băm mật khẩu người dùng bằng thuật toán chuẩn (bcrypt/Argon2) và xác minh mã băm SHA-256 / chữ ký số cho mọi tệp nhị phân firmware OTA trước khi nạp. |
| **Phân loại** | Data Protection (Bảo vệ dữ liệu & Toàn vẹn firmware) |
| **Độ ưu tiên** | Must (P1) |

#### NFR-SEC-004: Ghi Nhận Nhật Ký Kiểm Toán Hệ Thống (Audit Logging)

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-SEC-004 |
| **Mô tả** | Hệ thống phải ghi lưu nhật ký kiểm toán không thể sửa xóa trái phép đối với mọi thao tác quản trị quan trọng, bao gồm: đăng nhập, gắn/gỡ địa chỉ MAC, tắt kênh cảm biến (`Disable`), phát hành và kích hoạt OTA, quét xuất kho serial và duyệt đơn hàng. |
| **Phân loại** | Audit & Compliance (Kiểm toán & Tuân thủ) |
| **Độ ưu tiên** | Should (P2) |

---

### 3.3.3 Yêu Cầu Độ Tin Cậy và Tính Sẵn Sàng (Reliability & Availability Requirements)

#### NFR-REL-001: Độ Sẵn Sàng Dịch Vụ Đám Mây và Mục Tiêu Khôi Phục (RTO / RPO)

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-REL-001 |
| **Mô tả** | Nền tảng đám mây và dịch vụ thu thập dữ liệu phải duy trì hoạt động liên tục 24/7 với cơ chế sao lưu cơ sở dữ liệu định kỳ và khả năng phục hồi nhanh sau sự cố. |
| **Chỉ số đo lường (Metric)** | Tỷ lệ thời gian hoạt động (Uptime Availability), Thời gian khôi phục mục tiêu (RTO) và Điểm khôi phục dữ liệu mục tiêu (RPO). |
| **Mục tiêu định lượng (Target)** | Uptime `>= 99.5%`; `RTO <= 30 phút`; `RPO <= 5 phút` đối với dữ liệu giao dịch và `RPO = 0` đối với telemetry nằm trong dung lượng bộ đệm Flash cục bộ. |
| **Độ ưu tiên** | Must (P1) |

#### NFR-REL-002: Bảo Toàn Dữ Liệu Cảm Biến Khi Mất Kết Nối Mạng

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-REL-002 |
| **Mô tả** | Bo mạch IoT phải ngăn chặn hoàn toàn việc thất thoát dữ liệu cảm biến trong các đợt mất kết nối WiFi gián đoạn thông qua bộ đệm Flash không bay hơi và đồng bộ chính xác 100% bản ghi khi mạng phục hồi. |
| **Chỉ số đo lường (Metric)** | Dung lượng lưu đệm ngoại tuyến tối thiểu và tỷ lệ bảo toàn bản ghi sau đồng bộ bù. |
| **Mục tiêu định lượng (Target)** | Lưu đệm ngoại tuyến tối thiểu `72 giờ` liên tục (ở chu kỳ lấy mẫu 60 giây cho 4 kênh) với tỷ lệ mất mát dữ liệu `0%` sau khi đồng bộ hoàn tất. |
| **Độ ưu tiên** | Must (P1) |

#### NFR-REL-003: Phát Hiện Nhanh Trạng Thái Ngoại Tuyến và An Toàn Khôi Phục OTA

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-REL-003 |
| **Mô tả** | Hệ thống phải gắn cờ trạng thái ngoại tuyến nhanh chóng khi mất tín hiệu heartbeat từ thiết bị và đảm bảo khả năng tự động quay lui (rollback) an toàn tuyệt đối khi quá trình nạp firmware từ xa gặp sự cố. |
| **Chỉ số đo lường (Metric)** | Thời gian phát hiện mất kết nối (Offline Detection Time) và tỷ lệ khôi phục thành công khi lỗi OTA. |
| **Mục tiêu định lượng (Target)** | Phát hiện và cảnh báo `Offline` trong vòng `<= 90 giây` kể từ khi mất nguồn/mạng; tỷ lệ tự động rollback thành công về firmware cũ đạt `100%` khi tệp OTA lỗi hoặc mất nguồn giữa chừng. |
| **Độ ưu tiên** | Must (P1) |

#### NFR-REL-004: Cô Lập Lỗi Phân Tán (Fault Isolation), Ngắt Mạch Bảo Vệ (Circuit Breaker) và Tính Lũy Đẳng (Idempotency)

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-REL-004 |
| **Mô tả** | Các dịch vụ vi mô trong nền tảng phải được cô lập lỗi hoàn toàn (Bulkhead & Circuit Breaker) sao cho sự cố dừng hoặc quá tải tại một dịch vụ phụ trợ (như `svc-ai-rag` hoặc `svc-commerce-ops`) không làm gián đoạn luồng thu thập cảm biến và điều khiển rơ-le thời gian thực của `svc-iot-device`; đồng thời mọi bộ tiêu thụ sự kiện bất đồng bộ phải đảm bảo tính lũy đẳng (idempotent processing) kèm hàng đợi thư chết (Dead-Letter Queue - DLQ). |
| **Chỉ số đo lường (Metric)** | Tỷ lệ duy trì thành công luồng IoT cốt lõi khi tắt thử dịch vụ khác; tỷ lệ bản ghi trùng lặp hoặc mất sự kiện trên Event Bus. |
| **Mục tiêu định lượng (Target)** | Luồng Telemetry & Điều khiển Rơ-le duy trì `100%` hoạt động khi giả lập dừng `svc-ai-rag` hoặc `svc-commerce-ops`; Circuit Breaker ngắt kết nối lỗi trong `<= 2.0 giây`; `0%` bản ghi trùng lặp khi phát lại sự kiện. |
| **Độ ưu tiên** | Must (P1) |

---

### 3.3.4 Yêu Cầu Tính Khả Dụng (Usability Requirements)

#### NFR-USA-001: Thiết Kế Giao Diện Đáp Ứng Đa Màn Hình và Dễ Thao Tác Không Cần Kỹ Năng Lập Trình

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-USA-001 |
| **Mô tả** | Giao diện người dùng phải tự động thích ứng mượt mà trên cả màn hình máy tính để bàn và điện thoại di động, cung cấp các công tắc bật/tắt, thanh trượt ngưỡng cảnh báo và trình kéo thả thẻ trực quan để người nuôi không có chuyên môn lập trình vẫn tự cấu hình được hệ thống. |
| **Cách thức đo lường (Measure)** | Thời gian hoàn thành tác vụ cấu hình cơ bản của người dùng mới trong buổi kiểm thử khả dụng (Usability Testing). |
| **Mục tiêu định lượng (Target)** | Người nuôi mới hoàn thành thao tác tùy biến thẻ dashboard, chỉnh ngưỡng cảnh báo và tắt (`Disable`) một kênh cảm biến trống trong vòng `<= 3 phút` mà không cần hỗ trợ kỹ thuật. |
| **Độ ưu tiên** | Must (P1) |

#### NFR-USA-002: Tiêu Chuẩn Khả Năng Tiếp Cận, Thông Báo Lỗi Rõ Ràng và Hỗ Trợ Tích Hợp

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-USA-002 |
| **Mô tả** | Hệ thống phải tuân thủ độ tương phản hiển thị ngoài trời theo chuẩn WCAG 2.1 Mức AA, hiển thị mọi thông báo lỗi bằng ngôn ngữ nghiệp vụ dễ hiểu kèm hướng xử lý cụ thể (không phơi bày mã lỗi hệ thống thô) và tích hợp sẵn hướng dẫn sử dụng / trợ lý Chatbot ngay trên giao diện. |
| **Cách thức đo lường (Measure)** | Kiểm tra tự động Lighthouse Accessibility Score và rà soát danh mục thông báo lỗi giao diện. |
| **Mục tiêu định lượng (Target)** | Điểm Lighthouse Accessibility `>= 90/100`; tỷ lệ tương phản chữ/nền `>= 4.5:1`; 100% màn hình nghiệp vụ chính có chú giải công cụ (tooltip) giải thích rõ sự khác biệt giữa `Hide` và `Disable`. |
| **Độ ưu tiên** | Should (P2) |

---

### 3.3.5 Yêu Cầu Khả Năng Bảo Trì và Tính Linh Hoạt (Maintainability & Flexibility Requirements)

#### NFR-MAINT-001: Kiến Trúc Mô-đun Linh Hoạt Cho Phép Đổi Cấu Hình Ao Không Cần Sửa Mã Nguồn

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-MAINT-001 |
| **Mô tả** | Lược đồ cơ sở dữ liệu và kiến trúc widget giao diện phải được thiết kế mô-đun hóa để người nuôi có thể chuyển đổi linh hoạt giữa các cấu hình ao khác nhau trong phạm vi đặc tả phần cứng chuẩn (4 cảm biến, 3 rơ-le) hoàn toàn bằng dữ liệu cấu hình mà không cần chỉnh sửa hay biên dịch lại mã nguồn. |
| **Cách thức đo lường (Measure)** | Số dòng mã nguồn Web hoặc Firmware phải sửa đổi khi chuyển một bo mạch từ kịch bản Ao tuần hoàn RAS (4 cảm biến) sang kịch bản Bể ươm giống (2 cảm biến). |
| **Mục tiêu định lượng (Target)** | `0 dòng mã nguồn` cần sửa đổi hoặc biên dịch lại (`Zero code change / Zero manual reflash`). |
| **Độ ưu tiên** | Must (P1) |

#### NFR-MAINT-002: Tiêu Chuẩn Chất Lượng Mã Nguồn, Kiểm Thử Hợp Đồng Dịch Vụ và Kiểm Thử Đơn Vị

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-MAINT-002 |
| **Mô tả** | Mã nguồn Frontend phải tuân thủ kiểm tra kiểu tĩnh nghiêm ngặt (`TypeScript strict mode`), mã nguồn nhúng C/C++ tách biệt rõ lớp trình điều khiển phần cứng (HAL) và logic nghiệp vụ, còn mọi giao diện giữa 7 microservices phải được kiểm thử hợp đồng tự động (Contract Testing theo OpenAPI/AsyncAPI) kèm kiểm thử đơn vị. |
| **Cách thức đo lường (Measure)** | Độ bao phủ kiểm thử đơn vị (Unit Test Coverage) và tỷ lệ khớp hợp đồng API/Event giữa các dịch vụ. |
| **Mục tiêu định lượng (Target)** | Bao phủ kiểm thử `100%` bảng chân trị cổng an toàn cho ăn (`32/32` trạng thái), `100%` hợp đồng API/Event liên dịch vụ và `>= 80%` trên các dịch vụ xử lý nghiệp vụ cốt lõi. |
| **Độ ưu tiên** | Should (P2) |

#### NFR-MAINT-003: Đóng Gói Container Độc Lập, Triển Khai Không Gián Đoạn và Khả Năng Quan Sát Phân Tán (Observability)

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-MAINT-003 |
| **Mô tả** | Toàn bộ 7 microservices và `api-gateway` phải được đóng gói thành các Docker container phi trạng thái (stateless), cho phép xây dựng, nâng cấp hoặc khởi động lại độc lập từng dịch vụ; đồng thời mỗi dịch vụ bắt buộc cung cấp endpoint kiểm tra sức khỏe (`/health/live`, `/health/ready`) và ghi nhật ký JSON có gắn `X-Correlation-ID` theo chuẩn OpenTelemetry. |
| **Cách thức đo lường (Measure)** | Khả năng triển khai lại một microservice đơn lẻ mà không gây downtime cho các dịch vụ còn lại; tỷ lệ request truy vết được xuyên dịch vụ qua `X-Correlation-ID`. |
| **Mục tiêu định lượng (Target)** | Triển khai độc lập từng container dịch vụ với `0 giây` gián đoạn các dịch vụ khác; `100%` microservices có Healthcheck và `100%` giao dịch xuyên dịch vụ truy vết được qua `X-Correlation-ID`. |
| **Độ ưu tiên** | Must (P1) |

---

### 3.3.6 Yêu Cầu Tính Khả Chuyển (Portability Requirements)

#### NFR-PORT-001: Tương Thích Đa Nền Tảng Thiết Bị Đầu Cuối Không Cần Cài Đặt

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-PORT-001 |
| **Mô tả** | Ứng dụng Web AquaCare phải vận hành đồng nhất trên các hệ điều hành phổ biến (Windows, macOS, Linux, Android, iOS) thông qua trình duyệt chuẩn HTML5 mà không yêu cầu cài đặt phần mềm gốc hay plugin độc quyền để xem camera hoặc quét mã. |
| **Cách thức đo lường (Measure)** | Tỷ lệ vượt qua bộ kịch bản kiểm thử giao diện trên Chrome, Edge, Firefox và Safari (Desktop & Mobile). |
| **Mục tiêu định lượng (Target)** | Đạt `100%` chức năng cốt lõi trên 4 trình duyệt mục tiêu ở cả chế độ màn hình ngang và dọc. |
| **Độ ưu tiên** | Should (P2) |

---

## 3.4 Ràng Buộc Thiết Kế (Design Constraints)

| Mã ràng buộc | Nội dung ràng buộc thiết kế | Lý do / Cơ sở kỹ thuật (Rationale) |
|--------------|-----------------------------|------------------------------------|
| **CON-HW-001** | Sử dụng duy nhất bo mạch PCB chuẩn hóa tích hợp vi điều khiển kép **STM32 + ESP32** với đúng 4 cổng cảm biến (pH, TDS, nhiệt độ, mực nước) và 3 rơ-le (bơm, sục khí, máy cho ăn). | Chuẩn hóa sản xuất phần cứng đồng loạt, giảm chi phí thiết kế mạch riêng lẻ cho từng loại ao nuôi. |
| **CON-HW-002** | Toàn bộ cổng kết nối cảm biến và tải rơ-le bắt buộc dùng **đầu cắm phân cực (polarized connectors)**. | Loại bỏ rủi ro cắm ngược dây gây chập mạch hoặc hỏng bo mạch khi lắp đặt và bảo trì ngoài môi trường ao ẩm ướt. |
| **CON-ARCH-001** | Khối khóa liên động an toàn cho ăn bắt buộc tổng hợp tự động từ bảng chân trị vét cạn theo kiến trúc **Bộ giải mã và Cổng HOẶC (Decoder + OR gate)**. | Đảm bảo tính đúng đắn toán học tuyệt đối trên toàn bộ không gian trạng thái đầu vào, ngăn ngừa lỗi bỏ sót nhánh điều kiện khi lập trình thủ công. |
| **CON-MICRO-001** | Tuân thủ nghiêm ngặt chuẩn **Database/Schema-per-Service**: mỗi microservice sở hữu riêng lược đồ dữ liệu độc lập, cấm truy vấn SQL `JOIN` hoặc khóa ngoại trực tiếp xuyên dịch vụ; đồng bộ liên miền thực hiện qua API hoặc **Event Bus (Outbox & Saga Pattern)**. | Loại bỏ sự phụ thuộc chặt tầng dữ liệu (tight data coupling), cho phép từng dịch vụ thay đổi lược đồ và mở rộng độc lập mà không làm vỡ dịch vụ khác. |
| **CON-MICRO-002** | Ứng dụng Web chỉ giao tiếp qua điểm vào duy nhất **`api-gateway`** tới **7 container microservices phi trạng thái (stateless)** đóng gói bằng Docker. | Tập trung hóa bảo mật JWT, Rate Limiting, định tuyến và đảm bảo khả năng triển khai CI/CD độc lập từng dịch vụ theo từng tuần. |
| **CON-TECH-001** | Ứng dụng Web Frontend phát triển bằng **React + TypeScript**; hạ tầng lưu trữ đa schema, Auth, Realtime và Vector Store sử dụng **Supabase / PostgreSQL**. | Tận dụng kiểm tra kiểu tĩnh an toàn trên UI lớn đa cổng vai trò và hợp nhất hạ tầng vận hành CSDL phân tách schema rõ ràng. |
| **CON-TECH-002** | Các microservice AI (`svc-feeding-vision`, `svc-ai-rag`) phải triển khai trên **máy chủ chuyên dụng**, không nhúng trực tiếp mô hình CV/ML nặng lên STM32/ESP32. | Bảo vệ tuyệt đối tính thời gian thực, độ ổn định và tài nguyên bộ nhớ hạn chế của vi điều khiển nhúng. |
| **CON-METH-001** | Quy trình phát triển tuân theo khung **Agile Scrum** gồm **8 Sprint liên tiếp (mỗi Sprint kéo dài đúng 1 tuần, tổng cộng 8 tuần)** với đội ngũ **6 thành viên**, tích hợp kiểm thử hợp đồng dịch vụ và bàn giao container chạy được vào cuối mỗi tuần. | Nhịp Sprint 1 tuần tạo vòng phản hồi siêu ngắn, khớp tự nhiên với kiến trúc Microservices để phát hiện sớm lỗi tích hợp phần cứng – phần mềm – AI. |

---

## 3.5 Các Yêu Cầu Khác (Other Requirements)

### 3.5.1 Yêu Cầu Cơ Sở Dữ Liệu Theo Chuẩn Microservices (`Schema/Database-per-Service`)
- **Cô lập không gian dữ liệu 7 Microservices:** Cơ sở dữ liệu PostgreSQL trên hạ tầng Supabase phải được phân tách thành **7 schema độc lập** với tài khoản/quyền truy cập DB riêng biệt cho từng dịch vụ: (1) `identity_schema`, (2) `pond_config_schema`, (3) `iot_device_schema`, (4) `feeding_vision_schema`, (5) `ai_rag_schema`, (6) `commerce_ops_schema`, và (7) `notification_schema`. Tuyệt đối không tạo khóa ngoại vật lý hay truy vấn `JOIN` trực tiếp giữa hai schema khác nhau.
- **Đảm bảo tính nhất quán phân tán (Transactional Outbox & Saga):** Mỗi microservice phát sinh sự kiện miền phải ghi bản ghi nghiệp vụ và bản ghi sự kiện vào bảng `outbox_events` trong cùng một giao dịch cục bộ (ACID transaction) trước khi đẩy lên `event-bus` để đảm bảo không mất thông điệp (*At-least-once delivery*) kết hợp khử trùng lặp lũy đẳng tại dịch vụ nhận.
- **Tối ưu chuỗi thời gian, JSONB & Kho Vector RAG:** Trong `iot_device_schema`, bảng `telemetry_logs` đánh chỉ mục tổ hợp `(pond_id, channel_code, recorded_at DESC)` và lưu cả `recorded_at`, `ingested_at`, `is_offline_synced`; trong `pond_config_schema`, bố cục thẻ lưu kiểu `JSONB` tách rời hai cột `is_hidden` và `is_sampling_enabled`; trong `ai_rag_schema`, kích hoạt `pgvector` lưu trữ vector SOPs.

### 3.5.2 Yêu Cầu Quốc Tế Hóa và Bản Địa Hóa (Internationalization Requirements)
- **Ngôn ngữ hiển thị:** Giao diện hỗ trợ đầy đủ **Tiếng Việt** chuẩn cho người nuôi và nhân sự vận hành trong nước, đồng thời tổ chức chuỗi văn bản theo tệp từ điển đa ngôn ngữ (`i18n` key-value) hỗ trợ chuyển đổi sang **Tiếng Anh** phục vụ trình diễn học thuật và công bố bài báo nghiên cứu khoa học quốc tế.
- **Chuẩn đơn vị đo lường & Thời gian:** Lưu trữ mọi mốc thời gian dưới chuẩn `UTC (ISO 8601)` trong cơ sở dữ liệu và hiển thị theo múi giờ địa phương của trại nuôi (mặc định `UTC+7`); sử dụng hệ đơn vị đo chuẩn: độ `pH` (2 chữ số thập phân), `TDS` (`ppm` hoặc `mg/L`), Nhiệt độ (`°C`, 1 chữ số thập phân), Mực nước (`cm` hoặc `%`), Khối lượng thức ăn (`g` hoặc `kg`).

### 3.5.3 Yêu Cầu Pháp Lý, Bảo Hành và Bộ Dữ Liệu Thực Nghiệm (Legal & Empirical Deliverables)
- **Quyền riêng tư luồng Camera & Dữ liệu trại nuôi:** Luồng video trực tiếp và ảnh trích xuất phục vụ thị giác máy tính của khách hàng phải được bảo vệ bằng token phiên có thời hạn; việc thu thập tập dữ liệu video và log cảm biến phục vụ nghiên cứu khoa học chỉ thực hiện trên các bể/ao thực nghiệm hoặc khi có sự đồng thuận rõ ràng của chủ trại.
- **Truy xuất nguồn gốc bảo hành:** Mỗi thiết bị xuất kho bắt buộc lưu vết lịch sử gắn kết số Serial/MAC từ khâu quét mã đóng gói tại kho, bàn giao lắp đặt đến từng lần sửa chữa bảo trì nhằm minh bạch trách nhiệm bảo hành.

---

# Phụ Lục A: Bảng Thuật Ngữ Đầy Đủ (Glossary)

| Thuật ngữ | Định nghĩa |
|-----------|------------|
| **Adaptive Feeding (Cho ăn thích ứng)** | Phương pháp điều khiển máy cho ăn tự động dựa trên sự kết hợp giữa điều kiện an toàn môi trường nước, hạn mức ngày và phản ứng đớp mồi thực tế của đàn cá qua thị giác máy tính thay vì xả theo giờ cố định. |
| **API Gateway / BFF** | Cổng giao tiếp trung tâm đứng trước cụm microservices làm nhiệm vụ xác thực JWT, định tuyến yêu cầu, giới hạn tốc độ và che giấu cấu trúc phân tán nội bộ khỏi giao diện Web. |
| **Bounded Context (Ngữ cảnh giới hạn)** | Ranh giới miền nghiệp vụ rõ ràng trong thiết kế DDD, tương ứng với phạm vi trách nhiệm và mô hình dữ liệu riêng của từng microservice. |
| **Circuit Breaker (Ngắt mạch bảo vệ)** | Mẫu thiết kế chịu lỗi tự động ngắt tạm thời các cuộc gọi sang một microservice đang gặp sự cố để trả về phản hồi dự phòng nhanh, ngăn chặn lỗi lan truyền dây chuyền. |
| **Compulsory Cooldown Interval** | Khoảng thời gian nghỉ tối thiểu bắt buộc giữa hai chu trình cho ăn liên tiếp nhằm đảm bảo cá có thời gian tiêu hóa và ngăn việc kích hoạt cho ăn dồn dập. |
| **Database/Schema-per-Service** | Nguyên tắc kiến trúc bắt buộc mỗi microservice sở hữu kho/lược đồ dữ liệu riêng biệt, chỉ truy cập được thông qua API hoặc sự kiện của chính dịch vụ đó. |
| **Decoder and OR-Gate Architecture** | Kiến trúc tổng hợp mạch/hàm logic tổ hợp gồm bộ giải mã $n$ đầu vào thành $2^n$ đường tích chuẩn (minterms) nối với cổng OR để cài đặt chính xác 100% bảng chân trị mà không bỏ sót trường hợp biên. |
| **Early Satiation Shutoff** | Cơ chế ngắt sớm chu trình xả thức ăn ngay khi thuật toán thị giác phát hiện đàn cá đã tản khỏi vùng ăn hoặc hạt thức ăn thừa bắt đầu tích tụ trên mặt nước. |
| **Heartbeat** | Gói tin báo danh định kỳ dung lượng nhỏ do ESP32 gửi lên máy chủ để xác nhận thiết bị vẫn đang có điện và duy trì kết nối mạng. |
| **Non-volatile Flash Buffering** | Cơ chế ghi tạm các bản ghi cảm biến vào bộ nhớ Flash không bị mất dữ liệu khi rớt mạng hoặc mất nguồn, phục vụ đồng bộ bù khi có kết nối trở lại. |
| **Overhead Camera** | Camera được lắp đặt phía trên mặt nước với góc nhìn chiếu thẳng đứng xuống vùng cho ăn để quan sát mật độ tụ đàn và viên thức ăn nổi. |
| **Pulsed Dispensing (Xả theo xung)** | Kỹ thuật chia nhỏ bữa ăn chính thành nhiều đợt nhả thức ăn ngắn xen kẽ khoảng dừng quan sát để cá kịp ăn hết trước khi nhả đợt tiếp theo. |
| **Rollback Safety** | Khả năng tự động khôi phục và khởi động lại bằng phiên bản firmware ổn định trước đó khi bản cập nhật OTA mới bị lỗi toàn vẹn hoặc thất bại khi tự kiểm tra. |
| **Saga & Transactional Outbox** | Tổ hợp mẫu thiết kế duy trì tính nhất quán dữ liệu cuối cùng giữa nhiều microservices thông qua chuỗi sự kiện bất đồng bộ được ghi an toàn từ bảng `outbox_events`. |
| **Schooling Density (Mật độ tụ đàn)** | Chỉ số đo mức độ tập trung của đàn cá trong vùng quan sát của camera vùng cho ăn trong một cửa sổ thời gian nhất định. |
| **SOP (Standard Operating Procedure)** | Tài liệu quy trình vận hành chuẩn trong nuôi trồng thủy sản và bảo trì thiết bị được nhúng vào cơ sở dữ liệu vector làm nguồn tri thức chuẩn cho trợ lý RAG. |

---

# Phụ Lục B: Các Mô Hình Phân Tích và Thiết Kế Hướng Đối Tượng (Analysis & OOSD Models)

## B.1 Sơ Đồ Luồng Dữ Liệu (Data Flow Diagrams - DFD)

### B.1.1 DFD Mức 0 – Sơ Đồ Ngữ Cảnh Luồng Dữ Liệu Tổng Thể

```mermaid
flowchart LR
    Node["Thực thể ngoài:<br/>Bo mạch IoT Dual-MCU"]
    Cam["Thực thể ngoài:<br/>Camera IP Ao nuôi"]
    Farmer["Thực thể ngoài:<br/>Khách hàng / Người nuôi"]
    Admin["Thực thể ngoài:<br/>Quản trị viên"]
    Ops["Thực thể ngoài:<br/>Nhân sự Kho / Giao lắp /<br/>Bảo trì / CSKH"]

    P0(("0.0<br/>Hệ Thống Nền Tảng<br/>AquaCare"))

    Node -->|"Telemetry, Heartbeat,<br/>Dữ liệu bù Flash, ACK"| P0
    P0 -->|"Lệnh Rơ-le, Mặt nạ Disable ADC,<br/>Lịch hẹn giờ, Gói OTA"| Node

    Cam -->|"Luồng Video RTSP"| P0

    Farmer -->|"Cấu hình ao/widget, Lệnh điều khiển,<br/>Câu hỏi Chatbot, Đơn hàng, Phiếu bảo hành"| P0
    P0 -->|"Dashboard thời gian thực, Cảnh báo đa kênh,<br/>Live Video, Tư vấn RAG, Trạng thái đơn"| Farmer

    Admin -->|"Duyệt đơn, Nhập kho Serial/MAC,<br/>Phát hành OTA, Phân công nhân sự"| P0
    P0 -->|"Báo cáo phân tích vận hành,<br/>Trạng thái thiết bị toàn hệ thống"| Admin

    Ops -->|"Quét mã vạch đóng gói, Biên bản lắp đặt,<br/>Nhật ký sửa chữa, Phản hồi hỗ trợ"| P0
    P0 -->|"Danh sách đơn xuất kho, Nhiệm vụ giao lắp,<br/>Phiếu bảo trì & Yêu cầu CSKH"| Ops
```

### B.1.2 DFD Mức 1 – Phân Rã Luồng Dữ Liệu Theo Cô Lập Kho Dữ Liệu Microservices (`Database-per-Service`)

Trong kiến trúc Microservices, mỗi tiến trình dịch vụ `P1..P7` chỉ đọc/ghi trực tiếp vào kho dữ liệu cục bộ `D1..D7` của riêng mình; mọi luồng trao đổi liên dịch vụ đều đi qua `API Gateway` hoặc `Domain Event Bus`:

```mermaid
flowchart TB
    Farmer["Người nuôi"]
    Staff["Admin & 4 Nhóm Nhân sự"]
    Node["Node IoT STM32+ESP32"]
    Cam["Camera IP"]

    GW["0.1 API Gateway<br/>(JWT Verify & Routing)"]
    EB[["0.2 Domain Event Bus<br/>(Async Events & Saga)"]]

    P1["1.0 svc-pond-config<br/>(Hồ sơ Ao & Hide/Disable)"]
    P2["2.0 svc-iot-device<br/>(Telemetry, Flash Sync, Relay & OTA)"]
    P3["3.0 svc-feeding-vision<br/>(Bảng chân trị, CV & Live Video)"]
    P4["4.0 svc-ai-rag<br/>(Dự báo ML & RAG Chatbot)"]
    P5["5.0 svc-commerce-ops<br/>(Storefront, Kho Serial & 4 Cổng Staff)"]
    P6["6.0 svc-notification<br/>(Cảnh báo Đa kênh & DLQ)"]
    P7["7.0 svc-identity<br/>(Xác thực JWT & RBAC 6 Vai trò)"]

    D1[("D1: pond_config_schema")]
    D2[("D2: iot_device_schema")]
    D3[("D3: feeding_vision_schema")]
    D4[("D4: ai_rag_schema (pgvector)")]
    D5[("D5: commerce_ops_schema")]
    D6[("D6: notification_schema")]
    D7[("D7: identity_schema")]

    Farmer <-->|"HTTPS / WSS"| GW
    Staff <-->|"HTTPS / WSS"| GW
    GW <--> P7
    P7 <--> D7

    GW <--> P1
    P1 <--> D1
    P1 -->|"SensorMaskChanged /<br/>ThresholdUpdated"| EB

    Node <-->|"MQTTS Telemetry, Flash,<br/>Lệnh Relay/ADC & OTA"| P2
    GW <--> P2
    P2 <--> D2
    EB -->|"Lệnh Mask / Xung ăn"| P2
    P2 -->|"TelemetryIngested /<br/>ThresholdBreached / Offline"| EB

    Cam -->|"RTSP Video"| P3
    GW <--> P3
    P3 <--> D3
    EB -->|"Snapshot Nước & Trạng thái Bơm"| P3
    P3 -->|"Lệnh xung Micro-bait / Bữa chính"| EB

    GW <--> P4
    P4 <--> D4
    EB -->|"Chuỗi Telemetry"| P4
    P4 <-->|"Internal API lấy Snapshot Ao"| P2
    P4 -->|"WaterTrendWarning"| EB

    GW <--> P5
    P5 <--> D5
    P5 -->|"DeviceProvisioned /<br/>TicketUpdated Saga"| EB
    EB -->|"Đồng bộ MAC hợp lệ"| P1

    EB -->|"Mọi sự kiện Cảnh báo"| P6
    P6 <--> D6
    P6 -->|"Web Push / Email / Messaging"| Farmer
```

---

## B.2 Sơ Đồ Thực Thể – Liên Kết Cô Lập Theo Ranh Giới Microservices (Bounded-Context ERD)

Mỗi cụm bảng dưới đây nằm trong **schema cô lập riêng của từng microservice**. Các quan hệ khóa ngoại vật lý (`||--|{`) **chỉ tồn tại nội bộ trong cùng một dịch vụ**; liên kết giữa các dịch vụ sử dụng định danh tham chiếu logic (`owner_user_id`, `device_mac`, `pond_id`) và đồng bộ bất đồng bộ qua bảng `OUTBOX_EVENTS` cùng bảng bản chiếu `PROVISIONED_MAC_PROJECTION`:

```mermaid
erDiagram
    %% 1. identity_schema (svc-identity)
    USERS ||--o{ AUDIT_LOGS : "ghi kiểm toán nội bộ"

    %% 2. pond_config_schema (svc-pond-config)
    PROVISIONED_MAC_PROJECTION ||--o| PONDS : "xác thực gắn MAC cục bộ"
    PONDS ||--|{ SENSOR_CONFIGS : "cấu hình 4 kênh"
    PONDS ||--|{ ACTUATOR_CONFIGS : "cấu hình 3 rơ-le"
    PONDS ||--|{ DASHBOARD_WIDGETS : "bố cục thẻ UI"

    %% 3. iot_device_schema (svc-iot-device)
    DEVICE_RUNTIME_STATES ||--o{ TELEMETRY_LOGS : "ghi chuỗi đo theo MAC"
    FIRMWARE_RELEASES ||--o{ OTA_JOBS : "phát hành gói nhị phân"
    DEVICE_RUNTIME_STATES ||--o{ OTA_JOBS : "theo dõi tiến trình nạp"

    %% 4. feeding_vision_schema (svc-feeding-vision)
    FEEDING_PROFILES ||--o{ FEEDING_SESSIONS : "điều phối bữa ăn 4 bước"

    %% 5. ai_rag_schema (svc-ai-rag)
    SOP_VECTOR_CHUNKS ||--o{ CHAT_CITATIONS : "trích dẫn ngữ nghĩa"
    CHAT_SESSIONS ||--o{ CHAT_CITATIONS : "lưu nguồn tư vấn"

    %% 6. commerce_ops_schema (svc-commerce-ops)
    ORDERS ||--|{ ORDER_ITEMS : "bao gồm gói thiết bị"
    HARDWARE_PACKAGES ||--o{ ORDER_ITEMS : "định nghĩa gói"
    DEVICE_INVENTORY }o--o| ORDER_ITEMS : "quét mã xuất kho"
    ORDERS ||--o| INSTALLATION_TASKS : "giao lắp hiện trường"
    DEVICE_INVENTORY ||--o{ SERVICE_TICKETS : "bảo hành theo serial"
    SERVICE_TICKETS ||--o{ REPAIR_LOGS : "ghi biên bản sửa chữa"

    %% 7. notification_schema (svc-notification)
    ALERTS ||--o{ NOTIFICATION_DELIVERIES : "gửi đa kênh & retry"

    USERS {
        uuid id PK "identity_schema"
        string email UK
        string full_name
        string role "CUSTOMER|ADMIN|WAREHOUSE|DELIVERY|MAINTENANCE|SUPPORT"
        timestamp created_at
    }

    AUDIT_LOGS {
        uuid id PK "identity_schema"
        uuid user_id FK
        string action_code
        string correlation_id
        timestamp logged_at
    }

    PROVISIONED_MAC_PROJECTION {
        string device_mac PK "pond_config_schema (Sync từ Event)"
        uuid owner_user_id "Tham chiếu logic"
        string lifecycle_status
    }

    PONDS {
        uuid id PK "pond_config_schema"
        uuid owner_user_id "Tham chiếu logic (JWT sub)"
        string device_mac FK
        string pond_name
        string pond_type "ORNAMENTAL|NURSERY|COMMERCIAL|RAS"
        string camera_stream_url
    }

    SENSOR_CONFIGS {
        uuid id PK "pond_config_schema"
        uuid pond_id FK
        string channel_code "PH|TDS|TEMP|LEVEL"
        boolean is_hidden "Chỉ ẩn thẻ trên UI"
        boolean is_sampling_enabled "Bật/Tắt đọc ADC trên STM32"
        float min_threshold
        float max_threshold
        jsonb notify_channels
    }

    ACTUATOR_CONFIGS {
        uuid id PK "pond_config_schema"
        uuid pond_id FK
        string relay_code "PUMP|AERATOR|FEEDER"
        string control_mode "MANUAL|TIMER|ADAPTIVE"
        jsonb timer_schedules
    }

    DASHBOARD_WIDGETS {
        uuid id PK "pond_config_schema"
        uuid pond_id FK
        string widget_type
        string target_code
        int grid_x
        int grid_y
        int grid_w
        int grid_h
    }

    DEVICE_RUNTIME_STATES {
        string device_mac PK "iot_device_schema"
        uuid logical_pond_id "Tham chiếu logic"
        uint8 active_adc_mask
        uint8 relay_bitmap
        string current_fw_version
        boolean is_online
        timestamp last_heartbeat_at
    }

    TELEMETRY_LOGS {
        bigint id PK "iot_device_schema"
        string device_mac FK
        uuid logical_pond_id
        string channel_code
        float measured_value
        boolean is_offline_synced
        string idempotency_key UK
        timestamp recorded_at
        timestamp ingested_at
    }

    FIRMWARE_RELEASES {
        uuid id PK "iot_device_schema"
        string version_tag UK
        string target_mcu "ESP32|STM32_BUNDLE"
        string binary_url
        string sha256_checksum
        boolean is_published
    }

    OTA_JOBS {
        uuid id PK "iot_device_schema"
        string device_mac FK
        uuid release_id FK
        string job_status "PENDING|DOWNLOADING|FLASHING|SUCCEEDED|ROLLED_BACK"
        timestamp updated_at
    }

    FEEDING_PROFILES {
        uuid id PK "feeding_vision_schema"
        uuid logical_pond_id UK
        float daily_quota_grams
        float consumed_today_grams
        int cooldown_minutes
        jsonb schedule_windows
        int micro_bait_pulse_ms
        int main_pulse_ms
    }

    FEEDING_SESSIONS {
        uuid id PK "feeding_vision_schema"
        uuid profile_id FK
        int truth_table_minterm
        float schooling_score
        boolean micro_bait_passed
        int pulses_dispensed
        float dispensed_grams
        string end_reason "COMPLETED|BLOCKED_SAFETY|NO_APPETITE|EARLY_SATIATION"
        timestamp started_at
    }

    SOP_VECTOR_CHUNKS {
        uuid id PK "ai_rag_schema (pgvector)"
        string manual_code
        string content_text
        vector embedding
    }

    CHAT_SESSIONS {
        uuid id PK "ai_rag_schema"
        uuid logical_user_id
        uuid logical_pond_id
        jsonb telemetry_snapshot
        jsonb messages
        timestamp updated_at
    }

    CHAT_CITATIONS {
        uuid id PK "ai_rag_schema"
        uuid session_id FK
        uuid chunk_id FK
        float similarity_score
    }

    HARDWARE_PACKAGES {
        uuid id PK "commerce_ops_schema"
        string package_code UK
        string name
        decimal unit_price
        int stock_qty
    }

    DEVICE_INVENTORY {
        uuid id PK "commerce_ops_schema"
        string serial_number UK
        string mac_address UK
        string lifecycle_status "IN_STOCK|PACKED|INSTALLED|MAINTENANCE"
    }

    ORDERS {
        uuid id PK "commerce_ops_schema"
        uuid logical_customer_id
        string order_status "PENDING|APPROVED|PACKED|DELIVERING|INSTALLED|CANCELLED"
        decimal total_amount
        string shipping_address
    }

    ORDER_ITEMS {
        uuid id PK "commerce_ops_schema"
        uuid order_id FK
        uuid package_id FK
        uuid assigned_device_id FK
        int quantity
    }

    INSTALLATION_TASKS {
        uuid id PK "commerce_ops_schema"
        uuid order_id FK
        uuid logical_delivery_tech_id
        string install_status "ASSIGNED|IN_TRANSIT|INSTALLING|COMPLETED|DEFERRED"
        jsonb checklist_result
    }

    SERVICE_TICKETS {
        uuid id PK "commerce_ops_schema"
        uuid logical_customer_id
        uuid device_id FK
        uuid logical_assigned_staff_id
        string ticket_type "SUPPORT|MAINTENANCE|WARRANTY"
        string status "OPEN|IN_PROGRESS|ESCALATED|RESOLVED|CLOSED"
    }

    REPAIR_LOGS {
        uuid id PK "commerce_ops_schema"
        uuid ticket_id FK
        uuid logical_technician_id
        string diagnosis
        string action_taken
    }

    ALERTS {
        uuid id PK "notification_schema"
        uuid logical_pond_id
        string alert_source "THRESHOLD|ML_FORECAST|OFFLINE"
        string channel_code
        string severity
        string message
        timestamp triggered_at
    }

    NOTIFICATION_DELIVERIES {
        uuid id PK "notification_schema"
        uuid alert_id FK
        string delivery_channel "WEB_PUSH|EMAIL|MESSAGING"
        int retry_count
        string delivery_status "SENT|RETRYING|DLQ_FAILED"
    }

    OUTBOX_EVENTS {
        uuid event_id PK "Mẫu bảng Outbox có trong mỗi Schema"
        string aggregate_type
        string event_type
        jsonb payload
        string correlation_id
        boolean is_published
    }
```

---

## B.3 Sơ Đồ Máy Trạng Thái (State Diagrams)

### B.3.1 Máy Trạng Thái Chu Trình Cho Ăn Thích Ứng 4 Giai Đoạn

```mermaid
stateDiagram-v2
    [*] --> Idle_Waiting : Khởi tạo bộ điều phối ao

    Idle_Waiting --> Stage1_TruthTableGate : Đến khung giờ cho ăn / Kích hoạt kiểm tra
    Stage1_TruthTableGate --> Idle_Waiting : F_safe = 0 (Vi phạm pH, Nhiệt độ, Bơm vừa chạy, Cooldown hoặc hết Quota)
    Stage1_TruthTableGate --> Stage2_VisionHungerCheck : F_safe = 1 (Thỏa mãn bảng chân trị Decoder + OR gate)

    Stage2_VisionHungerCheck --> Idle_Waiting : Mật độ tụ đàn thấp sau cửa sổ quan sát
    Stage2_VisionHungerCheck --> Stage3_MicroBaitTest : Phát hiện cá gom đàn tại vùng ăn

    Stage3_MicroBaitTest --> Cooldown_Lock : Cá bỏ qua mồi thử (Hủy ngay để bảo vệ nước)
    Stage3_MicroBaitTest --> Stage4_PulsedDispensing : Cá đớp mồi thử nhanh (Xác nhận đói thực sự)

    Stage4_PulsedDispensing --> Stage4_ObserveInterval : Hoàn tất 1 xung xả ngắn
    Stage4_ObserveInterval --> Stage4_PulsedDispensing : Cá vẫn quẫy ăn & Không có cám dư & Còn Quota
    Stage4_ObserveInterval --> Cooldown_Lock : Ngắt sớm (Đàn cá tản ra / Cám dư tích tụ) hoặc Đủ khẩu phần

    Cooldown_Lock --> Idle_Waiting : Hết thời gian nghỉ bắt buộc (Compulsory Cooldown)
```

### B.3.2 Máy Trạng Thái Kết Nối Node IoT, Bộ Đệm Flash & Cập Nhật OTA

```mermaid
stateDiagram-v2
    [*] --> Boot_SelfTest : Cấp nguồn bo mạch STM32 + ESP32
    Boot_SelfTest --> Rollback_Recovery : Kiểm tra firmware mới thất bại (Watchdog / Lỗi CRC)
    Rollback_Recovery --> Boot_SelfTest : Khôi phục phân vùng firmware ổn định cũ

    Boot_SelfTest --> Online_Streaming : Kết nối WiFi & MQTTS thành công
    Boot_SelfTest --> Offline_FlashBuffering : Không có WiFi tại thời điểm khởi động

    Online_Streaming --> Offline_FlashBuffering : Mất kết nối WiFi / Broker quá ngưỡng timeout
    Offline_FlashBuffering --> Reconnect_BatchSync : Khôi phục kết nối mạng
    Reconnect_BatchSync --> Online_Streaming : Đồng bộ hết bản ghi tồn đọng trong Flash (0% mất dữ liệu)

    Online_Streaming --> OTA_Downloading : Nhận lệnh cập nhật OTA hợp lệ
    OTA_Downloading --> Online_Streaming : Lỗi tải mạng hoặc sai mã băm SHA-256 (Hủy an toàn)
    OTA_Downloading --> Boot_SelfTest : Tải & xác thực SHA-256 thành công -> Chuyển phân vùng khởi động thử
```

### B.3.3 Máy Trạng Thái Vòng Đời Đơn Hàng & Chuỗi Vận Hành Nhân Sự

```mermaid
stateDiagram-v2
    [*] --> Pending_Order : Khách hàng đặt gói thiết bị trên Storefront
    Pending_Order --> Cancelled : Khách hủy / Admin từ chối
    Pending_Order --> Approved_WaitingPack : Admin duyệt đơn & phân bổ kho

    Approved_WaitingPack --> Packed_SerialBound : Nhân viên kho quét đủ mã vạch Serial/MAC khớp đơn
    Packed_SerialBound --> Out_For_Installation : Admin / Điều phối giao cho KTV Giao lắp

    Out_For_Installation --> Deferred_Reschedule : Hiện trường chưa đủ điện/WiFi hoặc khách hẹn lại
    Deferred_Reschedule --> Out_For_Installation : Xếp lịch giao lắp lại
    Out_For_Installation --> Installed_ActiveWarranty : KTV lắp xong đầu cắm phân cực, Camera & nhận Heartbeat

    Installed_ActiveWarranty --> Under_Maintenance : Khách gửi phiếu bảo hành / CSKH chuyển tuyến kỹ thuật
    Under_Maintenance --> Installed_ActiveWarranty : KTV Bảo trì khắc phục xong & đóng biên bản sửa chữa
```

---

## B.4 Sơ Đồ Use Case Chi Tiết Theo Phân Hệ (Detailed Use Case Diagram)

```mermaid
flowchart TB
    Farmer["Tác nhân: Khách hàng / Người nuôi"]
    Admin["Tác nhân: Quản trị viên"]
    WH["Tác nhân: Nhân viên kho"]
    DLV["Tác nhân: KTV Giao lắp"]
    MNT["Tác nhân: KTV Bảo trì"]
    SUP["Tác nhân: Nhân viên CSKH"]
    Node["Tác nhân hệ thống: Bo mạch STM32+ESP32"]

    subgraph SubPond["Phân hệ Ao nuôi & Dashboard Dạng Thẻ"]
        UC_P1("Tạo/Sửa đa hồ sơ ao & gắn mã MAC")
        UC_P2("Thêm, xóa, co giãn, kéo thả thẻ Widget")
        UC_P3("Ẩn thẻ giao diện (Hide - vẫn đo & cảnh báo)")
        UC_P4("Vô hiệu hóa kênh cảm biến (Disable - dừng ADC)")
        UC_P5("Cài đặt ngưỡng & kênh thông báo độc lập")
    end

    subgraph SubSmart["Phân hệ Giám sát, AI & Cho Ăn Thích Ứng"]
        UC_S1("Xem Telemetry thời gian thực & Biểu đồ lịch sử")
        UC_S2("Nhận cảnh báo vượt ngưỡng & Dự báo xu hướng ML")
        UC_S3("Tư vấn kỹ thuật qua RAG Chatbot có ngữ cảnh ao")
        UC_S4("Cấu hình hạn mức, khung giờ & thời gian nghỉ ăn")
        UC_S5("Thực thi cho ăn 4 bước: Bảng chân trị -> CV -> Micro-bait -> Xả xung")
        UC_S6("Xem luồng Video Camera trực tiếp độ trễ thấp")
    end

    subgraph SubDev["Phân hệ Thiết Bị & Firmware"]
        UC_D1("Điều khiển Bơm/Sục khí/Máy ăn thủ công & hẹn giờ")
        UC_D2("Lưu đệm Flash khi mất mạng & đồng bộ bù")
        UC_D3("Phát hành & kích hoạt cập nhật OTA có Rollback")
    end

    subgraph SubBiz["Phân hệ Thương Mại & Nghiệp Vụ Nhân Sự"]
        UC_B1("Đặt mua gói phần cứng & gửi phiếu bảo hành")
        UC_B2("Duyệt đơn, quản lý kho Serial, phân công & xem Analytics")
        UC_B3("Quét mã vạch đối chiếu thiết bị đóng gói đơn hàng")
        UC_B4("Cập nhật tiến độ giao hàng & nghiệm thu lắp đặt")
        UC_B5("Ghi nhận chẩn đoán & nhật ký sửa chữa thiết bị")
        UC_B6("Xử lý câu hỏi hỗ trợ & chuyển tuyến kỹ thuật")
    end

    Farmer --> UC_P1
    Farmer --> UC_P2
    Farmer --> UC_P3
    Farmer --> UC_P4
    Farmer --> UC_P5
    Farmer --> UC_S1
    Farmer --> UC_S2
    Farmer --> UC_S3
    Farmer --> UC_S4
    Farmer --> UC_S6
    Farmer --> UC_D1
    Farmer --> UC_D3
    Farmer --> UC_B1

    UC_P4 --> Node
    UC_S5 --> Node
    UC_D1 --> Node
    Node --> UC_D2
    UC_D3 --> Node

    Admin --> UC_D3
    Admin --> UC_B2
    WH --> UC_B3
    DLV --> UC_B4
    MNT --> UC_B5
    SUP --> UC_B6
```

---

## B.5 Kiến Trúc Triển Khai Container Microservices & Sơ Đồ Lớp Miền Nghiệp Vụ OOSD

### B.5.1 Sơ Đồ Kiến Trúc Container Microservices, Cô Lập Schema & Quan Sát Phân Tán

```mermaid
flowchart TB
    subgraph ClientLayer["Tầng Giao Diện Người Dùng"]
        SPA["React + TypeScript SPA<br/>(6 Cổng Vai trò)"]
    end

    subgraph GatewayObs["Tầng Cổng Vào & Giám Sát Phân Tán (Observability)"]
        GW["Docker: api-gateway<br/>(JWT, Rate Limit, Circuit Breaker)"]
        OTEL["OpenTelemetry & Health Monitor<br/>(/health, Correlation-ID, Metrics)"]
    end

    subgraph MicroCluster["Cụm 7 Container Microservices Phi Trạng Thái (Stateless Containers)"]
        S1["Docker: svc-identity"]
        S2["Docker: svc-pond-config"]
        S3["Docker: svc-iot-device"]
        S4["Docker: svc-feeding-vision"]
        S5["Docker: svc-ai-rag"]
        S6["Docker: svc-commerce-ops"]
        S7["Docker: svc-notification"]
    end

    subgraph Messaging["Tầng Thông Điệp Bất Đồng Bộ"]
        BUS[["Domain Event Bus<br/>(Outbox & Saga Choreography)"]]
        MQTT[["MQTT Broker TLS"]]
    end

    subgraph IsolatedDB["Tầng Cô Lập Dữ Liệu (Database / Schema-per-Service)"]
        DB1[("identity_schema")]
        DB2[("pond_config_schema")]
        DB3[("iot_device_schema")]
        DB4[("feeding_vision_schema")]
        DB5[("ai_rag_schema + pgvector")]
        DB6[("commerce_ops_schema")]
        DB7[("notification_schema")]
    end

    SPA -->|"HTTPS / WSS"| GW
    GW --> S1 & S2 & S3 & S4 & S5 & S6 & S7
    S1 --> DB1
    S2 --> DB2
    S3 --> DB3
    S4 --> DB4
    S5 --> DB5
    S6 --> DB6
    S7 --> DB7

    S2 & S3 & S4 & S5 & S6 <--> BUS
    BUS --> S7
    S3 <--> MQTT
    S1 & S2 & S3 & S4 & S5 & S6 & S7 -.->|"Traces & Health"| OTEL
```

### B.5.2 Sơ Đồ Lớp Miền Nghiệp Vụ Hướng Đối Tượng (OOSD Domain Class Diagram)

```mermaid
classDiagram
    class User {
        +UUID id
        +String email
        +String fullName
        +UserRole role
        +authenticate() Boolean
        +hasPermission(action) Boolean
    }

    class Pond {
        +UUID id
        +String pondName
        +PondType pondType
        +String boundMacAddress
        +String cameraStreamUrl
        +bindHardwareNode(mac) void
        +getLiveTelemetrySnapshot() Map
    }

    class DashboardLayout {
        +UUID pondId
        +List~WidgetCard~ widgets
        +addWidget(card) void
        +removeWidget(widgetId) void
        +resizeAndMove(widgetId, x, y, w, h) void
    }

    class SensorChannelConfig {
        +SensorType channelCode
        +Boolean isHidden
        +Boolean isSamplingEnabled
        +Float minThreshold
        +Float maxThreshold
        +hideWidgetOnly() void
        +disableHardwareSampling() MqttCommand
        +evaluateThreshold(value) AlertStatus
    }

    class HardwareNode {
        +String serialNumber
        +String macAddress
        +String firmwareVersion
        +Boolean isOnline
        +uint8 adcChannelMask
        +applyChannelMask(mask) void
        +bufferToFlash(record) void
        +flushOfflineBuffer() List~TelemetryRecord~
        +executeOtaWithRollback(pkg) Boolean
    }

    class ActuatorChannel {
        +RelayType relayCode
        +Boolean isRunning
        +ControlMode mode
        +switchManual(state) Boolean
        +syncTimerSchedule(schedules) void
        +pulseDispense(durationMs) void
    }

    class TruthTableSafetyGate {
        +uint8 inputVector5Bit
        +uint32 allowedMintermMask
        +decodeToMinterm(tempOk, phOk, pumpQuiet, windowOk, quotaOk) int
        +evaluateOrGate(mintermIndex) Boolean
    }

    class AdaptiveFeedingController {
        +Float dailyQuotaGrams
        +Float consumedTodayGrams
        +Int cooldownMinutes
        +runSafetyCheck() Boolean
        +assessVisionHunger() Float
        +verifyMicroBait() Boolean
        +runPulsedMealWithEarlyShutoff() FeedingSession
    }

    class RagTechnicalAssistant {
        +retrieveSopChunks(query, topK) List~DocumentChunk~
        +injectPondTelemetry(pond) String
        +generateGroundedAdvice(question, pond) ChatResponse
    }

    class OrderWorkflow {
        +UUID orderId
        +OrderStatus status
        +approveOrder(adminId) void
        +scanAndBindSerial(barcode) Boolean
        +completeFieldInstallation(checklist) void
    }

    class ServiceTicket {
        +UUID ticketId
        +TicketType type
        +TicketStatus status
        +assignTechnician(staffId) void
        +logRepairAction(diagnosis, fix) void
    }

    User "1" --> "0..*" Pond : manages
    User "1" --> "0..*" OrderWorkflow : places / processes
    User "1" --> "0..*" ServiceTicket : submits / resolves
    Pond "1" *-- "1" DashboardLayout : customizes
    Pond "1" *-- "4" SensorChannelConfig : configures
    Pond "1" *-- "3" ActuatorChannel : controls
    Pond "1" --> "1" HardwareNode : bound via MAC
    Pond "1" *-- "1" AdaptiveFeedingController : automates
    AdaptiveFeedingController "1" *-- "1" TruthTableSafetyGate : validates via
    RagTechnicalAssistant ..> Pond : reads live telemetry
    OrderWorkflow "1" --> "1..*" HardwareNode : allocates serial
    ServiceTicket "*" --> "1" HardwareNode : tracks warranty
```

---

## B.6 Sơ Đồ Tuần Tự Các Luồng Nghiệp Vụ Cốt Lõi (OOSD Sequence Diagrams)

### B.6.1 Sơ Đồ Tuần Tự Microservices: So Sánh Cơ Chế `Hide` Thẻ Giao Diện và `Disable` Kênh Phần Cứng

```mermaid
sequenceDiagram
    actor Farmer as Người nuôi
    participant UI as Web SPA (React/TS)
    participant GW as api-gateway
    participant PondSvc as svc-pond-config
    participant Bus as Domain Event Bus
    participant IoTSvc as svc-iot-device
    participant MQTT as MQTT Broker
    participant Node as Bo mạch ESP32 + STM32

    rect rgb(235, 245, 255)
        Note over Farmer,Node: Trường hợp 1: HIDE (Chỉ cập nhật cục bộ tại svc-pond-config, không phát lệnh phần cứng)
        Farmer->>UI: Chọn "Ẩn thẻ (Hide)" trên kênh TDS
        UI->>GW: PATCH /api/v1/ponds/{id}/sensors/TDS {isHidden: true}
        GW->>PondSvc: Chuyển tiếp kèm JWT đã xác thực & X-Correlation-ID
        PondSvc->>PondSvc: Lưu pond_config_schema (is_hidden=true, giữ is_sampling_enabled=true)
        PondSvc-->>UI: 200 OK -> Ẩn thẻ TDS khỏi màn hình chính
        Node->>MQTT: Vẫn tiếp tục đọc ADC kênh TDS & gửi Telemetry định kỳ
        MQTT->>IoTSvc: Ghi iot_device_schema & phát sự kiện kiểm tra ngưỡng bình thường
    end

    rect rgb(255, 243, 230)
        Note over Farmer,Node: Trường hợp 2: DISABLE (Phát sự kiện Outbox qua Event Bus tới svc-iot-device để tắt ADC)
        Farmer->>UI: Chọn "Tắt cảm biến (Disable)" trên kênh TDS bỏ trống
        UI->>GW: PATCH /api/v1/ponds/{id}/sensors/TDS {isSamplingEnabled: false}
        GW->>PondSvc: Chuyển tiếp yêu cầu kèm X-Correlation-ID
        PondSvc->>PondSvc: Lưu pond_config_schema & ghi Outbox SensorMaskChangedEvent
        PondSvc->>Bus: Publish SensorMaskChangedEvent {mac, tds: 0}
        Bus->>IoTSvc: Tiêu thụ sự kiện (Idempotent) & dừng đánh giá ngưỡng kênh TDS
        IoTSvc->>MQTT: Publish QoS 1 tới aquacare/nodes/{mac}/commands {cmd: "SET_MASK", tds: 0}
        MQTT->>Node: Chuyển lệnh xuống ESP32 -> STM32 xóa bit kênh TDS khỏi mặt nạ ADC
        Node-->>MQTT: Publish ACK {cmd: "SET_MASK", status: "APPLIED"}
        MQTT-->>IoTSvc: Cập nhật trạng thái đồng bộ & đẩy Realtime WSS qua Gateway
        IoTSvc-->>UI: Hiển thị trạng thái Disabled & triệt tiêu 100% cảnh báo giả
    end
```

### B.6.2 Sơ Đồ Tuần Tự: Chu Trình Cho Ăn Thích Ứng 4 Giai Đoạn (Bảng Chân Trị + CV + Micro-bait + Xả Xung)

```mermaid
sequenceDiagram
    participant Sched as Bộ điều phối Cho ăn
    participant Gate as Cổng Bảng chân trị (Decoder + OR)
    participant CV as Máy chủ Thị giác Máy tính
    participant Cam as Camera IP Thẳng đứng
    participant MQTT as MQTT Broker
    participant Node as Bo mạch ESP32 + STM32 (Relay Máy ăn)

    Sched->>Gate: 1. Yêu cầu kiểm tra an toàn (Nhiệt độ, pH, Trạng thái Bơm, Khung giờ/Cooldown, Quota)
    Gate->>Gate: Giải mã 5-to-32 Decoder -> Tổng hợp cổng OR trên bảng chân trị vét cạn
    alt F_safe == 0 (Không an toàn hoặc hết hạn mức)
        Gate-->>Sched: BLOCK (Ghi mã minterm chặn & Kết thúc an toàn)
    else F_safe == 1 (Mọi điều kiện an toàn thỏa mãn)
        Gate-->>Sched: ALLOW -> Chuyển sang Giai đoạn 2
        Sched->>CV: 2. Yêu cầu đánh giá phản xạ đói tại vùng cho ăn
        Cam->>CV: Truyền chuỗi khung hình cửa sổ quan sát
        CV-->>Sched: Mật độ tụ đàn đạt ngưỡng -> Đề xuất thử mồi vi lượng
        Sched->>MQTT: 3. Lệnh xả Micro-bait (xung rất ngắn vài viên cám)
        MQTT->>Node: Kích hoạt Relay Máy cho ăn theo xung Micro-bait (có hardware timeout)
        Node-->>MQTT: ACK đã nhả mồi thử
        Cam->>CV: Quan sát phản ứng đớp mồi trên mặt nước
        alt Cá thờ ơ / Viên mồi thử còn nguyên
            CV-->>Sched: NO_APPETITE -> Hủy ngay chu trình để tránh bẩn nước
        else Cá lao tới ăn hết mồi thử nhanh chóng
            CV-->>Sched: APPETITE_CONFIRMED -> Bắt đầu bữa chính theo xung
            loop 4. Xả từng xung ngắn cho đến khi cá no hoặc đủ khẩu phần
                Sched->>MQTT: Lệnh xả 1 xung ngắn bữa chính
                MQTT->>Node: Đóng/ngắt Relay theo xung định lượng
                Cam->>CV: Kiểm tra mật độ đàn cá & hạt thức ăn dư trên mặt nước
                CV-->>Sched: Trả về {schoolDispersed, residualPellets}
                opt Đàn cá tản ra HOẶC Thức ăn dư tích tụ
                    Sched->>Sched: Ngắt sớm (Early Satiation Shutoff) & Kích hoạt Cooldown
                end
            end
        end
    end
```

### B.6.3 Sơ Đồ Tuần Tự Microservices: Đồng Bộ Bộ Nhớ Flash Ngoại Tuyến & Tư Vấn RAG Có Circuit Breaker

```mermaid
sequenceDiagram
    actor Farmer as Người nuôi
    participant Node as Bo mạch STM32 + ESP32 (Flash)
    participant IoTSvc as svc-iot-device
    participant Bus as Domain Event Bus
    participant NotifSvc as svc-notification
    participant GW as api-gateway
    participant RAGSvc as svc-ai-rag (pgvector)

    Note over Node,NotifSvc: Giai đoạn A: Rớt WiFi tạm thời & Đồng bộ bù Lũy đẳng (Idempotent Flash Sync)
    Node->>Node: Phát hiện mất WiFi -> Ghi mẫu đo kèm recorded_at vào Ring Buffer trên Flash
    IoTSvc->>Bus: Quá hạn Heartbeat -> Publish DeviceOfflineEvent
    Bus->>NotifSvc: Gửi cảnh báo OFFLINE qua Web Push / Email / Messaging (kèm Retry/DLQ)
    Node->>IoTSvc: WiFi phục hồi -> Đẩy lô dữ liệu bù kèm Idempotency-Key qua MQTTS
    IoTSvc->>IoTSvc: Khử trùng lặp trong iot_device_schema & chèn bù đúng thứ tự recorded_at
    IoTSvc-->>Node: Gửi ACK xác nhận lưu thành công -> Node giải phóng con trỏ Flash

    Note over Farmer,RAGSvc: Giai đoạn B: Hỏi đáp RAG Chatbot giao tiếp Liên Dịch vụ chuẩn Microservices
    Farmer->>GW: POST /api/v1/ai/chat ("Tại sao cá ăn yếu chiều nay và chỉnh sục khí thế nào?")
    GW->>RAGSvc: Định tuyến yêu cầu kèm JWT & X-Correlation-ID
    RAGSvc->>IoTSvc: GET nội bộ /internal/v1/ponds/{id}/snapshot (bảo vệ bởi Circuit Breaker)
    IoTSvc-->>RAGSvc: Trả về JSON Snapshot (pH, Nhiệt độ, TDS, Mực nước, Trạng thái Rơ-le)
    RAGSvc->>RAGSvc: Truy vấn tương đồng vector SOP trên ai_rag_schema (pgvector cục bộ)
    RAGSvc->>RAGSvc: Tiêm Snapshot thông số ao + đoạn SOP vào ngữ cảnh LLM
    RAGSvc-->>Farmer: Trả về khuyến nghị xử lý sát số liệu hiện tại kèm trích dẫn SOP
```

---

# Phụ Lục C: Ma Trận Truy Vết Yêu Cầu (Requirements Traceability Matrix - RTM)

## C.1 Truy Vết Từ Mục Tiêu Nghiệp Vụ Tới Các Yêu Cầu Hệ Thống

| Mã mục tiêu nghiệp vụ | Mô tả mục tiêu | Các yêu cầu chức năng & phi chức năng đáp ứng |
|-----------------------|----------------|-----------------------------------------------|
| **BO-01** | Chuẩn hóa phần cứng Dual-MCU, cấu hình linh hoạt qua phần mềm không cần nạp lại firmware thủ công | `FR-POND-001`, `FR-POND-002`, `FR-POND-003`, `FR-POND-004`, `FR-DEV-001`, `FR-DEV-003`, `NFR-MAINT-001`, `NFR-USA-001` |
| **BO-02** | Tách biệt `Hide` và `Disable`, loại bỏ 100% cảnh báo giả trên cổng cảm biến trống | `FR-POND-002`, `FR-POND-003`, `FR-POND-004`, `FR-MON-001`, `FR-MON-002`, `NFR-PERF-001` |
| **BO-03** | Tự động hóa cho ăn thích ứng an toàn bằng bảng chân trị Decoder + OR gate và thị giác máy tính thử mồi vi lượng | `FR-FEED-001`, `FR-FEED-002`, `FR-FEED-003`, `FR-FEED-004`, `FR-FEED-005`, `FR-DEV-001`, `NFR-PERF-002`, `NFR-PERF-004` |
| **BO-04** | Chống chịu rớt mạng bằng bộ đệm Flash, cô lập lỗi phân tán Microservices và cập nhật firmware OTA an toàn có rollback | `FR-MON-001`, `FR-MON-002`, `FR-DEV-002`, `FR-DEV-003`, `NFR-REL-001`, `NFR-REL-002`, `NFR-REL-003`, `NFR-REL-004`, `NFR-MAINT-003`, `NFR-SEC-003` |
| **BO-05** | Dự báo sớm suy giảm chất lượng nước bằng Time-series ML và tư vấn kỹ thuật bằng RAG Chatbot | `FR-MON-002`, `FR-MON-003`, `FR-MON-004`, `NFR-PERF-002` |
| **BO-06** | Số hóa chuỗi thương mại điện tử và 5 cổng quản trị/nhân sự kèm phân quyền RBAC | `FR-AUTH-001`, `FR-COM-001`, `FR-COM-002`, `FR-OPS-001`, `FR-OPS-002`, `FR-OPS-003`, `FR-OPS-004`, `FR-ADM-001`, `NFR-SEC-001`, `NFR-SEC-002`, `NFR-SEC-004` |

## C.2 Truy Vết Từ Yêu Cầu Tới Kịch Bản Kiểm Thử (Requirement to Test Case Tracing)

| Mã yêu cầu | Mã ca kiểm thử (Test Cases) | Nội dung xác minh chính (Bao gồm kịch bản thuận & kịch bản âm/biên) |
|------------|-----------------------------|---------------------------------------------------------------------|
| **FR-AUTH-001** | `TC-AUTH-01`, `TC-AUTH-02` | Đăng nhập đúng điều hướng đúng 6 cổng vai trò; thử gọi API chéo vai trò hoặc đọc trộm ao của khách khác bị chặn `403`. |
| **FR-POND-001** | `TC-POND-01`, `TC-POND-02` | Tạo 2 hồ sơ ao (RAS & Bể ươm) dưới 1 tài khoản; thử gắn trùng 1 địa chỉ MAC cho 2 ao đang hoạt động bị từ chối. |
| **FR-POND-002** | `TC-POND-03`, `TC-POND-04` | Thêm, xóa, đổi cỡ, kéo thả thẻ widget trên Desktop & Mobile; tải lại trang xác nhận bố cục được khôi phục 100%. |
| **FR-POND-003** | `TC-POND-05`, `TC-POND-06`, `TC-POND-07` | Kiểm chứng `Hide` vẫn ghi DB và vẫn bắn cảnh báo; kiểm chứng `Disable` trên cổng rút đầu dò làm STM32 ngừng đọc ADC và không sinh cảnh báo giả; thử `Disable` khi thiết bị đang offline tự đồng bộ khi có mạng lại. |
| **FR-POND-004** | `TC-POND-08`, `TC-POND-09` | Cài đặt ngưỡng độc lập giữa 2 ao; nhập ngưỡng `min >= max` hoặc ngoài dải vật lý bị chặn lỗi tại chỗ. |
| **FR-MON-001** | `TC-MON-01`, `TC-MON-02` | Đo độ trễ cập nhật số liệu mới `< 1s`; kiểm tra hiển thị biểu đồ lịch sử và mã lỗi đầu dò hỏng. |
| **FR-MON-002** | `TC-MON-03`, `TC-MON-04` | Giả lập pH vượt ngưỡng để xác minh thông báo Web/Email/Messaging và cơ chế chống gửi lặp liên tục. |
| **FR-MON-003** | `TC-MON-05`, `TC-MON-06` | Đưa chuỗi dữ liệu suy giảm dần vào mô hình Time-series ML để xác nhận phát cảnh báo sớm trước khi chạm ngưỡng; kiểm tra ao mới chưa đủ dữ liệu lịch sử. |
| **FR-MON-004** | `TC-MON-07`, `TC-MON-08` | Đặt câu hỏi xử lý nước, kiểm tra log xác nhận thông số ao hiện tại được tiêm tự động và có trích dẫn SOP; hỏi ngoài phạm vi không sinh thông tin bịa đặt. |
| **FR-FEED-001** | `TC-FEED-01`, `TC-FEED-02` | Lưu hạn mức ngày, khung giờ, thời gian nghỉ; kiểm tra tự động reset bộ đếm hạn mức qua mốc ngày mới. |
| **FR-FEED-002** | `TC-FEED-03`, `TC-FEED-04` | Chạy kiểm thử tự động vét cạn toàn bộ `32/32` tổ hợp bảng chân trị Decoder + OR gate; kiểm tra fail-safe chặn cho ăn khi dữ liệu cảm biến bị cũ do đứt mạng. |
| **FR-FEED-003** | `TC-FEED-05`, `TC-FEED-06`, `TC-FEED-07` | Thử nghiệm trên bể thật: cá đói đớp mồi thử -> vào bữa chính; cá no bỏ qua mồi thử -> hủy ngay chu trình; mất luồng camera -> tự hủy an toàn. |
| **FR-FEED-004** | `TC-FEED-08`, `TC-FEED-09` | Xác nhận xả theo xung và ngắt sớm khi cá tản/cám dư nổi; rút mạng đột ngột giữa lúc xả để xác nhận hardware pulse timeout tự ngắt rơ-le. |
| **FR-FEED-005** | `TC-FEED-10`, `TC-FEED-11` | Đo độ trễ luồng video trực tiếp WebRTC `<= 2s`; rút nguồn camera kiểm tra thông báo mất tín hiệu. |
| **FR-DEV-001** | `TC-DEV-01`, `TC-DEV-02` | Bật/tắt thủ công 3 rơ-le phản hồi `< 1s`; ngắt WiFi xác minh lịch hẹn giờ sục khí cục bộ vẫn chạy đúng giờ. |
| **FR-DEV-002** | `TC-DEV-03`, `TC-DEV-04` | Ngắt WiFi 30 phút cho lưu vào Flash rồi kết nối lại: kiểm tra `0%` mất bản ghi, không trùng lặp; tắt nguồn kiểm tra cảnh báo mất heartbeat `<= 90s`. |
| **FR-DEV-003** | `TC-DEV-05`, `TC-DEV-06` | Nâng cấp OTA bản firmware hợp lệ từ xa thành công; nạp gói firmware cố tình làm sai mã băm hoặc lỗi boot để xác nhận tự động rollback 100%. |
| **FR-COM-001** | `TC-COM-01`, `TC-COM-02` | Đặt đơn mua gói phần cứng thành công; thử đặt vượt số lượng tồn kho bị chặn. |
| **FR-COM-002** | `TC-COM-03` | Tạo phiếu yêu cầu bảo hành gắn với thiết bị đã mua và kiểm tra dòng thời gian theo dõi. |
| **FR-OPS-001** | `TC-OPS-01`, `TC-OPS-02` | Nhân viên kho quét đúng mã vạch Serial/MAC hoàn tất đóng gói; quét sai loại thiết bị hoặc mã đã xuất bị báo lỗi đỏ tức thời. |
| **FR-OPS-002** | `TC-OPS-03` | KTV giao lắp cập nhật checklist lắp đặt trên di động và kích hoạt thời hạn bảo hành khi bàn giao. |
| **FR-OPS-003** | `TC-OPS-04`, `TC-OPS-05` | KTV bảo trì ghi biên bản sửa chữa/thay bo mạch mới; thử đóng phiếu khi bỏ trống nguyên nhân chẩn đoán bị từ chối. |
| **FR-OPS-004** | `TC-OPS-06` | Nhân viên CSKH nhận phiếu tư vấn, phản hồi khách hàng và chuyển tuyến sang phiếu bảo trì kỹ thuật. |
| **FR-ADM-001** | `TC-ADM-01`, `TC-ADM-02` | Admin nhập lô MAC mới (chặn MAC trùng), duyệt đơn, phân công giao lắp/bảo trì và đối chiếu số liệu bảng thống kê. |
| **NFR-REL-004** | `TC-MICRO-01`, `TC-MICRO-02` | Dừng thử container `svc-ai-rag` & `svc-commerce-ops` để xác nhận `svc-iot-device` vẫn đo đạc/đóng cắt rơ-le `100%` và Circuit Breaker ngắt trong `<= 2s`; phát lặp sự kiện kiểm tra Idempotency `0%` trùng bản ghi. |
| **NFR-MAINT-003** | `TC-MICRO-03`, `TC-MICRO-04` | Triển khai bản build mới của 1 container microservice độc lập với `0s` downtime dịch vụ khác; kiểm tra `/health/ready` và truy vết `X-Correlation-ID` xuyên suốt 7 dịch vụ. |
| **NFR-ALL (Khác)** | `TC-NFR-01` .. `TC-NFR-06` | Kiểm thử tải MQTT/Gateway, kiểm thử cô lập 7 schema CSDL & RLS, kiểm thử đệm Flash 72h, đo Lighthouse Accessibility `>= 90` và nghiệm thu 2 kịch bản ao với `0` dòng sửa code. |

## C.3 Ma Trận Phụ Thuộc Giữa Các Yêu Cầu (Requirement Dependencies)

| Mã yêu cầu | Phụ thuộc vào (Depends On) | Là tiền đề cho (Depended By) |
|------------|----------------------------|------------------------------|
| **FR-AUTH-001** | – *(Yêu cầu nền tảng gốc)* | Toàn bộ các yêu cầu `FR-POND-*`, `FR-MON-*`, `FR-FEED-*`, `FR-DEV-*`, `FR-COM-*`, `FR-OPS-*`, `FR-ADM-001` |
| **FR-ADM-001** | `FR-AUTH-001` | `FR-POND-001` (danh mục MAC hợp lệ), `FR-OPS-001`, `FR-OPS-002`, `FR-OPS-003` |
| **FR-POND-001** | `FR-AUTH-001`, `FR-ADM-001` | `FR-POND-002`, `FR-POND-003`, `FR-POND-004`, `FR-MON-001`, `FR-FEED-001`, `FR-DEV-001` |
| **FR-POND-003** | `FR-POND-001` | `FR-MON-001`, `FR-MON-002`, `FR-FEED-002` |
| **FR-POND-004** | `FR-POND-001` | `FR-MON-002`, `FR-MON-003`, `FR-FEED-002` |
| **FR-MON-001** | `FR-POND-001`, `FR-POND-003` | `FR-MON-002`, `FR-MON-003`, `FR-MON-004`, `FR-FEED-002` |
| **FR-FEED-001** | `FR-POND-001` | `FR-FEED-002`, `FR-FEED-004` |
| **FR-FEED-002** | `FR-POND-004`, `FR-MON-001`, `FR-FEED-001`, `FR-DEV-001` | `FR-FEED-003` |
| **FR-FEED-003** | `FR-FEED-002`, `FR-FEED-005` | `FR-FEED-004` |
| **FR-COM-001** | `FR-AUTH-001` | `FR-ADM-001`, `FR-OPS-001`, `FR-COM-002` |
| **FR-OPS-001** | `FR-COM-001`, `FR-ADM-001` | `FR-OPS-002`, `FR-COM-002` |
| **FR-COM-002** | `FR-AUTH-001`, `FR-OPS-001` | `FR-OPS-003`, `FR-OPS-004` |

---

# Phụ Lục D: Thông Tin Bổ Trợ (Supporting Information)

## D.1 Xác Nhận Phê Duyệt Của Các Bên Liên Quan (Stakeholder Sign-Off)

| Đại diện Bên liên quan | Vai trò trong Dự án (Nhóm 6 Thành viên) | Chữ ký xác nhận | Ngày phê duyệt |
|------------------------|------------------------------------------|-----------------|----------------|
| Giảng viên Hướng dẫn / Hội đồng Chuyên môn | Cố vấn học thuật & Thẩm định kiến trúc OOSD | _________________ | ___ / ___ / 2026 |
| Thành viên `M1` – Trưởng nhóm Dự án | Project Manager & Kiến trúc sư Hệ thống | _________________ | ___ / ___ / 2026 |
| Thành viên `M2` & `M3` – Khối Nhúng & IoT | Kỹ sư Phần cứng/STM32 (`M2`) & Kỹ sư ESP32/OTA/Streaming (`M3`) | _________________ | ___ / ___ / 2026 |
| Thành viên `M4` & `M5` – Khối AI & Cloud/Dashboard | Kỹ sư AI/CV/RAG (`M4`) & Kỹ sư Supabase/Dashboard Người nuôi (`M5`) | _________________ | ___ / ___ / 2026 |
| Thành viên `M6` – Khối Cổng Vận hành & QA | Kỹ sư Frontend Cổng Nhân sự/Admin & Trưởng nhóm Kiểm thử QA | _________________ | ___ / ___ / 2026 |

## D.2 Quy Trình Quản Lý Thay Đổi Yêu Cầu (Change Request Process)

Mọi đề xuất điều chỉnh, bổ sung hoặc lược bỏ yêu cầu đối với tài liệu SRS này trong suốt **8 Sprint liên tiếp (mỗi Sprint kéo dài đúng 1 tuần, tổng cộng 8 tuần)** phải tuân theo quy trình kiểm soát thay đổi 4 bước trong khung Agile Scrum:
1. **Ghi nhận Phiếu Yêu cầu Thay đổi (Change Request - CR):** Nêu rõ mã yêu cầu bị ảnh hưởng (`FR-XXX` / `NFR-XXX`), microservice chịu tác động, mã công việc WBS liên quan, lý do kỹ thuật và mức độ ưu tiên.
2. **Phân tích Tác động Liên Dịch vụ (Cross-Service Impact Analysis):** Đánh giá đồng thời ảnh hưởng tới bo mạch phần cứng chuẩn hóa, hợp đồng OpenAPI/AsyncAPI, lược đồ cô lập của từng microservice, phân công RACI của 6 thành viên và quỹ thời gian của các Sprint 1 tuần còn lại.
3. **Thẩm định và Phê duyệt Hàng Tuần:** Các thay đổi ảnh hưởng đến giao diện phần cứng, hợp đồng API/Event liên dịch vụ hoặc mục tiêu cốt lõi (`Must`) phải được Trưởng nhóm dự án (`M1`) và Giảng viên hướng dẫn thông qua tại buổi **Sprint Review / Sprint Planning diễn ra mỗi tuần một lần**.
4. **Cập nhật Truy vết & Phiên bản Hợp đồng:** Cập nhật mã phiên bản trong bảng *Lịch sử sửa đổi*, phiên bản API (`/api/v1`...), đồng bộ lại Ma trận Truy vết Yêu cầu (Phụ lục C), WBS và bộ kiểm thử hợp đồng tương ứng.

## D.3 Danh Mục Tham Số Hiệu Chuẩn Thực Nghiệm (Empirical Calibration Tracking)

Các ngưỡng tham số vận hành dưới đây đã được thiết lập giá trị mặc định an toàn trong phần mềm để triển khai ngay và sẽ được tinh chỉnh thêm bằng số liệu thực nghiệm trên hai bể mẫu ở **Sprint 5 – Sprint 6 (Tuần 5–6)** và **Sprint 7 (Tuần 7)**:

| Mã hạng mục | Mô tả tham số hiệu chuẩn thực nghiệm | Phụ trách | Trạng thái hiện tại |
|-------------|--------------------------------------|-----------|---------------------|
| **CAL-001** | Thời lượng xung mồi thử vi lượng (`Micro-bait pulse`) và hệ số quy đổi thời gian quay động cơ sang gam thức ăn theo kích cỡ hạt cám. | `M2` (STM32) & `M4` (`svc-feeding-vision`) | Đã có cấu hình mặc định (`500 ms` cho mồi thử, cho phép hiệu chuẩn trên UI tại `FR-FEED-001`) – Đo kiểm thực tế ở **Sprint 5 (Tuần 5)**. |
| **CAL-002** | Ngưỡng mật độ tụ đàn cá (`schooling_score`) và ngưỡng số lượng hạt thức ăn dư trên mặt nước để kích hoạt ngắt sớm. | `M4` (`svc-feeding-vision`) | Đã thiết lập biến môi trường cấu hình động trên container AI – Tinh chỉnh trên tập dữ liệu bể RAS và bể ươm ở **Sprint 5 – Sprint 7 (Tuần 5–7)**. |
| **CAL-003** | Độ dài cửa sổ thời gian tĩnh sau khi tắt máy bơm nước (`PUMP_QUIET` stabilization delay) trước khi đánh giá camera mặt nước. | `M2` (Nhúng) & `M6` (QA) | Đã đặt mặc định cơ sở `120 giây` trong cấu hình ao – Xác nhận thực nghiệm độ lặng mặt nước ở **Sprint 7 (Tuần 7)**. |
