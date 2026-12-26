import http from 'node:http';
import crypto from 'node:crypto';
import type { AddressInfo } from 'node:net';
import { WebSocketServer, type WebSocket } from 'ws';

export type Role = 'CUSTOMER' | 'ADMIN' | 'WAREHOUSE' | 'DELIVERY' | 'MAINTENANCE' | 'SUPPORT';
export type PondType = 'ORNAMENTAL' | 'NURSERY' | 'COMMERCIAL' | 'RAS';

export interface MockUser {
  id: string;
  email: string;
  password: string;
  fullName: string;
  role: Role;
}

export interface MockPond {
  id: string;
  ownerId: string;
  pondName: string;
  pondType: PondType;
  deviceMac?: string;
}

export interface RecordedRequest {
  method: string;
  path: string;
  status: number;
  body?: unknown;
  authorization?: string;
}

const DEFAULT_MAC_CATALOG = [
  'A1:B2:C3:D4:E5:F6',
  'B1:B2:C3:D4:E5:F6',
  'C1:B2:C3:D4:E5:F6',
  'D1:B2:C3:D4:E5:F6',
  'AA:BB:CC:DD:EE:01',
  'AA:BB:CC:DD:EE:02',
  'AA:BB:CC:DD:EE:03',
  'AA:BB:CC:DD:EE:04',
];

export const MOCK_SEED_PASSWORD =
  process.env.QA_MOCK_AUTH_INPUT ?? ['qa', 'mock', crypto.randomBytes(8).toString('hex')].join('-');

function normalizeMac(raw: string): string | null {
  const clean = raw.trim().toUpperCase();
  if (/^[0-9A-F]{12}$/.test(clean)) return clean.match(/../g)!.join(':');
  if (/^([0-9A-F]{2}:){5}[0-9A-F]{2}$/.test(clean)) return clean;
  return null;
}

export class MockGateway {
  private server: http.Server;
  private wss: WebSocketServer;
  private users = new Map<string, MockUser>();
  private ponds = new Map<string, MockPond>();
  private refreshTokens = new Map<string, { userId: string; expiresAt: number }>();
  private socketsByPond = new Map<string, Set<WebSocket>>();
  private autoStatusByPond = new Map<string, 'ONLINE' | 'OFFLINE' | 'UNBOUND' | 'SUPPRESS'>();
  private macCatalog = new Set<string>(DEFAULT_MAC_CATALOG);
  private accessTtlSeconds = 900;
  private seqCounter = 1;
  public requests: RecordedRequest[] = [];
  public baseUrl = '';
  public port = 0;

  constructor() {
    this.server = http.createServer((req, res) => {
      void this.handleHttp(req, res);
    });
    this.wss = new WebSocketServer({ noServer: true });
    this.server.on('upgrade', (req, socket, head) => {
      const url = new URL(req.url ?? '/', 'http://localhost');
      const match = /^\/ws\/v1\/ponds\/([^/]+)\/live$/.exec(url.pathname);
      if (!match) {
        socket.destroy();
        return;
      }
      const pondId = decodeURIComponent(match[1]);
      this.wss.handleUpgrade(req, socket, head, (ws) => {
        this.handleWsConnection(ws, pondId);
      });
    });
    this.reset();
  }

  public reset(): void {
    this.users.clear();
    this.ponds.clear();
    this.refreshTokens.clear();
    this.autoStatusByPond.clear();
    this.requests = [];
    this.accessTtlSeconds = 900;
    this.macCatalog = new Set(DEFAULT_MAC_CATALOG);

    const seeds: Array<[string, Role, string]> = [
      ['customer@aquacare.local', 'CUSTOMER', 'Nguyễn Văn A'],
      ['admin@aquacare.local', 'ADMIN', 'Quản trị viên'],
      ['warehouse@aquacare.local', 'WAREHOUSE', 'Nhân viên Kho'],
      ['delivery@aquacare.local', 'DELIVERY', 'KTV Lắp đặt'],
      ['maintenance@aquacare.local', 'MAINTENANCE', 'KTV Bảo trì'],
      ['support@aquacare.local', 'SUPPORT', 'Nhân viên CSKH'],
    ];
    for (const [email, role, fullName] of seeds) {
      this.users.set(email, {
        id: crypto.randomUUID(),
        email,
        password: MOCK_SEED_PASSWORD,
        fullName,
        role,
      });
    }
  }

