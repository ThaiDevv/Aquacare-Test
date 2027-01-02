# Kế hoạch kiểm thử theo tuần

| Mục | Giá trị |
|---|---|
| Phiên bản | 0.2 (bản nháp chờ duyệt) |
| Ngày soạn | 26/12/2026, thêm bảng task test tuần 4–8 ngày 02/01/2027 |
| Phạm vi | Sprint 3 đến Sprint 8, mỗi sprint một tuần. Kết quả Sprint 1 ở [báo cáo tuần 1](weekly/week-01.docx), Sprint 2 ở [báo cáo tuần 2](weekly/week-02.docx) |
| Người duyệt, ngày duyệt | Để trống tới khi nhóm duyệt |

Tài liệu này nói ai làm gì, lúc nào, bằng công cụ nào. Chiến lược và điều kiện phát hành ở [TEST-PLAN.md](TEST-PLAN.md), các bước của từng ca ở [test-cases](test-cases/README.md).

## Yêu cầu của thầy và chỗ đáp ứng

| Yêu cầu | Đáp ứng | Mục |
|---|---|---|
| Chọn SonarQube hoặc CodeceptJS | **SonarQube** | [1](#1-công-cụ) |
| Dùng Jenkins để deploy | Pipeline 10 bước, chỉ deploy khi mọi bước trước đạt | [5](#5-pipeline-jenkins) |
| Plan test cho mỗi tuần | Tuần 3 theo từng ngày, tuần 4–8 theo mục tiêu và bảng task test | [6](#6-kế-hoạch-từng-tuần) |
| Báo cáo tuần này và tuần trước | Một file mỗi tuần theo [mẫu](templates/WEEKLY-REPORT-TEMPLATE.docx). Đã có [tuần 1](weekly/week-01.docx), [tuần 2](weekly/week-02.docx) | [7](#7-báo-cáo-và-họp-tuần) |
| Sprint xong trước tối thứ 6 | Chốt code 12:00 thứ 5, đóng sổ 17:00 thứ 6 | [3](#3-nhịp-mỗi-tuần) |
| Thiết kế test case và unit test | 555 ca trong [test-cases](test-cases/README.md), 50 mục trong [UNIT-TESTS.md](UNIT-TESTS.md) | [6](#6-kế-hoạch-từng-tuần) |
| Họp tổng kết cuối tuần | 20:00 thứ 6, 45 phút, có biên bản | [7](#7-báo-cáo-và-họp-tuần) |
| Môi trường trên mỗi máy hoặc GitHub Actions | Dùng cả hai | [4](#4-môi-trường) |
| Lỗi không tạo Bug trong sprint đang chạy | Ghi vào report, gom vào báo cáo tuần, sprint sau mới tạo task | [7](#lỗi-đi-từ-ca-test-tới-task-sửa) |
| Vai trò rõ ràng | 6 vai trò, có người chính và người dự phòng | [2](#2-vai-trò) |

## 1. Công cụ

**Chọn SonarQube Community Build**, bản miễn phí tự cài.

| Tiêu chí | SonarQube | CodeceptJS |
|---|---|---|
| Việc làm được | Tìm lỗi, lỗ hổng, mã trùng. Đọc báo cáo coverage | Chạy kịch bản E2E trên trình duyệt |
| Phần được kiểm | 5 service Java, 2 service Python, web TypeScript, Dockerfile | Chỉ web |
| So với thứ nhóm đã có | Chưa có gì tương đương | Trùng Playwright, đã dùng ở OOP-49 |
| Gắn với yêu cầu | Đo được mức bao phủ ≥ 80% của NFR-MAINT-002 | Không |
| Gắn với Jenkins | Có quality gate để chặn deploy | Trả kết quả đạt hoặc không đạt |

**SonarQube không làm được, và cách bù:**

- Không chạy test và không tự đo coverage. JaCoCo, `pytest-cov`, Vitest đo rồi SonarQube đọc.
- Bản Community không quét C/C++. Firmware kiểm bằng unit test C trên máy tính và 128 dòng bảng chân trị.
- Bản Community chỉ phân tích một nhánh. Jenkins chỉ quét nhánh sprint đang làm. PR được kiểm bằng GitHub Actions và người review.
- Không thay test chức năng. Ca API, web và thiết bị vẫn chạy như [bộ ca](test-cases/README.md).

**Cấu hình**

| Mục | Giá trị |
|---|---|
| Dự án | `aquacare-java` quét bằng SonarScanner cho Maven; `aquacare-web-python` quét bằng SonarScanner CLI |
| Quality gate | "Sonar way" mặc định: mã mới không có vấn đề, bao phủ ≥ 80%, trùng lặp ≤ 3%, mọi điểm nóng bảo mật đã xem |
| Mã mới | Tính từ đầu sprint: đặt phiên bản dự án là `sprint-N` |
| Loại trừ | `web/src/api/generated/`, `package-info.java`. Lớp `*Application.java` chỉ loại khỏi coverage |
| Hiệu lực | Sprint 3: chỉ báo cáo. Từ Sprint 4: không đạt thì không deploy |

Sprint 3 chưa chặn vì các service đang có 0 unit test. Lượt quét đầu sẽ báo trùng lặp cao: bốn file `security.py`, `correlation.py`, `database.py`, `logging.py` giống hệt nhau ở hai service Python, tổng 838 dòng.

Vấn đề SonarQube tìm ra thì người test ghi vào báo cáo tuần. Người viết tính năng sửa ở repo OOSD.

**Các công cụ còn lại**

| Việc | Công cụ |
|---|---|
| Unit test | JUnit 5 và Mockito, pytest, Vitest |
| Test tích hợp | pytest với Docker Compose |
| E2E web | Playwright |
| Pipeline, deploy | Jenkins |
| Kiểm nhanh mỗi PR | GitHub Actions |
| Kết quả từng ca | CSV theo [README](README.md), [báo cáo tuần](templates/WEEKLY-REPORT-TEMPLATE.docx), Jira nhãn `kiem-chung` |

## 2. Vai trò

Phân vai do Test Lead đề xuất, cập nhật ngày 27/12/2026. Trưởng nhóm chốt ở cuộc họp đầu.

| Vai trò | Trách nhiệm | Người chính | Dự phòng |
|---|---|---|---|
| **Test Lead** | Chia ca, giữ lịch, đóng sổ, viết báo cáo tuần, chủ trì họp, đề nghị go/no-go | Trần Văn Thái | Trần Duy Tân |
| **CI/CD và môi trường** | Jenkins, SonarQube, pipeline, máy CI: Trần Văn Thái. VPS, GitHub Actions: Nguyễn Sun Sin | Trần Văn Thái, Nguyễn Sun Sin | Hai người thay cho nhau |
| **Tester backend** | Unit test Java, ca API, phân quyền, đơn hàng | Trần Hồng Sơn | Trần Văn Ngọc Thắng |
| **Tester dữ liệu và IoT** | CSDL, RabbitMQ, MQTT, thiết bị, service Python | Trần Văn Ngọc Thắng | Trần Hồng Sơn |
| **Tester web** | Vitest, Playwright, trình duyệt, khả dụng | Trần Duy Tân | Trần Văn Thái |
| **Người rà soát** | Đọc ca trước khi chạy, xem bằng chứng, duyệt PR | Xoay vòng mỗi tuần. Tuần 3: Trần Văn Thái, riêng ca và PR của Trần Văn Thái do Nguyễn Sun Sin duyệt | – |

Quy tắc:

1. Người test phải khác người viết tính năng. Vướng thì người dự phòng nhận.
2. Người rà soát phải khác người chạy ca.
3. Mỗi ca có đúng một người chạy. Tên ghi ở cột `Tester` của CSV, không ghi trong bộ ca.
4. Ca có điện, bơm hoặc cá thật cần thêm người giữ an toàn theo [TEST-PLAN mục 14](TEST-PLAN.md#14-vai-trò).

**Ai làm gì** (C: làm chính, D: duyệt, H: hỗ trợ)

| Việc | Test Lead | CI/CD | Tester | Rà soát | Người viết tính năng |
|---|:-:|:-:|:-:|:-:|:-:|
| Viết test case, unit test | H | | C | D | H |
| Chạy ca, thu bằng chứng, ghi CSV | | H | C | D | |
| Dựng và giữ môi trường chung | | C | H | | |
| Chạy pipeline, deploy, quay lui | | C | | D | |
| Tạo task sửa lỗi đầu sprint sau | C | | H | | |
| Sửa lỗi ở repo OOSD | | | | | C |
| Chạy lại sau khi sửa | | | C | D | |
| Báo cáo và họp tuần | C | H | H | H | |

Trần Văn Thái vừa là Test Lead vừa dựng Jenkins, nên phần Jenkins và SonarQube do Nguyễn Sun Sin duyệt.

## 3. Nhịp mỗi tuần

| Lúc | Việc | Người chính | Xong khi |
|---|---|---|---|
| Thứ 7, 09:00 | Họp đầu tuần 30 phút: chia ca, tạo task sửa lỗi từ báo cáo tuần trước | Test Lead | Mỗi task tính năng có một task `kiem-chung` và một người test. Mỗi lỗi phải sửa có mã task Jira |
| Chủ nhật – thứ 3 | Viết ca và unit test cho tính năng mới, chuẩn bị dữ liệu | Tester | 21:00 thứ 3 người rà soát đã duyệt ca |
| Thứ 4 | Chạy ca của tính năng đã merge sớm, chạy unit test | Tester | Ca của tính năng đã merge có kết luận |
| **Thứ 5, 12:00** | **Chốt code.** Merge vào `main` của OOSD, chạy tay workflow đồng bộ | Người viết tính năng, CI/CD | Pipeline chạy hết, smoke test đạt |
| Thứ 5, từ 12:00 | Chạy mọi ca P1 còn lại | Tester | 21:00 Test Lead rà ca chưa chạy, chuyển người nếu cần |
| Thứ 6, 12:00 | Ca P2, chạy lại ca lỗi, hồi quy | Tester | Mọi PR test đã mở |
| **Thứ 6, 17:00** | **Đóng sổ.** | Test Lead | PR đã duyệt và merge vào `sprint-N`, CSV tổng hợp và Jira đã cập nhật |
| Thứ 6, 18:00 | Báo cáo tuần, gom lỗi từ mọi `REPORT.docx` | Test Lead | File `weekly/week-NN.docx` có đủ số, đủ lỗi |
| Thứ 6, 20:00 | Họp tổng kết | Test Lead | Có biên bản, mở PR `sprint-N` → `main` |

**Giờ chốt code** là 12:00 thứ 5, giống [workflow.md](../workflow.md), nhóm chốt ngày 27/12/2026. Sau giờ chốt chỉ còn khoảng một ngày để test, nên tính năng nào merge sớm thì đồng bộ tay và test ngay, không đợi tới thứ 5. Lịch đồng bộ tự động cũng đặt 12:00 thứ 5 nhưng hai lần gần nhất chạy lúc 18:32 và 19:16, nên phải chạy tay.

**Khi có nguy cơ trễ**

1. Bỏ ca P3, rồi P2. Không bỏ ca P1, unit test và bước rà soát.
2. Tính năng merge sau giờ chốt thì chuyển cả tính năng và task test sang sprint sau.
3. Đến 17:00 thứ 6 task chưa xong thì ghi là trễ trong báo cáo, kèm lý do. Không lùi giờ đóng sổ.

**Hai tuần có ngày lễ**

| Tuần | Vướng | Cách làm |
|---|---|---|
| 3 | Thứ 6, 01/01/2027 là Tết Dương lịch | Dồn việc chạy ca vào thứ 5, họp trực tuyến tối thứ 6 |
| 8 | Mùng 1 Tết Nguyên đán là thứ 7, 06/02/2027 | Đóng sổ **17:00 thứ 4, 03/02**. Test Lead kiểm lịch nghỉ Tết của trường |

## 4. Môi trường

Ba nơi chạy test, mỗi nơi một việc:

| Nơi | Dùng cho | Không dùng cho |
|---|---|---|
| Máy của từng người | Viết và chạy unit test, ca thủ công, gỡ lỗi | Kết luận bản phát hành |
| GitHub Actions | Kiểm mỗi PR: chỉ sửa file test, hồ sơ ca đúng, unit test đạt | Deploy, test cần mật khẩu |
| Máy CI chạy Jenkins | Pipeline đầy đủ, SonarQube, deploy | Chạy PR từ bản fork |

### Máy của từng người

| Cần có | Phiên bản |
|---|---|
| Git, Docker Engine, Docker Compose | Docker 28 trở lên, Compose v2 |
| JDK, Maven | 21 trở lên, 3.9 |
| Node.js | 24 LTS |
| Python | 3.11 trở lên |
| Phần cứng (đề xuất) | RAM 8 GB trở lên, trống 15 GB đĩa. Windows dùng WSL2 |

Đo tối 26/12: 10 container (7 service, PostgreSQL, RabbitMQ, Mosquitto) lúc không tải dùng khoảng 1,8 GB RAM.

```bash
git switch sprint-3 && git pull
cp .env.example .env          # điền các biến bắt buộc, không commit
docker compose --profile local-db up -d --build
docker compose --profile local-db ps
```

Mỗi người chạy bảng kiểm này trước 21:00 thứ 2 tuần 3 và ghi kết quả vào báo cáo tuần:

| # | Kiểm | Đạt khi |
|---:|---|---|
| 1 | Container | Mọi container `healthy` |
| 2 | `/health/ready` ở cổng 8081 đến 8087 | 7/7 trả 200 |
| 3 | Kong, cổng 8000 | Gọi API không có JWT trả 401 |
| 4 | Bộ giả lập gửi số đo | Số đo có trong CSDL |
| 5 | Unit test theo [UNIT-TESTS mục 6](UNIT-TESTS.md#6-cách-chạy-trên-máy-cá-nhân) | Chạy hết, ra file coverage |
| 6 | `python3 tests/tools/check_test_cases.py` | Thoát mã 0 |

Máy không đạt sau hai ngày thì người đó dùng môi trường chung trên máy CI.

### GitHub Actions

`only-test-files.yml` đã có. Tuần 3 thêm `.github/workflows/unit-tests.yml`, chạy khi mở PR vào `sprint-*`: kiểm hồ sơ ca, unit test Java, Python, web. Bật bắt buộc đạt mới được merge.

### Máy CI

| Mục | Yêu cầu |
|---|---|
| Máy | Máy của Trần Văn Thái, chốt ngày 27/12/2026 |
| Phần cứng (đề xuất) | RAM 16 GB, trống 60 GB đĩa, bật được suốt từ 12:00 thứ 5 đến 17:00 thứ 6 |
| Jenkins | Image `jenkins/jenkins:lts-jdk21`. Khuyến nghị của Jenkins cho nhóm nhỏ: 4 GB RAM |
| SonarQube | Tối thiểu 4 GB RAM, khuyến nghị 8 GB, 30 GB đĩa. Dùng PostgreSQL riêng, không chung với AquaCare |
| Cấu hình | Đặt ở `tests/ci/` của repo này: `Jenkinsfile`, `compose.yml` cho Jenkins và SonarQube, `compose.ci.yml` ghi đè cho AquaCare |

Đặt ở `tests/ci/` vì repo này chỉ cho sửa file test, và bot đồng bộ không ghi đè thư mục `tests/`.

An toàn:

- Không mở cổng Jenkins và SonarQube ra Internet. Thành viên vào qua mạng riêng.
- Mật khẩu, khóa SSH và token để trong Jenkins Credentials, không để trong repo.
- Jenkins điều khiển được Docker nghĩa là có quyền gần như root trên máy đó. Máy CI là máy cá nhân, nên chỉ thành viên nhóm có tài khoản Jenkins, và tắt Jenkins khi không dùng.
- Chỉ build nhánh `sprint-N` và `main` của repo này.

## 5. Pipeline Jenkins

Jenkins hỏi GitHub 5 phút một lần, vì máy trong mạng riêng không nhận được webhook.

| # | Bước | Việc | Không đạt thì |
|---:|---|---|---|
| 1 | Lấy mã | Lấy nhánh `sprint-N`, ghi mã commit | Dừng |
| 2 | Kiểm hồ sơ | `check_test_cases.py` | Dừng |
| 3 | Build | Maven, `npm ci`, `npm run build` | Dừng |
| 4 | Unit test | JUnit, pytest, Vitest, xuất coverage | Quét SonarQube xong rồi dừng |
| 5 | SonarQube | Quét, chờ quality gate tối đa 10 phút | Từ Sprint 4: không deploy |
| 6 | Đóng gói | Build image, gắn thẻ là mã commit | Dừng |
| 7 | Test tích hợp | Dựng hệ thống tạm bằng Compose, chạy ca tự động và smoke test, rồi xóa | Không deploy |
| 8 | **Deploy** | Sao lưu CSDL, cập nhật container sang thẻ mới | Quay lui |
| 9 | Smoke test sau deploy | [Bộ smoke test](TEST-PLAN.md#bộ-smoke-test) | Quay lui về thẻ trước |
| 10 | Lưu kết quả | JUnit, coverage, log, liên kết SonarQube | – |

**Nơi deploy**

| Từ | Nơi | Cách kích hoạt |
|---|---|---|
| Sprint 3 | Bản dùng thử trên máy CI | Tự động khi bước 1–7 đạt trên `sprint-N` |
| Khi OOP-51 xong | VPS, qua SSH | Chỉ từ `main`, Nguyễn Sun Sin bấm duyệt trong Jenkins. Không chạy ca gây lỗi hoặc tải trên VPS đang có người dùng |

**Quay lui:** giữ 3 thẻ image gần nhất, chạy lại Compose với thẻ trước. Cấu trúc CSDL đã nâng thì phải khôi phục từ bản sao lưu ở bước 8. Diễn tập một lần ở Sprint 4.

**Điểm phải xử lý khi dựng**

- Unit test Java hỏng sẽ làm hỏng luôn bước đóng gói. Cách tránh ở [UNIT-TESTS mục 2](UNIT-TESTS.md#2-việc-phải-xong-trước).
- Compose của OOSD đặt cứng tên container và thẻ `0.1.0`. `compose.ci.yml` phải bỏ tên cứng, đổi thẻ và đổi cổng, nếu không hệ thống tạm và bản dùng thử sẽ đụng nhau.
- Web chưa có Dockerfile. Tạm phục vụ thư mục build bằng container nginx. Địa chỉ Kong nằm trong bản build nên mỗi nơi deploy phải build riêng.
- SonarQube cần webhook tới `<Jenkins>/sonarqube-webhook/` để bước 5 nhận kết quả.

**Nghiệm thu pipeline:** một lượt đạt tới deploy; một lượt cố ý làm hỏng unit test phải dừng; một lượt cố ý làm hỏng smoke test phải quay lui. Lưu cả ba liên kết.

## 6. Kế hoạch từng tuần

"P1 chạy được" là số ca P1 không chờ chốt yêu cầu và không chờ thiết bị. Đây là phần nhóm cam kết, với điều kiện tính năng merge đúng giờ chốt. Hàng tuần 3 giữ số lúc lập kế hoạch. Hàng tuần 4–7 đếm lại sau các câu chốt ngày 02/01/2027.

| Tuần | Ngày | Ca mới | P1 | P1 chạy được | Chờ chốt | Chờ thiết bị | Trọng tâm |
|---:|---|---:|---:|---:|---:|---:|---|
| 3 | 26/12 – 01/01 | 86 | 65 | 60 | 6 | 4 | Jenkins, SonarQube, 50 unit test, ngưỡng, `Hide`/`Disable` |
| 4 | 02/01 – 08/01 | 84 | 51 | 37 | 0 | 17 | Rơ-le, đồng bộ bù, OTA, cửa hàng |
| 5 | 09/01 – 15/01 | 112 | 80 | 62 | 15 | 12 | Khóa an toàn cho ăn 128 dòng × 2 bản |
| 6 | 16/01 – 22/01 | 134 | 78 | 50 | 52 | 2 | Cho ăn thích ứng, khẩn cấp, dự báo, trợ lý |
| 7 | 23/01 – 29/01 | 80 | 61 | 41 | 14 | 18 | Đầu-cuối, tải, chịu lỗi, bể thật |
| 8 | 30/01 – 03/02 | – | – | – | – | – | Chạy lại toàn bộ, go/no-go |

Sprint 2 không phải chạy lại từ đầu. Trong 59 ca thiết kế, nhóm đã chạy 36 ca, 9 ca chạy một phần. Tuần 3 chỉ chạy thêm [14 ca còn thiếu](TRACEABILITY.md#ca-sprint-2-đã-có-kết-quả), trong đó 4 ca P1. Cộng 60 ca P1 mới và 50 unit test, khối lượng vẫn lớn nên phải tự động hóa ngay từ lúc viết ca.

**Cách đọc bảng task test của tuần 4–8**

- Tuần 4 dùng mã task Jira. Tuần 5–8 dùng mã tạm `K<tuần>-<số>`, task Jira tạo sau cuộc họp tối thứ 6 của tuần trước.
- Mã `S5-01`, `S6-01` là mã tính năng trong kế hoạch sprint của nhóm, sẽ đứng đầu tiêu đề task trên Jira.
- Số trong ngoặc sau mã ca là các ca con cần chạy. Không có ngoặc là chạy cả nhóm.
- Ở tuần 5–8, người test và người rà soát là dự kiến. Người test trùng người viết tính năng thì đổi theo [mục 2](#2-vai-trò).
- Hạn chung: 21:00 thứ 3 ca viết thêm đã duyệt, 12:00 thứ 5 chốt code, 21:00 thứ 5 xong ca P1, 17:00 thứ 6 PR đã merge. Task có hạn khác thì ghi ngay trong bảng.

### Tuần 3 (26/12 – 01/01)

**Việc chặn.** Chưa xong bốn việc này thì kế hoạch tuần 3 không chạy được:

| # | Việc | Vai trò | Hạn |
|---:|---|---|---|
| 1 | Merge `sprint-2` vào `main` ở OOSD, chạy tay đồng bộ, tạo nhánh `sprint-3` | Trưởng nhóm | CN 27/12 |
| 2 | Tạo 12 task `kiem-chung` cho OOP-32, OOP-33, OOP-36 đến OOP-39, OOP-41 đến OOP-45, OOP-51. Giao người cho các task tính năng đang trống | Test Lead | CN 27/12 |
| 3 | Cài Jenkins, SonarQube trên [máy CI](#máy-ci) (OOP-74) | Trần Văn Thái | T2 28/12 |
| 4 | PR ở OOSD thêm `spring-boot-starter-test` | Người viết tính năng | T2 28/12 |

[V-07](TEST-PLAN.md#v-07), [V-14](TEST-PLAN.md#v-14), [V-15](TEST-PLAN.md#v-15), [V-57](TEST-PLAN.md#v-57) đã chốt ngày 27/12/2026. [V-36](TEST-PLAN.md#v-36) chốt một phần ngày 01/01/2027. [V-23](TEST-PLAN.md#v-23), [V-32](TEST-PLAN.md#v-32), [V-34](TEST-PLAN.md#v-34), [V-35](TEST-PLAN.md#v-35), [V-38](TEST-PLAN.md#v-38), [V-43](TEST-PLAN.md#v-43), [V-44](TEST-PLAN.md#v-44), [V-45](TEST-PLAN.md#v-45), [V-46](TEST-PLAN.md#v-46) và [V-55](TEST-PLAN.md#v-55) đã chốt ngày 02/01/2027.

**Theo ngày**

| Ngày | CI/CD (Nguyễn Sun Sin) | Tester backend | Tester dữ liệu và IoT | Tester web | Test Lead (Trần Văn Thái) |
|---|---|---|---|---|---|
| CN 27/12 | Kiểm môi trường | Kiểm môi trường | Kiểm môi trường | Kiểm môi trường | Chia ca, chuyển OOP-61 sang `Done` |
| T2 28/12 | VPS (OOP-51), `unit-tests.yml` | [UT-PND](UNIT-TESTS.md#ut-pnd) | [UT-IOT](UNIT-TESTS.md#ut-iot) | [UT-WEB](UNIT-TESTS.md#ut-web), khung `tests/unit/web/` | Cài Jenkins, SonarQube, bước 1–3 của pipeline |
| T3 29/12 | VPS (OOP-51), [UT-IDN](UNIT-TESTS.md#ut-idn) | [UT-LIB](UNIT-TESTS.md#ut-lib), ca POND-05 đến 10 | [UT-PY](UNIT-TESTS.md#ut-py), ca MON-02, 03 | Ca POND-03, 04, 05 trên web | Bước 4–6, lượt quét SonarQube đầu, rà ca |
| T4 30/12 | VPS (OOP-51), 8 ca AUTH còn thiếu của Sprint 2 | 2 ca POND còn thiếu của Sprint 2, chạy lại `TC-OOP28-04A` sau khi PR #38 merge | 4 ca DEV, INFRA còn thiếu của Sprint 2 | Chạy lại hồ sơ OOP-49 trên bản đã merge | Bước 7–10 của pipeline, nhắc giờ chốt code |
| T5 31/12 | **12:00 chốt code**, chạy tay đồng bộ, ca INFRA-01, 04, nghiệm thu pipeline | Mọi ca P1 POND | Mọi ca P1 MON | Mọi ca P1 trên web, ca INFRA-03, 05, 09.01 | Deploy lượt đầu sau 12:00, 21:00 rà nguy cơ trễ |
| T6 01/01 | Hồi quy HQ-H | P2, chạy lại | P2, chạy lại | P2, chạy lại | 17:00 đóng sổ, 20:00 họp trực tuyến |

- Theo quy tắc người viết không tự test:
  - Tester backend không nhận [UT-IDN](UNIT-TESTS.md#ut-idn).
  - CI/CD không nhận [UT-PND](UNIT-TESTS.md#ut-pnd), [UT-IOT](UNIT-TESTS.md#ut-iot) và ca về Docker Compose, RabbitMQ, CI: [INFRA-03](test-cases/INFRA.md#tc-infra-03), [INFRA-05](test-cases/INFRA.md#tc-infra-05), [INFRA-09.01](test-cases/INFRA.md#tc-infra-0901). Tester web chạy ba nhóm ca này.
  - Tester web không nhận [UT-LIB](UNIT-TESTS.md#ut-lib), [UT-PY](UNIT-TESTS.md#ut-py) và ca Kong [INFRA-04](test-cases/INFRA.md#tc-infra-04).
  - Đổi người thì kiểm lại các dòng trên.
- Nếu OOP-30 chưa merge trước giờ chốt thì ca web của nó chuyển sang tuần 4.
- **Xong khi:** pipeline deploy được một lượt; 41 unit test P1 chạy trong Jenkins; ca P1 chạy được đã có kết luận; bao phủ mỗi service cốt lõi ≥ 40%.

### Tuần 4 (02/01 – 08/01)

| Mục | Nội dung |
|---|---|
| Ca mới | DEV 41, COM 13, FEED 12 (camera), INFRA 11, AUTH 4, MON 3 |
| Unit test | [TC-DEV-03.06](test-cases/DEV.md#tc-dev-0306), khử trùng lô đồng bộ bù, so mã băm OTA, tính tiền giỏ hàng |
| Pipeline | Bật chặn deploy theo quality gate. Diễn tập quay lui. Deploy lên VPS nếu OOP-51 xong |
| Hồi quy | HQ-2, HQ-4 |
| Phải có trước | Bộ giả lập nhận lệnh (OOP-36); [V-55](TEST-PLAN.md#v-55) (đã chốt 02/01/2027); máy có Safari; bo mạch cho 17 ca chờ thiết bị |
| Xong khi | Ca mất số đo và OTA lỗi chạy được trên giả lập đã có kết luận; bao phủ ≥ 60% |

#### Task test tuần 4

Chốt code 07/01, đóng sổ 08/01. Người rà soát: Trần Duy Tân; task của Trần Duy Tân do Trần Văn Thái duyệt; OOP-117 do Nguyễn Sun Sin duyệt.

| Task | Nội dung | Tính năng | Ca kiểm thử | Số ca | Người test |
|---|---|---|---|---:|---|
| OOP-96 | STM32 điều khiển 3 rơ-le và mặt nạ kênh | OOP-80 | [TC-DEV-01](test-cases/DEV.md#tc-dev-01) (09), [TC-POND-06](test-cases/POND.md#tc-pond-06) (06), `TC-OOP80-01` đến `03` | 5 | Trần Văn Ngọc Thắng |
| OOP-97 | ESP32 đệm Flash 72 giờ và đồng bộ bù | OOP-81 | [TC-DEV-03](test-cases/DEV.md#tc-dev-03) (04, 06, 08, 09), `TC-OOP81-01`, `02` | 6 | Nguyễn Sun Sin |
| OOP-98 | Camera và cổng phát video | OOP-82 | [TC-FEED-10](test-cases/FEED.md#tc-feed-10) (01, 02, 05, 06, 08), `TC-OOP82-01` | 6 | Trần Văn Ngọc Thắng |
| OOP-99 | Web xem video trực tiếp | OOP-83 | [TC-FEED-10](test-cases/FEED.md#tc-feed-10) (03, 04), [TC-FEED-11](test-cases/FEED.md#tc-feed-11), `TC-OOP83-01` | 7 | Trần Duy Tân |
| OOP-100 | svc-notification cảnh báo đa kênh | OOP-84 | [TC-MON-03](test-cases/MON.md#tc-mon-03) (06–08, 11, 12, 15), [TC-MON-04](test-cases/MON.md#tc-mon-04) (03), `TC-OOP84-01`, `02` | 9 | Trần Văn Thái |
| OOP-101 | Web cài ngưỡng và trung tâm cảnh báo | OOP-85 | [TC-POND-09](test-cases/POND.md#tc-pond-09) (05), [TC-MON-01](test-cases/MON.md#tc-mon-01) (09), `TC-OOP8-06A`, `TC-OOP85-01` đến `03` | 6 | Trần Duy Tân |
| OOP-102 | Web biểu đồ lịch sử 4 chỉ số | OOP-86 | [TC-MON-02](test-cases/MON.md#tc-mon-02) (05, 06, 09), `TC-OOP86-01` đến `04` | 7 | Trần Duy Tân |
| OOP-103 | Hẹn giờ bơm và sục khí | OOP-87 | [TC-DEV-02](test-cases/DEV.md#tc-dev-02) (01–06, 09), `TC-OOP87-01`, `02` | 9 | Nguyễn Sun Sin |
| OOP-104 | Gói thiết bị, giỏ hàng và đặt đơn | OOP-88 | [TC-COM-01](test-cases/COM.md#tc-com-01) (01–05, 07–10), [TC-COM-02](test-cases/COM.md#tc-com-02), `TC-OOP27-04C`, unit test bổ sung ở mục 4 của [UNIT-TESTS](UNIT-TESTS.md) | 15 | Trần Hồng Sơn |
| OOP-105 | Cấp tài khoản MQTT theo MAC | OOP-52 | [TC-INFRA-07](test-cases/INFRA.md#tc-infra-07), [TC-INFRA-06](test-cases/INFRA.md#tc-infra-06) (02, 03), `TC-OOP52-01` đến `06` | 11 | Trần Văn Ngọc Thắng |
| OOP-106 | ESP32 tách cài đặt xuất xưởng và cài đặt WiFi của khách | OOP-53 | [TC-INFRA-12](test-cases/INFRA.md#tc-infra-12) (02–05), `TC-OOP53-01` đến `03` | 7 | Nguyễn Sun Sin |
| OOP-107 | Đưa luồng camera từ trại lên VPS | OOP-54 | [TC-INFRA-10](test-cases/INFRA.md#tc-infra-10) (04), [TC-FEED-10](test-cases/FEED.md#tc-feed-10) (07), `TC-OOP54-01` đến `05` | 7 | Trần Văn Ngọc Thắng |
| OOP-108 | Phát hành firmware và lệnh OTA | OOP-57 | [TC-DEV-05](test-cases/DEV.md#tc-dev-05) (01, 02, 04–06), [TC-DEV-06](test-cases/DEV.md#tc-dev-06) (04), `TC-OOP57-01` đến `04`, unit test bổ sung ở mục 4 của [UNIT-TESTS](UNIT-TESTS.md) | 11 | Trần Văn Thái |
| OOP-109 | Web phát hành và kích hoạt OTA | OOP-59 | [TC-DEV-05](test-cases/DEV.md#tc-dev-05) (07), `TC-OOP59-01` đến `05` | 6 | Trần Duy Tân |
| OOP-64 | UART có CRC giữa STM32 và ESP32 | OOP-39 | [TC-INFRA-11](test-cases/INFRA.md#tc-infra-11) (01, 03), [TC-MON-01](test-cases/MON.md#tc-mon-01) (11), [TC-MON-02](test-cases/MON.md#tc-mon-02) (10), `TC-OOP39-01` | 5 | Trần Hồng Sơn |
| OOP-67 | STM32 đọc 4 cảm biến | OOP-32 | `TC-OOP32-01` đến `05` | 5 | Trần Văn Ngọc Thắng |
| OOP-75 | Chạy 6 ca cần bo ESP32 thật còn lại của OOP-68 | OOP-33 | [TC-DEV-04](test-cases/DEV.md#tc-dev-04) (02), `TC-OOP33-01` đến `05` | 6 | Nguyễn Sun Sin |
| OOP-110 | Chạy lịch và lưu đệm trên bo thật | – | [TC-DEV-02](test-cases/DEV.md#tc-dev-02) (07, 08), [TC-DEV-03](test-cases/DEV.md#tc-dev-03) (01, 07) | 4 | Nguyễn Sun Sin |
| OOP-111 | Chạy 12 ca đăng nhập và phân quyền còn nợ | – | [TC-AUTH-01](test-cases/AUTH.md#tc-auth-01) (04, 08, 11, 12, 14, 16–20), [TC-AUTH-02](test-cases/AUTH.md#tc-auth-02) (06, 09) | 12 | Trần Văn Ngọc Thắng |
| OOP-112 | Chạy 6 ca hồ sơ ao, bố cục và heartbeat còn nợ | – | [TC-POND-01](test-cases/POND.md#tc-pond-01) (05, 06), [TC-POND-03](test-cases/POND.md#tc-pond-03) (06), [TC-DEV-04](test-cases/DEV.md#tc-dev-04) (03, 05, 06) | 6 | Trần Hồng Sơn |
| OOP-113 | Chạy 6 ca hồi quy CSDL và Kong còn nợ | – | [TC-INFRA-01](test-cases/INFRA.md#tc-infra-01), [TC-INFRA-02](test-cases/INFRA.md#tc-infra-02) (01, 03), [TC-INFRA-04](test-cases/INFRA.md#tc-infra-04) (06) | 6 | Trần Văn Thái |
| OOP-114 | Chạy 9 ca hồi quy Compose, RabbitMQ và CI còn nợ | – | [TC-INFRA-09](test-cases/INFRA.md#tc-infra-09), [TC-INFRA-03](test-cases/INFRA.md#tc-infra-03), [TC-INFRA-05](test-cases/INFRA.md#tc-infra-05) | 9 | Trần Duy Tân |
| OOP-115 | Chạy lại 4 ca VPS bị chặn ở Sprint 3 | – | [TC-INFRA-10](test-cases/INFRA.md#tc-infra-10) (01–03), `TC-OOP51-02` | 4 | Trần Văn Thái |
| OOP-116 | Chạy lại 3 ca số đo bị chặn ở Sprint 3 | – | [TC-MON-01](test-cases/MON.md#tc-mon-01) (01), [TC-MON-02](test-cases/MON.md#tc-mon-02) (08), `TC-OOP38-02` | 3 | Trần Duy Tân |
| OOP-76 | Viết unit test svc-iot-device và svc-common | – | [UT-IOT](UNIT-TESTS.md#ut-iot), [UT-LIB](UNIT-TESTS.md#ut-lib), unit test bổ sung ở mục 4 của [UNIT-TESTS](UNIT-TESTS.md) | 18 | Trần Hồng Sơn |
| OOP-77 | Viết unit test svc-pond-config và web | – | [UT-PND](UNIT-TESTS.md#ut-pnd), [UT-WEB](UNIT-TESTS.md#ut-web), unit test bổ sung ở mục 4 của [UNIT-TESTS](UNIT-TESTS.md) | 17 | Trần Duy Tân |
| OOP-78 | Viết unit test svc-identity: đăng nhập và phiên | – | [UT-IDN](UNIT-TESTS.md#ut-idn) | 12 | Nguyễn Sun Sin |
| OOP-79 | Viết unit test hai service Python | – | [UT-PY](UNIT-TESTS.md#ut-py) | 7 | Trần Văn Ngọc Thắng |
| OOP-117 | Chặn deploy theo quality gate, diễn tập quay lui và CI unit test | – | – | – | Trần Văn Thái |
| OOP-118 | Hồi quy phân quyền và luồng chính cuối Sprint 4 | – | HQ-2, HQ-4 | – | Trần Văn Thái |

- 84 ca mới của tuần này: 67 ca nằm trong bảng trên, 12 ca đã đạt ở Sprint 3 (OOP-63, OOP-66, OOP-71), 5 ca OTA trên bo thật chuyển sang [K5-09](#task-test-tuần-5).
- OOP-100 chạy sớm 4 ca của Sprint 6: [TC-MON-03](test-cases/MON.md#tc-mon-03) (07, 08, 11) và [TC-MON-04](test-cases/MON.md#tc-mon-04) (03).
- OOP-117 gồm chặn deploy, quay lui, deploy lên VPS và `unit-tests.yml`.

**Chạy lại sau khi sửa lỗi của tuần 3**

| Bug | Lỗi | Ca chạy lại | Người sửa | Người chạy lại |
|---|---|---|---|---|
| OOP-91 | LOI-03-01 | [TC-MON-01](test-cases/MON.md#tc-mon-01) (08, 12), [TC-DEV-03](test-cases/DEV.md#tc-dev-03) (02, 03) | Trần Hồng Sơn | Trần Văn Ngọc Thắng |
| OOP-92 | LOI-03-02 | [TC-POND-06](test-cases/POND.md#tc-pond-06) (01, 02), [TC-POND-07](test-cases/POND.md#tc-pond-07) (01–04) | Nguyễn Phúc Cẩm Tú | Trần Hồng Sơn |
| OOP-93 | LOI-03-03 | [TC-MON-01](test-cases/MON.md#tc-mon-01) (04–06) | Nguyễn Phúc Cẩm Tú | Trần Duy Tân |
| OOP-94 | LOI-03-04 | `UT-FW-HB-EDGE` | Trần Văn Thái | Nguyễn Sun Sin |
| OOP-95 | LOI-03-05 | `TC-OOP37-04`, `TC-OOP37-06` | Nguyễn Phúc Cẩm Tú | Trần Hồng Sơn |

### Tuần 5 (09/01 – 15/01)

| Mục | Nội dung |
|---|---|
| Ca mới | FEED 61, DEV 23, ADM 11, OPS 11, INFRA 2, POND 2, AUTH 1, NFR 1 |
| Unit test | 27 ca `UNIT` của FEED, DEV, NFR. Bảng chân trị 128 dòng trên bản Python và bản C |
| Pipeline | Thêm bước chạy test C trên máy tính. Một dòng bảng chân trị sai là dừng |
| Hồi quy | HQ-1, HQ-2, HQ-4 |
| Phải có trước | Bộ giả lập nhận lệnh `FEEDER`, nếu thiếu thì 85 ca FEED bị chặn; chốt [V-04](TEST-PLAN.md#v-04), [V-10](TEST-PLAN.md#v-10), [V-12](TEST-PLAN.md#v-12); tải giả 5 V |
| An toàn | Chỉ dùng tải giả. Chưa nối máy cho ăn thật |
| Xong khi | 128/128 dòng đạt trên cả hai bản; 0 lỗi S1; bao phủ ≥ 70% |

#### Task test tuần 5

Chốt code 14/01, đóng sổ 15/01. Người rà soát: Trần Hồng Sơn; task của Trần Hồng Sơn do Trần Văn Thái duyệt.

| Mã | Nội dung | Tính năng | Ca kiểm thử | Số ca | P1 | Phải có trước | Người test dự kiến |
|---|---|---|---|---:|---:|---|---|
| K5-01A | Bảng chân trị 128 dòng trên bản Python và bản C, bốn hồ sơ an toàn, mặt nạ sai | Cổng an toàn Python (S5-01), khóa trên STM32 (S5-02) | [TC-FEED-03](test-cases/FEED.md#tc-feed-03) (01–05, 16–20), [TC-FEED-14](test-cases/FEED.md#tc-feed-14), [TC-NFR-15](test-cases/NFR.md#tc-nfr-15) (02), [TC-POND-10](test-cases/POND.md#tc-pond-10) (04) | 22 | 17 | Chốt [V-02](TEST-PLAN.md#v-02), [V-05](TEST-PLAN.md#v-05), [V-11](TEST-PLAN.md#v-11), [V-12](TEST-PLAN.md#v-12) | Trần Văn Ngọc Thắng |
| K5-01B | Chặn từng điều kiện khi gọi API, số đo cũ hoặc lỗi | Cổng an toàn Python (S5-01), khóa trên STM32 (S5-02) | [TC-FEED-03](test-cases/FEED.md#tc-feed-03) (06–14, 21, 23), [TC-FEED-04](test-cases/FEED.md#tc-feed-04) | 20 | 17 | Giả lập nhận lệnh `FEEDER`; chốt [V-04](TEST-PLAN.md#v-04), [V-29](TEST-PLAN.md#v-29) | Trần Hồng Sơn |
| K5-02 | Hạn mức ngày, khung giờ, thời gian nghỉ, qua mốc 00:00; đối chiếu số gam mỗi xung | Hồ sơ cho ăn (S5-03), web cấu hình (S5-05), hiệu chuẩn định lượng (S5-11) | [TC-FEED-01](test-cases/FEED.md#tc-feed-01) (01–15), [TC-FEED-02](test-cases/FEED.md#tc-feed-02) | 21 | 6 | Hệ số gam mỗi xung; chốt [V-11](TEST-PLAN.md#v-11), [V-17](TEST-PLAN.md#v-17) | Trần Duy Tân |
| K5-03 | Khóa an toàn tại bo: lệnh gửi thẳng qua MQTT, lệnh trùng, xung quá dài, lịch khi mất mạng, UART nhiễu | Khóa trên STM32 (S5-02), chuyển lệnh cho ăn (S5-04) | [TC-DEV-07](test-cases/DEV.md#tc-dev-07), [TC-DEV-08](test-cases/DEV.md#tc-dev-08), [TC-DEV-09](test-cases/DEV.md#tc-dev-09), [TC-INFRA-11](test-cases/INFRA.md#tc-infra-11) (02) | 17 | 15 | Tải giả 5 V; thiết bị thật cho 9 ca | Nguyễn Sun Sin |
| K5-04 | Xả tay và lịch cho ăn: bị chặn thì không có xung, hiện đúng lý do | Lệnh tay và lịch (S5-03), chuyển lệnh (S5-04), web xả tay (S5-05) | [TC-DEV-10](test-cases/DEV.md#tc-dev-10) | 7 | 6 | Giả lập nhận lệnh `FEEDER` | Trần Duy Tân |
| K5-05 | Cổng Admin: nhập lô, duyệt đơn, phân công, thống kê; cấp tài khoản mạch, in nhãn | Kho và duyệt đơn (S5-07), Cổng Admin (S5-08), cấp thiết bị (OOP-55) | [TC-ADM-01](test-cases/ADM.md#tc-adm-01), [TC-ADM-02](test-cases/ADM.md#tc-adm-02) (01, 03, 04) | 11 | 8 | Chốt [V-49](TEST-PLAN.md#v-49) | Trần Văn Thái |
| K5-06 | Cổng Kho: quét đúng, sai loại, mã đã xuất, thiếu món. Kèm unit test chuyển trạng thái đơn hàng và kho | Kho và duyệt đơn (S5-07), Cổng Kho (S5-09) | [TC-OPS-01](test-cases/OPS.md#tc-ops-01), [TC-OPS-02](test-cases/OPS.md#tc-ops-02) | 11 | 9 | Thiết bị thật cho 1 ca; chốt [V-48](TEST-PLAN.md#v-48) | Trần Hồng Sơn |
| K5-07 | Chạy lại chỉ số mô hình trên tập kiểm thử cố định, đo FPS, chuỗi số đo bị thiếu đoạn | Mô hình thị giác bản 1 (S5-06), dự báo nền (S5-10) | Viết mới trước tối thứ 3 | – | – | Tập dữ liệu đã gán nhãn | Trần Văn Ngọc Thắng |
| K5-08 | Khách quét QR, gắn ao, chờ kết nối; MAC của người khác hoặc chưa bàn giao | Khách tự kích hoạt (OOP-56) | [TC-POND-02](test-cases/POND.md#tc-pond-02) (07, 09), [TC-INFRA-12](test-cases/INFRA.md#tc-infra-12) (01) | 3 | 2 | Thiết bị thật cho 2 ca | Trần Văn Thái |
| K5-09 | Cập nhật firmware trên bo thật: gói hỏng, mất điện giữa lúc nạp, tự quay lui. Chuyển từ Sprint 4 | OTA trên ESP32 (OOP-58), cập nhật STM32 (OOP-60) | [TC-DEV-05](test-cases/DEV.md#tc-dev-05) (03, 08), [TC-DEV-06](test-cases/DEV.md#tc-dev-06) (01–03) | 5 | 4 | OOP-39, OOP-81 xong; thiết bị thật cho 5 ca | Nguyễn Sun Sin |
| K5-10 | Pipeline: thêm bước chạy test C, một dòng bảng chân trị sai là dừng | Jenkins | – | – | – | K5-01A có test C | Nguyễn Sun Sin |
| K5-11 | Hồi quy HQ-1, HQ-2, HQ-4; quyền xem camera của ao người khác | Toàn hệ thống | [TC-AUTH-02](test-cases/AUTH.md#tc-auth-02) (07) | 1 | 1 | Sau chốt code | Trần Văn Thái |

- 118 ca gồm 112 ca mới và 6 ca chuyển từ sprint trước: 5 ca của K5-09 và [TC-POND-10.04](test-cases/POND.md#tc-pond-1004).
- K5-07 chưa có ca thiết kế. Người test viết ca trước 21:00 thứ 3.

### Tuần 6 (16/01 – 22/01)

| Mục | Nội dung |
|---|---|
| Ca mới | FEED 73, MON 29, OPS 20, COM 8, ADM 2, AUTH 1, POND 1 |
| Unit test | [TC-FEED-05.04](test-cases/FEED.md#tc-feed-0504), [TC-FEED-05.05](test-cases/FEED.md#tc-feed-0505), [TC-FEED-06.06](test-cases/FEED.md#tc-feed-0606), [TC-FEED-08.04](test-cases/FEED.md#tc-feed-0804), công thức dự báo, phiếu bảo trì |
| Pipeline | Chạy nhận diện bằng video cố định, lưu mã băm tập dữ liệu |
| Hồi quy | HQ-1, HQ-2, HQ-3, HQ-4 |
| Phải có trước | Chốt [V-03](TEST-PLAN.md#v-03), [V-06](TEST-PLAN.md#v-06), [V-48](TEST-PLAN.md#v-48) **trước 16/01**. Tuần này có 52 ca chờ chốt, nhiều nhất trong các tuần |
| Xong khi | Chu trình cho ăn 4 bước chạy hết bằng video; ca khẩn cấp đạt; bao phủ ≥ 75% |

#### Task test tuần 6

Chốt code 21/01, đóng sổ 22/01. Người rà soát: Trần Văn Ngọc Thắng; task của Trần Văn Ngọc Thắng do Trần Văn Thái duyệt.

| Mã | Nội dung | Tính năng | Ca kiểm thử | Số ca | P1 | Phải có trước | Người test dự kiến |
|---|---|---|---|---:|---:|---|---|
| K6-01 | Phản xạ đói và mồi thử: cá đói, cá no, mất camera, bằng video cố định | Chu trình thích ứng (S6-01), web cho ăn thích ứng (S6-04) | [TC-FEED-05](test-cases/FEED.md#tc-feed-05) (01, 02, 04–07), [TC-FEED-06](test-cases/FEED.md#tc-feed-06) (01–03, 05, 06), [TC-FEED-07](test-cases/FEED.md#tc-feed-07) (01–04), [TC-FEED-03](test-cases/FEED.md#tc-feed-03) (15) | 16 | 7 | Video `VD-DOI`, `VD-NO`; chốt [V-06](TEST-PLAN.md#v-06), [V-28](TEST-PLAN.md#v-28) | Trần Văn Ngọc Thắng |
| K6-02 | Xả theo xung và ngắt sớm: cá tản, cám dư, hết hạn mức, rút mạng giữa lúc xả | Xả xung và ngắt sớm (S6-02), web cho ăn thích ứng (S6-04) | [TC-FEED-08](test-cases/FEED.md#tc-feed-08) (01–13), [TC-FEED-09](test-cases/FEED.md#tc-feed-09) (01–05) | 18 | 15 | Tải giả 5 V; thiết bị thật cho 2 ca; chốt [V-03](TEST-PLAN.md#v-03), [V-06](TEST-PLAN.md#v-06), [V-08](TEST-PLAN.md#v-08), [V-10](TEST-PLAN.md#v-10), [V-12](TEST-PLAN.md#v-12), [V-13](TEST-PLAN.md#v-13) | Nguyễn Sun Sin |
| K6-03 | Cho ăn khẩn cấp: đủ hai bước, hủy từng bước, sai mật khẩu, sai chủ ao, bo offline | Cho ăn khẩn cấp (S6-03) | [TC-FEED-12](test-cases/FEED.md#tc-feed-12), [TC-FEED-13](test-cases/FEED.md#tc-feed-13) | 25 | 14 | Chốt [V-19](TEST-PLAN.md#v-19), [V-20](TEST-PLAN.md#v-20), [V-21](TEST-PLAN.md#v-21) | Trần Hồng Sơn |
| K6-04 | Dự báo sớm: chuỗi suy giảm dần, chuỗi nhiễu, ao mới chưa đủ dữ liệu. Kèm unit test công thức dự báo | Cảnh báo sớm (S6-05) | [TC-MON-05](test-cases/MON.md#tc-mon-05) (01–06, 08), [TC-MON-06](test-cases/MON.md#tc-mon-06) | 9 | 4 | Chốt [V-40](TEST-PLAN.md#v-40) | Trần Văn Thái |
| K6-05 | Trợ lý RAG: số đo đúng, trích dẫn có thật, hỏi ngoài phạm vi, ao người khác. Kèm unit test chọn đoạn tài liệu | Nhúng SOP (S6-06), trợ lý (S6-07) | [TC-MON-07](test-cases/MON.md#tc-mon-07) (01–04, 06, 07), [TC-MON-08](test-cases/MON.md#tc-mon-08), [TC-AUTH-02](test-cases/AUTH.md#tc-auth-02) (08) | 11 | 6 | Bộ SOP (OOP-89) | Trần Văn Thái |
| K6-06 | Giao lắp, bảo hành, bảo trì, đổi bo, đóng phiếu; khách theo dõi đơn; luồng quản trị trọn vẹn. Kèm unit test chuyển trạng thái phiếu | Cổng giao lắp (S6-08), phiếu bảo hành và bảo trì (S6-09) | [TC-OPS-03](test-cases/OPS.md#tc-ops-03), [TC-OPS-04](test-cases/OPS.md#tc-ops-04), [TC-OPS-05](test-cases/OPS.md#tc-ops-05), [TC-COM-03](test-cases/COM.md#tc-com-03), [TC-COM-01](test-cases/COM.md#tc-com-01) (06), [TC-ADM-02](test-cases/ADM.md#tc-adm-02) (02, 05) | 24 | 17 | Cổng Admin và Cổng Kho của Sprint 5; chốt [V-47](TEST-PLAN.md#v-47), [V-48](TEST-PLAN.md#v-48), [V-49](TEST-PLAN.md#v-49), [V-50](TEST-PLAN.md#v-50), [V-51](TEST-PLAN.md#v-51) | Trần Duy Tân |
| K6-07 | Cổng CSKH: nhận phiếu, trả lời, chuyển bảo trì, hai người cùng nhận | Cổng CSKH (S6-10) | [TC-OPS-06](test-cases/OPS.md#tc-ops-06) | 6 | 4 | Chốt [V-48](TEST-PLAN.md#v-48), [V-49](TEST-PLAN.md#v-49) | Trần Duy Tân |
| K6-08 | Vùng ăn riêng từng ao, chạy thử nhận diện, đổi vùng thì tự tắt thích ứng; hiện lượng đã dùng và lý do bị chặn | Hồ sơ cho ăn (S5-03), web cấu hình (S5-05), web cho ăn thích ứng (S6-04) | [TC-FEED-15](test-cases/FEED.md#tc-feed-15), [TC-FEED-16](test-cases/FEED.md#tc-feed-16), [TC-FEED-17](test-cases/FEED.md#tc-feed-17), [TC-FEED-01](test-cases/FEED.md#tc-feed-01) (16), [TC-FEED-03](test-cases/FEED.md#tc-feed-03) (22) | 14 | 4 | Chốt [V-06](TEST-PLAN.md#v-06) | Trần Văn Ngọc Thắng |
| K6-09 | Phần cảnh báo còn lại: nội dung tin, lọc lịch sử, gộp sự cố, kênh riêng từng chỉ số | Cảnh báo đa kênh (OOP-84), trung tâm cảnh báo (OOP-85) | [TC-MON-03](test-cases/MON.md#tc-mon-03) (07–09, 11, 13, 14), [TC-MON-04](test-cases/MON.md#tc-mon-04) (01, 03–05), [TC-POND-08](test-cases/POND.md#tc-pond-08) (04) | 11 | 7 | Chốt [V-36](TEST-PLAN.md#v-36), [V-42](TEST-PLAN.md#v-42) | Nguyễn Sun Sin |
| K6-10 | Pipeline: chạy nhận diện bằng video cố định, lưu mã băm tập dữ liệu | Jenkins | – | – | – | K6-01 có test tự động | Nguyễn Sun Sin |
| K6-11 | Hồi quy HQ-1, HQ-2, HQ-3, HQ-4 | Toàn hệ thống | – | – | – | Sau chốt code | Trần Văn Thái |

- K6-09: 4 ca đã xếp chạy sớm ở OOP-100. Ca nào đạt ở tuần 4 thì chỉ chạy lại khi mã cảnh báo thay đổi.
- K6-08 phải xong phần chạy thử nhận diện trước K6-01, vì chưa chạy thử đạt thì không bật được thích ứng.

### Tuần 7 (23/01 – 29/01)

| Mục | Nội dung |
|---|---|
| Ca mới | NFR 54, MICRO 19, FEED 5 (bể thật), MON 2 |
| Unit test | Chỉ bù cho service còn dưới 80% |
| Pipeline | Lượt chạy tải 500 node trên máy CI vào ban đêm |
| Hồi quy | HQ-1 đến HQ-4, HQ-H |
| Lịch riêng | Lượt chạy 72 giờ bắt đầu **chậm nhất 20:00 CN 24/01** để có kết quả trước thứ 5. Trong lúc đó không deploy và không chạy ca gây lỗi trên cùng hệ thống. Bể thật chạy thứ 3 và thứ 4 |
| An toàn | Bể thật cần người giữ an toàn, sục khí dự phòng và quyết định cho rủi ro rơ-le kẹt [V-24](TEST-PLAN.md#v-24) |
| Xong khi | Mọi ca P1 của sáu tuần đã có kết luận; bao phủ ≥ 80%; ≥ 80% ca P1 không cần phần cứng đã tự động |

#### Task test tuần 7

Chốt code 28/01, đóng sổ 29/01. Người rà soát: Nguyễn Sun Sin; task của Nguyễn Sun Sin do Trần Văn Thái duyệt.

| Mã | Nội dung | Tính năng | Ca kiểm thử | Số ca | P1 | Phải có trước | Người test dự kiến |
|---|---|---|---|---:|---:|---|---|
| K7-01 | Trọn luồng trên bể thật, chuyển bo từ ao RAS sang bể ươm. Chạy T3 26/01 và T4 27/01 | Tích hợp (S7-01), hai ao song song (S7-06), hiệu chuẩn (S7-07) | [TC-NFR-14](test-cases/NFR.md#tc-nfr-14), [TC-FEED-05](test-cases/FEED.md#tc-feed-05) (03), [TC-FEED-06](test-cases/FEED.md#tc-feed-06) (04), [TC-FEED-07](test-cases/FEED.md#tc-feed-07) (05), [TC-FEED-08](test-cases/FEED.md#tc-feed-08) (14), [TC-FEED-09](test-cases/FEED.md#tc-feed-09) (06) | 7 | 6 | Bể thật, sục khí dự phòng, [V-24](TEST-PLAN.md#v-24); chốt [V-06](TEST-PLAN.md#v-06), [V-13](TEST-PLAN.md#v-13) | Trần Duy Tân, Nguyễn Sun Sin giữ an toàn |
| K7-02 | Dừng từng service 10 phút, 1.000 sự kiện trùng, hàng đợi lỗi, outbox. Chạy trên máy cá nhân | Diễn tập cô lập lỗi (S7-03) | [TC-MICRO-01](test-cases/MICRO.md#tc-micro-01), [TC-MICRO-02](test-cases/MICRO.md#tc-micro-02), [TC-MON-07](test-cases/MON.md#tc-mon-07) (05) | 12 | 10 | Chốt [V-41](TEST-PLAN.md#v-41) | Trần Văn Ngọc Thắng |
| K7-03 | Triển khai lại từng service, kiểm tra sức khỏe, truy vết 20 giao dịch. Chạy trên máy cá nhân | Quan sát hệ thống (S7-04) | [TC-MICRO-03](test-cases/MICRO.md#tc-micro-03), [TC-MICRO-04](test-cases/MICRO.md#tc-micro-04) | 8 | 7 | – | Trần Văn Ngọc Thắng |
| K7-04 | Bảo mật: chéo vai trò, chéo ao, chéo schema, quét cổng, TLS, nhật ký kiểm toán, gói OTA sai chữ ký | Siết bảo mật (S7-05) | [TC-NFR-05](test-cases/NFR.md#tc-nfr-05), [TC-NFR-06](test-cases/NFR.md#tc-nfr-06), [TC-NFR-07](test-cases/NFR.md#tc-nfr-07), [TC-NFR-08](test-cases/NFR.md#tc-nfr-08) | 17 | 15 | Bo thật dùng chung với K7-08; thiết bị thật cho 1 ca; chốt [V-21](TEST-PLAN.md#v-21), [V-52](TEST-PLAN.md#v-52) | Trần Hồng Sơn |
| K7-05 | Tải 500 node và 50 người dùng, độ trễ lệnh, video, biểu đồ, trợ lý. Chạy trên máy CI ban đêm | Giả lập 500 node (S7-09), trợ lý (S6-07), biểu đồ (OOP-86) | [TC-NFR-01](test-cases/NFR.md#tc-nfr-01) (01, 03), [TC-NFR-02](test-cases/NFR.md#tc-nfr-02), [TC-NFR-03](test-cases/NFR.md#tc-nfr-03) | 9 | 7 | Thiết bị thật cho 1 ca; chốt [V-41](TEST-PLAN.md#v-41), [V-54](TEST-PLAN.md#v-54) | Trần Văn Thái |
| K7-06 | Năm người dùng thử, Lighthouse 6 cổng, bàn phím, bốn trình duyệt | Hoàn thiện giao diện (S7-08) | [TC-NFR-12](test-cases/NFR.md#tc-nfr-12), [TC-NFR-13](test-cases/NFR.md#tc-nfr-13) (01, 03–05), [TC-NFR-16](test-cases/NFR.md#tc-nfr-16) | 8 | 1 | Năm người dùng thử; chốt [V-56](TEST-PLAN.md#v-56) | Trần Duy Tân |
| K7-07 | Độ bao phủ, kiểm thử hợp đồng, chạy lại ca của Bug đã sửa. Bù unit test cho service dưới 80% | Sửa lỗi từ kiểm thử (S7-02) | [TC-NFR-15](test-cases/NFR.md#tc-nfr-15) (01, 03–05) | 4 | 2 | – | Trần Hồng Sơn |
| K7-08 | Đo trên bo thật: độ trễ, SRAM và CPU, bộ đệm 17.280 bản ghi, mất mạng, OTA lỗi | Đo tài nguyên bo (S7-09), lưu đệm (OOP-81), OTA (OOP-58) | [TC-NFR-01](test-cases/NFR.md#tc-nfr-01) (02, 04), [TC-NFR-04](test-cases/NFR.md#tc-nfr-04), [TC-NFR-10](test-cases/NFR.md#tc-nfr-10), [TC-NFR-11](test-cases/NFR.md#tc-nfr-11), [TC-MON-05](test-cases/MON.md#tc-mon-05) (07) | 12 | 10 | Thiết bị thật cho 10 ca | Nguyễn Sun Sin |
| K7-09 | Chạy 72 giờ trên VPS, bắt đầu chậm nhất 20:00 CN 24/01; sao lưu hằng ngày, khôi phục từ bản sao lưu | Quan sát và sao lưu (S7-04) | [TC-NFR-09](test-cases/NFR.md#tc-nfr-09) | 3 | 3 | Bản ổn định trên VPS trước 24/01; chốt [V-53](TEST-PLAN.md#v-53) | Nguyễn Sun Sin |
| K7-10 | Hồi quy HQ-1 đến HQ-4, HQ-H | Toàn hệ thống | – | – | – | Sau chốt code | Trần Văn Thái |

- K7-01, K7-04 và K7-08 dùng chung một bo thật. Bể thật giữ bo thứ 3 và thứ 4, hai task kia dùng bo các ngày còn lại.
- K7-09 chạy trên VPS. Trong 72 giờ đó không deploy lên VPS, không chạy ca gây lỗi hoặc ca tải trên VPS.

### Tuần 8 (30/01 – 03/02)

| Ngày | Việc |
|---|---|
| T7 30/01 | Đóng băng mã, tạo bản phát hành thử, deploy lên VPS |
| CN 31/01 | HQ-5: mọi ca P1 và P2 tự động |
| T2 01/02 | Ca thủ công, bốn trình duyệt, diễn tập khôi phục CSDL |
| T3 02/02 | Sửa lỗi chặn phát hành, chạy lại |
| T4 03/02 | 12:00 rà [danh sách phát hành](TEST-PLAN.md#13-danh-sách-kiểm-tra-trước-phát-hành), 17:00 đóng sổ, 20:00 họp go/no-go |

Không thêm tính năng. Thứ 5 04/02 để dự phòng.

#### Task test tuần 8

Người rà soát: Trần Duy Tân; task của Trần Duy Tân do Trần Văn Thái duyệt.

| Mã | Nội dung | Ca kiểm thử | Số ca | P1 | Hạn | Người test dự kiến |
|---|---|---|---:|---:|---|---|
| K8-02A | Hồi quy HQ-5, phần tự động (S8-05) | Mọi ca P1, P2 có `Execution_Mode` là `AUTOMATED` | 356 | 248 | CN 31/01 | Trần Văn Thái |
| K8-02B | Hồi quy HQ-5, phần thủ công: AUTH, ADM, COM, OPS | [AUTH](test-cases/AUTH.md), [ADM](test-cases/ADM.md), [COM](test-cases/COM.md), [OPS](test-cases/OPS.md) | 39 | 25 | T2 01/02 | Trần Hồng Sơn |
| K8-02C | Hồi quy HQ-5, phần thủ công: POND, MON và giao diện trên bốn trình duyệt | [POND](test-cases/POND.md), [MON](test-cases/MON.md), [TC-NFR-12](test-cases/NFR.md#tc-nfr-12), [TC-NFR-13](test-cases/NFR.md#tc-nfr-13), [TC-NFR-16](test-cases/NFR.md#tc-nfr-16) | 40 | 22 | T2 01/02 | Trần Duy Tân |
| K8-02D | Hồi quy HQ-5, phần thủ công: DEV, INFRA | [DEV](test-cases/DEV.md), [INFRA](test-cases/INFRA.md) | 42 | 36 | T2 01/02 | Nguyễn Sun Sin |
| K8-02E | Hồi quy HQ-5, phần thủ công: FEED, MICRO | [FEED](test-cases/FEED.md), [MICRO](test-cases/MICRO.md) | 38 | 21 | T2 01/02 | Trần Văn Ngọc Thắng |
| K8-02F | Hồi quy HQ-5, phần thủ công: NFR còn lại | [NFR](test-cases/NFR.md), trừ TC-NFR-09, 12, 13, 16 | 23 | 21 | T2 01/02 | Trần Văn Thái |
| K8-01 | Diễn tập khôi phục CSDL, đo thời gian khôi phục; rà log 72 giờ của K7-09 (S8-01) | [TC-NFR-09.02](test-cases/NFR.md#tc-nfr-0902) | 1 | 1 | T2 01/02 | Nguyễn Sun Sin |
| K8-04 | Cài hệ thống từ đầu theo hướng dẫn sử dụng và triển khai (S8-06) | – | – | – | T2 01/02 | Trần Hồng Sơn |
| K8-05 | Chạy lại ca của lỗi chặn phát hành (S8-05) | Ca đã `FAILED` | – | – | T3 02/02 | Người đã chạy ca đó |
| K8-06 | Rà danh sách phát hành, đề nghị go/no-go | [TEST-PLAN mục 13](TEST-PLAN.md#13-danh-sách-kiểm-tra-trước-phát-hành) | – | – | T4 03/02, 12:00 | Trần Văn Thái |
| K8-03 | Báo cáo kiểm thử tổng kết: kết quả theo yêu cầu, lỗi còn mở, bằng chứng (S8-04) | Toàn bộ | – | – | T4 03/02, 17:00 | Trần Văn Thái |

- Phần thủ công có 182 ca, trong đó 125 ca P1, mà chỉ có một ngày. Chạy P1 trước, không kịp thì bỏ P2 theo [mục 3](#3-nhịp-mỗi-tuần) và ghi vào báo cáo tổng kết.
- K8-02 chạy trên bản phát hành đã đóng băng ngày 30/01. Ca cần bo thật hoặc bể thật do Nguyễn Sun Sin xếp lịch.

## 7. Báo cáo và họp tuần

### Báo cáo

Mỗi tuần một file `weekly/week-NN.docx`, chép từ [mẫu](templates/WEEKLY-REPORT-TEMPLATE.docx). Báo cáo soạn bằng Word, chữ Times New Roman, cùng kiểu với `REPORT.docx`. Có số của tuần này cạnh tuần trước, việc đã làm, lỗi, việc trễ và kế hoạch tuần sau.

| Số liệu | Lấy từ đâu | Ai gửi |
|---|---|---|
| Ca đạt, không đạt, bị chặn | CSV của từng task, lượt cuối cùng | Tester, trước 17:00 |
| Unit test, coverage, quality gate | Jenkins, SonarQube | CI/CD, trước 17:00 |
| Lỗi | Mục lỗi còn mở trong `REPORT.docx` của từng task | Tester, trước 17:00 |
| Task đúng hạn, trễ | Giờ chuyển `Done` trên Jira và giờ merge PR | Test Lead |

Không ghi `Done` khi PR chưa merge. Không gộp ca bị chặn vào ca đạt.

### Lỗi đi từ ca test tới task sửa

**Không tạo Bug trên Jira trong sprint phát hiện lỗi.**

| Bước | Lúc | Việc | Ai | Ghi ở đâu |
|---:|---|---|---|---|
| 1 | Khi ca không đạt | Ghi `FAILED`, kết quả thực tế, bằng chứng. Mô tả lỗi trong report | Tester | CSV và `REPORT.docx` của task |
| 2 | Thứ 6, 18:00 | Gom lỗi của mọi task, đặt mã `LOI-<tuần>-<số>` | Test Lead | Mục 5 của `weekly/week-NN.docx` |
| 3 | Thứ 6, 20:00 | Duyệt từng lỗi: mức độ, người sửa, sửa sprint sau hay để lại kèm lý do | Cả nhóm | Biên bản họp |
| 4 | Thứ 7, 09:00 | Tạo task sửa lỗi **trong sprint kế tiếp**, nhãn `kiem-chung`, nối với task tính năng, ghi mã `LOI-*` | Test Lead | Jira, rồi ghi mã task vào mục 5.2 của báo cáo tuần kế tiếp |
| 5 | Trong sprint kế tiếp | Sửa ở repo OOSD, đồng bộ, chạy lại ca lỗi | Người viết tính năng, Tester | Dòng CSV mới, ghi `Execution_ID` cũ |

- Task test vẫn được `Done` khi có ca `FAILED`, nếu hồ sơ đầy đủ và đã duyệt.
- Lỗi mất an toàn, mất dữ liệu, lộ thông tin hoặc chặn việc test: báo nhóm ngay, không chờ thứ 6. Vẫn ghi vào report, vẫn không tạo Bug trong sprint.
- Lỗi tìm thấy ở Sprint 8 không còn sprint sau. Nhóm quyết ở cuộc họp go/no-go: sửa ngay hay ghi vào danh sách lỗi đã biết.

### Họp cuối tuần, 45 phút

| Phút | Nội dung | Người nói |
|---|---|---|
| 0–5 | Quyết định tuần trước đã làm chưa | Test Lead |
| 5–15 | Demo bản vừa deploy | CI/CD |
| 15–25 | Số liệu tuần này so với tuần trước | Test Lead |
| 25–35 | Duyệt từng lỗi trong danh sách: mức, người sửa, sửa sprint sau hay để lại. Ca bị chặn, việc trễ | Tester |
| 35–45 | Chốt `V-xx`, việc và người của tuần sau | Cả nhóm |

Biên bản ghi riêng, không đưa vào báo cáo tuần. Mỗi quyết định có người làm và hạn.

## 8. Chưa kiểm chứng

- Chưa cài Jenkins và SonarQube. Các mục cấu hình dựa trên tài liệu chính thức.
- Chưa thử quality gate ở lượt quét đầu tiên, khi chưa có mã cũ để so.
- Chưa thử SonarQube đọc `coverage.xml` của Python và `lcov.info` của web. Đường dẫn trong hai file đã là tương đối từ gốc repo. Kiểm ở lượt quét đầu.
- Mức bao phủ từng tuần và phân vai là đề xuất, chờ nhóm duyệt.

## 9. Nguồn

- SonarQube Community Build: [ngôn ngữ hỗ trợ](https://docs.sonarsource.com/sonarqube-community-build/analyzing-source-code/languages/overview), [yêu cầu máy](https://docs.sonarsource.com/sonarqube-community-build/server-installation/server-host-requirements), [coverage](https://docs.sonarsource.com/sonarqube-community-build/analyzing-source-code/test-coverage/overview), [quality gate](https://docs.sonarsource.com/sonarqube-community-build/quality-standards-administration/managing-quality-gates/introduction-to-quality-gates), [mã mới](https://docs.sonarsource.com/sonarqube-community-build/user-guide/about-new-code/), [Java](https://docs.sonarsource.com/sonarqube-community-build/analyzing-source-code/languages/java/)
- Jenkins: [cài bằng Docker](https://www.jenkins.io/doc/book/installing/docker/), [Pipeline với Docker](https://www.jenkins.io/doc/book/pipeline/docker/), [bước SonarQube](https://www.jenkins.io/doc/pipeline/steps/sonar/)
- CodeceptJS: [chạy trên Playwright](https://codecept.io/playwright/)
- Lịch nghỉ Tết 2027: [Thư viện Pháp luật](https://thuvienphapluat.vn/hoi-dap-phap-luat/tet-nguyen-dan-2027-vao-ngay-nao-duong-lich-138080787.html), [VTC News](https://vtcnews.vn/lich-nghi-tet-duong-lich-va-tet-nguyen-dan-2027-ar1054404.html)
