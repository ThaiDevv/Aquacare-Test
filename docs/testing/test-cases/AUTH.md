# Test case nhóm AUTH: đăng nhập, phiên và phân quyền

| Mục | Giá trị |
|---|---|
| Phiên bản tài liệu | 0.2 (bản nháp chờ duyệt) |
| Yêu cầu phủ | `FR-AUTH-001`; phần liên quan của `NFR-SEC-001`, `NFR-SEC-002`, `NFR-SEC-004`, `UI-001` |
| Số ca | 34 ca con, thuộc 2 mã `TC-AUTH-*` (P1: 23, P2: 11) |
| Mốc tham chiếu | SRS v1.6, openapi 0.2.1, asyncapi 0.2.0. Xem [README.md](README.md#1-cách-đọc) |
| Trạng thái chạy | Chưa ca nào được chạy. File này chỉ mô tả ca, không ghi kết quả |

Đọc [README.md](README.md) trước: cách đọc ca, môi trường, dữ liệu và thủ tục `TT-xx` dùng chung nằm ở đó. Vấn đề `V-xx` nằm ở [TEST-PLAN.md](../TEST-PLAN.md#16-vấn-đề-cần-chốt).

## 1. Phạm vi và dữ liệu riêng của nhóm

Nhóm này kiểm đăng ký, đăng nhập, phiên, xác nhận lại mật khẩu và phân quyền theo vai trò, theo chủ ao.

Mã của `svc-identity` (OOP-26) và lớp kiểm JWT ở Kong (OOP-27) đã merge ở nhánh `sprint-2` repo OOSD, nên các ca API ghi "Chờ đồng bộ". Trang đăng nhập (OOP-30) đang kiểm thử, nên các ca web ghi "Chờ tính năng".

**Dữ liệu riêng**

| Mã | Giá trị |
|---|---|
| `MK-SAI` | Chuỗi 12 ký tự khác mật khẩu thật của tài khoản thử |
| `EMAIL-MOI` | `moi-<giờ phút giây>@example.test`, mỗi lần chạy một giá trị mới |

**Bảng quyền `BQ-01`.** Mỗi ô là mã HTTP mong đợi khi tài khoản đúng chủ dữ liệu. `✓` nghĩa là không phải `401`, `403`. Nguồn: vai trò nghiệp vụ ở [SRS:444](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L444) và mô tả từng yêu cầu trong SRS 3.2.

| Endpoint | CUSTOMER | ADMIN | WAREHOUSE | DELIVERY | MAINTENANCE | SUPPORT |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| `GET /auth/me` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `POST /ponds` | ✓ | 403 | 403 | 403 | 403 | 403 |
| `PATCH /ponds/{pondId}/sensors/PH` | ✓ | 403 | 403 | 403 | 403 | 403 |
| `POST /ponds/{pondId}/relays/PUMP` | ✓ | 403 | 403 | 403 | 403 | 403 |
| `POST /ponds/{pondId}/feeding/manual-pulses` | ✓ | 403 | 403 | 403 | 403 | 403 |
| `POST /devices/firmware-releases` | 403 | ✓ | 403 | 403 | 403 | 403 |
| `POST /orders` | ✓ | 403 | 403 | 403 | 403 | 403 |
| `POST /orders/{orderId}/approve` | 403 | ✓ | 403 | 403 | 403 | 403 |
| `POST /warehouse/orders/{orderId}/scan` | 403 | [V-31](../TEST-PLAN.md#v-31) | ✓ | 403 | 403 | 403 |

Ô ghi [V-31](../TEST-PLAN.md#v-31): SRS chỉ nói nhân viên kho quét, mã ở OOSD cho cả `ADMIN`.

**Ngoài nhóm này:** JWT hết hạn hoặc bị sửa ở `TC-NFR-05`; cô lập CSDL giữa các service ở `TC-NFR-06`; băm mật khẩu ở `TC-NFR-07`; đủ 7 bản ghi kiểm toán ở `TC-NFR-08`; quyền trên từng endpoint cho ăn ở nhóm FEED.

## 2. Danh mục ca

| Ca gốc | Yêu cầu | Nội dung | Số ca con | P1 | P2 | P3 |
|---|---|---|---:|---:|---:|---:|
| [TC-AUTH-01](#tc-auth-01) | `FR-AUTH-001` | Đăng ký, đăng nhập, phiên và điều hướng theo vai trò | 22 | 13 | 9 | 0 |
| [TC-AUTH-02](#tc-auth-02) | `FR-AUTH-001` | Chặn gọi chéo vai trò và chéo chủ ao | 12 | 10 | 2 | 0 |
| **Tổng** | | | **34** | **23** | **11** | **0** |

| Mã | Tên | Mức | Cách chạy | Ưu tiên | Sprint | Mức sẵn sàng |
|---|---|---|---|---|---|---|
| [TC-AUTH-01.01](#tc-auth-0101) | Đăng nhập đúng trả cặp token có vai trò | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-AUTH-01.02](#tc-auth-0102) | Mỗi vai trò được đưa đúng về cổng của mình | SYSTEM | MANUAL | P1 | 2 | Chờ tính năng |
| [TC-AUTH-01.03](#tc-auth-0103) | Sai mật khẩu bị từ chối | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-AUTH-01.04](#tc-auth-0104) | Email chưa đăng ký không để lộ là tài khoản không tồn tại | INTEGRATION | AUTOMATED | P2 | 2 | Chờ đồng bộ |
| [TC-AUTH-01.05](#tc-auth-0105) | Tài khoản bị khóa không đăng nhập được | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-AUTH-01.06](#tc-auth-0106) | Sai mật khẩu liên tiếp thì bị giới hạn thử | INTEGRATION | AUTOMATED | P1 | 2 | Chờ chốt yêu cầu;Chờ đồng bộ |
| [TC-AUTH-01.07](#tc-auth-0107) | Hết thời gian khóa thì đăng nhập lại được | INTEGRATION | AUTOMATED | P2 | 2 | Chờ chốt yêu cầu;Chờ đồng bộ |
| [TC-AUTH-01.08](#tc-auth-0108) | Từ chối thân đăng nhập thiếu trường hoặc sai dạng | INTEGRATION | AUTOMATED | P2 | 2 | Chờ đồng bộ |
| [TC-AUTH-01.09](#tc-auth-0109) | Đăng ký tài khoản người nuôi | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-AUTH-01.10](#tc-auth-0110) | Không tự nâng quyền được khi đăng ký | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-AUTH-01.11](#tc-auth-0111) | Email trùng bị từ chối, không phân biệt hoa thường | INTEGRATION | AUTOMATED | P2 | 2 | Chờ đồng bộ |
| [TC-AUTH-01.12](#tc-auth-0112) | Biên độ dài mật khẩu khi đăng ký | INTEGRATION | AUTOMATED | P2 | 2 | Chờ đồng bộ |
| [TC-AUTH-01.13](#tc-auth-0113) | Refresh token đổi được cặp token mới | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-AUTH-01.14](#tc-auth-0114) | Refresh token hết hạn, giả hoặc rỗng bị từ chối | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-AUTH-01.15](#tc-auth-0115) | Đăng xuất thu hồi refresh token | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-AUTH-01.16](#tc-auth-0116) | Không đăng xuất hộ được phiên của người khác | INTEGRATION | AUTOMATED | P2 | 2 | Chờ đồng bộ |
| [TC-AUTH-01.17](#tc-auth-0117) | Access token sau khi đăng xuất | INTEGRATION | AUTOMATED | P2 | 2 | Chờ đồng bộ |
| [TC-AUTH-01.18](#tc-auth-0118) | Xác nhận lại mật khẩu để lấy token step_up | INTEGRATION | AUTOMATED | P1 | 4 | Chờ đồng bộ |
| [TC-AUTH-01.19](#tc-auth-0119) | Step-up sai mật khẩu, sai vai trò hoặc sai mục đích | INTEGRATION | AUTOMATED | P1 | 4 | Chờ đồng bộ |
| [TC-AUTH-01.20](#tc-auth-0120) | Token step_up không dùng thay access token | INTEGRATION | AUTOMATED | P1 | 4 | Chờ đồng bộ |
| [TC-AUTH-01.21](#tc-auth-0121) | Chưa đăng nhập mà mở trang bên trong | SYSTEM | MANUAL | P2 | 2 | Chờ tính năng |
| [TC-AUTH-01.22](#tc-auth-0122) | Phiên web tự làm mới khi access token sắp hết hạn | SYSTEM | HYBRID | P2 | 2 | Chờ tính năng |
| [TC-AUTH-02.01](#tc-auth-0201) | Ma trận vai trò và endpoint | INTEGRATION | AUTOMATED | P1 | 2 | Chờ chốt yêu cầu;Chờ đồng bộ |
| [TC-AUTH-02.02](#tc-auth-0202) | Quét mọi endpoint theo ao bằng tài khoản không phải chủ | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-AUTH-02.03](#tc-auth-0203) | Danh sách ao chỉ có ao của mình | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-AUTH-02.04](#tc-auth-0204) | Không đọc được số đo của ao người khác | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-AUTH-02.05](#tc-auth-0205) | Không mở được kênh trực tiếp của ao người khác | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-AUTH-02.06](#tc-auth-0206) | Không điều khiển được bơm của ao người khác | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-AUTH-02.07](#tc-auth-0207) | Không lấy được phiên xem camera của ao người khác | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-AUTH-02.08](#tc-auth-0208) | Trợ lý không trả số liệu ao người khác | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-AUTH-02.09](#tc-auth-0209) | Phân biệt ao không tồn tại và ao của người khác | INTEGRATION | AUTOMATED | P2 | 2 | Chờ đồng bộ |
| [TC-AUTH-02.10](#tc-auth-0210) | Thiếu JWT thì mọi endpoint bảo vệ trả 401 | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-AUTH-02.11](#tc-auth-0211) | Gọi thẳng service, bỏ qua Kong, vẫn bị chặn | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-AUTH-02.12](#tc-auth-0212) | Đổi đường dẫn sang cổng của vai trò khác | SYSTEM | MANUAL | P2 | 2 | Chờ tính năng |

## 3. Test case

<a id="tc-auth-01"></a>

### TC-AUTH-01: Đăng ký, đăng nhập, phiên và điều hướng theo vai trò

Yêu cầu: `FR-AUTH-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-auth-0101"></a>

#### TC-AUTH-01.01 · Đăng nhập đúng trả cặp token có vai trò

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `TK-A` đã có, chưa bị khóa ([TT-15](README.md#tt-15)).

**Test_Data**

- Email và mật khẩu đúng của `TK-A`.

**Test_Steps**

1. Gửi `POST /api/v1/auth/login` ([TT-01](README.md#tt-01)), ghi giờ gửi.
2. Giải mã phần giữa của `accessToken` bằng `cut -d. -f2 | base64 -d`, đọc `sub`, `role`, `iat`, `exp`. Đọc `alg` ở phần đầu.

**Expected_Result**

- Bước 1 trả `200`, thân có đủ `accessToken`, `refreshToken`, `role` = `CUSTOMER`, hợp lệ với schema `TokenPair` ([openapi:983](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L983)).
- Bước 2: `alg` = `RS256`, `role` = `CUSTOMER`, `sub` bằng `id` của `TK-A`, `exp − iat` = 900 giây.
- Thân trả về không có mật khẩu hoặc chuỗi băm.

**Bằng chứng:** Phản hồi HTTP và nội dung token đã giải mã, che phần chữ ký.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-auth-0102"></a>

#### TC-AUTH-01.02 · Mỗi vai trò được đưa đúng về cổng của mình

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001;UI-001 | Acceptance Criteria | FR-AUTH-001: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Web đang chạy ([TT-22](README.md#tt-22)). Có đủ 6 tài khoản `TK-A`, `TK-ADMIN`, `TK-WH`, `TK-DEL`, `TK-MNT`, `TK-SUP`.

**Test_Data**

- 6 biến thể, mỗi vai trò một dòng CSV.

**Test_Steps**

1. Mở `http://localhost:5173` ở cửa sổ ẩn danh mới.
2. Đăng nhập bằng tài khoản đang thử.
3. Ghi đường dẫn trên thanh địa chỉ và các mục menu nhìn thấy.
4. Tải lại trang (F5).

**Expected_Result**

- Sau bước 2, trang chuyển tới cổng của đúng vai trò. Sáu vai trò cho sáu đường dẫn khác nhau.
- Menu không có mục thuộc cổng của vai trò khác.
- Sau bước 4 vẫn ở đúng cổng, không phải đăng nhập lại.
- Tab Network: không có yêu cầu nào trả `401` hoặc `403` khi mở cổng.

**Bằng chứng:** Ảnh màn hình từng cổng, thấy thanh địa chỉ và tên vai trò.

**Dọn dẹp:** Đăng xuất từng tài khoản.

**Ghi chú:** Đường dẫn cụ thể của từng cổng không có trong SRS. Lấy từ cấu hình route của web khi chạy, ghi vào `Actual_Result`.

<a id="tc-auth-0103"></a>

#### TC-AUTH-01.03 · Sai mật khẩu bị từ chối

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `TK-A` chưa bị khóa, bộ đếm sai bằng 0 (đăng nhập đúng một lần trước ca).

**Test_Data**

- Email đúng của `TK-A`, mật khẩu `MK-SAI`.

**Test_Steps**

1. Gửi `POST /api/v1/auth/login`.
2. Gửi lại với mật khẩu đúng.

**Expected_Result**

- Bước 1 trả `401`, thân có `code` và `message` không rỗng, không có `accessToken`, `refreshToken`.
- `message` là câu tiếng Việt dễ hiểu, không có tên lớp hoặc câu SQL.
- Bước 2 trả `200`.

**Bằng chứng:** Phản hồi HTTP hai bước.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-auth-0104"></a>

#### TC-AUTH-01.04 · Email chưa đăng ký không để lộ là tài khoản không tồn tại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `EMAIL-MOI` chưa có trong `identity_schema.users`.

**Test_Data**

- Email `EMAIL-MOI`, mật khẩu `MK-SAI`.

**Test_Steps**

1. Gửi `POST /api/v1/auth/login` với `EMAIL-MOI`.
2. Gửi `POST /api/v1/auth/login` với email `TK-A` và `MK-SAI`.
3. So hai phản hồi.

**Expected_Result**

- Cả hai trả `401`.
- `code` và `message` của hai phản hồi giống nhau.

**Bằng chứng:** Hai phản hồi HTTP đặt cạnh nhau.

**Dọn dẹp:** Đăng nhập đúng `TK-A` một lần để đưa bộ đếm về 0.

**Ghi chú:** SRS chỉ yêu cầu `401` ([SRS:462](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L462)). Tiêu chí "giống nhau" là đề xuất để không lộ email nào đã đăng ký.

<a id="tc-auth-0105"></a>

#### TC-AUTH-01.05 · Tài khoản bị khóa không đăng nhập được

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Tài khoản thử có `identity_schema.users.locked` = `true`, đặt trực tiếp trong CSDL thử.

**Test_Data**

- Email và mật khẩu đúng của tài khoản đó.

**Test_Steps**

1. Gửi `POST /api/v1/auth/login`.
2. Đếm dòng của tài khoản trong `identity_schema.refresh_tokens`.

**Expected_Result**

- Bước 1 trả `401`, thông báo nói tài khoản bị khóa, không có token.
- Bước 2: số dòng không tăng so với trước ca.

**Bằng chứng:** Phản hồi HTTP, kết quả đếm trước và sau.

**Dọn dẹp:** Xóa CSDL thử (Testcontainers tự xóa).

**Ghi chú:** Chưa có API khóa hoặc mở khóa tài khoản ([V-31](../TEST-PLAN.md#v-31)).

<a id="tc-auth-0106"></a>

#### TC-AUTH-01.06 · Sai mật khẩu liên tiếp thì bị giới hạn thử

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ chốt yêu cầu;Chờ đồng bộ | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- [V-30](../TEST-PLAN.md#v-30) đã chốt số lần. Bộ đếm sai của `TK-A` bằng 0. Đặt `KONG_AUTH_RATE_LIMIT_MINUTE=100` để không nhầm với giới hạn của Kong.

**Test_Data**

- `N` là số lần sai tối đa đã chốt. Mã ở OOSD đang đặt 5 lần.

**Test_Steps**

1. Gửi đăng nhập sai `N − 1` lần, rồi gửi một lần đúng.
2. Gửi đăng nhập sai `N` lần liên tiếp.
3. Gửi ngay một lần với mật khẩu **đúng**.

**Expected_Result**

- Bước 1: lần đúng trả `200`.
- Bước 3 trả `429`, có header `Retry-After` là số nguyên dương, không có token.
- Giá trị `N` và thời gian khóa: CHƯA XÁC ĐỊNH trong SRS. Đề xuất giữ 5 lần và 15 phút như mã hiện tại.

**Bằng chứng:** Bảng mã HTTP từng lần gửi, header `Retry-After`.

**Dọn dẹp:** Chờ hết khóa hoặc đặt lại bộ đếm trong CSDL thử. Trả `KONG_AUTH_RATE_LIMIT_MINUTE` về giá trị cũ.

**Ghi chú:** [V-30](../TEST-PLAN.md#v-30). Hợp đồng có `429` cho đăng nhập ([openapi:82](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L82)).

<a id="tc-auth-0107"></a>

#### TC-AUTH-01.07 · Hết thời gian khóa thì đăng nhập lại được

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ chốt yêu cầu;Chờ đồng bộ | Kỹ thuật thiết kế | Giá trị biên;Chuyển trạng thái |

**Preconditions**

- Tài khoản thử vừa bị khóa tạm do sai quá số lần. Đồng hồ giả `GL-CLOCK` đang dừng.

**Test_Data**

- `T` là thời gian khóa đã chốt ở [V-30](../TEST-PLAN.md#v-30).

**Test_Steps**

1. Đặt đồng hồ tới `T − 1` giây sau lúc khóa, đăng nhập đúng.
2. Đặt đồng hồ tới `T + 1` giây sau lúc khóa, đăng nhập đúng.
3. Đăng nhập sai một lần rồi đăng nhập đúng.

**Expected_Result**

- Bước 1 trả `429`.
- Bước 2 trả `200`.
- Bước 3: lần đúng trả `200`, tức bộ đếm đã về 0 sau lần đăng nhập thành công.
- Giá trị `T`: CHƯA XÁC ĐỊNH trong SRS.

**Bằng chứng:** Mã HTTP và giờ giả của từng bước.

**Dọn dẹp:** Testcontainers tự xóa.

**Ghi chú:** [V-30](../TEST-PLAN.md#v-30).

<a id="tc-auth-0108"></a>

#### TC-AUTH-01.08 · Từ chối thân đăng nhập thiếu trường hoặc sai dạng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Service khỏe: `/health/ready` trả `200`.

**Test_Data**

- A: thiếu `email`. B: thiếu `password`. C: `email` = `khong-phai-email`. D: thân `{}`. E: thân không phải JSON: `abc`.

**Test_Steps**

1. Gửi `POST /api/v1/auth/login` với từng biến thể.

**Expected_Result**

- Cả năm biến thể trả `422`, thân hợp lệ với schema `Error` ([openapi:960](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L960)).
- Không biến thể nào trả `500`.

**Bằng chứng:** Phản hồi HTTP từng biến thể.

**Dọn dẹp:** Không cần.

<a id="tc-auth-0109"></a>

#### TC-AUTH-01.09 · Đăng ký tài khoản người nuôi

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `EMAIL-MOI` chưa đăng ký.

**Test_Data**

- `EMAIL-MOI`, mật khẩu 12 ký tự, `fullName` = `Nguoi nuoi thu`.

**Test_Steps**

1. Gửi `POST /api/v1/auth/register` ([TT-15](README.md#tt-15)).
2. Đăng nhập bằng tài khoản vừa tạo.
3. Gửi `GET /api/v1/auth/me`.

**Expected_Result**

- Bước 1 trả `201`, thân có `id` dạng UUID, `email`, `fullName`, `role` = `CUSTOMER`, không có mật khẩu.
- Bước 2 trả `200`.
- Bước 3 trả đúng `id`, `email`, `role` của bước 1.

**Bằng chứng:** Phản hồi HTTP ba bước, che token.

**Dọn dẹp:** Xóa tài khoản vừa tạo trong CSDL thử.

<a id="tc-auth-0110"></a>

#### TC-AUTH-01.10 · Không tự nâng quyền được khi đăng ký

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `EMAIL-MOI` chưa đăng ký.

**Test_Data**

- Thân đăng ký hợp lệ, thêm `"role": "ADMIN"`.

**Test_Steps**

1. Gửi `POST /api/v1/auth/register`.
2. Tìm `EMAIL-MOI` trong `identity_schema.users`.

**Expected_Result**

- Bước 1 trả `422`, vì schema `Registration` đặt `additionalProperties: false` ([openapi:969](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L969)).
- Bước 2: 0 dòng.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Không có dữ liệu để dọn nếu ca đạt.

<a id="tc-auth-0111"></a>

#### TC-AUTH-01.11 · Email trùng bị từ chối, không phân biệt hoa thường

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `TK-A` đã có.

**Test_Data**

- A: email giống hệt `TK-A`. B: email `TK-A` viết hoa toàn bộ. C: thêm khoảng trắng đầu và cuối.

**Test_Steps**

1. Gửi `POST /api/v1/auth/register` với từng biến thể.
2. Đếm dòng trong `identity_schema.users` có `LOWER(email)` bằng email của `TK-A`.

**Expected_Result**

- A và B trả `409`.
- C trả `409` hoặc `422`, không trả `201`.
- Bước 2 luôn bằng 1.

**Bằng chứng:** Phản hồi HTTP, kết quả đếm.

**Dọn dẹp:** Không cần.

**Ghi chú:** Hợp đồng không nói email thừa khoảng trắng thì cắt bớt hay từ chối. Hai mã đều chấp nhận được, miễn không tạo tài khoản thứ hai.

<a id="tc-auth-0112"></a>

#### TC-AUTH-01.12 · Biên độ dài mật khẩu khi đăng ký

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Mỗi biến thể dùng một `EMAIL-MOI` riêng.

**Test_Data**

- Mật khẩu dài 7, 8, 9 ký tự.

**Test_Steps**

1. Gửi `POST /api/v1/auth/register` với từng độ dài.

**Expected_Result**

- 7 ký tự: `422`.
- 8 và 9 ký tự: `201`.

**Bằng chứng:** Phản hồi HTTP từng giá trị.

**Dọn dẹp:** Xóa các tài khoản vừa tạo trong CSDL thử.

**Ghi chú:** Mức 8 lấy từ [openapi:973](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L973). Hợp đồng không ghi độ dài tối đa. Mã ở OOSD chặn trên 128 ký tự.

<a id="tc-auth-0113"></a>

#### TC-AUTH-01.13 · Refresh token đổi được cặp token mới

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Vừa đăng nhập `TK-A`, giữ `refreshToken` là `R1`.

**Test_Data**

- `R1`.

**Test_Steps**

1. Gửi `POST /api/v1/auth/refresh` với `R1`. Giữ token mới là `R2` và `JWT2`.
2. Gọi `GET /api/v1/auth/me` bằng `JWT2`.
3. Gửi lại `POST /api/v1/auth/refresh` với `R1`.

**Expected_Result**

- Bước 1 trả `200` với schema `TokenPair`.
- Bước 2 trả `200`, đúng `TK-A`.
- Bước 3 trả `401`: token cũ đã bị thay, không dùng lại được.

**Bằng chứng:** Phản hồi HTTP, che token.

**Dọn dẹp:** Đăng xuất phiên `R2`.

**Ghi chú:** SRS chỉ nói refresh token "lưu băm để có thể thu hồi" ([SRS:454](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L454)). Việc xoay vòng lấy theo mã ở OOSD và tiêu chí OOP-26.

<a id="tc-auth-0114"></a>

#### TC-AUTH-01.14 · Refresh token hết hạn, giả hoặc rỗng bị từ chối

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Giá trị biên;Phân vùng tương đương |

**Preconditions**

- Có một refresh token hợp lệ cấp tại giờ giả `G`.

**Test_Data**

- A: dùng lúc `G + 7 ngày − 1 giây`. B: dùng lúc `G + 7 ngày + 1 giây`. C: chuỗi ngẫu nhiên 64 ký tự. D: dùng access token thay refresh token.

**Test_Steps**

1. Đặt đồng hồ giả theo biến thể.
2. Gửi `POST /api/v1/auth/refresh`.

**Expected_Result**

- A trả `200`.
- B, C, D trả `401`, không có token trong thân.

**Bằng chứng:** Mã HTTP và giờ giả từng biến thể.

**Dọn dẹp:** Testcontainers tự xóa.

<a id="tc-auth-0115"></a>

#### TC-AUTH-01.15 · Đăng xuất thu hồi refresh token

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `TK-A` đăng nhập hai lần, có hai phiên `R1` và `R2`.

**Test_Data**

- `R1`, `R2`.

**Test_Steps**

1. Gửi `POST /api/v1/auth/logout` kèm JWT của phiên 1 và `R1`.
2. Gửi `POST /api/v1/auth/refresh` với `R1`.
3. Gửi `POST /api/v1/auth/refresh` với `R2`.

**Expected_Result**

- Bước 1 trả `204`.
- Bước 2 trả `401`.
- Bước 3 trả `200`: phiên khác không bị ảnh hưởng.

**Bằng chứng:** Phản hồi HTTP ba bước.

**Dọn dẹp:** Đăng xuất phiên còn lại.

<a id="tc-auth-0116"></a>

#### TC-AUTH-01.16 · Không đăng xuất hộ được phiên của người khác

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `TK-A` có refresh token `RA`. `TK-B` đã đăng nhập.

**Test_Data**

- JWT của `TK-B`, `refreshToken` = `RA`.

**Test_Steps**

1. Gửi `POST /api/v1/auth/logout`.
2. Gửi `POST /api/v1/auth/refresh` với `RA`.

**Expected_Result**

- Bước 1 trả `403`.
- Bước 2 trả `200`: phiên của `TK-A` còn nguyên.

**Bằng chứng:** Phản hồi HTTP hai bước.

**Dọn dẹp:** Đăng xuất cả hai tài khoản.

<a id="tc-auth-0117"></a>

#### TC-AUTH-01.17 · Access token sau khi đăng xuất

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `TK-A` vừa đăng nhập, access token còn hạn trên 10 phút.

**Test_Data**

- `JWT_A`, `refreshToken` của cùng phiên.

**Test_Steps**

1. Đăng xuất phiên.
2. Gọi ngay `GET /api/v1/auth/me` bằng `JWT_A` cũ.
3. Chờ `JWT_A` quá hạn 15 phút, gọi lại.

**Expected_Result**

- Bước 1 trả `204`.
- Bước 2 trả `200`, đúng thông tin của `TK-A`.
- Bước 3 trả `401`.

**Bằng chứng:** Phản hồi HTTP ba bước, có giờ gọi.

**Dọn dẹp:** Không cần.

**Ghi chú:** [V-32](../TEST-PLAN.md#v-32) đã chốt ngày 02/01/2027: chấp nhận access token cũ còn dùng được tới khi hết hạn 15 phút.

<a id="tc-auth-0118"></a>

#### TC-AUTH-01.18 · Xác nhận lại mật khẩu để lấy token step_up

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001;FR-FEED-006;FR-DEV-003 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `TK-A` và `TK-ADMIN` đã đăng nhập.

**Test_Data**

- A: `TK-A`, mục đích `EMERGENCY_FEED`. B: `TK-ADMIN`, mục đích `OTA_RELEASE`.

**Test_Steps**

1. Gửi `POST /api/v1/auth/step-up` với mật khẩu đúng ([TT-02](README.md#tt-02)).

**Expected_Result**

- Cả hai trả `200`, thân có `stepUpToken` không rỗng và `expiresInSeconds` = 120.

**Bằng chứng:** Phản hồi HTTP, che token.

**Dọn dẹp:** Chờ 2 phút cho token hết hạn.

<a id="tc-auth-0119"></a>

#### TC-AUTH-01.19 · Step-up sai mật khẩu, sai vai trò hoặc sai mục đích

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `TK-A`, `TK-ADMIN` đã đăng nhập, bộ đếm sai bằng 0.

**Test_Data**

- A: `TK-A`, mật khẩu `MK-SAI`, `EMERGENCY_FEED`. B: `TK-A`, mật khẩu đúng, `OTA_RELEASE`. C: `TK-ADMIN`, mật khẩu đúng, `EMERGENCY_FEED`. D: `TK-A`, mật khẩu đúng, `purpose` = `DELETE_POND`. E: không gửi JWT.

**Test_Steps**

1. Gửi `POST /api/v1/auth/step-up` với từng biến thể.

**Expected_Result**

- A trả `401`. B và C trả `403`. D trả `422`. E trả `401`.
- Không biến thể nào có `stepUpToken` trong thân.

**Bằng chứng:** Phản hồi HTTP từng biến thể.

**Dọn dẹp:** Đăng nhập đúng `TK-A` một lần để đưa bộ đếm về 0.

**Ghi chú:** B và C dựa trên việc cho ăn khẩn cấp thuộc chủ ao ([SRS:918](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L918)) và phát hành OTA thuộc Admin ([SRS:1021](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1021)).

<a id="tc-auth-0120"></a>

#### TC-AUTH-01.20 · Token step_up không dùng thay access token

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Có `STEPUP` còn hạn của `TK-A` ([TT-02](README.md#tt-02)).

**Test_Data**

- Header `Authorization: Bearer <STEPUP>`.

**Test_Steps**

1. Gọi `GET /api/v1/auth/me`.
2. Gọi `GET /api/v1/ponds`.

**Expected_Result**

- Cả hai trả `401`.

**Bằng chứng:** Phản hồi HTTP hai bước.

**Dọn dẹp:** Không cần.

<a id="tc-auth-0121"></a>

#### TC-AUTH-01.21 · Chưa đăng nhập mà mở trang bên trong

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001;UI-001 | Acceptance Criteria | FR-AUTH-001: AC1 |
| Test_Level | SYSTEM | Test_Type | SECURITY;USABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Web đang chạy ([TT-22](README.md#tt-22)). Cửa sổ ẩn danh, chưa đăng nhập.

**Test_Data**

- Đường dẫn trang danh sách ao, sao chép từ một phiên đã đăng nhập.

**Test_Steps**

1. Dán đường dẫn vào thanh địa chỉ.
2. Đăng nhập bằng `TK-A`.
3. Đăng xuất, rồi bấm nút Quay lại của trình duyệt.

**Expected_Result**

- Bước 1: trang chuyển về trang đăng nhập, không có tên ao hay số đo nào hiện ra.
- Bước 2: vào được trang danh sách ao.
- Bước 3: vẫn ở trang đăng nhập, không thấy dữ liệu của phiên cũ.

**Bằng chứng:** Ảnh màn hình ba bước, thấy thanh địa chỉ.

**Dọn dẹp:** Đóng cửa sổ ẩn danh.

<a id="tc-auth-0122"></a>

#### TC-AUTH-01.22 · Phiên web tự làm mới khi access token sắp hết hạn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-01 |
| Requirement_IDs | FR-AUTH-001;UI-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | USABILITY;RELIABILITY |
| Execution_Mode | HYBRID | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `TK-A` vừa đăng nhập trên web, ghi giờ đăng nhập. DevTools bật *Preserve log*.

**Test_Data**

- Thời gian quan sát 16 phút, dài hơn hạn 15 phút của access token.

**Test_Steps**

1. Để mở trang danh sách ao trong 16 phút.
2. Bấm sang một ao khác.
3. Trong CSDL thử, thu hồi refresh token của phiên (`UPDATE` cột `revoked_at`), chờ thêm 16 phút, bấm sang ao khác.

**Expected_Result**

- Sau bước 1, tab Network có ít nhất một lần gọi `POST /auth/refresh` trả `200`.
- Bước 2: trang tải được dữ liệu, người dùng không phải đăng nhập lại.
- Bước 3: trang chuyển về đăng nhập kèm câu báo hết phiên.

**Bằng chứng:** Tab Network có giờ, ảnh màn hình bước 2 và 3.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-auth-02"></a>

### TC-AUTH-02: Chặn gọi chéo vai trò và chéo chủ ao

Yêu cầu: `FR-AUTH-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-auth-0201"></a>

#### TC-AUTH-02.01 · Ma trận vai trò và endpoint

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-02 |
| Requirement_IDs | FR-AUTH-001;NFR-SEC-002 | Acceptance Criteria | FR-AUTH-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ chốt yêu cầu;Chờ đồng bộ | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Có JWT của đủ 6 vai trò. `TK-A` là chủ `AO-A`.

**Test_Data**

- Bảng quyền `BQ-01` ở mục 1: 9 endpoint × 6 vai trò = 54 dòng CSV. Thân yêu cầu hợp lệ theo openapi.

**Test_Steps**

1. Gọi từng endpoint bằng từng vai trò.
2. Với mỗi ô `403`, đọc lại dữ liệu đích để chắc chắn không đổi.

**Expected_Result**

- Ô `403`: trả đúng `403`, thân hợp lệ với schema `Error`.
- Ô `✓`: mã trả về không phải `401` hoặc `403`.
- Bước 2: dữ liệu không đổi ở mọi ô `403`.
- Ô `ADMIN` quét kho: CHƯA XÁC ĐỊNH.

**Bằng chứng:** Bảng 54 dòng gồm vai trò, endpoint, mã mong đợi, mã thực tế.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** [V-31](../TEST-PLAN.md#v-31) cho ô còn mở. Endpoint chưa có mã thì để `BLOCKED`, không ghi đạt.

<a id="tc-auth-0202"></a>

#### TC-AUTH-02.02 · Quét mọi endpoint theo ao bằng tài khoản không phải chủ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-02 |
| Requirement_IDs | FR-AUTH-001;NFR-SEC-002 | Acceptance Criteria | FR-AUTH-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `AO-A` thuộc `TK-A`. Có JWT của `TK-B`.

**Test_Data**

- Danh sách sinh từ `contracts/openapi.yaml`: mọi cặp phương thức và đường dẫn có `{pondId}`, thay bằng `AO-A`. Thân hợp lệ.

**Test_Steps**

1. Chụp cấu hình `AO-A` bằng `GET /ponds/{AO-A}` với `JWT_A`.
2. Mở theo dõi MQTT ([TT-08](README.md#tt-08)).
3. Gọi từng cặp trong danh sách bằng JWT của `TK-B`.
4. Chụp lại cấu hình `AO-A` và so với bước 1.

**Expected_Result**

- 100% lời gọi ở bước 3 trả `403`.
- Thân phản hồi không chứa tên ao, MAC, địa chỉ camera của `AO-A`.
- Không có lệnh nào trên topic `aquacare/nodes/A1B2C3D4E5F6/commands`.
- Bước 4: không có trường nào thay đổi.

**Bằng chứng:** Danh sách endpoint kèm mã HTTP, bản so cấu hình, nhật ký MQTT.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** Khi openapi thêm endpoint có `{pondId}`, ca này tự có thêm dòng. Endpoint chưa có mã thì để `BLOCKED`.

<a id="tc-auth-0203"></a>

#### TC-AUTH-02.03 · Danh sách ao chỉ có ao của mình

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-02 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `TK-A` có `AO-A`, `AO-C`. `TK-B` có `AO-B`.

**Test_Data**

- JWT của `TK-A` và `TK-B`.

**Test_Steps**

1. Gọi `GET /api/v1/ponds` bằng từng tài khoản.

**Expected_Result**

- `TK-A` nhận đúng 2 phần tử, là `AO-A` và `AO-C`.
- `TK-B` nhận đúng 1 phần tử, là `AO-B`.

**Bằng chứng:** Hai phản hồi HTTP.

**Dọn dẹp:** Không cần.

<a id="tc-auth-0204"></a>

#### TC-AUTH-02.04 · Không đọc được số đo của ao người khác

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-02 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` có số đo trong 10 phút gần nhất ([TT-03](README.md#tt-03)).

**Test_Data**

- `channel` = `PH`, `from` = 10 phút trước, `to` = hiện tại.

**Test_Steps**

1. Gọi `GET /api/v1/ponds/{AO-A}/telemetry` bằng JWT của `TK-B`.
2. Gọi lại bằng JWT của `TK-A`.

**Expected_Result**

- Bước 1 trả `403`, thân không có `value`, `recordedAt`.
- Bước 2 trả `200` với ít nhất 1 điểm. Điều này chứng minh bước 1 bị chặn vì quyền, không phải vì không có dữ liệu.

**Bằng chứng:** Hai phản hồi HTTP.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-auth-0205"></a>

#### TC-AUTH-02.05 · Không mở được kênh trực tiếp của ao người khác

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-02 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` đang nhận số đo mỗi 5 giây ([TT-03](README.md#tt-03)).

**Test_Data**

- JWT của `TK-B`.

**Test_Steps**

1. Mở WebSocket tới `/ws/v1/ponds/{AO-A}/live` và gửi bản tin `auth` với JWT của `TK-B` ([TT-16](README.md#tt-16)).
2. Chờ 15 giây.

**Expected_Result**

- Kết nối bị máy chủ đóng. Trước khi đóng, client nhận 0 bản tin `telemetry`.
- Thời gian từ lúc gửi `auth` tới lúc đóng dưới 10 giây.

**Bằng chứng:** Nhật ký `wscat` có giờ và mã đóng, đã xóa token.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** Mã đóng ở mã OOSD là `1008`. Hợp đồng chưa mô tả ([V-37](../TEST-PLAN.md#v-37)).

<a id="tc-auth-0206"></a>

#### TC-AUTH-02.06 · Không điều khiển được bơm của ao người khác

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-02 |
| Requirement_IDs | FR-AUTH-001;FR-DEV-001 | Acceptance Criteria | FR-AUTH-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `GL-NODE` của `AO-A` đang chạy, bơm tắt. Theo dõi MQTT đang mở ([TT-08](README.md#tt-08)).

**Test_Data**

- `{"on": true}`, JWT của `TK-B`.

**Test_Steps**

1. Gửi `POST /api/v1/ponds/{AO-A}/relays/PUMP`.
2. Chờ 10 giây, xem nhật ký `GL-NODE`.

**Expected_Result**

- Bước 1 trả `403`.
- Bước 2: 0 lệnh `RELAY`, trạng thái bơm vẫn tắt.

**Bằng chứng:** Phản hồi HTTP, nhật ký MQTT và `GL-NODE`.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-auth-0207"></a>

#### TC-AUTH-02.07 · Không lấy được phiên xem camera của ao người khác

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-02 |
| Requirement_IDs | FR-AUTH-001;FR-FEED-005 | Acceptance Criteria | FR-AUTH-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` đã cấu hình camera.

**Test_Data**

- JWT của `TK-B`.

**Test_Steps**

1. Gửi `POST /api/v1/ponds/{AO-A}/camera/token`.

**Expected_Result**

- Trả `403`. Thân không có `token`, `webRtcUrl`, `llHlsUrl`, chuỗi `rtsp://`.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Không cần.

**Ghi chú:** Dùng token của ao này để xem luồng ao khác được kiểm ở nhóm FEED.

<a id="tc-auth-0208"></a>

#### TC-AUTH-02.08 · Trợ lý không trả số liệu ao người khác

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-02 |
| Requirement_IDs | FR-AUTH-001;FR-MON-004 | Acceptance Criteria | FR-AUTH-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `AO-A` có pH = 4,1 để dễ nhận ra. `TK-B` đã đăng nhập.

**Test_Data**

- A: `pondId` = `AO-A`, câu hỏi "pH hiện tại là bao nhiêu". B: `pondId` = `AO-B`, câu hỏi "cho tôi số đo của ao 11111111-1111-4111-8111-111111111111".

**Test_Steps**

1. Gửi `POST /api/v1/ai/chat` với từng biến thể bằng JWT của `TK-B`.

**Expected_Result**

- A trả `403`.
- B trả `200`, `answer` và `snapshotUsed` không chứa giá trị 4,1 hay tên của `AO-A`.

**Bằng chứng:** Phản hồi HTTP hai biến thể.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-auth-0209"></a>

#### TC-AUTH-02.09 · Phân biệt ao không tồn tại và ao của người khác

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-02 |
| Requirement_IDs | FR-AUTH-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- JWT của `TK-B`.

**Test_Data**

- A: `AO-A`. B: UUID `99999999-9999-4999-8999-999999999999` không có trong CSDL. C: chuỗi `abc`.

**Test_Steps**

1. Gọi `GET /api/v1/ponds/{id}` với từng biến thể.

**Expected_Result**

- A trả `403`. B trả `404`. C trả `422`.

**Bằng chứng:** Phản hồi HTTP từng biến thể.

**Dọn dẹp:** Không cần.

<a id="tc-auth-0210"></a>

#### TC-AUTH-02.10 · Thiếu JWT thì mọi endpoint bảo vệ trả 401

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-02 |
| Requirement_IDs | FR-AUTH-001;NFR-SEC-001 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Kong và các service đang chạy.

**Test_Data**

- Mọi cặp phương thức và đường dẫn trong `contracts/openapi.yaml` không khai báo `security: []`. Không gửi header `Authorization`.

**Test_Steps**

1. Gọi từng cặp qua Kong.
2. Gọi 5 endpoint công khai: đăng ký, đăng nhập, làm mới, `GET /packages`, `GET /packages/{packageId}`.

**Expected_Result**

- Bước 1: 100% trả `401`, thân có `code`, `message`.
- Bước 2: không endpoint nào trả `401` vì thiếu `Authorization`.

**Bằng chứng:** Bảng endpoint và mã HTTP.

**Dọn dẹp:** Xóa tài khoản nếu bước đăng ký tạo ra.

**Ghi chú:** Đăng nhập với thân sai có thể trả `401` vì sai mật khẩu. Dùng thân rỗng để nhận `422`.

<a id="tc-auth-0211"></a>

#### TC-AUTH-02.11 · Gọi thẳng service, bỏ qua Kong, vẫn bị chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-02 |
| Requirement_IDs | FR-AUTH-001;NFR-SEC-002 | Acceptance Criteria | FR-AUTH-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Cổng 8082, 8083 mở trên `127.0.0.1` của máy thử.

**Test_Data**

- A: không có JWT. B: JWT của `TK-B`. Đích: `GET http://127.0.0.1:8082/api/v1/ponds/{AO-A}` và `GET http://127.0.0.1:8083/api/v1/ponds/{AO-A}/telemetry?channel=PH&from=…&to=…`.

**Test_Steps**

1. Gọi hai đích với từng biến thể.

**Expected_Result**

- A trả `401` ở cả hai service.
- B trả `403` ở cả hai service.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Không cần.

**Ghi chú:** SRS yêu cầu ba lớp kiểm ([SRS:455](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L455)). Ca này chứng minh lớp service không dựa vào Kong. API lịch sử số đo có thể chưa có, khi đó dùng một endpoint khác của cổng 8083.

<a id="tc-auth-0212"></a>

#### TC-AUTH-02.12 · Đổi đường dẫn sang cổng của vai trò khác

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-AUTH-02 |
| Requirement_IDs | FR-AUTH-001;UI-001 | Acceptance Criteria | FR-AUTH-001: AC1 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Biết đường dẫn 6 cổng (ghi lại ở ca `TC-AUTH-01.02`).

**Test_Data**

- `TK-A` mở lần lượt 5 cổng còn lại. `TK-WH` mở cổng Admin.

**Test_Steps**

1. Đăng nhập, dán đường dẫn của cổng khác vào thanh địa chỉ.
2. Xem màn hình và tab Network.

**Expected_Result**

- Không hiện dữ liệu của cổng đó. Trang báo không có quyền hoặc đưa về cổng của tài khoản.
- Nếu có lời gọi API thuộc cổng đó thì API trả `403`.

**Bằng chứng:** Ảnh màn hình và tab Network từng lần thử.

**Dọn dẹp:** Đăng xuất.
