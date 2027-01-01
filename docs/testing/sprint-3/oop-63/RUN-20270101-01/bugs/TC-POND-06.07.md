# TC-POND-06.07: Sai lệch hành vi tắt kênh khi ao chưa gắn bo giữa POND.md v1.0 và contracts/openapi.yaml PR #58

- **Task kiểm thử / tính năng:** OOP-63 / OOP-37 / đặc tả POND.md
- **Build commit (aquacare-oosd PR #58):** `13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112`
- **Đợt chạy:** `RUN-20270101-01`
- **Execution_ID:** `EXE-OOP-63-20270101-01-0004`
- **Trạng thái Jira:** Không tạo Bug Jira trong Sprint 3 (gom vào báo cáo tuần 3 để tạo task sửa lỗi Sprint 4).

## Kết quả mong đợi
Theo POND.md (v1.0): bước 1 trả 200 (isSamplingEnabled=false, syncStatus=PENDING_SYNC), 0 lệnh MQTT; bước 2 gắn MAC-3 sinh SET_MASK adcMask=13. (Lưu ý: openapi.yaml bản PR #58 ghi 409 khi chưa gắn bo — ghi nhận sai lệch trung thực nếu thực tế trả 409.)

## Kết quả thực tế
Thực tế trả HTTP 409 ({"code":"NO_BOUND_DEVICE","message":"Hãy gắn bo trước khi đổi lấy mẫu.","correlationId":"1b06d0db-90ef-4918-a1dd-fcf6ce5a7f33"}), 0 lệnh MQTT. Khớp openapi.yaml PR #58 ('409: chưa gắn bo')=True, nhưng KHÁC đặc tả POND.md v1.0 ('200 PENDING_SYNC rồi tự gửi khi gắn MAC-3')=False.

## Ghi chú nguyên nhân gốc
Sai lệch giữa đặc tả POND.md v1.0 và contracts/openapi.yaml + svc-pond-config OOP-37 (409 NO_BOUND_DEVICE). Cần chốt lại yêu cầu ở Sprint 4.

## Bằng chứng
- `../TC-POND-06.07/01-execution.log`
- `../TC-POND-06.07/02-postman-409-no-bound-device.png`
