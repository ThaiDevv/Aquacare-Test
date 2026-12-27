import { existsSync } from 'node:fs';
import path from 'node:path';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { resolveWebDir } from '../../src/utils/webSource';

function makeJwt(payload: Record<string, unknown>): string {
  const header = Buffer.from(JSON.stringify({ alg: 'RS256', typ: 'JWT' })).toString('base64url');
  const body = Buffer.from(JSON.stringify(payload)).toString('base64url');
  return `${header}.${body}.signature`;
}

describe('OOP-49 portable source resolution', () => {
  it('resolves oosd web/ directory containing package.json', () => {
    const webDir = resolveWebDir();
    expect(existsSync(path.join(webDir, 'package.json'))).toBe(true);
    expect(existsSync(path.join(webDir, 'src/features/access/model.ts'))).toBe(true);
  });
});

describe('access/model.ts', () => {
  it('maps all 6 roles to expected portal paths via homes and knownRole', async () => {
    const { homes, knownRole } = await import('@oosd-web/features/access/model');
    expect(homes).toEqual({
      CUSTOMER: '/farmer',
      ADMIN: '/admin',
      WAREHOUSE: '/warehouse',
      DELIVERY: '/installation',
      MAINTENANCE: '/maintenance',
      SUPPORT: '/support',
    });

    for (const role of Object.keys(homes)) {
      expect(knownRole(role)).toBe(true);
    }
    for (const bad of ['USER', 'OPERATOR', '', null, undefined, 42, {}]) {
      expect(knownRole(bad)).toBe(false);
    }
  });

  it('enforces role portal routing rules in permitted()', async () => {
    const { homes, permitted } = await import('@oosd-web/features/access/model');
    type Role = keyof typeof homes;
    const roles = Object.keys(homes) as Role[];

    for (const role of roles) {
      expect(permitted(role, homes[role])).toBe(true);
      for (const other of roles) {
        if (other !== role) {
          expect(permitted(role, homes[other])).toBe(false);
        }
      }
    }

    expect(permitted('CUSTOMER', '/farmer/ponds')).toBe(true);
    expect(permitted('CUSTOMER', '/farmer/ponds/pond-123')).toBe(true);
    expect(permitted('CUSTOMER', '/farmer/ponds/pond-123/extra')).toBe(false);
    expect(permitted('ADMIN', '/farmer/ponds')).toBe(false);
    expect(permitted('SUPPORT', '/farmer/ponds/pond-123')).toBe(false);
    expect(permitted('CUSTOMER', '/unknown')).toBe(false);
  });

  it('normalizes valid MACs and rejects malformed MACs in macOf()', async () => {
    const { macOf } = await import('@oosd-web/features/access/model');
    expect(macOf('a1b2c3d4e5f6')).toBe('A1:B2:C3:D4:E5:F6');
    expect(macOf('  a1:b2:c3:d4:e5:f6  ')).toBe('A1:B2:C3:D4:E5:F6');
    expect(macOf('AA:BB:CC:DD:EE:01')).toBe('AA:BB:CC:DD:EE:01');

    for (const bad of ['', 'BADMAC', 'A1B2C3', 'ZZ:11:22:33:44:55', 'A1-B2-C3-D4-E5-F6', 'A1:B2:C3:D4:E5:F6:00']) {
      expect(() => macOf(bad)).toThrow(/MAC cần 12 ký tự/);
    }
  });

  it('computes proactive renewalDelay() with server iat/exp and clamping', async () => {
    const { renewalDelay } = await import('@oosd-web/features/access/model');
    const fallback = 14 * 60_000;

    // 900s access token -> 900s - 30s = 870s
    const standard = makeJwt({ iat: 1_000, exp: 1_900 });
    expect(renewalDelay(standard)).toBe(870_000);

    // 24s short-TTL token -> 24s - 6s (ttl/4) = 18s
    const shortTtl = makeJwt({ iat: 1_000, exp: 1_024 });
    expect(renewalDelay(shortTtl)).toBe(18_000);

    // Very short 12s token -> 12s - 3s = 9s -> clamped to 10s min
    const tinyTtl = makeJwt({ iat: 1_000, exp: 1_012 });
    expect(renewalDelay(tinyTtl)).toBe(10_000);

    // Missing iat falls back to exp * 1000 - now
    const noIat = makeJwt({ exp: 200 });
    expect(renewalDelay(noIat, 100_000)).toBe(75_000); // ttl = 100s -> 100s - 25s

    // Malformed or expired/non-finite -> fallback 14 minutes
    expect(renewalDelay('not-a-jwt')).toBe(fallback);
    expect(renewalDelay(makeJwt({ iat: 1_000, exp: 900 }))).toBe(fallback);
    expect(renewalDelay(makeJwt({ iat: 1_000 }))).toBe(fallback);
  });
});

