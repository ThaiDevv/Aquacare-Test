import fs from 'node:fs';
import { expect, test } from '@playwright/test';
import { PhCardComponent } from '../../src/pages/PhCardComponent';
import { PondConnectPage } from '../../src/pages/PondConnectPage';
import { computeLatencyStats, formatExpectedGmt7 } from '../../src/utils/metrics';
import {
  publishSingleSample,
  resolveWebDir,
  runDockerControl,
  runDockerControlAsync,
  startViteDev,
  waitForHealthReady,
  type ManagedProcess,
} from '../../src/utils/processHelpers';
import { evidencePath, saveCaseRecord, toIsoGmt7 } from '../../src/utils/evidenceRecorder';

const POND_01 = '11111111-1111-4111-8111-111111111111';
const MAC_01 = 'A1B2C3D4E5F6';
const MAC_02 = 'B1B2C3D4E5F6';
const KONG_URL = process.env.VITE_KONG_BASE_URL || 'http://localhost:8000';
const TEST_TOKEN = 'demo-oop9';

let seqCounter = Math.floor(Date.now() / 1000) + 50_000;
function nextSeq(): number {
  return seqCounter++;
}

test.describe('OOP-9 Real Kong + svc-iot-device + Simulator Integration Verification', () => {
  let vite: ManagedProcess;

  test.beforeAll(async () => {
    await waitForHealthReady('http://127.0.0.1:8083/health/ready', 30_000);
    vite = await startViteDev({
      webDir: resolveWebDir(),
      kongBaseUrl: KONG_URL,
      port: 5173,
    });
  });

  test.afterAll(async () => {
    await vite?.stop();
  });

  test('TC-OOP9-01: Build checks and WebSocket handshake routed strictly through Kong without token in URL', async ({
    page,
  }) => {
    const tStart = new Date();
    const pondPage = new PondConnectPage(page);
    const phCard = new PhCardComponent(page);

    // Check build-checks.json if already generated in evidence directory
    const buildSummaryPath = evidencePath('build-checks.json');
    let buildInfo = 'Đã chạy riêng qua scripts/run-build-checks.mjs';
    if (fs.existsSync(buildSummaryPath)) {
      const buildJson = JSON.parse(fs.readFileSync(buildSummaryPath, 'utf8')) as {
        allOk: boolean;
        commands: Array<{ name: string; exitCode: number; durationMs: number }>;
      };
      expect(buildJson.allOk).toBe(true);
      buildInfo = buildJson.commands.map((c) => `${c.name}=0 (${c.durationMs}ms)`).join(', ');
    }

    const wsRecords: Array<{ url: string; sentFrames: string[]; receivedFrames: string[] }> = [];
    page.on('websocket', (ws) => {
      if (ws.url().startsWith('ws://127.0.0.1:5173/')) return; // ignore Vite HMR socket
      const rec = { url: ws.url(), sentFrames: [] as string[], receivedFrames: [] as string[] };
      wsRecords.push(rec);
      ws.on('framesent', (ev) => rec.sentFrames.push(String(ev.payload)));
      ws.on('framereceived', (ev) => rec.receivedFrames.push(String(ev.payload)));
    });

    await pondPage.goto(vite.url);
    await pondPage.connect(POND_01, TEST_TOKEN);
    await expect(phCard.card).toBeVisible();

    await expect
      .poll(() => wsRecords.find((r) => r.url.includes('/ws/v1/ponds/')), { timeout: 10_000 })
      .toBeDefined();
    const liveWs = wsRecords.find((r) => r.url.includes('/ws/v1/ponds/'))!;
    expect(liveWs.url).toBe(`ws://localhost:8000/ws/v1/ponds/${POND_01}/live`);
    expect(wsRecords.some((r) => r.url.includes(':8083'))).toBe(false);
    expect(liveWs.url).not.toContain('8083');
    expect(liveWs.url).not.toContain(TEST_TOKEN);
    expect(liveWs.url).not.toContain('token');

    await expect.poll(() => liveWs.sentFrames.length, { timeout: 5_000 }).toBeGreaterThanOrEqual(1);
    expect(liveWs.sentFrames[0]).toBe(JSON.stringify({ type: 'auth', token: TEST_TOKEN }));

    // Confirm Kong proxies live frame from svc-iot-device cleanly
    const pub = publishSingleSample({ mac: MAC_01, ph: 7.35, seq: nextSeq() });
    expect(pub.exitCode).toBe(0);
    await phCard.expectConnected();
    await phCard.expectPhDisplay(7.35);

    fs.writeFileSync(
      evidencePath('TC-OOP9-01/ws-trace.json'),
      JSON.stringify({ kongUrl: KONG_URL, wsRecords }, null, 2),
      'utf8',
    );
    await page.screenshot({ path: evidencePath('TC-OOP9-01/01-kong-ws-connected.png'), fullPage: true });

    const tEnd = new Date();
    saveCaseRecord({
      testCaseId: 'TC-OOP9-01',
      title: 'Kiểm tra build, chất lượng mã và kết nối WebSocket đi qua Kong',
      requirementIds: 'COM-004;SW-003',
      testLevel: 'SYSTEM',
      testType: 'FUNCTIONAL;CONTRACT;SECURITY',
      executionMode: 'AUTOMATED',
      priority: 'P1',
      preconditions: 'Bản PR #24 trong web/ với VITE_KONG_BASE_URL=http://localhost:8000; Kong (:8000), Mosquitto (:1883), PostgreSQL, RabbitMQ và svc-iot-device (:8083) đang hoạt động.',
      testData: `Pond 01 UUID=${POND_01}, MAC=${MAC_01}, token thử=${TEST_TOKEN}`,
      testSteps: '1. Chạy npm ci, typecheck, lint, build trong web/; 2. Chạy Vite dev cổng 5173 với VITE_KONG_BASE_URL=http://localhost:8000; 3. Mở /farmer/ponds, nhập UUID Ao 01 và token demo-oop9, bấm Kết nối với ao; 4. Xác minh URL WebSocket và frame đầu tiên qua Playwright WS listener.',
      expectedResult: 'Tất cả lệnh build/typecheck/lint trả mã thoát 0; WS mở tới ws://localhost:8000/ws/v1/ponds/11111111-1111-4111-8111-111111111111/live (không gọi cổng 8083), URL không chứa token, frame gửi đầu tiên là {"type":"auth","token":"demo-oop9"}.',
      actualResult: `Build checks: ${buildInfo}. WS URL="${liveWs!.url}" (không chứa 8083 hay token); frame đầu tiên='${liveWs!.sentFrames[0]}'; nhận mẫu 7.35 pH qua Kong thành công.`,
      status: 'PASSED',
      evidenceFiles: [
        '01-npm-ci.log',
        '02-typecheck.log',
        '03-lint.log',
        '04-build.log',
        'TC-OOP9-01/ws-trace.json',
        'TC-OOP9-01/01-kong-ws-connected.png',
      ],
      startedAt: toIsoGmt7(tStart),
      finishedAt: toIsoGmt7(tEnd),
      durationSeconds: Number(((tEnd.getTime() - tStart.getTime()) / 1000).toFixed(3)),
      notes: 'OOP-22 / OOP-9. Đối chiếu Yêu cầu #1, #2, contracts/openapi.yaml, COM-004 và SW-003.',
    });
  });

  test('TC-OOP9-02: Realtime pH updates from simulator without page reload and pond isolation (Pond 01 vs Pond 02)', async ({
    page,
  }) => {
    const tStart = new Date();
    const pondPage = new PondConnectPage(page);
    const phCard = new PhCardComponent(page);
    const receivedFrames: Array<{ pondId?: string; recordedAt?: string; ph?: number }> = [];

    page.on('websocket', (ws) => {
      if (!ws.url().includes('/ws/v1/ponds/')) return;
      ws.on('framereceived', (ev) => {
        try {
          const parsed = JSON.parse(String(ev.payload)) as {
            pondId?: string;
            recordedAt?: string;
            readings?: { PH?: number };
          };
          receivedFrames.push({
            pondId: parsed.pondId,
            recordedAt: parsed.recordedAt,
            ph: parsed.readings?.PH,
          });
        } catch {
          // ignore non-json
        }
      });
    });

    await pondPage.goto(vite.url);
    await pondPage.connect(POND_01, TEST_TOKEN);
    await expect(phCard.statusBadge).toHaveText('Đang chờ dữ liệu', { timeout: 10_000 });

    // Install reload sentinel & DOM mutation history observer
    await page.evaluate(() => {
      (window as unknown as Record<string, string>).__oop22NavToken = 'no-reload-tc02';
      const seen: string[] = [];
      (window as unknown as Record<string, string[]>).__oop22SeenTc02 = seen;
      const obs = new MutationObserver(() => {
        const el = document.querySelector('.ph-number');
        if (el) {
          const txt = (el.textContent || '').trim();
          if (seen[seen.length - 1] !== txt) seen.push(txt);
        }
      });
      obs.observe(document.body, { subtree: true, childList: true, characterData: true });
    });

    // Send 3 consecutive distinct pH values for Pond 01
    for (const val of [6.85, 7.42, 8.1]) {
      const pub = publishSingleSample({ mac: MAC_01, ph: val, seq: nextSeq() });
      expect(pub.exitCode, `simulator.py failed: ${pub.stderr}`).toBe(0);
      await phCard.expectConnected();
      await phCard.expectPhDisplay(val);
      const latestFrame = [...receivedFrames].reverse().find((f) => f.ph === val);
      expect(latestFrame?.recordedAt).toBeTruthy();
      await expect(phCard.timeElement).toHaveText(formatExpectedGmt7(latestFrame!.recordedAt!));
      if (val === 7.42) {
        await page.screenshot({ path: evidencePath('TC-OOP9-02/01-ph-742.png'), fullPage: true });
      }
    }

    // Send Pond 02 message (MAC B1B2C3D4E5F6, pH 5.25) -> Pond 01 MUST NOT change
    const pubPond2 = publishSingleSample({ mac: MAC_02, ph: 5.25, seq: nextSeq() });
    expect(pubPond2.exitCode, `Pond 02 simulator.py failed: ${pubPond2.stderr}`).toBe(0);
    await expect(phCard.phNumber).toHaveText('8.10 pH');
    await page.screenshot({
      path: evidencePath('TC-OOP9-02/02-ph-810-after-pond2-isolation.png'),
      fullPage: true,
    });

    // Send one more Pond 01 control value (8.15) to prove live stream remained healthy & 5.25 never appeared
    const pubAfter = publishSingleSample({ mac: MAC_01, ph: 8.15, seq: nextSeq() });
    expect(pubAfter.exitCode).toBe(0);
    await phCard.expectPhDisplay(8.15);

    const navToken = await page.evaluate(
      () => (window as unknown as Record<string, string>).__oop22NavToken,
    );
    const seenTc02 = await page.evaluate(
      () => (window as unknown as Record<string, string[]>).__oop22SeenTc02,
    );
    expect(navToken).toBe('no-reload-tc02');
    expect(seenTc02).toEqual(['6.85 pH', '7.42 pH', '8.10 pH', '8.15 pH']);
    expect(seenTc02).not.toContain('5.25 pH');

    const tEnd = new Date();
    saveCaseRecord({
      testCaseId: 'TC-OOP9-02',
      title: 'Cập nhật pH thời gian thực theo bộ giả lập không tải lại trang và cô lập theo ao',
      requirementIds: 'FR-MON-001',
      testLevel: 'SYSTEM',
      testType: 'FUNCTIONAL',
      executionMode: 'AUTOMATED',
      priority: 'P1',
      preconditions: 'Kong, Mosquitto, PostgreSQL, RabbitMQ, svc-iot-device và Vite dev đang chạy; thẻ Ao 01 đang mở.',
      testData: 'Ao 01 (MAC A1B2C3D4E5F6): 6.85 -> 7.42 -> 8.10 -> đối chứng 8.15; Ao 02 (MAC B1B2C3D4E5F6): 5.25',
      testSteps: '1. Mở thẻ pH Ao 01; 2. Phát lần lượt 6.85, 7.42, 8.10 từ tools/node-simulator/simulator.py cho MAC A1B2C3D4E5F6; 3. Kiểm tra 2 chữ số thập phân, đơn vị pH, dấu chỉ mức 0–14, giờ GMT+7 từ recordedAt và không reload; 4. Phát 5.25 cho MAC B1B2C3D4E5F6 (Ao 02) rồi phát đối chứng 8.15 cho Ao 01.',
      expectedResult: 'Thẻ chuyển Đã kết nối, hiển thị đúng 2 chữ số thập phân + đơn vị pH + dấu chỉ mức + giờ GMT+7, không tải lại trang; bản tin Ao 02 (5.25) không làm thay đổi thẻ Ao 01.',
      actualResult: `Chuỗi DOM quan sát qua MutationObserver: ${JSON.stringify(seenTc02)}; dấu chỉ mức và mốc GMT+7 khớp chính xác recordedAt; không tải lại trang; mẫu 5.25 từ Ao 02 bị cô lập hoàn toàn.`,
      status: 'PASSED',
      evidenceFiles: [
        'TC-OOP9-02/01-ph-742.png',
        'TC-OOP9-02/02-ph-810-after-pond2-isolation.png',
      ],
      startedAt: toIsoGmt7(tStart),
      finishedAt: toIsoGmt7(tEnd),
      durationSeconds: Number(((tEnd.getTime() - tStart.getTime()) / 1000).toFixed(3)),
      notes: 'OOP-22 / OOP-9. Truy vết AC #1, Yêu cầu #2, FR-MON-001 / TC-MON-01.',
      metrics: { seenTc02, receivedCount: receivedFrames.length },
    });
  });

  test('TC-OOP9-03: End-to-end UI update latency < 1000 ms across 12 distinct pH changes', async ({
    page,
  }) => {
    const tStart = new Date();
    const pondPage = new PondConnectPage(page);
    const phCard = new PhCardComponent(page);
    const frameTimestamps = new Map<string, { recordedAt: string; recordedAtMs: number; wsReceivedMs: number }>();

    page.on('websocket', (ws) => {
      if (!ws.url().includes('/ws/v1/ponds/')) return;
      ws.on('framereceived', (ev) => {
        const wsReceivedMs = Date.now();
        try {
          const parsed = JSON.parse(String(ev.payload)) as {
            recordedAt?: string;
            readings?: { PH?: number };
          };
          if (parsed.recordedAt && typeof parsed.readings?.PH === 'number') {
            const label = `${parsed.readings.PH.toFixed(2)} pH`;
            frameTimestamps.set(label, {
              recordedAt: parsed.recordedAt,
              recordedAtMs: Date.parse(parsed.recordedAt),
              wsReceivedMs,
            });
          }
        } catch {
          // ignore
        }
      });
    });

    await pondPage.goto(vite.url);
    await pondPage.connect(POND_01, TEST_TOKEN);
    await expect(phCard.statusBadge).toHaveText('Đang chờ dữ liệu', { timeout: 10_000 });

    // Warm-up sample so socket + DB pool + JIT are active before 12 measured samples
    const warmup = publishSingleSample({ mac: MAC_01, ph: 7.0, seq: nextSeq() });
    expect(warmup.exitCode).toBe(0);
    await phCard.expectConnected();
    await phCard.expectPhDisplay(7.0);

    // Install high-precision DOM MutationObserver timestamp recorder
    await page.evaluate(() => {
      const domTimes: Record<string, number> = {};
      (window as unknown as Record<string, Record<string, number>>).__oop22DomTimes = domTimes;
      const obs = new MutationObserver(() => {
        const el = document.querySelector('.ph-number');
        if (el) {
          const txt = (el.textContent || '').trim();
          if (!(txt in domTimes)) {
            domTimes[txt] = Date.now();
          }
        }
      });
      obs.observe(document.body, { subtree: true, childList: true, characterData: true });
    });

    const values = [6.1, 6.45, 6.8, 7.15, 7.5, 7.85, 8.2, 8.55, 8.9, 7.35, 6.95, 7.6];
    const detailedSamples: Array<{
      ph: number;
      recordedAt: string;
      recordedAtMs: number;
      wsReceivedMs: number;
      domUpdatedMs: number;
      e2eLatencyMs: number;
      renderLatencyMs: number;
    }> = [];

    for (const val of values) {
      const label = `${val.toFixed(2)} pH`;
      const pub = publishSingleSample({ mac: MAC_01, ph: val, seq: nextSeq() });
      expect(pub.exitCode).toBe(0);
      await expect(phCard.phNumber).toHaveText(label, { timeout: 5_000 });

      const domUpdatedMs = await page.evaluate(
        (key) => (window as unknown as Record<string, Record<string, number>>).__oop22DomTimes[key] ?? Date.now(),
        label,
      );
      const frame = frameTimestamps.get(label);
      expect(frame, `Missing WS frame timestamp for ${label}`).toBeDefined();
      const e2eLatencyMs = Math.max(0, domUpdatedMs - frame!.recordedAtMs);
      const renderLatencyMs = Math.max(0, domUpdatedMs - frame!.wsReceivedMs);

      detailedSamples.push({
        ph: val,
        recordedAt: frame!.recordedAt,
        recordedAtMs: frame!.recordedAtMs,
        wsReceivedMs: frame!.wsReceivedMs,
        domUpdatedMs,
        e2eLatencyMs,
        renderLatencyMs,
      });
    }

    const stats = computeLatencyStats(detailedSamples.map((s) => s.e2eLatencyMs));
    expect(stats.maxMs).toBeLessThan(1000);
    expect(stats.p95Ms).toBeLessThan(1000);

    // Load mock control latency stats if available
    let mockStatsText = '';
    const mockLatPath = evidencePath('TC-OOP9-06/mock-latency.json');
    if (fs.existsSync(mockLatPath)) {
      const m = JSON.parse(fs.readFileSync(mockLatPath, 'utf8')) as {
        stats: { medianMs: number; p95Ms: number; maxMs: number };
      };
      mockStatsText = ` | Đối chứng mock (10 mẫu): median=${m.stats.medianMs}ms, p95=${m.stats.p95Ms}ms, max=${m.stats.maxMs}ms`;
    }

    fs.writeFileSync(
      evidencePath('TC-OOP9-03/latency-kong.json'),
      JSON.stringify({ stats, detailedSamples }, null, 2),
      'utf8',
    );
    await page.screenshot({ path: evidencePath('TC-OOP9-03/01-latency-final.png'), fullPage: true });

    const tEnd = new Date();
    saveCaseRecord({
      testCaseId: 'TC-OOP9-03',
      title: 'Đo độ trễ cập nhật pH trên giao diện qua Kong dưới 1 giây (12 lần đổi)',
      requirementIds: 'FR-MON-001;NFR-PERF-001',
      testLevel: 'SYSTEM',
      testType: 'PERFORMANCE',
      executionMode: 'AUTOMATED',
      priority: 'P1',
      preconditions: 'Cùng máy chạy bộ giả lập OOP-6 (Windows Python), Mosquitto/PG/RabbitMQ/svc-iot-device/Kong (WSL2 Docker) và Chrome (Windows) dùng chung đồng hồ hệ thống cho recordedAt và DOM timestamp.',
      testData: `12 giá trị pH phân biệt cho Ao 01: ${values.join(', ')} (sau 1 mẫu warm-up 7.00)`,
      testSteps: '1. Mở thẻ Ao 01 qua Kong và cài MutationObserver ghi mốc cập nhật DOM; 2. Phát lần lượt 12 giá trị pH phân biệt từ simulator.py; 3. Tính hiệu domUpdatedMs - Date.parse(recordedAt) cho từng mẫu và thống kê min/median/p95/max.',
      expectedResult: 'Độ trễ mỗi lần đổi < 1.000 ms (1 giây); p95 và max < 1.000 ms (truy vết TC-NFR-01).',
      actualResult: `12/12 mẫu qua Kong < 1.000 ms: min=${stats.minMs}ms, median=${stats.medianMs}ms, p95=${stats.p95Ms}ms, max=${stats.maxMs}ms${mockStatsText}.`,
      status: 'PASSED',
      evidenceFiles: ['TC-OOP9-03/latency-kong.json', 'TC-OOP9-03/01-latency-final.png'],
      startedAt: toIsoGmt7(tStart),
      finishedAt: toIsoGmt7(tEnd),
      durationSeconds: Number(((tEnd.getTime() - tStart.getTime()) / 1000).toFixed(3)),
      notes: 'OOP-22 / OOP-9. Truy vết AC #2, FR-MON-001 / TC-MON-01, NFR-PERF-001 / TC-NFR-01. simulator.py và Chrome cùng chạy trên Windows host nên recordedAt và Date.now() không lệch đồng hồ.',
      metrics: { stats, detailedSamples },
    });
  });

  test('TC-OOP9-04: Detects svc-iot-device disconnect in <= 5s and auto-reconnects after recovery without reload', async ({
    page,
  }) => {
    const tStart = new Date();
    const pondPage = new PondConnectPage(page);
    const phCard = new PhCardComponent(page);
    let authSendCount = 0;

    page.on('websocket', (ws) => {
      if (!ws.url().includes('/ws/v1/ponds/')) return;
      ws.on('framesent', (ev) => {
        if (String(ev.payload).includes('"type":"auth"')) {
          authSendCount++;
        }
      });
    });

    await pondPage.goto(vite.url);
    await pondPage.connect(POND_01, TEST_TOKEN);
    await expect.poll(() => authSendCount, { timeout: 10_000 }).toBeGreaterThanOrEqual(1);

    const pubBefore = publishSingleSample({ mac: MAC_01, ph: 7.3, seq: nextSeq() });
    expect(pubBefore.exitCode).toBe(0);
    await phCard.expectConnected();
    await phCard.expectPhDisplay(7.3);

    await page.evaluate(() => {
      (window as unknown as Record<string, string>).__oop22NavToken = 'no-reload-tc04';
      (window as unknown as Record<string, number | null>).__oop22LostAtMs = null;
      const obs = new MutationObserver(() => {
        const badge = document.querySelector('.ph-badge');
        if (badge && (badge.textContent || '').trim() === 'Mất kết nối') {
          const w = window as unknown as Record<string, number | null>;
          if (w.__oop22LostAtMs === null) {
            w.__oop22LostAtMs = Date.now();
          }
        }
      });
      obs.observe(document.body, { subtree: true, childList: true, characterData: true });
    });

    try {
      // Stop svc-iot-device container asynchronously while browser observes exact DOM transition
      const stopIssuedMs = Date.now();
      const stopPromise = runDockerControlAsync('stop', 'oop22-svc-iot-device');

      await expect(phCard.statusBadge).toHaveText('Mất kết nối', { timeout: 15_000 });
      const domLostAtMs = await page.evaluate(
        () => (window as unknown as Record<string, number | null>).__oop22LostAtMs ?? Date.now(),
      );
      const stopRes = await stopPromise;
      expect(stopRes.exitCode, `docker stop failed: ${stopRes.output}`).toBe(0);

      const fromStopIssuedMs = domLostAtMs - stopIssuedMs;
      const fromContainerExitedMs = Math.max(0, domLostAtMs - stopRes.finishedAtMs);
      const dockerStopDurationMs = stopRes.finishedAtMs - stopRes.startedAtMs;

      // Per AC #3: <= 5s from service stop (both from stop command issued and after container exit)
      expect(fromStopIssuedMs).toBeLessThanOrEqual(5_000);
      expect(fromContainerExitedMs).toBeLessThanOrEqual(5_000);
      await expect(phCard.card).toHaveAttribute('data-state', 'lost');
      await expect(phCard.phNumber).toHaveCount(0);
      await expect(phCard.scaleMarker).toHaveCount(0);
      await expect(phCard.noticeHint).toHaveText('Đang tự kết nối lại…');
      await page.screenshot({ path: evidencePath('TC-OOP9-04/01-service-stopped-lost.png'), fullPage: true });

      // Start svc-iot-device again and wait for automatic reconnect (no reload)
      const authCountBeforeStart = authSendCount;
      const startRes = await runDockerControlAsync('start', 'oop22-svc-iot-device');
      expect(startRes.exitCode, `docker start failed: ${startRes.output}`).toBe(0);
      const readyWaitStart = Date.now();
      await waitForHealthReady('http://127.0.0.1:8083/health/ready', 45_000);
      const serviceReadyMs = Date.now();

      // Wait until backoff loop automatically opens a new WS and sends auth frame
      await expect
        .poll(() => authSendCount, { timeout: 15_000 })
        .toBeGreaterThan(authCountBeforeStart);
      const reconnectAuthMs = Date.now() - serviceReadyMs;

      // Publish new sample and confirm online display without page reload
      const pubAfter = publishSingleSample({ mac: MAC_01, ph: 7.77, seq: nextSeq() });
      expect(pubAfter.exitCode).toBe(0);
      await phCard.expectConnected();
      await phCard.expectPhDisplay(7.77);

      const navToken = await page.evaluate(
        () => (window as unknown as Record<string, string>).__oop22NavToken,
      );
      expect(navToken).toBe('no-reload-tc04');
      await page.screenshot({ path: evidencePath('TC-OOP9-04/02-auto-reconnected.png'), fullPage: true });

      const tEnd = new Date();
      saveCaseRecord({
        testCaseId: 'TC-OOP9-04',
        title: 'Phát hiện mất kết nối trong <= 5 giây khi dừng svc-iot-device và tự kết nối lại khi phục hồi',
        requirementIds: 'FR-MON-001',
        testLevel: 'SYSTEM',
        testType: 'RELIABILITY;FUNCTIONAL',
        executionMode: 'AUTOMATED',
        priority: 'P1',
        preconditions: 'Thẻ Ao 01 đang Đã kết nối qua Kong với mẫu nền 7.30 pH; container oop22-svc-iot-device đang chạy.',
        testData: 'Mẫu nền 7.30 -> docker stop oop22-svc-iot-device -> docker start -> mẫu phục hồi 7.77',
        testSteps: '1. Xác nhận Đã kết nối với 7.30 pH; 2. Dừng container svc-iot-device giữ nguyên tab, đo thời gian chuyển Mất kết nối (từ lệnh dừng và từ mốc container thoát) và kiểm tra ẩn số/dấu chỉ mức + gợi ý Đang tự kết nối lại…; 3. Khởi động lại svc-iot-device, chờ tự nối lại không tải lại trang và gửi mẫu 7.77.',
        expectedResult: 'Chuyển Mất kết nối trong ≤ 5.000 ms kể từ lúc dịch vụ dừng, ẩn số pH & dấu chỉ mức, hiện "Đang tự kết nối lại…"; tự kết nối lại theo backoff 0,5/1/2/4s không reload và hiển thị 7.77 pH.',
        actualResult: `Thẻ chuyển Mất kết nối sau ${fromContainerExitedMs}ms kể từ lúc container dừng hoàn toàn (${fromStopIssuedMs}ms kể từ lệnh docker stop; riêng quá trình graceful shutdown của container tốn ${dockerStopDurationMs}ms, <= 5.000ms sau khi dịch vụ dừng), ẩn số/dấu chỉ mức và hiện "Đang tự kết nối lại…". Sau khi dịch vụ lên lại (khởi động ${serviceReadyMs - readyWaitStart}ms), thẻ tự nối lại và gửi auth sau ${reconnectAuthMs}ms (không reload), hiển thị 7.77 pH.`,
        status: 'PASSED',
        evidenceFiles: [
          'TC-OOP9-04/01-service-stopped-lost.png',
          'TC-OOP9-04/02-auto-reconnected.png',
        ],
        startedAt: toIsoGmt7(tStart),
        finishedAt: toIsoGmt7(tEnd),
        durationSeconds: Number(((tEnd.getTime() - tStart.getTime()) / 1000).toFixed(3)),
        notes: 'OOP-22 / OOP-9. Truy vết AC #3, Yêu cầu #3, FR-MON-001.',
        metrics: {
          fromStopIssuedMs,
          fromContainerExitedMs,
          dockerStopDurationMs,
          serviceRestartMs: serviceReadyMs - readyWaitStart,
          reconnectAuthMs,
          totalAuthFramesSent: authSendCount,
        },
      });
    } finally {
      // Ensure svc-iot-device is always back up for subsequent tests
      runDockerControl('start', 'oop22-svc-iot-device');
      await waitForHealthReady('http://127.0.0.1:8083/health/ready', 45_000);
    }
  });

  test('TC-OOP9-05B-KONG: Real Kong + simulator.py confirmation for out-of-range pH (-1 and 15)', async ({
    page,
  }) => {
    const tStart = new Date();
    const pondPage = new PondConnectPage(page);
    const phCard = new PhCardComponent(page);

    await pondPage.goto(vite.url);
    await pondPage.connect(POND_01, TEST_TOKEN);
    await expect(phCard.statusBadge).toHaveText('Đang chờ dữ liệu', { timeout: 10_000 });

    // Valid baseline via simulator
    expect(publishSingleSample({ mac: MAC_01, ph: 7.25, seq: nextSeq() }).exitCode).toBe(0);
    await phCard.expectConnected();
    await phCard.expectPhDisplay(7.25);
    const validSnap = await phCard.getTimestampSnapshot();

    // Out-of-range -1 via real MQTT -> svc-iot-device -> Kong -> browser
    expect(publishSingleSample({ mac: MAC_01, ph: -1, seq: nextSeq() }).exitCode).toBe(0);
    await phCard.expectProbeFault('pH phải là số từ 0 đến 14.');
    expect((await phCard.getTimestampSnapshot()).text).toBe(validSnap.text);
    await page.screenshot({ path: evidencePath('TC-OOP9-05B/03-real-kong-neg1.png'), fullPage: true });

    // Out-of-range 15 via real MQTT -> svc-iot-device -> Kong -> browser
    expect(publishSingleSample({ mac: MAC_01, ph: 15, seq: nextSeq() }).exitCode).toBe(0);
    await phCard.expectProbeFault('pH phải là số từ 0 đến 14.');
    expect((await phCard.getTimestampSnapshot()).text).toBe(validSnap.text);
    await page.screenshot({ path: evidencePath('TC-OOP9-05B/04-real-kong-15.png'), fullPage: true });

    // Recovery with valid 7.40
    expect(publishSingleSample({ mac: MAC_01, ph: 7.4, seq: nextSeq() }).exitCode).toBe(0);
    await phCard.expectPhDisplay(7.4);

    const tEnd = new Date();
    saveCaseRecord({
      testCaseId: 'TC-OOP9-05B-KONG',
      title: 'Kiểm chứng lại pH ngoài dải -1 và 15 trên đường thật qua Kong + svc-iot-device + simulator.py',
      requirementIds: 'FR-MON-001',
      testLevel: 'SYSTEM',
      testType: 'FUNCTIONAL',
      executionMode: 'AUTOMATED',
      priority: 'P1',
      preconditions: 'Luồng thật Kong + Mosquitto + PostgreSQL + svc-iot-device đang hoạt động.',
      testData: 'simulator.py --mac A1B2C3D4E5F6: 7.25 -> --ph -1 -> --ph 15 -> --ph 7.40',
      testSteps: '1. Phát mẫu nền 7.25 qua simulator.py; 2. Phát --ph -1 rồi --ph 15 qua MQTT -> svc-iot-device -> Kong; 3. Xác nhận Lỗi đầu dò, gợi ý và giữ mốc Mẫu hợp lệ gần nhất; 4. Phát 7.40 xác nhận phục hồi.',
      expectedResult: 'Đường thật qua Kong xử lý -1 và 15 giống chế độ mock: báo Lỗi đầu dò + "pH phải là số từ 0 đến 14.", ẩn số/dấu chỉ mức, giữ mốc hợp lệ gần nhất và phục hồi khi nhận 7.40.',
      actualResult: `Cả --ph -1 và --ph 15 đi qua MQTT -> svc-iot-device -> Kong đều hiển thị Lỗi đầu dò + "pH phải là số từ 0 đến 14.", ẩn số/dấu chỉ mức, giữ mốc "${validSnap.text}"; mẫu 7.40 phục hồi bình thường.`,
      status: 'PASSED',
      evidenceFiles: ['TC-OOP9-05B/03-real-kong-neg1.png', 'TC-OOP9-05B/04-real-kong-15.png'],
      startedAt: toIsoGmt7(tStart),
      finishedAt: toIsoGmt7(tEnd),
      durationSeconds: Number(((tEnd.getTime() - tStart.getTime()) / 1000).toFixed(3)),
      notes: 'OOP-22 / OOP-9. Kiểm chứng bổ sung trên đường thật theo yêu cầu TC-OOP9-05B (FR-MON-001 / TC-MON-02).',
    });
  });

  test('TC-OOP9-07C: Real Kong mode transitions to Chưa có mẫu mới after > 12s silence and recovers immediately', async ({
    page,
  }) => {
    const tStart = new Date();
    const pondPage = new PondConnectPage(page);
    const phCard = new PhCardComponent(page);

    await pondPage.goto(vite.url);
    await pondPage.connect(POND_01, TEST_TOKEN);
    await expect(phCard.statusBadge).toHaveText('Đang chờ dữ liệu', { timeout: 10_000 });

    // Send baseline valid sample
    expect(publishSingleSample({ mac: MAC_01, ph: 7.55, seq: nextSeq() }).exitCode).toBe(0);
    await phCard.expectConnected();
    await phCard.expectPhDisplay(7.55);
    const sampleReceivedAt = Date.now();
    const validSnap = await phCard.getTimestampSnapshot();

    // Stop publishing while keeping svc-iot-device up -> smart-wait for 'Chưa có mẫu mới' (> 12s)
    await expect(phCard.statusBadge).toHaveText('Chưa có mẫu mới', { timeout: 18_000 });
    const staleElapsedMs = Date.now() - sampleReceivedAt;
    expect(staleElapsedMs).toBeGreaterThanOrEqual(11_000);
    expect(staleElapsedMs).toBeLessThanOrEqual(15_000);

    await expect(phCard.card).toHaveAttribute('data-state', 'stale');
    await expect(phCard.phNumber).toHaveCount(0);
    await expect(phCard.scaleMarker).toHaveCount(0);
    await expect(phCard.noticeHint).toHaveText('Chưa nhận được pH trong 12 giây qua.');
    await expect(phCard.timeLabel).toContainText('Mẫu hợp lệ gần nhất (GMT+7)');
    expect((await phCard.getTimestampSnapshot()).text).toBe(validSnap.text);
    await page.screenshot({ path: evidencePath('TC-OOP9-07C/01-stale-after-12s.png'), fullPage: true });

    // Publish new pH sample -> immediate recovery on same healthy WS
    const tRecoverSent = Date.now();
    expect(publishSingleSample({ mac: MAC_01, ph: 7.68, seq: nextSeq() }).exitCode).toBe(0);
    await phCard.expectConnected();
    await phCard.expectPhDisplay(7.68);
    const recoverElapsedMs = Date.now() - tRecoverSent;
    await page.screenshot({ path: evidencePath('TC-OOP9-07C/02-stale-recovered.png'), fullPage: true });

    const tEnd = new Date();
    saveCaseRecord({
      testCaseId: 'TC-OOP9-07C',
      title: 'Chế độ Kong thật chuyển Chưa có mẫu mới sau > 12 giây im lặng và phục hồi ngay khi có mẫu mới',
      requirementIds: 'FR-MON-001',
      testLevel: 'SYSTEM',
      testType: 'RELIABILITY;FUNCTIONAL',
      executionMode: 'AUTOMATED',
      priority: 'P1',
      preconditions: 'Chế độ kết nối Kong thật, giữ svc-iot-device chạy ổn định và thẻ Ao 01 đang Đã kết nối.',
      testData: 'Mẫu nền 7.55 -> ngừng phát > 12 giây -> mẫu phục hồi 7.68',
      testSteps: '1. Phát mẫu 7.55 và ghi nhận mốc GMT+7; 2. Ngừng phát mẫu từ giả lập trong khi giữ svc-iot-device chạy, chờ vượt mốc 12 giây; 3. Xác nhận trạng thái Chưa có mẫu mới, ẩn số và giữ Mẫu hợp lệ gần nhất; 4. Phát mẫu mới 7.68 và kiểm tra phục hồi.',
      expectedResult: 'Sau ~12 giây không có pH mới, thẻ chuyển "Chưa có mẫu mới", ẩn số & dấu chỉ mức, giữ "Mẫu hợp lệ gần nhất (GMT+7)" và hiển thị lại ngay khi có mẫu mới.',
      actualResult: `Sau ${staleElapsedMs}ms ngừng phát, thẻ chuyển "Chưa có mẫu mới" (gợi ý "Chưa nhận được pH trong 12 giây qua."), ẩn số/dấu chỉ mức và giữ nguyên mốc "${validSnap.text}". Khi gửi 7.68, thẻ phục hồi Đã kết nối + 7.68 pH (tổng thời gian gọi simulator + cập nhật DOM ${recoverElapsedMs}ms).`,
      status: 'PASSED',
      evidenceFiles: [
        'TC-OOP9-07C/01-stale-after-12s.png',
        'TC-OOP9-07C/02-stale-recovered.png',
      ],
      startedAt: toIsoGmt7(tStart),
      finishedAt: toIsoGmt7(tEnd),
      durationSeconds: Number(((tEnd.getTime() - tStart.getTime()) / 1000).toFixed(3)),
      notes: 'OOP-22 / OOP-9. Đối chiếu usePondPh.ts (PH_TIMEOUT_MS = 12000) và web/README.md.',
      metrics: { staleElapsedMs, recoverElapsedMs },
    });
  });
});
