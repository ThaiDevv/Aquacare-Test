# Báo Cáo Kiểm Định Chất Lượng Tài Liệu SRS (Validation Report)

**Dự án:** AquaCare – Nền tảng IoT và Thị giác máy tính có thể cấu hình hỗ trợ giám sát, cho ăn thích ứng và quản lý thiết bị trong nuôi trồng thủy sản  
**Tài liệu được kiểm định:**
- Tài liệu Đặc tả Yêu cầu Phần mềm: [SRS.md](file:///home/ngnsusinn/coding/aquacare-oosd/docs/SRS.md) (Phiên bản 1.2)
- Tài liệu Phân tích Yêu cầu & User Stories: [requirements-analysis.md](file:///home/ngnsusinn/coding/aquacare-oosd/docs/requirements-analysis.md) (Phiên bản 1.2)
- Cấu trúc Phân rã Công việc (8 Sprint × 1 Tuần / 6 Thành viên): [WBS.md](file:///home/ngnsusinn/coding/aquacare-oosd/docs/WBS.md) (Phiên bản 1.1)
- Ma trận Phân công Trách nhiệm: [RACI-matrix.md](file:///home/ngnsusinn/coding/aquacare-oosd/docs/RACI-matrix.md) (Phiên bản 1.1)  
**Bộ tiêu chuẩn đối chiếu:** IEEE Std 830-1998, Tiêu chuẩn Kiến trúc Microservices (DDD Bounded Contexts, Database-per-Service, Outbox/Saga, Circuit Breaker, OpenTelemetry), PMI PMBOK (WBS 100% Rule & RACI) & Agile Scrum 1-Week Sprint  
**Ngày kiểm định:** 12/12/2026

---

## 1. Danh Mục Kiểm Tra Độ Đầy Đủ Của SRS (SRS Completeness Checklist)

### Chương 1: Giới thiệu (Introduction)
- [x] **1.1** Mục đích tài liệu và 5 nhóm độc giả mục tiêu được nêu rõ ràng.
- [x] **1.2** Phạm vi được xác định rõ kèm tên sản phẩm song ngữ Việt – Anh.
- [x] **1.2** Danh sách 6 mục tiêu hệ thống (`BO-01` đến `BO-06`) được định danh rõ.
- [x] **1.2** Các lợi ích kinh tế – kỹ thuật được mô tả cụ thể.
- [x] **1.3** Toàn bộ thuật ngữ chuyên ngành (`Hide`, `Disable`, `Micro-bait`, `Dual-MCU`, `RAG`...) được định nghĩa trong bảng thuật ngữ và Phụ lục A.
- [x] **1.3** Tất cả từ viết tắt (`ADC`, `MAC`, `MCU`, `MQTT`, `OTA`, `RAS`, `RBAC`, `SOP`, `SRS`, `TDS`) được giải nghĩa đầy đủ.
- [x] **1.4** Danh mục tài liệu tham chiếu (`REF-001` đến `REF-008`, bao gồm cả WBS & RACI) có đầy đủ tiêu đề, phiên bản và nguồn ban hành.
- [x] **1.5** Cấu trúc tổ chức toàn bộ tài liệu (Chương 1–3 và Phụ lục A–D) được tóm tắt mạch lạc.

### Chương 2: Mô tả Tổng quan (Overall Description)
- [x] **2.1.1** Ngữ cảnh hệ thống được mô tả chi tiết kèm Sơ đồ Ngữ cảnh (System Context Diagram) bằng Mermaid.
- [x] **2.1.2** Các giao diện kết nối hệ thống (`SYS-INT-001` đến `SYS-INT-006`) được nhận diện đầy đủ.
- [x] **2.1.3** Yêu cầu giao diện người dùng (độ phân giải Desktop/Mobile, trình duyệt hỗ trợ, chuẩn WCAG 2.1 AA) được quy định rõ.
- [x] **2.1.4** Giao diện phần cứng (STM32 + ESP32, 4 cổng cảm biến, 3 rơ-le, đầu cắm phân cực, Camera IP, máy quét mã vạch) được liệt kê đầy đủ.
- [x] **2.1.5** Giao diện phần mềm (SPA React/TypeScript, `api-gateway`, 7 container Microservices, PostgreSQL Multi-Schema, MQTT Broker & Event Bus, Media Gateway, Toolchain C/C++) được đặc tả rõ.
- [x] **2.1.6** Giao diện truyền thông Bắc – Nam (`HTTPS/WSS` qua Gateway) và Đông – Tây (`REST/gRPC` + `Async Event Bus` theo chuẩn OpenAPI 3.1 / AsyncAPI 2.6, gắn `X-Correlation-ID`) được quy định chi tiết.
- [x] **2.1.7 & 2.1.8** Ràng buộc bộ nhớ nhúng (phân vùng OTA kép, Flash buffer `>= 1 MB`) và 4 chế độ vận hành / lắp đặt hiện trường được mô tả đầy đủ.
- [x] **2.2** Tóm tắt 10 nhóm chức năng sản phẩm (`F-001` đến `F-010`) kèm sơ đồ tổng quan chức năng theo tác nhân.
- [x] **2.3** Định nghĩa đầy đủ 6 nhóm người dùng (User Classes) và 3 chân dung người dùng điển hình (Personas).
- [x] **2.4** Các ràng buộc an toàn, kiến trúc Microservices cô lập dữ liệu, nhân sự (6 thành viên `M1`–`M6`) và tiến độ (**8 tuần = 8 Sprint × 1 tuần/Sprint**, 2 kịch bản ao thực nghiệm) được ghi nhận nhất quán.
- [x] **2.5** Danh sách giả định (`A-001` đến `A-004`) kèm đánh giá tác động nếu sai được lập đầy đủ.
- [x] **2.5** Danh sách phụ thuộc hệ thống (`D-001` đến `D-004`) được nhận diện rõ ràng.

### Chương 3: Yêu cầu Chi tiết (Specific Requirements)
- [x] **3.1** Chi tiết hóa toàn bộ giao diện bên ngoài: 12 giao diện UI (`UI-001..012`), 8 giao diện phần cứng (`HW-001..008`), 7 giao diện phần mềm (`SW-001..007`) và 6 giao diện truyền thông (`COM-001..006`).
- [x] **3.2** Đặc tả đầy đủ **24 yêu cầu chức năng (`FR`)** trải đều trên 6 phân hệ nghiệp vụ, bao phủ 100% nội dung đề cương dự án.
- [x] **3.2** Mỗi `FR` có mã định danh duy nhất theo quy ước phân hệ (`FR-AUTH-*`, `FR-POND-*`, `FR-MON-*`, `FR-FEED-*`, `FR-DEV-*`, `FR-COM-*`, `FR-OPS-*`, `FR-ADM-*`).
- [x] **3.2** Mỗi `FR` được gán độ ưu tiên MoSCoW kết hợp mức rủi ro (`P1–P3`).
- [x] **3.2** Mỗi `FR` có đầy đủ Đầu vào, Các bước xử lý, Đầu ra, Xử lý lỗi/ngoại lệ và Tiêu chí nghiệm thu kiểm thử được.
- [x] **3.3.1** Yêu cầu hiệu năng (`NFR-PERF-001..004`) có chỉ số định lượng rõ ràng (`< 1.0s` MQTT, `<= 2.0s` WebRTC, `500 nodes`, `< 75%` SRAM).
- [x] **3.3.2** Yêu cầu bảo mật (`NFR-SEC-001..004`) bao phủ Xác thực, Phân quyền RBAC/RLS, Mã hóa TLS/SHA-256 OTA và Audit Log.
- [x] **3.3.3** Yêu cầu độ tin cậy (`NFR-REL-001..004`) định lượng rõ Uptime `>= 99.5%`, đệm Flash `>= 72h` (`0%` mất dữ liệu), phát hiện offline `<= 90s`, `100%` rollback OTA và **cô lập lỗi Microservices (Circuit Breaker `<= 2s`, Idempotency `0%` trùng bản ghi)**.
- [x] **3.3.4** Yêu cầu tính khả dụng (`NFR-USA-001..002`) định lượng thời gian cấu hình `<= 3 phút` và Lighthouse Accessibility `>= 90/100`.
- [x] **3.3.5 & 3.3.6** Yêu cầu khả năng bảo trì (`NFR-MAINT-001..003` – `0` dòng code sửa khi đổi kịch bản ao, `100%` test bảng chân trị & Contract Testing, triển khai độc lập từng Docker container `0s` gián đoạn, `100%` Healthcheck & `X-Correlation-ID` Tracing) và tính khả chuyển (`NFR-PORT-001`).
- [x] **3.4** Các ràng buộc thiết kế (`CON-HW-001..002`, `CON-ARCH-001`, `CON-MICRO-001..002`, `CON-TECH-001..002`, `CON-METH-001`) có lý do kỹ thuật đi kèm.
- [x] **3.5** Đặc tả đầy đủ yêu cầu Cơ sở dữ liệu **Schema/Database-per-Service** (7 schema cô lập + bảng `outbox_events`), Quốc tế hóa (Việt – Anh, UTC+7, đơn vị đo) và Pháp lý/Bảo hành.

### Các Phụ lục (Appendices)
- [x] **Phụ lục A:** Bảng thuật ngữ chuyên ngành hoàn chỉnh (bao gồm cả thuật ngữ Microservices: Bounded Context, Circuit Breaker, Database-per-Service, Saga & Outbox).
- [x] **Phụ lục B:** Đầy đủ bộ mô hình phân tích, Microservices & OOSD (**14 sơ đồ Mermaid trong `SRS.md`**, gồm Context Microservices, High-level & Detailed Use Case, DFD Mức 0 & DFD Mức 1 cô lập 7 kho dữ liệu, Bounded-Context ERD không nối FK chéo dịch vụ, 3 State Machines, Sơ đồ Kiến trúc Container Microservices & Observability, Domain Class Diagram và 3 Sequence Diagrams qua Gateway/Event Bus).
- [x] **Phụ lục C:** Ma trận truy vết yêu cầu 3 chiều hoàn chỉnh (`BO -> FR/NFR`, `FR/NFR -> Test Cases`, `Requirement Dependencies`).
- [x] **Phụ lục D:** Khung phê duyệt của các bên liên quan (Sign-off), Quy trình quản lý thay đổi (Change Request) và Theo dõi tham số hiệu chuẩn thực nghiệm (không còn mục `TBD` bỏ trống).

---

## 2. Kiểm Định Chất Lượng Yêu Cầu Theo Chuẩn SMART & INVEST

### 2.1 Đánh giá tiêu chí SMART trên tập Yêu cầu (`24 FR` & `18 NFR`)
- [x] **S – Specific (Cụ thể):** Sử dụng nhất quán cấu trúc mệnh lệnh bắt buộc *"Hệ thống phải..."*; phân định rạch ròi vai trò tác nhân (6 vai trò người dùng), ranh giới 7 microservices và tách biệt rõ `Hide` (ẩn UI tại `svc-pond-config`) với `Disable` (phát sự kiện Outbox xuống `svc-iot-device` để tắt ADC phần cứng).
- [x] **M – Measurable (Đo lường được):** Mọi NFR và tiêu chí nghiệm thu FR đều gắn ngưỡng kiểm chứng định lượng (`< 1s` độ trễ IoT, `<= 2s` luồng video & ngắt Circuit Breaker, `32/32` tổ hợp bảng chân trị, `0%` mất bản ghi offline trong 72h, `0s` downtime dịch vụ khác khi deploy lẻ 1 container).
- [x] **A – Achievable (Khả thi):** Kiến trúc tách tải suy luận CV/ML sang 2 container chuyên dụng (`svc-feeding-vision`, `svc-ai-rag`), giữ vi điều khiển STM32/ESP32 nhẹ và ổn định; phân tách 7 schema độc lập trên PostgreSQL/Supabase.
- [x] **R – Relevant (Phù hợp mục tiêu):** 100% yêu cầu đều liên kết trực tiếp tới ít nhất một trong 6 mục tiêu nghiệp vụ (`BO-01`..`BO-06`), không có yêu cầu thừa ngoài phạm vi đề tài.
- [x] **T – Time-bound (Gắn mốc thời gian & ưu tiên):** Phân loại MoSCoW rõ ràng và khớp trực tiếp với lộ trình **8 tuần = 8 Sprint × 1 tuần/Sprint** cùng 8 cột mốc nghiệm thu hàng tuần (`MS-01`..`MS-08`) trong WBS.

### 2.2 Đánh giá tiêu chí INVEST trên 20 User Stories (trong `requirements-analysis.md`)
- [x] **I – Independent:** Các User Stories (`US-01` đến `US-20`) được chia tách theo từng lát cắt giá trị và Bounded Context độc lập.
- [x] **N – Negotiable:** Mô tả tập trung vào nhu cầu và giá trị người dùng mà không khóa cứng chi tiết giao diện cấp thấp.
- [x] **V – Valuable:** Mỗi câu chuyện đều nêu rõ mệnh đề mục đích (*"để..."*) giải quyết nỗi đau thực tế của hộ nuôi hoặc nhân sự vận hành.
- [x] **E – Estimable:** Đủ rõ về hợp đồng OpenAPI/AsyncAPI và ranh giới phần cứng – microservice để ước lượng chính xác theo quỹ 1.200 giờ công trong **8 Sprint 1 tuần**.
- [x] **S – Small:** Kích thước tinh gọn để hoàn thành, đóng gói Docker và demo ngay trong từng **Sprint 1 tuần**.
- [x] **T – Testable:** Ánh xạ 1-1 hoặc 1-nhiều sang các `FR` và ca kiểm thử `TC-XXX` tại Phụ lục C.2.

---

## 3. Kiểm Định Ma Trận Truy Vết & Tính Nhất Quán Tài Liệu

- [x] **Truy vết mục tiêu kinh doanh:** Cả 6 mục tiêu `BO-01..BO-06` đều có tập yêu cầu `FR` và `NFR` hiện thực hóa; `0` yêu cầu mồ côi (orphan requirements).
- [x] **Truy vết kiểm thử:** Toàn bộ `24/24 FR` và tập `NFR` đều được ánh xạ tới các ca kiểm thử cụ thể (`TC-AUTH-*` đến `TC-NFR-*`), bao gồm cả kịch bản lỗi/biên (rớt WiFi, sai mã băm OTA, cá bỏ ăn mồi thử, quét sai mã vạch kho, truy cập trái quyền).
- [x] **Kiểm tra phụ thuộc & không mâu thuẫn:** Đồ thị phụ thuộc tại Phụ lục C.3 là đồ thị có hướng không chu trình (DAG), xuất phát từ `FR-AUTH-001` và `FR-ADM-001`; không có yêu cầu trùng lặp hay xung đột logic.
- [x] **Kiểm định Tiêu chuẩn Kiến trúc Microservices:**
  - **Bounded Contexts & API Gateway:** Phân tách rõ `api-gateway`, `event-bus` và 7 dịch vụ vi mô (`svc-identity`, `svc-pond-config`, `svc-iot-device`, `svc-feeding-vision`, `svc-ai-rag`, `svc-commerce-ops`, `svc-notification`).
  - **Database/Schema-per-Service:** Cô lập 7 schema PostgreSQL riêng biệt; loại bỏ 100% truy vấn `JOIN` và khóa ngoại vật lý xuyên dịch vụ trong cả DFD Mức 1 lẫn ERD (`Phụ lục B.1.2 & B.2`).
  - **Event-Driven, Resilience & Observability:** Đặc tả đầy đủ **Transactional Outbox**, **Choreography Saga**, **Circuit Breaker**, **Idempotency + DLQ**, đóng gói **Stateless Docker Containers**, `/health` endpoints và truy vết **`X-Correlation-ID` (OpenTelemetry)**.
- [x] **Kiểm tra kỹ thuật tự động:**
  - Số lượng mục `TBD` tồn đọng trên toàn bộ 5 tài liệu: **`0`**
  - Số lượng `FR` thiếu trong Ma trận Truy vết (RTM): **`0`**
  - Kiểm tra cú pháp và trích dẫn nhãn trên toàn bộ **18 sơ đồ Mermaid** (14 trong `SRS.md`, 3 trong `WBS.md`, 1 trong `RACI-matrix.md`): **Hợp lệ 100%**.
- [x] **Kiểm định WBS & RACI theo Chu kỳ 8 Sprint × 1 Tuần (Nhóm 6 Thành viên):**
  - **Quy tắc 100% WBS & Cân bằng giờ công:** 8 gói lớn / 29 gói công việc thực thi trải đều qua **8 Sprint 1 tuần (`Sprint 1` – `Sprint 8`)**, bao phủ trọn vẹn `24/24 FR`, `18/18 NFR` và toàn bộ sản phẩm bàn giao; tổng nỗ lực khớp chính xác **`1.200 giờ công`** (`200 giờ/thành viên × 6 thành viên`, tương đương `25 giờ/Sprint/người × 8 Sprint`).
  - **Quy tắc RACI chuẩn PMI:** `29/29` hạng mục WBS đều có **duy nhất 01 người chịu trách nhiệm giải trình (`A`)** và ít nhất 01 người trực tiếp thực thi (`R`), đồng bộ tần suất nghi thức Scrum 1 tuần ở Bảng RACI Quản trị.

---

## 4. Chấm Điểm Tổng Hợp Theo Thang Đánh Giá Chuẩn

### 4.1 Điểm Độ Đầy Đủ (Completeness Score)

| Phần tài liệu | Trọng số chuẩn | Mức độ hoàn thành | Điểm quy đổi |
|---------------|----------------|-------------------|--------------|
| 1. Giới thiệu (Introduction) | 10% | 100% | 10.0% |
| 2. Mô tả Tổng quan (Overall Description) | 20% | 100% | 20.0% |
| 3.2 Yêu cầu Chức năng (Functional Requirements – 24 FRs) | 35% | 100% | 35.0% |
| 3.3 Yêu cầu Phi chức năng & Ràng buộc (18 NFRs + 8 Constraints) | 25% | 100% | 25.0% |
| Phụ lục A, B, C, D (Glossary, 14 sơ đồ OOSD/Microservices, RTM, Supporting) | 10% | 100% | 10.0% |
| **Tổng điểm Độ đầy đủ (Completeness Score)** | **100%** | — | **100.0%** |

### 4.2 Điểm Chất Lượng Đặc Tả (Quality Score)

| Tiêu chí chất lượng | Trọng số chuẩn | Tỷ lệ đạt | Điểm quy đổi | Ghi chú đánh giá |
|---------------------|----------------|-----------|--------------|------------------|
| Tuân thủ SMART & INVEST | 30% | 100% | 30.0% | Toàn bộ FR/NFR rõ ràng, định lượng và kiểm thử được. |
| Khả năng truy vết (Traceability) | 25% | 100% | 25.0% | Khép kín 3 chiều `BO <-> FR/NFR <-> TC` và đồ thị phụ thuộc. |
| Tính nhất quán (Consistency) | 20% | 100% | 20.0% | Đồng bộ thuật ngữ, mã ID, ERD, Class Diagram và Sequence Diagram. |
| Độ rõ ràng & trực quan (Clarity) | 15% | 100% | 15.0% | Văn phong kỹ thuật chuẩn xác, 18 sơ đồ Mermaid trên toàn bộ hồ sơ. |
| Xác nhận ký duyệt của Stakeholder | 10% | 50% | 5.0% | Đã thống nhất phạm vi từ Đề cương & lập bảng ký duyệt D.1, chờ chữ ký nghiệm thu chính thức của Hội đồng/GVHD. |
| **Tổng điểm Chất lượng (Quality Score)** | **100%** | — | **95.0%** | **Xếp loại: Xuất sắc (Excellent: 90–100%) – Sẵn sàng trình phê duyệt** |

---

## 5. Kết Luận Kiểm Định

Bộ tài liệu Phân tích Yêu cầu và SRS của hệ thống **AquaCare** đạt **100% về độ đầy đủ cấu trúc IEEE 830** và **95.0% về điểm chất lượng tổng hợp** (mức *Excellent – Sẵn sàng phê duyệt*). Tài liệu đã sẵn sàng làm cơ sở nền tảng cho giai đoạn Thiết kế chi tiết hướng đối tượng (OOSD), phát triển phần cứng Dual-MCU STM32 + ESP32, xây dựng ứng dụng React/Supabase, huấn luyện mô hình AI/CV và kiểm thử nghiệm thu trên 2 kịch bản ao thực nghiệm.
