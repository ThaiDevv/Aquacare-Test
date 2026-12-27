# AquaCare · Danh sách đầu cắm (OOP-10)

Các cổng của bo AquaCare, dùng cùng [bảng chân](pinout.md) để vẽ sơ đồ nguyên lý. Cập nhật ngày 21/12/2026.

**Trạng thái:** thiết kế theo tài liệu, chưa thử trên linh kiện thật.

## 1. Cổng cảm biến

Họ JST XH, bước chân 2,5 mm, có vỏ định hướng nên chỉ cắm được một chiều.

| Mã | Cổng | Đầu trên bo | Vỏ trên dây | Chân 1 | Chân 2 | Chân 3 | Chân 4 |
|---|---|---|---|---|---|---|---|
| J1 | pH | B3B-XH-A | XHP-3 | `+5V` | `GND` | Tín hiệu pH | |
| J2 | TDS | B3B-XH-A | XHP-3 | `+5V` | `GND` | Tín hiệu TDS | |
| J3 | Nhiệt độ | B2B-XH-A | XHP-2 | NTC | `GND` | | |
| J4 | Mực nước | B4B-XH-A | XHP-4 | `+5V` | `GND` | `TRIG` | ECHO từ cảm biến |

- Chân kim loại trên dây: SXH-001T-P0.6.
- J1.3, J2.3 và J4.4 đều qua chia áp 10 kΩ/15 kΩ loại 1% trước khi vào STM32. Mẫu thử dùng 10 kΩ nối tiếp 5,1 kΩ thay cho 15 kΩ. pH và ECHO có thể tới 5 V. TDS chỉ ra 0–2,3 V, nhưng có chia áp để an toàn khi cắm nhầm dây pH vào J2.
- NTC không phân biệt cực, nối đầu nào vào chân nào cũng được.
- Thứ tự chân trên module cảm biến có thể khác bảng này. Khi làm dây, nối theo **tên tín hiệu**, không nối theo vị trí.

## 2. Cổng tải và nguồn

| Mã | Cổng | Đầu trên bo | Vỏ trên dây | Chân 1 | Chân 2 |
|---|---|---|---|---|---|
| J5 | Bơm nước | B2P-VH | VHR-2N | + qua rơ-le K1 | `GND2` |
| J6 | Sục khí | B2P-VH | VHR-2N | + qua rơ-le K2 | `GND2` |
| J7 | Máy cho ăn | XT30UPB-F | XT30U-M | `GND2` | + qua rơ-le K3 |
| J10 | Adapter 1, nuôi mạch | PJ-102AH | Phích DC 5,5 × 2,1 mm có sẵn trên adapter | `+5V`, lõi giữa | `GND`, vỏ ngoài |
| J11 | Adapter 2, nuôi tải | PJ-102AH | Phích DC 5,5 × 2,1 mm có sẵn trên adapter | `+5V_TAI`, lõi giữa | `GND2`, vỏ ngoài |

- J5, J6 dùng họ JST VH, bước chân 3,96 mm, có khóa chống cắm ngược. Chân kim loại trên dây: SVH-21T-P1.1 cho dây AWG 22–18. Dây AWG 16 phải dùng SVH-41T-P1.1 (AWG 20–16).
- J7 dùng XT30, vỏ vát góc nên chỉ cắm được một chiều. Thứ tự cực của J7 **ngược với J5, J6**: chân 1 là cực âm, theo footprint KiCad. Khi hàn dây, làm theo dấu `+` và `-` trên vỏ.
- Đầu cái XT30 nằm trên bo để phần kim loại có điện không bị hở.
- PJ-102AH có ba chân. Chân 3 là công tắc báo đã cắm phích, sơ đồ không dùng nên để trống. Ký hiệu KiCad là `Connector:Barrel_Jack_Switch` để khớp với footprint ba chân.
- PJ-102AH chịu 24 V, 5 A, lõi giữa 2,0 mm. Có thể thay bằng jack 5,5 × 2,1 mm khác chịu ít nhất 3 A. Cắm thử với phích của adapter trước khi hàn.
- Kiểm tra cực tính adapter bằng đồng hồ trước khi cắm. Lõi giữa phải là cực dương.

