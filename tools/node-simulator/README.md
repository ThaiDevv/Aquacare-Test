# Bộ giả lập bo mạch (OOP-6)

Gửi telemetry và heartbeat lên Mosquitto đúng hợp đồng [`contracts/asyncapi.yaml`](../../contracts/asyncapi.yaml), thay cho bo mạch thật trong lúc phát triển, thử tải, thử mất mạng và demo.

| Topic | QoS | Payload |
|---|---|---|
| `aquacare/nodes/{mac}/telemetry` | 1 | `MqttTelemetry`: `seq` tăng dần, `recordedAt` (UTC), `readings` đủ `PH`, `TDS`, `TEMP`, `LEVEL` |
| `aquacare/nodes/{mac}/heartbeat` | 0 | `MqttHeartbeat`: `uptimeSec`, `fwVersion`, `rssi` |

## 1. Chạy Mosquitto

```bash
cd deploy
docker compose up -d mqtt-broker
docker compose logs -f mqtt-broker   # xem log, kể cả các publish bị ACL chặn ("Denied PUBLISH")
```

Broker chỉ nghe ở `127.0.0.1:1883` (không mở ra LAN vì không có TLS và tài khoản dưới đây công khai), bắt buộc đăng nhập (`deploy/mosquitto/`):

- `acl`: bo mạch dùng **MAC làm username**, chỉ được publish vào topic có MAC của mình và chỉ nhận `commands` của mình. Chỉ `svc-iot-device` được publish vào `commands`.
- `passwd`: tài khoản **chỉ dùng cho dev**:

| Username | Mật khẩu |
|---|---|
| `A1B2C3D4E5F6` | `sim-dev-pass` |
| `B1B2C3D4E5F6` | `sim-dev-pass` |
| `svc-iot-device` | `iot-dev-pass` |

Thêm một bo mạch giả lập khác (chạy trong thư mục `deploy`):

```bash
docker compose run --rm --no-deps -v ./mosquitto:/work:z mqtt-broker mosquitto_passwd -b /work/passwd <MAC> <mật khẩu>
docker compose restart mqtt-broker
```

Trên Git Bash (Windows), thêm `MSYS_NO_PATHCONV=1` vào đầu lệnh `docker compose run`. Nếu không, Git Bash đổi `/work/passwd` thành đường dẫn Windows. Hậu tố `:z` gắn nhãn SELinux để container đọc/ghi được thư mục trên máy có SELinux; không cần tắt SELinux.

## 2. Chạy giả lập

Cần Python 3.11.

```bash
cd tools/node-simulator
pip install -r requirements.txt
export MQTT_PASSWORD=sim-dev-pass          # PowerShell: $env:MQTT_PASSWORD="sim-dev-pass"
python simulator.py --mac A1B2C3D4E5F6
```

| Tham số | Ý nghĩa |
|---|---|
| `--mac` | MAC bo mạch (bắt buộc), 12 ký tự hex, chấp nhận cả dạng `a1:b2:...` |
| `--interval 5` | Chu kỳ gửi telemetry (giây) |
| `--heartbeat 20` | Chu kỳ heartbeat, 15–30 giây |
| `--ph 5.5`, `--tds`, `--temp`, `--level` | Ép một kênh luôn bằng giá trị đã cho, ví dụ để thử cảnh báo vượt ngưỡng. Không nhận `nan`, `inf` |
| `--drop 60 --drop-after 30` | Sau 30 giây chạy, giả mất mạng 60 giây: ngắt kết nối, ngừng gửi cả telemetry lẫn heartbeat, rồi tự kết nối lại. Bản tin trong lúc mất mạng bị bỏ, không gửi bù (offline-sync làm ở Sprint 4) |
| `--count 100` | Gửi 100 telemetry rồi dừng. Bản tin bị bỏ khi giả mất mạng không tính. Chờ tối đa 10 giây để broker xác nhận (QoS 1, MQTT 5). Bản tin broker từ chối (ví dụ ACL) không tính. Thiếu xác nhận thì thoát mã `2` và ghi số thực tế |
| `--host`, `--port`, `--username`, `--password` | Mặc định `localhost`, `1883`, username là MAC, mật khẩu lấy từ `MQTT_PASSWORD` |
| `--seq-start` | `seq` đầu tiên. Mặc định chạy tiếp `seq` của MAC đó, lưu ở `tools/node-simulator/.state/<MAC>.seq` trước mỗi lần gửi (lần đầu lấy Unix time). Nhờ vậy chạy lại, kể cả sau khi bị dừng đột ngột, cũng không bị `svc-iot-device` coi là bản tin trùng |

Hành vi khi lỗi:

- Sai mật khẩu: broker từ chối, giả lập thoát với mã `1`.
- `--count N` mà broker không xác nhận đủ N bản tin (ví dụ broker không chạy): thoát với mã `2`.
- Broker tắt hoặc mất kết nối: giả lập tự kết nối lại khi broker lên, chờ giữa các lần thử từ 1 đến 30 giây.

Giới hạn của `seq`: chỉ không trùng khi các lần chạy cùng MAC diễn ra tuần tự trên cùng một máy. Hai giả lập cùng MAC chạy song song, chạy từ máy khác, hoặc xóa thư mục `.state` thì có thể trùng. Khi đó tự đặt `--seq-start` lớn hơn các `seq` đã gửi.