describe('config/env.ts and api/gateway.ts', () => {
  beforeEach(() => {
    vi.resetModules();
  });

  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it('validates VITE_KONG_BASE_URL and builds REST & WebSocket URLs', async () => {
    vi.stubEnv('VITE_KONG_BASE_URL', 'http://localhost:8000');
    const { env } = await import('@oosd-web/config/env');
    const gateway = await import('@oosd-web/api/gateway');

    expect(env.kongBaseUrl).toBe('http://localhost:8000');
    expect(gateway.REST_API_BASE_URL).toBe('http://localhost:8000/api/v1');
    expect(gateway.buildRestUrl('/ponds')).toBe('http://localhost:8000/api/v1/ponds');
    expect(gateway.buildRestUrl('/api/v1/auth/login')).toBe('http://localhost:8000/api/v1/auth/login');
    expect(gateway.buildWebSocketUrl('/ws/v1/ponds/p-1/live')).toBe('ws://localhost:8000/ws/v1/ponds/p-1/live');

    expect(() => gateway.buildRestUrl('ponds')).toThrow(/Đường dẫn API không hợp lệ/);
    expect(() => gateway.buildRestUrl('//evil.example/ponds')).toThrow(/Đường dẫn API không hợp lệ/);
  });

  it('maps https Kong base URL to wss WebSocket URL', async () => {
    vi.stubEnv('VITE_KONG_BASE_URL', 'https://gateway.aquacare.test:8443/');
    const gateway = await import('@oosd-web/api/gateway');
    expect(gateway.buildWebSocketUrl('/ws/v1/ponds/abc/live')).toBe(
      'wss://gateway.aquacare.test:8443/ws/v1/ponds/abc/live',
    );
  });

  it('rejects missing, non-HTTP, or path-containing VITE_KONG_BASE_URL', async () => {
    vi.stubEnv('VITE_KONG_BASE_URL', '');
    await expect(import('@oosd-web/config/env')).rejects.toThrow(/Thiếu biến môi trường VITE_KONG_BASE_URL/);

    vi.resetModules();
    vi.stubEnv('VITE_KONG_BASE_URL', 'ftp://localhost:8000');
    await expect(import('@oosd-web/config/env')).rejects.toThrow(/HTTP hoặc HTTPS/);

    vi.resetModules();
    vi.stubEnv('VITE_KONG_BASE_URL', 'http://localhost:8000/api/v1');
    await expect(import('@oosd-web/config/env')).rejects.toThrow(/địa chỉ gốc/);
  });
});

