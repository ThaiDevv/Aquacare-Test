# Đặc Tả Yêu Cầu Phần Mềm (Software Requirements Specification - SRS)

## Thông Tin Tài Liệu

| Trường thông tin | Giá trị |
|------------------|---------|
| **Tên dự án (Tiếng Việt)** | AquaCare – Nền tảng IoT và Thị giác máy tính có thể cấu hình hỗ trợ giám sát, cho ăn thích ứng và quản lý thiết bị trong nuôi trồng thủy sản |
| **Tên dự án (Tiếng Anh)** | AquaCare – A Configurable IoT and Computer Vision Platform for Aquaculture Monitoring, Adaptive Feeding, and Device Management |
| **Mã tài liệu** | AQUACARE-OOSD-SRS-2026 |
| **Phiên bản tài liệu** | 1.6 |
| **Ngày ban hành** | 25/12/2026 |
| **Nhóm tác giả** | Nhóm Phát triển Dự án AquaCare (6 thành viên `M1` – `M6`, danh sách họ tên và MSSV tại [README](../README.md#7-thành-viên-nhóm)) |
| **Chuẩn áp dụng** | IEEE Std 830-1998 & Tiêu chuẩn Kiến trúc Microservices (DDD Bounded Contexts, Database-per-Service, Event-Driven) |
| **Trạng thái** | Bản v1.6 bổ sung cấu hình vùng ăn và ngưỡng thị giác riêng cho từng ao |

## Lịch Sử Sửa Đổi

| Phiên bản | Ngày | Tác giả | Mô tả thay đổi |
|-----------|------|---------|----------------|
| 1.0 – 1.2 | 12/12/2026 | Nhóm Dự án AquaCare | Các bản nháp nội bộ soạn trong cùng ngày, gộp lại thành một dòng: khởi tạo SRS theo IEEE 830 từ Đề cương (Mục 3.1 & 3.2), chuyển sang kiến trúc **Microservices** (API Gateway, Event Bus, 7 dịch vụ *Schema-per-Service*, Saga/Outbox, Circuit Breaker, OpenTelemetry) và lộ trình **8 Sprint × 1 tuần**. |
| 1.3 | 13/12/2026 | Trần Văn Thái (rà soát) | Vá khóa an toàn cho ăn: mọi lệnh FEEDER (tay, hẹn giờ) qua bảng chân trị và trừ hạn mức, thêm `FR-FEED-006` (cho ăn khẩn cấp có xác nhận và nhật ký) và `FR-DEV-004` (khóa an toàn cục bộ trên STM32); lệnh xả chỉ đi qua `svc-iot-device`. Supabase chỉ còn là PostgreSQL được host sẵn (bỏ Supabase Auth/Realtime/RLS phía client). Chốt công nghệ: Spring Boot, FastAPI, RabbitMQ, Kong, Mosquitto. Bảng chân trị dùng **4 hồ sơ an toàn** theo cảm biến được lắp (mặt nạ minterm khác nhau, thêm `CON-ARCH-002`). Giao việc so ngưỡng cho `svc-iot-device`. Viết lại các chỉ tiêu không đo được, thêm ca kiểm thử riêng cho từng NFR, sơ đồ lớp theo từng service, use case UML và activity diagram. |
| 1.4 | 19/12/2026 | Nhóm Dự án AquaCare | Điều chỉnh dải đo TDS của nguyên mẫu theo TDS Meter V1.0 và đồng bộ HW-002 với OOP-10. |
| 1.5 | 25/12/2026 | Nhóm Dự án AquaCare | Đổi giả định từ thức ăn viên nổi sang **viên chìm** (`A-003`), camera vẫn nhìn thẳng đứng từ trên xuống. Thức ăn dư được đếm ở đáy vùng ăn thay vì trên mặt nước (`FR-FEED-003`, `FR-FEED-004`, `CAL-002`). Thêm `CAL-005`, lý do kết thúc `CAMERA_ERROR` và trường `residual_pellets` của phiên cho ăn. |
| 1.6 | 25/12/2026 | Nhóm Dự án AquaCare | Mở rộng `FR-FEED-001`: người nuôi khoanh vùng ăn trên hình camera, chỉnh ngưỡng thị giác riêng cho từng ao và phải chạy thử đạt mới bật được chế độ cho ăn thích ứng. Thêm `TC-FEED-15` đến `TC-FEED-17`, cập nhật `UI-006`, `FR-FEED-003`, `FR-OPS-002`, `CAL-002`, `CAL-005`. |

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
- **BO-02 – Triệt tiêu cảnh báo giả từ cổng trống:** Kênh cảm biến đã `Disable` không phát sinh cảnh báo nào (đo bằng `TC-POND-06`: rút đầu dò, để kênh ở trạng thái `Disable` 1 giờ, đếm số cảnh báo phải bằng `0`), nhờ cơ chế `Disable` phần cứng độc lập với cơ chế `Hide` giao diện.
- **BO-03 – Tự động hóa cho ăn chính xác và an toàn sinh học:** Đảm bảo 100% các lần xả tự động (chu trình thích ứng, hẹn giờ) và lệnh xả thủ công thông thường đi qua bảng chân trị an toàn và được trừ vào hạn mức ngày; ngoại lệ duy nhất là lệnh **Cho ăn khẩn cấp** (`FR-FEED-006`), bắt buộc xác nhận hai bước và ghi nhật ký kiểm toán. Đồng thời giảm thiểu thức ăn dư chìm đáy nhờ mồi thử vi lượng và ngắt sớm khi cá no.
- **BO-04 – Đảm bảo tính liên tục dữ liệu và bảo trì không chạm:** Không mất bản ghi đo đạc nào khi đứt WiFi trong phạm vi dung lượng bộ đệm Flash (thiết kế `72 giờ`) và hỗ trợ nâng cấp firmware OTA từ xa với cơ chế tự động quay lui (rollback) khi gặp lỗi.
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
| **REF-003** | Tài liệu Phân tích Yêu cầu Hệ thống AquaCare ([requirements-analysis.md](./requirements-analysis.md)) | 1.3 | Nhóm Dự án AquaCare, 13/12/2026 |
| **REF-004** | Cấu trúc Phân rã Công việc 8 Sprint × 1 Tuần ([WBS.md](./WBS.md)) | 1.2 | Nhóm Dự án AquaCare (6 thành viên), 13/12/2026 |
| **REF-005** | Ma trận Phân công Trách nhiệm RACI ([RACI-matrix.md](./RACI-matrix.md)) | 1.2 | Nhóm Dự án AquaCare (6 thành viên), 13/12/2026 |
| **REF-006** | Đặc tả Giao thức MQTT v3.1.1 / v5.0 OASIS Standard & OpenAPI 3.1 / AsyncAPI 2.6 Specification (hợp đồng của dự án đặt tại thư mục [`contracts/`](../contracts)) | Current | OASIS & Linux Foundation |
| **REF-007** | Tài liệu PostgreSQL 15 (Schema, Role & `GRANT`, `pgvector`) và Supabase (chỉ dùng phần PostgreSQL được host sẵn) | Current | PostgreSQL & Supabase Docs |
| **REF-008** | Hướng dẫn Tiêu chuẩn Khả năng Tiếp cận Nội dung Web (WCAG) & Chuẩn OpenTelemetry | 2.1 AA / v1.x | W3C & CNCF |
| **REF-009** | Quy trình làm việc với hai repo OOSD và Kiểm chứng phần mềm ([workflow.md](./workflow.md)) | 1.0 | Nhóm Dự án AquaCare, 13/12/2026 |

## 1.5 Tổng Quan Tài Liệu (Overview)

Tài liệu SRS này được tổ chức thành 3 chương chính và 4 phụ lục theo đúng cấu trúc chuẩn IEEE 830:
- **Chương 1 – Giới thiệu:** Xác định mục đích, phạm vi, mục tiêu định lượng, thuật ngữ viết tắt và tài liệu tham chiếu.
- **Chương 2 – Mô tả tổng quan:** Trình bày bức tranh toàn cảnh về ngữ cảnh hệ thống, các giao diện phần cứng/phần mềm/truyền thông, tóm tắt chức năng, đặc điểm của 6 nhóm người dùng, ràng buộc, giả định và phụ thuộc.
- **Chương 3 – Yêu cầu chi tiết:** Đặc tả tường minh toàn bộ yêu cầu giao diện bên ngoài (`UI`, `HW`, `SW`, `COM`), yêu cầu chức năng (`FR`) có tiêu chí nghiệm thu đo lường được, yêu cầu phi chức năng (`NFR`), ràng buộc thiết kế (`CON`) và các yêu cầu cơ sở dữ liệu/pháp lý.
- **Các Phụ lục (A, B, C, D):** Bao gồm bảng thuật ngữ mở rộng, bộ mô hình phân tích & thiết kế hướng đối tượng OOSD (DFD, ERD, State Machine, Use Case UML, Activity, sơ đồ lớp theo từng service, Sequence; phần lớn vẽ bằng Mermaid, use case và activity vẽ bằng PlantUML tại [`docs/diagrams/`](./diagrams)), Ma trận Truy vết Yêu cầu (RTM) và quy trình quản lý thay đổi.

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
        APIGW["api-gateway: Kong<br/>(JWT Verify, Routing, Rate Limit, WebSocket Proxy)"]
        EventBus["event-bus: RabbitMQ<br/>(Async Events, Outbox & Saga)"]
        MQTTBroker["mqtt-broker: Mosquitto<br/>(TLS Port 8883)"]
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
| **SYS-INT-005** | Giao tiếp Bất đồng bộ Liên Dịch vụ (`event-bus`) | Truyền phát sự kiện miền (*Outbox & Choreography Saga*) giữa `svc-pond-config`, `svc-iot-device`, `svc-feeding-vision`, `svc-ai-rag`, `svc-commerce-ops` và `svc-notification`. | RabbitMQ 3.13 (AMQP 0-9-1, topic exchange) |
| **SYS-INT-006** | `svc-notification` & `svc-ai-rag` <-> Dịch vụ Ngoài | Gửi cảnh báo đa kênh (Web Push, SMTP, Messaging) và gọi API mô hình ngôn ngữ/embedding phục vụ trợ lý RAG. | HTTPS Webhook / SMTP |

### 2.1.3 Giao Diện Người Dùng (User Interfaces)

Ứng dụng Web AquaCare được phát triển dưới dạng Single Page Application (SPA) đáp ứng đa thiết bị (Responsive Web Design):
- **Độ phân giải màn hình hỗ trợ:** Tối ưu đầy đủ cho màn hình máy tính để bàn (`1280x720` đến `2560x1440`) và thiết bị di động/máy tính bảng ngoài hiện trường (`360x640` đến `1024x1366`).
- **Trình duyệt hỗ trợ:** Các phiên bản hiện hành (2 phiên bản chính gần nhất) của Google Chrome, Microsoft Edge, Mozilla Firefox và Apple Safari (macOS/iOS).
- **Tiêu chuẩn khả năng tiếp cận & trải nghiệm:** Tuân thủ nguyên tắc WCAG 2.1 Mức AA về độ tương phản màu sắc cho môi trường ánh sáng chói ngoài ao, kích thước vùng chạm tối thiểu `44x44 px` trên di động, hiển thị rõ ràng trạng thái phần cứng mà không yêu cầu người dùng có kiến thức lập trình.

### 2.1.4 Giao Diện Phần Cứng (Hardware Interfaces)

- **Kiến trúc vi điều khiển kép (Dual-MCU Standardized PCB):**
  - **STM32:** Đảm nhiệm lấy mẫu ADC chính xác cho các kênh cảm biến đang bật, thực thi khóa an toàn cục bộ cho máy cho ăn (đặc tả tại `FR-DEV-004`) và xuất tín hiệu điều khiển đóng/cắt rơ-le cách ly quang.
  - **ESP32:** Đảm nhiệm kết nối WiFi 2.4 GHz, duy trì phiên MQTT/TLS, lưu trữ hệ thống tệp bộ đệm Flash không bay hơi và quản lý quy trình tải/nạp OTA.
- **4 cổng cảm biến chuyên dụng (Polarized Sensor Ports):** (1) Cổng cảm biến pH, (2) Cổng cảm biến độ dẫn điện TDS, (3) Cổng cảm biến nhiệt độ nước chống thấm, (4) Cổng cảm biến mực nước. Tất cả sử dụng đầu cắm phân cực chống cắm ngược và chống ngắn mạch.
- **3 cổng rơ-le điều khiển tải (Polarized Relay Outputs):** Điều khiển đóng/cắt (1) Máy bơm nước, (2) Máy sục khí/quạt nước, (3) Động cơ máy cho ăn tự động.
- **Camera giám sát & máy quét mã vạch:** Camera IP ngoài trời (chuẩn chống nước IP66 trở lên) lắp thẳng đứng phía trên vùng cho ăn; cổng nhân viên kho hỗ trợ đầu đọc mã vạch USB HID hoặc quét mã qua camera thiết bị di động.

### 2.1.5 Giao Diện Phần Mềm (Software Interfaces)

| Mã giao diện | Thành phần phần mềm | Phiên bản khuyến nghị | Mục đích tích hợp trong Kiến trúc Microservices |
|--------------|---------------------|-----------------------|------------------------------------------------|
| **SW-ENV-001** | React & TypeScript | React 18+, TS 5+ | Xây dựng ứng dụng SPA kiểu mạnh giao tiếp thống nhất qua `api-gateway` cho cả 6 cổng vai trò. |
| **SW-ENV-002** | API Gateway & Docker Runtime | Docker 24+ & Docker Compose, **Kong Gateway 3.x** (DB-less, khai báo bằng `kong.yml`) | Đóng gói độc lập 7 container microservices; Kong định tuyến tập trung, kiểm chữ ký JWT (plugin `jwt`), Rate Limiting, proxy WebSocket và Healthcheck. |
| **SW-ENV-003** | PostgreSQL 15 được host trên Supabase (Multi-Schema) | PostgreSQL 15+, `pgvector` | Chỉ dùng Supabase như một máy chủ PostgreSQL được host sẵn. Mỗi microservice có một schema và một DB role riêng, role chỉ được `GRANT` trên schema của mình. **Không dùng** Supabase Auth, Supabase Realtime và RLS phía client: xác thực do `svc-identity` đảm nhận, đẩy dữ liệu thời gian thực do `svc-iot-device` đảm nhận qua `api-gateway`. |
| **SW-ENV-004** | MQTT Broker & Domain Event Bus | **Eclipse Mosquitto 2.x** (MQTT) + **RabbitMQ 3.13** (event bus) | Mosquitto điều phối thông điệp IoT độ trễ `< 1s` với ACL theo MAC; RabbitMQ (topic exchange `aquacare.events`, hàng đợi DLQ riêng cho từng consumer) làm trục sự kiện bất đồng bộ (*Outbox / Saga*). |
| **SW-ENV-005** | Media Gateway (MediaMTX / WebRTC) | WebRTC / LL-HLS | Chuyển tiếp luồng camera IP sang trình duyệt độ trễ `<= 2s` và cấp luồng ảnh cho `svc-feeding-vision`. |
| **SW-ENV-006** | Microservices AI (`svc-feeding-vision`, `svc-ai-rag`) | Python 3.11+, **FastAPI**, PyTorch/ONNX | Container dịch vụ độc lập thực thi nhận diện cá/hạt cám, dự báo chuỗi thời gian ML và pipeline RAG. |
| **SW-ENV-007** | Toolchain Nhúng STM32 & ESP-IDF | C11 / C++17 | Phát triển firmware thời gian thực, mặt nạ ADC động, khóa an toàn cục bộ, bộ đệm Flash và Dual-bank OTA bootloader. |
| **SW-ENV-008** | 5 Microservices nghiệp vụ (`svc-identity`, `svc-pond-config`, `svc-iot-device`, `svc-commerce-ops`, `svc-notification`) | Java 21 LTS, **Spring Boot 3.x**, Maven | Spring Web (REST), Spring Security + OAuth2 Resource Server (kiểm JWT RS256, `role`), Spring Data JPA + Flyway (mỗi service tự quản migration của schema mình), Spring AMQP (RabbitMQ), Eclipse Paho qua Spring Integration MQTT (chỉ `svc-iot-device`), Spring WebSocket (kênh live của `svc-iot-device`), Spring Boot Actuator (`/health/live`, `/health/ready`) và Micrometer Tracing (OpenTelemetry). Interface Java và client TypeScript cho frontend đều sinh từ `contracts/openapi.yaml` bằng `openapi-generator`. Mỗi container giới hạn heap `-Xmx256m` để 5 JVM chạy chung một máy demo. |

### 2.1.6 Giao Diện Truyền Thông (Communications Interfaces)

- **Giao thức mạng:** MQTT over TLS (telemetry, heartbeat, lệnh rơ-le, lệnh `Disable`/`Enable` kênh ADC), HTTPS RESTful API qua `api-gateway` (giao tiếp Bắc – Nam giữa Web và hệ thống), Internal REST có Circuit Breaker & RabbitMQ Event Bus (giao tiếp Đông – Tây giữa 7 microservices), WebSocket Secure `WSS` do `api-gateway` proxy tới `svc-iot-device` (đồng bộ số liệu và trạng thái dashboard tức thời), RTSP/WebRTC (luồng video trực tiếp), UART/SPI có kiểm tra CRC (nội bộ STM32 <-> ESP32).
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
| **F-005** | Cho ăn thích ứng 4 giai đoạn qua Thị giác & Cổng bảng chân trị | Kiểm tra khóa an toàn tổng hợp từ bảng chân trị Decoder + OR gate, đánh giá độ đói qua camera thẳng đứng, thử mồi vi lượng *micro-bait* và xả xung ngắt sớm khi cá no; kèm nút **Cho ăn khẩn cấp** tách riêng, có xác nhận và ghi nhật ký. |
| **F-006** | Phát trực tuyến Camera giám sát ao độ trễ thấp | Truyền hình ảnh trực tiếp từ camera IP ngoài ao lên trình duyệt web thông qua Media Gateway. |
| **F-007** | Điều khiển thiết bị tự động & Đồng bộ ngoại tuyến | Điều khiển 3 rơ-le (bơm, sục khí, máy cho ăn) thủ công hoặc theo lịch hẹn giờ (riêng máy cho ăn luôn đi qua cổng an toàn và hạn mức, cả trên cloud lẫn trên STM32); giám sát heartbeat và lưu đệm Flash khi rớt WiFi. |
| **F-008** | Quản lý và Cập nhật Firmware OTA an toàn | Cho phép Admin phát hành gói firmware và người dùng kích hoạt cập nhật từ xa kèm cơ chế kiểm tra toàn vẹn & tự động rollback. |
| **F-009** | Cửa hàng thiết bị trực tuyến & Yêu cầu bảo hành | Hỗ trợ khách hàng xem gói phần cứng, đặt mua trực tuyến, theo dõi đơn hàng và tạo phiếu yêu cầu bảo trì/bảo hành. |
| **F-010** | Hệ thống Cổng quản trị & 4 Cổng nghiệp vụ nhân sự | Giao diện chuyên biệt cho Admin, Nhân viên kho (quét mã vạch), Kỹ thuật viên giao lắp, Kỹ thuật viên bảo trì và Nhân viên CSKH. |

### Sơ Đồ Tổng Quan Chức Năng Theo Tác Nhân (High-Level Use Case Summary)

> Đây là sơ đồ tóm tắt dạng lưu đồ để đọc nhanh, **không** phải sơ đồ use case UML. Sơ đồ use case UML đầy đủ nằm ở Phụ lục B.4.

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
- **Ngăn xếp công nghệ bắt buộc (chốt ở v1.3):** Frontend **React + TypeScript**; 5 microservice nghiệp vụ **Spring Boot (Java 21)**; 2 microservice AI (`svc-feeding-vision`, `svc-ai-rag`) **FastAPI (Python)** chạy trên máy chủ chuyên dụng thay vì trên vi điều khiển; `api-gateway` là **Kong**; `event-bus` là **RabbitMQ**; `mqtt-broker` là **Mosquitto**; cơ sở dữ liệu là **PostgreSQL 15** (host trên Supabase, kèm `pgvector`); firmware nhúng **C/C++** giao tiếp qua **MQTT**.
- **Kiến trúc tổng hợp logic an toàn:** Cổng khóa liên động an toàn trước khi cho ăn bắt buộc phải được tổng hợp và kiểm chứng tự động từ bảng chân trị vét cạn dựa trên kiến trúc **Bộ giải mã và Cổng HOẶC (Decoder and OR-gate architecture)**, không được viết chuỗi rẽ nhánh thủ công thiếu kiểm chứng.

### 2.4.3 Ràng Buộc Kinh Doanh, Nhân Sự & Tiến Độ (Business & Resource Constraints)
- **Thời gian thực hiện & Chu kỳ Sprint 1 tuần:** Toàn bộ hệ thống phần cứng, firmware, cụm 7 microservices, nền tảng web, mô hình AI, kiểm thử trên 2 kịch bản ao thực nghiệm và hồ sơ nghiên cứu khoa học phải hoàn thành trọn vẹn trong **8 tuần**, tổ chức thành **8 Sprint Agile Scrum liên tiếp (mỗi Sprint kéo dài đúng 1 tuần)** bởi đội ngũ **6 thành viên (`M1` – `M6`)** với tổng quỹ nỗ lực 1.200 giờ công (khoảng `25 giờ/tuần/người`).
- **Điều chỉnh so với Đề cương:** Đề cương đã nộp (REF-002) chia 7 gói công việc, mỗi gói 2 tuần (tổng 14 tuần). Thời lượng thực tế của học phần là **8 tuần**, nên lộ trình được nén thành 8 Sprint × 1 tuần; phạm vi tính năng giữ nguyên, phần ưu tiên `Should`/`Could` (FR-MON-003, FR-MON-004, FR-DEV-003, FR-OPS-004, NFR-PERF-003) là phần được cắt giảm trước nếu tiến độ trễ (xem `WBS.md` Mục 7).
- **Phạm vi bàn giao thực nghiệm:** Hệ thống phải chứng minh khả năng vận hành đồng thời tối thiểu **02 kịch bản ao mẫu khác nhau** (01 hệ thống tuần hoàn RAS và 01 bể ươm giống phụ trợ có cấu hình cảm biến và lịch cho ăn khác nhau) trên cùng một nền tảng Web duy nhất.

## 2.5 Giả Định và Phụ Thuộc (Assumptions and Dependencies)

### Các Giả Định (Assumptions)

| Mã giả định | Nội dung giả định | Tác động nếu giả định không đúng |
|-------------|-------------------|----------------------------------|
| **A-001** | Khu vực lắp đặt tại trại nuôi có nguồn điện lưới/dự phòng ổn định cho bo mạch, máy bơm, sục khí, máy cho ăn và có phủ sóng WiFi 2.4 GHz (dù có thể gián đoạn tạm thời). | Nếu mất điện hoàn toàn và không có UPS, các cơ cấu chấp hành và camera sẽ ngừng hoạt động (hệ thống đám mây chỉ phát hiện được trạng thái mất heartbeat). |
| **A-002** | Camera giám sát vùng cho ăn được lắp đặt cố định theo phương thẳng đứng từ trên xuống, có đủ ánh sáng tự nhiên hoặc đèn chiếu sáng ban ngày trong khung giờ cho ăn. | Nếu góc lắp quá nghiêng hoặc thiếu sáng nghiêm trọng, độ chính xác phát hiện mật độ đàn cá và hạt mồi thử vi lượng sẽ suy giảm. |
| **A-003** | Thức ăn dùng cho chu trình thích ứng là **viên chìm** (sinking pellets), rơi trong một vùng ăn cố định. Nước đủ trong để camera nhìn thấy đáy vùng ăn; đáy trơn và khác màu viên thức ăn. | Nếu nước đục hoặc đáy có sỏi, phân cá, cặn dễ nhầm với viên thức ăn, số viên dư đếm được sẽ sai. Khi không nhìn thấy đáy vùng ăn thì không chạy chu trình thích ứng; người nuôi dùng lệnh tay hoặc lịch hẹn giờ. |
| **A-004** | Các đầu dò cảm biến hóa lý (đặc biệt là đầu dò điện cực pH và TDS) được hiệu chuẩn định kỳ theo quy trình hướng dẫn SOP đi kèm sản phẩm. | Sai số trôi điện cực vật lý theo thời gian có thể làm lệch giá trị đo thực tế dù mạch ADC và phần mềm hoạt động chính xác. |

### Các Phụ Thuộc (Dependencies)

| Mã phụ thuộc | Thành phần phụ thuộc | Loại phụ thuộc | Tác động tới hệ thống |
|--------------|----------------------|----------------|-----------------------|
| **D-001** | PostgreSQL 15 + `pgvector` được host trên Supabase | Hạ tầng Đám mây bên thứ ba | Ảnh hưởng trực tiếp đến lưu trữ dữ liệu của cả 7 service và truy vấn tri thức RAG. Vì chỉ dùng phần PostgreSQL chuẩn, có thể chuyển sang container `postgres:15` + `pgvector` tự host mà không sửa mã nghiệp vụ. |
| **D-002** | Hạ tầng Media Gateway & Máy chủ GPU/CPU Suy luận AI | Hạ tầng Máy chủ chuyên dụng | Quyết định độ trễ phát video trực tiếp và tốc độ phản hồi của thuật toán cho ăn thích ứng bằng thị giác máy tính. |
| **D-003** | Dịch vụ LLM / Embedding API và Cổng gửi Email/Messaging | Dịch vụ API bên ngoài | Cần thiết để sinh câu trả lời ngôn ngữ tự nhiên cho chatbot RAG và chuyển phát cảnh báo ngoài trình duyệt (Email/Tin nhắn). |
| **D-004** | Nguồn cung linh kiện phần cứng (STM32, ESP32, cảm biến nước, đầu cắm phân cực, Camera IP) | Phần cứng vật lý | Phải đặt mua ngay trong **Sprint 1** (`WBS 1.5`, gồm cả bể kính, cá thí nghiệm và camera) và hoàn tất gia công, lắp ráp ở Gói công việc 2–3 (**Sprint 2 – Sprint 4 / Tuần 2–4**) để kịp thu dữ liệu CV từ Tuần 2, thử nghiệm cho ăn thích ứng và kiểm chứng 2 kịch bản ao ở Sprint 5–8. |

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
| **UI-006** | Màn hình Cho ăn Thích ứng & Xem Video Trực tiếp | Khung phát video trực tiếp độ trễ thấp tích hợp lớp phủ (overlay) trạng thái vùng cho ăn, công cụ khoanh vùng ăn và chạy thử nhận diện (`FR-FEED-001`), bảng cấu hình hạn mức/khung giờ/thời gian nghỉ, nhãn **hồ sơ an toàn hiện hành** (`FULL`/`NO_TEMP`/`NO_PH`/`NO_TEMP_NO_PH`) kèm danh sách điều kiện đang được kiểm, thanh tiến trình 4 bước cho ăn thích ứng và nút **Cho ăn khẩn cấp** màu đỏ đặt tách biệt, mở hộp xác nhận hai bước (`FR-FEED-006`). |
| **UI-007** | Bảng Điều khiển Thiết bị, Hẹn giờ & Cập nhật OTA | Công tắc bật/tắt thủ công có phản hồi trạng thái chạy thực tế cho bơm, sục khí, máy cho ăn (riêng máy cho ăn chỉ có nút "Xả 1 xung" và hiển thị lý do khi bị cổng an toàn chặn); trình lập lịch hẹn giờ và nút kích hoạt nâng cấp firmware OTA kèm thanh tiến độ. |
| **UI-008** | Cửa sổ Trợ lý Kỹ thuật RAG Chatbot | Khung hội thoại trực tuyến hiển thị ngữ cảnh thông số hiện tại của ao đang chọn, trả lời tư vấn xử lý sự cố kèm trích dẫn quy trình SOP. |
| **UI-009** | Cửa hàng Thiết bị Trực tuyến & Trung tâm Bảo hành | Trang danh mục gói phần cứng AquaCare, giỏ hàng, đặt mua trực tuyến, theo dõi tiến độ giao lắp và biểu mẫu gửi phiếu yêu cầu bảo trì/bảo hành. |
| **UI-010** | Cổng Nhân viên Kho (Warehouse Portal) | Giao diện danh sách đơn chờ đóng gói tích hợp ô nhận tín hiệu máy quét mã vạch/camera để đối chiếu và gắn mã serial/MAC thiết bị vào đơn hàng. |
| **UI-011** | Cổng Kỹ thuật viên Giao lắp & Bảo trì (Field & Maintenance Portals) | Giao diện tối ưu di động cho KTV Giao lắp cập nhật nhiệm vụ lắp đặt tại ao và cho KTV Bảo trì ghi nhận chẩn đoán, nhật ký sửa chữa theo phiếu. |
| **UI-012** | Cổng Chăm sóc Khách hàng & Cổng Quản trị viên (Support & Admin Portals) | Giao diện xử lý hội thoại/phiếu hỗ trợ cho CSKH; bảng điều khiển tổng hợp duyệt đơn, quản lý kho serial, phát hành tệp nhị phân OTA, phân công nhân sự và thống kê cho Admin. |

### 3.1.2 Giao Diện Phần Cứng (Hardware Interfaces)

| Mã HW | Giao diện phần cứng | Mô tả kỹ thuật chi tiết |
|-------|---------------------|-------------------------|
| **HW-001** | Giao diện Cảm biến pH | Cổng đo điện áp tương tự trở kháng cao kết nối tới kênh ADC của STM32 thông qua đầu cắm phân cực 3/4 chân chống cắm ngược, dải đo `0.00 – 14.00 pH`. |
| **HW-002** | Giao diện Cảm biến Độ dẫn điện TDS | Cổng đo tín hiệu tương tự từ TDS Meter V1.0 qua đầu cắm phân cực và kênh ADC của STM32. Giá trị TDS có bù nhiệt độ, với dải đo `0–1.000 ppm` cho nguyên mẫu. |
| **HW-003** | Giao diện Cảm biến Nhiệt độ Nước | Cổng giao tiếp kỹ thuật số 1-Wire / Analog chống thấm kết nối STM32 qua đầu cắm phân cực, dải đo `0.0 °C – 60.0 °C`. |
| **HW-004** | Giao diện Cảm biến Mực nước | Cổng đo mực nước (siêu âm chống nước / áp suất / phao tuyến tính) kết nối STM32 qua đầu cắm phân cực, phản ánh chiều cao hoặc phần trăm mực nước ao/bể. |
| **HW-005** | Cụm 3 Ngõ ra Rơ-le Điều khiển | 3 kênh rơ-le cách ly quang trên bo mạch do STM32 điều khiển thông qua đầu nối nguồn phân cực cho **Máy bơm nước**, **Máy sục khí** và **Máy cho ăn tự động**. |
| **HW-006** | Liên kết Nội bộ STM32 <-> ESP32 | Đường truyền nối tiếp tốc độ cao (UART/SPI) truyền khung dữ liệu đo đạc, mặt nạ bật/tắt kênh ADC, trạng thái rơ-le và luồng nạp firmware có mã kiểm tra lỗi CRC16/CRC32. |
| **HW-007** | Bộ nhớ Flash Không bay hơi (Non-volatile Flash) | Vùng nhớ Flash tích hợp trên mô-đun ESP32 dùng lưu cấu hình bền vững, phân vùng OTA kép và bộ đệm vòng lưu bản ghi telemetry khi mất WiFi. |
| **HW-008** | Camera IP Giám sát & Thị giác | Camera IP độ phân giải tối thiểu `1080p @ 15–30 fps`, kết nối mạng LAN/WiFi, cung cấp luồng hình ảnh thẳng đứng vùng cho ăn và góc quan sát ao. |

### 3.1.3 Giao Diện Phần Mềm (Software Interfaces)

| Mã SW | Giao diện phần mềm | Mô tả tích hợp chi tiết trong hệ sinh thái Microservices |
|-------|--------------------|---------------------------------------------------------|
| **SW-001** | Cổng API Gateway (`api-gateway`, Kong) | Cổng định tuyến Bắc – Nam duy nhất cho ứng dụng Web (REST và WebSocket); kiểm tra chữ ký JWT do `svc-identity` cấp, kiểm soát Rate Limit và gắn `X-Correlation-ID`. Gateway chỉ xác thực *ai đang gọi*; việc *được làm gì* do từng service kiểm tra. |
| **SW-002** | PostgreSQL 15 host trên Supabase (7 Isolated Schemas) | Cung cấp 7 schema dữ liệu cô lập tương ứng 7 microservices (`identity_schema`, `pond_config_schema`, `iot_device_schema`, `feeding_vision_schema`, `ai_rag_schema`, `commerce_ops_schema`, `notification_schema`). Mỗi service kết nối bằng một DB role riêng chỉ được `GRANT USAGE, SELECT, INSERT, UPDATE, DELETE` trên schema của mình; không role nào đọc được schema khác. |
| **SW-003** | Trục Sự kiện Miền (`event-bus`, RabbitMQ) & Kênh Đẩy Thời gian thực | RabbitMQ phân phối sự kiện bất đồng bộ theo hợp đồng AsyncAPI giữa các microservices (*Transactional Outbox / Saga*). Việc đẩy cập nhật tức thời lên trình duyệt do `svc-iot-device` thực hiện qua kết nối WebSocket được `api-gateway` proxy (`/ws/v1/ponds/{pondId}/live`). |
| **SW-004** | Kho Tri thức Vector (`pgvector` thuộc `svc-ai-rag`) | Lưu trữ vector embedding của sổ tay vận hành thủy sản (SOPs) độc quyền bên trong `ai_rag_schema` phục vụ truy vấn ngữ nghĩa cho trợ lý RAG. |
| **SW-005** | Dịch vụ Thị giác & Cho ăn (`svc-feeding-vision`) | Nhận luồng khung hình từ Media Gateway, thực thi bảng chân trị Decoder + OR gate, chạy nhận diện cá/viên thức ăn và điều phối xung cho ăn bằng cách phát sự kiện `FeedPulseRequested` cho `svc-iot-device`. Service này **không** kết nối MQTT trực tiếp. |
| **SW-006** | Dịch vụ Dự báo ML & RAG (`svc-ai-rag`) | Tiêu thụ luồng sự kiện telemetry để dự báo xu hướng suy giảm chất lượng nước; gọi API nội bộ sang `svc-iot-device` lấy snapshot số liệu ao tiêm vào hội thoại LLM. |
| **SW-007** | Media Streaming Gateway API | Chuyển đổi luồng RTSP của camera IP sang WebRTC / Low-Latency HLS có xác thực token phiên cấp bởi `api-gateway` / `svc-pond-config`. |

### 3.1.4 Giao Diện Truyền Thông (Communications Interfaces)

| Mã COM | Giao diện truyền thông | Mô tả đặc tả giao thức |
|--------|------------------------|------------------------|
| **COM-001** | Kênh Telemetry & Heartbeat MQTT | Chủ đề phân cấp theo địa chỉ MAC (`aquacare/nodes/{mac}/telemetry`, `aquacare/nodes/{mac}/heartbeat`) kết nối vào `svc-iot-device`, mã hóa TLS, QoS 1 cho mẫu đo. |
| **COM-002** | Kênh Lệnh Điều khiển & Cấu hình MQTT | Chủ đề `aquacare/nodes/{mac}/commands` và `aquacare/nodes/{mac}/ack` với QoS 1 xác nhận hai chiều cho lệnh rơ-le, mặt nạ `Disable` kênh ADC và lệnh OTA. Chỉ `svc-iot-device` có quyền publish vào `commands` (ACL của Mosquitto). Mỗi lệnh mang `command_id` duy nhất để bo mạch bỏ qua lệnh lặp; lệnh máy cho ăn mang thêm `source` (`ADAPTIVE` / `MANUAL` / `TIMER` / `EMERGENCY`) và `pulse_ms`. |
| **COM-003** | Kênh Đồng bộ Dữ liệu Ngoại tuyến MQTT/HTTPS | Truyền lô bản ghi lưu đệm từ Flash (`aquacare/nodes/{mac}/offline-sync`) kèm `recorded_at` và `Idempotency-Key` chống trùng lặp tại `svc-iot-device`. |
| **COM-004** | Giao thức Gateway Bắc – Nam (HTTPS & WSS) | HTTPS (TLS 1.3, chuẩn OpenAPI 3.1) cho mọi yêu cầu từ SPA qua `api-gateway` và `WSS` (`/ws/v1/ponds/{pondId}/live`, JWT gửi trong bản tin đầu tiên) cho kênh cập nhật số liệu và trạng thái trực tuyến do `svc-iot-device` phục vụ. |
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
1. `svc-identity` so mật khẩu với bản băm Argon2id lưu trong `identity_schema`, rồi tự cấp Access Token (JWT ký RS256, hạn 15 phút, chứa `sub` và `role`) và Refresh Token (hạn 7 ngày, lưu băm để có thể thu hồi).
2. Kiểm tra quyền ở ba lớp: (a) `api-gateway` (Kong) kiểm chữ ký và hạn của JWT, từ chối `401` nếu sai; (b) mỗi microservice kiểm `role` của người gọi có được phép gọi API đó không (`403` nếu không); (c) mỗi microservice kiểm quyền sở hữu tài nguyên, ví dụ `svc-pond-config` chỉ trả ao có `owner_user_id = sub`. Giao diện React chỉ ẩn/hiện menu cho tiện, không phải lớp bảo mật.
3. Ghi nhận nhật ký kiểm toán (audit log) đối với các thao tác nhạy cảm (phát hành OTA, thay đổi phân quyền, gắn kết mã MAC, cho ăn khẩn cấp).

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
2. Lưu trữ bền vững cấu hình bố cục JSON của từng hồ sơ ao vào `pond_config_schema` (do `svc-pond-config` sở hữu) gắn với tài khoản người dùng.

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
1. **Nếu là thao tác `Hide` / `Show`:** `svc-pond-config` chỉ cập nhật cờ `is_hidden`; tuyệt đối không phát sự kiện đổi mặt nạ ADC; luồng thu nhận dữ liệu và bộ so ngưỡng cảnh báo tại `svc-iot-device` vẫn giữ nguyên hoạt động.
2. **Nếu là thao tác `Disable` / `Enable`:**
   - `svc-pond-config` cập nhật `is_sampling_enabled` và phát sự kiện `SensorMaskChanged` qua Outbox.
   - `svc-iot-device` nhận sự kiện, ngừng so ngưỡng cho kênh đó và gửi lệnh `SET_MASK` qua MQTT QoS 1 tới ESP32.
   - ESP32 chuyển lệnh qua UART/SPI xuống STM32 để cập nhật thanh ghi mặt nạ lấy mẫu (ADC channel sampling mask), dừng đọc kênh bị `Disable` và phản hồi bản tin xác nhận (`ACK`) lên Cloud.

**Đầu ra (Outputs):**
- Trạng thái hiển thị thẻ và trạng thái lấy mẫu phần cứng (`Đang đo` / `Đang ẩn thẻ - vẫn đo ngầm` / `Đã tắt lấy mẫu phần cứng`) được phản ánh rõ ràng trên giao diện cấu hình ao.

**Xử lý lỗi (Error Handling):**
- Bo mạch đang ngoại tuyến khi người dùng bấm `Disable`: Hệ thống chuyển kênh sang trạng thái `Chờ đồng bộ lệnh (Pending Sync)`, tạm tắt cảnh báo giả trên Cloud ngay lập tức và tự động đẩy lệnh xuống bo mạch ngay khi thiết bị kết nối lại.
- Người dùng `Disable` kênh `TEMP` hoặc `PH` (hai kênh tham gia bảng chân trị cho ăn): Hệ thống hiển thị hộp thoại nêu rõ "Cổng an toàn cho ăn sẽ chuyển sang hồ sơ `NO_TEMP`/`NO_PH` và **không còn kiểm tra** nhiệt độ/pH trước khi xả". Chỉ khi người dùng xác nhận, kênh mới bị `Disable` và `svc-feeding-vision` tính lại mặt nạ minterm (`FR-FEED-002`); thao tác này được ghi nhật ký kiểm toán (`SAFETY_PROFILE_CHANGED`). Nếu hủy, kênh giữ nguyên trạng thái.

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
2. `svc-pond-config` lưu cấu hình ngưỡng riêng biệt cho từng `pond_id` (đây là nơi **sở hữu** cấu hình ngưỡng) và phát sự kiện `ThresholdUpdated`. `svc-iot-device` (nơi **so** ngưỡng) và `svc-feeding-vision` (nơi dùng ngưỡng nhiệt độ/pH cho bảng chân trị) cập nhật bản sao cục bộ của mình từ sự kiện này.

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
- Bản ghi dữ liệu cảm biến do `svc-iot-device` nhận từ MQTT Broker và lưu vào `iot_device_schema`, cùng bộ lọc khoảng thời gian xem lịch sử của người dùng (1 giờ, 24 giờ, 7 ngày, 30 ngày hoặc khoảng tùy chọn).

**Xử lý (Processing):**
1. `svc-iot-device` đẩy bản ghi mới nhất qua kết nối WebSocket `/ws/v1/ponds/{pondId}/live` (được `api-gateway` proxy, kiểm JWT và quyền sở hữu ao khi mở kết nối) lên các thẻ cảm biến đang hiển thị trên trình duyệt.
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
- Ba loại sự kiện trên `event-bus`: `ThresholdBreached` và `DeviceOffline` do `svc-iot-device` phát, `WaterTrendWarning` do `svc-ai-rag` phát; cùng cấu hình kênh nhận thông báo của chủ ao.

**Phân công trách nhiệm (một chủ duy nhất cho mỗi việc):**
- `svc-pond-config` **lưu** ngưỡng `[min, max]` và độ trễ chống dao động.
- `svc-iot-device` **so** giá trị đo của các kênh đang `Enabled` với ngưỡng (kể cả kênh đang `Hide`), áp dụng độ trễ chống dao động, rồi phát `ThresholdBreached` khi vượt và `ThresholdRecovered` khi trở lại bình thường.
- `svc-notification` **chỉ gửi tin**, không tự so ngưỡng.

**Xử lý (Processing) tại `svc-notification`:**
1. Tiếp nhận sự kiện cảnh báo (xử lý lũy đẳng theo `event_id`).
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
- Bản ghi telemetry mới nhất, danh sách kênh đang bật/tắt, trạng thái các rơ-le của ao đó và kho vector SOP trong `ai_rag_schema` (`pgvector`).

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
- [ ] Trong bộ 20 câu hỏi kiểm thử khi đã chọn ao, log prompt của cả 20 phiên đều chứa đúng giá trị cảm biến mới nhất của ao đó mà người dùng không cần gõ tay lại số liệu.
- [ ] Câu trả lời hiển thị kèm trích dẫn tài liệu hướng dẫn chuẩn (SOP/Reference Manual) từ cơ sở dữ liệu vector.

---

### 3.2.4 Phân Hệ Cho Ăn Thích Ứng Bằng Thị Giác Máy Tính & Giám Sát Video Trực Tiếp

#### FR-FEED-001: Cấu Hình Hạn Mức Thức Ăn Ngày, Khung Giờ, Thời Gian Nghỉ Bắt Buộc và Vùng Ăn

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-FEED-001 |
| **Mô tả** | Hệ thống phải cho phép người nuôi cấu hình tổng hạn mức thức ăn tối đa trong ngày, các khung giờ được phép cho ăn, lượng thức ăn mỗi xung/bữa và khoảng thời gian nghỉ bắt buộc (compulsory cooldown interval) giữa hai lần cho ăn liên tiếp cho từng ao nuôi. Với ao có camera, người nuôi khoanh được vùng ăn trên hình camera, chỉnh được ngưỡng thị giác và phải chạy thử nhận diện đạt trước khi bật chế độ cho ăn thích ứng. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c (Adaptive feeding configuration) – Liên kết BO-03 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Hạn mức ngày $Q_{\text{daily\_max}}$ (gam hoặc tổng thời gian/số xung xả đã hiệu chuẩn), danh sách khung giờ cho ăn `[start_time, end_time]`, thời gian nghỉ tối thiểu giữa hai bữa $T_{\text{cooldown}}$ (phút) và cấu hình thời lượng xung mồi thử / xung xả chính.
- Vùng ăn: một khung chữ nhật `{x, y, width, height}` trên hình camera, lưu theo tỷ lệ `0..1` của khung hình để không phụ thuộc độ phân giải.
- Ngưỡng thị giác của ao: ngưỡng bắt đầu và ngưỡng duy trì mật độ tụ đàn, số viên còn lại tối đa sau mồi thử, số viên dư để ngắt sớm, thời gian chờ sau mồi thử và sau mỗi xung. Giá trị mặc định lấy từ `CAL-002`, `CAL-005`.

**Xử lý (Processing):**
1. Kiểm tra tính hợp lệ của các khung giờ (không chồng chéo mâu thuẫn, giá trị hạn mức và thời gian nghỉ lớn hơn 0).
2. Lưu cấu hình cho ao nuôi và đồng bộ các tham số hạn mức/khóa thời gian với bộ điều phối cho ăn thích ứng.
3. **Khoanh vùng ăn:** Hiển thị ảnh chụp mới nhất từ camera để người nuôi kéo khung chữ nhật quanh chỗ thức ăn rơi. Khung phải có kích thước lớn hơn 0 và nằm trọn trong hình.
4. **Chạy thử nhận diện:** Người nuôi xả một xung bằng lệnh tay `MANUAL`. Lệnh này vẫn qua bảng chân trị và trừ hạn mức như bình thường (`FR-DEV-001`). Hết thời gian chờ, hệ thống hiển thị ảnh có khung nhận diện, số cá và số viên thức ăn đếm được trong vùng ăn để người nuôi so với thực tế rồi xác nhận *Đạt* hoặc *Không đạt*.
5. **Bật chế độ thích ứng:** Chỉ cho bật khi ao đã có vùng ăn và lần chạy thử gần nhất của vùng ăn đó được xác nhận *Đạt*. Đổi vùng ăn thì xóa kết quả chạy thử và tự tắt chế độ thích ứng; lệnh tay và lịch hẹn giờ không bị ảnh hưởng. Khi camera bị dời hoặc thay, giao diện nhắc người nuôi khoanh lại và chạy thử lại.

**Đầu ra (Outputs):**
- Lịch và hạn mức cho ăn có hiệu lực, hiển thị lượng thức ăn đã dùng trong ngày ($Q_{\text{used}} / Q_{\text{daily\_max}}$) và thời gian đếm ngược tới lần cho ăn hợp lệ tiếp theo.
- Vùng ăn, ngưỡng thị giác, thời điểm chạy thử đạt gần nhất và trạng thái bật/tắt chế độ thích ứng của ao.

**Xử lý lỗi (Error Handling):**
- Khung giờ kết thúc nhỏ hơn giờ bắt đầu hoặc hạn mức âm/bằng 0: Từ chối lưu và chỉ rõ trường nhập liệu sai.
- Vùng ăn nằm ngoài hình hoặc có kích thước bằng 0, ngưỡng duy trì lớn hơn hoặc bằng ngưỡng bắt đầu: Từ chối lưu và chỉ rõ trường sai.
- Không lấy được hình camera khi khoanh vùng hoặc chạy thử: Báo lỗi camera, giữ cấu hình cũ và không ghi nhận kết quả chạy thử.
- Bật chế độ thích ứng khi chưa có vùng ăn hoặc chưa chạy thử đạt: Từ chối và nêu bước còn thiếu.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Người dùng thiết lập và cập nhật được hạn mức ngày, nhiều khung giờ trong ngày và thời gian nghỉ bắt buộc cho riêng từng ao nuôi.
- [ ] Bộ đếm lượng thức ăn tích lũy trong ngày tự động đặt lại (reset) đúng mốc `00:00` theo múi giờ trại nuôi và lưu vết lịch sử tiêu thụ theo ngày.
- [ ] Hai ao có vùng ăn và ngưỡng thị giác khác nhau; đổi cấu hình của ao này không làm thay đổi ao kia và không phải sửa mã nguồn.
- [ ] Ao chưa chạy thử đạt hoặc vừa đổi vùng ăn thì không chạy chu trình thích ứng, nhưng lệnh tay và lịch hẹn giờ vẫn hoạt động.

---

#### FR-FEED-002: Khóa Liên Động An Toàn và Kiểm Tra Hạn Mức Tổng Hợp Tự Động Từ Bảng Chân Trị (Decoder + OR Gate)

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-FEED-002 |
| **Mô tả** | Trước **mọi** lệnh xả thức ăn — chu trình thích ứng, lệnh tay thường (`FR-DEV-001`) và lệnh hẹn giờ — hệ thống phải đánh giá đồng thời các điều kiện an toàn gồm nhiệt độ nước, độ pH, trạng thái hoạt động gần đây của máy bơm, khung giờ cùng thời gian nghỉ bắt buộc và hạn mức tích lũy hằng ngày thông qua mô-đun cổng an toàn được tổng hợp và kiểm chứng tự động từ bảng chân trị vét cạn theo kiến trúc Bộ giải mã và Cổng HOẶC (Decoder and OR-gate architecture). Ngoại lệ duy nhất là lệnh Cho ăn khẩn cấp (`FR-FEED-006`). Cổng này chạy ở hai nơi với cùng một bảng chân trị: trong `svc-feeding-vision` (trên cloud) và trên STM32 (`FR-DEV-004`, dùng khi lệnh tới bo mạch và khi bo mạch tự chạy lịch hẹn giờ lúc mất mạng). |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.e (Safety interlock & quota check via truth table – Decoder & OR gate) – Liên kết BO-03 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Vector 5 biến nhị phân trạng thái $(X_4, X_3, X_2, X_1, X_0)$ gồm: `TEMP_OK` (trọng số 16), `PH_OK` (8), `PUMP_QUIET` (4), `WINDOW_COOLDOWN_OK` (2), `QUOTA_OK` (1).
- **Hồ sơ an toàn** của ao, quyết định tập minterm được phép $\mathcal{M}_{\text{allow}}$ (bảng dưới).

**Hồ sơ an toàn và tập minterm được phép:**

Mỗi biến trong một hồ sơ là **bắt buộc** (phải bằng `1`) hoặc **không quan tâm** (bằng `0` hay `1` đều được). Tập được phép gồm mọi minterm có tất cả biến bắt buộc bằng `1`. Ba biến `PUMP_QUIET`, `WINDOW_COOLDOWN_OK`, `QUOTA_OK` **luôn bắt buộc** (`CON-ARCH-002`); chỉ `TEMP_OK` và `PH_OK` được "không quan tâm", và chỉ khi ao không lắp cảm biến tương ứng.

| Hồ sơ | Khi nào dùng | Biến "không quan tâm" | $\mathcal{M}_{\text{allow}}$ | Mặt nạ 32 bit |
|-------|--------------|-----------------------|-------------------------------|---------------|
| `FULL` | Có cả cảm biến nhiệt độ và pH (ao RAS, ao thương phẩm, bể ươm) | – | $\{m_{31}\}$ | `0x80000000` |
| `NO_TEMP` | Không lắp cảm biến nhiệt độ (ví dụ bể cảnh trong phòng có máy sưởi) | `TEMP_OK` | $\{m_{15}, m_{31}\}$ | `0x80008000` |
| `NO_PH` | Không lắp cảm biến pH | `PH_OK` | $\{m_{23}, m_{31}\}$ | `0x80800000` |
| `NO_TEMP_NO_PH` | Không lắp cả hai | `TEMP_OK`, `PH_OK` | $\{m_{7}, m_{15}, m_{23}, m_{31}\}$ | `0x80808080` |

Ví dụ hồ sơ `NO_TEMP`: $m_{15} = 01111_2$ (nhiệt độ "không đạt" vì không có cảm biến, 4 điều kiện còn lại đạt) và $m_{31} = 11111_2$ đều cho phép, nên $F_{\text{safe}} = m_{15} + m_{31} = PH\_OK \cdot PUMP\_QUIET \cdot WINDOW\_COOLDOWN\_OK \cdot QUOTA\_OK$: biến nhiệt độ được loại khỏi hàm đúng như mong muốn.

**Xử lý (Processing):**
1. Xác định hồ sơ an toàn từ trạng thái kênh: kênh `TEMP`/`PH` đang `Disable` (đã được người dùng xác nhận theo `FR-POND-003`) thì biến tương ứng là "không quan tâm". `svc-feeding-vision` tính lại mặt nạ mỗi khi nhận `SensorMaskChanged`, lưu vào `FEEDING_PROFILES` và đồng bộ xuống STM32 qua lệnh `SET_SAFETY_PARAMS`.
2. Chuẩn hóa các phép đo hiện thời và trạng thái hệ thống thành vector nhị phân 5-bit (tương ứng $2^5 = 32$ tổ hợp đầu vào của bảng chân trị).
3. Giải mã vector đầu vào qua khối logic tương đương **Bộ giải mã 5-sang-32 (5-to-32 Decoder)** để kích hoạt duy nhất một đường minterm $m_k$ ($k \in \{0..31\}$) và tổng hợp đầu ra cho phép $F_{\text{safe}}$ qua **Cổng OR** trên tập minterm được phép của hồ sơ hiện hành (trong phần mềm: tra bit $k$ của mặt nạ).
4. Nếu $F_{\text{safe}} = 0$, chặn tuyệt đối lệnh kích hoạt rơ-le máy cho ăn và ghi rõ mã tổ hợp minterm, hồ sơ an toàn và nguyên nhân chặn vào nhật ký phiên cho ăn.

**Đầu ra (Outputs):**
- Tín hiệu quyết định cổng an toàn `ALLOW (1)` để chuyển sang bước đánh giá thị giác hoặc `BLOCK (0)` kèm mã nguyên nhân chi tiết trên dashboard.

**Xử lý lỗi (Error Handling):**
- Dữ liệu cảm biến pH hoặc Nhiệt độ quá cũ (stale telemetry do đứt kết nối vượt ngưỡng an toàn) trong khi kênh đang bật: biến đó là **bắt buộc** nên được gán `0` (*fail-safe closed*) và lệnh bị chặn. Không bao giờ tự chuyển sang hồ sơ "không quan tâm" chỉ vì mất dữ liệu.
- Mặt nạ nhận được có bit nằm ngoài `0x80808080` (vi phạm `CON-ARCH-002`): từ chối mặt nạ đó, giữ mặt nạ cũ và báo lỗi cấu hình.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Bộ kiểm thử đơn vị quét đủ $4 \times 32 = 128$ dòng (4 hồ sơ × 32 tổ hợp). Kết quả mong đợi của từng dòng được sinh độc lập từ luật "mọi biến bắt buộc bằng 1", không chép từ mã cần kiểm. Cùng bộ vector chạy trên cả bản cài đặt cloud (Python) và bản cài đặt firmware (C, chạy test trên máy tính).
- [ ] Ở hồ sơ `NO_TEMP`, tổ hợp $m_{15}$ cho phép xả; ở hồ sơ `FULL`, cùng tổ hợp đó bị chặn.
- [ ] Mọi mặt nạ có bit ngoài `0x80808080` bị cả cloud lẫn STM32 từ chối.
- [ ] Trong mọi ca kiểm thử vi phạm một điều kiện (máy bơm vừa chạy, pH vượt ngưỡng, hết hạn mức ngày...), không có xung nào được phát, kể cả khi lệnh đến từ nút tay hoặc lịch hẹn giờ.

---

#### FR-FEED-003: Đánh Giá Phản Xạ Đói Qua Camera Thẳng Đứng và Xác Thực Bằng Mồi Thử Vi Lượng (`Micro-bait Verification`)

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-FEED-003 |
| **Mô tả** | Khi cổng an toàn bảng chân trị cho phép, hệ thống phải phân tích luồng hình ảnh từ camera thẳng đứng để đánh giá mật độ tụ đàn và hành vi gom về vùng ăn của cá trong một cửa sổ thời gian, sau đó nhả một lượng mồi thử vi lượng (vài viên thức ăn) và quan sát phản ứng tiêu thụ trước khi quyết định cấp khẩu phần ăn chính. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.a, 3.2.b, 3.2.c (Vision hunger reflex & Micro-bait verification) – Liên kết BO-03 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Chuỗi khung hình thời gian thực từ camera góc nhìn thẳng đứng tại vùng cho ăn và tín hiệu `ALLOW` từ `FR-FEED-002`.
- Vùng ăn và ngưỡng thị giác của ao (`FR-FEED-001`); ao phải đang bật chế độ thích ứng.

**Xử lý (Processing):**
1. **Đánh giá phản xạ đói sơ bộ:** Mô hình thị giác trên máy chủ AI theo dõi chuyển động đàn cá qua cửa sổ thời gian quan sát để tính chỉ số mật độ tụ đàn (schooling density) tại vùng ăn. Đồng thời đếm số viên thức ăn đã có sẵn dưới đáy vùng ăn để làm mức nền. Nếu chưa đạt ngưỡng tụ đàn, hoãn chu trình cho ăn.
2. **Phát lệnh mồi thử vi lượng (`Micro-bait`):** Nếu đàn cá có dấu hiệu tụ tập, `svc-feeding-vision` phát sự kiện `FeedPulseRequested {source: ADAPTIVE, pulse_ms: micro_bait_pulse_ms}`; `svc-iot-device` chuyển thành lệnh MQTT xuống bo mạch và trả kết quả qua sự kiện `FeedPulseResult`.
3. **Quan sát xác thực:** Trong cửa sổ xác nhận (`CAL-005`), theo dõi đàn cá và số viên mồi thử còn nằm dưới đáy vùng ăn, đã trừ mức nền:
   - Nếu cá vẫn tụ tại vùng ăn **và** số viên còn lại không vượt ngưỡng -> Xác nhận cá thực sự đói (`APPETITE_CONFIRMED`) -> Chuyển sang `FR-FEED-004`.
   - Nếu cá bỏ qua mồi thử hoặc viên mồi còn nằm dưới đáy vượt ngưỡng -> Hủy ngay chu trình cho ăn (`CYCLE_ABORTED`) để bảo vệ độ sạch của nước.
   - Không thấy viên mồi nào nhưng cá cũng không tụ thì không được coi là cá đã ăn (máy cho ăn có thể bị kẹt) -> Hủy chu trình.

**Đầu ra (Outputs):**
- Quyết định `PROCEED_PRIMARY_MEAL` hoặc `ABORT_NO_APPETITE` kèm bản ghi nhật ký chỉ số hoạt động thị giác và ảnh chụp/thống kê phiên thử mồi.

**Xử lý lỗi (Error Handling):**
- Mất luồng hình ảnh từ camera thẳng đứng, khung hình bị che khuất/tối đen bất thường hoặc không nhìn thấy đáy vùng ăn: Kết thúc phiên với lý do `CAMERA_ERROR`, tự động hủy chế độ cho ăn thích ứng bằng thị giác, thông báo lỗi camera cho người nuôi và không tự ý xả khẩu phần lớn.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Trường hợp cá chỉ bơi ngang qua ngẫu nhiên nhưng không ăn mồi thử vi lượng, hệ thống hủy chu trình 100% và không xả khẩu phần bữa chính.
- [ ] Trường hợp cá phản ứng đớp mồi thử mạnh vượt ngưỡng xác nhận, hệ thống tự động chuyển sang giai đoạn xả bữa chính.
- [ ] Trường hợp máy cho ăn không nhả được mồi (không thấy viên nào, cá không tụ), hệ thống hủy chu trình và không xả khẩu phần bữa chính.

---

#### FR-FEED-004: Xả Thức Ăn Theo Xung Ngắn Kèm Cơ Chế Ngắt Sớm Khi Cá No

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-FEED-004 |
| **Mô tả** | Sau khi xác nhận cá thèm ăn qua mồi thử vi lượng, hệ thống phải xả khẩu phần ăn chính thành từng đợt xung ngắn xen kẽ thời gian chờ tiêu thụ, và phải lập tức dừng xả sớm nếu camera phát hiện đàn cá đã tản ra hoặc viên thức ăn dư bắt đầu tích tụ dưới đáy vùng ăn. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.c (Pulsed dispensing with early satiation shutoff) – Liên kết BO-03 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Trạng thái `APPETITE_CONFIRMED` từ `FR-FEED-003`, luồng khung hình vùng cho ăn liên tục sau mỗi xung xả và hạn mức khẩu phần còn lại của bữa/ngày.

**Xử lý (Processing):**
1. Phát lệnh kích hoạt máy cho ăn theo từng xung định lượng ngắn (mỗi xung là một sự kiện `FeedPulseRequested` gửi qua `svc-iot-device`), mỗi xung cách nhau một khoảng nghỉ (`CAL-005`) đủ để viên thức ăn chìm tới đáy và cá tiêu thụ. Nếu `FeedPulseResult` báo bo mạch từ chối (`REJECTED_LOCAL`, xem `FR-DEV-004`), dừng bữa ăn và ghi lý do.
2. Hết khoảng nghỉ sau mỗi xung, mô hình phát hiện đối tượng đánh giá đồng thời: (a) mật độ đàn cá còn duy trì tại vùng ăn và (b) số lượng/tỷ lệ viên thức ăn dư (residual pellets) nằm yên dưới đáy vùng ăn, đã trừ mức nền đo trước bữa, đồng thời kiểm tra lại điều kiện an toàn và hạn mức tích lũy.
3. Ngắt chu trình cho ăn ngay lập tức (`EARLY_SATIATION_SHUTOFF`) khi xảy ra bất kỳ điều kiện nào sau đây: đàn cá tản ra dưới ngưỡng duy trì, số viên thức ăn dư vượt ngưỡng cho phép, chạm hạn mức bữa/ngày, hoặc người dùng bấm dừng khẩn cấp.
4. Cộng lượng thức ăn thực tế đã xả vào tổng tiêu thụ trong ngày $Q_{\text{used}}$ và kích hoạt bộ đếm thời gian nghỉ bắt buộc (`cooldown`).

**Đầu ra (Outputs):**
- Lệnh dừng máy cho ăn an toàn, báo cáo kết thúc bữa ăn (số xung đã xả, khối lượng ước tính, lý do kết thúc: *Đủ khẩu phần* hay *Ngắt sớm do cá đã no*).

**Xử lý lỗi (Error Handling):**
- Mất luồng hình ảnh, khung hình tối/bị che hoặc không nhìn thấy đáy vùng ăn giữa bữa: Không phát thêm xung, kết thúc phiên với lý do `CAMERA_ERROR` và thông báo cho người nuôi.
- Mất kết nối mạng giữa máy chủ AI và bo mạch đúng lúc đang trong bữa ăn: Trên STM32/ESP32 mỗi lệnh xả xung đều có **thời lượng tự ngắt phần cứng tối đa (hardware pulse timeout)** độc lập — rơ-le máy cho ăn tự động ngắt ngay khi hết một xung ngắn (vài giây), tuyệt đối không bao giờ bị treo ở trạng thái xả liên tục.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Thức ăn được nhả theo từng đợt ngắt quãng đúng cấu hình thay vì xả ồ ạt một lần.
- [ ] Khi phát hiện thức ăn thừa tích tụ dưới đáy vùng ăn hoặc đàn cá tản khỏi vùng cho ăn, hệ thống dừng các xung tiếp theo ngay trong chu kỳ đánh giá hiện hành.
- [ ] Khi rút nguồn camera giữa bữa, không có xung nào được phát thêm và phiên ghi lý do `CAMERA_ERROR`.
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

#### FR-FEED-006: Cho Ăn Khẩn Cấp Có Xác Nhận Hai Bước và Ghi Nhật Ký Kiểm Toán (`Emergency Feed Override`)

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-FEED-006 |
| **Mô tả** | Hệ thống phải cho phép chủ ao ra lệnh xả thức ăn ngay lập tức trong tình huống khẩn cấp (ví dụ lỡ bữa do mất điện kéo dài, cần cho ăn thức ăn trộn thuốc theo chỉ định), **vượt qua** bảng chân trị và hạn mức ngày, với điều kiện bắt buộc xác nhận hai bước và ghi nhật ký kiểm toán. Đây là đường duy nhất được phép bỏ qua cổng an toàn của `FR-FEED-002`. |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Quyết định của nhóm tại bản v1.3 (nhu cầu vận hành thực tế) – Liên kết BO-03 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- `pond_id`, số xung yêu cầu (`1` đến `emergency_max_pulses`, mặc định tối đa `10`), lý do bắt buộc chọn (`THUỐC/VITAMIN`, `LỠ BỮA DO SỰ CỐ`, `KHÁC` kèm ghi chú tối thiểu 10 ký tự) và mật khẩu nhập lại ở bước xác nhận thứ hai.

**Xử lý (Processing):**
1. Nút **Cho ăn khẩn cấp** đặt tách riêng trên `UI-006`, màu đỏ, không nằm cạnh nút xả thường. Bấm nút mở hộp thoại bước 1, hiển thị rõ điều kiện nào đang không an toàn (ví dụ "pH 9,1 vượt ngưỡng 8,5", "đã dùng 105% hạn mức ngày").
2. Bước 2: người dùng chọn lý do, nhập số xung và nhập lại mật khẩu. `svc-identity` xác thực lại và cấp token `step_up` có hạn 2 phút.
3. `svc-feeding-vision` kiểm token `step_up` và quyền chủ ao, dừng chu trình thích ứng đang chạy (nếu có), ghi phiên `EMERGENCY` vào `feeding_sessions` rồi phát `FeedPulseRequested {source: EMERGENCY, count}` cho `svc-iot-device`.
4. Phát sự kiện `SensitiveActionPerformed` để `svc-identity` ghi nhật ký kiểm toán: người thực hiện, thời điểm, lý do, mã minterm tại thời điểm bấm, số xung yêu cầu và số xung thực xả (theo ACK).
5. Lượng xả vẫn được **cộng vào** $Q_{\text{used}}$ (dashboard hiển thị phần vượt hạn mức bằng màu đỏ) và kích hoạt thời gian nghỉ bắt buộc cho chu trình tự động tiếp theo.
6. Giới hạn phần cứng không được bỏ qua: mỗi xung vẫn bị `hardware pulse timeout` và số xung mỗi lệnh không vượt `emergency_max_pulses` (STM32 kiểm lại, xem `FR-DEV-004`).
7. `svc-notification` gửi thông báo xác nhận cho chủ ao ("Đã cho ăn khẩn cấp X xung lúc HH:MM, lý do ...").

**Đầu ra (Outputs):**
- Lệnh xả được thực thi trên bo mạch, bản ghi kiểm toán đầy đủ và thông báo xác nhận cho chủ ao.

**Xử lý lỗi (Error Handling):**
- Thiết bị đang ngoại tuyến: Không xếp hàng lệnh khẩn cấp (vì nếu xả trễ có thể không còn phù hợp); báo "Thiết bị đang ngoại tuyến, lệnh khẩn cấp chưa được gửi".
- Nhập sai mật khẩu ở bước 2 hoặc token `step_up` hết hạn: Hủy lệnh, không phát xung nào.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Khi pH mô phỏng nằm ngoài ngưỡng (cổng an toàn đang chặn), lệnh khẩn cấp đã xác nhận đủ hai bước vẫn xả đúng số xung yêu cầu.
- [ ] Mỗi lệnh khẩn cấp có đúng 1 bản ghi kiểm toán đủ các trường; hủy ở bước 1 hoặc bước 2 thì không có xung nào được phát.
- [ ] Tài khoản không phải chủ ao (hoặc vai trò khác `Customer`) gọi API cho ăn khẩn cấp bị từ chối `403`.

---

### 3.2.5 Phân Hệ Tự Động Hóa Thiết Bị, Đồng Bộ Ngoại Tuyến & Quản Lý Firmware OTA

#### FR-DEV-001: Điều Khiển Cơ Cấu Chấp Hành Thủ Công và Theo Bộ Hẹn Giờ Tự Động

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-DEV-001 |
| **Mô tả** | Hệ thống phải cho phép người nuôi điều khiển máy bơm nước, máy sục khí và máy cho ăn theo chế độ thủ công hoặc theo bộ hẹn giờ, đồng thời hiển thị chính xác trạng thái vận hành thực tế trên giao diện. Riêng máy cho ăn, **mọi lệnh tay và lệnh hẹn giờ đều phải đi qua cổng an toàn bảng chân trị và được trừ vào hạn mức ngày** (`FR-FEED-002`); muốn bỏ qua cổng an toàn chỉ có đường Cho ăn khẩn cấp (`FR-FEED-006`). |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.a, 3.2.c (Device automation) – Liên kết BO-01, BO-03 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Bơm và sục khí: thao tác gạt công tắc Bật/Tắt hoặc biểu mẫu lịch hẹn giờ (giờ bật, thời lượng chạy, các ngày lặp lại trong tuần).
- Máy cho ăn: nút "Xả N xung" (không có công tắc bật liên tục) hoặc biểu mẫu lịch hẹn giờ cho ăn (giờ, số xung).

**Xử lý (Processing):**
1. **Lệnh tay cho bơm và sục khí:** `svc-iot-device` gửi bản tin lệnh MQTT QoS 1 xuống node IoT; giao diện hiển thị trạng thái trung gian `Đang chuyển trạng thái...` cho đến khi STM32 đóng/cắt rơ-le và gửi `ACK` về Cloud.
2. **Lịch hẹn giờ cho bơm và sục khí:** Đồng bộ bảng lịch hẹn giờ xuống bộ nhớ của node IoT để thiết bị vẫn tự động bật/tắt đúng giờ ngay cả khi mất kết nối Internet tạm thời.
3. **Lệnh tay cho máy cho ăn:** Yêu cầu đi tới `svc-feeding-vision` (không đi thẳng tới `svc-iot-device`). Service chạy cổng bảng chân trị (`FR-FEED-002`) và kiểm hạn mức còn lại; nếu `ALLOW` thì phát `FeedPulseRequested {source: MANUAL}` và cộng lượng xả vào $Q_{\text{used}}$; nếu `BLOCK` thì trả về mã minterm và lý do để hiển thị (ví dụ "Máy bơm vừa tắt 40 giây, cần chờ thêm 80 giây").
4. **Lịch hẹn giờ cho máy cho ăn:** Lịch do `svc-feeding-vision` lưu và kích hoạt; đến giờ, service chạy cổng bảng chân trị như bước 3 với `source: TIMER` (bỏ qua bước camera). Một bản sao lịch được đồng bộ xuống bo mạch; bo mạch **chỉ** tự chạy bản sao này khi đang mất mạng và **chỉ** khi khóa an toàn cục bộ trên STM32 cho phép (`FR-DEV-004`). Các xung xả lúc mất mạng được ghi vào Flash và đồng bộ bù để trừ hạn mức.

**Đầu ra (Outputs):**
- Rơ-le vật lý đóng/cắt đúng lệnh (hoặc lệnh máy cho ăn bị chặn kèm lý do), giao diện cập nhật trạng thái thực tế (`Đang chạy` / `Đang dừng`) và ghi nhật ký vận hành thiết bị.

**Xử lý lỗi (Error Handling):**
- Không nhận được `ACK` từ bo mạch sau khoảng timeout `3 giây`: Hoàn trả trạng thái hiển thị thực tế trên công tắc, thông báo `Thiết bị không phản hồi lệnh` để người nuôi không hiểu lầm thiết bị đã bật.
- Bo mạch từ chối lệnh máy cho ăn (`REJECTED_LOCAL`) dù cloud đã cho phép, do số đo tại chỗ khác số đo trên cloud: hiển thị lý do từ bo mạch và không trừ hạn mức.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Độ trễ từ lúc người dùng bấm công tắc bơm/sục khí trên web đến khi rơ-le phản hồi trạng thái mới lên màn hình dưới 1 giây (P95 của 50 lần bấm) trong điều kiện mạng chuẩn.
- [ ] Bộ hẹn giờ bơm/sục khí đã đồng bộ vẫn thực thi đúng lịch khi rút cáp mạng/tắt WiFi thử nghiệm.
- [ ] Khi pH mô phỏng ngoài ngưỡng hoặc đã hết hạn mức ngày, cả nút "Xả N xung" lẫn lịch hẹn giờ cho ăn đều không phát xung nào và giao diện hiển thị đúng lý do chặn.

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
- [ ] Trong 10 lần thử lỗi (5 lần gói sai mã băm, 5 lần ngắt điện giữa lúc nạp), cả 10 lần thiết bị đều giữ nguyên hoặc rollback về phiên bản ổn định cũ và tiếp tục gửi telemetry bình thường.

---

#### FR-DEV-004: Khóa An Toàn Cục Bộ Cho Máy Cho Ăn Trên STM32 (`Local Feeder Interlock`)

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | FR-DEV-004 |
| **Mô tả** | Firmware STM32 phải tự kiểm tra mọi lệnh kích hoạt rơ-le máy cho ăn trước khi đóng rơ-le, độc lập với cloud, để lỗi phần mềm trên cloud, lệnh MQTT bị giao lặp (QoS 1), lệnh publish trái phép hoặc mất mạng không thể làm máy xả sai. Đây là lớp khóa thứ hai, sau cổng bảng chân trị trên cloud (`FR-FEED-002`). |
| **Độ ưu tiên** | Must (P1 - Critical) |
| **Nguồn gốc** | Đề cương Mục 3.2.b, 3.2.e (Safety interlock & quota check) – Liên kết BO-03, BO-04 |
| **Trạng thái** | Proposed |

**Đầu vào (Inputs):**
- Lệnh máy cho ăn `{command_id, source, pulse_ms, count}` do ESP32 chuyển xuống qua UART/SPI.
- Tham số an toàn do cloud đồng bộ và lưu trong Flash: mặt nạ minterm được phép `allowed_minterm_mask` (32 bit, cùng bảng với cloud), ngưỡng nhiệt độ/pH, khung giờ cho ăn và thời gian nghỉ, hạn mức xung trong ngày `daily_pulse_cap`, độ dài xung tối đa `max_pulse_ms`, số xung tối đa mỗi lệnh khẩn cấp `emergency_max_pulses`.
- Số đo nhiệt độ/pH mới nhất tại chỗ, trạng thái rơ-le bơm, đồng hồ RTC và bộ đếm xung trong ngày (lưu Flash, tự đặt lại lúc `00:00`).

**Xử lý (Processing):**
1. **Chống lệnh lặp:** Nếu `command_id` nằm trong danh sách 32 lệnh gần nhất đã xử lý, trả `ACK {status: DUPLICATE}` và không đóng rơ-le.
2. **Giới hạn độ dài xung:** Kẹp `pulse_ms` về tối đa `max_pulse_ms`; việc ngắt rơ-le do timer phần cứng thực hiện (`hardware pulse timeout`), không phụ thuộc vòng lặp phần mềm.
3. **Cổng bảng chân trị cục bộ (khi `source` khác `EMERGENCY`):** Tính 5 biến từ dữ liệu tại chỗ: `TEMP_OK` và `PH_OK` từ mẫu ADC không cũ quá 60 giây, `PUMP_QUIET` từ trạng thái rơ-le bơm và thời điểm tắt bơm, `WINDOW_COOLDOWN_OK` từ RTC, `QUOTA_OK` từ bộ đếm xung trong ngày. Ghép thành chỉ số minterm $k$ (0–31) rồi tra bit $k$ của `allowed_minterm_mask`. Phép tra bit này chính là bộ giải mã 5-sang-32 nối cổng OR, cài bằng bảng tra 32 bit. Nếu bit bằng `0`, từ chối và trả `ACK {status: REJECTED_LOCAL, minterm: k}`.
4. **Lệnh khẩn cấp (`source = EMERGENCY`):** Bỏ qua bước 3 nhưng vẫn áp dụng bước 1, bước 2 và giới hạn `count <= emergency_max_pulses`.
5. Sau mỗi xung, tăng bộ đếm xung trong ngày, ghi vào Flash và trả `ACK {status: APPLIED, pulses_done}`.
6. **Lịch hẹn giờ cho ăn lúc mất mạng:** Chỉ chạy khi bước 3 cho phép; kết quả (xả hay bị chặn, minterm) được ghi vào bộ đệm Flash để đồng bộ bù lên cloud.

**Đầu ra (Outputs):**
- Rơ-le máy cho ăn chỉ đóng khi lệnh qua được các bước kiểm tra; mỗi lệnh có `ACK` ghi rõ kết quả để cloud cập nhật hạn mức và nhật ký.

**Xử lý lỗi (Error Handling):**
- Bo mạch chưa từng nhận tham số an toàn (bo mới, Flash trống): Từ chối mọi lệnh không phải `EMERGENCY` (*fail-safe closed*).
- Mẫu nhiệt độ/pH cũ quá 60 giây hoặc đầu dò báo lỗi: Biến tương ứng nhận giá trị `0`. Nếu biến đó là bắt buộc trong hồ sơ hiện hành thì lệnh bị chặn; nếu là "không quan tâm" (kênh đã `Disable` có xác nhận) thì giá trị của nó không ảnh hưởng kết quả.
- Lệnh `SET_SAFETY_PARAMS` mang mặt nạ có bit ngoài `0x80808080`: Bỏ qua lệnh, giữ mặt nạ cũ và trả `ACK {status: REJECTED_LOCAL, detail: INVALID_MASK}`.
- Mất thời gian RTC (ví dụ sau mất nguồn chưa đồng bộ lại NTP): `WINDOW_COOLDOWN_OK = 0` cho tới khi có giờ chuẩn.

**Tiêu chí nghiệm thu (Acceptance Criteria):**
- [ ] Publish thẳng một lệnh máy cho ăn vào MQTT (bỏ qua cloud) trong khi pH mô phỏng nằm ngoài ngưỡng: rơ-le không đóng và bo mạch trả `REJECTED_LOCAL`.
- [ ] Gửi cùng một `command_id` hai lần: rơ-le chỉ đóng một xung.
- [ ] Gửi `SET_SAFETY_PARAMS` với mặt nạ `0x80000001` (cho phép $m_0$, tức mọi điều kiện đều sai): bo mạch từ chối và giữ mặt nạ cũ.
- [ ] Gửi lệnh `pulse_ms = 60000`: rơ-le tự ngắt sau `max_pulse_ms`.
- [ ] Ngắt WiFi, để lịch hẹn giờ cho ăn đến giờ khi bộ đếm đã chạm `daily_pulse_cap`: không có xung nào; sau khi có mạng, cloud nhận được bản ghi "bị chặn" kèm minterm.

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
- Nhiệm vụ giao lắp được phân công, cập nhật trạng thái di chuyển, checklist lắp đặt (đấu nối đầu cắm phân cực, định vị camera thẳng đứng, khoanh vùng ăn và chạy thử nhận diện cùng khách hàng, kết nối WiFi nhận heartbeat đầu tiên) và xác nhận bàn giao.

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
| **Cách đo** | Nhóm chỉ có 2 bo mạch thật, nên tải được tạo bằng **bộ giả lập**: script Python (`paho-mqtt`) mở 500 kết nối MQTT, mỗi kết nối gửi 1 bản tin mỗi 5 giây; đồng thời chạy `k6` với 50 người dùng ảo gọi các API dashboard. Đo trong 15 phút trên cấu hình triển khai demo (1 máy chủ Docker Compose). |
| **Mục tiêu định lượng (Target)** | `500 node giả lập` kết nối đồng thời (`>= 100 bản tin/giây`) không bị broker ngắt kết nối; `50 người dùng Web ảo` đồng thời với tỷ lệ lỗi request `< 1%`. Con số cho vận hành thật (hàng nghìn node) là mục tiêu thiết kế, ngoài phạm vi đo của đồ án. |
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
| **Mô tả** | Hệ thống phải áp dụng ranh giới phân quyền rõ ràng tách biệt Khách hàng, Quản trị viên và 4 bộ phận Nhân sự (Kho, Giao lắp, Bảo trì, CSKH). Phân quyền theo người dùng nằm trong **từng microservice**: kiểm `role` trong JWT và kiểm quyền sở hữu tài nguyên (ví dụ `owner_user_id = sub`) trước khi đọc/ghi. Ở tầng cơ sở dữ liệu, mỗi service kết nối bằng một DB role riêng chỉ được `GRANT` trên schema của mình, nên một service bị lỗi hoặc bị chiếm quyền cũng không đọc được dữ liệu của service khác. Trình duyệt không bao giờ kết nối trực tiếp tới cơ sở dữ liệu. |
| **Phân loại** | Authorization (Phân quyền) |
| **Độ ưu tiên** | Must (P1) |

#### NFR-SEC-003: Mã Hóa Truyền Thông và Xác Thực Toàn Vẹn Gói Cập Nhật OTA

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-SEC-003 |
| **Mô tả** | Hệ thống phải mã hóa 100% lưu lượng truyền thông qua mạng công cộng bằng giao thức TLS 1.2/1.3 (HTTPS, WSS, MQTTS), băm mật khẩu người dùng bằng Argon2id và xác minh mã băm SHA-256 / chữ ký số cho mọi tệp nhị phân firmware OTA trước khi nạp. |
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
| **Chỉ số đo lường (Metric)** | Thời gian chạy liên tục không sự cố, Thời gian khôi phục (RTO) và Điểm khôi phục dữ liệu (RPO). |
| **Cách đo** | Đồ án chỉ kéo dài 8 tuần nên không đo được uptime dài hạn (ví dụ `99.5%` theo tháng); chỉ số đó là mục tiêu thiết kế cho vận hành thật. Trong đồ án đo: (1) chạy liên tục 72 giờ ở Sprint 7–8 với probe gọi `/health/ready` mỗi 30 giây; (2) một lần diễn tập khôi phục: xóa schema thử nghiệm rồi khôi phục từ bản sao lưu `pg_dump`, bấm giờ. |
| **Mục tiêu định lượng (Target)** | Trong 72 giờ chạy thử, không có lần nào dịch vụ cốt lõi (`svc-iot-device`, `api-gateway`) gián đoạn quá `5 phút`; `RTO <= 30 phút` trong buổi diễn tập; `RPO <= 24 giờ` đối với dữ liệu giao dịch (sao lưu `pg_dump` hằng ngày) và `RPO = 0` đối với telemetry nằm trong dung lượng bộ đệm Flash cục bộ. |
| **Độ ưu tiên** | Must (P1) |

#### NFR-REL-002: Bảo Toàn Dữ Liệu Cảm Biến Khi Mất Kết Nối Mạng

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-REL-002 |
| **Mô tả** | Bo mạch IoT không được làm mất bản ghi cảm biến nào trong các đợt mất kết nối WiFi nằm trong dung lượng thiết kế của bộ đệm Flash không bay hơi, và phải đồng bộ đủ các bản ghi đó khi mạng phục hồi. |
| **Chỉ số đo lường (Metric)** | Dung lượng lưu đệm ngoại tuyến tối thiểu và tỷ lệ bảo toàn bản ghi sau đồng bộ bù. |
| **Cách đo** | Dung lượng 72 giờ được kiểm bằng hai cách: (1) tính toán: `72 h × 60 mẫu/h × 4 kênh = 17.280 bản ghi` × kích thước bản ghi nhị phân phải nhỏ hơn phân vùng đệm; (2) thử ghi nhanh: chạy firmware với chu kỳ lấy mẫu rút ngắn để ghi đủ 17.280 bản ghi rồi đồng bộ. Thêm hai lần mất mạng thật: 30 phút và 6 giờ. |
| **Mục tiêu định lượng (Target)** | Bộ đệm chứa đủ `17.280` bản ghi (tương đương `72 giờ` ở chu kỳ 60 giây cho 4 kênh); số bản ghi bị mất sau đồng bộ bằng `0` trong cả ba phép thử. |
| **Độ ưu tiên** | Must (P1) |

#### NFR-REL-003: Phát Hiện Nhanh Trạng Thái Ngoại Tuyến và An Toàn Khôi Phục OTA

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-REL-003 |
| **Mô tả** | Hệ thống phải gắn cờ trạng thái ngoại tuyến nhanh chóng khi mất tín hiệu heartbeat từ thiết bị và tự động quay lui (rollback) về firmware cũ khi quá trình nạp firmware từ xa gặp sự cố. |
| **Chỉ số đo lường (Metric)** | Thời gian phát hiện mất kết nối (Offline Detection Time) và số lần khôi phục thành công khi lỗi OTA. |
| **Mục tiêu định lượng (Target)** | Trong 10 lần ngắt nguồn/mạng, cả 10 lần đều phát hiện và cảnh báo `Offline` trong vòng `<= 90 giây`; trong 10 lần OTA lỗi (5 lần gói sai mã băm, 5 lần ngắt điện giữa lúc nạp), cả 10 lần thiết bị đều rollback hoặc giữ nguyên firmware cũ và hoạt động lại. |
| **Độ ưu tiên** | Must (P1) |

#### NFR-REL-004: Cô Lập Lỗi Phân Tán (Fault Isolation), Ngắt Mạch Bảo Vệ (Circuit Breaker) và Tính Lũy Đẳng (Idempotency)

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-REL-004 |
| **Mô tả** | Các dịch vụ vi mô trong nền tảng phải được cô lập lỗi hoàn toàn (Bulkhead & Circuit Breaker) sao cho sự cố dừng hoặc quá tải tại một dịch vụ phụ trợ (như `svc-ai-rag` hoặc `svc-commerce-ops`) không làm gián đoạn luồng thu thập cảm biến và điều khiển rơ-le thời gian thực của `svc-iot-device`; đồng thời mọi bộ tiêu thụ sự kiện bất đồng bộ phải đảm bảo tính lũy đẳng (idempotent processing) kèm hàng đợi thư chết (Dead-Letter Queue - DLQ). |
| **Chỉ số đo lường (Metric)** | Tỷ lệ duy trì thành công luồng IoT cốt lõi khi tắt thử dịch vụ khác; tỷ lệ bản ghi trùng lặp hoặc mất sự kiện trên Event Bus. |
| **Mục tiêu định lượng (Target)** | Trong 10 phút dừng hẳn container `svc-ai-rag` hoặc `svc-commerce-ops`: không có bản tin telemetry nào bị mất và mọi lệnh rơ-le gửi trong lúc đó đều nhận `ACK`; Circuit Breaker của `svc-ai-rag` chuyển sang trạng thái mở trong `<= 2.0 giây`; phát lại 1.000 sự kiện trùng `event_id` tạo ra `0` bản ghi trùng lặp. |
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
| **Mô tả** | Mã nguồn Frontend phải tuân thủ kiểm tra kiểu tĩnh nghiêm ngặt (`TypeScript strict mode`), 5 service Spring Boot qua được Checkstyle (Google Java Style) và kiểm thử bằng JUnit 5 + Testcontainers (PostgreSQL, RabbitMQ thật trong Docker), mã nguồn nhúng C/C++ tách biệt rõ lớp trình điều khiển phần cứng (HAL) và logic nghiệp vụ, còn mọi giao diện giữa 7 microservices phải được kiểm thử hợp đồng tự động (Contract Testing theo OpenAPI/AsyncAPI) kèm kiểm thử đơn vị. Toàn bộ mã kiểm thử nằm ở **repo môn Kiểm chứng phần mềm** (repo OOSD không chứa test); độ bao phủ được đo trên repo đó. |
| **Cách thức đo lường (Measure)** | Độ bao phủ kiểm thử đơn vị (Unit Test Coverage) và tỷ lệ khớp hợp đồng API/Event giữa các dịch vụ. |
| **Mục tiêu định lượng (Target)** | Bao phủ kiểm thử `100%` bảng chân trị cổng an toàn cho ăn (`32/32` trạng thái), `100%` hợp đồng API/Event liên dịch vụ và `>= 80%` trên các dịch vụ xử lý nghiệp vụ cốt lõi. |
| **Độ ưu tiên** | Should (P2) |

#### NFR-MAINT-003: Đóng Gói Container Độc Lập, Triển Khai Không Gián Đoạn và Khả Năng Quan Sát Phân Tán (Observability)

| Thuộc tính | Giá trị |
|------------|---------|
| **Mã yêu cầu** | NFR-MAINT-003 |
| **Mô tả** | Toàn bộ 7 microservices và `api-gateway` phải được đóng gói thành các Docker container phi trạng thái (stateless), cho phép xây dựng, nâng cấp hoặc khởi động lại độc lập từng dịch vụ; đồng thời mỗi dịch vụ bắt buộc cung cấp endpoint kiểm tra sức khỏe (`/health/live`, `/health/ready`) và ghi nhật ký JSON có gắn `X-Correlation-ID` theo chuẩn OpenTelemetry. |
| **Cách thức đo lường (Measure)** | Trong lúc build và khởi động lại một container bằng `docker compose up -d --no-deps <service>`, chạy probe gọi `/health/ready` của 6 service còn lại mỗi giây và đếm lỗi. Kiểm tra 20 giao dịch đi qua từ 2 service trở lên xem có cùng `X-Correlation-ID` trong log hay không. |
| **Mục tiêu định lượng (Target)** | `0` lỗi ở các service **còn lại** trong lúc triển khai lại một service (riêng service đang được triển khai lại được phép gián đoạn `<= 30 giây`, vì Docker Compose không có rolling update); 7/7 microservices có Healthcheck; 20/20 giao dịch mẫu truy vết được qua `X-Correlation-ID`. |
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
| **CON-ARCH-001** | Khối khóa liên động an toàn cho ăn bắt buộc tổng hợp tự động từ bảng chân trị vét cạn theo kiến trúc **Bộ giải mã và Cổng HOẶC (Decoder + OR gate)**, dùng chung một bảng (mặt nạ 32 bit) cho bản cài trên cloud và bản cài trên STM32. | Kiểm chứng được bằng cách chạy đủ 32/32 tổ hợp đầu vào, tránh lỗi bỏ sót nhánh điều kiện khi viết `if/else` thủ công; luật được lưu dưới dạng dữ liệu nên hai bản cài không thể lệch nhau. |
| **CON-ARCH-002** | Trong mọi hồ sơ an toàn, ba biến `PUMP_QUIET`, `WINDOW_COOLDOWN_OK`, `QUOTA_OK` luôn **bắt buộc**; chỉ `TEMP_OK`, `PH_OK` được là "không quan tâm" và chỉ khi kênh tương ứng đã `Disable` có xác nhận. Hệ quả: mặt nạ minterm hợp lệ luôn là tập con của `0x80808080` (chỉ có thể chứa $m_7, m_{15}, m_{23}, m_{31}$). | Không cấu hình nào được phép nới lỏng thời gian nghỉ, hạn mức ngày hay độ lặng mặt nước; cloud và STM32 đều kiểm được bất biến này bằng một phép AND bit. |
| **CON-MICRO-001** | Tuân thủ nghiêm ngặt chuẩn **Database/Schema-per-Service**: mỗi microservice sở hữu riêng lược đồ dữ liệu độc lập, cấm truy vấn SQL `JOIN` hoặc khóa ngoại trực tiếp xuyên dịch vụ; đồng bộ liên miền thực hiện qua API hoặc **Event Bus (Outbox & Saga Pattern)**. | Loại bỏ sự phụ thuộc chặt tầng dữ liệu (tight data coupling), cho phép từng dịch vụ thay đổi lược đồ và mở rộng độc lập mà không làm vỡ dịch vụ khác. |
| **CON-MICRO-002** | Ứng dụng Web chỉ giao tiếp qua điểm vào duy nhất **`api-gateway`** (REST và WebSocket) tới **7 container microservices phi trạng thái (stateless)** đóng gói bằng Docker; trình duyệt không kết nối trực tiếp tới cơ sở dữ liệu, MQTT Broker hay Event Bus. | Tập trung hóa bảo mật JWT, Rate Limiting, định tuyến và đảm bảo khả năng triển khai CI/CD độc lập từng dịch vụ theo từng tuần. |
| **CON-MICRO-003** | Chỉ `svc-iot-device` được kết nối tới MQTT Broker với quyền publish lệnh; mọi service khác muốn điều khiển thiết bị phải gửi sự kiện/yêu cầu qua `svc-iot-device`. | Một điểm duy nhất ghi nhật ký và kiểm soát mọi lệnh xuống phần cứng; ACL của Mosquitto chặn mọi publish trái phép. |
| **CON-TECH-001** | Frontend **React + TypeScript**; 5 microservice nghiệp vụ **Spring Boot 3 (Java 21)**; 2 microservice AI **FastAPI (Python)**; `api-gateway` **Kong**; `event-bus` **RabbitMQ**; `mqtt-broker` **Mosquitto**; lưu trữ **PostgreSQL 15** host trên Supabase (chỉ dùng phần PostgreSQL). | Java hướng đối tượng chặt (interface, kế thừa, kiểu tĩnh) nên các lớp và design pattern trong sơ đồ lớp Phụ lục B.5.2 chuyển thẳng thành mã, phù hợp môn OOSD; Spring có sẵn bảo mật JWT, AMQP, JPA, WebSocket và health check; kiểu dữ liệu dùng chung giữa Java và frontend được sinh từ hợp đồng OpenAPI. Python cho phần AI vì hệ sinh thái PyTorch/ONNX; các thành phần hạ tầng đều chạy được bằng Docker Compose trên một máy. |
| **CON-TECH-002** | Các microservice AI (`svc-feeding-vision`, `svc-ai-rag`) phải triển khai trên **máy chủ chuyên dụng**, không nhúng trực tiếp mô hình CV/ML nặng lên STM32/ESP32. | Giữ tính thời gian thực, độ ổn định và tài nguyên bộ nhớ hạn chế của vi điều khiển nhúng. |
| **CON-METH-001** | Quy trình phát triển theo **Agile Scrum**, **8 Sprint × 1 tuần** (mỗi Sprint từ thứ 7 đến thứ 6), đội ngũ **6 thành viên**. Mỗi tuần: làm tính năng ở repo OOSD (thứ 7 → thứ 4), **chốt code 12:00 thứ 5**, test ở repo môn Kiểm chứng phần mềm (thứ 5 → thứ 6), **họp chốt sprint trên Jira tối thứ 6**. Chi tiết tại [`workflow.md`](./workflow.md). | Hai học phần (OOSD và Kiểm chứng phần mềm) chạy song song trên cùng một bộ code nhưng chấm đóng góp trên hai repo riêng; nhịp 1 tuần cho vòng phản hồi ngắn giữa người viết tính năng và người test. |

---

## 3.5 Các Yêu Cầu Khác (Other Requirements)

### 3.5.1 Yêu Cầu Cơ Sở Dữ Liệu Theo Chuẩn Microservices (`Schema/Database-per-Service`)
- **Cô lập không gian dữ liệu 7 Microservices:** Cơ sở dữ liệu PostgreSQL trên hạ tầng Supabase phải được phân tách thành **7 schema độc lập** với tài khoản/quyền truy cập DB riêng biệt cho từng dịch vụ: (1) `identity_schema`, (2) `pond_config_schema`, (3) `iot_device_schema`, (4) `feeding_vision_schema`, (5) `ai_rag_schema`, (6) `commerce_ops_schema`, và (7) `notification_schema`. Tuyệt đối không tạo khóa ngoại vật lý hay truy vấn `JOIN` trực tiếp giữa hai schema khác nhau.
- **Đảm bảo tính nhất quán phân tán (Transactional Outbox & Saga):** Mỗi microservice phát sinh sự kiện miền phải ghi bản ghi nghiệp vụ và bản ghi sự kiện vào bảng `outbox_events` trong cùng một giao dịch cục bộ (ACID transaction) trước khi đẩy lên `event-bus` để đảm bảo không mất thông điệp (*At-least-once delivery*) kết hợp khử trùng lặp lũy đẳng tại dịch vụ nhận.
- **Tối ưu chuỗi thời gian, JSONB & Kho Vector RAG:** Trong `iot_device_schema`, bảng `telemetry_logs` đánh chỉ mục tổ hợp `(logical_pond_id, channel_code, recorded_at DESC)` và lưu cả `recorded_at`, `ingested_at`, `is_offline_synced`; trong `pond_config_schema`, bố cục thẻ lưu kiểu `JSONB` tách rời hai cột `is_hidden` và `is_sampling_enabled`; trong `ai_rag_schema`, kích hoạt `pgvector` lưu trữ vector SOPs.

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
| **Decoder and OR-Gate Architecture** | Kiến trúc tổng hợp hàm logic tổ hợp gồm bộ giải mã $n$ đầu vào thành $2^n$ đường tích chuẩn (minterms) nối với cổng OR, cài đặt đủ mọi dòng của bảng chân trị. Trong phần mềm, bộ giải mã + cổng OR tương đương việc tra bit thứ $k$ của một mặt nạ $2^n$ bit. |
| **Don't-care Variable (Biến không quan tâm)** | Biến đầu vào của bảng chân trị mà giá trị `0` hay `1` đều cho cùng kết quả. Trong AquaCare chỉ `TEMP_OK`, `PH_OK` được là biến không quan tâm, khi ao không lắp cảm biến tương ứng (`CON-ARCH-002`). |
| **Early Satiation Shutoff** | Cơ chế ngắt sớm chu trình xả thức ăn ngay khi thuật toán thị giác phát hiện đàn cá đã tản khỏi vùng ăn hoặc hạt thức ăn thừa bắt đầu tích tụ dưới đáy vùng ăn. |
| **Safety Profile (Hồ sơ an toàn)** | Một trong 4 cấu hình `FULL`, `NO_TEMP`, `NO_PH`, `NO_TEMP_NO_PH` quyết định tập minterm được phép của bảng chân trị cho ăn (`FR-FEED-002`). |
| **Emergency Feed Override (Cho ăn khẩn cấp)** | Lệnh xả thức ăn duy nhất được phép bỏ qua bảng chân trị và hạn mức ngày; bắt buộc xác nhận hai bước, ghi nhật ký kiểm toán và vẫn bị giới hạn phần cứng (`FR-FEED-006`). |
| **Local Feeder Interlock (Khóa an toàn cục bộ)** | Lớp kiểm tra trên firmware STM32 chạy lại cùng bảng chân trị bằng dữ liệu đo tại chỗ trước khi đóng rơ-le máy cho ăn, độc lập với cloud (`FR-DEV-004`). |
| **Heartbeat** | Gói tin báo danh định kỳ dung lượng nhỏ do ESP32 gửi lên máy chủ để xác nhận thiết bị vẫn đang có điện và duy trì kết nối mạng. |
| **Non-volatile Flash Buffering** | Cơ chế ghi tạm các bản ghi cảm biến vào bộ nhớ Flash không bị mất dữ liệu khi rớt mạng hoặc mất nguồn, phục vụ đồng bộ bù khi có kết nối trở lại. |
| **Feeding Zone (Vùng ăn)** | Khung chữ nhật người nuôi khoanh trên hình camera, bao quanh chỗ thức ăn rơi. Mật độ tụ đàn và số viên thức ăn dư chỉ tính trong vùng này. |
| **Overhead Camera** | Camera được lắp đặt phía trên mặt nước với góc nhìn chiếu thẳng đứng xuống vùng cho ăn để quan sát mật độ tụ đàn và viên thức ăn chìm dưới đáy vùng ăn. |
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
    EB -->|"SensorMaskChanged / ThresholdUpdated /<br/>FeedPulseRequested"| P2
    P2 -->|"TelemetryIngested / ThresholdBreached /<br/>DeviceOffline / FeedPulseResult"| EB

    Cam -->|"RTSP Video"| P3
    GW <--> P3
    P3 <--> D3
    EB -->|"TelemetryIngested, ThresholdUpdated<br/>& FeedPulseResult"| P3
    P3 -->|"FeedPulseRequested<br/>(Micro-bait / Bữa chính / Tay / Hẹn giờ / Khẩn cấp)"| EB

    GW <--> P4
    P4 <--> D4
    EB -->|"Chuỗi Telemetry"| P4
    P4 <-->|"Internal API lấy Snapshot Ao"| P2
    P4 -->|"WaterTrendWarning"| EB

    GW <--> P5
    P5 <--> D5
    P5 -->|"DeviceProvisioned /<br/>TicketUpdated Saga"| EB
    EB -->|"Đồng bộ MAC hợp lệ"| P1

    EB -->|"ThresholdBreached, DeviceOffline,<br/>WaterTrendWarning, Saga Events"| P6
    P6 <--> D6
    P6 -->|"Web Push / Email / Messaging"| Farmer
    EB -->|"SensitiveActionPerformed<br/>(Audit Log)"| P7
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
    DEVICE_RUNTIME_STATES ||--o{ FEEDER_COMMANDS : "lệnh xả & ACK"
    DEVICE_RUNTIME_STATES ||--o{ THRESHOLD_PROJECTION : "bản sao ngưỡng để so"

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
        jsonb timer_schedules "Chỉ PUMP/AERATOR; lịch FEEDER ở FEEDING_PROFILES"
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

    THRESHOLD_PROJECTION {
        uuid logical_pond_id PK "iot_device_schema (Sync từ ThresholdUpdated)"
        string channel_code PK
        float min_threshold
        float max_threshold
        int hold_seconds "Chống dao động"
        boolean is_sampling_enabled
    }

    FEEDER_COMMANDS {
        uuid command_id PK "iot_device_schema"
        string device_mac FK
        string source "ADAPTIVE|MANUAL|TIMER|EMERGENCY"
        int pulse_ms
        int pulse_count
        string ack_status "PENDING|APPLIED|REJECTED_LOCAL|DUPLICATE|TIMEOUT"
        int local_minterm
        timestamp requested_at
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
        string safety_profile "FULL|NO_TEMP|NO_PH|NO_TEMP_NO_PH"
        int allowed_minterm_mask "Sinh từ safety_profile, đồng bộ xuống STM32"
        int emergency_max_pulses
        jsonb feeder_timer_schedules
        jsonb feeding_zone "x, y, width, height theo tỷ lệ 0..1"
        jsonb vision_thresholds "Ngưỡng và thời gian chờ riêng của ao"
        timestamp vision_verified_at "Null khi chưa chạy thử đạt"
        boolean adaptive_enabled
    }

    FEEDING_SESSIONS {
        uuid id PK "feeding_vision_schema"
        uuid profile_id FK
        string trigger_source "ADAPTIVE|MANUAL|TIMER|EMERGENCY"
        int truth_table_minterm
        float schooling_score
        int residual_pellets "Số viên dư lần đo cuối, đã trừ mức nền"
        boolean micro_bait_passed
        int pulses_dispensed
        float dispensed_grams
        string end_reason "COMPLETED|BLOCKED_SAFETY|BLOCKED_LOCAL|NO_APPETITE|EARLY_SATIATION|CAMERA_ERROR"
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

    Idle_Waiting --> Stage1_TruthTableGate : Đến khung giờ và ao đã bật chế độ thích ứng / Lệnh tay "Xả N xung" / Lịch hẹn giờ cho ăn
    Stage1_TruthTableGate --> Idle_Waiting : F_safe = 0 (Vi phạm pH, Nhiệt độ, Bơm vừa chạy, Cooldown hoặc hết Quota)
    Stage1_TruthTableGate --> Stage2_VisionHungerCheck : F_safe = 1 và nguồn lệnh ADAPTIVE
    Stage1_TruthTableGate --> Direct_Dispense : F_safe = 1 và nguồn lệnh MANUAL / TIMER (bỏ qua camera)
    Direct_Dispense --> Cooldown_Lock : Xả đủ N xung hoặc STM32 từ chối (REJECTED_LOCAL)

    Idle_Waiting --> Emergency_Dispense : Chủ ao xác nhận Cho ăn khẩn cấp đủ 2 bước (bỏ qua bảng chân trị & hạn mức, ghi Audit Log)
    Emergency_Dispense --> Cooldown_Lock : Xả xong (tối đa emergency_max_pulses)

    Stage2_VisionHungerCheck --> Idle_Waiting : Mật độ tụ đàn thấp sau cửa sổ quan sát
    Stage2_VisionHungerCheck --> Idle_Waiting : Lỗi camera (CAMERA_ERROR)
    Stage2_VisionHungerCheck --> Stage3_MicroBaitTest : Phát hiện cá gom đàn tại vùng ăn

    Stage3_MicroBaitTest --> Cooldown_Lock : Cá bỏ qua mồi thử (Hủy ngay để bảo vệ nước)
    Stage3_MicroBaitTest --> Cooldown_Lock : Lỗi camera (CAMERA_ERROR)
    Stage3_MicroBaitTest --> Stage4_PulsedDispensing : Cá đớp mồi thử nhanh (Xác nhận đói thực sự)

    Stage4_PulsedDispensing --> Stage4_ObserveInterval : Hoàn tất 1 xung xả ngắn
    Stage4_ObserveInterval --> Stage4_PulsedDispensing : Cá vẫn quẫy ăn & Không có cám dư & Còn Quota
    Stage4_ObserveInterval --> Cooldown_Lock : Ngắt sớm (Đàn cá tản ra / Cám dư tích tụ) hoặc Đủ khẩu phần
    Stage4_ObserveInterval --> Cooldown_Lock : Lỗi camera (CAMERA_ERROR)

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

## B.4 Sơ Đồ Use Case UML & Sơ Đồ Hoạt Động (Use Case & Activity Diagrams)

Sơ đồ tại Mục 2.2 chỉ là sơ đồ tổng quan. Hai sơ đồ dưới đây vẽ đúng ký hiệu UML (tác nhân, use case hình elip, ranh giới hệ thống, quan hệ `<<include>>`, `<<extend>>` và tổng quát hóa tác nhân). Mermaid không có loại sơ đồ use case và activity, nên các sơ đồ này được vẽ bằng **PlantUML**; mã nguồn `.puml` và ảnh `.svg` nằm trong thư mục [`docs/diagrams/`](./diagrams).

### B.4.1 Use Case Của Người Nuôi

![Use case của Người nuôi](./diagrams/usecase-farmer.svg)

Các điểm cần chú ý:
- Ba use case xả thức ăn thường (thích ứng, lệnh tay, hẹn giờ) đều `<<include>>` use case **Kiểm tra cổng an toàn**. Riêng **Cho ăn khẩn cấp** không đi qua cổng này mà `<<include>>` **Xác nhận 2 bước & ghi Audit Log** (`FR-FEED-006`).
- **Ẩn thẻ** và **Tắt kênh cảm biến** là `<<extend>>` của **Tùy biến thẻ dashboard**, vì chúng là lựa chọn thêm trên cùng màn hình cấu hình.
- Bo mạch và Camera là tác nhân hệ thống (`<<system>>`).

### B.4.2 Use Case Của Quản Trị Viên Và Nhân Sự

![Use case của Quản trị viên và Nhân sự](./diagrams/usecase-staff.svg)

Năm vai trò nội bộ là tác nhân con của tác nhân trừu tượng **Nhân sự nội bộ** (quan hệ tổng quát hóa), nên đều thừa hưởng use case **Đăng nhập (theo vai trò)**.

### B.4.3 Sơ Đồ Hoạt Động: Một Lần Cho Ăn Với Mọi Nguồn Lệnh

![Activity một lần cho ăn](./diagrams/activity-feeding.svg)

Sơ đồ chia làn (swimlane) theo nơi xử lý: người nuôi hoặc bộ lập lịch, `svc-feeding-vision`, `svc-iot-device` và STM32. Mọi nguồn lệnh cuối cùng đều đi qua `svc-iot-device` rồi tới khóa an toàn cục bộ trên STM32 (`FR-DEV-004`); chỉ nhánh khẩn cấp bỏ qua bảng chân trị, nhưng vẫn bị giới hạn số xung và `hardware pulse timeout`.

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

### B.5.2 Sơ Đồ Lớp Theo Từng Microservice (Per-Service Class Diagrams)

**Quy ước chung cho cả 7 sơ đồ:**
- Mỗi sơ đồ chỉ chứa lớp **thuộc một service**. Khi cần nhắc tới đối tượng của service khác, lớp chỉ giữ **định danh** (ví dụ `ownerUserId: UUID`, `deviceMac: String`, `pondId: UUID`), không có đường quan hệ đối tượng vượt ranh giới service.
- Thông tin service khác cần dùng thường xuyên được lưu thành **bản sao cục bộ** (*projection*), cập nhật từ sự kiện trên `event-bus`, ví dụ `ThresholdProjection` trong `svc-iot-device`.
- Hành vi của firmware (ghi Flash, khóa an toàn cục bộ) **không** nằm trong các lớp phía server; xem sơ đồ mô-đun firmware ở cuối mục.
- Ký hiệu: `<<interface>>` là giao diện, `..|>` là hiện thực hóa, `*--` là hợp thành, `o--` là kết tập, `-->` là liên kết, `..>` là phụ thuộc.

**Bảng design pattern sử dụng:**

| Pattern | Service | Lớp minh họa | Lý do dùng |
|---------|---------|--------------|------------|
| Repository | Tất cả | `PondRepository`, `FeedingSessionRepository`… | Tách logic nghiệp vụ khỏi SQL, dễ thay bằng bản giả khi test. |
| Transactional Outbox | Các service phát sự kiện | `OutboxPublisher` | Ghi dữ liệu và sự kiện trong cùng một giao dịch, không mất sự kiện. |
| Factory Method | `svc-pond-config` | `PondProfileFactory` | Tạo cấu hình kênh mặc định khác nhau cho ao RAS, bể ươm, bể cảnh. |
| Adapter | `svc-iot-device` | `MqttDeviceGateway` hiện thực `DeviceGateway` | Che giấu chi tiết MQTT; test được bằng `FakeDeviceGateway`. |
| Observer (Pub/Sub) | `svc-iot-device` | `LiveTelemetryHub` | Đẩy số liệu tới mọi kết nối WebSocket đang xem cùng một ao. |
| State | `svc-feeding-vision`, `svc-commerce-ops` | `FeedingState` và các lớp con; `OrderState` | Mỗi giai đoạn cho ăn / trạng thái đơn hàng là một lớp, tránh khối `switch` lớn. |
| Strategy | `svc-feeding-vision`, `svc-notification`, `svc-identity` | `FeedingPolicy`, `NotificationSender`, `PasswordHasher` | Đổi cách xử lý theo nguồn lệnh / kênh gửi / thuật toán băm mà không sửa nơi gọi. |
| Proxy (Circuit Breaker) | `svc-ai-rag` | `CircuitBreakerSnapshotClient` | Bọc lời gọi sang `svc-iot-device`, trả bản sao gần nhất khi service kia lỗi. |
| Choreography Saga | `svc-commerce-ops` | `OrderSagaHandler` | Chuỗi duyệt đơn → đóng gói → lắp đặt chạy qua sự kiện, không khóa dữ liệu chéo service. |

#### (1) `svc-identity`

```mermaid
classDiagram
    class User {
        +UUID id
        +String email
        +String fullName
        +UserRole role
        +String passwordHash
        +boolean locked
    }
    class UserRole {
        <<enumeration>>
        CUSTOMER
        ADMIN
        WAREHOUSE
        DELIVERY
        MAINTENANCE
        SUPPORT
    }
    class AuthService {
        +login(email, password) TokenPair
        +refresh(refreshToken) TokenPair
        +stepUp(userId, password) StepUpToken
    }
    class PasswordHasher {
        <<interface>>
        +hash(raw) String
        +verify(raw, hash) boolean
    }
    class Argon2idHasher
    class JwtIssuer {
        +issueAccess(user) String
        +issueStepUp(user, ttlSeconds) String
    }
    class RefreshToken {
        +UUID id
        +UUID userId
        +String tokenHash
        +Instant expiresAt
        +revoke() void
    }
    class AuditLog {
        +UUID id
        +UUID actorUserId
        +String actionCode
        +String correlationId
        +Json detail
        +Instant loggedAt
    }
    class AuditEventConsumer {
        +onSensitiveActionPerformed(event) void
    }
    User --> UserRole
    AuthService --> PasswordHasher
    AuthService --> JwtIssuer
    AuthService --> RefreshToken
    Argon2idHasher ..|> PasswordHasher
    AuditEventConsumer --> AuditLog : ghi
```

#### (2) `svc-pond-config`

```mermaid
classDiagram
    class Pond {
        <<aggregate root>>
        +UUID id
        +UUID ownerUserId
        +String deviceMac
        +PondType pondType
        +String pondName
        +bindDevice(mac) void
        +hideWidget(channel) void
        +disableSensor(channel) void
        +updateThreshold(channel, rule) void
    }
    class SensorChannelConfig {
        +SensorType channelCode
        +boolean isHidden
        +boolean isSamplingEnabled
        +ThresholdRule threshold
        +Set~NotifyChannel~ notifyChannels
    }
    class ThresholdRule {
        <<value object>>
        +float min
        +float max
        +int holdSeconds
        +validate() void
    }
    class ActuatorConfig {
        +RelayType relayCode
        +List~TimerSchedule~ timers
    }
    class DashboardLayout {
        +List~WidgetCard~ widgets
        +moveAndResize(widgetId, x, y, w, h) void
    }
    class PondProfileFactory {
        +create(pondType, ownerUserId) Pond
    }
    class PondRepository {
        <<interface>>
        +findByIdAndOwner(id, ownerUserId) Pond
        +save(pond) void
    }
    class MacProjection {
        +String deviceMac
        +UUID ownerUserId
        +String lifecycleStatus
    }
    class OutboxPublisher {
        +append(event) void
    }
    Pond *-- "4" SensorChannelConfig
    Pond *-- "3" ActuatorConfig
    Pond *-- "1" DashboardLayout
    SensorChannelConfig *-- ThresholdRule
    PondProfileFactory ..> Pond : tạo
    PondRepository ..> Pond
    Pond ..> MacProjection : kiểm MAC hợp lệ
    Pond ..> OutboxPublisher : SensorMaskChanged, ThresholdUpdated
```

Lớp `SensorChannelConfig` chỉ **lưu** ngưỡng; phương thức so ngưỡng đã chuyển sang `ThresholdEvaluator` của `svc-iot-device`.

#### (3) `svc-iot-device`

```mermaid
classDiagram
    class DeviceRuntimeState {
        +String deviceMac
        +UUID pondId
        +uint8 adcMask
        +uint8 relayBitmap
        +boolean online
        +Instant lastHeartbeatAt
        +markOffline() void
    }
    class TelemetryIngestor {
        +onTelemetry(mac, record) void
        +onOfflineBatch(mac, records) void
    }
    class ThresholdProjection {
        +UUID pondId
        +SensorType channel
        +float min
        +float max
        +int holdSeconds
        +boolean samplingEnabled
    }
    class ThresholdEvaluator {
        +evaluate(pondId, channel, value, at) Optional~ThresholdBreached~
    }
    class DeviceGateway {
        <<interface>>
        +sendCommand(mac, command) void
    }
    class MqttDeviceGateway
    class FeederCommandHandler {
        +onFeedPulseRequested(event) void
        +onAck(mac, ack) void
    }
    class FeederCommand {
        +UUID commandId
        +FeedSource source
        +int pulseMs
        +int count
        +AckStatus ackStatus
        +int localMinterm
    }
    class LiveTelemetryHub {
        +subscribe(pondId, socket) void
        +publish(pondId, payload) void
    }
    class OtaService {
        +startJob(mac, releaseId) OtaJob
    }
    TelemetryIngestor --> ThresholdEvaluator
    ThresholdEvaluator --> ThresholdProjection
    TelemetryIngestor --> LiveTelemetryHub : Observer
    TelemetryIngestor --> DeviceRuntimeState
    MqttDeviceGateway ..|> DeviceGateway
    FeederCommandHandler --> DeviceGateway
    FeederCommandHandler *-- FeederCommand
    OtaService --> DeviceGateway
```

Đây là service **duy nhất** gửi lệnh xuống phần cứng (`CON-MICRO-003`).

#### (4) `svc-feeding-vision`

```mermaid
classDiagram
    class FeedingProfile {
        +UUID pondId
        +float dailyQuotaGrams
        +float usedTodayGrams
        +int cooldownMinutes
        +SafetyProfile safetyProfile
        +int emergencyMaxPulses
        +FeedingZone feedingZone
        +VisionThresholds visionThresholds
        +Instant visionVerifiedAt
        +boolean adaptiveEnabled
        +remainingQuota() float
        +changeFeedingZone(zone) void
        +confirmVisionCheck() void
        +enableAdaptive() void
        +onSensorMaskChanged(event) void
    }
    class FeedingZone {
        <<value object>>
        +float x
        +float y
        +float width
        +float height
        +contains(point) boolean
    }
    class VisionThresholds {
        <<value object>>
        +float schoolingStart
        +float schoolingHold
        +int maxBaitLeft
        +int residualStop
        +int baitWaitSeconds
        +int pulseWaitSeconds
    }
    class SafetyProfile {
        <<enumeration>>
        FULL
        NO_TEMP
        NO_PH
        NO_TEMP_NO_PH
        +dontCareVariables() Set~GateVariable~
    }
    class MintermMaskBuilder {
        +INVARIANT_MASK = 0x80808080
        +build(profile) uint32
        +validate(mask) void
    }
    class TruthTableSafetyGate {
        +uint32 allowedMintermMask
        +toMinterm(inputs) int
        +evaluate(inputs) GateDecision
    }
    class SafetyInputs {
        <<value object>>
        +boolean tempOk
        +boolean phOk
        +boolean pumpQuiet
        +boolean windowCooldownOk
        +boolean quotaOk
    }
    class FeedingSession {
        +UUID id
        +FeedSource source
        +FeedingState state
        +int minterm
        +int pulsesDispensed
        +transitionTo(state) void
    }
    class FeedingState {
        <<interface>>
        +onEnter(session) void
        +onEvent(session, event) void
    }
    class GateCheckState
    class VisionCheckState
    class MicroBaitState
    class PulsedMealState
    class CooldownState
    class FeedingPolicy {
        <<interface>>
        +start(session) void
    }
    class AdaptivePolicy
    class DirectPolicy
    class EmergencyPolicy
    class HungerDetector {
        <<interface>>
        +schoolingScore(frames, zone) float
        +residualPellets(frames, zone) int
    }
    class OnnxFishDetector
    FeedingProfile --> TruthTableSafetyGate
    FeedingProfile --> SafetyProfile
    FeedingProfile *-- FeedingZone
    FeedingProfile *-- VisionThresholds
    HungerDetector ..> FeedingZone
    MintermMaskBuilder ..> SafetyProfile
    TruthTableSafetyGate ..> MintermMaskBuilder : lấy mặt nạ
    TruthTableSafetyGate ..> SafetyInputs
    FeedingSession --> FeedingState
    GateCheckState ..|> FeedingState
    VisionCheckState ..|> FeedingState
    MicroBaitState ..|> FeedingState
    PulsedMealState ..|> FeedingState
    CooldownState ..|> FeedingState
    AdaptivePolicy ..|> FeedingPolicy
    DirectPolicy ..|> FeedingPolicy
    EmergencyPolicy ..|> FeedingPolicy
    AdaptivePolicy --> HungerDetector
    OnnxFishDetector ..|> HungerDetector
    DirectPolicy --> TruthTableSafetyGate
    AdaptivePolicy --> TruthTableSafetyGate
```

`MintermMaskBuilder` sinh mặt nạ từ hồ sơ an toàn theo luật "mọi biến bắt buộc bằng 1" và từ chối mặt nạ vi phạm `CON-ARCH-002`. `AdaptivePolicy` dùng cho chu trình 4 giai đoạn, `DirectPolicy` cho lệnh tay và hẹn giờ (qua cổng an toàn, bỏ camera), `EmergencyPolicy` cho `FR-FEED-006` (không dùng cổng an toàn, yêu cầu token `step_up`). Service này không có lớp nào kết nối MQTT; mọi xung được gửi bằng sự kiện `FeedPulseRequested`.

#### (5) `svc-ai-rag`

```mermaid
classDiagram
    class TrendForecaster {
        +onTelemetryIngested(event) void
        +forecast(pondId, channel) Forecast
    }
    class RagAssistant {
        +answer(userId, pondId, question) ChatResponse
    }
    class SopRetriever {
        +topK(queryEmbedding, k) List~SopChunk~
    }
    class PondSnapshotClient {
        <<interface>>
        +getSnapshot(pondId) PondSnapshot
    }
    class HttpSnapshotClient
    class CircuitBreakerSnapshotClient {
        -PondSnapshotClient inner
        -PondSnapshot lastKnown
        -BreakerState state
    }
    class LlmClient {
        <<interface>>
        +complete(prompt) String
    }
    RagAssistant --> SopRetriever
    RagAssistant --> PondSnapshotClient
    RagAssistant --> LlmClient
    HttpSnapshotClient ..|> PondSnapshotClient
    CircuitBreakerSnapshotClient ..|> PondSnapshotClient
    CircuitBreakerSnapshotClient o-- HttpSnapshotClient : bọc
```

#### (6) `svc-commerce-ops`

```mermaid
classDiagram
    class Order {
        +UUID id
        +UUID customerId
        +OrderState state
        +approve(adminId) void
        +markPacked() void
        +markInstalled() void
        +cancel(reason) void
    }
    class OrderState {
        <<interface>>
        +next(order, action) OrderState
    }
    class PendingState
    class ApprovedState
    class PackedState
    class InstallingState
    class InstalledState
    class DeviceInventoryItem {
        +String serialNumber
        +String macAddress
        +LifecycleStatus status
    }
    class PackingService {
        +scan(orderId, barcode) ScanResult
    }
    class InstallationTask {
        +UUID orderId
        +UUID technicianId
        +complete(checklist) void
    }
    class ServiceTicket {
        +UUID customerId
        +String deviceSerial
        +TicketType type
        +assign(staffId) void
        +escalateToMaintenance() void
    }
    class OrderSagaHandler {
        +onOrderApproved(e) void
        +onSerialPacked(e) void
        +onDeviceInstalled(e) void
    }
    Order --> OrderState
    PendingState ..|> OrderState
    ApprovedState ..|> OrderState
    PackedState ..|> OrderState
    InstallingState ..|> OrderState
    InstalledState ..|> OrderState
    PackingService --> DeviceInventoryItem
    PackingService ..> Order
    InstallationTask ..> Order : orderId
    OrderSagaHandler ..> Order
    ServiceTicket --> DeviceInventoryItem : serial
```

#### (7) `svc-notification`

```mermaid
classDiagram
    class AlertConsumer {
        +onThresholdBreached(e) void
        +onDeviceOffline(e) void
        +onWaterTrendWarning(e) void
    }
    class Alert {
        +UUID id
        +UUID pondId
        +AlertSource source
        +Severity severity
        +String message
    }
    class DedupPolicy {
        +shouldSend(alert) boolean
    }
    class NotificationSender {
        <<interface>>
        +send(recipient, alert) DeliveryResult
    }
    class WebPushSender
    class EmailSender
    class MessagingSender
    class SenderFactory {
        +forChannel(channel) NotificationSender
    }
    class Delivery {
        +DeliveryChannel channel
        +int retryCount
        +DeliveryStatus status
        +scheduleRetry() void
        +moveToDlq() void
    }
    AlertConsumer --> Alert
    AlertConsumer --> DedupPolicy
    AlertConsumer --> SenderFactory
    SenderFactory ..> NotificationSender
    WebPushSender ..|> NotificationSender
    EmailSender ..|> NotificationSender
    MessagingSender ..|> NotificationSender
    Alert *-- Delivery
```

`svc-notification` không so ngưỡng; nó chỉ nhận sự kiện cảnh báo đã được `svc-iot-device` hoặc `svc-ai-rag` quyết định.

#### (8) Mô-đun Firmware (C, không phải lớp server)

```mermaid
classDiagram
    class FeederInterlock {
        <<module stm32>>
        +uint32 allowedMintermMask
        +uint16 dailyPulseCap
        +uint16 pulsesToday
        +handleCommand(cmd) AckStatus
        -isDuplicate(commandId) bool
        -localMinterm() uint8
    }
    class PulseTimer {
        <<module stm32>>
        +start(pulseMs) void
        +onTimeout() void
    }
    class AdcSampler {
        <<module stm32>>
        +uint8 channelMask
        +applyMask(mask) void
        +latest(channel) Sample
    }
    class FlashRingBuffer {
        <<module esp32>>
        +append(record) bool
        +readBatch(max) Batch
        +release(seq) void
    }
    class OtaManager {
        <<module esp32>>
        +download(url, sha256) bool
        +switchPartition() void
        +confirmOrRollback() void
    }
    FeederInterlock --> AdcSampler
    FeederInterlock --> PulseTimer
```

Phương thức `bufferToFlash` của lớp `HardwareNode` cũ (bản v1.2) đã được chuyển về đây (`FlashRingBuffer`), vì đây là việc của firmware ESP32, không phải của service trên server.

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
        MQTT->>IoTSvc: Ghi iot_device_schema & ThresholdEvaluator vẫn so ngưỡng kênh TDS như bình thường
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
        MQTT-->>IoTSvc: ACK tới svc-iot-device, cập nhật trạng thái đồng bộ
        IoTSvc-->>UI: Đẩy trạng thái Disabled qua WebSocket (Gateway), kênh TDS không còn sinh cảnh báo
    end
```

### B.6.2 Sơ Đồ Tuần Tự Microservices: Chu Trình Cho Ăn Thích Ứng 4 Giai Đoạn (Bảng Chân Trị + CV + Micro-bait + Xả Xung)

Mọi lệnh xả đi theo đường `svc-feeding-vision` → `event-bus` → `svc-iot-device` → MQTT → bo mạch. `svc-feeding-vision` không kết nối MQTT (`CON-MICRO-003`), và bo mạch kiểm tra lại lệnh bằng khóa an toàn cục bộ (`FR-DEV-004`) trước khi đóng rơ-le.

```mermaid
sequenceDiagram
    participant Feed as svc-feeding-vision<br/>(Bộ điều phối + Cổng bảng chân trị)
    participant Cam as Camera IP / Media GW
    participant Bus as event-bus (RabbitMQ)
    participant IoT as svc-iot-device
    participant MQTT as mqtt-broker (Mosquitto)
    participant Node as STM32 + ESP32<br/>(Khóa cục bộ FR-DEV-004)

    Feed->>Feed: 1. Đến khung giờ: đọc bản sao telemetry (nhiệt độ, pH, bơm), Q_used, cooldown
    Feed->>Feed: Tính minterm k, tra bit k của allowed_minterm_mask
    alt F_safe = 0
        Feed->>Feed: Ghi phiên BLOCKED_SAFETY kèm minterm, kết thúc
    else F_safe = 1
        Cam->>Feed: 2. Chuỗi khung hình cửa sổ quan sát
        Feed->>Feed: Mật độ tụ đàn đạt ngưỡng -> thử mồi
        Feed->>Bus: 3. FeedPulseRequested {commandId, source: ADAPTIVE, pulseMs: micro-bait}
        Bus->>IoT: Tiêu thụ (lũy đẳng theo commandId)
        IoT->>MQTT: Publish aquacare/nodes/{mac}/commands
        MQTT->>Node: Lệnh FEEDER
        Node->>Node: Chống lặp, chạy lại bảng chân trị bằng số đo tại chỗ
        alt Bo mạch từ chối
            Node-->>MQTT: ACK REJECTED_LOCAL + minterm
            MQTT-->>IoT: ACK
            IoT->>Bus: FeedPulseResult {REJECTED_LOCAL}
            Bus->>Feed: Dừng phiên (BLOCKED_LOCAL)
        else Bo mạch cho phép
            Node->>Node: Đóng rơ-le, timer phần cứng tự ngắt
            Node-->>MQTT: ACK APPLIED
            MQTT-->>IoT: ACK
            IoT->>Bus: FeedPulseResult {APPLIED}
            Bus->>Feed: Đã nhả mồi thử
            Cam->>Feed: Quan sát phản ứng đớp mồi
            alt Cá thờ ơ
                Feed->>Feed: NO_APPETITE -> hủy chu trình, bật cooldown
            else Cá ăn hết mồi thử
                loop 4. Từng xung bữa chính đến khi no hoặc đủ khẩu phần
                    Feed->>Bus: FeedPulseRequested {source: ADAPTIVE, pulseMs: main}
                    Bus->>IoT: Tiêu thụ
                    IoT->>MQTT: Lệnh FEEDER
                    MQTT->>Node: Khóa cục bộ kiểm tra rồi xả 1 xung
                    Node-->>IoT: ACK qua MQTT
                    IoT->>Bus: FeedPulseResult
                    Bus->>Feed: Cộng vào Q_used
                    Cam->>Feed: Mật độ đàn cá & cám dư
                    opt Đàn cá tản ra HOẶC cám dư tích tụ HOẶC hết hạn mức
                        Feed->>Feed: Ngắt sớm (Early Satiation Shutoff), bật cooldown
                    end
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
| **BO-01** | Chuẩn hóa phần cứng Dual-MCU, cấu hình linh hoạt qua phần mềm không cần nạp lại firmware thủ công | `FR-POND-001`, `FR-POND-002`, `FR-POND-003`, `FR-POND-004`, `FR-DEV-001`, `FR-DEV-003`, `NFR-MAINT-001`, `NFR-USA-001`, `NFR-USA-002`, `NFR-PORT-001` |
| **BO-02** | Tách biệt `Hide` và `Disable`; kênh đã `Disable` không sinh cảnh báo nào | `FR-POND-002`, `FR-POND-003`, `FR-POND-004`, `FR-MON-001`, `FR-MON-002`, `NFR-PERF-001` |
| **BO-03** | Mọi lần xả tự động và lệnh tay thường đi qua bảng chân trị Decoder + OR gate (cả trên cloud và STM32) và trừ hạn mức; chỉ Cho ăn khẩn cấp được vượt, có xác nhận và nhật ký | `FR-FEED-001`, `FR-FEED-002`, `FR-FEED-003`, `FR-FEED-004`, `FR-FEED-005`, `FR-FEED-006`, `FR-DEV-001`, `FR-DEV-004`, `NFR-PERF-002`, `NFR-PERF-004`, `NFR-SEC-004` |
| **BO-04** | Chống chịu rớt mạng bằng bộ đệm Flash, cô lập lỗi phân tán Microservices và cập nhật firmware OTA an toàn có rollback | `FR-MON-001`, `FR-MON-002`, `FR-DEV-002`, `FR-DEV-003`, `FR-DEV-004`, `NFR-REL-001`, `NFR-REL-002`, `NFR-REL-003`, `NFR-REL-004`, `NFR-MAINT-002`, `NFR-MAINT-003`, `NFR-SEC-003`, `NFR-PERF-003` |
| **BO-05** | Dự báo sớm suy giảm chất lượng nước bằng Time-series ML và tư vấn kỹ thuật bằng RAG Chatbot | `FR-MON-002`, `FR-MON-003`, `FR-MON-004`, `NFR-PERF-002` |
| **BO-06** | Số hóa chuỗi thương mại điện tử và 5 cổng quản trị/nhân sự kèm phân quyền RBAC | `FR-AUTH-001`, `FR-COM-001`, `FR-COM-002`, `FR-OPS-001`, `FR-OPS-002`, `FR-OPS-003`, `FR-OPS-004`, `FR-ADM-001`, `NFR-SEC-001`, `NFR-SEC-002`, `NFR-SEC-004` |

## C.2 Truy Vết Từ Yêu Cầu Tới Kịch Bản Kiểm Thử (Requirement to Test Case Tracing)

> Các ca `TC-*` dưới đây được hiện thực và chạy ở **repo môn Kiểm chứng phần mềm**, theo quy trình tại [`workflow.md`](./workflow.md). Mỗi task kiểm thử trên Jira (label `kiem-chung`) ghi mã `TC-*` mà nó hiện thực.

| Mã yêu cầu | Mã ca kiểm thử (Test Cases) | Nội dung xác minh chính (Bao gồm kịch bản thuận & kịch bản âm/biên) |
|------------|-----------------------------|---------------------------------------------------------------------|
| **FR-AUTH-001** | `TC-AUTH-01`, `TC-AUTH-02` | Đăng nhập đúng điều hướng đúng 6 cổng vai trò; thử gọi API chéo vai trò hoặc đọc trộm ao của khách khác bị chặn `403`. |
| **FR-POND-001** | `TC-POND-01`, `TC-POND-02` | Tạo 2 hồ sơ ao (RAS & Bể ươm) dưới 1 tài khoản; thử gắn trùng 1 địa chỉ MAC cho 2 ao đang hoạt động bị từ chối. |
| **FR-POND-002** | `TC-POND-03`, `TC-POND-04` | Thêm, xóa, đổi cỡ, kéo thả thẻ widget trên Desktop & Mobile; tải lại trang xác nhận bố cục được khôi phục 100%. |
| **FR-POND-003** | `TC-POND-05`, `TC-POND-06`, `TC-POND-07`, `TC-POND-10` | Kiểm chứng `Hide` vẫn ghi DB và vẫn bắn cảnh báo; kiểm chứng `Disable` trên cổng rút đầu dò làm STM32 ngừng đọc ADC và không sinh cảnh báo giả; thử `Disable` khi thiết bị đang offline tự đồng bộ khi có mạng lại.; `Disable` kênh `TEMP`/`PH` phải hiện hộp thoại nêu rõ cổng an toàn sẽ bỏ kiểm tra nhiệt độ/pH, hủy thì kênh giữ nguyên. |
| **FR-POND-004** | `TC-POND-08`, `TC-POND-09` | Cài đặt ngưỡng độc lập giữa 2 ao; nhập ngưỡng `min >= max` hoặc ngoài dải vật lý bị chặn lỗi tại chỗ. |
| **FR-MON-001** | `TC-MON-01`, `TC-MON-02` | Đo độ trễ cập nhật số liệu mới `< 1s`; kiểm tra hiển thị biểu đồ lịch sử và mã lỗi đầu dò hỏng. |
| **FR-MON-002** | `TC-MON-03`, `TC-MON-04` | Giả lập pH vượt ngưỡng để xác minh thông báo Web/Email/Messaging và cơ chế chống gửi lặp liên tục. |
| **FR-MON-003** | `TC-MON-05`, `TC-MON-06` | Đưa chuỗi dữ liệu suy giảm dần vào mô hình Time-series ML để xác nhận phát cảnh báo sớm trước khi chạm ngưỡng; kiểm tra ao mới chưa đủ dữ liệu lịch sử. |
| **FR-MON-004** | `TC-MON-07`, `TC-MON-08` | Đặt câu hỏi xử lý nước, kiểm tra log xác nhận thông số ao hiện tại được tiêm tự động và có trích dẫn SOP; hỏi ngoài phạm vi không sinh thông tin bịa đặt. |
| **FR-FEED-001** | `TC-FEED-01`, `TC-FEED-02`, `TC-FEED-15`, `TC-FEED-16`, `TC-FEED-17` | Lưu hạn mức ngày, khung giờ, thời gian nghỉ; kiểm tra tự động reset bộ đếm hạn mức qua mốc ngày mới; lưu vùng ăn và ngưỡng khác nhau cho 2 ao, vùng ăn nằm ngoài hình hoặc ngưỡng ngược bị từ chối; chưa chạy thử đạt thì không bật được chế độ thích ứng, lệnh tay chạy thử vẫn bị chặn khi cổng an toàn không cho phép; đổi vùng ăn thì chế độ thích ứng tự tắt, lệnh tay và hẹn giờ vẫn chạy. |
| **FR-FEED-002** | `TC-FEED-03`, `TC-FEED-04`, `TC-FEED-14` | Chạy kiểm thử tự động đủ `4 × 32 = 128` dòng (4 hồ sơ an toàn) trên cả bản Python (cloud) và bản C (firmware), kết quả mong đợi sinh độc lập từ luật; kiểm tra fail-safe chặn cho ăn khi dữ liệu cảm biến của kênh đang bật bị cũ; `Disable` kênh `TEMP` có xác nhận thì hồ sơ chuyển sang `NO_TEMP`, hủy hộp thoại thì hồ sơ giữ `FULL`; mặt nạ có bit ngoài `0x80808080` bị từ chối. |
| **FR-FEED-003** | `TC-FEED-05`, `TC-FEED-06`, `TC-FEED-07` | Thử nghiệm trên bể thật: cá đói đớp mồi thử -> vào bữa chính; cá no bỏ qua mồi thử, viên mồi còn dưới đáy -> hủy ngay chu trình; máy cho ăn không nhả mồi -> hủy; mất luồng camera -> tự hủy an toàn, ghi `CAMERA_ERROR`. |
| **FR-FEED-004** | `TC-FEED-08`, `TC-FEED-09` | Xác nhận xả theo xung và ngắt sớm khi cá tản/cám dư dưới đáy vùng ăn; rút nguồn camera giữa bữa -> không phát thêm xung; rút mạng đột ngột giữa lúc xả để xác nhận hardware pulse timeout tự ngắt rơ-le. |
| **FR-FEED-005** | `TC-FEED-10`, `TC-FEED-11` | Đo độ trễ luồng video trực tiếp WebRTC `<= 2s`; rút nguồn camera kiểm tra thông báo mất tín hiệu. |
| **FR-FEED-006** | `TC-FEED-12`, `TC-FEED-13` | Khi pH mô phỏng ngoài ngưỡng, lệnh khẩn cấp đủ 2 bước vẫn xả đúng số xung và tạo đúng 1 bản ghi audit; hủy ở bước 1/2 hoặc sai mật khẩu thì không có xung nào; tài khoản không phải chủ ao bị `403`. |
| **FR-DEV-001** | `TC-DEV-01`, `TC-DEV-02`, `TC-DEV-10` | Bật/tắt thủ công bơm/sục khí phản hồi `< 1s`; ngắt WiFi xác minh lịch hẹn giờ sục khí cục bộ vẫn chạy đúng giờ; nút "Xả N xung" và lịch hẹn giờ cho ăn bị chặn khi pH ngoài ngưỡng hoặc hết hạn mức. |
| **FR-DEV-002** | `TC-DEV-03`, `TC-DEV-04` | Ngắt WiFi 30 phút cho lưu vào Flash rồi kết nối lại: kiểm tra `0%` mất bản ghi, không trùng lặp; tắt nguồn kiểm tra cảnh báo mất heartbeat `<= 90s`. |
| **FR-DEV-003** | `TC-DEV-05`, `TC-DEV-06` | Nâng cấp OTA bản firmware hợp lệ từ xa thành công; 10 lần nạp gói cố tình sai mã băm hoặc ngắt điện giữa chừng, cả 10 lần đều rollback hoặc giữ firmware cũ. |
| **FR-DEV-004** | `TC-DEV-07`, `TC-DEV-08`, `TC-DEV-09` | Publish thẳng lệnh FEEDER qua MQTT khi pH mô phỏng ngoài ngưỡng -> `REJECTED_LOCAL`; gửi trùng `command_id` -> chỉ 1 xung; `pulse_ms = 60000` -> rơ-le tự ngắt ở `max_pulse_ms`; lịch hẹn giờ lúc mất mạng khi đã chạm `daily_pulse_cap` -> không xả. |
| **FR-COM-001** | `TC-COM-01`, `TC-COM-02` | Đặt đơn mua gói phần cứng thành công; thử đặt vượt số lượng tồn kho bị chặn. |
| **FR-COM-002** | `TC-COM-03` | Tạo phiếu yêu cầu bảo hành gắn với thiết bị đã mua và kiểm tra dòng thời gian theo dõi. |
| **FR-OPS-001** | `TC-OPS-01`, `TC-OPS-02` | Nhân viên kho quét đúng mã vạch Serial/MAC hoàn tất đóng gói; quét sai loại thiết bị hoặc mã đã xuất bị báo lỗi đỏ tức thời. |
| **FR-OPS-002** | `TC-OPS-03` | KTV giao lắp cập nhật checklist lắp đặt trên di động và kích hoạt thời hạn bảo hành khi bàn giao. |
| **FR-OPS-003** | `TC-OPS-04`, `TC-OPS-05` | KTV bảo trì ghi biên bản sửa chữa/thay bo mạch mới; thử đóng phiếu khi bỏ trống nguyên nhân chẩn đoán bị từ chối. |
| **FR-OPS-004** | `TC-OPS-06` | Nhân viên CSKH nhận phiếu tư vấn, phản hồi khách hàng và chuyển tuyến sang phiếu bảo trì kỹ thuật. |
| **FR-ADM-001** | `TC-ADM-01`, `TC-ADM-02` | Admin nhập lô MAC mới (chặn MAC trùng), duyệt đơn, phân công giao lắp/bảo trì và đối chiếu số liệu bảng thống kê. |
| **NFR-REL-004** | `TC-MICRO-01`, `TC-MICRO-02` | Dừng hẳn container `svc-ai-rag` và `svc-commerce-ops` trong 10 phút: đếm telemetry mất (`0`) và lệnh rơ-le không có `ACK` (`0`); đo thời gian Circuit Breaker mở (`<= 2s`); phát lại 1.000 sự kiện trùng `event_id`, đếm bản ghi trùng (`0`). |
| **NFR-MAINT-003** | `TC-MICRO-03`, `TC-MICRO-04` | Triển khai lại 1 container trong khi probe 6 service còn lại mỗi giây: `0` lỗi ở các service còn lại; kiểm tra `/health/ready` và 20 giao dịch mẫu truy vết được qua `X-Correlation-ID`. |
| **NFR-PERF-001** | `TC-NFR-01` | Đo P95 độ trễ của 50 lệnh rơ-le (bấm trên web tới nhận `ACK`) và 100 mẫu telemetry (ESP32 gửi tới hiện trên UI), so với ngưỡng `< 1s`. |
| **NFR-PERF-002** | `TC-NFR-02` | Đo độ trễ video bằng cách quay đồng hồ bấm giây đặt trước camera và màn hình cùng lúc; đo FPS suy luận CV từ log; đo thời gian tải biểu đồ 24h và thời gian phản hồi đầu tiên của RAG. |
| **NFR-PERF-003** | `TC-NFR-03` | Chạy bộ giả lập 500 node MQTT và `k6` 50 người dùng ảo trong 15 phút; ghi số kết nối bị ngắt và tỷ lệ lỗi request. |
| **NFR-PERF-004** | `TC-NFR-04` | Đọc mức SRAM đỉnh và tải CPU trung bình qua log debug của STM32/ESP32 khi bật đủ 4 kênh và phiên MQTT TLS trong 1 giờ. |
| **NFR-SEC-001** | `TC-NFR-05` | Gọi API bằng JWT hết hạn, JWT sửa chữ ký -> `401`; bo mạch dùng sai thông tin xác thực MQTT bị Mosquitto từ chối kết nối. |
| **NFR-SEC-002** | `TC-NFR-06` | Gọi API chéo vai trò và chéo chủ ao -> `403`; dùng DB role của service A truy vấn schema của service B -> bị PostgreSQL từ chối (`permission denied`). |
| **NFR-SEC-003** | `TC-NFR-07` | Quét cổng dịch vụ công khai: không có cổng nhận kết nối không mã hóa; kiểm tra cột mật khẩu chỉ chứa băm Argon2id; nạp gói OTA sai chữ ký bị từ chối. |
| **NFR-SEC-004** | `TC-NFR-08` | Thực hiện 7 thao tác nhạy cảm (đăng nhập, gắn MAC, `Disable`, phát hành OTA, kích hoạt OTA, quét xuất kho, cho ăn khẩn cấp) và kiểm tra đủ 7 bản ghi audit; dùng role của service thử `UPDATE`/`DELETE` bảng audit -> bị từ chối. |
| **NFR-REL-001** | `TC-NFR-09` | Chạy liên tục 72 giờ với probe `/health/ready` mỗi 30 giây; một buổi diễn tập khôi phục từ `pg_dump`, bấm giờ RTO. |
| **NFR-REL-002** | `TC-NFR-10` | Ghi đủ 17.280 bản ghi vào bộ đệm Flash bằng chu kỳ lấy mẫu rút ngắn rồi đồng bộ; thêm 2 lần mất mạng thật 30 phút và 6 giờ; đếm bản ghi mất. |
| **NFR-REL-003** | `TC-NFR-11` | 10 lần ngắt nguồn/mạng đo thời gian chuyển `Offline`; 10 lần OTA lỗi kiểm tra rollback. |
| **NFR-USA-001** | `TC-NFR-12` | 5 người dùng thử chưa từng dùng hệ thống, bấm giờ 3 thao tác: tùy biến thẻ, chỉnh ngưỡng, `Disable` một kênh trống. |
| **NFR-USA-002** | `TC-NFR-13` | Chạy Lighthouse trên 6 cổng giao diện; rà danh mục thông báo lỗi xem có lộ mã lỗi thô không; kiểm tooltip `Hide`/`Disable`. |
| **NFR-MAINT-001** | `TC-NFR-14` | Chuyển một bo mạch từ cấu hình ao RAS (4 cảm biến) sang bể ươm (2 cảm biến) chỉ bằng giao diện web; `git diff` của mã nguồn web và firmware phải rỗng. |
| **NFR-MAINT-002** | `TC-NFR-15` | Đọc báo cáo coverage từ CI (JaCoCo cho Java, `pytest-cov` cho Python, Vitest cho frontend); chạy kiểm thử hợp đồng tự động đối chiếu các service với `contracts/openapi.yaml` và `contracts/asyncapi.yaml`. |
| **NFR-PORT-001** | `TC-NFR-16` | Chạy checklist chức năng cốt lõi trên Chrome, Edge, Firefox, Safari ở cả màn hình ngang và dọc. |

## C.3 Ma Trận Phụ Thuộc Giữa Các Yêu Cầu (Requirement Dependencies)

| Mã yêu cầu | Phụ thuộc vào (Depends On) | Là tiền đề cho (Depended By) |
|------------|----------------------------|------------------------------|
| **FR-AUTH-001** | – *(Yêu cầu nền tảng gốc)* | Toàn bộ các yêu cầu `FR-POND-*`, `FR-MON-*`, `FR-FEED-*`, `FR-DEV-*`, `FR-COM-*`, `FR-OPS-*`, `FR-ADM-001` |
| **FR-ADM-001** | `FR-AUTH-001` | `FR-POND-001` (danh mục MAC hợp lệ), `FR-OPS-001`, `FR-OPS-002`, `FR-OPS-003` |
| **FR-POND-001** | `FR-AUTH-001`, `FR-ADM-001` | `FR-POND-002`, `FR-POND-003`, `FR-POND-004`, `FR-MON-001`, `FR-FEED-001`, `FR-DEV-001` |
| **FR-POND-003** | `FR-POND-001` | `FR-MON-001`, `FR-MON-002`, `FR-FEED-002` |
| **FR-POND-004** | `FR-POND-001` | `FR-MON-002`, `FR-MON-003`, `FR-FEED-002` |
| **FR-MON-001** | `FR-POND-001`, `FR-POND-003` | `FR-MON-002`, `FR-MON-003`, `FR-MON-004`, `FR-FEED-002` |
| **FR-FEED-001** | `FR-POND-001` | `FR-FEED-002`, `FR-FEED-003`, `FR-FEED-004` |
| **FR-FEED-002** | `FR-POND-003`, `FR-POND-004`, `FR-MON-001`, `FR-FEED-001` | `FR-FEED-003`, `FR-DEV-001` (nhánh máy cho ăn), `FR-DEV-004` |
| **FR-FEED-006** | `FR-AUTH-001`, `FR-FEED-001`, `FR-DEV-004` | – |
| **FR-DEV-004** | `FR-FEED-001`, `FR-FEED-002`, `FR-POND-004` | `FR-FEED-003`, `FR-FEED-004`, `FR-FEED-006` |
| **FR-FEED-003** | `FR-FEED-001`, `FR-FEED-002`, `FR-FEED-005` | `FR-FEED-004` |
| **FR-COM-001** | `FR-AUTH-001` | `FR-ADM-001`, `FR-OPS-001`, `FR-COM-002` |
| **FR-OPS-001** | `FR-COM-001`, `FR-ADM-001` | `FR-OPS-002`, `FR-COM-002` |
| **FR-COM-002** | `FR-AUTH-001`, `FR-OPS-001` | `FR-OPS-003`, `FR-OPS-004` |

---

# Phụ Lục D: Thông Tin Bổ Trợ (Supporting Information)

## D.1 Xác Nhận Thống Nhất Của Nhóm (Team Sign-Off)

SRS do nhóm tự thống nhất, không cần Giảng viên hướng dẫn phê duyệt. Mỗi thành viên ký xác nhận đã đọc và đồng ý với phần mình phụ trách.

| Thành viên | Vai trò trong Dự án (Nhóm 6 Thành viên) | Chữ ký xác nhận | Ngày xác nhận |
|------------------------|------------------------------------------|-----------------|----------------|
| Thành viên `M1` – Trưởng nhóm Dự án | Project Manager & Kiến trúc sư Hệ thống | _________________ | ___ / ___ / 2026 |
| Thành viên `M2` & `M3` – Khối Nhúng & IoT | Kỹ sư Phần cứng/STM32 (`M2`) & Kỹ sư ESP32/OTA/Streaming (`M3`) | _________________ | ___ / ___ / 2026 |
| Thành viên `M4` & `M5` – Khối AI & Cloud/Dashboard | Kỹ sư AI/CV/RAG (`M4`) & Kỹ sư Core Services/Dashboard Người nuôi (`M5`) | _________________ | ___ / ___ / 2026 |
| Thành viên `M6` – Khối Cổng Vận hành & QA | Kỹ sư Frontend Cổng Nhân sự/Admin & Trưởng nhóm Kiểm thử QA | _________________ | ___ / ___ / 2026 |

## D.2 Quy Trình Quản Lý Thay Đổi Yêu Cầu (Change Request Process)

Mọi đề xuất điều chỉnh, bổ sung hoặc lược bỏ yêu cầu đối với tài liệu SRS này trong suốt **8 Sprint liên tiếp (mỗi Sprint kéo dài đúng 1 tuần, tổng cộng 8 tuần)** phải tuân theo quy trình kiểm soát thay đổi 4 bước trong khung Agile Scrum:
1. **Ghi nhận Phiếu Yêu cầu Thay đổi (Change Request - CR):** Nêu rõ mã yêu cầu bị ảnh hưởng (`FR-XXX` / `NFR-XXX`), microservice chịu tác động, mã công việc WBS liên quan, lý do kỹ thuật và mức độ ưu tiên.
2. **Phân tích Tác động Liên Dịch vụ (Cross-Service Impact Analysis):** Đánh giá đồng thời ảnh hưởng tới bo mạch phần cứng chuẩn hóa, hợp đồng OpenAPI/AsyncAPI, lược đồ cô lập của từng microservice, phân công RACI của 6 thành viên và quỹ thời gian của các Sprint 1 tuần còn lại.
3. **Thẩm định và Thống nhất Hàng Tuần:** Các thay đổi ảnh hưởng đến giao diện phần cứng, hợp đồng API/Event liên dịch vụ hoặc mục tiêu cốt lõi (`Must`) phải được Trưởng nhóm (`M1`) chốt tại buổi **Sprint Review / Sprint Planning hằng tuần**, sau khi hỏi ý kiến các thành viên có phần việc bị ảnh hưởng (người giữ vai trò `A` hoặc `C` trong RACI).
4. **Cập nhật Truy vết & Phiên bản Hợp đồng:** Cập nhật mã phiên bản trong bảng *Lịch sử sửa đổi*, phiên bản API (`/api/v1`...), đồng bộ lại Ma trận Truy vết Yêu cầu (Phụ lục C), WBS và bộ kiểm thử hợp đồng tương ứng.

## D.3 Danh Mục Tham Số Hiệu Chuẩn Thực Nghiệm (Empirical Calibration Tracking)

Các ngưỡng tham số vận hành dưới đây đã được thiết lập giá trị mặc định an toàn trong phần mềm để triển khai ngay và sẽ được tinh chỉnh thêm bằng số liệu thực nghiệm trên hai bể mẫu ở **Sprint 5 – Sprint 6 (Tuần 5–6)** và **Sprint 7 (Tuần 7)**:

| Mã hạng mục | Mô tả tham số hiệu chuẩn thực nghiệm | Phụ trách | Trạng thái hiện tại |
|-------------|--------------------------------------|-----------|---------------------|
| **CAL-001** | Thời lượng xung mồi thử vi lượng (`Micro-bait pulse`) và hệ số quy đổi thời gian quay động cơ sang gam thức ăn theo kích cỡ hạt cám. | `M2` (STM32) & `M4` (`svc-feeding-vision`) | Đã có cấu hình mặc định (`500 ms` cho mồi thử, cho phép hiệu chuẩn trên UI tại `FR-FEED-001`) – Đo kiểm thực tế ở **Sprint 5 (Tuần 5)**. |
| **CAL-002** | Ngưỡng mật độ tụ đàn cá (`schooling_score`) và ngưỡng số lượng hạt thức ăn dư dưới đáy vùng ăn để kích hoạt ngắt sớm. | `M4` (`svc-feeding-vision`) | Giá trị mặc định đặt bằng biến môi trường trên container AI, mỗi ao chỉnh riêng được theo `FR-FEED-001`. Mức khởi điểm đề xuất, **chưa đo trên bể**: bắt đầu thử mồi khi `schooling_score >= 0.5`, ngắt khi `< 0.3`; mồi thử đạt khi còn tối đa `1` viên; ngắt bữa chính khi dư từ `3` viên – Tinh chỉnh trên tập dữ liệu bể RAS và bể ươm ở **Sprint 5 – Sprint 7 (Tuần 5–7)**. |
| **CAL-003** | Độ dài cửa sổ thời gian tĩnh sau khi tắt máy bơm nước (`PUMP_QUIET` stabilization delay) trước khi đánh giá hình ảnh camera qua mặt nước. | `M2` (Nhúng) & `M6` (QA) | Đã đặt mặc định cơ sở `120 giây` trong cấu hình ao – Xác nhận thực nghiệm độ lặng mặt nước ở **Sprint 7 (Tuần 7)**. |
| **CAL-004** | Độ dài xung tối đa `max_pulse_ms`, hạn mức xung ngày `daily_pulse_cap` trên STM32 và số xung tối đa mỗi lệnh khẩn cấp `emergency_max_pulses`. | `M2` (STM32) & `M4` (`svc-feeding-vision`) | Mặc định `max_pulse_ms = 3000 ms`, `emergency_max_pulses = 10`; `daily_pulse_cap` quy đổi từ hạn mức gam theo hệ số của `CAL-001` – Đo kiểm ở **Sprint 5 (Tuần 5)**. |
| **CAL-005** | Cửa sổ xác nhận mồi thử và khoảng nghỉ sau mỗi xung bữa chính, đủ để viên thức ăn chìm tới đáy và cá tiêu thụ. | `M4` (`svc-feeding-vision`) | Mỗi ao chỉnh riêng được theo `FR-FEED-001`. Mức khởi điểm đề xuất, **chưa đo trên bể**: `20 giây` cho mồi thử, `15 giây` cho mỗi xung bữa chính – Đo thời gian chìm và thời gian ăn ở **Sprint 5 (Tuần 5)**. |
