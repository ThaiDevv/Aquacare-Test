# TC-POND-07.04: GET /ponds/{AO-A} giữ syncStatus='PENDING_SYNC' sau restart hai service và ACK SET_MASK(13)

- **Task kiểm thử / tính năng:** OOP-63 / OOP-37 / OOP-41 (svc-pond-config)
- **Build commit (aquacare-oosd PR #58):** `13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112`
- **Đợt chạy:** `RUN-20270101-01`
- **Execution_ID:** `EXE-OOP-63-20270101-01-0007`
- **Trạng thái Jira:** Không tạo Bug Jira trong Sprint 3 (gom vào báo cáo tuần 3 để tạo task sửa lỗi Sprint 4).

## Kết quả mong đợi
Sau khi restart và bo nối lại, lệnh SET_MASK adcMask=13 vẫn được tự động gửi; device_runtime_states đạt active_adc_mask=13, mask_sync_status=SYNCED và GET /ponds/{AO-A} syncStatus=APPLIED trong 60 giây.

## Kết quả thực tế
Sau restart svc-iot-device + svc-pond-config và nối lại GL-NODE: tự gửi SET_MASK(13)=True, DB active=13 mask_sync_status=SYNCED, simMask=13; nhưng GET /ponds TDS.syncStatus='PENDING_SYNC'.

## Ghi chú nguyên nhân gốc
Cùng nguyên nhân với TC-POND-06.01: svc-pond-config chưa consume device.sensor-mask.applied.

## Bằng chứng
- `../TC-POND-07.04/01-execution.log`
