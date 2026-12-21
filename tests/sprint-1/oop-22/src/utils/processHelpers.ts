import { spawn, spawnSync, type ChildProcess } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

export interface ManagedProcess {
  proc: ChildProcess;
  url: string;
  logs: string[];
  sendLine: (line: string) => void;
  stop: () => Promise<void>;
}

const isWin = process.platform === 'win32';

export function resolveWebDir(): string {
  const fromEnv = process.env.AQUACARE_WEB_DIR;
  if (fromEnv && fs.existsSync(path.join(fromEnv, 'package.json'))) {
    return path.resolve(fromEnv);
  }
  const repoWeb = path.resolve(process.cwd(), '..', '..', '..', 'web');
  if (fs.existsSync(path.join(repoWeb, 'package.json'))) {
    return repoWeb;
  }
  throw new Error(
    'AQUACARE_WEB_DIR is not set and ../../../web/package.json was not found. ' +
      'Point AQUACARE_WEB_DIR to the isolated checkout of PR #24 web/.',
  );
}

export function resolveSimulatorPath(): string {
  const fromEnv = process.env.AQUACARE_SIMULATOR_PY;
  if (fromEnv && fs.existsSync(fromEnv)) {
    return path.resolve(fromEnv);
  }
  const repoSim = path.resolve(process.cwd(), '..', '..', '..', 'tools', 'node-simulator', 'simulator.py');
  if (fs.existsSync(repoSim)) {
    return repoSim;
  }
  throw new Error('AQUACARE_SIMULATOR_PY is not set and tools/node-simulator/simulator.py was not found.');
}

export function resolvePythonBin(): string {
  return process.env.AQUACARE_PYTHON || (isWin ? 'python' : 'python3');
}

function killProcessTree(proc: ChildProcess): Promise<void> {
  return new Promise((resolve) => {
    if (!proc.pid || proc.exitCode !== null) {
      resolve();
      return;
    }
    const done = () => resolve();
    proc.once('exit', done);
    if (isWin) {
      spawnSync('taskkill', ['/PID', String(proc.pid), '/T', '/F'], { stdio: 'ignore' });
    } else {
      try {
        process.kill(-proc.pid, 'SIGTERM');
      } catch {
        proc.kill('SIGTERM');
      }
    }
    setTimeout(() => {
      try {
        proc.kill('SIGKILL');
      } catch {
        // already exited
      }
      resolve();
    }, 3000);
  });
}

