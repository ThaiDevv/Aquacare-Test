# Kiểm chứng `OOP-69`: Triển khai VPS — tên miền, TLS, cổng mở (`OOP-51`)

Hướng dẫn lặp lại thủ công 9 ca kiểm thử của task `OOP-69` (bản sản phẩm `ngnsusinn/aquacare-oosd@935f62a7a1e2`, PR `#51`).

- Hồ sơ kết quả và bằng chứng:
  - Lượt `STAGING` (MT-5 — VPS): [`docs/testing/sprint-3/oop-69/RUN-20270101-01/`](../../../docs/testing/sprint-3/oop-69/RUN-20270101-01/) và [`REPORT.docx`](../../../docs/testing/sprint-3/oop-69/REPORT.docx)
  - Lượt `LOCAL` (MT-2 — máy thử): [`docs/testing/sprint-3/oop-69/RUN-20270101-02/`](../../../docs/testing/sprint-3/oop-69/RUN-20270101-02/) và [`REPORT-LOCAL.docx`](../../../docs/testing/sprint-3/oop-69/REPORT-LOCAL.docx)
- Bộ request Bruno (không chứa token/mật khẩu thật): [`bruno/`](bruno/)

## Điều kiện trước khi chạy

1. Xác nhận VPS (`app.shyne.page`, `api.shyne.page`, `mqtt.shyne.page`) **chưa có người dùng thật**. Không quét dải cổng, không chạy tải, không gây lỗi trên VPS; che địa chỉ IP VPS trong ảnh và log.
2. Checkout đúng commit cần kiểm chứng vào thư mục ngoài repo (`~/.cache/aquacare-test/935f62a7a1e2`).
3. Để mở chặn hoàn toàn 4 ca `BLOCKED` của lượt `STAGING`, cần bổ sung:
   - Mật khẩu MAC thử (`A1B2C3D4E5F6`) trong `MQTT_NODE_ACCOUNTS` trên VPS (`TC-OOP51-02`).
   - Quyền SSH vào VPS thử nghiệm để chạy cài đặt/reboot (`TC-INFRA-10.01`), `ss -tlnp` + `ufw status` (`TC-INFRA-10.02`), `certbot renew --dry-run` + `certbot.timer` (`TC-INFRA-10.03`).

## 1. Lượt `LOCAL` (MT-2)

### `TC-OOP51-04` — Kiểm tra `validate-env.sh`

Tạo 3 file `.env` thử nghiệm từ `deploy/vps/.env.vps.example` trong thư mục tạm (`/tmp/oop69-local/`):
- Mẫu A: xóa `RABBITMQ_DEFAULT_PASS`, đặt `MQTT_PASSWORD=change_me_mqtt_password`.
- Mẫu B: đặt `DB_USER_IDENTITY=postgres`, `FLYWAY_ENABLED=true`.
- Mẫu C: điền đầy đủ biến giả lập hợp lệ (mật khẩu >= 12 ký tự, role `svc_*`, `FLYWAY_ENABLED=false`).

Chạy lần lượt trên máy thử (không chạy trên VPS):

```bash
./deploy/vps/scripts/validate-env.sh --env-file /tmp/oop69-local/env-missing-default.env --skip-file-checks
./deploy/vps/scripts/validate-env.sh --env-file /tmp/oop69-local/env-bad-role.env --skip-file-checks
./deploy/vps/scripts/validate-env.sh --env-file /tmp/oop69-local/env-valid.env --skip-file-checks
```

Kỳ vọng: mẫu A và B thoát mã `1` kèm tên từng biến lỗi; mẫu C thoát mã `0`.

### `TC-NFR-07.02` — Ma trận phiên bản TLS 1.0 / 1.1 / 1.2 / 1.3

Dựng Kong (`127.0.0.1:8443`) và Mosquitto (`127.0.0.1:8883`) cục bộ từ bản OOP-51 trong project Compose riêng (`-p aquacare-qa`), sau đó thử từng phiên bản:

```bash
echo | openssl s_client -connect 127.0.0.1:8443 -tls1 -cipher DEFAULT@SECLEVEL=0
echo | openssl s_client -connect 127.0.0.1:8443 -tls1_1 -cipher DEFAULT@SECLEVEL=0
echo | openssl s_client -connect 127.0.0.1:8443 -tls1_2
echo | openssl s_client -connect 127.0.0.1:8443 -tls1_3
```

Lặp lại 4 lệnh trên với `127.0.0.1:8883`. Kỳ vọng: TLS 1.0 và 1.1 bị máy chủ từ chối (`SSL alert number 70`), TLS 1.2 và 1.3 kết nối thành công. Dọn dẹp bằng `docker compose -p aquacare-qa ... down -v`.

## 2. Lượt `STAGING` (MT-5 — VPS)

