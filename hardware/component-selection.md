# AquaCare · Linh kiện và đầu vào thiết kế OOP-10

Tài liệu ghi nhận thiết bị cho mô hình một bể trong nhà, phục vụ [OOP-10 – Sơ đồ nguyên lý và bảng chân](https://tranvanthai20062-1779090911683.atlassian.net/browse/OOP-10) và [OOP-11 – Vật tư, camera, bể và cá thí nghiệm](https://tranvanthai20062-1779090911683.atlassian.net/browse/OOP-11).

Cập nhật ngày 21/12/2026 theo danh sách mua linh kiện của nhóm trên Google Sheets. Đã nhận STM32, ESP32-S3, camera, TDS Meter, dây Dupont và breadboard. Module pH, NTC và cảm biến siêu âm chưa giao. Hai bo đã đối chiếu thứ tự chân bằng ảnh, chưa món nào được đo điện.

## Thiết bị đã mua hoặc đã thanh toán

| Thiết bị | Số lượng | Số tiền | Nơi mua và lưu ý |
|---|---:|---:|---|
| STM32F411CEU6 Black Pill đã hàn chân | 1 bo | 99.200đ | [PCBLab trên Shopee](https://shopee.vn/product/1723076079/47118991299) |
| ESP32-S3 DevKit N16R8 đã hàn kim | 1 bo | 161.000đ | [Phúc Minh Tech 24 trên Shopee](https://shopee.vn/product/484901669/52553088508) |
| Camera TP-Link Tapo | 1 bộ | 418.700đ | Danh sách ghi C200, ảnh đơn hàng ghi C222. Đối chiếu tem thiết bị trước khi chốt mã. |
| Bộ đo pH 0–14 BNC Aideepen | 1 bộ | 254.990đ | relandor.vn. Gồm đầu dò và mạch analog. |
| TDS Meter V1.0 kèm đầu dò | 1 bộ | 130.800đ | Linh Kiện NtShop |
| NTC 10 kΩ B3950 chống nước, dây 1 m | 1 cái | 19.000đ | Lập Trình Nhúng A-Z |
| Cảm biến siêu âm AJ-SR04M/JSN-SR04T | 1 bộ | 86.400đ | MShop. Trang bán ghi cả hai mã, xem chữ in trên bo khi nhận. |
| Dây Dupont cái–cái 20 cm, 40 sợi | 1 bộ | 8.558đ | [Fusol Tech trên Shopee](https://shopee.vn/product/310609561/3759275975) |
| Breadboard MB-102 830 lỗ | 1 cái | 14.442đ | [Fusol Tech trên Shopee](https://shopee.vn/product/310609561/7159178627) |
| **Tổng đã chi** | | **1.193.090đ** | |

Nhóm đã có cáp USB-C truyền dữ liệu. Rơ-le, tải, nguồn, đầu cắm và linh kiện rời **chưa mua**.

Tổng dự tính của cả danh sách là **2.246.390đ**, còn cần mua **1.053.300đ**. Hai số này gồm cả dụng cụ, vật tư nuôi cá và 100.000đ dự phòng.

## Linh kiện và thông số cần đối chiếu khi vẽ KiCad

| Khối | Cấu hình trong danh sách vật tư | Cần xác nhận trên thiết bị thực tế |
|---|---|---|
| Điều khiển | STM32F411CEU6 Black Pill và ESP32-S3 DevKit N16R8 | Đã xác nhận bằng ảnh: Black Pill là WeAct V3.0, ESP32 in `2025-V1.4`, thứ tự chân khớp sơ đồ. Còn phải đo chân nguồn và UART. Dành riêng một ngõ ra timer của STM32 cho rơ-le máy cho ăn. |
| pH | Bộ đo pH 0–14 BNC Aideepen kèm điện cực | Đầu cắm và dải điện áp ngõ analog (PO) khi cấp 5 V. Thiết kế giả định tối đa 5 V. |
| TDS | TDS Meter V1.0 kèm đầu dò | Theo HW-002, nguyên mẫu đo **0–1.000 ppm** và dùng ADC của STM32. Đối chiếu ngõ ra analog 0–2,3 V của bản trong danh sách vật tư với module thực tế và dải đầu vào ADC. |
| Nhiệt độ | NTC 10 kΩ B3950 chống nước và điện trở 10 kΩ | Xác nhận đúng đầu dò NTC, dải tín hiệu của mạch chia áp và chân ADC. |
| Mực nước | AJ-SR04M/JSN-SR04T, trang bán ghi cả hai mã | Dùng một chân GPIO xuất TRIG và một chân timer input capture đọc ECHO. Xác nhận phiên bản thực tế, mức điện áp ECHO và khoảng cách tới mặt nước lúc bể đầy. |
| Rơ-le | 3 module rơ-le 5 V một kênh có opto | Module phải kích mức thấp và tắt khi IN để hở. STM32 kích qua PC817C, không nối thẳng 3,3 V vào module. Mỗi rơ-le dành cho một tải. |
| Tải | Bơm chìm 3–6 V, sủi khí USB 5 V, động cơ TT 3–6 V và cơ cấu chia cám | Điện áp, dòng tải và dòng khởi động. Đối chiếu cơ cấu TT, gá, phễu và trống định lượng trước khi chốt cổng ra. |
| Nguồn | 2 adapter 5 V 3 A và 2 jack DC 5,5 × 2,1 mm | Kiểm tra tem nguồn, cực tính, kích thước jack và ngân sách dòng của mạch điều khiển, cuộn rơ-le và tải. |
| Đầu cắm | 4 cặp XH cho bốn cảm biến, 2 cặp VH cho bơm và sục khí, 1 cặp XT30 cho máy cho ăn | Mã linh kiện, thứ tự chân và dòng chịu được ghi trong [danh sách đầu cắm](connectors.md). |
| Vật tư lắp ráp | Breadboard, bo đục lỗ, dây, điện trở, tụ, diode, opto PC817C, hộp, ống, van và giá đỡ | Đối chiếu kích thước thực tế trước khi chốt sơ đồ, đầu nối và vị trí lắp. Dùng breadboard để thử mẫu. |

Phương án đã chốt trong Jira dùng **ba kênh ADC cho pH, TDS và nhiệt độ**. Cổng mực nước dùng cảm biến siêu âm với TRIG và ECHO như trong bảng. [Yêu cầu OOP-10](https://tranvanthai20062-1779090911683.atlassian.net/browse/OOP-10) · [Giao diện cảm biến và tải](../docs/SRS.md#L392)

Với camera Tapo, xác nhận đúng model trên tem. Cấu hình hiện tại phục vụ demo trong nhà. SRS nêu yêu cầu IP66 cho phương án ngoài trời. [Yêu cầu phần cứng](../docs/SRS.md#L202)

## Tiêu chí bắt buộc khi mua phần chưa đặt

Món nào thiếu một tiêu chí dưới đây thì không mua.

| Món | Tiêu chí bắt buộc | Vì sao |
|---|---|---|
| Module rơ-le một kênh, 3 cái | Bản **5 V** (trên rơ-le in `SRD-05VDC`). **Kích mức thấp**, hoặc có jumper H/L gạt được về L. **Tắt khi IN để hở**. Dòng kéo chân IN không quá 8 mA. Có tiếp điểm COM và NO | Loại kích mức cao sẽ bật cả ba tải khi STM32 reset hoặc mất nguồn. Bản 12 V không đóng được với nguồn 5 V |
| Opto **PC817C**, 3 cái, nên mua dư | Đúng hạng **C** (CTR 200–400%), kiểu chân cắm DIP-4 | Hạng thấp hơn chỉ bảo đảm CTR 50%, có thể không đóng chắc rơ-le |
| Adapter, 2 cái | **5 V, 3 A, lõi giữa dương**, phích 5,5 × 2,1 mm | Sai cực hoặc sai điện áp sẽ làm hỏng bo. Mạch không có bảo vệ cho trường hợp này |
| Jack DC mẫu thử, 2 cái | Kim 2,1 mm, chịu ít nhất 3 A | Phải vừa phích adapter và chịu được dòng tải |
| Diode D1, D2 | 1N5822, 3 A, 40 V, chân cắm | Sụt áp thấp trên đường 5 V vào hai bo |

## Linh kiện rời trên sơ đồ

| Linh kiện | Số lượng | Mã trên sơ đồ | Dùng cho |
|---|---:|---|---|
| Diode Schottky 1N5822 | 2 | D1, D2 | Đường 5 V vào từng bo |
| Diode 1N4004 | 3 | D3–D5 | Dập xung ngược của ba tải |
| Opto PC817C, chân DIP | 3 | U1–U3 | Cách ly MCU với module rơ-le |
| Điện trở 220 Ω | 3 | R10–R12 | Hạn dòng LED của opto |
| Điện trở 10 kΩ | 3 | R13–R15 | Kéo chân IN của ba module rơ-le lên `+5V_TAI` |
| Điện trở 1 kΩ | 2 | R16, R17 | Nối tiếp trên hai dây UART |
| Điện trở 10 kΩ, 1% | 4 | R1, R3, R4, R6 | Mạch NTC và ba mạch chia áp |
| Điện trở 15 kΩ, 1% | 3 | R2, R5, R7 | Ba mạch chia áp pH, ECHO và TDS |
| Tụ hóa 100 µF, 16 V | 2 | C1, C6 | Nguồn mạch và `BP_5V` |
| Tụ hóa 470 µF, 16 V | 2 | C2, C8 | Nguồn tải và `ESP_5V` |
| Tụ gốm 100 nF | 5 | C3–C5, C7, C9 | Lọc nhiễu ba kênh ADC, `BP_5V` và `ESP_5V` |

Mẫu thử thay mỗi điện trở 15 kΩ bằng 10 kΩ nối tiếp 5,1 kΩ, tổng 15,1 kΩ. Vì vậy mẫu thử cần 10 điện trở 10 kΩ (gồm cả R13–R15) và 3 điện trở 5,1 kΩ. Sơ đồ và PCB vẫn dùng 15 kΩ.

Danh sách mua trên Google Sheets đã cập nhật theo sơ đồ bản 0.4 ngày 21/12/2026.

Đầu cắm, hàng chân và cầu đấu nằm trong [danh sách đầu cắm](connectors.md#6-số-lượng-cần-mua).

## Hồ sơ OOP-10

- [x] Sơ đồ nguyên lý [KiCad](kicad/aquacare/aquacare.kicad_sch) và [PDF](aquacare-schematic.pdf).
- [x] [Bảng chân](pinout.md) theo tài liệu của hai bo.
- [x] [Danh sách đầu cắm](connectors.md) có mã linh kiện và sơ đồ chân.
- [x] [Biên bản rà soát](review.md) theo HW-001 đến HW-008.
- [ ] Nhóm duyệt trong PR.
- [ ] Đối chiếu trên thiết bị thật theo [mục 5 của biên bản](review.md#5-kiểm-tra-khi-hàng-về), trước khi làm PCB.

Firmware, layout PCB và đặt gia công thuộc các bước sau theo Jira OOP-10.

## Bản vẽ minh họa

[Bố trí bể](diagrams/01-bo-tri-be.svg), [luồng tín hiệu](diagrams/02-luong-tin-hieu.svg) và [hộp điều khiển](diagrams/03-hop-dieu-khien.svg) là **bản nháp** để hình dung cách lắp, không thể hiện đủ linh kiện và không dùng để đi dây. Khi có khác biệt, lấy theo sơ đồ KiCad.
