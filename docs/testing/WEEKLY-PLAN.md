# Kế hoạch kiểm thử theo tuần

| Mục | Giá trị |
|---|---|
| Phiên bản | 0.1 (bản nháp chờ duyệt) |
| Ngày soạn | 26/12/2026 |
| Phạm vi | Sprint 3 đến Sprint 8, mỗi sprint một tuần. Kết quả Sprint 1 ở [báo cáo tuần 1](weekly/week-01.docx), Sprint 2 ở [báo cáo tuần 2](weekly/week-02.docx) |
| Người duyệt, ngày duyệt | Để trống tới khi nhóm duyệt |

Tài liệu này nói ai làm gì, lúc nào, bằng công cụ nào. Chiến lược và điều kiện phát hành ở [TEST-PLAN.md](TEST-PLAN.md), các bước của từng ca ở [test-cases](test-cases/README.md).

## Yêu cầu của thầy và chỗ đáp ứng

| Yêu cầu | Đáp ứng | Mục |
|---|---|---|
| Chọn SonarQube hoặc CodeceptJS | **SonarQube** | [1](#1-công-cụ) |
| Dùng Jenkins để deploy | Pipeline 10 bước, chỉ deploy khi mọi bước trước đạt | [5](#5-pipeline-jenkins) |
| Plan test cho mỗi tuần | Tuần 3 theo từng ngày, tuần 4–8 theo mục tiêu | [6](#6-kế-hoạch-từng-tuần) |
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

"P1 chạy được" là số ca P1 không chờ chốt yêu cầu và không chờ thiết bị. Đây là phần nhóm cam kết, với điều kiện tính năng merge đúng giờ chốt.

| Tuần | Ngày | Ca mới | P1 | P1 chạy được | Chờ chốt | Chờ thiết bị | Trọng tâm |
|---:|---|---:|---:|---:|---:|---:|---|
| 3 | 26/12 – 01/01 | 86 | 65 | 60 | 6 | 4 | Jenkins, SonarQube, 50 unit test, ngưỡng, `Hide`/`Disable` |
| 4 | 02/01 – 08/01 | 84 | 51 | 31 | 14 | 17 | Rơ-le, đồng bộ bù, OTA, cửa hàng |
| 5 | 09/01 – 15/01 | 112 | 80 | 62 | 16 | 12 | Khóa an toàn cho ăn 128 dòng × 2 bản |
| 6 | 16/01 – 22/01 | 134 | 78 | 49 | 54 | 2 | Cho ăn thích ứng, khẩn cấp, dự báo, trợ lý |
| 7 | 23/01 – 29/01 | 80 | 61 | 40 | 18 | 18 | Đầu-cuối, tải, chịu lỗi, bể thật |
| 8 | 30/01 – 03/02 | – | – | – | – | – | Chạy lại toàn bộ, go/no-go |

Sprint 2 không phải chạy lại từ đầu. Trong 59 ca thiết kế, nhóm đã chạy 36 ca, 9 ca chạy một phần. Tuần 3 chỉ chạy thêm [14 ca còn thiếu](TRACEABILITY.md#ca-sprint-2-đã-có-kết-quả), trong đó 4 ca P1. Cộng 60 ca P1 mới và 50 unit test, khối lượng vẫn lớn nên phải tự động hóa ngay từ lúc viết ca.

### Tuần 3 (26/12 – 01/01)

**Việc chặn.** Chưa xong bốn việc này thì kế hoạch tuần 3 không chạy được:

| # | Việc | Vai trò | Hạn |
|---:|---|---|---|
| 1 | Merge `sprint-2` vào `main` ở OOSD, chạy tay đồng bộ, tạo nhánh `sprint-3` | Trưởng nhóm | CN 27/12 |
| 2 | Tạo 12 task `kiem-chung` cho OOP-32, OOP-33, OOP-36 đến OOP-39, OOP-41 đến OOP-45, OOP-51. Giao người cho các task tính năng đang trống | Test Lead | CN 27/12 |
| 3 | Cài Jenkins, SonarQube trên [máy CI](#máy-ci) (OOP-74) | Trần Văn Thái | T2 28/12 |
| 4 | PR ở OOSD thêm `spring-boot-starter-test` | Người viết tính năng | T2 28/12 |

[V-07](TEST-PLAN.md#v-07), [V-14](TEST-PLAN.md#v-14), [V-15](TEST-PLAN.md#v-15), [V-57](TEST-PLAN.md#v-57) đã chốt ngày 27/12/2026. [V-35](TEST-PLAN.md#v-35) và [V-36](TEST-PLAN.md#v-36) chốt một phần ngày 01/01/2027.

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
| Phải có trước | Bộ giả lập nhận lệnh (OOP-36); chốt [V-55](TEST-PLAN.md#v-55); máy có Safari; bo mạch cho 17 ca chờ thiết bị |
| Xong khi | Ca mất số đo và OTA lỗi chạy được trên giả lập đã có kết luận; bao phủ ≥ 60% |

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

### Tuần 6 (16/01 – 22/01)

| Mục | Nội dung |
|---|---|
| Ca mới | FEED 73, MON 29, OPS 20, COM 8, ADM 2, AUTH 1, POND 1 |
| Unit test | [TC-FEED-05.04](test-cases/FEED.md#tc-feed-0504), [TC-FEED-05.05](test-cases/FEED.md#tc-feed-0505), [TC-FEED-06.06](test-cases/FEED.md#tc-feed-0606), [TC-FEED-08.04](test-cases/FEED.md#tc-feed-0804), công thức dự báo, phiếu bảo trì |
| Pipeline | Chạy nhận diện bằng video cố định, lưu mã băm tập dữ liệu |
| Hồi quy | HQ-1, HQ-2, HQ-3, HQ-4 |
| Phải có trước | Chốt [V-03](TEST-PLAN.md#v-03), [V-06](TEST-PLAN.md#v-06), [V-48](TEST-PLAN.md#v-48) **trước 16/01**. Tuần này có 54 ca chờ chốt, nhiều nhất trong các tuần |
| Xong khi | Chu trình cho ăn 4 bước chạy hết bằng video; ca khẩn cấp đạt; bao phủ ≥ 75% |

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

### Tuần 8 (30/01 – 03/02)

| Ngày | Việc |
|---|---|
| T7 30/01 | Đóng băng mã, tạo bản phát hành thử, deploy lên VPS |
| CN 31/01 | HQ-5: mọi ca P1 và P2 tự động |
| T2 01/02 | Ca thủ công, bốn trình duyệt, diễn tập khôi phục CSDL |
| T3 02/02 | Sửa lỗi chặn phát hành, chạy lại |
| T4 03/02 | 12:00 rà [danh sách phát hành](TEST-PLAN.md#13-danh-sách-kiểm-tra-trước-phát-hành), 17:00 đóng sổ, 20:00 họp go/no-go |

Không thêm tính năng. Thứ 5 04/02 để dự phòng.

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