export async function startViteDev(options: {
  webDir: string;
  kongBaseUrl: string;
  port: number;
}): Promise<ManagedProcess> {
  const { webDir, kongBaseUrl, port } = options;
  const viteBin = path.join(webDir, 'node_modules', 'vite', 'bin', 'vite.js');
  if (!fs.existsSync(viteBin)) {
    throw new Error(`Vite binary not found at ${viteBin}. Run npm ci in ${webDir} first.`);
  }

  const logs: string[] = [];
  const proc = spawn(
    process.execPath,
    [viteBin, '--host', '127.0.0.1', '--port', String(port), '--strictPort'],
    {
      cwd: webDir,
      env: {
        ...process.env,
        VITE_KONG_BASE_URL: kongBaseUrl,
      },
      stdio: ['pipe', 'pipe', 'pipe'],
    },
  );

  const expectedUrl = `http://127.0.0.1:${port}`;
  const stripAnsi = (s: string) => s.replace(/\x1B\[[0-9;]*m/g, '');
  let exited = false;
  let exitCode: number | null = null;
  const onChunk = (chunk: Buffer) => {
    logs.push(stripAnsi(chunk.toString('utf8')));
  };
  proc.stdout?.on('data', onChunk);
  proc.stderr?.on('data', onChunk);
  proc.once('exit', (code) => {
    exited = true;
    exitCode = code;
  });

  const deadline = Date.now() + 25_000;
  while (Date.now() < deadline) {
    if (exited) {
      throw new Error(`Vite exited prematurely with code ${exitCode}. Logs:\n${logs.join('')}`);
    }
    try {
      const resp = await fetch(expectedUrl, { signal: AbortSignal.timeout(1000) });
      if (resp.status < 500) break;
    } catch {
      // still starting
    }
    await new Promise((r) => setTimeout(r, 150));
  }
  if (Date.now() >= deadline) {
    await killProcessTree(proc);
    throw new Error(`Vite failed to start on ${expectedUrl}. Logs:\n${logs.join('')}`);
  }

  return {
    proc,
    url: expectedUrl,
    logs,
    sendLine: (line: string) => proc.stdin?.write(`${line}\n`),
    stop: () => killProcessTree(proc),
  };
}

export async function startDevMock(webDir: string): Promise<ManagedProcess> {
  const scriptPath = path.join(webDir, 'scripts', 'pond-demo.mjs');
  if (!fs.existsSync(scriptPath)) {
    throw new Error(`Mock script not found at ${scriptPath}`);
  }
  const logs: string[] = [];
  const proc = spawn(process.execPath, [scriptPath], {
    cwd: webDir,
    env: { ...process.env },
    stdio: ['pipe', 'pipe', 'pipe'],
  });

  const url = await new Promise<string>((resolve, reject) => {
    const timer = setTimeout(() => {
      reject(new Error(`dev:mock failed to print Ao mô phỏng URL. Logs:\n${logs.join('')}`));
    }, 25_000);

    const onChunk = (chunk: Buffer) => {
      const text = chunk.toString('utf8').replace(/\x1B\[[0-9;]*m/g, '');
      logs.push(text);
      const match = text.match(/https?:\/\/127\.0\.0\.1:\d+\/farmer\/ponds\/[0-9a-f-]+/i);
      if (match) {
        clearTimeout(timer);
        resolve(match[0]);
      }
    };
    proc.stdout?.on('data', onChunk);
    proc.stderr?.on('data', onChunk);
    proc.once('exit', (code) => {
      clearTimeout(timer);
      reject(new Error(`dev:mock exited prematurely with code ${code}. Logs:\n${logs.join('')}`));
    });
  });

  return {
    proc,
    url,
    logs,
    sendLine: (line: string) => {
      proc.stdin?.write(`${line}\n`);
    },
    stop: () => killProcessTree(proc),
  };
}

export interface SimulatorPublishResult {
  exitCode: number;
  stdout: string;
  stderr: string;
  startedAtMs: number;
  finishedAtMs: number;
}

export function publishSingleSample(options: {
  mac: string;
  ph: number;
  seq?: number;
  host?: string;
  port?: number;
  password?: string;
}): SimulatorPublishResult {
  const pythonBin = resolvePythonBin();
  const simPath = resolveSimulatorPath();
  const args = [
    simPath,
    '--mac',
    options.mac,
    '--host',
    options.host ?? '127.0.0.1',
    '--port',
    String(options.port ?? 1883),
    '--password',
    options.password ?? process.env.MQTT_SIM_PASSWORD ?? 'sim-dev-pass',
    '--ph',
    String(options.ph),
    '--count',
    '1',
    '--interval',
    '0.1',
  ];
  if (options.seq !== undefined) {
    args.push('--seq-start', String(options.seq));
  }
  const startedAtMs = Date.now();
  const res = spawnSync(pythonBin, args, {
    encoding: 'utf8',
    timeout: 20_000,
    env: { ...process.env, PYTHONUTF8: '1' },
  });
  const finishedAtMs = Date.now();
  return {
    exitCode: res.status ?? -1,
    stdout: res.stdout ?? '',
    stderr: res.stderr ?? '',
    startedAtMs,
    finishedAtMs,
  };
}

export function runDockerControl(action: 'stop' | 'start', containerName = 'oop22-svc-iot-device'): {
  exitCode: number;
  output: string;
  atMs: number;
} {
  const useWsl = process.env.AQUACARE_DOCKER_WSL !== 'false' && isWin;
  const cmd = useWsl ? 'wsl' : 'docker';
  const args = useWsl
    ? ['--', 'docker', action, containerName]
    : [action, containerName];
  const res = spawnSync(cmd, args, { encoding: 'utf8', timeout: 60_000 });
  return {
    exitCode: res.status ?? -1,
    output: `${res.stdout ?? ''}${res.stderr ?? ''}`.trim(),
    atMs: Date.now(),
  };
}

export function runDockerControlAsync(
  action: 'stop' | 'start',
  containerName = 'oop22-svc-iot-device',
): Promise<{ exitCode: number; output: string; startedAtMs: number; finishedAtMs: number }> {
  const useWsl = process.env.AQUACARE_DOCKER_WSL !== 'false' && isWin;
  const cmd = useWsl ? 'wsl' : 'docker';
  const args = useWsl
    ? ['--', 'docker', action, containerName]
    : [action, containerName];
  const startedAtMs = Date.now();
  return new Promise((resolve) => {
    const child = spawn(cmd, args, { stdio: ['ignore', 'pipe', 'pipe'] });
    const chunks: string[] = [];
    child.stdout?.on('data', (b: Buffer) => chunks.push(b.toString('utf8')));
    child.stderr?.on('data', (b: Buffer) => chunks.push(b.toString('utf8')));
    child.once('exit', (code) => {
      resolve({
        exitCode: code ?? -1,
        output: chunks.join('').trim(),
        startedAtMs,
        finishedAtMs: Date.now(),
      });
    });
  });
}

export async function waitForHealthReady(url = 'http://127.0.0.1:8083/health/ready', timeoutMs = 45_000): Promise<void> {
  const deadline = Date.now() + timeoutMs;
  let lastError = 'no attempt';
  while (Date.now() < deadline) {
    try {
      const resp = await fetch(url, { signal: AbortSignal.timeout(2000) });
      if (resp.ok) {
        const body = await resp.text();
        if (body.includes('UP')) return;
        lastError = `HTTP ${resp.status}: ${body}`;
      } else {
        lastError = `HTTP ${resp.status}`;
      }
    } catch (err) {
      lastError = err instanceof Error ? err.message : String(err);
    }
    await new Promise((r) => setTimeout(r, 300));
  }
  throw new Error(`Service ${url} did not become ready within ${timeoutMs}ms (${lastError})`);
}
