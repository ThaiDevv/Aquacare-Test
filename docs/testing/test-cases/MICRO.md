# Test case nhóm MICRO: cô lập lỗi, chống trùng và triển khai độc lập

| Mục | Giá trị |
|---|---|
| Phiên bản tài liệu | 0.2 (bản nháp chờ duyệt) |
| Yêu cầu phủ | `NFR-REL-004`, `NFR-MAINT-003`; phần liên quan của `CON-MICRO-001` đến `CON-MICRO-003` |
| Số ca | 19 ca con, thuộc 4 mã `TC-MICRO-*` (P1: 16, P2: 3) |
| Mốc tham chiếu | SRS v1.6, openapi 0.2.1, asyncapi 0.2.0. Xem [README.md](README.md#1-cách-đọc) |
| Trạng thái chạy | Chưa ca nào được chạy. File này chỉ mô tả ca, không ghi kết quả |

Đọc [README.md](README.md) trước: cách đọc ca, môi trường, dữ liệu và thủ tục `TT-xx` dùng chung nằm ở đó. Vấn đề `V-xx` nằm ở [TEST-PLAN.md](../TEST-PLAN.md#16-vấn-đề-cần-chốt).

## 1. Phạm vi và dữ liệu riêng của nhóm

Ca gây lỗi chỉ chạy ở MT-1, MT-2. Không dừng service hay cắt mạng trên VPS đang có người dùng.

**Đã có từ Sprint 1.** Truy vết 20 giao dịch qua Kong (`TC-OOP5-08`), mất và phục hồi CSDL (`TC-OOP4-07`, `TC-OOP5-07A`, `TC-OOP5-07B`), dựng lại một container (`TC-OOP4-10`, `TC-OOP5-10`), RabbitMQ tự phục hồi (`TC-OOP7-07`). Các ca dưới đây kiểm theo đúng chỉ tiêu của SRS và trên hệ đầy đủ 7 service, không thay cho hồ sơ cũ.

**Cách đếm telemetry không mất.** Bộ giả lập chạy `--count N --interval 1`, thoát mã `0` nghĩa là broker đã nhận đủ N bản tin. Đếm trong CSDL phải ra `4 × N` dòng của khoảng thời gian đó, vì mỗi bản tin có 4 kênh.

**Ngoài nhóm này:** từng loại sự kiện của Cho ăn có ca chống trùng riêng ở [FEED.md](FEED.md). Sao lưu và chạy 72 giờ ở [NFR.md](NFR.md).

## 2. Danh mục ca

| Ca gốc | Yêu cầu | Nội dung | Số ca con | P1 | P2 | P3 |
|---|---|---|---:|---:|---:|---:|
| [TC-MICRO-01](#tc-micro-01) | `NFR-REL-004` | Dừng `svc-ai-rag` 10 phút không ảnh hưởng luồng cốt lõi | 4 | 3 | 1 | 0 |
| [TC-MICRO-02](#tc-micro-02) | `NFR-REL-004` | Dừng `svc-commerce-ops`, chống trùng sự kiện và hàng đợi thư chết | 7 | 6 | 1 | 0 |
| [TC-MICRO-03](#tc-micro-03) | `NFR-MAINT-003` | Triển khai lại một service không làm lỗi service khác | 3 | 3 | 0 | 0 |
| [TC-MICRO-04](#tc-micro-04) | `NFR-MAINT-003` | Kiểm tra sức khỏe và truy vết giao dịch | 5 | 4 | 1 | 0 |
| **Tổng** | | | **19** | **16** | **3** | **0** |

| Mã | Tên | Mức | Cách chạy | Ưu tiên | Sprint | Mức sẵn sàng |
|---|---|---|---|---|---|---|
| [TC-MICRO-01.01](#tc-micro-0101) | Telemetry không mất khi dừng `svc-ai-rag` | SYSTEM | HYBRID | P1 | 7 | Sẵn sàng |
| [TC-MICRO-01.02](#tc-micro-0102) | Lệnh rơ-le vẫn nhận ACK khi `svc-ai-rag` dừng | SYSTEM | AUTOMATED | P1 | 7 | Chờ tính năng |
| [TC-MICRO-01.03](#tc-micro-0103) | Cầu dao trong `svc-ai-rag` mở trong 2 giây | INTEGRATION | AUTOMATED | P1 | 7 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-MICRO-01.04](#tc-micro-0104) | Web báo trợ lý tạm ngừng, phần còn lại dùng bình thường | SYSTEM | MANUAL | P2 | 7 | Chờ tính năng |
| [TC-MICRO-02.01](#tc-micro-0201) | Telemetry không mất khi dừng `svc-commerce-ops` | SYSTEM | HYBRID | P1 | 7 | Sẵn sàng |
| [TC-MICRO-02.02](#tc-micro-0202) | Lệnh rơ-le vẫn nhận ACK khi `svc-commerce-ops` dừng | SYSTEM | AUTOMATED | P1 | 7 | Chờ tính năng |
| [TC-MICRO-02.03](#tc-micro-0203) | Phát lại 1.000 sự kiện trùng không sinh bản ghi trùng | INTEGRATION | AUTOMATED | P1 | 7 | Chờ tính năng;Chờ đồng bộ |
| [TC-MICRO-02.04](#tc-micro-0204) | Trùng `eventId` nhưng khác nội dung | INTEGRATION | AUTOMATED | P2 | 7 | Chờ tính năng;Chờ đồng bộ |
| [TC-MICRO-02.05](#tc-micro-0205) | Sự kiện hỏng vào đúng hàng đợi thư chết | INTEGRATION | AUTOMATED | P1 | 7 | Chờ tính năng;Chờ đồng bộ |
| [TC-MICRO-02.06](#tc-micro-0206) | RabbitMQ dừng thì sự kiện chờ trong outbox | INTEGRATION | AUTOMATED | P1 | 7 | Chờ tính năng |
| [TC-MICRO-02.07](#tc-micro-0207) | Service lỗi giữa ghi dữ liệu và phát sự kiện | INTEGRATION | AUTOMATED | P1 | 7 | Chờ tính năng |
| [TC-MICRO-03.01](#tc-micro-0301) | Dựng lại lần lượt 7 service, thăm dò 6 service còn lại | SYSTEM | HYBRID | P1 | 7 | Sẵn sàng |
| [TC-MICRO-03.02](#tc-micro-0302) | Kong không cần khởi động lại khi service đổi địa chỉ | SYSTEM | HYBRID | P1 | 7 | Sẵn sàng |
| [TC-MICRO-03.03](#tc-micro-0303) | Service không giữ trạng thái trong container | SYSTEM | HYBRID | P1 | 7 | Chờ tính năng;Chờ đồng bộ |
| [TC-MICRO-04.01](#tc-micro-0401) | Đủ 7 service có `/health/live` và `/health/ready` | INTEGRATION | AUTOMATED | P1 | 7 | Sẵn sàng |
| [TC-MICRO-04.02](#tc-micro-0402) | Mất CSDL thì `ready` báo lỗi, `live` vẫn tốt | INTEGRATION | HYBRID | P1 | 7 | Sẵn sàng |
| [TC-MICRO-04.03](#tc-micro-0403) | Truy vết 20 giao dịch qua từ 2 service trở lên | SYSTEM | HYBRID | P1 | 7 | Chờ tính năng;Chờ đồng bộ |
| [TC-MICRO-04.04](#tc-micro-0404) | Thiếu mã truy vết thì hệ thống tự sinh | INTEGRATION | AUTOMATED | P2 | 7 | Sẵn sàng |
| [TC-MICRO-04.05](#tc-micro-0405) | Log không lộ bí mật | SYSTEM | HYBRID | P1 | 7 | Chờ tính năng;Chờ đồng bộ |

## 3. Test case

<a id="tc-micro-01"></a>

### TC-MICRO-01: Dừng `svc-ai-rag` 10 phút không ảnh hưởng luồng cốt lõi

Yêu cầu: `NFR-REL-004`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-micro-0101"></a>

#### TC-MICRO-01.01 · Telemetry không mất khi dừng `svc-ai-rag`

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-01 |
| Requirement_IDs | NFR-REL-004;FR-MON-001 | Acceptance Criteria | NFR-REL-004: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Mọi service báo khỏe. `AO-A` gắn `MAC-A`.

**Test_Data**

- 660 bản tin, mỗi giây 1 bản. Dừng `svc-ai-rag` từ giây 30 đến giây 630.

**Test_Steps**

1. Chạy `python simulator.py --mac A1B2C3D4E5F6 --interval 1 --count 660`.
2. Giây 30: `docker compose stop svc-ai-rag`. Giây 630: `docker compose start svc-ai-rag`.
3. Đếm dòng telemetry của `MAC-A` trong khoảng chạy.

**Expected_Result**

- Bộ giả lập thoát mã `0`.
- `telemetry_logs` tăng đúng 2.640 dòng.
- `svc-iot-device` báo `/health/ready` = `200` trong suốt 10 phút.

**Bằng chứng:** Log bộ giả lập, giờ dừng và bật, kết quả đếm.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-micro-0102"></a>

#### TC-MICRO-01.02 · Lệnh rơ-le vẫn nhận ACK khi `svc-ai-rag` dừng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-01 |
| Requirement_IDs | NFR-REL-004;FR-DEV-003 | Acceptance Criteria | NFR-REL-004: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `svc-ai-rag` đang dừng. Bộ giả lập biết trả ACK.

**Test_Data**

- 60 lệnh bật, tắt xen kẽ rơ-le `AERATOR`, mỗi 10 giây 1 lệnh, trong 10 phút.

**Test_Steps**

1. Gửi 60 lệnh, mỗi lệnh có `Idempotency-Key` riêng.
2. Ghi mã trả về và trạng thái ACK.

**Expected_Result**

- 60/60 lệnh nhận ACK. Số lệnh không có ACK = 0.

**Bằng chứng:** Bảng 60 dòng: giờ, mã HTTP, thời gian ACK.

**Dọn dẹp:** Bật lại `svc-ai-rag`. [TT-26](README.md#tt-26).

<a id="tc-micro-0103"></a>

#### TC-MICRO-01.03 · Cầu dao trong `svc-ai-rag` mở trong 2 giây

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-01 |
| Requirement_IDs | NFR-REL-004;FR-MON-004;COM-005 | Acceptance Criteria | NFR-REL-004: Chỉ tiêu |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- `svc-ai-rag` trỏ tới hai máy chủ HTTP giả viết trong bộ test: một thay cho dịch vụ trả số đo mới nhất, một thay cho mô hình ngôn ngữ.
- [V-41](../TEST-PLAN.md#v-41) đã chốt tên phụ thuộc và ngưỡng mở cầu dao.

**Test_Data**

- A: phụ thuộc trả `503` ngay. B: phụ thuộc nhận kết nối nhưng không trả lời.

**Test_Steps**

1. Tạo sự cố, ghi giờ của yêu cầu lỗi đầu tiên.
2. Gửi 20 yêu cầu trong 5 giây.
3. Ghi giờ cầu dao chuyển sang mở, và số yêu cầu còn chạm tới phụ thuộc sau đó.
4. Khôi phục phụ thuộc, chờ cầu dao đóng lại.

**Expected_Result**

- Cả A và B: từ lỗi đầu tiên đến lúc mở ≤ 2,0 giây.
- Sau khi mở: 0 yêu cầu chạm phụ thuộc cho tới lúc thử lại.
- Sau khi khôi phục: yêu cầu kế tiếp được phục vụ, không phải khởi động lại service.

**Bằng chứng:** Log cầu dao có mốc giờ, đếm yêu cầu ở phụ thuộc giả.

**Dọn dẹp:** Testcontainers tự xóa.

**Ghi chú:** SRS không nói rõ cầu dao này bảo vệ lời gọi nào ([SRS:1417](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1417)). Ghi ở [V-41](../TEST-PLAN.md#v-41).

<a id="tc-micro-0104"></a>

#### TC-MICRO-01.04 · Web báo trợ lý tạm ngừng, phần còn lại dùng bình thường

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-01 |
| Requirement_IDs | NFR-REL-004;FR-MON-004;NFR-USA-002 | Acceptance Criteria | NFR-REL-004: Quy tắc |
| Test_Level | SYSTEM | Test_Type | USABILITY;RELIABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `TK-A` mở trang `AO-A`. `svc-ai-rag` đang dừng.

**Test_Data**

- 1 câu hỏi cho trợ lý, 1 lần đổi ngưỡng, 1 lần mở biểu đồ 24 giờ.

**Test_Steps**

1. Gửi câu hỏi.
2. Đổi ngưỡng, mở biểu đồ.

**Expected_Result**

- Ô trợ lý báo tạm không dùng được bằng tiếng Việt, không hiện `502`, `503` hay dấu vết lỗi.
- Đổi ngưỡng và biểu đồ hoàn tất. Số đo vẫn cập nhật.

**Bằng chứng:** Ảnh màn hình.

**Dọn dẹp:** Bật lại `svc-ai-rag`.

<a id="tc-micro-02"></a>

### TC-MICRO-02: Dừng `svc-commerce-ops`, chống trùng sự kiện và hàng đợi thư chết

Yêu cầu: `NFR-REL-004`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-micro-0201"></a>

#### TC-MICRO-02.01 · Telemetry không mất khi dừng `svc-commerce-ops`

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-02 |
| Requirement_IDs | NFR-REL-004;FR-MON-001 | Acceptance Criteria | NFR-REL-004: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Mọi service báo khỏe. `AO-A` gắn `MAC-A`.

**Test_Data**

- 660 bản tin, mỗi giây 1 bản. Dừng `svc-commerce-ops` từ giây 30 đến giây 630.

**Test_Steps**

1. Chạy `python simulator.py --mac A1B2C3D4E5F6 --interval 1 --count 660`.
2. Dừng rồi bật lại `svc-commerce-ops` theo mốc trên ([TT-19](README.md#tt-19)).
3. Đếm dòng telemetry của khoảng chạy.

**Expected_Result**

- Bộ giả lập thoát mã `0`. `telemetry_logs` tăng đúng 2.640 dòng.
- Khi `svc-commerce-ops` bật lại, `/health/ready` trả `200` trong 60 giây.

**Bằng chứng:** Log bộ giả lập, giờ dừng và bật, kết quả đếm.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** Mốc 60 giây do bộ test đặt.

<a id="tc-micro-0202"></a>

#### TC-MICRO-02.02 · Lệnh rơ-le vẫn nhận ACK khi `svc-commerce-ops` dừng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-02 |
| Requirement_IDs | NFR-REL-004;FR-DEV-003 | Acceptance Criteria | NFR-REL-004: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `svc-commerce-ops` đang dừng. Bộ giả lập biết trả ACK.

**Test_Data**

- 60 lệnh bật, tắt xen kẽ rơ-le `PUMP`, mỗi 10 giây 1 lệnh.

**Test_Steps**

1. Gửi 60 lệnh, mỗi lệnh có `Idempotency-Key` riêng.

**Expected_Result**

- 60/60 lệnh nhận ACK.

**Bằng chứng:** Bảng 60 dòng.

**Dọn dẹp:** Bật lại `svc-commerce-ops`. [TT-26](README.md#tt-26).

<a id="tc-micro-0203"></a>

#### TC-MICRO-02.03 · Phát lại 1.000 sự kiện trùng không sinh bản ghi trùng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-02 |
| Requirement_IDs | NFR-REL-004;FR-MON-002;NFR-SEC-004;SYS-INT-005 | Acceptance Criteria | NFR-REL-004: Chỉ tiêu |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- RabbitMQ và PostgreSQL thật (Testcontainers). Bảng đích rỗng.

**Test_Data**

- Mỗi bên tiêu thụ 1 loại sự kiện: `svc-identity` nhận `SensitiveActionPerformed`, `svc-pond-config` nhận `DeviceProvisioned`, `svc-iot-device` nhận `ThresholdUpdated`, `svc-notification` nhận `SensorThresholdBreached`.

**Test_Steps**

1. Với từng bên: phát 1 sự kiện hợp lệ, rồi phát lại đúng phong bì đó 1.000 lần.
2. Chờ hàng đợi về 0, đếm dòng ở bảng đích.

**Expected_Result**

- Mỗi bên có đúng 1 bản ghi nghiệp vụ. Số bản ghi trùng = 0.
- Hàng đợi chính rỗng, DLQ rỗng.

**Bằng chứng:** Báo cáo test, số dòng, số tin trong hàng đợi.

**Dọn dẹp:** Testcontainers tự xóa.

**Ghi chú:** Bên tiêu thụ của `svc-iot-device`, `svc-notification` chưa có mã. Hai bên đầu đã có ở OOSD.

<a id="tc-micro-0204"></a>

#### TC-MICRO-02.04 · Trùng `eventId` nhưng khác nội dung

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-02 |
| Requirement_IDs | NFR-REL-004 | Acceptance Criteria | NFR-REL-004: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `svc-pond-config` đã xử lý 1 sự kiện `DeviceProvisioned` có `eventId` = `E1` cho `MAC-1`.

**Test_Data**

- Sự kiện thứ hai cùng `eventId` = `E1`, cho `MAC-2`.

**Test_Steps**

1. Phát sự kiện thứ hai.

**Expected_Result**

- Sự kiện thứ hai bị bỏ qua. `MAC-2` không được thêm.
- Hàng đợi chính rỗng.

**Bằng chứng:** Báo cáo test, kết quả truy vấn.

**Dọn dẹp:** Testcontainers tự xóa.

<a id="tc-micro-0205"></a>

#### TC-MICRO-02.05 · Sự kiện hỏng vào đúng hàng đợi thư chết

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-02 |
| Requirement_IDs | NFR-REL-004;NFR-SEC-004 | Acceptance Criteria | NFR-REL-004: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `svc-identity` đang chạy. DLQ `svc-identity.audit.sensitive-action.performed.dlq` rỗng.

**Test_Data**

- 1 sự kiện `actionCode` = `KHONG_CO`, 1 sự kiện không phải JSON, 1 sự kiện hợp lệ. Phát theo thứ tự này.

**Test_Steps**

1. Phát 3 sự kiện.
2. Đếm tin ở DLQ và dòng `audit_logs`.

**Expected_Result**

- DLQ có đúng 2 tin. `audit_logs` thêm đúng 1 dòng, của sự kiện hợp lệ.
- Tin hỏng không chặn tin hợp lệ.

**Bằng chứng:** Số tin, kết quả truy vấn.

**Dọn dẹp:** Testcontainers tự xóa.

**Ghi chú:** Hợp đồng quy định DLQ tên `<service>.<event>.dlq` ([asyncapi:11](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L11)).

<a id="tc-micro-0206"></a>

#### TC-MICRO-02.06 · RabbitMQ dừng thì sự kiện chờ trong outbox

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-02 |
| Requirement_IDs | NFR-REL-004;CON-MICRO-001 | Acceptance Criteria | NFR-REL-004: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `TK-ADMIN` có 1 đơn `PENDING` để duyệt.

**Test_Data**

- Dừng RabbitMQ 60 giây.

**Test_Steps**

1. Dừng RabbitMQ, duyệt đơn.
2. Bật RabbitMQ.
3. Đếm sự kiện `OrderApproved` nhận được.

**Expected_Result**

- Lúc RabbitMQ dừng: duyệt đơn vẫn trả `200`, có 1 dòng trong `outbox_events` chưa gửi.
- Sau khi bật lại: nhận đúng 1 `OrderApproved` trong 30 giây.

**Bằng chứng:** Báo cáo test, nội dung `outbox_events`.

**Dọn dẹp:** Testcontainers tự xóa.

**Ghi chú:** Mốc 30 giây do bộ test đặt.

<a id="tc-micro-0207"></a>

#### TC-MICRO-02.07 · Service lỗi giữa ghi dữ liệu và phát sự kiện

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-02 |
| Requirement_IDs | NFR-REL-004;CON-MICRO-001 | Acceptance Criteria | NFR-REL-004: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Bộ phát outbox bị cho ném lỗi ngay sau khi giao dịch CSDL hoàn tất. Dùng `svc-commerce-ops`, thao tác duyệt đơn.

**Test_Data**

- 1 đơn `PENDING`.

**Test_Steps**

1. Duyệt đơn, dừng tiến trình đột ngột, khởi động lại.
2. Lặp lại với lỗi ném trước khi giao dịch hoàn tất.

**Expected_Result**

- Lần 1: đơn `APPROVED` và có ít nhất 1 `OrderApproved` mang cùng `eventId`.
- Lần 2: đơn vẫn `PENDING`, không có sự kiện nào.

**Bằng chứng:** Báo cáo test, kết quả truy vấn.

**Dọn dẹp:** Testcontainers tự xóa.

<a id="tc-micro-03"></a>

### TC-MICRO-03: Triển khai lại một service không làm lỗi service khác

Yêu cầu: `NFR-MAINT-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-micro-0301"></a>

#### TC-MICRO-03.01 · Dựng lại lần lượt 7 service, thăm dò 6 service còn lại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-03 |
| Requirement_IDs | NFR-MAINT-003;CON-MICRO-002 | Acceptance Criteria | NFR-MAINT-003: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Đủ 7 service báo khỏe.

**Test_Data**

- Cổng 8081 đến 8087. Mỗi service dựng lại 1 lần bằng `docker compose up -d --no-deps --build <service>`.

**Test_Steps**

1. Chạy vòng thăm dò, mỗi giây gọi `/health/ready` của cả 7 cổng, ghi giờ và mã.
2. Dựng lại từng service, chờ khỏe rồi mới sang service kế tiếp.
3. Lọc kết quả theo từng lượt.

**Expected_Result**

- 7 lượt: số lỗi ở 6 service không dựng lại = 0.
- Service được dựng lại gián đoạn ≤ 30 giây.

**Bằng chứng:** Tệp thăm dò, bảng 7 dòng.

**Dọn dẹp:** Không cần.

<a id="tc-micro-0302"></a>

#### TC-MICRO-03.02 · Kong không cần khởi động lại khi service đổi địa chỉ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-03 |
| Requirement_IDs | NFR-MAINT-003;CON-MICRO-002 | Acceptance Criteria | NFR-MAINT-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Đủ 7 service báo khỏe.

**Test_Data**

- `svc-iot-device`, dựng lại bằng `--force-recreate`.

**Test_Steps**

1. Ghi IP cũ của container. Dựng lại, ghi IP mới.
2. Gọi 1 đường dẫn của service này qua Kong mỗi giây trong 60 giây.

**Expected_Result**

- Sau khi service khỏe lại ≤ 5 giây, Kong không còn trả `502` hoặc `503`.
- Không phải khởi động lại Kong.

**Bằng chứng:** IP trước và sau, tệp thăm dò.

**Dọn dẹp:** Không cần.

**Ghi chú:** Mốc 5 giây do bộ test đặt. Nếu IP không đổi thì ghi rõ trong bằng chứng.

<a id="tc-micro-0303"></a>

#### TC-MICRO-03.03 · Service không giữ trạng thái trong container

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-03 |
| Requirement_IDs | NFR-MAINT-003;CON-MICRO-002;FR-AUTH-001 | Acceptance Criteria | NFR-MAINT-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `TK-A` có phiên đăng nhập, `AO-A` có ngưỡng và bố cục riêng.

**Test_Data**

- Xóa hẳn rồi dựng lại container `svc-identity`, `svc-pond-config`.

**Test_Steps**

1. `docker compose rm -sf svc-identity svc-pond-config`, rồi dựng lại.
2. Làm mới phiên, đọc lại ao, ngưỡng, bố cục.

**Expected_Result**

- Làm mới phiên trả `200`, không phải đăng nhập lại.
- Ao, ngưỡng, bố cục như cũ.

**Bằng chứng:** Phản hồi HTTP trước và sau.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-micro-04"></a>

### TC-MICRO-04: Kiểm tra sức khỏe và truy vết giao dịch

Yêu cầu: `NFR-MAINT-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-micro-0401"></a>

#### TC-MICRO-04.01 · Đủ 7 service có `/health/live` và `/health/ready`

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-04 |
| Requirement_IDs | NFR-MAINT-003 | Acceptance Criteria | NFR-MAINT-003: Chỉ tiêu |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Đủ 7 service báo khỏe.

**Test_Data**

- Cổng 8081 đến 8087.

**Test_Steps**

1. Gọi hai đường dẫn ở từng cổng.
2. Đọc `docker inspect` của 7 container, mục Healthcheck.

**Expected_Result**

- 14/14 lời gọi trả `200`.
- 7/7 container có Healthcheck và ở trạng thái `healthy`.

**Bằng chứng:** Bảng 14 dòng, kết quả `docker compose ps`.

**Dọn dẹp:** Không cần.

<a id="tc-micro-0402"></a>

#### TC-MICRO-04.02 · Mất CSDL thì `ready` báo lỗi, `live` vẫn tốt

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-04 |
| Requirement_IDs | NFR-MAINT-003;NFR-REL-004 | Acceptance Criteria | NFR-MAINT-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Đủ 7 service báo khỏe.

**Test_Data**

- Dừng `aquacare-postgres` 60 giây.

**Test_Steps**

1. Dừng PostgreSQL. Sau 15 giây gọi hai đường dẫn ở 7 cổng.
2. Bật PostgreSQL. Sau 30 giây gọi lại.

**Expected_Result**

- Lúc dừng: `/health/ready` trả `503` ở 7/7 service, `/health/live` trả `200` ở 7/7.
- Sau khi bật: `/health/ready` trả `200` ở 7/7, số lần khởi động lại của container không tăng.

**Bằng chứng:** Bảng mã HTTP hai thời điểm, `docker inspect` mục `RestartCount`.

**Dọn dẹp:** Chờ mọi service báo khỏe.

**Ghi chú:** Mốc 15 và 30 giây do bộ test đặt.

<a id="tc-micro-0403"></a>

#### TC-MICRO-04.03 · Truy vết 20 giao dịch qua từ 2 service trở lên

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-04 |
| Requirement_IDs | NFR-MAINT-003;COM-005 | Acceptance Criteria | NFR-MAINT-003: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | MAINTAINABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Log của các container được ghi ra tệp.

**Test_Data**

- 20 mã `qa-trace-01` đến `qa-trace-20`. 10 lần gắn và gỡ MAC (đi qua `svc-pond-config`, RabbitMQ, `svc-identity`), 10 lần đổi ngưỡng (đi qua `svc-pond-config`, RabbitMQ, `svc-iot-device`).

**Test_Steps**

1. Gửi 20 yêu cầu, mỗi yêu cầu mang một `X-Correlation-ID`.
2. Tìm từng mã trong log Kong, log hai service và phong bì sự kiện.

**Expected_Result**

- 20/20 mã có ở cả hai service và trong `correlationId` của sự kiện.
- Mỗi dòng log là một đối tượng JSON hợp lệ có trường mã truy vết.

**Bằng chứng:** Bảng 20 dòng: mã, dòng log ở từng nơi.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-micro-0404"></a>

#### TC-MICRO-04.04 · Thiếu mã truy vết thì hệ thống tự sinh

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-04 |
| Requirement_IDs | NFR-MAINT-003 | Acceptance Criteria | NFR-MAINT-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Kong và 7 service báo khỏe.

**Test_Data**

- A: không gửi `X-Correlation-ID`. B: gửi `qa-cid-01`.

**Test_Steps**

1. Gọi cùng một đường dẫn qua Kong với A và B.

**Expected_Result**

- A: header phản hồi có `X-Correlation-ID` dạng UUID.
- B: header phản hồi là `qa-cid-01`, log của service có `qa-cid-01`.

**Bằng chứng:** Header phản hồi, dòng log.

**Dọn dẹp:** Không cần.

<a id="tc-micro-0405"></a>

#### TC-MICRO-04.05 · Log không lộ bí mật

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-MICRO-04 |
| Requirement_IDs | NFR-MAINT-003;NFR-SEC-003 | Acceptance Criteria | NFR-MAINT-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Log các container được ghi từ lúc bắt đầu ca.

**Test_Data**

- 1 lần đăng ký, 1 lần đăng nhập sai, 1 lần đăng nhập đúng, 1 lần step-up, 1 lần làm mới phiên. Mật khẩu thử là chuỗi duy nhất `Qa-Bi-Mat-7391`.

**Test_Steps**

1. Thực hiện 5 thao tác.
2. Tìm trong mọi log: mật khẩu thử, access token, refresh token, `stepUpToken`, giá trị các biến `DB_PASSWORD_*`, `MQTT_PASSWORD`, `RABBITMQ_DEFAULT_PASS`.

**Expected_Result**

- 0 kết quả cho mọi chuỗi trên.

**Bằng chứng:** Lệnh tìm và số kết quả. Không chụp chính các giá trị bí mật.

**Dọn dẹp:** Xóa tài khoản thử, xóa tệp log tạm.
