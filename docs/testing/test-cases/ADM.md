# Test case nhóm ADM: nhập kho thiết bị, duyệt đơn, phân công và thống kê

| Mục | Giá trị |
|---|---|
| Phiên bản tài liệu | 0.2 (bản nháp chờ duyệt) |
| Yêu cầu phủ | `FR-ADM-001`; phần liên quan của `FR-POND-001`, `NFR-SEC-002`, `NFR-SEC-004`, `UI-012` |
| Số ca | 13 ca con, thuộc 2 mã `TC-ADM-*` (P1: 10, P2: 3) |
| Mốc tham chiếu | SRS v1.6, openapi 0.2.1, asyncapi 0.2.0. Xem [README.md](README.md#1-cách-đọc) |
| Trạng thái chạy | Chưa ca nào được chạy. File này chỉ mô tả ca, không ghi kết quả |

Đọc [README.md](README.md) trước: cách đọc ca, môi trường, dữ liệu và thủ tục `TT-xx` dùng chung nằm ở đó. Vấn đề `V-xx` nằm ở [TEST-PLAN.md](../TEST-PLAN.md#16-vấn-đề-cần-chốt).

## 1. Phạm vi và dữ liệu riêng của nhóm

Hợp đồng hiện chỉ có `GET /orders` và `POST /orders/{orderId}/approve` cho Admin. Nhập lô thiết bị, từ chối đơn, phân công và thống kê chưa có endpoint ([V-49](../TEST-PLAN.md#v-49)). OOP-55 (cổng Admin cấp thiết bị, in nhãn) và OOP-56 (khách tự kích hoạt) là task Sprint 5.

**Dữ liệu riêng**

| Mã | Nội dung |
|---|---|
| `LO-DUNG` | Lô 5 dòng, serial `LO1-001` đến `LO1-005`, MAC `02:00:00:00:00:01` đến `02:00:00:00:00:05` |
| `LO-TRUNG` | Lô 5 dòng: dòng 2 trùng MAC với `LO1-001`, dòng 4 trùng serial với `LO1-003`, ba dòng còn lại mới |
| `LO-LAP` | Lô 3 dòng, dòng 1 và dòng 3 trùng MAC với nhau |

Dải MAC `02:…` là địa chỉ tự quản, không trùng thiết bị thật nào.

## 2. Danh mục ca

| Ca gốc | Yêu cầu | Nội dung | Số ca con | P1 | P2 | P3 |
|---|---|---|---:|---:|---:|---:|
| [TC-ADM-01](#tc-adm-01) | `FR-ADM-001` | Nhập lô thiết bị và duyệt đơn | 8 | 5 | 3 | 0 |
| [TC-ADM-02](#tc-adm-02) | `FR-ADM-001` | Phân công nhân sự và thống kê | 5 | 5 | 0 | 0 |
| **Tổng** | | | **13** | **10** | **3** | **0** |

| Mã | Tên | Mức | Cách chạy | Ưu tiên | Sprint | Mức sẵn sàng |
|---|---|---|---|---|---|---|
| [TC-ADM-01.01](#tc-adm-0101) | Nhập lô MAC mới hợp lệ | SYSTEM | MANUAL | P1 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-ADM-01.02](#tc-adm-0102) | Lô có dòng trùng với dữ liệu đã có | SYSTEM | MANUAL | P1 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-ADM-01.03](#tc-adm-0103) | Lô trùng trong chính nó, sai định dạng, rỗng | SYSTEM | MANUAL | P2 | 5 | Chờ tính năng |
| [TC-ADM-01.04](#tc-adm-0104) | Thiết bị cấp cho khách thì khách nhập MAC là dùng được | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-ADM-01.05](#tc-adm-0105) | Duyệt đơn đẩy sang hàng đợi kho | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-ADM-01.06](#tc-adm-0106) | Duyệt đơn sai trạng thái | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-ADM-01.07](#tc-adm-0107) | Chỉ Admin duyệt được đơn | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-ADM-01.08](#tc-adm-0108) | Từ chối đơn | SYSTEM | MANUAL | P2 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-ADM-02.01](#tc-adm-0201) | Phân công giao lắp | SYSTEM | MANUAL | P1 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-ADM-02.02](#tc-adm-0202) | Phân công bảo trì | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-ADM-02.03](#tc-adm-0203) | Số liệu thống kê khớp dữ liệu gốc | SYSTEM | HYBRID | P1 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-ADM-02.04](#tc-adm-0204) | Vai trò khác không xem được thống kê và cổng Admin | SYSTEM | MANUAL | P1 | 5 | Chờ tính năng |
| [TC-ADM-02.05](#tc-adm-0205) | Luồng quản trị trọn vẹn | ACCEPTANCE | MANUAL | P1 | 6 | Chờ tính năng |

## 3. Test case

<a id="tc-adm-01"></a>

### TC-ADM-01: Nhập lô thiết bị và duyệt đơn

Yêu cầu: `FR-ADM-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-adm-0101"></a>

#### TC-ADM-01.01 · Nhập lô MAC mới hợp lệ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-ADM-01 |
| Requirement_IDs | FR-ADM-001;UI-012 | Acceptance Criteria | FR-ADM-001: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `TK-ADMIN` đã đăng nhập cổng Admin. Các MAC của `LO-DUNG` chưa có trong hệ thống.

**Test_Data**

- `LO-DUNG`.

**Test_Steps**

1. Nhập lô bằng tệp hoặc biểu mẫu.
2. Đọc `commerce_ops_schema.device_inventory`.

**Expected_Result**

- 5 dòng mới, `lifecycle_status` = `IN_STOCK`, serial và MAC đúng từng cặp.
- Màn hình báo nhập 5, lỗi 0.
- Định dạng tệp: CHƯA XÁC ĐỊNH.

**Bằng chứng:** Ảnh màn hình, kết quả truy vấn.

**Dọn dẹp:** Xóa 5 thiết bị thử.

**Ghi chú:** [V-49](../TEST-PLAN.md#v-49).

<a id="tc-adm-0102"></a>

#### TC-ADM-01.02 · Lô có dòng trùng với dữ liệu đã có

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-ADM-01 |
| Requirement_IDs | FR-ADM-001;UI-012 | Acceptance Criteria | FR-ADM-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `LO-DUNG` đã nhập.

**Test_Data**

- `LO-TRUNG`.

**Test_Steps**

1. Nhập lô.
2. Đếm dòng trong `device_inventory`.

**Expected_Result**

- Dòng 2 và dòng 4 bị chặn, màn hình nêu đúng số dòng và lý do (trùng MAC, trùng serial).
- `LO1-001`, `LO1-003` không đổi.
- Ba dòng hợp lệ có được nhập hay cả lô bị hủy: CHƯA XÁC ĐỊNH.

**Bằng chứng:** Ảnh màn hình, kết quả đếm.

**Dọn dẹp:** Xóa thiết bị thử.

**Ghi chú:** [V-49](../TEST-PLAN.md#v-49). SRS viết "Chặn bản ghi trùng, chỉ rõ dòng lỗi" ([SRS:1282](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1282)).

<a id="tc-adm-0103"></a>

#### TC-ADM-01.03 · Lô trùng trong chính nó, sai định dạng, rỗng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-ADM-01 |
| Requirement_IDs | FR-ADM-001;UI-012 | Acceptance Criteria | FR-ADM-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương;Giá trị biên |

**Preconditions**

- Kho không có các MAC này.

**Test_Data**

- A: `LO-LAP`. B: 1 dòng MAC `02-00-00-00-00-09`. C: 1 dòng thiếu serial. D: tệp 0 dòng.

**Test_Steps**

1. Nhập từng lô.

**Expected_Result**

- A: không quá 1 trong 2 dòng trùng được lưu, dòng lỗi được nêu.
- B và C: dòng lỗi bị chặn, nêu lý do. D: báo tệp không có dữ liệu.
- Không có hai thiết bị nào cùng MAC hoặc cùng serial trong CSDL.

**Bằng chứng:** Ảnh màn hình, kết quả truy vấn.

**Dọn dẹp:** Xóa thiết bị thử.

<a id="tc-adm-0104"></a>

#### TC-ADM-01.04 · Thiết bị cấp cho khách thì khách nhập MAC là dùng được

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-ADM-01 |
| Requirement_IDs | FR-ADM-001;FR-POND-001 | Acceptance Criteria | FR-ADM-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `LO1-001` đã nhập kho, chưa thuộc ai.

**Test_Data**

- Sự kiện `DeviceProvisioned` cho MAC của `LO1-001`, `ownerUserId` = `TK-A`, `lifecycleStatus` = `INSTALLED`.

**Test_Steps**

1. `TK-A` tạo ao với MAC này khi chưa cấp.
2. Cấp thiết bị cho `TK-A`, chờ sự kiện xử lý xong.
3. `TK-A` tạo ao lại. `TK-B` thử tạo ao với cùng MAC.

**Expected_Result**

- Bước 1 trả `422`.
- Có 1 sự kiện `DeviceProvisioned`, hợp lệ với [asyncapi:300](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L300).
- Bước 3: `TK-A` nhận `201`, `TK-B` nhận `403` hoặc `409`.
- Không phải sửa `.env` hay khởi động lại service nào.

**Bằng chứng:** Phản hồi HTTP, sự kiện.

**Dọn dẹp:** Xóa ao, xóa thiết bị thử.

**Ghi chú:** Hợp đồng không nói mã nào ưu tiên khi MAC vừa của khách khác vừa đang gắn ([V-33](../TEST-PLAN.md#v-33)). Ghi mã thực tế.

<a id="tc-adm-0105"></a>

#### TC-ADM-01.05 · Duyệt đơn đẩy sang hàng đợi kho

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-ADM-01 |
| Requirement_IDs | FR-ADM-001;NFR-SEC-004 | Acceptance Criteria | FR-ADM-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `TK-A` có 1 đơn `PENDING`. Hàng đợi thử đã gắn ([TT-08](README.md#tt-08)).

**Test_Data**

- `orderId` của đơn.

**Test_Steps**

1. Gửi `POST /api/v1/orders/{orderId}/approve` bằng JWT `TK-ADMIN`.
2. Đọc đơn, sự kiện, `audit_logs`.

**Expected_Result**

- Trả `200`, `order_status` = `APPROVED`.
- 1 sự kiện `OrderApproved` đúng `orderId`, `customerId`.
- 1 dòng kiểm toán `ORDER_APPROVED` của `TK-ADMIN`.

**Bằng chứng:** Phản hồi HTTP, sự kiện, kết quả truy vấn.

**Dọn dẹp:** Xóa đơn, trả kho.

<a id="tc-adm-0106"></a>

#### TC-ADM-01.06 · Duyệt đơn sai trạng thái

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-ADM-01 |
| Requirement_IDs | FR-ADM-001 | Acceptance Criteria | FR-ADM-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Có đơn ở `APPROVED`, `PACKED`, `CANCELLED`, `INSTALLED`.

**Test_Data**

- 4 đơn trên và 1 `orderId` không tồn tại.

**Test_Steps**

1. Gửi yêu cầu duyệt cho từng đơn.

**Expected_Result**

- 4 đơn: trả `409`, trạng thái không đổi, không có `OrderApproved` mới.
- `orderId` lạ: `404`.

**Bằng chứng:** Phản hồi HTTP, sự kiện.

**Dọn dẹp:** Xóa đơn.

**Ghi chú:** [V-46](../TEST-PLAN.md#v-46) đã chốt ngày 02/01/2027: duyệt sai trạng thái trả `409`.

<a id="tc-adm-0107"></a>

#### TC-ADM-01.07 · Chỉ Admin duyệt được đơn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-ADM-01 |
| Requirement_IDs | FR-ADM-001;NFR-SEC-002 | Acceptance Criteria | FR-ADM-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- 1 đơn `PENDING` của `TK-A`.

**Test_Data**

- Không có JWT; `TK-A`; `TK-WH`; `TK-DEL`; `TK-MNT`; `TK-SUP`.

**Test_Steps**

1. Gửi yêu cầu duyệt với từng biến thể.

**Expected_Result**

- Không có JWT: `401`. Năm tài khoản: `403`. Đơn vẫn `PENDING`.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Xóa đơn.

<a id="tc-adm-0108"></a>

#### TC-ADM-01.08 · Từ chối đơn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-ADM-01 |
| Requirement_IDs | FR-ADM-001;UI-012 | Acceptance Criteria | FR-ADM-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- 1 đơn `PENDING` 2 × `GOI-A`, tồn kho trước khi đặt là 5.

**Test_Data**

- Lý do `Ngoai vung giao lap`.

**Test_Steps**

1. Admin từ chối đơn trên web.
2. Khách mở trang đơn hàng.

**Expected_Result**

- `order_status` = `CANCELLED`. Khách thấy trạng thái và lý do.
- Tồn kho là 3 trước khi từ chối, trở về 5 sau khi từ chối.

**Bằng chứng:** Ảnh hai phía, kết quả truy vấn.

**Dọn dẹp:** Xóa đơn.

**Ghi chú:** [V-46](../TEST-PLAN.md#v-46) đã chốt ngày 02/01/2027: giữ hàng lúc đặt, trả hàng khi hủy. Còn chờ [V-49](../TEST-PLAN.md#v-49): chưa có API từ chối đơn.

<a id="tc-adm-02"></a>

### TC-ADM-02: Phân công nhân sự và thống kê

Yêu cầu: `FR-ADM-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-adm-0201"></a>

#### TC-ADM-02.01 · Phân công giao lắp

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-ADM-02 |
| Requirement_IDs | FR-ADM-001;FR-OPS-002;UI-012 | Acceptance Criteria | FR-ADM-001: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- 1 đơn `PACKED`. `TK-DEL`, `TK-DEL2` đang có.

**Test_Data**

- Giao cho `TK-DEL`, sau đó đổi sang `TK-DEL2`.

**Test_Steps**

1. Giao nhiệm vụ cho `TK-DEL`. Mở danh sách của cả hai người.
2. Đổi sang `TK-DEL2`. Mở lại hai danh sách.

**Expected_Result**

- Sau bước 1: chỉ `TK-DEL` thấy. `install_status` = `ASSIGNED`.
- Sau bước 2: chỉ `TK-DEL2` thấy.
- Danh sách chọn người chỉ có tài khoản vai trò `DELIVERY`.

**Bằng chứng:** Ảnh hai danh sách, kết quả truy vấn.

**Dọn dẹp:** Xóa nhiệm vụ và đơn.

**Ghi chú:** [V-49](../TEST-PLAN.md#v-49).

<a id="tc-adm-0202"></a>

#### TC-ADM-02.02 · Phân công bảo trì

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-ADM-02 |
| Requirement_IDs | FR-ADM-001;FR-OPS-003;UI-012 | Acceptance Criteria | FR-ADM-001: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- 1 phiếu bảo hành ở `OPEN`, chưa giao.

**Test_Data**

- Giao cho `TK-MNT`.

**Test_Steps**

1. Giao phiếu.
2. `TK-MNT` và `TK-MNT2` mở danh sách.

**Expected_Result**

- `logical_assigned_staff_id` = `TK-MNT`. Chỉ `TK-MNT` thấy phiếu.
- Danh sách chọn người chỉ có vai trò `MAINTENANCE`.

**Bằng chứng:** Ảnh danh sách, kết quả truy vấn.

**Dọn dẹp:** Xóa phiếu.

**Ghi chú:** [V-49](../TEST-PLAN.md#v-49).

<a id="tc-adm-0203"></a>

#### TC-ADM-02.03 · Số liệu thống kê khớp dữ liệu gốc

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-ADM-02 |
| Requirement_IDs | FR-ADM-001;UI-012 | Acceptance Criteria | FR-ADM-001: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Dữ liệu biết trước: 5 ao, 3 bo online; 4 bo chạy `v1.0.0`, 1 bo chạy `v1.1.0`; 4 đơn trong kỳ, tổng tiền 10.000.000 đồng, trong đó 1 đơn `CANCELLED` 1.500.000 đồng; 3 phiếu mở, 2 phiếu đã đóng.

**Test_Data**

- Bộ lọc thời gian bao trọn dữ liệu, sau đó lọc 1 ngày không có dữ liệu.

**Test_Steps**

1. Mở bảng thống kê, ghi từng số.
2. Tính lại từng số bằng truy vấn SQL độc lập.
3. Đổi bộ lọc sang ngày trống.

**Expected_Result**

- Tổng ao 5, node online 3, tỷ lệ firmware 80% và 20%, phiếu mở 3, phiếu đã đóng 2.
- Doanh số có tính đơn đã hủy không: CHƯA XÁC ĐỊNH. Đề xuất không tính, ra 8.500.000 đồng.
- Bước 3: doanh số và số phiếu bằng 0, không báo lỗi.

**Bằng chứng:** Ảnh bảng thống kê, câu truy vấn và kết quả.

**Dọn dẹp:** Xóa dữ liệu thử.

**Ghi chú:** [V-49](../TEST-PLAN.md#v-49). Số node online thuộc `svc-iot-device`, SRS không nói Admin lấy qua API nào.

<a id="tc-adm-0204"></a>

#### TC-ADM-02.04 · Vai trò khác không xem được thống kê và cổng Admin

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-ADM-02 |
| Requirement_IDs | FR-ADM-001;NFR-SEC-002;UI-012 | Acceptance Criteria | FR-ADM-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Có 5 tài khoản không phải Admin.

**Test_Data**

- Đường dẫn cổng Admin và trang thống kê.

**Test_Steps**

1. Mở đường dẫn bằng từng tài khoản. Khi có endpoint thống kê thì gọi trực tiếp.

**Expected_Result**

- Không tài khoản nào thấy số liệu. API trả `403`.

**Bằng chứng:** Ảnh, phản hồi HTTP.

**Dọn dẹp:** Không cần.

<a id="tc-adm-0205"></a>

#### TC-ADM-02.05 · Luồng quản trị trọn vẹn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-ADM-02 |
| Requirement_IDs | FR-ADM-001;FR-COM-001;FR-OPS-001;FR-OPS-002;FR-OPS-003;UI-012 | Acceptance Criteria | FR-ADM-001: AC1 |
| Test_Level | ACCEPTANCE | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Hệ thống sạch dữ liệu thương mại. Có đủ 6 vai trò.

**Test_Data**

- `LO-DUNG`, 1 đơn 1 × `GOI-A` của `TK-A`.

**Test_Steps**

1. Admin nhập `LO-DUNG`.
2. `TK-A` đặt đơn, Admin duyệt.
3. Kho quét `LO1-001`, chốt đóng gói.
4. Admin giao cho `TK-DEL`, `TK-DEL` hoàn tất bàn giao.
5. `TK-A` tạo ao với MAC của `LO1-001`, gửi 1 phiếu bảo hành.
6. Admin giao phiếu cho `TK-MNT`, `TK-MNT` đóng phiếu.
7. Admin mở thống kê.

**Expected_Result**

- Mọi bước làm được trên web, không phải sửa CSDL.
- Cuối luồng: đơn `INSTALLED`, `LO1-001` `INSTALLED`, phiếu `RESOLVED` hoặc `CLOSED`, ao có số đo.
- Thống kê tăng đúng 1 đơn, 1 ao, 1 phiếu.

**Bằng chứng:** Ảnh từng bước, ghi giờ từng bước.

**Dọn dẹp:** [TT-26](README.md#tt-26).
