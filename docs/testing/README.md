# Ghi nhận kết quả kiểm thử AquaCare

[test-results.csv](./test-results.csv) là mẫu nhật ký thực thi kiểm thử dùng chung cho nhóm. File ban đầu chỉ có tiêu đề, chưa chứa kết quả thực thi. Các trường hỗ trợ truy vết yêu cầu, tái hiện lỗi, đối chiếu build, lưu bằng chứng và rà soát kết quả; đây là quy ước nội bộ, không phải chứng nhận tuân thủ một tiêu chuẩn.

## Cách sử dụng

### Báo cáo riêng của từng task

Báo cáo kết quả kiểm thử của mỗi task được soạn và bàn giao bằng **Word (.docx)**. Dùng [mẫu báo cáo chung](templates/TEST-REPORT-TEMPLATE.docx), sao chép vào thư mục của task và đặt tên `REPORT.docx`, ví dụ [báo cáo OOP-08](oop08/REPORT.docx). Không duy trì thêm `REPORT.md` có cùng nội dung để tránh hai bản kết luận khác nhau. Các README hướng dẫn kỹ thuật vẫn có thể dùng Markdown.

Mỗi task có cấu trúc hồ sơ:

```text
docs/testing/<task>/
  REPORT.docx
  <Test_Run_ID>/
    test-results.csv
    [ảnh, log và các tệp bằng chứng]
```

Báo cáo cần có thông tin kiểm soát tài liệu (mã task, phiên bản, ngày, người lập, người rà soát và trạng thái), kết luận kiểm thử, build/môi trường, phạm vi, kết quả theo ca, lỗi/phụ thuộc còn mở, bằng chứng và điều kiện chốt task. Không tự điền người phê duyệt hoặc ngày phê duyệt khi chưa rà soát.

Khi soạn, dùng các Heading của Word, bảng có tiêu đề cột, ảnh có chú thích và nguồn/thời điểm, header/footer và số trang. Trình bày đơn sắc: nền bảng trắng, tiêu đề cột chữ đen đậm, đường kẻ mảnh; không dùng nền hoặc khung bảng màu xanh. Ghi nhận số liệu từ CSV; phân biệt kết quả hành vi, mức đầy đủ bằng chứng và quyết định chốt task. Phần bị chặn phải ghi điều kiện cần để tiếp tục. Báo cáo chỉ xác nhận phạm vi đã kiểm tra, không suy ra hệ thống sẵn sàng production từ tỷ lệ ca đạt.

Trước bàn giao, mở hoặc xuất bản DOCX để kiểm tra tất cả các trang: font tiếng Việt, ngắt trang, bảng, ảnh, số trang và các liên kết bằng chứng. Gửi `REPORT.docx` cùng thư mục bằng chứng hoặc gói ZIP giữ nguyên cấu trúc. Cập nhật phiên bản và lịch sử sửa đổi trong Word khi có thay đổi; retest tiếp tục ghi dòng CSV mới theo quy tắc bên dưới.

### Nhật ký thực thi CSV

