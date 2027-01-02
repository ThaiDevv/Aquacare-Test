# OOP-76: Unit test `svc-iot-device` và `svc-common` (`UT-IOT`, `UT-LIB`, `UT-S3-3`, `UT-S4-1`)

## Phạm vi

- **`svc-common` (`UT-LIB-01..06`):** `services/svc-common/src/test/java/com/aquacare/common/`
  - `security/AquaCareRoleTest.java` (`UT-LIB-01`)
  - `security/AquaCareAccessTokenValidatorTest.java` (`UT-LIB-02`)
  - `security/AquaCareAuthorizationGuardTest.java` (`UT-LIB-03` — dòng `ADMIN` tách riêng chờ chốt `V-31`)
  - `security/PondOwnershipAuthorizationManagerTest.java` (`UT-LIB-04`)
  - `security/HttpPondOwnershipClientTest.java` (`UT-LIB-05` — dùng `HttpServer` loopback cổng tạm, không dùng mạng ngoài)
  - `web/CorrelationIdFilterTest.java` (`UT-LIB-06` — giữ nguyên test cũ, bổ sung kiểm tra `abc-1` + MDC rỗng và gắn `@DisplayName`)
- **`svc-iot-device` (`UT-IOT-01..10`, `UT-S3-3`, `UT-S4-1`):** `services/svc-iot-device/src/test/java/com/aquacare/iotdevice/`
  - `domain/DeviceMacTest.java` (`UT-IOT-01`)
  - `domain/TelemetryRecordTest.java` (`UT-IOT-02`, `UT-IOT-03`, `UT-IOT-04` — dự kiến `FAILED` do `N-09`, không sửa kỳ vọng và không tắt test)
  - `domain/HeartbeatRecordTest.java` (`UT-IOT-05`)
  - `domain/PondMacEventTest.java` (`UT-IOT-06`)
  - `domain/DeviceRuntimeStateTest.java` (`UT-IOT-07`)
  - `application/TelemetryIngestorTest.java` (`UT-IOT-08`)
  - `application/LiveTelemetryHubTest.java` (`UT-IOT-09`)
  - `application/DeviceRuntimeServiceTest.java` (`UT-IOT-10`)
  - `application/RelayCommandAckTest.java` (`UT-S3-3` — đặc tả ở `docs/testing/UNIT-TESTS.md` mục 3)
  - `application/OfflineSyncBatchDedupTest.java` (`UT-S4-1` — đặc tả ở `docs/testing/UNIT-TESTS.md` mục 3)

## Cách chạy (JDK 21, Maven 3.9)

Theo `docs/testing/UNIT-TESTS.md` mục 6, chạy trong `services/`:

```bash
J=org.jacoco:jacoco-maven-plugin:0.8.15
mvn -B -ntp -pl svc-common,svc-iot-device -am -Dcheckstyle.skip -Dmaven.test.failure.ignore=true \
  $J:prepare-agent test $J:report
```

Báo cáo JUnit nằm tại `services/<service>/target/surefire-reports/TEST-*.xml`.
Báo cáo bao phủ JaCoCo nằm tại `services/<service>/target/site/jacoco/jacoco.xml`.

## Sinh lại `REPORT.docx`

```bash
python3 tests/sprint-4/oop-76/build_report.py \
  --template docs/testing/templates/TEST-REPORT-TEMPLATE.docx \
  --run-dir docs/testing/sprint-4/oop-76/RUN-20270102-01 \
  --out docs/testing/sprint-4/oop-76/REPORT.docx
```

## Hồ sơ bàn giao

- Đặc tả bổ sung `UT-S3-3`, `UT-S4-1`: `docs/testing/UNIT-TESTS.md`
- Kế hoạch: `docs/testing/sprint-4/oop-76/ke-hoach.json`
- Báo cáo Word: `docs/testing/sprint-4/oop-76/REPORT.docx`
- Bằng chứng lượt chạy: `docs/testing/sprint-4/oop-76/RUN-20270102-01/` (gồm `test-results.csv`, `SHA256SUMS.json`, `bugs/UT-IOT-04.md`, log Surefire/JaCoCo/kiểm chứng ngược và ảnh chụp)
- CI: `.github/workflows/oop76-verification.yml`
