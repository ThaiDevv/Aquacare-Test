# Kế hoạch thu thập ảnh cá và viên thức ăn — đợt 1

**S2-12 · OOP-34 · [FR-FEED-003](../SRS.md#fr-feed-003-đánh-giá-phản-xạ-đói-qua-camera-thẳng-đứng-và-xác-thực-bằng-mồi-thử-vi-lượng-micro-bait-verification)**
**Trạng thái** — Đã thử trích ảnh từ hai video Pexels (mục 7). Tạm hoãn buổi tự quay bằng Tapo và hai thử nghiệm thiếu sáng, lóa mặt nước. Đợt 1 chưa được nghiệm thu.

Đợt 1 cần ít nhất một buổi quay dùng được để gán nhãn. Giữ video liên tục từ lúc cá bơi bình thường đến sau khi thả mồi để nhóm có thể đối chiếu thời điểm cá tụ lại với quá trình cám chìm và các khoảng cá ngừng ăn rồi ăn tiếp. Một ảnh cá tụ đàn chưa đủ để kết luận cá đói.

## 1. Mục tiêu dữ liệu

Các con số dưới đây là mục tiêu cho bộ ảnh tích lũy qua nhiều buổi. Đợt 1 dùng để kiểm tra xem góc quay có cho phép phân biệt từng con cá và từng viên cám hay không.

| ID YOLO | Lớp | Ảnh có ít nhất một đối tượng rõ | Cách nhận diện |
| --- | --- | ---: | --- |
| 0 | `fish` | 1.000 | Từng con cá nhìn từ trên xuống, kể cả khi bơi sát nhau |
| 1 | `feed_pellet` | 500 | Từng viên cám khi chạm nước, đang chìm hoặc nằm trên đáy, phân biệt được với sỏi, bọt khí và điểm phản sáng |

Một ảnh có 5 con cá và 3 viên cám tính là một ảnh cho mỗi lớp. Không cộng hai chỉ tiêu để suy ra số ảnh duy nhất. Ghi riêng số ảnh và số hộp bao của từng lớp. Ưu tiên bổ sung cảnh thiếu ở buổi sau thay vì lấy nhiều khung hình gần như giống nhau.

**Quy ước cho bước gán nhãn sau này.** Vẽ một hộp sát phần nhìn thấy của từng đối tượng. Nếu không tách được các cá thể trong cụm, đánh dấu ảnh cần rà soát và tạm loại khỏi tập dùng để huấn luyện. Không vẽ một hộp cho cả đàn. Bóng cá, gợn nước, bọt khí và vùng lóa không phải viên cám. Bơi bình thường và tụ đàn là mô tả cảnh quay, không phải lớp YOLO.

Mỗi ảnh có một tệp `.txt` cùng tên gốc. Mỗi dòng ghi `class_id x_center y_center width height`. Tọa độ tâm tính từ góc trên trái. Chia các giá trị ngang cho chiều rộng ảnh và các giá trị dọc cho chiều cao ảnh để chuẩn hóa về [0, 1].

## 2. Checklist tại bể

- [ ] Xác nhận bể thử trong nhà, cá và loại cám chìm. Ghi mã bể và mã camera trên tem vì [hồ sơ thiết bị](../../hardware/component-selection.md#L13) đang ghi cả C200 và C222.
- [ ] Gá chắc Tapo phía trên vùng cho ăn, trục ống kính vuông góc mặt nước. Căn khung để thấy cả điểm thả trên mặt nước và đáy vùng ăn. Giữ cố định hướng nhìn trong suốt buổi. Ghi khoảng cách từ ống kính đến mặt nước và chụp lại bố trí.
- [ ] Dùng ánh sáng tán xạ từ bên cạnh. Kiểm tra vùng thả cám không bị bóng gá, mép bể hoặc phản chiếu đèn che khuất.
- [ ] Mở luồng RTSP của camera trong phần mềm ghi hình, chọn luồng chính ở độ phân giải gốc. Ghi thử 15 giây vào thư mục ngoài repo, mở lại và dừng hình ở kích thước gốc. Ghi độ phân giải và tốc độ khung hình thực tế. Không lưu địa chỉ RTSP chứa thông tin đăng nhập vào tài liệu.
- [ ] Nếu không phân biệt được viên cám, chỉnh khoảng cách hoặc lấy nét nếu thiết bị hỗ trợ, vẫn giữ trọn vùng ăn trong hình. Kiểm tra lại trước khi ghi buổi chính.

## 3. Trình tự quay

Ghi một video chính liên tục. Ghi mốc thời gian theo đồng hồ phát video, lấy lúc viên đầu tiên chạm mặt nước làm mốc thả mồi. Các thời lượng sau là gợi ý. Các cảnh có thể trùng thời gian.

| Cảnh | Cách quay | Cần thấy khi xem lại |
| --- | --- | --- |
| Cá bơi bình thường | Ghi 60 giây trước khi thả cám | Phân biệt được thân cá với nền bể và bóng cá |
| Cá tụ khi cho ăn | Thả một phần nhỏ trong khẩu phần của bữa, tiếp tục ghi ít nhất 60 giây | Thấy cá tiến về vùng ăn và thay đổi mật độ quanh điểm thả |
| Cám chìm từ mặt nước đến đáy | Theo dõi cùng một viên từ lúc chạm nước đến khi chạm đáy | Phân biệt được viên cám với bọt khí và nền đáy qua nhiều khung hình |
| Cá ăn ngắt quãng | Tiếp tục ghi khi cá ngừng ăn rồi ăn tiếp | Xác định được lúc cá dừng và quay lại ăn tại vị trí còn cám |
| Đáy bể không có cám | Ghi trước khi thả và sau bữa nếu đã hết cám | Thấy rõ đáy vùng ăn, không có cám và không bị cá hoặc vùng lóa che khuất |

Ghi đúng phản ứng quan sát được. Nếu cá không tụ hoặc cám biến mất quá nhanh để thấy rõ, ghi cảnh còn thiếu và quay bù vào bữa sau. Không thả thêm cám chỉ để đủ ảnh. Nếu viên cám bị cá che hoặc trôi khỏi khung, ghi là mất dấu. Không kết luận cá đã ăn hết khi mất dấu cám.

## 4. Thử cảnh tối và lóa

Quay riêng từng lỗi và đoạn sau khi điều chỉnh, khoảng 10–15 giây mỗi đoạn. Giữ nguyên góc máy để so sánh. Không trộn video thử lỗi vào bộ ảnh chính.

| Thử nghiệm | Cách tạo tình huống | Cách xử lý dự kiến | Kiểm tra sau xử lý |
| --- | --- | --- | --- |
| Thiếu sáng | Giảm ánh sáng phòng đến khi biên cá khó phân biệt với nền | Khôi phục đèn, bổ sung ánh sáng tán xạ bên hông, chờ phơi sáng ổn định | Dừng hình thấy lại biên cá, không bị nhòe khi cá di chuyển |
| Lóa mặt nước | Đổi hướng đèn để thấy phản chiếu trong vùng ăn | Dời đèn lệch trục camera, dùng tấm tán sáng hoặc che nguồn sáng phản chiếu | Vùng sáng không còn che đối tượng hoặc bị nhầm với viên cám |

Nếu chưa khắc phục được, giữ clip làm bằng chứng, ghi rõ phần bị che và quay lại sau khi chỉnh. Đây là thử nghiệm chất lượng hình ảnh, chưa kiểm thử chức năng tự hủy cho ăn của hệ thống.

## 5. Lưu video và chia tập

Trong thư mục chung của nhóm, tạo `AquaCare/ML/dot-01/<YYYYMMDD>_<ma-be>_<so-buoi>/`. Ví dụ tên tệp trong một buổi ghi MP4 như sau. Giữ đuôi thực tế nếu phần mềm ghi định dạng khác.

| Thư mục | Tệp |
| --- | --- |
| `raw/` | `bua-an.mp4` |
| `kiem-thu/` | `toi.mp4`, `toi-sau-chinh.mp4`, `loa.mp4`, `loa-sau-chinh.mp4` |
| `doi-chieu/` | Ảnh mẫu từng cảnh, ảnh bố trí camera và nhật ký buổi quay |

**Không đưa video vào Git.** Kiểm tra bản trên thư mục chung phát được và thành viên nhóm mở được. Chỉ ghi liên kết nội bộ và mốc thời gian vào nhật ký.

Khi trích ảnh, bắt đầu với 1 khung/giây cho đoạn bình thường và 5 khung/giây quanh lúc thả mồi. Loại ảnh trùng, nhòe hoặc không phân biệt được đối tượng. Đặt tên ảnh theo mã buổi, tên clip và thời điểm tính bằng mili giây để truy về video gốc.

Chia theo **buổi quay** với mục tiêu 70% ảnh huấn luyện, 15% ảnh xác thực và 15% ảnh kiểm thử. Mọi clip, ảnh cắt và bản tăng cường từ cùng buổi phải ở cùng một tập. Khi mới có một buổi, giữ nguyên và chưa chia. Khi có đủ buổi độc lập, kiểm tra cả hai lớp xuất hiện trong từng tập, báo cáo tỷ lệ thực tế và cố định tập kiểm thử.

## 6. Biên bản nghiệm thu đợt 1

Sao chép mẫu cho từng buổi. Ghi tên tệp và mốc phút, giây để người khác có thể kiểm tra lại.

| Thông tin | Kết quả thực tế |
| --- | --- |
| Mã buổi, ngày giờ, người quay, người kiểm tra | Chưa ghi nhận |
| Bể, loại cám, model Tapo, độ cao, bố trí đèn | Chưa ghi nhận |
| Độ phân giải, số khung/giây, thời lượng, liên kết thư mục | Chưa ghi nhận |
| Mốc chạm nước và chạm đáy của cùng một viên (phút:giây) | Chưa có mốc video |
| Ảnh mẫu đạt theo từng cảnh, cảnh cần quay bù | Chưa đánh giá |

| Cảnh chính | Link clip và khoảng thời gian (phút:giây) | Quan sát và số ảnh đạt trên 5 ảnh |
| --- | --- | --- |
| Cá bơi bình thường | Chưa có | Chưa đánh giá |
| Cá tụ khi cho ăn | Chưa có | Chưa đánh giá |
| Cám chìm từ mặt nước đến đáy | Chưa có | Chưa đánh giá |
| Cá ăn ngắt quãng (ghi mốc dừng và ăn tiếp) | Chưa có | Chưa đánh giá |
| Đáy bể không có cám | Chưa có | Chưa đánh giá |

| Thử nghiệm | Link clip trước chỉnh | Thao tác tại bể | Link clip sau chỉnh | Kết quả quan sát |
| --- | --- | --- | --- | --- |
| Thiếu sáng | Chưa có | Chưa ghi nhận | Chưa có | Chưa kiểm thử |
| Lóa mặt nước | Chưa có | Chưa ghi nhận | Chưa có | Chưa kiểm thử |

**Cách duyệt đề xuất.** Xem lại video gốc và lấy 5 khung hình khác nhau cho mỗi cảnh chính. Người kiểm tra phải chỉ ra được biên từng cá thể cần gán nhãn ở cảnh cá và từng viên ở cảnh cám trên ít nhất 4/5 ảnh mỗi cảnh. Với cảnh đáy không có cám, ít nhất 4/5 ảnh phải cho thấy rõ đáy vùng ăn và không có viên cám. Không gán nhãn `feed_pellet` cho ảnh này. Dùng video liên tục để xác nhận quá trình chìm và khoảng ngừng ăn. Ghi số đạt và lưu ảnh đối chiếu. Nếu thiếu cảnh hoặc hình quá mờ, chưa duyệt buổi đó.

Chỉ đánh dấu hoàn tất S2-12 khi có ít nhất một buổi đạt, nhóm truy cập được video và cả hai thử nghiệm lỗi đã có bằng chứng cùng cách xử lý thực tế. Gán nhãn toàn bộ, huấn luyện và phát trực tiếp lên web thuộc các sprint sau.

## 7. Thử trích ảnh từ video công khai ngày 21/12/2026

| Nguồn | Video gốc | Lấy mẫu từ khung đầu | Kết quả |
| --- | --- | --- | ---: |
| [Pexels 3941997 — cá bơi trong bể](https://www.pexels.com/video/koi-fish-in-the-aquarium-3941997/) | 1080 × 1920, 30 fps, 415 khung | Mỗi 30 khung | 14 ảnh |
| [Pexels 3625177 — cá koi ăn cám](https://www.pexels.com/video/feeding-koi-fish-with-processed-fish-foods-3625177/) | 1920 × 1080, 30 fps, 563 khung | Mỗi 6 khung | 94 ảnh |

Đã xem bảng 15 ảnh mẫu. Hàng đầu là cá bơi ở giây 1, 4, 7, 10 và 13. Góc nhìn bao quát bể nhưng vùng tối sát đáy ảnh làm mất biên một số cá. Hàng giữa là cảnh ăn ở giây 2, 4, 6, 8 và 10. Tay người che vùng ăn ở giây 2. Đến giây 8, thấy nhiều cá tập trung cạnh cám.

Hàng cuối phóng vùng ăn ở giây 3, 4,6, 5,8, 7 và 7,6. Ở giây 7, có thể phân biệt các viên nâu cạnh thân cá đỏ trắng với bọt khí có viền sáng. Khi quay thật, giữ tay ngoài vùng quan sát và kiểm tra độ rõ của viên từ lúc chạm nước đến khi chạm đáy. Bỏ qua cám còn trên tay.

108 ảnh là số tệp trích xuất trước khi lọc và gán nhãn. Hai video khác bể nên không thể so sánh mật độ đàn cá trước và sau thả mồi giữa hai clip. Giữ riêng dữ liệu thử, không tính vào chỉ tiêu của nhóm. Các vùng tối và lóa có sẵn trong clip không thay thế thử nghiệm trước và sau chỉnh đèn.

## 8. Trích ảnh bằng Python

Chạy [extract_frames.py](../../scripts/ml/extract_frames.py) từ thư mục gốc repo bằng PowerShell. Nếu môi trường Python chưa có OpenCV, chạy `python -m pip install -r scripts/ml/requirements.txt` một lần.

```powershell
$dir = "$HOME\Videos\AquaCare-Trial"
python scripts/ml/extract_frames.py "$dir\3941997.mp4" "$dir\sample\3941997" --fps 1
python scripts/ml/extract_frames.py "$dir\3625177.mp4" "$dir\sample\3625177" --fps 5
```

Với video Tapo, dùng mã riêng cho từng buổi để tránh trùng tên khi gộp ảnh. Ví dụ với bản sao cục bộ của thư mục đợt 1 trên máy Windows

```powershell
$session = "20261224_B1_01"
$buoi = "$HOME\Videos\AquaCare\ML\dot-01\$session"
python scripts/ml/extract_frames.py "$buoi\raw\bua-an.mp4" "$buoi\frames\bua-an" --session $session --fps 5
```

Với cấu trúc `<ma-buoi>/raw/<clip>`, script tự lấy mã buổi nếu bỏ qua `--session`. Với cấu trúc khác, truyền mã bằng `--session` khi xử lý nhiều buổi. Mã chỉ gồm chữ, số, dấu gạch ngang và gạch dưới. Script từ chối thư mục đầu ra đã tồn tại để tránh ghi đè.

Ảnh ở giây 7 có tên `20261224_B1_01_bua-an_0007000.jpg`. Mốc mili giây có ít nhất 7 chữ số để ảnh ở giây 100 xếp sau giây 99 khi sắp theo tên.

Nếu số khung đọc được thấp hơn số khung video khai báo quá 2 khung và quá 1%, script báo lỗi, trả mã 2 và giữ lại ảnh đã trích để kiểm tra. Tạm loại thư mục này khỏi bộ gán nhãn. Kiểm tra thời lượng và đoạn cuối của bản gốc, sao chép lại video nếu cần rồi chạy vào thư mục mới. Khi video không khai báo tổng số khung hoặc khai báo sai, phép so sánh này có thể bỏ sót lỗi hoặc báo nhầm.

`--fps` là số ảnh lấy mỗi giây trên toàn clip, mặc định là 1. Script giữ độ phân giải gốc, lấy từ khung đầu và chọn khung gần nhất với mỗi mốc. Mốc thời gian được tính từ tốc độ khung hình cố định của video. Với video có tốc độ khung hình thay đổi, mốc tính được có thể lệch thời gian phát thực tế.
