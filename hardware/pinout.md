# AquaCare · Bảng chân STM32 và ESP32 (OOP-10)

Bảng chân cho bo STM32F411CEU6 Black Pill và ESP32-S3 DevKit N16R8, dùng để vẽ sơ đồ nguyên lý. Cập nhật ngày 21/12/2026 theo sơ đồ bản 0.4.

**Trạng thái:** thứ tự chân đã khớp chữ in trên hai bo thật, đối chiếu bằng ảnh ngày 21/12/2026. Chưa đo điện. Xem [mục 6](#6-cần-xác-nhận-khi-nhận-hàng).

Mã `J20` đến `J23` là hai hàng chân của mỗi bo trên sơ đồ KiCad. Tên dây phải giống hệt nhãn trong sơ đồ.

Chiều đặt bo trên sơ đồ, nhìn từ **mặt trên**:

| Bo | Chiều đặt | Hàng bên trái | Hàng bên phải |
|---|---|---|---|
| STM32 Black Pill | Cổng USB-C hướng lên | J21, từ `B12` xuống `3V3` | J20, từ `5V` xuống `VB` |
| ESP32-S3 DevKit | Ăng-ten hướng lên, cổng USB hướng xuống | J22, từ `3V3` xuống `G` | J23, từ `G` xuống `G` |

Chân 1 của cả bốn hàng nằm trên cùng. Khi hàn đế ở mặt dưới bo đục lỗ, trái và phải bị đảo, nên phải đánh dấu `B12` và `5V` ở mặt trên trước. Hàn lộn J20 với J21 sẽ đưa 5 V vào PB12. Cắm xoay ngược bo sẽ đưa 5 V vào chân 3V3.

## 1. STM32F411CEU6 Black Pill

| Chân | Vị trí | Tên dây | Chức năng | Ngoại vi | Hướng | Điện áp tại chân |
|---|---|---|---|---|---|---|
| PA1 | J20.14 | `PH_ADC` | Đọc pH | ADC1_IN1 | Vào | 0–3,0 V sau chia áp, khi module ra 0–5,0 V |
| PA2 | J20.13 | `TDS_ADC` | Đọc TDS | ADC1_IN2 | Vào | 0–1,38 V sau chia áp, khi module ra 0–2,3 V |
| PA3 | J20.12 | `TEMP_ADC` | Đọc nhiệt độ NTC | ADC1_IN3 | Vào | 0,66–2,54 V ở 60–0 °C |
| PB6 | J21.14 | `ECHO` | Đo độ dài xung mực nước | TIM4_CH1, input capture | Vào | 3,0 V sau chia áp, khi cảm biến ra 5,0 V |
| PB7 | J21.15 | `TRIG` | Phát xung đo mực nước | GPIO | Ra | 3,3 V |
| PA8 | J21.5 | `FEEDER_RLY` | Rơ-le máy cho ăn, timer tự ngắt xung | TIM1_CH1 | Ra | 3,3 V qua 220 Ω vào opto |
| PB12 | J21.1 | `PUMP_RLY` | Rơ-le bơm | GPIO | Ra | 3,3 V qua 220 Ω vào opto |
| PB13 | J21.2 | `AIR_RLY` | Rơ-le sục khí | GPIO | Ra | 3,3 V qua 220 Ω vào opto |
| PA9 | J21.6 | `UART_STM_TX` | Gửi dữ liệu sang ESP32 | USART1_TX | Ra | 3,3 V, qua R16 1 kΩ sang ESP32 |
| PA10 | J21.7 | `UART_STM_RX` | Nhận dữ liệu từ ESP32 | USART1_RX | Vào | 3,3 V, từ ESP32 qua R17 1 kΩ |

pH, TDS và ECHO đều qua chia áp 10 kΩ/15 kΩ loại 1%, nên điện áp tại chân bằng 0,6 lần ngõ ra module. Với nguồn 5,25 V và sai số điện trở xấu nhất, điện áp là 3,18 V, vẫn dưới 3,3 V. Firmware nhân lại với 25/15.

Mẫu thử thay 15 kΩ bằng 10 kΩ nối tiếp 5,1 kΩ, tổng 15,1 kΩ. Firmware của mẫu thử nhân với 25,1/15,1. Điện áp cao nhất tại chân vẫn là 3,18 V.

Bù nhiệt độ cho TDS lấy số đo NTC ở PA3, vì module TDS không có cảm biến nhiệt riêng.

`ECHO` dùng TIM4 và `FEEDER_RLY` dùng TIM1, nên hai chức năng không tranh nhau timer.

Mức cao là bật rơ-le. Khi STM32 khởi động hoặc mất nguồn, ba chân này thả nổi và opto ngắt. R13–R15 (10 kΩ) khi đó kéo chân IN của module rơ-le lên `+5V_TAI`, nên module kích mức thấp sẽ tắt. Module kích mức cao thì ngược lại, **rơ-le sẽ luôn bật**, nên không được dùng. Phải thử điều này trước khi nối tải.

## 2. ESP32-S3 DevKit N16R8

| Chân | Vị trí | Tên dây | Chức năng | Hướng | Nối với |
|---|---|---|---|---|---|
| GPIO18 | J22.11 | `UART_ESP_RX` | RX của ESP32 | Vào | PA9 của STM32 (`UART_STM_TX`) qua R16 |
| GPIO17 | J22.10 | `UART_ESP_TX` | TX của ESP32 | Ra | PA10 của STM32 (`UART_STM_RX`) qua R17 |

Tên dây UART đặt theo chân của từng bo. Hai bo cùng dùng mức 3,3 V và phải chung `GND`. R16, R17 (1 kΩ) giới hạn dòng đi từ bo đang có điện sang bo chưa có điện còn khoảng 3 mA. Hai điện trở này giảm chứ không chặn hẳn dòng đó.

## 3. Nguồn

| Tên dây | Nối tới | Ghi chú |
|---|---|---|
| `BP_5V` | J20.1, J21.18 | Từ adapter 1 qua diode D1 (1N5822). Tụ C6 100 µF và C7 100 nF đặt sát chân 5V của STM32 |
| `ESP_5V` | J22.21 | Từ adapter 1 qua diode D2 (1N5822). Tụ C8 470 µF và C9 100 nF đặt sát chân 5V của ESP32, để đỡ xung dòng Wi-Fi |
| `+3V3` | J20.3, J21.20 | Do Black Pill cấp, chỉ dùng cho mạch NTC |
| `GND` | J20.2, J21.19, J22.22, J23.1, J23.21, J23.22 | Mass của hai bo và cảm biến |

- **Rút adapter 1 trước khi cắm USB vào bo.** Theo tài liệu của bo V2.0, chân 5V nối thẳng với cổng USB và không có mạch bảo vệ. Bo của nhóm là V3.0, có thể đã có diode chặn nhưng chưa đo, nên vẫn giữ quy tắc này. 1N5822 chỉ chặn chiều từ USB về adapter, không chặn điện từ adapter chạy ra USB.
- Cách an toàn nhất để nạp chương trình: rút adapter 1, tháo bo khỏi đế rồi mới cắm USB. Cách này cũng tránh đưa tín hiệu UART vào bo kia khi nó chưa có nguồn, và tránh để tụ C6 hoặc C8 nằm trên đường 5 V của cổng USB.
- D2 làm `ESP_5V` thấp hơn adapter khoảng 0,3–0,5 V. Bo ESP32 của nhóm dùng AMS1117-3.3, cần đầu vào cao hơn đầu ra tới 1,3 V, tức khoảng 4,6 V, nên có thể sụt áp khi phát Wi-Fi. Bo này có thể đã có thêm một diode ở chân `5Vin`. **Chưa hàn D2** cho tới khi kiểm tra theo [mục 5.1 của biên bản](review.md#51-đối-chiếu-hai-bo-ngày-21122026).
- Chân 3V3 của ESP32 (J22.1, J22.2) để trống. Không nối với `+3V3` của STM32.
- `GND2` là mass của rơ-le và tải, dùng adapter 2. Không nối với `GND`.

## 4. Chân không dùng

| Bo | Chân | Lý do |
|---|---|---|
| STM32 | PA0 | Nút nhấn trên bo, không chịu được 5 V |
| STM32 | PA11, PA12 | USB |
| STM32 | PA13, PA14 | Nạp chương trình bằng ST-Link |
| STM32 | PB2 | Chọn chế độ khởi động (BOOT1) |
| STM32 | PC13, PC14, PC15 | LED và thạch anh đồng hồ |
| ESP32 | GPIO33–37 | Flash và PSRAM của bản N16R8 |
| ESP32 | GPIO0, 3, 45, 46 | Chọn chế độ khởi động |
| ESP32 | GPIO19, 20, 43, 44 | USB và cổng nạp chương trình |

Các chân còn lại để trống và đánh dấu X trong KiCad.

## 5. Đối chiếu yêu cầu OOP-10

| Yêu cầu | Cách đáp ứng |
|---|---|
| Mỗi chân một chức năng | 10 chân STM32 và 2 chân ESP32, không trùng |
| pH, TDS, nhiệt độ trên kênh ADC | PA1, PA2, PA3 |
| Mực nước dùng 1 chân `Trig` và 1 chân input capture cho `Echo` | PB7, PB6 (TIM4_CH1) |
| Rơ-le máy cho ăn trên chân có timer phần cứng | PA8 (TIM1_CH1) |
| UART giữa hai MCU | PA9/PA10 với GPIO18/GPIO17, qua R16/R17 |

## 6. Cần xác nhận khi nhận hàng

- [x] Thứ tự chân Black Pill và chiều đặt bo so với cổng USB-C. Bo thật là WeAct V3.0, 40/40 chân khớp.
- [x] Thứ tự chân ESP32. Bo thật in `2025-V1.4`, 44/44 chân khớp.
- [ ] Nguồn ESP32: IC trên bo là AMS1117-3.3. Đo `ESP_5V` và chân 3V3 khi phát Wi-Fi, 3V3 không được dưới 3,0 V.
- [ ] Module pH Aideepen: đo ngõ analog (PO) khi cấp 5 V. Thiết kế giả định tối đa 5 V.
- [ ] TDS Meter V1.0: ngõ ra nằm trong 0–2,3 V, thứ tự ba chân trên module.
- [ ] ECHO: đo thẳng tại PB6, mức cao phải ít nhất 2,31 V (0,7 lần nguồn 3,3 V). Nếu chỉ đo được ở ngõ ra cảm biến thì phải ít nhất 3,90 V, đã tính điện trở lệch 1%. Nếu thấp hơn, đổi lại cách ghép mức.
- [ ] Module rơ-le: kích mức thấp, tắt khi IN để hở, và opto PC817C kéo được IN xuống đủ thấp để đóng rơ-le. Nếu có jumper H/L thì gạt về L.
- [ ] Cảm biến siêu âm: trang bán ghi AJ-SR04M/JSN-SR04T. Xem chữ in trên bo, xác nhận bo đang ở chế độ Trig/Echo và nhận ổn định `TRIG` 3,3 V khi cấp nguồn 5,0 V và 5,25 V.

Nếu thứ tự chân trên bo khác tài liệu, chỉ sửa cột **Vị trí** và nhãn trong KiCad. Cột **Chân** giữ nguyên.

## 7. Nguồn

- Diode 1N5822 (3 A, 40 V, vạch màu là cathode): [datasheet Vishay](https://www.vishay.com/docs/88526/1n5820.pdf).
- Chức năng chân STM32: thư viện `MCU_ST_STM32F4` của KiCad 10.0.8, [trang sản phẩm ST](https://www.st.com/en/microcontrollers-microprocessors/stm32f411ce.html).
- Thứ tự chân Black Pill và cảnh báo nguồn USB: [stm32-base.org](https://stm32-base.org/boards/STM32F411CEU6-WeAct-Black-Pill-V2.0.html).
- Thứ tự chân ESP32: [Espressif DevKitC-1 v1.1](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html).
- Chân flash, PSRAM và khởi động: [Espressif Schematic Checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html).
- Cảm biến siêu âm: [datasheet AJ-SR04M](https://probots.co.in/technical_data/AJ-SR04M%20Ultrasonic%20Sensor%20Module%20_DataSheet.pdf), [datasheet JSN-SR04T-2.0](https://www.mikrocontroller.net/attachment/541933/JSN-SR04T-2.0.pdf).
