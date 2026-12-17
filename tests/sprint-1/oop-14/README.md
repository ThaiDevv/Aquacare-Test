# Thực thi kiểm chứng OOP-08 / OOP-14

Đối chiếu kế hoạch `docs/testing/sprint-1/oop-14/support/pdf/AquaCare-Huong-dan-kiem-thu-OOP-08.pdf`. Mã sản phẩm không được chỉnh sửa trong repo test.

`build_checks.py` cần Python 3, Node/npm và Java. Nó sao chép `web/` và `contracts/` sang thư mục tạm rồi chạy npm ci, gen:api, strict/typecheck/build; ca hợp đồng có mốc đối chứng, đổi riêng PondCreate.pondName thành integer, yêu cầu lỗi TS2322 đúng file thử, khôi phục và so hash toàn bộ mã sinh.

```bash
python3 tests/sprint-1/oop-14/build_checks.py --source /path/to/implementation --sha FULL_COMMIT_ID --evidence /path/to/evidence
```

`browser_checks.py` dùng Orca CLI đã đọc hướng dẫn `references/browser.md`. Cần website cùng build tại localhost:5173 và cổng 5175 trống. Biến thể cấu hình chạy trên tiến trình Vite riêng ở 5175; không sửa .env.local hay dừng Vite hiện tại. Nó kiểm tra điều hướng, reload, 404, menu/400px, request từ API client, cấu hình lỗi/khôi phục và hai URL WebSocket.

```bash
python3 tests/sprint-1/oop-14/browser_checks.py --source /path/to/implementation --evidence /path/to/evidence --cli /path/to/orca-cli
```

Nếu Orca không chụp được frame, dùng `--no-screenshots` để lưu số đo DOM trong `browser-results.json` và accessibility snapshot trong `browser-events.jsonl`. Báo cáo phải ghi rõ giới hạn này; JSON không phải ảnh chụp giao diện.

Workflow `.github/workflows/oop08-verification.yml` có thể chạy bằng workflow_dispatch sau khi đưa mã kiểm thử lên repo; chỉ chạy nhóm build/contract, không giả định có Kong/backend và không tự kết luận cho các ca trình duyệt. Workflow chưa được chạy trên GitHub trong đợt local.

## Tổng hợp kết quả và kiểm tra thủ công

Lượt hiện tại dùng `HYBRID`: script thực hiện các bước tự động, kết hợp phần kiểm tra thủ công mà Trần Văn Thái xác nhận đã thực hiện. Script không tự thực hiện hoặc xác nhận phần thủ công. Ghi phạm vi, kết quả và bằng chứng kiểm tra thủ công trong `Notes`/báo cáo; việc xem lại báo cáo đơn thuần thuộc bước rà soát.

```bash
python3 tests/sprint-1/oop-14/summarize.py --evidence docs/testing/sprint-1/oop-14/RUN-20261216-01
```

Khi tổng hợp lại cùng lần thực thi (cùng run, build, case, biến thể và thời điểm bắt đầu), script giữ `Tester` và `Execution_Mode` đã điền. CSV tổng được ưu tiên; CSV đợt chạy là nguồn dự phòng. Các dòng chưa có thông tin mặc định dùng `Trần Văn Thái` / `HYBRID`. Có thể chọn giá trị cho dòng mới bằng `--tester "Tên người test" --execution-mode AUTOMATED` nếu lượt đó chỉ chạy tự động. Giá trị mặc định mô tả cách thực hiện dự kiến, không chứng minh phần thủ công của lượt mới đã hoàn thành. Script vẫn tổng hợp trạng thái từ kết quả tự động.

Đợt OOP-14 hiện tại đã hoàn thành trong phạm vi hiện có; ca 06A giữ BLOCKED do gateway/backend chưa sẵn sàng. Không áp dụng bước rà soát nên `Review_Status` để trống. Script giữ ghi chú đã điền cùng thông tin kết thúc trong summary khi tổng hợp lại cùng build; không tự đánh dấu hoàn thành cho lượt mới.

Script ghi CSV trong thư mục lượt chạy. Nhóm cập nhật CSV chung khi chốt sprint.

Kế hoạch PDF và cấu hình Kong QA bổ sung nằm trong `docs/testing/sprint-1/oop-14/support/`. `summarize.py` dùng các bằng chứng đã lưu tại `<evidence>/prior-evidence/`, không đọc ảnh từ thư mục cá nhân hoặc tự tạo lại log cũ.

Báo cáo chính: `docs/testing/sprint-1/oop-14/REPORT.docx`. Bằng chứng được lưu trực tiếp trong `RUN-20261216-01/` và `RUN-20261216-VISUAL/`; không lưu thêm bản ZIP hoặc thư mục giải nén trùng lặp.

Snapshot của các ca 02–04 được lưu tập trung trong `browser-events.jsonl`; số đo và kết quả theo ca nằm trong `browser-results.json`. CSV dẫn tới hai file này, không tạo thêm các JSON snapshot lẻ trùng nội dung. Các JSON về build, REST/WebSocket, môi trường, nguồn build, tổng hợp, hash và quan sát ảnh/video được giữ để truy vết.
