import { execFileSync, spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import { existsSync, mkdirSync, readFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { expect, test, type Page } from '@playwright/test';
import {
  EvidenceRecorder,
  isoNowWithOffset,
  OOSD_COMMIT_SHA,
  type CaseDefinition,
  type TestStatus,
} from '../../src/utils/evidence';

interface StackInfo {
  node?: { nodeVersion?: string; npmVersion?: string };
  tools?: { os?: string; docker?: string; dockerCompose?: string };
  web?: { devUrl?: string; commit?: string; webDir?: string };
  stack?: {
    composeFile?: string;
    envFile?: string;
    composeProject?: string;
    network?: string;
    kongBaseUrl?: string;
    heartbeatConfig?: { offlineTimeoutSeconds?: number };
  };
  simulator?: {
    image?: string;
    scriptPath?: string;
    stateDir?: string;
  };
}

function loadStackInfo(): StackInfo {
  const candidates = [
    process.env.STACK_INFO_PATH,
    path.resolve(process.cwd(), 'STACK_INFO.json'),
  ].filter((p): p is string => Boolean(p && existsSync(p)));

  if (candidates.length > 0) {
    return JSON.parse(readFileSync(candidates[0], 'utf8')) as StackInfo;
  }
  return {};
}

function parseEnvFile(filePath?: string): Record<string, string> {
  if (!filePath || !existsSync(filePath)) return {};
  const map: Record<string, string> = {};
  for (const rawLine of readFileSync(filePath, 'utf8').split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line || line.startsWith('#')) continue;
    const eq = line.indexOf('=');
    if (eq <= 0) continue;
    const k = line.slice(0, eq).trim();
    let v = line.slice(eq + 1).trim();
    if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) {
      v = v.slice(1, -1);
    }
    map[k] = v;
  }
  return map;
}

const STACK = loadStackInfo();
const ENV_MAP = parseEnvFile(STACK.stack?.envFile);
const WEB_URL = process.env.WEB_BASE_URL ?? STACK.web?.devUrl ?? 'http://localhost:5173';
const KONG_URL = process.env.KONG_BASE_URL ?? STACK.stack?.kongBaseUrl ?? 'http://localhost:8000';
const SEED_PASSWORD = process.env.QA_SEED_PASSWORD ?? ENV_MAP.SEED_USER_PASSWORD ?? '';
const MQTT_USERNAME = process.env.QA_MQTT_USERNAME ?? ENV_MAP.MQTT_USERNAME ?? 'aquacare_iot';
const MQTT_PASSWORD = process.env.QA_MQTT_PASSWORD ?? ENV_MAP.MQTT_PASSWORD ?? '';
const COMPOSE_FILE = STACK.stack?.composeFile;
const COMPOSE_ENV_FILE = STACK.stack?.envFile;
const COMPOSE_PROJECT = STACK.stack?.composeProject ?? 'aquacare-qa';
const DOCKER_NETWORK = process.env.QA_DOCKER_NETWORK ?? STACK.stack?.network ?? 'aquacare-net';
const SIMULATOR_IMAGE = STACK.simulator?.image ?? 'aquacare-sim-runner:qa';
const SIMULATOR_SCRIPT =
  process.env.QA_SIMULATOR_SCRIPT ??
  STACK.simulator?.scriptPath ??
  'C:\\Users\\ngnsusinn\\.gemini\\antigravity-cli\\brain\\e11543b0-4bd4-4d65-8cf2-7582c95e018c\\scratch\\pr34\\tools\\node-simulator\\simulator.py';
const SIMULATOR_STATE_DIR = STACK.simulator?.stateDir;
const TEST_RUN_ID = process.env.TEST_RUN_ID ?? 'RUN-20261225-01';
const RETEST_OF_RUN = process.env.QA_RETEST_OF_RUN?.trim() ?? '';
const TESTER_NAME = process.env.QA_TESTER_NAME ?? 'Nguyễn Sun Sin';
const HEARTBEAT_TIMEOUT = Number(
  process.env.QA_HEARTBEAT_TIMEOUT_SECONDS ?? STACK.stack?.heartbeatConfig?.offlineTimeoutSeconds ?? 35,
);

type Role = 'CUSTOMER' | 'ADMIN' | 'WAREHOUSE' | 'DELIVERY' | 'MAINTENANCE' | 'SUPPORT';
const PORTAL_META: Record<Role, { email: string; path: string; name: string; h1: string }> = {
  CUSTOMER: { email: 'customer@aquacare.local', path: '/farmer', name: 'Người nuôi', h1: 'Ao của tôi' },
  ADMIN: { email: 'admin@aquacare.local', path: '/admin', name: 'Quản trị', h1: 'Cổng Quản trị' },
  WAREHOUSE: { email: 'warehouse@aquacare.local', path: '/warehouse', name: 'Kho', h1: 'Cổng Kho' },
  DELIVERY: { email: 'delivery@aquacare.local', path: '/installation', name: 'KTV lắp đặt', h1: 'Cổng KTV lắp đặt' },
  MAINTENANCE: { email: 'maintenance@aquacare.local', path: '/maintenance', name: 'KTV bảo trì', h1: 'Cổng KTV bảo trì' },
  SUPPORT: { email: 'support@aquacare.local', path: '/support', name: 'CSKH', h1: 'Cổng CSKH' },
};

const MAC_A1 = 'A1:B2:C3:D4:E5:F6';
const MAC_A2 = 'B1:B2:C3:D4:E5:F6';
const MAC_A3 = 'C1:B2:C3:D4:E5:F6';
const MAC_A4 = 'D1:B2:C3:D4:E5:F6';
const MAC_B_CANDIDATES = ['AA:BB:CC:DD:EE:02', 'AA:BB:CC:DD:EE:03', 'AA:BB:CC:DD:EE:04', '10:20:30:40:50:01', '10:20:30:40:50:02'];
const MAC_UNPROVISIONED = 'DE:AD:BE:EF:00:99';

function runCompose(args: string[], extraEnv: Record<string, string> = {}): string {
  if (!COMPOSE_FILE) {
    throw new Error('STACK_INFO.json missing stack.composeFile');
  }
  const fullArgs = ['compose', '-p', COMPOSE_PROJECT, '-f', COMPOSE_FILE];
  if (COMPOSE_ENV_FILE) {
    fullArgs.push('--env-file', COMPOSE_ENV_FILE);
  }
  fullArgs.push(...args);
  return execFileSync('docker', fullArgs, {
    encoding: 'utf8',
    env: { ...process.env, ...extraEnv },
  });
}

async function waitForKongIdentityRoute(timeoutMs = 90_000): Promise<void> {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const health = await fetch('http://127.0.0.1:8081/health/ready');
      if (health.ok) {
        const probe = await fetch(`${KONG_URL}/api/v1/auth/login`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: '{}',
        });
        if (probe.status < 500) return;
      }
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 1000));
  }
  throw new Error('Timed out waiting for Kong + svc-identity upstream readiness');
}

function startSimulatorContainer(containerName: string, mac: string, phValue: number): void {
  stopSimulatorContainer(containerName);
  const dockerArgs = [
    'run',
    '-d',
    '--rm',
    '--name',
    containerName,
    '--network',
    DOCKER_NETWORK,
    '-v',
    `${SIMULATOR_SCRIPT}:/app/simulator.py:ro`,
  ];
  if (SIMULATOR_STATE_DIR) {
    mkdirSync(SIMULATOR_STATE_DIR, { recursive: true });
    dockerArgs.push('-v', `${SIMULATOR_STATE_DIR}:/app/.state`);
  }
  dockerArgs.push(
    '-e',
    `MQTT_PASSWORD=${MQTT_PASSWORD}`,
    SIMULATOR_IMAGE,
    '--host',
    'mqtt-broker',
    '--port',
    '1883',
    '--username',
    MQTT_USERNAME,
    '--mac',
    mac.replace(/:/g, ''),
    '--heartbeat',
    '15',
    '--interval',
    '3',
    '--ph',
    String(phValue),
  );
  execFileSync('docker', dockerArgs, { encoding: 'utf8' });
}

function stopSimulatorContainer(containerName: string): void {
  spawnSync('docker', ['rm', '-f', containerName], { encoding: 'utf8' });
}

function getSimulatorLogs(containerName: string): string {
  const res = spawnSync('docker', ['logs', '--tail', '40', containerName], { encoding: 'utf8' });
  return `${res.stdout ?? ''}${res.stderr ?? ''}`;
}

async function uiLogin(page: Page, email: string, password: string) {
  await page.goto(`${WEB_URL}/login`);
  await page.locator('input[type="email"]').fill(email);
  await page.locator('#aq-password').fill(password);
  await page.locator('button.aq-primary').click();
}

function runtimeTestInput(tag: string): string {
  return ['qa', tag, crypto.randomBytes(6).toString('hex')].join('-');
}

