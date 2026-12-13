# Báo Cáo Rà Soát Bộ Tài Liệu AquaCare (Review Checklist)

**Dự án:** AquaCare – Nền tảng IoT và Thị giác máy tính có thể cấu hình hỗ trợ giám sát, cho ăn thích ứng và quản lý thiết bị trong nuôi trồng thủy sản  
**Phiên bản báo cáo:** 2.0 (thay thế bản 1.2)  
**Ngày rà soát:** 13/12/2026  
**Người rà soát:** Trần Văn Thái (trưởng nhóm) – rà soát nội bộ (SRS không cần Giảng viên hướng dẫn phê duyệt)  
**Tài liệu được rà soát:**
- [SRS.md](./SRS.md) v1.3
- [requirements-analysis.md](./requirements-analysis.md) v1.3
- [WBS.md](./WBS.md) v1.2
- [RACI-matrix.md](./RACI-matrix.md) v1.2
- [`contracts/openapi.yaml`](../contracts/openapi.yaml) và [`contracts/asyncapi.yaml`](../contracts/asyncapi.yaml) v0.1.0
- Sơ đồ PlantUML trong [`docs/diagrams/`](./diagrams)

---

## 1. Vì Sao Viết Lại Báo Cáo Này

Bản 1.2 tự chấm `100%` độ đầy đủ và `95% – Excellent`, đánh dấu đạt mọi mục. Khi đối chiếu lại thì có ít nhất ba câu không đúng sự thật:

- Báo cáo ghi "toàn bộ NFR đã ánh xạ tới ca kiểm thử", nhưng 16/18 NFR bị gộp chung vào một dòng `TC-NFR-01..06`, không rõ ca nào kiểm yêu cầu nào.
- Báo cáo ghi "`0` yêu cầu mồ côi", nhưng 4 NFR (`NFR-PERF-003`, `NFR-USA-002`, `NFR-MAINT-002`, `NFR-PORT-001`) không gắn với mục tiêu nghiệp vụ nào.
- Báo cáo ghi "Hợp lệ 100%" cho các sơ đồ Mermaid, trong khi không có dấu vết là đã chạy công cụ kiểm tra nào.

Vì vậy bản 2.0 **bỏ hoàn toàn phần chấm điểm**, chỉ ghi: mục nào đạt, mục nào chưa, bằng chứng là gì và kiểm bằng cách nào.

**Quy ước trạng thái:** ✅ Đạt | 🟡 Đạt một phần | ❌ Chưa đạt | ⏳ Chờ quyết định

---

## 2. Các Phép Kiểm Tự Động Đã Chạy

| Phép kiểm | Công cụ | Kết quả |
|-----------|---------|---------|
| Đếm yêu cầu | Script Python đọc tiêu đề `####` trong SRS | 26 FR, 18 NFR, 10 ràng buộc `CON-*` |
| Mỗi FR có đủ 5 phần (Đầu vào, Xử lý, Đầu ra, Xử lý lỗi, Tiêu chí nghiệm thu) | Script Python | 26/26 FR đủ 5 phần |
| Mỗi FR/NFR có ít nhất 1 ca kiểm thử riêng trong Phụ lục C.2 | Script Python | 26/26 FR, 18/18 NFR; 75 mã ca kiểm thử, không trùng mã |
| Mỗi FR/NFR gắn với ít nhất 1 mục tiêu `BO-*` trong Phụ lục C.1 | Script Python | 44/44 (đã sửa 4 NFR mồ côi của bản cũ) |
| Tổng giờ WBS | Script Python cộng từng dòng lá, từng gói và cột tổng | 30 việc lá; mỗi gói khớp tổng của các việc con; mỗi người `200h`, tổng `1.200h` |
| RACI: đúng 1 `A` mỗi dòng, ít nhất 1 `R` | Script Python | 30/30 dòng hợp lệ; bảng thống kê Mục 5.1 được đếm lại bằng script |
| Liên kết trong các file Markdown | Script Python (kiểm `file:///` và đường dẫn tương đối tồn tại) | 0 liên kết `file:///`; mọi liên kết tương đối trỏ tới file có thật |
| Cú pháp 25 sơ đồ Mermaid (20 trong SRS, 3 trong WBS, 1 trong RACI, 1 trong README) | `@mermaid-js/mermaid-cli` 11.4.2, render ra ảnh | 25/25 render được (lần đầu 1 sơ đồ lỗi do dấu `;`, đã sửa) |
| 3 sơ đồ PlantUML (2 use case, 1 activity) | PlantUML 1.2024.7 | Render được ra `.svg`, đã xem lại ảnh |
| Hợp đồng OpenAPI | `@redocly/cli` 1.25.0 `lint` | 0 lỗi, 19 cảnh báo văn phong (thiếu license, server là localhost, một số operation chưa khai báo mã 4xx, tag chưa có mô tả) |
| Hợp đồng AsyncAPI | `@asyncapi/parser` 3.2.2 | Parse thành công, 0 lỗi, 18 channel; cảnh báo thiếu `messageId` (trường tùy chọn) |