## 3. Đầu nối bên trong hộp

Các đầu này nằm trong hộp điều khiển, người dùng không tháo lắp.

| Mã | Dùng cho | Loại đề xuất | Thứ tự chân |
|---|---|---|---|
| J20, J21 | Cắm bo STM32 | Hàng chân cái 1 × 20, bước 2,54 mm | Theo [pinout.md](pinout.md) |
| J22, J23 | Cắm bo ESP32 | Hàng chân cái 1 × 22, bước 2,54 mm | Theo [pinout.md](pinout.md) |
| J30, J31, J32 | Điều khiển module rơ-le K1, K2, K3 | Hàng chân đực 1 × 3, nối bằng dây Dupont | `+5V_TAI` (VCC), `GND2` (GND), IN |
| J33, J34, J35 | Tiếp điểm rơ-le K1, K2, K3 | Cầu đấu bắt vít 2 chân | COM, NO |

Các hàng chân J20–J23 không tự chống cắm ngược. Đánh dấu chân 1, tên chân đầu hàng và phía cổng USB lên mạch, theo [chiều đặt bo](pinout.md).

R13–R15 (10 kΩ) nối chân IN của J30–J32 lên `+5V_TAI`. Chỉ cắm module rơ-le **kích mức thấp**.

## 4. Dòng điện cho phép

| Họ | Định mức của JST | Dùng cho | Đánh giá |
|---|---|---|---|
| XH | 3 A với dây AWG 22 | Cảm biến | Cảm biến chỉ dùng dòng nhỏ |
| VH | 10 A với dây AWG 16 và chân SVH-41T-P1.1 | Bơm, sục khí | Cao hơn giới hạn 3 A của adapter 2 |
| XT30 | 15 A | Máy cho ăn | Cao hơn giới hạn 3 A của adapter 2 |
| PJ-102AH | 5 A | Hai adapter | Cao hơn mức 3 A của adapter |

Dây nhỏ hơn thì dòng cho phép thấp hơn. Cần đo dòng khởi động của ba tải để chọn cỡ dây.

## 5. Nguy cơ cắm nhầm cổng

Không cổng ngoài nào cắm ngược được. Một số cổng cùng loại vẫn có thể bị cắm lẫn:

