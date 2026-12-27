import crypto from 'node:crypto';
import { expect, test, type Page } from '@playwright/test';
import { MOCK_SEED_PASSWORD, MockGateway, type Role } from '../../src/utils/mockGateway';
import { startViteDev, type ViteServerHandle } from '../../src/utils/viteHarness';

const PORTAL_META: Record<Role, { email: string; path: string; name: string; h1: string }> = {
  CUSTOMER: { email: 'customer@aquacare.local', path: '/farmer', name: 'Người nuôi', h1: 'Ao của tôi' },
  ADMIN: { email: 'admin@aquacare.local', path: '/admin', name: 'Quản trị', h1: 'Cổng Quản trị' },
  WAREHOUSE: { email: 'warehouse@aquacare.local', path: '/warehouse', name: 'Kho', h1: 'Cổng Kho' },
  DELIVERY: { email: 'delivery@aquacare.local', path: '/installation', name: 'KTV lắp đặt', h1: 'Cổng KTV lắp đặt' },
  MAINTENANCE: { email: 'maintenance@aquacare.local', path: '/maintenance', name: 'KTV bảo trì', h1: 'Cổng KTV bảo trì' },
  SUPPORT: { email: 'support@aquacare.local', path: '/support', name: 'CSKH', h1: 'Cổng CSKH' },
};

let gateway: MockGateway;
let vite: ViteServerHandle;

test.beforeAll(async () => {
  gateway = new MockGateway();
  await gateway.start();
  vite = await startViteDev(gateway.baseUrl);
});

test.afterAll(async () => {
  await vite?.stop();
  await gateway?.stop();
});

test.beforeEach(() => {
  gateway.reset();
});

async function uiLogin(page: Page, email: string, password: string) {
  await page.goto(`${vite.url}/login`);
  await page.locator('input[type="email"]').fill(email);
  await page.locator('#aq-password').fill(password);
  await page.locator('button.aq-primary').click();
}

