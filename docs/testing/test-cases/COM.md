# Test case nhóm COM: cửa hàng, đơn hàng và phiếu bảo hành phía khách hàng

| Mục | Giá trị |
|---|---|
| Phiên bản tài liệu | 0.2 (bản nháp chờ duyệt) |
| Yêu cầu phủ | `FR-COM-001`, `FR-COM-002`; phần liên quan của `NFR-SEC-002`, `UI-009` |
| Số ca | 21 ca con, thuộc 3 mã `TC-COM-*` (P1: 12, P2: 9) |
| Mốc tham chiếu | SRS v1.6, openapi 0.2.1, asyncapi 0.2.0. Xem [README.md](README.md#1-cách-đọc) |
| Trạng thái chạy | Chưa ca nào được chạy. File này chỉ mô tả ca, không ghi kết quả |

Đọc [README.md](README.md) trước: cách đọc ca, môi trường, dữ liệu và thủ tục `TT-xx` dùng chung nằm ở đó. Vấn đề `V-xx` nằm ở [TEST-PLAN.md](../TEST-PLAN.md#16-vấn-đề-cần-chốt).

## 1. Phạm vi và dữ liệu riêng của nhóm

`svc-commerce-ops` hiện chỉ có khung service và health check. Chưa có task Jira cho phần cửa hàng, nên mọi ca ghi "Chờ tính năng".

Dữ liệu dùng chung `GOI-A`, `GOI-B`, `DC-THU`, `SN-01`… ở [README.md](README.md#3-dữ-liệu-dùng-chung). Đơn giá thử: `GOI-A` 1.500.000 đồng, `GOI-B` 2.750.000 đồng.

**Tên trạng thái.** SRS viết trạng thái đơn bằng tiếng Việt, hợp đồng dùng mã. File này dùng mã của hợp đồng: `PENDING`, `APPROVED`, `PACKED`, `DELIVERING`, `INSTALLED`, `CANCELLED`. Cách ghép tên chưa chốt ([V-50](../TEST-PLAN.md#v-50)).

## 2. Danh mục ca

| Ca gốc | Yêu cầu | Nội dung | Số ca con | P1 | P2 | P3 |
|---|---|---|---:|---:|---:|---:|
| [TC-COM-01](#tc-com-01) | `FR-COM-001` | Xem gói thiết bị và đặt đơn | 10 | 5 | 5 | 0 |
| [TC-COM-02](#tc-com-02) | `FR-COM-001` | Không bán vượt tồn kho | 4 | 3 | 1 | 0 |
| [TC-COM-03](#tc-com-03) | `FR-COM-002` | Phiếu bảo hành và dòng thời gian | 7 | 4 | 3 | 0 |
| **Tổng** | | | **21** | **12** | **9** | **0** |

| Mã | Tên | Mức | Cách chạy | Ưu tiên | Sprint | Mức sẵn sàng |
|---|---|---|---|---|---|---|
| [TC-COM-01.01](#tc-com-0101) | Khách xem danh mục khi chưa đăng nhập | INTEGRATION | AUTOMATED | P2 | 4 | Chờ tính năng |
| [TC-COM-01.02](#tc-com-0102) | Đặt đơn hợp lệ | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-COM-01.03](#tc-com-0103) | Máy chủ tự tính tiền, không tin số từ trình duyệt | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-COM-01.04](#tc-com-0104) | Từ chối đơn thiếu hoặc sai dữ liệu | INTEGRATION | AUTOMATED | P2 | 4 | Chờ tính năng |
| [TC-COM-01.05](#tc-com-0105) | Luồng mua hàng trọn vẹn trên web | SYSTEM | MANUAL | P1 | 4 | Chờ tính năng |
| [TC-COM-01.06](#tc-com-0106) | Khách theo dõi trạng thái đơn theo từng bước | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng |
| [TC-COM-01.07](#tc-com-0107) | Khách chỉ thấy đơn của mình | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-COM-01.08](#tc-com-0108) | Nhân viên không đặt đơn được | INTEGRATION | AUTOMATED | P2 | 4 | Chờ tính năng |
| [TC-COM-01.09](#tc-com-0109) | Khách hủy đơn chờ duyệt | SYSTEM | MANUAL | P2 | 4 | Chờ tính năng |
| [TC-COM-01.10](#tc-com-0110) | Bấm đặt đơn hai lần | SYSTEM | MANUAL | P2 | 4 | Chờ tính năng |
| [TC-COM-02.01](#tc-com-0201) | Biên số lượng so với tồn kho | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-COM-02.02](#tc-com-0202) | Hai khách tranh bộ cuối cùng | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-COM-02.03](#tc-com-0203) | Một dòng vượt tồn thì cả đơn không được tạo | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-COM-02.04](#tc-com-0204) | Hết hàng khi khách đang xem giỏ | SYSTEM | MANUAL | P2 | 4 | Chờ tính năng |
| [TC-COM-03.01](#tc-com-0301) | Gửi phiếu bảo hành cho thiết bị của mình | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-COM-03.02](#tc-com-0302) | Không gửi được phiếu cho thiết bị của người khác | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-COM-03.03](#tc-com-0303) | Từ chối phiếu thiếu mô tả hoặc sai loại | INTEGRATION | AUTOMATED | P2 | 6 | Chờ tính năng |
| [TC-COM-03.04](#tc-com-0304) | Biên hạn bảo hành | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-COM-03.05](#tc-com-0305) | Phiếu tự đính kèm chẩn đoán gần nhất | INTEGRATION | AUTOMATED | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-COM-03.06](#tc-com-0306) | Khách xem được mọi cập nhật của kỹ thuật viên | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng |
| [TC-COM-03.07](#tc-com-0307) | Ảnh đính kèm quá dung lượng hoặc sai loại | SYSTEM | MANUAL | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |

## 3. Test case

<a id="tc-com-01"></a>

### TC-COM-01: Xem gói thiết bị và đặt đơn

Yêu cầu: `FR-COM-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-com-0101"></a>

#### TC-COM-01.01 · Khách xem danh mục khi chưa đăng nhập

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-01 |
| Requirement_IDs | FR-COM-001 | Acceptance Criteria | FR-COM-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `GOI-A` còn 5, `GOI-B` còn 1.

**Test_Data**

- Không gửi header `Authorization`.

**Test_Steps**

1. Gửi `GET /api/v1/packages`.
2. Gửi `GET /api/v1/packages/{id của GOI-A}`.
3. Gửi `GET /api/v1/packages/99999999-9999-4999-8999-999999999999` và `GET /api/v1/packages/abc`.

**Expected_Result**

- Bước 1 trả `200`, có đủ hai gói, mỗi gói có `id`, `packageCode`, `name`, `unitPrice`, `stockQty` = 5 và 1.
- Bước 2 trả `200`, cùng số liệu.
- Bước 3 trả `404` và `422`.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Không cần.

<a id="tc-com-0102"></a>

#### TC-COM-01.02 · Đặt đơn hợp lệ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-01 |
| Requirement_IDs | FR-COM-001 | Acceptance Criteria | FR-COM-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `TK-A` đã đăng nhập. `GOI-A` còn 5, `GOI-B` còn 1.

**Test_Data**

- 2 × `GOI-A` và 1 × `GOI-B`, `shippingAddress` = `DC-THU`.

**Test_Steps**

1. Gửi `POST /api/v1/orders`.
2. Gửi `GET /api/v1/orders`.
3. Đọc `commerce_ops_schema.orders` và `order_items`.

**Expected_Result**

- Bước 1 trả `201`, `status` = `PENDING`, `totalAmount` = 5.750.000.
- Bước 2 có đơn vừa tạo.
- Bước 3: 1 đơn của `TK-A`, 2 dòng chi tiết, số lượng 2 và 1.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Xóa đơn, trả tồn kho về 5 và 1.

<a id="tc-com-0103"></a>

#### TC-COM-01.03 · Máy chủ tự tính tiền, không tin số từ trình duyệt

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-01 |
| Requirement_IDs | FR-COM-001 | Acceptance Criteria | FR-COM-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `TK-A` đã đăng nhập.

**Test_Data**

- 1 × `GOI-A`, thêm `"unitPrice": 1` trong dòng hàng và `"totalAmount": 1`, `"status": "APPROVED"` ở thân.

**Test_Steps**

1. Gửi `POST /api/v1/orders`.
2. Đọc đơn trong CSDL nếu được tạo.

**Expected_Result**

- Trả `422`, hoặc trả `201` với `totalAmount` = 1.500.000 và `status` = `PENDING`.
- Không có đơn nào giá 1 đồng hoặc ở trạng thái `APPROVED`.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Xóa đơn.

<a id="tc-com-0104"></a>

#### TC-COM-01.04 · Từ chối đơn thiếu hoặc sai dữ liệu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-01 |
| Requirement_IDs | FR-COM-001 | Acceptance Criteria | FR-COM-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên;Phân vùng tương đương |

**Preconditions**

- `TK-A` đã đăng nhập. `GOI-A` còn 5.

**Test_Data**

- A: `items` rỗng. B: `quantity` = 0. C: `quantity` = −1. D: `quantity` = 1.5. E: thiếu `shippingAddress`. F: `shippingAddress` = 3 dấu cách. G: `packageId` không tồn tại.

**Test_Steps**

1. Gửi `POST /api/v1/orders` với từng biến thể.
2. Đếm đơn của `TK-A`, đọc tồn kho.

**Expected_Result**

- A đến F trả `422`. G trả `422` hoặc `404`.
- Không có đơn mới, tồn kho vẫn 5.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Không cần.

**Ghi chú:** Hợp đồng của `/orders` khai báo cả `404` và `422` nhưng không nói mã nào dùng cho gói không tồn tại. Câu chốt [V-46](../TEST-PLAN.md#v-46) ngày 02/01/2027 cũng chưa nói mã này.

<a id="tc-com-0105"></a>

#### TC-COM-01.05 · Luồng mua hàng trọn vẹn trên web

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-COM-01 |
| Requirement_IDs | FR-COM-001;UI-009 | Acceptance Criteria | FR-COM-001: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL;USABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Web đang chạy ([TT-22](README.md#tt-22)). `TK-A` đã đăng nhập, giỏ rỗng.

**Test_Data**

- 2 × `GOI-A`, người nhận `Nguoi Nhan Thu`, `DC-THU`, một phương thức thanh toán có trên web, ghi chú `Ao gan duong lon`.

**Test_Steps**

1. Mở cửa hàng, xem chi tiết `GOI-A`.
2. Thêm 2 bộ vào giỏ, tải lại trang, mở giỏ.
3. Điền thông tin và đặt đơn.
4. Mở trang đơn hàng của tôi, xem chi tiết đơn.

**Expected_Result**

- Bước 1: thấy tên, mô tả, giá, số còn lại 5.
- Bước 2: giỏ vẫn có 2 bộ, tạm tính 3.000.000 đồng.
- Bước 3: hiện mã đơn duy nhất.
- Bước 4: đơn ở trạng thái chờ duyệt, có các bước tiếp theo của đơn.
- Chi tiết đơn hiện đúng mã đơn, người nhận, địa chỉ, phương thức thanh toán và ghi chú đã nhập.
- Sau khi đặt, `GOI-A` còn 3 bộ bán được, vì hàng được giữ từ lúc đặt.

**Bằng chứng:** Ảnh từng bước.

**Dọn dẹp:** Xóa đơn, trả tồn kho.

**Ghi chú:** [V-46](../TEST-PLAN.md#v-46) đã chốt ngày 02/01/2027: thêm người nhận, thanh toán, ghi chú, mã đơn và API xem đơn vào hợp đồng; giữ hàng lúc đặt.

<a id="tc-com-0106"></a>

#### TC-COM-01.06 · Khách theo dõi trạng thái đơn theo từng bước

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-01 |
| Requirement_IDs | FR-COM-001;UI-009 | Acceptance Criteria | FR-COM-001: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `TK-A` có 1 đơn `PENDING`. Các cổng Admin, Kho, Giao lắp đã có.

**Test_Data**

- Đưa đơn qua `APPROVED`, `PACKED`, `DELIVERING`, `INSTALLED`.

**Test_Steps**

1. Sau mỗi lần nhân viên đổi trạng thái, `TK-A` tải lại trang đơn hàng.

**Expected_Result**

- Trang của khách hiện đúng trạng thái mới ở cả 4 lần, kèm thời điểm.
- `GET /orders` trả cùng `status`.

**Bằng chứng:** Ảnh 5 trạng thái, phản hồi HTTP.

**Dọn dẹp:** Xóa đơn, trả kho.

<a id="tc-com-0107"></a>

#### TC-COM-01.07 · Khách chỉ thấy đơn của mình

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-01 |
| Requirement_IDs | FR-COM-001;NFR-SEC-002 | Acceptance Criteria | FR-COM-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `TK-A` có 2 đơn, `TK-B` có 1 đơn.

**Test_Data**

- A: không có JWT. B: `TK-B`. C: `TK-ADMIN`.

**Test_Steps**

1. Gửi `GET /api/v1/orders` với từng biến thể.

**Expected_Result**

- A trả `401`. B trả đúng 1 đơn. C trả 3 đơn.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Xóa đơn.

<a id="tc-com-0108"></a>

#### TC-COM-01.08 · Nhân viên không đặt đơn được

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-01 |
| Requirement_IDs | FR-COM-001;NFR-SEC-002 | Acceptance Criteria | FR-COM-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Có JWT của `TK-WH`, `TK-DEL`, `TK-MNT`, `TK-SUP`, `TK-ADMIN`.

**Test_Data**

- Thân đơn hợp lệ.

**Test_Steps**

1. Gửi `POST /api/v1/orders` bằng từng tài khoản.

**Expected_Result**

- Cả năm trả `403`, không có đơn mới.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Không cần.

<a id="tc-com-0109"></a>

#### TC-COM-01.09 · Khách hủy đơn chờ duyệt

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-COM-01 |
| Requirement_IDs | FR-COM-001 | Acceptance Criteria | FR-COM-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `TK-A` có 1 đơn `PENDING` 2 × `GOI-A`, và 1 đơn `APPROVED`.

**Test_Data**

- Hai đơn trên.

**Test_Steps**

1. Bấm hủy từng đơn trên web.
2. Đọc trạng thái và tồn kho trước và sau mỗi lần hủy.

**Expected_Result**

- Đơn `PENDING` chuyển `CANCELLED`.
- Đơn `APPROVED`: không có nút hủy hoặc bị từ chối, trạng thái giữ nguyên.
- Hủy đơn `PENDING` thì `GOI-A` bán được tăng lại 2 bộ. Đơn `APPROVED` không làm đổi tồn kho.

**Bằng chứng:** Ảnh web, kết quả truy vấn.

**Dọn dẹp:** Xóa đơn, trả kho.

**Ghi chú:** [V-46](../TEST-PLAN.md#v-46) đã chốt ngày 02/01/2027: thêm API hủy đơn, trả hàng khi hủy. Đường dẫn API lấy từ hợp đồng khi có. Trong SRS, hủy chỉ có ở sơ đồ trạng thái ([SRS:2017](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L2017)).

<a id="tc-com-0110"></a>

#### TC-COM-01.10 · Bấm đặt đơn hai lần

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-COM-01 |
| Requirement_IDs | FR-COM-001 | Acceptance Criteria | FR-COM-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Giỏ có 1 × `GOI-A`. DevTools đặt mạng *Slow 3G*.

**Test_Data**

- Bấm nút Đặt đơn hai lần thật nhanh. Một yêu cầu `POST /orders` gửi lại với cùng `Idempotency-Key`.

**Test_Steps**

1. Bấm hai lần.
2. Đếm đơn mới.
3. Lấy yêu cầu vừa gửi trong tab Network, gửi lại nguyên thân và `Idempotency-Key`. Đếm lại đơn và tồn kho.

**Expected_Result**

- Đúng 1 đơn mới. Nút bị khóa trong lúc gửi.
- Bước 3: không có đơn thứ hai, phản hồi mang cùng mã đơn, tồn kho không bị trừ thêm.

**Bằng chứng:** Tab Network, kết quả đếm.

**Dọn dẹp:** Xóa đơn, trả kho.

**Ghi chú:** [V-46](../TEST-PLAN.md#v-46) đã chốt ngày 02/01/2027: thêm `Idempotency-Key` cho `/orders`.

<a id="tc-com-02"></a>

### TC-COM-02: Không bán vượt tồn kho

Yêu cầu: `FR-COM-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-com-0201"></a>

#### TC-COM-02.01 · Biên số lượng so với tồn kho

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-02 |
| Requirement_IDs | FR-COM-001 | Acceptance Criteria | FR-COM-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- `GOI-A` còn 5. Đặt lại tồn kho trước mỗi biến thể.

**Test_Data**

- `quantity`: 4, 5, 6.

**Test_Steps**

1. Gửi `POST /api/v1/orders` với từng số lượng.

**Expected_Result**

- 4 và 5 trả `201`. 6 trả `409`.
- Thân `409` có câu nêu số lượng còn lại là 5. Không có đơn mới.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Xóa đơn, trả kho.

<a id="tc-com-0202"></a>

#### TC-COM-02.02 · Hai khách tranh bộ cuối cùng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-02 |
| Requirement_IDs | FR-COM-001 | Acceptance Criteria | FR-COM-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- PostgreSQL thật (Testcontainers). `GOI-B` còn 1.

**Test_Data**

- 10 luồng, mỗi luồng đặt 1 × `GOI-B`.

**Test_Steps**

1. Thả 10 luồng cùng lúc.
2. Đếm mã trả về, đọc `stock_qty`.

**Expected_Result**

- Đúng 1 luồng nhận `201`, 9 luồng nhận `409`, không có `500`.
- `stock_qty` không âm.

**Bằng chứng:** Bảng mã HTTP, kết quả truy vấn.

**Dọn dẹp:** Testcontainers tự xóa.

<a id="tc-com-0203"></a>

#### TC-COM-02.03 · Một dòng vượt tồn thì cả đơn không được tạo

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-02 |
| Requirement_IDs | FR-COM-001 | Acceptance Criteria | FR-COM-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `GOI-A` còn 5, `GOI-B` còn 1.

**Test_Data**

- 1 × `GOI-A` và 2 × `GOI-B`.

**Test_Steps**

1. Gửi `POST /api/v1/orders`.
2. Đọc đơn và tồn kho.

**Expected_Result**

- Trả `409`. Không có đơn, không có dòng chi tiết mới.
- Tồn kho vẫn 5 và 1.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Không cần.

<a id="tc-com-0204"></a>

#### TC-COM-02.04 · Hết hàng khi khách đang xem giỏ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-02 |
| Requirement_IDs | FR-COM-001;UI-009 | Acceptance Criteria | FR-COM-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | USABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `TK-A` có 1 × `GOI-B` trong giỏ. `GOI-B` còn 1.

**Test_Data**

- `TK-B` mua mất bộ cuối.

**Test_Steps**

1. `TK-B` đặt đơn thành công.
2. `TK-A` bấm đặt đơn.

**Expected_Result**

- `TK-A` thấy câu báo hết hàng, nêu số còn lại là 0. Giỏ không bị mất các món khác.
- Không có đơn mới của `TK-A`.

**Bằng chứng:** Ảnh web.

**Dọn dẹp:** Xóa đơn, trả kho.

<a id="tc-com-03"></a>

### TC-COM-03: Phiếu bảo hành và dòng thời gian

Yêu cầu: `FR-COM-002`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-com-0301"></a>

#### TC-COM-03.01 · Gửi phiếu bảo hành cho thiết bị của mình

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-03 |
| Requirement_IDs | FR-COM-002 | Acceptance Criteria | FR-COM-002: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `SN-01` đã giao cho `TK-A`, đơn `INSTALLED`, còn hạn bảo hành.

**Test_Data**

- `{"deviceSerial":"SN-01","type":"WARRANTY","description":"Kenh pH bao loi dau do tu sang nay"}`.

**Test_Steps**

1. Gửi `POST /api/v1/tickets`.
2. Đọc phiếu mới nhất trong `commerce_ops_schema.service_tickets`.

**Expected_Result**

- Trả `201`.
- 1 dòng mới: `logical_customer_id` = `TK-A`, `device_id` là thiết bị `SN-01`, `ticket_type` = `WARRANTY`, `status` = `OPEN`.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Xóa phiếu.

**Ghi chú:** Hợp đồng không có thân cho `201` nên chưa lấy được mã phiếu từ API ([V-47](../TEST-PLAN.md#v-47)).

<a id="tc-com-0302"></a>

#### TC-COM-03.02 · Không gửi được phiếu cho thiết bị của người khác

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-03 |
| Requirement_IDs | FR-COM-002;NFR-SEC-002 | Acceptance Criteria | FR-COM-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `SN-01` thuộc `TK-A`.

**Test_Data**

- A: `TK-B` gửi phiếu cho `SN-01`. B: `TK-A` gửi phiếu cho serial `SN-KHONG-CO`. C: không có JWT.

**Test_Steps**

1. Gửi `POST /api/v1/tickets` với từng biến thể.

**Expected_Result**

- A trả `403`. B trả `422` hoặc `404`. C trả `401`.
- Thông báo của A không lộ chủ thiết bị. Không có phiếu mới.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Không cần.

**Ghi chú:** Hợp đồng khai báo cả `404` và `422` nhưng không nói mã nào dùng cho serial không tồn tại ([V-47](../TEST-PLAN.md#v-47)). Ghi mã thực tế.

<a id="tc-com-0303"></a>

#### TC-COM-03.03 · Từ chối phiếu thiếu mô tả hoặc sai loại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-03 |
| Requirement_IDs | FR-COM-002 | Acceptance Criteria | FR-COM-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `SN-01` thuộc `TK-A`.

**Test_Data**

- A: thiếu `description`. B: `description` rỗng. C: `type` = `REFUND`. D: thiếu `deviceSerial`.

**Test_Steps**

1. Gửi `POST /api/v1/tickets` với từng biến thể.

**Expected_Result**

- Cả bốn trả `422`, lỗi nêu trường sai. Không có phiếu mới.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Không cần.

<a id="tc-com-0304"></a>

#### TC-COM-03.04 · Biên hạn bảo hành

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-03 |
| Requirement_IDs | FR-COM-002 | Acceptance Criteria | FR-COM-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- [V-51](../TEST-PLAN.md#v-51) đã chốt số tháng bảo hành là `N`. Đồng hồ giả. `SN-01` nghiệm thu ngày `G`.

**Test_Data**

- Ngày gửi phiếu: `G + N tháng − 1 ngày`, đúng ngày hết hạn, `+ 1 ngày`.

**Test_Steps**

1. Gửi phiếu `WARRANTY` ở từng ngày.

**Expected_Result**

- Trước hạn: phiếu được ghi là còn bảo hành.
- Sau hạn: CHƯA XÁC ĐỊNH là từ chối hay nhận và ghi hết bảo hành.
- Giá trị `N` và cách tính ngày cuối: CHƯA XÁC ĐỊNH.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Testcontainers tự xóa.

**Ghi chú:** [V-51](../TEST-PLAN.md#v-51).

<a id="tc-com-0305"></a>

#### TC-COM-03.05 · Phiếu tự đính kèm chẩn đoán gần nhất

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-03 |
| Requirement_IDs | FR-COM-002 | Acceptance Criteria | FR-COM-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Thiết bị của `SN-01` đang Offline, heartbeat cuối 10:00, `fwVersion` = `v1.0.0`.

**Test_Data**

- 1 phiếu `MAINTENANCE`.

**Test_Steps**

1. Gửi phiếu.
2. Mở phiếu ở cổng bảo trì.

**Expected_Result**

- Phiếu có trạng thái heartbeat (Offline, 10:00) và phiên bản `v1.0.0`.
- Nơi lưu và cách `svc-commerce-ops` lấy hai số này: CHƯA XÁC ĐỊNH.

**Bằng chứng:** Ảnh phiếu.

**Dọn dẹp:** Xóa phiếu.

**Ghi chú:** [V-47](../TEST-PLAN.md#v-47). Yêu cầu ở [SRS:1133](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1133).

<a id="tc-com-0306"></a>

#### TC-COM-03.06 · Khách xem được mọi cập nhật của kỹ thuật viên

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-03 |
| Requirement_IDs | FR-COM-002;UI-009 | Acceptance Criteria | FR-COM-002: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `TK-A` có 1 phiếu bảo hành `SN-01`. `TK-MNT` được phân công.

**Test_Data**

- `TK-MNT` lần lượt nhận phiếu, ghi chẩn đoán, hoàn tất.

**Test_Steps**

1. Sau mỗi thao tác của kỹ thuật viên, `TK-A` mở dòng thời gian của phiếu.

**Expected_Result**

- Dòng thời gian có đủ các mốc: tạo phiếu và 3 lần cập nhật, đúng thứ tự, có giờ.
- Trạng thái cuối khớp cổng bảo trì.

**Bằng chứng:** Ảnh hai phía sau từng bước.

**Dọn dẹp:** Xóa phiếu.

**Ghi chú:** Hợp đồng chưa có endpoint xem phiếu ([V-47](../TEST-PLAN.md#v-47)).

<a id="tc-com-0307"></a>

#### TC-COM-03.07 · Ảnh đính kèm quá dung lượng hoặc sai loại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-COM-03 |
| Requirement_IDs | FR-COM-002 | Acceptance Criteria | FR-COM-002: Quy tắc |
| Test_Level | SYSTEM | Test_Type | USABILITY;SECURITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- [V-47](../TEST-PLAN.md#v-47) đã chốt dung lượng tối đa `M` và loại ảnh cho phép.

**Test_Data**

- Ảnh JPG bằng `M`, `M + 1 byte`, tệp `.exe` đổi tên thành `.jpg`.

**Test_Steps**

1. Đính kèm từng tệp vào form phiếu, bấm gửi.

**Expected_Result**

- Tệp bằng `M`: gửi được.
- Tệp vượt `M`: form báo lỗi trước khi gửi, nêu mức tối đa.
- Tệp giả ảnh: bị từ chối ở máy chủ.
- Giá trị `M`: CHƯA XÁC ĐỊNH.

**Bằng chứng:** Ảnh form, tab Network.

**Dọn dẹp:** Xóa phiếu và tệp.

**Ghi chú:** [V-47](../TEST-PLAN.md#v-47).
