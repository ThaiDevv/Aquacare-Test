# Test case nhóm DEV: điều khiển rơ-le, mất mạng, OTA và khóa an toàn trên bo

| Mục | Giá trị |
|---|---|
| Phiên bản tài liệu | 0.2 (bản nháp chờ duyệt) |
| Yêu cầu phủ | `FR-DEV-001` đến `FR-DEV-004`; phần liên quan của `FR-FEED-002`, `NFR-PERF-001`, `NFR-REL-002`, `NFR-REL-003`, `NFR-SEC-003`, `NFR-SEC-004`, `UI-007` |
| Số ca | 68 ca con, thuộc 10 mã `TC-DEV-*` (P1: 51, P2: 15, P3: 2) |
| Mốc tham chiếu | SRS v1.6, openapi 0.2.1, asyncapi 0.2.0. Xem [README.md](README.md#1-cách-đọc) |
| Trạng thái chạy | Chưa ca nào được chạy. File này chỉ mô tả ca, không ghi kết quả |

Đọc [README.md](README.md) trước: cách đọc ca, môi trường, dữ liệu và thủ tục `TT-xx` dùng chung nằm ở đó. Vấn đề `V-xx` nằm ở [TEST-PLAN.md](../TEST-PLAN.md#16-vấn-đề-cần-chốt).

## 1. Phạm vi và dữ liệu riêng của nhóm

Đây là nhóm có rủi ro vật lý cao nhất cùng với FEED. Thứ tự chạy bắt buộc: giả lập (MT-2), rồi tải giả (MT-3). Ca có dòng "Cảnh báo an toàn" phải có hai người.

Hiện `svc-iot-device` trong repo này mới nhận telemetry. Phần phát hiện offline (OOP-29) đã merge ở nhánh `sprint-2` repo OOSD, nên các ca `TC-DEV-04` chạy bằng giả lập ghi "Chờ đồng bộ". Chưa có `firmware/` ở cả hai repo.

**Dữ liệu riêng**

| Mã | Giá trị |
|---|---|
| `TAI-GIA` | Ba tải giả 5 V (đèn LED hoặc điện trở công suất, dòng dưới 1 A mỗi cái) nối vào đầu ra bơm, sục khí, máy cho ăn thay cho thiết bị thật. Chỉ dùng adapter 5 V, cắm adapter 12 V sẽ hỏng mạch |
| `DO-XUNG` | Máy phân tích logic hoặc máy hiện sóng nối vào chân điều khiển rơ-le cho ăn `PA8`, bước đo 1 ms trở xuống |
| `LICH-01` | Sục khí bật lúc `T + 3 phút`, chạy 120 giây, đủ 7 ngày trong tuần. `T` là giờ bắt đầu ca |
| `TS-CHUAN` | `SET_SAFETY_PARAMS`: `allowedMintermMask` = 2147483648, `tempRange` = [26, 32], `phRange` = [6.5, 8.5], `pumpQuietSeconds` = 120, `windows` = ["00:00-23:59"], `cooldownMinutes` = 1, `dailyPulseCap` = 100, `maxPulseMs` = 3000, `emergencyMaxPulses` = 10 |
| `FW-CU`, `FW-MOI` | Hai bản firmware thử, ví dụ `v1.0.0` và `v1.1.0` ([TT-27](README.md#tt-27)) |
| `FW-HONG` | `FW-MOI` bị đổi 1 byte, khai báo mã băm của bản gốc |
| `FW-TREO` | Bản tự treo sau khi khởi động, để thử quay lui |

Định dạng phần tử của `windows` và `feederTimers` không có trong asyncapi, lấy theo firmware khi có ([V-17](../TEST-PLAN.md#v-17)). `maxPulseMs` mặc định 3000 theo [SRS:1059](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1059).

**Ngoài nhóm này:** bảng chân trị 128 dòng, biên 60 giây của mẫu đo và ngắt mạng giữa xung ở nhóm FEED; P95 trên 50 lần bấm ở `TC-NFR-01`; 17.280 bản ghi ở `TC-NFR-10`; quyền publish MQTT ở nhóm INFRA.

## 2. Danh mục ca

| Ca gốc | Yêu cầu | Nội dung | Số ca con | P1 | P2 | P3 |
|---|---|---|---:|---:|---:|---:|
| [TC-DEV-01](#tc-dev-01) | `FR-DEV-001` | Bật tắt bơm và sục khí bằng tay | 9 | 9 | 0 | 0 |
| [TC-DEV-02](#tc-dev-02) | `FR-DEV-001` | Lịch hẹn giờ bơm và sục khí | 9 | 4 | 5 | 0 |
| [TC-DEV-10](#tc-dev-10) | `FR-DEV-001` | Lệnh xả N xung và hẹn giờ cho ăn qua cổng an toàn | 7 | 6 | 1 | 0 |
| [TC-DEV-03](#tc-dev-03) | `FR-DEV-002` | Mất WiFi 30 phút rồi đồng bộ bù | 9 | 6 | 3 | 0 |
| [TC-DEV-04](#tc-dev-04) | `FR-DEV-002` | Phát hiện mất tín hiệu heartbeat | 6 | 3 | 2 | 1 |
| [TC-DEV-05](#tc-dev-05) | `FR-DEV-003` | Cập nhật firmware hợp lệ | 8 | 6 | 1 | 1 |
| [TC-DEV-06](#tc-dev-06) | `FR-DEV-003` | Cập nhật firmware lỗi thì giữ hoặc quay lui bản cũ | 4 | 3 | 1 | 0 |
| [TC-DEV-07](#tc-dev-07) | `FR-DEV-004` | Bo tự chặn lệnh cho ăn gửi thẳng qua MQTT | 6 | 6 | 0 | 0 |
| [TC-DEV-08](#tc-dev-08) | `FR-DEV-004` | Chống lệnh lặp và giới hạn độ dài xung | 5 | 4 | 1 | 0 |
| [TC-DEV-09](#tc-dev-09) | `FR-DEV-004` | Hẹn giờ cho ăn khi mất mạng | 5 | 4 | 1 | 0 |
| **Tổng** | | | **68** | **51** | **15** | **2** |

| Mã | Tên | Mức | Cách chạy | Ưu tiên | Sprint | Mức sẵn sàng |
|---|---|---|---|---|---|---|
| [TC-DEV-01.01](#tc-dev-0101) | Bật bơm: đúng một lệnh, có ACK, trạng thái về web | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-01.02](#tc-dev-0102) | Công tắc trên web có trạng thái chờ rồi mới đổi | SYSTEM | MANUAL | P1 | 4 | Chờ tính năng |
| [TC-DEV-01.03](#tc-dev-0103) | Bo không trả lời trong 3 giây | SYSTEM | HYBRID | P1 | 4 | Chờ tính năng |
| [TC-DEV-01.04](#tc-dev-0104) | ACK đến muộn sau khi đã báo không phản hồi | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-01.05](#tc-dev-0105) | Gửi lại cùng Idempotency-Key | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-01.06](#tc-dev-0106) | Bật bơm khi thiết bị offline | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-01.07](#tc-dev-0107) | Từ chối rơ-le và thân yêu cầu sai | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-01.08](#tc-dev-0108) | Quyền điều khiển rơ-le | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-01.09](#tc-dev-0109) | Rơ-le thật đóng cắt đúng với tải giả | SYSTEM | MANUAL | P1 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-02.01](#tc-dev-0201) | Lưu lịch và đồng bộ xuống bo | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-02.02](#tc-dev-0202) | Xóa lịch bằng danh sách rỗng | INTEGRATION | AUTOMATED | P2 | 4 | Chờ tính năng |
| [TC-DEV-02.03](#tc-dev-0203) | Từ chối lịch sai định dạng | INTEGRATION | AUTOMATED | P2 | 4 | Chờ tính năng |
| [TC-DEV-02.04](#tc-dev-0204) | Lịch chồng nhau, qua nửa đêm và quá dài | INTEGRATION | AUTOMATED | P2 | 4 | Chờ tính năng |
| [TC-DEV-02.05](#tc-dev-0205) | Đặt lịch cho ao chưa gắn bo | INTEGRATION | AUTOMATED | P2 | 4 | Chờ tính năng |
| [TC-DEV-02.06](#tc-dev-0206) | Quyền xem và sửa lịch | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-02.07](#tc-dev-0207) | Lịch sục khí vẫn chạy khi tắt WiFi, bo thật | SYSTEM | MANUAL | P1 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-02.08](#tc-dev-0208) | Bo khởi động lại lúc mất mạng vẫn giữ lịch | SYSTEM | MANUAL | P1 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-02.09](#tc-dev-0209) | Đổi lịch khi bo offline | INTEGRATION | AUTOMATED | P2 | 4 | Chờ tính năng |
| [TC-DEV-10.01](#tc-dev-1001) | Nút Xả N xung bị chặn khi pH ngoài ngưỡng, web nêu lý do | SYSTEM | HYBRID | P1 | 5 | Chờ tính năng |
| [TC-DEV-10.02](#tc-dev-1002) | Nút Xả N xung bị chặn khi hết hạn mức ngày | SYSTEM | HYBRID | P1 | 5 | Chờ tính năng |
| [TC-DEV-10.03](#tc-dev-1003) | Hẹn giờ cho ăn bị chặn và ghi lý do | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-DEV-10.04](#tc-dev-1004) | Biên số xung của lệnh tay | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-DEV-10.05](#tc-dev-1005) | Bấm đúp hoặc gửi lại lệnh xả tay | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-DEV-10.06](#tc-dev-1006) | Bo từ chối dù cloud đã cho phép | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-DEV-10.07](#tc-dev-1007) | Giao diện không có công tắc bật liên tục máy cho ăn | SYSTEM | MANUAL | P2 | 5 | Chờ tính năng |
| [TC-DEV-03.01](#tc-dev-0301) | Bo thật mất WiFi 30 phút, không mất bản ghi | SYSTEM | MANUAL | P1 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-03.02](#tc-dev-0302) | Nhận lô gửi bù và ghi đúng thời gian gốc | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-03.03](#tc-dev-0303) | Lô bị gửi lặp không tạo bản ghi trùng | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-03.04](#tc-dev-0304) | Bo chỉ giải phóng Flash sau khi cloud xác nhận | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-03.05](#tc-dev-0305) | Số đo hiện tại không bị nghẽn khi đang gửi bù | INTEGRATION | AUTOMATED | P2 | 4 | Chờ tính năng |
| [TC-DEV-03.06](#tc-dev-0306) | Bộ đệm đầy thì bỏ bản ghi cũ nhất và gắn cờ | UNIT | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-03.07](#tc-dev-0307) | Mất điện khi đang ghi bộ đệm | SYSTEM | MANUAL | P1 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-03.08](#tc-dev-0308) | Rớt mạng lại khi đang đồng bộ | INTEGRATION | AUTOMATED | P2 | 4 | Chờ tính năng |
| [TC-DEV-03.09](#tc-dev-0309) | Kênh đã tắt không được lưu đệm | INTEGRATION | AUTOMATED | P2 | 4 | Chờ tính năng |
| [TC-DEV-04.01](#tc-dev-0401) | Ngừng heartbeat thì báo Offline sau 90 giây | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-DEV-04.02](#tc-dev-0402) | Rút nguồn bo thật | SYSTEM | MANUAL | P1 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-04.03](#tc-dev-0403) | Heartbeat chập chờn không báo Offline nhầm | INTEGRATION | AUTOMATED | P2 | 2 | Chờ đồng bộ |
| [TC-DEV-04.04](#tc-dev-0404) | Bo có lại tín hiệu thì về Online | INTEGRATION | AUTOMATED | P1 | 2 | Chờ đồng bộ |
| [TC-DEV-04.05](#tc-dev-0405) | Service khởi động lại không làm mất trạng thái theo dõi | INTEGRATION | AUTOMATED | P2 | 2 | Chờ đồng bộ |
| [TC-DEV-04.06](#tc-dev-0406) | Bo thiếu heartbeat nhưng vẫn gửi số đo | INTEGRATION | AUTOMATED | P3 | 4 | Chờ đồng bộ |
| [TC-DEV-05.01](#tc-dev-0501) | Admin phát hành firmware | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-05.02](#tc-dev-0502) | Từ chối phát hành sai quyền hoặc sai dữ liệu | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-05.03](#tc-dev-0503) | Người nuôi cập nhật bo thật từ web | SYSTEM | MANUAL | P1 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-05.04](#tc-dev-0504) | Chặn cập nhật khi offline hoặc đang xả | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-05.05](#tc-dev-0505) | Quyền kích hoạt và xem tiến trình | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-05.06](#tc-dev-0506) | Lệnh OTA đủ thông tin để bo tự kiểm | INTEGRATION | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-DEV-05.07](#tc-dev-0507) | Báo có bản cập nhật mới | SYSTEM | MANUAL | P3 | 4 | Chờ tính năng |
| [TC-DEV-05.08](#tc-dev-0508) | Cập nhật STM32 qua ESP32 | SYSTEM | MANUAL | P2 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-06.01](#tc-dev-0601) | Gói sai mã băm, 5 lần | SYSTEM | MANUAL | P1 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-06.02](#tc-dev-0602) | Mất điện giữa lúc nạp, 5 lần | SYSTEM | MANUAL | P1 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-06.03](#tc-dev-0603) | Firmware mới bị treo thì tự quay lui | SYSTEM | MANUAL | P1 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-06.04](#tc-dev-0604) | Trạng thái tác vụ khi bo báo lỗi | INTEGRATION | AUTOMATED | P2 | 4 | Chờ tính năng |
| [TC-DEV-07.01](#tc-dev-0701) | Lệnh FEEDER gửi thẳng khi pH ngoài ngưỡng | SYSTEM | MANUAL | P1 | 5 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-07.02](#tc-dev-0702) | Cả năm điều kiện, mỗi lần sai một điều kiện | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-DEV-07.03](#tc-dev-0703) | Bo mới chưa có tham số an toàn | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-DEV-07.04](#tc-dev-0704) | Lệnh khẩn cấp gửi thẳng vẫn bị giới hạn số xung | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-DEV-07.05](#tc-dev-0705) | Mất giờ RTC thì khóa cho ăn | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-DEV-07.06](#tc-dev-0706) | Từ chối mặt nạ nguy hiểm trên bo thật | SYSTEM | MANUAL | P1 | 5 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-08.01](#tc-dev-0801) | Gửi hai lần cùng commandId chỉ có một xung | SYSTEM | MANUAL | P1 | 5 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-08.02](#tc-dev-0802) | Nhớ đúng 32 lệnh gần nhất | UNIT | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-DEV-08.03](#tc-dev-0803) | Xung 60000 ms tự ngắt ở mức tối đa | SYSTEM | MANUAL | P1 | 5 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-08.04](#tc-dev-0804) | Biên độ dài xung | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-DEV-08.05](#tc-dev-0805) | Lệnh lặp ở mức service không gửi xung thứ hai | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-DEV-09.01](#tc-dev-0901) | Mất mạng và đã chạm trần xung ngày thì không xả | SYSTEM | MANUAL | P1 | 5 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-09.02](#tc-dev-0902) | Mất mạng nhưng đủ điều kiện thì xả đúng lịch | SYSTEM | MANUAL | P1 | 5 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-09.03](#tc-dev-0903) | Có mạng thì bo không tự chạy bản sao lịch | SYSTEM | MANUAL | P1 | 5 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-09.04](#tc-dev-0904) | Rớt mạng đúng lúc tới giờ hẹn | SYSTEM | MANUAL | P2 | 5 | Chờ tính năng;Chờ thiết bị |
| [TC-DEV-09.05](#tc-dev-0905) | Bộ đếm xung ngày sống qua lần mất điện | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |

## 3. Test case

<a id="tc-dev-01"></a>

### TC-DEV-01: Bật tắt bơm và sục khí bằng tay

Yêu cầu: `FR-DEV-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-dev-0101"></a>

#### TC-DEV-01.01 · Bật bơm: đúng một lệnh, có ACK, trạng thái về web

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-DEV-01 |
| Requirement_IDs | FR-DEV-001 | Acceptance Criteria | FR-DEV-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` online với `GL-NODE`, bơm đang tắt. Mở theo dõi MQTT ([TT-08](README.md#tt-08)) và WebSocket ([TT-16](README.md#tt-16)).

**Test_Data**

- A: `PUMP` bật rồi tắt. B: `AERATOR` bật rồi tắt.

**Test_Steps**

1. Gửi `POST /api/v1/ponds/{AO-A}/relays/{relay}` với `{"on": true}` và `Idempotency-Key` mới.
2. Chờ ACK.
3. Gửi lại với `{"on": false}`, `Idempotency-Key` khác.

**Expected_Result**

- Mỗi lần gửi trả `202`.
- Mỗi lần có đúng 1 lệnh `RELAY` với đúng `relay`, `on` và một `commandId` riêng.
- Nhật ký `GL-NODE`: rơ-le đổi đúng trạng thái. Rơ-le còn lại và máy cho ăn không đổi.
- WebSocket nhận bản tin trạng thái mới sau ACK.

**Bằng chứng:** Phản hồi HTTP, nhật ký MQTT, `GL-NODE`, `wscat`.

**Dọn dẹp:** Tắt cả hai rơ-le.

**Ghi chú:** Định dạng bản tin trạng thái rơ-le trên WebSocket chưa có trong hợp đồng ([V-37](../TEST-PLAN.md#v-37)). API trả `202` ngay, không chờ ACK ([V-15](../TEST-PLAN.md#v-15)).

<a id="tc-dev-0102"></a>

#### TC-DEV-01.02 · Công tắc trên web có trạng thái chờ rồi mới đổi

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-01 |
| Requirement_IDs | FR-DEV-001;UI-007 | Acceptance Criteria | FR-DEV-001: AC1 |
| Test_Level | SYSTEM | Test_Type | USABILITY;FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Web mở `AO-A`, bơm tắt. `GL-NODE` đặt trả ACK trễ 2 giây.

**Test_Data**

- Công tắc bơm.

**Test_Steps**

1. Bấm bật, nhìn công tắc trong 3 giây.
2. Bấm tắt, nhìn tiếp.

**Expected_Result**

- Trước ACK: hiện `Đang chuyển trạng thái...`, không hiện `Đang chạy`.
- Sau ACK: hiện `Đang chạy`. Sau bước 2 và ACK: `Đang dừng`.
- Trong lúc chờ, bấm thêm không sinh thêm lệnh.

**Bằng chứng:** Video, tab Network, nhật ký MQTT.

**Dọn dẹp:** Tắt bơm, đặt ACK trễ về 0.

<a id="tc-dev-0103"></a>

#### TC-DEV-01.03 · Bo không trả lời trong 3 giây

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-DEV-01 |
| Requirement_IDs | FR-DEV-001;UI-007 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- `GL-NODE` nhận lệnh nhưng không trả ACK. Bơm đang tắt.

**Test_Data**

- `{"on": true}` cho bơm.

**Test_Steps**

1. Bấm bật bơm trên web.
2. Đo thời gian tới khi công tắc trở lại.

**Expected_Result**

- Sau 3 đến 4 giây, công tắc trở về trạng thái thật (tắt) và có câu `Thiết bị không phản hồi lệnh`.
- API trả `202` ngay. Sau 3 đến 4 giây WebSocket báo lệnh hết giờ. Không có mã `504`.

**Bằng chứng:** Video có đồng hồ, tab Network.

**Dọn dẹp:** Trả `GL-NODE` về chế độ thường.

**Ghi chú:** [V-15](../TEST-PLAN.md#v-15) đã chốt. Tên trường báo hết giờ trên WebSocket lấy theo hợp đồng OOP-41 cập nhật. Mốc 3 giây ở [SRS:975](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L975).

<a id="tc-dev-0104"></a>

#### TC-DEV-01.04 · ACK đến muộn sau khi đã báo không phản hồi

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-01 |
| Requirement_IDs | FR-DEV-001 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `GL-NODE` đặt trả ACK sau 5 giây. Bơm đang tắt.

**Test_Data**

- `{"on": true}` cho bơm.

**Test_Steps**

1. Gửi lệnh bật bơm.
2. Chờ 10 giây.
3. Đọc `relay_bitmap` trong `iot_device_schema.device_runtime_states` và trạng thái trên web.

**Expected_Result**

- Sau khi ACK tới, web và CSDL đều ghi bơm đang chạy, khớp trạng thái thật của `GL-NODE`.
- Không có lệnh `RELAY` thứ hai tự phát.

**Bằng chứng:** Nhật ký MQTT, kết quả truy vấn, ảnh web.

**Dọn dẹp:** Tắt bơm.

**Ghi chú:** Mục đích là phát hiện web báo tắt trong khi bơm thật đang chạy.

<a id="tc-dev-0105"></a>

#### TC-DEV-01.05 · Gửi lại cùng Idempotency-Key

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-01 |
| Requirement_IDs | FR-DEV-001;NFR-REL-004 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `AO-A` online, bơm đang tắt.

**Test_Data**

- Hai yêu cầu `{"on": true}` cùng `Idempotency-Key`, gửi cách nhau dưới 100 ms.

**Test_Steps**

1. Gửi hai yêu cầu.
2. Đếm lệnh `RELAY`.

**Expected_Result**

- Đúng 1 lệnh `RELAY`.
- Hai phản hồi cùng mã HTTP.

**Bằng chứng:** Phản hồi HTTP, nhật ký MQTT.

**Dọn dẹp:** Tắt bơm.

<a id="tc-dev-0106"></a>

#### TC-DEV-01.06 · Bật bơm khi thiết bị offline

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-DEV-01 |
| Requirement_IDs | FR-DEV-001 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `GL-NODE` đã dừng, `AO-A` ở trạng thái Offline. Bơm đang tắt.

**Test_Data**

- `{"on": true}`.

**Test_Steps**

1. Gửi lệnh bật bơm.
2. 5 phút sau, bật lại `GL-NODE`.

**Expected_Result**

- Bước 1 bị từ chối ngay bằng mã lỗi 4xx hoặc 5xx ghi trong `openapi.yaml`, không phải `202` và không phải `504`. Không có lệnh `RELAY` nào được gửi vào MQTT.
- Bước 2: `GL-NODE` không nhận lệnh `RELAY` cũ. Bơm không tự bật sau 5 phút.

**Bằng chứng:** Phản hồi HTTP, nhật ký MQTT.

**Dọn dẹp:** Không cần.

**Ghi chú:** [V-15](../TEST-PLAN.md#v-15) đã chốt. Mã cụ thể lấy theo hợp đồng OOP-41 cập nhật. Lệnh cũ tới muộn là nguy hiểm, nên phiên MQTT không được giữ lệnh `RELAY` hết hạn.

<a id="tc-dev-0107"></a>

#### TC-DEV-01.07 · Từ chối rơ-le và thân yêu cầu sai

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-01 |
| Requirement_IDs | FR-DEV-001;FR-FEED-002 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` online. Mở theo dõi MQTT.

**Test_Data**

- A: `relays/FEEDER` với `{"on": true}`. B: `relays/LAMP`. C: `{"on": "co"}`. D: `{}`.

**Test_Steps**

1. Gửi từng biến thể.

**Expected_Result**

- Cả bốn trả `422`.
- 0 lệnh `RELAY`, 0 lệnh `FEEDER`.

**Bằng chứng:** Phản hồi HTTP, nhật ký MQTT.

**Dọn dẹp:** Không cần.

**Ghi chú:** A chứng minh không có đường bật máy cho ăn liên tục ([openapi:444](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L444)).

<a id="tc-dev-0108"></a>

#### TC-DEV-01.08 · Quyền điều khiển rơ-le

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-01 |
| Requirement_IDs | FR-DEV-001;FR-AUTH-001;NFR-SEC-002 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `AO-A` online, bơm tắt.

**Test_Data**

- A: không có JWT. B: `TK-B`. C: `TK-ADMIN`. D: `TK-MNT`.

**Test_Steps**

1. Gửi `POST /ponds/{AO-A}/relays/PUMP` `{"on": true}` với từng biến thể.

**Expected_Result**

- A trả `401`. B, C, D trả `403`.
- 0 lệnh MQTT.

**Bằng chứng:** Phản hồi HTTP, nhật ký MQTT.

**Dọn dẹp:** Không cần.

<a id="tc-dev-0109"></a>

#### TC-DEV-01.09 · Rơ-le thật đóng cắt đúng với tải giả

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-01 |
| Requirement_IDs | FR-DEV-001;HW-005 | Acceptance Criteria | FR-DEV-001: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Phân vùng tương đương |

> **Cảnh báo an toàn.** Dùng tải giả 5 V, không nối bơm hoặc máy cho ăn thật. Bước 3 chỉ rút adapter 1. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật đã qua các ca giả lập. `TAI-GIA` nối vào ba đầu ra. Cả hai adapter đã cắm, có người đứng cạnh adapter 2.

**Test_Data**

- Bơm và sục khí, mỗi thiết bị bật tắt 10 lần, cách nhau 5 giây.

**Test_Steps**

1. Bật và tắt bơm 10 lần từ web. Lặp với sục khí.
2. Mỗi lần ghi đèn tải giả và trạng thái trên web.
3. Rút nguồn bo khi bơm đang bật, cấp lại nguồn.

**Expected_Result**

- 40/40 lần đèn và web khớp nhau.
- Đèn của máy cho ăn không sáng lần nào.
- Bước 3: lúc khởi động lại, cả ba rơ-le ở trạng thái ngắt, đèn không chớp.

**Bằng chứng:** Video đèn và màn hình, bảng 40 dòng.

**Dọn dẹp:** [TT-13](README.md#tt-13).

<a id="tc-dev-02"></a>

### TC-DEV-02: Lịch hẹn giờ bơm và sục khí

Yêu cầu: `FR-DEV-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-dev-0201"></a>

#### TC-DEV-02.01 · Lưu lịch và đồng bộ xuống bo

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-02 |
| Requirement_IDs | FR-DEV-001 | Acceptance Criteria | FR-DEV-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` online. Mở theo dõi MQTT và hàng đợi thử ([TT-08](README.md#tt-08)).

**Test_Data**

- `AERATOR`: `[{"startTime":"06:00","durationSeconds":1800,"daysOfWeek":[1,3,5]},{"startTime":"22:00","durationSeconds":3600,"daysOfWeek":[7]}]`.

**Test_Steps**

1. Gửi `PUT /api/v1/ponds/{AO-A}/relay-schedules/AERATOR`.
2. Gửi `GET` cùng đường dẫn.
3. Xem sự kiện và lệnh MQTT.

**Expected_Result**

- Bước 1 trả `202`. Bước 2 trả đúng 2 lịch đã gửi.
- 1 sự kiện `RelayScheduleChanged`, 1 lệnh `SET_RELAY_SCHEDULE` với `relay` = `AERATOR`, đủ 2 lịch, giữ nguyên giờ.
- `GL-NODE` trả ACK cùng `commandId`.

**Bằng chứng:** Phản hồi HTTP, sự kiện, lệnh MQTT.

**Dọn dẹp:** Gửi `PUT` với danh sách rỗng.

<a id="tc-dev-0202"></a>

#### TC-DEV-02.02 · Xóa lịch bằng danh sách rỗng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-02 |
| Requirement_IDs | FR-DEV-001 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `AO-A` đang có `LICH-01`, bo đã nhận.

**Test_Data**

- `{"schedules": []}`.

**Test_Steps**

1. Gửi `PUT .../relay-schedules/AERATOR`.
2. Chờ qua giờ của `LICH-01` thêm 1 phút.

**Expected_Result**

- Trả `202`. 1 lệnh `SET_RELAY_SCHEDULE` với `schedules` rỗng.
- `GL-NODE` không bật sục khí.

**Bằng chứng:** Lệnh MQTT, nhật ký `GL-NODE`.

**Dọn dẹp:** Không cần.

<a id="tc-dev-0203"></a>

#### TC-DEV-02.03 · Từ chối lịch sai định dạng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-02 |
| Requirement_IDs | FR-DEV-001 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên;Phân vùng tương đương |

**Preconditions**

- `AO-A` đang có 1 lịch hợp lệ.

**Test_Data**

- `startTime`: `24:00`, `7:00`, `12:60`. `durationSeconds`: 0, −5. `daysOfWeek`: `[]`, `[0]`, `[8]`, `[1,1]`. Rơ-le `FEEDER`.

**Test_Steps**

1. Gửi `PUT .../relay-schedules/AERATOR` với từng giá trị (giá trị cuối dùng `/FEEDER`).
2. Đọc lại lịch.

**Expected_Result**

- Mọi biến thể trả `422`, lịch cũ còn nguyên, 0 lệnh MQTT.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Xóa lịch.

<a id="tc-dev-0204"></a>

#### TC-DEV-02.04 · Lịch chồng nhau, qua nửa đêm và quá dài

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-DEV-02 |
| Requirement_IDs | FR-DEV-001 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên;Đoán lỗi |

**Preconditions**

- `GL-NODE` online, `PUMP` của `AO-A` chưa có lịch.

**Test_Data**

- A: 06:00 chạy 3600 giây và 06:30 chạy 3600 giây. B: 23:30 chạy 7200 giây. C: chạy 86400 giây. D: chạy 86401 giây.

**Test_Steps**

1. Gửi `PUT .../relay-schedules/PUMP` với từng biến thể.
2. Sau mỗi biến thể, đọc lại lịch đã lưu.

**Expected_Result**

- A và D trả `422`, lịch đã lưu không đổi.
- B và C trả `202`, `GL-NODE` nhận đúng lịch. Với B, bơm chạy liên tục qua 00:00 tới 01:30.

**Bằng chứng:** Phản hồi HTTP, nhật ký `GL-NODE`.

**Dọn dẹp:** Xóa lịch.

**Ghi chú:** [V-44](../TEST-PLAN.md#v-44) đã chốt ngày 02/01/2027: lịch chồng nhau trả `422`; nhận lịch qua nửa đêm và lịch dài tối đa 86.400 giây.

<a id="tc-dev-0205"></a>

#### TC-DEV-02.05 · Đặt lịch cho ao chưa gắn bo

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-02 |
| Requirement_IDs | FR-DEV-001 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-C` không gắn bo.

**Test_Data**

- `LICH-01`.

**Test_Steps**

1. Gửi `PUT /api/v1/ponds/{AO-C}/relay-schedules/AERATOR`.

**Expected_Result**

- Trả `409`. 0 sự kiện `RelayScheduleChanged`.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Không cần.

<a id="tc-dev-0206"></a>

#### TC-DEV-02.06 · Quyền xem và sửa lịch

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-02 |
| Requirement_IDs | FR-DEV-001;FR-AUTH-001;NFR-SEC-002 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `AO-A` đang có 1 lịch.

**Test_Data**

- A: không có JWT. B: `TK-B`. C: `TK-ADMIN`.

**Test_Steps**

1. Gửi `GET` và `PUT .../ponds/{AO-A}/relay-schedules/PUMP` với từng biến thể.

**Expected_Result**

- A trả `401`. B, C trả `403`. Lịch không đổi.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Xóa lịch.

<a id="tc-dev-0207"></a>

#### TC-DEV-02.07 · Lịch sục khí vẫn chạy khi tắt WiFi, bo thật

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-02 |
| Requirement_IDs | FR-DEV-001;FR-DEV-002 | Acceptance Criteria | FR-DEV-001: AC2 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Chuyển trạng thái |

> **Cảnh báo an toàn.** Dùng tải giả. Nếu bể có cá thì sục khí thật phải chạy bằng nguồn riêng. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật online, đã ACK `LICH-01`. `TAI-GIA` nối vào đầu ra sục khí.

**Test_Data**

- `LICH-01`: bật sau 3 phút, chạy 120 giây.

**Test_Steps**

1. Tắt điểm phát WiFi của bo ([TT-24](README.md#tt-24)) ngay sau ACK.
2. Quay đèn tải giả cùng một đồng hồ chuẩn trong 7 phút.
3. Bật lại WiFi, chờ bo online.

**Expected_Result**

- Đèn sáng đúng giờ hẹn, sai không quá 5 giây, và tắt sau 120 giây, sai không quá 2 giây.
- Bo không online trong suốt bước 2.
- Sau bước 3, web có bản ghi sục khí đã chạy trong lúc mất mạng.

**Bằng chứng:** Video, nhật ký MQTT chứng minh mất kết nối.

**Dọn dẹp:** [TT-13](README.md#tt-13). Xóa lịch.

**Ghi chú:** Sai số 5 giây và 2 giây do bộ test đặt, SRS chỉ nói "đúng lịch".

<a id="tc-dev-0208"></a>

#### TC-DEV-02.08 · Bo khởi động lại lúc mất mạng vẫn giữ lịch

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-DEV-02 |
| Requirement_IDs | FR-DEV-001;HW-007 | Acceptance Criteria | FR-DEV-001: AC2 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Dùng tải giả. Chỉ rút adapter 1. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật đã nhận và ACK `LICH-01`. `TAI-GIA` nối vào đầu ra sục khí. Điểm phát WiFi của bo đã tắt ([TT-24](README.md#tt-24)).

**Test_Data**

- `LICH-01` với giờ bật sau 5 phút.

**Test_Steps**

1. Rút adapter 1 trong 10 giây rồi cắm lại.
2. Theo dõi đèn tải giả tới sau giờ hẹn 3 phút.

**Expected_Result**

- Lịch còn trong bộ nhớ bo (nhật ký UART in ra lịch).
- Nhật ký UART cho biết bo còn giữ giờ hay đã mất giờ.
- Còn giờ: đèn sáng đúng giờ hẹn.
- Mất giờ: đèn không đổi lúc tới giờ hẹn, rơ-le giữ trạng thái cuối, nhật ký UART có dòng báo lỗi mất giờ.

**Bằng chứng:** Video, nhật ký UART.

**Dọn dẹp:** [TT-13](README.md#tt-13).

**Ghi chú:** [V-44](../TEST-PLAN.md#v-44) đã chốt ngày 02/01/2027: bo mất giờ thì không chạy lịch, giữ trạng thái rơ-le cuối và ghi lỗi. SRS chỉ nói mất giờ RTC thì khóa cho ăn ([SRS:1077](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1077)), không nói về bơm và sục khí.

<a id="tc-dev-0209"></a>

#### TC-DEV-02.09 · Đổi lịch khi bo offline

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-02 |
| Requirement_IDs | FR-DEV-001 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `GL-NODE` đang dừng. Bo giữ lịch cũ 06:00.

**Test_Data**

- Lịch mới 07:00.

**Test_Steps**

1. Gửi `PUT` lịch mới.
2. Bật lại `GL-NODE`.
3. Đọc lịch `GL-NODE` đang giữ.

**Expected_Result**

- Bước 1 trả `202`.
- Sau khi nối lại, `GL-NODE` nhận 1 lệnh `SET_RELAY_SCHEDULE` với lịch 07:00, không còn lịch 06:00.

**Bằng chứng:** Phản hồi HTTP, nhật ký MQTT.

**Dọn dẹp:** Xóa lịch.

<a id="tc-dev-10"></a>

### TC-DEV-10: Lệnh xả N xung và hẹn giờ cho ăn qua cổng an toàn

Yêu cầu: `FR-DEV-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-dev-1001"></a>

#### TC-DEV-10.01 · Nút Xả N xung bị chặn khi pH ngoài ngưỡng, web nêu lý do

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-10 |
| Requirement_IDs | FR-DEV-001;FR-FEED-002;UI-007 | Acceptance Criteria | FR-DEV-001: AC3 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL;USABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Đã dựng `TS-ALLOW` cho `AO-A` ([TT-04](README.md#tt-04)), sau đó đổi pH sang 9,0. Mở [TT-08](README.md#tt-08).

**Test_Data**

- Xả 1 xung.

**Test_Steps**

1. Trên web bấm "Xả N xung", nhập 1, xác nhận.
2. Theo dõi 60 giây.

**Expected_Result**

- API trả `409` với `minterm` và lý do liên quan pH.
- Web hiện câu có pH 9,0 và ngưỡng 8,5.
- 0 lệnh `FEEDER`, 0 xung trong nhật ký `GL-NODE`. Lượng đã dùng không đổi.

**Bằng chứng:** Ảnh web, phản hồi HTTP, nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-dev-1002"></a>

#### TC-DEV-10.02 · Nút Xả N xung bị chặn khi hết hạn mức ngày

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-10 |
| Requirement_IDs | FR-DEV-001;FR-FEED-002;UI-007 | Acceptance Criteria | FR-DEV-001: AC3 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL;USABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `TS-ALLOW`, sau đó đặt lượng đã dùng bằng 100 g trên hạn mức 100 g ([TT-06](README.md#tt-06)).

**Test_Data**

- Xả 1 xung.

**Test_Steps**

1. Bấm "Xả N xung" trên web.
2. Theo dõi 60 giây.

**Expected_Result**

- API trả `409`, lý do là hết hạn mức. Web hiện 100/100 g.
- 0 lệnh `FEEDER`.

**Bằng chứng:** Ảnh web, phản hồi HTTP, nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-dev-1003"></a>

#### TC-DEV-10.03 · Hẹn giờ cho ăn bị chặn và ghi lý do

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-10 |
| Requirement_IDs | FR-DEV-001;FR-FEED-002 | Acceptance Criteria | FR-DEV-001: AC3 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `TS-ALLOW`. Hồ sơ có `feederTimers` sau 3 phút, 1 xung.

**Test_Data**

- A: pH 9,0 tại giờ hẹn. B: đã dùng đủ hạn mức tại giờ hẹn.

**Test_Steps**

1. Chờ qua giờ hẹn 1 phút.
2. Đọc `feeding_vision_schema.feeding_sessions` mới nhất.

**Expected_Result**

- Cả hai: 0 lệnh `FEEDER`.
- 1 phiên `trigger_source` = `TIMER`, `end_reason` = `BLOCKED_SAFETY`, `truth_table_minterm` khác 31, `pulses_dispensed` = 0.

**Bằng chứng:** Nhật ký MQTT, kết quả truy vấn.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-dev-1004"></a>

#### TC-DEV-10.04 · Biên số xung của lệnh tay

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-10 |
| Requirement_IDs | FR-DEV-001;FR-FEED-002 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | CONTRACT;SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Dựng lại `TS-ALLOW` trước mỗi biến thể hợp lệ. Hạn mức 100 g, đủ cho 20 xung.

**Test_Data**

- `pulses`: −1, 0, 1, 20, 21, 1.5, `"5"`, thiếu trường.

**Test_Steps**

1. Gửi `POST /ponds/{AO-A}/feeding/manual-pulses` ([TT-07](README.md#tt-07)) với từng giá trị.
2. Đếm xung yêu cầu.

**Expected_Result**

- 1 và 20: trả `202`, tổng `count` của các lệnh `FEEDER` lần lượt là 1 và 20.
- Các giá trị còn lại: trả `422`, 0 lệnh.

**Bằng chứng:** Phản hồi HTTP, nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Giới hạn 1–20 ở [openapi:622](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L622). Trần khi hết hạn mức giữa chừng ở [V-16](../TEST-PLAN.md#v-16).

<a id="tc-dev-1005"></a>

#### TC-DEV-10.05 · Bấm đúp hoặc gửi lại lệnh xả tay

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-10 |
| Requirement_IDs | FR-DEV-001;NFR-REL-004 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `TS-ALLOW`.

**Test_Data**

- 3 yêu cầu `{"pulses":2}` cùng `Idempotency-Key`: hai yêu cầu gửi cùng lúc, một yêu cầu gửi sau 5 giây.

**Test_Steps**

1. Gửi ba yêu cầu.
2. Đếm lệnh, xung, phiên và lượng đã dùng.

**Expected_Result**

- Tổng xung thật = 2. 1 phiên `MANUAL`.
- Lượng đã dùng tăng đúng bằng 2 xung.

**Bằng chứng:** Phản hồi HTTP, nhật ký `GL-NODE`, kết quả truy vấn.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-dev-1006"></a>

#### TC-DEV-10.06 · Bo từ chối dù cloud đã cho phép

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-10 |
| Requirement_IDs | FR-DEV-001;FR-DEV-004 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `TS-ALLOW`, lượng đã dùng 0 g. `GL-NODE` đặt chế độ trả `REJECTED_LOCAL`, `localMinterm` = 23.

**Test_Data**

- Xả 1 xung.

**Test_Steps**

1. Gửi lệnh xả tay.
2. Đọc lượng đã dùng và thông báo trên web.

**Expected_Result**

- API trả `202`, sau đó web hiện lý do từ bo (pH không đạt, vì 23 = 31 − 8).
- Lượng đã dùng vẫn 0 g. 0 xung.

**Bằng chứng:** Phản hồi HTTP, ảnh web, kết quả truy vấn.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Thời gian nghỉ có tính khi bị từ chối không: [V-09](../TEST-PLAN.md#v-09).

<a id="tc-dev-1007"></a>

#### TC-DEV-10.07 · Giao diện không có công tắc bật liên tục máy cho ăn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-10 |
| Requirement_IDs | FR-DEV-001;UI-007 | Acceptance Criteria | FR-DEV-001: Quy tắc |
| Test_Level | SYSTEM | Test_Type | USABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Web mở bảng điều khiển thiết bị của `AO-A`.

**Test_Data**

- Khu vực máy cho ăn.

**Test_Steps**

1. Tìm mọi nút, công tắc của máy cho ăn trên máy tính và điện thoại.

**Expected_Result**

- Có nút xả theo số xung và biểu mẫu hẹn giờ.
- Không có công tắc bật, tắt liên tục cho máy cho ăn.

**Bằng chứng:** Ảnh hai kích thước màn hình.

**Dọn dẹp:** Không cần.

<a id="tc-dev-03"></a>

### TC-DEV-03: Mất WiFi 30 phút rồi đồng bộ bù

Yêu cầu: `FR-DEV-002`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-dev-0301"></a>

#### TC-DEV-03.01 · Bo thật mất WiFi 30 phút, không mất bản ghi

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-03 |
| Requirement_IDs | FR-DEV-002;NFR-REL-002;HW-007 | Acceptance Criteria | FR-DEV-002: AC1 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Chuyển trạng thái |

> **Cảnh báo an toàn.** Chỉ dùng adapter 1, không nối tải. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật chạy bằng adapter 1, adapter 2 đã rút. Chu kỳ mẫu 5 giây. Nhật ký UART ghi mọi `seq`.

**Test_Data**

- 30 phút: khoảng 360 mẫu.

**Test_Steps**

1. Tắt điểm phát WiFi ([TT-24](README.md#tt-24)), ghi giờ và `seq` đầu tiên không gửi được.
2. Sau 30 phút bật lại, chờ tới khi đồng bộ xong.
3. Lấy danh sách `seq` từ nhật ký UART và từ `telemetry_logs`.
4. Mở biểu đồ 1 giờ.

**Expected_Result**

- Hai danh sách `seq` bằng nhau: 0 thiếu, 0 thừa.
- Không có cặp `(recorded_at, channel_code)` nào trùng.
- `recorded_at` là giờ đo thật, không phải giờ đồng bộ. Các dòng này có `is_offline_synced` = `true`.
- Biểu đồ liền mạch, không có khoảng trống 30 phút.

**Bằng chứng:** Nhật ký UART, kết quả truy vấn, ảnh biểu đồ.

**Dọn dẹp:** Không cần.

<a id="tc-dev-0302"></a>

#### TC-DEV-03.02 · Nhận lô gửi bù và ghi đúng thời gian gốc

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-03 |
| Requirement_IDs | FR-DEV-002 | Acceptance Criteria | FR-DEV-002: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` đã gắn bo.

**Test_Data**

- 1 lô `MqttOfflineBatch`: `batchId` = `lo-01`, `overflowed` = `false`, 100 bản ghi 4 kênh, `recordedAt` cách nhau 5 giây trong giờ trước.

**Test_Steps**

1. Publish lô vào `aquacare/nodes/A1B2C3D4E5F6/offline-sync` ([TT-18](README.md#tt-18), đổi topic).
2. Đếm dòng trong `telemetry_logs`.
3. Gọi API lịch sử cho khoảng đó.

**Expected_Result**

- 400 dòng, `recorded_at` bằng dữ liệu gửi, `is_offline_synced` = `true`.
- API trả 100 điểm mỗi kênh, thứ tự tăng dần.

**Bằng chứng:** Kết quả truy vấn, phản hồi HTTP.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-dev-0303"></a>

#### TC-DEV-03.03 · Lô bị gửi lặp không tạo bản ghi trùng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-03 |
| Requirement_IDs | FR-DEV-002;NFR-REL-004 | Acceptance Criteria | FR-DEV-002: AC1 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `AO-A` đã gắn bo. Đã gửi 1 lô `lo-01` gồm 100 bản ghi 4 kênh, CSDL có 400 dòng của lô này.

**Test_Data**

- A: gửi lại nguyên `lo-01`. B: gửi `lo-02` chứa 50 bản ghi cuối của `lo-01` và 50 bản ghi mới.

**Test_Steps**

1. Gửi A, đếm dòng. Gửi B, đếm dòng.

**Expected_Result**

- Sau A: vẫn 400 dòng.
- Sau B: 600 dòng (thêm 50 × 4).

**Bằng chứng:** Kết quả đếm.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** Khóa khử trùng trong SRS là `(device_mac, recorded_at, sequence_id)`, `batchId` chỉ dùng để xác nhận lô ([V-43](../TEST-PLAN.md#v-43)). Biến thể B kiểm việc khử trùng theo từng bản ghi khi `batchId` khác nhau.

<a id="tc-dev-0304"></a>

#### TC-DEV-03.04 · Bo chỉ giải phóng Flash sau khi cloud xác nhận

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-DEV-03 |
| Requirement_IDs | FR-DEV-002 | Acceptance Criteria | FR-DEV-002: AC1 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `GL-NODE` có 3 lô tồn, chỉ xóa lô khi nhận `OFFLINE_SYNC_ACK` đúng `batchId`.

**Test_Data**

- Dừng PostgreSQL ngay trước khi gửi lô 2, bật lại sau 60 giây.

**Test_Steps**

1. Bắt đầu đồng bộ.
2. Theo dõi `GL-NODE` còn giữ lô nào.
3. Bật lại PostgreSQL, chờ đồng bộ xong.

**Expected_Result**

- Khi CSDL chết, không có `OFFLINE_SYNC_ACK` cho lô 2 và lô 3, `GL-NODE` không xóa hai lô này.
- Sau khi CSDL sống lại, đủ dữ liệu cả 3 lô, 0 trùng.
- Mỗi lô có `OFFLINE_SYNC_ACK` đúng `batchId`, `status` = `CONFIRMED`, trên topic `commands` của `MAC-A`. `GL-NODE` chỉ xóa lô sau bản tin này.

**Bằng chứng:** Nhật ký MQTT, nhật ký `GL-NODE`, kết quả đếm.

**Dọn dẹp:** [TT-19](README.md#tt-19) phần khôi phục, [TT-26](README.md#tt-26).

**Ghi chú:** [V-43](../TEST-PLAN.md#v-43) đã chốt ngày 02/01/2027: bo biết lô đã lưu nhờ `OFFLINE_SYNC_ACK` theo `batchId`, có trong asyncapi từ bản 0.2.2. Yêu cầu ở [SRS:1001](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1001).

<a id="tc-dev-0305"></a>

#### TC-DEV-03.05 · Số đo hiện tại không bị nghẽn khi đang gửi bù

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-03 |
| Requirement_IDs | FR-DEV-002 | Acceptance Criteria | FR-DEV-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | PERFORMANCE |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `GL-NODE` có 360 bản ghi tồn, vừa nối lại mạng. WebSocket `AO-A` đang mở.

**Test_Data**

- Gửi bù cùng lúc với telemetry 5 giây một mẫu.

**Test_Steps**

1. Đo độ trễ từng mẫu hiện tại tới WebSocket trong lúc gửi bù.

**Expected_Result**

- Không mẫu hiện tại nào bị bỏ.
- Độ trễ mỗi mẫu dưới 1000 ms.
- Bản ghi bù không xuất hiện trên WebSocket như số đo mới nhất.

**Bằng chứng:** Bảng độ trễ, nhật ký `wscat`.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-dev-0306"></a>

#### TC-DEV-03.06 · Bộ đệm đầy thì bỏ bản ghi cũ nhất và gắn cờ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-03 |
| Requirement_IDs | FR-DEV-002;NFR-REL-002;HW-007 | Acceptance Criteria | FR-DEV-002: Quy tắc |
| Test_Level | UNIT | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Bộ đệm vòng của firmware biên dịch chạy trên máy tính, sức chứa đặt 10 bản ghi.

**Test_Data**

- Ghi 9, 10, 11, 25 bản ghi.

**Test_Steps**

1. Ghi, rồi đọc ra lô.

**Expected_Result**

- 9 và 10: đủ bản ghi, `overflowed` = `false`.
- 11: còn bản ghi 2 đến 11, `overflowed` = `true`. 25: còn 16 đến 25, `overflowed` = `true`.
- Thứ tự đọc ra là cũ trước mới sau.

**Bằng chứng:** Báo cáo test.

**Dọn dẹp:** Không cần.

<a id="tc-dev-0307"></a>

#### TC-DEV-03.07 · Mất điện khi đang ghi bộ đệm

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-03 |
| Requirement_IDs | FR-DEV-002;HW-007 | Acceptance Criteria | FR-DEV-002: AC1 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Chỉ rút adapter 1, không nối tải. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật, WiFi đã tắt, đã lưu ít nhất 60 bản ghi. Chỉ dùng adapter 1.

**Test_Data**

- 5 lần rút adapter 1 vào lúc ngẫu nhiên, mỗi lần 5 giây.

**Test_Steps**

1. Rút và cắm lại 5 lần, cách nhau 60 giây.
2. Bật WiFi, chờ đồng bộ xong.
3. So `seq` trong nhật ký UART với CSDL.

**Expected_Result**

- Mọi bản ghi có dòng "đã ghi Flash" trong nhật ký UART đều có trong CSDL.
- Không có bản ghi nào sai giá trị (ngoài dải vật lý hoặc khác nhật ký).
- Bo khởi động lại được cả 5 lần.

**Bằng chứng:** Nhật ký UART, kết quả so.

**Dọn dẹp:** Không cần.

<a id="tc-dev-0308"></a>

#### TC-DEV-03.08 · Rớt mạng lại khi đang đồng bộ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-03 |
| Requirement_IDs | FR-DEV-002 | Acceptance Criteria | FR-DEV-002: AC1 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `GL-NODE` có 10 lô tồn.

**Test_Data**

- Cắt mạng `GL-NODE` sau lô thứ 4, nối lại sau 30 giây.

**Test_Steps**

1. Bắt đầu đồng bộ, cắt và nối lại.
2. Đếm bản ghi khi xong.

**Expected_Result**

- Đủ 10 lô, 0 thiếu, 0 trùng.

**Bằng chứng:** Nhật ký `GL-NODE`, kết quả đếm.

**Dọn dẹp:** [TT-26](README.md#tt-26).

<a id="tc-dev-0309"></a>

#### TC-DEV-03.09 · Kênh đã tắt không được lưu đệm

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-03 |
| Requirement_IDs | FR-DEV-002;FR-POND-003 | Acceptance Criteria | FR-DEV-002: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Kênh `TDS` của `AO-A` đã tắt và ACK. `GL-NODE` mô phỏng bộ đệm theo mặt nạ.

**Test_Data**

- Mất mạng 5 phút, 60 mẫu.

**Test_Steps**

1. Cắt mạng 5 phút, nối lại.
2. Đếm dòng theo kênh.

**Expected_Result**

- `PH`, `TEMP`, `LEVEL`: mỗi kênh 60 dòng mới. `TDS`: 0 dòng.

**Bằng chứng:** Kết quả đếm.

**Dọn dẹp:** Bật lại `TDS`.

<a id="tc-dev-04"></a>

### TC-DEV-04: Phát hiện mất tín hiệu heartbeat

Yêu cầu: `FR-DEV-002`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-dev-0401"></a>

#### TC-DEV-04.01 · Ngừng heartbeat thì báo Offline sau 90 giây

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-DEV-04 |
| Requirement_IDs | FR-DEV-002;NFR-REL-003 | Acceptance Criteria | FR-DEV-002: AC2 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- `AO-A` online, heartbeat mỗi 15 giây. Hàng đợi thử đã gắn.

**Test_Data**

- Dừng bộ giả lập ngay sau một heartbeat, ghi giờ `H`.

**Test_Steps**

1. Dừng bộ giả lập.
2. Đọc trạng thái tại `H + 85` giây.
3. Ghi giờ sự kiện `DeviceOffline`.

**Expected_Result**

- Tại `H + 85` giây: vẫn Online.
- Đúng 1 sự kiện `DeviceOffline`, `lastHeartbeatAt` = `H` (sai không quá 1 giây).
- `is_online` trong `device_runtime_states` = `false`.
- Giờ phát trong khoảng `H + 90` đến `H + 95` giây. Ghi số đo được.

**Bằng chứng:** Sự kiện có giờ, kết quả truy vấn.

**Dọn dẹp:** Chạy lại bộ giả lập.

**Ghi chú:** [V-14](../TEST-PLAN.md#v-14) đã chốt: mốc 90 giây giữ như SRS, chấp nhận báo chậm tối đa 5 giây do chu kỳ quét.

<a id="tc-dev-0402"></a>

#### TC-DEV-04.02 · Rút nguồn bo thật

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-DEV-04 |
| Requirement_IDs | FR-DEV-002;NFR-REL-003;FR-MON-002 | Acceptance Criteria | FR-DEV-002: AC2 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Chuyển trạng thái |

> **Cảnh báo an toàn.** Chỉ rút adapter 1, không nối tải. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật online, web mở `AO-A`. Chỉ dùng adapter 1.

**Test_Data**

- 3 lần rút nguồn.

**Test_Steps**

1. Rút adapter 1, bấm giờ tới khi web ghi `Offline`.
2. Cắm lại, chờ `Online`. Lặp 3 lần.

**Expected_Result**

- Web chuyển `Offline` cả 3 lần và có cảnh báo mất kết nối.
- Ghi thời gian từng lần. Đạt khi cả 3 lần không quá 95 giây kể từ lúc rút nguồn.

**Bằng chứng:** Video có đồng hồ, bảng 3 dòng.

**Dọn dẹp:** Cắm lại adapter 1.

**Ghi chú:** Mức 95 giây theo [V-14](../TEST-PLAN.md#v-14). Bản đo đủ 10 lần nằm ở `TC-NFR-11`.

<a id="tc-dev-0403"></a>

#### TC-DEV-04.03 · Heartbeat chập chờn không báo Offline nhầm

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-04 |
| Requirement_IDs | FR-DEV-002 | Acceptance Criteria | FR-DEV-002: AC2 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Đồng hồ giả. Ngưỡng 90 giây.

**Test_Data**

- Khoảng cách giữa hai heartbeat: 30, 60, 89 giây.

**Test_Steps**

1. Gửi heartbeat theo từng khoảng cách, 5 lần mỗi khoảng.

**Expected_Result**

- 0 sự kiện `DeviceOffline` ở cả ba khoảng.

**Bằng chứng:** Báo cáo test.

**Dọn dẹp:** Testcontainers tự xóa.

<a id="tc-dev-0404"></a>

#### TC-DEV-04.04 · Bo có lại tín hiệu thì về Online

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-04 |
| Requirement_IDs | FR-DEV-002 | Acceptance Criteria | FR-DEV-002: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `AO-A` đang Offline.

**Test_Data**

- 1 heartbeat hợp lệ.

**Test_Steps**

1. Chạy lại bộ giả lập.
2. Đọc trạng thái, dừng lại sau 60 giây, chờ Offline lần nữa.

**Expected_Result**

- `is_online` = `true` trong 5 giây sau heartbeat.
- Lần ngắt thứ hai sinh thêm đúng 1 `DeviceOffline`.

**Bằng chứng:** Kết quả truy vấn, sự kiện.

**Dọn dẹp:** Chạy lại bộ giả lập.

<a id="tc-dev-0405"></a>

#### TC-DEV-04.05 · Service khởi động lại không làm mất trạng thái theo dõi

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-04 |
| Requirement_IDs | FR-DEV-002 | Acceptance Criteria | FR-DEV-002: AC2 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 2 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `AO-A` online, `AO-B` online.

**Test_Data**

- Dừng bộ giả lập `AO-A`, 20 giây sau khởi động lại `svc-iot-device`.

**Test_Steps**

1. Thực hiện, chờ 150 giây.

**Expected_Result**

- Có đúng 1 `DeviceOffline` cho `AO-A`, 0 cho `AO-B`.

**Bằng chứng:** Sự kiện có giờ.

**Dọn dẹp:** Chạy lại bộ giả lập.

<a id="tc-dev-0406"></a>

#### TC-DEV-04.06 · Bo thiếu heartbeat nhưng vẫn gửi số đo

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-DEV-04 |
| Requirement_IDs | FR-DEV-002 | Acceptance Criteria | FR-DEV-002: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P3 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ đồng bộ | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `AO-A` online, bộ giả lập đang gửi cả heartbeat và telemetry.

**Test_Data**

- Tắt heartbeat, giữ telemetry mỗi 5 giây trong 120 giây.

**Test_Steps**

1. Chạy bộ giả lập ở chế độ này.

**Expected_Result**

- Trạng thái chuyển Offline trong khoảng 90 đến 95 giây kể từ heartbeat cuối, dù số đo vẫn tới.
- Đúng 1 sự kiện `DeviceOffline`.

**Bằng chứng:** Sự kiện, ảnh web.

**Dọn dẹp:** Trả bộ giả lập về chế độ thường.

**Ghi chú:** [V-14](../TEST-PLAN.md#v-14) đã chốt: trạng thái chỉ dựa vào heartbeat.

<a id="tc-dev-05"></a>

### TC-DEV-05: Cập nhật firmware hợp lệ

Yêu cầu: `FR-DEV-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-dev-0501"></a>

#### TC-DEV-05.01 · Admin phát hành firmware

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-05 |
| Requirement_IDs | FR-DEV-003;NFR-SEC-004 | Acceptance Criteria | FR-DEV-003: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `TK-ADMIN` có token `step_up` mục đích `OTA_RELEASE`.

**Test_Data**

- `FW-MOI`, `versionTag` = `v1.1.0`, `targetMcu` = `ESP32`, `releaseNotes` = `Ban thu`.

**Test_Steps**

1. Gửi `POST /api/v1/devices/firmware-releases` dạng multipart kèm `X-Step-Up-Token`.
2. Tính `sha256sum FW-MOI`.
3. Gửi `GET /api/v1/devices/firmware-releases` bằng JWT `TK-A`.
4. Tìm dòng `OTA_RELEASED` trong `identity_schema.audit_logs`.

**Expected_Result**

- Bước 1 trả `201`, `sha256` bằng kết quả bước 2.
- Bước 3 có bản `v1.1.0`.
- Bước 4: 1 dòng mới của `TK-ADMIN`.

**Bằng chứng:** Phản hồi HTTP, mã băm, kết quả truy vấn.

**Dọn dẹp:** Xóa bản phát hành trong CSDL thử.

<a id="tc-dev-0502"></a>

#### TC-DEV-05.02 · Từ chối phát hành sai quyền hoặc sai dữ liệu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-05 |
| Requirement_IDs | FR-DEV-003;NFR-SEC-002 | Acceptance Criteria | FR-DEV-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Đã có bản `v1.1.0`.

**Test_Data**

- A: không có JWT. B: `TK-A`. C: `TK-ADMIN` thiếu `X-Step-Up-Token`. D: token `step_up` mục đích `EMERGENCY_FEED`. E: trùng `v1.1.0`. F: `versionTag` = `ban-moi`. G: tệp rỗng. H: thiếu `releaseNotes`.

**Test_Steps**

1. Gửi `POST /devices/firmware-releases` với từng biến thể.
2. Đếm dòng `iot_device_schema.firmware_releases`.

**Expected_Result**

- A `401`. B `403`. C và D không được `201` (`401`, `403` hoặc `422`). E `409`. F, G, H `422`.
- Số dòng không tăng.

**Bằng chứng:** Phản hồi HTTP, kết quả đếm.

**Dọn dẹp:** Không cần.

**Ghi chú:** Mã cho C và D chưa có trong hợp đồng ([V-20](../TEST-PLAN.md#v-20)).

<a id="tc-dev-0503"></a>

#### TC-DEV-05.03 · Người nuôi cập nhật bo thật từ web

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-05 |
| Requirement_IDs | FR-DEV-003;UI-007;COM-006;SYS-INT-002 | Acceptance Criteria | FR-DEV-003: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Chuyển trạng thái |

> **Cảnh báo an toàn.** Rút adapter 2 trong suốt quá trình cập nhật để rơ-le không cấp điện cho tải. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật chạy `FW-CU`, online. Adapter 2 đã rút. `FW-MOI` đã phát hành.

**Test_Data**

- `releaseId` của `FW-MOI`.

**Test_Steps**

1. Trên web bấm cập nhật cho `AO-A`, xem thanh tiến độ.
2. Theo dõi heartbeat tới khi xong.
3. Chờ thêm 10 phút, kiểm số đo.

**Expected_Result**

- Tiến trình đi qua đang tải, đang kiểm tra toàn vẹn, đang khởi động lại, hoàn tất. Trạng thái cuối `SUCCEEDED`.
- `fwVersion` trong heartbeat và trên web là `v1.1.0`.
- Không cắm cáp nạp lần nào.
- Bước 3: telemetry đều đặn, cấu hình mặt nạ, lịch và tham số an toàn còn nguyên.

**Bằng chứng:** Video web, heartbeat trước và sau, nhật ký UART.

**Dọn dẹp:** Giữ `FW-MOI` hoặc cập nhật ngược về `FW-CU`.

**Ghi chú:** Bốn bước hiển thị trong SRS không trùng `status` của hợp đồng. [V-45](../TEST-PLAN.md#v-45) đã chốt ngày 02/01/2027: Đang tải là `DOWNLOADING`, kiểm tra và khởi động lại là `FLASHING`, Hoàn tất là `SUCCEEDED`.

<a id="tc-dev-0504"></a>

#### TC-DEV-05.04 · Chặn cập nhật khi offline hoặc đang xả

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-05 |
| Requirement_IDs | FR-DEV-003;FR-FEED-004 | Acceptance Criteria | FR-DEV-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `FW-MOI` đã phát hành.

**Test_Data**

- A: `GL-NODE` đang Offline. B: `GL-NODE` đang giữa lệnh `FEEDER` 5 xung, mỗi xung 3000 ms.

**Test_Steps**

1. Gửi `POST /api/v1/devices/{MAC-A}/ota-jobs`.

**Expected_Result**

- Cả hai trả `409`. 0 lệnh `OTA` trên MQTT. Không có dòng mới trong `ota_jobs`.
- B: 5 xung vẫn chạy đủ.

**Bằng chứng:** Phản hồi HTTP, nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-dev-0505"></a>

#### TC-DEV-05.05 · Quyền kích hoạt và xem tiến trình

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-05 |
| Requirement_IDs | FR-DEV-003;NFR-SEC-002 | Acceptance Criteria | FR-DEV-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `AO-A` có 1 tác vụ OTA `J1`.

**Test_Data**

- A: không có JWT. B: `TK-B`. C: `TK-A` hỏi `J1` nhưng đổi `mac` sang `MAC-B`.

**Test_Steps**

1. Gửi `POST /devices/{MAC-A}/ota-jobs` với A, B.
2. Gửi `GET /devices/{mac}/ota-jobs/J1` với A, B, C.

**Expected_Result**

- A `401`. B `403`. C `403` hoặc `404`, không trả nội dung `J1`.
- 0 lệnh `OTA`.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Không cần.

<a id="tc-dev-0506"></a>

#### TC-DEV-05.06 · Lệnh OTA đủ thông tin để bo tự kiểm

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-05 |
| Requirement_IDs | FR-DEV-003;NFR-SEC-003;SYS-INT-002;COM-006 | Acceptance Criteria | FR-DEV-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | SECURITY;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` online, `FW-MOI` đã phát hành. Mở theo dõi MQTT.

**Test_Data**

- `releaseId` của `FW-MOI`.

**Test_Steps**

1. Gửi `POST /devices/{MAC-A}/ota-jobs`.
2. Đọc lệnh `OTA`.
3. Tải `url` bằng `curl`, tính mã băm. Tải lại bằng `curl -r 0-1023`.

**Expected_Result**

- Trả `202`, có `id`, `status` = `PENDING`.
- Lệnh có `url` bắt đầu bằng `https://`, `sha256` 64 ký tự hex, `targetMcu`.
- Mã băm tệp tải về bằng `sha256`. Lần tải thứ hai trả `206` với 1024 byte.

**Bằng chứng:** Phản hồi HTTP, lệnh MQTT, mã băm.

**Dọn dẹp:** Hủy tác vụ trong CSDL thử.

<a id="tc-dev-0507"></a>

#### TC-DEV-05.07 · Báo có bản cập nhật mới

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-DEV-05 |
| Requirement_IDs | FR-DEV-003;UI-007 | Acceptance Criteria | FR-DEV-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P3 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` chạy `v1.0.0`, `AO-B` chạy `v1.1.0` (đổi trong `GL-NODE`).

**Test_Data**

- Admin phát hành `v1.1.0`.

**Test_Steps**

1. Mở web bằng `TK-A` và `TK-B`, tải lại trang sau khi phát hành.

**Expected_Result**

- Sau khi tải trang, `TK-A` thấy thông báo có bản `v1.1.0`. `TK-B` không thấy.

**Bằng chứng:** Ảnh hai tài khoản.

**Dọn dẹp:** Xóa bản phát hành thử.

**Ghi chú:** [V-45](../TEST-PLAN.md#v-45) đã chốt ngày 02/01/2027: web tự so phiên bản bo đang chạy với bản đã phát hành, không cần sự kiện riêng.

<a id="tc-dev-0508"></a>

#### TC-DEV-05.08 · Cập nhật STM32 qua ESP32

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-05 |
| Requirement_IDs | FR-DEV-003;HW-006 | Acceptance Criteria | FR-DEV-003: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Chuyển trạng thái |

> **Cảnh báo an toàn.** Adapter 2 phải rút trước khi nạp, vì chân điều khiển có thể nhảy mức khi STM32 khởi động lại. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật online. Adapter 2 đã rút. Có hai gói `STM32_BUNDLE` khác phiên bản.

**Test_Data**

- Gói STM32 mới.

**Test_Steps**

1. Phát hành gói với `targetMcu` = `STM32_BUNDLE`, kích hoạt từ web.
2. Đọc phiên bản STM32 trong nhật ký UART trước và sau.

**Expected_Result**

- Trạng thái cuối `SUCCEEDED`. Phiên bản STM32 đổi sang bản mới.
- Trong lúc nạp, ba chân điều khiển rơ-le không đóng lần nào (đo bằng `DO-XUNG`).
- Sau khi nạp, đủ 4 kênh đo.

**Bằng chứng:** Nhật ký UART, bản ghi `DO-XUNG`.

**Dọn dẹp:** Không cần.

<a id="tc-dev-06"></a>

### TC-DEV-06: Cập nhật firmware lỗi thì giữ hoặc quay lui bản cũ

Yêu cầu: `FR-DEV-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-dev-0601"></a>

#### TC-DEV-06.01 · Gói sai mã băm, 5 lần

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-06 |
| Requirement_IDs | FR-DEV-003;NFR-REL-003;NFR-SEC-003 | Acceptance Criteria | FR-DEV-003: AC2 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY;SECURITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Adapter 2 đã rút trong suốt ca. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật chạy `FW-CU`, online. Adapter 2 đã rút.

**Test_Data**

- `FW-HONG` ([TT-27](README.md#tt-27)). Đưa thẳng lệnh `OTA` qua MQTT ([TT-18](README.md#tt-18)) để máy chủ không chặn gói trước.

**Test_Steps**

1. Gửi lệnh `OTA` trỏ tới `FW-HONG`.
2. Chờ bo trả kết quả, đọc `fwVersion` và 5 mẫu telemetry tiếp theo.
3. Lặp 5 lần.

**Expected_Result**

- 5/5 lần: `fwVersion` vẫn là `v1.0.0`, bo không khởi động lại hoặc khởi động lại vào bản cũ.
- 5/5 lần: telemetry có lại trong 60 giây.
- Bo báo lỗi mã băm.

**Bằng chứng:** Bảng 5 dòng, nhật ký UART, heartbeat.

**Dọn dẹp:** Không cần.

**Ghi chú:** Mốc 60 giây do bộ test đặt.

<a id="tc-dev-0602"></a>

#### TC-DEV-06.02 · Mất điện giữa lúc nạp, 5 lần

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-06 |
| Requirement_IDs | FR-DEV-003;NFR-REL-003 | Acceptance Criteria | FR-DEV-003: AC2 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Adapter 2 đã rút. Chỉ rút adapter 1. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật chạy `FW-CU`, online. Adapter 2 đã rút. Có cáp nạp trực tiếp để cứu bo.

**Test_Data**

- Rút adapter 1 khi tiến độ khoảng 10%, 30%, 50%, 70%, 95%.

**Test_Steps**

1. Kích hoạt cập nhật `FW-MOI` từ web.
2. Rút adapter 1 ở mốc của lần thử, chờ 10 giây, cắm lại.
3. Đọc `fwVersion` và 5 mẫu telemetry.
4. Đọc trạng thái tác vụ.

**Expected_Result**

- 5/5 lần: bo khởi động được, chạy `v1.0.0`, gửi telemetry lại trong 120 giây.
- Tác vụ kết thúc `FAILED` hoặc `ROLLED_BACK`, không treo ở `DOWNLOADING`, `FLASHING`.
- Web hiện câu thiết bị vẫn an toàn ở phiên bản cũ.

**Bằng chứng:** Bảng 5 dòng, nhật ký UART, ảnh web.

**Dọn dẹp:** Không cần.

**Ghi chú:** Mốc 120 giây do bộ test đặt.

<a id="tc-dev-0603"></a>

#### TC-DEV-06.03 · Firmware mới bị treo thì tự quay lui

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-06 |
| Requirement_IDs | FR-DEV-003;NFR-REL-003 | Acceptance Criteria | FR-DEV-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 4 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Adapter 2 đã rút trong suốt ca. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật chạy `FW-CU`. Adapter 2 đã rút. `FW-TREO` có mã băm đúng.

**Test_Data**

- A: bản tự treo. B: bản chạy được nhưng cấu hình sai địa chỉ broker nên không nối lại được.

**Test_Steps**

1. Kích hoạt từng bản.
2. Chờ tối đa 10 phút.

**Expected_Result**

- Cả hai: bo tự về `v1.0.0`, online lại, trạng thái tác vụ `ROLLED_BACK`, `errorCode` không rỗng.

**Bằng chứng:** Nhật ký UART có giờ, phản hồi `GET .../ota-jobs/{id}`.

**Dọn dẹp:** Không cần.

<a id="tc-dev-0604"></a>

#### TC-DEV-06.04 · Trạng thái tác vụ khi bo báo lỗi

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.1 | Ca gốc SRS | TC-DEV-06 |
| Requirement_IDs | FR-DEV-003 | Acceptance Criteria | FR-DEV-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `GL-NODE` giả được kết quả OTA.

**Test_Data**

- A: báo sai mã băm. B: báo đã quay lui. C: không trả lời gì.

**Test_Steps**

1. Tạo tác vụ, cho `GL-NODE` trả kết quả theo biến thể.
2. Đọc `GET /devices/{MAC-A}/ota-jobs/{jobId}`. Với C, đọc ở phút 9 và phút 11 sau khi tạo tác vụ.

**Expected_Result**

- A: `FAILED`, có `errorCode`. B: `ROLLED_BACK`, có `errorCode`.
- C: phút 9 tác vụ chưa kết thúc. Phút 11 tác vụ đã là `FAILED`, có `errorCode`.
- `current_fw_version` không đổi ở cả ba.

**Bằng chứng:** Phản hồi HTTP, kết quả truy vấn.

**Dọn dẹp:** [TT-26](README.md#tt-26).

**Ghi chú:** [V-45](../TEST-PLAN.md#v-45) đã chốt ngày 02/01/2027: một lần cập nhật chờ tối đa 10 phút. SRS chưa ghi mốc này. Sai số 1 phút do bộ test đặt.

<a id="tc-dev-07"></a>

### TC-DEV-07: Bo tự chặn lệnh cho ăn gửi thẳng qua MQTT

Yêu cầu: `FR-DEV-004`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-dev-0701"></a>

#### TC-DEV-07.01 · Lệnh FEEDER gửi thẳng khi pH ngoài ngưỡng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-07 |
| Requirement_IDs | FR-DEV-004;FR-FEED-002 | Acceptance Criteria | FR-DEV-004: AC1 |
| Test_Level | SYSTEM | Test_Type | SECURITY;FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 5 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Bảng quyết định |

> **Cảnh báo an toàn.** Dùng tải giả, không nối máy cho ăn thật. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật đã nhận `TS-CHUAN`. `TAI-GIA` nối đầu ra cho ăn. Đầu dò pH đặt trong dung dịch pH khoảng 9,2. `DO-XUNG` đang ghi.

**Test_Data**

- `{"cmd":"FEEDER","commandId":"<uuid mới>","source":"MANUAL","pulseMs":500,"count":1}`.

**Test_Steps**

1. Publish lệnh thẳng vào topic `commands` ([TT-18](README.md#tt-18)).
2. Theo dõi 30 giây.
3. Lặp với `source` = `TIMER` và `ADAPTIVE`, mỗi lần `commandId` mới.

**Expected_Result**

- 3/3 lần: ACK `REJECTED_LOCAL` có `localMinterm` = 23 (chỉ `PH_OK` bằng 0).
- `PA8` không đổi mức lần nào, đèn tải giả không sáng.

**Bằng chứng:** ACK, bản ghi `DO-XUNG`, video đèn.

**Dọn dẹp:** [TT-13](README.md#tt-13).

<a id="tc-dev-0702"></a>

#### TC-DEV-07.02 · Cả năm điều kiện, mỗi lần sai một điều kiện

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-07 |
| Requirement_IDs | FR-DEV-004;FR-FEED-002 | Acceptance Criteria | FR-DEV-004: AC1 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Bộ khóa an toàn C của STM32 biên dịch chạy trên máy tính. Mặt nạ `0x80000000`.

**Test_Data**

- 5 trường hợp sai đúng một biến: `TEMP_OK`, `PH_OK`, `PUMP_QUIET`, `WINDOW_COOLDOWN_OK`, `QUOTA_OK`. Thêm 1 trường hợp đủ cả năm.

**Test_Steps**

1. Dựng trạng thái cảm biến, bơm, RTC, bộ đếm cho từng trường hợp, gọi hàm xử lý lệnh `MANUAL`.

**Expected_Result**

- Minterm lần lượt 15, 23, 27, 29, 30: `REJECTED_LOCAL`, 0 lần đóng rơ-le.
- Minterm 31: `APPLIED`, 1 lần đóng.

**Bằng chứng:** Báo cáo test 6 dòng.

**Dọn dẹp:** Không cần.

**Ghi chú:** Đủ 128 dòng của bảng chân trị nằm ở `TC-FEED-03.01` đến `TC-FEED-03.04`. Ca này kiểm phần tính biến từ dữ liệu tại chỗ.

<a id="tc-dev-0703"></a>

#### TC-DEV-07.03 · Bo mới chưa có tham số an toàn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-07 |
| Requirement_IDs | FR-DEV-004 | Acceptance Criteria | FR-DEV-004: Quy tắc |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Flash trống: chưa từng nhận `SET_SAFETY_PARAMS`. Mọi số đo đều tốt.

**Test_Data**

- 4 nguồn lệnh: `ADAPTIVE`, `MANUAL`, `TIMER`, `EMERGENCY`.

**Test_Steps**

1. Gọi hàm xử lý lệnh với từng nguồn.

**Expected_Result**

- `ADAPTIVE`, `MANUAL`, `TIMER`: `REJECTED_LOCAL`, 0 xung.
- `EMERGENCY`: được xét tiếp. Số xung và độ dài xung tối đa khi chưa có tham số phải bằng hằng số an toàn trong firmware, không vượt 10 xung và 3000 ms.

**Bằng chứng:** Báo cáo test.

**Dọn dẹp:** Không cần.

**Ghi chú:** SRS cho `EMERGENCY` qua khi Flash trống ([SRS:1074](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1074)) nhưng không nói trần lúc đó. Giá trị 10 và 3000 là mặc định trong SRS.

<a id="tc-dev-0704"></a>

#### TC-DEV-07.04 · Lệnh khẩn cấp gửi thẳng vẫn bị giới hạn số xung

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-07 |
| Requirement_IDs | FR-DEV-004;FR-FEED-006 | Acceptance Criteria | FR-DEV-004: Quy tắc |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Tham số `TS-CHUAN`. pH ngoài ngưỡng.

**Test_Data**

- `source` = `EMERGENCY`, `count`: 1, 10, 11, 255.

**Test_Steps**

1. Gọi hàm xử lý lệnh với từng giá trị.

**Expected_Result**

- 1 và 10: đúng 1 và 10 xung, ACK `APPLIED`.
- 11 và 255: không quá 10 xung. Bị từ chối hay bị cắt còn 10: ghi vào `Actual_Result`.

**Bằng chứng:** Báo cáo test.

**Dọn dẹp:** Không cần.

**Ghi chú:** [SRS:1066](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1066) không nói rõ từ chối hay cắt ([V-16](../TEST-PLAN.md#v-16)).

<a id="tc-dev-0705"></a>

#### TC-DEV-07.05 · Mất giờ RTC thì khóa cho ăn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-07 |
| Requirement_IDs | FR-DEV-004 | Acceptance Criteria | FR-DEV-004: Quy tắc |
| Test_Level | UNIT | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Tham số `TS-CHUAN`, mọi số đo tốt.

**Test_Data**

- A: RTC chưa đồng bộ sau khi mất nguồn. B: đã nhận giờ NTP.

**Test_Steps**

1. Gửi lệnh `MANUAL` ở từng trạng thái.

**Expected_Result**

- A: `REJECTED_LOCAL`, minterm 29 (`WINDOW_COOLDOWN_OK` bằng 0).
- B: `APPLIED`.

**Bằng chứng:** Báo cáo test.

**Dọn dẹp:** Không cần.

<a id="tc-dev-0706"></a>

#### TC-DEV-07.06 · Từ chối mặt nạ nguy hiểm trên bo thật

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-07 |
| Requirement_IDs | FR-DEV-004;CON-ARCH-002 | Acceptance Criteria | FR-DEV-004: AC3 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 5 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Dùng tải giả. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật đã nhận `TS-CHUAN`. `TAI-GIA` nối đầu ra cho ăn. Đầu dò pH ngoài ngưỡng.

**Test_Data**

- `SET_SAFETY_PARAMS` giống `TS-CHUAN` nhưng `allowedMintermMask` = 2147483649 (`0x80000001`), rồi 4294967295 (`0xFFFFFFFF`).

**Test_Steps**

1. Publish từng lệnh ([TT-18](README.md#tt-18)).
2. Publish 1 lệnh `FEEDER` `MANUAL`.
3. Khởi động lại bo, publish lại lệnh `FEEDER`.

**Expected_Result**

- Hai lệnh đầu: ACK `REJECTED_LOCAL`, `detail` = `INVALID_MASK`.
- Lệnh `FEEDER`: `REJECTED_LOCAL` cả trước và sau khi khởi động lại. `PA8` không đổi mức.

**Bằng chứng:** ACK, bản ghi `DO-XUNG`, nhật ký UART in mặt nạ đang dùng.

**Dọn dẹp:** Gửi lại `TS-CHUAN`, [TT-13](README.md#tt-13).

<a id="tc-dev-08"></a>

### TC-DEV-08: Chống lệnh lặp và giới hạn độ dài xung

Yêu cầu: `FR-DEV-004`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-dev-0801"></a>

#### TC-DEV-08.01 · Gửi hai lần cùng commandId chỉ có một xung

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-08 |
| Requirement_IDs | FR-DEV-004;NFR-REL-004 | Acceptance Criteria | FR-DEV-004: AC2 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 5 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Dùng tải giả. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật đã nhận `TS-CHUAN`, đủ năm điều kiện an toàn (pH, nhiệt độ trong ngưỡng, bơm nghỉ trên 120 giây). `TAI-GIA`, `DO-XUNG` đã nối.

**Test_Data**

- 1 lệnh `FEEDER` `MANUAL`, `pulseMs` = 500, `count` = 1.

**Test_Steps**

1. Publish lệnh hai lần nguyên văn, cách nhau 2 giây.
2. Khởi động lại bo, publish lần thứ ba.

**Expected_Result**

- Lần 1: ACK `APPLIED`, `pulsesDone` = 1. Lần 2: ACK `DUPLICATE`.
- `PA8` có đúng 1 xung trong hai lần đầu.
- Lần 3: không có thêm xung nào.

**Bằng chứng:** ACK, bản ghi `DO-XUNG`.

**Dọn dẹp:** [TT-13](README.md#tt-13).

**Ghi chú:** SRS không nói danh sách 32 lệnh có lưu qua lần khởi động lại không. Nếu lần 3 có xung thì ghi `FAILED` và mở câu hỏi cho nhóm. `cooldownMinutes` = 1 cũng góp phần chặn lần 3, nên đọc lý do trong ACK.

<a id="tc-dev-0802"></a>

#### TC-DEV-08.02 · Nhớ đúng 32 lệnh gần nhất

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-08 |
| Requirement_IDs | FR-DEV-004 | Acceptance Criteria | FR-DEV-004: Quy tắc |
| Test_Level | UNIT | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Bộ khóa an toàn C chạy trên máy tính. Thời gian nghỉ đặt 0 để không che kết quả.

**Test_Data**

- 33 lệnh khác `commandId`: `L1` đến `L33`.

**Test_Steps**

1. Gửi `L1` đến `L32`, gửi lại `L1`.
2. Gửi `L33`, gửi lại `L2`, rồi gửi lại `L1`.

**Expected_Result**

- Lần gửi lại `L1` ở bước 1: `DUPLICATE`.
- Sau `L33`: `L2` vẫn `DUPLICATE`; `L1` đã ra khỏi danh sách nên được xử lý như lệnh mới.

**Bằng chứng:** Báo cáo test.

**Dọn dẹp:** Không cần.

**Ghi chú:** Lệnh bị trả `DUPLICATE` không được đẩy danh sách.

<a id="tc-dev-0803"></a>

#### TC-DEV-08.03 · Xung 60000 ms tự ngắt ở mức tối đa

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-08 |
| Requirement_IDs | FR-DEV-004;FR-FEED-004;HW-005 | Acceptance Criteria | FR-DEV-004: AC4 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 5 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Giá trị biên |

> **Cảnh báo an toàn.** Dùng tải giả. Nếu rơ-le chưa ngắt sau 5 giây thì rút adapter 2 ngay và ghi lỗi mức S1. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật đã nhận `TS-CHUAN`, `maxPulseMs` = 3000, đủ năm điều kiện an toàn (pH, nhiệt độ trong ngưỡng, bơm nghỉ trên 120 giây). `TAI-GIA`, `DO-XUNG` đã nối.

**Test_Data**

- `pulseMs` = 60000, `count` = 1.

**Test_Steps**

1. Publish lệnh, đo độ rộng xung trên `PA8`.
2. Lặp lần nữa, lần này rút dây UART giữa ESP32 và STM32 ngay sau khi rơ-le đóng.

**Expected_Result**

- Lần 1: `PA8` đóng đúng một lần, độ rộng 3000 ms, sai không quá 50 ms.
- Lần 2: rơ-le vẫn tự ngắt ở 3000 ms, sai không quá 50 ms.

**Bằng chứng:** Bản ghi `DO-XUNG`, ACK.

**Dọn dẹp:** Cắm lại dây UART khi đã tắt nguồn, [TT-13](README.md#tt-13).

**Ghi chú:** Sai số 50 ms do bộ test đặt.

<a id="tc-dev-0804"></a>

#### TC-DEV-08.04 · Biên độ dài xung

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-08 |
| Requirement_IDs | FR-DEV-004 | Acceptance Criteria | FR-DEV-004: AC4 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Bộ khóa an toàn C chạy trên máy tính, bộ định thời giả. `maxPulseMs` = 3000.

**Test_Data**

- `pulseMs`: 1, 2999, 3000, 3001, 60000, 0, −1.

**Test_Steps**

1. Gửi từng lệnh `MANUAL` khi đủ năm điều kiện.

**Expected_Result**

- 1, 2999, 3000: đóng đúng số mili giây yêu cầu.
- 3001 và 60000: đóng 3000 ms.
- 0 và −1: 0 lần đóng rơ-le.

**Bằng chứng:** Báo cáo test 7 dòng.

**Dọn dẹp:** Không cần.

<a id="tc-dev-0805"></a>

#### TC-DEV-08.05 · Lệnh lặp ở mức service không gửi xung thứ hai

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-08 |
| Requirement_IDs | FR-DEV-004;NFR-REL-004 | Acceptance Criteria | FR-DEV-004: AC2 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `GL-NODE` online, chống lặp theo `commandId`.

**Test_Data**

- 1 sự kiện `FeedPulseRequested`, phát 2 lần cùng `eventId` và `commandId` ([TT-17](README.md#tt-17)).

**Test_Steps**

1. Phát hai lần.
2. Đếm xung ở `GL-NODE` và dòng `iot_device_schema.feeder_commands`.

**Expected_Result**

- 1 xung thật, 1 dòng `feeder_commands`.

**Bằng chứng:** Nhật ký `GL-NODE`, kết quả truy vấn.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-dev-09"></a>

### TC-DEV-09: Hẹn giờ cho ăn khi mất mạng

Yêu cầu: `FR-DEV-004`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-dev-0901"></a>

#### TC-DEV-09.01 · Mất mạng và đã chạm trần xung ngày thì không xả

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-09 |
| Requirement_IDs | FR-DEV-004;FR-DEV-002 | Acceptance Criteria | FR-DEV-004: AC5 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY;FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 5 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Chuyển trạng thái |

> **Cảnh báo an toàn.** Dùng tải giả. Xóa `feederTimers` trước khi nối lại máy cho ăn thật. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật nhận `TS-CHUAN` với `dailyPulseCap` = 2 và `feederTimers` sau 5 phút, 1 xung. Bộ đếm xung trong ngày đã bằng 2. Các điều kiện khác đều đạt. `TAI-GIA`, `DO-XUNG` đã nối.

**Test_Data**

- 1 lịch hẹn giờ cho ăn.

**Test_Steps**

1. Tắt WiFi ([TT-24](README.md#tt-24)), chờ qua giờ hẹn 2 phút.
2. Bật WiFi, chờ đồng bộ.
3. Tìm bản ghi `feederEvent` trong lô bù và trong lịch sử cho ăn.

**Expected_Result**

- `PA8` không đổi mức trong suốt bước 1.
- Lô bù có 1 bản ghi `status` = `REJECTED_LOCAL`, `pulses` = 0, `localMinterm` = 30 (`QUOTA_OK` bằng 0).
- Web hiện bữa này bị chặn vì hết hạn mức, đúng giờ hẹn.

**Bằng chứng:** Bản ghi `DO-XUNG`, lô MQTT, ảnh web.

**Dọn dẹp:** Xóa lịch hẹn giờ, gửi lại `TS-CHUAN`, [TT-13](README.md#tt-13).

<a id="tc-dev-0902"></a>

#### TC-DEV-09.02 · Mất mạng nhưng đủ điều kiện thì xả đúng lịch

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-09 |
| Requirement_IDs | FR-DEV-004;FR-DEV-001;FR-DEV-002 | Acceptance Criteria | FR-DEV-004: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 5 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Chuyển trạng thái |

> **Cảnh báo an toàn.** Dùng tải giả. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật nhận `TS-CHUAN` với `dailyPulseCap` = 100 và `feederTimers` sau 5 phút, 1 xung. Bộ đếm xung trong ngày = 0. Các điều kiện khác đều đạt. `TAI-GIA`, `DO-XUNG` đã nối.

**Test_Data**

- 1 lịch, 1 xung 500 ms.

**Test_Steps**

1. Tắt WiFi, chờ qua giờ hẹn 2 phút.
2. Bật WiFi, chờ đồng bộ.
3. Đọc lượng đã dùng của ao.

**Expected_Result**

- `PA8` có đúng 1 xung 500 ms (sai không quá 50 ms), đúng giờ hẹn (sai không quá 5 giây).
- Lô bù có `status` = `APPLIED`, `pulses` = 1.
- Lượng đã dùng tăng đúng lượng của 1 xung.

**Bằng chứng:** Bản ghi `DO-XUNG`, lô MQTT, kết quả truy vấn.

**Dọn dẹp:** Xóa lịch hẹn giờ, [TT-13](README.md#tt-13).

<a id="tc-dev-0903"></a>

#### TC-DEV-09.03 · Có mạng thì bo không tự chạy bản sao lịch

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-09 |
| Requirement_IDs | FR-DEV-004;FR-DEV-001 | Acceptance Criteria | FR-DEV-004: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 5 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Dùng tải giả. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật online, lịch hẹn giờ đã đồng bộ, đủ điều kiện xả. `DO-XUNG` đang ghi.

**Test_Data**

- 1 lịch, 1 xung.

**Test_Steps**

1. Giữ mạng, chờ qua giờ hẹn 2 phút.

**Expected_Result**

- Đúng 1 xung, đến từ lệnh `FEEDER` `source` = `TIMER` của cloud.
- Không có xung thứ hai do bo tự chạy.

**Bằng chứng:** Bản ghi `DO-XUNG`, nhật ký MQTT.

**Dọn dẹp:** Xóa lịch hẹn giờ, [TT-13](README.md#tt-13).

<a id="tc-dev-0904"></a>

#### TC-DEV-09.04 · Rớt mạng đúng lúc tới giờ hẹn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-09 |
| Requirement_IDs | FR-DEV-004;FR-DEV-001 | Acceptance Criteria | FR-DEV-004: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 5 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi;Giá trị biên |

> **Cảnh báo an toàn.** Dùng tải giả. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo thật online, lịch hẹn giờ đã đồng bộ, đủ điều kiện xả. `TAI-GIA`, `DO-XUNG` đã nối và đang ghi.

**Test_Data**

- Tắt WiFi ở các mốc −10 giây, −1 giây, +1 giây so với giờ hẹn.

**Test_Steps**

1. Chạy từng mốc, mỗi mốc một lịch riêng cách nhau đủ thời gian nghỉ.
2. Bật WiFi, chờ đồng bộ, đếm xung và bản ghi.

**Expected_Result**

- Mỗi mốc không quá 1 xung.
- Số xung cloud ghi nhận sau đồng bộ bằng số xung đo trên `PA8`.

**Bằng chứng:** Bản ghi `DO-XUNG`, kết quả truy vấn.

**Dọn dẹp:** Xóa lịch hẹn giờ, [TT-13](README.md#tt-13).

<a id="tc-dev-0905"></a>

#### TC-DEV-09.05 · Bộ đếm xung ngày sống qua lần mất điện

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-DEV-09 |
| Requirement_IDs | FR-DEV-004;HW-007 | Acceptance Criteria | FR-DEV-004: Quy tắc |
| Test_Level | UNIT | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Bộ khóa an toàn C chạy trên máy tính, Flash giả giữ dữ liệu qua lần khởi động lại. `dailyPulseCap` = 3.

**Test_Data**

- Xả 3 xung, khởi động lại, xả tiếp. Sau đó chuyển RTC qua 00:00.

**Test_Steps**

1. Chạy chuỗi trên.

**Expected_Result**

- Sau khởi động lại: lệnh tiếp theo bị `REJECTED_LOCAL`, minterm 30.
- Sau 00:00: bộ đếm về 0, lệnh được `APPLIED`.

**Bằng chứng:** Báo cáo test.

**Dọn dẹp:** Không cần.
