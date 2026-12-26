import { spawn, type ChildProcess } from 'node:child_process';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { resolveWebDir } from './webSource';

export async function getFreePort(): Promise<number> {
  return await new Promise((resolve, reject) => {
    const server = net.createServer();
    server.unref();
    server.on('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const addr = server.address() as net.AddressInfo;
      const port = addr.port;
      server.close((err) => (err ? reject(err) : resolve(port)));
    });
  });
}

async function waitForHttpReady(url: string, timeoutMs = 30_000): Promise<void> {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const res = await fetch(url);
      if (res.ok || res.status === 404) return;
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 250));
  }
  throw new Error(`Timed out waiting for Vite server at ${url}`);
}

export interface ViteServerHandle {
  url: string;
  stop: () => Promise<void>;
}

export async function startViteDev(kongBaseUrl: string): Promise<ViteServerHandle> {
  const webDir = resolveWebDir();
  const port = await getFreePort();
  const viteBin = path.join(webDir, 'node_modules', 'vite', 'bin', 'vite.js');
  const reactPluginUrl = pathToFileURL(
    path.join(webDir, 'node_modules', '@vitejs', 'plugin-react', 'dist', 'index.mjs'),
  ).href;

  // Use an isolated envDir + custom Vite config in OS tmpdir so web/.env.local (if present) cannot override VITE_KONG_BASE_URL.
  const tmpDir = mkdtempSync(path.join(os.tmpdir(), 'oop49-vite-'));
  const configPath = path.join(tmpDir, 'vite.qa.config.mjs');
  writeFileSync(
    configPath,
    [
      `import react from ${JSON.stringify(reactPluginUrl)};`,
      `export default {`,
      `  root: ${JSON.stringify(webDir)},`,
      `  envDir: ${JSON.stringify(tmpDir)},`,
      `  plugins: [react()],`,
      `  define: { 'import.meta.env.VITE_KONG_BASE_URL': ${JSON.stringify(JSON.stringify(kongBaseUrl))} },`,
      `};`,
    ].join('\n'),
    'utf8',
  );

  const child: ChildProcess = spawn(
    process.execPath,
    [viteBin, '--config', configPath, '--host', '127.0.0.1', '--port', String(port), '--strictPort'],
    {
      cwd: webDir,
      env: {
        ...process.env,
        VITE_KONG_BASE_URL: kongBaseUrl,
      },
      stdio: ['ignore', 'pipe', 'pipe'],
    },
  );

  let logs = '';
  child.stdout?.on('data', (d) => {
    logs += d.toString();
  });
  child.stderr?.on('data', (d) => {
    logs += d.toString();
  });

  const url = `http://127.0.0.1:${port}`;
  try {
    await waitForHttpReady(url, 30_000);
  } catch (err) {
    child.kill();
    rmSync(tmpDir, { recursive: true, force: true });
    throw new Error(`${(err as Error).message}\nVite logs:\n${logs}`);
  }

  return {
    url,
    stop: async () => {
      try {
        if (child.exitCode === null) {
          child.kill('SIGTERM');
          await new Promise<void>((resolve) => {
            const timer = setTimeout(() => {
              try {
                child.kill('SIGKILL');
              } catch {
                // ignore
              }
              resolve();
            }, 3000);
            child.once('exit', () => {
              clearTimeout(timer);
              resolve();
            });
          });
        }
      } finally {
        rmSync(tmpDir, { recursive: true, force: true });
      }
    },
  };
}
