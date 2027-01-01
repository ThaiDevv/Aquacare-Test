# Jenkins và SonarQube cho Aquacare-Test

Jenkins và SonarQube chạy bằng Docker trên một máy Linux, chỉ mở ở `localhost`.
Cứ 5 phút Jenkins hỏi GitHub một lần; nhánh đang chạy (`NHANH` trong `Jenkinsfile`) có commit mới thì pipeline tự chạy.

| Bước | Làm gì | Hỏng thì |
| --- | --- | --- |
| 1 | Lấy mã từ GitHub | Dừng |
| 2 | Kiểm hồ sơ ca kiểm thử | Dừng |
| 3 | Build Java và web | Dừng |
| 4 | Unit test web, unit test Java, đo bao phủ | Quét SonarQube xong rồi dừng |
| 5 | Quét SonarQube cho `aquacare-java` và `aquacare-web-python` | Cổng chất lượng chỉ báo cáo ở Sprint 3 |
| 6 | Đóng gói image, thẻ là 7 ký tự đầu của mã commit | Dừng |
| 7 | Dựng hệ thống tạm, smoke test, xóa hệ thống tạm | Dừng, lưu `nhat-ky-tam.log` |
| 8 | Sao lưu CSDL rồi deploy lên bản dùng thử | Quay lui về bản trước |
| 9 | Smoke test bản dùng thử | Quay lui về bản trước |
| 10 | Lưu `ket-qua.txt`, báo cáo test và bao phủ | |

## Cài lần đầu

Cần Docker, khoảng 20 GB đĩa và 16 GB RAM.

1. Chép `.env.example` thành `.env` trong thư mục này rồi điền đủ ba dòng. Tạo sẵn thư mục ghi ở `CI_JENKINS_HOME`.
2. Chạy `docker compose -f tests/ci/compose.yml up -d --build`.
3. Mở SonarQube ở http://localhost:9000, đổi mật khẩu admin, tạo token loại Global Analysis Token. Tạo webhook tới `http://jenkins:8080/sonarqube-webhook/`.
4. Sinh tệp mật khẩu cho bản dùng thử, để ngoài repo: `sh tests/ci/tao-env.sh ~/aquacare-ci/dung-thu.env`.
5. Mở Jenkins ở http://localhost:8090, tạo hai credential:
   - `sonar-token`, loại Secret text: token ở bước 3.
   - `aquacare-dung-thu-env`, loại Secret file: tệp ở bước 4.
6. Vào Manage Jenkins, System, thêm SonarQube server tên `SonarQube`, địa chỉ `http://sonarqube:9000`, token `sonar-token`.
7. Tạo job Pipeline tên `aquacare`, chọn Pipeline script from SCM, Git, `https://github.com/ThaiDevv/Aquacare-Test.git`, nhánh `*/sprint-3`, Script Path `tests/ci/Jenkinsfile`. Bấm Build Now một lần để Jenkins nhận lịch và tham số.

Tệp ở bước 4 chỉ sinh một lần. CSDL của bản dùng thử giữ mật khẩu từ lần chạy đầu, sinh lại tệp thì service không đăng nhập được CSDL.

## Dùng hằng ngày

- Bật: `docker compose -f tests/ci/compose.yml up -d`. Tắt: đổi `up -d` thành `stop`.
- Bản dùng thử: web http://localhost:18080, API http://localhost:18000. Tài khoản mẫu như `customer@aquacare.local`, mật khẩu là `SEED_USER_PASSWORD` trong tệp ở bước 4.
- Web gọi API qua chính địa chỉ đang mở, Nginx chuyển tiếp sang Kong cùng cụm. Nhờ vậy một image web dùng được cho cả hệ thống tạm và bản dùng thử.
- Tắt bản dùng thử khi cần RAM: `docker stop $(docker ps -q --filter name=aquacare-dung-thu)`. Lượt sau tự bật lại.
- Xem kết quả: trang của lượt build, mục Test Result và Build Artifacts.

## Diễn tập

Bấm Build with Parameters, chọn `DIEN_TAP`:

- `hong-unit-test`: thêm một test luôn hỏng. Pipeline phải dừng ở 5c, bản dùng thử giữ nguyên.
- `hong-smoke-test`: tắt `svc-notification` sau khi deploy. Bước 9 phải đỏ và bản dùng thử quay về bản trước.

Kết quả nghiệm thu Sprint 3: `docs/testing/sprint-3/oop-74/`.

Thẻ của lượt diễn tập có đuôi `-dt` kèm số lượt nên không đè lên image thật.

## Quay lui

Dữ liệu của bản dùng thử nằm ở `dung-thu/` trong `CI_JENKINS_HOME`: `lich-su` ghi tối đa 3 thẻ chạy tốt gần nhất, `sao-luu/` giữ bản sao CSDL 14 ngày. Khi bước 8 hoặc 9 hỏng, `dung-thu.sh` bật lại thẻ cuối trong `lich-su`. CSDL chỉ được khôi phục từ bản sao lưu khi cấu trúc bảng đã đổi.

## Khi sang sprint mới

Sửa `NHANH` trong `Jenkinsfile` và nhánh trong cấu hình job. Phần "mã mới" của SonarQube tính lại theo tên sprint.

## An toàn

- Không đổi `127.0.0.1` trong `compose.yml`, không mở hai cổng này ra Internet. Jenkins điều khiển được Docker của máy, ai vào được Jenkins là vào được máy.
- Mật khẩu và token chỉ để trong Jenkins Credentials và tệp `.env`, không đưa vào git, log hay ảnh.
- Chỉ build `sprint-N` và `main` của repo này, không build PR từ bản fork.
