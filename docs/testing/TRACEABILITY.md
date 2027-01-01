# Ma trận truy vết yêu cầu

| Mục | Giá trị |
|---|---|
| Phiên bản | 0.1 (bản nháp chờ duyệt) |
| Mốc | SRS v1.6, openapi 0.2.1, asyncapi 0.2.0 |
| Jira | Đọc ngày 26/12/2026, chỉ đọc |

Đường đi: yêu cầu → tiêu chí nghiệm thu (AC) → ca kiểm thử → task Jira. Kế hoạch chung ở [TEST-PLAN.md](TEST-PLAN.md), nội dung ca ở [test-cases](test-cases/README.md).

**Mục lục:** [1. Kết quả phủ](#1-kết-quả-phủ) · [2. Yêu cầu chức năng](#2-yêu-cầu-chức-năng) · [3. Yêu cầu phi chức năng](#3-yêu-cầu-phi-chức-năng) · [4. Giao diện, phần cứng, ràng buộc](#4-giao-diện-phần-cứng-ràng-buộc) · [5. Hồ sơ kiểm thử đã có](#5-hồ-sơ-kiểm-thử-đã-có) · [6. Việc còn thiếu trên Jira](#6-việc-còn-thiếu-trên-jira)

**Cách đọc**

- Tiêu chí được đánh số theo thứ tự trong SRS. Nội dung ở đây có rút gọn, câu đầy đủ ở liên kết `SRS:…`.
- Dòng "Quy tắc khác" là ca kiểm phần Đầu vào, Xử lý, Xử lý lỗi của yêu cầu, không gắn với tiêu chí nào.
- Cột Jira nối theo tên task. Task có thể chỉ làm một phần yêu cầu. Người phụ trách sprint xác nhận lại khi lập kế hoạch.

## 1. Kết quả phủ

| Đối tượng | Có ca | Tổng |
|---|---:|---:|
| Yêu cầu chức năng (FR) | 26 | 26 |
| Yêu cầu phi chức năng (NFR) | 18 | 18 |
| Mã `TC-*` của SRS | 78 | 78 |
| Tiêu chí nghiệm thu của FR | 58 | 58 |

"Có ca" nghĩa là đã thiết kế, chưa chạy. Chưa có kết quả đạt hay không đạt nào.

### Tiêu chí chưa có ca

Không có. Cả 58 tiêu chí đều có ít nhất một ca.

### Tiêu chí có ca nhưng chưa kiểm được trọn vẹn

Các ca dưới đây đều chờ chốt yêu cầu. Chưa chốt thì tiêu chí chưa có kết luận. Riêng `FR-POND-004` AC2 đã kết luận được phần đọc lại kênh nhận ở [POND-08.05](test-cases/POND.md#tc-pond-0805).

| Tiêu chí | Ca | Vấn đề phải chốt |
|---|---|---|
| FR-POND-004 AC2 | [POND-08.04](test-cases/POND.md#tc-pond-0804) | [V-36](TEST-PLAN.md#v-36), phần sự kiện và `svc-notification` |
| FR-FEED-004 AC3 | [FEED-08.13](test-cases/FEED.md#tc-feed-0813) | [V-06](TEST-PLAN.md#v-06) |
| FR-OPS-003 AC1 | [OPS-04.02](test-cases/OPS.md#tc-ops-0402) | [V-48](TEST-PLAN.md#v-48) |
| FR-OPS-004 AC1 | [OPS-06.01](test-cases/OPS.md#tc-ops-0601), [OPS-06.04](test-cases/OPS.md#tc-ops-0604) | [V-48](TEST-PLAN.md#v-48) |

## 2. Yêu cầu chức năng

### FR-AUTH-001: Xác Thực Người Dùng và Phân Quyền Truy Cập Theo Vai Trò

Nguồn: [SRS:439](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L439). Mã ca gốc: `TC-AUTH-01`, `TC-AUTH-02`. Tổng 34 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:466](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L466)) | Người dùng thuộc mỗi vai trò trong 6 vai trò chỉ nhìn thấy và gọi được API thuộc phạm vi nghiệp vụ được cấp phép. | [AUTH-01.01](test-cases/AUTH.md#tc-auth-0101), [AUTH-01.02](test-cases/AUTH.md#tc-auth-0102), [AUTH-01.09](test-cases/AUTH.md#tc-auth-0109), [AUTH-01.10](test-cases/AUTH.md#tc-auth-0110), [AUTH-01.21](test-cases/AUTH.md#tc-auth-0121), [AUTH-02.01](test-cases/AUTH.md#tc-auth-0201), [AUTH-02.12](test-cases/AUTH.md#tc-auth-0212) |
| AC2 ([SRS:467](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L467)) | Khách hàng A không thể đọc dữ liệu cảm biến, luồng video hay điều khiển thiết bị thuộc ao nuôi của Khách hàng B trong 100% các phép thử truy cập chéo. | [AUTH-01.16](test-cases/AUTH.md#tc-auth-0116), [AUTH-02.02](test-cases/AUTH.md#tc-auth-0202), [AUTH-02.03](test-cases/AUTH.md#tc-auth-0203), [AUTH-02.04](test-cases/AUTH.md#tc-auth-0204), [AUTH-02.05](test-cases/AUTH.md#tc-auth-0205), [AUTH-02.06](test-cases/AUTH.md#tc-auth-0206), [AUTH-02.07](test-cases/AUTH.md#tc-auth-0207), [AUTH-02.08](test-cases/AUTH.md#tc-auth-0208) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [AUTH-01.03](test-cases/AUTH.md#tc-auth-0103), [AUTH-01.04](test-cases/AUTH.md#tc-auth-0104), [AUTH-01.05](test-cases/AUTH.md#tc-auth-0105), [AUTH-01.06](test-cases/AUTH.md#tc-auth-0106), [AUTH-01.07](test-cases/AUTH.md#tc-auth-0107), [AUTH-01.08](test-cases/AUTH.md#tc-auth-0108), [AUTH-01.11](test-cases/AUTH.md#tc-auth-0111), [AUTH-01.12](test-cases/AUTH.md#tc-auth-0112), [AUTH-01.13](test-cases/AUTH.md#tc-auth-0113), [AUTH-01.14](test-cases/AUTH.md#tc-auth-0114), [AUTH-01.15](test-cases/AUTH.md#tc-auth-0115), [AUTH-01.17](test-cases/AUTH.md#tc-auth-0117), [AUTH-01.18](test-cases/AUTH.md#tc-auth-0118), [AUTH-01.19](test-cases/AUTH.md#tc-auth-0119), [AUTH-01.20](test-cases/AUTH.md#tc-auth-0120), [AUTH-01.22](test-cases/AUTH.md#tc-auth-0122), [AUTH-02.09](test-cases/AUTH.md#tc-auth-0209), [AUTH-02.10](test-cases/AUTH.md#tc-auth-0210), [AUTH-02.11](test-cases/AUTH.md#tc-auth-0211) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [MON-03.14](test-cases/MON.md#tc-mon-0314), [DEV-01.08](test-cases/DEV.md#tc-dev-0108), [DEV-02.06](test-cases/DEV.md#tc-dev-0206), [MICRO-03.03](test-cases/MICRO.md#tc-micro-0303), [NFR-05.03](test-cases/NFR.md#tc-nfr-0503), [NFR-07.04](test-cases/NFR.md#tc-nfr-0704) |

Jira tính năng: OOP-26, OOP-27, OOP-30. Jira kiểm thử: OOP-49, OOP-50, OOP-61. Phần chưa có task tính năng: quản lý tài khoản nhân viên.

### FR-POND-001: Quản Lý Đa Hồ Sơ Ao Nuôi và Gắn Kết Bo Mạch Qua Địa Chỉ MAC

Nguồn: [SRS:473](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L473). Mã ca gốc: `TC-POND-01`, `TC-POND-02`. Tổng 18 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:500](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L500)) | Một tài khoản khách hàng tạo và chuyển đổi mượt mà giữa tối thiểu 2 hồ sơ ao khác nhau (ví dụ: Ao tuần hoàn RAS và Bể ươm giống). | [POND-01.01](test-cases/POND.md#tc-pond-0101), [POND-01.03](test-cases/POND.md#tc-pond-0103) |
| AC2 ([SRS:501](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L501)) | Hệ thống ngăn chặn 100% trường hợp hai hồ sơ ao đang hoạt động gắn trùng cùng một địa chỉ MAC tại cùng một thời điểm. | [POND-02.01](test-cases/POND.md#tc-pond-0201), [POND-02.02](test-cases/POND.md#tc-pond-0202), [POND-02.04](test-cases/POND.md#tc-pond-0204) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [POND-01.02](test-cases/POND.md#tc-pond-0102), [POND-01.04](test-cases/POND.md#tc-pond-0104), [POND-01.05](test-cases/POND.md#tc-pond-0105), [POND-01.06](test-cases/POND.md#tc-pond-0106), [POND-01.07](test-cases/POND.md#tc-pond-0107), [POND-01.08](test-cases/POND.md#tc-pond-0108), [POND-01.09](test-cases/POND.md#tc-pond-0109), [POND-02.03](test-cases/POND.md#tc-pond-0203), [POND-02.05](test-cases/POND.md#tc-pond-0205), [POND-02.06](test-cases/POND.md#tc-pond-0206), [POND-02.07](test-cases/POND.md#tc-pond-0207), [POND-02.08](test-cases/POND.md#tc-pond-0208), [POND-02.09](test-cases/POND.md#tc-pond-0209) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [OPS-04.03](test-cases/OPS.md#tc-ops-0403), [ADM-01.04](test-cases/ADM.md#tc-adm-0104), [NFR-05.05](test-cases/NFR.md#tc-nfr-0505), [NFR-06.02](test-cases/NFR.md#tc-nfr-0602), [INFRA-07.01](test-cases/INFRA.md#tc-infra-0701), [INFRA-07.02](test-cases/INFRA.md#tc-infra-0702), [INFRA-07.03](test-cases/INFRA.md#tc-infra-0703) |

Jira tính năng: OOP-28, OOP-29, OOP-30, OOP-56. Jira kiểm thử: OOP-47, OOP-48, OOP-49.

### FR-POND-002: Tùy Biến Bố Cục Thẻ Widget Trên Bảng Điều Khiển Chính

Nguồn: [SRS:505](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L505). Mã ca gốc: `TC-POND-03`, `TC-POND-04`. Tổng 10 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:529](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L529)) | Người dùng có thể thêm mới, gỡ bỏ, thay đổi kích thước và kéo thả đổi chỗ bất kỳ thẻ cảm biến hoặc thẻ công tắc thiết bị nào. | [POND-03.01](test-cases/POND.md#tc-pond-0301), [POND-03.02](test-cases/POND.md#tc-pond-0302), [POND-03.03](test-cases/POND.md#tc-pond-0303), [POND-03.04](test-cases/POND.md#tc-pond-0304) |
| AC2 ([SRS:530](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L530)) | Sau khi tải lại trang (F5) hoặc đăng nhập lại, bố cục thẻ của từng ao được khôi phục chính xác 100% như lần lưu gần nhất. | [POND-04.01](test-cases/POND.md#tc-pond-0401), [POND-04.02](test-cases/POND.md#tc-pond-0402), [POND-04.04](test-cases/POND.md#tc-pond-0404) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [POND-03.05](test-cases/POND.md#tc-pond-0305), [POND-03.06](test-cases/POND.md#tc-pond-0306), [POND-04.03](test-cases/POND.md#tc-pond-0403) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [NFR-12.01](test-cases/NFR.md#tc-nfr-1201) |

Jira tính năng: OOP-37, OOP-44. Jira kiểm thử: Chưa có.

### FR-POND-003: Cơ Chế Kép Tách Biệt Giữa Ẩn Thẻ Giao Diện (`Hide`) và Vô Hiệu Hóa Lấy Mẫu Phần Cứng (`Disable`)

Nguồn: [SRS:534](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L534). Mã ca gốc: `TC-POND-05`, `TC-POND-06`, `TC-POND-07`, `TC-POND-10`. Tổng 19 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:562](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L562)) | Khi một cảm biến ở trạng thái `Hide`, thẻ biến mất khỏi dashboard chính nhưng dữ liệu mới vẫn tiếp tục ghi vào biểu đồ lịch sử và cảnh báo vượt ngưỡng vẫn kích hoạt bình thường. | [POND-05.01](test-cases/POND.md#tc-pond-0501), [POND-05.02](test-cases/POND.md#tc-pond-0502), [POND-05.03](test-cases/POND.md#tc-pond-0503), [POND-05.04](test-cases/POND.md#tc-pond-0504) |
| AC2 ([SRS:563](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L563)) | Khi một cảm biến ở trạng thái `Disable` (kể cả khi cổng vật lý không cắm đầu dò), STM32 ngừng gửi giá trị đo của kênh đó sau khi nhận `ACK` và không phát sinh bất kỳ cảnh báo giả nào. | [POND-06.01](test-cases/POND.md#tc-pond-0601), [POND-06.02](test-cases/POND.md#tc-pond-0602), [POND-06.03](test-cases/POND.md#tc-pond-0603), [POND-06.04](test-cases/POND.md#tc-pond-0604), [POND-06.05](test-cases/POND.md#tc-pond-0605), [POND-06.06](test-cases/POND.md#tc-pond-0606), [POND-07.03](test-cases/POND.md#tc-pond-0703) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [POND-06.07](test-cases/POND.md#tc-pond-0607), [POND-07.01](test-cases/POND.md#tc-pond-0701), [POND-07.02](test-cases/POND.md#tc-pond-0702), [POND-07.04](test-cases/POND.md#tc-pond-0704), [POND-10.01](test-cases/POND.md#tc-pond-1001), [POND-10.02](test-cases/POND.md#tc-pond-1002), [POND-10.03](test-cases/POND.md#tc-pond-1003), [POND-10.04](test-cases/POND.md#tc-pond-1004) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [MON-03.10](test-cases/MON.md#tc-mon-0310), [MON-05.04](test-cases/MON.md#tc-mon-0504), [MON-07.06](test-cases/MON.md#tc-mon-0706), [FEED-14.01](test-cases/FEED.md#tc-feed-1401), [FEED-14.02](test-cases/FEED.md#tc-feed-1402), [FEED-14.03](test-cases/FEED.md#tc-feed-1403), [FEED-14.05](test-cases/FEED.md#tc-feed-1405), [FEED-14.06](test-cases/FEED.md#tc-feed-1406), [DEV-03.09](test-cases/DEV.md#tc-dev-0309), [NFR-12.01](test-cases/NFR.md#tc-nfr-1201), [NFR-13.04](test-cases/NFR.md#tc-nfr-1304), [NFR-14.01](test-cases/NFR.md#tc-nfr-1401), [NFR-14.02](test-cases/NFR.md#tc-nfr-1402) |

Jira tính năng: OOP-37, OOP-41, OOP-45. Jira kiểm thử: Chưa có.

### FR-POND-004: Cấu Hình Ngưỡng Cảnh Báo và Thông Báo Độc Lập Theo Từng Chỉ Số

Nguồn: [SRS:567](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L567). Mã ca gốc: `TC-POND-08`, `TC-POND-09`. Tổng 10 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:591](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L591)) | Hai ao nuôi dưới cùng một tài khoản có thể lưu và vận hành hai bộ ngưỡng pH và nhiệt độ hoàn toàn khác nhau. | [POND-08.01](test-cases/POND.md#tc-pond-0801), [POND-08.02](test-cases/POND.md#tc-pond-0802) |
| AC2 ([SRS:592](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L592)) | Người dùng có thể bật cảnh báo qua Email cho pH nhưng chỉ bật cảnh báo trên Web cho mực nước một cách độc lập. | [POND-08.04](test-cases/POND.md#tc-pond-0804), [POND-08.05](test-cases/POND.md#tc-pond-0805) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [POND-08.03](test-cases/POND.md#tc-pond-0803), [POND-09.01](test-cases/POND.md#tc-pond-0901), [POND-09.02](test-cases/POND.md#tc-pond-0902), [POND-09.03](test-cases/POND.md#tc-pond-0903), [POND-09.04](test-cases/POND.md#tc-pond-0904), [POND-09.05](test-cases/POND.md#tc-pond-0905) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [NFR-12.01](test-cases/NFR.md#tc-nfr-1201) |

Jira tính năng: OOP-43. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: kênh nhận thông báo, form ngưỡng trên web.

### FR-MON-001: Hiển Thị Telemetry Thời Gian Thực, Trạng Thái Kết Nối và Biểu Đồ Lịch Sử

Nguồn: [SRS:598](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L598). Mã ca gốc: `TC-MON-01`, `TC-MON-02`. Tổng 22 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:623](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L623)) | Số liệu mới từ bo mạch hiển thị lên dashboard của người dùng với độ trễ truyền thông dưới 1 giây trong điều kiện mạng bình thường. | [MON-01.01](test-cases/MON.md#tc-mon-0101), [MON-01.02](test-cases/MON.md#tc-mon-0102), [MON-01.03](test-cases/MON.md#tc-mon-0103), [MON-01.11](test-cases/MON.md#tc-mon-0111) |
| AC2 ([SRS:624](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L624)) | Biểu đồ lịch sử hỗ trợ thu phóng, xem giá trị chi tiết tại từng điểm thời gian cho cả 4 thông số nước. | [MON-02.01](test-cases/MON.md#tc-mon-0201), [MON-02.04](test-cases/MON.md#tc-mon-0204), [MON-02.05](test-cases/MON.md#tc-mon-0205), [MON-02.06](test-cases/MON.md#tc-mon-0206) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [MON-01.04](test-cases/MON.md#tc-mon-0104), [MON-01.05](test-cases/MON.md#tc-mon-0105), [MON-01.06](test-cases/MON.md#tc-mon-0106), [MON-01.07](test-cases/MON.md#tc-mon-0107), [MON-01.08](test-cases/MON.md#tc-mon-0108), [MON-01.09](test-cases/MON.md#tc-mon-0109), [MON-01.10](test-cases/MON.md#tc-mon-0110), [MON-01.12](test-cases/MON.md#tc-mon-0112), [MON-02.02](test-cases/MON.md#tc-mon-0202), [MON-02.03](test-cases/MON.md#tc-mon-0203), [MON-02.07](test-cases/MON.md#tc-mon-0207), [MON-02.08](test-cases/MON.md#tc-mon-0208), [MON-02.09](test-cases/MON.md#tc-mon-0209), [MON-02.10](test-cases/MON.md#tc-mon-0210) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [POND-01.08](test-cases/POND.md#tc-pond-0108), [POND-06.06](test-cases/POND.md#tc-pond-0606), [OPS-04.03](test-cases/OPS.md#tc-ops-0403), [MICRO-01.01](test-cases/MICRO.md#tc-micro-0101), [MICRO-02.01](test-cases/MICRO.md#tc-micro-0201), [NFR-01.03](test-cases/NFR.md#tc-nfr-0103), [NFR-01.04](test-cases/NFR.md#tc-nfr-0104), [NFR-02.03](test-cases/NFR.md#tc-nfr-0203), [INFRA-11.01](test-cases/INFRA.md#tc-infra-1101), [INFRA-11.02](test-cases/INFRA.md#tc-infra-1102), [INFRA-11.03](test-cases/INFRA.md#tc-infra-1103) |

Jira tính năng: OOP-7, OOP-9, OOP-29, OOP-38, OOP-44. Jira kiểm thử: OOP-21, OOP-22, OOP-47.

### FR-MON-002: Phát Cảnh Báo Tức Thời Đa Kênh Khi Vượt Ngưỡng Hoặc Mất Kết Nối

Nguồn: [SRS:628](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L628). Mã ca gốc: `TC-MON-03`, `TC-MON-04`. Tổng 20 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:658](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L658)) | Cảnh báo Web xuất hiện trong vòng 3 giây và lệnh gửi Email/Messaging được phát đi trong vòng 10 giây kể từ khi hệ thống ghi nhận điểm dữ liệu vượt ngưỡng. | [MON-03.01](test-cases/MON.md#tc-mon-0301), [MON-03.02](test-cases/MON.md#tc-mon-0302), [MON-03.04](test-cases/MON.md#tc-mon-0304), [MON-03.06](test-cases/MON.md#tc-mon-0306), [MON-03.07](test-cases/MON.md#tc-mon-0307), [MON-03.08](test-cases/MON.md#tc-mon-0308) |
| AC2 ([SRS:659](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L659)) | Các kênh cảm biến đã chuyển sang trạng thái `Disable` không kích hoạt bất kỳ thông báo cảnh báo vượt ngưỡng nào. | [MON-03.10](test-cases/MON.md#tc-mon-0310) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [MON-03.03](test-cases/MON.md#tc-mon-0303), [MON-03.05](test-cases/MON.md#tc-mon-0305), [MON-03.09](test-cases/MON.md#tc-mon-0309), [MON-03.11](test-cases/MON.md#tc-mon-0311), [MON-03.12](test-cases/MON.md#tc-mon-0312), [MON-03.13](test-cases/MON.md#tc-mon-0313), [MON-03.14](test-cases/MON.md#tc-mon-0314), [MON-03.15](test-cases/MON.md#tc-mon-0315), [MON-04.01](test-cases/MON.md#tc-mon-0401), [MON-04.02](test-cases/MON.md#tc-mon-0402), [MON-04.03](test-cases/MON.md#tc-mon-0403), [MON-04.04](test-cases/MON.md#tc-mon-0404), [MON-04.05](test-cases/MON.md#tc-mon-0405) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [POND-05.03](test-cases/POND.md#tc-pond-0503), [POND-06.03](test-cases/POND.md#tc-pond-0603), [POND-08.02](test-cases/POND.md#tc-pond-0802), [POND-08.04](test-cases/POND.md#tc-pond-0804), [MON-05.06](test-cases/MON.md#tc-mon-0506), [DEV-04.02](test-cases/DEV.md#tc-dev-0402), [MICRO-02.03](test-cases/MICRO.md#tc-micro-0203) |

Jira tính năng: OOP-29, OOP-43. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: gửi thông báo Web, Email, Messaging.

### FR-MON-003: Dự Báo Xu Hướng Suy Giảm Chất Lượng Nước Bằng Học Máy Chuỗi Thời Gian

Nguồn: [SRS:663](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L663). Mã ca gốc: `TC-MON-05`, `TC-MON-06`. Tổng 10 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:688](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L688)) | Mô hình chạy hoàn toàn trên máy chủ chuyên dụng, không tiêu tốn tài nguyên CPU/RAM của vi điều khiển STM32/ESP32. | [MON-05.07](test-cases/MON.md#tc-mon-0507) |
| AC2 ([SRS:689](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L689)) | Khi đưa vào chuỗi dữ liệu thử nghiệm có xu hướng suy giảm liên tục tiến về ngưỡng nguy hiểm, hệ thống phát cảnh báo sớm trước thời điểm giá trị thực chạm ngưỡng tới hạn. | [MON-05.01](test-cases/MON.md#tc-mon-0501), [MON-05.02](test-cases/MON.md#tc-mon-0502) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [MON-05.03](test-cases/MON.md#tc-mon-0503), [MON-05.04](test-cases/MON.md#tc-mon-0504), [MON-05.05](test-cases/MON.md#tc-mon-0505), [MON-05.06](test-cases/MON.md#tc-mon-0506), [MON-05.08](test-cases/MON.md#tc-mon-0508), [MON-06.01](test-cases/MON.md#tc-mon-0601), [MON-06.02](test-cases/MON.md#tc-mon-0602) |

Jira tính năng: Chưa có. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: toàn bộ dự báo.

### FR-MON-004: Trợ Lý Kỹ Thuật Chatbot RAG Tích Hợp Ngữ Cảnh Telemetry Thời Gian Thực

Nguồn: [SRS:693](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L693). Mã ca gốc: `TC-MON-07`, `TC-MON-08`. Tổng 11 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:720](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L720)) | Trong bộ 20 câu hỏi kiểm thử khi đã chọn ao, log prompt của cả 20 phiên đều chứa đúng giá trị cảm biến mới nhất của ao đó mà người dùng không cần gõ tay lại số liệu. | [MON-07.01](test-cases/MON.md#tc-mon-0701) |
| AC2 ([SRS:721](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L721)) | Câu trả lời hiển thị kèm trích dẫn tài liệu hướng dẫn chuẩn (SOP/Reference Manual) từ cơ sở dữ liệu vector. | [MON-07.02](test-cases/MON.md#tc-mon-0702), [MON-07.03](test-cases/MON.md#tc-mon-0703) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [MON-07.04](test-cases/MON.md#tc-mon-0704), [MON-07.05](test-cases/MON.md#tc-mon-0705), [MON-07.06](test-cases/MON.md#tc-mon-0706), [MON-07.07](test-cases/MON.md#tc-mon-0707), [MON-08.01](test-cases/MON.md#tc-mon-0801), [MON-08.02](test-cases/MON.md#tc-mon-0802), [MON-08.03](test-cases/MON.md#tc-mon-0803), [MON-08.04](test-cases/MON.md#tc-mon-0804) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [AUTH-02.08](test-cases/AUTH.md#tc-auth-0208), [MICRO-01.03](test-cases/MICRO.md#tc-micro-0103), [MICRO-01.04](test-cases/MICRO.md#tc-micro-0104), [NFR-02.04](test-cases/NFR.md#tc-nfr-0204) |

Jira tính năng: Chưa có. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: toàn bộ trợ lý.

### FR-FEED-001: Cấu Hình Hạn Mức Thức Ăn Ngày, Khung Giờ, Thời Gian Nghỉ Bắt Buộc và Vùng Ăn

Nguồn: [SRS:727](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L727). Mã ca gốc: `TC-FEED-01`, `TC-FEED-02`, `TC-FEED-15`, `TC-FEED-16`, `TC-FEED-17`. Tổng 34 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:760](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L760)) | Người dùng thiết lập và cập nhật được hạn mức ngày, nhiều khung giờ trong ngày và thời gian nghỉ bắt buộc cho riêng từng ao nuôi. | [FEED-01.01](test-cases/FEED.md#tc-feed-0101), [FEED-01.02](test-cases/FEED.md#tc-feed-0102), [FEED-01.03](test-cases/FEED.md#tc-feed-0103), [FEED-01.04](test-cases/FEED.md#tc-feed-0104), [FEED-01.05](test-cases/FEED.md#tc-feed-0105), [FEED-01.06](test-cases/FEED.md#tc-feed-0106), [FEED-01.07](test-cases/FEED.md#tc-feed-0107), [FEED-01.08](test-cases/FEED.md#tc-feed-0108), [FEED-01.09](test-cases/FEED.md#tc-feed-0109), [FEED-01.10](test-cases/FEED.md#tc-feed-0110), [FEED-01.11](test-cases/FEED.md#tc-feed-0111), [FEED-01.12](test-cases/FEED.md#tc-feed-0112), [FEED-01.13](test-cases/FEED.md#tc-feed-0113), [FEED-01.14](test-cases/FEED.md#tc-feed-0114), [FEED-01.15](test-cases/FEED.md#tc-feed-0115), [FEED-01.16](test-cases/FEED.md#tc-feed-0116) |
| AC2 ([SRS:761](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L761)) | Bộ đếm lượng thức ăn tích lũy trong ngày tự động đặt lại (reset) đúng mốc `00:00` theo múi giờ trại nuôi và lưu vết lịch sử tiêu thụ theo ngày. | [FEED-02.01](test-cases/FEED.md#tc-feed-0201), [FEED-02.02](test-cases/FEED.md#tc-feed-0202), [FEED-02.03](test-cases/FEED.md#tc-feed-0203), [FEED-02.04](test-cases/FEED.md#tc-feed-0204), [FEED-02.05](test-cases/FEED.md#tc-feed-0205), [FEED-02.06](test-cases/FEED.md#tc-feed-0206) |
| AC3 ([SRS:762](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L762)) | Hai ao có vùng ăn và ngưỡng thị giác khác nhau; đổi cấu hình của ao này không làm thay đổi ao kia và không phải sửa mã nguồn. | [FEED-15.01](test-cases/FEED.md#tc-feed-1501), [FEED-15.02](test-cases/FEED.md#tc-feed-1502), [FEED-15.03](test-cases/FEED.md#tc-feed-1503), [FEED-15.04](test-cases/FEED.md#tc-feed-1504), [FEED-15.05](test-cases/FEED.md#tc-feed-1505) |
| AC4 ([SRS:763](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L763)) | Ao chưa chạy thử đạt hoặc vừa đổi vùng ăn thì không chạy chu trình thích ứng, nhưng lệnh tay và lịch hẹn giờ vẫn hoạt động. | [FEED-16.01](test-cases/FEED.md#tc-feed-1601), [FEED-16.02](test-cases/FEED.md#tc-feed-1602), [FEED-16.03](test-cases/FEED.md#tc-feed-1603), [FEED-16.04](test-cases/FEED.md#tc-feed-1604), [FEED-17.01](test-cases/FEED.md#tc-feed-1701), [FEED-17.02](test-cases/FEED.md#tc-feed-1702), [FEED-17.03](test-cases/FEED.md#tc-feed-1703) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [NFR-15.02](test-cases/NFR.md#tc-nfr-1502) |

Jira tính năng: Chưa có. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: toàn bộ.

### FR-FEED-002: Khóa Liên Động An Toàn và Kiểm Tra Hạn Mức Tổng Hợp Tự Động Từ Bảng Chân Trị (Decoder + OR Gate)

Nguồn: [SRS:767](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L767). Mã ca gốc: `TC-FEED-03`, `TC-FEED-04`, `TC-FEED-14`. Tổng 42 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:808](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L808)) | Bộ kiểm thử đơn vị quét đủ $4 \times 32 = 128$ dòng (4 hồ sơ × 32 tổ hợp). Kết quả mong đợi của từng dòng được sinh độc lập từ luật "mọi biến bắt buộc bằng 1", không chép từ mã cần… | [FEED-03.01](test-cases/FEED.md#tc-feed-0301), [FEED-03.02](test-cases/FEED.md#tc-feed-0302), [FEED-03.03](test-cases/FEED.md#tc-feed-0303), [FEED-03.04](test-cases/FEED.md#tc-feed-0304), [FEED-03.05](test-cases/FEED.md#tc-feed-0305) |
| AC2 ([SRS:809](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L809)) | Ở hồ sơ `NO_TEMP`, tổ hợp $m_{15}$ cho phép xả; ở hồ sơ `FULL`, cùng tổ hợp đó bị chặn. | [FEED-04.05](test-cases/FEED.md#tc-feed-0405), [FEED-14.01](test-cases/FEED.md#tc-feed-1401), [FEED-14.02](test-cases/FEED.md#tc-feed-1402), [FEED-14.03](test-cases/FEED.md#tc-feed-1403), [FEED-14.04](test-cases/FEED.md#tc-feed-1404), [FEED-14.05](test-cases/FEED.md#tc-feed-1405), [FEED-14.06](test-cases/FEED.md#tc-feed-1406), [FEED-14.07](test-cases/FEED.md#tc-feed-1407) |
| AC3 ([SRS:810](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L810)) | Mọi mặt nạ có bit ngoài `0x80808080` bị cả cloud lẫn STM32 từ chối. | [FEED-14.08](test-cases/FEED.md#tc-feed-1408), [FEED-14.09](test-cases/FEED.md#tc-feed-1409), [FEED-14.10](test-cases/FEED.md#tc-feed-1410) |
| AC4 ([SRS:811](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L811)) | Trong mọi ca kiểm thử vi phạm một điều kiện (máy bơm vừa chạy, pH vượt ngưỡng, hết hạn mức ngày...), không có xung nào được phát, kể cả khi lệnh đến từ nút tay hoặc lịch hẹn giờ. | [FEED-03.06](test-cases/FEED.md#tc-feed-0306), [FEED-03.07](test-cases/FEED.md#tc-feed-0307), [FEED-03.08](test-cases/FEED.md#tc-feed-0308), [FEED-03.09](test-cases/FEED.md#tc-feed-0309), [FEED-03.10](test-cases/FEED.md#tc-feed-0310), [FEED-03.11](test-cases/FEED.md#tc-feed-0311), [FEED-03.12](test-cases/FEED.md#tc-feed-0312), [FEED-03.13](test-cases/FEED.md#tc-feed-0313), [FEED-03.14](test-cases/FEED.md#tc-feed-0314), [FEED-03.15](test-cases/FEED.md#tc-feed-0315), [FEED-03.16](test-cases/FEED.md#tc-feed-0316), [FEED-03.17](test-cases/FEED.md#tc-feed-0317), [FEED-03.18](test-cases/FEED.md#tc-feed-0318), [FEED-03.19](test-cases/FEED.md#tc-feed-0319), [FEED-03.20](test-cases/FEED.md#tc-feed-0320), [FEED-03.21](test-cases/FEED.md#tc-feed-0321), [FEED-03.22](test-cases/FEED.md#tc-feed-0322), [FEED-03.23](test-cases/FEED.md#tc-feed-0323), [FEED-04.01](test-cases/FEED.md#tc-feed-0401), [FEED-04.02](test-cases/FEED.md#tc-feed-0402), [FEED-04.03](test-cases/FEED.md#tc-feed-0403), [FEED-04.04](test-cases/FEED.md#tc-feed-0404), [FEED-04.06](test-cases/FEED.md#tc-feed-0406), [FEED-04.07](test-cases/FEED.md#tc-feed-0407), [FEED-04.08](test-cases/FEED.md#tc-feed-0408), [FEED-04.09](test-cases/FEED.md#tc-feed-0409) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [POND-10.03](test-cases/POND.md#tc-pond-1003), [POND-10.04](test-cases/POND.md#tc-pond-1004), [FEED-01.09](test-cases/FEED.md#tc-feed-0109), [FEED-08.06](test-cases/FEED.md#tc-feed-0806), [FEED-16.02](test-cases/FEED.md#tc-feed-1602), [DEV-01.07](test-cases/DEV.md#tc-dev-0107), [DEV-10.01](test-cases/DEV.md#tc-dev-1001), [DEV-10.02](test-cases/DEV.md#tc-dev-1002), [DEV-10.03](test-cases/DEV.md#tc-dev-1003), [DEV-10.04](test-cases/DEV.md#tc-dev-1004), [DEV-07.01](test-cases/DEV.md#tc-dev-0701), [DEV-07.02](test-cases/DEV.md#tc-dev-0702) |

Jira tính năng: Chưa có. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: toàn bộ.

### FR-FEED-003: Đánh Giá Phản Xạ Đói Qua Camera Thẳng Đứng và Xác Thực Bằng Mồi Thử Vi Lượng (`Micro-bait Verification`)

Nguồn: [SRS:815](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L815). Mã ca gốc: `TC-FEED-05`, `TC-FEED-06`, `TC-FEED-07`. Tổng 18 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:844](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L844)) | Trường hợp cá chỉ bơi ngang qua ngẫu nhiên nhưng không ăn mồi thử vi lượng, hệ thống hủy chu trình 100% và không xả khẩu phần bữa chính. | [FEED-05.07](test-cases/FEED.md#tc-feed-0507), [FEED-06.01](test-cases/FEED.md#tc-feed-0601), [FEED-06.02](test-cases/FEED.md#tc-feed-0602), [FEED-06.03](test-cases/FEED.md#tc-feed-0603), [FEED-06.04](test-cases/FEED.md#tc-feed-0604) |
| AC2 ([SRS:845](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L845)) | Trường hợp cá phản ứng đớp mồi thử mạnh vượt ngưỡng xác nhận, hệ thống tự động chuyển sang giai đoạn xả bữa chính. | [FEED-05.01](test-cases/FEED.md#tc-feed-0501), [FEED-05.02](test-cases/FEED.md#tc-feed-0502), [FEED-05.03](test-cases/FEED.md#tc-feed-0503), [FEED-05.04](test-cases/FEED.md#tc-feed-0504), [FEED-05.05](test-cases/FEED.md#tc-feed-0505), [FEED-05.06](test-cases/FEED.md#tc-feed-0506), [FEED-05.07](test-cases/FEED.md#tc-feed-0507), [FEED-06.06](test-cases/FEED.md#tc-feed-0606) |
| AC3 ([SRS:846](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L846)) | Trường hợp máy cho ăn không nhả được mồi (không thấy viên nào, cá không tụ), hệ thống hủy chu trình và không xả khẩu phần bữa chính. | [FEED-06.05](test-cases/FEED.md#tc-feed-0605) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [FEED-07.01](test-cases/FEED.md#tc-feed-0701), [FEED-07.02](test-cases/FEED.md#tc-feed-0702), [FEED-07.03](test-cases/FEED.md#tc-feed-0703), [FEED-07.04](test-cases/FEED.md#tc-feed-0704), [FEED-07.05](test-cases/FEED.md#tc-feed-0705) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [NFR-02.01](test-cases/NFR.md#tc-nfr-0201), [NFR-02.02](test-cases/NFR.md#tc-nfr-0202) |

Jira tính năng: OOP-34, OOP-40. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: mô hình nhận diện, mồi thử, chu trình (hai task trên chỉ chuẩn bị ảnh).

### FR-FEED-004: Xả Thức Ăn Theo Xung Ngắn Kèm Cơ Chế Ngắt Sớm Khi Cá No

Nguồn: [SRS:850](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L850). Mã ca gốc: `TC-FEED-08`, `TC-FEED-09`. Tổng 20 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:877](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L877)) | Thức ăn được nhả theo từng đợt ngắt quãng đúng cấu hình thay vì xả ồ ạt một lần. | [FEED-08.01](test-cases/FEED.md#tc-feed-0801), [FEED-08.09](test-cases/FEED.md#tc-feed-0809), [FEED-08.10](test-cases/FEED.md#tc-feed-0810), [FEED-08.11](test-cases/FEED.md#tc-feed-0811), [FEED-08.12](test-cases/FEED.md#tc-feed-0812), [FEED-08.14](test-cases/FEED.md#tc-feed-0814) |
| AC2 ([SRS:878](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L878)) | Khi phát hiện thức ăn thừa tích tụ dưới đáy vùng ăn hoặc đàn cá tản khỏi vùng cho ăn, hệ thống dừng các xung tiếp theo ngay trong chu kỳ đánh giá hiện hành. | [FEED-08.02](test-cases/FEED.md#tc-feed-0802), [FEED-08.03](test-cases/FEED.md#tc-feed-0803), [FEED-08.04](test-cases/FEED.md#tc-feed-0804), [FEED-08.05](test-cases/FEED.md#tc-feed-0805), [FEED-08.06](test-cases/FEED.md#tc-feed-0806), [FEED-08.07](test-cases/FEED.md#tc-feed-0807), [FEED-08.08](test-cases/FEED.md#tc-feed-0808), [FEED-08.14](test-cases/FEED.md#tc-feed-0814) |
| AC3 ([SRS:879](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L879)) | Khi rút nguồn camera giữa bữa, không có xung nào được phát thêm và phiên ghi lý do `CAMERA_ERROR`. | [FEED-08.13](test-cases/FEED.md#tc-feed-0813) |
| AC4 ([SRS:880](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L880)) | Khi ngắt mạng đột ngột giữa xung xả, rơ-le máy cho ăn trên bo mạch tự động đóng ngắt an toàn khi hết thời lượng xung đơn lẻ. | [FEED-09.01](test-cases/FEED.md#tc-feed-0901), [FEED-09.02](test-cases/FEED.md#tc-feed-0902), [FEED-09.03](test-cases/FEED.md#tc-feed-0903), [FEED-09.04](test-cases/FEED.md#tc-feed-0904), [FEED-09.05](test-cases/FEED.md#tc-feed-0905), [FEED-09.06](test-cases/FEED.md#tc-feed-0906) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [FEED-05.06](test-cases/FEED.md#tc-feed-0506), [FEED-05.07](test-cases/FEED.md#tc-feed-0507), [DEV-05.04](test-cases/DEV.md#tc-dev-0504), [DEV-08.03](test-cases/DEV.md#tc-dev-0803) |

Jira tính năng: OOP-34, OOP-40. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: xả theo xung, ngắt sớm (hai task trên chỉ chuẩn bị ảnh).

### FR-FEED-005: Phát Trực Tuyến Video Giám Sát Ao Nuôi Độ Trễ Thấp Trên Trình Duyệt

Nguồn: [SRS:884](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L884). Mã ca gốc: `TC-FEED-10`, `TC-FEED-11`. Tổng 12 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:908](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L908)) | Người nuôi xem được hình ảnh trực tiếp của ao ngay trong trình duyệt Chrome/Edge/Safari mà không cần cài phần mềm thứ ba. | [FEED-10.03](test-cases/FEED.md#tc-feed-1003), [FEED-10.04](test-cases/FEED.md#tc-feed-1004), [FEED-10.05](test-cases/FEED.md#tc-feed-1005), [FEED-10.06](test-cases/FEED.md#tc-feed-1006), [FEED-10.07](test-cases/FEED.md#tc-feed-1007), [FEED-10.08](test-cases/FEED.md#tc-feed-1008), [FEED-11.01](test-cases/FEED.md#tc-feed-1101), [FEED-11.02](test-cases/FEED.md#tc-feed-1102), [FEED-11.03](test-cases/FEED.md#tc-feed-1103), [FEED-11.04](test-cases/FEED.md#tc-feed-1104) |
| AC2 ([SRS:909](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L909)) | Độ trễ hiển thị video đầu-cuối qua WebRTC trong điều kiện mạng ổn định đạt không quá 2 giây. | [FEED-10.01](test-cases/FEED.md#tc-feed-1001), [FEED-10.02](test-cases/FEED.md#tc-feed-1002) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [AUTH-02.07](test-cases/AUTH.md#tc-auth-0207) |

Jira tính năng: OOP-54. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: màn hình xem video trên web.

### FR-FEED-006: Cho Ăn Khẩn Cấp Có Xác Nhận Hai Bước và Ghi Nhật Ký Kiểm Toán (`Emergency Feed Override`)

Nguồn: [SRS:913](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L913). Mã ca gốc: `TC-FEED-12`, `TC-FEED-13`. Tổng 25 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:943](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L943)) | Khi pH mô phỏng nằm ngoài ngưỡng (cổng an toàn đang chặn), lệnh khẩn cấp đã xác nhận đủ hai bước vẫn xả đúng số xung yêu cầu. | [FEED-12.01](test-cases/FEED.md#tc-feed-1201), [FEED-12.02](test-cases/FEED.md#tc-feed-1202), [FEED-12.05](test-cases/FEED.md#tc-feed-1205), [FEED-12.06](test-cases/FEED.md#tc-feed-1206), [FEED-12.07](test-cases/FEED.md#tc-feed-1207), [FEED-12.08](test-cases/FEED.md#tc-feed-1208), [FEED-12.09](test-cases/FEED.md#tc-feed-1209), [FEED-12.10](test-cases/FEED.md#tc-feed-1210), [FEED-12.11](test-cases/FEED.md#tc-feed-1211), [FEED-12.12](test-cases/FEED.md#tc-feed-1212) |
| AC2 ([SRS:944](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L944)) | Mỗi lệnh khẩn cấp có đúng 1 bản ghi kiểm toán đủ các trường; hủy ở bước 1 hoặc bước 2 thì không có xung nào được phát. | [FEED-12.03](test-cases/FEED.md#tc-feed-1203), [FEED-12.04](test-cases/FEED.md#tc-feed-1204), [FEED-13.01](test-cases/FEED.md#tc-feed-1301), [FEED-13.02](test-cases/FEED.md#tc-feed-1302), [FEED-13.03](test-cases/FEED.md#tc-feed-1303), [FEED-13.04](test-cases/FEED.md#tc-feed-1304), [FEED-13.05](test-cases/FEED.md#tc-feed-1305), [FEED-13.06](test-cases/FEED.md#tc-feed-1306), [FEED-13.10](test-cases/FEED.md#tc-feed-1310), [FEED-13.11](test-cases/FEED.md#tc-feed-1311), [FEED-13.12](test-cases/FEED.md#tc-feed-1312), [FEED-13.13](test-cases/FEED.md#tc-feed-1313) |
| AC3 ([SRS:945](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L945)) | Tài khoản không phải chủ ao (hoặc vai trò khác `Customer`) gọi API cho ăn khẩn cấp bị từ chối `403`. | [FEED-13.07](test-cases/FEED.md#tc-feed-1307), [FEED-13.08](test-cases/FEED.md#tc-feed-1308), [FEED-13.09](test-cases/FEED.md#tc-feed-1309) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [AUTH-01.18](test-cases/AUTH.md#tc-auth-0118), [FEED-01.10](test-cases/FEED.md#tc-feed-0110), [DEV-07.04](test-cases/DEV.md#tc-dev-0704) |

Jira tính năng: Chưa có. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: toàn bộ.

### FR-DEV-001: Điều Khiển Cơ Cấu Chấp Hành Thủ Công và Theo Bộ Hẹn Giờ Tự Động

Nguồn: [SRS:951](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L951). Mã ca gốc: `TC-DEV-01`, `TC-DEV-02`, `TC-DEV-10`. Tổng 25 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:979](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L979)) | Độ trễ từ lúc người dùng bấm công tắc bơm/sục khí trên web đến khi rơ-le phản hồi trạng thái mới lên màn hình dưới 1 giây (P95 của 50 lần bấm) trong điều kiện mạng chuẩn. | [DEV-01.01](test-cases/DEV.md#tc-dev-0101), [DEV-01.02](test-cases/DEV.md#tc-dev-0102), [DEV-01.09](test-cases/DEV.md#tc-dev-0109) |
| AC2 ([SRS:980](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L980)) | Bộ hẹn giờ bơm/sục khí đã đồng bộ vẫn thực thi đúng lịch khi rút cáp mạng/tắt WiFi thử nghiệm. | [DEV-02.01](test-cases/DEV.md#tc-dev-0201), [DEV-02.07](test-cases/DEV.md#tc-dev-0207), [DEV-02.08](test-cases/DEV.md#tc-dev-0208) |
| AC3 ([SRS:981](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L981)) | Khi pH mô phỏng ngoài ngưỡng hoặc đã hết hạn mức ngày, cả nút "Xả N xung" lẫn lịch hẹn giờ cho ăn đều không phát xung nào và giao diện hiển thị đúng lý do chặn. | [DEV-10.01](test-cases/DEV.md#tc-dev-1001), [DEV-10.02](test-cases/DEV.md#tc-dev-1002), [DEV-10.03](test-cases/DEV.md#tc-dev-1003) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [DEV-01.03](test-cases/DEV.md#tc-dev-0103), [DEV-01.04](test-cases/DEV.md#tc-dev-0104), [DEV-01.05](test-cases/DEV.md#tc-dev-0105), [DEV-01.06](test-cases/DEV.md#tc-dev-0106), [DEV-01.07](test-cases/DEV.md#tc-dev-0107), [DEV-01.08](test-cases/DEV.md#tc-dev-0108), [DEV-02.02](test-cases/DEV.md#tc-dev-0202), [DEV-02.03](test-cases/DEV.md#tc-dev-0203), [DEV-02.04](test-cases/DEV.md#tc-dev-0204), [DEV-02.05](test-cases/DEV.md#tc-dev-0205), [DEV-02.06](test-cases/DEV.md#tc-dev-0206), [DEV-02.09](test-cases/DEV.md#tc-dev-0209), [DEV-10.04](test-cases/DEV.md#tc-dev-1004), [DEV-10.05](test-cases/DEV.md#tc-dev-1005), [DEV-10.06](test-cases/DEV.md#tc-dev-1006), [DEV-10.07](test-cases/DEV.md#tc-dev-1007) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [AUTH-02.06](test-cases/AUTH.md#tc-auth-0206), [FEED-03.06](test-cases/FEED.md#tc-feed-0306), [FEED-03.07](test-cases/FEED.md#tc-feed-0307), [FEED-03.08](test-cases/FEED.md#tc-feed-0308), [FEED-03.09](test-cases/FEED.md#tc-feed-0309), [FEED-03.10](test-cases/FEED.md#tc-feed-0310), [FEED-03.11](test-cases/FEED.md#tc-feed-0311), [FEED-03.12](test-cases/FEED.md#tc-feed-0312), [FEED-03.13](test-cases/FEED.md#tc-feed-0313), [FEED-03.14](test-cases/FEED.md#tc-feed-0314), [FEED-03.22](test-cases/FEED.md#tc-feed-0322), [FEED-03.23](test-cases/FEED.md#tc-feed-0323), [FEED-07.04](test-cases/FEED.md#tc-feed-0704), [FEED-08.07](test-cases/FEED.md#tc-feed-0807), [FEED-09.02](test-cases/FEED.md#tc-feed-0902), [FEED-09.03](test-cases/FEED.md#tc-feed-0903), [FEED-17.03](test-cases/FEED.md#tc-feed-1703), [DEV-09.02](test-cases/DEV.md#tc-dev-0902), [DEV-09.03](test-cases/DEV.md#tc-dev-0903), [DEV-09.04](test-cases/DEV.md#tc-dev-0904), [NFR-14.02](test-cases/NFR.md#tc-nfr-1402) |

Jira tính năng: OOP-36, OOP-41, OOP-45. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: lịch hẹn giờ, nút xả N xung.

### FR-DEV-002: Giám Sát Heartbeat, Lưu Đệm Bộ Nhớ Flash Ngoại Tuyến và Đồng Bộ Bù Khi Tái Kết Nối

Nguồn: [SRS:985](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L985). Mã ca gốc: `TC-DEV-03`, `TC-DEV-04`. Tổng 20 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:1011](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1011)) | Khi ngắt WiFi của bo mạch trong 30 phút rồi bật lại, 100% các bản ghi đo đạc trong 30 phút đó được đồng bộ đầy đủ lên biểu đồ lịch sử mà không bị trùng lặp hay sai lệch thứ tự thời gian. | [DEV-03.01](test-cases/DEV.md#tc-dev-0301), [DEV-03.02](test-cases/DEV.md#tc-dev-0302), [DEV-03.03](test-cases/DEV.md#tc-dev-0303), [DEV-03.04](test-cases/DEV.md#tc-dev-0304), [DEV-03.07](test-cases/DEV.md#tc-dev-0307), [DEV-03.08](test-cases/DEV.md#tc-dev-0308) |
| AC2 ([SRS:1012](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1012)) | Khi ngắt nguồn bo mạch, dashboard chuyển trạng thái sang `Offline` ngay khi vượt quá ngưỡng timeout heartbeat quy định. | [DEV-04.01](test-cases/DEV.md#tc-dev-0401), [DEV-04.02](test-cases/DEV.md#tc-dev-0402), [DEV-04.03](test-cases/DEV.md#tc-dev-0403), [DEV-04.04](test-cases/DEV.md#tc-dev-0404), [DEV-04.05](test-cases/DEV.md#tc-dev-0405), [DEV-04.06](test-cases/DEV.md#tc-dev-0406) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [DEV-03.05](test-cases/DEV.md#tc-dev-0305), [DEV-03.06](test-cases/DEV.md#tc-dev-0306), [DEV-03.09](test-cases/DEV.md#tc-dev-0309), [INFRA-12.01](test-cases/INFRA.md#tc-infra-1201), [INFRA-12.02](test-cases/INFRA.md#tc-infra-1202), [INFRA-12.03](test-cases/INFRA.md#tc-infra-1203), [INFRA-12.04](test-cases/INFRA.md#tc-infra-1204), [INFRA-12.05](test-cases/INFRA.md#tc-infra-1205) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [MON-01.04](test-cases/MON.md#tc-mon-0104), [MON-01.12](test-cases/MON.md#tc-mon-0112), [MON-02.04](test-cases/MON.md#tc-mon-0204), [MON-03.12](test-cases/MON.md#tc-mon-0312), [MON-03.15](test-cases/MON.md#tc-mon-0315), [FEED-04.07](test-cases/FEED.md#tc-feed-0407), [DEV-02.07](test-cases/DEV.md#tc-dev-0207), [DEV-09.01](test-cases/DEV.md#tc-dev-0901), [DEV-09.02](test-cases/DEV.md#tc-dev-0902), [NFR-10.01](test-cases/NFR.md#tc-nfr-1001), [NFR-10.02](test-cases/NFR.md#tc-nfr-1002), [NFR-10.03](test-cases/NFR.md#tc-nfr-1003), [NFR-11.01](test-cases/NFR.md#tc-nfr-1101), [NFR-11.02](test-cases/NFR.md#tc-nfr-1102) |

Jira tính năng: OOP-29, OOP-33, OOP-36, OOP-39, OOP-42, OOP-53. Jira kiểm thử: OOP-47. Phần chưa có task tính năng: bộ đệm Flash trên ESP32.

### FR-DEV-003: Phát Hành và Cập Nhật Firmware Từ Xa An Toàn Qua Mạng (Secure OTA Update)

Nguồn: [SRS:1016](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1016). Mã ca gốc: `TC-DEV-05`, `TC-DEV-06`. Tổng 12 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:1042](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1042)) | Quản trị viên tải lên được bản firmware mới và người nuôi kích hoạt nâng cấp thành công từ xa ngay trên trình duyệt mà không cần cắm cáp nạp vật lý. | [DEV-05.01](test-cases/DEV.md#tc-dev-0501), [DEV-05.03](test-cases/DEV.md#tc-dev-0503), [DEV-05.08](test-cases/DEV.md#tc-dev-0508) |
| AC2 ([SRS:1043](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1043)) | Trong 10 lần thử lỗi (5 lần gói sai mã băm, 5 lần ngắt điện giữa lúc nạp), cả 10 lần thiết bị đều giữ nguyên hoặc rollback về phiên bản ổn định cũ và tiếp tục gửi telemetry bình thường. | [DEV-06.01](test-cases/DEV.md#tc-dev-0601), [DEV-06.02](test-cases/DEV.md#tc-dev-0602) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [DEV-05.02](test-cases/DEV.md#tc-dev-0502), [DEV-05.04](test-cases/DEV.md#tc-dev-0504), [DEV-05.05](test-cases/DEV.md#tc-dev-0505), [DEV-05.06](test-cases/DEV.md#tc-dev-0506), [DEV-05.07](test-cases/DEV.md#tc-dev-0507), [DEV-06.03](test-cases/DEV.md#tc-dev-0603), [DEV-06.04](test-cases/DEV.md#tc-dev-0604) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [AUTH-01.18](test-cases/AUTH.md#tc-auth-0118), [MICRO-01.02](test-cases/MICRO.md#tc-micro-0102), [MICRO-02.02](test-cases/MICRO.md#tc-micro-0202), [NFR-01.01](test-cases/NFR.md#tc-nfr-0101), [NFR-01.02](test-cases/NFR.md#tc-nfr-0102), [NFR-07.05](test-cases/NFR.md#tc-nfr-0705), [NFR-11.03](test-cases/NFR.md#tc-nfr-1103), [NFR-11.04](test-cases/NFR.md#tc-nfr-1104) |

Jira tính năng: OOP-57, OOP-58, OOP-59, OOP-60. Jira kiểm thử: Chưa có.

### FR-DEV-004: Khóa An Toàn Cục Bộ Cho Máy Cho Ăn Trên STM32 (`Local Feeder Interlock`)

Nguồn: [SRS:1047](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1047). Mã ca gốc: `TC-DEV-07`, `TC-DEV-08`, `TC-DEV-09`. Tổng 16 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:1080](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1080)) | Publish thẳng một lệnh máy cho ăn vào MQTT (bỏ qua cloud) trong khi pH mô phỏng nằm ngoài ngưỡng: rơ-le không đóng và bo mạch trả `REJECTED_LOCAL`. | [DEV-07.01](test-cases/DEV.md#tc-dev-0701), [DEV-07.02](test-cases/DEV.md#tc-dev-0702) |
| AC2 ([SRS:1081](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1081)) | Gửi cùng một `command_id` hai lần: rơ-le chỉ đóng một xung. | [DEV-08.01](test-cases/DEV.md#tc-dev-0801), [DEV-08.05](test-cases/DEV.md#tc-dev-0805) |
| AC3 ([SRS:1082](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1082)) | Gửi `SET_SAFETY_PARAMS` với mặt nạ `0x80000001` (cho phép $m_0$, tức mọi điều kiện đều sai): bo mạch từ chối và giữ mặt nạ cũ. | [DEV-07.06](test-cases/DEV.md#tc-dev-0706) |
| AC4 ([SRS:1083](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1083)) | Gửi lệnh `pulse_ms = 60000`: rơ-le tự ngắt sau `max_pulse_ms`. | [DEV-08.03](test-cases/DEV.md#tc-dev-0803), [DEV-08.04](test-cases/DEV.md#tc-dev-0804) |
| AC5 ([SRS:1084](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1084)) | Ngắt WiFi, để lịch hẹn giờ cho ăn đến giờ khi bộ đếm đã chạm `daily_pulse_cap`: không có xung nào; sau khi có mạng, cloud nhận được bản ghi "bị chặn" kèm minterm. | [DEV-09.01](test-cases/DEV.md#tc-dev-0901) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [DEV-07.03](test-cases/DEV.md#tc-dev-0703), [DEV-07.04](test-cases/DEV.md#tc-dev-0704), [DEV-07.05](test-cases/DEV.md#tc-dev-0705), [DEV-08.02](test-cases/DEV.md#tc-dev-0802), [DEV-09.02](test-cases/DEV.md#tc-dev-0902), [DEV-09.03](test-cases/DEV.md#tc-dev-0903), [DEV-09.04](test-cases/DEV.md#tc-dev-0904), [DEV-09.05](test-cases/DEV.md#tc-dev-0905) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [FEED-03.01](test-cases/FEED.md#tc-feed-0301), [FEED-03.02](test-cases/FEED.md#tc-feed-0302), [FEED-03.03](test-cases/FEED.md#tc-feed-0303), [FEED-03.04](test-cases/FEED.md#tc-feed-0304), [FEED-04.03](test-cases/FEED.md#tc-feed-0403), [FEED-04.09](test-cases/FEED.md#tc-feed-0409), [FEED-14.09](test-cases/FEED.md#tc-feed-1409), [FEED-05.06](test-cases/FEED.md#tc-feed-0506), [FEED-08.07](test-cases/FEED.md#tc-feed-0807), [FEED-08.09](test-cases/FEED.md#tc-feed-0809), [FEED-09.01](test-cases/FEED.md#tc-feed-0901), [FEED-09.04](test-cases/FEED.md#tc-feed-0904), [FEED-09.05](test-cases/FEED.md#tc-feed-0905), [FEED-09.06](test-cases/FEED.md#tc-feed-0906), [DEV-10.06](test-cases/DEV.md#tc-dev-1006), [INFRA-11.01](test-cases/INFRA.md#tc-infra-1101), [INFRA-11.02](test-cases/INFRA.md#tc-infra-1102), [INFRA-11.03](test-cases/INFRA.md#tc-infra-1103) |

Jira tính năng: Chưa có. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: khóa an toàn trên STM32.

### FR-COM-001: Duyệt Danh Mục Gói Thiết Bị và Đặt Mua Hàng Trực Tuyến

Nguồn: [SRS:1090](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1090). Mã ca gốc: `TC-COM-01`, `TC-COM-02`. Tổng 14 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:1114](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1114)) | Khách hàng hoàn tất được toàn bộ luồng xem chi tiết gói thiết bị, thêm vào giỏ, đặt đơn và tra cứu trạng thái đơn hàng trong tài khoản cá nhân. | [COM-01.01](test-cases/COM.md#tc-com-0101), [COM-01.02](test-cases/COM.md#tc-com-0102), [COM-01.05](test-cases/COM.md#tc-com-0105), [COM-01.06](test-cases/COM.md#tc-com-0106) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [COM-01.03](test-cases/COM.md#tc-com-0103), [COM-01.04](test-cases/COM.md#tc-com-0104), [COM-01.07](test-cases/COM.md#tc-com-0107), [COM-01.08](test-cases/COM.md#tc-com-0108), [COM-01.09](test-cases/COM.md#tc-com-0109), [COM-01.10](test-cases/COM.md#tc-com-0110), [COM-02.01](test-cases/COM.md#tc-com-0201), [COM-02.02](test-cases/COM.md#tc-com-0202), [COM-02.03](test-cases/COM.md#tc-com-0203), [COM-02.04](test-cases/COM.md#tc-com-0204) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [ADM-02.05](test-cases/ADM.md#tc-adm-0205) |

Jira tính năng: Chưa có. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: toàn bộ.

### FR-COM-002: Gửi Yêu Cầu Bảo Trì Kỹ Thuật và Bảo Hành Thiết Bị

Nguồn: [SRS:1118](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1118). Mã ca gốc: `TC-COM-03`. Tổng 7 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:1142](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1142)) | Khách hàng gửi được phiếu bảo hành gắn đúng mã thiết bị của mình và xem được mọi cập nhật trạng thái từ kỹ thuật viên bảo trì. | [COM-03.01](test-cases/COM.md#tc-com-0301), [COM-03.06](test-cases/COM.md#tc-com-0306) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [COM-03.02](test-cases/COM.md#tc-com-0302), [COM-03.03](test-cases/COM.md#tc-com-0303), [COM-03.04](test-cases/COM.md#tc-com-0304), [COM-03.05](test-cases/COM.md#tc-com-0305), [COM-03.07](test-cases/COM.md#tc-com-0307) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [OPS-03.04](test-cases/OPS.md#tc-ops-0304) |

Jira tính năng: Chưa có. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: toàn bộ.

### FR-OPS-001: Quy Trình Nhân Viên Kho Quét Mã Vạch Định Danh Thiết Bị Khi Đóng Gói Đơn Hàng

Nguồn: [SRS:1146](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1146). Mã ca gốc: `TC-OPS-01`, `TC-OPS-02`. Tổng 11 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:1171](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1171)) | Nhân viên kho không thể chốt hoàn tất đóng gói nếu chưa quét đủ và đúng chủng loại các thiết bị có định danh serial trong đơn hàng. | [OPS-01.01](test-cases/OPS.md#tc-ops-0101), [OPS-01.03](test-cases/OPS.md#tc-ops-0103), [OPS-02.01](test-cases/OPS.md#tc-ops-0201), [OPS-02.03](test-cases/OPS.md#tc-ops-0203) |
| AC2 ([SRS:1172](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1172)) | Mỗi mã serial/MAC sau khi quét xuất kho được gắn chính xác với hồ sơ đơn hàng của khách hàng để tra cứu bảo hành và kích hoạt ao. | [OPS-01.04](test-cases/OPS.md#tc-ops-0104), [OPS-02.04](test-cases/OPS.md#tc-ops-0204) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [OPS-01.02](test-cases/OPS.md#tc-ops-0102), [OPS-01.05](test-cases/OPS.md#tc-ops-0105), [OPS-01.06](test-cases/OPS.md#tc-ops-0106), [OPS-02.02](test-cases/OPS.md#tc-ops-0202), [OPS-02.05](test-cases/OPS.md#tc-ops-0205) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [ADM-02.05](test-cases/ADM.md#tc-adm-0205) |

Jira tính năng: Chưa có. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: toàn bộ.

### FR-OPS-002: Quy Trình Kỹ Thuật Viên Giao Hàng Theo Dõi và Nghiệm Thu Lắp Đặt Hiện Trường

Nguồn: [SRS:1176](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1176). Mã ca gốc: `TC-OPS-03`. Tổng 7 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:1200](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1200)) | Kỹ thuật viên giao lắp xem được danh sách công việc được giao trên trình duyệt di động và cập nhật trọn vẹn quy trình từ nhận hàng tại kho đến nghiệm thu lắp đặt tại ao. | [OPS-03.01](test-cases/OPS.md#tc-ops-0301), [OPS-03.02](test-cases/OPS.md#tc-ops-0302) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [OPS-03.03](test-cases/OPS.md#tc-ops-0303), [OPS-03.04](test-cases/OPS.md#tc-ops-0304), [OPS-03.05](test-cases/OPS.md#tc-ops-0305), [OPS-03.06](test-cases/OPS.md#tc-ops-0306), [OPS-03.07](test-cases/OPS.md#tc-ops-0307) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [ADM-02.01](test-cases/ADM.md#tc-adm-0201), [ADM-02.05](test-cases/ADM.md#tc-adm-0205) |

Jira tính năng: Chưa có. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: toàn bộ.

### FR-OPS-003: Quy Trình Kỹ Thuật Viên Bảo Trì Tiếp Nhận và Ghi Nhật Ký Sửa Chữa

Nguồn: [SRS:1204](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1204). Mã ca gốc: `TC-OPS-04`, `TC-OPS-05`. Tổng 7 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:1228](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1228)) | Toàn bộ quá trình từ lúc tiếp nhận phiếu, cập nhật chẩn đoán, ghi nhận sửa chữa đến khi hoàn tất được lưu vết đầy đủ theo từng số serial thiết bị. | [OPS-04.02](test-cases/OPS.md#tc-ops-0402) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [OPS-04.01](test-cases/OPS.md#tc-ops-0401), [OPS-04.03](test-cases/OPS.md#tc-ops-0403), [OPS-04.04](test-cases/OPS.md#tc-ops-0404), [OPS-05.01](test-cases/OPS.md#tc-ops-0501), [OPS-05.02](test-cases/OPS.md#tc-ops-0502), [OPS-05.03](test-cases/OPS.md#tc-ops-0503) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [OPS-06.04](test-cases/OPS.md#tc-ops-0604), [ADM-02.02](test-cases/ADM.md#tc-adm-0202), [ADM-02.05](test-cases/ADM.md#tc-adm-0205) |

Jira tính năng: Chưa có. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: toàn bộ.

### FR-OPS-004: Quy Trình Nhân Viên Hỗ Trợ Xử Lý Yêu Cầu Tư Vấn Khách Hàng

Nguồn: [SRS:1232](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1232). Mã ca gốc: `TC-OPS-06`. Tổng 6 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:1256](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1256)) | Nhân viên CSKH tiếp nhận, trả lời được yêu cầu của khách hàng và chuyển tuyến thành công trường hợp lỗi thiết bị sang hàng đợi bảo trì. | [OPS-06.01](test-cases/OPS.md#tc-ops-0601), [OPS-06.04](test-cases/OPS.md#tc-ops-0604) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [OPS-06.02](test-cases/OPS.md#tc-ops-0602), [OPS-06.03](test-cases/OPS.md#tc-ops-0603), [OPS-06.05](test-cases/OPS.md#tc-ops-0605), [OPS-06.06](test-cases/OPS.md#tc-ops-0606) |

Jira tính năng: Chưa có. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: toàn bộ.

### FR-ADM-001: Cổng Quản Trị Duyệt Đơn Hàng, Quản Lý Kho Serial, Phân Công Nhân Sự và Phân Tích Vận Hành

Nguồn: [SRS:1260](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1260). Mã ca gốc: `TC-ADM-01`, `TC-ADM-02`. Tổng 13 ca.

| Tiêu chí | Nội dung | Ca kiểm thử |
|---|---|---|
| AC1 ([SRS:1285](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1285)) | Quản trị viên thực hiện trọn vẹn luồng: nhập kho mã MAC mới -> duyệt đơn hàng của khách -> phân công giao lắp -> phân công xử lý phiếu bảo trì -> xem biểu đồ thống kê tổng hợp trên… | [ADM-01.01](test-cases/ADM.md#tc-adm-0101), [ADM-01.05](test-cases/ADM.md#tc-adm-0105), [ADM-02.01](test-cases/ADM.md#tc-adm-0201), [ADM-02.02](test-cases/ADM.md#tc-adm-0202), [ADM-02.03](test-cases/ADM.md#tc-adm-0203), [ADM-02.05](test-cases/ADM.md#tc-adm-0205) |
| Quy tắc khác | Ngoài tiêu chí nghiệm thu | [ADM-01.02](test-cases/ADM.md#tc-adm-0102), [ADM-01.03](test-cases/ADM.md#tc-adm-0103), [ADM-01.04](test-cases/ADM.md#tc-adm-0104), [ADM-01.06](test-cases/ADM.md#tc-adm-0106), [ADM-01.07](test-cases/ADM.md#tc-adm-0107), [ADM-01.08](test-cases/ADM.md#tc-adm-0108), [ADM-02.04](test-cases/ADM.md#tc-adm-0204) |
| Ca liên quan | Ca của yêu cầu khác có chạm tới | [OPS-06.06](test-cases/OPS.md#tc-ops-0606) |

Jira tính năng: OOP-55. Jira kiểm thử: Chưa có. Phần chưa có task tính năng: duyệt đơn, phân công, thống kê.

## 3. Yêu cầu phi chức năng

SRS không đặt tiêu chí nghiệm thu dạng danh sách cho NFR. Chuẩn đạt là dòng Mục tiêu định lượng. Bốn yêu cầu NFR-SEC không có dòng này nên chuẩn đạt lấy từ mô tả và cách kiểm ở Phụ lục C.2.

| Yêu cầu | Chuẩn đạt | Ca đo chuẩn đạt | Ca khác | Jira tính năng | Jira kiểm thử | Phần chưa có task |
|---|---|---|---|---|---|---|
| NFR-PERF-001 | `< 1.0 giây` (từ thời điểm phát lệnh trên Web đến khi nhận `ACK` từ bo mạch, hoặc từ lúc ESP32 phát mẫu đo đến khi cập nhật lên UI). ([SRS:1300](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1300)) | [NFR-01.01](test-cases/NFR.md#tc-nfr-0101), [NFR-01.02](test-cases/NFR.md#tc-nfr-0102), [NFR-01.03](test-cases/NFR.md#tc-nfr-0103), [NFR-01.04](test-cases/NFR.md#tc-nfr-0104) | 2 ca của yêu cầu khác có ghi mã này | OOP-7, OOP-9, OOP-38, OOP-41 | OOP-21, OOP-22 | Đo P95 |
| NFR-PERF-002 | Độ trễ video WebRTC `<= 2.0 giây`; suy luận CV vùng cho ăn `>= 5 FPS` (độ trễ mỗi khung `< 200 ms`); tải trang/biểu đồ lịch sử 24h `< 2.0 giây`; phản hồi câu trả lời đầu tiên của RAG… ([SRS:1310](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1310)) | [NFR-02.01](test-cases/NFR.md#tc-nfr-0201), [NFR-02.02](test-cases/NFR.md#tc-nfr-0202), [NFR-02.03](test-cases/NFR.md#tc-nfr-0203), [NFR-02.04](test-cases/NFR.md#tc-nfr-0204) | [NFR-02.05](test-cases/NFR.md#tc-nfr-0205); 3 ca của yêu cầu khác có ghi mã này | OOP-38, OOP-54 | Chưa có | Đo nhận diện và trợ lý |
| NFR-PERF-003 | `500 node giả lập` kết nối đồng thời (`>= 100 bản tin/giây`) không bị broker ngắt kết nối; `50 người dùng Web ảo` đồng thời với tỷ lệ lỗi request `< 1%`. Con số cho vận hành thật (hàng… ([SRS:1321](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1321)) | [NFR-03.01](test-cases/NFR.md#tc-nfr-0301) | [NFR-03.02](test-cases/NFR.md#tc-nfr-0302) | Chưa có | Chưa có | Kịch bản tải 500 node, 50 người dùng |
| NFR-PERF-004 | Sử dụng SRAM `< 75%` tổng dung lượng khả dụng; tải CPU trung bình `< 65%` khi bật đủ cả 4 kênh cảm biến và duy trì phiên MQTT TLS. ([SRS:1331](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1331)) | [NFR-04.01](test-cases/NFR.md#tc-nfr-0401) | [NFR-04.02](test-cases/NFR.md#tc-nfr-0402); 1 ca của yêu cầu khác có ghi mã này | OOP-32, OOP-33 | Chưa có | Đo bộ nhớ và CPU của bo |
| NFR-SEC-001 | Hệ thống phải xác thực mọi phiên làm việc trên Web bằng mã thông báo JWT có thời hạn ngắn kết hợp Refresh Token, đồng thời yêu cầu thông tin xác thực thiết bị riêng biệt gắn với địa… ([SRS:1343](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1343)) | [NFR-05.01](test-cases/NFR.md#tc-nfr-0501), [NFR-05.04](test-cases/NFR.md#tc-nfr-0504) | [NFR-05.02](test-cases/NFR.md#tc-nfr-0502), [NFR-05.03](test-cases/NFR.md#tc-nfr-0503), [NFR-05.05](test-cases/NFR.md#tc-nfr-0505), [INFRA-07.01](test-cases/INFRA.md#tc-infra-0701), [INFRA-07.02](test-cases/INFRA.md#tc-infra-0702), [INFRA-07.03](test-cases/INFRA.md#tc-infra-0703); 16 ca của yêu cầu khác có ghi mã này | OOP-26, OOP-27, OOP-52, OOP-53 | OOP-50, OOP-61 | – |
| NFR-SEC-002 | Hệ thống phải áp dụng ranh giới phân quyền rõ ràng tách biệt Khách hàng, Quản trị viên và 4 bộ phận Nhân sự (Kho, Giao lắp, Bảo trì, CSKH). Phân quyền theo người dùng nằm trong **từng… ([SRS:1352](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1352)) | [NFR-06.01](test-cases/NFR.md#tc-nfr-0601), [NFR-06.02](test-cases/NFR.md#tc-nfr-0602), [NFR-06.03](test-cases/NFR.md#tc-nfr-0603) | [NFR-06.04](test-cases/NFR.md#tc-nfr-0604); 31 ca của yêu cầu khác có ghi mã này | OOP-3, OOP-26, OOP-27, OOP-28 | OOP-15, OOP-48, OOP-50, OOP-61 | – |
| NFR-SEC-003 | Hệ thống phải mã hóa 100% lưu lượng truyền thông qua mạng công cộng bằng giao thức TLS 1.2/1.3 (HTTPS, WSS, MQTTS), băm mật khẩu người dùng bằng Argon2id và xác minh mã băm SHA-256 /… ([SRS:1361](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1361)) | [NFR-07.01](test-cases/NFR.md#tc-nfr-0701), [NFR-07.02](test-cases/NFR.md#tc-nfr-0702), [NFR-07.03](test-cases/NFR.md#tc-nfr-0703), [NFR-07.04](test-cases/NFR.md#tc-nfr-0704), [NFR-07.05](test-cases/NFR.md#tc-nfr-0705) | [INFRA-10.01](test-cases/INFRA.md#tc-infra-1001), [INFRA-10.02](test-cases/INFRA.md#tc-infra-1002), [INFRA-10.03](test-cases/INFRA.md#tc-infra-1003), [INFRA-10.04](test-cases/INFRA.md#tc-infra-1004); 3 ca của yêu cầu khác có ghi mã này | OOP-1, OOP-26, OOP-51, OOP-57, OOP-58 | OOP-17, OOP-50 | – |
| NFR-SEC-004 | Hệ thống phải ghi lưu nhật ký kiểm toán không thể sửa xóa trái phép đối với mọi thao tác quản trị quan trọng, bao gồm: đăng nhập, gắn/gỡ địa chỉ MAC, tắt kênh cảm biến (`Disable`),… ([SRS:1370](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1370)) | [NFR-08.01](test-cases/NFR.md#tc-nfr-0801), [NFR-08.02](test-cases/NFR.md#tc-nfr-0802) | [NFR-08.03](test-cases/NFR.md#tc-nfr-0803); 11 ca của yêu cầu khác có ghi mã này | OOP-26, OOP-28 | OOP-48, OOP-50 | – |
| NFR-REL-001 | Trong 72 giờ chạy thử, không có lần nào dịch vụ cốt lõi (`svc-iot-device`, `api-gateway`) gián đoạn quá `5 phút`; `RTO <= 30 phút` trong buổi diễn tập; `RPO <= 24 giờ` đối với dữ liệu… ([SRS:1386](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1386)) | [NFR-09.01](test-cases/NFR.md#tc-nfr-0901), [NFR-09.02](test-cases/NFR.md#tc-nfr-0902), [NFR-09.03](test-cases/NFR.md#tc-nfr-0903) | 4 ca của yêu cầu khác có ghi mã này | OOP-51 | Chưa có | Sao lưu, chạy 72 giờ |
| NFR-REL-002 | Bộ đệm chứa đủ `17.280` bản ghi (tương đương `72 giờ` ở chu kỳ 60 giây cho 4 kênh); số bản ghi bị mất sau đồng bộ bằng `0` trong cả ba phép thử. ([SRS:1397](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1397)) | [NFR-10.01](test-cases/NFR.md#tc-nfr-1001), [NFR-10.02](test-cases/NFR.md#tc-nfr-1002), [NFR-10.03](test-cases/NFR.md#tc-nfr-1003) | 2 ca của yêu cầu khác có ghi mã này | OOP-36, OOP-42 | Chưa có | Bộ đệm Flash trên ESP32 |
| NFR-REL-003 | Trong 10 lần ngắt nguồn/mạng, cả 10 lần đều phát hiện và cảnh báo `Offline` trong vòng `<= 90 giây`; trong 10 lần OTA lỗi (5 lần gói sai mã băm, 5 lần ngắt điện giữa lúc nạp), cả 10… ([SRS:1407](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1407)) | [NFR-11.01](test-cases/NFR.md#tc-nfr-1101), [NFR-11.02](test-cases/NFR.md#tc-nfr-1102), [NFR-11.03](test-cases/NFR.md#tc-nfr-1103), [NFR-11.04](test-cases/NFR.md#tc-nfr-1104) | 5 ca của yêu cầu khác có ghi mã này | OOP-29, OOP-58 | OOP-47 | – |
| NFR-REL-004 | Trong 10 phút dừng hẳn container `svc-ai-rag` hoặc `svc-commerce-ops`: không có bản tin telemetry nào bị mất và mọi lệnh rơ-le gửi trong lúc đó đều nhận `ACK`; Circuit Breaker của… ([SRS:1417](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1417)) | [MICRO-01.01](test-cases/MICRO.md#tc-micro-0101), [MICRO-01.02](test-cases/MICRO.md#tc-micro-0102), [MICRO-01.03](test-cases/MICRO.md#tc-micro-0103), [MICRO-02.01](test-cases/MICRO.md#tc-micro-0201), [MICRO-02.02](test-cases/MICRO.md#tc-micro-0202), [MICRO-02.03](test-cases/MICRO.md#tc-micro-0203) | [MICRO-01.04](test-cases/MICRO.md#tc-micro-0104), [MICRO-02.04](test-cases/MICRO.md#tc-micro-0204), [MICRO-02.05](test-cases/MICRO.md#tc-micro-0205), [MICRO-02.06](test-cases/MICRO.md#tc-micro-0206), [MICRO-02.07](test-cases/MICRO.md#tc-micro-0207); 18 ca của yêu cầu khác có ghi mã này | OOP-27, OOP-29, OOP-42 | OOP-47 | Cầu dao của `svc-ai-rag` |
| NFR-USA-001 | Người nuôi mới hoàn thành thao tác tùy biến thẻ dashboard, chỉnh ngưỡng cảnh báo và tắt (`Disable`) một kênh cảm biến trống trong vòng `<= 3 phút` mà không cần hỗ trợ kỹ thuật. ([SRS:1431](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1431)) | [NFR-12.01](test-cases/NFR.md#tc-nfr-1201) | [NFR-12.02](test-cases/NFR.md#tc-nfr-1202); 5 ca của yêu cầu khác có ghi mã này | OOP-44, OOP-45, OOP-53 | Chưa có | Buổi thử với người dùng |
| NFR-USA-002 | Điểm Lighthouse Accessibility `>= 90/100`; tỷ lệ tương phản chữ/nền `>= 4.5:1`; 100% màn hình nghiệp vụ chính có chú giải công cụ (tooltip) giải thích rõ sự khác biệt giữa `Hide` và… ([SRS:1441](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1441)) | [NFR-13.01](test-cases/NFR.md#tc-nfr-1301), [NFR-13.02](test-cases/NFR.md#tc-nfr-1302), [NFR-13.03](test-cases/NFR.md#tc-nfr-1303), [NFR-13.04](test-cases/NFR.md#tc-nfr-1304) | [NFR-13.05](test-cases/NFR.md#tc-nfr-1305); 1 ca của yêu cầu khác có ghi mã này | OOP-8 | OOP-14 | – |
| NFR-MAINT-001 | `0 dòng mã nguồn` cần sửa đổi hoặc biên dịch lại (`Zero code change / Zero manual reflash`). ([SRS:1455](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1455)) | [NFR-14.01](test-cases/NFR.md#tc-nfr-1401), [NFR-14.02](test-cases/NFR.md#tc-nfr-1402) | – | OOP-37 | Chưa có | – |
| NFR-MAINT-002 | Bao phủ kiểm thử `100%` bảng chân trị cổng an toàn cho ăn (`32/32` trạng thái), `100%` hợp đồng API/Event liên dịch vụ và `>= 80%` trên các dịch vụ xử lý nghiệp vụ cốt lõi. ([SRS:1465](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1465)) | [NFR-15.01](test-cases/NFR.md#tc-nfr-1501), [NFR-15.02](test-cases/NFR.md#tc-nfr-1502), [NFR-15.03](test-cases/NFR.md#tc-nfr-1503), [NFR-15.04](test-cases/NFR.md#tc-nfr-1504) | [NFR-15.05](test-cases/NFR.md#tc-nfr-1505), [INFRA-09.01](test-cases/INFRA.md#tc-infra-0901), [INFRA-09.02](test-cases/INFRA.md#tc-infra-0902), [INFRA-09.03](test-cases/INFRA.md#tc-infra-0903), [INFRA-09.04](test-cases/INFRA.md#tc-infra-0904); 4 ca của yêu cầu khác có ghi mã này | OOP-2, OOP-25 | OOP-20 | Đo độ bao phủ trong CI |
| NFR-MAINT-003 | `0` lỗi ở các service **còn lại** trong lúc triển khai lại một service (riêng service đang được triển khai lại được phép gián đoạn `<= 30 giây`, vì Docker Compose không có rolling… ([SRS:1475](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1475)) | [MICRO-03.01](test-cases/MICRO.md#tc-micro-0301), [MICRO-04.01](test-cases/MICRO.md#tc-micro-0401), [MICRO-04.03](test-cases/MICRO.md#tc-micro-0403) | [MICRO-03.02](test-cases/MICRO.md#tc-micro-0302), [MICRO-03.03](test-cases/MICRO.md#tc-micro-0303), [MICRO-04.02](test-cases/MICRO.md#tc-micro-0402), [MICRO-04.04](test-cases/MICRO.md#tc-micro-0404), [MICRO-04.05](test-cases/MICRO.md#tc-micro-0405); 3 ca của yêu cầu khác có ghi mã này | OOP-1, OOP-4, OOP-5 | OOP-17, OOP-18, OOP-19 | – |
| NFR-PORT-001 | Đạt `100%` chức năng cốt lõi trên 4 trình duyệt mục tiêu ở cả chế độ màn hình ngang và dọc. ([SRS:1489](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1489)) | [NFR-16.01](test-cases/NFR.md#tc-nfr-1601), [NFR-16.02](test-cases/NFR.md#tc-nfr-1602) | 2 ca của yêu cầu khác có ghi mã này | OOP-8 | OOP-14 | Chạy đủ 4 trình duyệt |

## 4. Giao diện, phần cứng, ràng buộc

Các mã này không bắt buộc có ca riêng trong SRS. Bảng dùng để tra và để biết phần nào chỉ kiểm bằng xem lại.

| Mã | Tên | Ca có ghi mã này |
|---|---|---|
| SYS-INT-001 ([SRS:190](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L190)) | Bo mạch IoT AquaCare <-> `svc-iot-device` | [INFRA-07.01](test-cases/INFRA.md#tc-infra-0701), [INFRA-07.02](test-cases/INFRA.md#tc-infra-0702), [INFRA-07.03](test-cases/INFRA.md#tc-infra-0703), [INFRA-08.01](test-cases/INFRA.md#tc-infra-0801), [INFRA-08.02](test-cases/INFRA.md#tc-infra-0802), [INFRA-08.03](test-cases/INFRA.md#tc-infra-0803) |
| SYS-INT-002 ([SRS:191](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L191)) | Kho Lưu trữ Gói OTA (`svc-iot-device`) | [DEV-05.03](test-cases/DEV.md#tc-dev-0503), [DEV-05.06](test-cases/DEV.md#tc-dev-0506) |
| SYS-INT-003 ([SRS:192](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L192)) | Camera IP <-> Media Gateway <-> `svc-feeding-vision` | [INFRA-10.01](test-cases/INFRA.md#tc-infra-1001), [INFRA-10.02](test-cases/INFRA.md#tc-infra-1002), [INFRA-10.03](test-cases/INFRA.md#tc-infra-1003), [INFRA-10.04](test-cases/INFRA.md#tc-infra-1004) |
| SYS-INT-004 ([SRS:193](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L193)) | SPA React/TS <-> `api-gateway` <-> 7 Microservices | [NFR-15.03](test-cases/NFR.md#tc-nfr-1503), [INFRA-04.01](test-cases/INFRA.md#tc-infra-0401) |
| SYS-INT-005 ([SRS:194](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L194)) | Giao tiếp Bất đồng bộ Liên Dịch vụ (`event-bus`) | [MICRO-02.03](test-cases/MICRO.md#tc-micro-0203), [NFR-15.04](test-cases/NFR.md#tc-nfr-1504) |
| SYS-INT-006 ([SRS:195](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L195)) | `svc-notification` & `svc-ai-rag` <-> Dịch vụ Ngoài | [MON-03.07](test-cases/MON.md#tc-mon-0307), [MON-03.08](test-cases/MON.md#tc-mon-0308), [MON-03.11](test-cases/MON.md#tc-mon-0311) |
| SW-ENV-001 ([SRS:217](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L217)) | React & TypeScript | Không có ca riêng. CI kiểm `tsc` và lint, xem [NFR-15.05](test-cases/NFR.md#tc-nfr-1505) |
| SW-ENV-002 ([SRS:218](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L218)) | API Gateway & Docker Runtime | [INFRA-03.01](test-cases/INFRA.md#tc-infra-0301), [INFRA-03.02](test-cases/INFRA.md#tc-infra-0302), [INFRA-03.03](test-cases/INFRA.md#tc-infra-0303), [INFRA-04.01](test-cases/INFRA.md#tc-infra-0401), [INFRA-04.02](test-cases/INFRA.md#tc-infra-0402), [INFRA-04.03](test-cases/INFRA.md#tc-infra-0403), [INFRA-04.04](test-cases/INFRA.md#tc-infra-0404), [INFRA-04.05](test-cases/INFRA.md#tc-infra-0405) và 1 ca khác |
| SW-ENV-003 ([SRS:219](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L219)) | PostgreSQL 15 được host trên Supabase (Multi-Schema) | [INFRA-01.01](test-cases/INFRA.md#tc-infra-0101), [INFRA-01.02](test-cases/INFRA.md#tc-infra-0102), [INFRA-01.03](test-cases/INFRA.md#tc-infra-0103) |
| SW-ENV-004 ([SRS:220](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L220)) | MQTT Broker & Domain Event Bus | [NFR-05.04](test-cases/NFR.md#tc-nfr-0504), [INFRA-05.01](test-cases/INFRA.md#tc-infra-0501), [INFRA-05.02](test-cases/INFRA.md#tc-infra-0502), [INFRA-06.01](test-cases/INFRA.md#tc-infra-0601), [INFRA-06.02](test-cases/INFRA.md#tc-infra-0602), [INFRA-06.03](test-cases/INFRA.md#tc-infra-0603) |
| SW-ENV-005 ([SRS:221](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L221)) | Media Gateway (MediaMTX / WebRTC) | [INFRA-10.01](test-cases/INFRA.md#tc-infra-1001), [INFRA-10.02](test-cases/INFRA.md#tc-infra-1002), [INFRA-10.03](test-cases/INFRA.md#tc-infra-1003), [INFRA-10.04](test-cases/INFRA.md#tc-infra-1004) |
| SW-ENV-006 ([SRS:222](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L222)) | Microservices AI (`svc-feeding-vision`, `svc-ai-rag`) | Không có ca riêng. Xem lại phiên bản trong Dockerfile. Health check ở [MICRO-04.01](test-cases/MICRO.md#tc-micro-0401) |
| SW-ENV-007 ([SRS:223](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L223)) | Toolchain Nhúng STM32 & ESP-IDF | Không có ca riêng. Xem lại khi có `firmware/` |
| SW-ENV-008 ([SRS:224](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L224)) | 5 Microservices nghiệp vụ (`svc-identity`, `svc-pond-config`, `svc-iot-device`, `svc-commerce-ops`,… | Không có ca riêng. Health check ở [MICRO-04.01](test-cases/MICRO.md#tc-micro-0401), chất lượng mã ở [NFR-15.05](test-cases/NFR.md#tc-nfr-1505) |
| UI-001 ([SRS:380](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L380)) | Trang Đăng nhập, Đăng ký & Điều hướng Vai trò | [AUTH-01.02](test-cases/AUTH.md#tc-auth-0102), [AUTH-01.21](test-cases/AUTH.md#tc-auth-0121), [AUTH-01.22](test-cases/AUTH.md#tc-auth-0122), [AUTH-02.12](test-cases/AUTH.md#tc-auth-0212) |
| UI-002 ([SRS:381](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L381)) | Giao diện Quản lý Danh sách Ao & Gắn kết MAC | [POND-01.03](test-cases/POND.md#tc-pond-0103), [POND-01.09](test-cases/POND.md#tc-pond-0109), [POND-02.09](test-cases/POND.md#tc-pond-0209), [NFR-12.02](test-cases/NFR.md#tc-nfr-1202), [NFR-16.02](test-cases/NFR.md#tc-nfr-1602) |
| UI-003 ([SRS:382](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L382)) | Bảng Điều khiển Dạng thẻ Tùy biến (Modular Card Dashboard) | [POND-03.01](test-cases/POND.md#tc-pond-0301), [POND-03.02](test-cases/POND.md#tc-pond-0302), [POND-03.03](test-cases/POND.md#tc-pond-0303), [POND-04.01](test-cases/POND.md#tc-pond-0401), [POND-04.02](test-cases/POND.md#tc-pond-0402), [POND-04.03](test-cases/POND.md#tc-pond-0403), [MON-01.04](test-cases/MON.md#tc-mon-0104), [MON-01.09](test-cases/MON.md#tc-mon-0109) và 1 ca khác |
| UI-004 ([SRS:383](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L383)) | Bảng Điều khiển Kép `Hide` vs `Disable` & Cài đặt Cảnh báo | [POND-05.04](test-cases/POND.md#tc-pond-0504), [POND-09.05](test-cases/POND.md#tc-pond-0905), [POND-10.01](test-cases/POND.md#tc-pond-1001), [MON-03.06](test-cases/MON.md#tc-mon-0306) |
| UI-005 ([SRS:384](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L384)) | Màn hình Biểu đồ Lịch sử & Cảnh báo Dự báo ML | [MON-02.05](test-cases/MON.md#tc-mon-0205), [MON-02.06](test-cases/MON.md#tc-mon-0206), [MON-02.09](test-cases/MON.md#tc-mon-0209), [MON-05.08](test-cases/MON.md#tc-mon-0508), [MON-06.01](test-cases/MON.md#tc-mon-0601) |
| UI-006 ([SRS:385](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L385)) | Màn hình Cho ăn Thích ứng & Xem Video Trực tiếp | [FEED-01.16](test-cases/FEED.md#tc-feed-0116), [FEED-03.22](test-cases/FEED.md#tc-feed-0322), [FEED-08.08](test-cases/FEED.md#tc-feed-0808), [FEED-10.03](test-cases/FEED.md#tc-feed-1003), [FEED-11.01](test-cases/FEED.md#tc-feed-1101), [FEED-12.07](test-cases/FEED.md#tc-feed-1207), [FEED-16.01](test-cases/FEED.md#tc-feed-1601) |
| UI-007 ([SRS:386](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L386)) | Bảng Điều khiển Thiết bị, Hẹn giờ & Cập nhật OTA | [DEV-01.02](test-cases/DEV.md#tc-dev-0102), [DEV-01.03](test-cases/DEV.md#tc-dev-0103), [DEV-10.01](test-cases/DEV.md#tc-dev-1001), [DEV-10.02](test-cases/DEV.md#tc-dev-1002), [DEV-10.07](test-cases/DEV.md#tc-dev-1007), [DEV-05.03](test-cases/DEV.md#tc-dev-0503), [DEV-05.07](test-cases/DEV.md#tc-dev-0507) |
| UI-008 ([SRS:387](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L387)) | Cửa sổ Trợ lý Kỹ thuật RAG Chatbot | [MON-07.03](test-cases/MON.md#tc-mon-0703) |
| UI-009 ([SRS:388](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L388)) | Cửa hàng Thiết bị Trực tuyến & Trung tâm Bảo hành | [COM-01.05](test-cases/COM.md#tc-com-0105), [COM-01.06](test-cases/COM.md#tc-com-0106), [COM-02.04](test-cases/COM.md#tc-com-0204), [COM-03.06](test-cases/COM.md#tc-com-0306) |
| UI-010 ([SRS:389](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L389)) | Cổng Nhân viên Kho (Warehouse Portal) | [OPS-01.03](test-cases/OPS.md#tc-ops-0103), [OPS-01.06](test-cases/OPS.md#tc-ops-0106), [OPS-02.02](test-cases/OPS.md#tc-ops-0202) |
| UI-011 ([SRS:390](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L390)) | Cổng Kỹ thuật viên Giao lắp & Bảo trì (Field & Maintenance Portals) | [OPS-03.01](test-cases/OPS.md#tc-ops-0301), [OPS-03.02](test-cases/OPS.md#tc-ops-0302), [OPS-03.03](test-cases/OPS.md#tc-ops-0303), [OPS-03.05](test-cases/OPS.md#tc-ops-0305), [OPS-03.07](test-cases/OPS.md#tc-ops-0307), [OPS-04.01](test-cases/OPS.md#tc-ops-0401), [OPS-04.02](test-cases/OPS.md#tc-ops-0402), [OPS-05.01](test-cases/OPS.md#tc-ops-0501) |
| UI-012 ([SRS:391](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L391)) | Cổng Chăm sóc Khách hàng & Cổng Quản trị viên (Support & Admin Portals) | [OPS-06.01](test-cases/OPS.md#tc-ops-0601), [OPS-06.02](test-cases/OPS.md#tc-ops-0602), [OPS-06.03](test-cases/OPS.md#tc-ops-0603), [OPS-06.04](test-cases/OPS.md#tc-ops-0604), [OPS-06.06](test-cases/OPS.md#tc-ops-0606), [ADM-01.01](test-cases/ADM.md#tc-adm-0101), [ADM-01.02](test-cases/ADM.md#tc-adm-0102), [ADM-01.03](test-cases/ADM.md#tc-adm-0103) và 6 ca khác |
| HW-001 ([SRS:397](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L397)) | Giao diện Cảm biến pH | [MON-01.11](test-cases/MON.md#tc-mon-0111) |
| HW-002 ([SRS:398](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L398)) | Giao diện Cảm biến Độ dẫn điện TDS | [POND-06.06](test-cases/POND.md#tc-pond-0606), [MON-01.11](test-cases/MON.md#tc-mon-0111) |
| HW-003 ([SRS:399](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L399)) | Giao diện Cảm biến Nhiệt độ Nước | [MON-01.11](test-cases/MON.md#tc-mon-0111), [MON-02.10](test-cases/MON.md#tc-mon-0210) |
| HW-004 ([SRS:400](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L400)) | Giao diện Cảm biến Mực nước | [MON-01.11](test-cases/MON.md#tc-mon-0111) |
| HW-005 ([SRS:401](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L401)) | Cụm 3 Ngõ ra Rơ-le Điều khiển | [DEV-01.09](test-cases/DEV.md#tc-dev-0109), [DEV-08.03](test-cases/DEV.md#tc-dev-0803) |
| HW-006 ([SRS:402](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L402)) | Liên kết Nội bộ STM32 <-> ESP32 | [MON-01.11](test-cases/MON.md#tc-mon-0111), [MON-02.10](test-cases/MON.md#tc-mon-0210), [DEV-05.08](test-cases/DEV.md#tc-dev-0508), [INFRA-11.01](test-cases/INFRA.md#tc-infra-1101), [INFRA-11.02](test-cases/INFRA.md#tc-infra-1102), [INFRA-11.03](test-cases/INFRA.md#tc-infra-1103) |
| HW-007 ([SRS:403](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L403)) | Bộ nhớ Flash Không bay hơi (Non-volatile Flash) | [DEV-02.08](test-cases/DEV.md#tc-dev-0208), [DEV-03.01](test-cases/DEV.md#tc-dev-0301), [DEV-03.06](test-cases/DEV.md#tc-dev-0306), [DEV-03.07](test-cases/DEV.md#tc-dev-0307), [DEV-09.05](test-cases/DEV.md#tc-dev-0905) |
| HW-008 ([SRS:404](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L404)) | Camera IP Giám sát & Thị giác | [FEED-10.01](test-cases/FEED.md#tc-feed-1001), [FEED-11.01](test-cases/FEED.md#tc-feed-1101), [NFR-02.01](test-cases/NFR.md#tc-nfr-0201) |
| SW-001 ([SRS:410](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L410)) | Cổng API Gateway (`api-gateway`, Kong) | [INFRA-04.01](test-cases/INFRA.md#tc-infra-0401), [INFRA-04.02](test-cases/INFRA.md#tc-infra-0402), [INFRA-04.03](test-cases/INFRA.md#tc-infra-0403), [INFRA-04.04](test-cases/INFRA.md#tc-infra-0404), [INFRA-04.05](test-cases/INFRA.md#tc-infra-0405), [INFRA-04.06](test-cases/INFRA.md#tc-infra-0406) |
| SW-002 ([SRS:411](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L411)) | PostgreSQL 15 host trên Supabase (7 Isolated Schemas) | [INFRA-01.01](test-cases/INFRA.md#tc-infra-0101), [INFRA-01.02](test-cases/INFRA.md#tc-infra-0102), [INFRA-01.03](test-cases/INFRA.md#tc-infra-0103), [INFRA-02.01](test-cases/INFRA.md#tc-infra-0201), [INFRA-02.02](test-cases/INFRA.md#tc-infra-0202), [INFRA-02.03](test-cases/INFRA.md#tc-infra-0203) |
| SW-003 ([SRS:412](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L412)) | Trục Sự kiện Miền (`event-bus`, RabbitMQ) & Kênh Đẩy Thời gian thực | [INFRA-05.01](test-cases/INFRA.md#tc-infra-0501), [INFRA-05.02](test-cases/INFRA.md#tc-infra-0502) |
| SW-004 ([SRS:413](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L413)) | Kho Tri thức Vector (`pgvector` thuộc `svc-ai-rag`) | [MON-07.02](test-cases/MON.md#tc-mon-0702) |
| SW-005 ([SRS:414](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L414)) | Dịch vụ Thị giác & Cho ăn (`svc-feeding-vision`) | [FEED-03.06](test-cases/FEED.md#tc-feed-0306), [NFR-02.02](test-cases/NFR.md#tc-nfr-0202) |
| SW-006 ([SRS:415](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L415)) | Dịch vụ Dự báo ML & RAG (`svc-ai-rag`) | [MON-05.06](test-cases/MON.md#tc-mon-0506), [MON-07.01](test-cases/MON.md#tc-mon-0701) |
| SW-007 ([SRS:416](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L416)) | Media Streaming Gateway API | [FEED-10.02](test-cases/FEED.md#tc-feed-1002), [FEED-10.04](test-cases/FEED.md#tc-feed-1004), [FEED-10.05](test-cases/FEED.md#tc-feed-1005), [INFRA-10.01](test-cases/INFRA.md#tc-infra-1001), [INFRA-10.02](test-cases/INFRA.md#tc-infra-1002), [INFRA-10.03](test-cases/INFRA.md#tc-infra-1003), [INFRA-10.04](test-cases/INFRA.md#tc-infra-1004) |
| COM-001 ([SRS:422](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L422)) | Kênh Telemetry & Heartbeat MQTT | [INFRA-06.01](test-cases/INFRA.md#tc-infra-0601), [INFRA-06.02](test-cases/INFRA.md#tc-infra-0602), [INFRA-06.03](test-cases/INFRA.md#tc-infra-0603), [INFRA-08.01](test-cases/INFRA.md#tc-infra-0801), [INFRA-08.02](test-cases/INFRA.md#tc-infra-0802), [INFRA-08.03](test-cases/INFRA.md#tc-infra-0803) |
| COM-002 ([SRS:423](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L423)) | Kênh Lệnh Điều khiển & Cấu hình MQTT | [INFRA-06.01](test-cases/INFRA.md#tc-infra-0601), [INFRA-06.02](test-cases/INFRA.md#tc-infra-0602), [INFRA-06.03](test-cases/INFRA.md#tc-infra-0603), [INFRA-08.01](test-cases/INFRA.md#tc-infra-0801), [INFRA-08.02](test-cases/INFRA.md#tc-infra-0802), [INFRA-08.03](test-cases/INFRA.md#tc-infra-0803) |
| COM-003 ([SRS:424](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L424)) | Kênh Đồng bộ Dữ liệu Ngoại tuyến MQTT/HTTPS | [INFRA-08.01](test-cases/INFRA.md#tc-infra-0801), [INFRA-08.02](test-cases/INFRA.md#tc-infra-0802), [INFRA-08.03](test-cases/INFRA.md#tc-infra-0803) |
| COM-004 ([SRS:425](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L425)) | Giao thức Gateway Bắc – Nam (HTTPS & WSS) | [NFR-07.02](test-cases/NFR.md#tc-nfr-0702), [NFR-07.03](test-cases/NFR.md#tc-nfr-0703) |
| COM-005 ([SRS:426](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L426)) | Giao thức Đông – Tây Liên Microservices (gRPC/REST & Event Bus) | [MICRO-01.03](test-cases/MICRO.md#tc-micro-0103), [MICRO-04.03](test-cases/MICRO.md#tc-micro-0403) |
| COM-006 ([SRS:427](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L427)) | Giao thức Truyền tải Video & Tải Gói OTA | [FEED-10.01](test-cases/FEED.md#tc-feed-1001), [FEED-10.02](test-cases/FEED.md#tc-feed-1002), [DEV-05.03](test-cases/DEV.md#tc-dev-0503), [DEV-05.06](test-cases/DEV.md#tc-dev-0506) |
| CON-HW-001 ([SRS:1498](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1498)) | Sử dụng duy nhất bo mạch PCB chuẩn hóa tích hợp vi điều khiển kép STM32 + ESP32 với đúng 4 cổng cảm… | Không có ca riêng. Xem lại sơ đồ mạch và biên bản lắp |
| CON-HW-002 ([SRS:1499](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1499)) | Toàn bộ cổng kết nối cảm biến và tải rơ-le bắt buộc dùng đầu cắm phân cực (polarized connectors). | Không có ca riêng. Kiểm bằng biên bản lắp mạch, mục 7 của [TEST-PLAN.md](TEST-PLAN.md#7-loại-task-nào-cần-kiểm-thử) |
| CON-ARCH-001 ([SRS:1500](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1500)) | Khối khóa liên động an toàn cho ăn bắt buộc tổng hợp tự động từ bảng chân trị vét cạn theo kiến trúc… | [NFR-15.02](test-cases/NFR.md#tc-nfr-1502) |
| CON-ARCH-002 ([SRS:1501](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1501)) | Trong mọi hồ sơ an toàn, ba biến `PUMP_QUIET`, `WINDOW_COOLDOWN_OK`, `QUOTA_OK` luôn bắt buộc; chỉ… | [FEED-14.08](test-cases/FEED.md#tc-feed-1408), [FEED-14.09](test-cases/FEED.md#tc-feed-1409), [FEED-14.10](test-cases/FEED.md#tc-feed-1410), [DEV-07.06](test-cases/DEV.md#tc-dev-0706) |
| CON-MICRO-001 ([SRS:1502](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1502)) | Tuân thủ nghiêm ngặt chuẩn Database/Schema-per-Service: mỗi microservice sở hữu riêng lược đồ dữ… | [MICRO-02.06](test-cases/MICRO.md#tc-micro-0206), [MICRO-02.07](test-cases/MICRO.md#tc-micro-0207), [NFR-06.03](test-cases/NFR.md#tc-nfr-0603), [INFRA-01.01](test-cases/INFRA.md#tc-infra-0101), [INFRA-01.02](test-cases/INFRA.md#tc-infra-0102), [INFRA-01.03](test-cases/INFRA.md#tc-infra-0103), [INFRA-02.01](test-cases/INFRA.md#tc-infra-0201), [INFRA-02.02](test-cases/INFRA.md#tc-infra-0202) và 1 ca khác |
| CON-MICRO-002 ([SRS:1503](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1503)) | Ứng dụng Web chỉ giao tiếp qua điểm vào duy nhất `api-gateway` (REST và WebSocket) tới 7 container… | [MICRO-03.01](test-cases/MICRO.md#tc-micro-0301), [MICRO-03.02](test-cases/MICRO.md#tc-micro-0302), [MICRO-03.03](test-cases/MICRO.md#tc-micro-0303), [NFR-06.04](test-cases/NFR.md#tc-nfr-0604), [NFR-07.01](test-cases/NFR.md#tc-nfr-0701), [INFRA-03.01](test-cases/INFRA.md#tc-infra-0301), [INFRA-03.02](test-cases/INFRA.md#tc-infra-0302), [INFRA-03.03](test-cases/INFRA.md#tc-infra-0303) và 6 ca khác |
| CON-MICRO-003 ([SRS:1504](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1504)) | Chỉ `svc-iot-device` được kết nối tới MQTT Broker với quyền publish lệnh; mọi service khác muốn điều… | [INFRA-06.01](test-cases/INFRA.md#tc-infra-0601), [INFRA-06.02](test-cases/INFRA.md#tc-infra-0602), [INFRA-06.03](test-cases/INFRA.md#tc-infra-0603) |
| CON-TECH-001 ([SRS:1505](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1505)) | Frontend React + TypeScript; 5 microservice nghiệp vụ Spring Boot 3 (Java 21); 2 microservice AI… | Không có ca riêng. Xem lại khi review mã |
| CON-TECH-002 ([SRS:1506](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1506)) | Các microservice AI (`svc-feeding-vision`, `svc-ai-rag`) phải triển khai trên máy chủ chuyên dụng,… | [MON-05.07](test-cases/MON.md#tc-mon-0507) |
| CON-METH-001 ([SRS:1507](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1507)) | Quy trình phát triển theo Agile Scrum, 8 Sprint × 1 tuần (mỗi Sprint từ thứ 7 đến thứ 6), đội… | [INFRA-09.01](test-cases/INFRA.md#tc-infra-0901), [INFRA-09.02](test-cases/INFRA.md#tc-infra-0902), [INFRA-09.03](test-cases/INFRA.md#tc-infra-0903), [INFRA-09.04](test-cases/INFRA.md#tc-infra-0904) |

## 5. Hồ sơ kiểm thử đã có

Hồ sơ cũ dùng mã riêng và giữ nguyên. Ca mới không thay hồ sơ cũ. Ca mới có chữ "Hồi quy" gom lại phần cần chạy lại mỗi khi hạ tầng đổi. Số ca đếm theo mã trong thư mục hồ sơ, kết quả xem trong CSV của từng hồ sơ.

| Hồ sơ | Kiểm task | Nơi lưu | Mã ca | Yêu cầu | Ca mới liên quan |
|---|---|---|---|---|---|
| OOP-14 | OOP-8 Khung web | `sprint-1` | `TC-OOP8-*` | NFR-PORT-001, NFR-USA-002 | [NFR-13.02](test-cases/NFR.md#tc-nfr-1302), [NFR-16.01](test-cases/NFR.md#tc-nfr-1601) |
| OOP-15 | OOP-3 CSDL | `sprint-1` | `TC-DB-01` đến `TC-DB-10` | NFR-SEC-002, CON-MICRO-001 | [INFRA-01](test-cases/INFRA.md#tc-infra-01), [NFR-06.03](test-cases/NFR.md#tc-nfr-0603) |
| OOP-16 | OOP-6 Bộ giả lập, Mosquitto | `sprint-1` | `TC-OOP6-*` | SYS-INT-001, COM-001, NFR-SEC-001 | [INFRA-06.01](test-cases/INFRA.md#tc-infra-0601), [INFRA-08.01](test-cases/INFRA.md#tc-infra-0801), [NFR-05.04](test-cases/NFR.md#tc-nfr-0504) |
| OOP-17 | OOP-1 Docker Compose | `sprint-1` | `TC-OOP1-*` | SW-ENV-002, SW-001, NFR-SEC-003 | [INFRA-03](test-cases/INFRA.md#tc-infra-03), [INFRA-04.06](test-cases/INFRA.md#tc-infra-0406), [INFRA-05.01](test-cases/INFRA.md#tc-infra-0501), [NFR-07.01](test-cases/NFR.md#tc-nfr-0701) |
| OOP-18 | OOP-4 Khuôn Spring Boot | `sprint-1` | `TC-OOP4-*` | NFR-MAINT-003, NFR-SEC-002 | [MICRO-03](test-cases/MICRO.md#tc-micro-03), [MICRO-04](test-cases/MICRO.md#tc-micro-04) |
| OOP-19 | OOP-5 Khuôn FastAPI | `sprint-1` | `TC-OOP5-*` | NFR-MAINT-003 | [MICRO-03](test-cases/MICRO.md#tc-micro-03), [MICRO-04](test-cases/MICRO.md#tc-micro-04) |
| OOP-20 | OOP-2 CI | `sprint-1` | `TC-OOP2-*` | NFR-MAINT-002 | [INFRA-09](test-cases/INFRA.md#tc-infra-09), [NFR-15.05](test-cases/NFR.md#tc-nfr-1505) |
| OOP-21 | OOP-7 Nhận, lưu, đẩy số đo | `sprint-1` | `TC-OOP7-*` | FR-MON-001, NFR-PERF-001 | [MON-01](test-cases/MON.md#tc-mon-01), [NFR-01.03](test-cases/NFR.md#tc-nfr-0103) |
| OOP-22 | OOP-9 Thẻ pH | `sprint-1` | `TC-OOP9-*` | FR-MON-001, NFR-PERF-001 | [MON-01.01](test-cases/MON.md#tc-mon-0101), [MON-01.05](test-cases/MON.md#tc-mon-0105) |
| OOP-47 | OOP-29 Ánh xạ MAC, offline | `sprint-2` | `TC-OOP29-*` | FR-MON-001, FR-DEV-002, NFR-REL-003, NFR-REL-004 | [DEV-04](test-cases/DEV.md#tc-dev-04), [POND-01.08](test-cases/POND.md#tc-pond-0108), [NFR-11.01](test-cases/NFR.md#tc-nfr-1101), [MICRO-02.03](test-cases/MICRO.md#tc-micro-0203) |
| OOP-48 | OOP-28 Hồ sơ ao, MAC | `sprint-2` | `TC-OOP28-*` | FR-POND-001, NFR-SEC-001, NFR-SEC-002, NFR-SEC-004 | [POND-01](test-cases/POND.md#tc-pond-01), [POND-02](test-cases/POND.md#tc-pond-02), [AUTH-02](test-cases/AUTH.md#tc-auth-02) |
| OOP-49 | OOP-30 Web đăng nhập, danh sách ao | `sprint-2`. Test ở commit `8c5668b`, PR #38 đã đổi thêm, phải chạy lại | `TC-OOP30-01` đến `TC-OOP30-10` | FR-AUTH-001, FR-POND-001, UI-001, UI-002 | [AUTH-01.02](test-cases/AUTH.md#tc-auth-0102), [AUTH-01.21](test-cases/AUTH.md#tc-auth-0121), [AUTH-02.12](test-cases/AUTH.md#tc-auth-0212), [POND-01.03](test-cases/POND.md#tc-pond-0103) |
| OOP-50 | OOP-26 Đăng nhập, JWT | `sprint-2` | `TC-OOP26-01` đến `TC-OOP26-10` | FR-AUTH-001, NFR-SEC-003, NFR-SEC-004 | [AUTH-01](test-cases/AUTH.md#tc-auth-01), [NFR-05.03](test-cases/NFR.md#tc-nfr-0503), [NFR-07.04](test-cases/NFR.md#tc-nfr-0704), [NFR-08](test-cases/NFR.md#tc-nfr-08) |

OOP-61 (kiểm OOP-27) đã có hồ sơ `RUN-20261226-01`. Ca tương ứng: [INFRA-04](test-cases/INFRA.md#tc-infra-04), [NFR-05](test-cases/NFR.md#tc-nfr-05), [AUTH-02](test-cases/AUTH.md#tc-auth-02), [NFR-06](test-cases/NFR.md#tc-nfr-06).

### Ca Sprint 2 đã có kết quả

Trong 59 ca thiết kế cho Sprint 2, nhóm đã chạy 36 ca dưới mã khác, 9 ca nữa chạy một phần. Không chạy lại 36 ca này, trừ khi mã thay đổi.

| Tình trạng | Số ca | Ca |
|---|---:|---|
| Đã chạy, hồ sơ `TC-OOP26-*` | 9 | [AUTH-01.01](test-cases/AUTH.md#tc-auth-0101), [AUTH-01.03](test-cases/AUTH.md#tc-auth-0103), [AUTH-01.05](test-cases/AUTH.md#tc-auth-0105), [AUTH-01.06](test-cases/AUTH.md#tc-auth-0106), [AUTH-01.07](test-cases/AUTH.md#tc-auth-0107), [AUTH-01.09](test-cases/AUTH.md#tc-auth-0109), [AUTH-01.10](test-cases/AUTH.md#tc-auth-0110), [AUTH-01.13](test-cases/AUTH.md#tc-auth-0113), [AUTH-01.15](test-cases/AUTH.md#tc-auth-0115) |
| Đã chạy, hồ sơ `TC-OOP28-*` | 12 | [AUTH-02.03](test-cases/AUTH.md#tc-auth-0203), [POND-01.01](test-cases/POND.md#tc-pond-0101), [POND-01.02](test-cases/POND.md#tc-pond-0102), [POND-01.04](test-cases/POND.md#tc-pond-0104), [POND-01.07](test-cases/POND.md#tc-pond-0107), [POND-02.01](test-cases/POND.md#tc-pond-0201), [POND-02.02](test-cases/POND.md#tc-pond-0202), [POND-02.03](test-cases/POND.md#tc-pond-0203), [POND-02.04](test-cases/POND.md#tc-pond-0204), [POND-02.05](test-cases/POND.md#tc-pond-0205), [POND-02.06](test-cases/POND.md#tc-pond-0206), [POND-02.08](test-cases/POND.md#tc-pond-0208) |
| Đã chạy, hồ sơ `TC-OOP29-*` | 4 | [DEV-04.01](test-cases/DEV.md#tc-dev-0401), [DEV-04.04](test-cases/DEV.md#tc-dev-0404), [MON-01.10](test-cases/MON.md#tc-mon-0110), [POND-01.08](test-cases/POND.md#tc-pond-0108) |
| Đã chạy, hồ sơ `TC-OOP30-*` | 6 | [AUTH-01.02](test-cases/AUTH.md#tc-auth-0102), [AUTH-01.21](test-cases/AUTH.md#tc-auth-0121), [AUTH-01.22](test-cases/AUTH.md#tc-auth-0122), [AUTH-02.12](test-cases/AUTH.md#tc-auth-0212), [POND-01.03](test-cases/POND.md#tc-pond-0103), [POND-01.09](test-cases/POND.md#tc-pond-0109) |
| Đã chạy, hồ sơ `TC-OOP7-*`, `TC-DB-*` | 3 | [MON-01.07](test-cases/MON.md#tc-mon-0107), [MON-01.08](test-cases/MON.md#tc-mon-0108), [INFRA-02.02](test-cases/INFRA.md#tc-infra-0202) |
| Đã chạy, hồ sơ `TC-OOP27-*` | 2 | [AUTH-02.05](test-cases/AUTH.md#tc-auth-0205), [INFRA-04.04](test-cases/INFRA.md#tc-infra-0404) |
| Chạy một phần, hồ sơ `TC-OOP27-*` | 9 | [AUTH-02.01](test-cases/AUTH.md#tc-auth-0201), [AUTH-02.02](test-cases/AUTH.md#tc-auth-0202), [AUTH-02.10](test-cases/AUTH.md#tc-auth-0210), [AUTH-02.11](test-cases/AUTH.md#tc-auth-0211), [INFRA-04.01](test-cases/INFRA.md#tc-infra-0401), [INFRA-04.02](test-cases/INFRA.md#tc-infra-0402), [INFRA-04.03](test-cases/INFRA.md#tc-infra-0403), [INFRA-04.05](test-cases/INFRA.md#tc-infra-0405), [MON-01.06](test-cases/MON.md#tc-mon-0106) |
| **Chưa có trong hồ sơ nào** | 14 | [AUTH-01.04](test-cases/AUTH.md#tc-auth-0104), [AUTH-01.08](test-cases/AUTH.md#tc-auth-0108), [AUTH-01.11](test-cases/AUTH.md#tc-auth-0111), [AUTH-01.12](test-cases/AUTH.md#tc-auth-0112), [AUTH-01.14](test-cases/AUTH.md#tc-auth-0114), [AUTH-01.16](test-cases/AUTH.md#tc-auth-0116), [AUTH-01.17](test-cases/AUTH.md#tc-auth-0117), [AUTH-02.09](test-cases/AUTH.md#tc-auth-0209), [DEV-04.03](test-cases/DEV.md#tc-dev-0403), [DEV-04.05](test-cases/DEV.md#tc-dev-0405), [INFRA-02.01](test-cases/INFRA.md#tc-infra-0201), [INFRA-02.03](test-cases/INFRA.md#tc-infra-0203), [POND-01.05](test-cases/POND.md#tc-pond-0105), [POND-01.06](test-cases/POND.md#tc-pond-0106) |

Chín ca chạy một phần đã kiểm đúng hành vi nhưng chưa đủ dữ liệu của ca thiết kế. Ví dụ ma trận vai trò mới thử 12 tổ hợp, ca thiết kế có 54. Cấu hình Kong sai mới thử 1 trên 6 kiểu.

Đối chiếu theo bước và kết quả ghi trong CSV. Bốn ca trong nhóm chưa chạy là P1: [AUTH-01.14](test-cases/AUTH.md#tc-auth-0114), [INFRA-02.01](test-cases/INFRA.md#tc-infra-0201), [INFRA-02.03](test-cases/INFRA.md#tc-infra-0203), [POND-01.06](test-cases/POND.md#tc-pond-0106). [AUTH-01.14](test-cases/AUTH.md#tc-auth-0114) và [AUTH-01.11](test-cases/AUTH.md#tc-auth-0111) đã chạy một phần: còn thiếu token giả, token rỗng và email khác chữ hoa.

## 6. Việc còn thiếu trên Jira

Kế hoạch không tạo task thay nhóm. Danh sách này để dùng khi lập kế hoạch sprint (vấn đề [V-26](TEST-PLAN.md#v-26)).

**Yêu cầu chưa có task tính năng nào (13/44):** FR-MON-003, FR-MON-004, FR-FEED-001, FR-FEED-002, FR-FEED-006, FR-DEV-004, FR-COM-001, FR-COM-002, FR-OPS-001, FR-OPS-002, FR-OPS-003, FR-OPS-004, NFR-PERF-003.

**Yêu cầu chưa có task kiểm thử nào (29/44):** FR-POND-002, FR-POND-003, FR-POND-004, FR-MON-002, FR-MON-003, FR-MON-004, FR-FEED-001, FR-FEED-002, FR-FEED-003, FR-FEED-004, FR-FEED-005, FR-FEED-006, FR-DEV-001, FR-DEV-003, FR-DEV-004, FR-COM-001, FR-COM-002, FR-OPS-001, FR-OPS-002, FR-OPS-003, FR-OPS-004, FR-ADM-001, NFR-PERF-002, NFR-PERF-003, NFR-PERF-004, NFR-REL-001, NFR-REL-002, NFR-USA-001, NFR-MAINT-001.

**Task tính năng chưa có task kiểm thử**

| Sprint | Task tính năng | Ca đã thiết kế để dùng |
|---|---|---|
| 2 | OOP-32 STM32 đọc 4 cảm biến, OOP-33 ESP32 gửi heartbeat | [MON-01.11](test-cases/MON.md#tc-mon-0111), [MON-02.10](test-cases/MON.md#tc-mon-0210), [DEV-04.02](test-cases/DEV.md#tc-dev-0402), [NFR-04](test-cases/NFR.md#tc-nfr-04) |
| 2 | OOP-31 Lắp mạch, OOP-34 Kế hoạch dữ liệu ảnh | Không cần task kiểm thử riêng theo mục 7 của [TEST-PLAN.md](TEST-PLAN.md#7-loại-task-nào-cần-kiểm-thử): đo, ghi biên bản, xem lại |
| 3 | OOP-36 Bộ giả lập nhận lệnh | [INFRA-08](test-cases/INFRA.md#tc-infra-08) |
| 3 | OOP-37 Hide/Disable, bố cục thẻ; OOP-44, OOP-45 phần web | [POND-03](test-cases/POND.md#tc-pond-03), [POND-04](test-cases/POND.md#tc-pond-04), [POND-05](test-cases/POND.md#tc-pond-05), [POND-06](test-cases/POND.md#tc-pond-06), [POND-07](test-cases/POND.md#tc-pond-07), [POND-10](test-cases/POND.md#tc-pond-10) |
| 3 | OOP-38 API lịch sử số đo | [MON-02](test-cases/MON.md#tc-mon-02) |
| 3 | OOP-39 UART có CRC | [INFRA-11](test-cases/INFRA.md#tc-infra-11), [MON-01.11](test-cases/MON.md#tc-mon-0111) |
| 3 | OOP-41 Lệnh rơ-le, mặt nạ, ACK | [DEV-01](test-cases/DEV.md#tc-dev-01), [POND-06](test-cases/POND.md#tc-pond-06) |
| 3 | OOP-42 Nhận đồng bộ bù | [DEV-03.02](test-cases/DEV.md#tc-dev-0302), [DEV-03.03](test-cases/DEV.md#tc-dev-0303), [DEV-03.05](test-cases/DEV.md#tc-dev-0305), [MON-02.04](test-cases/MON.md#tc-mon-0204) |
| 3 | OOP-43 Ngưỡng cảnh báo | [POND-08](test-cases/POND.md#tc-pond-08), [POND-09](test-cases/POND.md#tc-pond-09), [MON-03](test-cases/MON.md#tc-mon-03), [MON-04](test-cases/MON.md#tc-mon-04) |
| 3 | OOP-51 VPS, tên miền, TLS | [INFRA-10](test-cases/INFRA.md#tc-infra-10), [NFR-07.02](test-cases/NFR.md#tc-nfr-0702), [NFR-07.03](test-cases/NFR.md#tc-nfr-0703) |
| 4 | OOP-52 Tài khoản MQTT theo MAC, OOP-53 Cài WiFi của khách | [INFRA-06](test-cases/INFRA.md#tc-infra-06), [INFRA-07](test-cases/INFRA.md#tc-infra-07), [NFR-05.05](test-cases/NFR.md#tc-nfr-0505), [INFRA-12](test-cases/INFRA.md#tc-infra-12) |
| 4 | OOP-54 Luồng camera lên VPS | [FEED-10](test-cases/FEED.md#tc-feed-10), [FEED-11](test-cases/FEED.md#tc-feed-11), [INFRA-10.04](test-cases/INFRA.md#tc-infra-1004), [NFR-02.01](test-cases/NFR.md#tc-nfr-0201) |
| 4 | OOP-57 đến OOP-60 OTA | [DEV-05](test-cases/DEV.md#tc-dev-05), [DEV-06](test-cases/DEV.md#tc-dev-06), [NFR-11.03](test-cases/NFR.md#tc-nfr-1103), [NFR-11.04](test-cases/NFR.md#tc-nfr-1104), [NFR-07.05](test-cases/NFR.md#tc-nfr-0705) |
| 5 | OOP-55 Cấp thiết bị, in nhãn; OOP-56 Khách kích hoạt bằng QR | [ADM-01](test-cases/ADM.md#tc-adm-01), [POND-02.07](test-cases/POND.md#tc-pond-0207), [POND-02.09](test-cases/POND.md#tc-pond-0209), [INFRA-12.01](test-cases/INFRA.md#tc-infra-1201) |
