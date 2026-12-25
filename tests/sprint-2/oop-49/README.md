# Kiểm thử OOP-49 — Web: đăng nhập, điều hướng vai trò, danh sách ao (`OOP-30`)

Bộ kiểm thử tự động và hồ sơ bàn giao cho task `OOP-49` (`UI-001`, `UI-002`) đối chiếu `ngnsusinn/aquacare-oosd` [PR #38](https://github.com/ngnsusinn/aquacare-oosd/pull/38) tại commit `8c5668b2a77e242e56997c120e85257829654b0c1e583cec7b5e89cffbb29ae4`, `contracts/openapi.yaml` v0.2.0 và SRS `FR-AUTH-001` (`TC-AUTH-01`, `TC-AUTH-02`), `FR-POND-001` (`TC-POND-01`, `TC-POND-02`).

- Báo cáo tổng hợp: [REPORT.docx](../../../docs/testing/sprint-2/oop-49/REPORT.docx)
- Hồ sơ lượt chạy: [docs/testing/sprint-2/oop-49/](../../../docs/testing/sprint-2/oop-49/)

## 1. Yêu cầu công cụ & phân giải mã nguồn `web/`

- **Node.js 24 LTS** và **npm 11** (khớp `web/README.md` tại commit kiểm thử).
- **Python 3.11+** (cho `scripts/build_report.py` dùng thuần thư viện chuẩn Python).
- **Docker + Docker Compose** (chỉ cần cho chế độ tích hợp thực qua Kong).

Mã nguồn sản phẩm không được sao chép vào `Aquacare-Test`. Bộ kiểm thử phân giải thư mục `web/` theo thứ tự ưu tiên:
1. `OOSD_WEB_DIR`
2. `AQUACARE_WEB_DIR`
3. `<repo-root>/.qa-ci-source/web` (dùng trong GitHub Actions CI)
4. Đường dẫn checkout cô lập cục bộ

## 2. Chế độ CI-safe (Build checks + Unit + Mock Gateway E2E)

```bash
cd tests/sprint-2/oop-49
npm install
npx playwright install chromium

# Kiểm tra tĩnh trên mã web/ (typecheck, build, lint)
npm run build-checks -- --evidence ../../../qa-evidence/oop49

# Chạy typecheck bộ test, Vitest unit test và Playwright Mock Gateway (TC-OOP30-01..10)
npm run test:ci
```

## 3. Chế độ tích hợp thực với Kong, Docker Stack và `simulator.py`

1. Khởi chạy ngăn xếp tích hợp cô lập (`postgres`, `event-bus`, `mqtt-broker`, `svc-identity`, `svc-pond-config`, `svc-iot-device`, `api-gateway` Kong trên cổng `8000`) trong thư mục scratch với cặp khóa RSA-2048 kiểm thử và `SEED_USERS_ENABLED=true`.
2. Cấu hình `web/.env.local` (không commit): `VITE_KONG_BASE_URL=http://localhost:8000` và chạy `npm run dev -- --host 127.0.0.1 --port 5173 --strictPort`.
3. Chạy bộ E2E tích hợp và sinh CSV / DOCX:

```bash
cd tests/sprint-2/oop-49
STACK_INFO_PATH=/path/to/STACK_INFO.json TEST_RUN_ID=RUN-20261225-01 npm run test:live
npm run csv:generate -- --run-dir ../../../docs/testing/sprint-2/oop-49/RUN-20261225-01
npm run report:build -- --run-dir ../../../docs/testing/sprint-2/oop-49/RUN-20261225-01
```
