# OOP-74: nghiệm thu pipeline Jenkins và SonarQube

Ba lượt chạy trên Jenkins ngày 02/01/2027, nhánh `sprint-3`, commit `837c807`.

| Lượt | Mục đích | Kết quả | Bằng chứng |
| --- | --- | --- | --- |
| #16 | Chạy bình thường | Đạt tới deploy. Smoke test 8/8 trên hệ thống tạm, 7/7 sau deploy | [ảnh](01-luot-16-dat.png), [log](luot-16-binh-thuong.txt) |
| #17 | Cố ý hỏng unit test | Dừng ở 5c, không đóng gói, không deploy | [ảnh](02-luot-17-hong-unit-test.png), [log](luot-17-hong-unit-test.txt) |
| #20 | Cố ý hỏng smoke test | Bước 9 hỏng, tự quay về `837c807`, bản dùng thử vẫn chạy | [bước 9](03-luot-20-hong-smoke-test.png), [quay lui](04-luot-20-da-quay-lui.png), [web sau quay lui](05-ban-dung-thu-sau-quay-lui.png), [log](luot-20-hong-smoke-test.txt) |

Lượt #20 chạy lại từ #18 và ghim về `837c807`, vì lúc đó `sprint-3` có `SensorMaskCombinationTest.java` (OOP-63) cần code OOP-41 chưa đồng bộ.

Ba lượt này chạy trước khi sửa `tests/ci` theo góp ý ở PR #33.

SonarQube, lượt quét cùng ngày, cổng chất lượng đều đạt:

| Dự án | Bao phủ | Trùng lặp | Vấn đề | Ảnh |
| --- | --- | --- | --- | --- |
| `aquacare-java` | 4,1% | 4,8% | 4 bảo mật, 1 bảo trì | [ảnh](06-sonarqube-java.png) |
| `aquacare-web-python` | 0% | 46,2% | 7 độ tin cậy | [ảnh](07-sonarqube-web-python.png) |