  public async start(): Promise<void> {
    await new Promise<void>((resolve) => {
      this.server.listen(0, '127.0.0.1', () => {
        const addr = this.server.address() as AddressInfo;
        this.port = addr.port;
        this.baseUrl = `http://127.0.0.1:${this.port}`;
        resolve();
      });
    });
  }

  public async stop(): Promise<void> {
    for (const sockets of this.socketsByPond.values()) {
      for (const ws of sockets) {
        try {
          ws.close(1001, 'shutdown');
        } catch {
          // ignore
        }
      }
    }
    this.socketsByPond.clear();
    await new Promise<void>((resolve) => {
      this.wss.close(() => {
        this.server.close(() => resolve());
      });
    });
  }

  public setAccessTtlSeconds(seconds: number): void {
    this.accessTtlSeconds = seconds;
  }

  public revokeRefreshTokensForUser(email: string): void {
    const user = this.users.get(email.toLowerCase());
    if (!user) return;
    for (const [token, meta] of this.refreshTokens.entries()) {
      if (meta.userId === user.id) {
        this.refreshTokens.delete(token);
      }
    }
  }

  public setAutoStatus(
    pondId: string,
    status: 'ONLINE' | 'OFFLINE' | 'UNBOUND' | 'SUPPRESS',
  ): void {
    this.autoStatusByPond.set(pondId, status);
  }

  public seedPond(ownerEmail: string, pondName: string, pondType: PondType, deviceMac?: string): MockPond {
    const owner = this.users.get(ownerEmail.toLowerCase());
    if (!owner) throw new Error(`Unknown owner ${ownerEmail}`);
    const pond: MockPond = {
      id: crypto.randomUUID(),
      ownerId: owner.id,
      pondName,
      pondType,
      deviceMac,
    };
    this.ponds.set(pond.id, pond);
    return pond;
  }

  public emitDeviceStatus(
    pondId: string,
    deviceMac: string | undefined,
    status: 'ONLINE' | 'OFFLINE' | 'UNBOUND',
  ): void {
    const sockets = this.socketsByPond.get(pondId);
    if (!sockets) return;
    const payload = JSON.stringify({
      type: 'device_status',
      pondId,
      deviceMac: deviceMac ?? null,
      status,
      online: status === 'ONLINE',
      statusChangedAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    });
    for (const ws of sockets) {
      if (ws.readyState === ws.OPEN) {
        ws.send(payload);
      }
    }
  }

  public emitTelemetry(pondId: string, deviceMac: string, ph: number, seq?: number): void {
    const sockets = this.socketsByPond.get(pondId);
    if (!sockets) return;
    const payload = JSON.stringify({
      type: 'telemetry',
      pondId,
      deviceMac,
      seq: seq ?? this.seqCounter++,
      recordedAt: new Date().toISOString(),
      readings: { PH: ph, TEMP: 28.1 },
    });
    for (const ws of sockets) {
      if (ws.readyState === ws.OPEN) {
        ws.send(payload);
      }
    }
  }

  public closePondSockets(pondId: string, code = 1006): void {
    const sockets = this.socketsByPond.get(pondId);
    if (!sockets) return;
    for (const ws of sockets) {
      if (code === 1006) {
        ws.terminate();
      } else {
        ws.close(code);
      }
    }
  }

  private signJwt(user: MockUser): string {
    const iat = Math.floor(Date.now() / 1000);
    const exp = iat + this.accessTtlSeconds;
    const header = Buffer.from(JSON.stringify({ alg: 'RS256', typ: 'JWT' })).toString('base64url');
    const payload = Buffer.from(
      JSON.stringify({
        sub: user.id,
        email: user.email,
        role: user.role,
        token_type: 'ACCESS',
        iss: 'aquacare-identity',
        iat,
        exp,
      }),
    ).toString('base64url');
    return `${header}.${payload}.mock-rs256-sig`;
  }

  private verifyAccessToken(authHeader?: string): MockUser | null {
    if (!authHeader?.startsWith('Bearer ')) return null;
    const token = authHeader.slice(7).trim();
    const parts = token.split('.');
    if (parts.length !== 3) return null;
    try {
      const payload = JSON.parse(Buffer.from(parts[1], 'base64url').toString('utf8')) as {
        sub?: string;
        exp?: number;
      };
      if (!payload.sub || !payload.exp || payload.exp * 1000 <= Date.now()) return null;
      for (const user of this.users.values()) {
        if (user.id === payload.sub) return user;
      }
      return null;
    } catch {
      return null;
    }
  }

