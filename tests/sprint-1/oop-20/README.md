# Kiểm chứng OOP-2 / OOP-20: Pipeline CI trên GitHub Actions và Bảo vệ nhánh `main`

Bộ kiểm thử độc lập cho **OOP-2** (PR `ngnsusinn/aquacare-oosd#18`, commit `1b25e3c48d980f976638bc9a306c22f58a7f9ccc8cd27e99389d6dd8226ec38a`), kiểm chứng pipeline CI `.github/workflows/build.yml` (10 job: 2 validate hợp đồng, 7 build Docker image microservices, 1 build web), cơ chế cache, concurrency, fail-fast và cấu hình bảo vệ nhánh `main` (Rulesets `29450365`, `29441851`), đối chiếu `contracts/openapi.yaml`, `contracts/asyncapi.yaml` và các yêu cầu SRS `CON-MICRO-002`, `CON-TECH-001`, `SW-ENV-001`, `SW-ENV-006`, `SW-ENV-008`, `NFR-MAINT-002` (`TC-NFR-15`), `NFR-MAINT-003` (`TC-MICRO-03`).

## Phạm vi kiểm thử (8 nhóm ca / 12 biến thể)

- `TC-OOP2-01`: Rà soát tĩnh `.github/workflows/build.yml` (trigger `pull_request`/`push` vào `main`/`sprint-*`, `workflow_dispatch`, `permissions: contents: read`, `concurrency`, 10 job, `timeout-minutes <= 9`, `fail-fast: false`, cache `actions/cache@v6` & `type=gha,mode=max`, không chạy test ứng dụng, không deploy, không hardcode secret, PR #18 không chứa tệp kiểm thử).
- `TC-OOP2-02`: Truy vấn GitHub Rulesets `29450365` (`CI Required Status Checks (main)`, active, đủ 10/10 check với `integration_id: 15368`) và `29441851` (active, chặn xóa và force-push trên `main`).
- `TC-OOP2-03`: Mở PR hợp lệ vào `main` từ commit kiểm thử — tự động kích hoạt pipeline, 10/10 check `SUCCESS`, tổng thời lượng `<= 600s`.
- `TC-OOP2-04A`, `TC-OOP2-04B`: Validate OpenAPI 3.1 (`@redocly/cli@1.25.0`) và AsyncAPI 2.6 (`@asyncapi/cli@6.3.1`) ở trạng thái hợp lệ (`exit 0`, `SUCCESS`) và lỗi cú pháp trên PR vào `main` (2 job validate `FAILURE`, 8/8 job còn lại `SUCCESS`, khóa Merge).
- `TC-OOP2-05A`, `TC-OOP2-05B`: Build Docker Buildx 5 dịch vụ Java (`context: ./services`, `build-contexts: contracts=./contracts`, `push: false`, `outputs: type=cacheonly`) và phát hiện lỗi biên dịch Java (`svc-identity` `FAILURE`, 9/9 job còn lại `SUCCESS`, khóa Merge).
- `TC-OOP2-06A`, `TC-OOP2-06B`: Build Docker Buildx 2 dịch vụ Python (`svc-feeding-vision`, `svc-ai-rag`) + `npm ci`, `npm run lint`, `npm run build` trong `web/`, và phát hiện lỗi build Python + Web (2 job `FAILURE`, 8/8 job còn lại `SUCCESS`, khóa Merge).
- `TC-OOP2-07`: Thực thi trực tiếp 11 kịch bản fail-fast trích từ `build.yml` khi thiếu `contracts/openapi.yaml`, `contracts/asyncapi.yaml`, 7 `Dockerfile`, `web/`/`web-app/`, `package.json` — tất cả thoát `exit 1` kèm `::error::`.
- `TC-OOP2-08A`, `TC-OOP2-08B`: Hiệu quả cache khi chạy lặp lại (Redocly CLI, AsyncAPI CLI, `~/.npm`, Docker Buildx GHA cache hit, tổng thời lượng `<= 600s`) và cơ chế concurrency tự hủy run cũ (`CANCELLED`) khi push commit mới lên cùng PR.

Ngoài phạm vi đợt này (không đánh `FAILED` cho OOP-2): chạy bộ kiểm thử đơn vị/tích hợp/hợp đồng ứng dụng (thuộc `ThaiDevv/Aquacare-Test`) và triển khai tự động (CD).

## Yêu cầu và cách chạy

- Python 3.10+ (`pyyaml`), Node.js 24+ (`npm`), Git (kèm Bash trên Windows), Docker Engine + Docker Buildx (khi bật `--docker-build`).
- Chạy chế độ CI / cục bộ (6 ca tự động không cần mở PR):

```bash
python tests/sprint-1/oop-20/run_oop02_verification.py \
  --source /path/to/aquacare-oosd-pr18 \
  --sha 1b25e3c48d980f976638bc9a306c22f58a7f9ccc8cd27e99389d6dd8226ec38a \
  --evidence docs/testing/sprint-1/oop-20/RUN-20261220-01 \
  --run-id RUN-20261220-01 \
  --tester "Trần Duy Tân" \
  --environment LOCAL \
  --mode ci \
  --docker-build
```

- Chạy chế độ đầy đủ (kết hợp kết quả PR thật từ `live-pr-runs.json`):

```bash
python tests/sprint-1/oop-20/parse_live_pr_runs.py \
  --raw docs/testing/sprint-1/oop-20/RUN-20261220-01/live-pr-runs.json \
  --out /tmp/live-pr-records.json

python tests/sprint-1/oop-20/run_oop02_verification.py \
  --source /path/to/aquacare-oosd-pr18 \
  --sha 1b25e3c48d980f976638bc9a306c22f58a7f9ccc8cd27e99389d6dd8226ec38a \
  --evidence docs/testing/sprint-1/oop-20/RUN-20261220-01 \
  --run-id RUN-20261220-01 \
  --tester "Trần Duy Tân" \
  --environment LOCAL \
  --mode full \
  --docker-build \
  --live-pr-json /tmp/live-pr-records.json
```

## Hồ sơ bàn giao & CI

- Nhật ký thực thi CSV (27 cột, UTF-8 BOM, CRLF) và bằng chứng: `docs/testing/sprint-1/oop-20/RUN-20261220-01/`
- Báo cáo Word đơn sắc: `docs/testing/sprint-1/oop-20/REPORT.docx`
- CI GitHub Actions tự động: `.github/workflows/oop02-verification.yml`
