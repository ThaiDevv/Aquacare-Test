import fs from 'node:fs';
import { expect, test } from '@playwright/test';
import { PhCardComponent } from '../../src/pages/PhCardComponent';
import { PondConnectPage } from '../../src/pages/PondConnectPage';
import { ControlledWsGateway } from '../../src/utils/mockGatewayServer';
import { computeLatencyStats, formatExpectedGmt7 } from '../../src/utils/metrics';
import {
  resolveWebDir,
  startDevMock,
  startViteDev,
  type ManagedProcess,
} from '../../src/utils/processHelpers';
import { evidencePath, saveCaseRecord, toIsoGmt7 } from '../../src/utils/evidenceRecorder';

const POND_01 = '11111111-1111-4111-8111-111111111111';
const POND_02 = '22222222-2222-4222-8222-222222222222';
const MAC_01 = 'A1B2C3D4E5F6';
const TEST_TOKEN = 'demo-oop9';

test.describe('OOP-9 Mock & UI Automated Verification (CI-safe)', () => {
  test('TC-OOP9-05 (05A-05D): Boundary pH, out-of-range, non-numeric, probe fault and recovery', async ({
    page,
  }) => {
    const webDir = resolveWebDir();
    const mock = await startDevMock(webDir);
    const phCard = new PhCardComponent(page);

    try {
      await page.goto(mock.url, { waitUntil: 'domcontentloaded' });
      await phCard.expectConnected();
      await expect(phCard.phNumber).toBeVisible();

      // --- 05A: Boundary 0 and 14 ---
      const t05aStart = new Date();
      mock.sendLine('0');
      await phCard.expectPhDisplay(0);
      await expect(phCard.errorAlert).toHaveCount(0);
      await page.screenshot({ path: evidencePath('TC-OOP9-05A/01-boundary-0.png'), fullPage: true });

      mock.sendLine('14');
      await phCard.expectPhDisplay(14);
      await expect(phCard.errorAlert).toHaveCount(0);
      await page.screenshot({ path: evidencePath('TC-OOP9-05A/02-boundary-14.png'), fullPage: true });
      const t05aEnd = new Date();

      saveCaseRecord({
        testCaseId: 'TC-OOP9-05A',
        title: 'Giá trị pH biên 0 và 14 hiển thị hợp lệ hai đầu thang',
        requirementIds: 'FR-MON-001',
        testLevel: 'SYSTEM',
        testType: 'FUNCTIONAL',
        executionMode: 'AUTOMATED',
        priority: 'P1',
        preconditions: 'Chạy web ở chế độ npm run dev:mock, thẻ pH đang Đã kết nối.',
        testData: 'Lệnh mock: 0 và 14 (biên thang 0–14)',
        testSteps: '1. Mở URL Ao mô phỏng; 2. Gửi lệnh 0, xác nhận hiển thị 0.00 pH và dấu chỉ mức ở 0%; 3. Gửi lệnh 14, xác nhận hiển thị 14.00 pH và dấu chỉ mức ở 100%, không báo lỗi.',
        expectedResult: 'Hiển thị 0.00 pH và 14.00 pH, dấu chỉ mức ở hai đầu thang (0% và 100%), không hiển thị Lỗi đầu dò.',
        actualResult: 'Giá trị 0 hiển thị 0.00 pH (left: 0%), giá trị 14 hiển thị 14.00 pH (left: 100%), 0 cảnh báo lỗi.',
        status: 'PASSED',
        evidenceFiles: ['TC-OOP9-05A/01-boundary-0.png', 'TC-OOP9-05A/02-boundary-14.png'],
        startedAt: toIsoGmt7(t05aStart),
        finishedAt: toIsoGmt7(t05aEnd),
        durationSeconds: Number(((t05aEnd.getTime() - t05aStart.getTime()) / 1000).toFixed(3)),
        notes: 'OOP-22 / OOP-9. Truy vết SRS FR-MON-001 / TC-MON-02 (biên hợp lệ).',
      });

      // Establish known valid baseline timestamp before negative variants
      mock.sendLine('7.40');
      await phCard.expectPhDisplay(7.4);
      const validSnap = await phCard.getTimestampSnapshot();
      expect(validSnap.text.length).toBeGreaterThan(0);

      // --- 05B: Out-of-range -1 and 15 ---
      const t05bStart = new Date();
      mock.sendLine('-1');
      await phCard.expectProbeFault('pH phải là số từ 0 đến 14.');
      const neg1Time = await phCard.getTimestampSnapshot();
      expect(neg1Time.text).toBe(validSnap.text);
      await page.screenshot({ path: evidencePath('TC-OOP9-05B/01-out-of-range-neg1.png'), fullPage: true });

      mock.sendLine('15');
      await phCard.expectProbeFault('pH phải là số từ 0 đến 14.');
      const over15Time = await phCard.getTimestampSnapshot();
      expect(over15Time.text).toBe(validSnap.text);
      await page.screenshot({ path: evidencePath('TC-OOP9-05B/02-out-of-range-15.png'), fullPage: true });

      mock.sendLine('7.40');
      await phCard.expectPhDisplay(7.4);
      const t05bEnd = new Date();

      saveCaseRecord({
        testCaseId: 'TC-OOP9-05B',
        title: 'Giá trị pH ngoài dải -1 và 15 báo Lỗi đầu dò và giữ mốc hợp lệ gần nhất',
        requirementIds: 'FR-MON-001',
        testLevel: 'SYSTEM',
        testType: 'FUNCTIONAL',
        executionMode: 'AUTOMATED',
        priority: 'P1',
        preconditions: 'Thẻ pH đang hiển thị mẫu hợp lệ 7.40 pH (dev:mock).',
        testData: 'Baseline 7.40 -> -1 -> 15 -> phục hồi 7.40',
        testSteps: '1. Gửi 7.40 ghi nhận mốc GMT+7; 2. Gửi -1 rồi 15; 3. Xác nhận hiển thị Lỗi đầu dò, gợi ý "pH phải là số từ 0 đến 14.", ẩn số/dấu chỉ mức và giữ nguyên mốc Mẫu hợp lệ gần nhất; 4. Gửi 7.40 xác nhận phục hồi.',
        expectedResult: 'Hiển thị Lỗi đầu dò kèm "pH phải là số từ 0 đến 14.", ẩn số và dấu chỉ mức, giữ nguyên Mẫu hợp lệ gần nhất (GMT+7); phục hồi khi nhận 7.40.',
        actualResult: `Cả -1 và 15 đều hiển thị Lỗi đầu dò + "pH phải là số từ 0 đến 14.", ẩn số và dấu chỉ mức, giữ nguyên mốc "${validSnap.text}"; phục hồi 7.40 pH thành công.`,
        status: 'PASSED',
        evidenceFiles: ['TC-OOP9-05B/01-out-of-range-neg1.png', 'TC-OOP9-05B/02-out-of-range-15.png'],
        startedAt: toIsoGmt7(t05bStart),
        finishedAt: toIsoGmt7(t05bEnd),
        durationSeconds: Number(((t05bEnd.getTime() - t05bStart.getTime()) / 1000).toFixed(3)),
        notes: 'OOP-22 / OOP-9. Truy vết FR-MON-001 / TC-MON-02 (chế độ dev:mock; xem thêm TC-OOP9-05B-KONG cho đường thật qua Kong).',
      });

      // --- 05C: Non-numeric 'abc' ---
      const validBefore05c = await phCard.getTimestampSnapshot();
      const t05cStart = new Date();
      mock.sendLine('abc');
      await phCard.expectProbeFault('pH phải là số từ 0 đến 14.');
      const abcTime = await phCard.getTimestampSnapshot();
      expect(abcTime.text).toBe(validBefore05c.text);
      await page.screenshot({ path: evidencePath('TC-OOP9-05C/01-non-numeric-abc.png'), fullPage: true });

      mock.sendLine('7.40');
      await phCard.expectPhDisplay(7.4);
      const t05cEnd = new Date();

      saveCaseRecord({
        testCaseId: 'TC-OOP9-05C',
        title: 'Giá trị pH không phải số (abc) báo Lỗi đầu dò và phục hồi',
        requirementIds: 'FR-MON-001',
        testLevel: 'SYSTEM',
        testType: 'FUNCTIONAL',
        executionMode: 'AUTOMATED',
        priority: 'P1',
        preconditions: 'Thẻ pH đang hiển thị 7.40 pH (dev:mock).',
        testData: 'Chuỗi không phải số: abc -> phục hồi 7.40',
        testSteps: '1. Gửi abc qua dev:mock; 2. Kiểm tra Lỗi đầu dò, ẩn số và dấu chỉ mức, giữ Mẫu hợp lệ gần nhất; 3. Gửi 7.40 xác nhận phục hồi.',
        expectedResult: 'Hiển thị Lỗi đầu dò, ẩn số và dấu chỉ mức, giữ mốc Mẫu hợp lệ gần nhất; phục hồi khi gửi 7.40.',
        actualResult: `Chuỗi "abc" hiển thị Lỗi đầu dò, ẩn số/dấu chỉ mức, giữ mốc "${validBefore05c.text}"; phục hồi 7.40 pH thành công.`,
        status: 'PASSED',
        evidenceFiles: ['TC-OOP9-05C/01-non-numeric-abc.png'],
        startedAt: toIsoGmt7(t05cStart),
        finishedAt: toIsoGmt7(t05cEnd),
        durationSeconds: Number(((t05cEnd.getTime() - t05cStart.getTime()) / 1000).toFixed(3)),
        notes: 'OOP-22 / OOP-9. Truy vết FR-MON-001 / TC-MON-02 (chế độ dev:mock).',
      });

      // --- 05D: faults.PH = PROBE_FAULT overriding readings.PH = 7.42 ---
      const validBefore05d = await phCard.getTimestampSnapshot();
      const t05dStart = new Date();
      mock.sendLine('fault');
      await phCard.expectProbeFault('Mã lỗi pH · PROBE_FAULT');
      await expect(phCard.card).not.toContainText('7.42');
      const faultTime = await phCard.getTimestampSnapshot();
      expect(faultTime.text).toBe(validBefore05d.text);
      await page.screenshot({ path: evidencePath('TC-OOP9-05D/01-probe-fault.png'), fullPage: true });

      mock.sendLine('auto');
      await phCard.expectConnected();
      await expect(phCard.phNumber).toBeVisible();
      await expect(phCard.errorAlert).toHaveCount(0);
      await page.screenshot({ path: evidencePath('TC-OOP9-05D/02-auto-recovered.png'), fullPage: true });
      const t05dEnd = new Date();

      saveCaseRecord({
        testCaseId: 'TC-OOP9-05D',
        title: 'Ưu tiên mã lỗi faults.PH = PROBE_FAULT dù readings.PH = 7.42 và phục hồi',
        requirementIds: 'FR-MON-001',
        testLevel: 'SYSTEM',
        testType: 'FUNCTIONAL',
        executionMode: 'AUTOMATED',
        priority: 'P1',
        preconditions: 'Thẻ pH đang hoạt động bình thường trên dev:mock.',
        testData: 'Lệnh fault (faults.PH=PROBE_FAULT, readings.PH=7.42) -> lệnh auto',
        testSteps: '1. Gửi lệnh fault; 2. Xác nhận hiển thị Lỗi đầu dò và "Mã lỗi pH · PROBE_FAULT", không hiện 7.42, ẩn dấu chỉ mức; 3. Gửi auto xác nhận phục hồi.',
        expectedResult: 'Ưu tiên Lỗi đầu dò + "Mã lỗi pH · PROBE_FAULT", không hiển thị 7.42; phục hồi số bình thường khi gửi auto.',
        actualResult: 'Hiển thị Lỗi đầu dò + "Mã lỗi pH · PROBE_FAULT", ẩn hoàn toàn 7.42 và dấu chỉ mức; lệnh auto khôi phục hiển thị số pH bình thường.',
        status: 'PASSED',
        evidenceFiles: ['TC-OOP9-05D/01-probe-fault.png', 'TC-OOP9-05D/02-auto-recovered.png'],
        startedAt: toIsoGmt7(t05dStart),
        finishedAt: toIsoGmt7(t05dEnd),
        durationSeconds: Number(((t05dEnd.getTime() - t05dStart.getTime()) / 1000).toFixed(3)),
        notes: 'OOP-22 / OOP-9. Truy vết FR-MON-001 / TC-MON-02.',
      });
    } finally {
      await mock.stop();
    }
  });

  test('TC-OOP9-06: Standalone dev:mock mode, manual override, off/on reconnect, silent timeout and mock latency benchmark', async ({
    page,
  }) => {
    const webDir = resolveWebDir();
    const mock = await startDevMock(webDir);
    const pondPage = new PondConnectPage(page);
    const phCard = new PhCardComponent(page);
    const tStart = new Date();

    try {
      await page.goto(mock.url, { waitUntil: 'domcontentloaded' });
      await expect(pondPage.demoBadge).toBeVisible();
      await phCard.expectConnected();
      await expect(phCard.phNumber).toBeVisible();

      // Confirm 1 Hz auto updates: skip initial immediate publish on auth, measure interval between consecutive periodic ticks
      const initialSnap = await phCard.getTimestampSnapshot();
      await expect
        .poll(async () => (await phCard.getTimestampSnapshot()).dateTime, { timeout: 4_000 })
        .not.toBe(initialSnap.dateTime);
      const tick1Snap = await phCard.getTimestampSnapshot();
      await expect
        .poll(async () => (await phCard.getTimestampSnapshot()).dateTime, { timeout: 4_000 })
        .not.toBe(tick1Snap.dateTime);
      const tick2Snap = await phCard.getTimestampSnapshot();
      const autoDeltaMs =
        Date.parse(tick2Snap.dateTime || '') - Date.parse(tick1Snap.dateTime || '');
      expect(autoDeltaMs).toBeGreaterThanOrEqual(700);
      expect(autoDeltaMs).toBeLessThanOrEqual(2000);
      await page.screenshot({ path: evidencePath('TC-OOP9-06/01-mock-auto.png'), fullPage: true });

      // Manual override 8.25 -> < 1000 ms
      const t825Sent = Date.now();
      mock.sendLine('8.25');
      await expect(phCard.phNumber).toHaveText('8.25 pH', { timeout: 2_000 });
      const t825ElapsedMs = Date.now() - t825Sent;
      expect(t825ElapsedMs).toBeLessThan(1000);
      await phCard.expectPhDisplay(8.25);
      await page.screenshot({ path: evidencePath('TC-OOP9-06/02-manual-825.png'), fullPage: true });

      // Control latency benchmark on mock (10 distinct values) for TC-OOP9-03 comparison
      const mockValues = [6.1, 6.5, 6.9, 7.3, 7.7, 8.1, 8.5, 8.9, 7.15, 7.65];
      const mockLatencies: number[] = [];
      for (const v of mockValues) {
        const sentAt = Date.now();
        mock.sendLine(v.toFixed(2));
        await expect(phCard.phNumber).toHaveText(`${v.toFixed(2)} pH`, { timeout: 2_000 });
        mockLatencies.push(Date.now() - sentAt);
      }
      const mockLatencyStats = computeLatencyStats(mockLatencies);
      fs.writeFileSync(
        evidencePath('TC-OOP9-06/mock-latency.json'),
        JSON.stringify({ values: mockValues, stats: mockLatencyStats }, null, 2),
        'utf8',
      );
      expect(mockLatencyStats.maxMs).toBeLessThan(1000);

      // Install reload sentinel before off/on and silent/auto checks
      await page.evaluate(() => {
        (window as unknown as Record<string, string>).__oop22MockSentinel = 'intact';
      });

      // Command: off -> Mất kết nối in <= 5s
      const tOffSent = Date.now();
      mock.sendLine('off');
      await expect(phCard.statusBadge).toHaveText('Mất kết nối', { timeout: 5_000 });
      const offDetectMs = Date.now() - tOffSent;
      expect(offDetectMs).toBeLessThanOrEqual(5000);
      await expect(phCard.phNumber).toHaveCount(0);
      await expect(phCard.scaleMarker).toHaveCount(0);
      await expect(phCard.noticeHint).toHaveText('Đang tự kết nối lại…');
      await page.screenshot({ path: evidencePath('TC-OOP9-06/03-off-disconnected.png'), fullPage: true });

      // Command: on -> auto reconnect without reload
      const tOnSent = Date.now();
      mock.sendLine('on');
      await expect(phCard.statusBadge).toHaveText('Đã kết nối', { timeout: 10_000 });
      const onReconnectMs = Date.now() - tOnSent;
      await expect(phCard.phNumber).toHaveText('7.65 pH', { timeout: 3_000 });
      const sentinelAfterOn = await page.evaluate(
        () => (window as unknown as Record<string, string>).__oop22MockSentinel,
      );
      expect(sentinelAfterOn).toBe('intact');
      await page.screenshot({ path: evidencePath('TC-OOP9-06/04-on-reconnected.png'), fullPage: true });

      // Command: silent -> Mất kết nối after ~4.5s
      const tSilentSent = Date.now();
      mock.sendLine('silent');
      await expect(phCard.statusBadge).toHaveText('Mất kết nối', { timeout: 8_000 });
      const silentDetectMs = Date.now() - tSilentSent;
      expect(silentDetectMs).toBeGreaterThanOrEqual(3500);
      expect(silentDetectMs).toBeLessThanOrEqual(6500);
      await page.screenshot({ path: evidencePath('TC-OOP9-06/05-silent-timeout.png'), fullPage: true });

      // Command: auto -> recover Đã kết nối without reload
      mock.sendLine('auto');
      await expect(phCard.statusBadge).toHaveText('Đã kết nối', { timeout: 10_000 });
      await expect(phCard.phNumber).toBeVisible();
      const sentinelAfterAuto = await page.evaluate(
        () => (window as unknown as Record<string, string>).__oop22MockSentinel,
      );
      expect(sentinelAfterAuto).toBe('intact');
      await page.screenshot({ path: evidencePath('TC-OOP9-06/06-auto-recovered.png'), fullPage: true });

      const tEnd = new Date();
      saveCaseRecord({
        testCaseId: 'TC-OOP9-06',
        title: 'Chạy độc lập với WebSocket giả dev:mock và kiểm tra lệnh 8.25 / off / on / silent / auto',
        requirementIds: 'FR-MON-001;NFR-PERF-001',
        testLevel: 'SYSTEM',
        testType: 'FUNCTIONAL;RELIABILITY;PERFORMANCE',
        executionMode: 'AUTOMATED',
        priority: 'P1',
        preconditions: 'Chạy độc lập npm run dev:mock trên loopback không phụ thuộc Kong/backend.',
        testData: 'auto (1 Hz), 8.25, 10 mẫu đối chứng độ trễ, off, on, silent, auto',
        testSteps: '1. Chạy dev:mock và mở URL Ao mô phỏng; 2. Kiểm tra nhãn Dữ liệu mô phỏng, trạng thái Đã kết nối và tự cập nhật mỗi giây; 3. Gửi 8.25 đo độ trễ; 4. Chạy 10 mẫu đối chứng độ trễ; 5. Gửi off rồi on; 6. Gửi silent rồi auto.',
        expectedResult: 'Nhãn Dữ liệu mô phỏng hiển thị; tự cập nhật mỗi ~1s; 8.25 cập nhật < 1s; off mất kết nối ≤ 5s và on tự nối lại không tải lại trang; silent báo Mất kết nối sau ~4,5s và auto phục hồi.',
        actualResult: `Nhãn Dữ liệu mô phỏng hiện đúng; nhịp auto ${autoDeltaMs}ms; 8.25 cập nhật trong ${t825ElapsedMs}ms; độ trễ đối chứng mock (10 mẫu): median=${mockLatencyStats.medianMs}ms, p95=${mockLatencyStats.p95Ms}ms, max=${mockLatencyStats.maxMs}ms; off phát hiện sau ${offDetectMs}ms; on tự nối lại sau ${onReconnectMs}ms (không reload); silent báo Mất kết nối sau ${silentDetectMs}ms; auto phục hồi Đã kết nối.`,
        status: 'PASSED',
        evidenceFiles: [
          'TC-OOP9-06/01-mock-auto.png',
          'TC-OOP9-06/02-manual-825.png',
          'TC-OOP9-06/03-off-disconnected.png',
          'TC-OOP9-06/04-on-reconnected.png',
          'TC-OOP9-06/05-silent-timeout.png',
          'TC-OOP9-06/06-auto-recovered.png',
          'TC-OOP9-06/mock-latency.json',
        ],
        startedAt: toIsoGmt7(tStart),
        finishedAt: toIsoGmt7(tEnd),
        durationSeconds: Number(((tEnd.getTime() - tStart.getTime()) / 1000).toFixed(3)),
        notes: 'OOP-22 / OOP-9. Đã bao gồm kết quả độ trễ đối chứng chế độ mock cho TC-OOP9-03.',
        metrics: {
          autoDeltaMs,
          manual825Ms: t825ElapsedMs,
          offDetectMs,
          onReconnectMs,
          silentDetectMs,
          mockLatencyStats,
        },
      });
    } finally {
      await mock.stop();
    }
  });

  test.describe('Controlled WS Gateway suites (TC-OOP9-07A, 07B, 08A, 08B)', () => {
    let gateway: ControlledWsGateway;
    let vite: ManagedProcess;

    test.beforeAll(async () => {
      gateway = new ControlledWsGateway();
      const gwUrl = await gateway.start();
      vite = await startViteDev({
        webDir: resolveWebDir(),
        kongBaseUrl: gwUrl,
        port: 5176,
      });
    });

    test.afterAll(async () => {
      await vite?.stop();
      await gateway?.stop();
    });

    test.beforeEach(() => {
      gateway.closeAll(1000, 'Reset');
      gateway.setPolicy({ mode: 'accept' });
      gateway.resetConnections();
    });

    test('TC-OOP9-07A: Form blocks invalid UUID and empty/whitespace token without opening WebSocket', async ({
      page,
    }) => {
      const tStart = new Date();
      const pondPage = new PondConnectPage(page);
      const phCard = new PhCardComponent(page);

      await pondPage.goto(vite.url);

      // 1. Invalid UUID + valid token
      await pondPage.connect('not-a-valid-uuid', TEST_TOKEN);
      expect(await pondPage.isFormValid()).toBe(false);
      await expect(pondPage.form).toBeVisible();
      await expect(phCard.card).toHaveCount(0);
      await gateway.observeNoNewConnections(0, 600);
      await page.screenshot({ path: evidencePath('TC-OOP9-07A/01-invalid-uuid.png'), fullPage: true });

      // 2. Valid UUID + empty token
      await pondPage.connect(POND_01, '');
      expect(await pondPage.isFormValid()).toBe(false);
      await expect(pondPage.form).toBeVisible();
      await expect(phCard.card).toHaveCount(0);
      await gateway.observeNoNewConnections(0, 600);

      // 3. Valid UUID + whitespace-only token
      await pondPage.connect(POND_01, '   ');
      expect(await pondPage.isFormValid()).toBe(false);
      await expect(pondPage.form).toBeVisible();
      await expect(phCard.card).toHaveCount(0);
      await gateway.observeNoNewConnections(0, 600);
      await page.screenshot({ path: evidencePath('TC-OOP9-07A/02-empty-or-blank-token.png'), fullPage: true });

      const tEnd = new Date();
      saveCaseRecord({
        testCaseId: 'TC-OOP9-07A',
        title: 'Form /farmer/ponds chặn UUID sai định dạng và token rỗng/chỉ có khoảng trắng',
        requirementIds: 'FR-MON-001',
        testLevel: 'SYSTEM',
        testType: 'FUNCTIONAL;SECURITY',
        executionMode: 'AUTOMATED',
        priority: 'P1',
        preconditions: 'Ứng dụng web mở tại /farmer/ponds trỏ tới WebSocket gateway có kiểm soát.',
        testData: 'UUID="not-a-valid-uuid" + token="demo-oop9"; UUID hợp lệ + token="" và token="   "',
        testSteps: '1. Nhập UUID sai định dạng rồi bấm Kết nối với ao; 2. Nhập UUID hợp lệ và để trống hoặc chỉ gõ khoảng trắng ở ô token rồi bấm Kết nối với ao; 3. Kiểm tra form validation và số kết nối WebSocket.',
        expectedResult: 'Form chặn gửi (checkValidity()=false), không render PhCard và không mở kết nối WebSocket nào (0 kết nối).',
        actualResult: 'Cả 3 đầu vào không hợp lệ (UUID sai, token rỗng, token khoảng trắng) đều bị form chặn gửi; 0 WebSocket được mở.',
        status: 'PASSED',
        evidenceFiles: ['TC-OOP9-07A/01-invalid-uuid.png', 'TC-OOP9-07A/02-empty-or-blank-token.png'],
        startedAt: toIsoGmt7(tStart),
        finishedAt: toIsoGmt7(tEnd),
        durationSeconds: Number(((tEnd.getTime() - tStart.getTime()) / 1000).toFixed(3)),
        notes: 'OOP-22 / OOP-9. Đối chiếu PondPage.tsx và web/README.md.',
      });
    });

    test('TC-OOP9-07B: Close codes 1007, 1008, 4401, 4403 show exact labels and stop auto-reconnect', async ({
      page,
    }) => {
      const tStart = new Date();
      const pondPage = new PondConnectPage(page);
      const phCard = new PhCardComponent(page);
      const cases = [
        {
          code: 1007,
          policy: { mode: 'closeOnOpen' as const, code: 1007 },
          expectedState: 'badPond',
          expectedBadge: 'Mã ao không hợp lệ',
          expectedHint: 'Kiểm tra lại UUID của ao.',
          screenshot: 'TC-OOP9-07B/01-close-1007.png',
        },
        {
          code: 1008,
          policy: { mode: 'closeAfterAuth' as const, code: 1008 },
          expectedState: 'denied',
          expectedBadge: 'Không có quyền truy cập',
          expectedHint: 'Kiểm tra mã ao và token.',
          screenshot: 'TC-OOP9-07B/02-close-1008.png',
        },
        {
          code: 4401,
          policy: { mode: 'closeAfterAuth' as const, code: 4401 },
          expectedState: 'denied',
          expectedBadge: 'Không có quyền truy cập',
          expectedHint: 'Kiểm tra mã ao và token.',
          screenshot: 'TC-OOP9-07B/03-close-4401.png',
        },
        {
          code: 4403,
          policy: { mode: 'closeAfterAuth' as const, code: 4403 },
          expectedState: 'denied',
          expectedBadge: 'Không có quyền truy cập',
          expectedHint: 'Kiểm tra mã ao và token.',
          screenshot: 'TC-OOP9-07B/04-close-4403.png',
        },
      ];

      const observed: Array<{ code: number; connections: number; badge: string }> = [];

      for (const item of cases) {
        gateway.closeAll(1000, 'Next subcase');
        gateway.resetConnections();
        gateway.setPolicy(item.policy);

        await pondPage.goto(vite.url);
        await pondPage.connect(POND_01, TEST_TOKEN);

        await expect(phCard.card).toHaveAttribute('data-state', item.expectedState);
        await expect(phCard.statusBadge).toHaveText(item.expectedBadge);
        await expect(phCard.noticeHint).toHaveText(item.expectedHint);
        await expect(phCard.phNumber).toHaveCount(0);

        // Observe 2.6s (> 0.5s + 1.0s backoff intervals) to prove NO reconnect loop is opened
        await gateway.observeNoNewConnections(1, 2_600);
        await page.screenshot({ path: evidencePath(item.screenshot), fullPage: true });
        observed.push({
          code: item.code,
          connections: gateway.connections.length,
          badge: await phCard.statusBadge.innerText(),
        });
      }

      const tEnd = new Date();
      saveCaseRecord({
        testCaseId: 'TC-OOP9-07B',
        title: 'Mã đóng WebSocket 1007 / 1008 / 4401 / 4403 hiển thị đúng nhãn và không lặp tự kết nối lại',
        requirementIds: 'FR-MON-001',
        testLevel: 'SYSTEM',
        testType: 'FUNCTIONAL;SECURITY;RELIABILITY',
        executionMode: 'AUTOMATED',
        priority: 'P1',
        preconditions: 'WebSocket gateway có kiểm soát trả mã đóng chuẩn 1007, 1008, 4401, 4403.',
        testData: 'Mã đóng: 1007 (onOpen), 1008 / 4401 / 4403 (afterAuth)',
        testSteps: '1. Lần lượt cấu hình gateway đóng kết nối với mã 1007, 1008, 4401, 4403; 2. Kết nối từ /farmer/ponds; 3. Xác nhận nhãn và gợi ý trên thẻ pH; 4. Theo dõi 2,6 giây (> chu kỳ backoff 0,5s + 1s) để xác nhận không mở thêm kết nối nào.',
        expectedResult: 'Mã 1007 hiển thị "Mã ao không hợp lệ"; 1008/4401/4403 hiển thị "Không có quyền truy cập"; mỗi mã chỉ có đúng 1 kết nối và không tự kết nối lại.',
        actualResult: observed.map((o) => `code ${o.code} -> "${o.badge}" (${o.connections} WS, 0 retry)`).join('; '),
        status: 'PASSED',
        evidenceFiles: cases.map((c) => c.screenshot),
        startedAt: toIsoGmt7(tStart),
        finishedAt: toIsoGmt7(tEnd),
        durationSeconds: Number(((tEnd.getTime() - tStart.getTime()) / 1000).toFixed(3)),
        notes: 'OOP-22 / OOP-9. Đối chiếu usePondPh.ts và web/README.md.',
        metrics: { observed },
      });
    });

    test('TC-OOP9-08A: UI filters offlineSynced, older recordedAt, non-PH channels and wrong pondId', async ({
      page,
    }) => {
      const tStart = new Date();
      const pondPage = new PondConnectPage(page);
      const phCard = new PhCardComponent(page);

      await pondPage.goto(vite.url);
      await pondPage.connect(POND_01, TEST_TOKEN);
      await gateway.waitForNextAuth();

      // Track every .ph-number text ever rendered via MutationObserver
      await page.evaluate(() => {
        const seen: string[] = [];
        (window as unknown as Record<string, string[]>).__oop22SeenPh = seen;
        const obs = new MutationObserver(() => {
          const el = document.querySelector('.ph-number');
          if (el) {
            const txt = (el.textContent || '').trim();
            if (seen[seen.length - 1] !== txt) seen.push(txt);
          }
        });
        obs.observe(document.body, { subtree: true, childList: true, characterData: true });
      });

      const t1 = '2026-12-21T03:30:00.000Z';
      const t0Older = '2026-12-21T03:29:50.000Z';
      const t2 = '2026-12-21T03:30:05.000Z';
      const t3 = '2026-12-21T03:30:10.000Z';
      const t4 = '2026-12-21T03:30:15.000Z';
      const t5Control = '2026-12-21T03:30:20.000Z';

      // Baseline valid frame
      gateway.broadcast({
        type: 'telemetry',
        pondId: POND_01,
        deviceMac: MAC_01,
        seq: 1,
        recordedAt: t1,
        readings: { PH: 7.42, TEMP: 28.0 },
      });
      await phCard.expectConnected();
      await phCard.expectPhDisplay(7.42);
      const expectedT1Gmt7 = formatExpectedGmt7(t1);
      await expect(phCard.timeElement).toHaveText(expectedT1Gmt7);

      // Send 4 non-applicable frames that MUST be ignored:
      // (1) isOfflineSynced: true
      gateway.broadcast({
        type: 'telemetry',
        pondId: POND_01,
        deviceMac: MAC_01,
        seq: 2,
        recordedAt: t2,
        isOfflineSynced: true,
        readings: { PH: 9.99 },
      });
      // (2) Older recordedAt than T1
      gateway.broadcast({
        type: 'telemetry',
        pondId: POND_01,
        deviceMac: MAC_01,
        seq: 3,
        recordedAt: t0Older,
        readings: { PH: 6.11 },
      });
      // (3) Non-PH channel only (TEMP/TDS)
      gateway.broadcast({
        type: 'telemetry',
        pondId: POND_01,
        deviceMac: MAC_01,
        seq: 4,
        recordedAt: t3,
        readings: { TEMP: 29.8, TDS: 400 },
      });
      // (4) Wrong pondId
      gateway.broadcast({
        type: 'telemetry',
        pondId: POND_02,
        deviceMac: 'B1B2C3D4E5F6',
        seq: 5,
        recordedAt: t4,
        readings: { PH: 5.1 },
      });

      await page.screenshot({ path: evidencePath('TC-OOP9-08A/01-filtered-preserved.png'), fullPage: true });
      await expect(phCard.phNumber).toHaveText('7.42 pH');
      await expect(phCard.timeElement).toHaveText(expectedT1Gmt7);

      // Send valid control frame after the 4 ignored frames to prove all prior WS frames were flushed
      gateway.broadcast({
        type: 'telemetry',
        pondId: POND_01,
        deviceMac: MAC_01,
        seq: 6,
        recordedAt: t5Control,
        readings: { PH: 7.88 },
      });
      await phCard.expectPhDisplay(7.88);
      await expect(phCard.timeElement).toHaveText(formatExpectedGmt7(t5Control));

      const seenPh = await page.evaluate(
        () => (window as unknown as Record<string, string[]>).__oop22SeenPh,
      );
      expect(seenPh).toEqual(['7.42 pH', '7.88 pH']);

      const tEnd = new Date();
      saveCaseRecord({
        testCaseId: 'TC-OOP9-08A',
        title: 'Lọc bản tin isOfflineSynced=true, recordedAt cũ hơn, kênh ngoài PH và sai pondId',
        requirementIds: 'FR-MON-001',
        testLevel: 'SYSTEM',
        testType: 'FUNCTIONAL;CONTRACT',
        executionMode: 'AUTOMATED',
        priority: 'P1',
        preconditions: 'Thẻ pH Ao 01 đang Đã kết nối với mẫu nền 7.42 pH tại T1.',
        testData: 'Baseline 7.42 (T1) -> isOfflineSynced:true (9.99) -> older T0 (6.11) -> TEMP only -> Pond 02 (5.10) -> control 7.88 (T5)',
        testSteps: '1. Gửi mẫu nền 7.42 (T1); 2. Gửi liên tiếp 4 bản tin không áp dụng (isOfflineSynced=true, recordedAt cũ hơn, chỉ có TEMP/TDS, sai pondId); 3. Gửi mẫu đối chứng 7.88 (T5) và kiểm tra lịch sử DOM qua MutationObserver.',
        expectedResult: 'Thẻ bỏ qua toàn bộ 4 bản tin không áp dụng, giữ nguyên 7.42 pH và thời điểm T1, sau đó chuyển thẳng sang 7.88 pH khi mẫu đối chứng tới.',
        actualResult: `MutationObserver ghi nhận đúng chuỗi hiển thị ${JSON.stringify(seenPh)}; toàn bộ 4 bản tin không áp dụng bị bỏ qua, mốc GMT+7 T1 ("${expectedT1Gmt7}") giữ nguyên trước mẫu đối chứng.`,
        status: 'PASSED',
        evidenceFiles: ['TC-OOP9-08A/01-filtered-preserved.png'],
        startedAt: toIsoGmt7(tStart),
        finishedAt: toIsoGmt7(tEnd),
        durationSeconds: Number(((tEnd.getTime() - tStart.getTime()) / 1000).toFixed(3)),
        notes: 'OOP-22 / OOP-9. Đối chiếu web/src/features/pond/telemetry.ts và usePondPh.ts.',
        metrics: { seenPh },
      });
    });

    test('TC-OOP9-08B: Responsive layout on desktop (1280px) and mobile (390px, 400px) without horizontal overflow', async ({
      page,
    }) => {
      const tStart = new Date();
      const pondPage = new PondConnectPage(page);
      const phCard = new PhCardComponent(page);

      await pondPage.goto(vite.url, POND_01);
      await pondPage.connect(POND_01, TEST_TOKEN);
      await gateway.waitForNextAuth();

      gateway.broadcast({
        type: 'telemetry',
        pondId: POND_01,
        deviceMac: MAC_01,
        seq: 9001,
        recordedAt: '2026-12-21T03:45:12.000Z',
        readings: { PH: 7.42, TEMP: 28.0 },
      });
      await phCard.expectConnected();
      await phCard.expectPhDisplay(7.42);

      const viewports = [
        { name: 'desktop-1280x800', width: 1280, height: 800, file: 'TC-OOP9-08B/01-desktop-1280x800.png' },
        { name: 'mobile-390x844', width: 390, height: 844, file: 'TC-OOP9-08B/02-mobile-390x844.png' },
        { name: 'mobile-400x800', width: 400, height: 800, file: 'TC-OOP9-08B/03-mobile-400x800.png' },
      ];

      const layoutMetrics: Record<string, unknown> = {};

      for (const vp of viewports) {
        await page.setViewportSize({ width: vp.width, height: vp.height });
        await expect(phCard.card).toBeVisible();
        await expect(phCard.statusBadge).toBeVisible();
        await expect(phCard.phNumber).toBeVisible();
        await expect(phCard.scaleBar).toBeVisible();
        await expect(phCard.timeElement).toBeVisible();

        const metrics = await page.evaluate(() => {
          const docOverflow = document.documentElement.scrollWidth - window.innerWidth;
          const selectors = ['.ph-card', '.ph-badge', '.ph-number', '.ph-scale', '.ph-time'];
          const boxes: Record<string, { left: number; right: number; width: number; height: number }> = {};
          for (const sel of selectors) {
            const el = document.querySelector(sel);
            if (el) {
              const r = el.getBoundingClientRect();
              boxes[sel] = {
                left: Number(r.left.toFixed(1)),
                right: Number(r.right.toFixed(1)),
                width: Number(r.width.toFixed(1)),
                height: Number(r.height.toFixed(1)),
              };
            }
          }
          return {
            innerWidth: window.innerWidth,
            scrollWidth: document.documentElement.scrollWidth,
            horizontalOverflowPx: docOverflow,
            boxes,
          };
        });

        expect(metrics.horizontalOverflowPx, `Horizontal overflow at ${vp.name}`).toBeLessThanOrEqual(0);
        for (const [sel, box] of Object.entries(metrics.boxes)) {
          expect(box.left, `${sel} left clip at ${vp.name}`).toBeGreaterThanOrEqual(0);
          expect(box.right, `${sel} right overflow at ${vp.name}`).toBeLessThanOrEqual(vp.width + 1);
          expect(box.width, `${sel} width at ${vp.name}`).toBeGreaterThan(0);
          expect(box.height, `${sel} height at ${vp.name}`).toBeGreaterThan(0);
        }

        await page.screenshot({ path: evidencePath(vp.file), fullPage: true });
        layoutMetrics[vp.name] = metrics;
      }

      fs.writeFileSync(
        evidencePath('TC-OOP9-08B/responsive-metrics.json'),
        JSON.stringify(layoutMetrics, null, 2),
        'utf8',
      );

      const tEnd = new Date();
      saveCaseRecord({
        testCaseId: 'TC-OOP9-08B',
        title: 'Giao diện responsive trang /farmer/ponds/<UUID> trên desktop (1280px) và mobile (390px, 400px)',
        requirementIds: 'FR-MON-001',
        testLevel: 'SYSTEM',
        testType: 'USABILITY;COMPATIBILITY',
        executionMode: 'AUTOMATED',
        priority: 'P2',
        preconditions: 'Trang /farmer/ponds/<UUID> đang hiển thị thẻ pH trạng thái Đã kết nối.',
        testData: 'Viewport 1280x800, 390x844, 400x800; mẫu pH 7.42',
        testSteps: '1. Mở trang ao đã kết nối; 2. Lần lượt đặt viewport 1280x800, 390x844 và 400x800; 3. Kiểm tra scrollWidth <= innerWidth, bounding box của thẻ pH, badge trạng thái, thanh thang 0–14 và thời điểm GMT+7 không tràn khung; 4. Chụp ảnh bằng chứng.',
        expectedResult: 'Hiển thị rõ ràng trên cả desktop và mobile, không tràn khung và không phát sinh thanh cuộn ngang (horizontalOverflowPx <= 0).',
        actualResult: 'Cả 3 viewport (1280x800, 390x844, 400x800) đạt horizontalOverflowPx = 0; mọi phần tử (.ph-card, .ph-badge, .ph-number, .ph-scale, .ph-time) nằm gọn trong khung hiển thị.',
        status: 'PASSED',
        evidenceFiles: [
          'TC-OOP9-08B/01-desktop-1280x800.png',
          'TC-OOP9-08B/02-mobile-390x844.png',
          'TC-OOP9-08B/03-mobile-400x800.png',
          'TC-OOP9-08B/responsive-metrics.json',
        ],
        startedAt: toIsoGmt7(tStart),
        finishedAt: toIsoGmt7(tEnd),
        durationSeconds: Number(((tEnd.getTime() - tStart.getTime()) / 1000).toFixed(3)),
        notes: 'OOP-22 / OOP-9. Đối chiếu web/src/features/pond/pond.css.',
        metrics: layoutMetrics,
      });
    });
  });
});