---

## 3. Checklist Nội Dung

### 3.1 Khóa an toàn cho ăn (phần dễ bị hỏi nhất khi bảo vệ)

| # | Hạng mục | Trạng thái | Bằng chứng / ghi chú |
|---|----------|:----------:|----------------------|
| 1 | Lệnh tay và lệnh hẹn giờ cho máy cho ăn không đi vòng qua cổng an toàn | ✅ | `FR-DEV-001` bước 3–4: mọi lệnh FEEDER đi qua `svc-feeding-vision`, chạy bảng chân trị, trừ hạn mức. |
| 2 | Có đường cho ăn khẩn cấp, tách riêng, xác nhận 2 bước, ghi nhật ký | ✅ | `FR-FEED-006`, `US-21`, `UI-006`, `TC-FEED-12/13`. |
| 3 | `BO-03` không còn mâu thuẫn với các FR | ✅ | `BO-03` ghi rõ ngoại lệ duy nhất là cho ăn khẩn cấp. |
| 4 | Lệnh xả chỉ đi qua `svc-iot-device`, không service nào khác publish MQTT | ✅ | `CON-MICRO-003`, sơ đồ tuần tự B.6.2, ACL ghi trong `asyncapi.yaml`. |
| 5 | STM32 có khóa an toàn cục bộ được đặc tả bằng FR riêng | ✅ trên giấy | `FR-DEV-004`, `TC-DEV-07/08/09`. Chưa có firmware để chạy thử. |
| 6 | Bảng chân trị "Decoder + OR" có ý nghĩa thật, không chỉ là một cổng AND | ✅ trên giấy | Nhóm chọn **4 hồ sơ an toàn** theo cảm biến được lắp (`FR-FEED-002`): `FULL` $\{m_{31}\}$, `NO_TEMP` $\{m_{15}, m_{31}\}$, `NO_PH` $\{m_{23}, m_{31}\}$, `NO_TEMP_NO_PH` $\{m_7, m_{15}, m_{23}, m_{31}\}$. Bất biến `CON-ARCH-002`: thời gian nghỉ, hạn mức, độ lặng mặt nước luôn bắt buộc, mặt nạ luôn nằm trong `0x80808080`. Bài test thành 128 dòng (`TC-FEED-03`, `TC-FEED-14`). Các mặt nạ được tính lại bằng script. |

### 3.2 Kiến trúc microservices

| # | Hạng mục | Trạng thái | Bằng chứng / ghi chú |
|---|----------|:----------:|----------------------|
| 7 | Supabase không còn mâu thuẫn với quy tắc "chỉ đi qua gateway" | ✅ | Supabase chỉ dùng như PostgreSQL được host sẵn (`SW-ENV-003`, `SW-002`); realtime qua WebSocket của `svc-iot-device` do Kong proxy (`FR-MON-001`); phân quyền trong từng service (`NFR-SEC-002`). Cô lập schema làm bằng DB role + `GRANT`, không phải RLS. |
| 8 | Công nghệ đã chốt, không còn dạng "A/B/C" | ✅ | Spring Boot (Java 21), FastAPI, Kong, RabbitMQ, Mosquitto, PostgreSQL 15 (`CON-TECH-001`, `SW-ENV-002..008`). |
| 9 | Mỗi việc chỉ có một service làm chủ: so ngưỡng cảnh báo | ✅ | `svc-pond-config` lưu ngưỡng, `svc-iot-device` so ngưỡng, `svc-notification` chỉ gửi tin (`FR-MON-002`). |
| 10 | Sơ đồ lớp không nối đối tượng xuyên service | ✅ | Phụ lục B.5.2: 7 sơ đồ riêng + 1 sơ đồ mô-đun firmware; tham chiếu chéo chỉ bằng ID. |
| 11 | Có hợp đồng OpenAPI/AsyncAPI như README đã hứa | 🟡 | Đã có bản khung hợp lệ trong `contracts/`. Chưa có kiểm thử hợp đồng tự động chạy trong CI. |

### 3.3 Mô hình UML theo yêu cầu môn OOSD

