import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i++) {
    if (argv[i].startsWith('--') && i + 1 < argv.length) {
      out[argv[i].slice(2)] = argv[i + 1];
      i++;
    }
  }
  return out;
}

const args = parseArgs(process.argv.slice(2));
const webDir = path.resolve(args.web || process.env.AQUACARE_WEB_DIR || path.resolve(process.cwd(), '..', '..', '..', 'web'));
const evidenceDir = path.resolve(args.evidence || process.env.OOP22_EVIDENCE_DIR || path.resolve(process.cwd(), 'test-results', 'evidence'));
fs.mkdirSync(evidenceDir, { recursive: true });

const isWin = process.platform === 'win32';
const commands = [
  { name: '01-npm-ci', args: ['ci'] },
  { name: '02-typecheck', args: ['run', 'typecheck'] },
  { name: '03-lint', args: ['run', 'lint'] },
  { name: '04-build', args: ['run', 'build'] },
];

const results = [];
const startedAt = new Date();
let allOk = true;

for (const cmd of commands) {
  const t0 = Date.now();
  const res = isWin
    ? spawnSync('cmd.exe', ['/d', '/s', '/c', 'npm', ...cmd.args], {
        cwd: webDir,
        encoding: 'utf8',
        env: { ...process.env },
      })
    : spawnSync('npm', cmd.args, {
        cwd: webDir,
        encoding: 'utf8',
        env: { ...process.env },
      });
  const durationMs = Date.now() - t0;
  const logFile = path.join(evidenceDir, `${cmd.name}.log`);
  const content = [
    `$ npm ${cmd.args.join(' ')}`,
    `cwd: ${webDir}`,
    `exit_code: ${res.status}`,
    `duration_ms: ${durationMs}`,
    '--- STDOUT ---',
    res.stdout || '',
    '--- STDERR ---',
    res.stderr || '',
  ].join('\n');
  fs.writeFileSync(logFile, content, 'utf8');
  const ok = res.status === 0;
  if (!ok) allOk = false;
  results.push({
    name: cmd.name,
    command: `npm ${cmd.args.join(' ')}`,
    exitCode: res.status,
    durationMs,
    ok,
    logFile: `${cmd.name}.log`,
  });
  console.log(`[build-checks] ${cmd.name}: exit=${res.status} (${durationMs}ms)`);
}

const summary = {
  webDir,
  startedAt: startedAt.toISOString(),
  finishedAt: new Date().toISOString(),
  allOk,
  commands: results,
};
fs.writeFileSync(path.join(evidenceDir, 'build-checks.json'), JSON.stringify(summary, null, 2), 'utf8');
if (!allOk) process.exit(1);
