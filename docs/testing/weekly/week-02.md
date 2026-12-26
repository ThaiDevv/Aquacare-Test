# Báo cáo kiểm thử tuần 2

| Mục | Giá trị |
|---|---|
| Sprint | 2, từ 19/12 đến 25/12/2026 |
| Người lập | Điền khi nộp |
| Số liệu lấy lúc | Tối 26/12/2026, từ CSV trên nhánh `sprint-1`, `sprint-2`, Jira và GitHub |
| Lượt Jenkins, SonarQube | Chưa có, bắt đầu từ tuần 3 |

## 1. Tóm tắt

- Đã test 4 trên 5 tính năng cần test: đăng nhập, hồ sơ ao, ánh xạ MAC, web đăng nhập và danh sách ao. Kong kiểm JWT (OOP-61) còn dở.
- 52 ca: 51 đạt, 1 không đạt, 0 bị chặn.
- Ca không đạt: báo thiết bị offline mất 93,8 và 92,9 giây, yêu cầu là không quá 90 giây.
- **Chỉ 1 trên 5 task test xong trước tối thứ 6.** Tuần 1 là 4 trên 9.
- Các service chưa có unit test nào.

## 2. Tuần này so với tuần trước

| Chỉ số | Tuần 1 (12–18/12) | Tuần 2 (19–25/12) |
|---|---:|---:|
| Task kiểm thử | 9 | 5 |
| Xong trước tối thứ 6 | 4 | 1 |
| Xong trễ | 5 | 3 |
| Chưa xong | 0 | 1 |
| Dòng kết quả (lượt cuối) | 129 | 52 |
| – Đạt | 128 | 51 |
| – Không đạt | 0 | 1 |
| – Bị chặn | 1 | 0 |
| Cách chạy: tự động / kết hợp / thủ công | 72 / 34 / 23 | 42 / 0 / 10 |
| File unit test trong `services/` | 0 | 0 |
| Unit test web | 0 | 10 test Vitest (OOP-49) |
| Bao phủ mã | Chưa đo | Chưa đo |
| Deploy bằng Jenkins | Chưa có | Chưa có |

129 dòng của tuần 1 ứng với 114 mã ca, vì OOP-14 chạy một ca trên nhiều cỡ màn hình.

## 3. Đã thực hiện tuần này

| Task | Kiểm tính năng | Người test | Lượt chạy | Đạt / tổng | Jira xong lúc | Đúng hạn |
|---|---|---|---|---:|---|:-:|
| OOP-50 | OOP-26: đăng nhập, JWT, 6 vai trò | Trần Văn Thái | RUN-20261225-01 | 10/10 | 25/12 14:37 | Có |
| OOP-48 | OOP-28: hồ sơ ao, gắn MAC | Trần Duy Tân | RUN-20261226-01 | 17/17 | 26/12 10:11 | Trễ |
| OOP-49 | OOP-30: web đăng nhập, danh sách ao | Nguyễn Sun Sin | RUN-20261226-01 | 10/10 | 26/12 22:38 | Trễ |
| OOP-47 | OOP-29: ánh xạ MAC, báo offline | Trần Văn Ngọc Thắng | RUN-20261225-01 | 14/15 | 26/12 22:42 | Trễ |
| OOP-61 | OOP-27: Kong kiểm JWT | Trần Văn Thái | – | – | Đang làm | Chưa xong |

Việc khác:

- Kế hoạch kiểm thử tổng thể, 555 ca và ma trận truy vết: PR #18, đang chờ duyệt.
- Kế hoạch theo tuần và thiết kế 50 mục unit test: [WEEKLY-PLAN.md](../WEEKLY-PLAN.md), [UNIT-TESTS.md](../UNIT-TESTS.md).
- Quy định ghi nhận và bàn giao lỗi: PR #17.

## 4. Đã thực hiện tuần trước

| Task | Kiểm tính năng | Người test | Lượt chạy | Đạt / tổng | Jira xong lúc | Đúng hạn |
|---|---|---|---|---:|---|:-:|
| OOP-14 | OOP-8: khung web | Trần Văn Thái | RUN-20261216-01 | 22/23, 1 bị chặn | 17/12 00:37 | Có |
| OOP-16 | OOP-6: bộ giả lập, Mosquitto | Nguyễn Sun Sin | RUN-20261217-01 | 17/17 | 17/12 13:42 | Có |
| OOP-17 | OOP-1: Docker Compose | Trần Duy Tân | RUN-20261217-01 | 14/14 | 18/12 09:51 | Có |
| OOP-15 | OOP-3: CSDL | Trần Văn Ngọc Thắng | RUN-20261217-02 | 10/10 | 18/12 09:55 | Có |
| OOP-18 | OOP-4: khuôn Spring Boot | Trần Hồng Sơn | RUN-20261218-01 | 12/12 | 19/12 11:21 | Trễ |
| OOP-19 | OOP-5: khuôn FastAPI | Trần Văn Thái | RUN-20261219-01 | 14/14 | 19/12 13:55 | Trễ |
| OOP-21 | OOP-7: nhận và lưu số đo | Trần Văn Thái | RUN-20261220-01 | 11/11 | 20/12 09:16 | Trễ |
| OOP-20 | OOP-2: CI | Trần Duy Tân | RUN-20261220-01 | 12/12 | 21/12 11:38 | Trễ |
| OOP-22 | OOP-9: thẻ pH | Nguyễn Sun Sin | RUN-20261221-01 | 16/16 | 21/12 11:44 | Trễ |

