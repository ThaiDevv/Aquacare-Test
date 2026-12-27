# AquaCare · Biên bản rà soát thiết kế (OOP-10)

Rà soát [sơ đồ nguyên lý](aquacare-schematic.pdf) bản 0.4, [bảng chân](pinout.md) và [danh sách đầu cắm](connectors.md) theo HW-001 đến HW-008. Ngày rà soát: 19/12/2026, cập nhật 21/12/2026 theo góp ý trong PR.

> **Mới đối chiếu hai bo bằng ảnh chụp, chưa đo điện.** Đã nhận STM32, ESP32-S3, TDS Meter và camera. Đồng hồ vạn năng, module pH, NTC và cảm biến siêu âm chưa giao, rơ-le và tải chưa mua. Kết luận dưới đây dựa trên file KiCad và tài liệu của hãng. Mục nào cần đo thì ghi **Chờ hàng về**.

## 1. Kết luận

- Thiết kế có đủ các khối OOP-10 yêu cầu.
- Bốn trường hợp lỗi trong Jira đều đạt ở mức thiết kế.
- KiCad ERC: 0 lỗi, 0 cảnh báo.
- Các góp ý thiết kế ngày 20/12/2026 đã sửa trong bản 0.4, xem [mục 4](#4-lỗi-đã-phát-hiện-và-sửa).
- Trong 12 mục phải kiểm tra trên thiết bị thật, 1 mục đã xong và 11 mục còn lại chờ đo, xem [mục 5](#5-kiểm-tra-khi-hàng-về).
- **Chưa hàn D2** cho tới khi kiểm tra xong diode trên bo ESP32, xem [mục 5.1](#51-đối-chiếu-hai-bo-ngày-21122026).
- Ba quyết định thiết kế đã được chấp nhận ở mẫu thử, xem [mục 6](#6-quyết-định-thiết-kế).

## 2. Đối chiếu HW-001 đến HW-008

| Mã | Yêu cầu | Thiết kế | Kết quả |
|---|---|---|---|
| HW-001 | pH vào ADC qua đầu phân cực 3 hoặc 4 chân, dải 0–14 | J1 (XH 3 chân) → chia áp 10k/15k → PA1. Phần trở kháng cao nằm trên module pH, cổng J1 chỉ nhận tín hiệu đã khuếch đại | Đạt trên sơ đồ. Dải đo: **Chờ hàng về** |
| HW-002 | TDS Meter V1.0 vào ADC qua đầu phân cực, bù nhiệt, 0–1.000 ppm | J2 (XH 3 chân) → chia áp 10k/15k → PA2. Bù nhiệt lấy từ NTC ở PA3 | Đạt trên sơ đồ. Ngõ ra module: **Chờ hàng về** |
| HW-003 | Nhiệt độ nước qua đầu phân cực, 0–60 °C | J3 (XH 2 chân), NTC 10k với điện trở 10k lên 3,3 V → PA3 | Đạt trên sơ đồ. Sai số: **Chờ hàng về** |
| HW-004 | Mực nước qua đầu phân cực | J4 (XH 4 chân), TRIG từ PB7, ECHO qua chia áp vào PB6 (TIM4_CH1) | Đạt trên sơ đồ. Mức ECHO: **Chờ hàng về** |
| HW-005 | 3 kênh rơ-le cách ly quang, đầu nối phân cực cho bơm, sục khí, máy cho ăn | PB12, PB13, PA8 → 220 Ω → PC817C → module rơ-le → J5, J6, J7. PA8 có timer phần cứng TIM1_CH1 | Đạt trên sơ đồ. Nguyên mẫu dùng module rơ-le rời, chưa gắn thẳng lên bo. Mức kích: **Chờ hàng về** |
| HW-006 | Liên kết STM32 ↔ ESP32 bằng UART hoặc SPI | UART chéo TX–RX: PA9 → R16 → GPIO18, GPIO17 → R17 → PA10, cùng mức 3,3 V, chung GND | Đạt phần dây nối. Khung dữ liệu và CRC thuộc firmware, Sprint 2 |
| HW-007 | Flash trên ESP32 cho cấu hình, OTA kép, bộ đệm | Chọn ESP32-S3 N16R8, flash 16 MB. Không dùng GPIO33–37 vì nối với flash và PSRAM | Đạt phần chọn bo. Phân vùng thuộc firmware, Sprint 2 |
| HW-008 | Camera IP ít nhất 1080p, 15–30 fps | Camera Tapo dùng Wi-Fi và adapter riêng, không nối vào bo nên không có trên sơ đồ | Ngoài sơ đồ. Mã C200 hay C222 và số khung hình: **Chờ hàng về** (OOP-11) |

## 3. Bốn trường hợp lỗi trong Jira

### 3.1 Không chân nào dùng hai lần: đạt

- 10 chân STM32 và 2 chân ESP32 trong `pinout.md` đều khác nhau.
- Cả 12 vị trí khớp với netlist xuất từ KiCad.
- Mỗi dây tín hiệu chỉ chạm một chân STM32 hoặc một chân ESP32. Hai đường UART nối giữa hai bo qua R16 và R17.
- ECHO dùng TIM4, máy cho ăn dùng TIM1, nên không tranh nhau timer.

### 3.2 Không đầu cắm ngoài nào cắm ngược được: đạt theo tài liệu hãng

| Cổng | Cách chống cắm ngược |
|---|---|
| J1–J4 | Vỏ JST XH có gờ định hướng |
| J5, J6 | Vỏ JST VH có khóa |
| J7 | Vỏ XT30 vát góc |
| J10, J11 | Jack tròn, cắm chiều nào cực tính cũng như nhau |

Giới hạn còn lại:

- J1 và J2 cùng loại nên có thể bị cắm lẫn. Khi đó số đo sai nhưng điện áp vào STM32 vẫn dưới 3,3 V. J5 và J6 cũng có thể bị cắm lẫn. Cần dán nhãn dây.
- J7 khác loại với J5 và J6, để máy cho ăn không cắm nhầm sang cổng không có timer tự ngắt.
- Đế cắm hai bo (J20–J23) nằm trong hộp và không tự chống cắm ngược. Phải in dấu chân 1 và phía cổng USB trên mạch.

### 3.3 Điện áp cảm biến nằm trong dải ADC (0–3,3 V): đạt theo tính toán

| Tín hiệu | Ngõ ra module | Tại chân STM32 |
|---|---|---|
| pH (PA1) | 0–5,0 V | 0–3,00 V |
| pH, trường hợp xấu nhất | 5,25 V, điện trở lệch 1% | 3,18 V |
| TDS (PA2) | 0–2,3 V | 0–1,38 V |
| Nhiệt độ (PA3) | NTC ở 60 °C đến 0 °C | 0,66–2,54 V |
| ECHO (PB6, chân số) | 5,0 V | 3,00 V |

- Chia áp: 15 ÷ (10 + 15) = 0,6.
- Mẫu thử dùng 10 kΩ nối tiếp 5,1 kΩ thay cho 15 kΩ: 15,1 ÷ (10 + 15,1) ≈ 0,602. Trường hợp xấu nhất vẫn là 3,18 V.
- NTC tính với B = 3950 và nguồn 3,3 V: 2.486 Ω ở 60 °C, 33.621 Ω ở 0 °C.
- ECHO không phải tín hiệu ADC. Dòng này kiểm tra để chân STM32 không nhận quá 3,3 V.

### 3.4 Rơ-le cách ly với MCU: đạt trên sơ đồ

- Mạch điều khiển dùng adapter 1 và `GND`. Rơ-le và tải dùng adapter 2 và `GND2`.
- Trên netlist, hai phía chỉ gặp nhau tại ba opto U1, U2, U3. Bỏ ba opto ra thì không còn đường dẫn điện nào giữa hai phía.
- Cả ba opto có LED (chân 1, 2) ở phía MCU, transistor (chân 3, 4) ở phía tải.
- R13–R15 nối chân IN lên `+5V_TAI`, nằm hoàn toàn ở phía tải nên không ảnh hưởng cách ly.
- Dòng LED khoảng 9,5 mA với sụt áp LED 1,2 V, dưới mức tối đa 25 mA mỗi chân của STM32.

Dòng opto kéo được ở chân IN, tính cho trường hợp xấu nhất (chân STM32 ra 2,87 V, sụt áp LED 1,4 V, điện trở lệch 5%):

| | Dòng LED | CTR tối thiểu | Dòng kéo được |
|---|---:|---:|---:|
| Bản 0.3: 330 Ω, PC817 không chọn hạng | 4,2 mA | 50% | 2,1 mA |
| Bản 0.4: 220 Ω, PC817C | 6,4 mA | 200% | 12,7 mA |

Module rơ-le 5 V thường cần 3–8 mA, và R13–R15 lấy thêm 0,5 mA. CTR của hãng đo ở V<sub>CE</sub> = 5 V, khi opto dẫn bão hòa sẽ thấp hơn, nên vẫn phải đo V<sub>CE(sat)</sub> với module thật.

- Khi lắp, không được nối `GND` với `GND2`.

## 4. Lỗi đã phát hiện và sửa

### 4.1 Trong lúc tự rà soát

| Vấn đề | Cách xử lý |
|---|---|
| Cắm nhầm dây pH vào cổng TDS có thể đưa 5 V vào ADC | Thêm chia áp R6/R7 cho TDS |
| Đầu cắm máy cho ăn giống bơm và sục khí | Đổi J7 sang XT30 |
| Jack nguồn chưa có mã | Chọn PJ-102AH |
| Cắm USB khi adapter 1 đang cấp điện có thể đưa điện ngược vào cổng USB | **Mạch chưa chặn được.** Ghi cảnh báo trên sơ đồ và trong `pinout.md`: rút adapter 1 trước khi cắm USB |
| Diode nguồn SS34 là loại dán, khó hàn trên bo đục lỗ | Đổi sang 1N5822 chân cắm |

### 4.2 Theo góp ý trong PR ngày 20/12/2026

| Góp ý | Đã sửa trong bản 0.4 | Còn phải làm khi có hàng |
|---|---|---|
| J20 và J21 bị vẽ ngược trái phải | Đổi J21 sang trái, J20 sang phải, ghi chiều đặt của cả hai bo. Đã so với ảnh mặt trên của bo WeAct V2.0 | So với chữ in trên bo thật |
| Dòng kích PC817 sát mức, chân IN thả nổi | R10–R12 giảm còn 220 Ω, chọn PC817C, thêm R13–R15 kéo IN lên `+5V_TAI` | Thử với module thật. Nếu mạch của module không hợp với điện trở kéo lên thì bỏ R13–R15 |
| Ký hiệu J10, J11 có 2 chân, footprint có 3 chân | Đổi sang `Barrel_Jack_Switch`, chân 3 để trống | |
| Thiếu tụ sau D1, D2 | Thêm C6, C7 trên `BP_5V` và C8, C9 trên `ESP_5V` | Đo sụt áp khi phát Wi-Fi, xem mã IC 3,3 V |
| Điện đi qua UART khi chỉ một bo có nguồn | Thêm R16, R17 loại 1 kΩ | |
| Ngưỡng ECHO chưa tính sai số điện trở | Nâng ngưỡng ở ngõ ra cảm biến từ 3,85 V lên 3,90 V, hoặc đo thẳng tại PB6 | Đo ECHO và thử TRIG 3,3 V |
| Thiếu tiêu chí mua phần chưa đặt | Thêm [bảng tiêu chí bắt buộc](component-selection.md#tiêu-chí-bắt-buộc-khi-mua-phần-chưa-đặt) | |
| Bản vẽ minh họa còn nội dung cũ | Sửa các chỗ cũ và gắn nhãn bản nháp | |

## 5. Kiểm tra khi hàng về

- [x] **Hai bo:** chữ in trên từng chân khớp với J20–J23, cổng USB nằm đúng phía ghi trên sơ đồ.
- [ ] **Nguồn ESP32:** IC trên bo là AMS1117-3.3, đã đọc từ ảnh. Còn phải kiểm tra hai diode ở [mục 5.1](#51-đối-chiếu-hai-bo-ngày-21122026), rồi đo `ESP_5V` và 3V3 khi phát Wi-Fi, 3V3 không dưới 3,0 V.
- [ ] **pH:** đo dải ngõ PO khi cấp 5 V, không quá 5,25 V.
- [ ] **TDS:** đo ngõ ra, nằm trong 0–2,3 V. Xem thứ tự ba chân.
- [ ] **NTC:** khoảng 10 kΩ ở 25 °C, điện áp tại PA3 trong khoảng 0,66–2,54 V.
- [ ] **Mực nước:** bo đang ở chế độ Trig/Echo, nhận ổn định TRIG 3,3 V khi nguồn là 5,0 V và 5,25 V, ECHO tại PB6 từ 2,31 V đến 3,3 V.
- [ ] **Rơ-le:** đúng bản 5 V, kích mức thấp, tắt khi IN để hở, đóng được khi PC817C kéo IN xuống. Đo V<sub>CE(sat)</sub> của opto lúc rơ-le đóng. **Thử trước khi nối tải.**
- [ ] **Rơ-le khi STM32 reset và khi STM32 mất nguồn:** cả ba rơ-le phải tắt hẳn, chú ý nhất là K3 của máy cho ăn.
- [ ] **Nguồn:** hai adapter có cực dương ở lõi giữa, vừa jack.
- [ ] **Tải:** đo dòng khởi động khi chạy cả ba tải, tổng dưới 3 A.
- [ ] **Đầu cắm:** thử cắm ngược từng cổng ngoài, và thử cắm J7 sang J5, J6. Tất cả phải không cắm được.
- [ ] **Cách ly:** khi chưa cấp điện, đo giữa `GND` và `GND2` phải không thông mạch.

Nếu một mục không đạt, sửa sơ đồ và bảng chân trước khi làm PCB ở Sprint 2.

### 5.1 Đối chiếu hai bo ngày 21/12/2026

Đối chiếu bằng ảnh chụp hai mặt của từng bo. Chưa đo điện vì chưa có đồng hồ.

| Bo | Trên bo thật | Kết quả |
|---|---|---|
| STM32 | WeAct V3.0, chip STM32F411CEU6 | 40/40 chân khớp J20, J21. Cổng USB-C hướng lên thì `B12` bên trái, `5V` bên phải |
| ESP32-S3 | Bản in `2025-V1.4`, module N16R8, IC nguồn AMS1117-3.3 | 44/44 chân khớp J22, J23. Ăng-ten hướng lên thì `3V3` bên trái |

Hai điểm khác tài liệu đã dùng khi thiết kế, **cần đo để xác nhận**:

| Phát hiện | Nguồn | Ảnh hưởng | Cách kiểm tra khi bo không cấp điện |
|---|---|---|---|
| Chân `5Vin` của ESP32 có thể đã có một diode nối tiếp | Bo có 3 diode và mối hàn `IN-OUT`, giống [sơ đồ YD-ESP32-S3 V1.4](https://github.com/rtek1000/YD-ESP32-23) | Cộng với D2 thành hai diode. Ước tính đầu vào AMS1117 chỉ còn 4,1–4,3 V, trong khi tải nặng cần khoảng 4,4–4,6 V. ESP32 có thể khởi động lại khi phát Wi-Fi | Thang diode, đo giữa `5Vin` và chân vào của AMS1117 (chân xa chấm trắng nhất), rồi đảo que. Có diode nếu chỉ một chiều dẫn |
| Black Pill V3.0 có thể đã chặn điện từ chân `5V` ra cổng USB | [Sơ đồ WeAct V3.0](https://github.com/WeActStudio/WeActStudio.MiniSTM32F4x1/tree/master/Hardware), diode D4 của bo | Rủi ro USB ở mục 4.1 có thể không còn với bo này | Thang thông mạch, đo từ chân `5V` tới hai đầu diode cạnh cổng USB. Có chặn nếu chỉ một đầu thông |

- Nếu diode của ESP32 đúng như trên: bỏ D2, nối thẳng `+5V` vào `ESP_5V`, và **không hàn mối `IN-OUT`**.
- Giữ D1 trong mọi trường hợp, vì chân `5V` của Black Pill vẫn đưa điện từ USB ra `+5V`.
- Trước khi đo xong, vẫn rút adapter 1 rồi mới cắm USB.

## 6. Quyết định thiết kế

Ngày 20/12/2026, người phụ trách phần cứng đã chấp nhận ba điểm dưới đây. Ngày 21/12/2026, người review đã đồng ý cả ba trong PR #25.

1. **Dải đo TDS:** HW-002 trong SRS đổi từ 0–2.000 ppm xuống 0–1.000 ppm cho nguyên mẫu, theo TDS Meter V1.0.
2. **Rơ-le:** dùng module rời thay vì gắn trên bo, thêm PC817 phía trước module để bảo đảm cách ly.
3. **Rủi ro USB** ở mục 4: tạm chấp nhận ở mẫu thử, với quy tắc rút adapter 1 rồi mới cắm USB. Người review yêu cầu mạch chặn là hạng mục bắt buộc khi làm PCB Sprint 2.

## 7. Để lại cho PCB ở Sprint 2

- **Đổi J1 (pH) sang B4B-XH-A 4 chân**, vẫn đúng HW-001, để dây pH không cắm được vào J2 (TDS). Khi đó có thể bỏ chia áp của TDS: tín hiệu tại ADC tăng từ 0–1,38 V lên 0–2,3 V, tức từ 42% lên 70% dải đo. J4 cũng là XH 4 chân, nên phải kiểm tra trường hợp cắm lẫn J1 với J4 trước khi chốt.
- **Mạch chặn điện ra cổng USB** của Black Pill là hạng mục bắt buộc, theo quyết định 3 ở [mục 6](#6-quyết-định-thiết-kế). Nếu đo thấy bo V3.0 đã chặn sẵn thì ghi kết quả đo vào đây và chốt lại với người review.

## 8. Cách kiểm tra lại

```bash
kicad-cli sch erc --severity-all --exit-code-violations hardware/kicad/aquacare/aquacare.kicad_sch
kicad-cli sch export pdf --no-background-color --exclude-pdf-property-popups \
  -o hardware/aquacare-schematic.pdf hardware/kicad/aquacare/aquacare.kicad_sch
kicad-cli sch export netlist -o /tmp/aquacare.net hardware/kicad/aquacare/aquacare.kicad_sch
```

Kết quả trên dùng KiCad 10.0.8. ERC chỉ kiểm tra cách nối trên sơ đồ, không chứng minh mạch chạy đúng trên thiết bị thật.