### `TC-OOP51-01` & `TC-INFRA-10.01` — Truy cập Web HTTPS, đăng nhập, xem ao

1. Mở `https://app.shyne.page` trong Firefox, mở `Ctrl+I` → tab **Security** kiểm tra `Verified by: Let's Encrypt`, `TLS 1.3`, không có cảnh báo.
2. Mở DevTools → tab **Network** (bật **Disable Cache**), đăng ký/đăng nhập tài khoản thử (`POST https://api.shyne.page/api/v1/auth/login` trả `200`).
3. Tại `/farmer`, nhấn `Ctrl+R` tải lại đường dẫn sâu (kỳ vọng `200`, không `404`). Tạo ao thử gắn MAC `AA:BB:CC:DD:EE:03` để xem giao diện ao và phiên WebSocket `101`, sau đó bấm **Gỡ bo** để dọn dẹp.
4. *(Cần bổ sung)* Mở `https://app.shyne.page` từ mạng 4G di động (`TC-OOP51-01`), và có quyền SSH để tự triển khai từ đầu theo `deploy/vps/README.md` + `sudo reboot` + `docker compose ps` (`TC-INFRA-10.01`).

### `TC-NFR-07.03` — Chuyển hướng HTTP → HTTPS, chứng chỉ và `ws://` vs `wss://`

1. Mở collection [`bruno/`](bruno/) trong Bruno: gửi `TC-NFR-07.03 HTTP app` (`GET http://app.shyne.page/`) và `TC-NFR-07.03 HTTP api` (`GET http://api.shyne.page/`), xem tab **Response Headers** (kỳ vọng `301 Moved Permanently` kèm `location: https://...`).
2. Kiểm tra chứng chỉ bằng `openssl s_client -servername app.shyne.page -connect app.shyne.page:443` (che IP): `Verify return code: 0 (ok)`, SAN gồm `app.shyne.page` và `api.shyne.page`, còn hạn trên 14 ngày.
3. Thử bắt tay WebSocket `ws://` qua cổng 80 bằng `curl -i -N` (kỳ vọng `301`, không nâng cấp được phiên) và đối chiếu tab **Network → WS** trong Firefox cho `wss://api.shyne.page/ws/v1/ponds/<pondId>/live` (`101 Switching Protocols`).

### `TC-OOP51-03` — Chặn CORS và WebSocket từ tên miền lạ

1. Trong Bruno mở collection [`bruno/`](bruno/), gửi lần lượt:
   - `TC-OOP51-03 CORS OPTIONS evil` (`Origin: https://evil.example`)
   - `TC-OOP51-03 CORS GET evil` (`Origin: https://evil.example`)
   - `TC-OOP51-03 CORS GET app` (`Origin: https://app.shyne.page`)
   Xem tab **Response Headers**: không phản chiếu `https://evil.example`, không trả `*`, chỉ trả `access-control-allow-origin: https://app.shyne.page`.
2. Trong terminal gửi yêu cầu nâng cấp WebSocket tới `https://api.shyne.page/ws/v1/ponds/00000000-0000-0000-0000-000000000000/live` kèm `Origin: https://evil.example` (kỳ vọng `HTTP/1.1 403`).

### `TC-OOP51-02` — MQTT TLS cổng `8883` và từ chối CA giả

1. Tạo chứng chỉ CA tự ký giả `/tmp/oop69-local/fake-ca.crt` và chạy:
   ```bash
   python tools/node-simulator/simulator.py --mac A1B2C3D4E5F6 --host mqtt.shyne.page --port 8883 --tls --ca-cert /tmp/oop69-local/fake-ca.crt --password dummy-qa-pass --count 1
   ```
   Kỳ vọng: lỗi `CERTIFICATE_VERIFY_FAILED`, thoát mã `3`.
2. *(Cần bổ sung mật khẩu MAC từ VPS)* Chạy lại không truyền `--ca-cert` với mật khẩu thật của MAC `A1B2C3D4E5F6` để kiểm tra số đo hiển thị trên web.

### `TC-INFRA-10.02` & `TC-INFRA-10.03` — Cổng mở và chứng chỉ tự gia hạn

1. Thử kết nối lẻ 6 cổng nội bộ (`5432`, `5672`, `15672`, `1883`, `8000`, `8081`) và 3 cổng công khai (`80`, `443`, `8883`) bằng `nc -vz -w 3` (che địa chỉ IP). Không quét dải cổng.
2. Kiểm tra ngày hết hạn và SAN của hai chứng chỉ trên cổng `443` (`app.shyne.page`) và `8883` (`mqtt.shyne.page`) bằng `openssl s_client`.
3. *(Cần quyền SSH)* Chạy `ss -tlnp`, `sudo ufw status verbose`, `sudo certbot renew --dry-run` và `systemctl status certbot.timer` trực tiếp trên VPS.
