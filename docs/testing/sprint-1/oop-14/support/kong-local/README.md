# Kong local cho kiểm tra frontend 6A

Cấu hình QA bổ sung, không phải cấu hình triển khai chính thức của dự án. Dùng image `kong:3.8` đã có trên máy, chế độ DB-less. Chỉ mở proxy tại `127.0.0.1:8000`; Admin API tắt. Không cấu hình JWT trong gateway QA này.

Upstream `notification-qa-upstream` chưa có target vì chưa có backend cảnh báo trong checkout này. Không có dữ liệu alerts giả hoặc phản hồi thành công giả. Khi Kong nhận request đúng route nhưng upstream rỗng, dự kiến nhận HTTP 503. Kết quả đó chỉ xác minh client đi đến route trên gateway QA local; phần backend vẫn BLOCKED.

Chạy từ thư mục gốc workspace:

```bash
docker compose -f docs/testing/sprint-1/oop-14/support/kong-local/compose.yaml up -d --wait
docker compose -f docs/testing/sprint-1/oop-14/support/kong-local/compose.yaml ps
curl -i --max-time 5 http://localhost:8000/api/v1/alerts
```

Mở http://localhost:5173/installation, bật DevTools Network, lọc alerts, xóa các request cũ. Mở Console, chạy một lần (nếu đã khai báo biến `api`, tái sử dụng biến đó hoặc tải lại trang):

```js
var qaClient6A = await import('/src/api/client.ts');
await qaClient6A.api.notification.getAlerts();
```

Đọc Request URL, Method, Status, X-Correlation-ID trong Network. Dự kiến GET http://localhost:8000/api/v1/alerts và 503 vì upstream chưa cấu hình. Console có thể báo ResponseError cho HTTP 503; dùng Network để xem phản hồi.

Xem log để đối chiếu với thời điểm request frontend:

```bash
docker compose -f docs/testing/sprint-1/oop-14/support/kong-local/compose.yaml logs --since 5m --timestamps kong
```

Phân biệt request curl với request frontend bằng thời điểm và Referer. Access log mặc định không nhất thiết chứa X-Correlation-ID; lấy ID từ Response Headers trong Network. Lưu ảnh Headers và log cùng thời điểm. Ghi rõ đây là gateway QA local với upstream chưa cấu hình, không kết luận backend dự án hoạt động.

Giữ cấu hình web `.env.local`: `VITE_KONG_BASE_URL=http://localhost:8000`. Nếu sửa biến này thì khởi động lại Vite. Nếu đổi cổng Vite, cập nhật `origins` trong kong.yml và khởi động lại Kong.

Nếu Kong không khởi động:

```bash
docker compose -f docs/testing/sprint-1/oop-14/support/kong-local/compose.yaml logs --tail 100 kong
```

Sau khi kiểm tra, dừng và xóa riêng container/network QA:

```bash
docker compose -f docs/testing/sprint-1/oop-14/support/kong-local/compose.yaml down
```
