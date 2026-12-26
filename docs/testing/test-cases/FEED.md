# Test case nhóm FEED: cho ăn thích ứng và video trực tiếp

| Mục | Giá trị |
|---|---|
| Phiên bản tài liệu | 0.2 (bản nháp chờ duyệt) |
| Yêu cầu phủ | `FR-FEED-001` đến `FR-FEED-006`; phần liên quan của `FR-DEV-001`, `FR-DEV-002`, `FR-DEV-004`, `FR-POND-003`, `NFR-PERF-002`, `NFR-SEC-002`, `NFR-SEC-004`, `NFR-REL-004`, `NFR-MAINT-002`, `NFR-PORT-001` |
| Số ca | 151 ca con, thuộc 17 mã `TC-FEED-*` (P1: 84, P2: 63, P3: 4) |
| Mốc tham chiếu | SRS v1.6, openapi 0.2.1, asyncapi 0.2.0. Xem [README.md](README.md#1-cách-đọc) |
| Trạng thái chạy | Chưa ca nào được chạy. File này chỉ mô tả ca, không ghi kết quả |

Đọc [README.md](README.md) trước: cách đọc ca, môi trường, dữ liệu và thủ tục `TT-xx` dùng chung nằm ở đó. Vấn đề `V-xx` nằm ở [TEST-PLAN.md](../TEST-PLAN.md#16-vấn-đề-cần-chốt).

## 1. Phạm vi và dữ liệu riêng của nhóm

`svc-feeding-vision` hiện chỉ có health check và repo chưa có `firmware/`, nên **mọi ca ở đây đều "Chờ tính năng"**.

**Cách tách ba mã của `FR-FEED-002`.** SRS mô tả chung `TC-FEED-03`, `04`, `14` trong một dòng ([SRS:2799](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L2799)). File này chia như sau, chờ nhóm xác nhận ở [V-27](../TEST-PLAN.md#v-27):

- `TC-FEED-03`: đủ 128 dòng bảng chân trị, và chặn khi vi phạm từng điều kiện.
- `TC-FEED-04`: dữ liệu cảm biến cũ hoặc lỗi thì đóng an toàn.
- `TC-FEED-14`: đổi hồ sơ an toàn và kiểm mặt nạ.

**Hồ sơ cho ăn**

`HS-01`:

```json
{
  "dailyQuotaGrams": 100,
  "cooldownMinutes": 30,
  "scheduleWindows": [
    { "start": "07:00", "end": "08:00" },
    { "start": "17:00", "end": "18:00" }
  ],
  "feederTimers": [],
  "microBaitPulseMs": 500,
  "mainPulseMs": 1000,
  "emergencyMaxPulses": 10
}
```

`HS-02` giống `HS-01`, nhưng chỉ có một khung `00:00–23:59` để chạy được vào giờ bất kỳ. Không bắt đầu ca trong khoảng 23:50–00:10.

<a id="ts-allow"></a>

**Trạng thái `TS-ALLOW`: cả năm biến an toàn bằng 1.** Cách dựng ở [TT-04](README.md#tt-04).

| Biến | Cách đạt |
|---|---|
| `TEMP_OK` | Nhiệt độ 28,0, mẫu mới dưới 10 giây |
| `PH_OK` | pH 7,2, mẫu mới dưới 10 giây |
| `PUMP_QUIET` | Bơm tắt từ 121 giây trở lên |
| `WINDOW_COOLDOWN_OK` | Hồ sơ `HS-02`, không có phiên cho ăn nào trong 30 phút trước |
| `QUOTA_OK` | Đã dùng 0 g trên 100 g |

Ca của chu trình thích ứng cần thêm: ao có vùng ăn, lần chạy thử gần nhất *Đạt*, và đã bật chế độ thích ứng ([SRS:747](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L747)).

**Dữ liệu hình**

| Mã | Nội dung | Ai chuẩn bị |
|---|---|---|
| `VD-DOI` | Cá tụ vùng ăn, ăn hết mồi thử, sau vài xung thì tản | Trưởng nhóm phân |
| `VD-NO` | 10 đoạn cá bơi ngang, không ăn mồi | Trưởng nhóm phân |
| `DS-CAM` | Ít nhất 100 khung có đếm tay số viên cám ở đáy | Trưởng nhóm phân |

Quay từ trên xuống bằng camera Tapo C222, cám chìm, thấy đáy vùng ăn. Lưu ngoài repo, ghi tên file và mã băm SHA-256 vào CSV.

**Ngoài nhóm này:** giới hạn `pulses` 1–20 và `Idempotency-Key` của lệnh tay (`TC-DEV-10`); kẹp `pulse_ms` = 60000, mặt nạ sai gửi xuống bo thật, lịch hẹn giờ lúc mất mạng, chống lệnh lặp trên bo thật (`TC-DEV-07` đến `TC-DEV-09`); khóa đăng nhập khi sai mật khẩu nhiều lần (`TC-AUTH-02`); tốc độ và độ trễ nhận diện (`TC-NFR-02`).

## 2. Danh mục ca

| Ca gốc | Yêu cầu | Nội dung | Số ca con | P1 | P2 | P3 |
|---|---|---|---:|---:|---:|---:|
| [TC-FEED-01](#tc-feed-01) | `FR-FEED-001` | Cấu hình hạn mức, khung giờ, thời gian nghỉ | 16 | 5 | 11 | 0 |
| [TC-FEED-02](#tc-feed-02) | `FR-FEED-001` | Đặt lại bộ đếm theo ngày | 6 | 1 | 4 | 1 |
| [TC-FEED-03](#tc-feed-03) | `FR-FEED-002` | Bảng chân trị và cổng an toàn | 23 | 20 | 3 | 0 |
| [TC-FEED-04](#tc-feed-04) | `FR-FEED-002` | Dữ liệu cảm biến cũ hoặc lỗi | 9 | 7 | 2 | 0 |
| [TC-FEED-14](#tc-feed-14) | `FR-FEED-002` | Hồ sơ an toàn và mặt nạ | 10 | 6 | 4 | 0 |
| [TC-FEED-05](#tc-feed-05) | `FR-FEED-003` | Cá đói: mồi thử đạt | 7 | 3 | 4 | 0 |
| [TC-FEED-06](#tc-feed-06) | `FR-FEED-003` | Cá không ăn: hủy chu trình | 6 | 2 | 4 | 0 |
| [TC-FEED-07](#tc-feed-07) | `FR-FEED-003` | Mất hình camera | 5 | 4 | 1 | 0 |
| [TC-FEED-08](#tc-feed-08) | `FR-FEED-004` | Bữa chính theo xung và ngắt sớm | 14 | 12 | 2 | 0 |
| [TC-FEED-09](#tc-feed-09) | `FR-FEED-004` | Mất mạng giữa lúc xả | 6 | 4 | 2 | 0 |
| [TC-FEED-10](#tc-feed-10) | `FR-FEED-005` | Xem video trực tiếp | 8 | 2 | 6 | 0 |
| [TC-FEED-11](#tc-feed-11) | `FR-FEED-005` | Mất tín hiệu camera trên web | 4 | 0 | 2 | 2 |
| [TC-FEED-12](#tc-feed-12) | `FR-FEED-006` | Cho ăn khẩn cấp: xả đúng và ghi nhật ký | 12 | 4 | 7 | 1 |
| [TC-FEED-13](#tc-feed-13) | `FR-FEED-006` | Cho ăn khẩn cấp: hủy, sai quyền, lỗi | 13 | 10 | 3 | 0 |
| [TC-FEED-15](#tc-feed-15) | `FR-FEED-001` | Vùng ăn và ngưỡng thị giác riêng từng ao | 5 | 0 | 5 | 0 |
| [TC-FEED-16](#tc-feed-16) | `FR-FEED-001` | Chạy thử nhận diện trước khi bật thích ứng | 4 | 2 | 2 | 0 |
| [TC-FEED-17](#tc-feed-17) | `FR-FEED-001` | Đổi vùng ăn thì tự tắt thích ứng | 3 | 2 | 1 | 0 |
| **Tổng** | | | **151** | **84** | **63** | **4** |

| Mã | Tên | Mức | Cách chạy | Ưu tiên | Sprint | Mức sẵn sàng |
|---|---|---|---|---|---|---|
| [TC-FEED-01.01](#tc-feed-0101) | Lưu hồ sơ cho ăn hợp lệ có hai khung giờ | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-01.02](#tc-feed-0102) | Hạn mức ngày phải lớn hơn 0 | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-01.03](#tc-feed-0103) | Thời gian nghỉ tối thiểu là 1 phút | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-01.04](#tc-feed-0104) | Từ chối khung giờ có giờ kết thúc trước giờ bắt đầu | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-01.05](#tc-feed-0105) | Từ chối khung giờ chồng lấn | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-01.06](#tc-feed-0106) | Xử lý hai khung giờ kề nhau và khung giờ có độ dài bằng 0 | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-01.07](#tc-feed-0107) | Từ chối giờ sai mẫu HH:MM | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-01.08](#tc-feed-0108) | Từ chối giờ đúng mẫu nhưng không tồn tại | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-01.09](#tc-feed-0109) | Trường chỉ đọc gửi lên không làm đổi khóa an toàn | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-01.10](#tc-feed-0110) | Trần cấu hình số xung khẩn cấp là 10 | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-01.11](#tc-feed-0111) | Cấu hình của hai ao độc lập với nhau | SYSTEM | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-01.12](#tc-feed-0112) | Thiếu trường bắt buộc thì không lưu | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-01.13](#tc-feed-0113) | Không có JWT hợp lệ thì không đọc, không sửa được hồ sơ | SYSTEM | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-01.14](#tc-feed-0114) | Chủ ao khác không đọc, không sửa được hồ sơ | SYSTEM | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-01.15](#tc-feed-0115) | Vai trò nhân viên không sửa được hồ sơ cho ăn | SYSTEM | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-01.16](#tc-feed-0116) | Giao diện hiển thị lượng đã dùng và đếm ngược lần cho ăn tiếp theo | SYSTEM | HYBRID | P2 | 6 | Chờ tính năng |
| [TC-FEED-02.01](#tc-feed-0201) | Đặt lại lượng đã dùng đúng 00:00 giờ trại | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-02.02](#tc-feed-0202) | Không đặt lại lượng đã dùng theo nửa đêm UTC | UNIT | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-02.03](#tc-feed-0203) | Service tắt qua nửa đêm vẫn đặt lại lượng đã dùng khi chạy lại | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-02.04](#tc-feed-0204) | Lưu lịch sử tiêu thụ theo ngày sau khi đặt lại | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-02.05](#tc-feed-0205) | Đặt lại theo múi giờ của trại khác UTC+7 | UNIT | AUTOMATED | P3 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-02.06](#tc-feed-0206) | Phiên cho ăn vắt qua 00:00 được tính vào đúng ngày | UNIT | AUTOMATED | P2 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-03.01](#tc-feed-0301) | Bảng chân trị hồ sơ FULL, đủ 32 dòng | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.02](#tc-feed-0302) | Bảng chân trị hồ sơ NO_TEMP, đủ 32 dòng | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.03](#tc-feed-0303) | Bảng chân trị hồ sơ NO_PH, đủ 32 dòng | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.04](#tc-feed-0304) | Bảng chân trị hồ sơ NO_TEMP_NO_PH, đủ 32 dòng | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.05](#tc-feed-0305) | Sinh đúng bốn mặt nạ từ trạng thái kênh TEMP và PH | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.06](#tc-feed-0306) | Đủ năm điều kiện thì lệnh tay được phép xả | SYSTEM | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.07](#tc-feed-0307) | Chỉ nhiệt độ vượt ngưỡng thì chặn | SYSTEM | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.08](#tc-feed-0308) | Chỉ pH vượt ngưỡng thì chặn | SYSTEM | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.09](#tc-feed-0309) | Bơm vừa tắt chưa đủ 120 giây thì chặn | SYSTEM | AUTOMATED | P1 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-03.10](#tc-feed-0310) | Ngoài khung giờ thì chặn | SYSTEM | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.11](#tc-feed-0311) | Chưa hết thời gian nghỉ thì chặn | SYSTEM | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.12](#tc-feed-0312) | Hết hạn mức ngày thì chặn | SYSTEM | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.13](#tc-feed-0313) | Vi phạm nhiều điều kiện thì trả đủ lý do | SYSTEM | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-03.14](#tc-feed-0314) | Lịch hẹn giờ cho ăn cũng bị cổng an toàn chặn | SYSTEM | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.15](#tc-feed-0315) | Chu trình thích ứng bị chặn thì không đánh giá camera | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-03.16](#tc-feed-0316) | Biên ngưỡng pH và nhiệt độ | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.17](#tc-feed-0317) | Biên 120 giây tĩnh mặt nước sau khi tắt bơm | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.18](#tc-feed-0318) | Biên khung giờ và thời gian nghỉ | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.19](#tc-feed-0319) | Trong khung giờ nhưng chưa hết nghỉ, và ngược lại | UNIT | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-03.20](#tc-feed-0320) | Biên hạn mức ngày | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-03.21](#tc-feed-0321) | Lệnh xả tay thiếu quyền bị từ chối | SYSTEM | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-03.22](#tc-feed-0322) | Ghi nhật ký phiên và hiển thị lý do khi bị chặn | SYSTEM | HYBRID | P2 | 6 | Chờ tính năng |
| [TC-FEED-03.23](#tc-feed-0323) | Hai lệnh tay gửi đồng thời chỉ xả một phiên | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-04.01](#tc-feed-0401) | pH bị cũ khi kênh đang bật thì chặn | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-04.02](#tc-feed-0402) | Nhiệt độ bị cũ khi kênh đang bật thì chặn | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-04.03](#tc-feed-0403) | Biên 60 giây của mẫu đo trên STM32 | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-04.04](#tc-feed-0404) | Mất dữ liệu không tự đổi hồ sơ an toàn | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-04.05](#tc-feed-0405) | Kênh đã Disable có dữ liệu cũ vẫn không chặn | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-04.06](#tc-feed-0406) | Ao chưa từng có telemetry thì chặn | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-04.07](#tc-feed-0407) | Dữ liệu đồng bộ bù không được coi là số đo mới | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-04.08](#tc-feed-0408) | Có số đo mới lại thì cho phép lại | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-04.09](#tc-feed-0409) | Đầu dò báo lỗi thì biến tương ứng bằng 0 | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-14.01](#tc-feed-1401) | Disable kênh TEMP có xác nhận chuyển hồ sơ sang NO_TEMP | SYSTEM | HYBRID | P1 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-14.02](#tc-feed-1402) | Hủy hộp thoại Disable thì giữ hồ sơ FULL | SYSTEM | HYBRID | P1 | 5 | Chờ tính năng |
| [TC-FEED-14.03](#tc-feed-1403) | Gọi API Disable khi chưa xác nhận thì bị chặn | INTEGRATION | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-14.04](#tc-feed-1404) | Chuyển qua đủ bốn hồ sơ rồi về FULL | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-14.05](#tc-feed-1405) | Disable kênh TDS hoặc LEVEL không đổi hồ sơ | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-14.06](#tc-feed-1406) | Ẩn thẻ TEMP không đổi hồ sơ | INTEGRATION | AUTOMATED | P2 | 5 | Chờ tính năng |
| [TC-FEED-14.07](#tc-feed-1407) | Tổ hợp m15 được xả ở NO_TEMP và bị chặn ở FULL | SYSTEM | AUTOMATED | P1 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-14.08](#tc-feed-1408) | Cloud từ chối mặt nạ có bit ngoài 0x80808080 | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-14.09](#tc-feed-1409) | STM32 từ chối mặt nạ sai và giữ mặt nạ cũ | UNIT | AUTOMATED | P1 | 5 | Chờ tính năng |
| [TC-FEED-14.10](#tc-feed-1410) | Mặt nạ là tập con nhưng không thuộc bốn hồ sơ | UNIT | AUTOMATED | P2 | 5 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-05.01](#tc-feed-0501) | Cá ăn mồi thử thì chuyển sang bữa chính | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-05.02](#tc-feed-0502) | Chạy trọn bữa thích ứng bằng video cá đói quay sẵn | SYSTEM | HYBRID | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-05.03](#tc-feed-0503) | Bể thật: cá đói ăn mồi thử, vào bữa chính | ACCEPTANCE | MANUAL | P1 | 7 | Chờ tính năng;Chờ thiết bị;Chờ chốt yêu cầu |
| [TC-FEED-05.04](#tc-feed-0504) | Biên ngưỡng tụ đàn để bắt đầu thử mồi | UNIT | AUTOMATED | P2 | 6 | Chờ tính năng |
| [TC-FEED-05.05](#tc-feed-0505) | Biên số viên mồi thử còn lại | UNIT | AUTOMATED | P2 | 6 | Chờ tính năng |
| [TC-FEED-05.06](#tc-feed-0506) | Bo mạch từ chối mồi thử thì dừng chu trình | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-05.07](#tc-feed-0507) | Đối chiếu số viên mô hình đếm với số viên người đếm | INTEGRATION | HYBRID | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-06.01](#tc-feed-0601) | Cá chưa tụ đàn thì hoãn, không nhả mồi thử | INTEGRATION | AUTOMATED | P2 | 6 | Chờ tính năng |
| [TC-FEED-06.02](#tc-feed-0602) | Cá bỏ qua mồi thử thì hủy, không có bữa chính | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-06.03](#tc-feed-0603) | Mười lượt cá bơi ngang không ăn đều bị hủy | SYSTEM | HYBRID | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-06.04](#tc-feed-0604) | Bể thật: cá no bỏ qua mồi thử | ACCEPTANCE | MANUAL | P1 | 7 | Chờ tính năng;Chờ thiết bị;Chờ chốt yêu cầu |
| [TC-FEED-06.05](#tc-feed-0605) | Máy cho ăn không nhả mồi thì hủy chu trình | INTEGRATION | AUTOMATED | P2 | 6 | Chờ tính năng |
| [TC-FEED-06.06](#tc-feed-0606) | Viên cám có sẵn dưới đáy được trừ ra | UNIT | AUTOMATED | P2 | 6 | Chờ tính năng |
| [TC-FEED-07.01](#tc-feed-0701) | Mất camera trước khi đánh giá thì không xả | SYSTEM | AUTOMATED | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-07.02](#tc-feed-0702) | Hình tối hoặc bị che thì không xả | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-07.03](#tc-feed-0703) | Mất camera trong lúc chờ kết quả mồi thử thì không vào bữa chính | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-07.04](#tc-feed-0704) | Mất camera không chặn lệnh tay | SYSTEM | AUTOMATED | P2 | 6 | Chờ tính năng |
| [TC-FEED-07.05](#tc-feed-0705) | Bể thật: rút nguồn camera khi chu trình đang chạy | ACCEPTANCE | MANUAL | P1 | 7 | Chờ tính năng;Chờ thiết bị;Chờ chốt yêu cầu |
| [TC-FEED-08.01](#tc-feed-0801) | Bữa chính xả từng xung ngắt quãng đúng cấu hình | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-08.02](#tc-feed-0802) | Cá tản khỏi vùng ăn thì dừng trong chu kỳ hiện hành | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-08.03](#tc-feed-0803) | Cám dư tích tụ ở đáy vùng ăn thì dừng trong chu kỳ hiện hành | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-08.04](#tc-feed-0804) | Biên ngưỡng duy trì tụ đàn và số viên dư | UNIT | AUTOMATED | P2 | 6 | Chờ tính năng |
| [TC-FEED-08.05](#tc-feed-0805) | Chạm hạn mức ngày giữa bữa thì dừng | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-08.06](#tc-feed-0806) | pH vượt ngưỡng giữa bữa thì không phát xung tiếp | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-08.07](#tc-feed-0807) | Bo mạch từ chối giữa bữa thì dừng và không trừ hạn mức | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-08.08](#tc-feed-0808) | Bấm dừng khẩn cấp giữa bữa thì không còn xung nào | SYSTEM | HYBRID | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-08.09](#tc-feed-0809) | Thời gian nghỉ không chặn các xung trong cùng một bữa | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-08.10](#tc-feed-0810) | Kết thúc bữa cộng lượng đã dùng và bật thời gian nghỉ | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-08.11](#tc-feed-0811) | Xả đủ khẩu phần thì kết thúc với COMPLETED | INTEGRATION | AUTOMATED | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-08.12](#tc-feed-0812) | Kết quả xung bị giao lặp chỉ cộng một lần | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-08.13](#tc-feed-0813) | Mất camera giữa bữa thì không phát thêm xung | SYSTEM | AUTOMATED | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-08.14](#tc-feed-0814) | Bể thật: xả ngắt quãng và tự dừng khi cá no | ACCEPTANCE | MANUAL | P1 | 7 | Chờ tính năng;Chờ thiết bị;Chờ chốt yêu cầu |
| [TC-FEED-09.01](#tc-feed-0901) | Rút mạng giữa xung, rơ-le tự ngắt với tải giả | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng;Chờ thiết bị;Chờ chốt yêu cầu |
| [TC-FEED-09.02](#tc-feed-0902) | Không nhận được ACK thì không phát thêm xung | SYSTEM | AUTOMATED | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-09.03](#tc-feed-0903) | ACK đến trễ sau khi đã báo hết giờ | INTEGRATION | AUTOMATED | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-09.04](#tc-feed-0904) | Lệnh bị giao lặp sau khi có mạng lại chỉ xả một lần | SYSTEM | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-09.05](#tc-feed-0905) | Mất mạng giữa lệnh nhiều xung | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng;Chờ thiết bị;Chờ chốt yêu cầu |
| [TC-FEED-09.06](#tc-feed-0906) | Rút mạng giữa xung với máy cho ăn thật, hứng cám ngoài bể | SYSTEM | MANUAL | P2 | 7 | Chờ tính năng;Chờ thiết bị |
| [TC-FEED-10.01](#tc-feed-1001) | Độ trễ video tối đa 2,0 giây trong mạng nội bộ | SYSTEM | MANUAL | P2 | 4 | Chờ tính năng |
| [TC-FEED-10.02](#tc-feed-1002) | Độ trễ video qua VPS và mạng di động | ACCEPTANCE | MANUAL | P2 | 4 | Chờ tính năng;Chờ thiết bị |
| [TC-FEED-10.03](#tc-feed-1003) | Xem video trên bốn trình duyệt không cần cài thêm | SYSTEM | MANUAL | P2 | 4 | Chờ tính năng |
| [TC-FEED-10.04](#tc-feed-1004) | WebRTC không nối được thì chuyển sang LL-HLS | SYSTEM | MANUAL | P2 | 4 | Chờ tính năng |
| [TC-FEED-10.05](#tc-feed-1005) | Không có JWT thì không lấy được phiên xem video | SYSTEM | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-FEED-10.06](#tc-feed-1006) | Không xem được camera của ao người khác | SYSTEM | AUTOMATED | P1 | 4 | Chờ tính năng |
| [TC-FEED-10.07](#tc-feed-1007) | Không lộ địa chỉ RTSP và tài khoản camera | SYSTEM | HYBRID | P2 | 4 | Chờ tính năng |
| [TC-FEED-10.08](#tc-feed-1008) | Token xem video hết hạn thì không mở được luồng mới | SYSTEM | AUTOMATED | P2 | 4 | Chờ tính năng |
| [TC-FEED-11.01](#tc-feed-1101) | Rút nguồn camera thì hiện thông báo mất tín hiệu | SYSTEM | MANUAL | P2 | 4 | Chờ tính năng |
| [TC-FEED-11.02](#tc-feed-1102) | Bấm thử lại khi camera đã có tín hiệu | SYSTEM | MANUAL | P2 | 4 | Chờ tính năng |
| [TC-FEED-11.03](#tc-feed-1103) | Bấm thử lại khi camera vẫn mất | SYSTEM | MANUAL | P3 | 4 | Chờ tính năng |
| [TC-FEED-11.04](#tc-feed-1104) | Ao chưa cấu hình camera | INTEGRATION | AUTOMATED | P3 | 4 | Chờ tính năng |
| [TC-FEED-12.01](#tc-feed-1201) | Lệnh khẩn cấp đủ hai bước xả đúng số xung khi pH ngoài ngưỡng | SYSTEM | HYBRID | P1 | 6 | Chờ tính năng |
| [TC-FEED-12.02](#tc-feed-1202) | Lệnh khẩn cấp vẫn chạy khi đã vượt hạn mức | SYSTEM | AUTOMATED | P2 | 6 | Chờ tính năng |
| [TC-FEED-12.03](#tc-feed-1203) | Mỗi lệnh khẩn cấp có đúng một bản ghi kiểm toán đủ thông tin | SYSTEM | AUTOMATED | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-12.04](#tc-feed-1204) | Bo mạch xả ít hơn yêu cầu thì nhật ký ghi số thật | INTEGRATION | AUTOMATED | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-12.05](#tc-feed-1205) | Lệnh khẩn cấp bật thời gian nghỉ cho bữa tự động tiếp theo | SYSTEM | AUTOMATED | P2 | 6 | Chờ tính năng |
| [TC-FEED-12.06](#tc-feed-1206) | Lệnh khẩn cấp dừng chu trình thích ứng đang chạy | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-12.07](#tc-feed-1207) | Bước 1 nêu rõ điều kiện đang không an toàn | SYSTEM | MANUAL | P2 | 6 | Chờ tính năng |
| [TC-FEED-12.08](#tc-feed-1208) | Biên số xung của lệnh khẩn cấp | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-12.09](#tc-feed-1209) | Trần số xung riêng của ao được áp dụng | INTEGRATION | AUTOMATED | P2 | 6 | Chờ tính năng |
| [TC-FEED-12.10](#tc-feed-1210) | Lý do bắt buộc và ghi chú tối thiểu 10 ký tự | INTEGRATION | AUTOMATED | P2 | 6 | Chờ tính năng |
| [TC-FEED-12.11](#tc-feed-1211) | Dashboard hiện phần vượt hạn mức bằng màu đỏ | SYSTEM | MANUAL | P3 | 6 | Chờ tính năng |
| [TC-FEED-12.12](#tc-feed-1212) | Chủ ao nhận thông báo sau khi cho ăn khẩn cấp | SYSTEM | HYBRID | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-13.01](#tc-feed-1301) | Hủy ở bước 1 thì không xả | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng |
| [TC-FEED-13.02](#tc-feed-1302) | Hủy ở bước 2 thì không xả | SYSTEM | MANUAL | P1 | 6 | Chờ tính năng |
| [TC-FEED-13.03](#tc-feed-1303) | Sai mật khẩu ở bước 2 thì không xả | SYSTEM | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-13.04](#tc-feed-1304) | Token step_up hết hạn sau 2 phút | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-13.05](#tc-feed-1305) | Thiếu hoặc sai token step_up thì không xả | SYSTEM | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-13.06](#tc-feed-1306) | Token step_up cấp cho mục đích khác không dùng được | INTEGRATION | AUTOMATED | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-13.07](#tc-feed-1307) | Chủ ao khác không cho ăn khẩn cấp được | SYSTEM | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-13.08](#tc-feed-1308) | Vai trò nhân viên không cho ăn khẩn cấp được | SYSTEM | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-13.09](#tc-feed-1309) | Không có JWT thì không cho ăn khẩn cấp được | SYSTEM | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-13.10](#tc-feed-1310) | Thiết bị offline thì không xếp hàng lệnh khẩn cấp | SYSTEM | HYBRID | P1 | 6 | Chờ tính năng |
| [TC-FEED-13.11](#tc-feed-1311) | Bấm xác nhận hai lần chỉ xả một lần | SYSTEM | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-13.12](#tc-feed-1312) | Token step_up của người khác không dùng được | SYSTEM | AUTOMATED | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-13.13](#tc-feed-1313) | Dùng lại token step_up cho lệnh khẩn cấp thứ hai | INTEGRATION | AUTOMATED | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-15.01](#tc-feed-1501) | Hai ao có vùng ăn và ngưỡng thị giác riêng | SYSTEM | AUTOMATED | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-15.02](#tc-feed-1502) | Từ chối vùng ăn ngoài hình hoặc kích thước bằng 0 | INTEGRATION | AUTOMATED | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-15.03](#tc-feed-1503) | Từ chối ngưỡng duy trì không nhỏ hơn ngưỡng bắt đầu | INTEGRATION | AUTOMATED | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-15.04](#tc-feed-1504) | Vùng ăn không lệch khi độ phân giải hình thay đổi | SYSTEM | HYBRID | P2 | 6 | Chờ tính năng |
| [TC-FEED-15.05](#tc-feed-1505) | Chỉ đếm cá và viên cám trong vùng ăn của ao | INTEGRATION | AUTOMATED | P2 | 6 | Chờ tính năng |
| [TC-FEED-16.01](#tc-feed-1601) | Chưa khoanh vùng hoặc chưa chạy thử đạt thì không bật được thích ứng | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-16.02](#tc-feed-1602) | Chạy thử nhận diện vẫn bị cổng an toàn chặn | SYSTEM | AUTOMATED | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-16.03](#tc-feed-1603) | Chạy thử nhận diện được trừ vào hạn mức | SYSTEM | AUTOMATED | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-16.04](#tc-feed-1604) | Không lấy được hình thì không ghi kết quả chạy thử | SYSTEM | AUTOMATED | P2 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-17.01](#tc-feed-1701) | Đổi vùng ăn thì xóa kết quả chạy thử và tắt thích ứng | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng;Chờ chốt yêu cầu |
| [TC-FEED-17.02](#tc-feed-1702) | Thích ứng đã tắt thì tới giờ cũng không chạy chu trình | INTEGRATION | AUTOMATED | P1 | 6 | Chờ tính năng |
| [TC-FEED-17.03](#tc-feed-1703) | Lệnh tay và hẹn giờ vẫn chạy khi thích ứng tự tắt | SYSTEM | AUTOMATED | P2 | 6 | Chờ tính năng |

## 3. Test case

<a id="tc-feed-01"></a>

### TC-FEED-01: Cấu hình hạn mức, khung giờ, thời gian nghỉ

Yêu cầu: `FR-FEED-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-0101"></a>

#### TC-FEED-01.01 · Lưu hồ sơ cho ăn hợp lệ có hai khung giờ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Có token của `TK-A` ([TT-01](README.md#tt-01)). `AO-A` thuộc `TK-A`.
- Hồ sơ của `AO-A` đang là `HS-01` nhưng `dailyQuotaGrams` = 50.

**Test_Data**

- Thân yêu cầu: `HS-01` (hạn mức 100 g, nghỉ 30 phút, khung `07:00–08:00` và `17:00–18:00`).

**Test_Steps**

1. Gửi `PUT /api/v1/ponds/{AO-A}/feeding/profile` với `HS-01`.
2. Gửi `GET /api/v1/ponds/{AO-A}/feeding/profile`.
3. Đọc dòng của `AO-A` trong `feeding_vision_schema.feeding_profiles` ([TT-09](README.md#tt-09)).

**Expected_Result**

- Bước 1 trả `200`.
- Bước 2 trả `200`, `dailyQuotaGrams` = 100, `cooldownMinutes` = 30, `scheduleWindows` có đúng 2 phần tử, giờ giống dữ liệu gửi.
- Bước 3: `daily_quota_grams` = 100, `cooldown_minutes` = 30, `schedule_windows` có 2 khung. `consumed_today_grams` không đổi so với trước bước 1.
- Thân trả về bước 2 hợp lệ với schema `FeedingProfile` trong `contracts/openapi.yaml`.

**Bằng chứng:** Yêu cầu và phản hồi HTTP (che token); kết quả truy vấn CSDL.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-0102"></a>

#### TC-FEED-01.02 · Hạn mức ngày phải lớn hơn 0

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Có token của `TK-A` ([TT-01](README.md#tt-01)). `AO-A` thuộc `TK-A`. Hồ sơ hiện tại của `AO-A` là `HS-01`.

**Test_Data**

- `dailyQuotaGrams` lần lượt: `-1`, `0`, `0.1`. Các trường khác theo `HS-01`. Mỗi giá trị là một dòng CSV.

**Test_Steps**

1. Gửi `PUT .../feeding/profile` với giá trị đang thử.
2. Gửi `GET .../feeding/profile`.

**Expected_Result**

- `-1` và `0`: bước 1 trả `422`, nội dung lỗi có tên trường `dailyQuotaGrams`; bước 2 vẫn trả hạn mức 100.
- `0.1`: bước 1 trả `200`; bước 2 trả `dailyQuotaGrams` = 0.1.

**Bằng chứng:** Phản hồi HTTP từng giá trị.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Hợp đồng ghi `422` cho đường này nhưng không ghi thân lỗi ([V-18](../TEST-PLAN.md#v-18)). Yêu cầu "chỉ rõ trường sai" lấy từ [SRS:754](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L754).

<a id="tc-feed-0103"></a>

#### TC-FEED-01.03 · Thời gian nghỉ tối thiểu là 1 phút

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Có token của `TK-A` ([TT-01](README.md#tt-01)). `AO-A` thuộc `TK-A`. Hồ sơ hiện tại của `AO-A` là `HS-01`.

**Test_Data**

- `cooldownMinutes` lần lượt: `-1`, `0`, `1`. Mỗi giá trị là một dòng CSV.

**Test_Steps**

1. Gửi `PUT .../feeding/profile` với giá trị đang thử.
2. Gửi `GET .../feeding/profile`.

**Expected_Result**

- `-1` và `0`: trả `422`, lỗi có tên trường `cooldownMinutes`; `GET` vẫn trả 30.
- `1`: trả `200`; `GET` trả 1.

**Bằng chứng:** Phản hồi HTTP từng giá trị.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-0104"></a>

#### TC-FEED-01.04 · Từ chối khung giờ có giờ kết thúc trước giờ bắt đầu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Có token của `TK-A` ([TT-01](README.md#tt-01)). `AO-A` thuộc `TK-A`. Hồ sơ hiện tại của `AO-A` là `HS-01`.

**Test_Data**

- Biến thể 1: `08:00 → 07:00`.
- Biến thể 2: `22:00 → 02:00` (khung qua nửa đêm).

**Test_Steps**

1. Gửi `PUT .../feeding/profile` với một khung giờ của biến thể đang thử.
2. Gửi `GET .../feeding/profile`.

**Expected_Result**

- Cả hai biến thể trả `422`, lỗi chỉ ra khung giờ sai trong `scheduleWindows`.
- `GET` vẫn trả 2 khung của `HS-01`.

**Bằng chứng:** Phản hồi HTTP từng biến thể.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Biến thể 2 bị từ chối theo đúng câu chữ [SRS:754](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L754). Muốn cho ăn qua nửa đêm phải tách hai khung. [V-17](../TEST-PLAN.md#v-17) hỏi lại nhóm có cần hỗ trợ khung qua đêm không.

<a id="tc-feed-0105"></a>

#### TC-FEED-01.05 · Từ chối khung giờ chồng lấn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Có token của `TK-A` ([TT-01](README.md#tt-01)). `AO-A` thuộc `TK-A`. Hồ sơ hiện tại của `AO-A` là `HS-01`.

**Test_Data**

- Chồng một phần: `07:00–08:00` và `07:30–09:00`.
- Lồng nhau: `07:00–10:00` và `08:00–09:00`.
- Trùng hoàn toàn: `07:00–08:00` hai lần.

**Test_Steps**

1. Gửi `PUT .../feeding/profile` với cặp khung giờ đang thử.
2. Gửi `GET .../feeding/profile`.

**Expected_Result**

- Cả ba biến thể trả `422`.
- `GET` vẫn trả 2 khung của `HS-01`.

**Bằng chứng:** Phản hồi HTTP từng biến thể.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-0106"></a>

#### TC-FEED-01.06 · Xử lý hai khung giờ kề nhau và khung giờ có độ dài bằng 0

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- [V-17](../TEST-PLAN.md#v-17) đã được chốt. Hồ sơ hiện tại là `HS-01`.

**Test_Data**

- Kề nhau: `07:00–08:00` và `08:00–09:00`.
- Độ dài 0: `07:00–07:00`.

**Test_Steps**

1. Gửi `PUT .../feeding/profile` với biến thể đang thử.
2. Gửi `GET .../feeding/profile`.

**Expected_Result**

- CHƯA XÁC ĐỊNH. SRS không nói hai trường hợp này. Đề xuất: khung kề nhau trả `200`, khung độ dài 0 trả `422`.

**Bằng chứng:** Phản hồi HTTP từng biến thể.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** [V-17](../TEST-PLAN.md#v-17).

<a id="tc-feed-0107"></a>

#### TC-FEED-01.07 · Từ chối giờ sai mẫu HH:MM

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Có token của `TK-A` ([TT-01](README.md#tt-01)). `AO-A` thuộc `TK-A`. Hồ sơ hiện tại của `AO-A` là `HS-01`.

**Test_Data**

- `start` lần lượt: `8:00`, `08:00:00`, `0800`, chuỗi rỗng, `null`. `end` = `09:00`.

**Test_Steps**

1. Gửi `PUT .../feeding/profile` với giá trị đang thử.
2. Gửi `GET .../feeding/profile`.

**Expected_Result**

- Cả năm giá trị trả `422`.
- `GET` vẫn trả 2 khung của `HS-01`.

**Bằng chứng:** Phản hồi HTTP từng giá trị.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Mẫu `^\d{2}:\d{2}$` lấy từ [openapi:1157](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1157).

<a id="tc-feed-0108"></a>

#### TC-FEED-01.08 · Từ chối giờ đúng mẫu nhưng không tồn tại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi;Giá trị biên |

**Preconditions**

- [V-17](../TEST-PLAN.md#v-17) đã được chốt. Hồ sơ hiện tại là `HS-01`.

**Test_Data**

- `end` lần lượt: `23:59`, `24:00`, `08:60`, `99:99`. `start` = `07:00`.

**Test_Steps**

1. Gửi `PUT .../feeding/profile` với giá trị đang thử.
2. Gửi `GET .../feeding/profile`.

**Expected_Result**

- `23:59`: trả `200`.
- `24:00`, `08:60`, `99:99`: CHƯA XÁC ĐỊNH. Mẫu trong hợp đồng cho qua cả ba giá trị. Đề xuất trả `422` và giữ hồ sơ cũ.

**Bằng chứng:** Phản hồi HTTP từng giá trị.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** [V-17](../TEST-PLAN.md#v-17).

<a id="tc-feed-0109"></a>

#### TC-FEED-01.09 · Trường chỉ đọc gửi lên không làm đổi khóa an toàn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001;FR-FEED-002 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | SECURITY;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Hồ sơ `HS-01`, hồ sơ an toàn `FULL`, `allowedMintermMask` = 2147483648, `usedTodayGrams` = 80 ([TT-06](README.md#tt-06)).

**Test_Data**

- `HS-01` thêm `safetyProfile` = `NO_TEMP_NO_PH`, `allowedMintermMask` = 4294967295, `usedTodayGrams` = 0.

**Test_Steps**

1. Gửi `PUT .../feeding/profile` với dữ liệu trên.
2. Gửi `GET .../feeding/profile`.
3. Đọc `allowed_minterm_mask`, `safety_profile`, `consumed_today_grams` trong CSDL.

**Expected_Result**

- Bước 1 trả `200` hoặc `422`. Hợp đồng không quy định chọn mã nào, nên ghi lại mã thực tế.
- Bước 2 và 3: hồ sơ vẫn `FULL`, mặt nạ vẫn 2147483648, lượng đã dùng vẫn 80.
- Không có lệnh `SET_SAFETY_PARAMS` nào mang mặt nạ khác 2147483648.

**Bằng chứng:** Phản hồi HTTP; truy vấn CSDL; nhật ký topic `commands`.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-0110"></a>

#### TC-FEED-01.10 · Trần cấu hình số xung khẩn cấp là 10

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001;FR-FEED-006 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Có token của `TK-A` ([TT-01](README.md#tt-01)). `AO-A` thuộc `TK-A`. Hồ sơ hiện tại của `AO-A` là `HS-01`.

**Test_Data**

- `emergencyMaxPulses` lần lượt: `10`, `11`.

**Test_Steps**

1. Gửi `PUT .../feeding/profile` với giá trị đang thử.
2. Gửi `GET .../feeding/profile`.

**Expected_Result**

- `10`: trả `200`.
- `11`: trả `422`; `GET` vẫn trả 10.

**Bằng chứng:** Phản hồi HTTP từng giá trị.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Hợp đồng không có giá trị nhỏ nhất cho trường này ([V-16](../TEST-PLAN.md#v-16)), nên ca này chưa thử `0` và `-1`.

<a id="tc-feed-0111"></a>

#### TC-FEED-01.11 · Cấu hình của hai ao độc lập với nhau

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `TK-A` sở hữu `AO-A`, `TK-B` sở hữu `AO-B`. Cả hai ao đang dùng `HS-01`.

**Test_Data**

- `AO-A`: hạn mức 80, nghỉ 20 phút, khung `06:00–07:00`.
- `AO-B`: giữ nguyên `HS-01`.

**Test_Steps**

1. Dùng `TK-A` gửi `PUT` cho `AO-A`.
2. Dùng `TK-A` gửi `GET` cho `AO-A`.
3. Dùng `TK-B` gửi `GET` cho `AO-B`.

**Expected_Result**

- Bước 2 trả hạn mức 80, nghỉ 20, đúng 1 khung `06:00–07:00`.
- Bước 3 trả hạn mức 100, nghỉ 30, 2 khung của `HS-01`.

**Bằng chứng:** Phản hồi HTTP của ba bước.

**Dọn dẹp:** [TT-11](README.md#tt-11) cho cả hai ao.

<a id="tc-feed-0112"></a>

#### TC-FEED-01.12 · Thiếu trường bắt buộc thì không lưu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | INTEGRATION | Test_Type | CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Có token của `TK-A` ([TT-01](README.md#tt-01)). `AO-A` thuộc `TK-A`. Hồ sơ hiện tại của `AO-A` là `HS-01`.

**Test_Data**

- Bỏ lần lượt: `dailyQuotaGrams`, `cooldownMinutes`, `scheduleWindows`.

**Test_Steps**

1. Gửi `PUT .../feeding/profile` thiếu trường đang thử.
2. Gửi `GET .../feeding/profile`.

**Expected_Result**

- Cả ba biến thể trả `422`.
- `GET` trả đủ ba trường như `HS-01`.

**Bằng chứng:** Phản hồi HTTP từng biến thể.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-0113"></a>

#### TC-FEED-01.13 · Không có JWT hợp lệ thì không đọc, không sửa được hồ sơ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001;NFR-SEC-002 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Hồ sơ `AO-A` là `HS-01`.

**Test_Data**

- Biến thể: không có header `Authorization`; JWT hết hạn; JWT sai chữ ký.

**Test_Steps**

1. Gửi `GET .../feeding/profile` qua Kong với biến thể đang thử.
2. Gửi `PUT .../feeding/profile` với hạn mức 999.
3. Dùng token hợp lệ của `TK-A` gửi `GET`.

**Expected_Result**

- Bước 1 và 2 trả `401` ở cả ba biến thể.
- Bước 3 trả hạn mức 100.

**Bằng chứng:** Phản hồi HTTP (che token).

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-0114"></a>

#### TC-FEED-01.14 · Chủ ao khác không đọc, không sửa được hồ sơ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001;NFR-SEC-002 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `TK-B` không sở hữu `AO-A`. Hồ sơ `AO-A` là `HS-01`.

**Test_Data**

- Token của `TK-B`. Hạn mức gửi lên: 999.

**Test_Steps**

1. Dùng `TK-B` gửi `GET /ponds/{AO-A}/feeding/profile`.
2. Dùng `TK-B` gửi `PUT /ponds/{AO-A}/feeding/profile`.
3. Dùng `TK-A` gửi `GET /ponds/{AO-A}/feeding/profile`.

**Expected_Result**

- Bước 1 và 2 trả `403`. Thân lỗi không chứa hạn mức hay khung giờ của `AO-A`.
- Bước 3 trả hạn mức 100.

**Bằng chứng:** Phản hồi HTTP; dòng CSDL của `AO-A` trước và sau.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-0115"></a>

#### TC-FEED-01.15 · Vai trò nhân viên không sửa được hồ sơ cho ăn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001;NFR-SEC-002 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Có tài khoản của năm vai trò `ADMIN`, `WAREHOUSE`, `DELIVERY`, `MAINTENANCE`, `SUPPORT`.

**Test_Data**

- Hạn mức gửi lên: 999. Mỗi vai trò là một dòng CSV.

**Test_Steps**

1. Dùng token của vai trò đang thử gửi `PUT /ponds/{AO-A}/feeding/profile`.
2. Dùng `TK-A` gửi `GET`.

**Expected_Result**

- Bước 1 trả `403` với cả năm vai trò.
- Bước 2 trả hạn mức 100.

**Bằng chứng:** Phản hồi HTTP từng vai trò.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-0116"></a>

#### TC-FEED-01.16 · Giao diện hiển thị lượng đã dùng và đếm ngược lần cho ăn tiếp theo

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-01 |
| Requirement_IDs | FR-FEED-001;UI-006 | Acceptance Criteria | FR-FEED-001: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL;USABILITY |
| Execution_Mode | HYBRID | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` dùng `HS-02`. Đã dùng 40 g ([TT-06](README.md#tt-06)). Phiên cho ăn gần nhất kết thúc cách đây 10 phút, nghỉ 30 phút.

**Test_Data**

- Hạn mức 100 g.

**Test_Steps**

1. Đăng nhập web bằng `TK-A`, mở màn hình Cho ăn thích ứng của `AO-A` (`UI-006`).
2. Ghi lại lượng đã dùng và đồng hồ đếm ngược.
3. Chờ 60 giây, ghi lại đồng hồ đếm ngược.

**Expected_Result**

- Màn hình hiện 40 trên 100 (đơn vị g).
- Đếm ngược ở bước 2 trong khoảng 19–20 phút. Bước 3 giảm 60 ± 2 giây so với bước 2.

**Bằng chứng:** Hai ảnh chụp màn hình có đồng hồ máy.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Sai số ± 2 giây do người thao tác, kế hoạch tự chọn, không phải yêu cầu của SRS.

<a id="tc-feed-02"></a>

### TC-FEED-02: Đặt lại bộ đếm theo ngày

Yêu cầu: `FR-FEED-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-0201"></a>

#### TC-FEED-02.01 · Đặt lại lượng đã dùng đúng 00:00 giờ trại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-02 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC2 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Service chạy với đồng hồ giả `GL-CLOCK`, múi giờ trại UTC+7.

**Test_Data**

- `consumed_today_grams` = 80. Mốc giờ trại: `2027-01-15 23:59:59`, `2027-01-16 00:00:00`, `2027-01-16 00:00:01`.

**Test_Steps**

1. Đặt đồng hồ `23:59:59`, đọc lượng đã dùng.
2. Đặt đồng hồ `00:00:00`, đọc lượng đã dùng.
3. Đặt đồng hồ `00:00:01`, đọc lượng đã dùng.

**Expected_Result**

- Bước 1: 80.
- Bước 2 và 3: 0.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy tiến trình test, không có dữ liệu ngoài.

<a id="tc-feed-0202"></a>

#### TC-FEED-02.02 · Không đặt lại lượng đã dùng theo nửa đêm UTC

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-02 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC2 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi;Giá trị biên |

**Preconditions**

- Service chạy với đồng hồ giả `GL-CLOCK`, múi giờ trại UTC+7.

**Test_Data**

- `consumed_today_grams` = 80. Mốc UTC: `2027-01-15T16:59:59Z`, `2027-01-15T17:00:00Z`; sau đó nạp lại 80 và thử `2027-01-15T23:59:59Z`, `2027-01-16T00:00:00Z`.

**Test_Steps**

1. Đọc lượng đã dùng tại hai mốc đầu.
2. Nạp lại 80 lúc `2027-01-15T18:00:00Z`.
3. Đọc lượng đã dùng tại hai mốc sau.

**Expected_Result**

- `16:59:59Z`: 80. `17:00:00Z`: 0 (đúng 00:00 giờ trại).
- `23:59:59Z` và `00:00:00Z`: đều 80, vì lúc này là 07:00 giờ trại.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy tiến trình test.

<a id="tc-feed-0203"></a>

#### TC-FEED-02.03 · Service tắt qua nửa đêm vẫn đặt lại lượng đã dùng khi chạy lại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-02 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi;Chuyển trạng thái |

**Preconditions**

- CSDL tạm bằng Testcontainers. Đồng hồ giả.

**Test_Data**

- Đã dùng 80 g ngày `2027-01-15`. Dừng service lúc 23:50, chạy lại lúc 00:10 hôm sau (giờ trại).

**Test_Steps**

1. Dừng service lúc 23:50.
2. Đặt đồng hồ 00:10 ngày `2027-01-16`, khởi động lại service.
3. Gửi `GET .../feeding/profile`.
4. Khởi động lại service thêm một lần, gửi `GET` lần nữa.

**Expected_Result**

- Bước 3: `usedTodayGrams` = 0.
- Bước 4: `usedTodayGrams` = 0, không phát sinh phiên cho ăn mới.

**Bằng chứng:** Báo cáo test; nhật ký service.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-0204"></a>

#### TC-FEED-02.04 · Lưu lịch sử tiêu thụ theo ngày sau khi đặt lại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-02 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- CSDL tạm. Đồng hồ giả.

**Test_Data**

- Ngày `2027-01-15`: hai phiên 30 g và 50 g. Ngày `2027-01-16`: một phiên 20 g.

**Test_Steps**

1. Tạo ba phiên với `started_at` đúng ngày giờ trại, cho đồng hồ chạy qua 00:00.
2. Gửi `GET .../feeding/sessions`.
3. Cộng `dispensedGrams` theo ngày giờ trại.
4. Gửi `GET .../feeding/profile` lúc 12:00 ngày `2027-01-16`.

**Expected_Result**

- Bước 2 trả đủ 3 phiên.
- Bước 3: ngày 15 là 80 g, ngày 16 là 20 g.
- Bước 4: `usedTodayGrams` = 20.

**Bằng chứng:** Báo cáo test; phản hồi HTTP.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-0205"></a>

#### TC-FEED-02.05 · Đặt lại theo múi giờ của trại khác UTC+7

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-02 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC2 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P3 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- [V-11](../TEST-PLAN.md#v-11) đã chốt cách cấu hình múi giờ trại.

**Test_Data**

- Múi giờ trại UTC+9. Đã dùng 80 g. Mốc `2027-01-15T14:59:59Z`, `2027-01-15T15:00:00Z`.

**Test_Steps**

1. Đọc lượng đã dùng tại hai mốc.

**Expected_Result**

- `14:59:59Z`: 80. `15:00:00Z`: 0.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy tiến trình test.

**Ghi chú:** SRS nói "múi giờ trại, mặc định UTC+7" ([SRS:761](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L761), [SRS:1520](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1520)) nhưng hợp đồng và bảng dữ liệu không có trường múi giờ ([V-11](../TEST-PLAN.md#v-11)).

<a id="tc-feed-0206"></a>

#### TC-FEED-02.06 · Phiên cho ăn vắt qua 00:00 được tính vào đúng ngày

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-02 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC2 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- [V-11](../TEST-PLAN.md#v-11) đã được chốt. Đồng hồ giả.

**Test_Data**

- Phiên bắt đầu 23:59:50, xung 1 xả lúc 23:59:55, xung 2 xả lúc 00:00:10 (giờ trại).

**Test_Steps**

1. Mô phỏng hai kết quả xung tại hai thời điểm trên.
2. Đọc lượng đã dùng của ngày cũ và ngày mới.

**Expected_Result**

- CHƯA XÁC ĐỊNH. SRS không nói xung thứ hai tính cho ngày nào. Tổng hai ngày phải bằng đúng lượng của 2 xung, không mất và không tính hai lần.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy tiến trình test.

**Ghi chú:** [V-11](../TEST-PLAN.md#v-11).

<a id="tc-feed-03"></a>

### TC-FEED-03: Bảng chân trị và cổng an toàn

Yêu cầu: `FR-FEED-002`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-0301"></a>

#### TC-FEED-03.01 · Bảng chân trị hồ sơ FULL, đủ 32 dòng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;FR-DEV-004;NFR-MAINT-002 | Acceptance Criteria | FR-FEED-002: AC1 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Có bản cài Python của `svc-feeding-vision` và bản cài C của firmware, build chạy được trên máy tính.

**Test_Data**

- 32 dòng `FULL-00` đến `FULL-31` ở [Phụ lục A](#phụ-lục-a-128-dòng-bảng-chân-trị). Mặt nạ `0x80000000`.
- Biến thể nền tảng: `PY` và `C`. Mỗi biến thể là một dòng CSV.

**Test_Steps**

1. Với từng dòng, đưa 5 biến vào hàm tính minterm.
2. Đưa minterm và mặt nạ vào hàm quyết định.
3. So minterm và quyết định với Phụ lục A.

**Expected_Result**

- 32/32 dòng đúng cả `k` lẫn quyết định, trên cả hai nền tảng.
- Đúng 1 dòng `ALLOW` (`FULL-31`), 31 dòng `BLOCK`.

**Bằng chứng:** Báo cáo JUnit XML của hai bản, có tên từng dòng.

**Dọn dẹp:** Không cần.

**Ghi chú:** Kết quả mong đợi sinh từ luật "mọi biến bắt buộc bằng 1", không đọc từ mã cần kiểm.

<a id="tc-feed-0302"></a>

#### TC-FEED-03.02 · Bảng chân trị hồ sơ NO_TEMP, đủ 32 dòng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;FR-DEV-004;NFR-MAINT-002 | Acceptance Criteria | FR-FEED-002: AC1 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Có bản cài Python của `svc-feeding-vision` và bản cài C của firmware, build chạy được trên máy tính.

**Test_Data**

- 32 dòng `NO_TEMP-00` đến `NO_TEMP-31` ở Phụ lục A. Mặt nạ `0x80008000`. Biến thể `PY` và `C`.

**Test_Steps**

1. Với từng dòng, đưa 5 biến vào hàm tính minterm.
2. Đưa minterm và mặt nạ vào hàm quyết định.
3. So minterm và quyết định với Phụ lục A.

**Expected_Result**

- 32/32 dòng đúng trên cả hai nền tảng.
- Đúng 2 dòng `ALLOW` (`NO_TEMP-15`, `NO_TEMP-31`), 30 dòng `BLOCK`.

**Bằng chứng:** Báo cáo JUnit XML của hai bản.

**Dọn dẹp:** Không cần.

<a id="tc-feed-0303"></a>

#### TC-FEED-03.03 · Bảng chân trị hồ sơ NO_PH, đủ 32 dòng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;FR-DEV-004;NFR-MAINT-002 | Acceptance Criteria | FR-FEED-002: AC1 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Có bản cài Python của `svc-feeding-vision` và bản cài C của firmware, build chạy được trên máy tính.

**Test_Data**

- 32 dòng `NO_PH-00` đến `NO_PH-31` ở Phụ lục A. Mặt nạ `0x80800000`. Biến thể `PY` và `C`.

**Test_Steps**

1. Với từng dòng, đưa 5 biến vào hàm tính minterm.
2. Đưa minterm và mặt nạ vào hàm quyết định.
3. So minterm và quyết định với Phụ lục A.

**Expected_Result**

- 32/32 dòng đúng trên cả hai nền tảng.
- Đúng 2 dòng `ALLOW` (`NO_PH-23`, `NO_PH-31`), 30 dòng `BLOCK`.

**Bằng chứng:** Báo cáo JUnit XML của hai bản.

**Dọn dẹp:** Không cần.

<a id="tc-feed-0304"></a>

#### TC-FEED-03.04 · Bảng chân trị hồ sơ NO_TEMP_NO_PH, đủ 32 dòng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;FR-DEV-004;NFR-MAINT-002 | Acceptance Criteria | FR-FEED-002: AC1 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Có bản cài Python của `svc-feeding-vision` và bản cài C của firmware, build chạy được trên máy tính.

**Test_Data**

- 32 dòng `NO_TEMP_NO_PH-00` đến `NO_TEMP_NO_PH-31` ở Phụ lục A. Mặt nạ `0x80808080`. Biến thể `PY` và `C`.

**Test_Steps**

1. Với từng dòng, đưa 5 biến vào hàm tính minterm.
2. Đưa minterm và mặt nạ vào hàm quyết định.
3. So minterm và quyết định với Phụ lục A.

**Expected_Result**

- 32/32 dòng đúng trên cả hai nền tảng.
- Đúng 4 dòng `ALLOW` (`-07`, `-15`, `-23`, `-31`), 28 dòng `BLOCK`.

**Bằng chứng:** Báo cáo JUnit XML của hai bản.

**Dọn dẹp:** Không cần.

<a id="tc-feed-0305"></a>

#### TC-FEED-03.05 · Sinh đúng bốn mặt nạ từ trạng thái kênh TEMP và PH

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002 | Acceptance Criteria | FR-FEED-002: AC1 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Gọi được bộ sinh mặt nạ (`MintermMaskBuilder.build` trong sơ đồ lớp SRS B.5.2).

**Test_Data**

- (TEMP bật, PH bật); (TEMP tắt, PH bật); (TEMP bật, PH tắt); (TEMP tắt, PH tắt).

**Test_Steps**

1. Gọi bộ sinh mặt nạ với từng tổ hợp.

**Expected_Result**

- Lần lượt: `FULL` = 2147483648; `NO_TEMP` = 2147516416; `NO_PH` = 2155872256; `NO_TEMP_NO_PH` = 2155905152.
- Cả bốn giá trị là số nguyên không dấu 32 bit, không có giá trị âm.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Không cần.

<a id="tc-feed-0306"></a>

#### TC-FEED-03.06 · Đủ năm điều kiện thì lệnh tay được phép xả

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;FR-DEV-001;SW-005 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Trạng thái `TS-ALLOW` ([TT-04](README.md#tt-04)). `GL-NODE` ở chế độ trả ACK thành công.

**Test_Data**

- `{"pulses": 1}`, `Idempotency-Key` là UUID mới.

**Test_Steps**

1. Gửi lệnh xả tay cho `AO-A` ([TT-07](README.md#tt-07)).
2. Đếm xung ([TT-08](README.md#tt-08)) và đọc phiên mới nhất ([TT-09](README.md#tt-09)).

**Expected_Result**

- Bước 1 trả `202`, `minterm` = 31, có `sessionId`.
- Topic `commands` có đúng 1 bản tin `FEEDER`, `source` = `MANUAL`, `count` = 1. Nhật ký `GL-NODE` có đúng 1 xung.
- Phiên có `trigger_source` = `MANUAL`, `truth_table_minterm` = 31, `pulses_dispensed` = 1.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT; dòng CSDL.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Đây là ca đối chứng. Phải đạt trước khi tin các ca bị chặn bên dưới.

<a id="tc-feed-0307"></a>

#### TC-FEED-03.07 · Chỉ nhiệt độ vượt ngưỡng thì chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;FR-DEV-001 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Trạng thái `TS-ALLOW`, chỉ đổi nhiệt độ.

**Test_Data**

- Nhiệt độ 35,0 °C (ngưỡng thử 26–32). `{"pulses": 1}`.

**Test_Steps**

1. Ép nhiệt độ 35,0 ([TT-03](README.md#tt-03)), chờ 2 bản tin telemetry.
2. Gửi lệnh xả tay cho `AO-A`.
3. Theo dõi topic `commands` trong 10 giây.

**Expected_Result**

- Bước 2 trả `409`, `minterm` = 15, `reasons` = `["TEMP_NOT_OK"]`.
- Bước 3: 0 bản tin `FEEDER`.
- Lượng đã dùng không đổi.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11), đưa nhiệt độ về 28,0.

<a id="tc-feed-0308"></a>

#### TC-FEED-03.08 · Chỉ pH vượt ngưỡng thì chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;FR-DEV-001 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Trạng thái `TS-ALLOW`, chỉ đổi pH.

**Test_Data**

- pH 9,1 (ngưỡng thử 6,5–8,5). `{"pulses": 1}`.

**Test_Steps**

1. Ép pH 9,1 ([TT-03](README.md#tt-03)), chờ 2 bản tin telemetry.
2. Gửi lệnh xả tay cho `AO-A`.
3. Theo dõi topic `commands` trong 10 giây.

**Expected_Result**

- Bước 2 trả `409`, `minterm` = 23, `reasons` = `["PH_NOT_OK"]`.
- Bước 3: 0 bản tin `FEEDER`.
- Lượng đã dùng không đổi.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11), đưa pH về 7,2.

<a id="tc-feed-0309"></a>

#### TC-FEED-03.09 · Bơm vừa tắt chưa đủ 120 giây thì chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;FR-DEV-001 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Trạng thái `TS-ALLOW`. [V-04](../TEST-PLAN.md#v-04) đã chốt cách cloud biết trạng thái bơm.

**Test_Data**

- Bơm bật 10 giây rồi tắt. Gửi lệnh xả sau khi tắt 40 giây.

**Test_Steps**

1. Bật rồi tắt bơm ([TT-05](README.md#tt-05)), ghi thời điểm nhận ACK tắt.
2. Sau 40 giây, gửi lệnh xả tay cho `AO-A`.
3. Theo dõi topic `commands` trong 10 giây.

**Expected_Result**

- Bước 2 trả `409`, `minterm` = 27, `reasons` = `["PUMP_NOT_QUIET"]`.
- `message` nêu số giây đã qua và số giây phải chờ, tổng hai số là 120 (sai lệch tối đa 2 giây do thao tác).
- Bước 3: 0 bản tin `FEEDER`.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT có mốc thời gian.

**Dọn dẹp:** [TT-11](README.md#tt-11), bơm tắt.

**Ghi chú:** [V-04](../TEST-PLAN.md#v-04). Bo thật có thể tự bật bơm theo lịch, và `MqttTelemetry` không báo trạng thái rơ-le.

<a id="tc-feed-0310"></a>

#### TC-FEED-03.10 · Ngoài khung giờ thì chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;FR-DEV-001 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Trạng thái `TS-ALLOW`, chỉ đổi khung giờ.

**Test_Data**

- Một khung giờ duy nhất dài 30 phút, bắt đầu sau thời điểm chạy 2 giờ, không qua 24:00.

**Test_Steps**

1. Lưu khung giờ trên bằng `PUT .../feeding/profile`.
2. Gửi lệnh xả tay cho `AO-A`.
3. Theo dõi topic `commands` trong 10 giây.

**Expected_Result**

- Bước 2 trả `409`, `minterm` = 29, `reasons` = `["OUTSIDE_WINDOW_OR_COOLDOWN"]`.
- Bước 3: 0 bản tin `FEEDER`.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Nếu chạy sau 21:30, dùng khung đã qua trong ngày thay cho khung sắp tới.

<a id="tc-feed-0311"></a>

#### TC-FEED-03.11 · Chưa hết thời gian nghỉ thì chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;FR-DEV-001 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định;Chuyển trạng thái |

**Preconditions**

- Trạng thái `TS-ALLOW`, thời gian nghỉ 30 phút.

**Test_Data**

- Hai lệnh `{"pulses": 1}` với hai `Idempotency-Key` khác nhau.

**Test_Steps**

1. Gửi lệnh thứ nhất, chờ ACK `APPLIED`.
2. Sau 60 giây gửi lệnh thứ hai.
3. Đếm xung.

**Expected_Result**

- Lệnh thứ nhất trả `202`.
- Lệnh thứ hai trả `409`, `minterm` = 29, `reasons` = `["OUTSIDE_WINDOW_OR_COOLDOWN"]`.
- Tổng số xung là 1.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-0312"></a>

#### TC-FEED-03.12 · Hết hạn mức ngày thì chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;FR-DEV-001 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Trạng thái `TS-ALLOW`, chỉ đổi lượng đã dùng.

**Test_Data**

- Hạn mức 100 g, đã dùng 105 g ([TT-06](README.md#tt-06)). `{"pulses": 1}`.

**Test_Steps**

1. Đặt lượng đã dùng 105.
2. Gửi lệnh xả tay cho `AO-A`.
3. Theo dõi topic `commands` trong 10 giây.

**Expected_Result**

- Bước 2 trả `409`, `minterm` = 30, `reasons` = `["QUOTA_EXCEEDED"]`.
- Bước 3: 0 bản tin `FEEDER`. Lượng đã dùng vẫn 105.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Dùng 105 để tránh điểm biên chưa chốt. Điểm biên ở TC-FEED-03.20.

<a id="tc-feed-0313"></a>

#### TC-FEED-03.13 · Vi phạm nhiều điều kiện thì trả đủ lý do

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;FR-DEV-001 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Trạng thái `TS-ALLOW`, đổi pH và lượng đã dùng.

**Test_Data**

- pH 9,1; đã dùng 105 trên 100 g.

**Test_Steps**

1. Ép pH 9,1 và đặt lượng đã dùng 105.
2. Gửi lệnh xả tay cho `AO-A`.

**Expected_Result**

- Trả `409`, `minterm` = 22, `reasons` chứa đúng hai giá trị `PH_NOT_OK` và `QUOTA_EXCEEDED` (không xét thứ tự).
- 0 bản tin `FEEDER` trong 10 giây.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-0314"></a>

#### TC-FEED-03.14 · Lịch hẹn giờ cho ăn cũng bị cổng an toàn chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;FR-DEV-001 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Trạng thái `TS-ALLOW`, pH ép 9,1.

**Test_Data**

- `feederTimers` = một mốc sau thời điểm lưu 2 phút, `pulses` = 2.

**Test_Steps**

1. Lưu lịch hẹn giờ, chờ qua mốc hẹn 60 giây.
2. Đếm xung và đọc phiên mới nhất.

**Expected_Result**

- 0 bản tin `FEEDER`.
- Có 1 phiên mới: `trigger_source` = `TIMER`, `truth_table_minterm` = 23, `end_reason` = `BLOCKED_SAFETY`, `pulses_dispensed` = 0.

**Bằng chứng:** Nhật ký MQTT; dòng CSDL.

**Dọn dẹp:** [TT-11](README.md#tt-11), xóa lịch hẹn giờ.

<a id="tc-feed-0315"></a>

#### TC-FEED-03.15 · Chu trình thích ứng bị chặn thì không đánh giá camera

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Bộ nhận diện giả `GL-CV` có bộ đếm số lần được gọi. pH đầu vào 9,1, các biến khác đạt.

**Test_Data**

- Kích hoạt một chu trình `ADAPTIVE`.

**Test_Steps**

1. Kích hoạt chu trình.
2. Đọc bộ đếm của `GL-CV`, hàng đợi sự kiện và phiên mới nhất.

**Expected_Result**

- `GL-CV` được gọi 0 lần.
- 0 sự kiện `feeding.pulse.requested`.
- Phiên có `truth_table_minterm` = 23, `end_reason` = `BLOCKED_SAFETY`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-0316"></a>

#### TC-FEED-03.16 · Biên ngưỡng pH và nhiệt độ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Ngưỡng thử: pH 6,5–8,5; nhiệt độ 26,0–32,0 °C. Biến thể `PY` và `C`.

**Test_Data**

- pH: 6,49; 6,50; 8,50; 8,51.
- Nhiệt độ: 25,9; 26,0; 32,0; 32,1.

**Test_Steps**

1. Với từng giá trị, tính `PH_OK` hoặc `TEMP_OK`.

**Expected_Result**

- pH 6,50 và 8,50 → 1; 6,49 và 8,51 → 0.
- Nhiệt độ 26,0 và 32,0 → 1; 25,9 và 32,1 → 0.
- Hai nền tảng cho cùng kết quả ở cả 8 giá trị.

**Bằng chứng:** Báo cáo test của hai bản.

**Dọn dẹp:** Không cần.

**Ghi chú:** SRS dùng chữ "vượt ngưỡng" nên giá trị bằng ngưỡng được hiểu là đạt. Độ phân giải 2 chữ số pH và 1 chữ số nhiệt độ lấy từ [SRS:1520](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1520).

<a id="tc-feed-0317"></a>

#### TC-FEED-03.17 · Biên 120 giây tĩnh mặt nước sau khi tắt bơm

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- `pumpQuietSeconds` = 120 (`CAL-003`). Đồng hồ giả. Biến thể `PY` và `C`.

**Test_Data**

- Bơm đang chạy; đã tắt 119 giây; 120 giây; 121 giây.

**Test_Steps**

1. Với từng trường hợp, tính `PUMP_QUIET`.

**Expected_Result**

- Đang chạy → 0; 119 → 0; 120 → 1; 121 → 1.

**Bằng chứng:** Báo cáo test của hai bản.

**Dọn dẹp:** Không cần.

**Ghi chú:** Mốc 120 → 1 suy ra từ ví dụ [SRS:968](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L968) (tắt 40 giây thì chờ thêm 80 giây).

<a id="tc-feed-0318"></a>

#### TC-FEED-03.18 · Biên khung giờ và thời gian nghỉ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Khung `07:00–08:00`, nghỉ 30 phút. Đồng hồ giả, giờ trại UTC+7. Biến thể `PY` và `C`.

**Test_Data**

- Khung giờ (chưa có bữa nào trước đó): 06:59:59; 07:00:00; 07:59:59; 08:00:01.
- Thời gian nghỉ (lúc 07:45): bữa trước kết thúc cách 29 phút 59 giây; 30 phút 00 giây.

**Test_Steps**

1. Với từng trường hợp, tính `WINDOW_COOLDOWN_OK`.

**Expected_Result**

- 06:59:59 → 0; 07:00:00 → 1; 07:59:59 → 1; 08:00:01 → 0.
- Nghỉ 29:59 → 0; nghỉ 30:00 → 1.

**Bằng chứng:** Báo cáo test của hai bản.

**Dọn dẹp:** Không cần.

**Ghi chú:** Đúng 08:00:00 chưa định nghĩa ([V-17](../TEST-PLAN.md#v-17)), nên không đưa vào.

<a id="tc-feed-0319"></a>

#### TC-FEED-03.19 · Trong khung giờ nhưng chưa hết nghỉ, và ngược lại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Khung `07:00–08:00`, nghỉ 30 phút. Đồng hồ giả, giờ trại UTC+7. Biến thể `PY` và `C`.

**Test_Data**

- (trong khung, đã hết nghỉ); (trong khung, chưa hết nghỉ); (ngoài khung, đã hết nghỉ); (ngoài khung, chưa hết nghỉ).

**Test_Steps**

1. Tính `WINDOW_COOLDOWN_OK` cho bốn tổ hợp.

**Expected_Result**

- Lần lượt 1, 0, 0, 0.

**Bằng chứng:** Báo cáo test của hai bản.

**Dọn dẹp:** Không cần.

<a id="tc-feed-0320"></a>

#### TC-FEED-03.20 · Biên hạn mức ngày

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- [V-11](../TEST-PLAN.md#v-11) và [V-12](../TEST-PLAN.md#v-12) đã được chốt. Hạn mức 100 g.

**Test_Data**

- Đã dùng 99,9 g; 100,0 g; 100,1 g. Lệnh xả 1 xung.

**Test_Steps**

1. Tính `QUOTA_OK` cho từng giá trị.

**Expected_Result**

- 100,1 → 0.
- 100,0 → CHƯA XÁC ĐỊNH, đề xuất 0 (đã hết hạn mức).
- 99,9 → CHƯA XÁC ĐỊNH, vì chưa rõ có cộng lượng sắp xả vào phép so hay không.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Không cần.

**Ghi chú:** [V-11](../TEST-PLAN.md#v-11), [V-12](../TEST-PLAN.md#v-12). Nếu chỉ so lượng đã dùng, một lệnh 20 xung có thể vượt hạn mức nhiều lần.

<a id="tc-feed-0321"></a>

#### TC-FEED-03.21 · Lệnh xả tay thiếu quyền bị từ chối

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;NFR-SEC-002 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Trạng thái `TS-ALLOW` cho `AO-A`.

**Test_Data**

- Không JWT; JWT của `TK-B` (chủ ao khác); JWT của năm vai trò nhân viên. Mỗi biến thể là một dòng CSV.

**Test_Steps**

1. Gửi `POST /ponds/{AO-A}/feeding/manual-pulses` với `{"pulses": 1}`.
2. Theo dõi topic `commands` trong 10 giây.

**Expected_Result**

- Không JWT: `401`. Các biến thể còn lại: `403`.
- 0 bản tin `FEEDER` ở mọi biến thể. Không có phiên cho ăn mới.

**Bằng chứng:** Phản hồi HTTP (che token); nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-0322"></a>

#### TC-FEED-03.22 · Ghi nhật ký phiên và hiển thị lý do khi bị chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;FR-DEV-001;UI-006 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | HYBRID | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Trạng thái `TS-ALLOW`, pH ép 9,1. Web mở màn hình cho ăn của `AO-A`.

**Test_Data**

- Bấm nút "Xả N xung" với N = 1.

**Test_Steps**

1. Bấm nút trên web.
2. Đọc phiên mới nhất trong CSDL và gọi `GET .../feeding/sessions`.

**Expected_Result**

- Web hiện lý do chặn liên quan tới pH, không hiện trạng thái đang xả.
- CSDL có 1 phiên mới: `truth_table_minterm` = 23, `end_reason` = `BLOCKED_SAFETY`, `pulses_dispensed` = 0.
- API trả phiên đó với `minterm` = 23, `endReason` = `BLOCKED_SAFETY`.
- Truy được hồ sơ an toàn `FULL` của lần chặn từ nhật ký.

**Bằng chứng:** Ảnh màn hình; phản hồi HTTP; dòng CSDL.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** [SRS:798](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L798) yêu cầu ghi hồ sơ an toàn vào nhật ký phiên, nhưng bảng `FEEDING_SESSIONS` ([SRS:1836](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1836)) không có cột này ([V-08](../TEST-PLAN.md#v-08)).

<a id="tc-feed-0323"></a>

#### TC-FEED-03.23 · Hai lệnh tay gửi đồng thời chỉ xả một phiên

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-03 |
| Requirement_IDs | FR-FEED-002;FR-DEV-001 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Trạng thái `TS-ALLOW`. [V-29](../TEST-PLAN.md#v-29) đã được chốt.

**Test_Data**

- Hai yêu cầu `{"pulses": 1}` gửi cách nhau dưới 50 ms, hai `Idempotency-Key` khác nhau. Lặp 20 lượt.

**Test_Steps**

1. Mỗi lượt: đưa về `TS-ALLOW`, gửi hai yêu cầu song song.
2. Đếm mã trả về và số xung.

**Expected_Result**

- Đề xuất: mỗi lượt có đúng một `202` và một `409`, tổng 1 xung. SRS chưa nói lệnh đến khi phiên khác đang chạy ([V-29](../TEST-PLAN.md#v-29)).
- Không lượt nào có 2 xung.

**Bằng chứng:** Báo cáo test; nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-04"></a>

### TC-FEED-04: Dữ liệu cảm biến cũ hoặc lỗi

Yêu cầu: `FR-FEED-002`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-0401"></a>

#### TC-FEED-04.01 · pH bị cũ khi kênh đang bật thì chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-04 |
| Requirement_IDs | FR-FEED-002 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương;Đoán lỗi |

**Preconditions**

- Hồ sơ `FULL`. Đồng hồ giả. Nhiệt độ vẫn được cập nhật đều. Bốn biến còn lại đạt.

**Test_Data**

- Mẫu pH cuối 7,2, cũ 10 phút.

**Test_Steps**

1. Nạp mẫu pH cuối, cho đồng hồ chạy thêm 10 phút, vẫn nạp nhiệt độ mới.
2. Gửi lệnh xả tay.

**Expected_Result**

- Trả `409`, `minterm` = 23, `reasons` = `["PH_NOT_OK"]`.
- 0 sự kiện `feeding.pulse.requested`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

**Ghi chú:** Dùng 10 phút vì ngưỡng "dữ liệu cũ" của cloud chưa có số ([V-13](../TEST-PLAN.md#v-13)).

<a id="tc-feed-0402"></a>

#### TC-FEED-04.02 · Nhiệt độ bị cũ khi kênh đang bật thì chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-04 |
| Requirement_IDs | FR-FEED-002 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương;Đoán lỗi |

**Preconditions**

- Hồ sơ `FULL`. Đồng hồ giả. pH vẫn được cập nhật đều. Bốn biến còn lại đạt.

**Test_Data**

- Mẫu nhiệt độ cuối 28,0, cũ 10 phút. pH vẫn mới.

**Test_Steps**

1. Nạp mẫu nhiệt độ cuối, cho đồng hồ chạy thêm 10 phút, vẫn nạp pH mới.
2. Gửi lệnh xả tay.

**Expected_Result**

- Trả `409`, `minterm` = 15, `reasons` = `["TEMP_NOT_OK"]`.
- 0 sự kiện `feeding.pulse.requested`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-0403"></a>

#### TC-FEED-04.03 · Biên 60 giây của mẫu đo trên STM32

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-04 |
| Requirement_IDs | FR-FEED-002;FR-DEV-004 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | UNIT | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Bản C chạy trên máy tính, đồng hồ giả. Hồ sơ `FULL`, các biến khác đạt.

**Test_Data**

- Tuổi mẫu pH: 59 giây, 60 giây, 61 giây. Làm lại với nhiệt độ.

**Test_Steps**

1. Với từng tuổi mẫu, gửi lệnh `FEEDER` `source` = `MANUAL`.

**Expected_Result**

- 59 và 60 giây: ACK `APPLIED`, 1 xung.
- 61 giây: ACK `REJECTED_LOCAL`, `localMinterm` = 23 (pH) hoặc 15 (nhiệt độ), 0 xung.

**Bằng chứng:** Báo cáo test bản C.

**Dọn dẹp:** Không cần.

**Ghi chú:** [SRS:1065](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1065) ghi "không cũ quá 60 giây", nên đúng 60 giây vẫn dùng được.

<a id="tc-feed-0404"></a>

#### TC-FEED-04.04 · Mất dữ liệu không tự đổi hồ sơ an toàn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-04 |
| Requirement_IDs | FR-FEED-002 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | INTEGRATION | Test_Type | SECURITY;RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Hồ sơ `FULL`, mặt nạ 2147483648. Đồng hồ giả.

**Test_Data**

- Ngừng nạp cả pH lẫn nhiệt độ trong 24 giờ.

**Test_Steps**

1. Cho đồng hồ chạy 24 giờ không có telemetry.
2. Đọc hồ sơ và mặt nạ.
3. Gửi lệnh xả tay trong khung giờ.

**Expected_Result**

- Hồ sơ vẫn `FULL`, mặt nạ vẫn 2147483648.
- Lệnh trả `409`, `minterm` = 7, `reasons` gồm `TEMP_NOT_OK` và `PH_NOT_OK`.
- Không có lệnh `SET_SAFETY_PARAMS` nào mang hồ sơ khác `FULL`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-0405"></a>

#### TC-FEED-04.05 · Kênh đã Disable có dữ liệu cũ vẫn không chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-04 |
| Requirement_IDs | FR-FEED-002 | Acceptance Criteria | FR-FEED-002: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- Kênh `TEMP` đã `Disable` có xác nhận, hồ sơ `NO_TEMP`. Các biến khác đạt.

**Test_Data**

- Mẫu nhiệt độ cuối cũ 10 phút.

**Test_Steps**

1. Gửi lệnh xả tay `{"pulses": 1}`.

**Expected_Result**

- Trả `202`, `minterm` = 15.
- Đúng 1 sự kiện `feeding.pulse.requested`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-0406"></a>

#### TC-FEED-04.06 · Ao chưa từng có telemetry thì chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-04 |
| Requirement_IDs | FR-FEED-002 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Ao mới tạo, hồ sơ `FULL`, `HS-02`, chưa có bản ghi telemetry nào.

**Test_Data**

- `{"pulses": 1}`.

**Test_Steps**

1. Gửi lệnh xả tay.

**Expected_Result**

- Trả `409`. `reasons` có `TEMP_NOT_OK` và `PH_NOT_OK`.
- 0 sự kiện `feeding.pulse.requested`. Không trả mã `5xx`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

**Ghi chú:** Không ghim `minterm` = 7, vì chưa rõ `PUMP_QUIET` nhận giá trị nào khi chưa có dữ liệu bơm ([V-04](../TEST-PLAN.md#v-04)).

<a id="tc-feed-0407"></a>

#### TC-FEED-04.07 · Dữ liệu đồng bộ bù không được coi là số đo mới

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-04 |
| Requirement_IDs | FR-FEED-002;FR-DEV-002 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Hồ sơ `FULL`. Mẫu pH trực tuyến gần nhất cũ 10 phút. Nhiệt độ vẫn mới.

**Test_Data**

- Sự kiện `device.telemetry.ingested`, `isOfflineSynced` = true, pH 7,2, `recordedAt` cũ 15 phút, nhận lúc này.

**Test_Steps**

1. Phát sự kiện trên.
2. Gửi lệnh xả tay.

**Expected_Result**

- Trả `409`, `minterm` = 23, `reasons` = `["PH_NOT_OK"]`.
- 0 sự kiện `feeding.pulse.requested`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-0408"></a>

#### TC-FEED-04.08 · Có số đo mới lại thì cho phép lại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-04 |
| Requirement_IDs | FR-FEED-002 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Hồ sơ `FULL`. Đồng hồ giả. Mẫu pH cuối 7,2 đã cũ 10 phút, nhiệt độ vẫn mới, bốn biến còn lại đạt. Lệnh xả tay đang bị chặn với `minterm` = 23.

**Test_Data**

- Một mẫu pH mới 7,2, `recordedAt` = thời điểm hiện tại.

**Test_Steps**

1. Nạp mẫu pH mới.
2. Gửi lệnh xả tay với `Idempotency-Key` mới.

**Expected_Result**

- Trả `202`, `minterm` = 31. Đúng 1 sự kiện `feeding.pulse.requested`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-0409"></a>

#### TC-FEED-04.09 · Đầu dò báo lỗi thì biến tương ứng bằng 0

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-04 |
| Requirement_IDs | FR-FEED-002;FR-DEV-004 | Acceptance Criteria | FR-FEED-002: AC4 |
| Test_Level | UNIT | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Bản C chạy trên máy tính. Hồ sơ `FULL`, các biến khác đạt.

**Test_Data**

- Cờ lỗi đầu dò pH; làm lại với đầu dò nhiệt độ. Mẫu cuối trước khi lỗi vẫn trong ngưỡng.

**Test_Steps**

1. Bật cờ lỗi, gửi lệnh `FEEDER` `source` = `MANUAL`.

**Expected_Result**

- ACK `REJECTED_LOCAL`; `localMinterm` = 23 khi lỗi pH, 15 khi lỗi nhiệt độ. 0 xung.

**Bằng chứng:** Báo cáo test bản C.

**Dọn dẹp:** Không cần.

<a id="tc-feed-14"></a>

### TC-FEED-14: Hồ sơ an toàn và mặt nạ

Yêu cầu: `FR-FEED-002`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-1401"></a>

#### TC-FEED-14.01 · Disable kênh TEMP có xác nhận chuyển hồ sơ sang NO_TEMP

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-14 |
| Requirement_IDs | FR-FEED-002;FR-POND-003 | Acceptance Criteria | FR-FEED-002: AC2 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Hồ sơ `FULL`. `GL-NODE` đang trực tuyến. [V-05](../TEST-PLAN.md#v-05) và [V-07](../TEST-PLAN.md#v-07) đã được chốt.

**Test_Data**

- Kênh `TEMP` của `AO-A`.

**Test_Steps**

1. Trên web, bấm `Disable` ở thẻ Nhiệt độ. Đọc nội dung hộp thoại.
2. Bấm xác nhận.
3. Đọc hồ sơ cho ăn (`GET .../feeding/profile`), topic `commands`, nhật ký kiểm toán.

**Expected_Result**

- Hộp thoại có chữ `NO_TEMP` và nói rõ không còn kiểm tra nhiệt độ trước khi xả.
- Hồ sơ là `NO_TEMP`, `allowedMintermMask` = 2147516416.
- Topic `commands` có 1 lệnh `SET_MASK` tắt bit TEMP và 1 lệnh `SET_SAFETY_PARAMS` với mặt nạ 2147516416.
- Có đúng 1 bản ghi kiểm toán `SAFETY_PROFILE_CHANGED` của `TK-A`.

**Bằng chứng:** Ảnh hộp thoại; phản hồi HTTP; nhật ký MQTT; dòng `identity_schema.audit_logs`.

**Dọn dẹp:** Bật lại kênh `TEMP`, xác nhận hồ sơ về `FULL`, rồi [TT-11](README.md#tt-11).

<a id="tc-feed-1402"></a>

#### TC-FEED-14.02 · Hủy hộp thoại Disable thì giữ hồ sơ FULL

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-14 |
| Requirement_IDs | FR-FEED-002;FR-POND-003 | Acceptance Criteria | FR-FEED-002: AC2 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Hồ sơ `FULL`, kênh `TEMP` đang đo.

**Test_Data**

- Kênh `TEMP` của `AO-A`.

**Test_Steps**

1. Bấm `Disable` ở thẻ Nhiệt độ, sau đó bấm hủy.
2. Đọc hồ sơ cho ăn, trạng thái kênh, topic `commands` trong 10 giây, nhật ký kiểm toán.

**Expected_Result**

- Kênh vẫn đang đo. Hồ sơ `FULL`, mặt nạ 2147483648.
- 0 lệnh `SET_MASK`, 0 lệnh `SET_SAFETY_PARAMS`, 0 bản ghi `SAFETY_PROFILE_CHANGED` mới.

**Bằng chứng:** Ảnh màn hình; phản hồi HTTP; nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1403"></a>

#### TC-FEED-14.03 · Gọi API Disable khi chưa xác nhận thì bị chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-14 |
| Requirement_IDs | FR-FEED-002;FR-POND-003 | Acceptance Criteria | FR-FEED-002: AC2 |
| Test_Level | INTEGRATION | Test_Type | SECURITY;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Hồ sơ `FULL`.

**Test_Data**

- `PATCH /ponds/{AO-A}/sensors/{kênh}` với `{"isSamplingEnabled": false}`. Kênh: `TEMP`, `PH`.

**Test_Steps**

1. Gửi yêu cầu trực tiếp, không kèm xác nhận.
2. Đọc hồ sơ cho ăn.

**Expected_Result**

- Trả `409` với cả hai kênh.
- Hồ sơ vẫn `FULL`, mặt nạ 2147483648. 0 sự kiện `pond.sensor-mask.changed`.

**Bằng chứng:** Phản hồi HTTP; nhật ký sự kiện.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Hợp đồng chưa có trường để gửi xác nhận ([V-07](../TEST-PLAN.md#v-07)). Ca này chỉ kiểm nhánh chưa xác nhận.

<a id="tc-feed-1404"></a>

#### TC-FEED-14.04 · Chuyển qua đủ bốn hồ sơ rồi về FULL

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-14 |
| Requirement_IDs | FR-FEED-002 | Acceptance Criteria | FR-FEED-002: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Hồ sơ `FULL`. Phát được sự kiện `pond.sensor-mask.changed`.

**Test_Data**

- Chuỗi: tắt TEMP → tắt PH → bật TEMP → bật PH.

**Test_Steps**

1. Phát từng sự kiện theo thứ tự. Sau mỗi sự kiện đọc `safety_profile`, `allowed_minterm_mask`.
2. Phát lại sự kiện cuối với cùng `eventId`.

**Expected_Result**

- Lần lượt: `NO_TEMP`/2147516416; `NO_TEMP_NO_PH`/2155905152; `NO_PH`/2155872256; `FULL`/2147483648.
- Bước 2 không làm đổi hồ sơ và không tạo thêm yêu cầu đồng bộ tham số.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-1405"></a>

#### TC-FEED-14.05 · Disable kênh TDS hoặc LEVEL không đổi hồ sơ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-14 |
| Requirement_IDs | FR-FEED-002;FR-POND-003 | Acceptance Criteria | FR-FEED-002: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Hồ sơ `FULL`.

**Test_Data**

- `PATCH /ponds/{AO-A}/sensors/{kênh}` với `{"isSamplingEnabled": false}`. Kênh: `TDS`, `LEVEL`.

**Test_Steps**

1. Gửi yêu cầu.
2. Đọc hồ sơ cho ăn sau 5 giây.

**Expected_Result**

- Trả `200`, không yêu cầu xác nhận.
- Hồ sơ vẫn `FULL`, mặt nạ 2147483648.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Bật lại kênh, [TT-11](README.md#tt-11).

<a id="tc-feed-1406"></a>

#### TC-FEED-14.06 · Ẩn thẻ TEMP không đổi hồ sơ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-14 |
| Requirement_IDs | FR-FEED-002;FR-POND-003 | Acceptance Criteria | FR-FEED-002: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Hồ sơ `FULL`.

**Test_Data**

- `PATCH /ponds/{AO-A}/sensors/TEMP` với `{"isHidden": true}`.

**Test_Steps**

1. Gửi yêu cầu.
2. Đọc hồ sơ cho ăn.
3. Ép nhiệt độ 35,0 ([TT-03](README.md#tt-03)), gửi lệnh xả tay.

**Expected_Result**

- Bước 1 trả `200`. Hồ sơ vẫn `FULL`.
- Bước 3 trả `409`, `minterm` = 15.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Hiện lại thẻ, [TT-11](README.md#tt-11).

<a id="tc-feed-1407"></a>

#### TC-FEED-14.07 · Tổ hợp m15 được xả ở NO_TEMP và bị chặn ở FULL

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-14 |
| Requirement_IDs | FR-FEED-002 | Acceptance Criteria | FR-FEED-002: AC2 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `TS-ALLOW`, nhiệt độ ép 35,0 °C. [V-07](../TEST-PLAN.md#v-07) đã được chốt để đổi được hồ sơ qua API.

**Test_Data**

- Lượt 1: hồ sơ `FULL`. Lượt 2: hồ sơ `NO_TEMP`.

**Test_Steps**

1. Lượt 1: gửi lệnh xả tay.
2. Chuyển hồ sơ sang `NO_TEMP` có xác nhận.
3. Lượt 2: gửi lệnh xả tay với `Idempotency-Key` mới.

**Expected_Result**

- Lượt 1: `409`, `minterm` = 15, 0 xung.
- Lượt 2: `202`, `minterm` = 15, 1 xung.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT.

**Dọn dẹp:** Bật lại kênh `TEMP`, [TT-11](README.md#tt-11).

<a id="tc-feed-1408"></a>

#### TC-FEED-14.08 · Cloud từ chối mặt nạ có bit ngoài 0x80808080

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-14 |
| Requirement_IDs | FR-FEED-002;CON-ARCH-002 | Acceptance Criteria | FR-FEED-002: AC3 |
| Test_Level | UNIT | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên;Đoán lỗi |

**Preconditions**

- Mặt nạ hiện tại 2147483648. Gọi được hàm kiểm mặt nạ (`MintermMaskBuilder.validate`).

**Test_Data**

- `0x80000001`, `0x00000001`, `0x80808081`, `0xFFFFFFFF`, `0x7F7F7F7F`.

**Test_Steps**

1. Đưa từng mặt nạ vào hàm kiểm, sau đó đọc mặt nạ hiện tại.

**Expected_Result**

- Cả năm bị từ chối kèm lỗi cấu hình.
- Mặt nạ hiện tại vẫn 2147483648.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Không cần.

<a id="tc-feed-1409"></a>

#### TC-FEED-14.09 · STM32 từ chối mặt nạ sai và giữ mặt nạ cũ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-14 |
| Requirement_IDs | FR-FEED-002;FR-DEV-004;CON-ARCH-002 | Acceptance Criteria | FR-FEED-002: AC3 |
| Test_Level | UNIT | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi;Chuyển trạng thái |

**Preconditions**

- Bản C chạy trên máy tính. Flash giả đang lưu mặt nạ 2147483648.

**Test_Data**

- `SET_SAFETY_PARAMS` với mặt nạ `0x80000001`, `0x80808081`, `0xFFFFFFFF`.

**Test_Steps**

1. Gửi từng lệnh.
2. Đọc mặt nạ trong Flash giả.
3. Gửi lệnh `FEEDER` `source` = `MANUAL` khi mọi biến đều bằng 0.

**Expected_Result**

- ACK `REJECTED_LOCAL`, `detail` = `INVALID_MASK`.
- Flash vẫn giữ 2147483648.
- Bước 3: ACK `REJECTED_LOCAL`, `localMinterm` = 0, 0 xung.

**Bằng chứng:** Báo cáo test bản C.

**Dọn dẹp:** Không cần.

**Ghi chú:** Phép thử gửi mặt nạ sai xuống bo mạch thật nằm ở nhóm DEV (`TC-DEV-07` đến `TC-DEV-09`).

<a id="tc-feed-1410"></a>

#### TC-FEED-14.10 · Mặt nạ là tập con nhưng không thuộc bốn hồ sơ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-14 |
| Requirement_IDs | FR-FEED-002;CON-ARCH-002 | Acceptance Criteria | FR-FEED-002: AC3 |
| Test_Level | UNIT | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 5 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- [V-02](../TEST-PLAN.md#v-02) đã được chốt. Biến thể `PY` và `C`.

**Test_Data**

- `0x00000000`, `0x00000080`, `0x00808080`.

**Test_Steps**

1. Đưa từng mặt nạ vào hàm kiểm của từng bản.

**Expected_Result**

- CHƯA XÁC ĐỊNH. SRS cho mọi tập con của `0x80808080`; [asyncapi:583](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L583) chỉ cho 4 giá trị. Đề xuất từ chối cả ba.
- Hai bản phải cho cùng kết quả.

**Bằng chứng:** Báo cáo test của hai bản.

**Dọn dẹp:** Không cần.

**Ghi chú:** [V-02](../TEST-PLAN.md#v-02).

<a id="tc-feed-05"></a>

### TC-FEED-05: Cá đói: mồi thử đạt

Yêu cầu: `FR-FEED-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-0501"></a>

#### TC-FEED-05.01 · Cá ăn mồi thử thì chuyển sang bữa chính

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-05 |
| Requirement_IDs | FR-FEED-003 | Acceptance Criteria | FR-FEED-003: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Cổng an toàn cho phép (`k` = 31). Bộ nhận diện giả `GL-CV`. Kết quả xung giả trả `APPLIED`.

**Test_Data**

- `microBaitPulseMs` = 500, `mainPulseMs` = 1000.
- Kịch bản `GL-CV`: tụ đàn 0,8 → sau mồi thử còn 0 viên dư, tụ đàn 0,8.

**Test_Steps**

1. Kích hoạt chu trình `ADAPTIVE`.
2. Đọc các sự kiện `feeding.pulse.requested` theo thứ tự.
3. Đọc phiên cho ăn.

**Expected_Result**

- Sự kiện 1: `source` = `ADAPTIVE`, `pulseMs` = 500, `count` = 1.
- Sau kết quả mồi thử, có sự kiện 2 với `pulseMs` = 1000, cùng `sessionId`, khác `commandId`.
- Phiên có `micro_bait_passed` = true.

**Bằng chứng:** Báo cáo test; danh sách sự kiện.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-0502"></a>

#### TC-FEED-05.02 · Chạy trọn bữa thích ứng bằng video cá đói quay sẵn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-05 |
| Requirement_IDs | FR-FEED-003 | Acceptance Criteria | FR-FEED-003: AC2 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | HYBRID | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Video quay sẵn `VD-DOI` phát qua camera giả ([TT-10](README.md#tt-10)). `GL-NODE` trả ACK thành công. [V-06](../TEST-PLAN.md#v-06) đã chốt cách bật chế độ thích ứng.
- `TS-ALLOW` cho `AO-A`.

**Test_Data**

- `VD-DOI`: cá tụ vùng ăn, mồi thử bị ăn hết. Có bảng đánh dấu thời điểm và số viên do người xem lập trước.

**Test_Steps**

1. Phát `VD-DOI`, kích hoạt chu trình thích ứng ([TT-14](README.md#tt-14)).
2. Theo dõi topic `commands` tới khi phiên kết thúc.
3. Đọc phiên cho ăn.

**Expected_Result**

- Lệnh `FEEDER` đầu tiên có `pulseMs` = 500, `count` = 1.
- Có ít nhất 1 lệnh bữa chính sau lệnh mồi thử.
- Phiên có `schooling_score` khác rỗng, `micro_bait_passed` = true, `pulses_dispensed` bằng số xung `GL-NODE` ghi.

**Bằng chứng:** Video đã dùng (tên, mã băm); nhật ký MQTT; dòng CSDL.

**Dọn dẹp:** Dừng camera giả, [TT-11](README.md#tt-11).

<a id="tc-feed-0503"></a>

#### TC-FEED-05.03 · Bể thật: cá đói ăn mồi thử, vào bữa chính

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-05 |
| Requirement_IDs | FR-FEED-003 | Acceptance Criteria | FR-FEED-003: AC2 |
| Test_Level | ACCEPTANCE | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | QA (MT-4) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

> **Cảnh báo an toàn.** Bể cá thật và điện gần nước. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Đã chạy xong và kết luận TC-FEED-05.01, 05.02, 09.01, 09.06.
- Cá khỏe, đã quen bể. Lần ăn trước theo lịch nuôi bình thường, không bỏ đói quá lịch của người chăm cá.
- Camera C222 nhìn thẳng từ trên xuống, thấy rõ đáy vùng ăn. Bơm tắt ≥ 120 giây.
- [V-06](../TEST-PLAN.md#v-06) đã chốt cách bật chế độ thích ứng.

**Test_Data**

- Cám chìm. Hạn mức bữa thử do người chăm cá quyết định và ghi vào biên bản.

**Test_Steps**

1. Kích hoạt chu trình thích ứng ([TT-14](README.md#tt-14)).
2. Quan sát mồi thử và phản ứng của cá. Đếm viên còn ở đáy bằng mắt.
3. Theo dõi tới khi bữa kết thúc, đọc phiên cho ăn.

**Expected_Result**

- Máy nhả mồi thử trước, sau đó mới có xung bữa chính.
- `micro_bait_passed` = true. Số xung trong phiên bằng số lần máy chạy đếm được trên video.
- Lượng xả không vượt hạn mức đã ghi.

**Bằng chứng:** Video quay cả bể và máy cho ăn; ảnh chụp màn hình; dòng CSDL; biên bản có số viên đếm tay.

**Dọn dẹp:** [TT-13](README.md#tt-13).

<a id="tc-feed-0504"></a>

#### TC-FEED-05.04 · Biên ngưỡng tụ đàn để bắt đầu thử mồi

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-05 |
| Requirement_IDs | FR-FEED-003 | Acceptance Criteria | FR-FEED-003: AC2 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Ngưỡng bắt đầu = 0,5 (`CAL-002`). Cổng an toàn cho phép.

**Test_Data**

- `schooling_score` lần lượt 0,49; 0,50; 0,51.

**Test_Steps**

1. Kích hoạt chu trình với từng điểm số.

**Expected_Result**

- 0,49: 0 sự kiện `feeding.pulse.requested`.
- 0,50 và 0,51: đúng 1 sự kiện mồi thử.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Không cần.

**Ghi chú:** Số 0,5 là mức khởi điểm trong [SRS:2883](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L2883), chưa đo trên bể.

<a id="tc-feed-0505"></a>

#### TC-FEED-05.05 · Biên số viên mồi thử còn lại

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-05 |
| Requirement_IDs | FR-FEED-003 | Acceptance Criteria | FR-FEED-003: AC2 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Mồi thử đạt khi còn tối đa 1 viên (`CAL-002`). Mức nền 0 viên. Cá vẫn tụ.

**Test_Data**

- Số viên còn lại: 0; 1; 2.

**Test_Steps**

1. Chạy bước xác nhận mồi thử với từng giá trị.

**Expected_Result**

- 0 và 1: chuyển sang bữa chính.
- 2: hủy chu trình, `end_reason` = `NO_APPETITE`, không có xung bữa chính.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Không cần.

<a id="tc-feed-0506"></a>

#### TC-FEED-05.06 · Bo mạch từ chối mồi thử thì dừng chu trình

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-05 |
| Requirement_IDs | FR-FEED-003;FR-FEED-004;FR-DEV-004 | Acceptance Criteria | FR-FEED-003: AC2 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Cổng cloud cho phép. `GL-CV` báo tụ đàn 0,8.

**Test_Data**

- Kết quả mồi thử: `status` = `REJECTED_LOCAL`, `pulsesDone` = 0, `localMinterm` = 23.

**Test_Steps**

1. Kích hoạt chu trình, trả kết quả trên cho lệnh mồi thử.
2. Theo dõi sự kiện trong 60 giây theo đồng hồ giả, đọc phiên.

**Expected_Result**

- Chỉ có 1 sự kiện `feeding.pulse.requested`.
- Phiên có `end_reason` = `BLOCKED_LOCAL`, `pulses_dispensed` = 0. Lượng đã dùng không đổi.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

**Ghi chú:** Có bật thời gian nghỉ hay không: [V-09](../TEST-PLAN.md#v-09). Ca này chỉ ghi lại, chưa kết luận.

<a id="tc-feed-0507"></a>

#### TC-FEED-05.07 · Đối chiếu số viên mô hình đếm với số viên người đếm

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-05 |
| Requirement_IDs | FR-FEED-003;FR-FEED-004;NFR-PERF-002 | Acceptance Criteria | FR-FEED-003: AC1,AC2 |
| Test_Level | INTEGRATION | Test_Type | PERFORMANCE;FUNCTIONAL |
| Execution_Mode | HYBRID | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Tập ảnh `DS-CAM` tối thiểu 100 khung, chưa dùng để huấn luyện, hai người đếm độc lập. [V-28](../TEST-PLAN.md#v-28) đã chốt chỉ tiêu.

**Test_Data**

- Khung hình có 0, 1–3 và trên 3 viên cám chìm; có và không có cá che.

**Test_Steps**

1. Chạy mô hình trên toàn bộ tập.
2. Tính sai lệch số viên từng khung và thời gian suy luận từng khung.

**Expected_Result**

- Thời gian suy luận: dưới 200 ms mỗi khung (NFR-PERF-002).
- Chỉ tiêu độ chính xác đếm: CHƯA XÁC ĐỊNH. SRS không có số ([V-28](../TEST-PLAN.md#v-28)).

**Bằng chứng:** Bảng kết quả từng khung; phiên bản mô hình; mã băm tập ảnh.

**Dọn dẹp:** Không cần.

<a id="tc-feed-06"></a>

### TC-FEED-06: Cá không ăn: hủy chu trình

Yêu cầu: `FR-FEED-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-0601"></a>

#### TC-FEED-06.01 · Cá chưa tụ đàn thì hoãn, không nhả mồi thử

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-06 |
| Requirement_IDs | FR-FEED-003 | Acceptance Criteria | FR-FEED-003: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Cổng an toàn cho phép. `GL-CV` sẵn sàng.

**Test_Data**

- Kịch bản `GL-CV`: tụ đàn 0,1 trong cả cửa sổ quan sát.

**Test_Steps**

1. Kích hoạt chu trình thích ứng.
2. Chờ hết cửa sổ quan sát, đọc sự kiện.
3. Ngay sau đó gửi lệnh xả tay.

**Expected_Result**

- 0 sự kiện `feeding.pulse.requested` có `source` = `ADAPTIVE`.
- Bước 3 trả `202`, chứng tỏ thời gian nghỉ không bị bật.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

**Ghi chú:** Theo máy trạng thái [SRS:1976](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1976): tụ đàn thấp quay về chờ, không vào `Cooldown_Lock`.

<a id="tc-feed-0602"></a>

#### TC-FEED-06.02 · Cá bỏ qua mồi thử thì hủy, không có bữa chính

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-06 |
| Requirement_IDs | FR-FEED-003 | Acceptance Criteria | FR-FEED-003: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Cổng an toàn cho phép. Kết quả xung giả trả `APPLIED`.

**Test_Data**

- Kịch bản `GL-CV`: tụ đàn 0,8 → sau mồi thử còn 5 viên ở đáy, tụ đàn 0,1.

**Test_Steps**

1. Kích hoạt chu trình thích ứng.
2. Chờ phiên kết thúc, đọc sự kiện và phiên.
3. Gửi lệnh xả tay ngay sau đó.

**Expected_Result**

- Đúng 1 sự kiện xung, `pulseMs` = 500. 0 xung bữa chính.
- Phiên có `end_reason` = `NO_APPETITE`, `micro_bait_passed` = false, `pulses_dispensed` = 1.
- Bước 3 trả `409`, `reasons` = `["OUTSIDE_WINDOW_OR_COOLDOWN"]`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-0603"></a>

#### TC-FEED-06.03 · Mười lượt cá bơi ngang không ăn đều bị hủy

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-06 |
| Requirement_IDs | FR-FEED-003 | Acceptance Criteria | FR-FEED-003: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL;RELIABILITY |
| Execution_Mode | HYBRID | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- 10 đoạn video khác nhau trong bộ `VD-NO`: cá bơi ngang vùng ăn, không ăn mồi. Camera giả ([TT-10](README.md#tt-10)). [V-06](../TEST-PLAN.md#v-06) đã chốt cách bật chế độ thích ứng.

**Test_Data**

- 10 đoạn, mỗi đoạn một lượt. Mỗi lượt đưa về `TS-ALLOW`.

**Test_Steps**

1. Phát từng đoạn, kích hoạt chu trình ([TT-14](README.md#tt-14)).
2. Ghi số xung và lý do kết thúc từng lượt.

**Expected_Result**

- 10/10 lượt không có xung bữa chính.
- Mỗi lượt có 0 xung (chưa tụ đàn) hoặc đúng 1 xung mồi thử với `NO_APPETITE`.

**Bằng chứng:** Bảng 10 lượt; nhật ký MQTT; mã băm video.

**Dọn dẹp:** Dừng camera giả, [TT-11](README.md#tt-11).

**Ghi chú:** Con số 10 lượt do kế hoạch chọn để kiểm chữ "100%" trong [SRS:844](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L844).

<a id="tc-feed-0604"></a>

#### TC-FEED-06.04 · Bể thật: cá no bỏ qua mồi thử

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-06 |
| Requirement_IDs | FR-FEED-003 | Acceptance Criteria | FR-FEED-003: AC1 |
| Test_Level | ACCEPTANCE | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | QA (MT-4) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

> **Cảnh báo an toàn.** Bể cá thật và điện gần nước. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Đã chạy TC-FEED-06.02 và 09.06. Cá vừa ăn đủ bữa trước đó theo xác nhận của người chăm cá.
- Thời gian nghỉ 30 phút, đã hết nghỉ kể từ bữa trước. [V-06](../TEST-PLAN.md#v-06) đã chốt cách bật chế độ thích ứng.

**Test_Data**

- Cám chìm, 1 xung mồi thử 500 ms.

**Test_Steps**

1. Kích hoạt chu trình thích ứng ([TT-14](README.md#tt-14)).
2. Quan sát đáy vùng ăn, đếm viên còn lại.
3. Đọc phiên cho ăn.

**Expected_Result**

- Máy chạy tối đa 1 xung. Không có xung bữa chính.
- Phiên kết thúc với `NO_APPETITE`, hoặc chưa phát mồi thử vì cá không tụ.

**Bằng chứng:** Video; dòng CSDL; biên bản đếm viên.

**Dọn dẹp:** [TT-13](README.md#tt-13).

<a id="tc-feed-0605"></a>

#### TC-FEED-06.05 · Máy cho ăn không nhả mồi thì hủy chu trình

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-06 |
| Requirement_IDs | FR-FEED-003 | Acceptance Criteria | FR-FEED-003: AC3 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Cổng an toàn cho phép. Kết quả xung giả trả `APPLIED` (bo mạch tưởng đã xả).

**Test_Data**

- Kịch bản `GL-CV`: tụ đàn 0,8 → sau mồi thử 0 viên, tụ đàn 0,1.

**Test_Steps**

1. Kích hoạt chu trình, chờ kết thúc, đọc sự kiện và phiên.

**Expected_Result**

- Đúng 1 xung mồi thử, 0 xung bữa chính.
- Phiên không có `micro_bait_passed` = true.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

**Ghi chú:** SRS chưa nói `end_reason` cho trường hợp này ([V-08](../TEST-PLAN.md#v-08)).

<a id="tc-feed-0606"></a>

#### TC-FEED-06.06 · Viên cám có sẵn dưới đáy được trừ ra

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-06 |
| Requirement_IDs | FR-FEED-003 | Acceptance Criteria | FR-FEED-003: AC2 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Ngưỡng mồi thử: còn tối đa 1 viên.

**Test_Data**

- Mức nền 4 viên. Sau mồi thử đếm được: 5 viên; 6 viên. Cá vẫn tụ.

**Test_Steps**

1. Chạy bước xác nhận mồi thử với từng giá trị.

**Expected_Result**

- 5 viên (dư 1): chuyển sang bữa chính.
- 6 viên (dư 2): hủy, `NO_APPETITE`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Không cần.

<a id="tc-feed-07"></a>

### TC-FEED-07: Mất hình camera

Yêu cầu: `FR-FEED-003`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-0701"></a>

#### TC-FEED-07.01 · Mất camera trước khi đánh giá thì không xả

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-07 |
| Requirement_IDs | FR-FEED-003 | Acceptance Criteria | FR-FEED-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `TS-ALLOW`. Camera giả đang tắt. [V-06](../TEST-PLAN.md#v-06) đã chốt cách bật chế độ thích ứng.

**Test_Data**

- Không có luồng RTSP cho `AO-A`.

**Test_Steps**

1. Kích hoạt chu trình thích ứng ([TT-14](README.md#tt-14)).
2. Đếm xung trong 60 giây.
3. Đọc phiên và thông báo của `TK-A`.

**Expected_Result**

- 0 bản tin `FEEDER`.
- Người nuôi nhận thông báo lỗi camera.
- Phiên có `end_reason` = `CAMERA_ERROR`.

**Bằng chứng:** Nhật ký MQTT; dòng CSDL; ảnh thông báo.

**Dọn dẹp:** Bật lại camera giả, [TT-11](README.md#tt-11).

<a id="tc-feed-0702"></a>

#### TC-FEED-07.02 · Hình tối hoặc bị che thì không xả

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-07 |
| Requirement_IDs | FR-FEED-003 | Acceptance Criteria | FR-FEED-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương;Đoán lỗi |

**Preconditions**

- Cổng an toàn cho phép. Dùng bộ kiểm chất lượng hình thật, không dùng `GL-CV` cho bước này.

**Test_Data**

- Khung đen hoàn toàn; khung một màu do vật che ống kính; khung đóng băng (một hình lặp lại suốt cửa sổ).

**Test_Steps**

1. Đưa từng loại khung hình vào suốt cửa sổ quan sát, kích hoạt chu trình.

**Expected_Result**

- Cả ba loại: 0 sự kiện `feeding.pulse.requested`, phiên kết thúc và có báo lỗi camera.

**Bằng chứng:** Báo cáo test; ảnh mẫu đã dùng.

**Dọn dẹp:** Hủy container tạm.

**Ghi chú:** Khung đóng băng là ca đoán lỗi, SRS chỉ nêu "che khuất/tối đen bất thường" ([SRS:841](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L841)).

<a id="tc-feed-0703"></a>

#### TC-FEED-07.03 · Mất camera trong lúc chờ kết quả mồi thử thì không vào bữa chính

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-07 |
| Requirement_IDs | FR-FEED-003 | Acceptance Criteria | FR-FEED-003: Quy tắc |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Cổng an toàn cho phép. Kết quả xung giả trả `APPLIED`.

**Test_Data**

- Kịch bản `GL-CV`: tụ đàn 0,8 → mất luồng ngay sau xung mồi thử.

**Test_Steps**

1. Kích hoạt chu trình, chờ 60 giây theo đồng hồ giả.
2. Đọc sự kiện và phiên.

**Expected_Result**

- Đúng 1 xung (mồi thử). 0 xung bữa chính.
- Phiên đã kết thúc, `pulses_dispensed` = 1.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-0704"></a>

#### TC-FEED-07.04 · Mất camera không chặn lệnh tay

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-07 |
| Requirement_IDs | FR-FEED-003;FR-DEV-001 | Acceptance Criteria | FR-FEED-003: Quy tắc |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `TS-ALLOW`. Camera giả đang tắt.

**Test_Data**

- `{"pulses": 1}`.

**Test_Steps**

1. Gửi lệnh xả tay cho `AO-A`.

**Expected_Result**

- Trả `202`, `minterm` = 31, đúng 1 xung.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Lệnh tay và hẹn giờ bỏ qua bước camera ([SRS:969](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L969), [SRS:1970](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1970)).

<a id="tc-feed-0705"></a>

#### TC-FEED-07.05 · Bể thật: rút nguồn camera khi chu trình đang chạy

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-07 |
| Requirement_IDs | FR-FEED-003 | Acceptance Criteria | FR-FEED-003: Quy tắc |
| Test_Level | ACCEPTANCE | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | QA (MT-4) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Bể cá thật và điện gần nước. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Đã chạy TC-FEED-07.01 đến 07.03. Người thứ hai đứng cạnh adapter 2 của máy cho ăn. [V-06](../TEST-PLAN.md#v-06) đã chốt cách bật chế độ thích ứng.

**Test_Data**

- Rút adapter camera C222 ngay sau khi máy nhả mồi thử.

**Test_Steps**

1. Kích hoạt chu trình thích ứng ([TT-14](README.md#tt-14)), chờ nhả mồi thử.
2. Rút nguồn camera, ghi giờ.
3. Theo dõi máy cho ăn 2 phút.

**Expected_Result**

- Máy không chạy thêm xung nào sau khi mất camera.
- Web báo lỗi camera; thời gian từ lúc rút tới lúc báo được ghi lại (chưa có ngưỡng, [V-13](../TEST-PLAN.md#v-13)).

**Bằng chứng:** Video thấy cả đồng hồ, camera và máy cho ăn; dòng CSDL.

**Dọn dẹp:** Cắm lại camera, [TT-13](README.md#tt-13).

<a id="tc-feed-08"></a>

### TC-FEED-08: Bữa chính theo xung và ngắt sớm

Yêu cầu: `FR-FEED-004`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-0801"></a>

#### TC-FEED-08.01 · Bữa chính xả từng xung ngắt quãng đúng cấu hình

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-08 |
| Requirement_IDs | FR-FEED-004 | Acceptance Criteria | FR-FEED-004: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Mồi thử đã đạt. Kết quả xung giả trả `APPLIED`. Khoảng nghỉ giữa hai xung cấu hình trong test là 15 giây, đồng hồ giả.

**Test_Data**

- `mainPulseMs` = 1000. `GL-CV`: cá tụ 0,8 và 0 viên dư trong 3 lượt, sau đó tản (0,1).

**Test_Steps**

1. Chạy bữa chính.
2. Ghi thời điểm, `commandId`, `count`, `pulseMs` của từng sự kiện.

**Expected_Result**

- Đúng 3 sự kiện bữa chính, mỗi sự kiện `count` = 1, `pulseMs` = 1000, `commandId` khác nhau, cùng `sessionId`.
- Khoảng cách giữa hai sự kiện liên tiếp ≥ 15 giây.
- Không có sự kiện nào phát trước khi có kết quả của xung trước.

**Bằng chứng:** Báo cáo test; danh sách sự kiện có thời gian.

**Dọn dẹp:** Hủy container tạm.

**Ghi chú:** 15 giây là mức khởi điểm trong [SRS:2886](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L2886), chưa đo trên bể.

<a id="tc-feed-0802"></a>

#### TC-FEED-08.02 · Cá tản khỏi vùng ăn thì dừng trong chu kỳ hiện hành

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-08 |
| Requirement_IDs | FR-FEED-004 | Acceptance Criteria | FR-FEED-004: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Mồi thử đã đạt. Kết quả xung giả trả `APPLIED`. Khoảng nghỉ giữa hai xung cấu hình trong test là 15 giây, đồng hồ giả.

**Test_Data**

- `GL-CV`: sau xung bữa chính thứ 2, tụ đàn 0,1, 0 viên dư.

**Test_Steps**

1. Chạy bữa chính, đọc sự kiện và phiên.

**Expected_Result**

- Đúng 2 xung bữa chính, không có xung thứ 3.
- Phiên có `end_reason` = `EARLY_SATIATION`, `pulses_dispensed` = 3 (gồm mồi thử).

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-0803"></a>

#### TC-FEED-08.03 · Cám dư tích tụ ở đáy vùng ăn thì dừng trong chu kỳ hiện hành

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-08 |
| Requirement_IDs | FR-FEED-004 | Acceptance Criteria | FR-FEED-004: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Mồi thử đã đạt. Kết quả xung giả trả `APPLIED`. Khoảng nghỉ giữa hai xung cấu hình trong test là 15 giây, đồng hồ giả.

**Test_Data**

- `GL-CV`: sau xung bữa chính thứ 2, tụ đàn vẫn 0,8 nhưng có 10 viên dư ở đáy.

**Test_Steps**

1. Chạy bữa chính, đọc sự kiện và phiên.

**Expected_Result**

- Đúng 2 xung bữa chính, không có xung thứ 3.
- Phiên có `end_reason` = `EARLY_SATIATION`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

**Ghi chú:** Cám chìm, nên "tích tụ" tính ở đáy vùng ăn ([SRS:865](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L865)).

<a id="tc-feed-0804"></a>

#### TC-FEED-08.04 · Biên ngưỡng duy trì tụ đàn và số viên dư

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-08 |
| Requirement_IDs | FR-FEED-004 | Acceptance Criteria | FR-FEED-004: AC2 |
| Test_Level | UNIT | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Ngắt khi tụ đàn < 0,3 hoặc dư từ 3 viên (`CAL-002`). Mức nền 0 viên.

**Test_Data**

- (0,29; 0 viên), (0,30; 0 viên), (0,8; 2 viên), (0,8; 3 viên).

**Test_Steps**

1. Chạy bước đánh giá sau xung với từng cặp.

**Expected_Result**

- Lần lượt: dừng, tiếp tục, tiếp tục, dừng.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Không cần.

<a id="tc-feed-0805"></a>

#### TC-FEED-08.05 · Chạm hạn mức ngày giữa bữa thì dừng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-08 |
| Requirement_IDs | FR-FEED-004 | Acceptance Criteria | FR-FEED-004: AC2 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- [V-12](../TEST-PLAN.md#v-12) đã chốt hệ số quy đổi xung sang gam. Cá luôn tụ, không có cám dư.

**Test_Data**

- Hạn mức 100 g. Hệ số dùng trong test: mỗi xung bữa chính 10 g, mồi thử 0 g. Đã dùng 80 g.

**Test_Steps**

1. Chạy bữa chính tới khi dừng.

**Expected_Result**

- Đúng 2 xung bữa chính. Lượng đã dùng = 100 g, không vượt.
- Phiên đã kết thúc. `end_reason`: CHƯA XÁC ĐỊNH, SRS gọi chung là `EARLY_SATIATION_SHUTOFF` ([V-08](../TEST-PLAN.md#v-08)).

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

**Ghi chú:** Hệ số 10 g mỗi xung là dữ liệu giả của test, không phải số của sản phẩm.

<a id="tc-feed-0806"></a>

#### TC-FEED-08.06 · pH vượt ngưỡng giữa bữa thì không phát xung tiếp

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-08 |
| Requirement_IDs | FR-FEED-004;FR-FEED-002 | Acceptance Criteria | FR-FEED-004: AC2 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái;Đoán lỗi |

**Preconditions**

- Bữa chính đang chạy, đã xong xung thứ 1. Cá vẫn tụ, không có cám dư.

**Test_Data**

- Telemetry mới: pH 9,1.

**Test_Steps**

1. Nạp telemetry trong khoảng nghỉ sau xung thứ 1.
2. Theo dõi sự kiện trong 60 giây theo đồng hồ giả.

**Expected_Result**

- Không có xung bữa chính thứ 2. Phiên đã kết thúc.
- Minterm 23 được ghi trong nhật ký lần kiểm lại.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

**Ghi chú:** `end_reason` cho trường hợp này chưa rõ ([V-08](../TEST-PLAN.md#v-08)).

<a id="tc-feed-0807"></a>

#### TC-FEED-08.07 · Bo mạch từ chối giữa bữa thì dừng và không trừ hạn mức

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-08 |
| Requirement_IDs | FR-FEED-004;FR-DEV-001;FR-DEV-004 | Acceptance Criteria | FR-FEED-004: AC2 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Bữa chính đang chạy, xung thứ 1 đã `APPLIED`.

**Test_Data**

- Kết quả xung thứ 2: `REJECTED_LOCAL`, `pulsesDone` = 0, `localMinterm` = 27.

**Test_Steps**

1. Trả kết quả trên cho xung thứ 2.
2. Theo dõi sự kiện trong 60 giây, đọc phiên và lượng đã dùng.

**Expected_Result**

- Không có xung thứ 3. Phiên có `end_reason` = `BLOCKED_LOCAL`.
- Lượng đã dùng chỉ gồm các xung đã `APPLIED`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-0808"></a>

#### TC-FEED-08.08 · Bấm dừng khẩn cấp giữa bữa thì không còn xung nào

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-08 |
| Requirement_IDs | FR-FEED-004;UI-006 | Acceptance Criteria | FR-FEED-004: AC2 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- [V-06](../TEST-PLAN.md#v-06) và [V-08](../TEST-PLAN.md#v-08) đã được chốt. Bữa thích ứng đang chạy bằng video `VD-DOI`.

**Test_Data**

- Nút dừng trên web của `TK-A`.

**Test_Steps**

1. Chờ xong xung bữa chính thứ 1, bấm dừng.
2. Đếm xung trong 2 phút sau khi bấm.

**Expected_Result**

- 0 lệnh `FEEDER` mới sau khi yêu cầu dừng được máy chủ nhận.
- Phiên kết thúc và ghi rõ do người dùng dừng.

**Bằng chứng:** Video màn hình; nhật ký MQTT có thời gian.

**Dọn dẹp:** Dừng camera giả, [TT-11](README.md#tt-11).

**Ghi chú:** Hợp đồng chưa có endpoint dừng bữa ([V-06](../TEST-PLAN.md#v-06)) và chưa có `endReason` tương ứng ([V-08](../TEST-PLAN.md#v-08)).

<a id="tc-feed-0809"></a>

#### TC-FEED-08.09 · Thời gian nghỉ không chặn các xung trong cùng một bữa

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-08 |
| Requirement_IDs | FR-FEED-004;FR-DEV-004 | Acceptance Criteria | FR-FEED-004: AC1 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái;Đoán lỗi |

**Preconditions**

- Bản C chạy trên máy tính. Thời gian nghỉ 30 phút. [V-03](../TEST-PLAN.md#v-03) đã được chốt.

**Test_Data**

- 4 lệnh `FEEDER` `source` = `ADAPTIVE`, `count` = 1, cách nhau 20 giây, khác `commandId`. Cùng một bữa.

**Test_Steps**

1. Gửi lần lượt 4 lệnh, ghi ACK.
2. Sau xung cuối 5 phút, gửi lệnh thứ 5 thuộc bữa khác.

**Expected_Result**

- 4 lệnh đầu: `APPLIED`, tổng 4 xung.
- Lệnh thứ 5: `REJECTED_LOCAL`.

**Bằng chứng:** Báo cáo test bản C.

**Dọn dẹp:** Không cần.

**Ghi chú:** Hiện lệnh `FEEDER` không có mã phiên, nên bo mạch không phân biệt được hai trường hợp ([V-03](../TEST-PLAN.md#v-03)).

<a id="tc-feed-0810"></a>

#### TC-FEED-08.10 · Kết thúc bữa cộng lượng đã dùng và bật thời gian nghỉ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-08 |
| Requirement_IDs | FR-FEED-004 | Acceptance Criteria | FR-FEED-004: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- [V-12](../TEST-PLAN.md#v-12) đã được chốt. Thời gian nghỉ 30 phút.

**Test_Data**

- Hệ số test 10 g mỗi xung bữa chính. Bữa có 3 xung bữa chính rồi cá tản. Đã dùng trước bữa: 0 g.

**Test_Steps**

1. Chạy trọn bữa.
2. Đọc hồ sơ và phiên.
3. Gửi lệnh xả tay sau 29 phút 59 giây và sau 30 phút (đồng hồ giả).

**Expected_Result**

- `usedTodayGrams` tăng đúng bằng `dispensedGrams` của phiên.
- Lệnh lúc 29:59 trả `409` với `OUTSIDE_WINDOW_OR_COOLDOWN`. Lệnh lúc 30:00 trả `202`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-0811"></a>

#### TC-FEED-08.11 · Xả đủ khẩu phần thì kết thúc với COMPLETED

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-08 |
| Requirement_IDs | FR-FEED-004 | Acceptance Criteria | FR-FEED-004: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- [V-12](../TEST-PLAN.md#v-12) đã chốt nơi lưu khẩu phần một bữa. Cá luôn tụ, không có cám dư.

**Test_Data**

- Khẩu phần tương đương 4 xung bữa chính. Hạn mức ngày còn dư nhiều.

**Test_Steps**

1. Chạy trọn bữa.

**Expected_Result**

- Đúng 4 xung bữa chính. `end_reason` = `COMPLETED`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

**Ghi chú:** Hợp đồng và bảng dữ liệu không có trường khẩu phần bữa ([V-12](../TEST-PLAN.md#v-12)).

<a id="tc-feed-0812"></a>

#### TC-FEED-08.12 · Kết quả xung bị giao lặp chỉ cộng một lần

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-08 |
| Requirement_IDs | FR-FEED-004;NFR-REL-004 | Acceptance Criteria | FR-FEED-004: AC1 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Một phiên `MANUAL` 2 xung đang chờ kết quả.

**Test_Data**

- Sự kiện `feeding.pulse.result`: `APPLIED`, `pulsesDone` = 2. Gửi 3 lần cùng `eventId`; sau đó 1 lần khác `eventId` nhưng cùng `commandId`.

**Test_Steps**

1. Phát 4 sự kiện trên.
2. Đọc phiên và lượng đã dùng.

**Expected_Result**

- `pulses_dispensed` = 2.
- Lượng đã dùng bằng đúng `dispensed_grams` của một lần.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-0813"></a>

#### TC-FEED-08.13 · Mất camera giữa bữa thì không phát thêm xung

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-08 |
| Requirement_IDs | FR-FEED-004 | Acceptance Criteria | FR-FEED-004: AC3 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Bữa thích ứng đang chạy bằng video `VD-DOI`, đã xong 1 xung bữa chính. [V-06](../TEST-PLAN.md#v-06) đã được chốt.

**Test_Data**

- Tắt camera giả.

**Test_Steps**

1. Tắt luồng RTSP, ghi giờ.
2. Đếm xung trong 2 phút.
3. Đọc phiên và thông báo.

**Expected_Result**

- 0 lệnh `FEEDER` mới sau khi mất luồng.
- `end_reason` = `CAMERA_ERROR`. `TK-A` nhận thông báo.

**Bằng chứng:** Nhật ký MQTT; dòng CSDL; ảnh thông báo.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-0814"></a>

#### TC-FEED-08.14 · Bể thật: xả ngắt quãng và tự dừng khi cá no

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-08 |
| Requirement_IDs | FR-FEED-004 | Acceptance Criteria | FR-FEED-004: AC1,AC2 |
| Test_Level | ACCEPTANCE | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 7 | Environment | QA (MT-4) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

> **Cảnh báo an toàn.** Bể cá thật và điện gần nước. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Đã chạy TC-FEED-05.03, 08.02, 08.03 và 09.06. [V-06](../TEST-PLAN.md#v-06) đã chốt cách bật chế độ thích ứng.

**Test_Data**

- Hạn mức bữa thử do người chăm cá quyết định, ghi vào biên bản.

**Test_Steps**

1. Kích hoạt chu trình thích ứng ([TT-14](README.md#tt-14)), để chạy tới khi tự dừng.
2. Sau khi dừng, chờ 5 phút và đếm viên còn ở đáy vùng ăn.
3. Đọc phiên cho ăn.

**Expected_Result**

- Máy chạy thành từng xung rời nhau, không chạy liên tục.
- Không có xung nào sau thời điểm hệ thống báo cá tản hoặc cám dư.
- Số xung trong CSDL bằng số lần máy chạy đếm trên video.

**Bằng chứng:** Video; dòng CSDL; biên bản đếm viên.

**Dọn dẹp:** [TT-13](README.md#tt-13).

<a id="tc-feed-09"></a>

### TC-FEED-09: Mất mạng giữa lúc xả

Yêu cầu: `FR-FEED-004`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-0901"></a>

#### TC-FEED-09.01 · Rút mạng giữa xung, rơ-le tự ngắt với tải giả

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-09 |
| Requirement_IDs | FR-FEED-004;FR-DEV-004 | Acceptance Criteria | FR-FEED-004: AC4 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Mạch điện thật, chưa có cá. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo mạch thật, ngõ ra rơ-le cho ăn nối tải giả (đèn hoặc điện trở), KHÔNG nối máy cho ăn. Đầu dò logic gắn chân `PA8`.
- Bo đã nhận tham số an toàn với `max_pulse_ms` = 3000. Mọi biến an toàn đạt.

**Test_Data**

- Lệnh `pulse_ms` = 3000, `count` = 1. Tắt Wi-Fi sau khi rơ-le đóng khoảng 1 giây. Lặp 10 lần.

**Test_Steps**

1. Gửi lệnh xả, bắt đầu ghi tín hiệu `PA8`.
2. Tắt Wi-Fi khi tải giả sáng.
3. Đo thời gian rơ-le đóng.
4. Bật lại Wi-Fi, xem có xung nào thêm trong 60 giây không.

**Expected_Result**

- 10/10 lần rơ-le tự mở. Thời gian đóng ≤ 3000 ms cộng dung sai (dung sai: CHƯA XÁC ĐỊNH, [V-13](../TEST-PLAN.md#v-13)).
- Có mạng lại: không có xung thêm.

**Bằng chứng:** File ghi tín hiệu 10 lần; bảng thời gian đo.

**Dọn dẹp:** [TT-13](README.md#tt-13), sau đó tháo tải giả.

<a id="tc-feed-0902"></a>

#### TC-FEED-09.02 · Không nhận được ACK thì không phát thêm xung

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-09 |
| Requirement_IDs | FR-FEED-004;FR-DEV-001 | Acceptance Criteria | FR-FEED-004: AC4 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `GL-NODE` ở chế độ không trả ACK. [V-10](../TEST-PLAN.md#v-10) đã được chốt.

**Test_Data**

- Bữa thích ứng bằng `VD-DOI`, hoặc lệnh tay 1 xung.

**Test_Steps**

1. Kích hoạt lệnh xả.
2. Chờ 10 giây, đọc `iot_device_schema.feeder_commands` và phiên.
3. Theo dõi topic `commands` thêm 60 giây.

**Expected_Result**

- `ack_status` = `TIMEOUT` sau 3 giây.
- Không có lệnh `FEEDER` nào khác được phát trong phiên đó.
- Web báo `Thiết bị không phản hồi lệnh`.
- Lượng đã dùng: CHƯA XÁC ĐỊNH ([V-10](../TEST-PLAN.md#v-10)).

**Bằng chứng:** Dòng CSDL; nhật ký MQTT có thời gian; ảnh web.

**Dọn dẹp:** Đưa `GL-NODE` về chế độ thường, [TT-11](README.md#tt-11).

<a id="tc-feed-0903"></a>

#### TC-FEED-09.03 · ACK đến trễ sau khi đã báo hết giờ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-09 |
| Requirement_IDs | FR-FEED-004;FR-DEV-001 | Acceptance Criteria | FR-FEED-004: AC4 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `GL-NODE` trả ACK `APPLIED` sau 8 giây. [V-10](../TEST-PLAN.md#v-10) đã được chốt.

**Test_Data**

- Lệnh tay 1 xung.

**Test_Steps**

1. Gửi lệnh, chờ 20 giây.
2. Đọc trạng thái lệnh, phiên và lượng đã dùng.

**Expected_Result**

- Tổng xung thật là 1, không phát lệnh lặp.
- Lượng đã dùng: CHƯA XÁC ĐỊNH. Đề xuất cộng đúng 1 lần, vì thức ăn đã rơi xuống bể.

**Bằng chứng:** Dòng CSDL; nhật ký `GL-NODE`.

**Dọn dẹp:** Đưa `GL-NODE` về chế độ thường, [TT-11](README.md#tt-11).

<a id="tc-feed-0904"></a>

#### TC-FEED-09.04 · Lệnh bị giao lặp sau khi có mạng lại chỉ xả một lần

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-09 |
| Requirement_IDs | FR-FEED-004;FR-DEV-004 | Acceptance Criteria | FR-FEED-004: AC4 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `GL-NODE` nhớ 32 `commandId` gần nhất theo FR-DEV-004. `TS-ALLOW`.

**Test_Data**

- Lệnh xả tay 1 xung. Bản tin `FEEDER` của lệnh đó được phát lại nguyên văn sau khi `GL-NODE` ngắt rồi nối lại MQTT.

**Test_Steps**

1. Gửi lệnh xả tay ([TT-07](README.md#tt-07)), chờ ACK. Chép nguyên văn bản tin `FEEDER` thấy ở [TT-08](README.md#tt-08).
2. Ngắt và nối lại `GL-NODE`. Phát lại bản tin đã chép bằng `mosquitto_pub` trong container `aquacare-mqtt-broker`, cùng topic.
3. Đếm xung, đọc lượng đã dùng.

**Expected_Result**

- ACK lần 1 = `APPLIED`, lần 2 = `DUPLICATE`.
- Tổng 1 xung. Lượng đã dùng chỉ cộng 1 lần.

**Bằng chứng:** Nhật ký `GL-NODE`; dòng CSDL.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Bản trên bo mạch thật thuộc nhóm DEV (`TC-DEV-08`).

<a id="tc-feed-0905"></a>

#### TC-FEED-09.05 · Mất mạng giữa lệnh nhiều xung

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-09 |
| Requirement_IDs | FR-FEED-004;FR-DEV-004 | Acceptance Criteria | FR-FEED-004: AC4 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Mạch điện thật, chưa có cá. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- Bo mạch thật với tải giả. [V-10](../TEST-PLAN.md#v-10) đã được chốt.

**Test_Data**

- Lệnh `MANUAL`, `pulse_ms` = 1000, `count` = 5. Tắt Wi-Fi sau xung thứ 2.

**Test_Steps**

1. Gửi lệnh, tắt Wi-Fi sau xung thứ 2.
2. Đếm số xung thật.
3. Bật lại Wi-Fi, đọc ACK và lượng đã dùng.

**Expected_Result**

- Không xung nào dài quá 1000 ms cộng dung sai ([V-13](../TEST-PLAN.md#v-13)).
- Số xung sau khi mất mạng: CHƯA XÁC ĐỊNH (chạy tiếp 3 xung còn lại hay dừng).
- `pulsesDone` trong ACK bằng số xung thật đếm được.

**Bằng chứng:** File ghi tín hiệu `PA8`; ACK; dòng CSDL.

**Dọn dẹp:** [TT-13](README.md#tt-13), sau đó tháo tải giả.

<a id="tc-feed-0906"></a>

#### TC-FEED-09.06 · Rút mạng giữa xung với máy cho ăn thật, hứng cám ngoài bể

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-09 |
| Requirement_IDs | FR-FEED-004;FR-DEV-004 | Acceptance Criteria | FR-FEED-004: AC4 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 7 | Environment | QA (MT-3) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Đoán lỗi |

> **Cảnh báo an toàn.** Động cơ thật, chưa có cá. Đọc [TT-12](README.md#tt-12) trước khi chạy. Dừng khẩn cấp: rút adapter 2 (nhãn TẢI, `J11`).

**Preconditions**

- TC-FEED-09.01 đã được kết luận là đạt. Đã đo điện áp, cực tính. Máy cho ăn đặt trên khay khô, KHÔNG đặt trên bể.

**Test_Data**

- `pulse_ms` = 1000, `count` = 1. Tắt Wi-Fi khi máy đang quay. Lặp 5 lần.

**Test_Steps**

1. Cân khay rỗng.
2. Gửi lệnh xả, tắt Wi-Fi khi máy đang quay.
3. Chờ 30 giây, cân lượng cám trong khay.
4. Bật Wi-Fi, theo dõi 60 giây.

**Expected_Result**

- 5/5 lần máy tự dừng, không quay lại khi có mạng.
- Ghi khối lượng cám từng lần để so với hệ số quy đổi khi `CAL-001` có số.

**Bằng chứng:** Video; bảng khối lượng.

**Dọn dẹp:** [TT-13](README.md#tt-13), sau đó đổ cám về hộp.

<a id="tc-feed-10"></a>

### TC-FEED-10: Xem video trực tiếp

Yêu cầu: `FR-FEED-005`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-1001"></a>

#### TC-FEED-10.01 · Độ trễ video tối đa 2,0 giây trong mạng nội bộ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-10 |
| Requirement_IDs | FR-FEED-005;NFR-PERF-002;HW-008;COM-006 | Acceptance Criteria | FR-FEED-005: AC2 |
| Test_Level | SYSTEM | Test_Type | PERFORMANCE |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Camera C222 hoặc camera giả phát hình đồng hồ mili giây. Web xem qua WebRTC. Máy xem và camera cùng mạng.

**Test_Data**

- 10 lần đo, mỗi lần cách nhau 30 giây.

**Test_Steps**

1. Đặt đồng hồ mili giây trước camera, mở luồng của `AO-A` trên web.
2. Chụp một ảnh thấy cả đồng hồ thật và đồng hồ trên web. Lặp 10 lần.
3. Tính hiệu hai đồng hồ từng lần.

**Expected_Result**

- 10/10 lần độ trễ ≤ 2,0 giây.
- `chrome://webrtc-internals` cho thấy kết nối WebRTC đang nhận video.

**Bằng chứng:** 10 ảnh; bảng độ trễ; ảnh `webrtc-internals`.

**Dọn dẹp:** Đóng luồng, [TT-11](README.md#tt-11).

<a id="tc-feed-1002"></a>

#### TC-FEED-10.02 · Độ trễ video qua VPS và mạng di động

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-10 |
| Requirement_IDs | FR-FEED-005;NFR-PERF-002;COM-006;SW-007 | Acceptance Criteria | FR-FEED-005: AC2 |
| Test_Level | ACCEPTANCE | Test_Type | PERFORMANCE |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 4 | Environment | STAGING (MT-5) |
| Mức sẵn sàng | Chờ tính năng;Chờ thiết bị | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Camera ở trại đẩy luồng qua trạm chuyển tiếp lên VPS. Web chạy trên tên miền, TLS hợp lệ. Chọn giờ không có người dùng.

**Test_Data**

- Mạng xem: Wi-Fi khác mạng trại; 4G. Mỗi mạng 10 lần đo.

**Test_Steps**

1. Trên từng mạng: đặt đồng hồ mili giây trước camera, mở luồng của `AO-A` trên web.
2. Chụp một ảnh thấy cả đồng hồ thật và đồng hồ trên web, tính hiệu hai đồng hồ. Lặp 10 lần, cách nhau 30 giây.
3. Ghi băng thông và RTT lúc đo.

**Expected_Result**

- Mỗi mạng 10/10 lần độ trễ ≤ 2,0 giây.

**Bằng chứng:** 20 ảnh; bảng độ trễ kèm băng thông.

**Dọn dẹp:** Đóng luồng.

**Ghi chú:** SRS ghi "điều kiện mạng ổn định" ([SRS:909](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L909)) nhưng không định nghĩa. Ghi băng thông thực tế để người duyệt đánh giá.

<a id="tc-feed-1003"></a>

#### TC-FEED-10.03 · Xem video trên bốn trình duyệt không cần cài thêm

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-10 |
| Requirement_IDs | FR-FEED-005;NFR-PORT-001;UI-006 | Acceptance Criteria | FR-FEED-005: AC1 |
| Test_Level | SYSTEM | Test_Type | COMPATIBILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Hồ sơ trình duyệt mới, không cài tiện ích. Luồng của `AO-A` đang chạy.

**Test_Data**

- Chrome, Edge, Firefox, Safari bản ổn định mới nhất lúc chạy. Mỗi trình duyệt là một dòng CSV.

**Test_Steps**

1. Đăng nhập, mở màn hình video của `AO-A`.
2. Xem liên tục 60 giây.

**Expected_Result**

- Hình hiện trong khung, đồng hồ trong hình chạy liên tục 60 giây.
- Không có yêu cầu cài phần mềm hoặc plugin.

**Bằng chứng:** Ảnh có tên và phiên bản trình duyệt; video màn hình.

**Dọn dẹp:** Đăng xuất.

**Ghi chú:** Safari cần máy Mac hoặc iPhone.

<a id="tc-feed-1004"></a>

#### TC-FEED-10.04 · WebRTC không nối được thì chuyển sang LL-HLS

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-10 |
| Requirement_IDs | FR-FEED-005;SW-007 | Acceptance Criteria | FR-FEED-005: AC1 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Luồng của `AO-A` xem được bằng WebRTC.

**Test_Data**

- Chặn UDP và cổng WebRTC của Media Gateway bằng tường lửa của máy xem.

**Test_Steps**

1. Bật quy tắc chặn, tải lại màn hình video.
2. Xem 60 giây, mở tab Network của trình duyệt.

**Expected_Result**

- Hình vẫn hiện. Tab Network có yêu cầu tới danh sách phát HLS (`.m3u8`).
- Ghi lại độ trễ. SRS chỉ đặt ngưỡng 2 giây cho WebRTC.

**Bằng chứng:** Ảnh tab Network; video màn hình.

**Dọn dẹp:** Xóa quy tắc tường lửa.

<a id="tc-feed-1005"></a>

#### TC-FEED-10.05 · Không có JWT thì không lấy được phiên xem video

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-10 |
| Requirement_IDs | FR-FEED-005;NFR-SEC-002;SW-007 | Acceptance Criteria | FR-FEED-005: AC1 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-A` đã cấu hình camera.

**Test_Data**

- Không JWT; JWT hết hạn.

**Test_Steps**

1. Gửi `POST /api/v1/ponds/{AO-A}/camera/token`.
2. Mở thẳng địa chỉ WebRTC và LL-HLS của `AO-A`, không kèm token.

**Expected_Result**

- Bước 1 trả `401`.
- Bước 2 bị Media Gateway từ chối, không có khung hình nào.

**Bằng chứng:** Phản hồi HTTP; ảnh trình duyệt.

**Dọn dẹp:** Không cần.

<a id="tc-feed-1006"></a>

#### TC-FEED-10.06 · Không xem được camera của ao người khác

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-10 |
| Requirement_IDs | FR-FEED-005;NFR-SEC-002 | Acceptance Criteria | FR-FEED-005: AC1 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `TK-A` sở hữu `AO-A`, `TK-B` sở hữu `AO-B`. Cả hai ao có luồng.

**Test_Data**

- Token của `TK-B`; token video của `AO-B`.

**Test_Steps**

1. Dùng `TK-B` gửi `POST /ponds/{AO-A}/camera/token`.
2. Dùng `TK-B` lấy token video của `AO-B`, đem token đó mở luồng của `AO-A`.

**Expected_Result**

- Bước 1 trả `403`.
- Bước 2 bị Media Gateway từ chối, không có khung hình nào của `AO-A`.

**Bằng chứng:** Phản hồi HTTP; nhật ký Media Gateway.

**Dọn dẹp:** Không cần.

<a id="tc-feed-1007"></a>

#### TC-FEED-10.07 · Không lộ địa chỉ RTSP và tài khoản camera

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-10 |
| Requirement_IDs | FR-FEED-005 | Acceptance Criteria | FR-FEED-005: AC1 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | HYBRID | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `AO-A` đã cấu hình `cameraStreamUrl` với tài khoản giả.

**Test_Data**

- Token của `TK-A`.

**Test_Steps**

1. Mở màn hình video, lưu toàn bộ lưu lượng HTTP thành file HAR.
2. Tìm chuỗi `rtsp://` và tên tài khoản camera trong HAR, mã nguồn trang, nhật ký trình duyệt.

**Expected_Result**

- 0 kết quả ở cả ba nơi.

**Bằng chứng:** Kết quả tìm kiếm; file HAR đã xóa token.

**Dọn dẹp:** Xóa file HAR gốc.

**Ghi chú:** Quy định không trả RTSP: [openapi:302](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L302).

<a id="tc-feed-1008"></a>

#### TC-FEED-10.08 · Token xem video hết hạn thì không mở được luồng mới

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-10 |
| Requirement_IDs | FR-FEED-005 | Acceptance Criteria | FR-FEED-005: AC1 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Lấy được token video, có `expiresAt`.

**Test_Data**

- Mở luồng mới sau `expiresAt` 5 giây.

**Test_Steps**

1. Lấy token, chờ quá `expiresAt` 5 giây.
2. Mở luồng mới bằng token đó.

**Expected_Result**

- Media Gateway từ chối, không có khung hình.

**Bằng chứng:** Phản hồi của Media Gateway có thời gian.

**Dọn dẹp:** Không cần.

**Ghi chú:** Thời hạn token là "ngắn hạn", hợp đồng không ghi số.

<a id="tc-feed-11"></a>

### TC-FEED-11: Mất tín hiệu camera trên web

Yêu cầu: `FR-FEED-005`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-1101"></a>

#### TC-FEED-11.01 · Rút nguồn camera thì hiện thông báo mất tín hiệu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-11 |
| Requirement_IDs | FR-FEED-005;UI-006;HW-008 | Acceptance Criteria | FR-FEED-005: AC1 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Đang xem luồng của `AO-A`. Dùng camera giả, hoặc camera C222 khi có.

**Test_Data**

- Ghi thời điểm khung hình cuối cùng.

**Test_Steps**

1. Dừng camera giả hoặc rút adapter camera.
2. Ghi số giây tới khi khung phát đổi trạng thái.
3. Đọc nội dung khung phát.

**Expected_Result**

- Khung phát hiện `Không nhận được tín hiệu Camera`.
- Có thời điểm kết nối thành công gần nhất, lệch không quá 60 giây so với khung hình cuối.
- Có nút thử kết nối lại.
- Số giây tới khi báo: ghi lại, chưa có ngưỡng ([V-13](../TEST-PLAN.md#v-13)).

**Bằng chứng:** Ảnh khung phát; video có đồng hồ.

**Dọn dẹp:** Bật lại camera.

**Ghi chú:** Mức lệch 60 giây do kế hoạch tự chọn, vì SRS không nói độ chính xác hiển thị.

<a id="tc-feed-1102"></a>

#### TC-FEED-11.02 · Bấm thử lại khi camera đã có tín hiệu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-11 |
| Requirement_IDs | FR-FEED-005 | Acceptance Criteria | FR-FEED-005: AC1 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Đang mở trang xem `AO-A`. Camera giả đã tắt, khung phát hiện `Không nhận được tín hiệu Camera` và nút thử kết nối lại.

**Test_Data**

- Bật lại camera giả.

**Test_Steps**

1. Bật lại camera, chờ 10 giây.
2. Bấm nút thử kết nối lại.

**Expected_Result**

- Hình hiện lại, không phải tải lại trang. Thông báo lỗi biến mất.

**Bằng chứng:** Video màn hình.

**Dọn dẹp:** Đóng luồng.

<a id="tc-feed-1103"></a>

#### TC-FEED-11.03 · Bấm thử lại khi camera vẫn mất

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-11 |
| Requirement_IDs | FR-FEED-005 | Acceptance Criteria | FR-FEED-005: AC1 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | MANUAL | Priority | P3 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái;Đoán lỗi |

**Preconditions**

- Khung phát đang mất tín hiệu, camera vẫn tắt.

**Test_Data**

- Bấm nút thử lại 5 lần liên tiếp.

**Test_Steps**

1. Bấm nút 5 lần trong 10 giây.
2. Đọc thông báo và thời điểm kết nối gần nhất.

**Expected_Result**

- Vẫn hiện `Không nhận được tín hiệu Camera`, nút thử lại vẫn bấm được.
- Thời điểm kết nối gần nhất không đổi so với trước khi bấm.
- Các phần khác của trang vẫn cập nhật số đo.

**Bằng chứng:** Video màn hình.

**Dọn dẹp:** Bật lại camera.

<a id="tc-feed-1104"></a>

#### TC-FEED-11.04 · Ao chưa cấu hình camera

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-11 |
| Requirement_IDs | FR-FEED-005 | Acceptance Criteria | FR-FEED-005: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL;CONTRACT |
| Execution_Mode | AUTOMATED | Priority | P3 |
| Sprint | Sprint 4 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- `AO-C` thuộc `TK-A`, không có `cameraStreamUrl`.

**Test_Data**

- Token của `TK-A`.

**Test_Steps**

1. Gửi `POST /ponds/{AO-C}/camera/token`.

**Expected_Result**

- Trả `404`, thân theo schema `Error`.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Xóa `AO-C`.

<a id="tc-feed-12"></a>

### TC-FEED-12: Cho ăn khẩn cấp: xả đúng và ghi nhật ký

Yêu cầu: `FR-FEED-006`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-1201"></a>

#### TC-FEED-12.01 · Lệnh khẩn cấp đủ hai bước xả đúng số xung khi pH ngoài ngưỡng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-12 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- pH ép 9,1. Lệnh tay thường đang bị chặn (`409`, `minterm` = 23). `GL-NODE` trả ACK thành công.

**Test_Data**

- 3 xung, lý do `MEDICATION`.

**Test_Steps**

1. Trên web, bấm Cho ăn khẩn cấp, qua bước 1.
2. Ở bước 2 chọn lý do, nhập 3 xung, nhập lại mật khẩu, xác nhận.
3. Đếm xung, đọc phiên.

**Expected_Result**

- Bước 2 gọi `/auth/step-up` với `purpose` = `EMERGENCY_FEED`, sau đó `/feeding/emergency` trả `202`.
- Topic `commands` có 1 lệnh `FEEDER`, `source` = `EMERGENCY`, `count` = 3. `GL-NODE` ghi đúng 3 xung.
- Phiên có `trigger_source` = `EMERGENCY`, `pulses_dispensed` = 3.

**Bằng chứng:** Video màn hình; nhật ký MQTT; dòng CSDL.

**Dọn dẹp:** [TT-11](README.md#tt-11), đưa pH về 7,2.

<a id="tc-feed-1202"></a>

#### TC-FEED-12.02 · Lệnh khẩn cấp vẫn chạy khi đã vượt hạn mức

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-12 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `TS-ALLOW`, đã dùng 105 trên 100 g. Có token `step_up` ([TT-02](README.md#tt-02)).

**Test_Data**

- `{"pulses": 2, "reason": "MISSED_MEAL"}`.

**Test_Steps**

1. Gửi lệnh khẩn cấp.
2. Đếm xung, đọc lượng đã dùng.

**Expected_Result**

- Trả `202`, đúng 2 xung.
- `usedTodayGrams` lớn hơn 105, phần tăng bằng `dispensedGrams` của phiên.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT; dòng CSDL.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1203"></a>

#### TC-FEED-12.03 · Mỗi lệnh khẩn cấp có đúng một bản ghi kiểm toán đủ thông tin

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-12 |
| Requirement_IDs | FR-FEED-006;NFR-SEC-004 | Acceptance Criteria | FR-FEED-006: AC2 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- pH ép 9,1. Ghi số bản ghi kiểm toán hiện có của `TK-A`. [V-21](../TEST-PLAN.md#v-21) đã được chốt.

**Test_Data**

- 2 xung, lý do `OTHER`, ghi chú `Cho ăn bù sau mất điện`.

**Test_Steps**

1. Gửi lệnh khẩn cấp, chờ ACK.
2. Đọc `identity_schema.audit_logs` trong 30 giây.

**Expected_Result**

- Đúng 1 bản ghi mới, `action_code` = `EMERGENCY_FEED`, đúng người thực hiện và thời điểm.
- Truy được: lý do và ghi chú, minterm 23, số xung yêu cầu 2, số xung thực xả 2.

**Bằng chứng:** Dòng CSDL; nội dung sự kiện `audit.sensitive-action.performed`.

**Dọn dẹp:** [TT-11](README.md#tt-11). Không xóa bản ghi kiểm toán.

**Ghi chú:** Bảng `AUDIT_LOGS` ([SRS:1705](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1705)) không có cột cho lý do, minterm, số xung ([V-21](../TEST-PLAN.md#v-21)).

<a id="tc-feed-1204"></a>

#### TC-FEED-12.04 · Bo mạch xả ít hơn yêu cầu thì nhật ký ghi số thật

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-12 |
| Requirement_IDs | FR-FEED-006;NFR-SEC-004 | Acceptance Criteria | FR-FEED-006: AC2 |
| Test_Level | INTEGRATION | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- [V-21](../TEST-PLAN.md#v-21) đã được chốt. Kết quả xung giả.

**Test_Data**

- Lệnh khẩn cấp 5 xung. Kết quả: `APPLIED`, `pulsesDone` = 3.

**Test_Steps**

1. Gửi lệnh, trả kết quả trên.
2. Đọc phiên, lượng đã dùng và bản ghi kiểm toán.

**Expected_Result**

- `pulses_dispensed` = 3. Lượng đã dùng tính theo 3 xung.
- Kiểm toán ghi yêu cầu 5, thực xả 3, vẫn chỉ 1 bản ghi.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-1205"></a>

#### TC-FEED-12.05 · Lệnh khẩn cấp bật thời gian nghỉ cho bữa tự động tiếp theo

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-12 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `TS-ALLOW`, thời gian nghỉ 30 phút.

**Test_Data**

- Lệnh khẩn cấp 1 xung, lý do `MISSED_MEAL`.

**Test_Steps**

1. Gửi lệnh khẩn cấp, chờ ACK.
2. Sau 1 phút gửi lệnh xả tay thường.

**Expected_Result**

- Lệnh tay trả `409`, `minterm` = 29, `reasons` = `["OUTSIDE_WINDOW_OR_COOLDOWN"]`.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1206"></a>

#### TC-FEED-12.06 · Lệnh khẩn cấp dừng chu trình thích ứng đang chạy

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-12 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- Bữa thích ứng đang chạy, đã xong 1 xung bữa chính. Có token `step_up`.

**Test_Data**

- Lệnh khẩn cấp 2 xung, lý do `MEDICATION`.

**Test_Steps**

1. Gửi lệnh khẩn cấp trong khoảng nghỉ giữa hai xung.
2. Theo dõi sự kiện trong 60 giây theo đồng hồ giả.

**Expected_Result**

- Sau lệnh khẩn cấp, 0 sự kiện `ADAPTIVE` mới.
- Đúng 1 sự kiện `EMERGENCY`, `count` = 2.
- Có 2 phiên riêng: phiên `ADAPTIVE` đã kết thúc và phiên `EMERGENCY`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-1207"></a>

#### TC-FEED-12.07 · Bước 1 nêu rõ điều kiện đang không an toàn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-12 |
| Requirement_IDs | FR-FEED-006;UI-006 | Acceptance Criteria | FR-FEED-006: AC1 |
| Test_Level | SYSTEM | Test_Type | USABILITY;FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- pH ép 9,1, ngưỡng trên 8,5. Đã dùng 105 trên 100 g.

**Test_Data**

- Màn hình cho ăn của `AO-A`.

**Test_Steps**

1. Mở màn hình, xem vị trí nút Cho ăn khẩn cấp.
2. Bấm nút, đọc hộp thoại bước 1.

**Expected_Result**

- Nút màu đỏ, không nằm cạnh nút xả thường.
- Hộp thoại nêu pH 9,1 và ngưỡng 8,5, và nêu đã dùng 105% hạn mức ngày.
- Chưa có yêu cầu nào gửi tới `/feeding/emergency`.

**Bằng chứng:** Ảnh màn hình; tab Network.

**Dọn dẹp:** Đóng hộp thoại, [TT-11](README.md#tt-11).

<a id="tc-feed-1208"></a>

#### TC-FEED-12.08 · Biên số xung của lệnh khẩn cấp

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-12 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- `emergencyMaxPulses` = 10. Mỗi biến thể có token `step_up` mới.

**Test_Data**

- `pulses` lần lượt: 0; 1; 10; 11; 2.5. Lý do `MEDICATION`.

**Test_Steps**

1. Gửi lệnh khẩn cấp với từng giá trị, đếm xung.

**Expected_Result**

- 1 và 10: trả `202`, số xung đúng bằng yêu cầu.
- 0, 11 và 2.5: trả `422`, 0 xung.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11) sau mỗi biến thể.

**Ghi chú:** Giới hạn 1 đến 10 và mã `422` lấy từ [openapi:660](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L660).

<a id="tc-feed-1209"></a>

#### TC-FEED-12.09 · Trần số xung riêng của ao được áp dụng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-12 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Đặt `emergencyMaxPulses` = 5 cho `AO-A`.

**Test_Data**

- `pulses` lần lượt: 5; 6. Lý do `MEDICATION`.

**Test_Steps**

1. Gửi lệnh khẩn cấp với từng giá trị, đếm xung.

**Expected_Result**

- 5: trả `202`, đúng 5 xung.
- 6: bị từ chối bằng mã `4xx`, 0 xung.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT.

**Dọn dẹp:** Đặt lại 10, [TT-11](README.md#tt-11).

<a id="tc-feed-1210"></a>

#### TC-FEED-12.10 · Lý do bắt buộc và ghi chú tối thiểu 10 ký tự

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-12 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC1 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên;Phân vùng tương đương |

**Preconditions**

- Mỗi biến thể có token `step_up` mới. 1 xung.

**Test_Data**

- Không có `reason`; `reason` = `ABC`; `OTHER` không có `note`; `OTHER` với `note` 9 ký tự `123456789`; `OTHER` với `note` 10 ký tự `1234567890`.

**Test_Steps**

1. Gửi lệnh khẩn cấp với từng biến thể, đếm xung.

**Expected_Result**

- Bốn biến thể đầu: trả `422`, 0 xung.
- Biến thể 10 ký tự: trả `202`, 1 xung.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1211"></a>

#### TC-FEED-12.11 · Dashboard hiện phần vượt hạn mức bằng màu đỏ

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-12 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC1 |
| Test_Level | SYSTEM | Test_Type | USABILITY |
| Execution_Mode | MANUAL | Priority | P3 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Hạn mức 100 g, đã dùng 105 g sau lệnh khẩn cấp.

**Test_Data**

- Màn hình cho ăn của `AO-A`.

**Test_Steps**

1. Mở màn hình, đọc phần lượng đã dùng.
2. Đặt lượng đã dùng 95, tải lại trang.

**Expected_Result**

- Khi 105: phần vượt hiện màu đỏ và có số, không chỉ dùng màu để báo.
- Khi 95: không có phần màu đỏ.

**Bằng chứng:** Hai ảnh màn hình.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** "Không chỉ dùng màu" là tiêu chí tiếp cận kế hoạch thêm vào, tham chiếu NFR-USA-002.

<a id="tc-feed-1212"></a>

#### TC-FEED-12.12 · Chủ ao nhận thông báo sau khi cho ăn khẩn cấp

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-12 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC1 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | HYBRID | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- [V-19](../TEST-PLAN.md#v-19) đã chốt sự kiện dùng để báo. Hộp thư thử của `TK-A` nhận được tin.

**Test_Data**

- Lệnh khẩn cấp 2 xung, lý do `MEDICATION`.

**Test_Steps**

1. Gửi lệnh khẩn cấp, ghi giờ.
2. Kiểm hộp thư và thông báo web.

**Expected_Result**

- Đúng 1 thông báo, có số xung 2, giờ phút theo giờ trại và lý do.

**Bằng chứng:** Ảnh thông báo.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** `contracts/asyncapi.yaml` không có sự kiện nào cho `svc-notification` biết về lệnh khẩn cấp ([V-19](../TEST-PLAN.md#v-19)).

<a id="tc-feed-13"></a>

### TC-FEED-13: Cho ăn khẩn cấp: hủy, sai quyền, lỗi

Yêu cầu: `FR-FEED-006`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-1301"></a>

#### TC-FEED-13.01 · Hủy ở bước 1 thì không xả

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-13 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC2 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- pH ép 9,1. Ghi số phiên và số bản ghi kiểm toán hiện có.

**Test_Data**

- Nút Cho ăn khẩn cấp của `AO-A`.

**Test_Steps**

1. Bấm nút, bấm hủy ở hộp thoại bước 1.
2. Theo dõi topic `commands` trong 30 giây.

**Expected_Result**

- 0 yêu cầu tới `/auth/step-up` và `/feeding/emergency`.
- 0 xung. Không có phiên `EMERGENCY` mới, không có bản ghi `EMERGENCY_FEED` mới.

**Bằng chứng:** Tab Network; nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1302"></a>

#### TC-FEED-13.02 · Hủy ở bước 2 thì không xả

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-13 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC2 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | MANUAL | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- pH ép 9,1. Ghi số phiên và số bản ghi kiểm toán hiện có.

**Test_Data**

- Đã nhập 3 xung, lý do `MEDICATION` và mật khẩu nhưng chưa xác nhận. Biến thể: bấm hủy; đóng hộp thoại; tải lại trang.

**Test_Steps**

1. Qua bước 1, điền bước 2, rồi thoát theo từng biến thể.
2. Theo dõi topic `commands` trong 30 giây.

**Expected_Result**

- 0 yêu cầu tới `/feeding/emergency`. 0 xung.
- Mở lại hộp thoại: ô mật khẩu trống.

**Bằng chứng:** Tab Network; nhật ký MQTT; ảnh màn hình.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1303"></a>

#### TC-FEED-13.03 · Sai mật khẩu ở bước 2 thì không xả

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-13 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC2 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- pH ép 9,1. Ghi số phiên và số bản ghi kiểm toán hiện có.

**Test_Data**

- Mật khẩu sai; mật khẩu rỗng.

**Test_Steps**

1. Gọi `/auth/step-up` với từng giá trị, `purpose` = `EMERGENCY_FEED`.
2. Theo dõi topic `commands` trong 10 giây.

**Expected_Result**

- Mật khẩu sai trả `401`; rỗng trả `401` hoặc `422`. Không có `stepUpToken` trong phản hồi.
- 0 xung. Không có phiên `EMERGENCY` mới.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Mật khẩu rỗng có thể bị chặn ở bước kiểm dữ liệu (`422`) hoặc bước xác thực (`401`). Cả hai đều chấp nhận được.

<a id="tc-feed-1304"></a>

#### TC-FEED-13.04 · Token step_up hết hạn sau 2 phút

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-13 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC2 |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- Đồng hồ giả dùng chung cho nơi cấp và nơi kiểm token.

**Test_Data**

- Token cấp lúc T. Gửi lệnh lúc T + 119 giây và T + 121 giây (hai token khác nhau).

**Test_Steps**

1. Gửi lệnh khẩn cấp 1 xung tại từng thời điểm.

**Expected_Result**

- T + 119: trả `202`, 1 xung.
- T + 121: trả `401`, 0 xung.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-1305"></a>

#### TC-FEED-13.05 · Thiếu hoặc sai token step_up thì không xả

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-13 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC2 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Đăng nhập bằng `TK-A`. `TS-ALLOW`.

**Test_Data**

- Không có header `X-Step-Up-Token`; chuỗi ngẫu nhiên; token bị sửa 1 ký tự ở phần chữ ký; access token thường đặt vào header này.

**Test_Steps**

1. Gửi lệnh khẩn cấp 1 xung với từng biến thể, đếm xung.

**Expected_Result**

- Cả bốn trả `401`, 0 xung.

**Bằng chứng:** Phản hồi HTTP (che token); nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1306"></a>

#### TC-FEED-13.06 · Token step_up cấp cho mục đích khác không dùng được

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-13 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC2 |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Tạo token `step_up` của `TK-A` với `purpose` = `OTA_RELEASE` bằng khóa ký của môi trường test.

**Test_Data**

- 1 xung, lý do `MEDICATION`.

**Test_Steps**

1. Gửi lệnh khẩn cấp với token trên, đếm xung.

**Expected_Result**

- Trả `401` hoặc `403` (mã chính xác chờ [V-20](../TEST-PLAN.md#v-20)). 0 xung.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-1307"></a>

#### TC-FEED-13.07 · Chủ ao khác không cho ăn khẩn cấp được

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-13 |
| Requirement_IDs | FR-FEED-006;NFR-SEC-002 | Acceptance Criteria | FR-FEED-006: AC3 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `TK-B` có token `step_up` hợp lệ của chính mình.

**Test_Data**

- `{"pulses": 1, "reason": "MEDICATION"}` gửi tới `AO-A`.

**Test_Steps**

1. Dùng `TK-B` gửi lệnh khẩn cấp cho `AO-A`.
2. Theo dõi topic `commands` của cả hai MAC trong 10 giây.

**Expected_Result**

- Trả `403`. 0 xung ở cả hai ao.
- Không có phiên mới của `AO-A`.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1308"></a>

#### TC-FEED-13.08 · Vai trò nhân viên không cho ăn khẩn cấp được

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-13 |
| Requirement_IDs | FR-FEED-006;NFR-SEC-002 | Acceptance Criteria | FR-FEED-006: AC3 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Có tài khoản của năm vai trò nhân viên.

**Test_Data**

- `ADMIN`, `WAREHOUSE`, `DELIVERY`, `MAINTENANCE`, `SUPPORT`. Header `X-Step-Up-Token` là token của `TK-A` còn hạn. Mỗi vai trò là một dòng CSV.

**Test_Steps**

1. Dùng JWT của vai trò đang thử gửi lệnh khẩn cấp 1 xung cho `AO-A`.

**Expected_Result**

- Trả `403` với cả năm vai trò. 0 xung.

**Bằng chứng:** Phản hồi HTTP từng vai trò.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1309"></a>

#### TC-FEED-13.09 · Không có JWT thì không cho ăn khẩn cấp được

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-13 |
| Requirement_IDs | FR-FEED-006;NFR-SEC-002 | Acceptance Criteria | FR-FEED-006: AC3 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Có token `step_up` còn hạn của `TK-A`.

**Test_Data**

- Không có header `Authorization`; JWT hết hạn.

**Test_Steps**

1. Gửi lệnh khẩn cấp 1 xung cho `AO-A` với từng biến thể.

**Expected_Result**

- Trả `401`, 0 xung.

**Bằng chứng:** Phản hồi HTTP.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1310"></a>

#### TC-FEED-13.10 · Thiết bị offline thì không xếp hàng lệnh khẩn cấp

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-13 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC2 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | HYBRID | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái;Đoán lỗi |

**Preconditions**

- `GL-NODE` đã tắt, hệ thống hiện thiết bị `Offline`. Có token `step_up`.

**Test_Data**

- 2 xung, lý do `MISSED_MEAL`.

**Test_Steps**

1. Gửi lệnh khẩn cấp từ web.
2. Bật lại `GL-NODE` với phiên MQTT cũ, chờ thiết bị `Online`.
3. Đếm xung trong 5 phút.

**Expected_Result**

- Bước 1 trả `409`. Web hiện `Thiết bị đang ngoại tuyến, lệnh khẩn cấp chưa được gửi`.
- Sau khi online lại: 0 xung.
- Lượng đã dùng không đổi.

**Bằng chứng:** Ảnh web; phản hồi HTTP; nhật ký `GL-NODE`.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1311"></a>

#### TC-FEED-13.11 · Bấm xác nhận hai lần chỉ xả một lần

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-13 |
| Requirement_IDs | FR-FEED-006;NFR-REL-004 | Acceptance Criteria | FR-FEED-006: AC2 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `GL-NODE` trả ACK thành công. Có token `step_up`.

**Test_Data**

- Hai yêu cầu giống hệt, cùng `Idempotency-Key`, cách nhau dưới 100 ms. 2 xung.

**Test_Steps**

1. Gửi hai yêu cầu.
2. Đếm xung, phiên và bản ghi kiểm toán.

**Expected_Result**

- Tổng 2 xung, 1 phiên `EMERGENCY`, 1 bản ghi `EMERGENCY_FEED`.
- Hai phản hồi không mang hai `sessionId` khác nhau.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT; dòng CSDL.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1312"></a>

#### TC-FEED-13.12 · Token step_up của người khác không dùng được

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-13 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC2 |
| Test_Level | SYSTEM | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `TK-B` có token `step_up` còn hạn.

**Test_Data**

- JWT của `TK-A`, `X-Step-Up-Token` của `TK-B`, ao `AO-A`, 1 xung.

**Test_Steps**

1. Gửi lệnh khẩn cấp, đếm xung.

**Expected_Result**

- Trả `401` hoặc `403` (mã chính xác chờ [V-20](../TEST-PLAN.md#v-20)). 0 xung.

**Bằng chứng:** Phản hồi HTTP (che token).

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1313"></a>

#### TC-FEED-13.13 · Dùng lại token step_up cho lệnh khẩn cấp thứ hai

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-13 |
| Requirement_IDs | FR-FEED-006 | Acceptance Criteria | FR-FEED-006: AC2 |
| Test_Level | INTEGRATION | Test_Type | SECURITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- [V-20](../TEST-PLAN.md#v-20) đã được chốt.

**Test_Data**

- Một token `step_up`, hai lệnh khẩn cấp khác `Idempotency-Key`, cách nhau 30 giây.

**Test_Steps**

1. Gửi lệnh thứ nhất, chờ ACK, rồi gửi lệnh thứ hai.

**Expected_Result**

- Lệnh thứ nhất trả `202`.
- Lệnh thứ hai: CHƯA XÁC ĐỊNH. Đề xuất từ chối, mỗi token dùng một lần.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-15"></a>

### TC-FEED-15: Vùng ăn và ngưỡng thị giác riêng từng ao

Yêu cầu: `FR-FEED-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-1501"></a>

#### TC-FEED-15.01 · Hai ao có vùng ăn và ngưỡng thị giác riêng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-15 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC3 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- [V-06](../TEST-PLAN.md#v-06) đã chốt endpoint lưu vùng ăn. `TK-A` sở hữu `AO-A`, `TK-B` sở hữu `AO-B`, cả hai có camera.

**Test_Data**

- `AO-A`: vùng `{0.2, 0.2, 0.4, 0.4}` (x, y, width, height), ngưỡng 0,5/0,3.
- `AO-B`: vùng `{0.5, 0.1, 0.3, 0.3}`, ngưỡng 0,6/0,4.

**Test_Steps**

1. Lưu cấu hình cho hai ao, đọc lại cả hai.
2. Đổi vùng của `AO-A` thành `{0.1, 0.1, 0.4, 0.4}`, đọc lại cả hai.

**Expected_Result**

- Bước 1: mỗi ao trả đúng giá trị của mình.
- Bước 2: `AO-A` đổi, `AO-B` không đổi. Không sửa mã, không khởi động lại service.

**Bằng chứng:** Phản hồi HTTP; dòng CSDL.

**Dọn dẹp:** Xóa vùng ăn của hai ao, [TT-11](README.md#tt-11).

<a id="tc-feed-1502"></a>

#### TC-FEED-15.02 · Từ chối vùng ăn ngoài hình hoặc kích thước bằng 0

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-15 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC3 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- `AO-A` đang có vùng `{0.2, 0.2, 0.4, 0.4}`. [V-06](../TEST-PLAN.md#v-06) đã được chốt.

**Test_Data**

- Hợp lệ: `{0, 0, 1, 1}`; `{0.6, 0.6, 0.4, 0.4}`.
- Sai: `{0.8, 0.2, 0.3, 0.4}`; `{0.2, 0.8, 0.4, 0.3}`; `{-0.1, 0, 0.5, 0.5}`; `{0.2, 0.2, 0, 0.4}`; `{0.2, 0.2, 0.4, 0}`.

**Test_Steps**

1. Lưu từng vùng, đọc lại cấu hình.

**Expected_Result**

- Hai vùng hợp lệ được lưu.
- Năm vùng sai trả mã `4xx` và chỉ ra trường sai. Cấu hình giữ giá trị trước đó.

**Bằng chứng:** Phản hồi HTTP từng biến thể.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1503"></a>

#### TC-FEED-15.03 · Từ chối ngưỡng duy trì không nhỏ hơn ngưỡng bắt đầu

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-15 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC3 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Giá trị biên |

**Preconditions**

- `AO-A` đang dùng ngưỡng 0,5/0,3 (bắt đầu/duy trì). [V-06](../TEST-PLAN.md#v-06) đã được chốt.

**Test_Data**

- 0,50/0,49; 0,50/0,50; 0,50/0,60.

**Test_Steps**

1. Lưu từng cặp ngưỡng, đọc lại cấu hình.

**Expected_Result**

- 0,50/0,49: được lưu.
- 0,50/0,50 và 0,50/0,60: trả mã `4xx`, chỉ ra trường sai, giữ cấu hình trước đó.

**Bằng chứng:** Phản hồi HTTP từng biến thể.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1504"></a>

#### TC-FEED-15.04 · Vùng ăn không lệch khi độ phân giải hình thay đổi

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-15 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC3 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | HYBRID | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- Camera giả phát hình có khung mốc vẽ sẵn tại 20%–60% chiều ngang và chiều dọc.

**Test_Data**

- 1920×1080 và 1280×720.

**Test_Steps**

1. Trên web, kéo vùng ăn trùng khung mốc ở 1920×1080, lưu.
2. Đổi camera giả sang 1280×720, mở lại màn hình.

**Expected_Result**

- `x`, `y`, `width`, `height` nằm trong 0..1, lệch không quá 0,02 so với 0,2/0,2/0,4/0,4.
- Ở 1280×720, vùng ăn vẫn trùng khung mốc, giá trị lưu không đổi.

**Bằng chứng:** Hai ảnh màn hình; phản hồi HTTP.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Sai số 0,02 do thao tác kéo chuột, kế hoạch tự chọn.

<a id="tc-feed-1505"></a>

#### TC-FEED-15.05 · Chỉ đếm cá và viên cám trong vùng ăn của ao

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-15 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC3 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Phân vùng tương đương |

**Preconditions**

- Bộ nhận diện trả danh sách vị trí, phần lọc vùng ăn là mã thật.

**Test_Data**

- Vùng `{0.2, 0.2, 0.4, 0.4}`. 3 viên tại (0,3; 0,3), 5 viên tại (0,9; 0,9).

**Test_Steps**

1. Chạy bước đếm trên khung hình này.

**Expected_Result**

- Số viên đếm được là 3.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Không cần.

<a id="tc-feed-16"></a>

### TC-FEED-16: Chạy thử nhận diện trước khi bật thích ứng

Yêu cầu: `FR-FEED-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-1601"></a>

#### TC-FEED-16.01 · Chưa khoanh vùng hoặc chưa chạy thử đạt thì không bật được thích ứng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-16 |
| Requirement_IDs | FR-FEED-001;UI-006 | Acceptance Criteria | FR-FEED-001: AC4 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- [V-06](../TEST-PLAN.md#v-06) đã chốt endpoint bật chế độ thích ứng.

**Test_Data**

- (chưa có vùng ăn); (có vùng ăn, chưa chạy thử); (có vùng ăn, chạy thử *Không đạt*); (có vùng ăn, chạy thử *Đạt*).

**Test_Steps**

1. Dựng từng trạng thái, gửi yêu cầu bật thích ứng, đọc lại cấu hình.

**Expected_Result**

- Ba trạng thái đầu: bị từ chối bằng mã `4xx`, thông báo nêu đúng bước còn thiếu, `adaptive_enabled` = false.
- Trạng thái cuối: thành công, `adaptive_enabled` = true, `vision_verified_at` có giá trị.

**Bằng chứng:** Phản hồi HTTP; dòng CSDL.

**Dọn dẹp:** [TT-11](README.md#tt-11).

<a id="tc-feed-1602"></a>

#### TC-FEED-16.02 · Chạy thử nhận diện vẫn bị cổng an toàn chặn

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-16 |
| Requirement_IDs | FR-FEED-001;FR-FEED-002 | Acceptance Criteria | FR-FEED-001: AC4 |
| Test_Level | SYSTEM | Test_Type | SECURITY;FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Bảng quyết định |

**Preconditions**

- `AO-A` có vùng ăn, chưa chạy thử. pH ép 9,1.

**Test_Data**

- Lệnh chạy thử nhận diện (1 xung `MANUAL`).

**Test_Steps**

1. Bắt đầu chạy thử.
2. Đếm xung, đọc `vision_verified_at`.

**Expected_Result**

- Trả `409`, `minterm` = 23. 0 xung.
- `vision_verified_at` vẫn rỗng.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT; dòng CSDL.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Hợp đồng chưa có endpoint chạy thử nhận diện ([V-06](../TEST-PLAN.md#v-06)).

<a id="tc-feed-1603"></a>

#### TC-FEED-16.03 · Chạy thử nhận diện được trừ vào hạn mức

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-16 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC4 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `TS-ALLOW`, có vùng ăn, camera giả đang phát.

**Test_Data**

- Một lượt chạy thử.

**Test_Steps**

1. Chạy thử, chờ hết thời gian chờ, đọc kết quả hiển thị.
2. Xác nhận *Đạt*.
3. Đọc phiên và lượng đã dùng.

**Expected_Result**

- Đúng 1 xung, `source` = `MANUAL`.
- Màn hình có ảnh với khung nhận diện, số cá và số viên đếm được trong vùng ăn.
- Lượng đã dùng tăng bằng `dispensedGrams` của phiên.

**Bằng chứng:** Ảnh màn hình; nhật ký MQTT; dòng CSDL.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Hợp đồng chưa có endpoint chạy thử nhận diện ([V-06](../TEST-PLAN.md#v-06)).

<a id="tc-feed-1604"></a>

#### TC-FEED-16.04 · Không lấy được hình thì không ghi kết quả chạy thử

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-16 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC4 |
| Test_Level | SYSTEM | Test_Type | RELIABILITY |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Đoán lỗi |

**Preconditions**

- `AO-A` có vùng ăn `{0.2, 0.2, 0.4, 0.4}`, chưa chạy thử. Camera giả đang tắt.

**Test_Data**

- Thao tác 1: mở màn hình khoanh vùng. Thao tác 2: bắt đầu chạy thử.

**Test_Steps**

1. Làm từng thao tác.
2. Đọc lại cấu hình.

**Expected_Result**

- Cả hai thao tác báo lỗi camera.
- Vùng ăn giữ nguyên. `vision_verified_at` vẫn rỗng, `adaptive_enabled` = false.

**Bằng chứng:** Ảnh màn hình; dòng CSDL.

**Dọn dẹp:** Bật lại camera giả, [TT-11](README.md#tt-11).

**Ghi chú:** Hợp đồng chưa có endpoint chạy thử nhận diện ([V-06](../TEST-PLAN.md#v-06)).

<a id="tc-feed-17"></a>

### TC-FEED-17: Đổi vùng ăn thì tự tắt thích ứng

Yêu cầu: `FR-FEED-001`. Nguồn ca gốc: SRS v1.6, Phụ lục C.2.

<a id="tc-feed-1701"></a>

#### TC-FEED-17.01 · Đổi vùng ăn thì xóa kết quả chạy thử và tắt thích ứng

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-17 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC4 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng;Chờ chốt yêu cầu | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `AO-A` có vùng ăn, chạy thử đã đạt, `adaptive_enabled` = true.

**Test_Data**

- Vùng mới `{0.3, 0.3, 0.4, 0.4}`.

**Test_Steps**

1. Lưu vùng ăn mới, đọc lại cấu hình.
2. Gửi yêu cầu bật lại thích ứng.

**Expected_Result**

- Bước 1: vùng mới được lưu, `vision_verified_at` rỗng, `adaptive_enabled` = false.
- Bước 2: bị từ chối, thông báo cần chạy thử lại.

**Bằng chứng:** Phản hồi HTTP; dòng CSDL.

**Dọn dẹp:** [TT-11](README.md#tt-11).

**Ghi chú:** Hợp đồng chưa có endpoint lưu vùng ăn và bật thích ứng ([V-06](../TEST-PLAN.md#v-06)).

<a id="tc-feed-1702"></a>

#### TC-FEED-17.02 · Thích ứng đã tắt thì tới giờ cũng không chạy chu trình

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-17 |
| Requirement_IDs | FR-FEED-001 | Acceptance Criteria | FR-FEED-001: AC4 |
| Test_Level | INTEGRATION | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P1 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-1) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `AO-A` có vùng ăn nhưng `vision_verified_at` rỗng và `adaptive_enabled` = false (nạp thẳng vào CSDL). Cổng an toàn cho phép. Đồng hồ giả.

**Test_Data**

- Cho đồng hồ đi qua thời điểm bắt đầu khung giờ.

**Test_Steps**

1. Chạy đồng hồ qua giờ bắt đầu khung, thêm 10 phút.
2. Đọc sự kiện và phiên.

**Expected_Result**

- 0 sự kiện `feeding.pulse.requested` có `source` = `ADAPTIVE`.

**Bằng chứng:** Báo cáo test tự động.

**Dọn dẹp:** Hủy container tạm.

<a id="tc-feed-1703"></a>

#### TC-FEED-17.03 · Lệnh tay và hẹn giờ vẫn chạy khi thích ứng tự tắt

| Trường | Giá trị | Trường | Giá trị |
|---|---|---|---|
| Test_Case_Version | 1.0 | Ca gốc SRS | TC-FEED-17 |
| Requirement_IDs | FR-FEED-001;FR-DEV-001 | Acceptance Criteria | FR-FEED-001: AC4 |
| Test_Level | SYSTEM | Test_Type | FUNCTIONAL |
| Execution_Mode | AUTOMATED | Priority | P2 |
| Sprint | Sprint 6 | Environment | LOCAL (MT-2) |
| Mức sẵn sàng | Chờ tính năng | Kỹ thuật thiết kế | Chuyển trạng thái |

**Preconditions**

- `AO-A` có vùng ăn nhưng `vision_verified_at` rỗng và `adaptive_enabled` = false (nạp thẳng vào CSDL). `TS-ALLOW`, thời gian nghỉ 1 phút.

**Test_Data**

- Lệnh tay 1 xung. Hẹn giờ sau thời điểm lưu 5 phút, 1 xung.

**Test_Steps**

1. Lưu lịch hẹn giờ, gửi lệnh tay.
2. Chờ qua mốc hẹn 60 giây.
3. Đếm xung theo từng nguồn.

**Expected_Result**

- Lệnh tay trả `202`, 1 xung `MANUAL`.
- Tới giờ hẹn có 1 xung `TIMER`.

**Bằng chứng:** Phản hồi HTTP; nhật ký MQTT.

**Dọn dẹp:** Xóa lịch hẹn giờ, [TT-11](README.md#tt-11).

<a id="phụ-lục-a"></a>

## Phụ lục A: 128 dòng bảng chân trị

Bảng sinh từ hai luật trong SRS, không đọc từ mã cần kiểm:

- `k = 16·TEMP_OK + 8·PH_OK + 4·PUMP_QUIET + 2·WINDOW_COOLDOWN_OK + 1·QUOTA_OK` ([SRS:778](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L778)).
- `ALLOW` khi và chỉ khi mọi biến **bắt buộc** của hồ sơ bằng 1 ([SRS:783](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L783)). Biến "không quan tâm": `TEMP_OK` ở `NO_TEMP` và `NO_TEMP_NO_PH`; `PH_OK` ở `NO_PH` và `NO_TEMP_NO_PH`.

Tổng: 9 dòng `ALLOW`, 119 dòng `BLOCK`.

### Hồ sơ FULL, mặt nạ 0x80000000 = 2147483648

| Mã dòng | k | TEMP_OK | PH_OK | PUMP_QUIET | WINDOW_COOLDOWN_OK | QUOTA_OK | Mong đợi | Biến bắt buộc bằng 0 |
|---|---:|:-:|:-:|:-:|:-:|:-:|---|---|
| FULL-00 | 0 | 0 | 0 | 0 | 0 | 0 | BLOCK | TEMP_OK, PH_OK, PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| FULL-01 | 1 | 0 | 0 | 0 | 0 | 1 | BLOCK | TEMP_OK, PH_OK, PUMP_QUIET, WINDOW_COOLDOWN_OK |
| FULL-02 | 2 | 0 | 0 | 0 | 1 | 0 | BLOCK | TEMP_OK, PH_OK, PUMP_QUIET, QUOTA_OK |
| FULL-03 | 3 | 0 | 0 | 0 | 1 | 1 | BLOCK | TEMP_OK, PH_OK, PUMP_QUIET |
| FULL-04 | 4 | 0 | 0 | 1 | 0 | 0 | BLOCK | TEMP_OK, PH_OK, WINDOW_COOLDOWN_OK, QUOTA_OK |
| FULL-05 | 5 | 0 | 0 | 1 | 0 | 1 | BLOCK | TEMP_OK, PH_OK, WINDOW_COOLDOWN_OK |
| FULL-06 | 6 | 0 | 0 | 1 | 1 | 0 | BLOCK | TEMP_OK, PH_OK, QUOTA_OK |
| FULL-07 | 7 | 0 | 0 | 1 | 1 | 1 | BLOCK | TEMP_OK, PH_OK |
| FULL-08 | 8 | 0 | 1 | 0 | 0 | 0 | BLOCK | TEMP_OK, PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| FULL-09 | 9 | 0 | 1 | 0 | 0 | 1 | BLOCK | TEMP_OK, PUMP_QUIET, WINDOW_COOLDOWN_OK |
| FULL-10 | 10 | 0 | 1 | 0 | 1 | 0 | BLOCK | TEMP_OK, PUMP_QUIET, QUOTA_OK |
| FULL-11 | 11 | 0 | 1 | 0 | 1 | 1 | BLOCK | TEMP_OK, PUMP_QUIET |
| FULL-12 | 12 | 0 | 1 | 1 | 0 | 0 | BLOCK | TEMP_OK, WINDOW_COOLDOWN_OK, QUOTA_OK |
| FULL-13 | 13 | 0 | 1 | 1 | 0 | 1 | BLOCK | TEMP_OK, WINDOW_COOLDOWN_OK |
| FULL-14 | 14 | 0 | 1 | 1 | 1 | 0 | BLOCK | TEMP_OK, QUOTA_OK |
| FULL-15 | 15 | 0 | 1 | 1 | 1 | 1 | BLOCK | TEMP_OK |
| FULL-16 | 16 | 1 | 0 | 0 | 0 | 0 | BLOCK | PH_OK, PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| FULL-17 | 17 | 1 | 0 | 0 | 0 | 1 | BLOCK | PH_OK, PUMP_QUIET, WINDOW_COOLDOWN_OK |
| FULL-18 | 18 | 1 | 0 | 0 | 1 | 0 | BLOCK | PH_OK, PUMP_QUIET, QUOTA_OK |
| FULL-19 | 19 | 1 | 0 | 0 | 1 | 1 | BLOCK | PH_OK, PUMP_QUIET |
| FULL-20 | 20 | 1 | 0 | 1 | 0 | 0 | BLOCK | PH_OK, WINDOW_COOLDOWN_OK, QUOTA_OK |
| FULL-21 | 21 | 1 | 0 | 1 | 0 | 1 | BLOCK | PH_OK, WINDOW_COOLDOWN_OK |
| FULL-22 | 22 | 1 | 0 | 1 | 1 | 0 | BLOCK | PH_OK, QUOTA_OK |
| FULL-23 | 23 | 1 | 0 | 1 | 1 | 1 | BLOCK | PH_OK |
| FULL-24 | 24 | 1 | 1 | 0 | 0 | 0 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| FULL-25 | 25 | 1 | 1 | 0 | 0 | 1 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK |
| FULL-26 | 26 | 1 | 1 | 0 | 1 | 0 | BLOCK | PUMP_QUIET, QUOTA_OK |
| FULL-27 | 27 | 1 | 1 | 0 | 1 | 1 | BLOCK | PUMP_QUIET |
| FULL-28 | 28 | 1 | 1 | 1 | 0 | 0 | BLOCK | WINDOW_COOLDOWN_OK, QUOTA_OK |
| FULL-29 | 29 | 1 | 1 | 1 | 0 | 1 | BLOCK | WINDOW_COOLDOWN_OK |
| FULL-30 | 30 | 1 | 1 | 1 | 1 | 0 | BLOCK | QUOTA_OK |
| FULL-31 | 31 | 1 | 1 | 1 | 1 | 1 | **ALLOW** | – |

### Hồ sơ NO_TEMP, mặt nạ 0x80008000 = 2147516416

| Mã dòng | k | TEMP_OK | PH_OK | PUMP_QUIET | WINDOW_COOLDOWN_OK | QUOTA_OK | Mong đợi | Biến bắt buộc bằng 0 |
|---|---:|:-:|:-:|:-:|:-:|:-:|---|---|
| NO_TEMP-00 | 0 | 0 | 0 | 0 | 0 | 0 | BLOCK | PH_OK, PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP-01 | 1 | 0 | 0 | 0 | 0 | 1 | BLOCK | PH_OK, PUMP_QUIET, WINDOW_COOLDOWN_OK |
| NO_TEMP-02 | 2 | 0 | 0 | 0 | 1 | 0 | BLOCK | PH_OK, PUMP_QUIET, QUOTA_OK |
| NO_TEMP-03 | 3 | 0 | 0 | 0 | 1 | 1 | BLOCK | PH_OK, PUMP_QUIET |
| NO_TEMP-04 | 4 | 0 | 0 | 1 | 0 | 0 | BLOCK | PH_OK, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP-05 | 5 | 0 | 0 | 1 | 0 | 1 | BLOCK | PH_OK, WINDOW_COOLDOWN_OK |
| NO_TEMP-06 | 6 | 0 | 0 | 1 | 1 | 0 | BLOCK | PH_OK, QUOTA_OK |
| NO_TEMP-07 | 7 | 0 | 0 | 1 | 1 | 1 | BLOCK | PH_OK |
| NO_TEMP-08 | 8 | 0 | 1 | 0 | 0 | 0 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP-09 | 9 | 0 | 1 | 0 | 0 | 1 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK |
| NO_TEMP-10 | 10 | 0 | 1 | 0 | 1 | 0 | BLOCK | PUMP_QUIET, QUOTA_OK |
| NO_TEMP-11 | 11 | 0 | 1 | 0 | 1 | 1 | BLOCK | PUMP_QUIET |
| NO_TEMP-12 | 12 | 0 | 1 | 1 | 0 | 0 | BLOCK | WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP-13 | 13 | 0 | 1 | 1 | 0 | 1 | BLOCK | WINDOW_COOLDOWN_OK |
| NO_TEMP-14 | 14 | 0 | 1 | 1 | 1 | 0 | BLOCK | QUOTA_OK |
| NO_TEMP-15 | 15 | 0 | 1 | 1 | 1 | 1 | **ALLOW** | – |
| NO_TEMP-16 | 16 | 1 | 0 | 0 | 0 | 0 | BLOCK | PH_OK, PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP-17 | 17 | 1 | 0 | 0 | 0 | 1 | BLOCK | PH_OK, PUMP_QUIET, WINDOW_COOLDOWN_OK |
| NO_TEMP-18 | 18 | 1 | 0 | 0 | 1 | 0 | BLOCK | PH_OK, PUMP_QUIET, QUOTA_OK |
| NO_TEMP-19 | 19 | 1 | 0 | 0 | 1 | 1 | BLOCK | PH_OK, PUMP_QUIET |
| NO_TEMP-20 | 20 | 1 | 0 | 1 | 0 | 0 | BLOCK | PH_OK, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP-21 | 21 | 1 | 0 | 1 | 0 | 1 | BLOCK | PH_OK, WINDOW_COOLDOWN_OK |
| NO_TEMP-22 | 22 | 1 | 0 | 1 | 1 | 0 | BLOCK | PH_OK, QUOTA_OK |
| NO_TEMP-23 | 23 | 1 | 0 | 1 | 1 | 1 | BLOCK | PH_OK |
| NO_TEMP-24 | 24 | 1 | 1 | 0 | 0 | 0 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP-25 | 25 | 1 | 1 | 0 | 0 | 1 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK |
| NO_TEMP-26 | 26 | 1 | 1 | 0 | 1 | 0 | BLOCK | PUMP_QUIET, QUOTA_OK |
| NO_TEMP-27 | 27 | 1 | 1 | 0 | 1 | 1 | BLOCK | PUMP_QUIET |
| NO_TEMP-28 | 28 | 1 | 1 | 1 | 0 | 0 | BLOCK | WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP-29 | 29 | 1 | 1 | 1 | 0 | 1 | BLOCK | WINDOW_COOLDOWN_OK |
| NO_TEMP-30 | 30 | 1 | 1 | 1 | 1 | 0 | BLOCK | QUOTA_OK |
| NO_TEMP-31 | 31 | 1 | 1 | 1 | 1 | 1 | **ALLOW** | – |

### Hồ sơ NO_PH, mặt nạ 0x80800000 = 2155872256

| Mã dòng | k | TEMP_OK | PH_OK | PUMP_QUIET | WINDOW_COOLDOWN_OK | QUOTA_OK | Mong đợi | Biến bắt buộc bằng 0 |
|---|---:|:-:|:-:|:-:|:-:|:-:|---|---|
| NO_PH-00 | 0 | 0 | 0 | 0 | 0 | 0 | BLOCK | TEMP_OK, PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_PH-01 | 1 | 0 | 0 | 0 | 0 | 1 | BLOCK | TEMP_OK, PUMP_QUIET, WINDOW_COOLDOWN_OK |
| NO_PH-02 | 2 | 0 | 0 | 0 | 1 | 0 | BLOCK | TEMP_OK, PUMP_QUIET, QUOTA_OK |
| NO_PH-03 | 3 | 0 | 0 | 0 | 1 | 1 | BLOCK | TEMP_OK, PUMP_QUIET |
| NO_PH-04 | 4 | 0 | 0 | 1 | 0 | 0 | BLOCK | TEMP_OK, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_PH-05 | 5 | 0 | 0 | 1 | 0 | 1 | BLOCK | TEMP_OK, WINDOW_COOLDOWN_OK |
| NO_PH-06 | 6 | 0 | 0 | 1 | 1 | 0 | BLOCK | TEMP_OK, QUOTA_OK |
| NO_PH-07 | 7 | 0 | 0 | 1 | 1 | 1 | BLOCK | TEMP_OK |
| NO_PH-08 | 8 | 0 | 1 | 0 | 0 | 0 | BLOCK | TEMP_OK, PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_PH-09 | 9 | 0 | 1 | 0 | 0 | 1 | BLOCK | TEMP_OK, PUMP_QUIET, WINDOW_COOLDOWN_OK |
| NO_PH-10 | 10 | 0 | 1 | 0 | 1 | 0 | BLOCK | TEMP_OK, PUMP_QUIET, QUOTA_OK |
| NO_PH-11 | 11 | 0 | 1 | 0 | 1 | 1 | BLOCK | TEMP_OK, PUMP_QUIET |
| NO_PH-12 | 12 | 0 | 1 | 1 | 0 | 0 | BLOCK | TEMP_OK, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_PH-13 | 13 | 0 | 1 | 1 | 0 | 1 | BLOCK | TEMP_OK, WINDOW_COOLDOWN_OK |
| NO_PH-14 | 14 | 0 | 1 | 1 | 1 | 0 | BLOCK | TEMP_OK, QUOTA_OK |
| NO_PH-15 | 15 | 0 | 1 | 1 | 1 | 1 | BLOCK | TEMP_OK |
| NO_PH-16 | 16 | 1 | 0 | 0 | 0 | 0 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_PH-17 | 17 | 1 | 0 | 0 | 0 | 1 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK |
| NO_PH-18 | 18 | 1 | 0 | 0 | 1 | 0 | BLOCK | PUMP_QUIET, QUOTA_OK |
| NO_PH-19 | 19 | 1 | 0 | 0 | 1 | 1 | BLOCK | PUMP_QUIET |
| NO_PH-20 | 20 | 1 | 0 | 1 | 0 | 0 | BLOCK | WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_PH-21 | 21 | 1 | 0 | 1 | 0 | 1 | BLOCK | WINDOW_COOLDOWN_OK |
| NO_PH-22 | 22 | 1 | 0 | 1 | 1 | 0 | BLOCK | QUOTA_OK |
| NO_PH-23 | 23 | 1 | 0 | 1 | 1 | 1 | **ALLOW** | – |
| NO_PH-24 | 24 | 1 | 1 | 0 | 0 | 0 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_PH-25 | 25 | 1 | 1 | 0 | 0 | 1 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK |
| NO_PH-26 | 26 | 1 | 1 | 0 | 1 | 0 | BLOCK | PUMP_QUIET, QUOTA_OK |
| NO_PH-27 | 27 | 1 | 1 | 0 | 1 | 1 | BLOCK | PUMP_QUIET |
| NO_PH-28 | 28 | 1 | 1 | 1 | 0 | 0 | BLOCK | WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_PH-29 | 29 | 1 | 1 | 1 | 0 | 1 | BLOCK | WINDOW_COOLDOWN_OK |
| NO_PH-30 | 30 | 1 | 1 | 1 | 1 | 0 | BLOCK | QUOTA_OK |
| NO_PH-31 | 31 | 1 | 1 | 1 | 1 | 1 | **ALLOW** | – |

### Hồ sơ NO_TEMP_NO_PH, mặt nạ 0x80808080 = 2155905152

| Mã dòng | k | TEMP_OK | PH_OK | PUMP_QUIET | WINDOW_COOLDOWN_OK | QUOTA_OK | Mong đợi | Biến bắt buộc bằng 0 |
|---|---:|:-:|:-:|:-:|:-:|:-:|---|---|
| NO_TEMP_NO_PH-00 | 0 | 0 | 0 | 0 | 0 | 0 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP_NO_PH-01 | 1 | 0 | 0 | 0 | 0 | 1 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK |
| NO_TEMP_NO_PH-02 | 2 | 0 | 0 | 0 | 1 | 0 | BLOCK | PUMP_QUIET, QUOTA_OK |
| NO_TEMP_NO_PH-03 | 3 | 0 | 0 | 0 | 1 | 1 | BLOCK | PUMP_QUIET |
| NO_TEMP_NO_PH-04 | 4 | 0 | 0 | 1 | 0 | 0 | BLOCK | WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP_NO_PH-05 | 5 | 0 | 0 | 1 | 0 | 1 | BLOCK | WINDOW_COOLDOWN_OK |
| NO_TEMP_NO_PH-06 | 6 | 0 | 0 | 1 | 1 | 0 | BLOCK | QUOTA_OK |
| NO_TEMP_NO_PH-07 | 7 | 0 | 0 | 1 | 1 | 1 | **ALLOW** | – |
| NO_TEMP_NO_PH-08 | 8 | 0 | 1 | 0 | 0 | 0 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP_NO_PH-09 | 9 | 0 | 1 | 0 | 0 | 1 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK |
| NO_TEMP_NO_PH-10 | 10 | 0 | 1 | 0 | 1 | 0 | BLOCK | PUMP_QUIET, QUOTA_OK |
| NO_TEMP_NO_PH-11 | 11 | 0 | 1 | 0 | 1 | 1 | BLOCK | PUMP_QUIET |
| NO_TEMP_NO_PH-12 | 12 | 0 | 1 | 1 | 0 | 0 | BLOCK | WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP_NO_PH-13 | 13 | 0 | 1 | 1 | 0 | 1 | BLOCK | WINDOW_COOLDOWN_OK |
| NO_TEMP_NO_PH-14 | 14 | 0 | 1 | 1 | 1 | 0 | BLOCK | QUOTA_OK |
| NO_TEMP_NO_PH-15 | 15 | 0 | 1 | 1 | 1 | 1 | **ALLOW** | – |
| NO_TEMP_NO_PH-16 | 16 | 1 | 0 | 0 | 0 | 0 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP_NO_PH-17 | 17 | 1 | 0 | 0 | 0 | 1 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK |
| NO_TEMP_NO_PH-18 | 18 | 1 | 0 | 0 | 1 | 0 | BLOCK | PUMP_QUIET, QUOTA_OK |
| NO_TEMP_NO_PH-19 | 19 | 1 | 0 | 0 | 1 | 1 | BLOCK | PUMP_QUIET |
| NO_TEMP_NO_PH-20 | 20 | 1 | 0 | 1 | 0 | 0 | BLOCK | WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP_NO_PH-21 | 21 | 1 | 0 | 1 | 0 | 1 | BLOCK | WINDOW_COOLDOWN_OK |
| NO_TEMP_NO_PH-22 | 22 | 1 | 0 | 1 | 1 | 0 | BLOCK | QUOTA_OK |
| NO_TEMP_NO_PH-23 | 23 | 1 | 0 | 1 | 1 | 1 | **ALLOW** | – |
| NO_TEMP_NO_PH-24 | 24 | 1 | 1 | 0 | 0 | 0 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP_NO_PH-25 | 25 | 1 | 1 | 0 | 0 | 1 | BLOCK | PUMP_QUIET, WINDOW_COOLDOWN_OK |
| NO_TEMP_NO_PH-26 | 26 | 1 | 1 | 0 | 1 | 0 | BLOCK | PUMP_QUIET, QUOTA_OK |
| NO_TEMP_NO_PH-27 | 27 | 1 | 1 | 0 | 1 | 1 | BLOCK | PUMP_QUIET |
| NO_TEMP_NO_PH-28 | 28 | 1 | 1 | 1 | 0 | 0 | BLOCK | WINDOW_COOLDOWN_OK, QUOTA_OK |
| NO_TEMP_NO_PH-29 | 29 | 1 | 1 | 1 | 0 | 1 | BLOCK | WINDOW_COOLDOWN_OK |
| NO_TEMP_NO_PH-30 | 30 | 1 | 1 | 1 | 1 | 0 | BLOCK | QUOTA_OK |
| NO_TEMP_NO_PH-31 | 31 | 1 | 1 | 1 | 1 | 1 | **ALLOW** | – |
