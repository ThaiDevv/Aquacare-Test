# Ghi nhận lỗi: `UT-IOT-04` (`N-09`)

- **Task kiểm thử:** `OOP-76` (Sprint 4)
- **Nhóm / Ca:** `UT-IOT` / `UT-IOT-04` — `TelemetryRecord.idempotencyKey`
- **Test class / method:** `services/svc-iot-device/src/test/java/com/aquacare/iotdevice/domain/TelemetryRecordTest.java#shouldDifferIdempotencyKeyWhenRecordedAtDiffers`
- **Build / commit đồng bộ:** `ngnsusinn/aquacare-oosd@0f5ced57b64608239c4af85033582a13efe66346ae69fe2229dd2cb24170b7c5` (đồng bộ tại `Aquacare-Test@4b508d4`)
- **Nguồn yêu cầu:** `SRS:1008` (`FR-DEV-002`), `docs/testing/TEST-PLAN.md` nghi vấn `N-09`, `docs/testing/UNIT-TESTS.md` mục `UT-IOT-04`
- **Mức độ ảnh hưởng:** S1 nếu bo mạch không giữ bộ đếm `seq` sau khi khởi động lại (mẫu số đo mới có thể bị coi là trùng và bị bỏ qua không báo lỗi).

## Bước tái hiện

1. Phân tích 2 bản tin telemetry hợp lệ cùng `seq = 42`, cùng `readings = {"PH": 7.2}`, khác `recordedAt` (`2027-01-02T05:00:00Z` và `2027-01-02T05:01:00Z`).
2. Gọi `idempotencyKey("A1B2C3D4E5F6", SensorChannel.PH)` trên cả hai bản ghi.
3. So sánh hai khóa trả về.

## Kết quả mong đợi vs thực tế

- **Mong đợi:** Hai khóa khác nhau vì `SRS:1008` yêu cầu khử trùng dựa trên khóa tổ hợp `(device_mac, recorded_at, sequence_id)`.
- **Thực tế:** Cả hai trả cùng chuỗi `A1B2C3D4E5F6:42:PH` do `TelemetryRecord.java:237` đang ghép `{mac}:{seq}:{channel}`, chưa đưa `recordedAt` vào khóa (khác với `offlineIdempotencyKey` ở dòng 245 đã có `toEpochMicros(recordedAt)`).

## Lưu ý xử lý theo quy trình

- **Không** sửa kỳ vọng của test để khớp mã và **không** tắt test bằng `@Disabled`.
- **Không** tạo Bug Jira trực tiếp trong Sprint 4; bàn giao Test Lead (`ThaiDevv`) ghi nhận vào báo cáo tuần để tạo task sửa lỗi trên Jira (nhãn `kiem-chung`) cho repo `ngnsusinn/aquacare-oosd` ở sprint kế tiếp.
- **Lưu ý pipeline Jenkins:** vì `UT-IOT-04` đang `FAILED` có chủ đích, bước `5c. Chốt unit test` của `tests/ci/Jenkinsfile` sẽ dừng pipeline cho tới khi `N-09` được sửa ở OOSD (hoặc nhóm chốt quyết định xử lý riêng).
