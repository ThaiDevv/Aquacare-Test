# Kiểm chứng OOP-6 / OOP-16: Bộ giả lập bo mạch và Mosquitto ACL

Bộ kiểm thử độc lập cho [OOP-6](https://tranvanthai20062-1779090911683.atlassian.net/browse/OOP-6) (PR `ngnsusinn/aquacare-oosd#8`, commit `24c3c85f2a94a2dadda234cf0f8cc1ab16273abb763f088ddeb2077112c47002`), đối chiếu hợp đồng `contracts/asyncapi.yaml` (`MqttTelemetry`, `MqttHeartbeat`, quy tắc ACL) cùng các yêu cầu SRS `COM-001`, `COM-002`, `CON-MICRO-003`, `NFR-SEC-001` (`TC-NFR-05`) và `NFR-MAINT-002` (`TC-NFR-15`). Không chỉnh sửa mã sản phẩm trong repo test.

## Phạm vi kiểm thử (17 ca / biến thể)

- `TC-OOP6-01`: Khởi chạy `deploy/docker-compose.yml` (`eclipse-mosquitto:2.0.20`), mount `:ro,z` (hỗ trợ SELinux Enforcing), bind chỉ `127.0.0.1:1883`, `allow_anonymous false`, quyền `0700` `mosquitto:mosquitto` cho `acl`/`passwd`, thêm tài khoản mới bằng `mosquitto_passwd -b /work/passwd` với `-v ./mosquitto:/work:z`, restart và đăng nhập thành công.
- `TC-OOP6-02A`, `TC-OOP6-02B`: Từ chối anonymous và sai mật khẩu / username lạ (MQTT 5 CONNACK `134`/`135`, simulator dừng hẳn và thoát mã `1`).
- `TC-OOP6-03A`, `TC-OOP6-03B`, `TC-OOP6-03C`: Kiểm soát ACL theo MAC (chặn publish chéo MAC với `Denied PUBLISH` + PUBACK `Not authorized` + exit `2`, chặn bo mạch publish `commands` hoặc subscribe MAC khác; xác nhận `svc-iot-device` subscribe 4 kênh wildcard và chỉ node đích nhận lệnh `commands`).
- `TC-OOP6-04A`, `TC-OOP6-04B`: Kiểm thử hợp đồng `MqttTelemetry` (QoS 1, 100/100 mẫu) và `MqttHeartbeat` (QoS 0, giãn cách ~15s ±1s) đối chiếu trực tiếp schema `contracts/asyncapi.yaml`.
- `TC-OOP6-05A`, `TC-OOP6-05B`, `TC-OOP6-05C`: Ép giá trị cảm biến (`--ph`, kết hợp 4 kênh), chuẩn hóa/từ chối MAC, kiểm tra đầu vào CLI biên/âm (`--heartbeat`, `--interval`, `--drop`, thiếu mật khẩu, `nan`/`inf`/`-inf`) và `encode(allow_nan=False)`.
- `TC-OOP6-06A`, `TC-OOP6-06B`, `TC-OOP6-06C`: Giả mất mạng `--drop`, dừng container `mqtt-broker` 6 giây rồi bật lại để tự kết nối lại, và cổng không có broker hết `ACK_TIMEOUT` (10s) thoát mã `2`.
- `TC-OOP6-07A`, `TC-OOP6-07B`, `TC-OOP6-07C`: Duy trì `seq` liên phiên qua `.state/<MAC>.seq`, an toàn khi dừng đột ngột bằng `SIGTERM` (ghi nguyên tử `os.replace`, không phát lại `seq` cũ), và `--seq-start 1000`.

Ngoài phạm vi đợt này (không đánh `FAILED` cho OOP-6): TLS cổng 8883 và gộp ACL vào `infra/mosquitto/` (`OOP-1`), gửi bù ngoại tuyến `offline-sync` (Sprint 4, `FR-DEV-002`), thử tải 500 node (`NFR-PERF-003` / `TC-NFR-03`) và tích hợp thực tế với `svc-iot-device` (`OOP-7`).

## Yêu cầu và cách chạy

Cần Python 3.11+ (`paho-mqtt>=2.1,<3`, `pyyaml`) và Docker Compose (hoặc Podman + `podman-compose` trên Linux bật SELinux). Cổng `127.0.0.1:1883` cần trống trước khi chạy. Script tự sao chép `deploy/` và `tools/node-simulator/` sang thư mục tạm để không làm bẩn mã nguồn gốc.

Chạy qua `unittest`:

```bash
AQUACARE_SRC=/path/to/aquacare-oosd python -m unittest discover -s tests/sprint-1/oop-16 -v
```

Chạy và xuất đầy đủ bằng chứng + CSV:

```bash
python tests/sprint-1/oop-16/run_oop06_verification.py \
  --source /path/to/aquacare-oosd \
  --sha 24c3c85f2a94a2dadda234cf0f8cc1ab16273abb763f088ddeb2077112c47002 \
  --evidence docs/testing/sprint-1/oop-16/RUN-20261217-01 \
  --run-id RUN-20261217-01 \
  --tester "Nguyễn Sun Sin" \
  --environment LOCAL
```

## Hồ sơ bằng chứng & CI

- Hồ sơ đợt chạy lưu tại `docs/testing/sprint-1/oop-16/RUN-<YYYYMMDD>-01/`: `test-results.csv`, `unittest.log`, `mosquitto-broker.log`, `results.json`, `summary.json`, `environment.json`, `provenance.json`, `SHA256SUMS.json`.
- Báo cáo kiểm thử chính: `docs/testing/sprint-1/oop-16/REPORT.docx`.
- CI GitHub Actions: `.github/workflows/oop06-verification.yml` (chạy trên `ubuntu-latest` với Docker Compose).
