# Kiểm chứng `OOP-62`: `svc-pond-config` — Hide/Disable và lưu bố cục thẻ (`OOP-37`)

Hướng dẫn chạy lặp lại bộ kiểm chứng độc lập cho task `OOP-62` (bản sản phẩm `ngnsusinn/aquacare-oosd` nhánh `sprint-3` tại merge commit `120e7cc282bdfa411ae9c2f5e09cfc10617b5628805245dea1e93039c8759198` — gồm `OOP-37` PR `#53` và `OOP-38` PR `#54`).

- Hồ sơ kết quả và bằng chứng: [`docs/testing/sprint-3/oop-62/`](../../../docs/testing/sprint-3/oop-62/)
- Lượt mới nhất: `RUN-20270101-03/` và `REPORT.docx` (`v3.0`) — `12 PASSED`, `1 FAILED` (`TC-OOP37-04`), `2 BLOCKED` (`TC-POND-03.06`, `TC-POND-10.04`), `0 SKIPPED`
- Lượt lịch sử (giữ nguyên truy vết): `RUN-20270101-01/`, `RUN-20270101-02/`
- Kế hoạch kiểm thử: [`docs/testing/sprint-3/oop-62/ke-hoach.json`](../../../docs/testing/sprint-3/oop-62/ke-hoach.json)
- Bộ request Postman (không chứa secret): [`postman/OOP-62-pond-config.postman_collection.json`](postman/OOP-62-pond-config.postman_collection.json)
- CI Workflow: [`.github/workflows/oop62-verification.yml`](../../../.github/workflows/oop62-verification.yml)

## Danh mục 15 ca kiểm thử (khớp Jira & `POND.md`/`NFR.md`)

- `TC-OOP37-01`: Gửi lặp PATCH Disable PH chỉ phát đúng 1 sự kiện `SensorMaskChanged` (`A -> B -> A`, restart, xung đột `409`, 5 luồng đồng thời)
- `TC-OOP37-02`: Sửa cảm biến hoặc bố cục ao người khác trả `403` (kể cả replay khóa A và ADMIN), UUID lạ trả `404`
- `TC-OOP37-03`: Đổi bố cục ao A (5 thẻ `BC-01`) không đổi ao B (4 thẻ), giữ nguyên sau restart và xóa bằng `[]`
- `TC-OOP37-04`: Build Maven, Checkstyle, kiểm sức khỏe từng container (`7/7 (healthy)`), Flyway V1–V4 & quyền tối thiểu `svc_pond_config` (**lỗi đã biết:** `V4` thiếu `REVOKE UPDATE, DELETE, TRUNCATE` trên `sensor_patch_results`, xử lý ở Sprint 4)
- `TC-OOP37-05`: Tắt/bật 4 kênh phát `SensorMaskChanged` qua Outbox, RabbitMQ, Audit và ao chưa gắn bo (`409`)
- `TC-OOP37-06`: Kiểm tra hợp lệ PATCH cảm biến, thiếu/sai `Idempotency-Key` (`422`) và JWT (`401`)
- `TC-OOP37-07`: Lint OpenAPI bằng Redocly & client TypeScript sinh lại gọi live qua Kong
- `TC-POND-03.04`: Lưu bố cục qua API đúng hợp đồng với bộ `BC-01` đủ 5 thẻ
- `TC-POND-03.05`: Từ chối thẻ có số đo sai kiểu (thiếu `w`, `x="ba"`, `w=1.5`, body là object)
- `TC-POND-03.06`: Bố cục chồng lấn hoặc nằm ngoài lưới (**`BLOCKED`** chờ chốt `V-34`, kèm số liệu đã đo)
- `TC-POND-05.01`: Ẩn thẻ `TDS`, đối chứng bộ nghe MQTT bằng tài khoản ACL `A1B2C3D4E5F6` (`PROBE_CHECK`), theo dõi 10 giây → `0` lệnh `SET_MASK`, `0` `SensorMaskChanged`
- `TC-POND-05.02`: Kênh `TDS` đang ẩn vẫn ghi đủ 12 mẫu trong 60 giây (đếm CSDL + `GET /api/v1/ponds/{pondId}/telemetry` trả HTTP `200` với 12 điểm trên `120e7cc` đã có `OOP-38`)
- `TC-POND-10.03`: Gọi API tắt `TEMP` thiếu xác nhận (`409`), gửi lại có xác nhận (`200`)
- `TC-POND-10.04`: Xác nhận tắt `PH` kiểm tra `user_id`, `correlation_id` trong `audit_logs` và `safetyProfile=NO_PH` (**`BLOCKED`** do `svc-feeding-vision` chưa mở API `feeding/profile`)
- `TC-NFR-08.02`: Không sửa/xóa/truncate được `identity_schema.audit_logs` và cách ly chéo schema với đủ 6 role service còn lại (`24/24` phép thử)

## Cách chạy độc lập

```bash
git init --object-format=sha256 /tmp/oosd-s3
git -C /tmp/oosd-s3 remote add origin https://github.com/ngnsusinn/aquacare-oosd.git
git -C /tmp/oosd-s3 fetch --depth 1 origin 120e7cc282bdfa411ae9c2f5e09cfc10617b5628805245dea1e93039c8759198
git -C /tmp/oosd-s3 checkout --detach FETCH_HEAD

mkdir -p /tmp/oop62-stack
mvn -B -f /tmp/oosd-s3/services/pom.xml -pl svc-pond-config -am -DskipTests validate | tee /tmp/oop62-stack/maven-checkstyle.log
python tests/sprint-3/oop-62/bootstrap_stack.py --source /tmp/oosd-s3 --stack-dir /tmp/oop62-stack
docker compose -p aquacare-oop62 -f /tmp/oop62-stack/docker-compose.oop62.yml --env-file /tmp/oop62-stack/.env up -d --build --wait

python tests/sprint-3/oop-62/run_oop62_verification.py \
  --source /tmp/oosd-s3 \
  --stack-dir /tmp/oop62-stack \
  --plan docs/testing/sprint-3/oop-62/ke-hoach.json \
  --evidence docs/testing/sprint-3/oop-62/RUN-YYYYMMDD-03 \
  --sha 120e7cc282bdfa411ae9c2f5e09cfc10617b5628805245dea1e93039c8759198 \
  --run-id RUN-YYYYMMDD-03 \
  --known-failed TC-OOP37-04 \
  --known-blocked TC-POND-03.06,TC-POND-10.04
```

Khi chạy trong CI có thể thêm `--fast-telemetry` để rút ngắn khoảng nghỉ giữa 12 mẫu ở `TC-POND-05.02`; lượt kiểm chứng địa phương không bật cờ này để giữ đúng chu kỳ 5 giây/mẫu trong 60 giây.