const recorder = new EvidenceRecorder(TEST_RUN_ID);
const suffix = Date.now().toString(36);
const farmerAEmail = `farmer.a.${suffix}@aquacare.test`;
const farmerAPassword = runtimeTestInput('fa');
const farmerBEmail = `farmer.b.${suffix}@aquacare.test`;
const farmerBPassword = runtimeTestInput('fb');

const sharedState: {
  farmerBPondId?: string;
  farmerBToken?: string;
  pond1Id?: string;
  pond2Id?: string;
  pond3Id?: string;
  pond4Id?: string;
} = {};

async function executeRecordedCase(
  def: CaseDefinition,
  fn: (ctx: { evidence: string[]; log: (msg: string) => void }) => Promise<{ actual: string; status?: TestStatus; notes?: string }>,
) {
  const startedAt = isoNowWithOffset();
  const startMs = Date.now();
  const evidence: string[] = [];
  const log = (msg: string) => {
    const rel = recorder.appendLog(def.testCaseId, msg);
    if (!evidence.includes(rel)) evidence.push(rel);
  };

  let status: TestStatus = 'PASSED';
  let actualResult = '';
  let notes = '';

  try {
    const outcome = await fn({ evidence, log });
    actualResult = outcome.actual;
    status = outcome.status ?? 'PASSED';
    notes = outcome.notes ?? '';
  } catch (err) {
    status = 'FAILED';
    actualResult = `Lỗi kiểm thử: ${(err as Error).message}`;
    log(`[ERROR] ${(err as Error).stack ?? (err as Error).message}`);
    throw err;
  } finally {
    const finishedAt = isoNowWithOffset();
    const durationSeconds = Number(((Date.now() - startMs) / 1000).toFixed(3));
    const caseNumMatch = /TC-OOP30-(\d+)$/.exec(def.testCaseId);
    const retestNote =
      RETEST_OF_RUN && caseNumMatch
        ? `Retest EXE-OOP-49-${RETEST_OF_RUN}-${caseNumMatch[1].padStart(4, '0')}`
        : '';
    const finalNotes = [retestNote, notes].filter(Boolean).join('; ');
    recorder.recordCase({
      ...def,
      actualResult: actualResult || 'Không ghi nhận được kết quả.',
      status,
      evidenceUrls: evidence,
      startedAt,
      finishedAt,
      durationSeconds,
      notes: finalNotes,
    });
  }
}

