import { once } from 'node:events';
import { WebSocketServer, WebSocket, type RawData } from 'ws';
import type { IncomingMessage } from 'node:http';

export interface ConnectionEvent {
  index: number;
  url: string;
  origin: string | undefined;
  connectedAt: number;
  authMessages: string[];
  closedAt?: number;
  closeCode?: number;
}

export type ClosePolicy =
  | { mode: 'accept' }
  | { mode: 'closeOnOpen'; code: number; reason?: string }
  | { mode: 'closeAfterAuth'; code: number; reason?: string };

export class ControlledWsGateway {
  private server: WebSocketServer | null = null;
  private activeSockets = new Set<WebSocket>();
  public readonly connections: ConnectionEvent[] = [];
  private policy: ClosePolicy = { mode: 'accept' };
  private authWaiters: Array<(ev: { socket: WebSocket; raw: string; event: ConnectionEvent }) => void> = [];

  public get baseUrl(): string {
    if (!this.server) throw new Error('Server not started');
    const addr = this.server.address();
    if (!addr || typeof addr === 'string') throw new Error('Unexpected server address');
    return `http://127.0.0.1:${addr.port}`;
  }

  public setPolicy(policy: ClosePolicy): void {
    this.policy = policy;
  }

  public resetConnections(): void {
    this.connections.length = 0;
  }

  public async start(): Promise<string> {
    this.server = new WebSocketServer({ host: '127.0.0.1', port: 0, maxPayload: 64 * 1024 });
    await once(this.server, 'listening');

    this.server.on('connection', (socket: WebSocket, req: IncomingMessage) => {
      const connEvent: ConnectionEvent = {
        index: this.connections.length + 1,
        url: req.url ?? '',
        origin: req.headers.origin,
        connectedAt: Date.now(),
        authMessages: [],
      };
      this.connections.push(connEvent);
      this.activeSockets.add(socket);

      socket.on('close', (code) => {
        connEvent.closedAt = Date.now();
        connEvent.closeCode = code;
        this.activeSockets.delete(socket);
      });

      if (this.policy.mode === 'closeOnOpen') {
        socket.close(this.policy.code, this.policy.reason ?? 'Controlled close on open');
        return;
      }

      socket.on('message', (data: RawData) => {
        const text = data.toString();
        connEvent.authMessages.push(text);
        if (this.policy.mode === 'closeAfterAuth') {
          socket.close(this.policy.code, this.policy.reason ?? 'Controlled close after auth');
          return;
        }
        const waiters = this.authWaiters.splice(0, this.authWaiters.length);
        for (const resolve of waiters) {
          resolve({ socket, raw: text, event: connEvent });
        }
      });
    });

    return this.baseUrl;
  }

  public waitForNextAuth(timeoutMs = 10_000): Promise<{ socket: WebSocket; raw: string; event: ConnectionEvent }> {
    const existing = this.connections.find((c) => c.authMessages.length > 0 && !c.closedAt);
    if (existing && this.activeSockets.size > 0) {
      const sock = [...this.activeSockets][this.activeSockets.size - 1];
      return Promise.resolve({ socket: sock, raw: existing.authMessages[0], event: existing });
    }
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        reject(new Error(`Timed out after ${timeoutMs}ms waiting for WS auth message`));
      }, timeoutMs);
      this.authWaiters.push((payload) => {
        clearTimeout(timer);
        resolve(payload);
      });
    });
  }

  public broadcast(frame: Record<string, unknown> | string): void {
    const payload = typeof frame === 'string' ? frame : JSON.stringify(frame);
    for (const sock of this.activeSockets) {
      if (sock.readyState === WebSocket.OPEN) {
        sock.send(payload);
      }
    }
  }

  public closeAll(code = 1000, reason = 'Reset'): void {
    for (const sock of this.activeSockets) {
      try {
        sock.close(code, reason);
      } catch {
        sock.terminate();
      }
    }
  }

  public async observeNoNewConnections(expectedCount: number, windowMs: number): Promise<void> {
    if (this.connections.length !== expectedCount) {
      throw new Error(
        `Expected ${expectedCount} WebSocket connection(s), observed ${this.connections.length}`,
      );
    }
    if (!this.server) return;
    const srv = this.server;
    await new Promise<void>((resolve, reject) => {
      const onConn = () => {
        clearTimeout(timer);
        srv.off('connection', onConn);
        reject(
          new Error(
            `Unexpected reconnect attempt detected (total connections: ${this.connections.length}, expected: ${expectedCount})`,
          ),
        );
      };
      const timer = setTimeout(() => {
        srv.off('connection', onConn);
        resolve();
      }, windowMs);
      srv.on('connection', onConn);
    });
  }

  public async stop(): Promise<void> {
    this.closeAll(1000, 'Shutdown');
    if (this.server) {
      const srv = this.server;
      this.server = null;
      await new Promise<void>((resolve) => srv.close(() => resolve()));
    }
  }
}