## 5. Lỗi và ca bị chặn

| Ca | Hiện tượng | Mức | Ở đâu | Trạng thái |
|---|---|:-:|---|---|
| `TC-OOP29-04B` | Báo offline sau 93,8 và 92,9 giây. Bộ quét chạy 5 giây một lần nên kết quả nằm trong 90–95 giây | S2, dự kiến | `svc-iot-device`, [N-08](../TEST-PLAN.md#15-nghi-vấn-lỗi-trong-code-hiện-có) | Cần chốt [V-14](../TEST-PLAN.md#v-14), rồi tạo task sửa ở Sprint 3 |
| `TC-OOP8-06A` (tuần 1) | Bị chặn vì lúc đó chưa có gateway chính thức | – | Web, Kong | Chạy lại được sau khi mã OOP-27 về repo này |

Đọc mã còn thấy các nghi vấn khác, danh sách ở [TEST-PLAN mục 15](../TEST-PLAN.md#15-nghi-vấn-lỗi-trong-code-hiện-có). Chưa chạy để xác nhận.

## 6. Môi trường

Mỗi người đang tự dựng Docker Compose trên máy mình. Chưa có bảng kiểm chung. Từ tuần 3 dùng [bảng kiểm 6 mục](../WEEKLY-PLAN.md#máy-của-từng-người).

## 7. Việc trễ và nguyên nhân

| Nguyên nhân | Bằng chứng |
|---|---|
| Tính năng vào nhánh chung sau hạn | Bốn PR tính năng của OOSD (#33, #34, #35, #39) merge sáng 26/12, từ 09:18 đến 11:05. PR #38 của OOP-30 vẫn mở: đã có một lượt duyệt, còn một lượt yêu cầu sửa từ 24/12 của người khác chưa gỡ |
| Mã Sprint 2 chưa về repo này | Lần đồng bộ 24/12 lấy bản `8b0d01b` ngày 21/12. Người test phải tự lấy mã từ PR |
| Đồng bộ tự động chạy muộn | Đặt lịch 12:00 thứ 5, thực tế chạy 18:32 ngày 17/12 và 19:16 ngày 24/12 |
| Task test tạo muộn | OOP-20, OOP-21, OOP-22 và OOP-61 được tạo sau khi hết tuần |
| Một người duyệt gần hết các PR | PR #13 mở 15:56 ngày 25/12, duyệt 22:42 ngày 26/12 |

Hai việc cần sửa lại cho đúng quy trình:

- OOP-49 test ở commit `8c5668b` ngày 24/12. Sau đó PR #38 còn sửa `Ponds.tsx`, `session.ts`, `usePondPh.ts` và phần gỡ bo của `svc-pond-config`. Merge xong phải chạy lại 10 ca của OOP-49 và `TC-OOP28-04A`.
- PR #2, #9, #12, #15 đã merge mà không có lượt duyệt chính thức của người khác.

Cách khắc phục nằm trong [nhịp mỗi tuần](../WEEKLY-PLAN.md#3-nhịp-mỗi-tuần): chốt code 20:00 thứ 4, chạy đồng bộ bằng tay, tạo task test ngay thứ 7, người rà soát xoay vòng.

## 8. Kế hoạch tuần 3 (26/12 – 01/01)

- Mục tiêu: pipeline Jenkins deploy được một lượt, SonarQube có lượt quét đầu, 50 mục unit test, ca P1 của Sprint 3 và 14 ca Sprint 2 còn thiếu ([danh sách](../TRACEABILITY.md#ca-sprint-2-đã-có-kết-quả)).
- Trần Hồng Sơn chưa có task test nào ở tuần 2. Tuần 3 nhận phần backend.
- Năm việc chặn phải xong trước 28/12 và lịch từng ngày: [WEEKLY-PLAN mục 6](../WEEKLY-PLAN.md#tuần-3-2612--0101).

## 9. Biên bản họp

Chưa có biên bản trong repo. Điền khi họp.

| Mục | Nội dung |
|---|---|
| Thời gian, hình thức | |
| Có mặt / vắng | |

Các việc đề nghị quyết ở buổi họp:

| # | Quyết định | Người làm | Hạn |
|---:|---|---|---|
| 1 | Chọn SonarQube và duyệt [WEEKLY-PLAN.md](../WEEKLY-PLAN.md) | | |
| 2 | Chốt người cho 6 vai trò | | |
| 3 | Báo cả nhóm giờ chốt code mới: 20:00 thứ 4, thay cho 12:00 thứ 5 | | |
| 4 | Chọn máy chạy Jenkins và SonarQube | | |
| 5 | Chốt [V-07](../TEST-PLAN.md#v-07), [V-14](../TEST-PLAN.md#v-14), [V-15](../TEST-PLAN.md#v-15), [V-25](../TEST-PLAN.md#v-25) | | |
