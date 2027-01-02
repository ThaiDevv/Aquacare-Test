# Test case chi tiết: phần dùng chung

Mỗi nhóm yêu cầu có một file. File này giữ cách đọc, môi trường, dữ liệu và thủ tục mà mọi nhóm cùng dùng. Kế hoạch chung và danh sách vấn đề `V-xx` nằm ở [TEST-PLAN.md](../TEST-PLAN.md). Truy vết yêu cầu nằm ở [TRACEABILITY.md](../TRACEABILITY.md).

| Nhóm | Mã `TC-*` | Số ca con | UNIT | INTEGRATION | SYSTEM | ACCEPTANCE | P1 | P2 | P3 | P4 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| [AUTH](AUTH.md) | 2 | 34 | 0 | 30 | 4 | 0 | 23 | 11 | 0 | 0 |
| [POND](POND.md) | 10 | 57 | 1 | 42 | 14 | 0 | 39 | 15 | 3 | 0 |
| [MON](MON.md) | 8 | 63 | 1 | 46 | 16 | 0 | 41 | 21 | 1 | 0 |
| [FEED](FEED.md) | 17 | 151 | 23 | 60 | 63 | 5 | 84 | 63 | 4 | 0 |
| [DEV](DEV.md) | 10 | 68 | 8 | 35 | 25 | 0 | 51 | 15 | 2 | 0 |
| [COM](COM.md) | 3 | 21 | 0 | 14 | 7 | 0 | 12 | 9 | 0 | 0 |
| [OPS](OPS.md) | 6 | 31 | 0 | 11 | 20 | 0 | 23 | 6 | 2 | 0 |
| [ADM](ADM.md) | 2 | 13 | 0 | 4 | 8 | 1 | 10 | 3 | 0 | 0 |
| [MICRO](MICRO.md) | 4 | 19 | 0 | 9 | 10 | 0 | 16 | 3 | 0 | 0 |
| [NFR](NFR.md) | 16 | 56 | 4 | 14 | 35 | 3 | 41 | 13 | 2 | 0 |
| [INFRA](INFRA.md) | 12 | 42 | 2 | 25 | 13 | 2 | 36 | 6 | 0 | 0 |
| **Tổng** | **90** | **555** | **39** | **290** | **215** | **11** | **376** | **165** | **14** | **0** |

Kiểm tra hồ sơ sau mỗi lần sửa: `python3 tests/tools/check_test_cases.py`.

## 1. Cách đọc

- Tiêu đề mỗi ca là `Test_Case_ID · Test_Case_Title`. Tên trường trong bảng và tên bốn mục nội dung trùng tên cột ở [docs/testing/README.md](../README.md), nên chép thẳng được sang CSV.
- Mã có hai số, như `TC-FEED-03.07`, là ca con của `TC-FEED-03` trong SRS. Khi ghi CSV, ghi mã ca gốc vào `Notes`.
- Dữ liệu có nhiều biến thể thì **mỗi biến thể là một dòng CSV**. Thêm hậu tố sau mã, ví dụ `TC-FEED-01.02-B`.
- Cột `Environment` của CSV chỉ nhận từ đứng trước dấu ngoặc: `LOCAL (MT-2)` thì ghi `LOCAL`.
- `AC1`, `AC2` là thứ tự tiêu chí nghiệm thu của yêu cầu trong SRS v1.6. `Quy tắc` nghĩa là ca kiểm một quy định trong phần Đầu vào, Xử lý hoặc Xử lý lỗi, không nằm trong tiêu chí nghiệm thu. `Chỉ tiêu` nghĩa là ca đo con số ở dòng Mục tiêu định lượng của một yêu cầu phi chức năng.
- `Sprint` là sprint dự kiến làm tính năng. Ca chạy sau khi bản mã của sprint đó về repo này.
- `CHƯA XÁC ĐỊNH` nghĩa là tài liệu không có số hoặc có mâu thuẫn. Không được kết luận phần đó cho tới khi vấn đề `V-xx` được chốt.

