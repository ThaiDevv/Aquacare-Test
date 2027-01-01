# OOP-66 · Kiểm chứng đồng bộ bù

Các script dùng cho lượt RUN-OOP-66-20270101-01 đã được tách khỏi thư mục cá nhân.
Đường dẫn và mật khẩu lấy từ môi trường. Phần realtime và phần đối chứng cảnh báo
chạy riêng. Bước phát lại lô đầu đã được gộp vào run_batch.py. Tên lô, seq, giờ đo,
thời gian phản hồi và tên tệp có thể thay đổi theo lượt chạy.

## Dựng môi trường cục bộ

Dùng Python 3.11 trở lên, Docker Compose v2 và mã nguồn aquacare-oosd tại
commit d9aa23f. Checkout các script shell với LF. Tạo .env theo .env.example của
repo sản phẩm, dùng DB_HOST=postgres, DB_NAME=postgres và POSTGRES_USER=postgres.
Dùng riêng project Docker oop66, không dùng cơ sở dữ liệu chung. Hai cổng 11666
và 18660 phải trống khi tạo stack. Lệnh bên dưới chạy trong PowerShell tại thư mục
chứa README này. Đặt OOP66_ROOT thành đường dẫn tuyệt đối tới repo sản phẩm trước khi chạy.

~~~powershell
$tests = (Get-Location).Path
$env:OOP66_HOME = Join-Path $env:TEMP 'oop66-lab'
$env:OOP66_OUT = Join-Path $env:OOP66_HOME (New-Guid).Guid
New-Item -ItemType Directory -Force $env:OOP66_OUT | Out-Null
python -m pip install -r requirements.txt
$nodePassword = (New-Guid).Guid
$env:MQTT_NODE_ACCOUNTS = "A1B2C3D4E5F6:$nodePassword"
python prepare_stack.py
docker compose -p oop66 -f "$env:OOP66_HOME/compose.json" --profile local-db up -d --build --wait
$env:MQTT_PASSWORD = $nodePassword
python run_batch.py
~~~

Giữ bí mật compose.json, customer.json và các biến môi trường. Không đưa thư mục
OOP66_HOME lên Git. Nếu dùng lại stack, giữ OOP66_HOME và mật khẩu bo đã cấu hình.
Mỗi lượt dùng OOP66_OUT mới. Dùng Python ở chế độ mặc định để các lệnh assert có hiệu lực.
Các ca cần ao OOP66 A do run_batch.py tạo. Tắt các nguồn gửi khác cho cùng MAC.

## Lệnh và điều kiện đạt

| Ca | Lệnh | Kiểm tra |
|---|---|---|
| TC-DEV-03.02 | python run_batch.py | ACK nhận 100, đủ 400 dòng. API từng kênh trả đúng 100 thời điểm, giá trị và cờ gửi bù. Ảnh Postman là phần kiểm tra thủ công. |
| TC-DEV-03.03 | python run_batch.py | Lặp lô đầu có 0 mới và 100 trùng. Lô tiếp có 50 mới và 50 trùng. Cơ sở dữ liệu lần lượt có 400, 400, 600 dòng. Phát lại giữ 400 dòng trong dải 100 seq đầu. |
| TC-DEV-03.03 · V-43 | python v43.py | Giữ MAC, seq và giá trị, đổi batchId mỗi lần. Hai thời điểm cách 5 giây đều được nhận. Lặp thời điểm thứ hai chỉ nhận ACK trùng. PostgreSQL có 4, 8, 8 dòng theo đúng thời điểm và kênh. |
| TC-DEV-03.05 | python realtime.py | 18 ACK cho 360 mẫu bù, 1.440 dòng. WebSocket có đúng 4 mẫu online, mỗi mẫu dưới 1.000 ms, không có mẫu bù. |
| TC-OOP42-03 | python db-recovery.py --stop-oop66-postgres | Dừng riêng oop66-postgres. Trong 15 giây có PUBACK nhưng không có ACK ứng dụng. Sau khôi phục, tự giao lại hoặc phát lại tạo 1 lô và 12 dòng. Lặp tiếp vẫn 12 dòng. |
| TC-OOP42-04 | python threshold-proof.py | Với hold tạm bằng 0, ba mẫu pH 9 cũ không tạo sự kiện. Mẫu online tạo đúng một ThresholdBreached. Khôi phục hold ban đầu và NORMAL. |
| TC-OOP42-01 | Xem lệnh bên dưới | 360 seq liên tiếp, đúng bốn kênh mỗi seq, đủ 1.440 dòng gửi bù. Ở tốc độ 1×, đối chiếu thêm API với bộ đệm trước khi nhận ACK. |

Chạy lần lượt, không dừng DB trong lúc chạy ca khác. Nếu bị ngắt khi chạy
db-recovery.py, kiểm tra trạng thái và dùng docker start oop66-postgres nếu cần.
Hai ca TC-MON-02.04 và TC-OOP42-02 dùng Postman hoặc PowerShell theo các bước trong CSV.

## TC-OOP42-01

Mỗi lần tạo một thư mục trống. Với đồng hồ thực, chạy history.py song song để
lưu bộ đệm trước khi bộ giả lập kết nối lại. Không phát dữ liệu khác vào ao
trong khoảng đo. Kiểm tra cả mã thoát và kết quả của hai tiến trình.

~~~powershell
$env:OOP66_OUT = Join-Path $env:OOP66_HOME (New-Guid).Guid
New-Item -ItemType Directory $env:OOP66_OUT | Out-Null
$env:CLOCK_FACTOR = '1'
$history = Start-Job -ScriptBlock { param($dir) Set-Location $dir; python history.py; if ($LASTEXITCODE) { throw 'history.py failed' } } -ArgumentList $tests
python outage.py
Receive-Job $history -Wait -AutoRemoveJob
~~~

Bộ giả lập ngắt MQTT trong 1.800 giây, lấy mẫu mỗi 5 giây. Từng kênh PH, TDS,
TEMP và LEVEL phải trả HTTP 200 và 360 điểm đúng thứ tự, thời điểm, giá trị và
isOfflineSynced=true. Đây là kiểm tra API lịch sử trên bộ giả lập, chưa đo WiFi
và Flash của ESP32 hay kiểm tra trực quan biểu đồ.

Để tái hiện riêng lượt tăng tốc ban đầu, chạy các lệnh sau. Đồng hồ 30× không
dùng history.py vì bộ đệm đầy chỉ trong một khoảng rất ngắn trước khi gửi bù.

~~~powershell
$env:OOP66_OUT = Join-Path $env:OOP66_HOME (New-Guid).Guid
$env:CLOCK_FACTOR = '30'
python outage.py
~~~

Kết quả có trong OOP66_OUT. Lượt gốc dùng đường dẫn riêng cho từng script.
Các tệp mqtt-start.txt và backend-start.txt là trích đoạn từ docker logs
oop66-mqtt-broker và docker logs oop66-svc-iot-device. Mốc kết nối MQTT là
giây Unix. CSV quy đổi sang UTC+7, ghi rõ mốc quan sát trong Notes.
