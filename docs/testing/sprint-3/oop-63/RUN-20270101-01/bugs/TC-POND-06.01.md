# TC-POND-06.01: svc-pond-config chưa tiêu thụ device.sensor-mask.applied để cập nhật sync_status

- **Task kiểm thử / tính năng:** OOP-63 / OOP-37 / OOP-41 (svc-pond-config + svc-iot-device)
- **Build commit (aquacare-oosd PR #58):** `13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112`
- **Đợt chạy:** `RUN-20270101-01`
- **Execution_ID:** `EXE-OOP-63-20270101-01-0001`
- **Trạng thái Jira:** Không tạo Bug Jira trong Sprint 3 (gom vào báo cáo tuần 3 để tạo task sửa lỗi Sprint 4).

## Kết quả mong đợi
Bước 1 trả 200, isSamplingEnabled=false; đúng 1 sự kiện SensorMaskChanged (TDS, false); đúng 1 lệnh SET_MASK adcMask=13 có commandId không rỗng; GET /ponds/{AO-A} trả syncStatus=APPLIED và device_runtime_states có active_adc_mask=13, mask_sync_status=SYNCED.

## Kết quả thực tế
PATCH=200; SensorMaskChanged=1; SET_MASK(adcMask=13)=1 (cid=780ec2d4-9e9f-4f5a-9ddc-bfeffe4391be); ACK=APPLIED; DB active=13 mask_sync_status=SYNCED; SensorMaskApplied phát ra=1; nhưng GET /ponds/{AO-A} TDS.syncStatus='PENDING_SYNC' (chưa chuyển APPLIED).

## Ghi chú nguyên nhân gốc
Lỗi đồng bộ chéo service: svc-iot-device đã phát device.sensor-mask.applied qua Outbox nhưng svc-pond-config chưa có consumer cập nhật pond_config_schema.sensor_configs.sync_status.

## Bằng chứng
- `../TC-POND-06.01/01-execution.log`
- `../TC-POND-06.01/02-brave-summary-table.png`
- `../TC-POND-06.01/03-powershell-mask-root-cause.png`
