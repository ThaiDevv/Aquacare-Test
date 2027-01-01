# Kiểm thử thủ công OOP-72: Bộ giả lập bo mạch (OOP-36)

Hồ sơ kiểm thử độc lập cho [OOP-36](https://github.com/ngnsusinn/aquacare-oosd/pull/55) (`[S3-13] Nâng cấp bộ giả lập nhận lệnh, trả ACK và gửi bù`) thuộc task QA **OOP-72**, thực hiện thủ công bằng **Postman Desktop (MQTT v5)** kết hợp đối chiếu nhật ký **Mosquitto CLI (TT-18)** và `contracts/asyncapi.yaml` trên bản checkout cô lập `ngnsusinn/aquacare-oosd` nhánh `sprint-3`, commit `13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112`.

- **Đặc tả 5 ca viết thêm (`TC-OOP36-01`..`TC-OOP36-05`)**: [`test-cases.md`](test-cases.md)
- **Bộ payload JSON mẫu dùng cho Postman / TT-18**: [`payloads/`](payloads/)
- **Hồ sơ kết quả & bằng chứng**: [`docs/testing/sprint-3/oop-72/`](../../../docs/testing/sprint-3/oop-72/)

## Chuẩn bị môi trường

1. Checkout nhánh `sprint-3` (commit `13895a7d5c4d7352033a5c64fbcc48175e3d9c9d19f554c54f9a7e10b2af7112`) của `ngnsusinn/aquacare-oosd` vào thư mục tạm cô lập.
2. Cài Python 3.11+ kèm `paho-mqtt>=2.1,<3` (`pip install -r tools/node-simulator/requirements.txt`).
3. Khởi chạy Mosquitto dev có ACL theo MAC tại `127.0.0.1:1883`:
   ```bash
   docker compose -f <oosd-checkout>/deploy/docker-compose.yml up -d mqtt-broker
   ```
4. Mở **Postman Desktop** -> `New` -> `MQTT` -> kết nối `mqtt://127.0.0.1:1883` bằng tài khoản `svc-iot-device` (mật khẩu dev xem trong `deploy/mosquitto/passwd` của repo OOSD), chọn MQTT `v5` và Subscribe 4 topic:
   - `aquacare/nodes/+/telemetry`
   - `aquacare/nodes/+/ack`
   - `aquacare/nodes/+/offline-sync`
   - `aquacare/nodes/+/heartbeat`

*(Lưu ý trên Windows: truyền `--host 127.0.0.1` khi chạy `simulator.py` để tránh độ trễ IPv6 `::1` của tên `localhost` do Docker chỉ mở IPv4 `127.0.0.1:1883`.)*

## Tóm tắt trình tự thực hiện (8 ca / 10 dòng CSV)

| Mã ca | Cách thực hiện (Postman MQTT + TT-18) | Thư mục bằng chứng |
|---|---|---|
| `TC-INFRA-08.01` | Chạy `--count 100 --interval 0.1 --seq-start 100000` trên `A1B2C3D4E5F6`; đối chiếu 100/100 bản tin `MqttTelemetry` và chụp ảnh Postman | `TC-INFRA-08.01/` |
| `TC-INFRA-08.02` | Trong Postman gửi 4 nhóm lệnh (`RELAY` hợp lệ, gửi trùng `commandId`, sai schema + JSON vỡ, lệnh cho MAC khác `C1B2C3D4E5F6`); kiểm ACK (`APPLIED`, `DUPLICATE`, `REJECTED_LOCAL`, 0 ACK) & `.state` | `TC-INFRA-08.02/` |
| `TC-INFRA-08.03` | Chạy `--interval 1 --drop 60 --drop-after 30 --count 95`; kiểm 2 lô `offline-sync` (61 mẫu trong 60s mất mạng) + 34 mẫu `telemetry`, 0 trùng lặp | `TC-INFRA-08.03/` |
| `TC-OOP36-01` | Gửi `SET_MASK` (`adcMask: 13`, tắt `TDS`) từ Postman; kiểm telemetry trước và sau khi dừng/khởi chạy lại bo (`uptimeSec: 0`, `.state` giữ `mask = 13`) | `TC-OOP36-01/` |
| `TC-OOP36-02` | Chạy mất mạng thực 30 phút (`--drop-after 0 --drop 1800 --interval 5 --count 360`) trên `B1B2C3D4E5F6`; kiểm đủ 360/360 bản ghi qua 8 lô `offline-sync`, cũ trước, 0 trùng | `TC-OOP36-02/` |
| `TC-OOP36-03` | Đệm 60 mẫu (`seq 410000..410059`), gửi bù `--batch-size 2` rồi ngắt giữa chừng + kill đột ngột (còn 54 mẫu), chạy lại gửi hết 27 lô còn lại, 0 mất & 0 trùng | `TC-OOP36-03/` |
| `TC-OOP36-04A/B/C` | Lần lượt chạy `--no-ack` (0 ACK, `.state` vẫn cập nhật), `--ack-delay 3` (trễ ~3.05s, telemetry vẫn đều), `--repeat-batch` (mỗi lô gửi 2 lần cùng `batchId`) | `TC-OOP36-04/` |
| `TC-OOP36-05` | Chạy đồng thời Bo A (`PH=6.5`) và Bo B (`PH=8.5`), gửi `SET_MASK` (`adcMask=5`) + `RELAY` chỉ cho Bo A; xác nhận Bo B giữ đủ 4 kênh và 0 ACK | `TC-OOP36-05/` |

## Ghi chú bàn giao Sprint 3

- Toàn bộ kết quả trong báo cáo là **Dữ liệu giả lập AquaCare** (`fwVersion: "sim-0.2.0"`).
- Không sửa mã sản phẩm và không sửa trực tiếp `docs/testing/test-results.csv` chung.
- Ngoài phạm vi đợt này: lệnh cho ăn (`FEEDER`, Sprint 5) và mô phỏng tải 500 node (Sprint 7).
