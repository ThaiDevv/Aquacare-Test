# Kế hoạch kiểm thử tổng thể AquaCare

| Mục | Giá trị |
|---|---|
| Phiên bản | 0.3 (bản nháp chờ duyệt) |
| Ngày soạn | 26/12/2026 |
| Mốc yêu cầu | SRS v1.6, openapi 0.2.1, asyncapi 0.2.0, lấy ở repo OOSD nhánh `sprint-2`, commit `ac557ba` |
| Mốc mã đã đọc | Repo này: `de674fc`. Repo OOSD: nhánh `sprint-2` tới commit `b9e1c40` |
| Người duyệt, ngày duyệt | Để trống tới khi nhóm duyệt |

Cấu trúc tham khảo ISO/IEC/IEEE 29119-3. Tài liệu này không tuyên bố đạt chuẩn đó.

**Cách ghi nguồn.** Mỗi nguồn SRS và hợp đồng, ví dụ [SRS:754](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L754), là liên kết tới đúng dòng đó trên repo OOSD ở commit mốc. Bản trong repo này còn cũ (SRS v1.4, hợp đồng 0.1.0) nên số dòng không khớp. `WBS:269` là dòng 269 của [docs/WBS.md](../WBS.md), `workflow:93` là dòng 93 của [docs/workflow.md](../workflow.md).

**Tài liệu đi kèm:** [kế hoạch theo tuần, Jenkins, SonarQube, vai trò](WEEKLY-PLAN.md) · [thiết kế unit test](UNIT-TESTS.md) · [báo cáo tuần 1](weekly/week-01.docx) · [báo cáo tuần 2](weekly/week-02.docx) · [cách đọc, dữ liệu và thủ tục chung](test-cases/README.md) · [ma trận truy vết](TRACEABILITY.md) · [quy ước hồ sơ và CSV](README.md). Sau mỗi lần sửa, chạy `python3 tests/tools/check_test_cases.py`.

**Khác với bản 0.2:** chọn SonarQube và Jenkins; đổi nhịp tuần; thêm kế hoạch tuần, danh mục unit test và báo cáo tuần.