**Nguồn số liệu.** [SRS:754](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L754) là dòng 754 của SRS v1.6. [openapi:573](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/openapi.yaml#L573) và [asyncapi:541](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/contracts/asyncapi.yaml#L541) là dòng của hợp đồng 0.2.1 và 0.2.0. Các liên kết trỏ tới repo OOSD, nhánh `sprint-2`, commit `ac557ba`. Bản trong repo này ([SRS](../../SRS.md), [openapi](../../../contracts/openapi.yaml), [asyncapi](../../../contracts/asyncapi.yaml)) còn ở mốc cũ (v1.4 và 0.1.0) cho tới lần đồng bộ sau, nên số dòng không khớp.

**Mức sẵn sàng**

| Giá trị | Ý nghĩa |
|---|---|
| Sẵn sàng | Có đủ mã, dữ liệu và môi trường để chạy trong repo này |
| Chờ tính năng | Chưa có mã ở cả hai repo, hoặc task đang làm dở |
| Chờ thiết bị | Cần phần cứng, bể cá hoặc VPS chưa có |
| Chờ chốt yêu cầu | Kết quả mong đợi phụ thuộc một vấn đề `V-xx` |
| Chờ đồng bộ | Mã đã merge ở nhánh `sprint-2` của repo OOSD nhưng chưa về repo này |

Mức này ghi theo tình trạng ngày 26/12/2026. Kiểm lại trước khi chạy.

## 2. Môi trường

| Mã | `Environment` ghi vào CSV | Mô tả |
|---|---|---|
| MT-1 | `LOCAL` | Máy người test hoặc CI. Test gọi thẳng mã, hoặc chạy service trong tiến trình test. CSDL và RabbitMQ dùng Testcontainers. Có đồng hồ giả |
| MT-2 | `LOCAL` | Toàn hệ thống bằng Docker Compose trên máy người test. Bo mạch và camera là bản giả lập |
| MT-3 | `QA` | Bàn thử phần cứng: bo mạch thật, tải giả hoặc máy cho ăn đặt trên khay khô. Không có cá |
| MT-4 | `QA` | Bể cá thật của nhóm |
| MT-5 | `STAGING` | VPS có tên miền, TLS và trạm chuyển tiếp camera. Chỉ chạy lúc không có người dùng |

Ca gây lỗi, tải và dò quét chỉ chạy ở MT-1, MT-2, MT-3. Không chạy trên VPS đang phục vụ người dùng.

## 3. Dữ liệu dùng chung

**Tài khoản giả lập.** Tạo trên môi trường thử. Mật khẩu để trong biến môi trường của máy người test, không ghi vào repo.

| Mã | Vai trò | Ghi chú |
|---|---|---|
| `TK-A` | `CUSTOMER` | Chủ `AO-A`, `AO-C` |
| `TK-B` | `CUSTOMER` | Chủ `AO-B` |
| `TK-ADMIN`, `TK-WH`, `TK-DEL`, `TK-MNT`, `TK-SUP` | `ADMIN`, `WAREHOUSE`, `DELIVERY`, `MAINTENANCE`, `SUPPORT` | Dùng cho ca phân quyền |

**Ao**

| Mã | UUID | MAC trên topic MQTT | Thiết bị |
|---|---|---|---|
| `AO-A` | `11111111-1111-4111-8111-111111111111` | `A1B2C3D4E5F6` | Giả lập ở MT-2, bo mạch thật ở MT-3 và MT-4 |
| `AO-B` | `22222222-2222-4222-8222-222222222222` | `B1B2C3D4E5F6` | Luôn là giả lập, vì chỉ có 1 bo mạch thật |
| `AO-C` | `33333333-3333-4333-8333-333333333333` | Không gắn | Không có thiết bị, không có camera. Chủ là `TK-A` |

**Địa chỉ MAC thử.** Dạng gửi qua API là `XX:XX:XX:XX:XX:XX`, chữ hoa. Dạng trên topic MQTT bỏ dấu hai chấm.

| Mã | Giá trị | Tình trạng |
|---|---|---|
| `MAC-A` | `A1:B2:C3:D4:E5:F6` | Trong danh mục, gắn với `AO-A` |
| `MAC-B` | `B1:B2:C3:D4:E5:F6` | Trong danh mục, gắn với `AO-B` |
| `MAC-1`, `MAC-2`, `MAC-3` | `AA:BB:CC:DD:EE:01`, `...:02`, `...:03` | Trong danh mục, chưa gắn |
| `MAC-LA` | `DE:AD:BE:EF:00:01` | Không có trong danh mục |

Danh mục lấy từ migration `V2__seed_provisioned_mac_projection.sql` của `svc-pond-config` (repo OOSD). Từ Sprint 5, danh mục đến từ chức năng nhập lô thiết bị.

UUID và MAC của `AO-A`, `AO-B` lấy từ [application.yml của svc-iot-device](../../../services/svc-iot-device/src/main/resources/application.yml). Từ khi `svc-pond-config` chạy, tạo ao bằng [TT-21](#tt-21) và dùng UUID hệ thống sinh ra thay cho hai số này. Mã `AO-A`, `AO-B`, `AO-C` vẫn giữ nguyên ý nghĩa.

**Ngưỡng thử.** pH 6,5–8,5. Nhiệt độ 26,0–32,0 °C. TDS 100–400 ppm. Mực nước 60–95. Đây là số của bộ test, không phải mặc định của sản phẩm. Ngưỡng trên pH 8,5 trùng ví dụ ở [SRS:927](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L927).

**Dữ liệu cho ăn.** Hồ sơ `HS-01`, `HS-02`, trạng thái `TS-ALLOW`, video `VD-DOI`, `VD-NO` và bộ ảnh `DS-CAM` mô tả ở [FEED.md](FEED.md#ts-allow), vì chỉ nhóm FEED và một phần nhóm DEV dùng.

**Bộ số đo chuẩn `SD-TOT`:** pH 7,2; TDS 350 ppm; nhiệt độ 28,0 °C; mực nước 80. Cả bốn đều trong ngưỡng thử.

**Thương mại và vận hành**

| Mã | Nội dung |
|---|---|
| `GOI-A` | Gói phần cứng thử, còn 5 bộ trong kho |
| `GOI-B` | Gói phần cứng thử, còn 1 bộ trong kho |
| `SN-01` đến `SN-05` | Năm mã serial thử của `GOI-A`, trạng thái `Trong kho`, mỗi mã đi với một MAC riêng |
| `SN-B1` | Một mã serial của `GOI-B`, trạng thái `Trong kho` |
| `DC-THU` | Địa chỉ giao hàng giả: `Số 1 đường Thử Nghiệm`, số điện thoại `0900000000` |

Nạp bằng dữ liệu mẫu của `svc-commerce-ops` khi có migration. Không dùng tên, địa chỉ, số điện thoại của người thật.

**Công cụ giả lập phải có trước khi chạy** (chưa có đủ, xem [V-26](../TEST-PLAN.md#v-26))

| Mã | Yêu cầu tối thiểu |
|---|---|
| `GL-NODE` | Mở rộng [tools/node-simulator](../../../tools/node-simulator/README.md): nhận `FEEDER`, `SET_SAFETY_PARAMS`, `SET_MASK`, `RELAY`; trả ACK; chọn được chế độ thành công, từ chối, không trả, trả trễ; nhớ 32 `commandId`; ghi nhật ký từng xung có thời gian. Hiện bộ giả lập chỉ gửi telemetry và heartbeat. Phần còn lại là task OOP-36 |
| `GL-CV` | Bộ nhận diện giả: trả `schooling_score` và số viên theo kịch bản, giả được mất luồng, đếm số lần được gọi |
| `GL-MAIL` | Hộp thư bẫy cho Email và Messaging: nhận mọi thư của môi trường thử, xem được giờ nhận và nội dung, không gửi ra ngoài. Người dựng môi trường chọn công cụ |
| `GL-CLOCK` | Đồng hồ giả đặt được giờ và cho chạy nhanh, dùng ở MT-1 |

## 4. Thủ tục dùng chung

Các lệnh dưới đây soạn từ file trong repo và **chưa được chạy thử**, vì lần này không chạy test. Người chạy đầu tiên cần sửa nếu lệnh lệch. Chạy ở thư mục gốc repo, shell `bash`, cần `docker`, `curl`, `jq`.

```bash
cp .env.example .env                 # chỉ lần đầu, sau đó điền mật khẩu thử và khóa JWT
set -a; . ./.env; set +a
docker compose --profile local-db up -d --build
docker compose ps                    # chờ mọi service ở trạng thái healthy
API=https://localhost:8443/api/v1
WS=ws://127.0.0.1:8000/ws/v1
AO_A=11111111-1111-4111-8111-111111111111
```

<a id="tt-01"></a>

**TT-01. Đăng nhập, lấy JWT.** Đặt trước `TK_A_EMAIL` và `TK_A_PASS` trong phiên shell.

```bash
JWT_A=$(jq -n --arg e "$TK_A_EMAIL" --arg p "$TK_A_PASS" '{email:$e,password:$p}' \
  | curl -sk "$API/auth/login" -H 'Content-Type: application/json' -d @- | jq -r .accessToken)
```

<a id="tt-02"></a>

**TT-02. Lấy token `step_up`.** Hạn 2 phút, lấy ngay trước khi dùng.

```bash
STEPUP=$(jq -n --arg p "$TK_A_PASS" '{password:$p,purpose:"EMERGENCY_FEED"}' \
  | curl -sk "$API/auth/step-up" -H "Authorization: Bearer $JWT_A" \
      -H 'Content-Type: application/json' -d @- | jq -r .stepUpToken)
```

<a id="tt-03"></a>

**TT-03. Ép số đo.** Chạy ở một cửa sổ riêng, để chạy suốt ca. Đổi `--ph`, `--temp` theo dữ liệu của ca. Muốn dữ liệu cũ đi thì dừng lệnh này.

```bash
docker run --rm -it --network aquacare-net --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -e MQTT_PASSWORD -e MQTT_USERNAME -v "$PWD/tools/node-simulator:/app:z" -w /app python:3.11-slim \
  sh -c 'pip install -q -r requirements.txt && python simulator.py --mac A1B2C3D4E5F6 \
    --host mqtt-broker --port 1883 --username "$MQTT_USERNAME" --ph 7.2 --temp 28'
```

<a id="tt-04"></a>

**TT-04. Dựng `TS-ALLOW`.** Ý nghĩa từng biến ở [FEED.md](FEED.md#ts-allow).

1. Lưu `HS-02` cho ao bằng `PUT /ponds/{pondId}/feeding/profile`.
2. Đặt ngưỡng thử cho kênh `PH`, `TEMP` bằng `PATCH /ponds/{pondId}/sensors/{channel}`.
3. Chạy [TT-03](#tt-03) với pH 7,2 và nhiệt độ 28.
4. Đặt bơm tắt ([TT-05](#tt-05)), chờ 121 giây.
5. Đặt lượng đã dùng về 0 và xóa phiên cũ ([TT-06](#tt-06)).

<a id="tt-05"></a>

**TT-05. Đặt trạng thái bơm.** Gửi `POST /ponds/{pondId}/relays/PUMP` với `{"on": true}` hoặc `{"on": false}`, kèm `Idempotency-Key`. Lấy thời điểm ACK trong nhật ký `GL-NODE` làm mốc. Cách cloud biết trạng thái bơm chưa chốt (V-04).

<a id="tt-06"></a>

**TT-06. Đặt lượng đã dùng, bỏ thời gian nghỉ.** Chỉ dùng ở MT-1, MT-2. Tên bảng theo SRS B.2, đối chiếu lại khi có migration thật. Ca cần lượng khác 0 thì thay số 0 bằng số trong **Test_Data**. Lệnh `DELETE` xóa phiên của ao thử, nên phải lưu bằng chứng trước khi chạy.

```bash
docker exec -i aquacare-postgres psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" <<SQL
UPDATE feeding_vision_schema.feeding_profiles SET consumed_today_grams = 0 WHERE logical_pond_id = '$AO_A';
DELETE FROM feeding_vision_schema.feeding_sessions WHERE profile_id IN
  (SELECT id FROM feeding_vision_schema.feeding_profiles WHERE logical_pond_id = '$AO_A');
SQL
docker compose restart svc-feeding-vision   # chỉ cần khi service giữ bản sao trong bộ nhớ
```

<a id="tt-07"></a>

**TT-07. Gửi lệnh xả tay.**

```bash
curl -sk -w '\n%{http_code}\n' "$API/ponds/$AO_A/feeding/manual-pulses" \
  -H "Authorization: Bearer $JWT_A" -H "Idempotency-Key: $(uuidgen)" \
  -H 'Content-Type: application/json' -d '{"pulses":1}'
```

Lệnh khẩn cấp dùng `/feeding/emergency`, thêm `-H "X-Step-Up-Token: $STEPUP"` và thân như `{"pulses":3,"reason":"MEDICATION"}`.

<a id="tt-08"></a>

**TT-08. Theo dõi lệnh MQTT, đếm xung và xem sự kiện nội bộ.** Mở trước khi gửi lệnh.

```bash
docker exec aquacare-mqtt-broker mosquitto_sub -h localhost -p 1883 \
  -u "$MQTT_USERNAME" -P "$MQTT_PASSWORD" -F '%I %t %p' \
  -t 'aquacare/nodes/+/commands' -t 'aquacare/nodes/+/ack'
```

- Số xung **yêu cầu** = tổng `count` của các lệnh `FEEDER` khác `commandId`.
- Số xung **thật** = số lần rơ-le cho ăn đóng trong nhật ký `GL-NODE`, hoặc số lần `PA8` đổi mức ở MT-3.
- "0 xung" nghĩa là cả hai số đều bằng 0 trong thời gian theo dõi ghi ở ca.

Xem sự kiện nội bộ:

```bash
RMQ="docker exec aquacare-event-bus rabbitmqadmin -u $RABBITMQ_DEFAULT_USER -p $RABBITMQ_DEFAULT_PASS"
$RMQ declare queue name=qa.feed durable=false
$RMQ declare binding source=aquacare.events destination=qa.feed routing_key='#'
$RMQ get queue=qa.feed count=50
```

<a id="tt-09"></a>

**TT-09. Đọc CSDL.**

```bash
docker exec -i aquacare-postgres psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" <<SQL
SELECT * FROM feeding_vision_schema.feeding_profiles WHERE logical_pond_id = '$AO_A';
SELECT s.* FROM feeding_vision_schema.feeding_sessions s
  JOIN feeding_vision_schema.feeding_profiles p ON p.id = s.profile_id
  WHERE p.logical_pond_id = '$AO_A' ORDER BY s.started_at DESC LIMIT 5;
SELECT * FROM iot_device_schema.feeder_commands ORDER BY requested_at DESC LIMIT 5;
SELECT * FROM identity_schema.audit_logs ORDER BY logged_at DESC LIMIT 5;
SQL
```

<a id="tt-10"></a>

**TT-10. Camera giả.** Phát file video vào Media Gateway, là MediaMTX theo câu chốt V-23. Repo chưa có thành phần này. Khi có thì đặt `RTSP_AO_A` bằng địa chỉ RTSP của MediaMTX cho `AO-A`.

```bash
ffmpeg -re -stream_loop -1 -i VD-DOI.mp4 -c copy -f rtsp "$RTSP_AO_A"
```

<a id="tt-11"></a>

**TT-11. Dọn dẹp chuẩn của nhóm FEED.** Chỉ dùng ở MT-1, MT-2. Nhóm khác dùng TT-26. Ca chạy trên phần cứng dùng TT-13.

1. Dừng [TT-03](#tt-03), [TT-08](#tt-08), [TT-10](#tt-10).
2. Lưu lại `HS-01`, đặt ngưỡng thử, bật đủ kênh `TEMP`, `PH`. Hồ sơ an toàn phải về `FULL`.
3. Chạy [TT-06](#tt-06) để về 0 g và bỏ thời gian nghỉ.
4. Xóa hàng đợi thử: `$RMQ delete queue name=qa.feed`.
5. Đọc lại hồ sơ bằng `GET .../feeding/profile`: `safetyProfile` = `FULL`, `usedTodayGrams` = 0, đủ 2 khung giờ của `HS-01`.
6. Khi dữ liệu hỏng nặng: `docker compose --profile local-db down -v` rồi dựng lại. Lệnh này xóa toàn bộ dữ liệu của máy thử, không chạy trên VPS.

<a id="tt-12"></a>

**TT-12. Dừng khẩn cấp phần cứng.**

> **Đọc trước mọi ca MT-3, MT-4.**
>
> - Cách dừng nhanh nhất: **rút adapter 2 (nhãn TẢI, jack `J11`)**. Máy cho ăn, bơm và sục khí mất điện ngay, mạch điều khiển vẫn sống để giữ nhật ký. Không chờ web hay lệnh MQTT.
> - Phải có hai người. Một người đứng cạnh adapter 2 trong suốt ca.
> - Adapter, ổ cắm và bo mạch đặt cao hơn mặt nước, xa bể. Lau khô tay. Dây có vòng nhỏ giọt.
> - Không cắm USB vào bo khi adapter 1 đang cắm. Không nối `GND` với `GND2`.
> - Chỉ dùng module rơ-le kích mức thấp. Module kích mức cao sẽ luôn đóng.
> - Rơ-le có thể bị kẹt đóng và phần cứng không báo được ([V-24](../TEST-PLAN.md#v-24)). Nếu máy vẫn chạy sau khi hết xung, rút adapter 2 ngay. Ghi lỗi mức S1 và báo cả nhóm.
> - Thứ tự bắt buộc: giả lập (MT-2) → tải giả (MT-3) → máy cho ăn trên khay khô (MT-3) → bể thật (MT-4). Chưa kết luận bước trước thì không sang bước sau.
> - Cá có dấu hiệu bất thường hoặc nước đục: dừng ca, hút cám thừa, báo người chăm cá.
>
> Rút adapter 2 cũng tắt sục khí. Có cá trong bể thì phải có máy sục khí dự phòng chạy nguồn riêng.

<a id="tt-13"></a>

**TT-13. Dọn dẹp sau ca phần cứng.** Dùng cho MT-3, MT-4 thay cho TT-11. Không gửi lệnh xả nào khi dọn.

1. Rút adapter 2 trước, rồi mới đổi cấu hình.
2. Tắt chu trình thích ứng, xóa hết `feederTimers` và khung giờ thử của ca. Không lưu `HS-01`, vì khung giờ của nó sẽ cho bể thật ăn vào hôm sau.
3. Lưu lại đúng hồ sơ cho ăn đã chụp trước ca, bật đủ kênh `TEMP`, `PH`. Đọc lại bằng `GET .../feeding/profile`, so từng trường với bản đã chụp.
4. Ở MT-4: hút cám thừa trong vòng 30 phút, kiểm tra cá, ghi lượng đã xả vào biên bản để người chăm cá trừ vào bữa sau.
5. Chỉ cắm lại adapter 2 khi người chăm cá đồng ý và lịch cho ăn đã đúng.

Trước mọi ca MT-3, MT-4: chụp hồ sơ hiện tại bằng `GET .../feeding/profile`, lưu thành file để dùng ở bước 3.

<a id="tt-14"></a>

**TT-14. Kích hoạt chu trình thích ứng.** Chu trình tự chạy khi tới khung giờ (`SRS:1961`). Hợp đồng không có endpoint để chạy ngay (V-06).

- MT-1: đặt `GL-CLOCK` tới đúng giờ bắt đầu khung.
- MT-2, MT-3, MT-4: lưu hồ sơ có một khung bắt đầu sau 3 phút, dài 30 phút, không qua 24:00. Chờ tới giờ.
- Ở MT-4, thời gian nghỉ phải từ 30 phút trở lên. Nếu ngắn hơn, chu trình có thể lặp lại trong cùng khung và xả thêm cám.
- Ao phải có vùng ăn, đã chạy thử nhận diện đạt và đã bật chế độ thích ứng ([SRS:747](https://github.com/ngnsusinn/aquacare-oosd/blob/ac557ba/docs/SRS.md?plain=1#L747)).

<a id="tt-15"></a>

**TT-15. Tạo tài khoản thử.** Khách hàng tự đăng ký. Tài khoản nhân viên tạo bằng dữ liệu mẫu của `svc-identity`: đặt `SEED_USERS_ENABLED=true` và `SEED_USER_PASSWORD` trong `.env` rồi khởi động lại service. Chưa có API tạo tài khoản nhân viên (V-31).

```bash
jq -n --arg e "$TK_A_EMAIL" --arg p "$TK_A_PASS" '{email:$e,password:$p,fullName:"Nguoi nuoi A"}' \
  | curl -sk -w '\n%{http_code}\n' "$API/auth/register" -H 'Content-Type: application/json' -d @-
```

<a id="tt-16"></a>

**TT-16. Mở WebSocket và xem bản tin trực tiếp.** Cần Node.js. Trong 10 giây sau khi thấy `Connected`, dán bản tin xác thực.

```bash
npx wscat --origin http://localhost:5173 -c "$WS/ponds/$AO_A/live"
{"type":"auth","token":"<giá trị của $JWT_A>"}
```

Bản tin số đo có dạng `{"type":"telemetry","pondId":…,"deviceMac":…,"seq":…,"recordedAt":…,"readings":{…}}`. Xóa phần token trước khi lưu nhật ký.

<a id="tt-17"></a>

**TT-17. Phát sự kiện nội bộ bằng tay.** Dùng khi cần thử consumer mà không có service phát. Thân sự kiện phải đủ `eventId`, `eventType`, `occurredAt`, `correlationId` theo asyncapi.

```bash
docker exec -i aquacare-event-bus rabbitmqadmin -u "$RABBITMQ_DEFAULT_USER" -p "$RABBITMQ_DEFAULT_PASS" \
  publish exchange=aquacare.events routing_key="<khóa định tuyến>" properties='{"content_type":"application/json"}' \
  < su-kien.json
```

<a id="tt-18"></a>

**TT-18. Publish thẳng vào MQTT.** Bỏ qua toàn bộ service, dùng để thử khóa an toàn ở bo và quyền của broker.

```bash
docker exec -i aquacare-mqtt-broker mosquitto_pub -h localhost -p 1883 \
  -u "$MQTT_USERNAME" -P "$MQTT_PASSWORD" -q 1 -t aquacare/nodes/A1B2C3D4E5F6/commands -s < lenh.json
```

<a id="tt-19"></a>

**TT-19. Gây sự cố và khôi phục.** Chỉ dùng ở MT-1, MT-2.

```bash
docker compose stop svc-ai-rag                                    # dừng một service
docker compose start svc-ai-rag                                   # khôi phục
docker network disconnect aquacare-net aquacare-event-bus         # cắt mạng, tiến trình vẫn chạy
docker network connect --alias event-bus aquacare-net aquacare-event-bus
curl -s http://127.0.0.1:8083/health/ready                        # kiểm tra đã khỏe lại
```

<a id="tt-20"></a>

**TT-20. Tạo JWT hỏng.** Dùng cặp khóa thử của môi trường, không dùng khóa của VPS.

- Sai chữ ký: lấy `JWT_A`, đổi ký tự đầu tiên của phần thứ ba (sau dấu chấm thứ hai) sang ký tự khác.
- Hết hạn: lấy một JWT, chờ quá 15 phút 30 giây rồi gọi. Ở MT-1 ký bằng khóa thử với `exp` ở quá khứ.
- Sai thuật toán: tự tạo token `alg=none`, phần chữ ký để rỗng.

<a id="tt-21"></a>

**TT-21. Tạo ao và gắn bo mạch.**

```bash
jq -n '{pondName:"Ao A",pondType:"RAS",deviceMac:"A1:B2:C3:D4:E5:F6"}' \
  | curl -sk "$API/ponds" -H "Authorization: Bearer $JWT_A" -H 'Content-Type: application/json' -d @- | tee ao-a.json
AO_A=$(jq -r .id ao-a.json)
```

Gỡ bo: `curl -sk -X DELETE "$API/ponds/$AO_A/mac" -H "Authorization: Bearer $JWT_A"`.

<a id="tt-22"></a>

**TT-22. Mở web.** Trong `web/`: `npm ci`, đặt `VITE_KONG_BASE_URL=http://localhost:8000` trong `.env.local`, rồi `npm run dev`. Mở `http://localhost:5173`. Mở DevTools, thẻ Network, tích *Preserve log*. Máy tính dùng cửa sổ 1280×800. Điện thoại dùng chế độ thiết bị 390×844.

<a id="tt-23"></a>

**TT-23. Đo thời gian và tính P95.**

1. Đồng bộ giờ các máy: `chronyc tracking`, độ lệch phải dưới 50 ms. Nếu cả hai mốc cùng nằm trên một máy thì bỏ qua bước này.
2. Ghi mốc đầu và mốc cuối của từng mẫu vào CSV, đơn vị mili giây.
3. Sắp tăng dần. P95 của `n` mẫu là giá trị ở vị trí `ceil(0.95 × n)`. Với 50 mẫu là vị trí 48, với 100 mẫu là vị trí 95.
4. Không bỏ mẫu nào. Mẫu không có phản hồi ghi là thất bại.

<a id="tt-24"></a>

**TT-24. Ngắt WiFi của bo mạch thật.** Dùng điểm phát riêng cho bo. Tắt điểm phát để ngắt, bật lại để nối. Không rút nguồn bo, không rút dây mạng của VPS. Ghi giờ tắt và giờ bật.

<a id="tt-25"></a>

**TT-25. Kiểm tra thông báo.** Web: mở trung tâm cảnh báo trên trang và gọi `GET /alerts`. Email và Messaging: xem trong `GL-MAIL`. Địa chỉ nhận là địa chỉ thử, không dùng hộp thư thật của người trong nhóm. Dịch vụ Messaging là gì chưa chốt (V-42).

<a id="tt-26"></a>

**TT-26. Dọn dẹp chuẩn.** Dùng cho mọi nhóm trừ FEED, chỉ ở MT-1, MT-2.

1. Lưu bằng chứng trước khi xóa.
2. Dừng bộ giả lập, `wscat`, cửa sổ theo dõi MQTT. Xóa hàng đợi thử: `$RMQ delete queue name=qa.feed`.
3. Bật lại service, mạng đã ngắt ở [TT-19](#tt-19). Chờ `docker compose ps` báo `healthy` đủ.
4. Đưa cấu hình ao về mặc định của ca: bật đủ 4 kênh, hiện đủ thẻ, đặt lại ngưỡng thử.
5. Xóa ao, tài khoản, đơn hàng, phiếu do ca tạo ra. Không xóa bảng `audit_logs`, vì bảng này chỉ cho ghi thêm.
6. Khi dữ liệu hỏng nặng: `docker compose --profile local-db down -v` rồi dựng lại. Lệnh này xóa toàn bộ dữ liệu của máy thử, không chạy trên VPS.

<a id="tt-27"></a>

**TT-27. Chuẩn bị gói firmware thử.** Biên dịch hai bản khác số phiên bản. Tính mã băm: `sha256sum goi.bin`. Gói hỏng: chép `goi.bin`, đổi 1 byte bằng `printf '\x00' | dd of=goi-hong.bin bs=1 seek=4096 conv=notrunc`, nhưng vẫn khai báo mã băm của gói gốc. Đặt tên có chữ `HONG` để không ai phát hành nhầm.

<a id="tt-28"></a>

**TT-28. Dò quét và tải.** Chỉ chạy ở MT-1, MT-2, vào container của chính nhóm. Trước khi chạy, đọc lại địa chỉ đích: phải là `localhost`, `127.0.0.1`, hoặc địa chỉ LAN của chính máy thử. Không trỏ vào tên miền của VPS.