| Cắm lẫn | Hậu quả | Cách xử lý |
|---|---|---|
| Dây cảm biến với dây tải | Không cắm được vì XH và VH khác cỡ | Đã loại trừ bằng thiết kế |
| J1 pH với J2 TDS | Số đo sai. Điện áp vào STM32 vẫn dưới 3,3 V vì cả hai cổng đều có chia áp, với điều kiện module ra không quá 5,25 V | In tên cổng và dán nhãn dây. Khi làm PCB, cân nhắc đổi J1 sang XH 4 chân để không cắm lẫn được, xem [biên bản rà soát](review.md#7-để-lại-cho-pcb-ở-sprint-2) |
| J7 máy cho ăn với J5 hoặc J6 | Nếu cắm được, motor sẽ bỏ qua timer tự ngắt và có thể xả cám liên tục | J7 dùng XT30, khác hẳn họ VH. Thử ghép hai loại khi nhận hàng để chắc chắn không cắm được |
| J5 bơm với J6 sục khí | Bơm và sục khí chạy đổi chỗ cho nhau | In tên cổng và dán nhãn dây |
| J10 với J11 | Không ảnh hưởng nếu hai adapter cùng loại 5 V 3 A | Dán nhãn MẠCH và TẢI |

Jack tròn không chặn được adapter sai điện áp hoặc sai cực. Chỉ dùng adapter 5 V có cực dương ở lõi giữa.

## 6. Số lượng cần mua

| Món | Số lượng | Dùng cho |
|---|---:|---|
| Cặp XH 2 chân | 1 | J3 |
| Cặp XH 3 chân | 2 | J1, J2 |
| Cặp XH 4 chân | 1 | J4 |
| Cặp VH 2 chân | 2 | J5, J6 |
| Cặp XT30 (XT30UPB-F và XT30U-M) | 1 | J7 |
| Jack DC PJ-102AH hoặc tương đương | 2 | J10, J11 |
| Hàng chân cái 1 × 20 | 2 | J20, J21 |
| Hàng chân cái 1 × 22 | 2 | J22, J23 |
| Hàng chân đực 1 × 3 | 3 | J30, J31, J32 |
| Cầu đấu bắt vít 2 chân | 3 | J33, J34, J35 |

Hàng tương thích XH hoặc VH dùng được nếu đúng bước chân, số chân và có vỏ chống cắm ngược.

Mẫu thử trên bo đục lỗ có thể dùng loại nối dây:

| Cổng | Mẫu thử | Khi làm PCB |
|---|---|---|
| J1–J4 | Cặp dây XH bấm sẵn hai đầu | Đế B2B, B3B, B4B-XH-A |
| J7 | Cặp XT30U hàn dây, đầu cái nằm phía bo | XT30UPB-F |
| J10, J11 | Jack DC cái 5,5 × 2,1 mm dạng domino, chịu ít nhất 3 A | PJ-102AH |

## 7. Đối chiếu yêu cầu

| Yêu cầu | Cách đáp ứng |
|---|---|
| Đúng 4 cổng cảm biến và 3 cổng tải (CON-HW-001) | J1–J4 và J5–J7 |
| Cổng cảm biến và tải dùng đầu phân cực (CON-HW-002) | XH, VH và XT30 |
| Cổng pH dùng đầu 3 hoặc 4 chân (HW-001) | J1 có 3 chân |
| Ghi mã linh kiện cho đầu cắm ngoài (OOP-10) | Mục 1 và 2 |

## 8. Footprint KiCad cho bước làm PCB

Chỉ dùng ở Sprint 2. Sơ đồ nguyên lý của OOP-10 chưa cần gán footprint.

| Cổng | Footprint có sẵn trong KiCad |
|---|---|
| J3 | `Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical` |
| J1, J2 | `Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical` |
| J4 | `Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical` |
| J5, J6 | `Connector_JST:JST_VH_B2P-VH_1x02_P3.96mm_Vertical` |
| J7 | `Connector_AMASS:AMASS_XT30UPB-F_1x02_P5.0mm_Vertical` |
| J10, J11 | `Connector_BarrelJack:BarrelJack_CUI_PJ-102AH_Horizontal` |

## 9. Nguồn

- Họ VH, mã B2P-VH, VHR-2N, cỡ dây của SVH-21T-P1.1 và SVH-41T-P1.1, mức 10 A: [tài liệu JST VH](https://www.jst-mfg.com/product/pdf/eng/eVH.pdf).
- XT30: [hướng dẫn Amass XT30U](https://www.rotorama.com/assets/docs/b44c1efac18d74bc06d6cbcc02bbcd47/45426-1/manual-xt30u-en.pdf) về chiều cắm, [Pimoroni](https://shop.pimoroni.com/products/amass-xt30-connector) về mức 15 A, thư viện `Connector_AMASS` của KiCad về thứ tự cực.
- PJ-102AH: [datasheet Same Sky](https://www.sameskydevices.com/product/resource/pj-102ah.pdf).
- Vỏ XHP-2, XHP-3, XHP-4 và chân SXH-001T-P0.6: [tài liệu dây XH](https://www.farnell.com/datasheets/4803921.pdf).
- Mã B2B-XH-A, B3B-XH-A, B4B-XH-A: thư viện `Connector_JST` của KiCad.
- Mức 3 A của họ XH: [trang JST XH của DigiKey](https://www.digikey.com/en/product-highlight/j/jst/xh-series-connectors).