test.describe('OOP-49 CI-safe UI & Mock Gateway Verification (TC-OOP30-01..10)', () => {
  test('TC-OOP30-01: Farmer registration, duplicate email (409), wrong password (401), confirm mismatch', async ({ page }) => {
    const newEmail = 'farmer.tc01@aquacare.test';
    const sampleInput = ['qa', 'reg', crypto.randomBytes(6).toString('hex')].join('-');
    const mismatchInput = ['qa', 'diff', crypto.randomBytes(6).toString('hex')].join('-');
    const invalidInput = ['qa', 'wrong', crypto.randomBytes(6).toString('hex')].join('-');

    // Mismatched passwords -> client-side error, zero network requests
    await page.goto(`${vite.url}/register`);
    const reqCountBefore = gateway.requests.length;
    await page.locator('input[name="name"]').fill('Nguyễn Văn A');
    await page.locator('input[type="email"]').fill(newEmail);
    await page.locator('#aq-password').fill(sampleInput);
    await page.locator('input[name="confirm"]').fill(mismatchInput);
    await page.locator('button.aq-primary').click();
    await expect(page.locator('[role="alert"]')).toHaveText('Hai mật khẩu chưa khớp.');
    expect(gateway.requests.length).toBe(reqCountBefore);

    // Valid registration -> 201, redirected to /login with status + prefilled email
    await page.locator('input[name="confirm"]').fill(sampleInput);
    await page.locator('button.aq-primary').click();
    await expect(page).toHaveURL(/\/login$/);
    await expect(page.locator('[role="status"]')).toHaveText('Đã tạo tài khoản. Hãy đăng nhập để quản lý ao.');
    await expect(page.locator('input[type="email"]')).toHaveValue(newEmail);

    // Login with wrong password -> 401
    await page.locator('#aq-password').fill(invalidInput);
    await page.locator('button.aq-primary').click();
    await expect(page.locator('[role="alert"]')).toContainText('Email hoặc mật khẩu chưa đúng.');

    // Login with newly created password -> 200, /farmer
    await page.locator('#aq-password').fill(sampleInput);
    await page.locator('button.aq-primary').click();
    await expect(page).toHaveURL(/\/farmer$/);
    await expect(page.locator('.aq-heading h1')).toHaveText('Ao của tôi');

    // Repeat registration with existing email -> 409
    await page.locator('button:has-text("Đăng xuất")').click();
    await page.goto(`${vite.url}/register`);
    await page.locator('input[name="name"]').fill('Trùng Email');
    await page.locator('input[type="email"]').fill(newEmail);
    await page.locator('#aq-password').fill(sampleInput);
    await page.locator('input[name="confirm"]').fill(sampleInput);
    await page.locator('button.aq-primary').click();
    await expect(page.locator('[role="alert"]')).toContainText('Email đã được đăng ký.');
  });

  test('TC-OOP30-02: Unauthenticated redirect and 6-role portal routing', async ({ browser }) => {
    for (const [role, meta] of Object.entries(PORTAL_META) as Array<[Role, (typeof PORTAL_META)[Role]]>) {
      const context = await browser.newContext();
      const page = await context.newPage();

      // Unauthenticated access redirects to /login
      await page.goto(`${vite.url}${meta.path}`);
      await expect(page).toHaveURL(/\/login$/);

      await uiLogin(page, meta.email, MOCK_SEED_PASSWORD);
      await expect(page).toHaveURL(new RegExp(`${meta.path}$`));
      await expect(page.locator('main h1')).toHaveText(meta.h1);
      await expect(page.locator(`header a[href="${meta.path}"]:not(.aq-brand)`)).toHaveText(meta.name);

      await context.close();
    }
  });

  test('TC-OOP30-03: Cross-portal access denial & API RBAC/ownership isolation (403)', async ({ browser }) => {
    // Seed Farmer B with 1 pond using disjoint MAC
    await fetch(`${gateway.baseUrl}/api/v1/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: 'farmerb.tc03@aquacare.test', password: MOCK_SEED_PASSWORD, fullName: 'Farmer B' }),
    });
    const loginB = await (
      await fetch(`${gateway.baseUrl}/api/v1/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: 'farmerb.tc03@aquacare.test', password: MOCK_SEED_PASSWORD }),
      })
    ).json() as { accessToken: string };
    const pondB = await (
      await fetch(`${gateway.baseUrl}/api/v1/ponds`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${loginB.accessToken}` },
        body: JSON.stringify({ pondName: 'Ao Farmer B', pondType: 'COMMERCIAL', deviceMac: 'AA:BB:CC:DD:EE:01' }),
      })
    ).json() as { id: string };

    // UI cross-portal denial for CUSTOMER and ADMIN
    const ctxCustomer = await browser.newContext();
    const pageCustomer = await ctxCustomer.newPage();
    await uiLogin(pageCustomer, PORTAL_META.CUSTOMER.email, MOCK_SEED_PASSWORD);
    await expect(pageCustomer).toHaveURL(/\/farmer$/);
    await pageCustomer.goto(`${vite.url}/admin`);
    await expect(pageCustomer.locator('section.aq-denied h1')).toHaveText('Không có quyền truy cập');
    await expect(pageCustomer.locator('section.aq-denied [role="alert"]')).toContainText('Tài khoản Người nuôi không thể mở trang này.');
    await expect(pageCustomer.locator('section.aq-denied a')).toHaveAttribute('href', '/farmer');
    await expect(pageCustomer.locator('text=Cổng Quản trị')).toHaveCount(0);
    await ctxCustomer.close();

    const ctxAdmin = await browser.newContext();
    const pageAdmin = await ctxAdmin.newPage();
    await uiLogin(pageAdmin, PORTAL_META.ADMIN.email, MOCK_SEED_PASSWORD);
    await expect(pageAdmin).toHaveURL(/\/admin$/);
    await pageAdmin.goto(`${vite.url}/farmer`);
    await expect(pageAdmin.locator('section.aq-denied h1')).toHaveText('Không có quyền truy cập');
    await expect(pageAdmin.locator('section.aq-denied a')).toHaveAttribute('href', '/admin');
    await expect(pageAdmin.locator('text=Danh sách ao')).toHaveCount(0);
    await ctxAdmin.close();

    // API RBAC check: Staff GET /api/v1/ponds -> 403; Farmer A GET Farmer B pond -> 403
    const loginAdmin = await (
      await fetch(`${gateway.baseUrl}/api/v1/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: PORTAL_META.ADMIN.email, password: MOCK_SEED_PASSWORD }),
      })
    ).json() as { accessToken: string };
    const staffPondsRes = await fetch(`${gateway.baseUrl}/api/v1/ponds`, {
      headers: { Authorization: `Bearer ${loginAdmin.accessToken}` },
    });
    expect(staffPondsRes.status).toBe(403);

    const loginA = await (
      await fetch(`${gateway.baseUrl}/api/v1/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: PORTAL_META.CUSTOMER.email, password: MOCK_SEED_PASSWORD }),
      })
    ).json() as { accessToken: string };
    const farmerAPonds = await (
      await fetch(`${gateway.baseUrl}/api/v1/ponds`, {
        headers: { Authorization: `Bearer ${loginA.accessToken}` },
      })
    ).json() as Array<{ id: string }>;
    expect(farmerAPonds.some((p) => p.id === pondB.id)).toBe(false);

    const crossOwnerRes = await fetch(`${gateway.baseUrl}/api/v1/ponds/${pondB.id}`, {
      headers: { Authorization: `Bearer ${loginA.accessToken}` },
    });
    expect(crossOwnerRes.status).toBe(403);
  });

  test('TC-OOP30-04: Reload refresh, proactive short-TTL refresh, revoked 401 expiry, and logout', async ({ page }) => {
    // Configure short access token TTL (14s -> renewalDelay = 10.5s)
    gateway.setAccessTtlSeconds(14);
    await uiLogin(page, PORTAL_META.CUSTOMER.email, MOCK_SEED_PASSWORD);
    await expect(page).toHaveURL(/\/farmer$/);

    // Reload page -> calls /api/v1/auth/refresh -> 200 and preserves portal
    const reloadRefresh = page.waitForResponse((r) => r.url().endsWith('/api/v1/auth/refresh') && r.status() === 200);
    await page.reload();
    await reloadRefresh;
    await expect(page.locator('.aq-heading h1')).toHaveText('Ao của tôi');

    // Wait for proactive timer-driven refresh
    const proactiveRefresh = page.waitForResponse(
      (r) => r.url().endsWith('/api/v1/auth/refresh') && r.status() === 200,
      { timeout: 18_000 },
    );
    await proactiveRefresh;
    await expect(page.locator('.aq-heading h1')).toHaveText('Ao của tôi');

    // Revoke refresh tokens on server and reload -> 401 -> /login with expiry message
    gateway.revokeRefreshTokensForUser(PORTAL_META.CUSTOMER.email);
    await page.reload();
    await expect(page).toHaveURL(/\/login$/);
    await expect(page.locator('[role="status"]')).toHaveText('Phiên đã hết hạn. Vui lòng đăng nhập lại.');

    // Re-login and click Đăng xuất -> POST /logout 204 -> reload /farmer stays at /login
    gateway.setAccessTtlSeconds(900);
    await uiLogin(page, PORTAL_META.CUSTOMER.email, MOCK_SEED_PASSWORD);
    await expect(page).toHaveURL(/\/farmer$/);

    const logoutRes = page.waitForResponse((r) => r.url().endsWith('/api/v1/auth/logout') && r.status() === 204);
    await page.locator('button:has-text("Đăng xuất")').click();
    await logoutRes;
    await expect(page).toHaveURL(/\/login$/);

    await page.goto(`${vite.url}/farmer`);
    await expect(page).toHaveURL(/\/login$/);
  });

  test('TC-OOP30-05: Create RAS & NURSERY ponds, edit one, reload & switch between two ponds', async ({ page }) => {
    await uiLogin(page, PORTAL_META.CUSTOMER.email, MOCK_SEED_PASSWORD);
    await expect(page.locator('.aq-heading p')).toHaveText('0 ao · 0 bo đã gắn');

    // Create pond 1 (RAS)
    await page.locator('button:has-text("＋ Tạo ao")').click();
    await page.locator('input[name="name"]').fill('Ao RAS 01');
    await page.locator('select[name="type"]').selectOption('RAS');
    await page.locator('input[name="mac"]').fill('A1:B2:C3:D4:E5:F6');
    await page.locator('form button.aq-primary').click();
    await expect(page.locator('p[role="status"]')).toContainText('Tạo ao mới thành công.');

    // Create pond 2 (NURSERY)
    await page.locator('button:has-text("＋ Tạo ao")').click();
    await page.locator('input[name="name"]').fill('Bể ươm 02');
    await page.locator('select[name="type"]').selectOption('NURSERY');
    await page.locator('input[name="mac"]').fill('B1:B2:C3:D4:E5:F6');
    await page.locator('form button.aq-primary').click();
    await expect(page.locator('.aq-heading p')).toHaveText('2 ao · 2 bo đã gắn');

    // Edit pond 1
    await page.locator('.aq-list button', { hasText: 'Ao RAS 01' }).click();
    await page.locator('button:has-text("Sửa ao")').click();
    await page.locator('input[name="name"]').fill('Ao RAS 01 Đã Sửa');
    await page.locator('select[name="type"]').selectOption('COMMERCIAL');
    await page.locator('form button.aq-primary').click();
    await expect(page.locator('p[role="status"]')).toContainText('Sửa hồ sơ ao thành công.');

    // Reload and verify switching between both ponds
    await page.reload();
    await page.locator('.aq-list button', { hasText: 'Ao RAS 01 Đã Sửa' }).click();
    await expect(page.locator('.aq-details h2').first()).toHaveText('Ao RAS 01 Đã Sửa');
    await expect(page.locator('.aq-details .aq-summary p')).toContainText('Ao thương phẩm');
    await expect(page.locator('.aq-device strong')).toHaveText('A1:B2:C3:D4:E5:F6');

    await page.locator('.aq-list button', { hasText: 'Bể ươm 02' }).click();
    await expect(page.locator('.aq-details h2').first()).toHaveText('Bể ươm 02');
    await expect(page.locator('.aq-details .aq-summary p')).toContainText('Bể ươm giống');
    await expect(page.locator('.aq-device strong')).toHaveText('B1:B2:C3:D4:E5:F6');
  });

  test('TC-OOP30-06: Unbind board (204), rebind lowercase 12-hex normalized to uppercase colon MAC', async ({ page }) => {
    gateway.seedPond(PORTAL_META.CUSTOMER.email, 'Ao Gắn Bo', 'RAS', 'A1:B2:C3:D4:E5:F6');
    await uiLogin(page, PORTAL_META.CUSTOMER.email, MOCK_SEED_PASSWORD);

    await page.locator('.aq-device button', { hasText: 'Gỡ bo' }).click();
    await page.locator('form button.aq-primary', { hasText: 'Xác nhận gỡ' }).click();
    await expect(page.locator('.aq-device strong')).toHaveText('Chưa gắn bo');
    await expect(page.locator('.aq-list button')).toContainText('Chưa gắn bo');

    await page.locator('.aq-device button', { hasText: 'Gắn bo' }).click();
    await page.locator('input[name="mac"]').fill('a1b2c3d4e5f6');
    await page.locator('form button.aq-primary', { hasText: 'Lưu' }).click();
    await expect(page.locator('.aq-device strong')).toHaveText('A1:B2:C3:D4:E5:F6');

    const putReq = gateway.requests.find((r) => r.method === 'PUT' && r.path.endsWith('/mac'));
    expect(putReq?.body).toEqual({ deviceMac: 'A1:B2:C3:D4:E5:F6' });

    await page.reload();
    await expect(page.locator('.aq-device strong')).toHaveText('A1:B2:C3:D4:E5:F6');
  });

  test('TC-OOP30-07: Reject duplicate MAC (409), unprovisioned MAC (422), and malformed MAC client-side', async ({ page }) => {
    gateway.seedPond(PORTAL_META.CUSTOMER.email, 'Ao Đang Dùng Bo', 'RAS', 'A1:B2:C3:D4:E5:F6');
    gateway.seedPond(PORTAL_META.CUSTOMER.email, 'Ao Trống', 'NURSERY', undefined);

    await uiLogin(page, PORTAL_META.CUSTOMER.email, MOCK_SEED_PASSWORD);
    await page.locator('.aq-list button', { hasText: 'Ao Trống' }).click();
    await page.locator('.aq-device button', { hasText: 'Gắn bo' }).click();

    // Malformed MAC -> client-side validation error without API call
    const beforeMalformed = gateway.requests.length;
    await page.locator('input[name="mac"]').fill('BADMAC');
    await page.locator('form button.aq-primary').click();
    await expect(page.locator('form [role="alert"]')).toContainText('MAC cần 12 ký tự');
    expect(gateway.requests.length).toBe(beforeMalformed);

    // Duplicate MAC -> 409
    await page.locator('input[name="mac"]').fill('A1:B2:C3:D4:E5:F6');
    await page.locator('form button.aq-primary').click();
    await expect(page.locator('form [role="alert"]')).toContainText('MAC đang được sử dụng ở ao khác.');

    // Unprovisioned syntactically valid MAC -> 422
    await page.locator('input[name="mac"]').fill('DE:AD:BE:EF:00:99');
    await page.locator('form button.aq-primary').click();
    await expect(page.locator('form [role="alert"]')).toContainText('MAC lạ. Kiểm tra mã trên bo.');

    // Verify Ao Trống still has no board
    await page.locator('button:has-text("Hủy")').click();
    await expect(page.locator('.aq-device strong')).toHaveText('Chưa gắn bo');
  });

  test('TC-OOP30-08: Offline before save, in-flight FetchError abort, backend-saved response drop & reload reconciliation', async ({ context, page }) => {
    await uiLogin(page, PORTAL_META.CUSTOMER.email, MOCK_SEED_PASSWORD);
    await page.locator('button:has-text("＋ Tạo ao")').click();
    await page.locator('input[name="name"]').fill('Ao Kiểm Tra Mạng');
    await page.locator('select[name="type"]').selectOption('COMMERCIAL');
    await page.locator('input[name="mac"]').fill('A1:B2:C3:D4:E5:F6');

    // Variant A: offline before clicking Lưu
    await context.setOffline(true);
    await page.locator('form button.aq-primary').click();
    await expect(page.locator('form [role="alert"]')).toContainText('Mất mạng. Dữ liệu chưa được gửi.');
    await expect(page.locator('input[name="name"]')).toHaveValue('Ao Kiểm Tra Mạng');

    // Restore online, Variant B: in-flight network drop before reaching backend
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

    // Unroute, click Tải lại, verify 0 ponds, create once -> exactly 1 pond
    await page.unroute('**/api/v1/ponds');
    await page.locator('button:has-text("Tải lại")').click();
    await expect(page.locator('.aq-heading p')).toHaveText('0 ao · 0 bo đã gắn');

    await page.locator('button:has-text("＋ Tạo ao")').click();
    await page.locator('input[name="name"]').fill('Ao Kiểm Tra Mạng');
    await page.locator('select[name="type"]').selectOption('COMMERCIAL');
    await page.locator('input[name="mac"]').fill('A1:B2:C3:D4:E5:F6');
    await page.locator('form button.aq-primary').click();
    await expect(page.locator('.aq-heading p')).toHaveText('1 ao · 1 bo đã gắn');
    await expect(page.locator('.aq-list button')).toHaveCount(1);

    // Variant C: backend commits POST /api/v1/ponds (201), but browser loses the response
    await page.locator('button:has-text("＋ Tạo ao")').click();
    await page.locator('input[name="name"]').fill('Ao Đã Lưu Mất Phản Hồi');
    await page.locator('select[name="type"]').selectOption('NURSERY');
    await page.locator('input[name="mac"]').fill('B1:B2:C3:D4:E5:F6');

    let backendSavedStatus = 0;
    let backendSavedId = '';
    await page.route('**/api/v1/ponds', async (route) => {
      if (route.request().method() === 'POST') {
        const res = await route.fetch();
        backendSavedStatus = res.status();
        if (res.ok()) {
          const body = (await res.json()) as { id: string };
          backendSavedId = body.id;
        }
        await route.abort('internetdisconnected');
      } else {
        await route.continue();
      }
    });
    await page.locator('form button.aq-primary').click();
    await expect(page.locator('form [role="alert"]')).toContainText('Mất kết nối khi lưu. Chưa xác nhận kết quả.');
    await expect(page.locator('input[name="name"]')).toHaveValue('Ao Đã Lưu Mất Phản Hồi');
    expect(backendSavedStatus).toBe(201);
    expect(backendSavedId).toBeTruthy();
    await expect(page.locator('.aq-heading p')).toHaveText('1 ao · 1 bo đã gắn');

    // Unroute and click Tải lại: saved pond appears exactly once with zero resubmit POSTs
    await page.unroute('**/api/v1/ponds');
    const postCountBeforeReload = gateway.requests.filter(
      (r) => r.method === 'POST' && r.path === '/api/v1/ponds',
    ).length;
    await page.locator('button:has-text("Tải lại")').click();
    await expect(page.locator('.aq-heading p')).toHaveText('2 ao · 2 bo đã gắn');
    await expect(page.locator('.aq-list button')).toHaveCount(2);
    await expect(page.locator('.aq-list button', { hasText: 'Ao Đã Lưu Mất Phản Hồi' })).toHaveCount(1);
    await expect(page.locator('form button.aq-primary')).toHaveCount(0);

    await page.locator('.aq-list button', { hasText: 'Ao Đã Lưu Mất Phản Hồi' }).click();
    await expect(page.locator('.aq-details h2').first()).toHaveText('Ao Đã Lưu Mất Phản Hồi');
    await expect(page.locator('.aq-device strong')).toHaveText('B1:B2:C3:D4:E5:F6');
    const postCountAfterReload = gateway.requests.filter(
      (r) => r.method === 'POST' && r.path === '/api/v1/ponds',
    ).length;
    expect(postCountAfterReload).toBe(postCountBeforeReload);
  });

  test('TC-OOP30-09: Per-pond realtime device_status (Online/Offline/Chưa rõ/Chưa gắn bo), pH isolation & WS reconnect', async ({ page }) => {
    const pond1 = gateway.seedPond(PORTAL_META.CUSTOMER.email, 'Ao Realtime 1', 'RAS', 'A1:B2:C3:D4:E5:F6');
    const pond2 = gateway.seedPond(PORTAL_META.CUSTOMER.email, 'Ao Realtime 2', 'NURSERY', 'B1:B2:C3:D4:E5:F6');
    gateway.seedPond(PORTAL_META.CUSTOMER.email, 'Ao Chưa Gắn', 'ORNAMENTAL', undefined);

    // Suppress initial status on pond1 so UI initially shows ● Chưa rõ
    gateway.setAutoStatus(pond1.id, 'SUPPRESS');
    gateway.setAutoStatus(pond2.id, 'ONLINE');

    await uiLogin(page, PORTAL_META.CUSTOMER.email, MOCK_SEED_PASSWORD);
    await expect(page.locator('.aq-list button', { hasText: 'Ao Realtime 1' })).toContainText('● Chưa rõ');
    await expect(page.locator('.aq-list button', { hasText: 'Ao Realtime 2' })).toContainText('● Online');
    await expect(page.locator('.aq-list button', { hasText: 'Ao Chưa Gắn' })).toContainText('Chưa gắn bo');

    // Pond 1 goes Online and receives pH 7.42 (wrong MAC frame ignored)
    gateway.emitDeviceStatus(pond1.id, pond1.deviceMac, 'ONLINE');
    gateway.emitTelemetry(pond1.id, 'FF:FF:FF:FF:FF:FF', 9.99);
    gateway.emitTelemetry(pond1.id, pond1.deviceMac!, 7.42);
    await expect(page.locator('.aq-list button', { hasText: 'Ao Realtime 1' })).toContainText('● Online');
    await expect(page.locator('.ph-number strong')).toHaveText('7.42');

    // Pond 1 drops Offline while Pond 2 remains Online
    gateway.emitDeviceStatus(pond1.id, pond1.deviceMac, 'OFFLINE');
    await expect(page.locator('.aq-list button', { hasText: 'Ao Realtime 1' })).toContainText('● Offline');
    await expect(page.locator('.aq-idle h2')).toHaveText('Bo đang Offline');
    await expect(page.locator('.aq-list button', { hasText: 'Ao Realtime 2' })).toContainText('● Online');

    // Pond 1 recovers Online, then WS drops & reconnects
    gateway.setAutoStatus(pond1.id, 'ONLINE');
    gateway.emitDeviceStatus(pond1.id, pond1.deviceMac, 'ONLINE');
    gateway.emitTelemetry(pond1.id, pond1.deviceMac!, 7.55);
    await expect(page.locator('.ph-number strong')).toHaveText('7.55');

    gateway.closePondSockets(pond1.id, 1006);
    await expect(page.locator('.aq-list button', { hasText: 'Ao Realtime 1' })).toContainText('● Online', { timeout: 10_000 });
    gateway.emitTelemetry(pond1.id, pond1.deviceMac!, 7.61);
    await expect(page.locator('.ph-number strong')).toHaveText('7.61');
  });

  test('TC-OOP30-10: Desktop (1280x800) & Mobile (390x844) layout, form save, switching & Chuyển nhanh', async ({ browser }) => {
    gateway.seedPond(PORTAL_META.CUSTOMER.email, 'Ao Desktop Mobile 1', 'RAS', 'A1:B2:C3:D4:E5:F6');
    gateway.seedPond(PORTAL_META.CUSTOMER.email, 'Ao Desktop Mobile 2', 'COMMERCIAL', 'B1:B2:C3:D4:E5:F6');

    for (const vp of [
      { label: 'desktop', width: 1280, height: 800 },
      { label: 'mobile', width: 390, height: 844 },
    ]) {
      const ctx = await browser.newContext({ viewport: { width: vp.width, height: vp.height } });
      const page = await ctx.newPage();
      await uiLogin(page, PORTAL_META.CUSTOMER.email, MOCK_SEED_PASSWORD);
      await expect(page.locator('.aq-heading h1')).toHaveText('Ao của tôi');

      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
      expect(overflow).toBe(false);

      if (vp.label === 'mobile') {
        const select = page.locator('label.aq-switch select');
        await expect(select).toBeVisible();
        const secondValue = await select.locator('option').nth(1).getAttribute('value');
        await select.selectOption(secondValue!);
        await expect(page.locator('.aq-details h2').first()).toHaveText('Ao Desktop Mobile 2');
      } else {
        await page.locator('.aq-list button', { hasText: 'Ao Desktop Mobile 2' }).click();
        await expect(page.locator('.aq-details h2').first()).toHaveText('Ao Desktop Mobile 2');
      }

      // Open edit form and verify Lưu button is reachable without horizontal overflow
      await page.locator('button:has-text("Sửa ao")').click();
      await expect(page.locator('form button.aq-primary')).toBeVisible();
      const formOverflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
      expect(formOverflow).toBe(false);

      await ctx.close();
    }
  });
});