| # | Hạng mục | Trạng thái | Bằng chứng / ghi chú |
|---|----------|:----------:|----------------------|
| 12 | Sơ đồ use case đúng ký hiệu UML (include, extend, tổng quát hóa) | ✅ | Phụ lục B.4.1, B.4.2 (PlantUML). |
| 13 | Activity diagram | ✅ | Phụ lục B.4.3 (PlantUML, chia làn theo service). |
| 14 | Sơ đồ lớp theo từng service có design pattern | ✅ | Phụ lục B.5.2 kèm bảng 9 pattern và lý do dùng. |
| 15 | Sơ đồ tuần tự, máy trạng thái, ERD, DFD | ✅ | Phụ lục B.1–B.3, B.6, đã cập nhật theo các thay đổi trên. |

### 3.4 Chỉ tiêu đo được

| # | Hạng mục | Trạng thái | Bằng chứng / ghi chú |
|---|----------|:----------:|----------------------|
| 16 | Các chỉ tiêu không đo được trong đồ án đã được ghi rõ cách đo hoặc hạ thành mục tiêu thiết kế | ✅ | Uptime 99,5% → chạy liên tục 72 giờ + diễn tập khôi phục (`NFR-REL-001`); 500 node → 500 node giả lập (`NFR-PERF-003`); "0 giây downtime" → 0 lỗi ở các service còn lại (`NFR-MAINT-003`); "loại bỏ 100% cảnh báo giả" → 0 cảnh báo từ kênh đã `Disable` trong 1 giờ thử (`BO-02`). |
| 17 | Mỗi NFR có ca kiểm thử riêng nói rõ cách kiểm | ✅ | Phụ lục C.2: `TC-NFR-01` đến `TC-NFR-16`, cộng `TC-MICRO-01..04`. |
| 18 | Các ca kiểm thử đã được chạy | ❌ | Chưa có hệ thống để chạy. Đây là việc của Sprint 5–7. |

### 3.5 Kế hoạch và hồ sơ

| # | Hạng mục | Trạng thái | Bằng chứng / ghi chú |
|---|----------|:----------:|----------------------|
| 19 | Lệch tiến độ so với Đề cương được giải thích | ✅ | Nhóm xác nhận học phần có 8 tuần; lý do nén từ 14 tuần ghi ở SRS 2.4.3, WBS Mục 1, README Mục 6.1. |
| 20 | Khối lượng `25 giờ/tuần/người` khả thi | 🟡 | Vẫn là rủi ro. Đã thêm thứ tự cắt giảm phạm vi nếu trễ (WBS Mục 7, rủi ro 4). |
| 21 | WBS có việc mua linh kiện, bể, cá, camera | ✅ | `WBS 1.5` ở Sprint 1, giờ được lấy bù từ `5.1`, `6.4`, `7.2`, `8.1`. |
| 22 | Danh sách thành viên có họ tên và MSSV | 🟡 | Đủ 6 người trong README Mục 7. Mới gán `M1` = Trần Văn Thái; `M2`–`M6` chờ chốt ở Sprint Planning 1. |
| 23 | Lịch sử phiên bản trung thực | ✅ | Ba bản nháp cùng ngày 12/12 đã gộp thành một dòng "1.0 – 1.2"; bản 1.3 ghi ngày 13/12. |
| 24 | Liên kết, tên thư mục đúng với repo trên GitHub | ✅ | Đã đổi 11 liên kết `file:///home/...` sang liên kết tương đối. Tên repo thật là `ngnsusinn/aquacare-oosd` (các tên cũ `oosd`, `aquacare` chỉ là đường chuyển hướng), nên sơ đồ thư mục giữ `aquacare-oosd/` như bản gốc. |

---

## 4. Việc Còn Tồn Đọng

| Ưu tiên | Việc | Người chịu trách nhiệm | Hạn đề xuất |
|:-------:|------|------------------------|-------------|
| 1 | Gán `M2`–`M6` cho từng thành viên, cập nhật README và RACI. | `M1` | Sprint Planning 1 |
| 2 | Mỗi thành viên đọc lại phần mình phụ trách và giải thích được mọi con số trong đó (giờ công, ngưỡng, chỉ tiêu). | Cả nhóm | Cuối Sprint 1 |
| 3 | Đưa lệnh lint OpenAPI/AsyncAPI và kiểm thử hợp đồng vào CI. | `M1`, `M6` | Sprint 2 |
| 4 | Bổ sung license, mô tả tag và mã lỗi 4xx còn thiếu trong `openapi.yaml`. | `M1` | Sprint 2 |