test.describe.serial('OOP-49 Live Kong & Stack Integration Verification (TC-OOP30-01..10)', () => {
  test.beforeAll(async ({ browser }) => {
    if (!SEED_PASSWORD) {
      throw new Error('SEED_USER_PASSWORD (via STACK_INFO.json stack.envFile or QA_SEED_PASSWORD) is required.');
    }
    const ver = browser.version();
    const nodeVer = STACK.node?.nodeVersion ?? process.version;
    const npmVer = STACK.node?.npmVersion ?? '11.x';
    const dockerVer = STACK.tools?.docker ?? 'Docker';
    const composeVer = STACK.tools?.dockerCompose ?? 'Docker Compose';
    const osDesc = STACK.tools?.os ?? `${os.type()} ${os.release()} (${os.arch()})`;
    const platform = `${osDesc}; Chromium ${ver}; Desktop 1280x800 / Mobile 390x844; Node ${nodeVer}; npm ${npmVer}; ${dockerVer}; ${composeVer}`;
    recorder.initRunMetadata({
      environment: 'LOCAL',
      platform,
      tester: TESTER_NAME,
      buildCommit: STACK.web?.commit ?? OOSD_COMMIT_SHA,
      notes: `WEB_URL=${WEB_URL}; KONG_URL=${KONG_URL}; HEARTBEAT_OFFLINE_TIMEOUT_SECONDS=${HEARTBEAT_TIMEOUT}`,
    });
  });

  test.afterAll(async () => {
    stopSimulatorContainer('oop49-sim-pond1');
    stopSimulatorContainer('oop49-sim-pond2');
    // Best-effort API cleanup of test ponds so re-runs start with free MACs
    try {
      if (sharedState.farmerBPondId && sharedState.farmerBToken) {
        await fetch(`${KONG_URL}/api/v1/ponds/${sharedState.farmerBPondId}`, {
          method: 'DELETE',
          headers: { Authorization: `Bearer ${sharedState.farmerBToken}` },
        });
      }
      const loginA = await fetch(`${KONG_URL}/api/v1/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: farmerAEmail, password: farmerAPassword }),
      });
      if (loginA.ok) {
        const { accessToken } = (await loginA.json()) as { accessToken: string };
        for (const pid of [sharedState.pond1Id, sharedState.pond2Id, sharedState.pond3Id, sharedState.pond4Id]) {
          if (pid) {
            await fetch(`${KONG_URL}/api/v1/ponds/${pid}`, {
              method: 'DELETE',
              headers: { Authorization: `Bearer ${accessToken}` },
            });
          }
        }
      }
    } catch {
      // ignore cleanup failures
    }
  });

  test('TC-OOP30-01: Đăng ký người nuôi và lỗi xác thực', async ({ page }) => {
    const def: CaseDefinition = {
      executionId: `EXE-OOP-49-${TEST_RUN_ID}-0001`,
      testCaseId: 'TC-OOP30-01',
      requirementIds: 'FR-AUTH-001',
      title: 'Đăng ký người nuôi và lỗi xác thực (409 trùng email, 401 sai mật khẩu, lệch mật khẩu xác nhận)',
      testLevel: 'SYSTEM',
      testType: 'FUNCTIONAL',
      executionMode: 'AUTOMATED',
      priority: 'P1',
      preconditions: 'Web chạy qua Kong tại http://localhost:5173 -> http://localhost:8000; svc-identity healthy.',
      testData: `Email mới ${farmerAEmail}, email trùng ${farmerAEmail}, mật khẩu sai.`,
      testSteps:
        '1. Mở /register và nhập 2 mật khẩu khác nhau; 2. Sửa khớp và gửi POST /api/v1/auth/register; 3. Đăng nhập sai mật khẩu tại /login; 4. Đăng nhập đúng mật khẩu; 5. Đăng xuất và đăng ký lại đúng email vừa tạo.',
      expectedResult:
        'Lệch mật khẩu báo lỗi tại chỗ trước khi gửi; đăng ký mới trả 201 về /login; sai mật khẩu trả 401; đăng nhập đúng trả 200 vào /farmer; trùng email trả 409.',
    };

    await executeRecordedCase(def, async ({ evidence, log }) => {
      const detach = recorder.attachPageLogging(page, def.testCaseId);
      try {
        await page.goto(`${WEB_URL}/register`);
        await page.locator('input[name="name"]').fill('Nguyễn Sun Sin QA');
        await page.locator('input[type="email"]').fill(farmerAEmail);
        await page.locator('#aq-password').fill(farmerAPassword);
        await page.locator('input[name="confirm"]').fill(runtimeTestInput('mismatch'));

        let registerCalls = 0;
        const onReq = (req: { url: () => string }) => {
          if (req.url().includes('/api/v1/auth/register')) registerCalls++;
        };
        page.on('request', onReq);
        await page.locator('button.aq-primary').click();
        await expect(page.locator('[role="alert"]')).toHaveText('Hai mật khẩu chưa khớp.');
        expect(registerCalls).toBe(0);
        page.off('request', onReq);
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '01-register-mismatch.png'));

        // Valid register -> 201
        await page.locator('input[name="confirm"]').fill(farmerAPassword);
        const regResPromise = page.waitForResponse((r) => r.url().includes('/api/v1/auth/register'));
        await page.locator('button.aq-primary').click();
        const regRes = await regResPromise;
        expect(regRes.status()).toBe(201);
        await expect(page).toHaveURL(/\/login$/);
        await expect(page.locator('[role="status"]')).toHaveText('Đã tạo tài khoản. Hãy đăng nhập để quản lý ao.');
        await expect(page.locator('input[type="email"]')).toHaveValue(farmerAEmail);
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '02-register-201-login-prefill.png'));

        // Wrong password -> 401
        await page.locator('#aq-password').fill(runtimeTestInput('wrong'));
        const badLoginPromise = page.waitForResponse((r) => r.url().includes('/api/v1/auth/login'));
        await page.locator('button.aq-primary').click();
        expect((await badLoginPromise).status()).toBe(401);
        await expect(page.locator('[role="alert"]')).toHaveText(/Email hoặc mật khẩu (không|chưa) đúng\./);
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '03-login-401.png'));

        // Valid login -> 200 -> /farmer
        await page.locator('#aq-password').fill(farmerAPassword);
        const okLoginPromise = page.waitForResponse((r) => r.url().includes('/api/v1/auth/login'));
        await page.locator('button.aq-primary').click();
        expect((await okLoginPromise).status()).toBe(200);
        await expect(page).toHaveURL(/\/farmer$/);
        await expect(page.locator('.aq-heading h1')).toHaveText('Ao của tôi');
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '04-login-200-farmer.png'));

        // Duplicate email -> 409
        await page.locator('button:has-text("Đăng xuất")').click();
        await expect(page).toHaveURL(/\/login$/);
        await page.goto(`${WEB_URL}/register`);
        await page.locator('input[name="name"]').fill('Trùng Email');
        await page.locator('input[type="email"]').fill(farmerAEmail);
        await page.locator('#aq-password').fill(farmerAPassword);
        await page.locator('input[name="confirm"]').fill(farmerAPassword);
        const dupPromise = page.waitForResponse((r) => r.url().includes('/api/v1/auth/register'));
        await page.locator('button.aq-primary').click();
        expect((await dupPromise).status()).toBe(409);
        await expect(page.locator('[role="alert"]')).toBeVisible();
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '05-register-409.png'));

        log('TC-OOP30-01 completed all assertions.');
        return {
          actual:
            'Lệch mật khẩu chặn tại chỗ (0 request); đăng ký mới trả 201 và chuyển /login; đăng nhập sai trả 401; đăng nhập đúng trả 200 vào /farmer; trùng email trả 409.',
        };
      } finally {
        detach();
      }
    });
  });

  test('TC-OOP30-02: Điều hướng đúng sáu cổng', async ({ browser }) => {
    const def: CaseDefinition = {
      executionId: `EXE-OOP-49-${TEST_RUN_ID}-0002`,
      testCaseId: 'TC-OOP30-02',
      requirementIds: 'FR-AUTH-001;TC-AUTH-01',
      title: 'Điều hướng đúng 6 cổng theo vai trò và chuyển /login khi chưa đăng nhập',
      testLevel: 'SYSTEM',
      testType: 'FUNCTIONAL',
      executionMode: 'AUTOMATED',
      priority: 'P1',
      preconditions: '6 tài khoản seed cho 6 vai trò đã tồn tại trên svc-identity.',
      testData: 'customer, admin, warehouse, delivery, maintenance, support@aquacare.local.',
      testSteps:
        '1. Mở trực tiếp từng cổng khi chưa đăng nhập; 2. Đăng nhập lần lượt 6 vai trò; 3. Kiểm tra URL, tiêu đề h1 và liên kết cổng trên header.',
      expectedResult:
        'Chưa đăng nhập chuyển /login; 6 vai trò mở đúng /farmer, /admin, /warehouse, /installation, /maintenance, /support với tiêu đề và liên kết khớp vai trò.',
    };

    await executeRecordedCase(def, async ({ evidence, log }) => {
      const results: string[] = [];
      let idx = 1;
      for (const [role, meta] of Object.entries(PORTAL_META) as Array<[Role, (typeof PORTAL_META)[Role]]>) {
        const ctx = await browser.newContext();
        const page = await ctx.newPage();
        const detach = recorder.attachPageLogging(page, def.testCaseId);
        try {
          await page.goto(`${WEB_URL}${meta.path}`);
          await expect(page).toHaveURL(/\/login$/);
          await uiLogin(page, meta.email, SEED_PASSWORD);
          await expect(page).toHaveURL(new RegExp(`${meta.path}$`));
          await expect(page.locator('main h1')).toHaveText(meta.h1);
          await expect(page.locator(`header a[href="${meta.path}"]:not(.aq-brand)`)).toHaveText(meta.name);
          evidence.push(await recorder.captureScreenshot(page, def.testCaseId, `0${idx}-${role.toLowerCase()}.png`));
          results.push(`${role}->${meta.path}`);
          log(`Verified role ${role} -> ${meta.path} (${meta.h1})`);
          idx++;
        } finally {
          detach();
          await ctx.close();
        }
      }
      return {
        actual: `Chưa đăng nhập chuyển /login; cả 6 vai trò điều hướng đúng cổng: ${results.join(', ')}.`,
      };
    });
  });

  test('TC-OOP30-03: Chặn truy cập ngoài quyền và kiểm tra hợp đồng quyền qua Kong', async ({ browser }) => {
    const def: CaseDefinition = {
      executionId: `EXE-OOP-49-${TEST_RUN_ID}-0003`,
      testCaseId: 'TC-OOP30-03',
      requirementIds: 'FR-AUTH-001;TC-AUTH-02',
      title: 'Chặn truy cập chéo cổng trên UI và kiểm tra RBAC/ownership qua Kong (403)',
      testLevel: 'SYSTEM',
      testType: 'SECURITY;FUNCTIONAL',
      executionMode: 'AUTOMATED',
      priority: 'P1',
      preconditions: 'Kong + svc-identity + svc-pond-config hoạt động; có tài khoản Farmer B sở hữu 1 ao riêng.',
      testData: `CUSTOMER (${farmerAEmail}), Farmer B (${farmerBEmail}, MAC rời nhau), 5 vai trò nhân sự.`,
      testSteps:
        '1. Đăng nhập từng vai trò và mở URL cổng vai trò khác; 2. Gọi GET /api/v1/ponds bằng token nhân sự qua Kong; 3. Đăng ký Farmer B tạo 1 ao bằng MAC rời nhau; 4. Kiểm tra Farmer A GET /api/v1/ponds và GET /api/v1/ponds/{farmerB_pondId}.',
      expectedResult:
        'UI hiện Không có quyền truy cập và liên kết về đúng cổng, không lộ nội dung cổng kia; API trả 403 cho nhân sự và Farmer A gọi ao của B nhận 403.',
    };

    await executeRecordedCase(def, async ({ evidence, log }) => {
      // Seed Farmer B + 1 pond via Kong
      const regB = await fetch(`${KONG_URL}/api/v1/auth/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: farmerBEmail, password: farmerBPassword, fullName: 'Farmer B QA' }),
      });
      expect(regB.status).toBe(201);
      const loginB = (await (
        await fetch(`${KONG_URL}/api/v1/auth/login`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: farmerBEmail, password: farmerBPassword }),
        })
      ).json()) as { accessToken: string };
      sharedState.farmerBToken = loginB.accessToken;
      let pondB: { id: string } | undefined;
      let usedMacB = '';
      for (const candMac of MAC_B_CANDIDATES) {
        const createBRes = await fetch(`${KONG_URL}/api/v1/ponds`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${loginB.accessToken}` },
          body: JSON.stringify({ pondName: 'Ao Riêng Farmer B', pondType: 'COMMERCIAL', deviceMac: candMac }),
        });
        if (createBRes.status === 201) {
          pondB = (await createBRes.json()) as { id: string };
          usedMacB = candMac;
          break;
        }
      }
      expect(pondB).toBeTruthy();
      sharedState.farmerBPondId = pondB!.id;
      log(`Created Farmer B pond id=${pondB!.id} with MAC=${usedMacB}`);

      // Cross-portal UI checks across all 6 roles
      const crossPairs: Array<[Role, string, string]> = [
        ['CUSTOMER', '/admin', 'Cổng Quản trị'],
        ['ADMIN', '/farmer', 'Danh sách ao'],
        ['WAREHOUSE', '/support', 'Cổng CSKH'],
        ['DELIVERY', '/maintenance', 'Cổng KTV bảo trì'],
        ['MAINTENANCE', '/warehouse', 'Cổng Kho'],
        ['SUPPORT', '/installation', 'Cổng KTV lắp đặt'],
      ];
      for (const [role, forbiddenPath, forbiddenText] of crossPairs) {
        const meta = PORTAL_META[role];
        const ctx = await browser.newContext();
        const page = await ctx.newPage();
        const detach = recorder.attachPageLogging(page, def.testCaseId);
        try {
          await uiLogin(page, meta.email, SEED_PASSWORD);
          await expect(page).toHaveURL(new RegExp(`${meta.path}$`));
          await page.goto(`${WEB_URL}${forbiddenPath}`);
          await expect(page.locator('section.aq-denied h1')).toHaveText('Không có quyền truy cập');
          await expect(page.locator('section.aq-denied [role="alert"]')).toContainText(`Tài khoản ${meta.name} không thể mở trang này.`);
          await expect(page.locator('section.aq-denied a')).toHaveAttribute('href', meta.path);
          await expect(page.locator(`text=${forbiddenText}`)).toHaveCount(0);
          if (role === 'CUSTOMER' || role === 'ADMIN') {
            evidence.push(
              await recorder.captureScreenshot(page, def.testCaseId, `01-denied-${role.toLowerCase()}.png`),
            );
          }
          log(`UI cross-portal denied verified: ${role} -> ${forbiddenPath}`);
        } finally {
          detach();
          await ctx.close();
        }
      }

      // API contract checks via Kong
      const staffStatuses: string[] = [];
      for (const staffRole of ['ADMIN', 'WAREHOUSE', 'DELIVERY', 'MAINTENANCE', 'SUPPORT'] as Role[]) {
        const staffLogin = (await (
          await fetch(`${KONG_URL}/api/v1/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email: PORTAL_META[staffRole].email, password: SEED_PASSWORD }),
          })
        ).json()) as { accessToken: string };
        const res = await fetch(`${KONG_URL}/api/v1/ponds`, {
          headers: { Authorization: `Bearer ${staffLogin.accessToken}` },
        });
        expect(res.status).toBe(403);
        staffStatuses.push(`${staffRole}=${res.status}`);
      }

      const loginA = (await (
        await fetch(`${KONG_URL}/api/v1/auth/login`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: farmerAEmail, password: farmerAPassword }),
        })
      ).json()) as { accessToken: string };
      const listARes = await fetch(`${KONG_URL}/api/v1/ponds`, {
        headers: { Authorization: `Bearer ${loginA.accessToken}` },
      });
      expect(listARes.status).toBe(200);
      const listA = (await listARes.json()) as Array<{ id: string }>;
      expect(listA.some((p) => p.id === pondB!.id)).toBe(false);

      const getBFromARes = await fetch(`${KONG_URL}/api/v1/ponds/${pondB!.id}`, {
        headers: { Authorization: `Bearer ${loginA.accessToken}` },
      });
      expect(getBFromARes.status).toBe(403);
      log(`API RBAC verified: staff [${staffStatuses.join(', ')}]; Farmer A GET pond B -> 403.`);

      return {
        actual: `6/6 vai trò chặn truy cập chéo cổng đúng thông báo và liên kết về cổng riêng; API qua Kong trả 403 cho cả 5 vai trò nhân sự và 403 khi Farmer A truy cập ao Farmer B.`,
      };
    });
  });

  test('TC-OOP30-04: Làm mới phiên, hết phiên và đăng xuất', async ({ page }) => {
    test.setTimeout(150_000);
    const def: CaseDefinition = {
      executionId: `EXE-OOP-49-${TEST_RUN_ID}-0004`,
      testCaseId: 'TC-OOP30-04',
      requirementIds: 'FR-AUTH-001',
      title: 'Làm mới phiên khi tải lại và sắp hết hạn, thu hồi/hết phiên 401 và đăng xuất',
      testLevel: 'SYSTEM',
      testType: 'FUNCTIONAL;SECURITY',
      executionMode: 'AUTOMATED',
      priority: 'P1',
      preconditions: 'svc-identity và Kong chạy; sử dụng cặp khóa RSA-2048 cố định trong qa-stack khi chạy pha TTL ngắn 24s.',
      testData: `Tài khoản ${farmerAEmail}.`,
      testSteps:
        '1. Đăng nhập và tải lại trang để kiểm tra POST /api/v1/auth/refresh (200); 2. Khởi động lại svc-identity với JWT_ACCESS_TOKEN_TTL_SECONDS=24 (cùng khóa RSA-2048) và đợi làm mới chủ động; 3. Thu hồi refresh token trong DB và tải lại trang (401 -> /login); 4. Đăng nhập lại, bấm Đăng xuất (204) và tải lại /farmer.',
      expectedResult:
        'Tải lại và làm mới chủ động trả 200 giữ đúng vai trò; refresh 401 chuyển /login báo hết phiên; đăng xuất trả 204 và tải lại không khôi phục phiên cũ.',
    };

    await executeRecordedCase(def, async ({ evidence, log }) => {
      const detach = recorder.attachPageLogging(page, def.testCaseId);
      let ttlShortened = false;
      try {
        // 1. Reload refresh (200)
        await uiLogin(page, farmerAEmail, farmerAPassword);
        await expect(page).toHaveURL(/\/farmer$/);
        const reloadRefresh = page.waitForResponse((r) => r.url().includes('/api/v1/auth/refresh'));
        await page.reload();
        expect((await reloadRefresh).status()).toBe(200);
        await expect(page.locator('.aq-heading h1')).toHaveText('Ao của tôi');
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '01-reload-refresh-200.png'));

        // 2. Short-TTL proactive refresh (24s TTL -> renewalDelay = 18s)
        let proactiveVerified = false;
        if (COMPOSE_FILE) {
          runCompose(['up', '-d', '--no-deps', 'svc-identity'], { JWT_ACCESS_TOKEN_TTL_SECONDS: '24' });
          ttlShortened = true;
          await waitForKongIdentityRoute(60_000);
          await page.locator('button:has-text("Đăng xuất")').click();
          await expect(page).toHaveURL(/\/login$/);

          await uiLogin(page, farmerAEmail, farmerAPassword);
          await expect(page).toHaveURL(/\/farmer$/);
          const proactivePromise = page.waitForResponse(
            (r) => r.url().includes('/api/v1/auth/refresh') && r.status() === 200,
            { timeout: 35_000 },
          );
          const res = await proactivePromise;
          expect(res.status()).toBe(200);
          await expect(page.locator('.aq-heading h1')).toHaveText('Ao của tôi');
          proactiveVerified = true;
          evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '02-proactive-refresh-24s.png'));
          log('Proactive refresh under JWT_ACCESS_TOKEN_TTL_SECONDS=24 succeeded with HTTP 200.');
        }

        // 3. Revoke/invalidate browser tab's refresh token by rotating it server-side via Kong, then reload -> 401 -> /login
        const rt = await page.evaluate(() => sessionStorage.getItem('aquacare.session.v1'));
        expect(rt).toBeTruthy();
        const rotateOutOfBand = await fetch(`${KONG_URL}/api/v1/auth/refresh`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refreshToken: rt }),
        });
        expect(rotateOutOfBand.status).toBe(200);
        const rotatedPair = (await rotateOutOfBand.json()) as { accessToken: string; refreshToken: string };
        await fetch(`${KONG_URL}/api/v1/auth/logout`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${rotatedPair.accessToken}`,
          },
          body: JSON.stringify({ refreshToken: rotatedPair.refreshToken }),
        });
        log('Invalidated browser refresh_token via out-of-band /auth/refresh + /auth/logout through Kong.');
        const revokedPromise = page.waitForResponse((r) => r.url().includes('/api/v1/auth/refresh'));
        await page.reload();
        expect((await revokedPromise).status()).toBe(401);
        await expect(page).toHaveURL(/\/login$/);
        await expect(page.locator('[role="status"]')).toHaveText('Phiên đã hết hạn. Vui lòng đăng nhập lại.');
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '03-revoked-refresh-401.png'));

        // Restore standard 900s TTL before logout check
        if (ttlShortened) {
          runCompose(['up', '-d', '--no-deps', 'svc-identity'], { JWT_ACCESS_TOKEN_TTL_SECONDS: '900' });
          ttlShortened = false;
          await waitForKongIdentityRoute(60_000);
        }

        // 4. Logout -> 204 -> reload /farmer stays on /login
        await uiLogin(page, farmerAEmail, farmerAPassword);
        await expect(page).toHaveURL(/\/farmer$/);
        const logoutPromise = page.waitForResponse((r) => r.url().includes('/api/v1/auth/logout'));
        await page.locator('button:has-text("Đăng xuất")').click();
        expect((await logoutPromise).status()).toBe(204);
        await expect(page).toHaveURL(/\/login$/);
        await page.goto(`${WEB_URL}/farmer`);
        await expect(page).toHaveURL(/\/login$/);
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '04-logout-reload.png'));

        return {
          actual: `Tải lại gọi /auth/refresh trả 200; ${proactiveVerified ? 'làm mới chủ động với JWT_ACCESS_TOKEN_TTL_SECONDS=24 trả 200 ở ~18s; ' : ''}thu hồi token trả 401 chuyển /login báo hết phiên; Đăng xuất trả 204 và tải lại /farmer về /login.`,
          notes: proactiveVerified ? 'Đã chạy pha TTL ngắn JWT_ACCESS_TOKEN_TTL_SECONDS=24 với cùng khóa RSA-2048 và khôi phục về 900s.' : '',
        };
      } finally {
        if (ttlShortened) {
          runCompose(['up', '-d', '--no-deps', 'svc-identity'], { JWT_ACCESS_TOKEN_TTL_SECONDS: '900' });
          await waitForKongIdentityRoute(60_000);
        }
        detach();
      }
    });
  });

  test('TC-OOP30-05: Tạo, sửa và chuyển giữa hai ao', async ({ page }) => {
    const def: CaseDefinition = {
      executionId: `EXE-OOP-49-${TEST_RUN_ID}-0005`,
      testCaseId: 'TC-OOP30-05',
      requirementIds: 'FR-POND-001;TC-POND-01',
      title: 'Tạo ao RAS và bể ươm từ tài khoản 0 ao, sửa một ao, tải lại và chuyển qua lại',
      testLevel: 'SYSTEM',
      testType: 'FUNCTIONAL',
      executionMode: 'AUTOMATED',
      priority: 'P1',
      preconditions: `Tài khoản ${farmerAEmail} chưa có ao nào (0 ao). Hai MAC ${MAC_A1} và ${MAC_A2} đã provision và chưa gắn.`,
      testData: `Ao 1: Ao RAS 01 (RAS, ${MAC_A1}); Ao 2: Bể ươm 02 (NURSERY, ${MAC_A2}).`,
      testSteps:
        '1. Đăng nhập tài khoản 0 ao; 2. Tạo ao RAS và bể ươm (POST /api/v1/ponds -> 201); 3. Sửa tên và mô hình ao 1 (PATCH -> 200); 4. Tải lại trang và chuyển qua lại giữa hai ao.',
      expectedResult:
        'Mỗi lần tạo trả 201, danh sách hiện 2 ao · 2 bo đã gắn; PATCH trả 200; sau tải lại tên, mô hình và MAC khớp từng ao và ao còn lại giữ nguyên.',
    };

    await executeRecordedCase(def, async ({ evidence, log }) => {
      const detach = recorder.attachPageLogging(page, def.testCaseId);
      try {
        await uiLogin(page, farmerAEmail, farmerAPassword);
        await expect(page.locator('.aq-heading p')).toHaveText('0 ao · 0 bo đã gắn');

        // Create pond 1 (RAS)
        await page.locator('button:has-text("＋ Tạo ao")').click();
        await page.locator('input[name="name"]').fill('Ao RAS 01');
        await page.locator('select[name="type"]').selectOption('RAS');
        await page.locator('input[name="mac"]').fill(MAC_A1);
        const create1 = page.waitForResponse((r) => r.url().endsWith('/api/v1/ponds') && r.request().method() === 'POST');
        await page.locator('form button.aq-primary').click();
        const res1 = await create1;
        expect(res1.status()).toBe(201);
        const body1 = (await res1.json()) as { id: string };
        sharedState.pond1Id = body1.id;

        // Create pond 2 (NURSERY)
        await page.locator('button:has-text("＋ Tạo ao")').click();
        await page.locator('input[name="name"]').fill('Bể ươm 02');
        await page.locator('select[name="type"]').selectOption('NURSERY');
        await page.locator('input[name="mac"]').fill(MAC_A2);
        const create2 = page.waitForResponse((r) => r.url().endsWith('/api/v1/ponds') && r.request().method() === 'POST');
        await page.locator('form button.aq-primary').click();
        const res2 = await create2;
        expect(res2.status()).toBe(201);
        const body2 = (await res2.json()) as { id: string };
        sharedState.pond2Id = body2.id;

        await expect(page.locator('.aq-heading p')).toHaveText('2 ao · 2 bo đã gắn');
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '01-two-ponds-created.png'));

        // Edit pond 1
        await page.locator('.aq-list button', { hasText: 'Ao RAS 01' }).click();
        await page.locator('button:has-text("Sửa ao")').click();
        await page.locator('input[name="name"]').fill('Ao RAS 01 Đã Sửa');
        await page.locator('select[name="type"]').selectOption('COMMERCIAL');
        const patch1 = page.waitForResponse((r) => r.request().method() === 'PATCH' && r.url().includes(`/api/v1/ponds/${body1.id}`));
        await page.locator('form button.aq-primary').click();
        expect((await patch1).status()).toBe(200);
        await expect(page.locator('p[role="status"]')).toContainText('Sửa hồ sơ ao thành công.');

        // Reload and switch between both ponds
        await page.reload();
        await page.locator('.aq-list button', { hasText: 'Ao RAS 01 Đã Sửa' }).click();
        await expect(page.locator('.aq-details h2').first()).toHaveText('Ao RAS 01 Đã Sửa');
        await expect(page.locator('.aq-details .aq-summary p')).toContainText('Ao thương phẩm');
        await expect(page.locator('.aq-device strong')).toHaveText(MAC_A1);
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '02-pond1-edited.png'));

        await page.locator('.aq-list button', { hasText: 'Bể ươm 02' }).click();
        await expect(page.locator('.aq-details h2').first()).toHaveText('Bể ươm 02');
        await expect(page.locator('.aq-details .aq-summary p')).toContainText('Bể ươm giống');
        await expect(page.locator('.aq-device strong')).toHaveText(MAC_A2);
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '03-pond2-unchanged.png'));

        log(`Created pond1=${body1.id}, pond2=${body2.id}, edited pond1 and verified reload switch.`);
        return {
          actual:
            'Tạo 2 ao trả 201 mỗi lần (2 ao · 2 bo đã gắn); sửa ao 1 trả 200; sau khi tải lại và chuyển qua lại, dữ liệu tên, mô hình và MAC của cả hai ao khớp hoàn toàn.',
        };
      } finally {
        detach();
      }
    });
  });

  test('TC-OOP30-06: Gỡ, gắn lại và chuẩn hóa MAC', async ({ page }) => {
    const def: CaseDefinition = {
      executionId: `EXE-OOP-49-${TEST_RUN_ID}-0006`,
      testCaseId: 'TC-OOP30-06',
      requirementIds: 'FR-POND-001',
      title: 'Gỡ bo (204 Chưa gắn bo), gắn lại bằng 12 ký tự hex viết thường và chuẩn hóa MAC',
      testLevel: 'SYSTEM',
      testType: 'FUNCTIONAL',
      executionMode: 'AUTOMATED',
      priority: 'P1',
      preconditions: 'Ao 1 đang gắn MAC A1:B2:C3:D4:E5:F6.',
      testData: '12 ký tự hex viết thường liền nhau a1b2c3d4e5f6 -> chuẩn hóa A1:B2:C3:D4:E5:F6.',
      testSteps:
        '1. Chọn Ao 1 và bấm Gỡ bo -> Xác nhận gỡ (DELETE /mac -> 204); 2. Bấm Gắn bo và nhập a1b2c3d4e5f6; 3. Kiểm tra payload PUT /mac, UI và tải lại trang.',
      expectedResult:
        'Gỡ trả 204 và hiện Chưa gắn bo; gắn lại trả 204 với payload A1:B2:C3:D4:E5:F6 viết hoa phân cặp bằng dấu hai chấm; sau tải lại MAC thuộc đúng Ao 1.',
    };

    await executeRecordedCase(def, async ({ evidence, log }) => {
      const detach = recorder.attachPageLogging(page, def.testCaseId);
      try {
        await uiLogin(page, farmerAEmail, farmerAPassword);
        await page.locator('.aq-list button', { hasText: 'Ao RAS 01 Đã Sửa' }).click();

        // Unbind -> 204
        await page.locator('.aq-device button', { hasText: 'Gỡ bo' }).click();
        const delMac = page.waitForResponse((r) => r.request().method() === 'DELETE' && r.url().endsWith('/mac'));
        await page.locator('form button.aq-primary', { hasText: 'Xác nhận gỡ' }).click();
        expect((await delMac).status()).toBe(204);
        await expect(page.locator('.aq-device strong')).toHaveText('Chưa gắn bo');
        await expect(page.locator('.aq-list button', { hasText: 'Ao RAS 01 Đã Sửa' })).toContainText('Chưa gắn bo');
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '01-unbound.png'));

        // Rebind with lowercase 12-hex -> PUT 204 with normalized uppercase colon MAC
        await page.locator('.aq-device button', { hasText: 'Gắn bo' }).click();
        await page.locator('input[name="mac"]').fill('a1b2c3d4e5f6');
        const putMacPromise = page.waitForRequest((r) => r.method() === 'PUT' && r.url().endsWith('/mac'));
        const putResPromise = page.waitForResponse((r) => r.request().method() === 'PUT' && r.url().endsWith('/mac'));
        await page.locator('form button.aq-primary', { hasText: 'Lưu' }).click();
        const putReq = await putMacPromise;
        const putRes = await putResPromise;
        expect(putRes.status()).toBe(204);
        expect(putReq.postDataJSON()).toEqual({ deviceMac: MAC_A1 });
        await expect(page.locator('.aq-device strong')).toHaveText(MAC_A1);

        await page.reload();
        await page.locator('.aq-list button', { hasText: 'Ao RAS 01 Đã Sửa' }).click();
        await expect(page.locator('.aq-device strong')).toHaveText(MAC_A1);
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '02-rebound-normalized.png'));
        log(`Verified DELETE /mac 204 and PUT /mac payload=${putReq.postData()}`);

        return {
          actual:
            'Gỡ bo trả 204 và hiện Chưa gắn bo; gắn lại bằng a1b2c3d4e5f6 gửi payload chuẩn hóa A1:B2:C3:D4:E5:F6 trả 204 và giữ đúng MAC trên Ao 1 sau khi tải lại.',
        };
      } finally {
        detach();
      }
    });
  });

  test('TC-OOP30-07: Từ chối MAC trùng, MAC lạ và MAC sai cú pháp', async ({ page }) => {
    const def: CaseDefinition = {
      executionId: `EXE-OOP-49-${TEST_RUN_ID}-0007`,
      testCaseId: 'TC-OOP30-07',
      requirementIds: 'FR-POND-001;TC-POND-02',
      title: 'Từ chối MAC đang gắn ở ao khác (409), MAC chưa provision (422) và MAC sai cú pháp tại chỗ',
      testLevel: 'SYSTEM',
      testType: 'FUNCTIONAL',
      executionMode: 'AUTOMATED',
      priority: 'P1',
      preconditions: `MAC ${MAC_A2} đang gắn cho Ao 2; MAC ${MAC_UNPROVISIONED} chưa có trong danh mục provision.`,
      testData: `MAC sai cú pháp BADMAC; MAC trùng ${MAC_A2}; MAC lạ ${MAC_UNPROVISIONED}.`,
      testSteps:
        '1. Mở Tạo ao và nhập MAC sai cú pháp BADMAC; 2. Nhập MAC trùng B1:B2:C3:D4:E5:F6 (409); 3. Nhập MAC chưa provision DE:AD:BE:EF:00:99 (422); 4. Đóng form và kiểm tra số ao không tăng.',
      expectedResult:
        'MAC sai cú pháp báo lỗi tại chỗ trước khi gửi; MAC trùng trả 409 và MAC lạ trả 422 đều nêu rõ lý do, không tạo ao mới.',
    };

    await executeRecordedCase(def, async ({ evidence, log }) => {
      const detach = recorder.attachPageLogging(page, def.testCaseId);
      try {
        await uiLogin(page, farmerAEmail, farmerAPassword);
        await page.locator('button:has-text("＋ Tạo ao")').click();
        await page.locator('input[name="name"]').fill('Ao Thử Lỗi MAC');
        await page.locator('select[name="type"]').selectOption('COMMERCIAL');

        // Malformed MAC -> client-side validation
        let postCalls = 0;
        const onReq = (r: { url: () => string; method: () => string }) => {
          if (r.url().endsWith('/api/v1/ponds') && r.method() === 'POST') postCalls++;
        };
        page.on('request', onReq);
        await page.locator('input[name="mac"]').fill('BADMAC');
        await page.locator('form button.aq-primary').click();
        await expect(page.locator('form [role="alert"]')).toContainText('MAC cần 12 ký tự');
        expect(postCalls).toBe(0);
        page.off('request', onReq);
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '01-mac-syntax-error.png'));

        // Duplicate MAC -> 409
        await page.locator('input[name="mac"]').fill(MAC_A2);
        const dupRes = page.waitForResponse((r) => r.url().endsWith('/api/v1/ponds') && r.request().method() === 'POST');
        await page.locator('form button.aq-primary').click();
        expect((await dupRes).status()).toBe(409);
        await expect(page.locator('form [role="alert"]')).toContainText(/MAC|bo/i);
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '02-mac-409-duplicate.png'));

        // Unprovisioned MAC -> 422
        await page.locator('input[name="mac"]').fill(MAC_UNPROVISIONED);
        const unprovRes = page.waitForResponse((r) => r.url().endsWith('/api/v1/ponds') && r.request().method() === 'POST');
        await page.locator('form button.aq-primary').click();
        expect((await unprovRes).status()).toBe(422);
        await expect(page.locator('form [role="alert"]')).toContainText(/MAC|bo/i);
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '03-mac-422-unprovisioned.png'));

        await page.locator('button:has-text("Hủy")').click();
        await expect(page.locator('.aq-heading p')).toHaveText('2 ao · 2 bo đã gắn');
        log('Verified malformed client check, 409 duplicate MAC, 422 unprovisioned MAC, and 0 new ponds.');

        return {
          actual:
            'MAC sai cú pháp bị chặn trước khi gửi (0 request); MAC trùng trả 409 và MAC chưa provision trả 422 đều hiển thị lý do rõ ràng, danh sách giữ nguyên 2 ao.',
        };
      } finally {
        detach();
      }
    });
  });

  test('TC-OOP30-08: Mất mạng khi lưu và đối chiếu sau khi kết nối lại', async ({ context, page }) => {
    const def: CaseDefinition = {
      executionId: `EXE-OOP-49-${TEST_RUN_ID}-0008`,
      testCaseId: 'TC-OOP30-08',
      requirementIds: 'FR-POND-001',
      title: 'Mất mạng trước khi lưu, rớt mạng trước/sau khi backend lưu và đối chiếu không trùng lặp',
      testLevel: 'SYSTEM',
      testType: 'RELIABILITY;FUNCTIONAL',
      executionMode: 'AUTOMATED',
      priority: 'P1',
      preconditions: `Đang đăng nhập ${farmerAEmail}; hai MAC dự phòng ${MAC_A3} và ${MAC_A4} đã provision.`,
      testData: `Ao thứ 3: Ao Kiểm Tra Mạng (COMMERCIAL, ${MAC_A3}); Ao thứ 4: Ao Đã Lưu Mất Phản Hồi (NURSERY, ${MAC_A4}).`,
      testSteps:
        '1. Điền biểu mẫu Tạo ao (Ao Kiểm Tra Mạng), bật offline trước khi bấm Lưu; 2. Khôi phục mạng và chặn POST trước khi tới Kong với route.abort("internetdisconnected"), gỡ chặn rồi bấm Tải lại để xác nhận backend chưa lưu và lưu lại 1 lần; 3. Mở Tạo ao (Ao Đã Lưu Mất Phản Hồi), chuyển tiếp POST tới Kong/svc-pond-config để backend lưu thành công (201) nhưng hủy phản hồi trước khi về trình duyệt; 4. Gỡ chặn, bấm Tải lại và xác nhận ao đã lưu xuất hiện đúng 1 lần mà không cần gửi lại POST.',
      expectedResult:
        'Cả ba biến thể đều giữ dữ liệu đang nhập và báo lỗi đúng ngữ cảnh; trường hợp backend chưa nhận yêu cầu tạo đúng 1 hồ sơ khi gửi lại; trường hợp backend đã lưu (201) nhưng mất phản hồi thì sau khi Tải lại ao xuất hiện đúng 1 lần và không cần gửi lại.',
    };

    await executeRecordedCase(def, async ({ evidence, log }) => {
      const detach = recorder.attachPageLogging(page, def.testCaseId);
      try {
        await uiLogin(page, farmerAEmail, farmerAPassword);
        await page.locator('button:has-text("＋ Tạo ao")').click();
        await page.locator('input[name="name"]').fill('Ao Kiểm Tra Mạng');
        await page.locator('select[name="type"]').selectOption('COMMERCIAL');
        await page.locator('input[name="mac"]').fill(MAC_A3);

        // Variant A: offline before submit
        await context.setOffline(true);
        await page.locator('form button.aq-primary').click();
        await expect(page.locator('form [role="alert"]')).toContainText('Mất mạng. Dữ liệu chưa được gửi.');
        await expect(page.locator('input[name="name"]')).toHaveValue('Ao Kiểm Tra Mạng');
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '01-offline-before-save.png'));

        // Variant B: in-flight network drop BEFORE reaching Kong (backend never received POST)
        await context.setOffline(false);
        await page.route('**/api/v1/ponds', async (route) => {
          if (route.request().method() === 'POST') {
            await route.abort('internetdisconnected');
          } else {
            await route.continue();
          }
        });
        await page.locator('form button.aq-primary').click();
        await expect(page.locator('form [role="alert"]')).toContainText('Mất kết nối khi lưu. Chưa xác nhận kết quả.');
        await expect(page.locator('input[name="name"]')).toHaveValue('Ao Kiểm Tra Mạng');
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '02-inflight-fetch-abort.png'));

        // Reconnect, click Tải lại, verify still 2 ponds, then create once
        await page.unroute('**/api/v1/ponds');
        await page.locator('button:has-text("Tải lại")').click();
        await expect(page.locator('.aq-heading p')).toHaveText('2 ao · 2 bo đã gắn');

        await page.locator('button:has-text("＋ Tạo ao")').click();
        await page.locator('input[name="name"]').fill('Ao Kiểm Tra Mạng');
        await page.locator('select[name="type"]').selectOption('COMMERCIAL');
        await page.locator('input[name="mac"]').fill(MAC_A3);
        const create3 = page.waitForResponse((r) => r.url().endsWith('/api/v1/ponds') && r.request().method() === 'POST');
        await page.locator('form button.aq-primary').click();
        const res3 = await create3;
        expect(res3.status()).toBe(201);
        const body3 = (await res3.json()) as { id: string };
        sharedState.pond3Id = body3.id;
        await expect(page.locator('.aq-heading p')).toHaveText('3 ao · 3 bo đã gắn');

        // Unbind pond 3 so TC-09 can verify unbound pond ("Chưa gắn bo") alongside bound ponds
        await page.locator('.aq-device button', { hasText: 'Gỡ bo' }).click();
        await page.locator('form button.aq-primary', { hasText: 'Xác nhận gỡ' }).click();
        await expect(page.locator('.aq-heading p')).toHaveText('3 ao · 2 bo đã gắn');
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '03-reconciled-single-record.png'));

        // Variant C: backend COMMITS POST /api/v1/ponds (HTTP 201), but browser loses the response
        await page.locator('button:has-text("＋ Tạo ao")').click();
        await page.locator('input[name="name"]').fill('Ao Đã Lưu Mất Phản Hồi');
        await page.locator('select[name="type"]').selectOption('NURSERY');
        await page.locator('input[name="mac"]').fill(MAC_A4);

        let backendStatus = 0;
        let savedOnBackend: { id: string; pondName?: string; deviceMac?: string } | undefined;
        await page.route('**/api/v1/ponds', async (route) => {
          if (route.request().method() === 'POST') {
            const backendRes = await route.fetch();
            backendStatus = backendRes.status();
            if (backendRes.ok()) {
              savedOnBackend = (await backendRes.json()) as { id: string; pondName?: string; deviceMac?: string };
            }
            await route.abort('internetdisconnected');
          } else {
            await route.continue();
          }
        });
        await page.locator('form button.aq-primary').click();
        await expect(page.locator('form [role="alert"]')).toContainText('Mất kết nối khi lưu. Chưa xác nhận kết quả.');
        await expect(page.locator('input[name="name"]')).toHaveValue('Ao Đã Lưu Mất Phản Hồi');
        expect(backendStatus).toBe(201);
        expect(savedOnBackend?.id).toBeTruthy();
        sharedState.pond4Id = savedOnBackend!.id;
        // Browser has not received the response yet so list still shows 3 ponds
        await expect(page.locator('.aq-heading p')).toHaveText('3 ao · 2 bo đã gắn');
        log(
          `[variant-c] Backend committed POST /api/v1/ponds -> ${backendStatus} (pondId=${savedOnBackend!.id}, mac=${MAC_A4}) before aborting response to browser.`,
        );
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '04-backend-saved-response-dropped.png'));

        // Unroute, reload list via Tải lại, verify pond appears exactly once with 0 resubmit POSTs
        await page.unroute('**/api/v1/ponds');
        let resubmitPostCalls = 0;
        const onPostReq = (r: { url: () => string; method: () => string }) => {
          if (r.url().endsWith('/api/v1/ponds') && r.method() === 'POST') resubmitPostCalls++;
        };
        page.on('request', onPostReq);
        try {
          const reloadListPromise = page.waitForResponse(
            (r) => r.url().endsWith('/api/v1/ponds') && r.request().method() === 'GET',
          );
          await page.locator('button:has-text("Tải lại")').click();
          const reloadListRes = await reloadListPromise;
          expect(reloadListRes.status()).toBe(200);
          const reloadedPonds = (await reloadListRes.json()) as Array<{
            id: string;
            pondName: string;
            deviceMac?: string;
          }>;
          const matchingById = reloadedPonds.filter((p) => p.id === savedOnBackend!.id);
          const matchingByName = reloadedPonds.filter((p) => p.pondName === 'Ao Đã Lưu Mất Phản Hồi');
          expect(matchingById).toHaveLength(1);
          expect(matchingByName).toHaveLength(1);
          expect(matchingById[0].deviceMac).toBe(MAC_A4);

          await expect(page.locator('.aq-heading p')).toHaveText('4 ao · 3 bo đã gắn');
          await expect(page.locator('.aq-list button')).toHaveCount(4);
          await expect(page.locator('.aq-list button', { hasText: 'Ao Đã Lưu Mất Phản Hồi' })).toHaveCount(1);
          await expect(page.locator('form button.aq-primary')).toHaveCount(0);

          await page.locator('.aq-list button', { hasText: 'Ao Đã Lưu Mất Phản Hồi' }).click();
          await expect(page.locator('.aq-details h2').first()).toHaveText('Ao Đã Lưu Mất Phản Hồi');
          await expect(page.locator('.aq-details .aq-summary p')).toContainText('Bể ươm giống');
          await expect(page.locator('.aq-device strong')).toHaveText(MAC_A4);
          expect(resubmitPostCalls).toBe(0);
        } finally {
          page.off('request', onPostReq);
        }
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '05-reconciled-saved-no-resubmit.png'));
        log(
          `Verified offline + pre-Kong abort + post-commit response drop (pond4=${savedOnBackend!.id}) + Tải lại reconciliation (1 occurrence, 0 POST resends); pond3=${body3.id} unbound for TC-09.`,
        );

        return {
          actual:
            'Cả 3 biến thể đều giữ nguyên dữ liệu form và báo lỗi đúng ngữ cảnh: mất mạng trước lưu bị chặn tại chỗ; rớt trước Kong sau Tải lại vẫn 2 ao và gửi lại tạo đúng 1 ao (3 ao); biến thể backend đã lưu HTTP 201 nhưng trình duyệt mất phản hồi sau khi bấm Tải lại hiển thị đúng 1 lần Ao Đã Lưu Mất Phản Hồi (4 ao · 3 bo đã gắn, MAC D1:B2:C3:D4:E5:F6) với 0 lần gửi lại POST.',
          notes: 'Bổ sung biến thể backend lưu 201 nhưng trình duyệt mất phản hồi theo review PR #15.',
        };
      } finally {
        await page.unroute('**/api/v1/ponds').catch(() => {});
        await context.setOffline(false);
        detach();
      }
    });
  });

  test('TC-OOP30-09: Cập nhật trạng thái thiết bị theo từng ao và kết nối lại WebSocket', async ({ page }) => {
    test.setTimeout(240_000);
    const def: CaseDefinition = {
      executionId: `EXE-OOP-49-${TEST_RUN_ID}-0009`,
      testCaseId: 'TC-OOP30-09',
      requirementIds: 'FR-POND-001;OOP-30',
      title: 'Trạng thái thiết bị theo từng ao (Online -> Offline -> Online, Chưa gắn bo, Chưa rõ, tách pH và WS reconnect)',
      testLevel: 'SYSTEM',
      testType: 'FUNCTIONAL;RELIABILITY',
      executionMode: 'AUTOMATED',
      priority: 'P1',
      preconditions: `Có 2 ao gắn MAC (${MAC_A1}, ${MAC_A2}) và 1 ao chưa gắn bo; aquacare-sim-runner:qa chạy trên ${DOCKER_NETWORK}; HEARTBEAT_OFFLINE_TIMEOUT_SECONDS=${HEARTBEAT_TIMEOUT}s.`,
      testData: `Simulator 1 (${MAC_A1}, pH 7.45, heartbeat 15s), Simulator 2 (${MAC_A2}, pH 6.80, heartbeat 15s).`,
      testSteps:
        '1. Kiểm tra trạng thái ban đầu (Chưa gắn bo, Chưa rõ); 2. Khởi chạy 2 simulator và kiểm tra Online + thẻ pH riêng của Ao 1 (7.45) và Ao 2 (6.80); 3. Dừng Simulator 1 và chờ OfflineDetectionScheduler chuyển Ao 1 sang Offline trong khi Ao 2 vẫn Online; 4. Khởi động lại Simulator 1 để Ao 1 về Online; 5. Gián đoạn WebSocket qua khởi động lại svc-iot-device và xác nhận tự kết nối lại.',
      expectedResult:
        'Ao 1 chuyển Online -> Offline -> Online đúng lúc, Ao 2 giữ Online độc lập, thẻ pH chỉ hiển thị dữ liệu của ao/MAC đang chọn, ao chưa gắn hiện Chưa gắn bo, chưa có trạng thái hoặc mất WS hiện Chưa rõ rồi tự cập nhật lại.',
    };

    await executeRecordedCase(def, async ({ evidence, log }) => {
      if (!MQTT_PASSWORD) {
        throw new Error('MQTT_PASSWORD is required for TC-OOP30-09 simulator.');
      }
      const detach = recorder.attachPageLogging(page, def.testCaseId);
      try {
        await uiLogin(page, farmerAEmail, farmerAPassword);

        // Before simulators start, verify unbound pond shows Chưa gắn bo and bound pond shows Offline/Chưa rõ before heartbeat
        await expect(page.locator('.aq-list button', { hasText: 'Ao Kiểm Tra Mạng' })).toContainText('Chưa gắn bo');
        await expect(page.locator('.aq-list button', { hasText: 'Ao RAS 01 Đã Sửa' })).toContainText(/● (Offline|Chưa rõ)/);
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '01-initial-unbound-preheartbeat.png'));

        // Start 2 simulators
        startSimulatorContainer('oop49-sim-pond1', MAC_A1, 7.45);
        startSimulatorContainer('oop49-sim-pond2', MAC_A2, 6.8);
        log('Started simulator containers oop49-sim-pond1 (7.45) and oop49-sim-pond2 (6.80).');

        await expect(page.locator('.aq-list button', { hasText: 'Ao RAS 01 Đã Sửa' })).toContainText('● Online', { timeout: 45_000 });
        await expect(page.locator('.aq-list button', { hasText: 'Bể ươm 02' })).toContainText('● Online', { timeout: 45_000 });

        await page.locator('.aq-list button', { hasText: 'Ao RAS 01 Đã Sửa' }).click();
        await expect(page.locator('.ph-number strong')).toHaveText('7.45', { timeout: 30_000 });
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '02-both-online-pond1-ph.png'));

        await page.locator('.aq-list button', { hasText: 'Bể ươm 02' }).click();
        await expect(page.locator('.ph-number strong')).toHaveText('6.80', { timeout: 30_000 });
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '03-pond2-ph-isolated.png'));

        // Stop simulator 1 -> Offline while simulator 2 stays Online
        await page.locator('.aq-list button', { hasText: 'Ao RAS 01 Đã Sửa' }).click();
        log(`Stopping oop49-sim-pond1; waiting up to ${HEARTBEAT_TIMEOUT + 30}s for Offline transition...`);
        stopSimulatorContainer('oop49-sim-pond1');
        const offlineTimeoutMs = (HEARTBEAT_TIMEOUT + 35) * 1000;
        await expect(page.locator('.aq-list button', { hasText: 'Ao RAS 01 Đã Sửa' })).toContainText('● Offline', {
          timeout: offlineTimeoutMs,
        });
        await expect(page.locator('.aq-idle h2')).toHaveText('Bo đang Offline');
        await expect(page.locator('.aq-list button', { hasText: 'Bể ươm 02' })).toContainText('● Online');
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '04-pond1-offline-pond2-online.png'));

        // Restart simulator 1 -> back to Online + fresh pH
        startSimulatorContainer('oop49-sim-pond1', MAC_A1, 7.52);
        await expect(page.locator('.aq-list button', { hasText: 'Ao RAS 01 Đã Sửa' })).toContainText('● Online', { timeout: 45_000 });
        await expect(page.locator('.ph-number strong')).toHaveText('7.52', { timeout: 30_000 });
        evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '05-pond1-recovered-online.png'));

        // Interrupt WebSocket by restarting svc-iot-device -> verify transient Chưa rõ then automatic reconnect
        if (COMPOSE_FILE) {
          log('Restarting svc-iot-device to verify WebSocket interruption (Chưa rõ) and auto-reconnect...');
          runCompose(['restart', 'svc-iot-device']);
          await expect(page.locator('.aq-list button', { hasText: 'Ao RAS 01 Đã Sửa' })).toContainText('● Chưa rõ', {
            timeout: 20_000,
          });
          evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '05b-ws-interrupted-unknown.png'));
          await expect(page.locator('.aq-list button', { hasText: 'Ao RAS 01 Đã Sửa' })).toContainText('● Online', {
            timeout: 60_000,
          });
          await expect(page.locator('.ph-number strong')).toHaveText('7.52', { timeout: 30_000 });
          evidence.push(await recorder.captureScreenshot(page, def.testCaseId, '06-ws-reconnected.png'));
        }

        log(`sim-pond1 logs:\n${getSimulatorLogs('oop49-sim-pond1')}`);
        return {
          actual:
            'Ao chưa gắn hiện Chưa gắn bo; 2 simulator lên Online với pH tách biệt (7.45 và 6.80); dừng simulator 1 chuyển Offline (Bo đang Offline) trong khi Ao 2 giữ Online; bật lại lên Online (7.52); gián đoạn WS qua restart svc-iot-device hiện Chưa rõ rồi tự kết nối lại Online.',
        };
      } finally {
        stopSimulatorContainer('oop49-sim-pond1');
        stopSimulatorContainer('oop49-sim-pond2');
        detach();
      }
    });
  });

  test('TC-OOP30-10: Thao tác trên điện thoại và máy tính', async ({ browser }) => {
    const def: CaseDefinition = {
      executionId: `EXE-OOP-49-${TEST_RUN_ID}-0010`,
      testCaseId: 'TC-OOP30-10',
      requirementIds: 'UI-001;UI-002',
      title: 'Khả năng thao tác và hiển thị trên máy tính (1280x800) và điện thoại (390x844)',
      testLevel: 'SYSTEM',
      testType: 'USABILITY;COMPATIBILITY',
      executionMode: 'AUTOMATED',
      priority: 'P2',
      preconditions: `Tài khoản ${farmerAEmail} có >= 2 ao.`,
      testData: 'Viewport Desktop 1280x800 và Mobile 390x844.',
      testSteps:
        '1. Trên 1280x800 và 390x844: đăng nhập, kiểm tra danh sách ao, mở Sửa ao và Lưu, chuyển giữa 2 ao (trên mobile dùng bộ chọn Chuyển nhanh), đọc cảnh báo lỗi MAC và kiểm tra scrollWidth <= innerWidth.',
      expectedResult:
        'Biểu mẫu, nút Lưu, danh sách, trạng thái bo và thông báo đọc và thao tác được ở cả hai kích thước, không tràn ngang; Chuyển nhanh trên mobile đổi đúng ao.',
    };

    await executeRecordedCase(def, async ({ evidence, log }) => {
      const measurements: string[] = [];
      for (const vp of [
        { label: 'desktop', width: 1280, height: 800 },
        { label: 'mobile', width: 390, height: 844 },
      ]) {
        const ctx = await browser.newContext({ viewport: { width: vp.width, height: vp.height } });
        const page = await ctx.newPage();
        const detach = recorder.attachPageLogging(page, def.testCaseId);
        try {
          await uiLogin(page, farmerAEmail, farmerAPassword);
          await expect(page.locator('.aq-heading h1')).toHaveText('Ao của tôi');
          const listOverflow = await page.evaluate(() => ({
            scrollWidth: document.documentElement.scrollWidth,
            innerWidth: window.innerWidth,
          }));
          expect(listOverflow.scrollWidth).toBeLessThanOrEqual(listOverflow.innerWidth);

          if (vp.label === 'mobile') {
            const switcher = page.locator('label.aq-switch select');
            await expect(switcher).toBeVisible();
            await switcher.selectOption({ label: 'Bể ươm 02' });
            await expect(page.locator('.aq-details h2').first()).toHaveText('Bể ươm 02');
          } else {
            await page.locator('.aq-list button', { hasText: 'Bể ươm 02' }).click();
            await expect(page.locator('.aq-details h2').first()).toHaveText('Bể ươm 02');
          }
          evidence.push(await recorder.captureScreenshot(page, def.testCaseId, `01-${vp.label}-list-switch.png`));

          // Edit pond and save
          await page.locator('button:has-text("Sửa ao")').click();
          const saveBtn = page.locator('form button.aq-primary');
          await expect(saveBtn).toBeVisible();
          const patchPromise = page.waitForResponse((r) => r.request().method() === 'PATCH');
          await saveBtn.click();
          expect((await patchPromise).status()).toBe(200);
          await expect(page.locator('p[role="status"]')).toContainText('Sửa hồ sơ ao thành công.');

          // Trigger alert readability check on mobile/desktop via invalid MAC in Tạo ao
          await page.locator('button:has-text("＋ Tạo ao")').click();
          await page.locator('input[name="name"]').fill('Kiểm tra alert');
          await page.locator('input[name="mac"]').fill('BAD');
          await page.locator('form button.aq-primary').click();
          await expect(page.locator('form [role="alert"]')).toContainText(/MAC|bo/i);
          const formOverflow = await page.evaluate(() => ({
            scrollWidth: document.documentElement.scrollWidth,
            innerWidth: window.innerWidth,
          }));
          expect(formOverflow.scrollWidth).toBeLessThanOrEqual(formOverflow.innerWidth);
          evidence.push(await recorder.captureScreenshot(page, def.testCaseId, `02-${vp.label}-form-alert.png`));

          measurements.push(
            `${vp.label}(${vp.width}x${vp.height}): scrollWidth=${listOverflow.scrollWidth}/${formOverflow.scrollWidth}<=${vp.width}`,
          );
          log(`Verified ${vp.label} (${vp.width}x${vp.height}): ${measurements[measurements.length - 1]}`);
        } finally {
          detach();
          await ctx.close();
        }
      }

      return {
        actual: `Đạt trên cả Desktop 1280x800 và Mobile 390x844 (${measurements.join('; ')}): đăng nhập, lưu form, chuyển ao (gồm Chuyển nhanh trên mobile) và đọc cảnh báo rõ ràng, không tràn ngang.`,
      };
    });
  });
});
