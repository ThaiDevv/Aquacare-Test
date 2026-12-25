# OOP-34 — Kiểm thử trích ảnh theo buổi quay

Chạy từ thư mục gốc Aquacare-Test bằng Python 3.11. Nếu chưa đồng bộ [PR OOSD #37](https://github.com/ngnsusinn/aquacare-oosd/pull/37), đặt biến môi trường trỏ tới thư mục gốc của bản OOSD đã cập nhật như ví dụ PowerShell dưới đây.

```powershell
$env:AQUACARE_OOSD = "C:\du-an\aquacare-oosd"
python -m pip install -r "$env:AQUACARE_OOSD/scripts/ml/requirements.txt"
python -m unittest discover -v -s tests/sprint-2/oop-34
```

Sau khi đồng bộ, có thể dùng chính thư mục gốc Aquacare-Test làm giá trị của biến trên. Nếu bỏ biến, bộ kiểm thử tự tìm script trong repo hiện tại.

Mỗi ca tạo AVI MJPG 120 giây ở 30 fps trong thư mục tạm. Không cần tải video ngoài.

| Ca | Điều kiện đạt |
| --- | --- |
| Hai clip cùng tên | Mỗi buổi có 120 ảnh, tên mang mã buổi tự nhận hoặc truyền bằng `--session`, đúng thứ tự qua giây 100. |
| Cắt mất nửa tệp AVI | CLI trả mã 2, thông báo số ảnh đã lưu dở và không báo thành công. |

Các ca này kiểm tra công cụ trích ảnh. Chất lượng hình ảnh Tapo cần được đánh giá riêng tại bể.