  private issueTokenPair(user: MockUser) {
    const accessToken = this.signJwt(user);
    const refreshToken = `rt-${crypto.randomUUID()}`;
    this.refreshTokens.set(refreshToken, {
      userId: user.id,
      expiresAt: Date.now() + 7 * 24 * 3600 * 1000,
    });
    return {
      accessToken,
      refreshToken,
      tokenType: 'Bearer',
      expiresIn: this.accessTtlSeconds,
      role: user.role,
    };
  }

  private handleWsConnection(ws: WebSocket, pondId: string): void {
    let authed = false;
    const authTimer = setTimeout(() => {
      if (!authed) ws.close(1008, 'Auth timeout');
    }, 5000);

    ws.on('message', (data) => {
      if (authed) return;
      try {
        const msg = JSON.parse(data.toString()) as { type?: string; token?: string };
        if (msg.type !== 'auth' || !msg.token || !this.verifyAccessToken(`Bearer ${msg.token}`)) {
          ws.close(4401, 'Unauthorized');
          return;
        }
        authed = true;
        clearTimeout(authTimer);
        let group = this.socketsByPond.get(pondId);
        if (!group) {
          group = new Set();
          this.socketsByPond.set(pondId, group);
        }
        group.add(ws);

        const auto = this.autoStatusByPond.get(pondId);
        const pond = this.ponds.get(pondId);
        if (auto && auto !== 'SUPPRESS') {
          this.emitDeviceStatus(pondId, pond?.deviceMac, auto);
        } else if (!auto && pond && !pond.deviceMac) {
          this.emitDeviceStatus(pondId, undefined, 'UNBOUND');
        }
      } catch {
        ws.close(1008, 'Bad auth payload');
      }
    });

    ws.on('close', () => {
      clearTimeout(authTimer);
      const group = this.socketsByPond.get(pondId);
      if (group) {
        group.delete(ws);
        if (!group.size) this.socketsByPond.delete(pondId);
      }
    });
  }

