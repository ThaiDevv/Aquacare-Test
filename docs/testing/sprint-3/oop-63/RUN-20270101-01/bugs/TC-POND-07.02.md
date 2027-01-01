# TC-POND-07.02: GET /ponds/{AO-A} giữ syncStatus='PENDING_SYNC' sau đồng bộ cuối adcMask=7

- **Task kiểm thử / tính năng:** OOP-63 / OOP-37 / OOP-41 (svc-pond-config)
- **Build commit (aquacare-oosd PR #58):** `13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112`
- **Đợt chạy:** `RUN-20270101-01`
- **Execution_ID:** `EXE-OOP-63-20270101-01-0006`
- **Trạng thái Jira:** Không tạo Bug Jira trong Sprint 3 (gom vào báo cáo tuần 3 để tạo task sửa lỗi Sprint 4).

## Kết quả mong đợi
Mặt nạ cuối trên GL-NODE và device_runtime_states đều là 7 (chỉ tắt LEVEL); GET /ponds/{AO-A} cho TDS bật, LEVEL tắt, cả hai syncStatus=APPLIED.

## Kết quả thực tế
SET_MASK sau reconnect=[7]; mặt nạ cuối GL-NODE=7, DB active=7 mask_sync_status=SYNCED; GET /ponds TDS=PENDING_SYNC LEVEL=PENDING_SYNC.

## Ghi chú nguyên nhân gốc
Cùng nguyên nhân với TC-POND-06.01: svc-pond-config chưa consume device.sensor-mask.applied.

## Bằng chứng
- `../TC-POND-07.02/01-execution.log`
