# Bug Report: `TC-OOP37-01` — `svc_pond_config` còn quyền `UPDATE`, `DELETE` trên `pond_config_schema.sensor_patch_results`

- **Task kiểm chứng:** `OOP-62` (Sprint 3)
- **Task sản phẩm:** `OOP-37` (PR `#53`, merge commit `c6b0396cf13d0fe9630692921784f6b6f2e19442300a9e17d95ed2fbecaca2ef`)
- **Mức độ:** Trung bình (P2 — vi phạm nguyên tắc quyền tối thiểu / append-only đối với bảng chống phát lại `Idempotency-Key`)
- **Trạng thái:** `OPEN` (mở mới từ lượt kiểm chứng `RUN-20270101-01`)

## Mô tả lỗi

Tệp migration `services/svc-pond-config/src/main/resources/db/migration/V4__sensor_patch_results.sql` chỉ cấp quyền `GRANT SELECT, INSERT ON pond_config_schema.sensor_patch_results TO svc_pond_config;` với mục tiêu chỉ cho phép đọc và thêm mới bản ghi kết quả `Idempotency-Key`.

Tuy nhiên, script khởi tạo PostgreSQL `db/init/sql/init-schemas-roles.sql` đặt `ALTER DEFAULT PRIVILEGES IN SCHEMA pond_config_schema GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO svc_pond_config;` cho mọi bảng mới do role migrator tạo ra. Vì `V4__sensor_patch_results.sql` không thu hồi các quyền mặc định (`REVOKE UPDATE, DELETE, TRUNCATE`) trước/sau khi `GRANT SELECT, INSERT`, role runtime `svc_pond_config` thực tế vẫn giữ đầy đủ 4 quyền `DELETE, INSERT, SELECT, UPDATE` trên bảng `sensor_patch_results`.

## Các bước tái hiện

1. Khởi động stack Docker cô lập từ bản PR `#53` (PostgreSQL 15 + `db/init/sql/init-schemas-roles.sql` + Flyway V1..V4).
2. Truy vấn quyền thực tế của `svc_pond_config`:
   ```sql
   SELECT table_name, grantee, string_agg(privilege_type, ', ' ORDER BY privilege_type) AS privs
   FROM information_schema.role_table_grants
   WHERE table_schema = 'pond_config_schema'
     AND grantee = 'svc_pond_config'
     AND table_name IN ('dashboard_widgets', 'sensor_patch_results')
   GROUP BY 1, 2 ORDER BY 1;
   ```
3. Kết nối bằng role runtime `svc_pond_config` và chạy:
   ```sql
   BEGIN; DELETE FROM pond_config_schema.sensor_patch_results WHERE false; ROLLBACK;
   ```

## Kết quả kỳ vọng

- `sensor_patch_results` chỉ cấp `INSERT, SELECT` cho `svc_pond_config`.
- Lệnh `DELETE` (kể cả `WHERE false`) dưới role `svc_pond_config` phải bị từ chối với lỗi `permission denied for table sensor_patch_results`.

## Kết quả thực tế

- `information_schema.role_table_grants` trả `sensor_patch_results | svc_pond_config | DELETE, INSERT, SELECT, UPDATE`.
- Lệnh `BEGIN; DELETE FROM pond_config_schema.sensor_patch_results WHERE false; ROLLBACK;` thực thi thành công (`rc=0`, `DELETE 0`).

## Đề xuất khắc phục (tại `ngnsusinn/aquacare-oosd`)

Thêm migration Flyway tiếp theo (ví dụ `V5__lock_sensor_patch_results_grants.sql`) hoặc sửa cùng chuẩn với `identity_schema.audit_logs` trong `V1__create_identity_tables.sql`:

```sql
REVOKE ALL ON TABLE pond_config_schema.sensor_patch_results FROM PUBLIC;
REVOKE UPDATE, DELETE, TRUNCATE ON TABLE pond_config_schema.sensor_patch_results FROM svc_pond_config;
GRANT SELECT, INSERT ON TABLE pond_config_schema.sensor_patch_results TO svc_pond_config;
```

## Bằng chứng liên quan

- [`../TC-OOP37-01/01-build-flyway-grants.log`](../TC-OOP37-01/01-build-flyway-grants.log)
- [`../TC-OOP37-01/02-powershell-stack-flyway-grants.jpg`](../TC-OOP37-01/02-powershell-stack-flyway-grants.jpg)

> *Ghi chú lịch sử:* Tệp này thuộc lượt `RUN-20270101-01` (khi đó ca lỗi quyền tạm mang mã `TC-OOP37-01`). Theo quy trình Sprint 3 của nhóm, chưa tạo Bug Jira và lỗi được xử lý ở Sprint 4. Tại lượt `RUN-20270101-02`, ca này đã được chuyển về đúng mã `TC-OOP37-04`.