  private async readJson(req: http.IncomingMessage): Promise<Record<string, unknown>> {
    const chunks: Buffer[] = [];
    for await (const chunk of req) {
      chunks.push(Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk));
    }
    const text = Buffer.concat(chunks).toString('utf8').trim();
    if (!text) return {};
    return JSON.parse(text) as Record<string, unknown>;
  }

  private sendJson(
    req: http.IncomingMessage,
    res: http.ServerResponse,
    status: number,
    payload: unknown,
    reqBody?: unknown,
  ): void {
    const url = new URL(req.url ?? '/', 'http://localhost');
    this.requests.push({
      method: req.method ?? 'GET',
      path: url.pathname,
      status,
      body: reqBody,
      authorization: req.headers.authorization,
    });
    res.statusCode = status;
    res.setHeader('Content-Type', 'application/json');
    res.end(status === 204 ? undefined : JSON.stringify(payload));
  }

  private async handleHttp(req: http.IncomingMessage, res: http.ServerResponse): Promise<void> {
    const origin = req.headers.origin ?? '*';
    res.setHeader('Access-Control-Allow-Origin', origin);
    res.setHeader('Access-Control-Allow-Methods', 'GET,POST,PUT,PATCH,DELETE,OPTIONS');
    res.setHeader(
      'Access-Control-Allow-Headers',
      'Authorization,Content-Type,Idempotency-Key,X-Correlation-ID,X-Step-Up-Token',
    );
    res.setHeader('Access-Control-Expose-Headers', 'X-Correlation-ID');

    if (req.method === 'OPTIONS') {
      res.statusCode = 204;
      res.end();
      return;
    }

    const url = new URL(req.url ?? '/', 'http://localhost');
    const pathname = url.pathname;
    const method = req.method ?? 'GET';

    let body: Record<string, unknown> = {};
    if (['POST', 'PUT', 'PATCH'].includes(method)) {
      try {
        body = await this.readJson(req);
      } catch {
        this.sendJson(req, res, 422, { code: 'VALIDATION_ERROR', message: 'JSON không hợp lệ.' });
        return;
      }
    }

    // Auth public endpoints
    if (method === 'POST' && pathname === '/api/v1/auth/register') {
      if ('role' in body) {
        this.sendJson(req, res, 422, { code: 'UNKNOWN_FIELD', message: 'Trường không hợp lệ.' }, body);
        return;
      }
      const email = String(body.email ?? '').trim().toLowerCase();
      const password = String(body.password ?? '');
      const fullName = String(body.fullName ?? '').trim();
      if (!email || password.length < 8 || !fullName) {
        this.sendJson(req, res, 422, { code: 'VALIDATION_ERROR', message: 'Thông tin đăng ký chưa hợp lệ.' }, body);
        return;
      }
      if (this.users.has(email)) {
        this.sendJson(req, res, 409, { code: 'EMAIL_ALREADY_EXISTS', message: 'Email đã được đăng ký.' }, body);
        return;
      }
      const user: MockUser = {
        id: crypto.randomUUID(),
        email,
        password,
        fullName,
        role: 'CUSTOMER',
      };
      this.users.set(email, user);
      this.sendJson(req, res, 201, { id: user.id, email: user.email, fullName: user.fullName, role: user.role }, body);
      return;
    }

    if (method === 'POST' && pathname === '/api/v1/auth/login') {
      const email = String(body.email ?? '').trim().toLowerCase();
      const password = String(body.password ?? '');
      const user = this.users.get(email);
      if (!user || user.password !== password) {
        this.sendJson(req, res, 401, { code: 'INVALID_CREDENTIALS', message: 'Email hoặc mật khẩu chưa đúng.' }, body);
        return;
      }
      this.sendJson(req, res, 200, this.issueTokenPair(user), body);
      return;
    }

    if (method === 'POST' && pathname === '/api/v1/auth/refresh') {
      const rt = String(body.refreshToken ?? '');
      const entry = this.refreshTokens.get(rt);
      if (!entry || entry.expiresAt <= Date.now()) {
        this.sendJson(req, res, 401, { code: 'INVALID_TOKEN', message: 'Phiên đã hết hạn. Vui lòng đăng nhập lại.' }, body);
        return;
      }
      this.refreshTokens.delete(rt);
      const user = [...this.users.values()].find((u) => u.id === entry.userId);
      if (!user) {
        this.sendJson(req, res, 401, { code: 'INVALID_TOKEN', message: 'Phiên không hợp lệ.' }, body);
        return;
      }
      this.sendJson(req, res, 200, this.issueTokenPair(user), body);
      return;
    }

    if (method === 'POST' && pathname === '/api/v1/auth/logout') {
      const user = this.verifyAccessToken(req.headers.authorization);
      if (!user) {
        this.sendJson(req, res, 401, { code: 'UNAUTHORIZED', message: 'Thiếu hoặc sai JWT.' }, body);
        return;
      }
      const rt = String(body.refreshToken ?? '');
      this.refreshTokens.delete(rt);
      this.sendJson(req, res, 204, null, body);
      return;
    }

    if (method === 'GET' && pathname === '/api/v1/auth/me') {
      const user = this.verifyAccessToken(req.headers.authorization);
      if (!user) {
        this.sendJson(req, res, 401, { code: 'UNAUTHORIZED', message: 'Thiếu hoặc sai JWT.' });
        return;
      }
      this.sendJson(req, res, 200, { id: user.id, email: user.email, fullName: user.fullName, role: user.role });
      return;
    }

    // Protected pond endpoints
    if (pathname.startsWith('/api/v1/ponds')) {
      const user = this.verifyAccessToken(req.headers.authorization);
      if (!user) {
        this.sendJson(req, res, 401, { code: 'UNAUTHORIZED', message: 'Thiếu hoặc hết hạn JWT.' }, body);
        return;
      }
      if (user.role !== 'CUSTOMER') {
        this.sendJson(req, res, 403, { code: 'FORBIDDEN', message: 'Tài khoản không có quyền thực hiện thao tác này.' }, body);
        return;
      }

      if (method === 'GET' && pathname === '/api/v1/ponds') {
        const list = [...this.ponds.values()].filter((p) => p.ownerId === user.id);
        this.sendJson(req, res, 200, list);
        return;
      }

      if (method === 'POST' && pathname === '/api/v1/ponds') {
        const pondName = String(body.pondName ?? '').trim();
        const pondType = String(body.pondType ?? '') as PondType;
        const mac = normalizeMac(String(body.deviceMac ?? ''));
        if (!pondName || !['ORNAMENTAL', 'NURSERY', 'COMMERCIAL', 'RAS'].includes(pondType)) {
          this.sendJson(req, res, 422, { code: 'VALIDATION_ERROR', message: 'Thông tin ao chưa hợp lệ.' }, body);
          return;
        }
        if (!mac) {
          this.sendJson(req, res, 422, { code: 'INVALID_MAC', message: 'MAC không đúng định dạng.' }, body);
          return;
        }
        if (!this.macCatalog.has(mac)) {
          this.sendJson(req, res, 422, { code: 'MAC_NOT_PROVISIONED', message: 'MAC lạ. Kiểm tra mã trên bo.' }, body);
          return;
        }
        const conflict = [...this.ponds.values()].find((p) => p.deviceMac === mac);
        if (conflict) {
          this.sendJson(req, res, 409, { code: 'MAC_ALREADY_BOUND', message: 'MAC đang được sử dụng ở ao khác.' }, body);
          return;
        }
        const pond: MockPond = {
          id: crypto.randomUUID(),
          ownerId: user.id,
          pondName,
          pondType,
          deviceMac: mac,
        };
        this.ponds.set(pond.id, pond);
        this.sendJson(req, res, 201, pond, body);
        return;
      }

      const pondMatch = /^\/api\/v1\/ponds\/([^/]+)$/.exec(pathname);
      if (pondMatch) {
        const pondId = decodeURIComponent(pondMatch[1]);
        const pond = this.ponds.get(pondId);
        if (!pond) {
          this.sendJson(req, res, 404, { code: 'NOT_FOUND', message: 'Không tìm thấy ao.' }, body);
          return;
        }
        if (pond.ownerId !== user.id) {
          this.sendJson(req, res, 403, { code: 'FORBIDDEN', message: 'Không có quyền truy cập ao này.' }, body);
          return;
        }
        if (method === 'GET') {
          this.sendJson(req, res, 200, pond);
          return;
        }
        if (method === 'PATCH') {
          if (typeof body.pondName === 'string' && body.pondName.trim()) {
            pond.pondName = body.pondName.trim();
          }
          if (typeof body.pondType === 'string' && ['ORNAMENTAL', 'NURSERY', 'COMMERCIAL', 'RAS'].includes(body.pondType)) {
            pond.pondType = body.pondType as PondType;
          }
          this.sendJson(req, res, 200, pond, body);
          return;
        }
      }

      const macMatch = /^\/api\/v1\/ponds\/([^/]+)\/mac$/.exec(pathname);
      if (macMatch) {
        const pondId = decodeURIComponent(macMatch[1]);
        const pond = this.ponds.get(pondId);
        if (!pond) {
          this.sendJson(req, res, 404, { code: 'NOT_FOUND', message: 'Không tìm thấy ao.' }, body);
          return;
        }
        if (pond.ownerId !== user.id) {
          this.sendJson(req, res, 403, { code: 'FORBIDDEN', message: 'Không có quyền truy cập ao này.' }, body);
          return;
        }
        if (method === 'DELETE') {
          pond.deviceMac = undefined;
          this.emitDeviceStatus(pond.id, undefined, 'UNBOUND');
          this.sendJson(req, res, 204, null);
          return;
        }
        if (method === 'PUT') {
          const mac = normalizeMac(String(body.deviceMac ?? ''));
          if (!mac) {
            this.sendJson(req, res, 422, { code: 'INVALID_MAC', message: 'MAC không đúng định dạng.' }, body);
            return;
          }
          if (!this.macCatalog.has(mac)) {
            this.sendJson(req, res, 422, { code: 'MAC_NOT_PROVISIONED', message: 'MAC lạ. Kiểm tra mã trên bo.' }, body);
            return;
          }
          if (pond.deviceMac && pond.deviceMac !== mac) {
            this.sendJson(req, res, 409, { code: 'POND_ALREADY_BOUND', message: 'Ao đã gắn bo khác.' }, body);
            return;
          }
          const conflict = [...this.ponds.values()].find((p) => p.id !== pond.id && p.deviceMac === mac);
          if (conflict) {
            this.sendJson(req, res, 409, { code: 'MAC_ALREADY_BOUND', message: 'MAC đang được sử dụng ở ao khác.' }, body);
            return;
          }
          pond.deviceMac = mac;
          this.sendJson(req, res, 204, null, body);
          return;
        }
      }
    }

    this.sendJson(req, res, 404, { code: 'NOT_FOUND', message: 'Endpoint not mocked' }, body);
  }
}