describe('pond/telemetry.ts and pond/usePondPh.ts', () => {
  beforeEach(() => {
    vi.resetModules();
    vi.stubEnv('VITE_KONG_BASE_URL', 'http://localhost:8000');
  });

  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it('parses valid live pH telemetry and isolates pondId/deviceMac/faults', async () => {
    const { readPh } = await import('@oosd-web/features/pond/telemetry');
    const pondId = '11111111-1111-4111-8111-111111111111';
    const mac = 'A1:B2:C3:D4:E5:F6';

    const valid = JSON.stringify({
      type: 'telemetry',
      pondId,
      deviceMac: 'A1B2C3D4E5F6',
      seq: 12,
      recordedAt: '2026-12-25T09:00:00Z',
      readings: { PH: 7.42, TEMP: 28.1 },
    });
    expect(readPh(valid, pondId, mac)).toEqual({
      recordedAt: '2026-12-25T09:00:00Z',
      ph: 7.42,
      faultCode: null,
    });

    // Wrong pond or wrong MAC ignored
    expect(readPh(valid, '22222222-2222-4222-8222-222222222222', mac)).toBeNull();
    expect(readPh(valid, pondId, 'B1:B2:C3:D4:E5:F6')).toBeNull();

    // Offline-synced historical frame ignored on live card
    const offlineSynced = JSON.stringify({
      type: 'telemetry',
      pondId,
      deviceMac: mac,
      seq: 13,
      isOfflineSynced: true,
      recordedAt: '2026-12-25T09:00:05Z',
      readings: { PH: 7.1 },
    });
    expect(readPh(offlineSynced, pondId, mac)).toBeNull();

    // Fault overrides numeric pH
    const faulted = JSON.stringify({
      type: 'telemetry',
      pondId,
      deviceMac: mac,
      seq: 14,
      recordedAt: '2026-12-25T09:00:10Z',
      readings: { PH: 7.5 },
      faults: { PH: 'PROBE_DISCONNECTED' },
    });
    expect(readPh(faulted, pondId, mac)).toEqual({
      recordedAt: '2026-12-25T09:00:10Z',
      ph: null,
      faultCode: 'PROBE_DISCONNECTED',
    });

    // Out of bounds pH returns null value with null faultCode
    const outOfRange = JSON.stringify({
      type: 'telemetry',
      pondId,
      deviceMac: mac,
      seq: 15,
      recordedAt: '2026-12-25T09:00:15Z',
      readings: { PH: 14.5 },
    });
    expect(readPh(outOfRange, pondId, mac)).toEqual({
      recordedAt: '2026-12-25T09:00:15Z',
      ph: null,
      faultCode: null,
    });
  });

  it('parses device_status frames in readStatus() after stubbing VITE_KONG_BASE_URL', async () => {
    const { readStatus } = await import('@oosd-web/features/pond/usePondPh');
    const pondId = '11111111-1111-4111-8111-111111111111';
    const mac = 'A1:B2:C3:D4:E5:F6';

    expect(
      readStatus(
        JSON.stringify({ type: 'device_status', pondId, deviceMac: 'A1B2C3D4E5F6', status: 'ONLINE', online: true }),
        pondId,
        mac,
      ),
    ).toBe('ONLINE');

    expect(
      readStatus(
        JSON.stringify({ type: 'device_status', pondId, deviceMac: mac, status: 'OFFLINE', online: false }),
        pondId,
        mac,
      ),
    ).toBe('OFFLINE');

    expect(
      readStatus(JSON.stringify({ type: 'device_status', pondId, status: 'UNBOUND' }), pondId, mac),
    ).toBe('UNBOUND');

    // Mismatched pondId or MAC or inconsistent online flag ignored
    expect(
      readStatus(
        JSON.stringify({ type: 'device_status', pondId: 'other', deviceMac: mac, status: 'ONLINE', online: true }),
        pondId,
        mac,
      ),
    ).toBeUndefined();
    expect(
      readStatus(
        JSON.stringify({ type: 'device_status', pondId, deviceMac: 'B1:B2:C3:D4:E5:F6', status: 'ONLINE', online: true }),
        pondId,
        mac,
      ),
    ).toBeUndefined();
    expect(
      readStatus(
        JSON.stringify({ type: 'device_status', pondId, deviceMac: mac, status: 'ONLINE', online: false }),
        pondId,
        mac,
      ),
    ).toBeUndefined();
  });
});
