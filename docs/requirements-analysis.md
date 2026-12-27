# Tài Liệu Phân Tích Yêu Cầu Hệ Thống AquaCare

**Tên đề tài (Tiếng Việt):** AquaCare – Nền tảng IoT và Thị giác máy tính có thể cấu hình hỗ trợ giám sát, cho ăn thích ứng và quản lý thiết bị trong nuôi trồng thủy sản  
**Tên đề tài (Tiếng Anh):** AquaCare – A Configurable IoT and Computer Vision Platform for Aquaculture Monitoring, Adaptive Feeding, and Device Management  
**Phiên bản:** 1.3  
**Ngày cập nhật:** 13/12/2026  
**Quy mô thực hiện:** Nhóm 6 thành viên (`M1` – `M6`, danh sách tại [README](../README.md#7-thành-viên-nhóm)) | Thời gian hoàn thành: **8 tuần** (**8 Sprint × 1 tuần/Sprint**; Đề cương ban đầu ghi 14 tuần, đã nén theo thời lượng học phần)  
**Kiến trúc & Phương pháp:** Kiến trúc **Microservices** hướng sự kiện (DDD Bounded Contexts, Database-per-Service) & Agile Scrum chu kỳ 1 tuần (OOSD - UML)

---

## 1. Phân Tích Bài Toán & Động Lực Nghiệp Vụ (Problem Domain Analysis)

### 1.1 Bối cảnh thực tiễn
Trong nuôi trồng thủy sản, yêu cầu giám sát môi trường nước thay đổi đáng kể tùy theo mô hình canh tác và giai đoạn sinh trưởng của thủy sản:
- **Mô hình bể cá cảnh và bể ươm giống (Ornamental & Breeding Nursery Tanks):** Thường chỉ cần giám sát các chỉ số cơ bản gồm **độ pH** và **nhiệt độ nước**.
- **Mô hình ao nuôi thương phẩm hoặc hệ thống tuần hoàn (Commercial Ponds & RAS):** Đòi hỏi giám sát đầy đủ hơn, bao gồm cả **độ sạch/độ dẫn điện của nước (TDS)** và **mực nước** bên cạnh pH và nhiệt độ, đi kèm điều khiển tự động máy bơm, sục khí và máy cho ăn.

Tuy nhiên, các giải pháp thiết bị IoT thủy sản hiện có trên thị trường đang tồn tại **4 điểm nghẽn lớn (Pain Points)**:

| Mã vấn đề | Vấn đề thực tiễn (Pain Point) | Hệ quả kỹ thuật & Kinh tế | Giải pháp cốt lõi của AquaCare | Mã mục tiêu (BO) |
|-----------|-------------------------------|---------------------------|--------------------------------|------------------|
| **PP-01** | Phần cứng cố định chức năng; khi người nuôi bỏ trống cổng cảm biến, vi điều khiển vẫn đọc tín hiệu nhiễu trên kênh hở (floating ADC channels). | Phát sinh cảnh báo giả liên tục (false alarms), gây nhiễu dữ liệu lịch sử và làm rối giao diện giám sát. | Bo mạch chuẩn hóa kết hợp cơ chế **Disable cảm biến từ xa** để ngắt lấy mẫu ADC trên kênh không sử dụng. | BO-01, BO-02 |
| **PP-02** | Thay đổi ngưỡng cảnh báo hoặc tắt kênh cảm biến đòi hỏi lập trình viên nhúng chỉnh sửa mã nguồn C/C++ và nạp lại firmware trực tiếp. | Tốn chi phí thuê kỹ thuật, gây gián đoạn vận hành, tạo rào cản lớn với hộ nuôi không chuyên CNTT. | Cấu hình động hoàn toàn trên Web (ngưỡng cảnh báo, lịch vận hành, **Hide vs. Disable**) và hỗ trợ cập nhật **OTA** từ xa. | BO-01, BO-04 |
| **PP-03** | Cho ăn thủ công theo kinh nghiệm hoặc dùng máy hẹn giờ cứng nhắc, không xét đến điều kiện nước và phản xạ ăn thực tế của đàn cá. | Khi thời tiết xấu, nước không thuận lợi cho tiêu hóa hoặc cá đã no, thức ăn dư chìm xuống đáy, phân hủy sinh khí độc ($NH_3$, $H_2S$), làm ô nhiễm nước, gây bệnh cho cá và lãng phí chi phí thức ăn. | Chu trình **Cho ăn thích ứng 4 giai đoạn**: Khóa an toàn bằng bảng chân trị -> Đánh giá phản xạ đói qua Camera -> Thử mồi vi lượng (Micro-bait) -> Xả xung & ngắt sớm khi cá no. | BO-03 |
| **PP-04** | Môi trường ao nuôi ngoài trời thường có kết nối WiFi chập chờn; đồng thời thiếu công cụ cảnh báo sớm suy giảm chất lượng nước và thiếu quy trình quản lý vòng đời thiết bị sau bán hàng. | Mất dữ liệu giám sát khi rớt mạng; người nuôi phản ứng thụ động khi cá đã sốc nước; doanh nghiệp cung cấp thiết bị khó quản lý kho serial, lắp đặt và bảo hành. | Bộ đệm **Flash không bay hơi** đồng bộ khi có mạng; dự báo xu hướng bằng **Time-series ML** + trợ lý **RAG**; tích hợp **Thương mại điện tử & 5 cổng nhân sự/quản trị**. | BO-04, BO-05, BO-06 |

### 1.2 Hệ thống Mục tiêu Nghiệp vụ (Business Objectives)
- **BO-01 (Tính cấu hình linh hoạt trên phần cứng chuẩn hóa):** Triển khai một thiết kế bo mạch PCB duy nhất (STM32 + ESP32, 4 cổng cảm biến, 3 rơ-le) phục vụ đa dạng cấu hình ao nuôi thông qua phần mềm mà không cần biên dịch hay nạp lại firmware thủ công.
- **BO-02 (Loại bỏ cảnh báo giả và tối ưu trải nghiệm giám sát):** Tách biệt rõ thao tác ẩn thẻ hiển thị trên giao diện (**Hide**) và lệnh ngừng lấy mẫu phần cứng (**Disable**), để kênh đã `Disable` không sinh cảnh báo nào từ cổng cảm biến không gắn thiết bị.
- **BO-03 (Tối ưu hóa hiệu quả cho ăn và bảo vệ môi trường nước):** 100% các lần xả tự động (thích ứng, hẹn giờ) và lệnh xả tay thông thường đi qua cổng logic bảng chân trị (chạy cả trên cloud và trên STM32) và được trừ hạn mức; chu trình thích ứng còn dùng thị giác máy tính kết hợp thử mồi vi lượng để không xả khi cá không đói. Ngoại lệ duy nhất là **Cho ăn khẩn cấp**, bắt buộc xác nhận hai bước và ghi nhật ký kiểm toán.
- **BO-04 (Độ tin cậy vận hành và bảo trì từ xa):** Bảo toàn dữ liệu đo đạc trong thời gian mất kết nối mạng và cho phép nâng cấp firmware qua mạng (OTA) có cơ chế khôi phục an toàn (rollback).
- **BO-05 (Hỗ trợ ra quyết định chủ động bằng AI):** Cảnh báo sớm xu hướng suy giảm chất lượng nước bằng học máy chuỗi thời gian và tư vấn kỹ thuật theo ngữ cảnh số liệu thực tế của từng ao qua chatbot RAG.
- **BO-06 (Số hóa toàn diện chuỗi cung ứng và dịch vụ thiết bị):** Quản lý khép kín từ đặt hàng trực tuyến, quét mã đóng gói tại kho, giao lắp đặt hiện trường, xử lý phiếu bảo trì đến chăm sóc khách hàng.

---

## 2. Phân Tích Các Bên Liên Quan & Tác Nhân (Stakeholder & Actor Analysis)

Hệ thống phục vụ **6 tác nhân con người (Human Actors)** và giao tiếp với **3 tác nhân hệ thống/phần cứng bên ngoài (System/Hardware Actors)**:

### 2.1 Nhóm tác nhân con người
1. **Khách hàng / Người nuôi thủy sản (`Customer / Farmer`):**
   - *Đặc điểm:* Chủ hộ nuôi cá cảnh, trại giống hoặc trang trại cá thương phẩm; trình độ CNTT phổ thông, sử dụng cả điện thoại di động ngoài ao và máy tính tại nhà.
   - *Nhu cầu chính:* Đặt mua bộ thiết bị; tạo nhiều hồ sơ ao gắn với mã MAC bo mạch; tùy biến thẻ dashboard; ẩn thẻ hoặc tắt kênh cảm biến trống; cài đặt ngưỡng cảnh báo; xem video trực tiếp; thiết lập hạn mức và lịch cho ăn thích ứng; điều khiển bơm/sục khí/máy cho ăn; tra cứu chatbot kỹ thuật; gửi yêu cầu bảo hành và kích hoạt cập nhật OTA.
2. **Quản trị viên hệ thống (`Administrator`):**
   - *Đặc điểm:* Quản lý vận hành nền tảng và kỹ sư quản lý phát hành firmware.
   - *Nhu cầu chính:* Duyệt đơn hàng, quản lý danh mục gói sản phẩm và tồn kho số serial/MAC thiết bị, phân công công việc cho các bộ phận nhân sự, phát hành bản dựng firmware OTA mới và theo dõi báo cáo phân tích vận hành.
3. **Nhân viên kho (`Warehouse Staff`):**
   - *Đặc điểm:* Nhân sự đóng gói và kiểm soát xuất nhập kho phần cứng.
   - *Nhu cầu chính:* Xem đơn hàng đã duyệt, dùng máy quét/camera quét mã vạch (barcode/serial/MAC) của bo mạch và phụ kiện để gắn định danh thiết bị chính xác vào đơn hàng trước khi bàn giao vận chuyển.
4. **Kỹ thuật viên giao hàng & lắp đặt (`Delivery Technician`):**
   - *Đặc điểm:* Nhân sự hiện trường trực tiếp giao thiết bị và lắp đặt tủ điện, cảm biến, camera tại ao khách hàng.
   - *Nhu cầu chính:* Xem danh sách nhiệm vụ giao lắp trên thiết bị di động, xác nhận hoàn tất đấu nối phân cực, kiểm tra tín hiệu kết nối lần đầu và bàn giao nghiệm thu tại hiện trường.
5. **Kỹ thuật viên bảo trì (`Maintenance Technician`):**
   - *Đặc điểm:* Kỹ sư phần cứng/nhúng phụ trách sửa chữa và bảo hành thiết bị.
   - *Nhu cầu chính:* Tiếp nhận phiếu yêu cầu bảo trì/bảo hành, chẩn đoán tình trạng node IoT, cập nhật biên bản sửa chữa, thay thế linh kiện và đóng phiếu kỹ thuật.
6. **Nhân viên hỗ trợ khách hàng (`Support Representative`):**
   - *Đặc điểm:* Tư vấn viên chăm sóc khách hàng và hỗ trợ vận hành cấp 1 (Tier-1 Support).
   - *Nhu cầu chính:* Tiếp nhận câu hỏi, khiếu nại hoặc yêu cầu tư vấn của người nuôi, tra cứu trạng thái đơn hàng/phiếu bảo hành để phản hồi và chuyển tuyến kỹ thuật khi cần.

### 2.2 Nhóm tác nhân phần cứng và dịch vụ tích hợp
1. **Node IoT Chuẩn hóa (`AquaCare Dual-MCU Node - STM32 + ESP32`):** Thu thập 4 kênh cảm biến (pH, TDS, nhiệt độ, mực nước), điều khiển 3 rơ-le (bơm, sục khí, máy cho ăn), gửi heartbeat, lưu đệm Flash khi offline, nhận lệnh điều khiển/cấu hình qua MQTT và tải bản cập nhật OTA.
2. **Camera IP Giám sát Ao (`Overhead & Overview IP Camera`):** Cung cấp luồng video thời gian thực phục vụ xem trực tiếp trên trình duyệt qua Media Gateway và cung cấp khung hình vùng cho ăn cho dịch vụ Thị giác máy tính.
3. **Dịch vụ Thông báo Đa kênh (`Notification Channels - Web Push / Email / Messaging`):** Chuyển phát tức thời các cảnh báo vượt ngưỡng, cảnh báo dự báo ML và cảnh báo mất kết nối thiết bị tới người nuôi.

---

## 3. Phân Tích Chuyên Sâu Các Quy Tắc Nghiệp Vụ & Kỹ Thuật Cốt Lõi

### 3.1 Quy tắc Phân tách Cơ chế "Hide" và "Disable"
Đây là yêu cầu kiến trúc trọng tâm giúp giải quyết bài toán linh hoạt phần mềm trên phần cứng cố định:

| Tiêu chí so sánh | Chế độ Active (Mặc định) | Thao tác Hide (Ẩn thẻ giao diện) | Thao tác Disable (Vô hiệu hóa kênh phần cứng) |
|------------------|--------------------------|----------------------------------|-----------------------------------------------|
| **Hiển thị thẻ trên Dashboard** | Hiển thị | Ẩn khỏi bố cục chính (có thể bật lại từ bảng cấu hình widget) | Ẩn hoặc hiển thị trạng thái "Đã tắt phần cứng" tùy cấu hình UI |
| **Đọc ADC trên STM32** | Đang lấy mẫu định kỳ | **Vẫn tiếp tục lấy mẫu định kỳ** | **Ngừng hoàn toàn việc đọc ADC trên kênh đó** |
| **Truyền dữ liệu MQTT & Lưu DB** | Có truyền & lưu lịch sử | **Vẫn truyền & lưu lịch sử đầy đủ** | Không sinh bản ghi đo đạc cho kênh đã tắt |
| **Kiểm tra ngưỡng & Bắn cảnh báo** | Hoạt động theo cấu hình | **Vẫn hoạt động nếu cảnh báo đang bật** | **Tự động vô hiệu hóa kiểm tra ngưỡng** (không bắn cảnh báo giả) |
| **Lệnh mạng xuống Node IoT** | Không cần (hoặc lệnh Enable) | Không gửi lệnh dừng phần cứng (chỉ lưu cấu hình UI trên Cloud) | Gửi gói tin lệnh cấu hình MQTT xuống ESP32 -> STM32 cập nhật mặt nạ kênh (channel mask) |

### 3.2 Quy tắc Cổng An Toàn Cho Ăn Tổng Hợp Từ Bảng Chân Trị (Decoder + OR Gate Safety Interlock)
Trước **mọi** lệnh xả thức ăn — chu trình thích ứng, lệnh tay "Xả N xung" và lịch hẹn giờ (chỉ trừ Cho ăn khẩn cấp ở Mục 3.3) — hệ thống bắt buộc đánh giá tập biến điều kiện an toàn nhị phân. Để loại trừ hoàn toàn sai sót bỏ sót nhánh logic (`branching omissions`) khi lập trình câu lệnh điều kiện thủ công, hàm quyết định cho phép cho ăn $F_{\text{safe}}$ được thiết kế theo mô hình tổ hợp chuẩn tắc tuyển chính tắc (Canonical Sum-of-Minterms) tương đương kiến trúc **Bộ giải mã $n$-sang-$2^n$ kết hợp cổng OR (Decoder + OR-gate architecture)**:

- **Tập đầu vào nhị phân chuẩn hóa (5 biến trạng thái cốt lõi -> $2^5 = 32$ tổ hợp bảng chân trị vét cạn):**
  - $X_4$ (`TEMP_OK`): `1` nếu nhiệt độ nước nằm trong ngưỡng tiêu hóa an toàn $[T_{\min}, T_{\max}]$ (hoặc kênh nhiệt độ được cấu hình bỏ qua hợp lệ theo hồ sơ ao; mặc định bắt buộc bật cho cho ăn thích ứng), `0` nếu ngoài ngưỡng.
  - $X_3$ (`PH_OK`): `1` nếu độ pH nằm trong khoảng an toàn $[pH_{\min}, pH_{\max}]$, `0` nếu ngoài ngưỡng.
  - $X_2$ (`PUMP_QUIET`): `1` nếu máy bơm nước đang tắt và đã qua thời gian ổn định dòng chảy sau lần bơm gần nhất (tránh dòng nước cuốn trôi thức ăn và làm nhiễu bề mặt camera), `0` nếu máy bơm đang chạy hoặc vừa mới tắt chưa đủ thời gian tĩnh.
  - $X_1$ (`WINDOW_COOLDOWN_OK`): `1` nếu thời điểm hiện tại nằm trong khung giờ cho ăn được phép **và** đã vượt qua khoảng thời gian nghỉ bắt buộc (compulsory cooldown interval) kể từ bữa ăn trước, `0` nếu vi phạm.
  - $X_0$ (`QUOTA_OK`): `1` nếu tổng lượng thức ăn đã xả trong ngày nhỏ hơn hạn mức tối đa hằng ngày ($Q_{\text{used}} < Q_{\text{daily\_max}}$), `0` nếu đã chạm hoặc vượt hạn mức.

- **Tổng hợp và kiểm chứng vét cạn:**
  - Bộ giải mã $5\text{-to-}32$ ánh xạ vector đầu vào $(X_4, X_3, X_2, X_1, X_0)$ thành đúng một đường minterm $m_i$ ($i \in \{0..31\}$).
  - Cổng OR tổng hợp đầu ra $F_{\text{safe}} = \bigvee_{i \in \mathcal{M}_{\text{allow}}} m_i$, trong đó tập minterm được phép $\mathcal{M}_{\text{allow}}$ **phụ thuộc hồ sơ an toàn của ao**:

    | Hồ sơ | Biến "không quan tâm" | $\mathcal{M}_{\text{allow}}$ | Mặt nạ |
    |-------|-----------------------|-------------------------------|--------|
    | `FULL` (có cảm biến nhiệt độ và pH) | – | $\{m_{31}\}$ | `0x80000000` |
    | `NO_TEMP` (không lắp cảm biến nhiệt độ) | `TEMP_OK` | $\{m_{15}, m_{31}\}$ | `0x80008000` |
    | `NO_PH` (không lắp cảm biến pH) | `PH_OK` | $\{m_{23}, m_{31}\}$ | `0x80800000` |
    | `NO_TEMP_NO_PH` | `TEMP_OK`, `PH_OK` | $\{m_7, m_{15}, m_{23}, m_{31}\}$ | `0x80808080` |

  - **Luật sinh tập được phép:** một minterm được phép khi mọi biến bắt buộc của hồ sơ bằng `1`. Ba biến `PUMP_QUIET`, `WINDOW_COOLDOWN_OK`, `QUOTA_OK` luôn bắt buộc, nên mặt nạ hợp lệ luôn nằm trong `0x80808080` (bất biến `CON-ARCH-002`).
  - **Vì sao cần nhiều hồ sơ:** nếu chỉ có $\{m_{31}\}$ thì hàm $F_{\text{safe}}$ chỉ là phép AND 5 đầu vào, và ao không lắp cảm biến nhiệt độ hoặc pH sẽ không bao giờ tự cho ăn được (kênh `Disable` làm biến luôn bằng `0`). Với nhiều hồ sơ, cổng OR thật sự gộp nhiều minterm, và bài kiểm thử vét cạn $4 \times 32 = 128$ dòng kiểm được điều có nghĩa: cùng một tổ hợp ($m_{15}$) bị chặn ở hồ sơ `FULL` nhưng được phép ở hồ sơ `NO_TEMP`.
  - **Đổi hồ sơ là thao tác nhạy cảm:** chỉ xảy ra khi người dùng `Disable` kênh `TEMP`/`PH` và xác nhận hộp thoại cảnh báo; được ghi nhật ký kiểm toán. Mất dữ liệu cảm biến **không** làm đổi hồ sơ (biến vẫn bắt buộc, bị gán `0`, lệnh bị chặn).

- **Hai nơi thực thi, một bảng chân trị:** Cùng mặt nạ minterm 32 bit được dùng ở `svc-feeding-vision` (trên cloud) và ở firmware STM32 (khóa an toàn cục bộ `FR-DEV-004`). Bản trên STM32 dùng số đo tại chỗ, nên vẫn chặn được lệnh sai khi cloud lỗi, khi lệnh MQTT bị giao lặp hoặc khi bo mạch tự chạy lịch hẹn giờ lúc mất mạng.

### 3.3 Quy trình Cho Ăn Thích Ứng 4 Giai Đoạn Khép Kín
1. **Giai đoạn 1 – Kiểm tra khóa liên động & hạn mức (`Safety Interlock & Quota Gate`):** Đánh giá bảng chân trị $F_{\text{safe}}$. Nếu $F_{\text{safe}} = 0$, từ chối chu trình và ghi nhật ký lý do chặn (mã minterm).
2. **Giai đoạn 2 – Đánh giá phản xạ đói qua thị giác (`Vision Hunger Reflex Assessment`):** Camera thẳng đứng phân tích chuỗi khung hình trong cửa sổ thời gian $\Delta t_{\text{observe}}$ để đo mật độ đàn cá (schooling density) tại vùng cho ăn và đếm số viên thức ăn có sẵn dưới đáy để làm mức nền. Nếu chỉ số đói đạt ngưỡng -> sang Giai đoạn 3.
3. **Giai đoạn 3 – Xác thực bằng mồi thử vi lượng (`Micro-bait Verification`):** Nhả một xung cực ngắn gồm vài viên thức ăn thử và quan sát phản ứng đớp mồi trong cửa sổ $\Delta t_{\text{bait}}$.
   - Nếu cá vẫn tụ tại vùng ăn và số viên mồi còn lại không vượt ngưỡng -> Xác nhận cá thực sự đói -> sang Giai đoạn 4.
   - Nếu cá thờ ơ hoặc viên mồi còn nằm dưới đáy vùng ăn vượt ngưỡng -> **Hủy ngay lập tức (`Abort`)** để tránh ô nhiễm nước và đánh dấu chống lặp nhờ thời gian chờ.
4. **Giai đoạn 4 – Xả khẩu phần theo xung & Ngắt sớm khi no (`Pulsed Dispensing & Early Satiation Shutoff`):** Xả từng đợt ngắn xen kẽ khoảng dừng quan sát. Chu trình kết thúc khi đạt một trong các điều kiện dừng: (a) Đàn cá tản ra khỏi vùng cho ăn, (b) Phát hiện viên thức ăn dư tích tụ dưới đáy vùng ăn vượt ngưỡng, (c) Chạm hạn mức khẩu phần bữa/ngày, (d) Có lệnh dừng khẩn cấp/biến động thông số an toàn, hoặc (e) Mất hình camera hoặc không nhìn thấy đáy vùng ăn (`CAMERA_ERROR`).

**Ba nguồn lệnh xả khác ngoài chu trình thích ứng:**
| Nguồn lệnh | Qua bảng chân trị? | Trừ hạn mức? | Qua camera? | Ghi chú |
|------------|:------------------:|:------------:|:-----------:|---------|
| Lệnh tay "Xả N xung" (`MANUAL`) | Có | Có | Không | Bị chặn thì hiển thị lý do (mã minterm). |
| Lịch hẹn giờ cho ăn (`TIMER`) | Có | Có | Không | Lúc mất mạng, bo mạch chỉ tự chạy nếu khóa cục bộ cho phép. |
| Cho ăn khẩn cấp (`EMERGENCY`) | **Không** | Vẫn cộng vào lượng đã dùng | Không | Nút đỏ riêng, xác nhận 2 bước (nhập lại mật khẩu), ghi nhật ký kiểm toán, tối đa `emergency_max_pulses` xung mỗi lệnh. |

### 3.4 Cơ chế Bền Bỉ Mạng (Offline Flash Buffering) & OTA An Toàn
- **Heartbeat & Phát hiện mất kết nối:** ESP32 phát gói tin `heartbeat` định kỳ lên Cloud. Nếu quá ngưỡng timeout không nhận được heartbeat, Backend chuyển trạng thái thiết bị sang `OFFLINE` và gửi cảnh báo cho người nuôi.
- **Lưu đệm Flash ngoại tuyến:** Khi mất kết nối WiFi/MQTT, các bản ghi đo đạc kèm dấu thời gian (timestamp) được ghi tuần tự vào vùng bộ nhớ Flash không bay hơi dạng vòng (ring buffer / wear-aware log). Khi kết nối phục hồi, ESP32 đẩy (batch sync) các bản ghi tồn đọng lên Cloud theo đúng thứ tự thời gian để lấp đầy biểu đồ lịch sử mà không mất dữ liệu.
- **OTA Dual-Partition & Rollback:** Hệ thống quản lý phân vùng firmware A/B (và cơ chế nạp chéo từ ESP32 sang STM32 nếu bản cập nhật nhắm tới MCU thu thập). Trước khi kích hoạt bản mới, thiết bị kiểm tra chữ ký/mã băm toàn vẹn (SHA-256/signature); nếu khởi động thất bại hoặc không qua bước tự kiểm tra (self-test), bootloader tự động quay lui (rollback) về phiên bản ổn định trước đó.

---

## 4. Phân Rã Kiến Trúc Microservices & Ngữ Cảnh Giới Hạn (DDD Bounded Contexts)

Để đáp ứng chuẩn **Kiến trúc Vi dịch vụ (Microservices Architecture)** — đảm bảo khả năng triển khai container độc lập, cô lập lỗi (fault isolation), mở rộng ngang theo tải và cho phép 6 thành viên phát triển song song ở tốc độ **1 tuần/Sprint** mà không xung đột mã nguồn — phần mềm đám mây của AquaCare được phân rã theo **Domain-Driven Design (DDD)** thành **01 lớp Cổng & Bus sự kiện**, **07 Microservices độc lập dữ liệu (Database/Schema-per-Service)** và **01 phân hệ Nhúng biên**:

### 4.1 Lớp Điều Phối Giao Tiếp (`Gateway & Asynchronous Messaging Layer`)
- **API Gateway (`api-gateway`, Kong):** Điểm truy cập duy nhất (Single Entry Point) cho ứng dụng React/TypeScript (6 cổng vai trò); đảm nhiệm kiểm chữ ký JWT do `svc-identity` cấp, định tuyến REST/WebSocket tới từng microservice, giới hạn tốc độ (Rate Limiting), ngắt mạch bảo vệ (Circuit Breaking) và gắn mã vết `X-Correlation-ID`.
- **Trục Sự kiện Miền & MQTT Broker (`event-bus` & `mqtt-broker`):** `mqtt-broker` (Mosquitto) duy trì kênh MQTTS độ trễ dưới 1 giây với các bo mạch ESP32, ACL chỉ cho `svc-iot-device` publish lệnh; `event-bus` (RabbitMQ) truyền phát các sự kiện nghiệp vụ giữa 7 microservices theo mẫu **Transactional Outbox** và **Choreography Saga**, loại bỏ hoàn toàn truy vấn SQL xuyên dịch vụ.

### 4.2 Bảy Dịch Vụ Vi Mô Miền Nghiệp Vụ (`7 Core Domain Microservices`)
1. **`svc-identity` (`Identity & Access Microservice` – sở hữu `identity_schema`):** Quản lý tài khoản, băm mật khẩu Argon2id, tự phát hành/làm mới JWT (RS256) và token xác nhận lại `step_up` cho thao tác nhạy cảm, định nghĩa 6 vai trò (`Customer`, `Admin`, `Warehouse`, `Delivery`, `Maintenance`, `Support`) và ghi nhật ký kiểm toán (`Audit Logs`) từ sự kiện `SensitiveActionPerformed`. Không dùng Supabase Auth.
2. **`svc-pond-config` (`Pond & Dashboard Configuration Microservice` – sở hữu `pond_config_schema`):** Quản lý đa hồ sơ ao nuôi, gắn kết 1-1 địa chỉ MAC (đối chiếu qua bản chiếu sự kiện thiết bị hợp lệ), lưu bố cục thẻ widget động, tách biệt trạng thái `isHidden` (ẩn UI) với `isSamplingEnabled` (bật/tắt ADC phần cứng) và **lưu** cấu hình ngưỡng cảnh báo (không tự so ngưỡng); phát sự kiện `SensorMaskChangedEvent` và `ThresholdUpdatedEvent`.
3. **`svc-iot-device` (`IoT Telemetry, Device Control & OTA Microservice` – sở hữu `iot_device_schema`):** Thu nhận luồng telemetry & heartbeat từ `mqtt-broker`, đồng bộ bù dữ liệu từ bộ đệm Flash ngoại tuyến theo cơ chế lũy đẳng (*idempotent ingestion*), **so ngưỡng** từng bản ghi với bản sao ngưỡng nhận từ `ThresholdUpdatedEvent` rồi phát `ThresholdBreachedEvent`, đẩy số liệu trực tiếp lên trình duyệt qua WebSocket do `api-gateway` proxy, là **service duy nhất** gửi lệnh xuống phần cứng (rơ-le, mặt nạ `Disable`, xung cho ăn từ `FeedPulseRequested`), đồng thời quản lý kho nhị phân & tiến trình cập nhật Secure OTA.
4. **`svc-feeding-vision` (`Adaptive Feeding & Vision Microservice` – sở hữu `feeding_vision_schema`):** Tích hợp Media Streaming Gateway (RTSP -> WebRTC/LL-HLS), thực thi cổng khóa an toàn tổng hợp từ bảng chân trị **Decoder + OR gate** ($2^5 = 32$ tổ hợp), chạy suy luận Object Detection (đàn cá & viên thức ăn) trên máy chủ AI, điều phối máy trạng thái Cho ăn thích ứng 4 giai đoạn (*Micro-bait* & xả xung ngắt sớm), xử lý lệnh tay/hẹn giờ cho ăn qua cổng an toàn và lệnh Cho ăn khẩn cấp. Service này không kết nối MQTT; mọi xung được gửi bằng sự kiện `FeedPulseRequested` qua `svc-iot-device`.
5. **`svc-ai-rag` (`Time-Series ML & RAG Assistant Microservice` – sở hữu `ai_rag_schema` với `pgvector`):** Tiêu thụ sự kiện `TelemetryIngestedEvent` để chạy mô hình dự báo sớm suy giảm chất lượng nước; vận hành trợ lý kỹ thuật RAG truy vấn kho vector SOPs và gọi API nội bộ sang `svc-iot-device` (kèm Circuit Breaker/Cache) để tiêm snapshot thông số hiện thời của ao vào hội thoại.
6. **`svc-commerce-ops` (`E-Commerce, Inventory & Staff Workflow Microservice` – sở hữu `commerce_ops_schema`):** Quản lý Storefront đặt mua gói thiết bị, kho định danh Serial/MAC, quy trình quét mã vạch đóng gói tại kho, nhiệm vụ giao lắp hiện trường, phiếu bảo trì/bảo hành, cổng CSKH và Analytics quản trị; phát chuỗi sự kiện Saga (`OrderApprovedEvent` -> `SerialPackedEvent` -> `DeviceInstalledEvent`) sang `svc-pond-config` và `svc-notification`.
7. **`svc-notification` (`Multi-Channel Notification Microservice` – sở hữu `notification_schema`):** Chỉ tiêu thụ sự kiện cảnh báo đã được quyết định ở nơi khác (`ThresholdBreachedEvent` từ `svc-iot-device`, `WaterTrendWarningEvent` từ `svc-ai-rag`, không tự so ngưỡng), sự kiện mất heartbeat thiết bị và cập nhật đơn hàng/bảo hành để gửi Web Push, Email và Messaging kèm chống bão thông báo (deduplication), Retry Exponential Backoff và hàng đợi thư chết (Dead-Letter Queue - DLQ).

### 4.3 Phân Hệ Phần Mềm Nhúng Tầng Biên (`Dual-MCU Edge Firmware - STM32 & ESP32`)
- Trình điều khiển 4 cảm biến & 3 rơ-le (có `hardware pulse timeout`) và **khóa an toàn cục bộ cho máy cho ăn** (chống lệnh lặp, chạy lại bảng chân trị bằng số đo tại chỗ, đếm xung trong ngày) trên STM32, quản lý mặt nạ kênh ADC động, giao tiếp UART/SPI kiểm tra CRC với ESP32, truyền thông MQTTS, bộ đệm vòng Flash không bay hơi (`>= 72h`) và trình nạp Dual-bank OTA có Rollback trên ESP32.

---

## 5. Danh Mục User Stories Chuẩn INVEST Theo Vai Trò

| Mã US | Vai trò | Nội dung User Story (Như một... Tôi muốn... Để...) | Độ ưu tiên (MoSCoW) | Liên kết FR |
|-------|---------|---------------------------------------------------|---------------------|-------------|
| **US-01** | Người nuôi | Như một người nuôi có nhiều bể/ao, tôi muốn tạo nhiều hồ sơ ao và gắn mỗi ao với một bo mạch qua địa chỉ MAC để quản lý tập trung trên một tài khoản duy nhất. | Must | FR-POND-001 |
| **US-02** | Người nuôi | Như một người nuôi, tôi muốn thêm, xóa, đổi kích thước và kéo thả vị trí các thẻ chỉ số cảm biến và nút điều khiển thiết bị để bố cục bảng điều khiển phù hợp với thói quen quan sát. | Must | FR-POND-002 |
| **US-03** | Người nuôi | Như một người nuôi bể ươm chỉ dùng cảm biến pH và nhiệt độ, tôi muốn vô hiệu hóa (Disable) cổng TDS và mực nước ngay trên web để vi điều khiển ngừng đọc kênh trống và không báo động giả mà không cần nạp lại firmware. | Must | FR-POND-003 |
| **US-04** | Người nuôi | Như một người nuôi muốn giao diện gọn gàng nhưng vẫn cần an toàn ngầm, tôi muốn ẩn (Hide) một thẻ chỉ số khỏi màn hình chính trong khi thiết bị vẫn tiếp tục đo và gửi cảnh báo nếu vượt ngưỡng. | Must | FR-POND-003 |
| **US-05** | Người nuôi | Như một người nuôi, tôi muốn cài đặt ngưỡng an toàn và kênh nhận thông báo riêng cho từng thông số nước để nhận cảnh báo tức thời qua web, email hoặc tin nhắn khi nước xấu đi. | Must | FR-POND-004, FR-MON-002 |
| **US-06** | Người nuôi | Như một người nuôi, tôi muốn xem số liệu thời gian thực, trạng thái kết nối thiết bị và biểu đồ lịch sử của pH, TDS, nhiệt độ, mực nước để theo dõi biến động môi trường ao. | Must | FR-MON-001 |
| **US-07** | Người nuôi | Như một người nuôi, tôi muốn nhận cảnh báo sớm từ mô hình học máy khi xu hướng chất lượng nước đang xấu dần trước khi chạm ngưỡng nguy hiểm để kịp thời xử lý phòng ngừa. | Should | FR-MON-003 |
| **US-08** | Người nuôi | Như một người nuôi gặp sự cố nước đục hoặc pH biến động, tôi muốn hỏi chatbot kỹ thuật và được chatbot tự động đọc thông số ao hiện tại để tư vấn hướng xử lý chuẩn SOP. | Should | FR-MON-004 |
| **US-09** | Người nuôi | Như một người nuôi cá thương phẩm, tôi muốn cấu hình hạn mức thức ăn ngày, khung giờ cho ăn, thời gian nghỉ giữa các bữa và khoanh vùng ăn trên hình camera để kiểm soát chi phí thức ăn chặt chẽ và dùng được chế độ thích ứng cho từng ao. | Must | FR-FEED-001 |
| **US-10** | Người nuôi | Như một người nuôi, tôi muốn hệ thống tự động kiểm tra an toàn nước, quan sát độ đói của cá qua camera, nhả mồi thử vi lượng và tự ngắt khi cá no để không còn thức ăn dư làm bẩn nước. | Must | FR-FEED-002, FR-FEED-003, FR-FEED-004 |
| **US-11** | Người nuôi | Như một người nuôi ở xa trại, tôi muốn xem luồng video trực tiếp độ trễ thấp từ camera ao ngay trên trình duyệt web để kiểm tra tình trạng thực tế bất cứ lúc nào. | Must | FR-FEED-005 |
| **US-12** | Người nuôi | Như một người nuôi, tôi muốn bật/tắt máy bơm, máy sục khí thủ công hoặc hẹn giờ, và xả máy cho ăn theo số xung hoặc theo lịch (vẫn qua cổng an toàn), rồi thấy ngay trạng thái chạy thực tế hoặc lý do bị chặn trên giao diện. | Must | FR-DEV-001, FR-DEV-004 |
| **US-13** | Người nuôi | Như một người nuôi ở khu vực mạng chập chờn, tôi muốn thiết bị tự lưu dữ liệu đo vào bộ nhớ trong khi mất WiFi và đồng bộ lại lên biểu đồ khi có mạng trở lại để không bị đứt quãng lịch sử. | Must | FR-DEV-002 |
| **US-14** | Người nuôi | Như một người nuôi, tôi muốn nhấn cập nhật firmware mới cho bo mạch ngay trên ứng dụng web với cơ chế tự khôi phục nếu lỗi để không phải tháo lắp tủ điện ngoài ao. | Should | FR-DEV-003 |
| **US-15** | Khách hàng | Như một khách hàng, tôi muốn xem các gói thiết bị AquaCare, đặt mua trực tuyến và gửi phiếu yêu cầu bảo trì/bảo hành khi thiết bị gặp trục trặc. | Must | FR-COM-001, FR-COM-002 |
| **US-16** | Nhân viên kho | Như một nhân viên kho, tôi muốn quét mã vạch/serial thiết bị đối chiếu với đơn hàng khi đóng gói để đảm bảo xuất đúng phần cứng và liên kết đúng mã MAC vào kho xuất. | Must | FR-OPS-001 |
| **US-17** | Kỹ thuật viên giao lắp | Như một kỹ thuật viên giao hàng, tôi muốn xem danh sách nhiệm vụ lắp đặt hiện trường và cập nhật biên bản hoàn thành lắp đặt trên cổng công việc của mình. | Must | FR-OPS-002 |
| **US-18** | Kỹ thuật viên bảo trì | Như một kỹ thuật viên bảo trì, tôi muốn tiếp nhận phiếu sửa chữa và ghi nhật ký chẩn đoán, khắc phục kỹ thuật để theo dõi lịch sử bảo hành của từng thiết bị. | Must | FR-OPS-003 |
| **US-19** | Nhân viên CSKH | Như một nhân viên hỗ trợ, tôi muốn quản lý và phản hồi các yêu cầu tư vấn của khách hàng trên giao diện chuyên biệt để nâng cao chất lượng dịch vụ. | Should | FR-OPS-004 |
| **US-20** | Quản trị viên | Như một quản trị viên, tôi muốn duyệt đơn hàng, quản lý tồn kho serial thiết bị, phát hành bản firmware OTA, phân công nhân sự và xem báo cáo vận hành tổng thể. | Must | FR-ADM-001, FR-DEV-003 |
| **US-21** | Người nuôi | Như một người nuôi gặp tình huống khẩn cấp (lỡ bữa do mất điện, cần cho ăn thức ăn trộn thuốc), tôi muốn cho ăn ngay cả khi cổng an toàn đang chặn, sau khi xác nhận hai bước, để xử lý kịp thời mà vẫn có nhật ký truy lại. | Must | FR-FEED-006 |

---

## 6. Phân Tích Rủi Ro Kỹ Thuật & Biện Pháp Giảm Thiểu

| Mã rủi ro | Mô tả rủi ro kỹ thuật / vận hành | Mức độ ảnh hưởng | Chiến lược thiết kế giảm thiểu trong SRS |
|-----------|----------------------------------|------------------|------------------------------------------|
| **RSK-01** | Bóng nắng mặt nước, gợn sóng khi bơm/sục khí làm nhiễu mô hình thị giác nhận diện cá và viên thức ăn. | Cao | Khóa liên động bảng chân trị kiểm tra trạng thái tĩnh của máy bơm (`PUMP_QUIET`) trước khi đánh giá thị giác; kết hợp bước **thử mồi vi lượng (micro-bait)** để xác thực hành vi đớp mồi thay vì chỉ dựa vào mật độ ảnh tĩnh. |
| **RSK-02** | Xung lý luận AI nặng (Object Detection / Time-series ML) gây nghẽn vi điều khiển hoặc làm chậm lệnh điều khiển rơ-le. | Cao | Tách tải kiến trúc: toàn bộ suy luận CV và ML chạy trên cụm máy chủ chuyên dụng (Dedicated Inference Server); STM32/ESP32 chỉ đảm nhiệm điều khiển thời gian thực và giao thức MQTT nhẹ với độ trễ dưới 1 giây. |
| **RSK-03** | Mất điện hoặc đứt mạng giữa quá trình nạp Firmware OTA làm hỏng thiết bị ngoài ao ("brick" node). | Rất cao | Bắt buộc kiến trúc phân vùng kép (Dual-bank OTA), xác thực mã băm toàn vẹn trước khi chuyển phân vùng boot và tự động rollback về bản firmware cũ nếu self-test thất bại. |
| **RSK-04** | Bộ nhớ Flash nội bộ bị đầy hoặc hao mòn (flash wear) khi mất mạng kéo dài nhiều ngày. | Trung bình | Tổ chức cấu trúc vòng (circular ring buffer) trên hệ thống file nhẹ (LittleFS/SPIFFS), nén bản ghi nhị phân gọn nhẹ và ghi theo chu kỳ tối ưu tuổi thọ ô nhớ. |
| **RSK-05** | Đấu nối nhầm dây cảm biến hoặc nguồn rơ-le ngoài thực địa gây chập cháy bo mạch. | Cao | Chuẩn hóa đầu cắm phân cực (polarized connectors) chống cắm ngược cho toàn bộ 4 cổng cảm biến và 3 cổng rơ-le, đi kèm tài liệu sơ đồ chân an toàn. |
| **RSK-06** | Lỗi dây chuyền (cascading failure) hoặc bất nhất dữ liệu giữa các Microservices khi một dịch vụ bị chậm/khởi động lại. | Cao | Cô lập dữ liệu **Database/Schema-per-Service**, giao tiếp bất đồng bộ qua Event Bus với **Transactional Outbox / Saga**, áp dụng **Circuit Breaker**, **Idempotency Key** và **Dead-Letter Queue (DLQ)** để bảo vệ tuyệt đối luồng IoT thời gian thực. |
| **RSK-07** | Lỗi phần mềm trên cloud, lệnh MQTT bị giao lặp (QoS 1) hoặc lệnh publish trái phép làm máy cho ăn xả sai. | Rất cao | Chỉ `svc-iot-device` được publish lệnh (ACL Mosquitto); STM32 chạy lại bảng chân trị bằng số đo tại chỗ, chống lặp theo `command_id`, đếm xung ngày và ngắt xung bằng timer phần cứng (`FR-DEV-004`). |

---

## 7. Lộ Trình Triển Khai 8 Tuần Theo Chu Kỳ Sprint 1 Tuần (8 Sprint × 1 Tuần)

Dự án được thực hiện bởi đội ngũ **6 thành viên (`M1` – `M6`)** trong tổng thời gian **8 tuần**, chia thành **8 Sprint ngắn hạn (mỗi Sprint kéo dài đúng 1 tuần)** để phù hợp hoàn hảo với kiến trúc **Microservices** — mỗi tuần đều đóng gói, kiểm thử hợp đồng API/Event (Contract Testing) và bàn giao các container dịch vụ/firmware chạy độc lập. Chi tiết phân rã công việc và phân quyền trách nhiệm được đặc tả tại [WBS.md](./WBS.md) và [RACI-matrix.md](./RACI-matrix.md):

1. **Sprint 1 (Tuần 1) – Đặc tả SRS, Kiến trúc Microservices, Thiết kế PCB & Mua vật tư (`MS-01`):** Đặt mua linh kiện, camera, bể và cá thí nghiệm; chốt SRS v1.3, ranh giới 7 Microservices + API Gateway + Event Bus, hợp đồng OpenAPI/AsyncAPI, lược đồ cô lập Schema-per-Service trên PostgreSQL/Supabase và hoàn thiện bản vẽ PCB Dual-MCU (STM32 + ESP32) với đầu cắm phân cực.
2. **Sprint 2 (Tuần 2) – Hạ tầng Container/Gateway, `svc-identity`, Khởi tạo `svc-pond-config` & Hàn lắp PCB Mẫu (`MS-02`):** Dựng Docker Compose, API Gateway, MQTT Broker & Event Bus; hoàn tất `svc-identity` (JWT/RBAC 6 vai trò) và quản lý đa hồ sơ ao gắn MAC; lắp ráp bo mạch phần cứng mẫu; thu thập dữ liệu ảnh cá/cám và tài liệu SOP ban đầu.
3. **Sprint 3 (Tuần 3) – Firmware Cốt lõi, `svc-iot-device` & Card Dashboard `Hide/Disable` (`MS-03`):** Lập trình STM32 đọc 4 cảm biến & 3 rơ-le, lệnh `Disable` kênh ADC từ xa, ESP32 MQTTS + bộ đệm Flash `>= 72h`; triển khai `svc-iot-device` (ingestion + đồng bộ bù idempotent) và giao diện Card-based Dashboard kéo thả với cơ chế kép `Hide` vs `Disable`.
4. **Sprint 4 (Tuần 4) – Secure OTA Rollback, Live Video WebRTC, `svc-notification` & Storefront (`MS-04`):** Hoàn thiện Bootloader Dual-bank OTA có Rollback & API phát hành OTA; tích hợp Media Gateway phát Live Camera WebRTC `<= 2s`; triển khai `svc-notification` đa kênh bất đồng bộ (Web/Email/Messaging) kèm biểu đồ lịch sử và giao diện Storefront đặt hàng/bảo hành.
5. **Sprint 5 (Tuần 5) – Cổng Bảng Chân Trị Decoder + OR, Mô hình CV v1 & Microservice Quản trị/Kho (`MS-05`):** Tổng hợp & kiểm chứng vét cạn `32/32` bảng chân trị trong `svc-feeding-vision`, huấn luyện mô hình nhận diện cá & viên thức ăn; xây dựng `svc-commerce-ops` cho Cổng Admin (duyệt đơn, kho Serial/MAC, Analytics) và Cổng Nhân viên Kho quét mã vạch kèm phát sự kiện Saga.
6. **Sprint 6 (Tuần 6) – Cho Ăn Thích Ứng Micro-bait, `svc-ai-rag` & 3 Cổng Nhân sự Còn lại (`MS-06`):** Khép kín chu trình cho ăn 4 bước (*Micro-bait* & xả xung ngắt sớm) trên `svc-feeding-vision`; hoàn tất `svc-ai-rag` (Time-series ML dự báo nước & RAG Chatbot gọi API lấy ngữ cảnh telemetry); hoàn thiện Cổng KTV Giao lắp, KTV Bảo trì và Nhân viên CSKH.
7. **Sprint 7 (Tuần 7) – Kiểm thử Tích hợp Microservices (Contract/Resilience/E2E) & Thực nghiệm 2 Ao (`MS-07`):** Kiểm thử chịu lỗi Circuit Breaker/Fault Isolation, kiểm chứng đệm Flash 72h & Rollback OTA, hiệu chuẩn thực tế và vận hành song song **2 kịch bản ao thực nghiệm** (Hệ thống tuần hoàn RAS & Bể ươm giống phụ trợ) trên cùng nền tảng với `0` dòng sửa code.
8. **Sprint 8 (Tuần 8) – Tinh chỉnh Observability, Đóng gói Dataset & Hoàn tất Bài báo Khoa học (`MS-08`):** Hoàn thiện giám sát phân tán (Healthcheck/OpenTelemetry), xuất bản bộ dữ liệu thực nghiệm (video hành vi ăn & sensor logs), hoàn tất bản thảo bài báo khoa học và hồ sơ bảo vệ đồ án.
