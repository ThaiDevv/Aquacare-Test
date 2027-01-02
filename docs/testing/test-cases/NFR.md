# Test case nhóm NFR: hiệu năng, bảo mật, tin cậy, khả dụng, bảo trì, khả chuyển

| Mục | Giá trị |
|---|---|
| Phiên bản tài liệu | 0.2 (bản nháp chờ duyệt) |
| Yêu cầu phủ | 16 yêu cầu phi chức năng có mã `TC-NFR-01` đến `TC-NFR-16`. Hai yêu cầu còn lại, `NFR-REL-004` và `NFR-MAINT-003`, ở [MICRO.md](MICRO.md) |
| Số ca | 56 ca con, thuộc 16 mã `TC-NFR-*` (P1: 41, P2: 13, P3: 2) |
| Mốc tham chiếu | SRS v1.6, openapi 0.2.1, asyncapi 0.2.0. Xem [README.md](README.md#1-cách-đọc) |
| Trạng thái chạy | Chưa ca nào được chạy. File này chỉ mô tả ca, không ghi kết quả |

Đọc [README.md](README.md) trước: cách đọc ca, môi trường, dữ liệu và thủ tục `TT-xx` dùng chung nằm ở đó. Vấn đề `V-xx` nằm ở [TEST-PLAN.md](../TEST-PLAN.md#16-vấn-đề-cần-chốt).

## 1. Phạm vi và dữ liệu riêng của nhóm

**Nơi chạy.** Ca tải, dò quét, gây lỗi chỉ chạy ở MT-1, MT-2. Trên VPS chỉ có ca đọc trạng thái, xem chứng chỉ, và chỉ chạy lúc không có người dùng.

**Ghi cấu hình máy.** Mỗi kết quả hiệu năng ghi kèm CPU, RAM, hệ điều hành, phiên bản Docker và commit đang chạy. Số đo ở hai máy khác nhau không so với nhau.

**Ngưỡng.** Mọi ngưỡng lấy từ bảng "Mục tiêu định lượng" của SRS. Ngưỡng do bộ test đặt thì ghi rõ ở phần Ghi chú.

## 2. Danh mục ca

| Ca gốc | Yêu cầu | Nội dung | Số ca con | P1 | P2 | P3 |
|---|---|---|---:|---:|---:|---:|
| [TC-NFR-01](#tc-nfr-01) | `NFR-PERF-001` | P95 độ trễ lệnh và telemetry dưới 1 giây | 4 | 4 | 0 | 0 |
| [TC-NFR-02](#tc-nfr-02) | `NFR-PERF-002` | Độ trễ video, tốc độ nhận diện, tải biểu đồ, trợ lý | 5 | 5 | 0 | 0 |
| [TC-NFR-03](#tc-nfr-03) | `NFR-PERF-003` | Chịu tải 500 node và 50 người dùng | 2 | 0 | 1 | 1 |
| [TC-NFR-04](#tc-nfr-04) | `NFR-PERF-004` | Bộ nhớ và CPU của bo mạch | 2 | 1 | 1 | 0 |
| [TC-NFR-05](#tc-nfr-05) | `NFR-SEC-001` | Xác thực người dùng và thiết bị | 5 | 5 | 0 | 0 |
| [TC-NFR-06](#tc-nfr-06) | `NFR-SEC-002` | Phân quyền theo vai trò, theo chủ ao và theo DB role | 4 | 4 | 0 | 0 |
| [TC-NFR-07](#tc-nfr-07) | `NFR-SEC-003` | Mã hóa đường truyền, băm mật khẩu, chữ ký OTA | 5 | 5 | 0 | 0 |
| [TC-NFR-08](#tc-nfr-08) | `NFR-SEC-004` | Nhật ký kiểm toán | 3 | 1 | 2 | 0 |
| [TC-NFR-09](#tc-nfr-09) | `NFR-REL-001` | Chạy liên tục 72 giờ và khôi phục từ bản sao lưu | 3 | 3 | 0 | 0 |
| [TC-NFR-10](#tc-nfr-10) | `NFR-REL-002` | Bộ đệm Flash giữ đủ bản ghi khi mất mạng | 3 | 3 | 0 | 0 |
| [TC-NFR-11](#tc-nfr-11) | `NFR-REL-003` | Phát hiện Offline và khôi phục khi OTA lỗi | 4 | 4 | 0 | 0 |
| [TC-NFR-12](#tc-nfr-12) | `NFR-USA-001` | Người dùng mới làm được trong 3 phút | 2 | 1 | 1 | 0 |
| [TC-NFR-13](#tc-nfr-13) | `NFR-USA-002` | Khả năng tiếp cận, thông báo lỗi, chú giải | 5 | 0 | 4 | 1 |
| [TC-NFR-14](#tc-nfr-14) | `NFR-MAINT-001` | Đổi cấu hình ao không sửa mã | 2 | 2 | 0 | 0 |
| [TC-NFR-15](#tc-nfr-15) | `NFR-MAINT-002` | Chất lượng mã, độ bao phủ, kiểm thử hợp đồng | 5 | 3 | 2 | 0 |
| [TC-NFR-16](#tc-nfr-16) | `NFR-PORT-001` | Chạy trên 4 trình duyệt | 2 | 0 | 2 | 0 |
| **Tổng** | | | **56** | **41** | **13** | **2** |

| Mã | Tên | Mức | Cách chạy | Ưu tiên | Sprint | Mức sẵn sàng |
|---|---|---|---|---|---|---|
| [TC-NFR-01.01](#tc-nfr-0101) | P95 của 50 lệnh rơ-le trên giả lập | SYSTEM | HYBRID | P1 | 7 | Chờ tính năng |
| [TC-NFR-01.02](#tc-nfr-0102) | P95 của 50 lệnh rơ-le trên bo mạch thật | SYSTEM | MANUAL | P1 | 7 | Chờ tính năng;Chờ thiết bị |
| [TC-NFR-01.03](#tc-nfr-0103) | P95 của 100 mẫu telemetry tới màn hình trên giả lập | SYSTEM | HYBRID | P1 | 7 | Sẵn sàng |
| [TC-NFR-01.04](#tc-nfr-0104) | P95 của 100 mẫu telemetry từ ESP32 thật | SYSTEM | MANUAL | P1 | 7 | Chờ tính năng;Chờ thiết bị |
| [TC-NFR-02.01](#tc-nfr-0201) | Độ trễ video trực tiếp | SYSTEM | MANUAL | P1 | 7 | Chờ tính năng;Chờ thiết bị |
| [TC-NFR-02.02](#tc-nfr-0202) | Tốc độ và độ trễ mỗi khung của nhận diện | SYSTEM | AUTOMATED | P1 | 7 | Chờ tính năng |
| [TC-NFR-02.03](#tc-nfr-0203) | Tải biểu đồ 24 giờ dưới 2 giây | SYSTEM | HYBRID | P1 | 7 | Chờ tính năng |
| [TC-NFR-02.04](#tc-nfr-0204) | Phản hồi đầu tiên của trợ lý dưới 5 giây | SYSTEM | HYBRID | P1 | 7 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-NFR-02.05](#tc-nfr-0205) | Tải nhận diện không làm chậm lệnh rơ-le | SYSTEM | HYBRID | P1 | 7 | Chờ tính năng |
| [TC-NFR-03.01](#tc-nfr-0301) | Tải nền 500 node và 50 người dùng trong 15 phút | SYSTEM | AUTOMATED | P2 | 7 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-NFR-03.02](#tc-nfr-0302) | Tăng tải từng bậc để tìm điểm gãy | SYSTEM | AUTOMATED | P3 | 7 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-NFR-04.01](#tc-nfr-0401) | SRAM đỉnh và CPU trung bình trong 1 giờ | SYSTEM | MANUAL | P1 | 7 | Chờ tính năng;Chờ thiết bị |
| [TC-NFR-04.02](#tc-nfr-0402) | Bộ nhớ không tăng dần | SYSTEM | MANUAL | P2 | 7 | Chờ tính năng;Chờ thiết bị |
| [TC-NFR-05.01](#tc-nfr-0501) | JWT hỏng bị từ chối ở Kong | INTEGRATION | AUTOMATED | P1 | 7 | Chờ đồng bộ |
| [TC-NFR-05.02](#tc-nfr-0502) | JWT hỏng bị từ chối ngay tại service | INTEGRATION | AUTOMATED | P1 | 7 | Chờ tính năng;Chờ đồng bộ |
| [TC-NFR-05.03](#tc-nfr-0503) | Thời hạn access token và refresh token | INTEGRATION | AUTOMATED | P1 | 7 | Chờ đồng bộ |
| [TC-NFR-05.04](#tc-nfr-0504) | Bo mạch sai thông tin xác thực bị Mosquitto từ chối | INTEGRATION | AUTOMATED | P1 | 7 | Sẵn sàng |
| [TC-NFR-05.05](#tc-nfr-0505) | Hai bo mạch không dùng chung thông tin xác thực | INTEGRATION | AUTOMATED | P1 | 7 | Chờ tính năng |
| [TC-NFR-06.01](#tc-nfr-0601) | Ma trận vai trò trên mọi endpoint | INTEGRATION | AUTOMATED | P1 | 7 | Chờ tính năng;Chờ đồng bộ |
| [TC-NFR-06.02](#tc-nfr-0602) | Truy cập chéo ao trên mọi endpoint có `pondId` | INTEGRATION | AUTOMATED | P1 | 7 | Chờ tính năng;Chờ đồng bộ |
| [TC-NFR-06.03](#tc-nfr-0603) | Role CSDL của service này không đọc được schema của service khác | INTEGRATION | AUTOMATED | P1 | 7 | Sẵn sàng |
| [TC-NFR-06.04](#tc-nfr-0604) | Trình duyệt không tới được CSDL, MQTT, RabbitMQ | SYSTEM | HYBRID | P1 | 7 | Sẵn sàng |
| [TC-NFR-07.01](#tc-nfr-0701) | Cổng mở ra ngoài đều mã hóa | SYSTEM | HYBRID | P1 | 7 | Sẵn sàng |
| [TC-NFR-07.02](#tc-nfr-0702) | Phiên bản TLS được chấp nhận | INTEGRATION | AUTOMATED | P1 | 7 | Chờ chốt yêu cầu |
| [TC-NFR-07.03](#tc-nfr-0703) | Trang và WebSocket trên VPS chỉ chạy qua TLS | SYSTEM | HYBRID | P1 | 7 | Chờ tính năng |
| [TC-NFR-07.04](#tc-nfr-0704) | Cột mật khẩu chỉ chứa băm Argon2id | INTEGRATION | AUTOMATED | P1 | 7 | Chờ đồng bộ |
| [TC-NFR-07.05](#tc-nfr-0705) | Gói OTA sai chữ ký bị từ chối trên bo thật | SYSTEM | MANUAL | P1 | 7 | Chờ tính năng;Chờ thiết bị |
| [TC-NFR-08.01](#tc-nfr-0801) | Bảy thao tác nhạy cảm sinh đủ 7 bản ghi | SYSTEM | HYBRID | P2 | 7 | Chờ tính năng |
| [TC-NFR-08.02](#tc-nfr-0802) | Không sửa, không xóa được nhật ký | INTEGRATION | AUTOMATED | P1 | 7 | Chờ đồng bộ |
| [TC-NFR-08.03](#tc-nfr-0803) | Thao tác bị từ chối không ghi như đã làm | INTEGRATION | AUTOMATED | P2 | 7 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-NFR-09.01](#tc-nfr-0901) | Chạy liên tục 72 giờ | ACCEPTANCE | HYBRID | P1 | 7 | Chờ tính năng |
| [TC-NFR-09.02](#tc-nfr-0902) | Diễn tập khôi phục từ `pg_dump` | SYSTEM | MANUAL | P1 | 7 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-NFR-09.03](#tc-nfr-0903) | Lịch sao lưu hằng ngày chạy thật | SYSTEM | HYBRID | P1 | 7 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-NFR-10.01](#tc-nfr-1001) | Tính dung lượng bộ đệm | UNIT | AUTOMATED | P1 | 7 | Chờ tính năng |
| [TC-NFR-10.02](#tc-nfr-1002) | Ghi đủ 17.280 bản ghi rồi đồng bộ | SYSTEM | HYBRID | P1 | 7 | Chờ tính năng;Chờ thiết bị |
| [TC-NFR-10.03](#tc-nfr-1003) | Mất mạng thật 30 phút và 6 giờ | SYSTEM | MANUAL | P1 | 7 | Chờ tính năng;Chờ thiết bị |
| [TC-NFR-11.01](#tc-nfr-1101) | Mười lần ngắt trên giả lập | SYSTEM | HYBRID | P1 | 7 | Chờ tính năng |
| [TC-NFR-11.02](#tc-nfr-1102) | Mười lần ngắt trên bo mạch thật | SYSTEM | MANUAL | P1 | 7 | Chờ tính năng;Chờ thiết bị |
| [TC-NFR-11.03](#tc-nfr-1103) | Năm gói OTA sai mã băm | SYSTEM | MANUAL | P1 | 7 | Chờ tính năng;Chờ thiết bị |
| [TC-NFR-11.04](#tc-nfr-1104) | Năm lần mất điện giữa lúc nạp | SYSTEM | MANUAL | P1 | 7 | Chờ tính năng;Chờ thiết bị |
| [TC-NFR-12.01](#tc-nfr-1201) | Năm người dùng thử, ba thao tác, bấm giờ | ACCEPTANCE | MANUAL | P1 | 7 | Chờ tính năng |
| [TC-NFR-12.02](#tc-nfr-1202) | Làm lại ba thao tác trên điện thoại | ACCEPTANCE | MANUAL | P2 | 7 | Chờ tính năng |
| [TC-NFR-13.01](#tc-nfr-1301) | Lighthouse trên 6 cổng | SYSTEM | HYBRID | P2 | 7 | Chờ tính năng |
| [TC-NFR-13.02](#tc-nfr-1302) | Lighthouse trên khung trang hiện có | SYSTEM | HYBRID | P3 | 3 | Sẵn sàng |
| [TC-NFR-13.03](#tc-nfr-1303) | Thông báo lỗi không lộ mã thô | SYSTEM | MANUAL | P2 | 7 | Chờ tính năng |
| [TC-NFR-13.04](#tc-nfr-1304) | Chú giải phân biệt `Hide` và `Disable` | SYSTEM | MANUAL | P2 | 7 | Chờ tính năng |
| [TC-NFR-13.05](#tc-nfr-1305) | Dùng được bằng bàn phím | SYSTEM | MANUAL | P2 | 7 | Chờ tính năng |
| [TC-NFR-14.01](#tc-nfr-1401) | Chuyển bo từ ao RAS sang bể ươm bằng web, trên giả lập | SYSTEM | HYBRID | P1 | 7 | Chờ tính năng |
| [TC-NFR-14.02](#tc-nfr-1402) | Chuyển cấu hình trên bo thật, không nạp lại firmware | SYSTEM | MANUAL | P1 | 7 | Chờ tính năng;Chờ thiết bị |
| [TC-NFR-15.01](#tc-nfr-1501) | Độ bao phủ của dịch vụ cốt lõi | UNIT | AUTOMATED | P2 | 7 | Chờ tính năng |
| [TC-NFR-15.02](#tc-nfr-1502) | Đủ 128 dòng của bảng an toàn trong CI | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-NFR-15.03](#tc-nfr-1503) | Mọi thao tác REST đều có kiểm thử hợp đồng | INTEGRATION | AUTOMATED | P1 | 7 | Chờ tính năng;Chờ đồng bộ |
| [TC-NFR-15.04](#tc-nfr-1504) | Mọi sự kiện và bản tin MQTT đều có kiểm thử hợp đồng | INTEGRATION | AUTOMATED | P1 | 7 | Chờ tính năng;Chờ đồng bộ |
| [TC-NFR-15.05](#tc-nfr-1505) | Cổng chất lượng mã tĩnh | UNIT | AUTOMATED | P2 | 7 | Sẵn sàng |
| [TC-NFR-16.01](#tc-nfr-1601) | Ma trận trình duyệt trên máy tính | SYSTEM | MANUAL | P2 | 7 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-NFR-16.02](#tc-nfr-1602) | Ma trận trình duyệt trên điện thoại | SYSTEM | MANUAL | P2 | 7 | Chờ tính năng;Chờ chốt yêu cầu |

## 3. Test case

<a id="tc-nfr-01"></a>

### TC-NFR-01: P95 độ trễ lệnh và telemetry dưới 1 giây

Yêu cầu: `NFR-PERF-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-0101"></a>

#### TC-NFR-01.01 · P95 của 50 lệnh rơ-le trên giả lập

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-01 |
| Requirement_IDs | NFR-PERF-001;FR-DEV-003 | Acceptance Criteria | NFR-PERF-001: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | PERFORMANCE |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân tích thống kê |

**Preconditions**

- Bộ giả lập trả ACK ngay khi nhận lệnh. Web và Kong trên cùng một máy.

**Test_Data**

- 50 lần bật, tắt xen kẽ rơ-le `AERATOR`, cách nhau 3 giây.

**Test_Steps**

1. Bấm công tắc trên web 50 lần. Ghi giờ gửi yêu cầu và giờ công tắc đổi sang trạng thái đã xác nhận.
2. Tính P95 theo [TT-23](README.md#tt-23).

**Expected_Result**

- P95 < 1.000 ms. 50/50 lệnh có ACK.

**Bằng chứng:** CSV 50 dòng, cách tính P95.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-nfr-0102"></a>

#### TC-NFR-01.02 · P95 của 50 lệnh rơ-le trên bo mạch thật

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-01 |
| Requirement_IDs | NFR-PERF-001;FR-DEV-003 | Acceptance Criteria | NFR-PERF-001: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | PERFORMANCE |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Phân tích thống kê |

> **Cảnh báo an toàn.** Rơ-le đóng ngắt 50 lần, chỉ nối bóng đèn hoặc điện trở, không nối bơm và sục khí thật. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- `TC-NFR-01.01` đã đạt. Bo nối WiFi, `RSSI` ≥ −65 dBm. Đầu ra rơ-le nối tải giả.

**Test_Data**

- 50 lần bật, tắt rơ-le `AERATOR`, cách nhau 5 giây.

**Test_Steps**

1. Làm như trên giả lập, ghi thêm `RSSI` lúc đầu và cuối.
2. Tính P95 theo [TT-23](README.md#tt-23).

**Expected_Result**

- P95 < 1.000 ms. 50/50 lệnh có ACK.

**Bằng chứng:** CSV 50 dòng, ảnh tải giả.

**Dọn dẹp:** [TT-13](README.md#tt-13).

**Ghi chú:** Mức `RSSI` do bộ test đặt để giữ điều kiện "mạng bình thường" của SRS.

<a id="tc-nfr-0103"></a>

#### TC-NFR-01.03 · P95 của 100 mẫu telemetry tới màn hình trên giả lập

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-01 |
| Requirement_IDs | NFR-PERF-001;FR-MON-001 | Acceptance Criteria | NFR-PERF-001: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | PERFORMANCE |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Phân tích thống kê |

**Preconditions**

- Bộ giả lập, service và trình duyệt trên cùng một máy. Trang `AO-A` đang mở.

**Test_Data**

- 100 mẫu, mỗi giây 1 mẫu, giá trị pH mỗi mẫu một khác để nhận ra.

**Test_Steps**

1. Ghi `recordedAt` của từng mẫu.
2. Ghi giờ mẫu hiện trên thẻ pH bằng đoạn mã quan sát DOM trong DevTools.
3. Tính P95 theo [TT-23](README.md#tt-23).

**Expected_Result**

- P95 < 1.000 ms. Đủ 100/100 mẫu.

**Bằng chứng:** CSV 100 dòng, cách tính P95.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** Sprint 1 đã đo tới WebSocket (`TC-OOP7-03`) và 12 mẫu tới màn hình (`TC-OOP9-03`). Ca này đủ cỡ mẫu của SRS.

<a id="tc-nfr-0104"></a>

#### TC-NFR-01.04 · P95 của 100 mẫu telemetry từ ESP32 thật

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-01 |
| Requirement_IDs | NFR-PERF-001;FR-MON-001 | Acceptance Criteria | NFR-PERF-001: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | PERFORMANCE |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Phân tích thống kê |

> **Cảnh báo an toàn.** Bo cấp điện từ adapter hạ áp, tháo đầu cắm tải khỏi J11 vì ca này không cần rơ-le. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- `TC-NFR-01.03` đã đạt. ESP32 đồng bộ giờ qua NTP, độ lệch so với máy đo dưới 50 ms.

**Test_Data**

- 100 mẫu liên tiếp, 4 kênh bật.

**Test_Steps**

1. Ghi `recordedAt` từ log ESP32 và giờ hiện trên web.
2. Tính P95 theo [TT-23](README.md#tt-23).

**Expected_Result**

- P95 < 1.000 ms. Đủ 100/100 mẫu.

**Bằng chứng:** CSV 100 dòng, log NTP, `RSSI`.

**Dọn dẹp:** [TT-13](README.md#tt-13).

<a id="tc-nfr-02"></a>

### TC-NFR-02: Độ trễ video, tốc độ nhận diện, tải biểu đồ, trợ lý

Yêu cầu: `NFR-PERF-002`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-0201"></a>

#### TC-NFR-02.01 · Độ trễ video trực tiếp

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-NFR-02 |
| Requirement_IDs | NFR-PERF-002;FR-FEED-003;HW-008 | Acceptance Criteria | NFR-PERF-002: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | PERFORMANCE |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Phân tích thống kê |

> **Cảnh báo an toàn.** Để camera và dây nguồn cách mép nước, không đứng với tay qua mặt bể khi chụp. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Camera Tapo C222 phát qua MediaMTX tới web. Đo hai lượt: hệ thống chạy bằng Docker Compose ở máy thử, rồi bản trên VPS.

**Test_Data**

- Đồng hồ bấm giây có phần trăm giây đặt trước camera. Mỗi lượt 20 ảnh chụp, cách nhau 15 giây.

**Test_Steps**

1. Đặt màn hình web cạnh đồng hồ, dùng điện thoại chụp cả hai trong một khung.
2. Tính hiệu hai số ở từng ảnh.
3. Mở web trên VPS qua tên miền, làm lại bước 1 và 2.

**Expected_Result**

- Lượt Docker Compose: 20/20 ảnh có hiệu ≤ 2,0 giây.
- Lượt VPS: 20/20 ảnh có hiệu ≤ 2,0 giây.

**Bằng chứng:** 40 ảnh gốc, bảng hiệu số của từng lượt.

**Dọn dẹp:** Tắt luồng xem.

**Ghi chú:** [V-23](../TEST-PLAN.md#v-23) đã chốt ngày 02/01/2027: độ trễ video đo thêm trên VPS, trạm chuyển tiếp dùng MediaMTX. SRS không nêu số mẫu, 20 là do bộ test đặt.

<a id="tc-nfr-0202"></a>

#### TC-NFR-02.02 · Tốc độ và độ trễ mỗi khung của nhận diện

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-02 |
| Requirement_IDs | NFR-PERF-002;FR-FEED-003;SW-005 | Acceptance Criteria | NFR-PERF-002: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | PERFORMANCE |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân tích thống kê |

**Preconditions**

- `svc-feeding-vision` chạy mô hình thật trên máy demo. Video thử phát theo [TT-10](README.md#tt-10).

**Test_Data**

- Video 5 phút, 15 khung mỗi giây.

**Test_Steps**

1. Chạy phiên theo dõi vùng ăn 5 phút.
2. Từ log, tính số khung xử lý trên giây theo từng phút, và độ trễ từng khung.

**Expected_Result**

- Mỗi phút đều ≥ 5 khung mỗi giây.
- Độ trễ trung bình mỗi khung < 200 ms. Ghi thêm P95.

**Bằng chứng:** Log, bảng 5 dòng, cấu hình máy.

**Dọn dẹp:** Dừng luồng video giả.

**Ghi chú:** SRS viết "độ trễ mỗi khung < 200 ms", không nói trung bình hay tối đa ([V-28](../TEST-PLAN.md#v-28)). Nếu nhóm hiểu là mọi khung thì so bằng P95.

<a id="tc-nfr-0203"></a>

#### TC-NFR-02.03 · Tải biểu đồ 24 giờ dưới 2 giây

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-02 |
| Requirement_IDs | NFR-PERF-002;FR-MON-001 | Acceptance Criteria | NFR-PERF-002: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | PERFORMANCE |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân tích thống kê |

**Preconditions**

- `AO-A` có đủ 24 giờ dữ liệu, mỗi 5 giây 1 mẫu: 17.280 mẫu mỗi kênh.

**Test_Data**

- 20 lần tải lại trang, tắt bộ nhớ đệm trình duyệt.

**Test_Steps**

1. Mở biểu đồ 24 giờ, đo từ lúc bấm đến lúc vẽ xong.
2. Lặp 20 lần, tính P95 theo [TT-23](README.md#tt-23).

**Expected_Result**

- P95 < 2.000 ms.

**Bằng chứng:** CSV 20 dòng, tệp HAR.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** SRS không nêu phân vị, dùng P95 cho khớp NFR-PERF-001.

<a id="tc-nfr-0204"></a>

#### TC-NFR-02.04 · Phản hồi đầu tiên của trợ lý dưới 5 giây

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-02 |
| Requirement_IDs | NFR-PERF-002;FR-MON-004 | Acceptance Criteria | NFR-PERF-002: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | PERFORMANCE |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân tích thống kê |

**Preconditions**

- `svc-ai-rag` nối mô hình ngôn ngữ thật, đã nạp tài liệu SOP.

**Test_Data**

- 20 câu hỏi khác nhau về chất lượng nước.

**Test_Steps**

1. Gửi từng câu, đo từ lúc gửi đến lúc chữ đầu tiên hiện ra.
2. Tính P95 theo [TT-23](README.md#tt-23).

**Expected_Result**

- P95 < 5.000 ms. 20/20 câu có trả lời.

**Bằng chứng:** CSV 20 dòng, tên mô hình, cấu hình máy.

**Dọn dẹp:** Xóa phiên trò chuyện thử.

**Ghi chú:** Mô hình và nhà cung cấp chưa chốt ([V-41](../TEST-PLAN.md#v-41)).

<a id="tc-nfr-0205"></a>

#### TC-NFR-02.05 · Tải nhận diện không làm chậm lệnh rơ-le

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-02 |
| Requirement_IDs | NFR-PERF-002;NFR-PERF-001 | Acceptance Criteria | NFR-PERF-002: Quy tắc |
| Test_Level | SYSTEM | Test_Type | PERFORMANCE;RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `TC-NFR-01.01` đã đạt.

**Test_Data**

- 3 luồng video cùng lúc và 5 câu hỏi trợ lý, trong khi gửi 50 lệnh rơ-le.

**Test_Steps**

1. Bật tải, chờ 60 giây.
2. Gửi 50 lệnh, tính P95.

**Expected_Result**

- P95 của lệnh rơ-le vẫn < 1.000 ms.

**Bằng chứng:** CSV 50 dòng, `docker stats` trong lúc đo.

**Dọn dẹp:** Dừng luồng video. [TT-26](README.md#tt-26).

<a id="tc-nfr-03"></a>

### TC-NFR-03: Chịu tải 500 node và 50 người dùng

Yêu cầu: `NFR-PERF-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-0301"></a>

#### TC-NFR-03.01 · Tải nền 500 node và 50 người dùng trong 15 phút

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-03 |
| Requirement_IDs | NFR-PERF-003 | Acceptance Criteria | NFR-PERF-003: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | PERFORMANCE |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Kiểm thử tải |

**Preconditions**

- Đọc [TT-28](README.md#tt-28). [V-54](../TEST-PLAN.md#v-54) đã chốt giới hạn tốc độ của Kong khi đo.
- Script Python (`paho-mqtt`) và kịch bản `k6` đã có. Broker có đủ 500 tài khoản thử.

**Test_Data**

- 500 kết nối MQTT, mỗi kết nối 1 bản tin mỗi 5 giây. 50 người dùng ảo gọi `GET /ponds`, `GET /ponds/{pondId}/telemetry`, `GET /alerts`.

**Test_Steps**

1. Mở 500 kết nối trong 60 giây, rồi chạy `k6`. Giữ tải 15 phút.
2. Đếm số lần ngắt kết nối, số bản tin, số yêu cầu lỗi.
3. Đếm dòng trong `telemetry_logs` và số tin tồn trong hàng đợi.

**Expected_Result**

- 0 kết nối bị broker ngắt. Thông lượng ≥ 100 bản tin mỗi giây.
- Tỷ lệ yêu cầu lỗi < 1%.
- Số tin tồn không tăng liên tục, về 0 trong 60 giây sau khi dừng tải.

**Bằng chứng:** Báo cáo `k6`, log script, biểu đồ hàng đợi, `docker stats`, cấu hình máy.

**Dọn dẹp:** Xóa 500 tài khoản và ao thử. [TT-26](README.md#tt-26).

**Ghi chú:** Kong giới hạn 120 yêu cầu mỗi phút cho một IP, nên 50 người dùng ảo từ một máy sẽ nhận `429`. Mốc 60 giây do bộ test đặt.

<a id="tc-nfr-0302"></a>

#### TC-NFR-03.02 · Tăng tải từng bậc để tìm điểm gãy

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-03 |
| Requirement_IDs | NFR-PERF-003 | Acceptance Criteria | NFR-PERF-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | PERFORMANCE |
| Execution_Mode | AUTOMATED | Priority | P3 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Kiểm thử tải |

**Preconditions**

- `TC-NFR-03.01` đã đạt. Đọc [TT-28](README.md#tt-28).

**Test_Data**

- 500, 750, 1.000, 1.500 kết nối MQTT, mỗi bậc 5 phút.

**Test_Steps**

1. Chạy từng bậc, ghi P95 độ trễ, số ngắt kết nối, RAM.
2. Dừng khi có kết nối bị ngắt hoặc RAM vượt 90%.

**Expected_Result**

- Ghi được bậc cao nhất còn đạt. Không có ngưỡng đạt hay trượt cho bậc trên 500.
- Sau khi bỏ tải, `/health/ready` trả `200` ở 7/7 service mà không phải khởi động lại.

**Bằng chứng:** Bảng theo bậc, cấu hình máy.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** Ca tham khảo, không dùng để chặn phát hành. [V-54](../TEST-PLAN.md#v-54).

<a id="tc-nfr-04"></a>

### TC-NFR-04: Bộ nhớ và CPU của bo mạch

Yêu cầu: `NFR-PERF-004`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-0401"></a>

#### TC-NFR-04.01 · SRAM đỉnh và CPU trung bình trong 1 giờ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-04 |
| Requirement_IDs | NFR-PERF-004 | Acceptance Criteria | NFR-PERF-004: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | PERFORMANCE |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Phân tích thống kê |

> **Cảnh báo an toàn.** Bo chạy 1 giờ có rơ-le đóng ngắt, chỉ nối tải giả và có người trông. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Firmware có log đo SRAM và CPU ở cả STM32 và ESP32. 4 đầu dò đã cắm.

**Test_Data**

- 1 giờ, 4 kênh bật, phiên MQTT TLS mở. Mỗi 10 phút gửi 1 lệnh rơ-le vào tải giả.

**Test_Steps**

1. Mở log nối tiếp của hai vi điều khiển.
2. Chạy 1 giờ, ghi mức SRAM đỉnh và CPU trung bình từng chip.

**Expected_Result**

- SRAM đỉnh < 75% tổng dung lượng, ở cả hai chip.
- CPU trung bình < 65%, ở cả hai chip.
- Số lần tự khởi động lại = 0.

**Bằng chứng:** Log 1 giờ, bảng 4 số, tổng SRAM của từng chip.

**Dọn dẹp:** [TT-13](README.md#tt-13).

<a id="tc-nfr-0402"></a>

#### TC-NFR-04.02 · Bộ nhớ không tăng dần

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-04 |
| Requirement_IDs | NFR-PERF-004 | Acceptance Criteria | NFR-PERF-004: Quy tắc |
| Test_Level | SYSTEM | Test_Type | PERFORMANCE;RELIABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 7 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Không để tải nối vào rơ-le khi chạy qua đêm không người trông: tháo đầu cắm khỏi J11. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- `TC-NFR-04.01` đã đạt.

**Test_Data**

- 8 giờ, 20 lần ngắt WiFi 30 giây.

**Test_Steps**

1. Chạy qua đêm, ghi heap trống của ESP32 mỗi 5 phút.
2. So trung bình giờ đầu và giờ cuối.

**Expected_Result**

- Heap trống giờ cuối không thấp hơn giờ đầu quá 5%.
- Số lần tự khởi động lại = 0.

**Bằng chứng:** Log, biểu đồ heap.

**Dọn dẹp:** [TT-13](README.md#tt-13).

**Ghi chú:** Mức 5% và 8 giờ do bộ test đặt.

<a id="tc-nfr-05"></a>

### TC-NFR-05: Xác thực người dùng và thiết bị

Yêu cầu: `NFR-SEC-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-0501"></a>

#### TC-NFR-05.01 · JWT hỏng bị từ chối ở Kong

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-05 |
| Requirement_IDs | NFR-SEC-001 | Acceptance Criteria | NFR-SEC-001: Chỉ tiêu |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Kong bản OOP-27 đang chạy. Có `JWT_A` hợp lệ.

**Test_Data**

- A: hết hạn. B: sửa chữ ký. C: `alg=none`. D: ký HS256 bằng chính khóa công khai. E: `iss` = `ke-khac`. F: chuỗi `abc`. G: không có header. H: hợp lệ. Cách tạo ở [TT-20](README.md#tt-20).

**Test_Steps**

1. Gọi `GET /api/v1/ponds` với từng biến thể.

**Expected_Result**

- A đến G trả `401`, thân có `code` = `UNAUTHORIZED` và `correlationId`.
- H trả `200`.

**Bằng chứng:** Bảng 8 dòng.

**Dọn dẹp:** Không cần.

<a id="tc-nfr-0502"></a>

#### TC-NFR-05.02 · JWT hỏng bị từ chối ngay tại service

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-05 |
| Requirement_IDs | NFR-SEC-001;NFR-SEC-002 | Acceptance Criteria | NFR-SEC-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- 7 service mở cổng trên `127.0.0.1`.

**Test_Data**

- JWT hết hạn, JWT sửa chữ ký, không có JWT. Mỗi service 1 đường dẫn cần đăng nhập, gọi thẳng cổng 8081 đến 8086.

**Test_Steps**

1. Gửi 3 biến thể tới từng service, không qua Kong.

**Expected_Result**

- Mọi lời gọi trả `401`. Không service nào tin yêu cầu chỉ vì nó đến từ mạng nội bộ.

**Bằng chứng:** Bảng kết quả.

**Dọn dẹp:** Không cần.

**Ghi chú:** `svc-notification` chưa có đường dẫn REST cần đăng nhập ngoài `GET /alerts`, chạy khi có mã.

<a id="tc-nfr-0503"></a>

#### TC-NFR-05.03 · Thời hạn access token và refresh token

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-05 |
| Requirement_IDs | NFR-SEC-001;FR-AUTH-001 | Acceptance Criteria | NFR-SEC-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Đồng hồ giả trong `svc-identity`.

**Test_Data**

- Mốc access token: 14 phút 59 giây và 15 phút 01 giây sau khi cấp.

**Test_Steps**

1. Đọc `iat`, `exp` của access token.
2. Kiểm token ở hai mốc.

**Expected_Result**

- `exp − iat` = 900 giây.
- Trước hạn được nhận. Sau hạn bị từ chối.

**Bằng chứng:** Báo cáo test.

**Dọn dẹp:** Testcontainers tự xóa.

**Ghi chú:** 15 phút lấy từ [SRS:454](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L454). Độ lệch đồng hồ cho phép không có trong SRS.

<a id="tc-nfr-0504"></a>

#### TC-NFR-05.04 · Bo mạch sai thông tin xác thực bị Mosquitto từ chối

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-05 |
| Requirement_IDs | NFR-SEC-001;SW-ENV-004 | Acceptance Criteria | NFR-SEC-001: Chỉ tiêu |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Broker báo khỏe.

**Test_Data**

- A: không có username và mật khẩu. B: đúng username, sai mật khẩu. C: username lạ. D: đúng cả hai.

**Test_Steps**

1. Kết nối cổng 8883 bằng `mosquitto_sub` với từng biến thể, có tệp CA.

**Expected_Result**

- A, B, C bị từ chối (`Not authorized`), broker ghi log.
- D kết nối được.

**Bằng chứng:** Kết quả lệnh, log broker.

**Dọn dẹp:** Không cần.

<a id="tc-nfr-0505"></a>

#### TC-NFR-05.05 · Hai bo mạch không dùng chung thông tin xác thực

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-NFR-05 |
| Requirement_IDs | NFR-SEC-001;FR-POND-001 | Acceptance Criteria | NFR-SEC-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Admin đã cấp tài khoản MQTT riêng cho `MAC-A` và `MAC-B` qua API của OOP-52.

**Test_Data**

- Mật khẩu của `MAC-A` dùng cho username `MAC-B`.

**Test_Steps**

1. So hai mật khẩu được cấp.
2. Kết nối bằng username `B1B2C3D4E5F6` và mật khẩu của `MAC-A`.

**Expected_Result**

- Hai mật khẩu khác nhau. Kết nối bị từ chối.
- Broker và CSDL chỉ lưu dạng băm.

**Bằng chứng:** Kết quả kết nối. Không ghi mật khẩu vào bằng chứng.

**Dọn dẹp:** Admin khóa hai tài khoản thử.

**Ghi chú:** [V-55](../TEST-PLAN.md#v-55) đã chốt ngày 02/01/2027: Admin cấp tài khoản MQTT riêng cho từng MAC.

<a id="tc-nfr-06"></a>

### TC-NFR-06: Phân quyền theo vai trò, theo chủ ao và theo DB role

Yêu cầu: `NFR-SEC-002`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-0601"></a>

#### TC-NFR-06.01 · Ma trận vai trò trên mọi endpoint

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-06 |
| Requirement_IDs | NFR-SEC-002 | Acceptance Criteria | NFR-SEC-002: Chỉ tiêu |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Có JWT của 6 vai trò. Danh sách endpoint sinh từ `contracts/openapi.yaml`.

**Test_Data**

- Mọi thao tác của hợp đồng × 6 vai trò và 1 lượt không có JWT.

**Test_Steps**

1. Từ SRS, lập bảng vai trò được phép cho từng thao tác trước khi chạy.
2. Gửi yêu cầu cho từng ô, dùng dữ liệu hợp lệ.

**Expected_Result**

- Không có JWT: `401`, trừ thao tác hợp đồng ghi công khai.
- Vai trò không được phép: `403`. Vai trò được phép: không phải `401`, không phải `403`.
- 100% số ô khớp bảng.

**Bằng chứng:** Bảng kỳ vọng, bảng kết quả, danh sách ô lệch.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** Ô mà SRS không nói rõ thì để trống và đưa vào [V-31](../TEST-PLAN.md#v-31), không lấy từ mã.

<a id="tc-nfr-0602"></a>

#### TC-NFR-06.02 · Truy cập chéo ao trên mọi endpoint có `pondId`

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-06 |
| Requirement_IDs | NFR-SEC-002;FR-POND-001 | Acceptance Criteria | NFR-SEC-002: Chỉ tiêu |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `AO-A` của `TK-A`, `AO-B` của `TK-B`.

**Test_Data**

- Mọi đường dẫn có `{pondId}` hoặc `{sessionId}` trong hợp đồng, với `AO-A` và JWT của `TK-B`.

**Test_Steps**

1. Gửi yêu cầu cho từng đường dẫn, từng phương thức.
2. Đọc lại `AO-A`: cấu hình, rơ-le, hạn mức, số lệnh.

**Expected_Result**

- 100% trả `403`. Thân không chứa dữ liệu của `AO-A`.
- `AO-A` không đổi gì.

**Bằng chứng:** Bảng kết quả, dữ liệu trước và sau.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-nfr-0603"></a>

#### TC-NFR-06.03 · Role CSDL của service này không đọc được schema của service khác

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-06 |
| Requirement_IDs | NFR-SEC-002;CON-MICRO-001 | Acceptance Criteria | NFR-SEC-002: Chỉ tiêu |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- PostgreSQL đã chạy `db/init`. Mỗi schema có ít nhất 1 bảng thử do người quản trị tạo.

**Test_Data**

- 7 role × 7 schema = 49 ô.

**Test_Steps**

1. Đăng nhập từng role, chạy `SELECT count(*)` trên bảng thử của từng schema.

**Expected_Result**

- 7 ô cùng schema: chạy được.
- 42 ô khác schema: lỗi `permission denied for schema`.

**Bằng chứng:** Bảng 49 ô.

**Dọn dẹp:** Xóa bảng thử.

**Ghi chú:** Mở rộng `TC-DB-03` thành ma trận đủ 49 ô.

<a id="tc-nfr-0604"></a>

#### TC-NFR-06.04 · Trình duyệt không tới được CSDL, MQTT, RabbitMQ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-06 |
| Requirement_IDs | NFR-SEC-002;CON-MICRO-002 | Acceptance Criteria | NFR-SEC-002: Quy tắc |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Web bản dựng chính thức đang mở, `TK-A` đã đăng nhập nếu có.

**Test_Data**

- Mọi trang của cổng khách hàng.

**Test_Steps**

1. Mở lần lượt các trang, lưu danh sách địa chỉ mạng mà trình duyệt gọi.
2. Tìm trong gói JavaScript đã dựng: cổng `5432`, `1883`, `8883`, `5672`, và chuỗi `postgres://`, `mqtt://`, `amqp://`.

**Expected_Result**

- Trình duyệt chỉ gọi nguồn của web và Kong.
- 0 kết quả tìm trong gói JavaScript.

**Bằng chứng:** Danh sách địa chỉ, kết quả tìm.

**Dọn dẹp:** Không cần.

<a id="tc-nfr-07"></a>

### TC-NFR-07: Mã hóa đường truyền, băm mật khẩu, chữ ký OTA

Yêu cầu: `NFR-SEC-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-0701"></a>

#### TC-NFR-07.01 · Cổng mở ra ngoài đều mã hóa

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-07 |
| Requirement_IDs | NFR-SEC-003;CON-MICRO-002 | Acceptance Criteria | NFR-SEC-003: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Đọc [TT-28](README.md#tt-28). Hệ thống chạy đủ bằng Docker Compose.

**Test_Data**

- Địa chỉ LAN của máy thử, quét từ một máy khác của nhóm trong cùng mạng.

**Test_Steps**

1. Chạy `nmap -sT -p- <địa chỉ LAN của máy thử>`.
2. Với cổng mở, chạy `openssl s_client -connect <địa chỉ>:<cổng>`.

**Expected_Result**

- Chỉ `8443` và `8883` mở. Cả hai bắt tay TLS thành công.
- `8000`, `5432`, `5672`, `15672`, `1883`, `8081` đến `8087` không tới được từ máy khác.

**Bằng chứng:** Kết quả `nmap`, `openssl`.

**Dọn dẹp:** Không cần.

<a id="tc-nfr-0702"></a>

#### TC-NFR-07.02 · Phiên bản TLS được chấp nhận

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-07 |
| Requirement_IDs | NFR-SEC-003;COM-004 | Acceptance Criteria | NFR-SEC-003: Chỉ tiêu |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ chốt yêu cầu | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Kong mở `8443`, Mosquitto mở `8883`.

**Test_Data**

- TLS 1.0, 1.1, 1.2, 1.3.

**Test_Steps**

1. Với từng cổng và từng phiên bản, chạy `openssl s_client` kèm `-tls1`, `-tls1_1`, `-tls1_2`, `-tls1_3`.

**Expected_Result**

- 1.0 và 1.1 bị từ chối ở cả hai cổng.
- 1.2 và 1.3 được nhận.

**Bằng chứng:** Bảng 8 dòng.

**Dọn dẹp:** Không cần.

**Ghi chú:** NFR-SEC-003 cho phép 1.2 và 1.3, COM-004 ghi 1.3 cho HTTPS ([V-52](../TEST-PLAN.md#v-52)). Dùng bản `openssl` còn bật TLS 1.0, nếu không thì lỗi đến từ máy thử chứ không phải máy chủ.

<a id="tc-nfr-0703"></a>

#### TC-NFR-07.03 · Trang và WebSocket trên VPS chỉ chạy qua TLS

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-07 |
| Requirement_IDs | NFR-SEC-003;COM-004 | Acceptance Criteria | NFR-SEC-003: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | STAGING (MT-5) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- VPS có tên miền và chứng chỉ (OOP-51). Không có người dùng đang dùng.

**Test_Data**

- Tên miền của nhóm, `http://` và `https://`, `ws://` và `wss://`.

**Test_Steps**

1. Gọi `http://<tên miền>/`, ghi mã và header `Location`.
2. Xem chứng chỉ bằng `openssl s_client -servername <tên miền>`.
3. Thử mở `ws://` và `wss://` tới đường dẫn trực tiếp của ao.

**Expected_Result**

- `http://` chuyển sang `https://` (`301` hoặc `308`) hoặc không kết nối được.
- Chứng chỉ đúng tên miền, còn hạn trên 14 ngày, chuỗi tin cậy hợp lệ.
- `ws://` không mở được phiên. `wss://` mở được.

**Bằng chứng:** Kết quả lệnh, che địa chỉ IP nếu nhóm không muốn công khai.

**Dọn dẹp:** Không cần.

**Ghi chú:** Mức 14 ngày do bộ test đặt.

<a id="tc-nfr-0704"></a>

#### TC-NFR-07.04 · Cột mật khẩu chỉ chứa băm Argon2id

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-07 |
| Requirement_IDs | NFR-SEC-003;FR-AUTH-001 | Acceptance Criteria | NFR-SEC-003: Chỉ tiêu |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `svc-identity` đang chạy.

**Test_Data**

- 2 tài khoản đăng ký cùng một mật khẩu thử.

**Test_Steps**

1. Đăng ký 2 tài khoản.
2. Đọc `password_hash` trong `identity_schema.users`.
3. Tìm mật khẩu thử trong toàn bộ bản xuất CSDL.

**Expected_Result**

- Mọi dòng bắt đầu bằng `$argon2id$`. Số dòng không khớp = 0.
- Hai băm khác nhau. Mật khẩu thử không có trong bản xuất.

**Bằng chứng:** Kết quả đếm, 10 ký tự đầu của băm.

**Dọn dẹp:** Xóa 2 tài khoản và bản xuất.

<a id="tc-nfr-0705"></a>

#### TC-NFR-07.05 · Gói OTA sai chữ ký bị từ chối trên bo thật

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-NFR-07 |
| Requirement_IDs | NFR-SEC-003;FR-DEV-003 | Acceptance Criteria | NFR-SEC-003: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Phân vùng tương đương |

> **Cảnh báo an toàn.** Bo có thể khởi động lại giữa chừng, tháo tải khỏi J11 trước khi gửi lệnh. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- `TC-DEV-06.01` đã đạt. Bo chạy `v1.0.0`. Có gói `v1.1.0` ký bằng khóa khác, mã băm khai báo đúng.

**Test_Data**

- Gói sai chữ ký.

**Test_Steps**

1. Phát hành gói ở môi trường thử, gửi lệnh cập nhật.
2. Đọc log bo mạch và phiên bản sau 5 phút.

**Expected_Result**

- Bo không khởi động bằng gói này. Phiên bản vẫn `v1.0.0`.
- Lệnh OTA kết thúc ở trạng thái lỗi, kèm lý do.

**Bằng chứng:** Log bo, ảnh trang OTA.

**Dọn dẹp:** [TT-13](README.md#tt-13). Gỡ gói thử.

**Ghi chú:** SRS ghi "SHA-256 / chữ ký số". [V-45](../TEST-PLAN.md#v-45) đã chốt ngày 02/01/2027: bắt buộc có chữ ký, mã băm đúng thôi chưa đủ.

<a id="tc-nfr-08"></a>

### TC-NFR-08: Nhật ký kiểm toán

Yêu cầu: `NFR-SEC-004`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-0801"></a>

#### TC-NFR-08.01 · Bảy thao tác nhạy cảm sinh đủ 7 bản ghi

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-08 |
| Requirement_IDs | NFR-SEC-004 | Acceptance Criteria | NFR-SEC-004: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | HYBRID | Priority | P2 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Ghi giờ bắt đầu ca. Đủ 6 vai trò, `AO-A`, 1 đơn `APPROVED`, 1 gói firmware thử.

**Test_Data**

- Đăng nhập, gắn MAC, `Disable` kênh TDS, phát hành OTA, kích hoạt OTA, quét xuất kho, cho ăn khẩn cấp.

**Test_Steps**

1. Làm lần lượt 7 thao tác, mỗi thao tác một `X-Correlation-ID` `qa-audit-1` đến `qa-audit-7`.
2. Chờ 30 giây, đọc `identity_schema.audit_logs` từ giờ bắt đầu.

**Expected_Result**

- Đủ 7 dòng: `LOGIN`, `MAC_BOUND`, `SENSOR_DISABLED`, `OTA_RELEASED`, `OTA_TRIGGERED`, `SERIAL_PACKED`, `EMERGENCY_FEED`.
- Mỗi dòng đúng `user_id`, đúng `correlation_id`, `logged_at` lệch giờ thao tác không quá 30 giây.

**Bằng chứng:** Bảng 7 dòng.

**Dọn dẹp:** [TT-26](README.md#tt-26). Không xóa `audit_logs`.

**Ghi chú:** Đăng nhập còn sinh thêm dòng `LOGIN` cho các vai trò khác, lọc theo mã truy vết. Mốc 30 giây do bộ test đặt.

<a id="tc-nfr-0802"></a>

#### TC-NFR-08.02 · Không sửa, không xóa được nhật ký

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-08 |
| Requirement_IDs | NFR-SEC-004 | Acceptance Criteria | NFR-SEC-004: Chỉ tiêu |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `audit_logs` có ít nhất 1 dòng.

**Test_Data**

- Role `svc_identity` và 6 role service còn lại.

**Test_Steps**

1. Bằng `svc_identity`: chạy `UPDATE`, `DELETE`, `TRUNCATE` trên `identity_schema.audit_logs`.
2. Bằng 6 role kia: chạy `SELECT`, `UPDATE`, `DELETE`.

**Expected_Result**

- Mọi lệnh bị từ chối, SQLSTATE `42501`.
- Số dòng và nội dung không đổi.

**Bằng chứng:** Bảng kết quả, số dòng trước và sau.

**Dọn dẹp:** Không cần.

<a id="tc-nfr-0803"></a>

#### TC-NFR-08.03 · Thao tác bị từ chối không ghi như đã làm

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-08 |
| Requirement_IDs | NFR-SEC-004 | Acceptance Criteria | NFR-SEC-004: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` của `TK-A`.

**Test_Data**

- `TK-B` thử gỡ MAC của `AO-A` (`403`). `TK-A` đăng nhập sai mật khẩu (`401`).

**Test_Steps**

1. Làm hai thao tác, đọc `audit_logs`.

**Expected_Result**

- Không có dòng `MAC_UNBOUND` cho `AO-A`. Không có dòng `LOGIN` thành công.
- Có ghi lần thất bại hay không: CHƯA XÁC ĐỊNH, hợp đồng không có `actionCode` cho thất bại.

**Bằng chứng:** Kết quả truy vấn.

**Dọn dẹp:** Không cần.

**Ghi chú:** [V-21](../TEST-PLAN.md#v-21).

<a id="tc-nfr-09"></a>

### TC-NFR-09: Chạy liên tục 72 giờ và khôi phục từ bản sao lưu

Yêu cầu: `NFR-REL-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-0901"></a>

#### TC-NFR-09.01 · Chạy liên tục 72 giờ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-09 |
| Requirement_IDs | NFR-REL-001 | Acceptance Criteria | NFR-REL-001: Chỉ tiêu |
| Test_Level | ACCEPTANCE | Test_Type | RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | STAGING (MT-5) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Kiểm thử độ bền |

**Preconditions**

- Bản phát hành thử đã lên VPS. Không triển khai gì thêm trong 72 giờ.

**Test_Data**

- Probe gọi `/health/ready` của `svc-iot-device` và Kong mỗi 30 giây, chạy từ trên VPS: 8.640 lượt mỗi đích.

**Test_Steps**

1. Chạy probe 72 giờ, ghi giờ và mã trả về.
2. Tính khoảng gián đoạn dài nhất của từng đích.
3. Xem RAM và số lần khởi động lại của từng container ở đầu và cuối.

**Expected_Result**

- Không khoảng gián đoạn nào quá 5 phút, tức không quá 10 lượt lỗi liên tiếp.
- Đủ 8.640 lượt mỗi đích, hoặc ghi rõ lượt thiếu.

**Bằng chứng:** Tệp probe, bảng khoảng gián đoạn, `docker stats` đầu và cuối.

**Dọn dẹp:** Dừng probe.

**Ghi chú:** `/health/ready` không mở qua Kong, nên probe phải chạy bên trong máy chủ. Kong dùng `kong health`.

<a id="tc-nfr-0902"></a>

#### TC-NFR-09.02 · Diễn tập khôi phục từ `pg_dump`

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-09 |
| Requirement_IDs | NFR-REL-001 | Acceptance Criteria | NFR-REL-001: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Có script sao lưu và hướng dẫn khôi phục ([V-53](../TEST-PLAN.md#v-53)). Dữ liệu thử: 3 ao, 5 đơn, 10.000 mẫu telemetry.

**Test_Data**

- 1 bản sao lưu `pg_dump` mới nhất.

**Test_Steps**

1. Đếm dòng từng bảng, tạo bản sao lưu.
2. Bấm giờ. Xóa schema `commerce_ops_schema` và `pond_config_schema`.
3. Khôi phục theo hướng dẫn, khởi động lại service cần thiết.
4. Dừng giờ khi đăng nhập, xem ao, xem đơn đều được.

**Expected_Result**

- RTO ≤ 30 phút.
- Số dòng từng bảng bằng lúc sao lưu. Quyền của 7 role còn đúng: chạy lại ma trận 49 ô.

**Bằng chứng:** Giờ từng bước, bảng đếm trước và sau.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** [V-53](../TEST-PLAN.md#v-53): repo chưa có script sao lưu.

<a id="tc-nfr-0903"></a>

#### TC-NFR-09.03 · Lịch sao lưu hằng ngày chạy thật

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-09 |
| Requirement_IDs | NFR-REL-001 | Acceptance Criteria | NFR-REL-001: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | STAGING (MT-5) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Lịch sao lưu đã cài trên VPS.

**Test_Data**

- 3 ngày liên tiếp.

**Test_Steps**

1. Liệt kê tệp sao lưu, ghi giờ tạo và dung lượng.
2. Chép tệp mới nhất về máy thử, khôi phục vào CSDL trống.

**Expected_Result**

- Khoảng cách giữa hai bản liên tiếp ≤ 24 giờ.
- Bản mới nhất khôi phục được, không lỗi.
- Tệp sao lưu không để ở thư mục web và chỉ người quản trị đọc được.

**Bằng chứng:** Danh sách tệp, log khôi phục.

**Dọn dẹp:** Xóa bản chép trên máy thử.

**Ghi chú:** [V-53](../TEST-PLAN.md#v-53). Bản sao lưu có dữ liệu người dùng, không đưa vào repo hay bằng chứng.

<a id="tc-nfr-10"></a>

### TC-NFR-10: Bộ đệm Flash giữ đủ bản ghi khi mất mạng

Yêu cầu: `NFR-REL-002`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-1001"></a>

#### TC-NFR-10.01 · Tính dung lượng bộ đệm

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-10 |
| Requirement_IDs | NFR-REL-002;FR-DEV-002 | Acceptance Criteria | NFR-REL-002: Chỉ tiêu |
| Test_Level | UNIT | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Có định dạng bản ghi nhị phân và bảng phân vùng ESP32.

**Test_Data**

- 72 giờ × 60 mẫu × 4 kênh = 17.280 bản ghi.

**Test_Steps**

1. Lấy kích thước bản ghi từ mã (`sizeof`), cộng phần quản lý của hệ tệp.
2. So với kích thước phân vùng đệm.

**Expected_Result**

- 17.280 × kích thước bản ghi, cộng phần quản lý, nhỏ hơn phân vùng đệm.

**Bằng chứng:** Báo cáo test, bảng tính.

**Dọn dẹp:** Không cần.

<a id="tc-nfr-1002"></a>

#### TC-NFR-10.02 · Ghi đủ 17.280 bản ghi rồi đồng bộ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-NFR-10 |
| Requirement_IDs | NFR-REL-002;FR-DEV-002 | Acceptance Criteria | NFR-REL-002: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Giá trị biên |

> **Cảnh báo an toàn.** Không cần tải, tháo đầu cắm khỏi J11 trong suốt ca. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Firmware thử có chu kỳ lấy mẫu rút ngắn. WiFi của bo đang tắt ([TT-24](README.md#tt-24)). Bộ đệm rỗng.

**Test_Data**

- 17.280 bản ghi, đánh số liên tục.

**Test_Steps**

1. Chờ log báo đã ghi đủ 17.280 bản ghi.
2. Bật WiFi, chờ đồng bộ xong.
3. Đếm bản ghi mới và tìm số thứ tự thiếu trong CSDL.

**Expected_Result**

- 17.280 bản ghi có `is_offline_synced` = `true`. Số thiếu = 0. Số trùng = 0.
- Mốc thời gian là lúc đo, không phải lúc đồng bộ.
- Bo chỉ xóa từng lô khỏi bộ đệm sau khi nhận `OFFLINE_SYNC_ACK` đúng `batchId`.

**Bằng chứng:** Log bo, kết quả đếm, danh sách số thiếu.

**Dọn dẹp:** [TT-13](README.md#tt-13). Nạp lại firmware chuẩn.

**Ghi chú:** [V-43](../TEST-PLAN.md#v-43) đã chốt ngày 02/01/2027: bo biết lô đã lưu nhờ `OFFLINE_SYNC_ACK` theo `batchId`.

<a id="tc-nfr-1003"></a>

#### TC-NFR-10.03 · Mất mạng thật 30 phút và 6 giờ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-10 |
| Requirement_IDs | NFR-REL-002;FR-DEV-002 | Acceptance Criteria | NFR-REL-002: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Phân vùng tương đương |

> **Cảnh báo an toàn.** Mất mạng thì không dừng được từ web, nên tháo tải khỏi J11 trước khi tắt WiFi. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- `TC-NFR-10.02` đã đạt. Firmware chuẩn, chu kỳ 60 giây khi mất mạng.

**Test_Data**

- Lần 1: 30 phút, dự kiến 120 bản ghi. Lần 2: 6 giờ, dự kiến 1.440 bản ghi.

**Test_Steps**

1. Tắt WiFi của bo ([TT-24](README.md#tt-24)), ghi giờ. Hết thời gian thì bật lại.
2. Chờ đồng bộ xong, đếm bản ghi trong khoảng mất mạng.

**Expected_Result**

- Số bản ghi trong CSDL bằng số bản ghi trong log bo mạch. Số mất = 0 ở cả hai lần.
- Tổng nằm trong ±4 bản ghi (1 chu kỳ) so với số dự kiến.

**Bằng chứng:** Giờ tắt, bật, log bo, kết quả đếm.

**Dọn dẹp:** [TT-13](README.md#tt-13).

<a id="tc-nfr-11"></a>

### TC-NFR-11: Phát hiện Offline và khôi phục khi OTA lỗi

Yêu cầu: `NFR-REL-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-1101"></a>

#### TC-NFR-11.01 · Mười lần ngắt trên giả lập

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-NFR-11 |
| Requirement_IDs | NFR-REL-003;FR-DEV-002 | Acceptance Criteria | NFR-REL-003: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân tích thống kê |

**Preconditions**

- `AO-A` đang Online. Bộ giả lập gửi heartbeat mỗi 20 giây.

**Test_Data**

- 10 lần giết tiến trình giả lập bằng `kill -9`, vào các thời điểm khác nhau của chu kỳ heartbeat.

**Test_Steps**

1. Giết tiến trình, ghi giờ. Ghi giờ web hiện Offline và giờ có cảnh báo.
2. Chạy lại, chờ Online. Lặp 10 lần.

**Expected_Result**

- 10/10 lần: từ lúc ngắt đến lúc có cảnh báo Offline ≤ 95 giây.
- Mỗi lần đúng 1 cảnh báo.

**Bằng chứng:** Bảng 10 dòng.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** SRS ghi 90 giây. Nhóm chấp nhận báo chậm tối đa 5 giây ([V-14](../TEST-PLAN.md#v-14)). Hồ sơ Sprint 2 `TC-OOP29-04B` ghi không đạt theo mốc 90 giây, lỗi `LOI-02-01` để lại.

<a id="tc-nfr-1102"></a>

#### TC-NFR-11.02 · Mười lần ngắt trên bo mạch thật

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-NFR-11 |
| Requirement_IDs | NFR-REL-003;FR-DEV-002 | Acceptance Criteria | NFR-REL-003: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Phân tích thống kê |

> **Cảnh báo an toàn.** Rút nguồn ở phía adapter hạ áp, tay khô, không rút dây trên bo. Tải đã tháo khỏi J11. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- `TC-NFR-11.01` đã đạt. Bo Online, không nối tải.

**Test_Data**

- 5 lần rút adapter nguồn của vi điều khiển, 5 lần tắt điểm phát WiFi.

**Test_Steps**

1. Ngắt, ghi giờ. Ghi giờ có cảnh báo Offline. Khôi phục, chờ Online.
2. Lặp đủ 10 lần.

**Expected_Result**

- 10/10 lần ≤ 95 giây ([V-14](../TEST-PLAN.md#v-14)). Sau khi khôi phục, 10/10 lần bo tự Online lại.

**Bằng chứng:** Bảng 10 dòng, video 1 lần mỗi kiểu.

**Dọn dẹp:** [TT-13](README.md#tt-13).

<a id="tc-nfr-1103"></a>

#### TC-NFR-11.03 · Năm gói OTA sai mã băm

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-11 |
| Requirement_IDs | NFR-REL-003;FR-DEV-003 | Acceptance Criteria | NFR-REL-003: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | RELIABILITY;SECURITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Bo khởi động lại giữa chừng, tháo tải khỏi J11. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo chạy `v1.0.0`, không nối tải. Có gói hỏng 1 byte ([TT-27](README.md#tt-27)).

**Test_Data**

- 5 lần gửi lệnh cập nhật bằng gói hỏng.

**Test_Steps**

1. Gửi lệnh, chờ kết thúc, đọc phiên bản đang chạy. Lặp 5 lần.

**Expected_Result**

- 5/5 lần bo vẫn chạy `v1.0.0`, Online, gửi telemetry lại trong 60 giây.
- 5/5 lệnh OTA kết thúc ở trạng thái lỗi hoặc quay lui.

**Bằng chứng:** Bảng 5 dòng, log bo.

**Dọn dẹp:** [TT-13](README.md#tt-13). Gỡ gói thử.

**Ghi chú:** Cùng thao tác với `TC-DEV-06.01`. Chạy một lượt, ghi kết quả vào cả hai mã. Mốc 60 giây do bộ test đặt.

<a id="tc-nfr-1104"></a>

#### TC-NFR-11.04 · Năm lần mất điện giữa lúc nạp

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-11 |
| Requirement_IDs | NFR-REL-003;FR-DEV-003 | Acceptance Criteria | NFR-REL-003: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Rút nguồn ở phía adapter hạ áp, tháo tải khỏi J11. Bo không lên thì dừng ca, dùng cáp nạp để cứu. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- `TC-NFR-11.03` đã đạt. Có cáp nạp trực tiếp để cứu bo. Không nối tải.

**Test_Data**

- Ngắt điện ở khoảng 10%, 30%, 50%, 70%, 95% tiến trình nạp gói `v1.1.0` hợp lệ.

**Test_Steps**

1. Gửi lệnh cập nhật, theo dõi phần trăm trên log.
2. Rút adapter của vi điều khiển ở mốc, chờ 10 giây, cắm lại.
3. Đọc phiên bản đang chạy. Lặp 5 mốc.

**Expected_Result**

- 5/5 lần bo khởi động được, chạy `v1.0.0` nguyên vẹn, Online lại.
- Không lần nào phải nạp lại bằng cáp.

**Bằng chứng:** Bảng 5 dòng, log khởi động.

**Dọn dẹp:** [TT-13](README.md#tt-13). Đưa bo về `v1.0.0`.

**Ghi chú:** Cùng thao tác với `TC-DEV-06.02`. Chạy một lượt, ghi kết quả vào cả hai mã.

<a id="tc-nfr-12"></a>

### TC-NFR-12: Người dùng mới làm được trong 3 phút

Yêu cầu: `NFR-USA-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-1201"></a>

#### TC-NFR-12.01 · Năm người dùng thử, ba thao tác, bấm giờ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-12 |
| Requirement_IDs | NFR-USA-001;FR-POND-002;FR-POND-003;FR-POND-004 | Acceptance Criteria | NFR-USA-001: Chỉ tiêu |
| Test_Level | ACCEPTANCE | Test_Type | USABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Kiểm thử khả dụng |

**Preconditions**

- 5 người chưa từng dùng hệ thống, đồng ý tham gia. Mỗi người 1 tài khoản thử, 1 ao có sẵn, kênh TDS chưa cắm đầu dò.

**Test_Data**

- Phiếu giao việc: đổi chỗ thẻ pH lên đầu; đặt ngưỡng pH từ 6,5 đến 8,5; tắt hẳn kênh TDS đang để trống.

**Test_Steps**

1. Đọc phiếu cho người dùng, không hướng dẫn thêm.
2. Bấm giờ từ lúc bắt đầu đến lúc xong cả ba việc. Ghi chỗ dừng lâu hoặc bấm nhầm.
3. Đọc cấu hình trong CSDL.

**Expected_Result**

- 5/5 người xong cả ba việc trong ≤ 3 phút, không cần trợ giúp.
- Cấu hình cuối đúng phiếu. TDS ở trạng thái `Disable`, không phải `Hide`.

**Bằng chứng:** Bảng giờ theo mã người dùng `ND-1` đến `ND-5`, ghi chú quan sát. Không ghi tên thật.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** SRS không nêu tỷ lệ đạt tối thiểu, nên lấy 5/5. 3 phút tính cho cả ba thao tác theo cách viết của SRS.

<a id="tc-nfr-1202"></a>

#### TC-NFR-12.02 · Làm lại ba thao tác trên điện thoại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-12 |
| Requirement_IDs | NFR-USA-001;UI-002 | Acceptance Criteria | NFR-USA-001: Quy tắc |
| Test_Level | ACCEPTANCE | Test_Type | USABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Kiểm thử khả dụng |

**Preconditions**

- Điện thoại thật mở web qua HTTPS trong mạng LAN.

**Test_Data**

- 2 người trong nhóm 5 người, phiếu giao việc với số ngưỡng khác.

**Test_Steps**

1. Thực hiện ba thao tác trên điện thoại, bấm giờ.

**Expected_Result**

- Làm được cả ba thao tác bằng ngón tay, gồm kéo thả thẻ. Thời gian ≤ 3 phút.

**Bằng chứng:** Bảng giờ, ghi chú.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-nfr-13"></a>

### TC-NFR-13: Khả năng tiếp cận, thông báo lỗi, chú giải

Yêu cầu: `NFR-USA-002`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-1301"></a>

#### TC-NFR-13.01 · Lighthouse trên 6 cổng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-13 |
| Requirement_IDs | NFR-USA-002 | Acceptance Criteria | NFR-USA-002: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | ACCESSIBILITY |
| Execution_Mode | HYBRID | Priority | P2 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Danh sách kiểm tra |

**Preconditions**

- Web bản dựng chính thức. Có tài khoản của 6 vai trò.

**Test_Data**

- Trang chính của 6 cổng: khách hàng, Admin, Kho, Giao lắp, Bảo trì, Hỗ trợ. Chế độ Desktop và Mobile.

**Test_Steps**

1. Đăng nhập từng vai trò, chạy Lighthouse mục Accessibility trên trang chính.
2. Ghi điểm và lỗi tương phản.

**Expected_Result**

- 12/12 lượt ≥ 90 điểm.
- 0 lỗi tương phản dưới 4,5:1.

**Bằng chứng:** 12 báo cáo Lighthouse.

**Dọn dẹp:** Không cần.

<a id="tc-nfr-1302"></a>

#### TC-NFR-13.02 · Lighthouse trên khung trang hiện có

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-13 |
| Requirement_IDs | NFR-USA-002 | Acceptance Criteria | NFR-USA-002: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | ACCESSIBILITY |
| Execution_Mode | HYBRID | Priority | P3 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Danh sách kiểm tra |

**Preconditions**

- Web hiện tại đang chạy ([TT-22](README.md#tt-22)).

**Test_Data**

- `/farmer`, `/admin`, `/warehouse`, `/installation`, `/maintenance`, `/support`.

**Test_Steps**

1. Chạy Lighthouse mục Accessibility trên 6 đường dẫn.

**Expected_Result**

- 6/6 trang ≥ 90 điểm.

**Bằng chứng:** 6 báo cáo Lighthouse.

**Dọn dẹp:** Không cần.

**Ghi chú:** Chạy sớm để lỗi tương phản không lan ra các trang sau. Kết quả không thay cho `TC-NFR-13.01`.

<a id="tc-nfr-1303"></a>

#### TC-NFR-13.03 · Thông báo lỗi không lộ mã thô

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-13 |
| Requirement_IDs | NFR-USA-002 | Acceptance Criteria | NFR-USA-002: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | USABILITY;SECURITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `TK-A` đã đăng nhập.

**Test_Data**

- 8 lỗi: hết phiên `401`, ao người khác `403`, không tìm thấy `404`, trùng `409`, sai dữ liệu `422`, quá nhiều lần `429`, bo không phản hồi `504`, mất mạng.

**Test_Steps**

1. Gây từng lỗi từ giao diện, chụp thông báo.

**Expected_Result**

- 8/8 thông báo viết bằng tiếng Việt, nói việc gì hỏng và làm gì tiếp.
- Không thông báo nào chứa mã HTTP, tên lớp, câu SQL hay dấu vết lỗi.

**Bằng chứng:** 8 ảnh, bảng đối chiếu.

**Dọn dẹp:** Không cần.

<a id="tc-nfr-1304"></a>

#### TC-NFR-13.04 · Chú giải phân biệt `Hide` và `Disable`

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-13 |
| Requirement_IDs | NFR-USA-002;FR-POND-003 | Acceptance Criteria | NFR-USA-002: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | USABILITY;ACCESSIBILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Danh sách kiểm tra |

**Preconditions**

- `TK-A` mở trang `AO-A`.

**Test_Data**

- Mọi màn hình có nút `Hide` hoặc `Disable`.

**Test_Steps**

1. Lập danh sách màn hình. Ở từng màn hình, xem chú giải bằng chuột, bằng phím Tab, và bằng chạm trên điện thoại.

**Expected_Result**

- 100% màn hình trong danh sách có chú giải.
- Chú giải nói rõ: `Hide` chỉ ẩn thẻ, bo vẫn đo và vẫn cảnh báo; `Disable` ngừng đọc kênh và ngừng cảnh báo.
- Đọc được bằng cả ba cách.

**Bằng chứng:** Danh sách màn hình, ảnh chú giải.

**Dọn dẹp:** Không cần.

<a id="tc-nfr-1305"></a>

#### TC-NFR-13.05 · Dùng được bằng bàn phím

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-13 |
| Requirement_IDs | NFR-USA-002 | Acceptance Criteria | NFR-USA-002: Quy tắc |
| Test_Level | SYSTEM | Test_Type | ACCESSIBILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Danh sách kiểm tra |

**Preconditions**

- `TK-A` đã đăng nhập, không dùng chuột.

**Test_Data**

- Đăng nhập, mở ao, bật tắt rơ-le, đổi ngưỡng, mở hộp thoại cho ăn khẩn cấp rồi hủy.

**Test_Steps**

1. Làm 5 việc chỉ bằng Tab, Shift+Tab, Enter, Space, Esc.

**Expected_Result**

- Làm được cả 5. Luôn thấy viền chỉ vị trí đang chọn.
- Hộp thoại khẩn cấp giữ con trỏ bên trong và đóng được bằng Esc mà không gửi lệnh.

**Bằng chứng:** Video thao tác.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-nfr-14"></a>

### TC-NFR-14: Đổi cấu hình ao không sửa mã

Yêu cầu: `NFR-MAINT-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-1401"></a>

#### TC-NFR-14.01 · Chuyển bo từ ao RAS sang bể ươm bằng web, trên giả lập

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-14 |
| Requirement_IDs | NFR-MAINT-001;FR-POND-003 | Acceptance Criteria | NFR-MAINT-001: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | MAINTAINABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `AO-A` là ao RAS, đủ 4 kênh, đang nhận số đo. Ghi commit đang chạy.

**Test_Data**

- Cấu hình bể ươm: chỉ giữ `TEMP` và `PH`, tắt `TDS` và `LEVEL`, ngưỡng và bố cục mới.

**Test_Steps**

1. `git status --porcelain` và ghi mã ảnh các container.
2. Trên web: gỡ bo khỏi `AO-A`, tạo bể ươm với bo đó, tắt 2 kênh, đặt ngưỡng, sắp thẻ.
3. Chạy lại hai lệnh ở bước 1.

**Expected_Result**

- `git diff` rỗng. Mã ảnh container không đổi, không container nào khởi động lại.
- Bể ươm có 2 thẻ, nhận số đo của 2 kênh. Không có cảnh báo cho 2 kênh đã tắt.

**Bằng chứng:** Kết quả lệnh trước và sau, ảnh trang bể ươm.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-nfr-1402"></a>

#### TC-NFR-14.02 · Chuyển cấu hình trên bo thật, không nạp lại firmware

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-14 |
| Requirement_IDs | NFR-MAINT-001;FR-POND-003;FR-DEV-001 | Acceptance Criteria | NFR-MAINT-001: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | MAINTAINABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Chuyển trạng thái |

> **Cảnh báo an toàn.** Tắt nguồn cảm biến trước khi rút đầu dò, lau khô tay và đầu cắm. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- `TC-NFR-14.01` đã đạt. Bo có 4 đầu dò, không nối tải.

**Test_Data**

- Cấu hình bể ươm 2 cảm biến.

**Test_Steps**

1. Ghi mã băm firmware và số lần khởi động từ log.
2. Đổi cấu hình trên web. Rút đầu dò TDS và mực nước.
3. Đọc lại mã băm và số lần khởi động.

**Expected_Result**

- Mã băm firmware và số lần khởi động không đổi.
- Web nhận đúng 2 kênh, không báo lỗi đầu dò cho 2 kênh đã rút.

**Bằng chứng:** Log bo, ảnh web.

**Dọn dẹp:** Cắm lại đầu dò. [TT-13](README.md#tt-13).

<a id="tc-nfr-15"></a>

### TC-NFR-15: Chất lượng mã, độ bao phủ, kiểm thử hợp đồng

Yêu cầu: `NFR-MAINT-002`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-1501"></a>

#### TC-NFR-15.01 · Độ bao phủ của dịch vụ cốt lõi

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-15 |
| Requirement_IDs | NFR-MAINT-002 | Acceptance Criteria | NFR-MAINT-002: Chỉ tiêu |
| Test_Level | UNIT | Test_Type | MAINTAINABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Danh sách kiểm tra |

**Preconditions**

- CI của repo này chạy được JaCoCo, `pytest-cov`, Vitest.
- Nhóm đã chốt danh sách "dịch vụ xử lý nghiệp vụ cốt lõi" ([V-25](../TEST-PLAN.md#v-25)).

**Test_Data**

- Báo cáo của lượt CI trên nhánh sprint hiện tại.

**Test_Steps**

1. Đọc báo cáo từng service và web.
2. Tính độ bao phủ dòng, bỏ mã sinh tự động và lớp khởi động.

**Expected_Result**

- Mỗi dịch vụ cốt lõi ≥ 80% dòng.
- Báo cáo ghi rõ phần đã loại và lý do.

**Bằng chứng:** Báo cáo coverage, liên kết lượt CI.

**Dọn dẹp:** Không cần.

**Ghi chú:** SRS không nói bao phủ dòng hay nhánh. Ghi cả hai số, so ngưỡng bằng số dòng.

<a id="tc-nfr-1502"></a>

#### TC-NFR-15.02 · Đủ 128 dòng của bảng an toàn trong CI

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-15 |
| Requirement_IDs | NFR-MAINT-002;FR-FEED-001;CON-ARCH-001 | Acceptance Criteria | NFR-MAINT-002: Chỉ tiêu |
| Test_Level | UNIT | Test_Type | MAINTAINABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Bản cài trên cloud và trên STM32 đều có test chạy được trong CI.

**Test_Data**

- 128 dòng ở [Phụ lục A của FEED.md](FEED.md#phụ-lục-a).

**Test_Steps**

1. Đếm số dòng mà mỗi bản cài đã chạy và số dòng khớp.

**Expected_Result**

- Mỗi bản cài: 128/128 dòng được chạy, 128/128 khớp.
- Hai bản cài cho cùng kết quả ở mọi dòng.

**Bằng chứng:** Báo cáo test của hai bản cài.

**Dọn dẹp:** Không cần.

<a id="tc-nfr-1503"></a>

#### TC-NFR-15.03 · Mọi thao tác REST đều có kiểm thử hợp đồng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-15 |
| Requirement_IDs | NFR-MAINT-002;SYS-INT-004 | Acceptance Criteria | NFR-MAINT-002: Chỉ tiêu |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Danh sách kiểm tra |

**Preconditions**

- Bộ kiểm thử hợp đồng đọc `contracts/openapi.yaml`.

**Test_Data**

- Danh sách thao tác và mã trả về lấy từ hợp đồng.

**Test_Steps**

1. Chạy bộ kiểm thử với từng service.
2. Đối chiếu phản hồi thật với schema.
3. So danh sách thao tác của hợp đồng với danh sách đã kiểm.

**Expected_Result**

- 100% thao tác có ít nhất 1 phản hồi thành công và 1 phản hồi lỗi đúng schema.
- Service không có đường dẫn nào ngoài hợp đồng, trừ đường dẫn sức khỏe và tài liệu API.

**Bằng chứng:** Báo cáo, danh sách thao tác thiếu.

**Dọn dẹp:** Testcontainers tự xóa.

<a id="tc-nfr-1504"></a>

#### TC-NFR-15.04 · Mọi sự kiện và bản tin MQTT đều có kiểm thử hợp đồng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-15 |
| Requirement_IDs | NFR-MAINT-002;SYS-INT-005 | Acceptance Criteria | NFR-MAINT-002: Chỉ tiêu |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Danh sách kiểm tra |

**Preconditions**

- Bộ kiểm thử đọc `contracts/asyncapi.yaml`.

**Test_Data**

- Mọi kênh trong hợp đồng, phía phát và phía nhận.

**Test_Steps**

1. Bắt sự kiện thật từ bên phát, kiểm theo schema.
2. Gửi mẫu hợp lệ của hợp đồng tới bên nhận.

**Expected_Result**

- 100% kênh có ít nhất 1 mẫu đúng schema ở phía phát và 1 mẫu xử lý được ở phía nhận.
- Phong bì có đủ `eventId`, `eventType`, `occurredAt`, `correlationId`.

**Bằng chứng:** Báo cáo, danh sách kênh thiếu.

**Dọn dẹp:** Testcontainers tự xóa.

<a id="tc-nfr-1505"></a>

#### TC-NFR-15.05 · Cổng chất lượng mã tĩnh

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-15 |
| Requirement_IDs | NFR-MAINT-002 | Acceptance Criteria | NFR-MAINT-002: Quy tắc |
| Test_Level | UNIT | Test_Type | MAINTAINABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Danh sách kiểm tra |

**Preconditions**

- Mã đã đồng bộ về repo này.

**Test_Data**

- `services/`, `web/`.

**Test_Steps**

1. Trong `services/`: `mvn -B checkstyle:check`.
2. Trong `web/`: `npm ci`, `npm run lint`, `npm run build`. Mở `tsconfig` xem `strict`.

**Expected_Result**

- Cả ba lệnh thoát mã `0`. `strict` = `true`.

**Bằng chứng:** Log lệnh.

**Dọn dẹp:** Không cần.

<a id="tc-nfr-16"></a>

### TC-NFR-16: Chạy trên 4 trình duyệt

Yêu cầu: `NFR-PORT-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-nfr-1601"></a>

#### TC-NFR-16.01 · Ma trận trình duyệt trên máy tính

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-16 |
| Requirement_IDs | NFR-PORT-001 | Acceptance Criteria | NFR-PORT-001: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | COMPATIBILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Có Chrome, Edge, Firefox bản ổn định mới nhất. Safari chạy trên macOS ([V-56](../TEST-PLAN.md#v-56)).

**Test_Data**

- 8 chức năng: đăng nhập, xem số đo trực tiếp, biểu đồ 24 giờ, `Hide`/`Disable`, bật rơ-le, xem camera, đặt đơn, gửi phiếu.
- Hai cỡ: 1280×800 và 800×1280.

**Test_Steps**

1. Chạy 8 chức năng trên từng trình duyệt và từng cỡ.

**Expected_Result**

- 64/64 ô đạt. Không phải cài phần mở rộng.
- Console không có lỗi JavaScript chưa bắt.

**Bằng chứng:** Bảng 64 ô, phiên bản trình duyệt, ảnh ô không đạt.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-nfr-1602"></a>

#### TC-NFR-16.02 · Ma trận trình duyệt trên điện thoại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-NFR-16 |
| Requirement_IDs | NFR-PORT-001;UI-002 | Acceptance Criteria | NFR-PORT-001: Chỉ tiêu |
| Test_Level | SYSTEM | Test_Type | COMPATIBILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 7 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- 1 điện thoại Android có Chrome, Edge, Firefox. 1 iPhone có Safari ([V-56](../TEST-PLAN.md#v-56)). Web mở qua HTTPS.

**Test_Data**

- 8 chức năng như ma trận máy tính, thêm quét mã bằng camera. Màn hình dọc và ngang.

**Test_Steps**

1. Chạy từng chức năng trên từng trình duyệt, ở hai hướng màn hình.

**Expected_Result**

- 72/72 ô đạt. Không có thanh cuộn ngang. Không phải cài ứng dụng.

**Bằng chứng:** Bảng 72 ô, tên máy, phiên bản hệ điều hành.

**Dọn dẹp:** [TT-26](README.md#tt-26).
