# Test case nhóm OPS: kho, giao lắp, bảo trì và chăm sóc khách hàng

| Mục | Giá trị |
|---|---|
| Phiên bản tài liệu | 0.2 (bản nháp chờ duyệt) |
| Yêu cầu phủ | `FR-OPS-001` đến `FR-OPS-004`; phần liên quan của `NFR-SEC-002`, `NFR-SEC-004`, `UI-010` đến `UI-012` |
| Số ca | 31 ca con, thuộc 6 mã `TC-OPS-*` (P1: 23, P2: 6, P3: 2) |
| Mốc tham chiếu | SRS v1.6, openapi 0.2.1, asyncapi 0.2.0. Xem [README.md](README.md#1-cách-đọc) |
| Trạng thái chạy | Chưa ca nào được chạy. File này chỉ mô tả ca, không ghi kết quả |

Đọc [README.md](README.md) trước: cách đọc ca, môi trường, dữ liệu và thủ tục `TT-xx` dùng chung nằm ở đó. Vấn đề `V-xx` nằm ở [TEST-PLAN.md](../TEST-PLAN.md#16-vấn-đề-cần-chốt).

## 1. Phạm vi và dữ liệu riêng của nhóm

Nhóm này chưa có mã và chưa có task Jira, trừ phần cấp thiết bị (OOP-55, OOP-56).

**Hợp đồng còn thiếu.** Hiện chỉ có `POST /warehouse/orders/{orderId}/scan` và `POST /tickets`. Các thao tác hoàn tất đóng gói, nhiệm vụ giao lắp, ghi biên bản, nhận phiếu, trả lời, chuyển tuyến chưa có endpoint ([V-48](../TEST-PLAN.md#v-48)). Vì vậy các ca này thao tác trên web và đối chiếu bảng CSDL theo ERD ([SRS:1896](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1896)). Khi có endpoint thì bổ sung bước gọi API.

**Dữ liệu riêng**

| Mã | Giá trị |
|---|---|
| `DON-1` | Đơn `APPROVED` của `TK-A`: 2 × `GOI-A`, địa chỉ `DC-THU` |
| `DON-2` | Đơn `APPROVED` của `TK-B`: 1 × `GOI-A` |
| `NV-1` | Nhiệm vụ giao lắp của `DON-1`, giao cho `TK-DEL` |
| `PH-1` | Phiếu bảo hành của `TK-A` cho `SN-01`, giao cho `TK-MNT` |
| `PH-HT` | Phiếu hỗ trợ `SUPPORT` của `TK-A`, chưa ai nhận |

`TK-DEL2`, `TK-MNT2`, `TK-SUP2` là tài khoản thứ hai cùng vai trò, tạo theo [TT-15](README.md#tt-15).

## 2. Danh mục ca

| Ca gốc | Yêu cầu | Nội dung | Số ca con | P1 | P2 | P3 |
|---|---|---|---:|---:|---:|---:|
| [TC-OPS-01](#tc-ops-01) | `FR-OPS-001` | Quét đúng và hoàn tất đóng gói | 6 | 4 | 2 | 0 |
| [TC-OPS-02](#tc-ops-02) | `FR-OPS-001` | Quét sai hoặc mã đã xuất bị báo đỏ | 5 | 5 | 0 | 0 |
| [TC-OPS-03](#tc-ops-03) | `FR-OPS-002` | Giao lắp tại ao và bắt đầu bảo hành | 7 | 5 | 2 | 0 |
| [TC-OPS-04](#tc-ops-04) | `FR-OPS-003` | Ghi biên bản sửa chữa và thay bo mạch | 4 | 3 | 1 | 0 |
| [TC-OPS-05](#tc-ops-05) | `FR-OPS-003` | Không đóng được phiếu thiếu chẩn đoán | 3 | 2 | 0 | 1 |
| [TC-OPS-06](#tc-ops-06) | `FR-OPS-004` | Nhân viên hỗ trợ nhận, trả lời và chuyển tuyến | 6 | 4 | 1 | 1 |
| **Tổng** | | | **31** | **23** | **6** | **2** |

| Mã | Tên | Mức | Cách chạy | Ưu tiên | Sprint | Mức sẵn sàng |
|---|---|---|---|---|---|---|
| [TC-OPS-01.01](#tc-ops-0101) | Quét đúng serial của đơn | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-OPS-01.02](#tc-ops-0102) | Quét bằng địa chỉ MAC thay cho serial | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-OPS-01.03](#tc-ops-0103) | Chưa quét đủ thì không chốt được đóng gói | SYSTEM | MANUAL | P1 | 5 | Chờ tính năng |
| [TC-OPS-01.04](#tc-ops-0104) | Đóng gói xong thì gắn serial vào đơn và đổi trạng thái kho | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-OPS-01.05](#tc-ops-0105) | Quyền quét kho | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-OPS-01.06](#tc-ops-0106) | Quét bằng súng quét và bằng camera | SYSTEM | MANUAL | P2 | 5 | Chờ tính năng;Chờ thiết bị |
| [TC-OPS-02.01](#tc-ops-0201) | Bảng quyết định các mã quét không hợp lệ | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-OPS-02.02](#tc-ops-0202) | Màn hình kho báo đỏ và có âm báo | SYSTEM | MANUAL | P1 | 5 | Chờ tính năng |
| [TC-OPS-02.03](#tc-ops-0203) | Quét trùng cùng một mã trong một đơn | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-OPS-02.04](#tc-ops-0204) | Hai nhân viên quét cùng một mã cho hai đơn | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-OPS-02.05](#tc-ops-0205) | Không quét được cho đơn chưa duyệt hoặc đã đóng gói | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-OPS-03.01](#tc-ops-0301) | Kỹ thuật viên xem nhiệm vụ trên điện thoại | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng |
| [TC-OPS-03.02](#tc-ops-0302) | Đi trọn quy trình giao lắp | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-OPS-03.03](#tc-ops-0303) | Chưa đủ checklist thì không bàn giao được | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-OPS-03.04](#tc-ops-0304) | Bàn giao xong mới bắt đầu tính bảo hành | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-OPS-03.05](#tc-ops-0305) | Tạm hoãn phải có lý do | SYSTEM | MANUAL | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-OPS-03.06](#tc-ops-0306) | Không làm được nhiệm vụ của người khác | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-OPS-03.07](#tc-ops-0307) | Mất mạng tại trại khi đang tích checklist | SYSTEM | MANUAL | P2 | 6 | Chờ tính năng |
| [TC-OPS-04.01](#tc-ops-0401) | Kỹ thuật viên xem phiếu kèm lịch sử thiết bị | SYSTEM | MANUAL | P2 | 6 | Chờ tính năng |
| [TC-OPS-04.02](#tc-ops-0402) | Ghi nhật ký sửa chữa rồi đóng phiếu | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-OPS-04.03](#tc-ops-0403) | Thay bo mạch không làm mất lịch sử nước của ao | INTEGRATION | HYBRID | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-OPS-04.04](#tc-ops-0404) | Kỹ thuật viên khác không sửa được phiếu | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-OPS-05.01](#tc-ops-0501) | Bảng quyết định trường bắt buộc khi đóng phiếu | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng |
| [TC-OPS-05.02](#tc-ops-0502) | Gọi thẳng API đóng phiếu, bỏ qua form | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-OPS-05.03](#tc-ops-0503) | Phiếu đã đóng không ghi thêm được | SYSTEM | MANUAL | P3 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-OPS-06.01](#tc-ops-0601) | Nhận phiếu và trả lời khách | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-OPS-06.02](#tc-ops-0602) | Hai nhân viên cùng nhận một phiếu | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-OPS-06.03](#tc-ops-0603) | Tra cứu đơn hàng và bảo hành của khách đang hỏi | SYSTEM | MANUAL | P2 | 6 | Chờ tính năng |
| [TC-OPS-06.04](#tc-ops-0604) | Chuyển tuyến sang bảo trì | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-OPS-06.05](#tc-ops-0605) | Quyền của nhân viên hỗ trợ | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng |
| [TC-OPS-06.06](#tc-ops-0606) | Đo thời gian xử lý phiếu | SYSTEM | MANUAL | P3 | 6 | Chờ tính năng;Chờ chốt yêu cầu |

## 3. Test case

<a id="tc-ops-01"></a>

### TC-OPS-01: Quét đúng và hoàn tất đóng gói

Yêu cầu: `FR-OPS-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-ops-0101"></a>

#### TC-OPS-01.01 · Quét đúng serial của đơn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-01 |
| Requirement_IDs | FR-OPS-001 | Acceptance Criteria | FR-OPS-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `DON-1` ở `APPROVED`. `SN-01`, `SN-02` ở `IN_STOCK`. Có JWT của `TK-WH`.

**Test_Data**

- `barcode` = `SN-01`, sau đó `SN-02`.

**Test_Steps**

1. Gửi `POST /api/v1/warehouse/orders/{DON-1}/scan` với `SN-01`.
2. Gửi tiếp với `SN-02`.

**Expected_Result**

- Bước 1 trả `200`, `matched` = `true`, `remainingItems` = 1.
- Bước 2 trả `200`, `matched` = `true`, `remainingItems` = 0.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Trả hai serial về `IN_STOCK`, xóa đơn.

<a id="tc-ops-0102"></a>

#### TC-OPS-01.02 · Quét bằng địa chỉ MAC thay cho serial

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-01 |
| Requirement_IDs | FR-OPS-001 | Acceptance Criteria | FR-OPS-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `DON-2` ở `APPROVED`. `SN-03` ở `IN_STOCK`, có MAC riêng.

**Test_Data**

- `barcode` = MAC của `SN-03`.

**Test_Steps**

1. Gửi yêu cầu quét cho `DON-2`.
2. Đọc `order_items.assigned_device_id`.

**Expected_Result**

- Trả `200`, `matched` = `true`.
- Thiết bị gắn vào đơn là `SN-03`.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Trả các serial đã quét về `IN_STOCK`, xóa đơn thử.

<a id="tc-ops-0103"></a>

#### TC-OPS-01.03 · Chưa quét đủ thì không chốt được đóng gói

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-01 |
| Requirement_IDs | FR-OPS-001;UI-010 | Acceptance Criteria | FR-OPS-001: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Cổng Kho mở `DON-1`. Chưa quét mã nào.

**Test_Data**

- Lần lượt 0, 1, 2 trên 2 mã đã quét.

**Test_Steps**

1. Ở mỗi mức, xem và thử bấm nút `Hoàn tất đóng gói & Bàn giao giao lắp`.

**Expected_Result**

- 0 và 1 mã: nút bị khóa, đơn vẫn `APPROVED`.
- 2 mã: nút mở. Bấm xong, đơn chuyển `PACKED`.

**Bằng chứng:** Ảnh ba mức, kết quả truy vấn.

**Dọn dẹp:** Trả các serial đã quét về `IN_STOCK`, xóa đơn thử.

<a id="tc-ops-0104"></a>

#### TC-OPS-01.04 · Đóng gói xong thì gắn serial vào đơn và đổi trạng thái kho

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-01 |
| Requirement_IDs | FR-OPS-001;NFR-SEC-004 | Acceptance Criteria | FR-OPS-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `DON-1` đã quét đủ `SN-01`, `SN-02`. Hàng đợi thử đã gắn ([TT-08](README.md#tt-08)).

**Test_Data**

- Thao tác hoàn tất đóng gói.

**Test_Steps**

1. Hoàn tất đóng gói.
2. Đọc `device_inventory`, `order_items`, sự kiện, `audit_logs`.

**Expected_Result**

- `SN-01`, `SN-02`: `lifecycle_status` = `PACKED`.
- `order_items` gắn đúng hai thiết bị vào `DON-1`.
- 1 sự kiện `SerialPacked` với `orderId` = `DON-1` và đủ 2 MAC.
- Có dòng kiểm toán `SERIAL_PACKED` của `TK-WH`.

**Bằng chứng:** Kết quả truy vấn, sự kiện.

**Dọn dẹp:** Trả các serial đã quét về `IN_STOCK`, xóa đơn thử.

**Ghi chú:** [V-48](../TEST-PLAN.md#v-48): chưa có endpoint hoàn tất. Mỗi dòng đơn chỉ có một `assigned_device_id` trong khi `quantity` có thể lớn hơn 1, cần nhóm làm rõ khi làm bảng.

<a id="tc-ops-0105"></a>

#### TC-OPS-01.05 · Quyền quét kho

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-01 |
| Requirement_IDs | FR-OPS-001;NFR-SEC-002 | Acceptance Criteria | FR-OPS-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `DON-1` ở `APPROVED`.

**Test_Data**

- A: không có JWT. B: `TK-A`. C: `TK-DEL`. D: `TK-MNT`. E: `TK-SUP`.

**Test_Steps**

1. Gửi yêu cầu quét `SN-01` với từng biến thể.

**Expected_Result**

- A trả `401`. B đến E trả `403`. `SN-01` vẫn `IN_STOCK`.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Không cần.

**Ghi chú:** `ADMIN` có được quét không: [V-31](../TEST-PLAN.md#v-31).

<a id="tc-ops-0106"></a>

#### TC-OPS-01.06 · Quét bằng súng quét và bằng camera

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-01 |
| Requirement_IDs | FR-OPS-001;UI-010 | Acceptance Criteria | FR-OPS-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | USABILITY;COMPATIBILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Cổng Kho mở `DON-1` trên máy tính có súng quét USB, và trên điện thoại qua HTTPS. Đã in nhãn `SN-01`, `SN-02`.

**Test_Data**

- Hai nhãn.

**Test_Steps**

1. Quét `SN-01` bằng súng, không chạm chuột.
2. Quét `SN-02` bằng camera điện thoại.

**Expected_Result**

- Mỗi lần quét sinh đúng 1 yêu cầu `scan`.
- Danh sách cập nhật số còn lại 1 rồi 0 trong 2 giây.

**Bằng chứng:** Video thao tác, tab Network.

**Dọn dẹp:** Trả các serial đã quét về `IN_STOCK`, xóa đơn thử.

**Ghi chú:** Mốc 2 giây do bộ test đặt.

<a id="tc-ops-02"></a>

### TC-OPS-02: Quét sai hoặc mã đã xuất bị báo đỏ

Yêu cầu: `FR-OPS-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-ops-0201"></a>

#### TC-OPS-02.01 · Bảng quyết định các mã quét không hợp lệ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-02 |
| Requirement_IDs | FR-OPS-001 | Acceptance Criteria | FR-OPS-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `DON-1` ở `APPROVED`, chưa quét. `SN-B1` thuộc `GOI-B`. `SN-04` đã `PACKED` cho đơn khác. `SN-05` ở `MAINTENANCE`.

**Test_Data**

- A: `SN-B1` (sai loại). B: `SN-04` (đã xuất). C: `SN-05` (đang lỗi). D: `SN-KHONG-CO`. E: chuỗi rỗng.

**Test_Steps**

1. Gửi yêu cầu quét cho `DON-1` với từng mã.
2. Đọc lại `DON-1` và 5 thiết bị.

**Expected_Result**

- A, B, C, E trả `422`. D trả `404` hoặc `422`. Thông báo nêu lý do riêng cho A, B, C, D.
- `DON-1` vẫn 0 mã đã quét. Trạng thái các thiết bị không đổi.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Không cần.

**Ghi chú:** Hợp đồng chỉ gắn `422` với sai loại và mã đã xuất, chưa nói mã cho serial không có. Câu chốt [V-46](../TEST-PLAN.md#v-46) ngày 02/01/2027 cũng chưa nói mã này.

<a id="tc-ops-0202"></a>

#### TC-OPS-02.02 · Màn hình kho báo đỏ và có âm báo

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-02 |
| Requirement_IDs | FR-OPS-001;UI-010 | Acceptance Criteria | FR-OPS-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | USABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Cổng Kho mở `DON-1`, loa bật.

**Test_Data**

- `SN-B1`, rồi `SN-01`.

**Test_Steps**

1. Quét `SN-B1`.
2. Quét `SN-01`.

**Expected_Result**

- Bước 1: có âm báo và khung đỏ nêu "sai loại thiết bị" trong 1 giây. Danh sách không thêm mã.
- Bước 2: khung đỏ biến mất, mã được ghi nhận.

**Bằng chứng:** Video có tiếng.

**Dọn dẹp:** Trả các serial đã quét về `IN_STOCK`, xóa đơn thử.

**Ghi chú:** Mốc 1 giây do bộ test đặt cho chữ "tức thời" của SRS.

<a id="tc-ops-0203"></a>

#### TC-OPS-02.03 · Quét trùng cùng một mã trong một đơn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-02 |
| Requirement_IDs | FR-OPS-001 | Acceptance Criteria | FR-OPS-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `DON-1` cần 2 thiết bị. Đã quét `SN-01`, còn 1.

**Test_Data**

- `SN-01` lần thứ hai.

**Test_Steps**

1. Quét lại `SN-01`.

**Expected_Result**

- Không giảm số còn lại: vẫn là 1. Đơn không đủ điều kiện hoàn tất.
- Phản hồi `422`, hoặc `200` với `matched` = `false`.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Trả các serial đã quét về `IN_STOCK`, xóa đơn thử.

**Ghi chú:** Hợp đồng không nói quét trùng trả gì, câu chốt [V-46](../TEST-PLAN.md#v-46) ngày 02/01/2027 cũng chưa nói. Ghi phản hồi thực tế. Kết luận dựa vào số còn lại.

<a id="tc-ops-0204"></a>

#### TC-OPS-02.04 · Hai nhân viên quét cùng một mã cho hai đơn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-02 |
| Requirement_IDs | FR-OPS-001 | Acceptance Criteria | FR-OPS-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- PostgreSQL thật (Testcontainers). `DON-1`, `DON-2` đều cần `GOI-A`.

**Test_Data**

- Hai yêu cầu quét `SN-01` cùng lúc cho hai đơn, lặp 20 lần với dữ liệu mới.

**Test_Steps**

1. Thả hai yêu cầu cùng lúc.
2. Đếm đơn có `SN-01`.

**Expected_Result**

- 20/20 lần: đúng 1 yêu cầu được nhận, `SN-01` gắn với đúng 1 đơn.

**Bằng chứng:** Báo cáo test.

**Dọn dẹp:** Testcontainers tự xóa.

<a id="tc-ops-0205"></a>

#### TC-OPS-02.05 · Không quét được cho đơn chưa duyệt hoặc đã đóng gói

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-02 |
| Requirement_IDs | FR-OPS-001 | Acceptance Criteria | FR-OPS-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Có 1 đơn `PENDING`, 1 đơn `PACKED`, 1 đơn `CANCELLED`.

**Test_Data**

- `SN-01` cho cả ba đơn, và một `orderId` không tồn tại.

**Test_Steps**

1. Gửi yêu cầu quét cho từng đơn.

**Expected_Result**

- Ba đơn: không trả `200`, `SN-01` vẫn `IN_STOCK`.
- `orderId` không tồn tại: `404`.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Không cần.

**Ghi chú:** Hợp đồng chỉ có `422` cho đường này, chưa có mã riêng cho sai trạng thái. Câu chốt [V-46](../TEST-PLAN.md#v-46) ngày 02/01/2027 chỉ quy định `409` cho bước duyệt đơn, chưa nói bước quét.

<a id="tc-ops-03"></a>

### TC-OPS-03: Giao lắp tại ao và bắt đầu bảo hành

Yêu cầu: `FR-OPS-002`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-ops-0301"></a>

#### TC-OPS-03.01 · Kỹ thuật viên xem nhiệm vụ trên điện thoại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-03 |
| Requirement_IDs | FR-OPS-002;UI-011 | Acceptance Criteria | FR-OPS-002: AC1 |
| Test_Level | SYSTEM | Test_Type | USABILITY;FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `NV-1` giao cho `TK-DEL`. Có 1 nhiệm vụ khác giao cho `TK-DEL2`.

**Test_Data**

- Màn hình 390×844.

**Test_Steps**

1. Đăng nhập `TK-DEL`, mở danh sách nhiệm vụ, mở `NV-1`.

**Expected_Result**

- Danh sách chỉ có `NV-1`.
- Chi tiết có địa chỉ `DC-THU`, số điện thoại thử, danh sách `SN-01`, `SN-02`.
- Trang không có thanh cuộn ngang, nút bấm cao từ 44 px.

**Bằng chứng:** Ảnh màn hình.

**Dọn dẹp:** Không cần.

**Ghi chú:** Mức 44 px do bộ test đặt.

<a id="tc-ops-0302"></a>

#### TC-OPS-03.02 · Đi trọn quy trình giao lắp

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-03 |
| Requirement_IDs | FR-OPS-002;UI-011 | Acceptance Criteria | FR-OPS-002: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `DON-1` ở `PACKED`, `NV-1` ở `ASSIGNED`. Bộ giả lập sẵn sàng gửi heartbeat cho MAC của `SN-01`.

**Test_Data**

- Checklist: đấu nối đầu cắm, camera thẳng đứng, khoanh vùng ăn, chạy thử nhận diện, WiFi và heartbeat đầu tiên.

**Test_Steps**

1. Chuyển nhiệm vụ sang đang vận chuyển, rồi đang lắp đặt.
2. Tích từng mục, bật bộ giả lập khi tới mục heartbeat.
3. Xác nhận bàn giao.
4. Đọc `installation_tasks`, `orders`, `device_inventory`, sự kiện.

**Expected_Result**

- `install_status` đi qua `ASSIGNED`, `IN_TRANSIT`, `INSTALLING`, `COMPLETED`.
- `checklist_result` có đủ 5 mục.
- `DON-1` = `INSTALLED`. `SN-01`, `SN-02` = `INSTALLED`.
- Mỗi thiết bị có 1 sự kiện `DeviceInstalled` đúng `customerId`.

**Bằng chứng:** Ảnh từng bước, kết quả truy vấn, sự kiện.

**Dọn dẹp:** Xóa đơn, trả kho.

**Ghi chú:** [V-48](../TEST-PLAN.md#v-48).

<a id="tc-ops-0303"></a>

#### TC-OPS-03.03 · Chưa đủ checklist thì không bàn giao được

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-03 |
| Requirement_IDs | FR-OPS-002;UI-011 | Acceptance Criteria | FR-OPS-002: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `NV-1` ở `INSTALLING`.

**Test_Data**

- 5 lần, mỗi lần bỏ trống một mục. Lần bỏ mục heartbeat thì không bật bộ giả lập.

**Test_Steps**

1. Bấm xác nhận bàn giao ở từng lần.

**Expected_Result**

- 5/5 lần bị từ chối, nêu mục còn thiếu. `install_status` vẫn `INSTALLING`, đơn chưa `INSTALLED`.

**Bằng chứng:** Ảnh từng lần.

**Dọn dẹp:** Không cần.

**Ghi chú:** SRS liệt kê checklist ([SRS:1187](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1187)) nhưng không nói rõ mục nào bắt buộc ([V-48](../TEST-PLAN.md#v-48)).

<a id="tc-ops-0304"></a>

#### TC-OPS-03.04 · Bàn giao xong mới bắt đầu tính bảo hành

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-03 |
| Requirement_IDs | FR-OPS-002;FR-COM-002 | Acceptance Criteria | FR-OPS-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Đồng hồ giả. `SN-01` đóng gói ngày 01/02, bàn giao ngày 10/02.

**Test_Data**

- Hai thời điểm: 05/02 và 10/02.

**Test_Steps**

1. Đọc thông tin bảo hành của `SN-01` trước bàn giao.
2. Hoàn tất bàn giao, đọc lại.

**Expected_Result**

- Trước bàn giao: chưa có ngày bắt đầu bảo hành.
- Sau bàn giao: ngày bắt đầu là 10/02, không phải 01/02.
- Tên cột lưu ngày này: CHƯA XÁC ĐỊNH, ERD không có.

**Bằng chứng:** Kết quả truy vấn.

**Dọn dẹp:** Testcontainers tự xóa.

**Ghi chú:** [V-51](../TEST-PLAN.md#v-51).

<a id="tc-ops-0305"></a>

#### TC-OPS-03.05 · Tạm hoãn phải có lý do

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-03 |
| Requirement_IDs | FR-OPS-002;UI-011 | Acceptance Criteria | FR-OPS-002: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương;Chuyển trạng thái |

**Preconditions**

- `NV-1` ở `IN_TRANSIT`.

**Test_Data**

- A: lý do rỗng. B: `Trai chua co WiFi`.

**Test_Steps**

1. Bấm tạm hoãn với A, rồi với B.
2. Xếp lịch lại, chuyển nhiệm vụ về đang vận chuyển.

**Expected_Result**

- A bị từ chối. B: `install_status` = `DEFERRED`, lý do được lưu, Admin và CSKH thấy.
- Sau khi xếp lại lịch: `IN_TRANSIT`.
- Trạng thái đơn hàng lúc tạm hoãn: CHƯA XÁC ĐỊNH, enum của đơn không có giá trị này.

**Bằng chứng:** Ảnh web, kết quả truy vấn.

**Dọn dẹp:** Không cần.

**Ghi chú:** [V-50](../TEST-PLAN.md#v-50).

<a id="tc-ops-0306"></a>

#### TC-OPS-03.06 · Không làm được nhiệm vụ của người khác

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-03 |
| Requirement_IDs | FR-OPS-002;NFR-SEC-002 | Acceptance Criteria | FR-OPS-002: Quy tắc |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `NV-1` giao cho `TK-DEL`.

**Test_Data**

- `TK-DEL2`, `TK-A`, `TK-WH`.

**Test_Steps**

1. Dùng từng tài khoản mở đường dẫn chi tiết `NV-1`, thử đổi trạng thái. Khi có endpoint thì gọi API trực tiếp.

**Expected_Result**

- API trả `403`. `install_status` không đổi.
- Không hiện địa chỉ và số điện thoại của khách.

**Bằng chứng:** Ảnh web, phản hồi HTTP.

**Dọn dẹp:** Không cần.

**Ghi chú:** [V-48](../TEST-PLAN.md#v-48).

<a id="tc-ops-0307"></a>

#### TC-OPS-03.07 · Mất mạng tại trại khi đang tích checklist

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-03 |
| Requirement_IDs | FR-OPS-002;UI-011 | Acceptance Criteria | FR-OPS-002: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `NV-1` ở `INSTALLING`, đã tích 2 mục.

**Test_Data**

- Tắt mạng trình duyệt 60 giây.

**Test_Steps**

1. Tắt mạng, tích mục thứ ba, bấm lưu.
2. Bật mạng, lưu lại, tải lại trang.

**Expected_Result**

- Lúc mất mạng: có thông báo chưa lưu được, 3 mục đã tích vẫn còn trên màn hình.
- Sau khi có mạng: 3 mục được lưu.

**Bằng chứng:** Ảnh hai bước.

**Dọn dẹp:** Không cần.

<a id="tc-ops-04"></a>

### TC-OPS-04: Ghi biên bản sửa chữa và thay bo mạch

Yêu cầu: `FR-OPS-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-ops-0401"></a>

#### TC-OPS-04.01 · Kỹ thuật viên xem phiếu kèm lịch sử thiết bị

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-04 |
| Requirement_IDs | FR-OPS-003;UI-011 | Acceptance Criteria | FR-OPS-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `PH-1` giao cho `TK-MNT`. `SN-01` có 1 phiếu cũ đã đóng, đang chạy `v1.0.0`, Offline.

**Test_Data**

- `PH-1`.

**Test_Steps**

1. Mở `PH-1` ở cổng bảo trì.

**Expected_Result**

- Thấy mô tả sự cố, phiếu cũ, trạng thái bảo hành, phiên bản firmware, trạng thái kết nối của `SN-01`.
- Không thấy phiếu giao cho `TK-MNT2` trong danh sách của mình.

**Bằng chứng:** Ảnh màn hình.

**Dọn dẹp:** Không cần.

<a id="tc-ops-0402"></a>

#### TC-OPS-04.02 · Ghi nhật ký sửa chữa rồi đóng phiếu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-04 |
| Requirement_IDs | FR-OPS-003;UI-011 | Acceptance Criteria | FR-OPS-003: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `PH-1` ở `OPEN`.

**Test_Data**

- Chẩn đoán `Dau do pH hong`. Xử lý `Thay dau do moi, hieu chuan lai`.

**Test_Steps**

1. Nhận phiếu, ghi chẩn đoán, ghi xử lý, đóng phiếu.
2. Đọc `repair_logs` và `service_tickets`.
3. Mở lịch sử theo serial `SN-01`.

**Expected_Result**

- `repair_logs` có đủ `diagnosis`, `action_taken`, `logical_technician_id` = `TK-MNT`, đúng thứ tự thời gian.
- `service_tickets.status` = `RESOLVED`. Khách nhận thông báo hoàn thành.
- Lịch sử `SN-01` có đủ các bước.

**Bằng chứng:** Ảnh từng bước, kết quả truy vấn.

**Dọn dẹp:** Xóa phiếu.

**Ghi chú:** [V-48](../TEST-PLAN.md#v-48).

<a id="tc-ops-0403"></a>

#### TC-OPS-04.03 · Thay bo mạch không làm mất lịch sử nước của ao

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-04 |
| Requirement_IDs | FR-OPS-003;FR-POND-001;FR-MON-001 | Acceptance Criteria | FR-OPS-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `AO-A` gắn `MAC-A`, có 1000 mẫu lịch sử. `MAC-1` ở kho, dùng để thay.

**Test_Data**

- Biên bản thay bo: `MAC-A` sang `MAC-1`.

**Test_Steps**

1. Ghi thay bo trong phiếu.
2. Gửi 10 mẫu từ `MAC-1`.
3. Gọi API lịch sử của `AO-A` cho khoảng trước và sau khi thay.

**Expected_Result**

- `AO-A` có `deviceMac` = `MAC-1`, giữ nguyên `id`.
- Lịch sử có đủ 1000 mẫu cũ và 10 mẫu mới trên cùng một biểu đồ.
- `MAC-A` không còn gắn ao nào, trạng thái `MAINTENANCE`.
- Ai được đổi MAC thay cho chủ ao: CHƯA XÁC ĐỊNH, vì `PUT /ponds/{pondId}/mac` chỉ dành cho chủ ao.

**Bằng chứng:** Phản hồi HTTP, ảnh biểu đồ.

**Dọn dẹp:** Đổi lại `MAC-A`, xóa mẫu mới.

**Ghi chú:** [V-48](../TEST-PLAN.md#v-48).

<a id="tc-ops-0404"></a>

#### TC-OPS-04.04 · Kỹ thuật viên khác không sửa được phiếu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-04 |
| Requirement_IDs | FR-OPS-003;NFR-SEC-002 | Acceptance Criteria | FR-OPS-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `PH-1` giao cho `TK-MNT`.

**Test_Data**

- `TK-MNT2`, `TK-DEL`, `TK-A`.

**Test_Steps**

1. Dùng từng tài khoản thử ghi chẩn đoán vào `PH-1`.

**Expected_Result**

- API trả `403`. `repair_logs` không có dòng mới.

**Bằng chứng:** Ảnh web, phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Không cần.

**Ghi chú:** [V-48](../TEST-PLAN.md#v-48).

<a id="tc-ops-05"></a>

### TC-OPS-05: Không đóng được phiếu thiếu chẩn đoán

Yêu cầu: `FR-OPS-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-ops-0501"></a>

#### TC-OPS-05.01 · Bảng quyết định trường bắt buộc khi đóng phiếu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-05 |
| Requirement_IDs | FR-OPS-003;UI-011 | Acceptance Criteria | FR-OPS-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `PH-1` ở `IN_PROGRESS`.

**Test_Data**

- Chẩn đoán có hoặc không × nội dung xử lý có hoặc không: 4 tổ hợp. Thêm 1 trường hợp cả hai chỉ có dấu cách.

**Test_Steps**

1. Thử đóng phiếu ở trạng thái `Đã khắc phục` với từng tổ hợp.

**Expected_Result**

- Chỉ tổ hợp có đủ cả hai là đóng được.
- 4 trường hợp còn lại bị từ chối, nêu trường thiếu, `status` vẫn `IN_PROGRESS`.

**Bằng chứng:** Ảnh từng trường hợp, kết quả truy vấn.

**Dọn dẹp:** Xóa phiếu.

<a id="tc-ops-0502"></a>

#### TC-OPS-05.02 · Gọi thẳng API đóng phiếu, bỏ qua form

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-05 |
| Requirement_IDs | FR-OPS-003 | Acceptance Criteria | FR-OPS-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- [V-48](../TEST-PLAN.md#v-48) đã có endpoint đóng phiếu. `PH-1` chưa có chẩn đoán.

**Test_Data**

- Yêu cầu đóng phiếu không kèm chẩn đoán.

**Test_Steps**

1. Gửi yêu cầu bằng JWT của `TK-MNT`.

**Expected_Result**

- Trả `422`. `status` không đổi.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Không cần.

**Ghi chú:** [V-48](../TEST-PLAN.md#v-48).

<a id="tc-ops-0503"></a>

#### TC-OPS-05.03 · Phiếu đã đóng không ghi thêm được

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-05 |
| Requirement_IDs | FR-OPS-003 | Acceptance Criteria | FR-OPS-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P3 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `PH-1` ở `CLOSED`.

**Test_Data**

- Thử thêm chẩn đoán mới.

**Test_Steps**

1. Mở phiếu, thử ghi thêm.

**Expected_Result**

- CHƯA XÁC ĐỊNH. SRS không nói phiếu đã đóng có mở lại được không. Đề xuất: không ghi thêm, muốn sửa thì tạo phiếu mới.

**Bằng chứng:** Ảnh web.

**Dọn dẹp:** Không cần.

**Ghi chú:** [V-48](../TEST-PLAN.md#v-48).

<a id="tc-ops-06"></a>

### TC-OPS-06: Nhân viên hỗ trợ nhận, trả lời và chuyển tuyến

Yêu cầu: `FR-OPS-004`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-ops-0601"></a>

#### TC-OPS-06.01 · Nhận phiếu và trả lời khách

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-06 |
| Requirement_IDs | FR-OPS-004;UI-012 | Acceptance Criteria | FR-OPS-004: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `PH-HT` ở hàng đợi chờ phản hồi.

**Test_Data**

- Câu trả lời `Chao anh chi, vui long kiem tra adapter 1`.

**Test_Steps**

1. `TK-SUP` nhận phiếu, gửi câu trả lời.
2. `TK-A` mở phiếu của mình.

**Expected_Result**

- `status` = `IN_PROGRESS`, `logical_assigned_staff_id` = `TK-SUP`.
- `TK-A` thấy đúng câu trả lời, có giờ.
- Bảng lưu trao đổi: CHƯA XÁC ĐỊNH, ERD không có.

**Bằng chứng:** Ảnh hai phía.

**Dọn dẹp:** Xóa phiếu.

**Ghi chú:** [V-48](../TEST-PLAN.md#v-48).

<a id="tc-ops-0602"></a>

#### TC-OPS-06.02 · Hai nhân viên cùng nhận một phiếu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-06 |
| Requirement_IDs | FR-OPS-004;UI-012 | Acceptance Criteria | FR-OPS-004: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `PH-HT` chưa ai nhận. `TK-SUP`, `TK-SUP2` cùng mở phiếu.

**Test_Data**

- Hai người bấm nhận trong cùng 1 giây.

**Test_Steps**

1. Bấm nhận ở hai trình duyệt.
2. Người không nhận được thử gửi câu trả lời.

**Expected_Result**

- Đúng 1 người được gán. Người kia thấy thông báo phiếu đã có người nhận.
- Câu trả lời của người thứ hai không được gửi tới khách.

**Bằng chứng:** Video hai trình duyệt, kết quả truy vấn.

**Dọn dẹp:** Xóa phiếu.

**Ghi chú:** [V-48](../TEST-PLAN.md#v-48). Khi có endpoint, thêm ca 20 luồng ở MT-1.

<a id="tc-ops-0603"></a>

#### TC-OPS-06.03 · Tra cứu đơn hàng và bảo hành của khách đang hỏi

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-06 |
| Requirement_IDs | FR-OPS-004;UI-012 | Acceptance Criteria | FR-OPS-004: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `TK-A` có `DON-1` và `PH-1`. `TK-SUP` đang giữ `PH-HT`.

**Test_Data**

- Khách `TK-A`.

**Test_Steps**

1. Từ `PH-HT`, mở thông tin khách.

**Expected_Result**

- Thấy `DON-1` cùng trạng thái, và `PH-1` cùng trạng thái, khớp CSDL.
- Không có nút sửa đơn hàng hoặc duyệt đơn.

**Bằng chứng:** Ảnh màn hình.

**Dọn dẹp:** Không cần.

<a id="tc-ops-0604"></a>

#### TC-OPS-06.04 · Chuyển tuyến sang bảo trì

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-06 |
| Requirement_IDs | FR-OPS-004;FR-OPS-003;UI-012 | Acceptance Criteria | FR-OPS-004: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `PH-HT` do `TK-SUP` giữ, khách mô tả lỗi rơ-le.

**Test_Data**

- Ghi chú chuyển tuyến `Ro-le bom khong dong`.

**Test_Steps**

1. Bấm chuyển kỹ thuật, nhập ghi chú.
2. Mở hàng đợi bảo trì bằng `TK-ADMIN` và `TK-MNT`.
3. `TK-A` mở phiếu của mình.

**Expected_Result**

- `status` của `PH-HT` = `ESCALATED`.
- Hàng đợi bảo trì có đúng 1 phiếu mới, có ghi chú và liên kết về `PH-HT`.
- `TK-A` thấy phiếu đã chuyển kỹ thuật.

**Bằng chứng:** Ảnh ba phía, kết quả truy vấn.

**Dọn dẹp:** Xóa hai phiếu.

**Ghi chú:** [V-48](../TEST-PLAN.md#v-48).

<a id="tc-ops-0605"></a>

#### TC-OPS-06.05 · Quyền của nhân viên hỗ trợ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-06 |
| Requirement_IDs | FR-OPS-004;NFR-SEC-002 | Acceptance Criteria | FR-OPS-004: Quy tắc |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Có JWT của `TK-SUP`, `TK-A`, `TK-WH`.

**Test_Data**

- A: `TK-SUP` gọi `GET /ponds/{AO-A}`. B: `TK-SUP` gọi `POST /orders/{DON-1}/approve`. C: `TK-WH` mở cổng hỗ trợ. D: `TK-B` mở `PH-HT` của `TK-A`.

**Test_Steps**

1. Thực hiện từng biến thể.

**Expected_Result**

- A và B trả `403`. C không vào được cổng hỗ trợ. D không thấy nội dung `PH-HT`.

**Bằng chứng:** Phản hồi HTTP, ảnh web.

**Dọn dẹp:** Không cần.

<a id="tc-ops-0606"></a>

#### TC-OPS-06.06 · Đo thời gian xử lý phiếu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-OPS-06 |
| Requirement_IDs | FR-OPS-004;FR-ADM-001;UI-012 | Acceptance Criteria | FR-OPS-004: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P3 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- 3 phiếu hỗ trợ có giờ tạo và giờ giải quyết biết trước: 10, 20, 60 phút.

**Test_Data**

- Trung bình đúng là 30 phút.

**Test_Steps**

1. Mở chỉ số thời gian xử lý.

**Expected_Result**

- Hiện 30 phút nếu chỉ số là trung bình. Cách tính (trung bình hay trung vị, từ mốc nào): CHƯA XÁC ĐỊNH.

**Bằng chứng:** Ảnh màn hình.

**Dọn dẹp:** Xóa phiếu thử.

**Ghi chú:** [V-49](../TEST-PLAN.md#v-49).
