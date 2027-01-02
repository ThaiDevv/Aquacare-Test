# Thiết kế unit test

| Mục | Giá trị |
|---|---|
| Phiên bản | 0.1 (bản nháp chờ duyệt) |
| Ngày soạn | 26/12/2026 |
| Mã đã đọc | Repo OOSD, nhánh `sprint-2`, commit `b9e1c40` |

Danh mục này gồm 50 mục cho phần mã đã có. Viết ở Sprint 3. Unit test của tính năng mới xem [mục 4](#4-unit-test-từ-sprint-4). Lịch và người làm xem [WEEKLY-PLAN.md](WEEKLY-PLAN.md).

## 1. Quy tắc

1. Mỗi mã `UT-*` là một lớp hoặc một nhóm test có nhiều dòng dữ liệu. Tên test ghi kèm mã, ví dụ `@DisplayName("UT-PND-01 …")`, để tra được trong báo cáo JUnit.
2. Không gọi CSDL, RabbitMQ, MQTT hay mạng thật. Phần cần chúng là test tích hợp.
3. Dùng đồng hồ cố định. Không dùng `sleep`.
4. Kết quả mong đợi lấy từ cột Nguồn, không chép từ mã. Mã lệch nguồn thì để test không đạt và ghi vào báo cáo.
5. Mỗi test phải hỏng được: sửa thử một điều kiện trong mã, test phải chuyển đỏ.
6. Người viết tính năng không viết unit test cho tính năng của mình.
7. Không bỏ qua test để pipeline xanh. Test phải tắt thì ghi lý do và mã task.

**Bằng chứng.** Jenkins lưu báo cáo JUnit và coverage của từng lượt chạy. Trong CSV ghi một dòng cho mỗi nhóm, ví dụ `UT-PND`, mức `UNIT`, cách chạy `AUTOMATED`. Có một test không đạt thì cả dòng là `FAILED`, ghi mã `UT-*` hỏng vào `Actual_Result`.

## 2. Việc phải xong trước

| Việc | Vì sao | Nơi làm |
|---|---|---|
| Thêm `spring-boot-starter-test` (`scope` là `test`) vào `services/pom.xml` | Hiện chưa có. Đã thử: đặt một file test vào `src/test/java` thì build hỏng vì không có JUnit | Repo OOSD, cần PR |
| Đồng bộ mã Sprint 2 về repo này | `main` của repo này mới có khung service. Chưa có phần JWT trong `svc-common`, đăng nhập, hồ sơ ao, ánh xạ MAC | OOSD merge `sprint-2` vào `main`, rồi chạy tay workflow đồng bộ |
| Tạo `tests/unit/web/` có `package.json`, Vitest | Unit test web hiện chỉ nằm trong `tests/sprint-2/oop-49/`, gắn với một task | Repo này |

**Lưu ý khi đóng gói image.** `Dockerfile` của các service Java chạy `mvn package`, nên chạy luôn test có trong `src/test`. Một test không đạt sẽ làm hỏng bước đóng gói và chặn cả test tích hợp. Cách xử lý: trước bước đóng gói, Jenkins ghi `-DskipTests` vào `services/.mvn/maven.config` trong thư mục làm việc. Unit test đã chạy ở bước riêng trước đó. Đã thử: có file này thì `mvn package` thành công dù test hỏng.

## 3. Danh mục cho Sprint 3

| Nhóm | Thành phần | Nơi đặt | Số mục | P1 | Không giao cho người viết |
|---|---|---|---:|---:|---|
| [UT-LIB](#ut-lib) | `svc-common` | `services/svc-common/src/test/java/` | 6 | 5 | OOP-27 |
| [UT-IDN](#ut-idn) | `svc-identity` | `services/svc-identity/src/test/java/` | 12 | 11 | OOP-26 |
| [UT-PND](#ut-pnd) | `svc-pond-config` | `services/svc-pond-config/src/test/java/` | 10 | 8 | OOP-28 |
| [UT-IOT](#ut-iot) | `svc-iot-device` | `services/svc-iot-device/src/test/java/` | 10 | 10 | OOP-7, OOP-29 |
| [UT-PY](#ut-py) | `svc-ai-rag`, `svc-feeding-vision` | `services/<service>/tests/`, chạy cho cả hai service | 7 | 4 | OOP-5, OOP-27 |
| [UT-WEB](#ut-web) | `web/` | `tests/unit/web/` (đề xuất) | 5 | 3 | OOP-8, OOP-9 |
| **Tổng** | | | **50** | **41** | |

<a id="ut-lib"></a>

### UT-LIB: phần dùng chung của các service Java

| Mã | Đối tượng | Đầu vào | Kết quả mong đợi | Nguồn | Kỹ thuật | Ưu tiên |
|---|---|---|---|---|---|:-:|
| UT-LIB-01 | `AquaCareRole.fromClaim` | 6 tên vai trò; `null`, rỗng, `OPERATOR`, `GUEST` | 6 vai trò đọc đúng. 4 giá trị sau trả rỗng | [SRS:444](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L444) | Phân vùng | P1 |
| UT-LIB-02 | `AquaCareAccessTokenValidator.validate` | JWT hợp lệ; `sub` thiếu, `sub` = `abc`; `role` thiếu, `role` = `GUEST`; token có `purpose` = `EMERGENCY_FEED`; `token_type` = `REFRESH` | Chỉ JWT đầu tiên được nhận. 6 JWT sau bị từ chối | [SRS:454](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L454), [openapi:145](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L145) | Bảng quyết định | P1 |
| UT-LIB-03 | `AquaCareAuthorizationGuard.requirePondOwner` | `CUSTOMER` là chủ ao; `CUSTOMER` không phải chủ; 5 vai trò còn lại; `pondId` = `null` | Dòng đầu trả thông tin người dùng. Các dòng sau ném `AccessDeniedException`. Với `ADMIN`: chờ [V-31](TEST-PLAN.md#v-31) | [SRS:466](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L466) | Bảng quyết định | P1 |
| UT-LIB-04 | `PondOwnershipAuthorizationManager.check` | `/api/v1/ponds/{uuid}/telemetry` với chủ ao và người khác; `pondId` = `abc`; chưa đăng nhập | Chỉ chủ ao được cho qua | [SRS:466](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L466) | Bảng quyết định | P1 |
| UT-LIB-05 | `HttpPondOwnershipClient.isOwner` | Máy chủ HTTP giả trả 200, 403, 404, 500; không trả lời; từ chối kết nối | 200 trả `true`. Mọi trường hợp còn lại trả `false`, không ném lỗi ra ngoài | [SRS:466](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L466) | Đoán lỗi | P1 |
| UT-LIB-06 | `CorrelationIdFilter` | Có `X-Correlation-ID: abc-1`; không có; dài 129 ký tự; chứa dấu cách | Dòng đầu trả lại đúng `abc-1`. Ba dòng sau sinh UUID mới. Request xong thì MDC trống. Giới hạn 128 lấy từ mã, hợp đồng chưa ghi | [openapi:13](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L13) | Giá trị biên | P2 |

<a id="ut-idn"></a>

### UT-IDN: đăng nhập và phiên

| Mã | Đối tượng | Đầu vào | Kết quả mong đợi | Nguồn | Kỹ thuật | Ưu tiên |
|---|---|---|---|---|---|:-:|
| UT-IDN-01 | `User.recordFailedLogin` | `N` − 1 lần sai, rồi lần thứ `N`, với `N` đọc từ cấu hình | Các lần trước chưa khóa. Lần thứ `N` khóa, `lockedUntil` = thời điểm sai + thời gian khóa. Giá trị `N`: chờ [V-30](TEST-PLAN.md#v-30) | [openapi:82](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L82) | Giá trị biên | P1 |
| UT-IDN-02 | `User.recordFailedLogin` sau khi hết khóa | Hết khóa rồi sai 1 lần | Bộ đếm = 1, chưa khóa lại | [openapi:82](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L82) | Chuyển trạng thái | P1 |
| UT-IDN-03 | `User.isTemporarilyLocked` | `now` = `lockedUntil` − 1 ms; đúng `lockedUntil`; + 1 ms | Khóa; hết khóa; hết khóa | [openapi:82](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L82) | Giá trị biên | P2 |
| UT-IDN-04 | `RefreshToken.isActive` | Còn hạn; đúng lúc hết hạn; quá hạn 1 ms; còn hạn nhưng đã thu hồi | Chỉ dòng đầu dùng được | [SRS:454](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L454) | Giá trị biên | P1 |
| UT-IDN-05 | `TokenHasher` | `sha256Hex("abc")`; sinh 1.000 token | `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`. 1.000 token không trùng nhau | [SRS:454](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L454) | So với véc-tơ chuẩn SHA-256 | P1 |
| UT-IDN-06 | `Argon2idHasher` | Băm một mật khẩu 2 lần; kiểm mật khẩu đúng, sai | Chuỗi bắt đầu bằng `$argon2id$`. Hai bản băm khác nhau. Đúng trả `true`, sai trả `false` | [SRS:454](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L454) | Phân vùng | P1 |
| UT-IDN-07 | `StepUpPurpose.isAllowedFor` | 2 mục đích × 6 vai trò = 12 cặp | Chỉ `EMERGENCY_FEED` với `CUSTOMER` và `OTA_RELEASE` với `ADMIN` trả `true` | [openapi:145](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L145), [SRS:456](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L456) | Bảng quyết định | P1 |
| UT-IDN-08 | `AuthService.login` | Email không có; email đúng, mật khẩu sai | Hai trường hợp trả cùng mã lỗi và cùng câu thông báo. Trường hợp đầu vẫn chạy băm giả | [openapi:80](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L80) | Đoán lỗi | P1 |
| UT-IDN-09 | `AuthService.refresh` | Đổi token lần 1; dùng lại token cũ | Lần 1 trả cặp token mới, token cũ bị thu hồi. Lần 2 trả 401 | [SRS:454](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L454) | Chuyển trạng thái | P1 |
| UT-IDN-10 | `AuthService.logout` | Người B gửi refresh token của người A | 403. Token của A còn dùng được | [SRS:466](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L466) | Đoán lỗi | P1 |
| UT-IDN-11 | `AuthService.register` | Email ` A@X.VN `; email đã có; CSDL báo trùng lúc ghi | Lưu `a@x.vn`, vai trò `CUSTOMER`. Hai trường hợp sau trả 409 | [openapi:55](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L55) | Đoán lỗi | P1 |
| UT-IDN-12 | `NimbusJwtIssuer.issueAccess` | Một người dùng `CUSTOMER` | Thuật toán RS256, `sub` = mã người dùng, `role` = `CUSTOMER`, `exp` − `iat` = 900 giây | [SRS:454](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L454) | Phân vùng | P1 |

<a id="ut-pnd"></a>

### UT-PND: hồ sơ ao và MAC

| Mã | Đối tượng | Đầu vào | Kết quả mong đợi | Nguồn | Kỹ thuật | Ưu tiên |
|---|---|---|---|---|---|:-:|
| UT-PND-01 | `MacAddress.isValid` | `A1:B2:C3:D4:E5:F6`; chữ thường; 5 nhóm; 7 nhóm; `G0:…`; dấu `-`; có `\n` ở cuối; `null` | Chỉ dòng đầu hợp lệ | [openapi:995](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L995) | Phân vùng | P1 |
| UT-PND-02 | `PondRequestParser.parseCreate`: tên ao | Thiếu, `null`, số, rỗng, toàn dấu cách, 1 ký tự, `  Ao 1  ` | 4 dòng đầu và chuỗi trống bị từ chối (422). 1 ký tự nhận. Dòng cuối lưu `Ao 1`. Độ dài tối đa: chờ [V-33](TEST-PLAN.md#v-33) | [openapi:1030](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1030) | Giá trị biên | P1 |
| UT-PND-03 | `parseCreate`: loại ao | `ORNAMENTAL`, `NURSERY`, `COMMERCIAL`, `RAS`, `ras`, `OTHER`, thiếu | 4 giá trị đầu nhận, còn lại 422 | [openapi:999](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L999) | Phân vùng | P1 |
| UT-PND-04 | `parseCreate`: địa chỉ camera | `rtsp://cam.local/s1`, `https://…`, `null`; `ftp://…`, `rtsp:///s1`, `abc` | 3 giá trị đầu nhận, 3 giá trị sau 422 | [openapi:1035](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1035) | Phân vùng | P2 |
| UT-PND-05 | `parseUpdate` | `{}`; có `deviceMac`; `cameraStreamUrl` = `null` | `{}` và trường lạ bị 422. `null` nghĩa là gỡ camera | [openapi:1036](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1036) | Bảng quyết định | P1 |
| UT-PND-06 | `PondProfileFactory.create` | 4 loại ao | Mỗi ao có đúng 4 kênh `PH`, `TDS`, `TEMP`, `LEVEL` và 3 rơ-le. Mọi kênh đang đo, không ẩn. `0 <= pH_min < pH_max <= 14`, `temp_min < temp_max`. Không so từng con số vì SRS không quy định | [SRS:490](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L490), [SRS:581](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L581) | Phân vùng | P1 |
| UT-PND-07 | `ThresholdRule` | min < max; min = max; min > max; `NaN`; vô cực; `holdSeconds` = −1, 0 | Dòng đầu và `holdSeconds` = 0 nhận. Còn lại bị từ chối | [SRS:581](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L581), [openapi:1008](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L1008) | Giá trị biên | P1 |
| UT-PND-08 | `DatabaseConstraintTranslator.translate` | Lỗi trùng MAC; MAC không có trong danh mục; MAC sai dạng; lỗi khác; lỗi lồng 3 lớp | Báo đúng 3 loại lỗi MAC. Lỗi khác không bị đoán bừa. Không lộ câu SQL | [SRS:496](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L496), [SRS:497](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L497), [openapi:965](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L965) | Phân vùng | P1 |
| UT-PND-09 | `MacProjection.isBindable`, `isOwnedOrUnassigned` | Trạng thái `IN_STOCK`, `PACKED`, `INSTALLED`, `MAINTENANCE`; chủ là mình, người khác, chưa có | Chỉ `INSTALLED` gắn được. MAC của người khác không gắn được | [SRS:1885](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1885), [V-33](TEST-PLAN.md#v-33) | Bảng quyết định | P1 |
| UT-PND-10 | `OutboxRelayProcessor`: thời gian chờ gửi lại | RabbitMQ giả luôn lỗi, số lần thử 0 đến 10 | Thời gian chờ không giảm qua mỗi lần và không vượt trần cấu hình. Sự kiện không bị đánh dấu đã gửi | OOP-28 | Giá trị biên | P2 |

<a id="ut-iot"></a>

### UT-IOT: số đo và trạng thái thiết bị

| Mã | Đối tượng | Đầu vào | Kết quả mong đợi | Nguồn | Kỹ thuật | Ưu tiên |
|---|---|---|---|---|---|:-:|
| UT-IOT-01 | `DeviceMac` | Đổi `A1:B2:C3:D4:E5:F6` sang `A1B2C3D4E5F6` và ngược lại; 11 và 13 ký tự; chữ thường | Đổi hai chiều ra đúng giá trị cũ. Giá trị sai bị từ chối | [asyncapi:261](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L261) | Phân vùng | P1 |
| UT-IOT-02 | `TelemetryRecord.from`: trường bắt buộc | Hợp lệ; thiếu `seq`, `recordedAt`, `readings`; `seq` = 1.5; `recordedAt` không có múi giờ | Dòng đầu nhận. Còn lại bị từ chối, có lý do | [asyncapi:490](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L490) | Phân vùng | P1 |
| UT-IOT-03 | `TelemetryRecord.from`: số đo | `{"PH": 7.2, "ABC": 1}`; `{}`; `{"PH": "7.2"}`; có `faults` | Dòng 1 giữ `PH`, bỏ `ABC`. Dòng 2, 3 bị từ chối. `faults` giữ nguyên mã lỗi | [asyncapi:490](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L490) | Phân vùng | P1 |
| UT-IOT-04 | `TelemetryRecord.idempotencyKey` | Cùng MAC, cùng `seq`, khác `recordedAt` | Hai khóa khác nhau. Mã hiện tại không dùng `recordedAt`, xem [N-09](TEST-PLAN.md#15-nghi-vấn-lỗi-trong-code-hiện-có) | [SRS:1008](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1008) | Đoán lỗi | P1 |
| UT-IOT-05 | `HeartbeatRecord.from` | `uptimeSec` = 0, −1, `"10"`, thiếu; `fwVersion` thiếu, rỗng; `rssi` thiếu, `"abc"` | Nhận `uptimeSec` = 0 và `rssi` thiếu. Còn lại bị từ chối | [asyncapi:503](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L503) | Giá trị biên | P1 |
| UT-IOT-06 | `PondMacEvent.from` | Hợp lệ; thiếu từng trường bắt buộc; `eventType` không khớp; MAC chữ thường | Chỉ dòng đầu nhận | [asyncapi:251](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L251), [asyncapi:262](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L262) | Phân vùng | P1 |
| UT-IOT-07 | `DeviceRuntimeState.isStaleHeartbeat` | Bản tin đầu tiên; đến trễ; trùng; `uptimeSec` tăng; bo vừa khởi động lại | Chỉ bản tin trễ và trùng bị coi là cũ | OOP-29, ca `TC-OOP29-05A` đến `05C` | Bảng quyết định | P1 |
| UT-IOT-08 | `TelemetryIngestor.onTelemetry` | MAC chưa gắn ao; MAC đã gắn; bản tin trùng | Chỉ dòng 2 được lưu, đẩy WebSocket và phát sự kiện, mỗi việc đúng 1 lần | FR-MON-001 | Bảng quyết định | P1 |
| UT-IOT-09 | `LiveTelemetryHub.publish` | 2 người xem ao A, 1 người xem ao B, 1 kết nối bị hỏng | Số đo ao A chỉ tới người xem ao A. Kết nối hỏng không chặn người còn lại | [SRS:466](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L466) | Đoán lỗi | P1 |
| UT-IOT-10 | `DeviceRuntimeService.detectAndMarkOfflineDevices` | 2 bo quá hạn, trong đó 1 bo chưa gắn ao | Ghi đúng 2 sự kiện `DeviceOffline` vào Outbox. Bo có heartbeat cách đây hơn 90 giây là quá hạn ([V-14](TEST-PLAN.md#v-14)) | [SRS:1407](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1407) | Phân vùng | P1 |

<a id="ut-s3-3-s4-1"></a>

### Bổ sung trong `svc-iot-device` (OOP-76: `UT-S3-3`, `UT-S4-1`)

Hai mục dưới đây chi tiết hóa phạm vi bổ sung của mục 4 cho Sprint 3 (`tạo và khớp ACK của lệnh rơ-le`) và Sprint 4 (`khử trùng lô đồng bộ bù`). Đặt test tại `services/svc-iot-device/src/test/java/`. Không dùng CSDL, RabbitMQ, MQTT hay mạng thật.

| Mã | Đối tượng | Đầu vào | Kết quả mong đợi | Nguồn | Kỹ thuật | Ưu tiên |
|---|---|---|---|---|---|:-:|
| UT-S3-3 | `AckPayload.from`, `DeviceCommandService.sendRelayCommand`, `DeviceCommandService.handleAck` | **(a) Phân tích ACK:** `APPLIED`, `REJECTED_LOCAL`, `DUPLICATE` hợp lệ (có/không `relayBitmap`, `adcMask`); thiếu/rỗng/`>64` ký tự `commandId`; `status` lạ; `relayBitmap` = `-1`/`256`; `adcMask` = `-1`/`16`. **(b) Tạo lệnh rơ-le:** `PUMP`/`AERATOR` khi online; gửi lại cùng `(pondId, relay, idempotencyKey)` cùng `desiredOn`; cùng key nhưng ngược `desiredOn`; ao chưa gắn bo; thiết bị offline; lỗi publish MQTT. **(c) Khớp ACK:** `APPLIED` đúng hạn; `DUPLICATE` đúng hạn; `REJECTED_LOCAL` đúng hạn; MAC lạ hoặc `commandId` không khớp; lệnh đã `SUPERSEDED`/kết thúc; ACK đến trễ sau `expiresAt` (chưa có lệnh mới hơn vs đã có lệnh mới hơn) | (a) Chỉ 3 trạng thái hợp lệ trong biên được nhận, còn lại ném `IllegalArgumentException`. (b) Lưu lệnh `PENDING` với `expiresAt = now + 3000 ms` trước khi publish MQTT QoS 1 rồi đẩy `command_result`; lặp cùng key+trạng thái trả lại lệnh cũ (`replayed=true`), 0 publish thêm; ngược trạng thái trả `409 IDEMPOTENCY_KEY_REUSED`; chưa gắn bo/offline trả `409`, 0 publish; lỗi MQTT đánh dấu `TIMEOUT` và trả `503 MQTT_UNAVAILABLE`. (c) `APPLIED`/`DUPLICATE` cập nhật `relayBitmap`, hoàn tất đúng trạng thái và đẩy WebSocket; `REJECTED_LOCAL` giữ nguyên `relayBitmap`; MAC lạ/`commandId` sai/lệnh `SUPERSEDED` bị bỏ qua; ACK trễ quá `expiresAt` hoàn tất `TIMEOUT`, đối soát `relayBitmap` kèm `reconciledRelayAck` chỉ khi chưa có lệnh mới hơn | `FR-DEV-001`, `NFR-PERF-001`, [V-15](TEST-PLAN.md#v-15), [TC-DEV-01.01](test-cases/DEV.md#tc-dev-0101), [TC-DEV-01.03](test-cases/DEV.md#tc-dev-0103), [TC-DEV-01.04](test-cases/DEV.md#tc-dev-0104), [TC-DEV-01.05](test-cases/DEV.md#tc-dev-0105), [TC-DEV-01.06](test-cases/DEV.md#tc-dev-0106), OOP-41 | Bảng quyết định, giá trị biên, chuyển trạng thái | P1 |
| UT-S4-1 | `OfflineSyncBatch.from`, `TelemetryRecord.offlineIdempotencyKey`, `OfflineSyncService.ingestBatch` | **(a) Khử trùng nội bộ lô:** 2 bản ghi cùng `(seq, recordedAt)` (cả khác múi giờ `Z` vs `+07:00` hoặc lệch dưới 1 µs); 2 bản ghi cùng `seq` khác `recordedAt`; bản ghi chỉ có `feederEvent`; `overflowed=true`; `batchId` thiếu/rỗng/`>128` ký tự; `records` rỗng/`>5000`; `overflowed` sai kiểu; phần tử lỗi. **(b) Khóa chống trùng gửi bù:** cùng MAC, cùng `seq`, khác `recordedAt`; cùng thời điểm khác múi giờ/lệch sub-microsecond. **(c) Xử lý lô:** MAC chưa gắn ao; `batchId` đã tồn tại; lô mới có trùng một phần với bản ghi đã lưu (giả lập repository chỉ trả dòng mới); giao dịch CSDL ném lỗi | (a) Giữ 1 bản ghi cho cặp `(seq, recordedAt)` trùng (`intraBatchDuplicates=1`), giữ đủ 2 khi khác `recordedAt`; đếm `feederOnlyRecords` mà không làm rớt lô; bảo toàn `overflowed=true`; các đầu vào sai ném `IllegalArgumentException` kèm chỉ số `records[i]:`. (b) Khác `recordedAt` cho 2 khóa khác nhau; cùng thời điểm (chuẩn hóa micro-giây) cho cùng 1 khóa. (c) MAC chưa gắn ao trả rỗng, không ghi CSDL, không phát `OFFLINE_SYNC_ACK`; trùng `batchId` không ghi thêm telemetry/outbox nhưng vẫn phát lại `OFFLINE_SYNC_ACK` (`accepted=0`, `duplicate=total`); lô trùng một phần chỉ ghi `TelemetryIngested(isOfflineSynced=true)` cho dòng mới và đếm đúng `acceptedRecords`/`duplicateRecords`, không gọi đánh giá ngưỡng, chỉ phát `OFFLINE_SYNC_ACK` sau khi giao dịch hoàn tất; giao dịch lỗi thì không phát `OFFLINE_SYNC_ACK` | `FR-DEV-002`, `NFR-REL-002`, `NFR-REL-004`, [SRS:1008](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1008), [V-43](TEST-PLAN.md#v-43), [TC-DEV-03.02](test-cases/DEV.md#tc-dev-0302), [TC-DEV-03.03](test-cases/DEV.md#tc-dev-0303), [TC-DEV-03.04](test-cases/DEV.md#tc-dev-0304), [TC-DEV-03.06](test-cases/DEV.md#tc-dev-0306), OOP-42 | Phân vùng, giá trị biên, bảng quyết định, đoán lỗi | P1 |

<a id="ut-py"></a>

### UT-PY: phần lõi của hai service Python

| Mã | Đối tượng | Đầu vào | Kết quả mong đợi | Nguồn | Kỹ thuật | Ưu tiên |
|---|---|---|---|---|---|:-:|
| UT-PY-01 | `Settings.from_env` | `SERVER_PORT` = 0, 1, 65535, 65536, `abc`; `DB_SSLMODE` = `sai`; pool nhỏ nhất > lớn nhất; `JWT_ISSUER` rỗng | Nhận 1 và 65535. Còn lại báo lỗi ngay lúc khởi động, nêu tên biến | OOP-5 | Giá trị biên | P2 |
| UT-PY-02 | `resolve_correlation_id` | `  abc-1 `; `None`; 128 và 129 ký tự; có dấu cách ở giữa | Nhận `abc-1` và 128 ký tự. Còn lại sinh UUID mới | [openapi:13](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L13) | Giá trị biên | P2 |
| UT-PY-03 | `build_event_envelope` | Dữ liệu thường; dữ liệu có sẵn `eventId` | Có đủ `eventId`, `eventType`, `occurredAt`, `correlationId`. Dòng 2 báo lỗi | [asyncapi:251](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L251) | Phân vùng | P1 |
| UT-PY-04 | `JwtVerifier.verify_access_token` | Hợp lệ; hết hạn 5 phút; sai `iss`; ký HS256; `alg` = `none`; token step-up; `role` lạ; `sub` không phải UUID | Chỉ dòng đầu được nhận | [SRS:454](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L454), [openapi:145](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L145) | Bảng quyết định | P1 |
| UT-PY-05 | `PondOwnershipVerifier.is_owner` | `svc-pond-config` giả trả 200, 403, 404, 500, quá hạn chờ | 200 trả `True`, còn lại `False` | [SRS:466](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L466) | Đoán lỗi | P1 |
| UT-PY-06 | `UserRole.from_claim` | Như `UT-LIB-01` | Giống bản Java | [SRS:444](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L444) | Phân vùng | P1 |
| UT-PY-07 | `normalize_http_error` | Chuỗi; dict có `code`, `message`; lỗi 500 | Luôn có `code` và `message`. Không lộ lỗi hệ thống | [openapi:960](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L960) | Phân vùng | P2 |

<a id="ut-web"></a>

### UT-WEB: logic web

| Mã | Đối tượng | Đầu vào | Kết quả mong đợi | Nguồn | Kỹ thuật | Ưu tiên |
|---|---|---|---|---|---|:-:|
| UT-WEB-01 | `readPh`: giá trị | pH −0,01; 0; 7,2; 14; 14,01 | 0, 7,2 và 14 hiện đúng số. Hai giá trị ngoài dải hiện là không có số | [SRS:397](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L397) | Giá trị biên | P1 |
| UT-WEB-02 | `readPh`: lọc bản tin | Sai `pondId`; không phải JSON; thiếu `PH`; có `faults.PH` | 3 dòng đầu bị bỏ qua. Dòng 4 trả mã lỗi, không trả số | FR-MON-001, OOP-9 | Phân vùng | P1 |
| UT-WEB-03 | Đọc `VITE_KONG_BASE_URL` | `http://localhost:8000`; thiếu; `ftp://…`; có đường dẫn `/api`; có tài khoản trong URL | Chỉ dòng đầu nhận, còn lại báo lỗi rõ | OOP-8 | Phân vùng | P2 |
| UT-WEB-04 | `buildRestUrl`, `buildWebSocketUrl` | `/ponds`; `/api/v1/ponds`; `//evil.example`; gốc `https` | Không lặp `/api/v1`. Địa chỉ ngoài bị chặn. `https` đổi thành `wss` | [openapi:18](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L18) | Đoán lỗi | P1 |
| UT-WEB-05 | `portals` | Danh sách cổng | Đúng 6 cổng, đường dẫn không trùng | [SRS:444](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L444) | Danh sách kiểm tra | P2 |

Phân quyền theo cổng và chuẩn hóa MAC trên web đã có 10 test Vitest trong hồ sơ OOP-49. Sau khi OOP-30 merge thì chuyển chúng sang `tests/unit/web/`.

## 4. Unit test từ Sprint 4

Ca có mã `TC-*` đã được thiết kế đủ bước. Phần "bổ sung" chỉ là phạm vi: người test viết chi tiết trước tối thứ 3 của tuần đó, sau khi thấy thiết kế của tính năng.

| Sprint | Ca đã thiết kế | Bổ sung theo tính năng |
|---:|---|---|
| 3 | [TC-MON-03.02](test-cases/MON.md#tc-mon-0302), [TC-POND-06.02](test-cases/POND.md#tc-pond-0602), [TC-INFRA-11.01](test-cases/INFRA.md#tc-infra-1101) | Lưu bố cục thẻ, kiểm ngưỡng cảnh báo, tạo và khớp ACK của lệnh rơ-le |
| 4 | [TC-DEV-03.06](test-cases/DEV.md#tc-dev-0306) | Khử trùng lô đồng bộ bù, so mã băm gói OTA, tính tiền giỏ hàng |
| 5 | [TC-FEED-02.01](test-cases/FEED.md#tc-feed-0201), [TC-FEED-02.02](test-cases/FEED.md#tc-feed-0202), [TC-FEED-02.05](test-cases/FEED.md#tc-feed-0205), [TC-FEED-02.06](test-cases/FEED.md#tc-feed-0206), [TC-FEED-03.01](test-cases/FEED.md#tc-feed-0301), [TC-FEED-03.02](test-cases/FEED.md#tc-feed-0302), [TC-FEED-03.03](test-cases/FEED.md#tc-feed-0303), [TC-FEED-03.04](test-cases/FEED.md#tc-feed-0304), [TC-FEED-03.05](test-cases/FEED.md#tc-feed-0305), [TC-FEED-03.16](test-cases/FEED.md#tc-feed-0316), [TC-FEED-03.17](test-cases/FEED.md#tc-feed-0317), [TC-FEED-03.18](test-cases/FEED.md#tc-feed-0318), [TC-FEED-03.19](test-cases/FEED.md#tc-feed-0319), [TC-FEED-03.20](test-cases/FEED.md#tc-feed-0320), [TC-FEED-04.03](test-cases/FEED.md#tc-feed-0403), [TC-FEED-04.09](test-cases/FEED.md#tc-feed-0409), [TC-FEED-14.08](test-cases/FEED.md#tc-feed-1408), [TC-FEED-14.09](test-cases/FEED.md#tc-feed-1409), [TC-FEED-14.10](test-cases/FEED.md#tc-feed-1410), [TC-DEV-07.02](test-cases/DEV.md#tc-dev-0702), [TC-DEV-07.03](test-cases/DEV.md#tc-dev-0703), [TC-DEV-07.04](test-cases/DEV.md#tc-dev-0704), [TC-DEV-07.05](test-cases/DEV.md#tc-dev-0705), [TC-DEV-08.02](test-cases/DEV.md#tc-dev-0802), [TC-DEV-08.04](test-cases/DEV.md#tc-dev-0804), [TC-DEV-09.05](test-cases/DEV.md#tc-dev-0905), [TC-NFR-15.02](test-cases/NFR.md#tc-nfr-1502) | Chuyển trạng thái đơn hàng và kho |
| 6 | [TC-FEED-05.04](test-cases/FEED.md#tc-feed-0504), [TC-FEED-05.05](test-cases/FEED.md#tc-feed-0505), [TC-FEED-06.06](test-cases/FEED.md#tc-feed-0606), [TC-FEED-08.04](test-cases/FEED.md#tc-feed-0804) | Công thức dự báo, chọn đoạn tài liệu cho trợ lý, chuyển trạng thái phiếu bảo trì |
| 7 | [TC-NFR-10.01](test-cases/NFR.md#tc-nfr-1001), [TC-NFR-15.01](test-cases/NFR.md#tc-nfr-1501), [TC-NFR-15.05](test-cases/NFR.md#tc-nfr-1505) | Bù cho service còn dưới 80% |
| 8 | Không thêm | Chỉ chạy lại |

Bảng chân trị 128 dòng chạy trên cả bản Python và bản C. Một dòng sai là chặn phát hành.

## 5. Mục tiêu bao phủ

| Cuối sprint | Bao phủ dòng của mỗi service cốt lõi | Mã mới |
|---:|---:|---:|
| 3 | ≥ 40% | Đo, chưa chặn |
| 4 | ≥ 60% | ≥ 80% |
| 5 | ≥ 70% | ≥ 80% |
| 6 | ≥ 75% | ≥ 80% |
| 7, 8 | ≥ 80% | ≥ 80% |

Đích 80% là yêu cầu của NFR-MAINT-002 ([SRS:1465](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L1465)). Các mức giữa chừng là đề xuất. Danh sách service cốt lõi đã chốt ở [V-25](TEST-PLAN.md#v-25). Mức 80% cho mã mới là mặc định của SonarQube.

Báo cáo của Vitest chỉ liệt kê file đã được test nạp, nên phần trăm nhìn cao hơn thật. Dùng số trên SonarQube để so mục tiêu và đối chiếu với danh sách file ở lượt quét đầu.

## 6. Cách chạy trên máy cá nhân

Đã chạy thử ngày 26/12/2026 trên một bản sao mã OOSD `b9e1c40` với vài test mẫu: Java trên Fedora (JDK 25, chỉ `svc-pond-config`), Python trong container `python:3.11-slim`, web trên Node 22. Bản sao đó đã thêm `spring-boot-starter-test`.

**Java** (JDK 21 trở lên, Maven 3.9), trong `services/`:

```bash
J=org.jacoco:jacoco-maven-plugin:0.8.15
mvn -B -ntp -Dcheckstyle.skip $J:prepare-agent test $J:report
```

Chạy một service thì thêm `-pl svc-pond-config -am`. Báo cáo ở `<service>/target/site/jacoco/jacoco.xml`. Không cần sửa `pom.xml` để có JaCoCo.

**Python** 3.11, ở thư mục gốc repo, từng service một vì cả hai đều đặt tên gói là `app`:

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r services/svc-ai-rag/requirements.txt "pytest==8.*" pytest-cov
PYTHONPATH=services/svc-ai-rag python -m pytest services/svc-ai-rag/tests \
  --cov=services/svc-ai-rag/app --cov-config=tests/unit/coveragerc \
  --cov-report=xml:services/svc-ai-rag/coverage.xml
```

`tests/unit/coveragerc` có `[run]`, `branch = true`, `relative_files = true`.

**Web**, trong `tests/unit/web/`:

```bash
npm ci
npx vitest run --coverage
```

`vitest.config.ts` cần ba thiết lập, nếu thiếu thì coverage trống hoặc sai đường dẫn: `coverage.allowExternal = true`, `coverage.include` trỏ tới `web/src`, và `lcov` có `projectRoot` là thư mục gốc repo.
