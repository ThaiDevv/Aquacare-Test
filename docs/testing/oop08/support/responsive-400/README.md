# Kiểm tra responsive 400 CSS px

Ngày kiểm tra: 16/12/2026. Website: http://localhost:5173.

Trình duyệt Orca được đặt viewport 400 × 800 CSS px, mobile, device scale factor 1. Đọc trực tiếp DOM và ghi vào Console bằng biểu thức:

```js
({
  viewport: document.documentElement.clientWidth,
  page: document.documentElement.scrollWidth
})
```

| Trang | Menu | viewport | page | Kết quả | Ảnh |
| --- | --- | ---: | ---: | --- | --- |
| /installation | Đóng | 400 | 400 | Đạt | [Xem ảnh](installation-menu-closed.png) |
| /installation | Mở | 400 | 400 | Đạt | [Xem ảnh](installation-menu-open.png) |
| /support | Đóng | 400 | 400 | Đạt | [Xem ảnh](support-menu-closed.png) |
| /support | Mở | 400 | 400 | Đạt | [Xem ảnh](support-menu-open.png) |

Đã bấm nút menu để mở và đóng trên cả hai trang. Khi menu mở, `aria-expanded=true`, nhãn nút là “Đóng menu”, chiều rộng thanh điều hướng là 400 CSS px. Khi đóng, `aria-expanded=false`, nhãn nút là “Mở menu”, chiều rộng thanh điều hướng là 0.

Đã chọn “CSKH” trong menu tại /installation: URL chuyển sang /support, nội dung chuyển sang “Cổng CSKH” và menu tự đóng.

Ảnh chụp trang 400 × 800 có nhãn QA tạm thời chứa URL, chiều rộng, số đo DOM và trạng thái menu. Đây là nhãn kết quả đo trên ảnh, không phải giao diện DevTools. Nhãn đã được gỡ sau khi chụp; không sửa mã nguồn ứng dụng.

Dữ liệu chi tiết và thời điểm đo: [measurements.json](measurements.json).