**Khác với bản 0.1:** đổi mốc sang SRS v1.6 theo quyết định của nhóm; thêm 10 nhóm ca; thêm vấn đề [V-30](#v-30) đến [V-58](#v-58); cập nhật hiện trạng và nghi vấn lỗi.

**Mục lục:** [1. Mục tiêu](#1-mục-tiêu) · [2. Phạm vi](#2-phạm-vi) · [3. Hiện trạng](#3-hiện-trạng-ngày-26122026) · [4. Quyết định đã chốt](#4-quyết-định-đã-chốt) · [5. Rủi ro](#5-phân-tích-rủi-ro) · [6. Chiến lược](#6-chiến-lược) · [7. Task nào cần kiểm thử](#7-loại-task-nào-cần-kiểm-thử) · [8. Môi trường và dữ liệu](#8-môi-trường-công-cụ-dữ-liệu) · [9. Điều kiện](#9-điều-kiện-bắt-đầu-tạm-dừng-tiếp-tục-kết-thúc) · [10. Lỗi](#10-quản-lý-lỗi) · [11. Chỉ số](#11-chỉ-số-và-mục-tiêu-bao-phủ) · [12. Lịch](#12-lịch-smoke-test-và-hồi-quy) · [13. Go/no-go](#13-danh-sách-kiểm-tra-trước-phát-hành) · [14. Vai trò](#14-vai-trò) · [15. Nghi vấn lỗi](#15-nghi-vấn-lỗi-trong-code-hiện-có) · [16. Vấn đề cần chốt](#16-vấn-đề-cần-chốt)

## 1. Mục tiêu

1. Chứng minh máy cho ăn không xả khi điều kiện không an toàn, từ mọi nguồn lệnh trừ lệnh khẩn cấp đã xác nhận hai bước.
2. Chứng minh người dùng này không xem hoặc điều khiển được ao của người khác.
3. Kiểm đủ 26 yêu cầu chức năng (FR) và 18 yêu cầu phi chức năng (NFR) của SRS v1.6, có truy vết tới 78 mã `TC-*`.
4. Phát hiện lỗi sớm trong từng sprint, không dồn tới Sprint 7.
5. Cho nhóm số liệu để quyết định phát hành hay chưa.

## 2. Phạm vi

### Trong phạm vi

| Thành phần | Nội dung kiểm |
|---|---|
| 5 service Spring Boot, 2 service FastAPI | Nghiệp vụ, API, sự kiện, phân quyền, CSDL riêng từng service |
| Kong, RabbitMQ, Mosquitto, PostgreSQL | Định tuyến, TLS, ACL, hàng đợi lỗi, quyền schema, sao lưu |
| Web React | 6 cổng vai trò, dashboard, cho ăn, video, cửa hàng |
| Firmware STM32 và ESP32 | Khóa an toàn cục bộ, đo, đệm Flash, hẹn giờ, OTA |
| Camera Tapo C222 và mô hình thị giác | Luồng video, đếm cá, đếm cám chìm ở đáy |
| VPS, tên miền, trạm chuyển tiếp camera | Triển khai, TLS, độ trễ thật |
| CSDL, Docker, CI, bộ giả lập | Nhóm [INFRA](test-cases/INFRA.md), vì SRS chưa có mã ca cho phần này |
| Bộ giả lập | Đúng hợp đồng MQTT, vì phần lớn ca chạy trên nó |

### Ngoài phạm vi

| Nội dung | Lý do |
|---|---|
| Tải hàng nghìn node, uptime theo tháng | SRS ghi là mục tiêu thiết kế, không đo trong đồ án ([SRS:1321](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1321), [SRS:1386](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1386)) |
| Hai bo mạch thật chạy cùng lúc | Chỉ có 1 bo. Ao thứ hai dùng giả lập |
| Độ chính xác hóa học của đầu dò pH, TDS | Phụ thuộc hiệu chuẩn cảm biến. Chỉ kiểm việc hệ thống xử lý giá trị đo |
| Sức khỏe và tăng trưởng của cá theo thời gian dài | Thuộc thực nghiệm thủy sản, không phải kiểm thử phần mềm |
| Chứng nhận an toàn điện | Không có phòng thử nghiệm. Nhóm chỉ đo và ghi biên bản |
| Ứng dụng di động gốc | SRS chỉ yêu cầu web |
| Bảo mật nội bộ của Tapo, nhà cung cấp VPS, dịch vụ gửi tin | Ngoài quyền kiểm soát. Chỉ kiểm phần tích hợp |

## 3. Hiện trạng ngày 26/12/2026

### Yêu cầu

Đếm từ SRS v1.6: 26 FR, 18 NFR, 78 mã `TC-*`: AUTH 2, POND 10, MON 8, FEED 17, DEV 10, COM 3, OPS 6, ADM 2, MICRO 4, NFR 16. Bản v1.4 trong repo này có 75 mã, thiếu [TC-FEED-15](test-cases/FEED.md#tc-feed-15), [TC-FEED-16](test-cases/FEED.md#tc-feed-16), [TC-FEED-17](test-cases/FEED.md#tc-feed-17).

Nhóm INFRA có thêm 12 mã do nhóm kiểm thử đặt, không thuộc SRS.

### Tính năng

| Thành phần | Có trong repo này | Đã merge ở OOSD `sprint-2`, chờ đồng bộ | Chưa có |
|---|---|---|---|
| `svc-identity` | Khung, health check | Đăng ký, đăng nhập, làm mới, đăng xuất, step-up, nhật ký kiểm toán (OOP-26) | Quản lý tài khoản nhân viên |
| `svc-pond-config` | Khung, health check | Hồ sơ ao, gắn và gỡ MAC (OOP-28) | Bố cục thẻ, `Hide`/`Disable`, ngưỡng |
| `svc-iot-device` | Nhận telemetry, lưu CSDL, WebSocket, phát sự kiện | Ánh xạ MAC sang ao, phát hiện offline (OOP-29) | Lịch sử đo, rơ-le, lệnh cho ăn, đồng bộ bù, OTA |
| `svc-feeding-vision`, `svc-ai-rag` | Health check, nối CSDL | Không thêm | Toàn bộ nghiệp vụ |
| `svc-commerce-ops`, `svc-notification` | Khung, health check | Không thêm | Toàn bộ nghiệp vụ |
| Kong | Định tuyến | Kiểm JWT, giới hạn tốc độ, CORS theo nguồn (OOP-27) | TLS với chứng chỉ thật trên VPS |
| Web | Khung 6 cổng, thẻ pH | Không thêm | Đăng nhập và tạo ao đang kiểm thử (OOP-30), phần còn lại chưa có |
| Mosquitto, RabbitMQ, CSDL | TLS cho MQTT, 7 schema, 7 role | Không thêm | Quyền MQTT theo MAC ở `infra/`, Media Gateway, sao lưu |
| Firmware | Chưa có thư mục `firmware/` | Không thêm | Toàn bộ, OOP-31 đến OOP-33 đang chờ hoặc đang làm |
| Phần cứng | Sơ đồ, danh sách linh kiện | Không thêm | Rơ-le, tải và nguồn chưa mua; chưa đo điện |
| Bộ giả lập | Gửi telemetry, heartbeat, giả mất mạng | Không thêm | Nhận lệnh, trả ACK, đồng bộ bù (OOP-36) |

### Bộ ca đã thiết kế

| Nhóm | Mã `TC-*` | Số ca | P1 | P2 | P3 | Sẵn sàng | Chờ đồng bộ | Chờ tính năng | Chờ thiết bị | Chờ chốt yêu cầu |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [AUTH](test-cases/AUTH.md) | 2 | 34 | 23 | 11 | 0 | 0 | 26 | 8 | 0 | 3 |
| [POND](test-cases/POND.md) | 10 | 57 | 39 | 15 | 3 | 0 | 15 | 42 | 2 | 1 |
| [MON](test-cases/MON.md) | 8 | 63 | 41 | 21 | 1 | 7 | 0 | 56 | 3 | 5 |
| [FEED](test-cases/FEED.md) | 17 | 151 | 84 | 63 | 4 | 0 | 0 | 151 | 8 | 41 |
| [DEV](test-cases/DEV.md) | 10 | 68 | 51 | 15 | 2 | 0 | 5 | 63 | 19 | 0 |
| [COM](test-cases/COM.md) | 3 | 21 | 12 | 9 | 0 | 0 | 0 | 21 | 0 | 3 |
| [OPS](test-cases/OPS.md) | 6 | 31 | 23 | 6 | 2 | 0 | 0 | 31 | 1 | 15 |
| [ADM](test-cases/ADM.md) | 2 | 13 | 10 | 3 | 0 | 0 | 0 | 13 | 0 | 6 |
| [MICRO](test-cases/MICRO.md) | 4 | 19 | 16 | 3 | 0 | 7 | 6 | 12 | 0 | 1 |
| [NFR](test-cases/NFR.md) | 16 | 56 | 41 | 13 | 2 | 7 | 9 | 44 | 12 | 9 |
| [INFRA](test-cases/INFRA.md) | 12 | 42 | 36 | 6 | 0 | 14 | 9 | 24 | 8 | 0 |
| **Tổng** | **90** | **555** | **376** | **165** | **14** | **35** | **70** | **465** | **53** | **84** |

Một ca có thể chờ nhiều điều kiện cùng lúc nên tổng các cột bên phải lớn hơn số ca. Chưa ca nào được chạy.

### Ca kiểm thử đã có từ trước

| Nhánh | Hồ sơ | Số mã ca |
|---|---|---:|
| `sprint-1` | OOP-14 đến OOP-22 (kiểm OOP-1 đến OOP-9) | 114 |
| `sprint-2` | OOP-47 (15 ca), OOP-48 (17 ca), OOP-49 (10 ca), OOP-50 (10 ca), OOP-61 (31 ca) | 83 |

Các ca này dùng mã `TC-OOP*`, `TC-DB-*`. Hồ sơ cũ giữ nguyên. [TRACEABILITY.md](TRACEABILITY.md#5-hồ-sơ-kiểm-thử-đã-có) nối chúng với yêu cầu của SRS.

### Jira

Đọc được project OOP, chỉ đọc. Có 61 issue, trong đó 14 task `kiem-chung`. Chưa có task nào cho nhóm FEED (trừ camera và dữ liệu ảnh), COM, OPS, gửi thông báo, dự báo và trợ lý. Chưa thấy task kiểm thử cho OOP-31 đến OOP-34 ([V-26](#v-26)). Danh sách task nối với từng yêu cầu ở [TRACEABILITY.md](TRACEABILITY.md).

## 4. Quyết định đã chốt

Các quyết định này ưu tiên hơn tài liệu cũ. Cột phải là chỗ cần sửa ở repo OOSD. Kế hoạch này không sửa các file đó.

| Mã | Quyết định | Tài liệu còn ghi khác |
|---|---|---|
| D-01 | Cám chìm, camera từ trên xuống, đếm cám dư ở đáy | Không còn. SRS v1.6 đã sửa ([SRS:358](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L358)). Bản v1.4 trong repo này còn ghi cám nổi tới lần đồng bộ sau |
| D-02 | Camera Tapo C222 | `hardware/component-selection.md:13` và `hardware/review.md:28` còn để ngỏ C200 hay C222. Cần đối chiếu tem máy với chuẩn IP66 ([SRS:211](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L211)) và 1080p 15–30 fps ([SRS:404](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L404)) |
| D-03 | 1 bo mạch thật, ao thứ hai dùng giả lập | [SRS:1320](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1320) ghi 2 bo thật. `WBS:133` ghi 02+ bộ PCB |
| D-04 | Phần mềm chạy trên giả lập trước, phần cứng thật sau | Không trái |
| D-05 | OTA nằm trong phạm vi | [SRS:347](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L347) và `WBS:269` cho cắt `FR-DEV-003` khi trễ |
| D-06 | Chạy trên VPS, có tên miền và TLS, camera qua trạm chuyển tiếp | [SRS:1320](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1320) đo trên một máy Docker Compose. [openapi:18](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L18) chỉ có `localhost` |
| D-07 | Nhập MAC là dùng được, tài khoản MQTT cấp tự động | `infra/mosquitto/docker-entrypoint.sh:16` tạo một tài khoản chung từ `.env` |
| D-08 | SRS v1.6, openapi 0.2.1, asyncapi 0.2.0 là mốc của mọi ca ([V-01](#v-01)) | Repo này còn SRS v1.4 và hợp đồng 0.1.0 |

Quy trình ghi lỗi: [docs/testing/README.md](README.md#ghi-nhận-và-bàn-giao-lỗi) (cập nhật 26/12/2026) được ưu tiên. `workflow:42`, `workflow:86` và `workflow:93` còn ghi tạo Bug ngay trong sprint phát hiện lỗi, cần sửa ở OOSD cho khớp.

## 5. Phân tích rủi ro

Điểm = khả năng (1–5) × tác động (1–5). Từ 15 là **Rất cao**, 10–14 là **Cao**, 5–9 là **Trung bình**, dưới 5 là **Thấp**. Điểm là đánh giá ban đầu của người soạn, nhóm rà lại đầu mỗi sprint.

| Mã | Rủi ro | KN | TĐ | Điểm | Vì sao | Cách kiểm |
|---|---|:-:|:-:|:-:|---|---|
| R-01 | **Truy cập chéo ao**: xem hoặc điều khiển ao người khác | 4 | 5 | 20 | Bản trong repo này chỉ kiểm có token ở WebSocket (N-01, OOSD đã sửa). MQTT dùng chung một tài khoản (N-04) | Mỗi endpoint có ca 401 và 403 bằng tài khoản chủ ao khác. Thử ở cả REST, WebSocket, MQTT, video: [TC-AUTH-02](test-cases/AUTH.md#tc-auth-02), [TC-NFR-06](test-cases/NFR.md#tc-nfr-06), [TC-INFRA-06](test-cases/INFRA.md#tc-infra-06) |
| R-02 | **Mất mạng giữa lúc xả**: xả quá, xả lặp hoặc tính sai hạn mức | 4 | 4 | 16 | Mạng trại không ổn định. QoS 1 có thể giao lặp. SRS chưa nói cách tính khi mất ACK ([V-10](#v-10)) | [TC-FEED-09](test-cases/FEED.md#tc-feed-09), [TC-DEV-08](test-cases/DEV.md#tc-dev-08), [TC-DEV-09](test-cases/DEV.md#tc-dev-09) |
| R-03 | **Cho ăn sai khi khóa an toàn lỗi** | 3 | 5 | 15 | Có hai bản cài (Python và C). Sai một bit mặt nạ là xả khi nguy hiểm | Đủ 128 dòng trên hai bản, ca chặn từng điều kiện, ca biên, ca mặt nạ sai: [TC-FEED-03](test-cases/FEED.md#tc-feed-03), [TC-FEED-04](test-cases/FEED.md#tc-feed-04), [TC-FEED-14](test-cases/FEED.md#tc-feed-14), [TC-DEV-07](test-cases/DEV.md#tc-dev-07) |
| R-04 | **Rơ-le kẹt đóng**: máy xả liên tục dù phần mềm đã tắt | 3 | 5 | 15 | Phần cứng không đọc lại trạng thái tiếp điểm. SRS không yêu cầu phát hiện ([V-24](#v-24)) | Đo thời gian đóng thật bằng tải giả. Người đứng cạnh nguồn. Cần nhóm quyết định biện pháp phần cứng |
| R-05 | Số đo cũ hoặc sai vẫn được coi là an toàn | 3 | 5 | 15 | Ngưỡng dữ liệu cũ trên cloud chưa có số ([V-13](#v-13)) | [TC-FEED-04](test-cases/FEED.md#tc-feed-04) |
| R-06 | Tài liệu lệch nhau, mỗi người làm một kiểu | 5 | 3 | 15 | Còn 42 vấn đề mở, 84 ca phải chờ. Hai repo đang lệch bản SRS và hợp đồng | Chốt mục 16 theo cột "Hạn" |
| R-07 | **Mất telemetry** khi mất mạng hoặc service phụ dừng | 4 | 3 | 12 | Sự kiện số đo phát không qua Outbox (N-02). Khóa khử trùng thiếu thời gian nên có thể bỏ nhầm số đo mới (N-09). Chưa có đồng bộ bù | [TC-DEV-03](test-cases/DEV.md#tc-dev-03), [TC-MON-01.12](test-cases/MON.md#tc-mon-0112), [TC-NFR-10](test-cases/NFR.md#tc-nfr-10), [TC-MICRO-01](test-cases/MICRO.md#tc-micro-01), [TC-MICRO-02](test-cases/MICRO.md#tc-micro-02) |
| R-08 | **OTA hỏng** làm bo mạch không khởi động | 3 | 4 | 12 | Chỉ có 1 bo mạch thật, hỏng là dừng toàn bộ thử phần cứng | [TC-DEV-05](test-cases/DEV.md#tc-dev-05), [TC-DEV-06](test-cases/DEV.md#tc-dev-06), [TC-NFR-11](test-cases/NFR.md#tc-nfr-11). Thử trên DevKit trước, luôn giữ đường nạp qua cáp |
| R-09 | Camera đếm sai cám chìm | 4 | 3 | 12 | Nước đục, cá che, đáy có cặn. Chưa có chỉ tiêu độ chính xác ([V-28](#v-28)) | [TC-FEED-05.07](test-cases/FEED.md#tc-feed-0507), ca bể thật |
| R-10 | Bộ giả lập không giống bo thật | 4 | 3 | 12 | Phần lớn ca chạy trên giả lập | [TC-INFRA-08](test-cases/INFRA.md#tc-infra-08). Cùng bộ ca hợp đồng MQTT cho giả lập và bo thật, so ACK và thời gian |
| R-11 | VPS lộ cổng, mật khẩu yếu, không sao lưu | 3 | 4 | 12 | Hệ thống mở ra Internet từ Sprint 3 | [TC-INFRA-10](test-cases/INFRA.md#tc-infra-10), [TC-NFR-05](test-cases/NFR.md#tc-nfr-05) đến [TC-NFR-09](test-cases/NFR.md#tc-nfr-09), danh sách go/no-go |
| R-12 | Tính năng trễ, việc test dồn vào thứ 5 và thứ 6 | 4 | 3 | 12 | Chốt code 12:00 thứ 5, tính năng merge sớm thì test ngay, họp tối thứ 6. Hai sprint đầu đều trễ. Sprint 6 có 134 ca, nhiều nhất cả dự án | Ca đã viết sẵn. Tự động hóa ca INTEGRATION trước, chạy ca P1 trước |
| R-13 | Điện giật hoặc chập điện khi thử gần nước | 2 | 5 | 10 | Bơm, sủi khí, máy cho ăn đặt gần bể | Thủ tục [TT-12](test-cases/README.md#tt-12) và [TT-13](test-cases/README.md#tt-13), luôn có hai người |

**Thứ tự chạy khi thiếu thời gian:** an toàn cho ăn và phân quyền → mất mạng và mất dữ liệu → OTA → luồng chính của người nuôi → bán hàng và vận hành → giao diện phụ. Không bỏ ca P1 để chạy ca P3.

## 6. Chiến lược

### Bốn mức kiểm thử

| Mức | Kiểm gì | Chạy ở đâu | Khi nào | Công cụ |
|---|---|---|---|---|
| `UNIT` | Một hàm hoặc lớp: bảng chân trị, ngưỡng, tính hạn mức, máy trạng thái | Máy người test, CI | Mỗi PR | JUnit 5, pytest, Vitest, khung test C chạy trên máy tính |
| `INTEGRATION` | Service với CSDL, bus, MQTT; hai service qua hợp đồng | CI, Testcontainers hoặc Docker Compose | Mỗi PR task test, sau mỗi lần đồng bộ code | Testcontainers, httpx, paho-mqtt, kiểm schema OpenAPI/AsyncAPI |
| `SYSTEM` | Toàn hệ thống qua Kong và web, có giả lập hoặc bo thật | Docker Compose, bàn thử phần cứng | Thứ 5 đến thứ 6 mỗi sprint | Playwright, curl, k6, đầu dò logic |
| `ACCEPTANCE` | Tiêu chí nghiệm thu trên bể thật, VPS và người dùng thật | Bể của nhóm, VPS lúc không có khách | Sprint 7–8. Riêng triển khai lên VPS từ Sprint 3 | Chạy tay theo ca, quay video |

Lỗi tìm được ở mức cao phải có thêm ca ở mức thấp hơn nếu mức đó bắt được.

### Các loại kiểm thử

| Loại | Giá trị `Test_Type` | Cách làm trong AquaCare |
|---|---|---|
| Chức năng | `FUNCTIONAL` | Mỗi FR có ca thuận, ca lỗi, ca biên |
| Hợp đồng | `CONTRACT` | Đối chiếu request, response và sự kiện thật với `contracts/`. Kiểm cả nơi phát lẫn nơi nhận |
| Hiệu năng | `PERFORMANCE` | Theo số của NFR-PERF-001 đến 004. Chỉ chạy trên môi trường của nhóm |
| Bảo mật | `SECURITY` | 401, 403, chéo ao, chéo vai trò, token hết hạn, mặt nạ sai, ACL MQTT, quyền role CSDL, TLS |
| Chịu lỗi | `RELIABILITY` | Tắt service, ngắt mạng, giao lặp, mất ACK, ngắt điện khi OTA |
| Khả dụng | `USABILITY`, `ACCESSIBILITY` | Người mới cấu hình trong 3 phút; Lighthouse ≥ 90; tương phản ≥ 4,5:1 |
| Tương thích | `COMPATIBILITY` | Chrome, Edge, Firefox, Safari; ngang và dọc |
| Bảo trì | `MAINTAINABILITY` | Đổi kịch bản ao không sửa mã, triển khai lại từng service, truy vết `X-Correlation-ID` |
| Hồi quy | Không có giá trị riêng | Là **cách chọn ca để chạy lại**, không phải loại ca. Xem mục 12 |

### Kỹ thuật thiết kế

| Kỹ thuật | Dùng cho |
|---|---|
| Phân vùng tương đương | Vai trò, nguồn lệnh, loại dữ liệu sai |
| Giá trị biên | Ngưỡng, thời gian nghỉ, số xung, hạn token, mốc 00:00 |
| Bảng quyết định | Khóa an toàn 4 × 32 = 128 dòng, điều kiện bật chế độ thích ứng |
| Chuyển trạng thái | Chu trình cho ăn, đơn hàng, OTA, online/offline, hồ sơ an toàn |
| Đoán lỗi | Giao lặp, bấm hai lần, tắt service lúc nửa đêm, khung hình đóng băng |
| Phân tích thống kê | P95 độ trễ, số lần thử lỗi, thông lượng trong nhóm NFR |
| Kiểm thử tải | 500 thiết bị giả lập, 50 người dùng web |
| Kiểm thử độ bền | Chạy 72 giờ liên tục |
| Kiểm thử khả dụng | Người nuôi thử thật, đo thời gian và số lần cần giúp |
| Danh sách kiểm tra | Triển khai VPS, hồi quy hạ tầng |

### Nguyên tắc

- Kết quả mong đợi lấy từ SRS và hợp đồng, không lấy từ cách code đang chạy.
- Phần mềm qua giả lập trước. Phần cứng đi theo thứ tự: tải giả → máy cho ăn trên khay khô → bể thật.
- Người viết tính năng không test tính năng của mình (`workflow:31`).
- Ca tải, dò quét, gây lỗi không chạy trên VPS đang có người dùng.

## 7. Loại task nào cần kiểm thử

> `workflow:93` yêu cầu mọi Story `oosd` có task test liên kết, không nêu ngoại lệ. **Test Lead đã chốt dùng bảng này từ ngày 27/12/2026** ([V-25](#v-25)).

| Loại task | Task `kiem-chung` riêng | Mức tối thiểu | Bằng chứng để coi là xong |
|---|---|---|---|
| Backend: API, nghiệp vụ, sự kiện | Có | UNIT, INTEGRATION; SYSTEM nếu có trên web | CSV, báo cáo, log CI |
| Web | Có | UNIT cho logic, SYSTEM bằng Playwright | Ảnh hoặc video, báo cáo Playwright |
| Mô hình thị giác, dự báo, RAG | Có | INTEGRATION trên tập dữ liệu cố định, SYSTEM | Phiên bản mô hình, mã băm tập dữ liệu, bảng kết quả |
| Hạ tầng: Docker, Kong, MQTT, VPS, TLS | Có | INTEGRATION, SYSTEM | Log cấu hình, kết quả quét cổng, ảnh chứng chỉ |
| CSDL: migration, role, sao lưu | Có | INTEGRATION | Kết quả truy vấn, thời gian khôi phục |
| CI/CD | Có | INTEGRATION: một lượt phải đạt, một lượt cố ý phải bị chặn | Link hai lượt chạy |
| Bộ giả lập | Có | INTEGRATION theo asyncapi | Log MQTT |
| Firmware | Có | UNIT trên máy tính, SYSTEM trên bo với tải giả | Log, file đo tín hiệu |
| Hợp đồng API | Không | Kiểm qua contract test của service dùng nó; lint trong CI | Kết quả lint |
| Lắp mạch, hàn, đi dây | Không | Đo điện áp, cực tính, ngắn mạch | Biên bản đo có ảnh |
| Lắp camera, bể | Không | Kiểm góc nhìn, thấy đáy vùng ăn | Biên bản và ảnh |
| Tài liệu, mua vật tư, họp | Không | Một người khác review | Bình luận review |

Task loại "Không" vẫn phải có người khác review. Task vừa có mã vừa có tài liệu thì tính theo phần mã.

## 8. Môi trường, công cụ, dữ liệu

### Môi trường

| Mã | `Environment` | Cấu hình | Dùng cho |
|---|---|---|---|
| MT-1 | `LOCAL` | Máy người test hoặc CI, Testcontainers, đồng hồ giả | UNIT, INTEGRATION |
| MT-2 | `LOCAL` | Docker Compose đủ 7 service, Kong, RabbitMQ, Mosquitto, PostgreSQL; bo mạch và camera giả | INTEGRATION, SYSTEM, tải, gây lỗi |
| MT-3 | `QA` | 1 bo mạch thật với tải giả, sau đó máy cho ăn trên khay khô | SYSTEM phần cứng, OTA |
| MT-4 | `QA` | Bể cá thật, camera C222 | ACCEPTANCE cho ăn |
| MT-5 | `STAGING` | VPS, tên miền, TLS, trạm chuyển tiếp camera, lúc không có người dùng | SYSTEM, ACCEPTANCE |
| – | `PROD` | VPS khi có người dùng | Chỉ smoke test chỉ đọc, bằng ao thử riêng |

Mỗi lượt chạy ghi đủ commit, phiên bản image, phiên bản firmware và cấu hình vào CSV. Không đổi phiên bản giữa lượt chạy.

### Thiết bị

| Thiết bị | Dùng cho | Trạng thái |
|---|---|---|
| Bo mạch STM32 + ESP32, 1 bộ | MT-3, MT-4 | Chưa hàn xong, chưa đo điện |
| Rơ-le kích mức thấp, bơm, sủi khí, máy cho ăn, 2 adapter 5 V 3 A | MT-3, MT-4 | Rơ-le, tải và nguồn chưa mua |
| Tải giả: đèn hoặc điện trở 5 V, đồng hồ đo, đầu dò logic | MT-3 | Cần chuẩn bị trước Sprint 5 |
| Bộ chuyển USB-UART 3,3 V | [TC-INFRA-11.02](test-cases/INFRA.md#tc-infra-1102) | Cần chuẩn bị trước Sprint 5 |
| Camera Tapo C222 | MT-4, MT-5 | Cần đối chiếu tem máy |
| Bể có cá, sục khí dự phòng nguồn riêng | MT-4 | Cần chuẩn bị trước Sprint 7 |
| Máy Mac hoặc iPhone | Ca Safari | Cần mượn trước Sprint 4 ([V-56](#v-56)) |

### Công cụ

| Việc | Công cụ | Nguồn |
|---|---|---|
| Unit, tích hợp Java | JUnit 5, Testcontainers, JaCoCo | [SRS:1463](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1463), [SRS:2831](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L2831) |
| Unit, tích hợp Python | pytest, pytest-cov, httpx | [SRS:2831](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L2831) |
| Unit web | Vitest | [SRS:2831](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L2831) |
| Kiểm hợp đồng tĩnh | `@redocly/cli` 1.25.0, `@asyncapi/cli` | `contracts/README.md` |
| E2E web | Playwright | Đã dùng ở OOP-22, OOP-49 |
| Kiểm hồ sơ ca | `tests/tools/check_test_cases.py`, chỉ cần Python 3.11 | Có trong repo này |
| Phân tích mã tĩnh, quality gate | SonarQube Community Build | [Lý do chọn](WEEKLY-PLAN.md#1-công-cụ) |
| Pipeline, deploy | Jenkins | [Các bước](WEEKLY-PLAN.md#5-pipeline-jenkins) |
| Kiểm mỗi PR | GitHub Actions | [Môi trường](WEEKLY-PLAN.md#github-actions) |
| Tải | Script paho-mqtt 500 node, k6 50 người dùng ảo | [SRS:1320](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1320) |
| Khả năng tiếp cận | Lighthouse | NFR-USA-002 |
| Unit firmware | Khung test C chạy trên máy tính | Chưa chọn, đề xuất Unity |
| Đo tín hiệu | Đầu dò logic, đồng hồ đo | Đề xuất |

Các công cụ này chưa có đủ trong code ở `main`. Task test đầu tiên dùng công cụ nào thì thêm công cụ đó.

### Dữ liệu và cách khôi phục

- Chỉ dùng tài khoản, ao và MAC giả lập. Không dùng dữ liệu khách, không ghi mật khẩu hay token vào repo, CSV hoặc ảnh.
- Bộ tài khoản, ao, MAC và số đo dùng chung nằm ở [test-cases/README.md](test-cases/README.md#3-dữ-liệu-dùng-chung). Dữ liệu riêng của từng nhóm nằm ở mục 1 của file nhóm đó.
- Video và tập ảnh lưu ngoài repo, ghi tên và mã băm SHA-256.

| Môi trường | Khôi phục sau mỗi ca | Khi hỏng nặng |
|---|---|---|
| MT-1 | Hủy container tạm. Mỗi ca tự tạo dữ liệu | Chạy lại |
| MT-2 | Trả cấu hình gốc, xóa phiên và hàng đợi thử, đọc lại hồ sơ để đối chiếu ([TT-11](test-cases/README.md#tt-11) cho FEED, [TT-26](test-cases/README.md#tt-26) cho nhóm khác) | `docker compose --profile local-db down -v`, dựng lại |
| MT-3, MT-4 | Rút adapter tải trước, trả đúng hồ sơ đã chụp trước ca, hút cám thừa, không gửi lệnh xả ([TT-13](test-cases/README.md#tt-13)) | Nạp lại firmware qua cáp |
| MT-5 | Chỉ xóa dữ liệu của tài khoản thử | Khôi phục từ `pg_dump` mới nhất. Phải sao lưu trước khi chạy. Hiện chưa có script sao lưu ([V-53](#v-53)) |

Bản ghi kiểm toán không bị xóa khi dọn dẹp, vì NFR-SEC-004 cấm sửa và xóa.

## 9. Điều kiện bắt đầu, tạm dừng, tiếp tục, kết thúc

Các con số phần trăm ở mục này là đề xuất, chờ nhóm duyệt.

### Cho từng task

| Điều kiện | Nội dung |
|---|---|
| Bắt đầu | Tính năng đã merge và có mã commit; build được; health check đạt; ca đã được người khác đọc; vấn đề `V-xx` mà ca phụ thuộc đã chốt |
| Tạm dừng | Service không khởi động; có lỗi S1; môi trường hoặc phiên bản không đúng; thiếu thiết bị; có rủi ro điện hoặc cá |
| Tiếp tục | Nguyên nhân đã xử lý, ghi trong `Notes`; chạy lại ca đối chứng; nếu đổi phiên bản thì chạy lại từ đầu các ca P1 của task |
| Kết thúc | Mọi ca đã lên kế hoạch có kết luận hoặc có lý do `BLOCKED`/`SKIPPED`; ca lỗi có bằng chứng và nằm trong `REPORT.docx`; PR được người khác duyệt |

Task test có ca lỗi vẫn hoàn thành được nếu hồ sơ đầy đủ. Kết quả ca giữ nguyên là không đạt.

### Cho từng sprint

| Điều kiện | Nội dung |
|---|---|
| Bắt đầu | Đã chốt danh sách task; mỗi task cần kiểm thử có task `kiem-chung`; task sửa lỗi của sprint trước đã tạo; môi trường MT-2 chạy được |
| Tạm dừng | Bản đồng bộ thứ 5 không build hoặc smoke test không đạt; có lỗi S1 về an toàn hoặc chéo ao |
| Tiếp tục | Đồng bộ lại bản sửa, smoke test đạt |
| Kết thúc | 100% ca P1 của sprint đã có kết luận; không còn lỗi S1 mở mà chưa có quyết định của nhóm; ca lỗi đã bàn giao cho sprint sau; bộ hồi quy của sprint đã chạy; CSV tổng hợp đã cập nhật |

### Cho bản phát hành

| Điều kiện | Nội dung |
|---|---|
| Bắt đầu | MS-07 xong; mã đã đóng băng; đã triển khai lên VPS thử; có bản sao lưu |
| Tạm dừng | Có lỗi S1; mất dữ liệu; máy cho ăn chạy ngoài lệnh; sai phiên bản image hoặc firmware |
| Tiếp tục | Có bản sửa, chạy lại ca lỗi và bộ hồi quy an toàn |
| Kết thúc | Đủ mục bắt buộc ở [mục 13](#13-danh-sách-kiểm-tra-trước-phát-hành); 100% ca P1 đạt; ≥ 95% ca P2 đạt; 0 lỗi S1, 0 lỗi S2 mở; lỗi S3, S4 có danh sách và hướng xử lý |

## 10. Quản lý lỗi

### Mức độ

| Mức | Định nghĩa | Ví dụ trong AquaCare | Phản ứng đề xuất |
|---|---|---|---|
| **S1** Nghiêm trọng | Gây mất an toàn, lộ hoặc mất dữ liệu, hoặc cả hệ thống không dùng được | Xả cám khi pH ngoài ngưỡng; máy không tự ngắt; `TK-B` bật được bơm của `AO-A`; OTA lỗi làm bo không khởi động; mất telemetry sau đồng bộ bù | Dừng phần liên quan, báo cả nhóm ngay, nhóm quyết định sửa trong sprint hay chặn tính năng |
| **S2** Lớn | Chức năng chính sai, không có cách thay thế hợp lý | Không reset hạn mức lúc 00:00; cảnh báo vượt ngưỡng không gửi; phát hiện offline quá 95 giây; không đăng nhập được một vai trò | Sửa trong sprint kế tiếp, trước việc mới |
| **S3** Vừa | Chức năng phụ sai, hoặc có cách thay thế | Đếm ngược sai vài phút; lỗi hiện tiếng Anh; biểu đồ phải tải lại mới đúng | Xếp theo ưu tiên |
| **S4** Nhẹ | Trình bày, chính tả, không ảnh hưởng việc dùng | Lệch nút, sai dấu, thiếu chú giải | Gộp sửa khi có dịp |

Mức độ (S) nói về hậu quả. Ưu tiên ca (P) nói về thứ tự chạy. Hồ sơ Sprint 1 dùng tên `S1_CRITICAL`, `S2_MAJOR`, `S3_MINOR`, `S4_COSMETIC`; bốn tên này tương ứng S1–S4.

### Vòng đời

```mermaid
stateDiagram-v2
    [*] --> GhiNhan : Ca không đạt, ghi CSV và REPORT.docx
    GhiNhan --> BaoNgay : Mất an toàn, mất dữ liệu, lộ thông tin, chặn kiểm thử
    BaoNgay --> DoiChieu : Nhóm quyết định dừng hay tiếp tục
    GhiNhan --> DoiChieu : Chốt sprint, gom vào báo cáo tuần, họp tối thứ 6
    DoiChieu --> TaskSua : Đầu sprint kế tiếp, trưởng nhóm tạo task kiem-chung
    DoiChieu --> KhongPhaiLoi : Đúng yêu cầu hoặc trùng, ghi lý do
    TaskSua --> DangSua : Sửa ở repo OOSD, nhánh fix/OOP-xx
    DangSua --> ChoChayLai : Merge và đồng bộ về repo test
    ChoChayLai --> Dong : Chạy lại đạt
    ChoChayLai --> DangSua : Chạy lại chưa đạt
    Dong --> TaskSua : Lỗi xuất hiện lại
    KhongPhaiLoi --> [*]
    Dong --> [*]
```

Theo quy tắc hiện hành, sprint phát hiện lỗi **không** tạo Bug trên Jira. "Bug" trong tài liệu này là lỗi ghi ở `REPORT.docx`, được gom vào [báo cáo tuần](templates/WEEKLY-REPORT-TEMPLATE.docx), rồi thành task sửa lỗi ở sprint kế tiếp. Các bước ở [WEEKLY-PLAN](WEEKLY-PLAN.md#lỗi-đi-từ-ca-test-tới-task-sửa).

Mỗi lỗi ghi: mã ca và `Execution_ID`, mức S, commit và môi trường, bước tái hiện, mong đợi, thực tế, bằng chứng, task tính năng liên quan. Không sửa code tính năng trong repo test (`workflow:131`).

### Chạy lại và hồi quy

1. Chạy lại đúng ca lỗi, đúng dữ liệu, trên bản đã sửa. Tạo dòng CSV mới, ghi `Execution_ID` cũ và mã task sửa vào `Notes`. Không sửa dòng cũ.
2. Chạy thêm các ca cùng yêu cầu và ca của phần dùng chung bị đụng tới (bảng ở mục 12).
3. Lỗi S1 và S2 phải có ca tự động ở mức thấp nhất bắt được, trừ khi cần phần cứng.
4. Lỗi lúc có lúc không: chạy lại ít nhất 10 lần trước khi đóng, ghi số lần gặp. Số 10 là đề xuất.
5. Sửa bất kỳ phần nào của khóa an toàn thì chạy lại đủ 128 dòng trên cả hai bản cài.

## 11. Chỉ số và mục tiêu bao phủ

| Chỉ số | Cách tính | Mục tiêu | Nguồn |
|---|---|---|---|
| Bảng chân trị | Số dòng đã chạy / 128, tính riêng bản Python và bản C | 100% mỗi bản | NFR-MAINT-002, FR-FEED-002 |
| Hợp đồng liên dịch vụ | Số thao tác REST và sự kiện có ca hợp đồng / tổng trong `contracts/` | 100% | NFR-MAINT-002 |
| Bao phủ mã | JaCoCo, pytest-cov, Vitest theo từng service nghiệp vụ cốt lõi, xem trên SonarQube | ≥ 80% cuối Sprint 7, [mức từng sprint](UNIT-TESTS.md#5-mục-tiêu-bao-phủ) | NFR-MAINT-002 |
| Quality gate | Lượt quét cuối tuần trên nhánh sprint | Đạt từ Sprint 4 | [WEEKLY-PLAN](WEEKLY-PLAN.md#1-công-cụ) |
| Yêu cầu có ca | FR và NFR có ít nhất 1 ca / 44 | 100% | Đề xuất |
| Tiêu chí nghiệm thu có ca | Số tiêu chí có ca / tổng tiêu chí | 100%, thiếu phải ghi lý do | Đề xuất |
| Tỷ lệ đạt | Đạt / (đạt + không đạt) | Báo cáo theo P1–P4 | [README](README.md) |
| Tỷ lệ đã kết luận | (Đạt + không đạt) / tổng biến thể đã lên kế hoạch | P1: 100% cuối sprint | [README](README.md) |
| Số ca bị chặn | Đếm theo nguyên nhân: tính năng, thiết bị, yêu cầu | Giảm dần | Đề xuất |
| Lỗi mở theo mức S và tuổi | Đếm cuối mỗi sprint | S1 = 0, S2 không quá 1 sprint | Đề xuất |
| Lỗi mở lại | Số lỗi mở lại / số lỗi đã đóng | ≤ 10% | Đề xuất |
| Tự động hóa ca P1 | Ca P1 `AUTOMATED` hoặc `HYBRID` / tổng P1 không cần phần cứng | ≥ 80% cuối Sprint 7. Theo thiết kế: 291/332 | Đề xuất |

SRS không liệt kê "dịch vụ cốt lõi" cho mức 80%. Đã chốt ở [V-25](#v-25) là `svc-identity`, `svc-pond-config`, `svc-iot-device`, `svc-feeding-vision`, `svc-commerce-ops`; các service còn lại vẫn đo và báo cáo.

Không dùng tỷ lệ đạt một mình để kết luận sẵn sàng phát hành. Luôn báo kèm số ca bị chặn và chưa chạy.

## 12. Lịch, smoke test và hồi quy

### Nhịp trong một sprint

| Lúc | Việc kiểm thử |
|---|---|
| Thứ 7 | Nhận task, tạo task sửa lỗi của sprint trước, rà rủi ro |
| Tới tối thứ 3 | Viết ca, unit test và dữ liệu từ SRS, một người khác đọc |
| Thứ 4 | Chạy ca của tính năng đã merge sớm |
| Thứ 5, 12:00 | Chốt code, đồng bộ, chạy pipeline và smoke test |
| Thứ 5, từ 12:00 | Chạy ca P1 |
| Thứ 6, trước 17:00 | Ca P2, P3, hồi quy, hoàn thiện hồ sơ, review chéo, đóng sổ |
| Thứ 6, 20:00 | Họp tổng kết, bàn giao lỗi, PR `sprint-N` → `main` |

Vai trò và lịch từng tuần ở [WEEKLY-PLAN.md](WEEKLY-PLAN.md#3-nhịp-mỗi-tuần).

### Tám sprint

Ngày Sprint 4–8 suy ra từ chu kỳ một tuần, chưa có trên Jira. Nội dung lấy từ WBS mục 4–6 và Jira.

| Sprint | Kết thúc | Tính năng chính | Trọng tâm kiểm thử | Nhóm ca | Số ca mới |
|---|---|---|---|---|---:|
| 1 | 18/12/2026 | Khung service, web, hạ tầng, CSDL, hợp đồng, giả lập | Đã chạy OOP-14 đến OOP-22 | Hồ sơ cũ | – |
| 2 | 25/12/2026 | Đăng nhập, JWT, hồ sơ ao, gắn MAC, offline | Phân quyền, chéo ao, offline ≤ 95 giây | AUTH, POND-01, 02, MON-01, DEV-04, INFRA-02, 04 | 59 |
| 3 | 01/01/2027 | Rơ-le, `Hide`/`Disable`, ngưỡng, cảnh báo, VPS | Mặt nạ cảm biến, ngưỡng, lịch sử đo, hồi quy hạ tầng, cổng mở trên VPS, khung UART | POND-03 đến 10, MON-01 đến 04, INFRA-01, 03, 05, 08 đến 11 | 86 |
| 4 | 08/01/2027 | Đồng bộ bù, tài khoản MQTT theo MAC, camera, OTA, cửa hàng | Độ trễ lệnh rơ-le, mất dữ liệu, OTA lỗi, video, ACL MQTT, cài WiFi | DEV-01 đến 03, 05, 06, FEED-10, 11, COM-01, 02, INFRA-06, 07, 10, 12 | 84 |
| 5 | 15/01/2027 | Bảng chân trị, lệnh cho ăn, khóa cục bộ, Admin, Kho | **128 dòng × 2 bản**, chặn từng điều kiện, tải giả | FEED-01 đến 04, 14, DEV-07 đến 10, ADM, OPS-01, 02, NFR-15 | 112 |
| 6 | 22/01/2027 | Cho ăn thích ứng, khẩn cấp, RAG, dự báo, giao lắp, bảo trì, CSKH | Chu trình 4 bước bằng video, khẩn cấp, chịu lỗi | FEED-05 đến 09, 12, 13, 15 đến 17, MON-03 đến 08, COM-03, OPS-03 đến 06 | 134 |
| 7 | 29/01/2027 | Tích hợp, hai ao, bể thật | Đầu-cuối, tắt service, 500 node, bể thật, chạy 72 giờ | MICRO, NFR, FEED bể thật | 80 |
| 8 | 05/02/2027, đóng sổ sớm 03/02 vì Tết | Phát hành | Hồi quy đủ, diễn tập khôi phục, go/no-go, không thêm tính năng | Toàn bộ P1, P2 | Chạy lại |

`Sprint` trong mỗi ca là sprint dự kiến làm tính năng. Ca được chạy sau khi mã của sprint đó về repo này, chậm nhất là chiều thứ 5 cùng sprint. Sprint 2 đã chạy 36/59 ca, 9 ca chạy một phần, dưới mã `TC-OOP*`, `TC-DB-*`. Sprint 3 chỉ chạy 14 ca còn thiếu, danh sách ở [TRACEABILITY](TRACEABILITY.md#ca-sprint-2-đã-có-kết-quả).

Rơ-le (OOP-41) nằm ở Sprint 3 trên Jira, nhưng ca [TC-DEV-01](test-cases/DEV.md#tc-dev-01) xếp Sprint 4, vì cần bộ giả lập nhận lệnh (OOP-36) và bộ này cũng chỉ xong vào cuối Sprint 3. Có sớm thì chạy sớm.

Bộ giả lập nhận lệnh `FEEDER` phải xong trước đầu Sprint 5. Nếu trễ, 85 ca FEED chạy ở MT-2 đều bị chặn.

### Bộ smoke test

Chạy sau mỗi lần đồng bộ hoặc triển khai. Mục tiêu dưới 15 phút (đề xuất). Hỏng một mục thì dừng, chưa chạy ca khác. Mục nào chưa có tính năng thì bỏ qua và ghi rõ.

| # | Kiểm | Đạt khi | Ca liên quan |
|---:|---|---|---|
| 1 | Container và health check | Mọi container `healthy`, 7/7 `/health/ready` trả 200 | [TC-MICRO-04.01](test-cases/MICRO.md#tc-micro-0401) |
| 2 | Kong | Gọi API không JWT trả 401, `GET /packages` không cần JWT | [TC-INFRA-04.02](test-cases/INFRA.md#tc-infra-0402) |
| 3 | Đăng nhập | Vai trò `CUSTOMER` và `ADMIN` vào đúng cổng | [TC-AUTH-01.01](test-cases/AUTH.md#tc-auth-0101), [TC-AUTH-01.02](test-cases/AUTH.md#tc-auth-0102) |
| 4 | Danh sách ao | `TK-A` thấy `AO-A`, không thấy `AO-B` | [TC-AUTH-02.03](test-cases/AUTH.md#tc-auth-0203) |
| 5 | Chéo ao | `TK-B` đọc cấu hình cho ăn của `AO-A` bị 403 | [TC-FEED-01.14](test-cases/FEED.md#tc-feed-0114) |
| 6 | Số đo trực tiếp | Mẫu từ giả lập lên web dưới 1 giây | [TC-MON-01.01](test-cases/MON.md#tc-mon-0101) |
| 7 | Rơ-le bơm | Bật, tắt, nhận ACK, bơm về trạng thái tắt | [TC-DEV-01.01](test-cases/DEV.md#tc-dev-0101) |
| 8 | Xả hợp lệ | Lệnh 1 xung trả 202, đúng 1 xung | [TC-FEED-03.06](test-cases/FEED.md#tc-feed-0306) |
| 9 | Khóa an toàn | pH 9,1 thì lệnh xả trả 409, 0 xung | [TC-FEED-03.08](test-cases/FEED.md#tc-feed-0308) |
| 10 | Offline | Tắt giả lập, web báo offline | [TC-DEV-04.01](test-cases/DEV.md#tc-dev-0401) |
| 11 | Video | Luồng của `AO-A` hiện hình | [TC-FEED-10.03](test-cases/FEED.md#tc-feed-1003) |
| 12 | Cửa hàng | Tạo được một đơn thử | [TC-COM-01.02](test-cases/COM.md#tc-com-0102) |

Trên VPS: mục 7–9 chỉ chạy với ao nối bộ giả lập. Không gửi lệnh tới ao có thiết bị thật.

### Bộ hồi quy

| Bộ | Gồm | Khi chạy |
|---|---|---|
| HQ-1 An toàn | 128 dòng × 2 bản, [TC-FEED-03](test-cases/FEED.md#tc-feed-03), [TC-FEED-04](test-cases/FEED.md#tc-feed-04), [TC-FEED-09](test-cases/FEED.md#tc-feed-09), [TC-FEED-13](test-cases/FEED.md#tc-feed-13), [TC-FEED-14](test-cases/FEED.md#tc-feed-14), [TC-DEV-07](test-cases/DEV.md#tc-dev-07) đến [TC-DEV-10](test-cases/DEV.md#tc-dev-10) | Có thay đổi ở `svc-feeding-vision`, `svc-iot-device`, firmware, asyncapi; cuối Sprint 5–8 |
| HQ-2 Phân quyền | Mọi ca 401, 403, chéo ao, ACL MQTT, quyền role CSDL: [TC-AUTH-02](test-cases/AUTH.md#tc-auth-02), [TC-NFR-05](test-cases/NFR.md#tc-nfr-05), [TC-NFR-06](test-cases/NFR.md#tc-nfr-06), [TC-INFRA-06](test-cases/INFRA.md#tc-infra-06), [TC-INFRA-07](test-cases/INFRA.md#tc-infra-07) và ca phân quyền của từng nhóm | Có thay đổi ở Kong, `svc-identity`, endpoint mới; cuối mỗi sprint |
| HQ-3 Dữ liệu | Đồng bộ bù, giao lặp, Outbox, hàng đợi lỗi, sao lưu: [TC-DEV-03](test-cases/DEV.md#tc-dev-03), [TC-MON-01.08](test-cases/MON.md#tc-mon-0108), [TC-MON-01.12](test-cases/MON.md#tc-mon-0112), [TC-MICRO-01](test-cases/MICRO.md#tc-micro-01), [TC-MICRO-02](test-cases/MICRO.md#tc-micro-02), [TC-NFR-09](test-cases/NFR.md#tc-nfr-09), [TC-NFR-10](test-cases/NFR.md#tc-nfr-10) | Có thay đổi ở RabbitMQ, CSDL, `svc-iot-device` |
| HQ-4 Luồng chính | Smoke test và ca P1 của người nuôi | Cuối mỗi sprint |
| HQ-H Hạ tầng | Các ca có chữ "Hồi quy" trong nhóm [INFRA](test-cases/INFRA.md) | Có thay đổi ở `infra/`, `db/`, `docker-compose.yml`, `.github/` |
| HQ-5 Phát hành | HQ-1 đến HQ-4, HQ-H, mọi ca P1 và P2, bốn trình duyệt | Sprint 8, sau khi đóng băng mã |

| Đổi ở | Chạy tối thiểu |
|---|---|
| Hợp đồng `contracts/` | Lint, ca hợp đồng của mọi service dùng nó |
| `svc-common` | Smoke test, HQ-2 |
| Migration CSDL | Ca của service đó, [TC-INFRA-01](test-cases/INFRA.md#tc-infra-01), [TC-INFRA-02](test-cases/INFRA.md#tc-infra-02), [TC-NFR-06.03](test-cases/NFR.md#tc-nfr-0603) |
| Mô hình thị giác | [TC-FEED-05](test-cases/FEED.md#tc-feed-05) đến [TC-FEED-08](test-cases/FEED.md#tc-feed-08), [TC-FEED-15](test-cases/FEED.md#tc-feed-15) bằng video cố định |
| Kong | [TC-INFRA-04](test-cases/INFRA.md#tc-infra-04), HQ-2 |
| Firmware | HQ-1 trên máy tính, rồi trên bo với tải giả |
| Chỉ giao diện | Smoke test, ca của màn hình đó, bốn trình duyệt nếu đổi bố cục |

## 13. Danh sách kiểm tra trước phát hành

Mọi mục **bắt buộc** phải đạt mới phát hành. Cột kết quả để trống, điền khi họp.

| # | Mục | Bắt buộc | Bằng chứng | Kết quả |
|---:|---|:-:|---|---|
| 1 | 128/128 dòng bảng chân trị trên bản Python và bản C đang phát hành | Có | JUnit XML hai bản, [TC-NFR-15.02](test-cases/NFR.md#tc-nfr-1502) | |
| 2 | 100% ca P1 đạt, ≥ 95% ca P2 đạt | Có | CSV tổng hợp | |
| 3 | 0 lỗi S1, 0 lỗi S2 mở | Có | Danh sách lỗi | |
| 4 | Mọi ca chéo ao và chéo vai trò đạt ở REST, WebSocket, MQTT, video | Có | CSV HQ-2 | |
| 5 | Rơ-le tự ngắt khi mất mạng, đo trên bo thật | Có | File đo [TC-FEED-09.01](test-cases/FEED.md#tc-feed-0901) | |
| 6 | Có quyết định bằng văn bản về rủi ro rơ-le kẹt | Có | Biên bản [V-24](#v-24) | |
| 7 | Bể thật: cá đói, cá no, mất camera | Có | Video, biên bản | |
| 8 | OTA: 1 lần thành công, 10/10 lần lỗi vẫn hoạt động lại | Có | [TC-DEV-05](test-cases/DEV.md#tc-dev-05), [TC-DEV-06](test-cases/DEV.md#tc-dev-06), [TC-NFR-11](test-cases/NFR.md#tc-nfr-11) | |
| 9 | Mất mạng 30 phút và 6 giờ không mất bản ghi | Có | [TC-NFR-10](test-cases/NFR.md#tc-nfr-10) | |
| 10 | Chạy liên tục 72 giờ, gián đoạn mỗi lần ≤ 5 phút | Có | Log probe, [TC-NFR-09.01](test-cases/NFR.md#tc-nfr-0901) | |
| 11 | Khôi phục từ `pg_dump` ≤ 30 phút | Có | Biên bản diễn tập, [TC-NFR-09.02](test-cases/NFR.md#tc-nfr-0902) | |
| 12 | VPS chỉ mở cổng đã duyệt, chứng chỉ hợp lệ, không còn mật khẩu mẫu | Có | Kết quả quét cổng, ảnh chứng chỉ, [TC-INFRA-10.02](test-cases/INFRA.md#tc-infra-1002) | |
| 13 | MAC mới nhập trên web là kết nối được, không sửa `.env` | Có | Video [TC-INFRA-07.01](test-cases/INFRA.md#tc-infra-0701) | |
| 14 | Smoke test trên VPS đạt | Có | CSV | |
| 15 | Có bản trước để quay lui, đã thử quay lui | Có | Biên bản | |
| 16 | Không còn vấn đề `V-xx` chặn ca P1 | Có | Mục 16 | |
| 17 | 500 node giả lập, 50 người dùng ảo, lỗi < 1% | Không | Báo cáo k6, [TC-NFR-03.01](test-cases/NFR.md#tc-nfr-0301) | |
| 18 | Lighthouse ≥ 90, bốn trình duyệt | Không | [TC-NFR-13.01](test-cases/NFR.md#tc-nfr-1301), [TC-NFR-16](test-cases/NFR.md#tc-nfr-16) | |
| 19 | Hướng dẫn dừng khẩn cấp có trong tài liệu cho khách | Có | Link tài liệu | |
| 20 | `check_test_cases.py` thoát mã 0, mọi tiêu chí nghiệm thu có ca đã chạy | Có | Log, [TRACEABILITY.md](TRACEABILITY.md) | |

**Kết luận:** GO khi mọi mục bắt buộc đạt. NO-GO khi thiếu một mục bắt buộc. Phát hành có điều kiện chỉ áp dụng cho mục không bắt buộc, phải ghi rõ giới hạn đã biết.

## 14. Vai trò

Sáu vai trò dùng hằng tuần, người chính và người dự phòng ở [WEEKLY-PLAN mục 2](WEEKLY-PLAN.md#2-vai-trò). Bảng dưới là danh sách đủ, gồm cả vai trò chỉ cần ở một số ca.

| Vai trò | Việc | Người phụ trách |
|---|---|---|
| Phụ trách kiểm thử | Giữ kế hoạch, phân ca, theo dõi chỉ số, chủ trì go/no-go | Trưởng nhóm phân |
| Kiểm thử backend và hợp đồng | Ca API, sự kiện, CSDL | Trưởng nhóm phân |
| Kiểm thử web | Ca giao diện, trình duyệt, khả dụng | Trưởng nhóm phân |
| Kiểm thử thị giác và camera | Tập ảnh, video, ca nhận diện, độ trễ | Trưởng nhóm phân |
| Kiểm thử thiết bị | Bo mạch, tải giả, OTA, bể thật | Trưởng nhóm phân |
| Kiểm thử hạ tầng và bảo mật | VPS, TLS, ACL, tải, sao lưu | Trưởng nhóm phân |
| Người giữ an toàn | Đứng cạnh nguồn điện trong ca MT-3, MT-4, có quyền dừng ca | Trưởng nhóm phân |
| Người chăm cá | Xác nhận tình trạng cá, lượng ăn, cho phép chạy ca bể thật | Trưởng nhóm phân |
| Người rà soát | Đọc ca và hồ sơ của người khác | Trưởng nhóm phân |
| Người sửa lỗi | Sửa ở repo OOSD | Trưởng nhóm phân |

Một người có thể giữ nhiều vai trò. Người test phải khác người viết tính năng. Người giữ an toàn phải khác người thao tác.

## 15. Nghi vấn lỗi trong code hiện có

Tìm thấy khi đọc code, chưa chạy để xác nhận, trừ N-08 lấy từ hồ sơ OOP-47. Vị trí ghi theo repo này tại `de674fc`, trừ dòng ghi rõ OOSD.

| Mã | Vị trí | Hiện tượng | Yêu cầu bị lệch | Mức dự kiến | Ở OOSD `b9e1c40` | Ca xác nhận |
|---|---|---|---|:-:|---|---|
| N-01 | `services/svc-iot-device/src/main/java/com/aquacare/iotdevice/api/LiveTelemetryWebSocketHandler.java:113` | WebSocket chỉ kiểm có token, không kiểm chữ ký và quyền ao | NFR-SEC-002, FR-MON-001 | S1 | Đã sửa (OOP-27) | [TC-AUTH-02.05](test-cases/AUTH.md#tc-auth-0205), [TC-NFR-05.02](test-cases/NFR.md#tc-nfr-0502) |
| N-02 | `services/svc-iot-device/src/main/java/com/aquacare/iotdevice/infrastructure/TelemetryEventPublisher.java:58` | Sự kiện số đo phát không qua Outbox, RabbitMQ lỗi thì mất sự kiện | [asyncapi:10](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L10), CON-MICRO-001 | S2 | Còn. Chỉ `DeviceOffline` đã qua Outbox | [TC-INFRA-05.02](test-cases/INFRA.md#tc-infra-0502), [TC-MICRO-02](test-cases/MICRO.md#tc-micro-02) |
| N-03 | `services/svc-iot-device/src/main/resources/application.yml:40` | Ánh xạ MAC sang ao khai báo cứng | D-07, FR-POND-001 | S2 | Đã sửa (OOP-29) | [TC-POND-01.08](test-cases/POND.md#tc-pond-0108) |
| N-04 | `infra/mosquitto/docker-entrypoint.sh:16`, `infra/mosquitto/mosquitto.conf:2` | Một tài khoản MQTT chung, không có quyền theo MAC | NFR-SEC-001, [asyncapi:13](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L13) | S1 | Còn, chờ OOP-52 | [TC-NFR-05.05](test-cases/NFR.md#tc-nfr-0505), [TC-INFRA-06](test-cases/INFRA.md#tc-infra-06) |
| N-05 | `infra/kong/kong.yml:22` | CORS cho mọi nguồn | SRS không nêu, rủi ro khi lên VPS | S3 | Đã sửa (OOP-27) | [TC-INFRA-04.03](test-cases/INFRA.md#tc-infra-0403) |
| N-06 | `infra/kong/kong.yml` | Chưa kiểm JWT ở Kong | [openapi:11](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L11), SW-ENV-002 | S1 khi mở ra Internet | Đã sửa (OOP-27) | [TC-NFR-05.01](test-cases/NFR.md#tc-nfr-0501), [TC-INFRA-04.02](test-cases/INFRA.md#tc-infra-0402) |
| N-07 | `infra/kong/kong.yml` | Không có đường `/api/v1/packages`, khách không xem được danh mục | FR-COM-001, [openapi:733](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L733) | S2 | Đã sửa (OOP-27) | [TC-INFRA-04.01](test-cases/INFRA.md#tc-infra-0401), [TC-COM-01.01](test-cases/COM.md#tc-com-0101) |
| N-08 | OOSD: `services/svc-iot-device/src/main/resources/application.yml:53` | Ngưỡng offline 90 giây, bộ quét chạy mỗi 5 giây, nên báo offline sau 90–95 giây. Hồ sơ OOP-47 ghi một ca không đạt | NFR-REL-003 | S2 | Để lại, chỉ lệch 3–4 giây (`LOI-02-01`, [báo cáo tuần 2](weekly/week-02.docx)) | [TC-DEV-04.01](test-cases/DEV.md#tc-dev-0401), [TC-NFR-11.01](test-cases/NFR.md#tc-nfr-1101) |
| N-09 | `services/svc-iot-device/src/main/java/com/aquacare/iotdevice/domain/TelemetryRecord.java:97` | Khóa khử trùng là `{mac}:{seq}:{kênh}`, thiếu `recorded_at`. Bo đếm lại `seq` từ đầu sau khi khởi động thì số đo mới bị coi là trùng và bỏ, không báo lỗi | [SRS:1008](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1008) | S1 nếu bo không giữ `seq` | Còn | [TC-MON-01.12](test-cases/MON.md#tc-mon-0112), [TC-DEV-03.03](test-cases/DEV.md#tc-dev-0303) |

## 16. Vấn đề cần chốt

Kế hoạch không tự chọn bên nào. Cột đề xuất chỉ là ý kiến để nhóm quyết nhanh hơn. "Hạn" là sprint đầu tiên bị chặn nếu chưa chốt. [V-01](#v-01), [V-07](#v-07), [V-14](#v-14), [V-15](#v-15), [V-25](#v-25) và [V-57](#v-57) đã chốt trước năm 2027. Ngày 02/01/2027 chốt thêm [V-23](#v-23), [V-32](#v-32), [V-34](#v-34), [V-35](#v-35), [V-38](#v-38), [V-43](#v-43), [V-44](#v-44), [V-45](#v-45), [V-46](#v-46) và [V-55](#v-55). [V-36](#v-36) chốt một phần. Còn 42 vấn đề mở, tính cả [V-36](#v-36).

Có 84 ca chờ chốt yêu cầu, gồm 48 ca P1. 26 ca được các câu chốt ngày 02/01/2027 gỡ chặn đã sửa kết quả mong đợi trong [test-cases](test-cases/README.md).

### Cần chốt trước

| Mã | Vì sao chốt trước |
|---|---|
| [V-06](#v-06) | Chặn 17 ca, 10 ca P1, gồm cả 4 ca bể thật. Thiếu endpoint thì Sprint 6 không có gì để gọi |
| [V-48](#v-48) | Chặn 12 ca, 11 ca P1. Bốn cổng nhân viên chưa có endpoint |
| [V-12](#v-12) | Chặn 4 ca, 3 ca P1. Thiếu hệ số gam thì bo mạch cũng không có trần xung ngày |
| [V-10](#v-10) | Chặn 3 ca, 2 ca P1. Quyết định cách tính hạn mức khi mất mạng giữa lúc xả |
| [V-03](#v-03) | Chặn 1 ca, 1 ca P1, nhưng có thể làm cả chu trình thích ứng không chạy được trên bo thật |
| [V-04](#v-04) | Chặn 1 ca, 1 ca P1, nhưng là một trong năm biến của khóa an toàn |
| [V-24](#v-24) | Rủi ro rơ-le kẹt chưa có biện pháp. Không ca nào kiểm thay được quyết định này |

### Danh sách đầy đủ

Cột "Ca liên quan": **in đậm** là ca bị chặn tới khi chốt, chữ thường là ca vẫn chạy được phần còn lại.

| Mã | Vấn đề | Nguồn | Ca liên quan | Đề xuất | Hạn |
|---|---|---|---|---|:-:|
| <a id="v-01"></a>V-01 | **Đã chốt 26/12/2026: dùng SRS v1.6, openapi 0.2.1, asyncapi 0.2.0.** Việc còn lại: đưa bản này về repo kiểm chứng | OOSD `ac557ba` | Mọi ca | Merge `sprint-2` vào `main` ở OOSD, rồi chạy tay workflow đồng bộ | 3 |
| <a id="v-02"></a>V-02 | Mặt nạ hợp lệ là mọi tập con của `0x80808080`, hay chỉ 4 giá trị? | [SRS:805](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L805), [SRS:1501](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1501), [openapi:1149](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1149) ↔ [asyncapi:583](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L583) | **[FEED-14.10](test-cases/FEED.md#tc-feed-1410)** | Chỉ 4 giá trị, vì các tập con khác không ứng với hồ sơ nào | 5 |
| <a id="v-03"></a>V-03 | Một bữa có nhiều lệnh `FEEDER`. STM32 kiểm thời gian nghỉ cho từng lệnh, nhưng lệnh không có mã phiên. Xung thứ hai có bị chặn không? | [SRS:1065](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1065) ↔ [SRS:864](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L864), [asyncapi:562](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L562) | **[FEED-08.09](test-cases/FEED.md#tc-feed-0809)** | Thêm `sessionId` vào `FEEDER`, bo mạch bỏ qua thời gian nghỉ trong cùng phiên | 5 |
| <a id="v-04"></a>V-04 | Telemetry của bo không có trạng thái rơ-le, trong khi sự kiện nội bộ có `relayBitmap`. Bơm chạy theo lịch trên bo thì cloud không biết để tính `PUMP_QUIET` | [asyncapi:490](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L490) ↔ [asyncapi:377](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L377) | **[FEED-03.09](test-cases/FEED.md#tc-feed-0309)**, [FEED-04.06](test-cases/FEED.md#tc-feed-0406) | Thêm trạng thái rơ-le và thời điểm tắt bơm vào telemetry | 5 |
| <a id="v-05"></a>V-05 | Không có sự kiện để `svc-feeding-vision` nhờ `svc-iot-device` gửi `SET_SAFETY_PARAMS`, mà chỉ `svc-iot-device` được phát lệnh MQTT | [SRS:795](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L795), [asyncapi:13](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L13) | **[FEED-14.01](test-cases/FEED.md#tc-feed-1401)** | Thêm sự kiện mang tham số an toàn | 5 |
| <a id="v-06"></a>V-06 | Chưa có endpoint: dừng bữa đang chạy, bắt đầu chu trình thích ứng, lưu vùng ăn và ngưỡng thị giác, ghi kết quả chạy thử, bật tắt thích ứng | [SRS:866](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L866), [SRS:745](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L745), [SRS:746](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L746), [SRS:747](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L747) ↔ [openapi:1138](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1138) | **[FEED-05.02](test-cases/FEED.md#tc-feed-0502)**, **[FEED-05.03](test-cases/FEED.md#tc-feed-0503)**, **[FEED-06.03](test-cases/FEED.md#tc-feed-0603)**, **[FEED-06.04](test-cases/FEED.md#tc-feed-0604)**, **[FEED-07.01](test-cases/FEED.md#tc-feed-0701)**, **[FEED-07.05](test-cases/FEED.md#tc-feed-0705)**, **[FEED-08.08](test-cases/FEED.md#tc-feed-0808)**, **[FEED-08.13](test-cases/FEED.md#tc-feed-0813)**, **[FEED-08.14](test-cases/FEED.md#tc-feed-0814)**, **[FEED-15.01](test-cases/FEED.md#tc-feed-1501)**, **[FEED-15.02](test-cases/FEED.md#tc-feed-1502)**, **[FEED-15.03](test-cases/FEED.md#tc-feed-1503)**, **[FEED-16.01](test-cases/FEED.md#tc-feed-1601)**, **[FEED-16.02](test-cases/FEED.md#tc-feed-1602)**, **[FEED-16.03](test-cases/FEED.md#tc-feed-1603)**, **[FEED-16.04](test-cases/FEED.md#tc-feed-1604)**, **[FEED-17.01](test-cases/FEED.md#tc-feed-1701)** | Bổ sung hợp đồng trước khi viết mã Sprint 6 | 5 |
| <a id="v-07"></a>V-07 | **Đã chốt 27/12/2026: thêm trường xác nhận vào API tắt kênh; tắt pH hoặc nhiệt độ mà thiếu xác nhận thì trả 409.** | [openapi:412](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L412), [SRS:559](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L559) | [POND-10.03](test-cases/POND.md#tc-pond-1003), [POND-10.04](test-cases/POND.md#tc-pond-1004), [FEED-14.01](test-cases/FEED.md#tc-feed-1401), [FEED-14.03](test-cases/FEED.md#tc-feed-1403), [FEED-14.07](test-cases/FEED.md#tc-feed-1407) | OOP-37 thêm trường vào `openapi.yaml` trước khi viết mã | 3 |
| <a id="v-08"></a>V-08 | `endReason` không có giá trị cho: người dùng dừng, hết giờ chờ ACK, điều kiện đổi giữa bữa, chạm hạn mức, máy không nhả mồi. Tên trong SRS khác enum. Bảng phiên thiếu cột hồ sơ an toàn mà SRS yêu cầu ghi | [SRS:1846](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1846), [openapi:1192](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1192) ↔ [SRS:798](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L798), [SRS:866](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L866) | [FEED-03.22](test-cases/FEED.md#tc-feed-0322), [FEED-06.05](test-cases/FEED.md#tc-feed-0605), **[FEED-08.05](test-cases/FEED.md#tc-feed-0805)**, [FEED-08.06](test-cases/FEED.md#tc-feed-0806), **[FEED-08.08](test-cases/FEED.md#tc-feed-0808)** | Mở rộng enum, một nguyên nhân một giá trị | 5 |
| <a id="v-09"></a>V-09 | Bo mạch từ chối (`REJECTED_LOCAL`) có bật thời gian nghỉ không? | [SRS:1971](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1971) ↔ [SRS:976](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L976) | [FEED-05.06](test-cases/FEED.md#tc-feed-0506), [DEV-10.06](test-cases/DEV.md#tc-dev-1006) | Không bật khi 0 xung đã xả | 5 |
| <a id="v-10"></a>V-10 | Mất ACK hoặc ACK trễ: có trừ hạn mức không? Lệnh nhiều xung mất mạng giữa chừng thì bo chạy tiếp hay dừng? | [SRS:975](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L975), [SRS:1067](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1067) | **[FEED-09.02](test-cases/FEED.md#tc-feed-0902)**, **[FEED-09.03](test-cases/FEED.md#tc-feed-0903)**, **[FEED-09.05](test-cases/FEED.md#tc-feed-0905)** | Tạm trừ đủ số xung yêu cầu, sửa lại khi có số thật; bo chạy hết lệnh đã nhận | 5 |
| <a id="v-11"></a>V-11 | `QUOTA_OK` so bằng `<` hay `≤`, có cộng lượng sắp xả không? Xung vắt qua 00:00 tính ngày nào? Múi giờ trại cấu hình ở đâu? Lịch rơ-le trong hợp đồng cố định UTC+07:00 | [SRS:761](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L761), [SRS:778](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L778), [SRS:1520](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1520), [openapi:1072](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1072) | **[FEED-02.05](test-cases/FEED.md#tc-feed-0205)**, **[FEED-02.06](test-cases/FEED.md#tc-feed-0206)**, **[FEED-03.20](test-cases/FEED.md#tc-feed-0320)** | `đã dùng + sắp xả ≤ hạn mức`; tính theo giờ xả từng xung; ghi rõ chỉ hỗ trợ UTC+07:00 hoặc thêm trường múi giờ ở ao | 5 |
| <a id="v-12"></a>V-12 | Chưa có hệ số đổi xung sang gam, nên chưa tính được `daily_pulse_cap`. Không có trường khẩu phần một bữa dù SRS nói "hạn mức bữa/ngày" | [SRS:2882](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L2882), [SRS:2885](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L2885), [SRS:866](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L866), [openapi:1138](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1138) | **[FEED-03.20](test-cases/FEED.md#tc-feed-0320)**, **[FEED-08.05](test-cases/FEED.md#tc-feed-0805)**, **[FEED-08.10](test-cases/FEED.md#tc-feed-0810)**, **[FEED-08.11](test-cases/FEED.md#tc-feed-0811)** | Thêm hệ số gam mỗi giây và khẩu phần bữa vào hồ sơ | 5 |
| <a id="v-13"></a>V-13 | Chưa có số cho: dữ liệu cũ trên cloud, dung sai thời gian đóng rơ-le, thời gian báo mất camera | [SRS:804](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L804), [SRS:874](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L874), [SRS:905](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L905) | [FEED-04.01](test-cases/FEED.md#tc-feed-0401), **[FEED-07.05](test-cases/FEED.md#tc-feed-0705)**, **[FEED-09.01](test-cases/FEED.md#tc-feed-0901)**, **[FEED-09.05](test-cases/FEED.md#tc-feed-0905)**, [FEED-11.01](test-cases/FEED.md#tc-feed-1101) | 60 giây như STM32; +50 ms; 10 giây | 4 |
| <a id="v-14"></a>V-14 | **Đã chốt 27/12/2026: giữ mốc 90 giây như SRS, chấp nhận báo chậm tối đa 5 giây; trạng thái chỉ dựa vào heartbeat.** | [SRS:1407](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1407) ↔ [SRS:999](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L999) | [DEV-04.01](test-cases/DEV.md#tc-dev-0401), [DEV-04.02](test-cases/DEV.md#tc-dev-0402), [DEV-04.06](test-cases/DEV.md#tc-dev-0406) | Không còn việc | 3 |
| <a id="v-15"></a>V-15 | **Đã chốt 27/12/2026: API trả 202 ngay; kết quả hoặc hết giờ sau 3 giây báo qua WebSocket; bo Offline thì từ chối ngay.** | [openapi:462](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L462), [openapi:467](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L467) | [DEV-01.01](test-cases/DEV.md#tc-dev-0101), [DEV-01.03](test-cases/DEV.md#tc-dev-0103), [DEV-01.06](test-cases/DEV.md#tc-dev-0106) | OOP-41 sửa `openapi.yaml`: bỏ 504, thêm mã khi bo Offline | 3 |
| <a id="v-16"></a>V-16 | Lệnh tay cho tới 20 xung, khẩn cấp chỉ 10. Hẹn giờ không có trần. `emergencyMaxPulses` không có giá trị nhỏ nhất. Bo nhận quá trần thì từ chối hay cắt bớt? | [openapi:622](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L622), [openapi:660](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L660), [openapi:1159](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1159), [openapi:1169](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1169), [SRS:1066](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1066) | [FEED-01.10](test-cases/FEED.md#tc-feed-0110), [DEV-10.04](test-cases/DEV.md#tc-dev-1004), [DEV-07.04](test-cases/DEV.md#tc-dev-0704) | Đặt trần cho hẹn giờ; nhỏ nhất là 1; bo từ chối cả lệnh | 5 |
| <a id="v-17"></a>V-17 | Mẫu giờ của hồ sơ cho ăn nhận cả `24:00` và `99:99`, trong khi lịch rơ-le đã chặn. Chưa định nghĩa khung kề nhau, khung độ dài 0, đúng giờ kết thúc, khung qua nửa đêm. asyncapi chưa định nghĩa phần tử của `windows` và `feederTimers` | [openapi:1157](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1157), [openapi:1165](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1165) ↔ [openapi:1078](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1078); [SRS:754](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L754); [asyncapi:588](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L588) | [FEED-01.04](test-cases/FEED.md#tc-feed-0104), **[FEED-01.06](test-cases/FEED.md#tc-feed-0106)**, **[FEED-01.08](test-cases/FEED.md#tc-feed-0108)**, [FEED-03.18](test-cases/FEED.md#tc-feed-0318) | Dùng chung mẫu giờ của lịch rơ-le; khung là [bắt đầu, kết thúc); qua đêm thì tách hai khung | 5 |
| <a id="v-18"></a>V-18 | Bản 0.2.1 đã có 401, 403, 404, 422 cho các endpoint cho ăn. Còn lại: `PUT` hồ sơ cho ăn trả 422 không có thân lỗi, nên không kiểm được yêu cầu "chỉ rõ trường sai" | [openapi:605](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L605) ↔ [SRS:754](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L754) | [FEED-01.02](test-cases/FEED.md#tc-feed-0102) | Dùng `UnprocessableEntity` như các endpoint khác | 5 |
| <a id="v-19"></a>V-19 | Chủ ao phải nhận thông báo sau khi cho ăn khẩn cấp, nhưng không có sự kiện nào tới `svc-notification` | [SRS:933](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L933) | **[FEED-12.12](test-cases/FEED.md#tc-feed-1212)** | Cho `svc-notification` nhận thêm sự kiện kết quả xả | 6 |
| <a id="v-20"></a>V-20 | Token `step_up` dùng một lần hay nhiều lần trong 2 phút? Sai mục đích hoặc sai người trả 401 hay 403? | [SRS:928](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L928), [openapi:669](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L669) | **[FEED-13.06](test-cases/FEED.md#tc-feed-1306)**, **[FEED-13.12](test-cases/FEED.md#tc-feed-1312)**, **[FEED-13.13](test-cases/FEED.md#tc-feed-1313)**, [DEV-05.02](test-cases/DEV.md#tc-dev-0502) | Dùng một lần; trả 403 | 5 |
| <a id="v-21"></a>V-21 | Danh sách thao tác phải ghi kiểm toán không khớp: NFR có duyệt đơn, không có cho ăn khẩn cấp; ca kiểm thì ngược lại. Bảng kiểm toán không có cột lý do, minterm, số xung. Chưa rõ có ghi lần thất bại không. Bản ghi tạo lúc phát lệnh thì chưa biết số xung thực xả | [SRS:1370](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1370) ↔ [SRS:2824](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L2824); [SRS:930](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L930) ↔ [SRS:1705](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1705), [openapi:665](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L665) | **[FEED-12.03](test-cases/FEED.md#tc-feed-1203)**, **[FEED-12.04](test-cases/FEED.md#tc-feed-1204)**, **[NFR-08.03](test-cases/NFR.md#tc-nfr-0803)** | Ghi cả hai thao tác; thêm cột chi tiết và kết quả; ghi sau khi có ACK hoặc hết giờ | 5 |
| <a id="v-22"></a>V-22 | Chỉ tiêu bảng chân trị ghi `32/32` ở vài chỗ, trong khi FR yêu cầu 128 dòng | [SRS:1465](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1465), [SRS:1500](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1500) ↔ [SRS:808](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L808) | Chỉ số bao phủ ở mục 11 | Dùng 128 dòng, sửa SRS | 5 |
| <a id="v-23"></a>V-23 | **Đã chốt 02/01/2027: tải đo trên Docker Compose, độ trễ video đo thêm trên VPS. Trạm chuyển tiếp video dùng MediaMTX.** | [SRS:1320](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1320), [SRS:221](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L221) | [NFR-02.01](test-cases/NFR.md#tc-nfr-0201), [INFRA-10.02](test-cases/INFRA.md#tc-infra-1002), [INFRA-10.04](test-cases/INFRA.md#tc-infra-1004) | Đưa MediaMTX vào repo; ghi địa chỉ nhận video vào TT-10, ghi cổng vào [INFRA-10.02](test-cases/INFRA.md#tc-infra-1002) | 4 |
| <a id="v-24"></a>V-24 | Rơ-le kẹt đóng thì máy xả mãi. Không có đường đọc lại tiếp điểm, SRS không có yêu cầu phát hiện hay ngắt dự phòng | `hardware/connectors.md:29`, [SRS:874](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L874) | R-04, go/no-go mục 6 | Thêm cảm biến dòng hoặc rơ-le nối tiếp; nếu không, ghi rủi ro chấp nhận và hướng dẫn rút nguồn | 5 |
| <a id="v-25"></a>V-25 | **Đã chốt 27/12/2026: dùng bảng ở mục 7; dịch vụ cốt lõi là `svc-identity`, `svc-pond-config`, `svc-iot-device`, `svc-feeding-vision`, `svc-commerce-ops`.** Việc còn lại: ghi vào workflow | `workflow:93`, [SRS:1465](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1465) | [NFR-15.01](test-cases/NFR.md#tc-nfr-1501) | Sửa `docs/workflow.md` ở repo OOSD | 3 |
| <a id="v-26"></a>V-26 | Jira chưa có task cho FEED, COM, phần lớn OPS, dự báo, trợ lý; chưa có task kiểm thử cho OOP-32, OOP-33 và các task từ Sprint 3 | Jira project OOP | Xem [TRACEABILITY.md](TRACEABILITY.md#6-việc-còn-thiếu-trên-jira) | Tạo khi lập kế hoạch Sprint 3–5 | 4 |
| <a id="v-27"></a>V-27 | SRS mô tả chung [TC-FEED-03](test-cases/FEED.md#tc-feed-03), [TC-FEED-04](test-cases/FEED.md#tc-feed-04), [TC-FEED-14](test-cases/FEED.md#tc-feed-14). Cách chia ba mã trong [FEED.md](test-cases/FEED.md) có đúng ý nhóm không? | [SRS:2799](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L2799) | FEED-03, 04, 14 | Giữ cách chia hiện tại | 5 |
| <a id="v-28"></a>V-28 | Không có chỉ tiêu độ chính xác cho đếm cá và đếm cám. "Độ trễ mỗi khung < 200 ms" là trung bình hay mọi khung? | [SRS:1310](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1310), [SRS:2883](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L2883) | **[FEED-05.07](test-cases/FEED.md#tc-feed-0507)**, [NFR-02.02](test-cases/NFR.md#tc-nfr-0202) | Chốt sau khi đo thử ở Sprint 5; đo bằng P95 | 6 |
| <a id="v-29"></a>V-29 | Lệnh tay hoặc hẹn giờ đến khi một bữa khác đang chạy thì từ chối, xếp hàng hay chạy song song? | [SRS:1967](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1967), chỉ mô tả lệnh khẩn cấp ở [SRS:929](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L929) | **[FEED-03.23](test-cases/FEED.md#tc-feed-0323)** | Từ chối với 409, thêm lý do riêng | 5 |
| <a id="v-30"></a>V-30 | Sai mật khẩu bao nhiêu lần thì khóa, khóa bao lâu? Mã ở OOSD dùng 5 lần và 900 giây. SRS nói 401, hợp đồng có 429. Step-up cũng khóa nhưng hợp đồng không khai báo 429 | [SRS:462](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L462) ↔ [openapi:82](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L82), [openapi:140](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L140) | **[AUTH-01.06](test-cases/AUTH.md#tc-auth-0106)**, **[AUTH-01.07](test-cases/AUTH.md#tc-auth-0107)** | 5 lần, 15 phút, trả 429; khai báo 429 cho step-up | 3 |
| <a id="v-31"></a>V-31 | Chưa có API tạo, khóa tài khoản và đổi vai trò nhân viên. SRS yêu cầu ghi kiểm toán khi đổi phân quyền. `ADMIN` có được quét kho và xem ao của khách không? | [SRS:444](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L444), [SRS:456](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L456) | [AUTH-01.05](test-cases/AUTH.md#tc-auth-0105), **[AUTH-02.01](test-cases/AUTH.md#tc-auth-0201)**, [OPS-01.05](test-cases/OPS.md#tc-ops-0105), [NFR-06.01](test-cases/NFR.md#tc-nfr-0601) | Thêm API quản lý tài khoản cho `ADMIN`; lập bảng vai trò × endpoint; `ADMIN` không quét thay kho | 3 |
| <a id="v-32"></a>V-32 | **Đã chốt 02/01/2027: sau khi đăng xuất, access token cũ còn dùng được tới khi hết hạn 15 phút, chấp nhận điều này.** | [SRS:454](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L454) | [AUTH-01.17](test-cases/AUTH.md#tc-auth-0117) | Ghi vào tài liệu | 3 |
| <a id="v-33"></a>V-33 | Hồ sơ ao thiếu thể tích và đối tượng nuôi so với SRS. `deviceMac` bắt buộc khi tạo nên không tạo được ao chưa có bo. Chưa có độ dài tối đa của tên. Mã lỗi khi MAC của khách khác hoặc chưa bàn giao không có trong hợp đồng | [SRS:484](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L484), [SRS:497](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L497), [openapi:1028](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1028) | [POND-01.05](test-cases/POND.md#tc-pond-0105), [POND-02.01](test-cases/POND.md#tc-pond-0201), [POND-02.07](test-cases/POND.md#tc-pond-0207), [ADM-01.04](test-cases/ADM.md#tc-adm-0104) | Bổ sung trường; cho phép tạo ao không có MAC; tên tối đa 120 ký tự; trả 403 và 422 như mã ở OOSD | 3 |
| <a id="v-34"></a>V-34 | **Đã chốt 02/01/2027: lưới tối đa 12 cột. Thẻ đè nhau, vượt lưới hoặc trùng kênh thì API trả 422 và giữ bố cục cũ.** | [SRS:519](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L519), [openapi:1017](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1017) | [POND-03.06](test-cases/POND.md#tc-pond-0306) | Ghi giới hạn 12 cột và quy tắc trùng kênh vào `openapi.yaml`. `svc-pond-config` chưa chặn hai trường hợp này | 3 |
| <a id="v-35"></a>V-35 | **Đã chốt 02/01/2027: mã lỗi đầu dò gồm `PROBE_OPEN`, `PROBE_SHORT`, `SIGNAL_UNSTABLE`, `OUT_OF_RANGE`, `NOT_CALIBRATED`; khi có lỗi, `value` là `null`.** Phần đã chốt 01/01/2027: dải TDS 0–1000 ppm và nhiệt độ 0–60 °C theo SRS; mực nước tính bằng phần trăm, dải 0–100 | [SRS:398](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L398), [SRS:399](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L399), [SRS:400](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L400), [openapi:1131](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1131) | [POND-09.02](test-cases/POND.md#tc-pond-0902), [POND-09.03](test-cases/POND.md#tc-pond-0903), [MON-02.07](test-cases/MON.md#tc-mon-0207), [MON-02.08](test-cases/MON.md#tc-mon-0208) | Sửa bộ giả lập theo dải đã chốt (đang dùng 0–2000 và 0–50); ghi danh sách mã lỗi vào hợp đồng. `value` là `null` đã có từ openapi 0.2.3 | 3 |
| <a id="v-36"></a>V-36 | **Đã chốt một phần 01/01/2027: API đọc ao phải trả lại `notifyChannels` đã lưu.** Còn mở, xử lý ở Sprint 4: sự kiện ngưỡng chưa có `notifyChannels`; `svc-notification` lấy tên ao, chủ ao, email và số nhận tin từ đâu? | [openapi:1009](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1009), [SRS:652](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L652) | **[POND-08.04](test-cases/POND.md#tc-pond-0804)**, [POND-08.05](test-cases/POND.md#tc-pond-0805), **[MON-03.07](test-cases/MON.md#tc-mon-0307)**, **[MON-03.09](test-cases/MON.md#tc-mon-0309)** | Đưa kênh nhận và tên ao vào sự kiện | 4 |
| <a id="v-37"></a>V-37 | Hợp đồng chưa mô tả WebSocket: đường dẫn, bản tin xác thực, bản tin số đo, trạng thái rơ-le, mã đóng. Hiện chỉ có trong README của service | [openapi:462](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L462) | [AUTH-02.05](test-cases/AUTH.md#tc-auth-0205), [MON-01.02](test-cases/MON.md#tc-mon-0102), [MON-01.06](test-cases/MON.md#tc-mon-0106), [DEV-01.01](test-cases/DEV.md#tc-dev-0101) | Thêm kênh WebSocket vào asyncapi | 3 |
| <a id="v-38"></a>V-38 | **Đã chốt 02/01/2027: ngoài ngưỡng là Cảnh báo; lệch quá 25% khoảng ngưỡng là Nguy hiểm. Mốc 3 giây và 10 giây tính từ lúc hết thời gian duy trì. Cùng một sự cố thì báo lại sau 30 phút.** Ví dụ pH 6,5–8,5: dưới 6,0 hoặc trên 9,0 là Nguy hiểm | [SRS:617](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L617), [openapi:1008](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1008), [openapi:1207](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1207) | [MON-01.09](test-cases/MON.md#tc-mon-0109), [MON-03.06](test-cases/MON.md#tc-mon-0306), [MON-03.07](test-cases/MON.md#tc-mon-0307), [MON-04.01](test-cases/MON.md#tc-mon-0401), [MON-04.05](test-cases/MON.md#tc-mon-0405) | Ghi quy tắc mức và khoảng báo lại vào SRS. Câu chốt chưa nói trường hợp đã phục hồi rồi vượt lại khi chưa hết 30 phút | 3 |
| <a id="v-39"></a>V-39 | Có sự kiện `DeviceOffline` nhưng không có sự kiện thiết bị trở lại, nên `svc-notification` không báo phục hồi được | [asyncapi:400](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L400) | Chưa ca nào phụ thuộc. Thêm ca khi chốt | Thêm `DeviceOnline` | 3 |
| <a id="v-40"></a>V-40 | Ao mới cần bao nhiêu dữ liệu thì bắt đầu dự báo? Web lấy dải dự báo từ API nào? | [SRS:677](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L677) | **[MON-05.08](test-cases/MON.md#tc-mon-0508)**, **[MON-06.02](test-cases/MON.md#tc-mon-0602)** | 72 giờ dữ liệu; thêm endpoint đọc dự báo | 6 |
| <a id="v-41"></a>V-41 | Trợ lý: câu hỏi rỗng trả mã nào, số đo cũ bao lâu thì phải nói rõ, bộ SOP lấy ở đâu, dùng mô hình và nhà cung cấp nào? Cầu dao bảo vệ lời gọi nào và mở sau mấy lỗi? | [openapi:709](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L709), [SRS:1417](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1417) | [MON-07.07](test-cases/MON.md#tc-mon-0707), **[MICRO-01.03](test-cases/MICRO.md#tc-micro-0103)**, **[NFR-02.04](test-cases/NFR.md#tc-nfr-0204)** | Rỗng trả 422; quá 60 giây thì nói rõ; cầu dao bảo vệ lời gọi tới nhà cung cấp mô hình | 6 |
| <a id="v-42"></a>V-42 | "Messaging" là dịch vụ nào: Zalo, Telegram hay SMS? | [openapi:402](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L402), [SRS:655](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L655) | **[MON-03.08](test-cases/MON.md#tc-mon-0308)** | Chọn một dịch vụ có tài khoản thử miễn phí | 6 |
| <a id="v-43"></a>V-43 | **Đã chốt 02/01/2027: số đo cũ gửi bù không phát cảnh báo. Bo biết lô đã lưu nhờ `OFFLINE_SYNC_ACK` theo `batchId`.** | [SRS:1001](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1001), [SRS:1008](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1008), [asyncapi:511](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L511) | [MON-03.15](test-cases/MON.md#tc-mon-0315), [DEV-03.03](test-cases/DEV.md#tc-dev-0303), [DEV-03.04](test-cases/DEV.md#tc-dev-0304), [NFR-10.02](test-cases/NFR.md#tc-nfr-1002) | `OFFLINE_SYNC_ACK` đã có từ asyncapi 0.2.2. Câu chốt chưa nói khóa khử trùng (N-09), đề xuất dùng khóa của SRS. Lô gửi bù đã khóa theo `recorded_at` (OOP-42), luồng trực tiếp vẫn còn khóa cũ nên N-09 chưa đóng | 4 |
| <a id="v-44"></a>V-44 | **Đã chốt 02/01/2027: lịch chồng nhau thì API trả 422. Lịch qua nửa đêm và lịch dài tối đa 86.400 giây thì nhận. Bo mất giờ thì không chạy lịch, giữ trạng thái rơ-le cuối và ghi lỗi.** | [openapi:1074](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1074), [SRS:1077](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1077) | [DEV-02.04](test-cases/DEV.md#tc-dev-0204), [DEV-02.08](test-cases/DEV.md#tc-dev-0208) | Ghi các quy tắc này vào SRS và `openapi.yaml` | 4 |
| <a id="v-45"></a>V-45 | **Đã chốt 02/01/2027: Đang tải là `DOWNLOADING`; kiểm tra và khởi động lại là `FLASHING`; Hoàn tất là `SUCCEEDED`. Chờ tối đa 10 phút, bắt buộc có chữ ký. Web so phiên bản để báo có bản mới.** | [SRS:1035](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1035) ↔ [openapi:1117](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1117); [SRS:1361](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1361) | [DEV-05.03](test-cases/DEV.md#tc-dev-0503), [DEV-05.07](test-cases/DEV.md#tc-dev-0507), [DEV-06.04](test-cases/DEV.md#tc-dev-0604), [NFR-07.05](test-cases/NFR.md#tc-nfr-0705) | Ghi bảng ánh xạ, thời gian chờ và yêu cầu chữ ký vào SRS | 4 |
| <a id="v-46"></a>V-46 | **Đã chốt 02/01/2027: thêm vào hợp đồng người nhận, thanh toán, ghi chú, mã đơn, xem và hủy đơn, `Idempotency-Key`. Giữ hàng lúc đặt, trả hàng khi hủy. Duyệt sai trạng thái trả 409. Không làm đặt trước.** | [SRS:1101](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1101), [SRS:1111](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1111), [SRS:2017](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L2017) ↔ [openapi:786](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L786) | [COM-01.04](test-cases/COM.md#tc-com-0104), [COM-01.05](test-cases/COM.md#tc-com-0105), [COM-01.09](test-cases/COM.md#tc-com-0109), [COM-01.10](test-cases/COM.md#tc-com-0110), [OPS-02.01](test-cases/OPS.md#tc-ops-0201), [OPS-02.03](test-cases/OPS.md#tc-ops-0203), [OPS-02.05](test-cases/OPS.md#tc-ops-0205), [ADM-01.06](test-cases/ADM.md#tc-adm-0106), [ADM-01.08](test-cases/ADM.md#tc-adm-0108) | Bổ sung `openapi.yaml`. Câu chốt chưa nói mã lỗi khi gói không tồn tại, khi quét mã không có hoặc quét trùng; ghi rõ cùng lúc sửa hợp đồng | 4 |
| <a id="v-47"></a>V-47 | Tạo phiếu trả 201 không có thân nên không có mã phiếu. Chưa có endpoint xem phiếu và dòng thời gian, chưa có trường ảnh. Mã lỗi khi serial không tồn tại? Dung lượng ảnh tối đa? Chẩn đoán tự đính kèm lưu ở đâu? | [openapi:864](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L864), [SRS:1136](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1136), [SRS:1139](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1139), [SRS:1133](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1133) | [COM-03.01](test-cases/COM.md#tc-com-0301), [COM-03.02](test-cases/COM.md#tc-com-0302), **[COM-03.05](test-cases/COM.md#tc-com-0305)**, [COM-03.06](test-cases/COM.md#tc-com-0306), **[COM-03.07](test-cases/COM.md#tc-com-0307)** | Trả phiếu trong thân 201; thêm `GET /tickets`; ảnh tối đa 5 MB | 5 |
| <a id="v-48"></a>V-48 | Chưa có endpoint cho: hoàn tất đóng gói, giao lắp và checklist, tạm hoãn, ghi biên bản sửa chữa, đóng phiếu, CSKH nhận, trả lời, chuyển tuyến. Mỗi dòng đơn chỉ gắn được một thiết bị dù số lượng có thể lớn hơn 1. Mục checklist nào bắt buộc? Ai đổi MAC khi thay bo? | [SRS:1162](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1162), [SRS:1187](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1187), [SRS:1246](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1246), [SRS:1896](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1896) | **[OPS-01.04](test-cases/OPS.md#tc-ops-0104)**, **[OPS-03.02](test-cases/OPS.md#tc-ops-0302)**, **[OPS-03.03](test-cases/OPS.md#tc-ops-0303)**, **[OPS-03.06](test-cases/OPS.md#tc-ops-0306)**, **[OPS-04.02](test-cases/OPS.md#tc-ops-0402)**, **[OPS-04.03](test-cases/OPS.md#tc-ops-0403)**, **[OPS-04.04](test-cases/OPS.md#tc-ops-0404)**, **[OPS-05.02](test-cases/OPS.md#tc-ops-0502)**, **[OPS-05.03](test-cases/OPS.md#tc-ops-0503)**, **[OPS-06.01](test-cases/OPS.md#tc-ops-0601)**, **[OPS-06.02](test-cases/OPS.md#tc-ops-0602)**, **[OPS-06.04](test-cases/OPS.md#tc-ops-0604)** | Bổ sung hợp đồng trước Sprint 5; mọi mục checklist đều bắt buộc; kỹ thuật viên bảo trì đổi MAC qua phiếu | 5 |
| <a id="v-49"></a>V-49 | Chưa có endpoint Admin: nhập lô, từ chối đơn, phân công, thống kê. Định dạng tệp nhập lô? Lô có dòng lỗi thì lưu dòng đúng hay bỏ cả lô? Doanh số có tính đơn hủy không? Số node online lấy từ service nào? Thời gian xử lý phiếu tính từ đâu? | [SRS:1271](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1271), [SRS:1276](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1276), [SRS:1282](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1282) | **[OPS-06.06](test-cases/OPS.md#tc-ops-0606)**, **[ADM-01.01](test-cases/ADM.md#tc-adm-0101)**, **[ADM-01.02](test-cases/ADM.md#tc-adm-0102)**, **[ADM-01.08](test-cases/ADM.md#tc-adm-0108)**, **[ADM-02.01](test-cases/ADM.md#tc-adm-0201)**, **[ADM-02.02](test-cases/ADM.md#tc-adm-0202)**, **[ADM-02.03](test-cases/ADM.md#tc-adm-0203)** | CSV; bỏ cả lô khi có dòng lỗi; không tính đơn hủy | 5 |
| <a id="v-50"></a>V-50 | Tên trạng thái đơn trong SRS khác enum. `Tạm hoãn / Cần xử lý lại` không có trong enum đơn hàng | [SRS:1197](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1197) ↔ [openapi:1198](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1198) | **[OPS-03.05](test-cases/OPS.md#tc-ops-0305)** | Thêm trạng thái tạm hoãn vào nhiệm vụ giao lắp, không thêm vào đơn | 5 |
| <a id="v-51"></a>V-51 | Bảo hành bao nhiêu tháng? Hết hạn thì từ chối phiếu hay vẫn nhận và tính phí? | [SRS:1132](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1132), [SRS:1191](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1191) | **[COM-03.04](test-cases/COM.md#tc-com-0304)**, **[OPS-03.04](test-cases/OPS.md#tc-ops-0304)** | 12 tháng; vẫn nhận phiếu, đánh dấu hết bảo hành | 5 |
| <a id="v-52"></a>V-52 | Cho phép TLS 1.2 và 1.3 hay chỉ 1.3 cho HTTPS? Kết nối nội bộ giữa container có cần mã hóa không? | [SRS:1361](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1361) ↔ [SRS:425](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L425) | **[NFR-07.02](test-cases/NFR.md#tc-nfr-0702)** | Cho cả 1.2 và 1.3; nội bộ không bắt buộc | 3 |
| <a id="v-53"></a>V-53 | Chưa có script và lịch sao lưu `pg_dump`. Giữ mấy bản, để ở đâu? | [SRS:1386](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1386) | **[NFR-09.02](test-cases/NFR.md#tc-nfr-0902)**, **[NFR-09.03](test-cases/NFR.md#tc-nfr-0903)** | Chạy hằng đêm, giữ 7 bản, để ngoài VPS | 7 |
| <a id="v-54"></a>V-54 | Kong giới hạn 120 lượt mỗi phút theo IP. Thử tải 50 người dùng từ một máy sẽ bị chặn, lỗi không phải do hệ thống yếu. Nhiều người trong một trại dùng chung IP cũng bị ảnh hưởng | [SRS:1320](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1320), cấu hình Kong ở OOSD (`KONG_RATE_LIMIT_MINUTE`) | **[NFR-03.01](test-cases/NFR.md#tc-nfr-0301)**, **[NFR-03.02](test-cases/NFR.md#tc-nfr-0302)**, [INFRA-04.04](test-cases/INFRA.md#tc-infra-0404) | Nới giới hạn khi thử tải và ghi rõ trong báo cáo; cân nhắc giới hạn theo người dùng | 7 |
| <a id="v-55"></a>V-55 | **Đã chốt 02/01/2027: Admin cấp tài khoản MQTT riêng cho từng MAC, nạp vào bo lúc xuất xưởng. Khách chỉ nhập MAC để gắn bo vào ao. Dùng một cấu hình Mosquitto cho cả `infra/` và `deploy/`.** | [SRS:1343](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1343), [asyncapi:13](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L13), `infra/mosquitto/mosquitto.conf` | [NFR-05.05](test-cases/NFR.md#tc-nfr-0505), [INFRA-06.02](test-cases/INFRA.md#tc-infra-0602), [INFRA-06.03](test-cases/INFRA.md#tc-infra-0603), [INFRA-07.01](test-cases/INFRA.md#tc-infra-0701), [INFRA-07.02](test-cases/INFRA.md#tc-infra-0702), [INFRA-07.03](test-cases/INFRA.md#tc-infra-0703) | OOP-52 làm API cấp, cấp lại và khóa tài khoản; khóa thì ngắt cả phiên đang kết nối. OOP-53 nạp mật khẩu vào bo | 4 |
| <a id="v-56"></a>V-56 | Chưa có máy macOS và iPhone để thử Safari | [SRS:1488](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1488) | **[NFR-16.01](test-cases/NFR.md#tc-nfr-1601)**, **[NFR-16.02](test-cases/NFR.md#tc-nfr-1602)** | Mượn máy trước Sprint 7; không có thì ghi là phần chưa kiểm | 7 |
| <a id="v-57"></a>V-57 | **Đã chốt 27/12/2026: CRC-16/CCITT-FALSE, mỗi dòng tối đa 2048 byte, chờ ACK 2,5 giây, theo firmware ESP32 đã merge.** | [SRS:402](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L402), [firmware ESP32](https://github.com/ngnsusinn/aquacare-oosd/blob/7b1d2d4/firmware/esp32-iot/README.md?plain=1#L19), OOP-39 | [INFRA-11.01](test-cases/INFRA.md#tc-infra-1101), [INFRA-11.02](test-cases/INFRA.md#tc-infra-1102) | OOP-39 chốt số lần gửi lại, ghi khung tin vào `hardware/`, tắt chế độ nhận dòng không có CRC | 3 |
| <a id="v-58"></a>V-58 | SRS không có yêu cầu nào cho bước khách cài WiFi cho bo, trong khi D-07 và OOP-53 cần. Chưa có tiêu chí nghiệm thu ở mức SRS | [SRS:208](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L208), OOP-53 | [INFRA-12.01](test-cases/INFRA.md#tc-infra-1201) | Thêm yêu cầu cài WiFi vào SRS, lấy tiêu chí của OOP-53 | 4 |

Hai điểm sau đã rõ hướng, chỉ cần sửa tài liệu ở OOSD: nút trên `UI-007` ghi "Xả 1 xung" ([SRS:386](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L386)) trong khi `FR-DEV-001` là "Xả N xung" ([SRS:963](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L963)); mốc MS-05 trong WBS còn ghi `32/32` ở tên mốc (`WBS:247`).
