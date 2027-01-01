# Kiểm chứng OOP-63: `svc-iot-device` — lệnh rơ-le, mặt nạ kênh `SET_MASK` và ACK (`OOP-41`)

- **Task QA:** `OOP-63` (Sprint 3)
- **Task tính năng:** `OOP-41` (`ngnsusinn/aquacare-oosd` PR `#58`, commit `13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112`)
- **Yêu cầu:** `FR-DEV-001`, `FR-POND-003`, `NFR-PERF-001`
- **Ngoài phạm vi:** lệnh cho ăn (Sprint 5), lịch hẹn giờ rơ-le và rơ-le vật lý (Sprint 4), công tắc trên web (`OOP-45`).

## Danh mục ca kiểm thử (16 ca)

- **Mặt nạ kênh:** `TC-POND-06.01`, `TC-POND-06.02` (JUnit 5), `TC-POND-06.05`, `TC-POND-06.07`, `TC-POND-07.01`, `TC-POND-07.02`, `TC-POND-07.04`
- **Rơ-le bơm & sục khí:** `TC-DEV-01.01`, `TC-DEV-01.03`, `TC-DEV-01.04`, `TC-DEV-01.05`, `TC-DEV-01.06`, `TC-DEV-01.07`, `TC-DEV-01.08`
- **Bổ sung theo AC OOP-41:** `TC-OOP41-01` (20 lệnh liên tiếp `< 1000 ms`), `TC-OOP41-02` (ACK mang `commandId` cũ không đổi trạng thái lệnh mới)

## Cấu trúc thư mục

- `services/svc-iot-device/src/test/java/com/aquacare/iotdevice/domain/SensorMaskCombinationTest.java` — unit test 16 tổ hợp bit `adcMask` (`TC-POND-06.02`).
- `tests/sprint-3/oop-63/compose_stack.py` — khởi tạo cụm Docker Compose cô lập `aquacare-oop63` từ `--source`.
- `tests/sprint-3/oop-63/test_oop63_commands.py` — suite kiểm thử tích hợp/hợp đồng/bảo mật/hiệu năng dùng bộ giả lập `OOP-36` thật.
- `tests/sprint-3/oop-63/run_oop63_verification.py` — điều phối chạy và xuất `run.json`, `summary.json`, `steps.jsonl`, `test-results.csv`, `bugs/TC-*.md`, `SHA256SUMS.json`.
- `tests/sprint-3/oop-63/build_report.py` — dựng `docs/testing/sprint-3/oop-63/REPORT.docx` đơn sắc kèm ảnh nhúng.
- `tests/sprint-3/oop-63/oop-63.postman_collection.json` — bộ request Postman dùng biến placeholder (không chứa bí mật).
- `tests/sprint-3/oop-63/ws-monitor.html` — giao diện giám sát WebSocket và biểu đồ độ trễ cục bộ.

## Cách chạy

```powershell
python tests/sprint-3/oop-63/run_oop63_verification.py `
  --source <duong-dan-checkout-pr58> `
  --sha 13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112 `
  --plan docs/testing/sprint-3/oop-63/ke-hoach.json `
  --evidence qa-evidence `
  --run-id RUN-20270101-01 `
  --tester "Trần Hồng Sơn" `
  --known-failed "TC-POND-06.01,TC-POND-06.07,TC-POND-07.01,TC-POND-07.02,TC-POND-07.04"

python tests/sprint-3/oop-63/build_report.py `
  --template docs/testing/templates/TEST-REPORT-TEMPLATE.docx `
  --run-dir docs/testing/sprint-3/oop-63/RUN-20270101-01 `
  --out docs/testing/sprint-3/oop-63/REPORT.docx
```

Lưu ý: `docs/testing/sprint-3/oop-63/.gitattributes` giữ nguyên byte (`-text`) cho `*.csv` (CRLF) và `*.log` để `SHA256SUMS.json` khớp 100% với blob trên Git.

## CI

Workflow: `.github/workflows/oop63-verification.yml` (`--plan`, `--known-failed`, trả mã thoát khác 0 nếu có lỗi ngoài 5 ca `FAILED` đã ghi nhận hoặc có `ERROR`/`SKIP`/`BLOCKED`/thiếu ca; checkout `aquacare-oosd` bằng `--object-format=sha256`).
