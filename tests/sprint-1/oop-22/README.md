# Kiểm chứng OOP-9 — Thẻ pH thời gian thực trên dashboard (OOP-22)

Bộ kiểm thử độc lập (Playwright TypeScript theo mô hình POM + Unit Test `telemetry.ts`) đối chiếu tiêu chí nghiệm thu của **OOP-9** ([PR #24](https://github.com/ngnsusinn/aquacare-oosd/pull/24), commit `89bbb654dc93587039a1b2434c09630aa590db6a8099a6c23382d4abfb6baf49`) tích hợp cùng hạ tầng và dịch vụ trên nhánh `sprint-1` (`841046e6b818852850a28b9dd6f33de1026e8e6b760be95213f138050726b1af`).

## Cấu trúc thư mục

```text
tests/sprint-1/oop-22/
├── playwright.config.ts
├── src/
│   ├── pages/
│   │   ├── PondConnectPage.ts      # Page Object form /farmer/ponds
│   │   └── PhCardComponent.ts      # Page Object thẻ Độ pH
│   └── utils/
│       ├── evidenceRecorder.ts     # Ghi kết quả thực thi JSON theo từng ca
│       ├── metrics.ts              # Tính min/median/p95/max độ trễ và định dạng GMT+7
│       ├── mockGatewayServer.ts    # WebSocket gateway có kiểm soát cho 07A/07B/08A/08B
│       └── processHelpers.ts       # Quản lý Vite dev, dev:mock, simulator.py, Docker
├── tests/
│   ├── unit/
│   │   └── telemetry.unit.spec.ts  # 9 unit test kiểm tra trực tiếp readPh() trong telemetry.ts
│   └── e2e/
│       ├── mock-and-ui.spec.ts     # Bộ CI-safe: TC-OOP9-05A..05D, 06, 07A, 07B, 08A, 08B
│       └── kong-integration.spec.ts # Bộ tích hợp Kong thật: TC-OOP9-01..04, 05B-KONG, 07C
└── scripts/
    ├── run-build-checks.mjs        # Chạy npm ci, typecheck, lint, build trên web/
    ├── generate-csv.mjs            # Xuất CSV 27 cột (UTF-8 BOM, CRLF), provenance, SHA256SUMS
    ├── build_report.py             # Sinh báo cáo Word đơn sắc REPORT.docx từ mẫu chung
    └── build_report_pdf.py         # Biên dịch báo cáo PDF đơn sắc REPORT.pdf bằng pdflatex (TeX Live)
```

## 1. Chuẩn bị nguồn kiểm chứng cô lập

Không sửa mã sản phẩm trong repo test. Checkout riêng commit PR #24 (frontend) và nhánh `sprint-1` (backend + simulator) vào thư mục tạm:

```powershell
# Frontend PR #24
git clone --no-checkout https://github.com/ngnsusinn/aquacare-oosd.git /tmp/pr24-src
git -C /tmp/pr24-src fetch origin refs/pull/24/head:pr24
git -C /tmp/pr24-src checkout pr24
Copy-Item /tmp/pr24-src/web/.env.example /tmp/pr24-src/web/.env.local

# Cài phụ thuộc cho bộ test OOP-22
cd tests/sprint-1/oop-22
npm ci
```

## 2. Chạy bộ Build, Unit Test và Mock/UI (không cần Docker/Kong)

```powershell
$env:AQUACARE_WEB_DIR = "<đường-dẫn>/pr24-src/web"
$env:OOP22_EVIDENCE_DIR = "<repo>/docs/testing/sprint-1/oop-22/RUN-YYYYMMDD-01"

node scripts/run-build-checks.mjs --web $env:AQUACARE_WEB_DIR --evidence $env:OOP22_EVIDENCE_DIR
npm run test:unit
npm run test:headed   # hoặc npm run test:ci để chạy headless
```

## 3. Chạy bộ tích hợp qua Kong thật (TC-OOP9-01..04, 05B-KONG, 07C)

Khởi chạy stack Docker Compose cô lập từ nhánh `sprint-1` gồm:
- `kong:3.8` (`infra/kong/kong.yml`, mở `127.0.0.1:8000`)
- `eclipse-mosquitto:2.0.20` (`deploy/mosquitto/` ACL, mở `127.0.0.1:1883`)
- `pgvector/pgvector:pg15` (`db/init/` 7 schema/7 role OOP-3, `127.0.0.1:5432`)
- `rabbitmq:3.13-management-alpine` (`infra/rabbitmq/`)
- `svc-iot-device` (build từ `services/svc-iot-device/Dockerfile`, Flyway V1, `127.0.0.1:8083`)

Cài `paho-mqtt` cho Python từ `tools/node-simulator/requirements.txt`, sau đó chạy:

```powershell
$env:AQUACARE_WEB_DIR = "<đường-dẫn>/pr24-src/web"
$env:AQUACARE_SIMULATOR_PY = "<đường-dẫn>/tools/node-simulator/simulator.py"
$env:AQUACARE_PYTHON = "<đường-dẫn-python-có-paho-mqtt>"
$env:OOP22_EVIDENCE_DIR = "<repo>/docs/testing/sprint-1/oop-22/RUN-YYYYMMDD-01"

npm run test:kong:headed
```

> Lưu ý: để kiểm chứng `TC-OOP9-06` đúng điều kiện độc lập hoàn toàn, dừng stack Docker (`docker compose down -v`) trước khi chạy `mock-and-ui.spec.ts`.

## 4. Tổng hợp CSV và sinh báo cáo Word / PDF

```powershell
node scripts/generate-csv.mjs --evidence "../../../docs/testing/sprint-1/oop-22/RUN-20261221-01" --web "$env:AQUACARE_WEB_DIR"
python scripts/build_report.py --template "../../../docs/testing/templates/TEST-REPORT-TEMPLATE.docx" --evidence "../../../docs/testing/sprint-1/oop-22/RUN-20261221-01" --output "../../../docs/testing/sprint-1/oop-22/REPORT.docx"
python scripts/build_report_pdf.py --evidence "../../../docs/testing/sprint-1/oop-22/RUN-20261221-01" --output "../../../docs/testing/sprint-1/oop-22/REPORT.pdf"
```

## CI tự động

Workflow [`.github/workflows/oop09-verification.yml`](../../../.github/workflows/oop09-verification.yml) chạy tự động trên GitHub Actions khi PR thay đổi `tests/sprint-1/oop-22/**` hoặc kích hoạt thủ công (`workflow_dispatch`): kiểm tra `npm ci`, `typecheck`, `lint`, `build`, 9 unit test `telemetry.ts` và toàn bộ ca giao diện/mock (`TC-OOP9-05A`–`05D`, `06`, `07A`, `07B`, `08A`, `08B`).

## Hồ sơ lượt chạy chính thức

- [Báo cáo PDF (`REPORT.pdf`, biên dịch bằng `pdflatex`)](../../../docs/testing/sprint-1/oop-22/REPORT.pdf)
- [Báo cáo Word (`REPORT.docx`)](../../../docs/testing/sprint-1/oop-22/REPORT.docx)
- [Nhật ký thực thi CSV (`RUN-20261221-01/test-results.csv`)](../../../docs/testing/sprint-1/oop-22/RUN-20261221-01/test-results.csv)
- [Thư mục bằng chứng (`RUN-20261221-01/`)](../../../docs/testing/sprint-1/oop-22/RUN-20261221-01/)
