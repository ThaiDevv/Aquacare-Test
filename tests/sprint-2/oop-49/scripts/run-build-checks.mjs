import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const OOP49_DIR = path.resolve(__dirname, '..');
const REPO_ROOT = path.resolve(OOP49_DIR, '../../..');
const LOCAL_FALLBACK_WEB =
  'C:\\Users\\ngnsusinn\\.gemini\\antigravity-cli\\brain\\e11543b0-4bd4-4d65-8cf2-7582c95e018c\\scratch\\oosd-pr38\\web';

function resolveWebDir() {
  const candidates = [
    process.env.OOSD_WEB_DIR?.trim(),
    process.env.AQUACARE_WEB_DIR?.trim(),
    path.join(REPO_ROOT, '.qa-ci-source', 'web'),
    LOCAL_FALLBACK_WEB,
  ].filter(Boolean);

  for (const dir of candidates) {
    if (existsSync(path.join(dir, 'package.json'))) {
      return path.resolve(dir);
    }
  }
  throw new Error(`Unable to locate web/ directory. Checked: ${candidates.join(', ')}`);
}

function parseArgs(argv) {
  let evidenceDir = null;
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--evidence' && argv[i + 1]) {
      evidenceDir = path.resolve(argv[i + 1]);
      i++;
    }
  }
  return { evidenceDir };
}

const { evidenceDir } = parseArgs(process.argv.slice(2));
const webDir = resolveWebDir();
if (evidenceDir) mkdirSync(evidenceDir, { recursive: true });

const env = {
  ...process.env,
  VITE_KONG_BASE_URL: process.env.VITE_KONG_BASE_URL?.trim() || 'http://localhost:8000',
};

const npmCmd = process.platform === 'win32' ? 'cmd.exe' : 'npm';
const checks = [
  { name: 'typecheck', args: ['run', 'typecheck'] },
  { name: 'build', args: ['run', 'build'] },
  { name: 'lint', args: ['run', 'lint'] },
];

const results = [];
let failed = false;

for (const check of checks) {
  const startedAt = new Date().toISOString();
  const cmdArgs = process.platform === 'win32' ? ['/c', 'npm.cmd', ...check.args] : check.args;
  const proc = spawnSync(npmCmd, cmdArgs, {
    cwd: webDir,
    env,
    encoding: 'utf8',
  });
  const finishedAt = new Date().toISOString();
  const exitCode = proc.status ?? 1;
  const output = `$ npm ${check.args.join(' ')}\n${proc.stdout ?? ''}${proc.stderr ?? ''}`;
  if (evidenceDir) {
    writeFileSync(path.join(evidenceDir, `${check.name}.log`), output, 'utf8');
  }
  process.stdout.write(`[build-checks] ${check.name}: exit=${exitCode}\n`);
  if (exitCode !== 0) {
    process.stderr.write(output);
    failed = true;
  }
  results.push({ name: check.name, exitCode, startedAt, finishedAt });
}

if (evidenceDir) {
  writeFileSync(
    path.join(evidenceDir, 'build-checks.json'),
    JSON.stringify({ webDir, viteKongBaseUrl: env.VITE_KONG_BASE_URL, checks: results, passed: !failed }, null, 2),
    'utf8',
  );
}

if (failed) {
  process.exit(1);
}
