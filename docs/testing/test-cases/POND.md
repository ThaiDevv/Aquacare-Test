# Test case nhóm POND: hồ sơ ao, bảng điều khiển, ẩn hoặc tắt cảm biến, ngưỡng cảnh báo

| Mục | Giá trị |
|---|---|
| Phiên bản tài liệu | 0.2 (bản nháp chờ duyệt) |
| Yêu cầu phủ | `FR-POND-001` đến `FR-POND-004`; phần liên quan của `FR-MON-002`, `FR-FEED-002`, `NFR-SEC-004`, `NFR-REL-004`, `UI-002` đến `UI-004` |
| Số ca | 57 ca con, thuộc 10 mã `TC-POND-*` (P1: 39, P2: 15, P3: 3) |
| Mốc tham chiếu | SRS v1.6, openapi 0.2.1, asyncapi 0.2.0. Xem [README.md](README.md#1-cách-đọc) |
| Trạng thái chạy | Chưa ca nào được chạy. File này chỉ mô tả ca, không ghi kết quả |

Đọc [README.md](README.md) trước: cách đọc ca, môi trường, dữ liệu và thủ tục `TT-xx` dùng chung nằm ở đó. Vấn đề `V-xx` nằm ở [TEST-PLAN.md](../TEST-PLAN.md#16-vấn-đề-cần-chốt).

## 1. Phạm vi và dữ liệu riêng của nhóm

Mã phần hồ sơ ao và gắn MAC (OOP-28) đã merge ở nhánh `sprint-2` repo OOSD, nên ghi "Chờ đồng bộ". Bố cục thẻ, ẩn hoặc tắt kênh, sửa ngưỡng và trang web tương ứng (OOP-37, OOP-43 đến OOP-45) chưa có mã.

**Dữ liệu riêng**

| Mã | Giá trị |
|---|---|
| `BC-01` | Bố cục 5 thẻ trên lưới: `PH` (0,0,3,2), `TDS` (3,0,3,2), `TEMP` (6,0,3,2), `LEVEL` (9,0,3,2), `PUMP` (0,2,6,2). Bốn số là `x, y, w, h` |
| `NG-A` | Ngưỡng `AO-A`: pH 6,5–8,5; nhiệt độ 26,0–32,0 |
| `NG-B` | Ngưỡng `AO-B`: pH 7,0–8,0; nhiệt độ 24,0–28,0 |

Tên `widgetType` không có trong SRS hay hợp đồng, lấy từ web khi chạy. Lưới tối đa 12 cột ([V-34](../TEST-PLAN.md#v-34)).

**Dải vật lý của từng kênh:** pH 0–14 ([SRS:397](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L397)), TDS 0–1000 ppm ([SRS:398](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L398)), nhiệt độ 0–60 °C ([SRS:399](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L399)), mực nước 0–100 % ([V-35](../TEST-PLAN.md#v-35)).

**Ngoài nhóm này:** tính lại mặt nạ khi tắt `TEMP` hoặc `PH` ở `TC-FEED-14`; gửi cảnh báo Email và Messaging ở nhóm MON; truy cập chéo ao ở `TC-AUTH-02`.

## 2. Danh mục ca

| Ca gốc | Yêu cầu | Nội dung | Số ca con | P1 | P2 | P3 |
|---|---|---|---:|---:|---:|---:|
| [TC-POND-01](#tc-pond-01) | `FR-POND-001` | Tạo và quản lý nhiều hồ sơ ao | 9 | 6 | 3 | 0 |
| [TC-POND-02](#tc-pond-02) | `FR-POND-001` | Chặn gắn trùng địa chỉ MAC | 9 | 6 | 2 | 1 |
| [TC-POND-03](#tc-pond-03) | `FR-POND-002` | Thêm, xóa, đổi cỡ, kéo thả thẻ | 6 | 4 | 2 | 0 |
| [TC-POND-04](#tc-pond-04) | `FR-POND-002` | Khôi phục bố cục | 4 | 2 | 1 | 1 |
| [TC-POND-05](#tc-pond-05) | `FR-POND-003` | Ẩn thẻ: vẫn đo, vẫn cảnh báo | 4 | 4 | 0 | 0 |
| [TC-POND-06](#tc-pond-06) | `FR-POND-003` | Tắt lấy mẫu phần cứng | 7 | 5 | 1 | 1 |
| [TC-POND-07](#tc-pond-07) | `FR-POND-003` | Tắt kênh khi bo offline, tự đồng bộ khi có mạng | 4 | 2 | 2 | 0 |
| [TC-POND-08](#tc-pond-08) | `FR-POND-004` | Ngưỡng độc lập giữa các ao và các kênh | 5 | 4 | 1 | 0 |
| [TC-POND-09](#tc-pond-09) | `FR-POND-004` | Từ chối ngưỡng sai | 5 | 2 | 3 | 0 |
| [TC-POND-10](#tc-pond-10) | `FR-POND-003` | Hộp thoại xác nhận khi tắt TEMP hoặc PH | 4 | 4 | 0 | 0 |
| **Tổng** | | | **57** | **39** | **15** | **3** |

| Mã | Tên | Mức | Cách chạy | Ưu tiên | Sprint | Mức sẵn sàng |
|---|---|---|---|---|---|---|
| [TC-POND-01.01](#tc-pond-0101) | Tạo hai ao khác loại dưới một tài khoản | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-POND-01.02](#tc-pond-0102) | Ao mới có sẵn cấu hình 4 kênh và 3 rơ-le | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-POND-01.03](#tc-pond-0103) | Bảng danh sách ao trên web: tạo ao và chuyển qua lại | SYSTEM | MANUAL | P1 | 2 | Chờ tính năng |
| [TC-POND-01.04](#tc-pond-0104) | Sửa tên, loại ao và đường dẫn camera | INTEGRATION | AUTOMATED | P2 | 2 | Chờ đồng bộ |
| [TC-POND-01.05](#tc-pond-0105) | Từ chối hồ sơ thiếu trường hoặc sai loại ao | INTEGRATION | AUTOMATED | P2 | 2 | Chờ đồng bộ |
| [TC-POND-01.06](#tc-pond-0106) | Trường không thuộc hồ sơ bị từ chối khi sửa | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-POND-01.07](#tc-pond-0107) | Xóa ao gỡ luôn liên kết bo mạch | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-POND-01.08](#tc-pond-0108) | Tạo ao phát sự kiện gắn bo và số đo vào đúng ao | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-POND-01.09](#tc-pond-0109) | Mất mạng khi đang lưu hồ sơ ao | SYSTEM | MANUAL | P2 | 2 | Chờ tính năng |
| [TC-POND-02.01](#tc-pond-0201) | Tạo ao với MAC đang gắn ở ao khác | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-POND-02.02](#tc-pond-0202) | Gắn MAC đang dùng vào ao chưa có bo | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-POND-02.03](#tc-pond-0203) | Gắn đè bo mới lên ao đang có bo | INTEGRATION | AUTOMATED | P2 | 2 | Chờ đồng bộ |
| [TC-POND-02.04](#tc-pond-0204) | Hai yêu cầu cùng lúc giành một MAC | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-POND-02.05](#tc-pond-0205) | MAC sai định dạng | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-POND-02.06](#tc-pond-0206) | MAC đúng định dạng nhưng không có trong danh mục | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-POND-02.07](#tc-pond-0207) | Thiết bị của khách khác hoặc chưa bàn giao | INTEGRATION | AUTOMATED | P1 | 5 | Chờ đồng bộ |
| [TC-POND-02.08](#tc-pond-0208) | Gỡ bo và gắn lại nhiều lần không sinh sự kiện thừa | INTEGRATION | AUTOMATED | P2 | 2 | Chờ đồng bộ |
| [TC-POND-02.09](#tc-pond-0209) | Quét mã QR để nhập MAC trên điện thoại | SYSTEM | MANUAL | P3 | 5 | Chờ tính năng;Chờ thiết bị |
| [TC-POND-03.01](#tc-pond-0301) | Thêm và gỡ thẻ trên máy tính | SYSTEM | MANUAL | P1 | 3 | Chờ tính năng |
| [TC-POND-03.02](#tc-pond-0302) | Đổi kích thước và vị trí thẻ | SYSTEM | MANUAL | P1 | 3 | Chờ tính năng |
| [TC-POND-03.03](#tc-pond-0303) | Chỉnh thẻ trên màn hình điện thoại | SYSTEM | MANUAL | P1 | 3 | Chờ tính năng |
| [TC-POND-03.04](#tc-pond-0304) | Lưu bố cục qua API đúng hợp đồng | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-03.05](#tc-pond-0305) | Từ chối thẻ có số đo sai kiểu | INTEGRATION | AUTOMATED | P2 | 3 | Chờ tính năng |
| [TC-POND-03.06](#tc-pond-0306) | Bố cục có thẻ đè nhau hoặc nằm ngoài lưới | INTEGRATION | AUTOMATED | P2 | 3 | Chờ tính năng |
| [TC-POND-04.01](#tc-pond-0401) | Tải lại trang giữ đúng bố cục từng ao | SYSTEM | HYBRID | P1 | 3 | Chờ tính năng |
| [TC-POND-04.02](#tc-pond-0402) | Đăng nhập lại ở trình duyệt khác vẫn đúng bố cục | SYSTEM | MANUAL | P1 | 3 | Chờ tính năng |
| [TC-POND-04.03](#tc-pond-0403) | Mất mạng khi đang lưu bố cục | SYSTEM | MANUAL | P2 | 3 | Chờ tính năng |
| [TC-POND-04.04](#tc-pond-0404) | Hai phiên sửa bố cục cùng lúc | SYSTEM | MANUAL | P3 | 3 | Chờ tính năng |
| [TC-POND-05.01](#tc-pond-0501) | Ẩn thẻ không phát lệnh xuống phần cứng | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-05.02](#tc-pond-0502) | Kênh đang ẩn vẫn ghi lịch sử | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-05.03](#tc-pond-0503) | Kênh đang ẩn vẫn báo vượt ngưỡng | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-05.04](#tc-pond-0504) | Ẩn thẻ trên web và hiện lại | SYSTEM | MANUAL | P1 | 3 | Chờ tính năng |
| [TC-POND-06.01](#tc-pond-0601) | Tắt kênh TDS sinh đúng một lệnh SET_MASK | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-06.02](#tc-pond-0602) | Mặt nạ đúng cho mọi tổ hợp kênh | UNIT | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-06.03](#tc-pond-0603) | Kênh đã tắt không còn số đo và không báo giả | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-06.04](#tc-pond-0604) | Bản tin cũ còn mang kênh đã tắt thì không báo động | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-06.05](#tc-pond-0605) | Bật lại kênh thì đo và so ngưỡng trở lại | INTEGRATION | AUTOMATED | P2 | 3 | Chờ tính năng |
| [TC-POND-06.06](#tc-pond-0606) | Rút đầu dò thật, tắt kênh, bo ngừng đọc | SYSTEM | MANUAL | P1 | 3 | Chờ tính năng;Chờ thiết bị |
| [TC-POND-06.07](#tc-pond-0607) | Tắt kênh khi ao chưa gắn bo | INTEGRATION | AUTOMATED | P3 | 3 | Chờ tính năng |
| [TC-POND-07.01](#tc-pond-0701) | Tắt kênh lúc offline rồi bo nối lại | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-07.02](#tc-pond-0702) | Đổi ý nhiều lần lúc offline chỉ áp dụng trạng thái cuối | INTEGRATION | AUTOMATED | P2 | 3 | Chờ tính năng |
| [TC-POND-07.03](#tc-pond-0703) | Không báo động giả trong lúc chờ đồng bộ | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-07.04](#tc-pond-0704) | Service khởi động lại khi còn lệnh chờ | INTEGRATION | AUTOMATED | P2 | 3 | Chờ tính năng |
| [TC-POND-08.01](#tc-pond-0801) | Hai ao giữ hai bộ ngưỡng khác nhau | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-08.02](#tc-pond-0802) | Cùng một số đo, chỉ ao có ngưỡng hẹp báo động | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-08.03](#tc-pond-0803) | Đổi ngưỡng có hiệu lực mà không khởi động lại | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-08.04](#tc-pond-0804) | Kênh thông báo riêng cho từng chỉ số | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-POND-08.05](#tc-pond-0805) | Đọc lại được kênh nhận thông báo đã lưu | INTEGRATION | AUTOMATED | P2 | 3 | Chờ tính năng |
| [TC-POND-09.01](#tc-pond-0901) | Ngưỡng dưới lớn hơn hoặc bằng ngưỡng trên | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-09.02](#tc-pond-0902) | Ngưỡng ngoài dải vật lý của cảm biến | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-09.03](#tc-pond-0903) | Biên ngưỡng mực nước | INTEGRATION | AUTOMATED | P2 | 3 | Chờ tính năng |
| [TC-POND-09.04](#tc-pond-0904) | Giá trị ngưỡng không phải số | INTEGRATION | AUTOMATED | P2 | 3 | Chờ tính năng |
| [TC-POND-09.05](#tc-pond-0905) | Form ngưỡng báo lỗi ngay tại ô nhập | SYSTEM | MANUAL | P2 | 3 | Chờ tính năng |
| [TC-POND-10.01](#tc-pond-1001) | Hộp thoại nêu đúng rủi ro | SYSTEM | MANUAL | P1 | 3 | Chờ tính năng |
| [TC-POND-10.02](#tc-pond-1002) | Hủy hộp thoại thì không có gì thay đổi | INTEGRATION | HYBRID | P1 | 3 | Chờ tính năng |
| [TC-POND-10.03](#tc-pond-1003) | Gọi API tắt TEMP mà chưa xác nhận | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |
| [TC-POND-10.04](#tc-pond-1004) | Xác nhận tắt PH thì ghi nhật ký kiểm toán | INTEGRATION | AUTOMATED | P1 | 3 | Chờ tính năng |

## 3. Test case

<a id="tc-pond-01"></a>

### TC-POND-01: Tạo và quản lý nhiều hồ sơ ao

Yêu cầu: `FR-POND-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-pond-0101"></a>

#### TC-POND-01.01 · Tạo hai ao khác loại dưới một tài khoản

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-01 |
| Requirement_IDs | FR-POND-001 | Acceptance Criteria | FR-POND-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `TK-A` đã đăng nhập ([TT-01](README.md#tt-01)), chưa có ao nào.

**Test_Data**

- Ao 1: `Ao RAS`, `RAS`, `MAC-1`. Ao 2: `Be uom`, `NURSERY`, `MAC-2`.

**Test_Steps**

1. Gửi `POST /api/v1/ponds` cho từng ao ([TT-21](README.md#tt-21)).
2. Gửi `GET /api/v1/ponds`.
3. Gửi `GET /api/v1/ponds/{pondId}` cho từng ao.

**Expected_Result**

- Bước 1: cả hai trả `201`, hai `id` khác nhau.
- Bước 2: đúng 2 phần tử, tên và loại ao đúng như đã gửi.
- Bước 3: mỗi ao có đúng `deviceMac` của mình và đủ 4 kênh `PH`, `TDS`, `TEMP`, `LEVEL`.

**Bằng chứng:** Phản hồi HTTP từng bước.

**Dọn dẹp:** Xóa hai ao ([TT-26](README.md#tt-26)).

<a id="tc-pond-0102"></a>

#### TC-POND-01.02 · Ao mới có sẵn cấu hình 4 kênh và 3 rơ-le

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-01 |
| Requirement_IDs | FR-POND-001 | Acceptance Criteria | FR-POND-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Vừa tạo một ao với `MAC-1`.

**Test_Data**

- 4 biến thể loại ao: `ORNAMENTAL`, `NURSERY`, `COMMERCIAL`, `RAS`.

**Test_Steps**

1. Đọc `sensors` trong `GET /ponds/{pondId}`.
2. Đếm dòng của ao trong `pond_config_schema.sensor_configs` và `pond_config_schema.actuator_configs`.

**Expected_Result**

- Bước 1: 4 kênh, mỗi kênh `isHidden` = `false`, `isSamplingEnabled` = `true`, `threshold.min` nhỏ hơn `threshold.max`, nằm trong dải vật lý ở mục 1.
- Bước 2: 4 dòng cảm biến và 3 dòng rơ-le `PUMP`, `AERATOR`, `FEEDER`.
- Số ngưỡng mặc định từng loại ao: ghi vào `Actual_Result`, không kết luận đúng sai vì SRS không có số.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Xóa ao.

**Ghi chú:** SRS chỉ yêu cầu "khởi tạo cấu hình mặc định" ([SRS:490](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L490)).

<a id="tc-pond-0103"></a>

#### TC-POND-01.03 · Bảng danh sách ao trên web: tạo ao và chuyển qua lại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-01 |
| Requirement_IDs | FR-POND-001;UI-002 | Acceptance Criteria | FR-POND-001: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL;USABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Web đang chạy ([TT-22](README.md#tt-22)). `TK-A` chưa có ao. `GL-NODE` gửi số đo cho `MAC-1` (pH 7,2) và `MAC-2` (pH 8,0).

**Test_Data**

- Ao 1: `Ao RAS`, `RAS`, `MAC-1`. Ao 2: `Be uom`, `NURSERY`, `MAC-2`.

**Test_Steps**

1. Tạo ao 1 và ao 2 trên form.
2. Chọn ao 1, đọc tên ao và số pH. Chọn ao 2, đọc lại. Lặp 5 lượt.

**Expected_Result**

- Sau bước 1, danh sách có 2 ao, không cần tải lại trang.
- Mỗi lượt ở bước 2, tên ao và pH đổi theo ao đang chọn: 7,2 với ao 1; 8,0 với ao 2.
- Không lần nào còn số đo của ao trước sau khi trang đã tải xong ao mới.

**Bằng chứng:** Ảnh màn hình hai ao, video một lượt chuyển.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-pond-0104"></a>

#### TC-POND-01.04 · Sửa tên, loại ao và đường dẫn camera

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-01 |
| Requirement_IDs | FR-POND-001 | Acceptance Criteria | FR-POND-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `TK-A` có một ao gắn `MAC-1`.

**Test_Data**

- A: `{"pondName":"Ao doi ten"}`. B: `{"pondType":"COMMERCIAL"}`. C: `{"cameraStreamUrl":"rtsp://camera.example.test/stream1"}`. D: `{"cameraStreamUrl":null}`.

**Test_Steps**

1. Gửi `PATCH /api/v1/ponds/{pondId}` lần lượt A, B, C, D.
2. Đọc lại ao sau mỗi lần.

**Expected_Result**

- Bốn lần đều trả `200`.
- Chỉ trường được gửi thay đổi. `deviceMac` giữ nguyên `MAC-1`.
- Phản hồi không trả về chuỗi `rtsp://` ở bất kỳ trường nào.

**Bằng chứng:** Phản hồi HTTP từng biến thể.

**Dọn dẹp:** Xóa ao.

**Ghi chú:** Schema `Pond` không có trường địa chỉ camera ([openapi:1044](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1044)), nên không được lộ.

<a id="tc-pond-0105"></a>

#### TC-POND-01.05 · Từ chối hồ sơ thiếu trường hoặc sai loại ao

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-01 |
| Requirement_IDs | FR-POND-001 | Acceptance Criteria | FR-POND-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `TK-A` đã đăng nhập. `MAC-1` chưa gắn.

**Test_Data**

- A: thiếu `pondName`. B: `pondName` = chuỗi 3 dấu cách. C: `pondType` = `LAKE`. D: thiếu `deviceMac`. E: `cameraStreamUrl` = `khong phai url`.

**Test_Steps**

1. Gửi `GET /api/v1/ponds`, ghi số ao.
2. Gửi `POST /api/v1/ponds` với từng biến thể.
3. Gửi lại `GET /api/v1/ponds`.

**Expected_Result**

- Cả năm trả `422`, thân có `code`, `message`.
- Số ao ở bước 3 bằng bước 1.

**Bằng chứng:** Phản hồi HTTP từng biến thể.

**Dọn dẹp:** Không cần nếu ca đạt.

**Ghi chú:** Hợp đồng không ghi độ dài tối đa của tên ao, mã ở OOSD chặn trên 120 ký tự ([V-33](../TEST-PLAN.md#v-33)).

<a id="tc-pond-0106"></a>

#### TC-POND-01.06 · Trường không thuộc hồ sơ bị từ chối khi sửa

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-01 |
| Requirement_IDs | FR-POND-001 | Acceptance Criteria | FR-POND-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `TK-A` có một ao gắn `MAC-1`.

**Test_Data**

- A: `{"ownerUserId":"<id của TK-B>"}`. B: `{"deviceMac":"AA:BB:CC:DD:EE:02"}`. C: `{}`.

**Test_Steps**

1. Gửi `PATCH /api/v1/ponds/{pondId}` với từng biến thể.
2. Đọc dòng của ao trong `pond_config_schema.ponds`.

**Expected_Result**

- Cả ba trả `422`.
- `owner_user_id` và `device_mac` không đổi.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Xóa ao.

<a id="tc-pond-0107"></a>

#### TC-POND-01.07 · Xóa ao gỡ luôn liên kết bo mạch

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-01 |
| Requirement_IDs | FR-POND-001;NFR-REL-004 | Acceptance Criteria | FR-POND-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `TK-A` có một ao gắn `MAC-1`. Hàng đợi thử `qa.feed` đã gắn vào `aquacare.events` ([TT-08](README.md#tt-08)).

**Test_Data**

- `pondId` của ao.

**Test_Steps**

1. Gửi `DELETE /api/v1/ponds/{pondId}`.
2. Gửi `GET /api/v1/ponds/{pondId}`.
3. Lấy sự kiện trong hàng đợi thử.
4. Tạo ao mới với `MAC-1`.

**Expected_Result**

- Bước 1 trả `204`. Bước 2 trả `404`.
- Bước 3: đúng 1 sự kiện `MacUnbound` có `pondId` và `deviceMac` = `AA:BB:CC:DD:EE:01`, đủ `eventId`, `occurredAt`, `correlationId`.
- Bước 4 trả `201`.

**Bằng chứng:** Phản hồi HTTP, nội dung sự kiện.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-pond-0108"></a>

#### TC-POND-01.08 · Tạo ao phát sự kiện gắn bo và số đo vào đúng ao

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-01 |
| Requirement_IDs | FR-POND-001;FR-MON-001;NFR-REL-004 | Acceptance Criteria | FR-POND-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Hàng đợi thử đã gắn ([TT-08](README.md#tt-08)). `MAC-1` chưa gắn ao nào.

**Test_Data**

- Bộ số đo `SD-TOT` gửi từ `MAC-1` ([TT-03](README.md#tt-03), đổi `--mac AABBCCDDEE01`).

**Test_Steps**

1. Cho bộ giả lập gửi 5 mẫu khi `MAC-1` chưa gắn.
2. Tạo ao với `MAC-1`.
3. Cho gửi thêm 5 mẫu.
4. Đếm dòng của `MAC-1` trong `iot_device_schema.telemetry_logs`, nhóm theo `logical_pond_id`.

**Expected_Result**

- Bước 2: đúng 1 sự kiện `MacBound`, hợp lệ với schema [asyncapi:312](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L312).
- Bước 4: 5 mẫu × 4 kênh = 20 dòng, tất cả mang `id` của ao mới. Không có dòng nào của 5 mẫu gửi trước khi gắn.

**Bằng chứng:** Sự kiện, kết quả đếm.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** Phần `svc-iot-device` nhận `MacBound` là OOP-29, đã merge ở nhánh `sprint-2` repo OOSD.

<a id="tc-pond-0109"></a>

#### TC-POND-01.09 · Mất mạng khi đang lưu hồ sơ ao

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-01 |
| Requirement_IDs | FR-POND-001;UI-002 | Acceptance Criteria | FR-POND-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY;USABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Web đang mở form tạo ao, đã điền đủ dữ liệu.

**Test_Data**

- `MAC-1`, `Ao mat mang`.

**Test_Steps**

1. Trong DevTools chọn *Offline*, bấm Lưu.
2. Chọn lại *No throttling*, bấm Lưu lần nữa.
3. Gọi `GET /api/v1/ponds`.

**Expected_Result**

- Bước 1: có thông báo không lưu được, dữ liệu đã nhập còn nguyên trên form.
- Bước 2: tạo được ao.
- Bước 3: đúng 1 ao tên `Ao mat mang`.

**Bằng chứng:** Ảnh màn hình hai bước, phản hồi API.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-pond-02"></a>

### TC-POND-02: Chặn gắn trùng địa chỉ MAC

Yêu cầu: `FR-POND-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-pond-0201"></a>

#### TC-POND-02.01 · Tạo ao với MAC đang gắn ở ao khác

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-02 |
| Requirement_IDs | FR-POND-001 | Acceptance Criteria | FR-POND-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` của `TK-A` đang gắn `MAC-A`.

**Test_Data**

- A: `TK-A` tạo ao mới với `MAC-A`. B: `TK-B` tạo ao mới với `MAC-A`.

**Test_Steps**

1. Gửi `POST /api/v1/ponds` với từng biến thể.
2. Đếm dòng có `device_mac` = `MAC-A` trong `pond_config_schema.ponds`.

**Expected_Result**

- A trả `409`. B trả `409` hoặc `403`.
- Thông báo của B không lộ tên ao hoặc chủ của `AO-A`.
- Bước 2 bằng 1, vẫn là `AO-A`.

**Bằng chứng:** Phản hồi HTTP, kết quả đếm.

**Dọn dẹp:** Không cần nếu ca đạt.

**Ghi chú:** Mã cho MAC của khách khác chưa có trong hợp đồng ([V-33](../TEST-PLAN.md#v-33)). Ghi mã thực tế của B.

<a id="tc-pond-0202"></a>

#### TC-POND-02.02 · Gắn MAC đang dùng vào ao chưa có bo

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-02 |
| Requirement_IDs | FR-POND-001 | Acceptance Criteria | FR-POND-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` gắn `MAC-A`. `TK-A` có thêm một ao đã gỡ bo.

**Test_Data**

- `{"deviceMac":"A1:B2:C3:D4:E5:F6"}`.

**Test_Steps**

1. Gửi `PUT /api/v1/ponds/{ao đã gỡ bo}/mac`.
2. Đọc lại cả hai ao.

**Expected_Result**

- Bước 1 trả `409`.
- `AO-A` vẫn có `MAC-A`. Ao kia không có trường `deviceMac`.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-pond-0203"></a>

#### TC-POND-02.03 · Gắn đè bo mới lên ao đang có bo

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-02 |
| Requirement_IDs | FR-POND-001 | Acceptance Criteria | FR-POND-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Ao thử đang gắn `MAC-1`. `MAC-2` chưa gắn.

**Test_Data**

- `{"deviceMac":"AA:BB:CC:DD:EE:02"}`.

**Test_Steps**

1. Gửi `PUT /api/v1/ponds/{pondId}/mac` với `MAC-2`.
2. Gửi `DELETE /api/v1/ponds/{pondId}/mac`.
3. Gửi lại bước 1.

**Expected_Result**

- Bước 1 trả `409`, ao vẫn giữ `MAC-1`.
- Bước 2 trả `204`.
- Bước 3 trả `204`, ao có `MAC-2`.

**Bằng chứng:** Phản hồi HTTP từng bước.

**Dọn dẹp:** Xóa ao.

<a id="tc-pond-0204"></a>

#### TC-POND-02.04 · Hai yêu cầu cùng lúc giành một MAC

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-02 |
| Requirement_IDs | FR-POND-001 | Acceptance Criteria | FR-POND-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- PostgreSQL thật (Testcontainers). `MAC-3` chưa gắn.

**Test_Data**

- 20 luồng, mỗi luồng gửi `POST /ponds` với tên khác nhau và cùng `MAC-3`.

**Test_Steps**

1. Thả 20 luồng cùng lúc bằng rào chắn đồng bộ.
2. Đếm mã trả về.
3. Đếm ao có `device_mac` = `MAC-3`.

**Expected_Result**

- Đúng 1 luồng nhận `201`, 19 luồng nhận `409`.
- Không luồng nào nhận `500`.
- Bước 3 bằng 1.

**Bằng chứng:** Bảng mã HTTP của 20 luồng, kết quả đếm.

**Dọn dẹp:** Testcontainers tự xóa.

<a id="tc-pond-0205"></a>

#### TC-POND-02.05 · MAC sai định dạng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-02 |
| Requirement_IDs | FR-POND-001 | Acceptance Criteria | FR-POND-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương;Giá trị biên |

**Preconditions**

- `TK-A` đã đăng nhập.

**Test_Data**

- A: `AABBCCDDEE01`. B: `AA-BB-CC-DD-EE-01`. C: `AA:BB:CC:DD:EE`. D: `AA:BB:CC:DD:EE:01:02`. E: `GG:BB:CC:DD:EE:01`. F: `aa:bb:cc:dd:ee:01`. G: chuỗi rỗng.

**Test_Steps**

1. Gửi `POST /api/v1/ponds` với từng giá trị `deviceMac`.
2. Gửi `PUT /api/v1/ponds/{pondId}/mac` với từng giá trị.

**Expected_Result**

- Mọi biến thể trả `422`, thông báo nói rõ định dạng đúng `XX:XX:XX:XX:XX:XX`.
- Không có ao mới nào được tạo.

**Bằng chứng:** Phản hồi HTTP từng biến thể.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** F bị từ chối theo mẫu chữ hoa ở [openapi:993](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L993). Trang web có thể tự đổi sang chữ hoa trước khi gửi.

<a id="tc-pond-0206"></a>

#### TC-POND-02.06 · MAC đúng định dạng nhưng không có trong danh mục

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-02 |
| Requirement_IDs | FR-POND-001 | Acceptance Criteria | FR-POND-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `MAC-LA` không có trong `pond_config_schema.provisioned_mac_projection`.

**Test_Data**

- `MAC-LA`.

**Test_Steps**

1. Gửi `POST /api/v1/ponds` với `MAC-LA`.
2. Gửi `GET /api/v1/ponds`.

**Expected_Result**

- Bước 1 trả `422`, thông báo nói thiết bị không có trong danh mục, khác với thông báo sai định dạng.
- Bước 2: không có ao mới.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Không cần nếu ca đạt.

<a id="tc-pond-0207"></a>

#### TC-POND-02.07 · Thiết bị của khách khác hoặc chưa bàn giao

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-02 |
| Requirement_IDs | FR-POND-001;NFR-SEC-002 | Acceptance Criteria | FR-POND-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Trong danh mục: `MAC-1` có `owner_user_id` = `TK-B`, trạng thái `INSTALLED`. `MAC-2` của `TK-A`, trạng thái `IN_STOCK`. `MAC-3` của `TK-A`, trạng thái `INSTALLED`. Đặt bằng cách phát `DeviceProvisioned` ([TT-17](README.md#tt-17)).

**Test_Data**

- Ba MAC trên, tài khoản `TK-A`.

**Test_Steps**

1. Gửi `POST /api/v1/ponds` với từng MAC.

**Expected_Result**

- `MAC-1` trả `403`. `MAC-2` trả `422`. `MAC-3` trả `201`.

**Bằng chứng:** Phản hồi HTTP, dòng danh mục trước khi gửi.

**Dọn dẹp:** [TT-26](README.md#tt-26), đặt lại danh mục.

**Ghi chú:** SRS chỉ nói "xác minh quyền sở hữu" ([SRS:497](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L497)). Mã `403` và `422` theo `svc-pond-config` ở OOSD, chưa có trong hợp đồng ([V-33](../TEST-PLAN.md#v-33)).

<a id="tc-pond-0208"></a>

#### TC-POND-02.08 · Gỡ bo và gắn lại nhiều lần không sinh sự kiện thừa

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-02 |
| Requirement_IDs | FR-POND-001;NFR-REL-004 | Acceptance Criteria | FR-POND-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Ao thử gắn `MAC-1`. Hàng đợi thử đang rỗng ([TT-08](README.md#tt-08)).

**Test_Data**

- `MAC-1`.

**Test_Steps**

1. Gửi `DELETE .../mac` hai lần liên tiếp.
2. Gửi `PUT .../mac` với `MAC-1` hai lần liên tiếp.
3. Lấy sự kiện trong hàng đợi thử.

**Expected_Result**

- Cả bốn lần trả `204`.
- Đúng 1 `MacUnbound` và 1 `MacBound`.
- Sau bước 1, `GET /ponds/{pondId}` không có trường `deviceMac`.

**Bằng chứng:** Phản hồi HTTP, danh sách sự kiện.

**Dọn dẹp:** Xóa ao.

<a id="tc-pond-0209"></a>

#### TC-POND-02.09 · Quét mã QR để nhập MAC trên điện thoại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-02 |
| Requirement_IDs | FR-POND-001;UI-002 | Acceptance Criteria | FR-POND-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL;COMPATIBILITY |
| Execution_Mode | MANUAL | Priority | P3 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Web mở trên điện thoại thật qua HTTPS (trình duyệt chỉ cho dùng camera qua HTTPS). `MAC-1` chưa gắn.

**Test_Data**

- Nhãn QR chứa `AA:BB:CC:DD:EE:01`. Nhãn QR chứa chữ `XIN CHAO`.

**Test_Steps**

1. Bấm quét, quét nhãn thứ nhất, lưu ao.
2. Quét nhãn thứ hai.

**Expected_Result**

- Bước 1: ô MAC tự điền `AA:BB:CC:DD:EE:01`, lưu được ao.
- Bước 2: báo mã không hợp lệ, không điền vào ô MAC.

**Bằng chứng:** Video thao tác.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** OOP-53 ghi mã QR kích hoạt chứa địa chỉ web kèm MAC, chưa có định dạng đầy đủ. Đổi dữ liệu theo định dạng thật khi có.

<a id="tc-pond-03"></a>

### TC-POND-03: Thêm, xóa, đổi cỡ, kéo thả thẻ

Yêu cầu: `FR-POND-002`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-pond-0301"></a>

#### TC-POND-03.01 · Thêm và gỡ thẻ trên máy tính

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-03 |
| Requirement_IDs | FR-POND-002;UI-003 | Acceptance Criteria | FR-POND-002: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Web mở ở 1280×800 ([TT-22](README.md#tt-22)). `AO-A` đang dùng `BC-01`.

**Test_Data**

- Thẻ sục khí `AERATOR` lấy từ thư viện thẻ.

**Test_Steps**

1. Thêm thẻ `AERATOR`, chờ lưu xong.
2. Gỡ thẻ `TDS`, chờ lưu xong.
3. Gọi `GET /api/v1/ponds/{AO-A}`.

**Expected_Result**

- Sau bước 1 có 6 thẻ. Sau bước 2 còn 5 thẻ, không có `TDS`.
- Mỗi lần lưu có một `PUT /ponds/{AO-A}/layout` trả `204`.
- Bước 3: mảng `layout` có 5 phần tử, khớp màn hình.
- Gỡ thẻ `TDS` không làm `sensors[TDS].isSamplingEnabled` đổi.

**Bằng chứng:** Ảnh trước và sau, phản hồi HTTP.

**Dọn dẹp:** Lưu lại `BC-01`.

<a id="tc-pond-0302"></a>

#### TC-POND-03.02 · Đổi kích thước và vị trí thẻ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-03 |
| Requirement_IDs | FR-POND-002;UI-003 | Acceptance Criteria | FR-POND-002: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Web mở ở 1280×800. `AO-A` đang dùng `BC-01`.

**Test_Data**

- Kéo cạnh thẻ `PH` rộng thêm 1 ô. Kéo thẻ `PUMP` lên vị trí thẻ `TDS`.

**Test_Steps**

1. Kéo giãn thẻ `PH`.
2. Kéo thả thẻ `PUMP`.
3. Gọi `GET /api/v1/ponds/{AO-A}`.

**Expected_Result**

- `w` của thẻ `PH` tăng từ 3 lên 4.
- `x`, `y` của `PUMP` đổi đúng ô đã thả.
- Không có hai thẻ nào đè lên nhau: với mọi cặp thẻ, hai hình chữ nhật `(x, y, w, h)` không giao nhau.

**Bằng chứng:** Ảnh trước và sau, mảng `layout`.

**Dọn dẹp:** Lưu lại `BC-01`.

<a id="tc-pond-0303"></a>

#### TC-POND-03.03 · Chỉnh thẻ trên màn hình điện thoại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-03 |
| Requirement_IDs | FR-POND-002;UI-003;NFR-PORT-001 | Acceptance Criteria | FR-POND-002: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL;COMPATIBILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Web mở ở 390×844, thao tác chạm. `AO-A` đang dùng `BC-01`.

**Test_Data**

- Bốn thao tác: thêm, gỡ, đổi cỡ, đổi chỗ.

**Test_Steps**

1. Làm lần lượt bốn thao tác bằng chạm.
2. Vuốt lên xuống hết trang.

**Expected_Result**

- Cả bốn thao tác làm được, mỗi lần có `PUT .../layout` trả `204`.
- Trang không có thanh cuộn ngang. Không thẻ nào bị cắt mất chữ số.
- Vuốt trang không vô tình kéo thẻ.

**Bằng chứng:** Video thao tác.

**Dọn dẹp:** Lưu lại `BC-01`.

<a id="tc-pond-0304"></a>

#### TC-POND-03.04 · Lưu bố cục qua API đúng hợp đồng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-03 |
| Requirement_IDs | FR-POND-002 | Acceptance Criteria | FR-POND-002: AC1 |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `TK-A` đã đăng nhập.

**Test_Data**

- `BC-01`.

**Test_Steps**

1. Gửi `PUT /api/v1/ponds/{AO-A}/layout` với `BC-01`.
2. Gửi `GET /api/v1/ponds/{AO-A}`.

**Expected_Result**

- Bước 1 trả `204`.
- Bước 2: `layout` có 5 phần tử, từng bộ `targetCode, x, y, w, h` bằng dữ liệu gửi.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Không cần.

<a id="tc-pond-0305"></a>

#### TC-POND-03.05 · Từ chối thẻ có số đo sai kiểu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-03 |
| Requirement_IDs | FR-POND-002 | Acceptance Criteria | FR-POND-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` đang dùng `BC-01`.

**Test_Data**

- A: thiếu `w`. B: `x` = `"ba"`. C: `w` = 1.5. D: thân là đối tượng thay vì mảng.

**Test_Steps**

1. Gửi `PUT .../layout` với từng biến thể.
2. Đọc lại `layout`.

**Expected_Result**

- Cả bốn trả `422`.
- `layout` vẫn là `BC-01`.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Không cần.

<a id="tc-pond-0306"></a>

#### TC-POND-03.06 · Bố cục có thẻ đè nhau hoặc nằm ngoài lưới

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-POND-03 |
| Requirement_IDs | FR-POND-002 | Acceptance Criteria | FR-POND-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên;Đoán lỗi |

**Preconditions**

- `AO-A` đang dùng `BC-01`.

**Test_Data**

- A: hai thẻ cùng (0,0,3,2). B: `x` = −1. C: `w` = 0. D: `x` = 10, `w` = 3, vượt lưới 12 cột. E: hai thẻ cùng `targetCode` = `PH`. F: `x` = 9, `w` = 3, vừa chạm cột 12. G: mảng rỗng.

**Test_Steps**

1. Gửi `PUT .../layout` với từng biến thể.
2. Sau mỗi biến thể, đọc lại `layout`.

**Expected_Result**

- A, B, C, D, E trả `422`, bố cục đọc lại vẫn là `BC-01`.
- F trả `204`, đọc lại đúng bố cục vừa gửi.
- G trả `204`, đọc lại là danh sách rỗng.

**Bằng chứng:** Phản hồi HTTP từng biến thể.

**Dọn dẹp:** Lưu lại `BC-01`.

**Ghi chú:** [V-34](../TEST-PLAN.md#v-34) đã chốt ngày 02/01/2027: lưới tối đa 12 cột; thẻ đè nhau, vượt lưới hoặc trùng kênh thì trả `422` và giữ bố cục cũ. Nguồn: [SRS:519](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L519).

<a id="tc-pond-04"></a>

### TC-POND-04: Khôi phục bố cục

Yêu cầu: `FR-POND-002`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-pond-0401"></a>

#### TC-POND-04.01 · Tải lại trang giữ đúng bố cục từng ao

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-04 |
| Requirement_IDs | FR-POND-002;UI-003 | Acceptance Criteria | FR-POND-002: AC2 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Web mở ở 1280×800. `AO-A` và `AO-C` thuộc `TK-A`.

**Test_Data**

- `AO-A` dùng `BC-01`. `AO-C` dùng bố cục 2 thẻ: `TEMP` (0,0,6,2), `PH` (6,0,6,2).

**Test_Steps**

1. Lưu hai bố cục.
2. Bấm F5, mở từng ao, ghi `layout` từ API và vị trí thẻ trên màn hình.

**Expected_Result**

- `AO-A` có đúng 5 thẻ, `AO-C` có đúng 2 thẻ.
- So từng thẻ: 100% giá trị `x, y, w, h` bằng dữ liệu đã lưu.

**Bằng chứng:** Ảnh hai ao trước và sau F5, bản so mảng `layout`.

**Dọn dẹp:** Lưu lại `BC-01`.

<a id="tc-pond-0402"></a>

#### TC-POND-04.02 · Đăng nhập lại ở trình duyệt khác vẫn đúng bố cục

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-04 |
| Requirement_IDs | FR-POND-002;UI-003 | Acceptance Criteria | FR-POND-002: AC2 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL;COMPATIBILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` đã lưu `BC-01` từ Chrome.

**Test_Data**

- Firefox, cửa sổ ẩn danh, 1280×800.

**Test_Steps**

1. Đăng nhập `TK-A` ở Firefox, mở `AO-A`.

**Expected_Result**

- 5 thẻ đúng vị trí và kích thước như `BC-01`.

**Bằng chứng:** Ảnh hai trình duyệt đặt cạnh nhau.

**Dọn dẹp:** Đăng xuất.

<a id="tc-pond-0403"></a>

#### TC-POND-04.03 · Mất mạng khi đang lưu bố cục

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-04 |
| Requirement_IDs | FR-POND-002;UI-003 | Acceptance Criteria | FR-POND-002: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Web mở `AO-A` với `BC-01`.

**Test_Data**

- Đổi chỗ thẻ `PH` và `LEVEL`.

**Test_Steps**

1. Trong DevTools chọn *Offline*, đổi chỗ hai thẻ.
2. Chọn lại *No throttling*, bấm thử lưu lại.
3. Bấm F5.

**Expected_Result**

- Bước 1: màn hình giữ vị trí mới và có thông báo chờ đồng bộ.
- Bước 2: có `PUT .../layout` trả `204`, thông báo chờ biến mất.
- Bước 3: vị trí mới còn nguyên.

**Bằng chứng:** Ảnh ba bước, tab Network.

**Dọn dẹp:** Lưu lại `BC-01`.

<a id="tc-pond-0404"></a>

#### TC-POND-04.04 · Hai phiên sửa bố cục cùng lúc

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-04 |
| Requirement_IDs | FR-POND-002 | Acceptance Criteria | FR-POND-002: AC2 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P3 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `TK-A` mở `AO-A` ở hai trình duyệt.

**Test_Data**

- Phiên 1 gỡ thẻ `TDS`. Phiên 2 đổi chỗ `PH` và `TEMP`, lưu sau phiên 1 khoảng 5 giây.

**Test_Steps**

1. Thực hiện hai thao tác.
2. Bấm F5 ở cả hai phiên.

**Expected_Result**

- Hai phiên hiện cùng một bố cục.
- Bố cục đó bằng đúng mảng của lần `PUT .../layout` trả `204` sau cùng.

**Bằng chứng:** Ảnh hai phiên sau F5, tab Network có giờ.

**Dọn dẹp:** Lưu lại `BC-01`.

<a id="tc-pond-05"></a>

### TC-POND-05: Ẩn thẻ: vẫn đo, vẫn cảnh báo

Yêu cầu: `FR-POND-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-pond-0501"></a>

#### TC-POND-05.01 · Ẩn thẻ không phát lệnh xuống phần cứng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-05 |
| Requirement_IDs | FR-POND-003 | Acceptance Criteria | FR-POND-003: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` online, kênh `TDS` đang bật, đang hiện. Mở theo dõi MQTT và hàng đợi thử ([TT-08](README.md#tt-08)).

**Test_Data**

- `{"isHidden": true}` cho kênh `TDS`.

**Test_Steps**

1. Gửi `PATCH /api/v1/ponds/{AO-A}/sensors/TDS`.
2. Chờ 10 giây, xem lệnh MQTT và sự kiện.

**Expected_Result**

- Bước 1 trả `200`, `isHidden` = `true`, `isSamplingEnabled` = `true`.
- Bước 2: 0 lệnh `SET_MASK`, 0 sự kiện `SensorMaskChanged`.

**Bằng chứng:** Phản hồi HTTP, nhật ký MQTT và sự kiện.

**Dọn dẹp:** Đặt lại `isHidden` = `false`.

<a id="tc-pond-0502"></a>

#### TC-POND-05.02 · Kênh đang ẩn vẫn ghi lịch sử

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-05 |
| Requirement_IDs | FR-POND-003 | Acceptance Criteria | FR-POND-003: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Kênh `TDS` của `AO-A` đang ẩn. Bộ giả lập gửi mỗi 5 giây ([TT-03](README.md#tt-03)).

**Test_Data**

- 12 mẫu trong 60 giây.

**Test_Steps**

1. Ghi số dòng kênh `TDS` trong `iot_device_schema.telemetry_logs`.
2. Chờ đủ 12 mẫu, đếm lại.
3. Gọi `GET /api/v1/ponds/{AO-A}/telemetry?channel=TDS` cho 60 giây đó.

**Expected_Result**

- Số dòng tăng đúng 12.
- Bước 3 trả 12 điểm.

**Bằng chứng:** Hai lần đếm, phản hồi HTTP.

**Dọn dẹp:** Đặt lại `isHidden` = `false`.

<a id="tc-pond-0503"></a>

#### TC-POND-05.03 · Kênh đang ẩn vẫn báo vượt ngưỡng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-05 |
| Requirement_IDs | FR-POND-003;FR-MON-002 | Acceptance Criteria | FR-POND-003: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Kênh `PH` của `AO-A` đang ẩn, ngưỡng `NG-A`, `holdSeconds` = 60.

**Test_Data**

- pH = 9,0 liên tục 90 giây.

**Test_Steps**

1. Cho bộ giả lập gửi pH 9,0.
2. Chờ 90 giây.
3. Gọi `GET /api/v1/alerts?pondId={AO-A}`.

**Expected_Result**

- Đúng 1 sự kiện `ThresholdBreached` cho kênh `PH`.
- Bước 3 có 1 cảnh báo kênh `PH` trong khoảng thời gian thử.

**Bằng chứng:** Sự kiện, phản hồi HTTP.

**Dọn dẹp:** Đưa pH về 7,2, đặt lại `isHidden` = `false`.

<a id="tc-pond-0504"></a>

#### TC-POND-05.04 · Ẩn thẻ trên web và hiện lại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-05 |
| Requirement_IDs | FR-POND-003;UI-004 | Acceptance Criteria | FR-POND-003: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL;USABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Web mở `AO-A`, thẻ `TDS` đang hiện.

**Test_Data**

- Kênh `TDS`.

**Test_Steps**

1. Bấm *Ẩn thẻ (Hide)* trên thẻ `TDS`.
2. Mở trang cấu hình kênh, đọc trạng thái.
3. Mở biểu đồ lịch sử kênh `TDS`.
4. Cho hiện lại thẻ.

**Expected_Result**

- Bước 1: thẻ biến mất khỏi bảng điều khiển trong 3 giây.
- Bước 2: trạng thái ghi `Đang ẩn thẻ - vẫn đo ngầm`.
- Bước 3: biểu đồ có điểm mới sau lúc ẩn.
- Bước 4: thẻ trở lại, hiện số đo mới nhất.

**Bằng chứng:** Ảnh bốn bước.

**Dọn dẹp:** Không cần.

**Ghi chú:** Mốc 3 giây do bộ test đặt để có số đo, SRS không quy định. Câu trạng thái lấy từ [SRS:555](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L555).

<a id="tc-pond-06"></a>

### TC-POND-06: Tắt lấy mẫu phần cứng

Yêu cầu: `FR-POND-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-pond-0601"></a>

#### TC-POND-06.01 · Tắt kênh TDS sinh đúng một lệnh SET_MASK

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-06 |
| Requirement_IDs | FR-POND-003 | Acceptance Criteria | FR-POND-003: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` online, đủ 4 kênh bật (`adcMask` = 15). Mở theo dõi MQTT và hàng đợi thử ([TT-08](README.md#tt-08)).

**Test_Data**

- `{"isSamplingEnabled": false}` cho `TDS`.

**Test_Steps**

1. Gửi `PATCH /api/v1/ponds/{AO-A}/sensors/TDS`.
2. Chờ `GL-NODE` trả ACK `APPLIED`.
3. Đọc lại kênh bằng `GET /ponds/{AO-A}`.

**Expected_Result**

- Bước 1 trả `200`, `isSamplingEnabled` = `false`.
- Đúng 1 sự kiện `SensorMaskChanged` với `channel` = `TDS`, `samplingEnabled` = `false`.
- Đúng 1 lệnh `SET_MASK` có `adcMask` = 13 (bỏ bit 1) và `commandId` không rỗng.
- Bước 3: `syncStatus` = `APPLIED`.

**Bằng chứng:** Phản hồi HTTP, sự kiện, lệnh và ACK MQTT.

**Dọn dẹp:** Bật lại kênh, chờ ACK.

**Ghi chú:** Thứ tự bit lấy từ [asyncapi:541](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L541): 15 − 2 = 13.

<a id="tc-pond-0602"></a>

#### TC-POND-06.02 · Mặt nạ đúng cho mọi tổ hợp kênh

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-06 |
| Requirement_IDs | FR-POND-003 | Acceptance Criteria | FR-POND-003: AC2 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Gọi thẳng hàm tính `adcMask` của `svc-iot-device` từ trạng thái 4 kênh.

**Test_Data**

- 16 tổ hợp bật, tắt của `PH, TDS, TEMP, LEVEL`. Mong đợi: `PH×1 + TDS×2 + TEMP×4 + LEVEL×8`.

**Test_Steps**

1. Gọi hàm với từng tổ hợp.

**Expected_Result**

- 16/16 kết quả bằng công thức. Ví dụ tắt hết là 0, chỉ bật `TEMP` là 4, bật hết là 15.

**Bằng chứng:** Báo cáo test có 16 dòng.

**Dọn dẹp:** Không cần.

<a id="tc-pond-0603"></a>

#### TC-POND-06.03 · Kênh đã tắt không còn số đo và không báo giả

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-06 |
| Requirement_IDs | FR-POND-003;FR-MON-002 | Acceptance Criteria | FR-POND-003: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Kênh `TDS` của `AO-A` đã tắt, ACK đã về. Ngưỡng `TDS` 100–400.

**Test_Data**

- `GL-NODE` tuân theo mặt nạ: gói telemetry không có khóa `TDS`. Theo dõi 5 phút.

**Test_Steps**

1. Theo dõi gói telemetry trong 5 phút.
2. Đếm dòng `TDS` mới trong `iot_device_schema.telemetry_logs`.
3. Gọi `GET /api/v1/alerts?pondId={AO-A}`.

**Expected_Result**

- 0 dòng `TDS` mới sau thời điểm ACK.
- 0 cảnh báo kênh `TDS`, kể cả cảnh báo lỗi đầu dò.
- Ba kênh còn lại vẫn có số đo mới.

**Bằng chứng:** Nhật ký MQTT, kết quả đếm, phản hồi HTTP.

**Dọn dẹp:** Bật lại kênh.

<a id="tc-pond-0604"></a>

#### TC-POND-06.04 · Bản tin cũ còn mang kênh đã tắt thì không báo động

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-06 |
| Requirement_IDs | FR-POND-003 | Acceptance Criteria | FR-POND-003: AC2 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Vừa tắt kênh `TDS`, `GL-NODE` đặt chế độ không trả ACK và vẫn gửi `TDS` = 0.

**Test_Data**

- `TDS` = 0 trong 120 giây, ngưỡng 100–400, `holdSeconds` = 60.

**Test_Steps**

1. Tắt kênh.
2. Chờ 120 giây.
3. Xem sự kiện và cảnh báo.

**Expected_Result**

- 0 sự kiện `ThresholdBreached` kênh `TDS`.
- `syncStatus` của kênh là `PENDING_SYNC`.

**Bằng chứng:** Sự kiện, phản hồi HTTP.

**Dọn dẹp:** Trả `GL-NODE` về chế độ thường, bật lại kênh.

**Ghi chú:** SRS yêu cầu `svc-iot-device` ngừng so ngưỡng ngay khi nhận sự kiện, trước khi gửi lệnh ([SRS:551](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L551)).

<a id="tc-pond-0605"></a>

#### TC-POND-06.05 · Bật lại kênh thì đo và so ngưỡng trở lại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-06 |
| Requirement_IDs | FR-POND-003 | Acceptance Criteria | FR-POND-003: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Kênh `TDS` đang tắt, `adcMask` = 13.

**Test_Data**

- `{"isSamplingEnabled": true}`.

**Test_Steps**

1. Gửi `PATCH .../sensors/TDS`.
2. Chờ ACK, chờ thêm 2 chu kỳ lấy mẫu.

**Expected_Result**

- 1 lệnh `SET_MASK` với `adcMask` = 15.
- Có dòng `TDS` mới trong `telemetry_logs` sau ACK.

**Bằng chứng:** Lệnh MQTT, kết quả truy vấn.

**Dọn dẹp:** Không cần.

<a id="tc-pond-0606"></a>

#### TC-POND-06.06 · Rút đầu dò thật, tắt kênh, bo ngừng đọc

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-06 |
| Requirement_IDs | FR-POND-003;FR-MON-001;HW-002 | Acceptance Criteria | FR-POND-003: AC2 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL;RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 3 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Chuyển trạng thái |

> **Cảnh báo an toàn.** Chỉ cắm và rút đầu dò khi bo đã mất điện. Không cắm USB vào bo khi adapter 1 đang cắm. Tay khô. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo mạch thật đang gửi 4 kênh, chỉ cắm adapter 1. Adapter 2 (nhãn TẢI) đã rút. Cổng UART gỡ lỗi của STM32 đang ghi nhật ký.

**Test_Data**

- Đầu dò TDS ở đầu nối của kênh TDS trên bo.

**Test_Steps**

1. Tắt nguồn adapter 1, rút đầu dò TDS, cấp lại nguồn.
2. Bấm *Tắt cảm biến phần cứng* cho `TDS` trên web, chờ trạng thái đổi.
3. Theo dõi 5 phút: nhật ký STM32, gói telemetry, trang cảnh báo.

**Expected_Result**

- Trước khi tắt kênh: hệ thống có thể báo lỗi đầu dò `TDS`. Ghi lại.
- Sau ACK: nhật ký STM32 không còn lần đọc ADC kênh `TDS`; gói telemetry không có `TDS`.
- 0 cảnh báo mới của kênh `TDS` trong 5 phút.
- Web ghi `Đã tắt lấy mẫu phần cứng`.

**Bằng chứng:** Nhật ký UART, gói MQTT, ảnh web, ảnh đầu nối đã rút.

**Dọn dẹp:** Tắt nguồn, cắm lại đầu dò, cấp nguồn, bật lại kênh.

<a id="tc-pond-0607"></a>

#### TC-POND-06.07 · Tắt kênh khi ao chưa gắn bo

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-06 |
| Requirement_IDs | FR-POND-003 | Acceptance Criteria | FR-POND-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P3 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `AO-C` không gắn bo.

**Test_Data**

- `{"isSamplingEnabled": false}` cho `TDS`.

**Test_Steps**

1. Gửi `PATCH /api/v1/ponds/{AO-C}/sensors/TDS`.
2. Gắn `MAC-3` vào `AO-C`, cho `GL-NODE` của `MAC-3` kết nối.

**Expected_Result**

- Bước 1 trả `200`, `isSamplingEnabled` = `false`, `syncStatus` = `PENDING_SYNC`. 0 lệnh MQTT.
- Bước 2: có 1 lệnh `SET_MASK` với `adcMask` = 13 gửi tới `MAC-3`.

**Bằng chứng:** Phản hồi HTTP, nhật ký MQTT.

**Dọn dẹp:** Bật lại kênh, gỡ `MAC-3`.

**Ghi chú:** SRS chỉ mô tả trường hợp bo đang offline. Ca này áp dụng cùng quy tắc `Chờ đồng bộ lệnh` cho ao chưa có bo.

<a id="tc-pond-07"></a>

### TC-POND-07: Tắt kênh khi bo offline, tự đồng bộ khi có mạng

Yêu cầu: `FR-POND-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-pond-0701"></a>

#### TC-POND-07.01 · Tắt kênh lúc offline rồi bo nối lại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-07 |
| Requirement_IDs | FR-POND-003 | Acceptance Criteria | FR-POND-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `GL-NODE` của `AO-A` đã dừng trên 100 giây, web ghi Offline.

**Test_Data**

- `{"isSamplingEnabled": false}` cho `TDS`.

**Test_Steps**

1. Gửi `PATCH .../sensors/TDS`.
2. Đọc kênh sau 5 giây.
3. Bật lại `GL-NODE`.
4. Chờ tối đa 60 giây, đọc kênh.

**Expected_Result**

- Bước 1 trả `200` (không phải lỗi), `syncStatus` = `PENDING_SYNC`.
- Bước 4: đúng 1 lệnh `SET_MASK` `adcMask` = 13 gửi sau khi bo nối lại; `syncStatus` = `APPLIED`.
- Người dùng không phải bấm lại.

**Bằng chứng:** Phản hồi HTTP, nhật ký MQTT có giờ.

**Dọn dẹp:** Bật lại kênh.

**Ghi chú:** SRS không cho số giây tối đa, 60 giây là mốc của bộ test.

<a id="tc-pond-0702"></a>

#### TC-POND-07.02 · Đổi ý nhiều lần lúc offline chỉ áp dụng trạng thái cuối

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-07 |
| Requirement_IDs | FR-POND-003 | Acceptance Criteria | FR-POND-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `AO-A` offline, 4 kênh đang bật.

**Test_Data**

- Chuỗi thao tác: tắt `TDS`, bật `TDS`, tắt `LEVEL`.

**Test_Steps**

1. Gửi ba `PATCH` theo thứ tự.
2. Bật lại `GL-NODE`, chờ đồng bộ.
3. Đọc mặt nạ `GL-NODE` đang giữ.

**Expected_Result**

- Mặt nạ cuối của `GL-NODE` = 7 (chỉ tắt `LEVEL`).
- `GET /ponds/{AO-A}`: `TDS` bật, `LEVEL` tắt, cả hai `APPLIED`.

**Bằng chứng:** Nhật ký MQTT, phản hồi HTTP.

**Dọn dẹp:** Bật lại `LEVEL`.

<a id="tc-pond-0703"></a>

#### TC-POND-07.03 · Không báo động giả trong lúc chờ đồng bộ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-07 |
| Requirement_IDs | FR-POND-003 | Acceptance Criteria | FR-POND-003: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `AO-A` offline, có 20 bản ghi lưu đệm trong đó `TDS` = 0, ngưỡng `TDS` 100–400.

**Test_Data**

- Lô gửi bù có `TDS` = 0 kéo dài 100 giây theo `recordedAt`.

**Test_Steps**

1. Tắt kênh `TDS` khi đang offline.
2. Bật lại `GL-NODE`, để nó gửi lô bù.
3. Xem cảnh báo của `AO-A`.

**Expected_Result**

- 0 cảnh báo kênh `TDS`.

**Bằng chứng:** Phản hồi `GET /alerts`, nhật ký MQTT.

**Dọn dẹp:** Bật lại kênh.

<a id="tc-pond-0704"></a>

#### TC-POND-07.04 · Service khởi động lại khi còn lệnh chờ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-07 |
| Requirement_IDs | FR-POND-003;NFR-REL-004 | Acceptance Criteria | FR-POND-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `AO-A` offline, kênh `TDS` đang `PENDING_SYNC`.

**Test_Data**

- `docker compose restart svc-iot-device svc-pond-config`.

**Test_Steps**

1. Khởi động lại hai service, chờ `healthy`.
2. Bật lại `GL-NODE`.

**Expected_Result**

- Lệnh `SET_MASK` vẫn được gửi, `syncStatus` chuyển `APPLIED` trong 60 giây.

**Bằng chứng:** Nhật ký MQTT, phản hồi HTTP.

**Dọn dẹp:** Bật lại kênh.

<a id="tc-pond-08"></a>

### TC-POND-08: Ngưỡng độc lập giữa các ao và các kênh

Yêu cầu: `FR-POND-004`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-pond-0801"></a>

#### TC-POND-08.01 · Hai ao giữ hai bộ ngưỡng khác nhau

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-08 |
| Requirement_IDs | FR-POND-004 | Acceptance Criteria | FR-POND-004: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `TK-A` có hai ao gắn bo: `AO-A` và một ao thử gắn `MAC-1`, gọi là `AO-X`.

**Test_Data**

- `NG-A` cho `AO-A`, `NG-B` cho `AO-X`.

**Test_Steps**

1. Gửi `PATCH .../sensors/PH` và `.../sensors/TEMP` cho từng ao.
2. Đọc lại cả hai ao.

**Expected_Result**

- 4 lần `PATCH` trả `200`.
- `AO-A` có pH 6,5–8,5, nhiệt độ 26–32. `AO-X` có pH 7,0–8,0, nhiệt độ 24–28.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Đặt lại ngưỡng thử.

<a id="tc-pond-0802"></a>

#### TC-POND-08.02 · Cùng một số đo, chỉ ao có ngưỡng hẹp báo động

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-08 |
| Requirement_IDs | FR-POND-004;FR-MON-002 | Acceptance Criteria | FR-POND-004: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `TK-A` có `AO-A` với ngưỡng pH 6,5–8,5 và `AO-X` (gắn `MAC-1`) với ngưỡng pH 7,0–8,0. `holdSeconds` = 60 cho cả hai.

**Test_Data**

- pH = 8,2 gửi vào cả hai ao trong 90 giây.

**Test_Steps**

1. Chạy hai bộ giả lập cùng pH 8,2.
2. Sau 90 giây đọc sự kiện `ThresholdBreached`.

**Expected_Result**

- `AO-X` (tối đa 8,0): đúng 1 sự kiện.
- `AO-A` (tối đa 8,5): 0 sự kiện.

**Bằng chứng:** Danh sách sự kiện có `pondId`.

**Dọn dẹp:** Đưa pH về 7,2.

<a id="tc-pond-0803"></a>

#### TC-POND-08.03 · Đổi ngưỡng có hiệu lực mà không khởi động lại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-08 |
| Requirement_IDs | FR-POND-004 | Acceptance Criteria | FR-POND-004: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `AO-A` đang nhận pH 8,2, ngưỡng 6,5–8,5, chưa có cảnh báo.

**Test_Data**

- Ngưỡng mới 6,5–8,0, `holdSeconds` = 10.

**Test_Steps**

1. Gửi `PATCH .../sensors/PH`, ghi giờ.
2. Theo dõi sự kiện `ThresholdUpdated` và `ThresholdBreached`.
3. Đọc `iot_device_schema.threshold_projection` của ao.

**Expected_Result**

- 1 sự kiện `ThresholdUpdated` có `min` = 6,5, `max` = 8,0, `holdSeconds` = 10.
- `ThresholdBreached` xuất hiện sau bước 1 từ 10 đến 20 giây.
- Bước 3: `max_threshold` = 8,0.
- Bo mạch và service không khởi động lại.

**Bằng chứng:** Sự kiện có giờ, kết quả truy vấn.

**Dọn dẹp:** Đặt lại ngưỡng thử.

**Ghi chú:** Mốc 20 giây = 10 giây duy trì, cộng một chu kỳ lấy mẫu 5 giây và 5 giây xử lý, do bộ test đặt.

<a id="tc-pond-0804"></a>

#### TC-POND-08.04 · Kênh thông báo riêng cho từng chỉ số

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-08 |
| Requirement_IDs | FR-POND-004;FR-MON-002 | Acceptance Criteria | FR-POND-004: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `GL-MAIL` đang chạy ([TT-25](README.md#tt-25)). `AO-A` online.

**Test_Data**

- `PH`: `["EMAIL"]`. `LEVEL`: `["WEB_PUSH"]`. `holdSeconds` = 10 cho cả hai.

**Test_Steps**

1. Lưu `notifyChannels` cho hai kênh.
2. Đẩy pH và mực nước ra ngoài ngưỡng cùng lúc trong 30 giây.
3. Đếm dòng trong `notification_schema.notification_deliveries` theo cảnh báo và kênh.

**Expected_Result**

- Cảnh báo `PH`: 1 lần gửi `EMAIL`, 0 `WEB_PUSH`, 0 `MESSAGING`.
- Cảnh báo `LEVEL`: 1 lần gửi `WEB_PUSH`, 0 `EMAIL`, 0 `MESSAGING`.
- `GL-MAIL` nhận đúng 1 thư, nội dung nói về pH.

**Bằng chứng:** Kết quả truy vấn, ảnh hộp thư bẫy.

**Dọn dẹp:** Đưa số đo về `SD-TOT`, đặt lại kênh nhận.

**Ghi chú:** Chưa có đường nào để `svc-notification` biết `notifyChannels`: sự kiện `ThresholdUpdated` không mang trường này ([V-36](../TEST-PLAN.md#v-36)).

<a id="tc-pond-0805"></a>

#### TC-POND-08.05 · Đọc lại được kênh nhận thông báo đã lưu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-POND-08 |
| Requirement_IDs | FR-POND-004 | Acceptance Criteria | FR-POND-004: AC2 |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` đã tồn tại, 4 kênh có cấu hình.

**Test_Data**

- `{"notifyChannels":["WEB_PUSH","EMAIL"]}` cho `PH`.

**Test_Steps**

1. Gửi `PATCH .../sensors/PH`.
2. Gửi `GET /api/v1/ponds/{AO-A}`.

**Expected_Result**

- Bước 1 trả `200`.
- Bước 2 trả `200`, kênh `PH` có `notifyChannels` = `["WEB_PUSH","EMAIL"]`, bằng dữ liệu gửi.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Đặt lại kênh nhận.

**Ghi chú:** [V-36](../TEST-PLAN.md#v-36) đã chốt phần này ngày 01/01/2027: API đọc ao phải trả lại `notifyChannels`. Hợp đồng cũ chưa có trường này: [openapi:1009](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1009).

<a id="tc-pond-09"></a>

### TC-POND-09: Từ chối ngưỡng sai

Yêu cầu: `FR-POND-004`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-pond-0901"></a>

#### TC-POND-09.01 · Ngưỡng dưới lớn hơn hoặc bằng ngưỡng trên

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-09 |
| Requirement_IDs | FR-POND-004 | Acceptance Criteria | FR-POND-004: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- `AO-A` có ngưỡng pH 6,5–8,5.

**Test_Data**

- A: 7,0–7,0. B: 7,1–7,0. C: 7,0–7,1.

**Test_Steps**

1. Gửi `PATCH .../sensors/PH` với từng cặp.
2. Đọc lại ngưỡng.

**Expected_Result**

- A và B trả `422`, ngưỡng vẫn 6,5–8,5, không có sự kiện `ThresholdUpdated`.
- C trả `200`.

**Bằng chứng:** Phản hồi HTTP, sự kiện.

**Dọn dẹp:** Đặt lại ngưỡng thử.

<a id="tc-pond-0902"></a>

#### TC-POND-09.02 · Ngưỡng ngoài dải vật lý của cảm biến

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-09 |
| Requirement_IDs | FR-POND-004 | Acceptance Criteria | FR-POND-004: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- `AO-A` đang dùng ngưỡng thử.

**Test_Data**

- `PH`: 0–14 (hợp lệ), −0,1–14, 0–14,1. `TDS`: 0–1000 (hợp lệ), −1–500, 0–1001. `TEMP`: 0–60 (hợp lệ), −0,1–30, 20–60,1.

**Test_Steps**

1. Gửi `PATCH .../sensors/{channel}` với từng cặp.

**Expected_Result**

- 3 cặp hợp lệ trả `200`.
- 6 cặp còn lại trả `422`, ngưỡng cũ giữ nguyên.

**Bằng chứng:** Bảng 9 dòng mã HTTP.

**Dọn dẹp:** Đặt lại ngưỡng thử.

**Ghi chú:** Dải lấy từ HW-001 đến HW-003 ([SRS:397](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L397)). Bộ giả lập đang dùng TDS 0–2000 và nhiệt độ 0–50, cần sửa theo dải đã chốt ở [V-35](../TEST-PLAN.md#v-35).

<a id="tc-pond-0903"></a>

#### TC-POND-09.03 · Biên ngưỡng mực nước

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-POND-09 |
| Requirement_IDs | FR-POND-004 | Acceptance Criteria | FR-POND-004: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- `AO-A` đang dùng ngưỡng thử.

**Test_Data**

- Đơn vị phần trăm: 0–100 (hợp lệ), −1–100, 0–101.

**Test_Steps**

1. Gửi `PATCH .../sensors/LEVEL` với từng cặp.

**Expected_Result**

- Cặp đầu trả `200`.
- Hai cặp sau trả `422`, ngưỡng 0–100 vừa lưu giữ nguyên.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Đặt lại ngưỡng thử.

**Ghi chú:** [V-35](../TEST-PLAN.md#v-35) đã chốt phần này ngày 01/01/2027: mực nước tính bằng phần trăm, dải 0–100. SRS còn nói mực nước là "chiều cao hoặc phần trăm" ([SRS:400](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L400)).

<a id="tc-pond-0904"></a>

#### TC-POND-09.04 · Giá trị ngưỡng không phải số

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-09 |
| Requirement_IDs | FR-POND-004 | Acceptance Criteria | FR-POND-004: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` đang dùng ngưỡng thử.

**Test_Data**

- A: `min` = `"thap"`. B: thiếu `max`. C: `holdSeconds` = −1. D: `holdSeconds` = 0. E: thân `{}`. F: kênh `O2`.

**Test_Steps**

1. Gửi `PATCH .../sensors/PH` (F dùng `.../sensors/O2`).

**Expected_Result**

- A, B, C, E, F trả `422`.
- D trả `200`.

**Bằng chứng:** Phản hồi HTTP từng biến thể.

**Dọn dẹp:** Đặt lại ngưỡng thử.

**Ghi chú:** `holdSeconds` tối thiểu 0 theo [openapi:1008](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1008).

<a id="tc-pond-0905"></a>

#### TC-POND-09.05 · Form ngưỡng báo lỗi ngay tại ô nhập

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-09 |
| Requirement_IDs | FR-POND-004;UI-004 | Acceptance Criteria | FR-POND-004: Quy tắc |
| Test_Level | SYSTEM | Test_Type | USABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Web mở form ngưỡng pH của `AO-A`.

**Test_Data**

- 8,5–6,5; 0–15; để trống ô tối đa.

**Test_Steps**

1. Nhập từng cặp, bấm Lưu.
2. Xem tab Network.

**Expected_Result**

- Có câu lỗi cạnh ô sai, tiếng Việt, nói rõ cần sửa gì.
- Không có yêu cầu `PATCH` nào được gửi khi dữ liệu còn sai.
- Số đang lưu trên máy chủ không đổi sau khi tải lại trang.

**Bằng chứng:** Ảnh từng biến thể, tab Network.

**Dọn dẹp:** Không cần.

<a id="tc-pond-10"></a>

### TC-POND-10: Hộp thoại xác nhận khi tắt TEMP hoặc PH

Yêu cầu: `FR-POND-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-pond-1001"></a>

#### TC-POND-10.01 · Hộp thoại nêu đúng rủi ro

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-10 |
| Requirement_IDs | FR-POND-003;UI-004 | Acceptance Criteria | FR-POND-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | USABILITY;FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Web mở cấu hình kênh của `AO-A`, 4 kênh đang bật.

**Test_Data**

- 4 kênh `TEMP`, `PH`, `TDS`, `LEVEL`.

**Test_Steps**

1. Bấm *Tắt cảm biến phần cứng* cho từng kênh. Với `TEMP`, `PH` thì đọc hộp thoại rồi bấm Hủy.

**Expected_Result**

- `TEMP`: hộp thoại nói cổng an toàn cho ăn chuyển sang hồ sơ `NO_TEMP` và **không còn kiểm tra** nhiệt độ trước khi xả.
- `PH`: tương tự với `NO_PH` và pH.
- `TDS`, `LEVEL`: không có hộp thoại về cổng an toàn cho ăn.

**Bằng chứng:** Ảnh hai hộp thoại.

**Dọn dẹp:** Bật lại `TDS`, `LEVEL`.

<a id="tc-pond-1002"></a>

#### TC-POND-10.02 · Hủy hộp thoại thì không có gì thay đổi

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-POND-10 |
| Requirement_IDs | FR-POND-003 | Acceptance Criteria | FR-POND-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `AO-A` 4 kênh bật, hồ sơ an toàn `FULL`. Mở [TT-08](README.md#tt-08).

**Test_Data**

- Kênh `TEMP`.

**Test_Steps**

1. Bấm tắt `TEMP` trên web, bấm Hủy.
2. Chờ 10 giây. Đọc kênh, hồ sơ cho ăn, lệnh MQTT, `audit_logs`.

**Expected_Result**

- `TEMP.isSamplingEnabled` = `true`.
- `safetyProfile` = `FULL`.
- 0 lệnh `SET_MASK`, 0 sự kiện `SensorMaskChanged`, 0 dòng `SAFETY_PROFILE_CHANGED` mới.

**Bằng chứng:** Ảnh web, phản hồi HTTP, nhật ký MQTT, kết quả truy vấn.

**Dọn dẹp:** Không cần.

<a id="tc-pond-1003"></a>

#### TC-POND-10.03 · Gọi API tắt TEMP mà chưa xác nhận

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-POND-10 |
| Requirement_IDs | FR-POND-003;FR-FEED-002 | Acceptance Criteria | FR-POND-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `AO-A` 4 kênh bật.

**Test_Data**

- `{"isSamplingEnabled": false}` cho `TEMP`, không có dấu hiệu xác nhận.

**Test_Steps**

1. Gửi `PATCH .../sensors/TEMP`.
2. Đọc lại kênh.
3. Gửi lại, thân yêu cầu có thêm trường xác nhận.

**Expected_Result**

- Bước 1 trả `409`. Bước 2: kênh vẫn bật.
- Bước 3 trả `200`, kênh `TEMP` tắt.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Bật lại kênh.

**Ghi chú:** [V-07](../TEST-PLAN.md#v-07) đã chốt. Tên trường lấy theo `openapi.yaml` do OOP-37 cập nhật. Bản hợp đồng cũ có `409` nhưng chưa có trường này ([openapi:412](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L412)).

<a id="tc-pond-1004"></a>

#### TC-POND-10.04 · Xác nhận tắt PH thì ghi nhật ký kiểm toán

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-POND-10 |
| Requirement_IDs | FR-POND-003;NFR-SEC-004;FR-FEED-002 | Acceptance Criteria | FR-POND-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 3 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `AO-A` 4 kênh bật, hồ sơ `FULL`.

**Test_Data**

- Tắt `PH`, thân yêu cầu có trường xác nhận.

**Test_Steps**

1. Gửi yêu cầu tắt có xác nhận.
2. Đọc hồ sơ cho ăn sau 5 giây.
3. Tìm dòng `SAFETY_PROFILE_CHANGED` mới nhất trong `identity_schema.audit_logs`.

**Expected_Result**

- `safetyProfile` = `NO_PH`.
- Đúng 1 dòng kiểm toán, `user_id` là `TK-A`, `correlation_id` bằng `X-Correlation-ID` đã gửi.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** Bật lại `PH`, hồ sơ phải về `FULL`.

**Ghi chú:** [V-07](../TEST-PLAN.md#v-07) đã chốt. Tên trường lấy theo `openapi.yaml` do OOP-37 cập nhật.