1. Mở CSV bằng Excel, LibreOffice hoặc nhập vào Google Sheets. Chọn UTF-8 và dấu phẩy nếu ứng dụng yêu cầu. File có UTF-8 BOM để hỗ trợ tiếng Việt trong Excel.
2. Mỗi dòng ghi **một test case trong một lần thực thi trên một build, môi trường và bộ dữ liệu cụ thể**. Một case chạy trên nhiều trình duyệt hoặc hồ sơ phần cứng cần nhiều dòng riêng.
3. Gán `Test_Run_ID` cho đợt chạy và `Execution_ID` duy nhất cho từng dòng. Ví dụ định dạng: `RUN-20261215-001`, `EXE-20261215-0001`; đây chỉ là ví dụ mã, không phải kết quả đã chạy.
4. Dùng mã `TC-*` và `FR-*` / `NFR-*` trong [SRS, Phụ lục C.2](../SRS.md#c2-truy-vết-từ-yêu-cầu-tới-kịch-bản-kiểm-thử-requirement-to-test-case-tracing). Với case chi tiết mới, ghi mã riêng và liên kết về case SRS ở `Notes`.
5. Trước khi chạy, điền thông tin nhận diện, môi trường, điều kiện, dữ liệu, bước thực hiện và kết quả mong đợi; đặt `Status=NOT_RUN`. Sau khi chạy, ghi kết quả quan sát và bằng chứng rồi cập nhật trạng thái.
6. Kiểm thử lại tạo dòng mới, giữ kết quả cũ và ghi mã Execution_ID của lượt cũ trong `Notes`. Khi cần sửa thông tin cũ, ghi lý do trong `Notes` và lưu thay đổi qua Git.

## Danh mục trường

**Bắt buộc cho mọi dòng:** `Execution_ID`, `Test_Run_ID`, `Build_Commit`, `Environment`, `Platform`, `Requirement_IDs`, `Test_Case_ID`, `Test_Case_Version`, `Test_Case_Title`, `Test_Level`, `Test_Type`, `Execution_Mode`, `Priority`, `Preconditions`, `Test_Data`, `Test_Steps`, `Expected_Result`, `Status`. Dùng `N/A` khi điều kiện hoặc dữ liệu không áp dụng và giải thích khi cần. Nếu build hoặc môi trường chưa xác định, giữ dòng ở `NOT_RUN` và nêu phần thiếu trong `Notes`.

| Trường | Nội dung và quy ước |
|---|---|
| `Execution_ID` | Mã duy nhất của bản ghi thực thi; không dùng lại khi retest. |
| `Test_Run_ID` | Mã đợt chạy để lọc và tổng hợp báo cáo. |
| `Sprint` | Sprint liên quan, ví dụ `Sprint 1`; để trống nếu không áp dụng. |
| `Build_Commit` | Commit SHA hoặc build ID bất biến của sản phẩm được kiểm thử. Nếu nhiều service/firmware khác phiên bản, ghi dạng `service=SHA;firmware=version`. |
| `Environment` | `LOCAL`, `DEV`, `QA`, `STAGING`, `UAT` hoặc `PROD`; mô tả cấu hình cụ thể trong `Notes` hoặc liên kết hồ sơ môi trường. |
| `Platform` | OS, trình duyệt và phiên bản; hoặc model bo mạch, firmware, hồ sơ cảm biến. Ghi đủ để tái hiện. |
| `Requirement_IDs` | Mã yêu cầu SRS; nhiều mã phân tách bằng `;`. |
| `Test_Case_ID` | Mã test case, ưu tiên mã đã có trong SRS. |
| `Test_Case_Version` | Phiên bản đặc tả test case, ví dụ `1.0` hoặc commit chứa case tự động. |
| `Test_Case_Title` | Tên ngắn gọn, nêu rõ hành vi và điều kiện kiểm tra. |
| `Test_Level` | `UNIT`, `INTEGRATION`, `SYSTEM` hoặc `ACCEPTANCE`. |
| `Test_Type` | `FUNCTIONAL`, `CONTRACT`, `PERFORMANCE`, `SECURITY`, `RELIABILITY`, `USABILITY`, `ACCESSIBILITY`, `COMPATIBILITY` hoặc `MAINTAINABILITY`. Nếu có nhiều loại, tách bằng `;`. |
| `Execution_Mode` | `MANUAL`, `AUTOMATED` hoặc `HYBRID`. |
| `Priority` | `P1` = cần chạy trước/nghiệp vụ hoặc an toàn cốt lõi; `P2` = quan trọng; `P3` = thông thường; `P4` = ít ưu tiên. Đây là ưu tiên kiểm thử. |
| `Preconditions` | Trạng thái hệ thống, quyền tài khoản, thiết bị, cấu hình và phụ thuộc cần có. |
| `Test_Data` | Dữ liệu đầu vào hoặc liên kết bộ dữ liệu và phiên bản; chỉ ghi tài khoản giả lập, không ghi mật khẩu/token thật. |
| `Test_Steps` | Bước đánh số trong cùng ô, ví dụ `1. ...; 2. ...`; case tự động có thể ghi đường dẫn test và lệnh chạy. |
| `Expected_Result` | Tiêu chí đạt đo được; với NFR phải có chỉ số, ngưỡng và đơn vị từ SRS. |
| `Actual_Result` | Kết quả thực tế, giá trị đo, thông báo hoặc bước thất bại; bắt buộc với `PASSED`, `FAILED`, `BLOCKED`, `SKIPPED`. |
| `Status` | Một giá trị trong bảng trạng thái bên dưới. |
| `Evidence_URLs` | Link ảnh, video, log, báo cáo CI hoặc đường dẫn tương đối trong repo; nhiều mục tách bằng `;`. Bắt buộc với `PASSED`/`FAILED`; với `BLOCKED` ghi bằng chứng nếu có. |
| `Tester` | Người thực hiện; với test tự động ghi người phụ trách và tên job CI. Bắt buộc khi bắt đầu chạy. |
| `Started_At` | Thời điểm bắt đầu thực tế, ISO 8601 có múi giờ, ví dụ `2026-12-15T09:00:00+07:00`. Bắt buộc với `IN_PROGRESS`, `PASSED`, `FAILED`. |
| `Finished_At` | Thời điểm kết thúc cùng định dạng; bắt buộc với `PASSED`, `FAILED`. Với `BLOCKED`/`SKIPPED`, ghi thời điểm quyết định trạng thái. |
| `Duration_Seconds` | Thời lượng tính bằng giây, bằng `Finished_At - Started_At`; để trống nếu chưa chạy hoặc không đủ mốc thời gian. |
| `Review_Status` | `PENDING`, `APPROVED` hoặc `CHANGES_REQUESTED`; để trống khi chưa gửi rà soát. Nếu có rà soát, ghi người và thời điểm trong Notes; chỉ điền APPROVED/CHANGES_REQUESTED sau khi việc đó diễn ra. |
| `Notes` | Lý do bị chặn/bỏ qua, phụ thuộc, giới hạn, mã task Jira có label `kiem-chung`, hoặc thông tin bổ sung. |

## Trạng thái thực thi

| Giá trị | Khi sử dụng |
|---|---|
| `NOT_RUN` | Đã lên kế hoạch nhưng chưa thực thi. |
| `IN_PROGRESS` | Đang thực thi, chưa kết luận. |
| `PASSED` | Đã chạy đầy đủ các bước và đáp ứng toàn bộ tiêu chí mong đợi. |
| `FAILED` | Đã chạy và có ít nhất một tiêu chí không đạt. |
| `BLOCKED` | Không thể tiếp tục do thiếu điều kiện hoặc phụ thuộc; ghi rõ nguyên nhân. |
| `SKIPPED` | Chủ động không chạy trong đợt này; ghi lý do và người quyết định trong `Notes`. |

Rà soát là tùy chọn, trừ khi nhóm hoặc giảng viên có quy định riêng. Trạng thái thực thi và trạng thái rà soát độc lập: một kết quả `FAILED` vẫn có thể được `APPROVED` nếu bản ghi đầy đủ, chính xác.

## Quy tắc CSV và báo cáo

- File dùng dấu phẩy, UTF-8 BOM và xuống dòng CRLF. Ô có dấu phẩy, dấu ngoặc kép hoặc xuống dòng phải được bao bởi `"`; dấu `"` bên trong ô được ghi thành `""`. Khi dùng phần mềm bảng tính, để ứng dụng tự xử lý escaping khi lưu CSV.
- Nhiều giá trị trong một ô dùng `;`. Định dạng cột ID và commit thành Text khi nhập để giữ nguyên dữ liệu. CSV không có dropdown, định dạng màu hoặc kiểm tra dữ liệu tự động.
- Nội dung log hoặc dữ liệu bắt đầu bằng `=`, `+`, `-`, `@` cần nhập dưới dạng văn bản khi mở bằng bảng tính để tránh bị diễn giải thành công thức.
- Không điền `PASSED`, thời gian hay bằng chứng giả định. Không ghi dữ liệu khách hàng, bí mật hoặc thông tin xác thực thật.
- Khi báo cáo một đợt chạy, lọc theo `Test_Run_ID`, build, môi trường và biến thể dữ liệu/nền tảng. Nếu có retest, dùng lần kết luận mới nhất của từng tổ hợp case + biến thể để tính kết quả cuối; giữ các lần trước cho lịch sử.
- Báo cáo số lượng riêng cho từng trạng thái. Tỷ lệ đạt = `PASSED / (PASSED + FAILED) × 100%`; nếu mẫu số bằng 0, ghi `N/A`. Tỷ lệ đã kết luận = `(PASSED + FAILED) / tổng số case-biến thể đã lên kế hoạch × 100%`. Luôn công bố cả hai tỷ lệ và số `BLOCKED`/`SKIPPED` để thể hiện đầy đủ phạm vi.

Bản CSV gọn lược bỏ bảy trường tùy chọn đang trống. Khi phát sinh phiên bản phát hành, Bug, mức độ lỗi, correlation ID hoặc liên kết retest, ghi thông tin đó trong Notes và dẫn bằng chứng ở Evidence_URLs.
