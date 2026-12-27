# OOP-34 (S2-12) — Nguồn dữ liệu ảnh và video thử nghiệm

[Mở bộ dữ liệu trên Google Drive](https://drive.google.com/drive/folders/1_jJXVV69B98grJTEdRKDpDpUXHuIGA_m?usp=sharing)

Nhóm dùng hai video công khai từ **Pexels** để thử trích ảnh cá và viên thức ăn cho FR-FEED-003. Hai video được quay ở hai bể khác nhau. Video cám nổi chỉ dùng để thử công cụ trích ảnh. Nhóm đang tạm hoãn quay cám chìm bằng Tapo tại bể và thử hai cảnh thiếu sáng, lóa mặt nước.

| Video gốc trên Pexels | Nội dung | Tần suất lấy mẫu | Số ảnh |
| --- | --- | --- | ---: |
| [3941997 · Koi Fish in the Aquarium](https://www.pexels.com/video/koi-fish-in-the-aquarium-3941997/) | Cá bơi trong bể, nhìn từ trên xuống | 1 ảnh/giây | 14 |
| [3625177 · Feeding Koi Fish With Processed Fish Foods](https://www.pexels.com/video/feeding-koi-fish-with-processed-fish-foods-3625177/) | Cá koi tập trung ăn cám nổi | 5 ảnh/giây | 94 |

## Nội dung thư mục Drive

- Hai tệp MP4 gốc có tên bắt đầu bằng mã video Pexels tương ứng.
- `S2-12-108-frames.zip` chứa 108 ảnh JPEG chưa gán nhãn, chia theo mã video.
- `preview.jpg` tổng hợp 15 ảnh mẫu để xem nhanh cảnh cá bơi, cá ăn và vùng có viên cám.

Nhóm dùng [script trích ảnh](../../scripts/ml/extract_frames.py) để giữ nguyên độ phân giải gốc. Tên ảnh gồm mã video và thời điểm tính bằng mili giây. Ví dụ, `3625177_07000.jpg` là khung hình ở giây thứ 7 của video cá ăn cám.

Tệp ZIP trên Drive dùng tên ảnh cũ với 5 chữ số. Khi chạy lại bằng phiên bản mới, ảnh trên có tên `3625177_0007000.jpg`. Với video Tapo, tên ảnh còn có mã buổi quay ở đầu.

Xem [kế hoạch thu thập dữ liệu và hướng dẫn trích ảnh](data-plan.md) để chạy lại quy trình. Video và ảnh được lưu ngoài Git.
