# Test case nhóm INFRA: CSDL, Docker, Kong, RabbitMQ, Mosquitto, giả lập, CI, VPS, UART, WiFi

| Mục | Giá trị |
|---|---|
| Phiên bản tài liệu | 0.2 (bản nháp chờ duyệt) |
| Yêu cầu phủ | phần hạ tầng SRS không đặt mã `TC-*`: `SW-ENV-002` đến `SW-ENV-005`, `SW-001` đến `SW-003`, `SW-007`, `CON-MICRO-001` đến `CON-MICRO-003`, `HW-006`, và phần liên quan của `NFR-SEC-001` đến `NFR-SEC-003`, `NFR-MAINT-002` |
| Số ca | 42 ca con, thuộc 12 mã `TC-INFRA-*` (P1: 36, P2: 6) |
| Mốc tham chiếu | SRS v1.6, openapi 0.2.1, asyncapi 0.2.0. Xem [README.md](README.md#1-cách-đọc) |
| Trạng thái chạy | Chưa ca nào được chạy. File này chỉ mô tả ca, không ghi kết quả |

Đọc [README.md](README.md) trước: cách đọc ca, môi trường, dữ liệu và thủ tục `TT-xx` dùng chung nằm ở đó. Vấn đề `V-xx` nằm ở [TEST-PLAN.md](../TEST-PLAN.md#16-vấn-đề-cần-chốt).

## 1. Phạm vi và dữ liệu riêng của nhóm

Mã `TC-INFRA-*` do bộ test đặt, không có trong Phụ lục C.2 của SRS.

**Quan hệ với hồ sơ Sprint 1.** Phần nền đã được kiểm ở OOP-15 đến OOP-20. Các ca có chữ "hồi quy" ở đây gom lại thành bộ ngắn để chạy mỗi khi hạ tầng đổi, và ghi mã hồ sơ cũ để tra bước chi tiết. Phần còn lại là ca mới cho OOP-27, OOP-36, OOP-39, OOP-51, OOP-52, OOP-53, OOP-54 và cho repo test.

**Hai broker khác nhau.** `infra/` là broker chính: có TLS ở `8883`, chưa có ACL theo MAC. `deploy/` là broker cho bộ giả lập: có ACL theo MAC, không TLS, chỉ nghe trên loopback. Mã nguồn ghi rõ sẽ chuyển ACL sang `infra/`. Trước khi chạy ca của mục 06, xem đang chạy broker nào.

**Ngoài nhóm này:** quét cổng, phiên bản TLS, ma trận 49 ô quyền CSDL ở [NFR.md](NFR.md). Dựng lại container, sự kiện trùng, DLQ ở [MICRO.md](MICRO.md).

## 2. Danh mục ca

| Ca gốc | Yêu cầu | Nội dung | Số ca con | P1 | P2 | P3 |
|---|---|---|---:|---:|---:|---:|
| [TC-INFRA-01](#tc-infra-01) | `SW-ENV-003`, `SW-002`, `CON-MICRO-001`, `NFR-SEC-002` | Khởi tạo CSDL, schema và role | 3 | 2 | 1 | 0 |
| [TC-INFRA-02](#tc-infra-02) | `SW-002`, `CON-MICRO-001`, `NFR-SEC-004` | Migration của từng service | 3 | 3 | 0 | 0 |
| [TC-INFRA-03](#tc-infra-03) | `SW-ENV-002`, `CON-MICRO-002`, `NFR-MAINT-003` | Docker Compose | 3 | 3 | 0 | 0 |
| [TC-INFRA-04](#tc-infra-04) | `SW-001`, `SW-ENV-002`, `NFR-SEC-001`, `CON-MICRO-002` | Kong: định tuyến, xác thực, CORS, giới hạn tốc độ | 6 | 5 | 1 | 0 |
| [TC-INFRA-05](#tc-infra-05) | `SW-003`, `SW-ENV-004`, `NFR-REL-004` | RabbitMQ | 2 | 2 | 0 | 0 |
| [TC-INFRA-06](#tc-infra-06) | `SW-ENV-004`, `COM-001`, `COM-002`, `NFR-SEC-001`, `CON-MICRO-003` | Mosquitto: TLS và quyền theo MAC | 3 | 3 | 0 | 0 |
| [TC-INFRA-07](#tc-infra-07) | `NFR-SEC-001`, `SYS-INT-001`, `FR-POND-001` | Cấp tài khoản MQTT theo MAC | 3 | 2 | 1 | 0 |
| [TC-INFRA-08](#tc-infra-08) | `SYS-INT-001`, `COM-001`, `COM-002`, `COM-003` | Bộ giả lập bo mạch | 3 | 3 | 0 | 0 |
| [TC-INFRA-09](#tc-infra-09) | `NFR-MAINT-002`, `CON-METH-001` | CI và quy trình của repo test | 4 | 3 | 1 | 0 |
| [TC-INFRA-10](#tc-infra-10) | `NFR-SEC-003`, `NFR-REL-001`, `SW-ENV-005`, `SW-007`, `SYS-INT-003` | VPS, tên miền và luồng camera | 4 | 3 | 1 | 0 |
| [TC-INFRA-11](#tc-infra-11) | `HW-006`, `FR-MON-001`, `FR-DEV-004` | Liên kết UART giữa STM32 và ESP32 | 3 | 3 | 0 | 0 |
| [TC-INFRA-12](#tc-infra-12) | `FR-DEV-002`, `NFR-SEC-001`, `NFR-USA-001` | Cài WiFi cho bo mạch | 5 | 4 | 1 | 0 |
| **Tổng** | | | **42** | **36** | **6** | **0** |

| Mã | Tên | Mức | Cách chạy | Ưu tiên | Sprint | Mức sẵn sàng |
|---|---|---|---|---|---|---|
| [TC-INFRA-01.01](#tc-infra-0101) | Hồi quy: đủ schema, role và extension | INTEGRATION | AUTOMATED | P1 | 3 | Sẵn sàng |
| [TC-INFRA-01.02](#tc-infra-0102) | Hồi quy: chạy lại script khởi tạo không đổi dữ liệu | INTEGRATION | AUTOMATED | P1 | 3 | Sẵn sàng |
| [TC-INFRA-01.03](#tc-infra-0103) | Thiếu hoặc rỗng một mật khẩu role thì dừng, không tạo dở | INTEGRATION | AUTOMATED | P2 | 3 | Sẵn sàng |
| [TC-INFRA-02.01](#tc-infra-0201) | Migration chạy từ CSDL trống và từ bản trước | INTEGRATION | AUTOMATED | P1 | 2 | Chờ tính năng;Chờ đồng bộ |
| [TC-INFRA-02.02](#tc-infra-0202) | Role chạy service không đổi được cấu trúc bảng | INTEGRATION | AUTOMATED | P1 | 2 | Chờ tính năng;Chờ đồng bộ |
| [TC-INFRA-02.03](#tc-infra-0203) | Không có khóa ngoại xuyên schema | INTEGRATION | AUTOMATED | P1 | 2 | Chờ tính năng;Chờ đồng bộ |
| [TC-INFRA-03.01](#tc-infra-0301) | Hồi quy: dựng sạch từ đầu | SYSTEM | HYBRID | P1 | 3 | Sẵn sàng |
| [TC-INFRA-03.02](#tc-infra-0302) | Hồi quy: thiếu biến bắt buộc thì dừng ngay | SYSTEM | AUTOMATED | P1 | 3 | Sẵn sàng |
| [TC-INFRA-03.03](#tc-infra-0303) | Không có bí mật trong repo | INTEGRATION | AUTOMATED | P1 | 3 | Sẵn sàng |
| [TC-INFRA-04.01](#tc-infra-0401) | Mọi thao tác trong hợp đồng tới đúng service | INTEGRATION | AUTOMATED | P1 | 2 | Chờ tính năng;Chờ đồng bộ |
| [TC-INFRA-04.02](#tc-infra-0402) | Đường dẫn công khai và đường dẫn cần đăng nhập | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-INFRA-04.03](#tc-infra-0403) | CORS chỉ nhận nguồn của dự án | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-INFRA-04.04](#tc-infra-0404) | Biên giới hạn tốc độ | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-INFRA-04.05](#tc-infra-0405) | Cấu hình Kong sai thì không khởi động | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-INFRA-04.06](#tc-infra-0406) | Hồi quy: lỗi do Kong sinh ra | INTEGRATION | HYBRID | P2 | 3 | Sẵn sàng |
| [TC-INFRA-05.01](#tc-infra-0501) | Hồi quy: exchange, xác thực và độ bền | INTEGRATION | HYBRID | P1 | 3 | Sẵn sàng |
| [TC-INFRA-05.02](#tc-infra-0502) | Bên nhận dừng thì tin chờ, không mất | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng;Chờ đồng bộ |
| [TC-INFRA-06.01](#tc-infra-0601) | Hồi quy: chứng chỉ TLS của cổng 8883 | INTEGRATION | AUTOMATED | P1 | 3 | Sẵn sàng |
| [TC-INFRA-06.02](#tc-infra-0602) | Bo mạch chỉ gửi và nhận đúng topic của mình | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-INFRA-06.03](#tc-infra-0603) | Chỉ `svc-iot-device` gửi được lệnh xuống bo | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-INFRA-07.01](#tc-infra-0701) | Khách gắn MAC xong thì bo kết nối được, không sửa `.env` | SYSTEM | HYBRID | P1 | 4 | Chờ tính năng |
| [TC-INFRA-07.02](#tc-infra-0702) | Gỡ MAC thì bo mất quyền | SYSTEM | HYBRID | P1 | 4 | Chờ tính năng |
| [TC-INFRA-07.03](#tc-infra-0703) | Cấp 100 tài khoản liên tiếp không làm rớt kết nối đang có | INTEGRATION | AUTOMATED | P2 | 4 | Chờ tính năng |
| [TC-INFRA-08.01](#tc-infra-0801) | Hồi quy: bản tin đúng hợp đồng và đếm đúng | INTEGRATION | AUTOMATED | P1 | 3 | Sẵn sàng |
| [TC-INFRA-08.02](#tc-infra-0802) | Bộ giả lập nhận lệnh và trả ACK | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-INFRA-08.03](#tc-infra-0803) | Bộ giả lập gửi bù sau khi mất mạng | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-INFRA-09.01](#tc-infra-0901) | Hồi quy: hợp đồng sai thì CI chặn | INTEGRATION | AUTOMATED | P1 | 3 | Sẵn sàng |
| [TC-INFRA-09.02](#tc-infra-0902) | PR sửa tệp ngoài thư mục test bị chặn | INTEGRATION | HYBRID | P1 | 3 | Sẵn sàng |
| [TC-INFRA-09.03](#tc-infra-0903) | Bot đồng bộ không đụng tệp test | INTEGRATION | HYBRID | P1 | 3 | Sẵn sàng |
| [TC-INFRA-09.04](#tc-infra-0904) | Script kiểm tra bộ test case báo đúng lỗi | UNIT | AUTOMATED | P2 | 3 | Sẵn sàng |
| [TC-INFRA-10.01](#tc-infra-1001) | Triển khai lên VPS theo hướng dẫn | ACCEPTANCE | MANUAL | P1 | 3 | Chờ tính năng |
| [TC-INFRA-10.02](#tc-infra-1002) | Cổng mở trên VPS đúng danh sách | SYSTEM | MANUAL | P1 | 3 | Chờ tính năng |
| [TC-INFRA-10.03](#tc-infra-1003) | Chứng chỉ tự gia hạn | SYSTEM | MANUAL | P2 | 4 | Chờ tính năng |
| [TC-INFRA-10.04](#tc-infra-1004) | Luồng camera từ trại lên VPS qua trạm chuyển tiếp | SYSTEM | MANUAL | P1 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-INFRA-11.01](#tc-infra-1101) | Bộ giải mã khung bỏ mọi khung hỏng | UNIT | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-INFRA-11.02](#tc-infra-1102) | Lệnh rơ-le bị nhiễu trên UART không đóng rơ-le | SYSTEM | MANUAL | P1 | 5 | Chờ tính năng;Chờ thiết bị |
| [TC-INFRA-11.03](#tc-infra-1103) | Rút dây UART thì không gửi số cũ như số đo mới | SYSTEM | MANUAL | P1 | 3 | Chờ tính năng;Chờ thiết bị |
| [TC-INFRA-12.01](#tc-infra-1201) | Người ngoài nhóm đưa bo lên Online chỉ bằng nhãn và điện thoại | ACCEPTANCE | MANUAL | P1 | 5 | Chờ tính năng;Chờ thiết bị |
| [TC-INFRA-12.02](#tc-infra-1202) | Nhập sai mật khẩu WiFi và WiFi không có Internet | SYSTEM | MANUAL | P2 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-INFRA-12.03](#tc-infra-1203) | Đặt lại WiFi vẫn giữ tài khoản MQTT | SYSTEM | MANUAL | P1 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-INFRA-12.04](#tc-infra-1204) | Trang cài WiFi của khách không lộ và không sửa được thông số MQTT | SYSTEM | HYBRID | P1 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-INFRA-12.05](#tc-infra-1205) | Broker có chứng chỉ sai tên miền thì bo không kết nối | SYSTEM | HYBRID | P1 | 4 | Chờ tính năng;Chờ thiết bị |

## 3. Test case

<a id="tc-infra-01"></a>

### TC-INFRA-01: Khởi tạo CSDL, schema và role

Yêu cầu: `SW-ENV-003`, `SW-002`, `CON-MICRO-001`, `NFR-SEC-002`. Nguồn ca gốc: Mã do nhóm kiểm thử đặt, SRS không có.

<a id="tc-infra-0101"></a>

#### TC-INFRA-01.01 · Hồi quy: đủ schema, role và extension

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-ENV-003;SW-002;CON-MICRO-001;NFR-SEC-002 | Acceptance Criteria | SW-ENV-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Danh sách kiểm tra |

**Preconditions**

- CSDL trống, volume mới.

**Test_Data**

- 7 schema `*_schema`, schema `flyway_admin`, 7 role `svc_*`, extension `vector`.

**Test_Steps**

1. `docker compose --profile local-db up -d` rồi chờ PostgreSQL báo khỏe.
2. Truy vấn `pg_namespace`, `pg_roles`, `pg_extension`.

**Expected_Result**

- Có đủ 7 schema nghiệp vụ và `flyway_admin`.
- 7 role đăng nhập được, không phải superuser, không tạo được CSDL và role, mật khẩu lưu dạng `SCRAM-SHA-256`.
- `vector` nằm trong schema `extensions`.

**Bằng chứng:** Kết quả ba truy vấn. Không chụp cột mật khẩu.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** Hồ sơ cũ: `TC-DB-01`, `TC-DB-02`, `TC-DB-04`.

<a id="tc-infra-0102"></a>

#### TC-INFRA-01.02 · Hồi quy: chạy lại script khởi tạo không đổi dữ liệu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-ENV-003;SW-002;CON-MICRO-001;NFR-SEC-002 | Acceptance Criteria | SW-ENV-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- CSDL đã khởi tạo, đã chạy migration, có ít nhất 1 dòng ở `telemetry_logs`.

**Test_Data**

- Chạy `01-init-schemas-roles.sh` lần thứ hai với cùng `.env`.

**Test_Steps**

1. Xuất cấu trúc và đếm dòng trước khi chạy.
2. Chạy script trong container PostgreSQL.
3. Xuất và đếm lại, so hai bản.

**Expected_Result**

- Script thoát mã `0`. Cấu trúc, quyền, số dòng không đổi.

**Bằng chứng:** Kết quả so sánh.

**Dọn dẹp:** Không cần.

**Ghi chú:** Hồ sơ cũ: `TC-DB-07`.

<a id="tc-infra-0103"></a>

#### TC-INFRA-01.03 · Thiếu hoặc rỗng một mật khẩu role thì dừng, không tạo dở

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-ENV-003;SW-002;CON-MICRO-001;NFR-SEC-002 | Acceptance Criteria | SW-ENV-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- CSDL trống (Testcontainers).

**Test_Data**

- Bỏ `DB_PASSWORD_IOT_DEVICE`; để rỗng; để 3 dấu cách.

**Test_Steps**

1. Chạy script với từng biến thể trên CSDL mới.
2. Đếm role `svc_*` và schema `*_schema`.

**Expected_Result**

- Script thoát mã khác 0, thông báo nêu đúng tên biến thiếu.
- 0 role `svc_*`, 0 schema `*_schema` được tạo.

**Bằng chứng:** Log script, kết quả đếm.

**Dọn dẹp:** Testcontainers tự xóa.

<a id="tc-infra-02"></a>

### TC-INFRA-02: Migration của từng service

Yêu cầu: `SW-002`, `CON-MICRO-001`, `NFR-SEC-004`. Nguồn ca gốc: Mã do nhóm kiểm thử đặt, SRS không có.

<a id="tc-infra-0201"></a>

#### TC-INFRA-02.01 · Migration chạy từ CSDL trống và từ bản trước

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-002;CON-MICRO-001;NFR-SEC-004 | Acceptance Criteria | SW-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- PostgreSQL thật (Testcontainers), đã chạy `db/init`.

**Test_Data**

- Mọi service có migration: hiện là `svc-identity`, `svc-pond-config`, `svc-iot-device` ở OOSD.

**Test_Steps**

1. Chạy migration từ trống tới bản mới nhất.
2. Trên CSDL thứ hai: chạy tới bản trước, thêm dữ liệu mẫu, chạy tiếp tới bản mới nhất.

**Expected_Result**

- Cả hai đường thành công, cấu trúc cuối giống nhau. Dữ liệu mẫu còn đủ.
- Bảng lịch sử Flyway nằm trong `flyway_admin`, không nằm trong schema nghiệp vụ.

**Bằng chứng:** Báo cáo test, kết quả so cấu trúc.

**Dọn dẹp:** Testcontainers tự xóa.

<a id="tc-infra-0202"></a>

#### TC-INFRA-02.02 · Role chạy service không đổi được cấu trúc bảng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-002;CON-MICRO-001;NFR-SEC-004 | Acceptance Criteria | SW-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Migration đã chạy bằng role quản trị.

**Test_Data**

- Với từng role `svc_*`: `CREATE TABLE`, `ALTER TABLE`, `DROP TABLE`, `TRUNCATE` trong schema của mình, `SELECT` trên `flyway_admin`.

**Test_Steps**

1. Chạy từng lệnh bằng từng role.

**Expected_Result**

- Mọi lệnh bị từ chối. `SELECT`, `INSERT`, `UPDATE`, `DELETE` trên bảng nghiệp vụ của mình chạy được, trừ `audit_logs`.

**Bằng chứng:** Bảng kết quả.

**Dọn dẹp:** Testcontainers tự xóa.

<a id="tc-infra-0203"></a>

#### TC-INFRA-02.03 · Không có khóa ngoại xuyên schema

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-002;CON-MICRO-001;NFR-SEC-004 | Acceptance Criteria | SW-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | MAINTAINABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Danh sách kiểm tra |

**Preconditions**

- Migration của mọi service đã chạy.

**Test_Data**

- Mọi khóa ngoại trong 7 schema nghiệp vụ.

**Test_Steps**

1. Truy vấn `information_schema` lấy schema nguồn và schema đích của từng khóa ngoại.
2. Tìm trong mã SQL và truy vấn của từng service tên schema của service khác.

**Expected_Result**

- 0 khóa ngoại có schema nguồn khác schema đích.
- 0 truy vấn nhắc tới schema của service khác.

**Bằng chứng:** Kết quả truy vấn, kết quả tìm.

**Dọn dẹp:** Testcontainers tự xóa.

<a id="tc-infra-03"></a>

### TC-INFRA-03: Docker Compose

Yêu cầu: `SW-ENV-002`, `CON-MICRO-002`, `NFR-MAINT-003`. Nguồn ca gốc: Mã do nhóm kiểm thử đặt, SRS không có.

<a id="tc-infra-0301"></a>

#### TC-INFRA-03.01 · Hồi quy: dựng sạch từ đầu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-ENV-002;CON-MICRO-002;NFR-MAINT-003 | Acceptance Criteria | SW-ENV-002: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Danh sách kiểm tra |

**Preconditions**

- Máy có Docker, chưa có container và volume của dự án. `.env` điền theo `.env.example`.

**Test_Data**

- Bản mã đang kiểm thử.

**Test_Steps**

1. `docker compose --profile local-db up -d --build`, bấm giờ.
2. `docker compose ps`.

**Expected_Result**

- Đủ 11 container: 7 service, Kong, RabbitMQ, Mosquitto, PostgreSQL, đều `healthy`.
- Không container nào khởi động lại.

**Bằng chứng:** Kết quả `docker compose ps`, thời gian dựng.

**Dọn dẹp:** Giữ lại cho ca sau.

**Ghi chú:** Hồ sơ cũ: `TC-OOP1-01`, `TC-OOP4-05`, `TC-OOP5-05`.

<a id="tc-infra-0302"></a>

#### TC-INFRA-03.02 · Hồi quy: thiếu biến bắt buộc thì dừng ngay

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-ENV-002;CON-MICRO-002;NFR-MAINT-003 | Acceptance Criteria | SW-ENV-002: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Có tệp Compose và `.env` đầy đủ.

**Test_Data**

- Mọi biến dạng `${TEN:?…}` trong ba tệp Compose. Mỗi lần bỏ một biến.

**Test_Steps**

1. Liệt kê biến bằng `grep -ohE '\$\{[A-Z_]+:\?' infra/docker-compose.yml services/docker-compose.*.yml | sort -u`.
2. Với từng biến: chạy `docker compose config -q` với `.env` thiếu biến đó.

**Expected_Result**

- Mọi lần thoát mã khác 0, thông báo nêu đúng tên biến.

**Bằng chứng:** Bảng biến và thông báo.

**Dọn dẹp:** Xóa các `.env` tạm.

**Ghi chú:** Hồ sơ cũ: `TC-OOP1-03`.

<a id="tc-infra-0303"></a>

#### TC-INFRA-03.03 · Không có bí mật trong repo

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-ENV-002;CON-MICRO-002;NFR-MAINT-003 | Acceptance Criteria | SW-ENV-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Bản sao đầy đủ lịch sử Git của repo.

**Test_Data**

- Mật khẩu, khóa riêng, token, tệp `.env`.

**Test_Steps**

1. `git log --all --name-only --format= -- .env '*.pem' '*.key' | sort -u`.
2. Quét toàn bộ lịch sử bằng công cụ dò bí mật, ví dụ `gitleaks detect`.

**Expected_Result**

- Không có `.env`, khóa riêng, hay chứng chỉ riêng trong lịch sử.
- Mọi kết quả còn lại là tài khoản dev đã ghi rõ trong `tools/node-simulator/README.md`, và các tài khoản này không đăng nhập được vào VPS.

**Bằng chứng:** Báo cáo quét, che giá trị.

**Dọn dẹp:** Xóa báo cáo gốc nếu có giá trị thật.

<a id="tc-infra-04"></a>

### TC-INFRA-04: Kong: định tuyến, xác thực, CORS, giới hạn tốc độ

Yêu cầu: `SW-001`, `SW-ENV-002`, `NFR-SEC-001`, `CON-MICRO-002`. Nguồn ca gốc: Mã do nhóm kiểm thử đặt, SRS không có.

<a id="tc-infra-0401"></a>

#### TC-INFRA-04.01 · Mọi thao tác trong hợp đồng tới đúng service

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-001;SW-ENV-002;NFR-SEC-001;CON-MICRO-002;SYS-INT-004 | Acceptance Criteria | SW-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Danh sách kiểm tra |

**Preconditions**

- Kong bản OOP-27, 7 service báo khỏe. Có JWT hợp lệ.

**Test_Data**

- Mọi đường dẫn và phương thức trong `contracts/openapi.yaml`, kèm `x-service`.

**Test_Steps**

1. Gửi từng yêu cầu qua Kong, mỗi yêu cầu một `X-Correlation-ID`.
2. Tìm mã đó trong log của 7 service.

**Expected_Result**

- 100% yêu cầu xuất hiện ở đúng service ghi trong `x-service`.
- `GET /api/v1/packages` tới `svc-commerce-ops`.

**Bằng chứng:** Bảng đối chiếu.

**Dọn dẹp:** Không cần.

**Ghi chú:** Bản Kong đang có trong repo này chưa định tuyến `/packages` (N-07), bản OOP-27 đã có.

<a id="tc-infra-0402"></a>

#### TC-INFRA-04.02 · Đường dẫn công khai và đường dẫn cần đăng nhập

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-001;SW-ENV-002;NFR-SEC-001;CON-MICRO-002 | Acceptance Criteria | SW-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Kong bản OOP-27 đang chạy.

**Test_Data**

- Công khai: `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `GET /packages`, `GET /packages/{packageId}`.
- Cần đăng nhập: mọi thao tác còn lại của hợp đồng, thêm `GET /auth/login` và `POST /packages`.

**Test_Steps**

1. Gọi từng đường dẫn không kèm JWT.

**Expected_Result**

- Nhóm công khai: không trả `401` từ Kong.
- Nhóm còn lại: `401`, `code` = `UNAUTHORIZED`, và service phía sau không nhận yêu cầu.

**Bằng chứng:** Bảng kết quả, log service.

**Dọn dẹp:** Không cần.

<a id="tc-infra-0403"></a>

#### TC-INFRA-04.03 · CORS chỉ nhận nguồn của dự án

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-001;SW-ENV-002;NFR-SEC-001;CON-MICRO-002 | Acceptance Criteria | SW-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `KONG_CORS_ORIGINS=http://localhost:5173`.

**Test_Data**

- `Origin`: `http://localhost:5173`, `http://localhost:5174`, `https://ke-khac.example`, `null`.

**Test_Steps**

1. Gửi `OPTIONS /api/v1/ponds` với từng nguồn, kèm `Access-Control-Request-Method: PUT` và `Access-Control-Request-Headers: Idempotency-Key`.

**Expected_Result**

- Nguồn đầu: `Access-Control-Allow-Origin` = đúng nguồn đó, cho phép `PUT` và `Idempotency-Key`.
- Ba nguồn sau: không có `Access-Control-Allow-Origin` khớp nguồn gửi, và không bao giờ là `*`.

**Bằng chứng:** Header phản hồi.

**Dọn dẹp:** Không cần.

<a id="tc-infra-0404"></a>

#### TC-INFRA-04.04 · Biên giới hạn tốc độ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-001;SW-ENV-002;NFR-SEC-001;CON-MICRO-002 | Acceptance Criteria | SW-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Đọc [TT-28](README.md#tt-28). Mặc định `KONG_RATE_LIMIT_MINUTE=120`, `KONG_AUTH_RATE_LIMIT_MINUTE=20`. Bắt đầu ở giây đầu của một phút.

**Test_Data**

- 21 lần `POST /auth/login` với email không tồn tại. 121 lần `GET /packages`.

**Test_Steps**

1. Gửi 21 yêu cầu đăng nhập trong 30 giây.
2. Chờ sang phút mới, gửi 121 yêu cầu danh mục trong 30 giây.
3. Chờ sang phút mới, gửi thêm 1 yêu cầu.

**Expected_Result**

- Đăng nhập: 20 lần đầu không phải `429` của Kong, lần 21 là `429`.
- Danh mục: 120 lần đầu `200`, lần 121 là `429`.
- Sang phút mới: `200`.

**Bằng chứng:** Bảng mã HTTP, header `X-RateLimit-Remaining-Minute`.

**Dọn dẹp:** Chờ sang phút mới.

**Ghi chú:** Con số 120 và 20 lấy từ cấu hình, SRS chỉ yêu cầu có giới hạn ([V-54](../TEST-PLAN.md#v-54)).

<a id="tc-infra-0405"></a>

#### TC-INFRA-04.05 · Cấu hình Kong sai thì không khởi động

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-001;SW-ENV-002;NFR-SEC-001;CON-MICRO-002 | Acceptance Criteria | SW-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Bản Compose OOP-27.

**Test_Data**

- A: thiếu cả hai biến khóa công khai. B: khóa không phải PEM. C: `KONG_CORS_ORIGINS=*`. D: nguồn không có `http://`. E: `KONG_RATE_LIMIT_MINUTE=0`. F: `KONG_AUTH_RATE_LIMIT_MINUTE=abc`.

**Test_Steps**

1. Khởi động riêng Kong với từng biến thể, đọc log.

**Expected_Result**

- 6/6: container không đạt `healthy`, log có dòng `ERROR` nêu đúng biến sai.
- Log không in nội dung khóa.

**Bằng chứng:** Log từng biến thể.

**Dọn dẹp:** Trả `.env` về cũ, khởi động lại Kong.

<a id="tc-infra-0406"></a>

#### TC-INFRA-04.06 · Hồi quy: lỗi do Kong sinh ra

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-001;SW-ENV-002;NFR-SEC-001;CON-MICRO-002 | Acceptance Criteria | SW-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | HYBRID | Priority | P2 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Kong và 7 service báo khỏe.

**Test_Data**

- A: đường dẫn `/api/v1/khong-co`. B: `svc-commerce-ops` đã dừng.

**Test_Steps**

1. Gọi A. Dừng `svc-commerce-ops`, gọi một đường dẫn của nó.
2. Bật lại, gọi lại.

**Expected_Result**

- A trả `404`. B trả `502` hoặc `503` trong 6 giây, không treo.
- Sau khi bật lại: không còn `502`, `503`, không phải khởi động lại Kong.

**Bằng chứng:** Phản hồi HTTP, thời gian.

**Dọn dẹp:** [TT-19](README.md#tt-19).

**Ghi chú:** Hồ sơ cũ: `TC-OOP1-07`. Kong đặt thời gian chờ kết nối 5 giây.

<a id="tc-infra-05"></a>

### TC-INFRA-05: RabbitMQ

Yêu cầu: `SW-003`, `SW-ENV-004`, `NFR-REL-004`. Nguồn ca gốc: Mã do nhóm kiểm thử đặt, SRS không có.

<a id="tc-infra-0501"></a>

#### TC-INFRA-05.01 · Hồi quy: exchange, xác thực và độ bền

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-003;SW-ENV-004;NFR-REL-004 | Acceptance Criteria | SW-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY;SECURITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- RabbitMQ báo khỏe.

**Test_Data**

- Hàng đợi bền `qa.infra` nối vào `aquacare.events` với khóa `device.telemetry.ingested`. 10 tin bền.

**Test_Steps**

1. Đăng nhập bằng `guest`/`guest`.
2. Tạo hàng đợi, phát 10 tin, rồi `docker compose restart event-bus`.
3. Đếm tin trong hàng đợi.

**Expected_Result**

- `guest` bị từ chối.
- `aquacare.events` là kiểu `topic`, bền. Sau khởi động lại, hàng đợi còn đủ 10 tin.

**Bằng chứng:** Kết quả lệnh.

**Dọn dẹp:** Xóa hàng đợi `qa.infra`.

**Ghi chú:** Hồ sơ cũ: `TC-OOP1-08A` đến `TC-OOP1-08C`.

<a id="tc-infra-0502"></a>

#### TC-INFRA-05.02 · Bên nhận dừng thì tin chờ, không mất

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-003;SW-ENV-004;NFR-REL-004 | Acceptance Criteria | SW-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ đồng bộ | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `svc-identity` đã tạo hàng đợi kiểm toán của mình.

**Test_Data**

- 100 sự kiện `SensitiveActionPerformed` khác `eventId`.

**Test_Steps**

1. Dừng `svc-identity`, phát 100 sự kiện, bật lại.
2. Chờ hàng đợi rỗng, đếm dòng `audit_logs`.

**Expected_Result**

- `audit_logs` thêm đúng 100 dòng. DLQ rỗng.

**Bằng chứng:** Báo cáo test.

**Dọn dẹp:** Testcontainers tự xóa.

<a id="tc-infra-06"></a>

### TC-INFRA-06: Mosquitto: TLS và quyền theo MAC

Yêu cầu: `SW-ENV-004`, `COM-001`, `COM-002`, `NFR-SEC-001`, `CON-MICRO-003`. Nguồn ca gốc: Mã do nhóm kiểm thử đặt, SRS không có.

<a id="tc-infra-0601"></a>

#### TC-INFRA-06.01 · Hồi quy: chứng chỉ TLS của cổng 8883

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-ENV-004;COM-001;COM-002;NFR-SEC-001;CON-MICRO-003 | Acceptance Criteria | SW-ENV-004: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Broker `infra/` báo khỏe. Đã lấy `ca.crt` từ container.

**Test_Data**

- A: đúng CA, tên `localhost`. B: đúng CA, tên `khong-co.example`. C: không đưa CA. D: kết nối không TLS vào `8883`.

**Test_Steps**

1. Kết nối bằng `mosquitto_pub` với từng biến thể, đúng tài khoản. Biến thể B chạy trong container có `--add-host khong-co.example:<địa chỉ máy thử>` để tên này phân giải được.

**Expected_Result**

- A gửi được. B lỗi tên máy chủ. C lỗi chứng chỉ. D không kết nối được.

**Bằng chứng:** Kết quả lệnh.

**Dọn dẹp:** Không cần.

**Ghi chú:** Hồ sơ cũ: `TC-OOP1-09A`, `TC-OOP1-10`.

<a id="tc-infra-0602"></a>

#### TC-INFRA-06.02 · Bo mạch chỉ gửi và nhận đúng topic của mình

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-ENV-004;COM-001;COM-002;NFR-SEC-001;CON-MICRO-003 | Acceptance Criteria | SW-ENV-004: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Broker chính `infra/` đã có quyền theo MAC. Admin đã cấp tài khoản cho `MAC-A`, `MAC-B`.

**Test_Data**

- Với tài khoản `MAC-A`: gửi 4 topic của mình, gửi 4 topic của `MAC-B`, gửi `commands` của mình, nghe `commands` của mình, nghe `commands` của `MAC-B`, nghe `aquacare/nodes/#`.

**Test_Steps**

1. Thử từng ô bằng MQTT v5 để thấy mã lý do. Dùng một tài khoản giám sát để xem tin nào thật sự tới.

**Expected_Result**

- Được phép: gửi 4 topic của mình, nghe `commands` của mình.
- Mọi ô khác: không có tin nào tới nơi nhận.

**Bằng chứng:** Bảng kết quả, log broker.

**Dọn dẹp:** Không cần.

**Ghi chú:** Hồ sơ cũ trên broker `deploy/`: `TC-OOP6-03A` đến `TC-OOP6-03C`. Broker `infra/` chưa có ACL tới khi OOP-52 merge. [V-55](../TEST-PLAN.md#v-55) đã chốt ngày 02/01/2027: mỗi MAC một tài khoản, `infra/` và `deploy/` dùng chung một cấu hình Mosquitto.

<a id="tc-infra-0603"></a>

#### TC-INFRA-06.03 · Chỉ `svc-iot-device` gửi được lệnh xuống bo

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | Không có |
| Requirement_IDs | SW-ENV-004;COM-001;COM-002;NFR-SEC-001;CON-MICRO-003 | Acceptance Criteria | SW-ENV-004: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Quyền theo MAC đã bật ở broker chính. Mỗi thành phần có tài khoản riêng.

**Test_Data**

- Tài khoản của `svc-iot-device`, của `MAC-B`, và một tài khoản không có quyền.

**Test_Steps**

1. Từng tài khoản gửi 1 lệnh tới `aquacare/nodes/A1B2C3D4E5F6/commands`.
2. Rà cấu hình 6 service còn lại xem có biến kết nối MQTT không.

**Expected_Result**

- Chỉ lệnh của `svc-iot-device` tới bo giả lập.
- 6 service còn lại không có tài khoản MQTT.

**Bằng chứng:** Log broker, log bộ giả lập, kết quả rà.

**Dọn dẹp:** Không cần.

**Ghi chú:** [V-55](../TEST-PLAN.md#v-55) đã chốt ngày 02/01/2027: mỗi MAC một tài khoản do Admin cấp.

<a id="tc-infra-07"></a>

### TC-INFRA-07: Cấp tài khoản MQTT theo MAC

Yêu cầu: `NFR-SEC-001`, `SYS-INT-001`, `FR-POND-001`. Nguồn ca gốc: Mã do nhóm kiểm thử đặt, SRS không có.

<a id="tc-infra-0701"></a>

#### TC-INFRA-07.01 · Khách gắn MAC xong thì bo kết nối được, không sửa `.env`

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | Không có |
| Requirement_IDs | NFR-SEC-001;SYS-INT-001;FR-POND-001 | Acceptance Criteria | NFR-SEC-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL;SECURITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- OOP-52 đã có. `MAC-1` đã bàn giao cho `TK-A`, chưa gắn ao. Ghi mã băm của `.env` và giờ khởi động các container.
- Sau khi ghi, Admin cấp tài khoản MQTT cho `MAC-1`. Mật khẩu nạp vào bộ giả lập, thay cho bước nạp vào bo lúc xuất xưởng.

**Test_Data**

- `MAC-1`.

**Test_Steps**

1. `TK-A` tạo ao trên web, chỉ nhập `MAC-1`.
2. Chạy bộ giả lập với `MAC-1` và mật khẩu đã nạp.
3. So lại mã băm `.env` và giờ khởi động container.

**Expected_Result**

- Bộ giả lập kết nối được trong 60 giây sau khi gắn. Số đo hiện trên web.
- Web không hỏi và không hiện mật khẩu MQTT cho `TK-A`.
- `.env` không đổi, không container nào khởi động lại.

**Bằng chứng:** Log bộ giả lập, ảnh web, hai lần so.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** [V-55](../TEST-PLAN.md#v-55) đã chốt ngày 02/01/2027: Admin cấp tài khoản theo MAC, nạp vào bo lúc xuất xưởng, khách chỉ nhập MAC. Không ghi mật khẩu vào bằng chứng. Mốc 60 giây do bộ test đặt.

<a id="tc-infra-0702"></a>

#### TC-INFRA-07.02 · Gỡ MAC thì bo mất quyền

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | Không có |
| Requirement_IDs | NFR-SEC-001;SYS-INT-001;FR-POND-001 | Acceptance Criteria | NFR-SEC-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `MAC-1` đang gắn ao của `TK-A`, bộ giả lập đang gửi số đo.

**Test_Data**

- `TK-A` gỡ MAC trên web. Admin khóa tài khoản MQTT của `MAC-1`.

**Test_Steps**

1. `TK-A` gỡ MAC, để bộ giả lập chạy tiếp 2 phút.
2. Admin khóa tài khoản của `MAC-1` trong lúc bộ giả lập còn kết nối.
3. Khởi động lại bộ giả lập với mật khẩu cũ.

**Expected_Result**

- Bước 1: số đo sau khi gỡ không vào ao nào.
- Bước 2: phiên đang mở bị ngắt trong 10 giây.
- Bước 3: kết nối bằng mật khẩu cũ bị từ chối.

**Bằng chứng:** Log broker, kết quả đếm.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** [V-55](../TEST-PLAN.md#v-55) đã chốt ngày 02/01/2027: Admin cấp tài khoản MQTT cho từng MAC, khách chỉ nhập MAC để gắn bo vào ao. Khóa tài khoản và ngắt phiên theo yêu cầu của OOP-52. Mốc 10 giây do bộ test đặt.

<a id="tc-infra-0703"></a>

#### TC-INFRA-07.03 · Cấp 100 tài khoản liên tiếp không làm rớt kết nối đang có

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | Không có |
| Requirement_IDs | NFR-SEC-001;SYS-INT-001;FR-POND-001 | Acceptance Criteria | NFR-SEC-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `MAC-A` đang kết nối và gửi mỗi giây 1 bản tin.

**Test_Data**

- 100 MAC thử `02:00:00:00:01:00` đến `02:00:00:00:01:63`.

**Test_Steps**

1. Dùng quyền Admin gọi API của OOP-52, cấp 100 tài khoản liên tiếp.
2. Đếm bản tin của `MAC-A` trong lúc cấp.

**Expected_Result**

- `MAC-A` không mất bản tin nào, bộ giả lập không phải kết nối lại.
- 100/100 tài khoản dùng được.

**Bằng chứng:** Log broker, log bộ giả lập.

**Dọn dẹp:** Admin khóa 100 tài khoản thử.

**Ghi chú:** [V-55](../TEST-PLAN.md#v-55) đã chốt ngày 02/01/2027: Admin cấp tài khoản MQTT riêng cho từng MAC.

<a id="tc-infra-08"></a>

### TC-INFRA-08: Bộ giả lập bo mạch

Yêu cầu: `SYS-INT-001`, `COM-001`, `COM-002`, `COM-003`. Nguồn ca gốc: Mã do nhóm kiểm thử đặt, SRS không có.

<a id="tc-infra-0801"></a>

#### TC-INFRA-08.01 · Hồi quy: bản tin đúng hợp đồng và đếm đúng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SYS-INT-001;COM-001;COM-002;COM-003 | Acceptance Criteria | SYS-INT-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Broker đang chạy.

**Test_Data**

- `--count 100 --interval 0.1`.

**Test_Steps**

1. Nghe `aquacare/nodes/A1B2C3D4E5F6/telemetry`, chạy bộ giả lập.
2. Kiểm từng bản tin theo `MqttTelemetry` trong `contracts/asyncapi.yaml`.

**Expected_Result**

- 100/100 bản tin đúng schema, `seq` tăng dần không trùng.
- Bộ giả lập thoát mã `0`.

**Bằng chứng:** Tệp bản tin, kết quả kiểm.

**Dọn dẹp:** Không cần.

**Ghi chú:** Hồ sơ cũ: `TC-OOP6-04A`, `TC-OOP6-07A`. Mọi ca khác dựa vào bộ giả lập nên ca này chạy trước.

<a id="tc-infra-0802"></a>

#### TC-INFRA-08.02 · Bộ giả lập nhận lệnh và trả ACK

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SYS-INT-001;COM-001;COM-002;COM-003 | Acceptance Criteria | SYS-INT-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- OOP-36 đã có. Bộ giả lập chạy với `MAC-A`.

**Test_Data**

- 1 lệnh rơ-le hợp lệ, gửi lại đúng lệnh đó, 1 lệnh sai schema, 1 lệnh cho MAC khác.

**Test_Steps**

1. Gửi 4 lệnh theo thứ tự ([TT-18](README.md#tt-18)), nghe topic `ack`.

**Expected_Result**

- Lệnh đầu: 1 ACK đúng `commandId`, đúng schema `MqttAck`.
- Gửi lại: ACK cùng `commandId`, trạng thái rơ-le giả không đổi thêm lần nữa.
- Lệnh sai schema: không làm bộ giả lập dừng. Lệnh của MAC khác: không có ACK.

**Bằng chứng:** Bản tin hai chiều.

**Dọn dẹp:** Không cần.

<a id="tc-infra-0803"></a>

#### TC-INFRA-08.03 · Bộ giả lập gửi bù sau khi mất mạng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | SYS-INT-001;COM-001;COM-002;COM-003 | Acceptance Criteria | SYS-INT-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- OOP-36 đã có.

**Test_Data**

- Chu kỳ 1 giây, giả mất mạng 60 giây.

**Test_Steps**

1. Chạy bộ giả lập với `--drop 60 --drop-after 30`, bật chế độ gửi bù.
2. Nghe topic `offline-sync`.

**Expected_Result**

- Các lô nhận được chứa đủ mẫu của 60 giây mất mạng, giữ `recordedAt` gốc, đúng schema `MqttOfflineBatch`.
- Không mẫu nào vừa có ở `telemetry` vừa có ở `offline-sync`.

**Bằng chứng:** Tệp bản tin, kết quả đếm.

**Dọn dẹp:** Không cần.

<a id="tc-infra-09"></a>

### TC-INFRA-09: CI và quy trình của repo test

Yêu cầu: `NFR-MAINT-002`, `CON-METH-001`. Nguồn ca gốc: Mã do nhóm kiểm thử đặt, SRS không có.

<a id="tc-infra-0901"></a>

#### TC-INFRA-09.01 · Hồi quy: hợp đồng sai thì CI chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | NFR-MAINT-002;CON-METH-001 | Acceptance Criteria | NFR-MAINT-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | MAINTAINABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Có Node.js và hai công cụ kiểm hợp đồng, đúng phiên bản ghi trong `build.yml` của OOSD.

**Test_Data**

- Bản hợp lệ, và hai bản chép có lỗi: `openapi.yaml` thiếu `paths`, `asyncapi.yaml` có `$ref` hỏng.

**Test_Steps**

1. Chạy `redocly lint` và `asyncapi validate` trên từng bản.

**Expected_Result**

- Bản hợp lệ: thoát mã `0`. Hai bản lỗi: thoát mã khác 0, nêu vị trí lỗi.

**Bằng chứng:** Log lệnh.

**Dọn dẹp:** Xóa bản chép.

**Ghi chú:** Hồ sơ cũ: `TC-OOP2-04A`, `TC-OOP2-04B`. Không mở PR lỗi vào repo OOSD chỉ để thử lại.

<a id="tc-infra-0902"></a>

#### TC-INFRA-09.02 · PR sửa tệp ngoài thư mục test bị chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | NFR-MAINT-002;CON-METH-001 | Acceptance Criteria | NFR-MAINT-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | MAINTAINABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Có quyền tạo nhánh thử ở bản fork của nhóm, không dùng repo chính.

**Test_Data**

- A: chỉ sửa `docs/testing/`. B: sửa `services/`. C: sửa `docs/testing/` và `docs/SRS.md`. D: thêm tệp ở `tests/` rồi nhắm thẳng vào `main` từ nhánh không phải `sprint-N`.

**Test_Steps**

1. Mở 4 PR thử trong fork, xem kết quả *Only test files*.

**Expected_Result**

- A đạt. B, C, D không đạt, log nêu tệp hoặc lý do.

**Bằng chứng:** Liên kết 4 lượt chạy.

**Dọn dẹp:** Đóng 4 PR, xóa nhánh.

<a id="tc-infra-0903"></a>

#### TC-INFRA-09.03 · Bot đồng bộ không đụng tệp test

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | NFR-MAINT-002;CON-METH-001 | Acceptance Criteria | NFR-MAINT-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | MAINTAINABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Hai thư mục tạm trên máy: bản sao repo này và bản sao repo OOSD.

**Test_Data**

- Tệp chỉ có ở repo test: `docs/testing/`, `tests/`, một tệp trong `src/test/`, `README-TEST.md`, `.github/`.

**Test_Steps**

1. Tính mã băm các tệp trên.
2. Chạy đúng lệnh `rsync` trong `sync-from-oosd.yml` giữa hai thư mục tạm.
3. Tính lại mã băm, so `services/` với bản OOSD.

**Expected_Result**

- Mã băm các tệp test không đổi, không tệp nào mất.
- Phần còn lại giống bản OOSD, gồm cả tệp đã bị xóa ở OOSD.

**Bằng chứng:** Hai danh sách mã băm, kết quả so.

**Dọn dẹp:** Xóa hai thư mục tạm.

<a id="tc-infra-0904"></a>

#### TC-INFRA-09.04 · Script kiểm tra bộ test case báo đúng lỗi

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | NFR-MAINT-002;CON-METH-001 | Acceptance Criteria | NFR-MAINT-002: Quy tắc |
| Test_Level | UNIT | Test_Type | MAINTAINABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Sẵn sàng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Python 3.11 trở lên. Bản chép tạm của cả repo, vì hồ sơ có liên kết tới `services/`, `tools/` và `contracts/`.

**Test_Data**

- 6 bản hỏng, mỗi bản một lỗi: mã ca trùng, thiếu `Expected_Result`, `Priority` = `P9`, bỏ hết ca của một mã SRS, liên kết tới tệp không có, một mã vấn đề không có trong kế hoạch.

**Test_Steps**

1. Chạy `python3 tests/tools/check_test_cases.py` trên bản gốc.
2. Chạy `python3 tests/tools/check_test_cases.py --root <thư mục tạm>` với từng bản hỏng.

**Expected_Result**

- Bản gốc: thoát mã `0`.
- 6/6 bản hỏng: thoát mã khác 0, thông báo nêu đúng tệp và mã.

**Bằng chứng:** Log 7 lượt chạy.

**Dọn dẹp:** Xóa thư mục tạm.

<a id="tc-infra-10"></a>

### TC-INFRA-10: VPS, tên miền và luồng camera

Yêu cầu: `NFR-SEC-003`, `NFR-REL-001`, `SW-ENV-005`, `SW-007`, `SYS-INT-003`. Nguồn ca gốc: Mã do nhóm kiểm thử đặt, SRS không có.

<a id="tc-infra-1001"></a>

#### TC-INFRA-10.01 · Triển khai lên VPS theo hướng dẫn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | NFR-SEC-003;NFR-REL-001;SW-ENV-005;SW-007;SYS-INT-003 | Acceptance Criteria | NFR-SEC-003: Quy tắc |
| Test_Level | ACCEPTANCE | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 3 | Environment | STAGING (MT-5) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Danh sách kiểm tra |

**Preconditions**

- OOP-51 đã có tài liệu triển khai. Người chạy không phải người viết tài liệu. VPS không có người dùng.

**Test_Data**

- Bản mã đã gắn thẻ của sprint.

**Test_Steps**

1. Làm đúng tài liệu, ghi mọi chỗ phải hỏi hoặc phải đoán.
2. Mở `https://<tên miền>`, đăng nhập, xem ao.
3. Khởi động lại máy chủ, chờ 5 phút, mở lại.

**Expected_Result**

- Không có bước nào phải đoán. Đăng nhập và xem ao được.
- Sau khi khởi động lại máy, mọi container tự lên và `healthy`.

**Bằng chứng:** Ghi chú từng bước, ảnh trang web, `docker compose ps`.

**Dọn dẹp:** Không cần.

<a id="tc-infra-1002"></a>

#### TC-INFRA-10.02 · Cổng mở trên VPS đúng danh sách

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | Không có |
| Requirement_IDs | NFR-SEC-003;NFR-REL-001;SW-ENV-005;SW-007;SYS-INT-003 | Acceptance Criteria | NFR-SEC-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 3 | Environment | STAGING (MT-5) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Danh sách kiểm tra |

**Preconditions**

- Quyền đăng nhập VPS. Không có người dùng.

**Test_Data**

- Danh sách cổng cho phép: `443` hoặc `8443`, `8883`, SSH, `80` nếu chỉ dùng để chuyển hướng, và các cổng MediaMTX cần để nhận và phát video, lấy từ tệp Compose của VPS.

**Test_Steps**

1. Trên VPS chạy `ss -tlnp` và xem luật tường lửa.
2. Từ máy ngoài, thử kết nối riêng từng cổng `5432`, `5672`, `15672`, `1883`, `8000`, `8081` bằng `nc -vz -w 3`.

**Expected_Result**

- Cổng nghe trên địa chỉ công khai chỉ nằm trong danh sách.
- 6 cổng thử đều không kết nối được.

**Bằng chứng:** Kết quả lệnh, che địa chỉ IP.

**Dọn dẹp:** Không cần.

**Ghi chú:** Chỉ thử 6 kết nối lẻ, không quét dải cổng trên VPS. [V-23](../TEST-PLAN.md#v-23) đã chốt ngày 02/01/2027: trạm chuyển tiếp video dùng MediaMTX.

<a id="tc-infra-1003"></a>

#### TC-INFRA-10.03 · Chứng chỉ tự gia hạn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | NFR-SEC-003;NFR-REL-001;SW-ENV-005;SW-007;SYS-INT-003 | Acceptance Criteria | NFR-SEC-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 4 | Environment | STAGING (MT-5) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Công cụ cấp chứng chỉ đã cài.

**Test_Data**

- Lệnh gia hạn ở chế độ chạy thử của công cụ.

**Test_Steps**

1. Chạy thử gia hạn. Xem lịch chạy tự động.
2. Kiểm cả chứng chỉ của web và của MQTT `8883`.

**Expected_Result**

- Chạy thử thành công. Có lịch tự động.
- Có cảnh báo khi còn dưới 14 ngày mà chưa gia hạn được.

**Bằng chứng:** Log chạy thử, ngày hết hạn hai chứng chỉ.

**Dọn dẹp:** Không cần.

**Ghi chú:** Mức 14 ngày do bộ test đặt.

<a id="tc-infra-1004"></a>

#### TC-INFRA-10.04 · Luồng camera từ trại lên VPS qua trạm chuyển tiếp

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | Không có |
| Requirement_IDs | NFR-SEC-003;NFR-REL-001;SW-ENV-005;SW-007;SYS-INT-003 | Acceptance Criteria | NFR-SEC-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL;RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Camera và máy chuyển tiếp đặt xa mép nước, dây nguồn treo cao, không cắm điện khi tay ướt. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- OOP-54 đã có. Camera Tapo C222 và máy chuyển tiếp cùng mạng LAN ở trại thử. Trạm chuyển tiếp chạy MediaMTX.

**Test_Data**

- Ngắt mạng Internet của trại thử 60 giây.

**Test_Steps**

1. Mở luồng trên web qua tên miền, xem 5 phút.
2. Ngắt Internet 60 giây, nối lại.
3. Thử mở luồng bằng phiên của `TK-B` và khi không đăng nhập.

**Expected_Result**

- Có hình trong 5 phút, không đứng quá 5 giây liền.
- Sau khi nối lại, hình tự có lại trong 60 giây, không phải thao tác ở trại.
- `TK-B` và người chưa đăng nhập không xem được.
- Không phải mở cổng vào mạng của trại. Mật khẩu camera không xuất hiện ở trình duyệt.

**Bằng chứng:** Video màn hình, log MediaMTX, tab Network.

**Dọn dẹp:** Tắt luồng xem.

**Ghi chú:** [V-23](../TEST-PLAN.md#v-23) đã chốt ngày 02/01/2027: trạm chuyển tiếp dùng MediaMTX. Các mốc 5 giây và 60 giây do bộ test đặt.

<a id="tc-infra-11"></a>

### TC-INFRA-11: Liên kết UART giữa STM32 và ESP32

Yêu cầu: `HW-006`, `FR-MON-001`, `FR-DEV-004`. Nguồn ca gốc: Mã do nhóm kiểm thử đặt, SRS không có.

<a id="tc-infra-1101"></a>

#### TC-INFRA-11.01 · Bộ giải mã khung bỏ mọi khung hỏng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | Không có |
| Requirement_IDs | HW-006;FR-MON-001;FR-DEV-004 | Acceptance Criteria | HW-006: Quy tắc |
| Test_Level | UNIT | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Hàm mã hóa và giải mã khung của OOP-39 biên dịch được trên máy tính, không cần bo.
- Khung tin theo [V-57](../TEST-PLAN.md#v-57): `<json>*<4 ký tự hex CRC>` kết thúc bằng `\n`, CRC-16/CCITT-FALSE, mỗi dòng tối đa 2048 byte.

**Test_Data**

- 1 khung số đo và 1 khung lệnh rơ-le đúng.
- Bản hỏng của mỗi khung: đổi lần lượt từng bit, cắt cụt ở từng byte, chèn 1 byte `0x00` ở giữa, dòng dài hơn 2048 byte.

**Test_Steps**

1. Giải mã khung đúng.
2. Giải mã từng bản hỏng.
3. Giải mã chuỗi gồm 10 byte rác, 1 khung hỏng, rồi 1 khung đúng.

**Expected_Result**

- Khung đúng: các trường ra bằng các trường vào.
- 100% bản đổi 1 bit, bản cắt cụt, bản chèn byte và bản quá dài bị bỏ. Không bản nào sinh ra lệnh hay số đo.
- Chuỗi có rác: nhận đúng 1 khung, là khung cuối.

**Bằng chứng:** Báo cáo test: số bản hỏng đã thử và số bản lọt, phải bằng 0.

**Dọn dẹp:** Không cần.

**Ghi chú:** SRS chỉ yêu cầu có mã kiểm lỗi ([SRS:402](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L402)). ESP32 hiện còn nhận dòng JSON không có CRC để tiện chạy thử ([uart_bridge.cpp:65](https://github.com/ngnsusinn/aquacare-oosd/blob/7b1d2d4/firmware/esp32-iot/uart_bridge.cpp#L65)), nên bản mất hoặc hỏng phần CRC sẽ lọt. OOP-39 phải tắt chế độ này thì ca mới đạt. Giá trị CRC mong đợi phải tính bằng công cụ khác với mã đang kiểm.

<a id="tc-infra-1102"></a>

#### TC-INFRA-11.02 · Lệnh rơ-le bị nhiễu trên UART không đóng rơ-le

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | Không có |
| Requirement_IDs | HW-006;FR-MON-001;FR-DEV-004 | Acceptance Criteria | HW-006: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 5 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Chỉ dùng tải giả. Không cắm cổng USB của bo cùng lúc với adapter 1. Bộ chuyển phải là loại 3,3 V, loại 5 V có thể làm hỏng chân. Rơ-le đóng ngoài ý muốn thì rút adapter 2 ngay và ghi lỗi mức S1. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- STM32 đã có phần đóng rơ-le và khóa an toàn. `TAI-GIA`, `DO-XUNG` đã nối.
- Đã rút cả hai adapter, tháo ESP32 khỏi đế J22. Bộ chuyển USB-UART mức 3,3 V nối TX vào `J22.10`, RX vào `J22.11`, GND chung. Khung lệnh theo [V-57](../TEST-PLAN.md#v-57).

**Test_Data**

- 1 lệnh bật bơm đúng khung. 100 bản của lệnh đó, mỗi bản đổi 1 byte ở vị trí khác nhau hoặc cắt cụt.

**Test_Steps**

1. Cắm adapter 1, rồi adapter 2.
2. Gửi 100 bản hỏng, cách nhau 200 ms. Đọc `DO-XUNG` và phản hồi trên RX.
3. Gửi 1 lệnh đúng.
4. Rút cả hai adapter, lắp lại ESP32.

**Expected_Result**

- Sau 100 bản hỏng: cả ba chân rơ-le không đổi mức, 0 xung.
- Bản hỏng nào cũng không được xác nhận là đã nhận.
- Lệnh đúng: rơ-le bơm đóng đúng một lần.

**Bằng chứng:** Bản ghi `DO-XUNG`, tệp byte đã gửi và nhận.

**Dọn dẹp:** Tắt bơm bằng lệnh đúng, tắt nguồn, lắp lại ESP32, [TT-13](README.md#tt-13).

**Ghi chú:** Chân cắm lấy từ `hardware/pinout.md`. Số bản và khoảng cách do bộ test đặt.

<a id="tc-infra-1103"></a>

#### TC-INFRA-11.03 · Rút dây UART thì không gửi số cũ như số đo mới

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | HW-006;FR-MON-001;FR-DEV-004 | Acceptance Criteria | HW-006: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 3 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Chỉ cấp adapter 1. Chỉ rút dây tín hiệu 3,3 V, không chạm dây 5 V. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật chạy bằng adapter 1, adapter 2 đã rút, đang gửi 4 kênh, chu kỳ 5 giây. Đầu dò trong cốc nước thử.
- Ghi gói MQTT của `MAC-A` ra tệp.

**Test_Data**

- Dây nối `J21.6` với R16, tháo được khi đang chạy.

**Test_Steps**

1. Rút dây. Ghi giờ. Chờ 2 phút.
2. Cắm lại dây. Chờ 2 phút.
3. Lặp 5 lần.

**Expected_Result**

- Khi dây rút, sau 1 chu kỳ mẫu: không gói telemetry nào có số trong `readings`. Nếu bo vẫn gửi gói thì kênh lỗi nằm trong `faults`.
- Heartbeat vẫn gửi đều, bo không khởi động lại (`uptimeSec` tăng liên tục).
- Cắm lại: có số đo mới trong 10 giây, 5/5 lần.

**Bằng chứng:** Tệp gói MQTT, giờ rút và cắm.

**Dọn dẹp:** Tắt nguồn, kiểm dây đã cắm chắc.

**Ghi chú:** Mốc 10 giây do bộ test đặt. Tên trường theo [asyncapi:490](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L490).

<a id="tc-infra-12"></a>

### TC-INFRA-12: Cài WiFi cho bo mạch

Yêu cầu: `FR-DEV-002`, `NFR-SEC-001`, `NFR-USA-001`. Nguồn ca gốc: Mã do nhóm kiểm thử đặt, SRS không có.

<a id="tc-infra-1201"></a>

#### TC-INFRA-12.01 · Người ngoài nhóm đưa bo lên Online chỉ bằng nhãn và điện thoại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | FR-DEV-002;NFR-SEC-001;NFR-USA-001 | Acceptance Criteria | FR-DEV-002: Quy tắc |
| Test_Level | ACCEPTANCE | Test_Type | USABILITY;FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 5 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Kiểm thử khả dụng |

> **Cảnh báo an toàn.** Người thử không đụng dây tải. Adapter 2 đã rút và cất riêng. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- OOP-53, OOP-56 đã có. Bo thật đã cài phần xuất xưởng, chưa cài WiFi, có dán nhãn. Chỉ cấp adapter 1.
- Người thử không thuộc nhóm, có tài khoản khách và một điện thoại.

**Test_Data**

- Mạng WiFi 2,4 GHz của nơi thử. Nhãn trên bo có MAC, tên và mật khẩu WiFi của bo, hai mã QR.

**Test_Steps**

1. Đưa bo và nhãn cho người thử, không hướng dẫn thêm. Bấm giờ.
2. Người thử cài WiFi, kích hoạt thiết bị, mở trang ao.
3. Đổi bo sang điểm phát 4G của điện thoại khác, chỉ dùng trang cài WiFi.

**Expected_Result**

- Trang ao hiện `Online` và có số đo, người thử không hỏi và không phải nhập địa chỉ máy chủ.
- Sau khi đổi mạng, bo `Online` lại. Người thử chỉ nhập tên và mật khẩu WiFi mới.

**Bằng chứng:** Video, thời gian từng bước, số lần người thử dừng lại. Che mật khẩu WiFi.

**Dọn dẹp:** Đặt lại WiFi của bo, gỡ MAC khỏi ao thử.

**Ghi chú:** SRS chưa có yêu cầu cho bước cài WiFi ([V-58](../TEST-PLAN.md#v-58)). Kết quả mong đợi lấy từ D-07 và tiêu chí của OOP-53. Không đặt mốc thời gian vì chưa có nguồn, chỉ ghi lại.

<a id="tc-infra-1202"></a>

#### TC-INFRA-12.02 · Nhập sai mật khẩu WiFi và WiFi không có Internet

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | FR-DEV-002;NFR-SEC-001;NFR-USA-001 | Acceptance Criteria | FR-DEV-002: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Chỉ cấp adapter 1. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật đã cài phần xuất xưởng, chỉ cấp adapter 1. Có bộ phát WiFi rút được dây Internet.

**Test_Data**

- Mật khẩu sai 1 ký tự. Mạng đúng mật khẩu nhưng đã rút dây Internet.

**Test_Steps**

1. Nhập mật khẩu sai, chờ bo thử kết nối. Xem đèn báo và trang cài WiFi.
2. Nhập lại đúng mật khẩu, lúc này mạng không có Internet. Xem đèn báo 2 phút.
3. Cắm lại dây Internet, không chạm vào bo.

**Expected_Result**

- Bước 1: đèn báo lỗi, trang cài WiFi mở lại được, không phải nạp lại firmware.
- Bước 2: đèn ở trạng thái đang kết nối hoặc lỗi, không báo đã kết nối. Web vẫn `Offline`.
- Bước 3: bo tự lên `Online`.

**Bằng chứng:** Video đèn báo, nhật ký UART, ảnh web.

**Dọn dẹp:** Đặt lại WiFi của bo.

**Ghi chú:** Ý nghĩa từng màu đèn lấy theo tài liệu của OOP-53 khi có.

<a id="tc-infra-1203"></a>

#### TC-INFRA-12.03 · Đặt lại WiFi vẫn giữ tài khoản MQTT

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | FR-DEV-002;NFR-SEC-001;NFR-USA-001 | Acceptance Criteria | FR-DEV-002: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Chuyển trạng thái |

> **Cảnh báo an toàn.** Chỉ cấp adapter 1. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật đang `Online`, gắn với `AO-A`. Chỉ cấp adapter 1.

**Test_Data**

- Thao tác đặt lại WiFi theo tài liệu của OOP-53.

**Test_Steps**

1. Đặt lại WiFi. Chờ đèn báo chờ cài.
2. Cài lại đúng WiFi cũ qua trang của khách.

**Expected_Result**

- Sau khi đặt lại: bo không vào WiFi cũ nữa.
- Sau khi cài lại: bo `Online` trong 2 phút, cùng MAC, cùng ao. Không ai phải nhập tài khoản MQTT.

**Bằng chứng:** Video, nhật ký UART đã che mật khẩu, log Mosquitto có dòng kết nối của MAC.

**Dọn dẹp:** Không cần.

**Ghi chú:** Mốc 2 phút do bộ test đặt.

<a id="tc-infra-1204"></a>

#### TC-INFRA-12.04 · Trang cài WiFi của khách không lộ và không sửa được thông số MQTT

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | FR-DEV-002;NFR-SEC-001;NFR-USA-001 | Acceptance Criteria | FR-DEV-002: Quy tắc |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Chỉ cấp adapter 1. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật đã cài phần xuất xưởng, đang chờ cài WiFi. Laptop vào WiFi của bo.

**Test_Data**

- Mật khẩu MQTT của bo, chỉ người chạy ca biết, dùng để tìm trong phản hồi.

**Test_Steps**

1. Lưu toàn bộ mã nguồn trang và mọi phản hồi mạng khi mở trang và khi bấm lưu (DevTools).
2. Tìm địa chỉ broker, tên đăng nhập và mật khẩu MQTT trong phần đã lưu.
3. Gửi lại yêu cầu lưu WiFi, thêm trường đổi địa chỉ broker và mật khẩu MQTT.
4. Mở thử trang cài đặt xuất xưởng qua WiFi.
5. Để bo kết nối lại bình thường.

**Expected_Result**

- Không phản hồi nào có mật khẩu MQTT hoặc mật khẩu WiFi đang lưu.
- Trường thêm vào không có tác dụng: bo vẫn kết nối đúng broker cũ.
- Trang xuất xưởng không mở được khi bo đã cài.

**Bằng chứng:** Tệp phản hồi đã che mật khẩu, log Mosquitto.

**Dọn dẹp:** Đặt lại WiFi của bo. Xóa tệp có mật khẩu.

<a id="tc-infra-1205"></a>

#### TC-INFRA-12.05 · Broker có chứng chỉ sai tên miền thì bo không kết nối

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | Không có |
| Requirement_IDs | FR-DEV-002;NFR-SEC-001;NFR-USA-001 | Acceptance Criteria | FR-DEV-002: Quy tắc |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Phân vùng tương đương |

> **Cảnh báo an toàn.** Chỉ cấp adapter 1. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Có Mosquitto thử trong mạng riêng của nhóm. DNS của mạng thử trỏ tên miền broker về máy thử. Chỉ cấp adapter 1.

**Test_Data**

- Ba chứng chỉ: đúng CA nhưng sai tên miền, tự ký đúng tên miền, đúng CA và đúng tên miền nhưng hết hạn.

**Test_Steps**

1. Lần lượt chạy broker thử với từng chứng chỉ, khởi động lại bo, chờ 2 phút.
2. Trả DNS về bình thường.

**Expected_Result**

- 3/3 chứng chỉ sai: broker thử không nhận được tên đăng nhập hay bản tin nào.
- Trả DNS về: bo `Online` lại, không phải cài lại.

**Bằng chứng:** Log broker thử, nhật ký UART.

**Dọn dẹp:** Tắt broker thử, xóa cấu hình DNS thử.

**Ghi chú:** Chỉ đổi DNS trong mạng thử của nhóm, không đụng bản ghi DNS thật.
