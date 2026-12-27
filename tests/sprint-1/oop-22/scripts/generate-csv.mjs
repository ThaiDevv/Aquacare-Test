import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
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
const evidenceDir = path.resolve(
  args.evidence ||
    process.env.OOP22_EVIDENCE_DIR ||
    path.resolve(process.cwd(), '..', '..', '..', 'docs', 'testing', 'sprint-1', 'oop-22', 'RUN-20261221-01'),
);
const runId = args['run-id'] || path.basename(evidenceDir);
const webSha =
  args['web-sha'] ||
  process.env.OOP22_WEB_SHA ||
  '89bbb654dc93587039a1b2434c09630aa590db6a8099a6c23382d4abfb6baf49';
const backendSha =
  args['backend-sha'] ||
  process.env.OOP22_BACKEND_SHA ||
  '841046e6b818852850a28b9dd6f33de1026e8e6b760be95213f138050726b1af';
const tester = args.tester || process.env.OOP22_TESTER || 'Nguyễn Sun Sin';
const environment = args.environment || process.env.OOP22_ENVIRONMENT || 'LOCAL';
const platform =
  args.platform ||
  process.env.OOP22_PLATFORM ||
  'Windows 10 Enterprise LTSC (10.0.19044); Google Chrome 159.0.8154.113; Node.js v26.15.1; npm 11.21.3; Python 3.15.3 (paho-mqtt 2.2.0); WSL2 Ubuntu 26.04.1 LTS; Docker 29.10.2 / Compose v5.8.1 (kong:3.8, eclipse-mosquitto:2.0.20, pgvector/pgvector:pg15, rabbitmq:3.13-management-alpine, svc-iot-device JDK 21)';
const webDir = args.web || process.env.AQUACARE_WEB_DIR || '';
const relBase = `sprint-1/oop-22/${runId}`;

// Clean up intermediate run/pass1 JSON files if present
for (const tmp of ['playwright-kong-run1.json', 'playwright-kong-pass1.json', 'playwright-mock-pass1.json']) {
  const p = path.join(evidenceDir, tmp);
  if (fs.existsSync(p)) fs.unlinkSync(p);
}

const recordsDir = path.join(evidenceDir, 'records');
if (!fs.existsSync(recordsDir)) {
  throw new Error(`Records directory not found: ${recordsDir}`);
}

const CASE_ORDER = [
  'TC-OOP9-01',
  'TC-OOP9-02',
  'TC-OOP9-03',
  'TC-OOP9-04',
  'TC-OOP9-05A',
  'TC-OOP9-05B',
  'TC-OOP9-05B-KONG',
  'TC-OOP9-05C',
  'TC-OOP9-05D',
  'TC-OOP9-06',
  'TC-OOP9-07A',
  'TC-OOP9-07B',
  'TC-OOP9-07C',
  'TC-OOP9-08A',
  'TC-OOP9-08B',
  'TC-OOP9-UNIT-TELEMETRY',
];

const KONG_CASES = new Set([
  'TC-OOP9-01',
  'TC-OOP9-02',
  'TC-OOP9-03',
  'TC-OOP9-04',
  'TC-OOP9-05B-KONG',
  'TC-OOP9-07C',
]);

const recordFiles = fs.readdirSync(recordsDir).filter((f) => f.endsWith('.json'));
const recordMap = new Map();
for (const file of recordFiles) {
  const rec = JSON.parse(fs.readFileSync(path.join(recordsDir, file), 'utf8'));
  recordMap.set(rec.testCaseId, rec);
}

const orderedCases = [];
for (const id of CASE_ORDER) {
  if (recordMap.has(id)) {
    orderedCases.push(recordMap.get(id));
    recordMap.delete(id);
  }
}
for (const extra of [...recordMap.values()].sort((a, b) => a.testCaseId.localeCompare(b.testCaseId))) {
  orderedCases.push(extra);
}

// Enrich TC-OOP9-03 with mock control latency if available
const mockLatFile = path.join(evidenceDir, 'TC-OOP9-06', 'mock-latency.json');
if (fs.existsSync(mockLatFile)) {
  const mockLat = JSON.parse(fs.readFileSync(mockLatFile, 'utf8'));
  const tc03 = orderedCases.find((c) => c.testCaseId === 'TC-OOP9-03');
  if (tc03 && !tc03.actualResult.includes('Đối chứng mock')) {
    const s = mockLat.stats;
    tc03.actualResult = `${tc03.actualResult.replace(/\.$/, '')} | Đối chứng mock (10 mẫu): median=${s.medianMs}ms, p95=${s.p95Ms}ms, max=${s.maxMs}ms.`;
    if (!tc03.evidenceFiles.includes('TC-OOP9-06/mock-latency.json')) {
      tc03.evidenceFiles.push('TC-OOP9-06/mock-latency.json');
    }
  }
}

// Enrich TC-OOP9-UNIT-TELEMETRY with playwright-mock.json evidence if present
const tcUnit = orderedCases.find((c) => c.testCaseId === 'TC-OOP9-UNIT-TELEMETRY');
if (tcUnit && fs.existsSync(path.join(evidenceDir, 'playwright-mock.json'))) {
  if (!tcUnit.evidenceFiles.includes('playwright-mock.json')) {
    tcUnit.evidenceFiles.push('playwright-mock.json');
  }
}

// Add docker-stack.log to TC-OOP9-01 if present
const tc01 = orderedCases.find((c) => c.testCaseId === 'TC-OOP9-01');
if (tc01 && fs.existsSync(path.join(evidenceDir, 'docker-stack.log'))) {
  if (!tc01.evidenceFiles.includes('docker-stack.log')) {
    tc01.evidenceFiles.push('docker-stack.log');
  }
}

const HEADERS = [
  'Execution_ID',
  'Test_Run_ID',
  'Sprint',
  'Build_Commit',
  'Environment',
  'Platform',
  'Requirement_IDs',
  'Test_Case_ID',
  'Test_Case_Version',
  'Test_Case_Title',
  'Test_Level',
  'Test_Type',
  'Execution_Mode',
  'Priority',
  'Preconditions',
  'Test_Data',
  'Test_Steps',
  'Expected_Result',
  'Actual_Result',
  'Status',
  'Evidence_URLs',
  'Tester',
  'Started_At',
  'Finished_At',
  'Duration_Seconds',
  'Review_Status',
  'Notes',
];

function csvEscape(val) {
  const str = val === null || val === undefined ? '' : String(val);
  if (/[",\r\n]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

const dateTag = runId.match(/(\d{8})/)?.[1] || '20261221';
const csvLines = [HEADERS.join(',')];
const statusCounts = { PASSED: 0, FAILED: 0, BLOCKED: 0, SKIPPED: 0, NOT_RUN: 0 };

orderedCases.forEach((rec, index) => {
  const execId = `EXE-OOP-22-${dateTag}-${String(index + 1).padStart(4, '0')}`;
  const commit = KONG_CASES.has(rec.testCaseId)
    ? `web=${webSha};backend=${backendSha}`
    : webSha;

  const evUrls = (rec.evidenceFiles || [])
    .filter((f) => fs.existsSync(path.join(evidenceDir, f)))
    .map((f) => `${relBase}/${f.replace(/\\/g, '/')}`)
    .join(';');

  statusCounts[rec.status] = (statusCounts[rec.status] || 0) + 1;

  const row = [
    execId,
    runId,
    'Sprint 1',
    commit,
    environment,
    platform,
    rec.requirementIds,
    rec.testCaseId,
    '1.0',
    rec.title,
    rec.testLevel,
    rec.testType,
    rec.executionMode,
    rec.priority,
    rec.preconditions,
    rec.testData,
    rec.testSteps,
    rec.expectedResult,
    rec.actualResult,
    rec.status,
    evUrls,
    tester,
    rec.startedAt,
    rec.finishedAt,
    String(rec.durationSeconds),
    '',
    rec.notes,
  ];
  csvLines.push(row.map(csvEscape).join(','));
});

const csvPath = path.join(evidenceDir, 'test-results.csv');
fs.writeFileSync(csvPath, '\uFEFF' + csvLines.join('\r\n') + '\r\n', 'utf8');

// Build provenance.json from PR #24 inspected web files
const provenanceFiles = [];
if (webDir && fs.existsSync(webDir)) {
  const targets = [
    'package.json',
    '.env.example',
    'README.md',
    'scripts/pond-demo.mjs',
    'src/api/gateway.ts',
    'src/config/env.ts',
    'src/routes/AppRouter.tsx',
    'src/features/pond/telemetry.ts',
    'src/features/pond/usePondPh.ts',
    'src/features/pond/PhCard.tsx',
    'src/features/pond/PondPage.tsx',
    'src/features/pond/pond.css',
  ];
  for (const rel of targets) {
    const full = path.join(webDir, rel);
    if (fs.existsSync(full)) {
      const raw = fs.readFileSync(full);
      const lf = Buffer.from(raw.toString('utf8').replace(/\r\n/g, '\n'), 'utf8');
      provenanceFiles.push({
        path: `web/${rel}`,
        sha256: crypto.createHash('sha256').update(raw).digest('hex'),
        sha256_lf: crypto.createHash('sha256').update(lf).digest('hex'),
        bytes: raw.length,
      });
    }
  }
}

fs.writeFileSync(
  path.join(evidenceDir, 'provenance.json'),
  JSON.stringify(
    {
      repository: 'ngnsusinn/aquacare-oosd',
      pr_number: 24,
      web_commit_sha: webSha,
      backend_branch: 'sprint-1',
      backend_commit_sha: backendSha,
      files: provenanceFiles,
    },
    null,
    2,
  ),
  'utf8',
);

// Build environment.json
fs.writeFileSync(
  path.join(evidenceDir, 'environment.json'),
  JSON.stringify(
    {
      host_os: `${os.type()} ${os.release()} (${os.arch()})`,
      platform_summary: platform,
      node_version: process.version,
      environment,
      run_id: runId,
      tester,
    },
    null,
    2,
  ),
  'utf8',
);

// Build summary.json
const total = orderedCases.length;
const concluded = statusCounts.PASSED + statusCounts.FAILED;
const startedTimes = orderedCases.map((c) => c.startedAt).filter(Boolean).sort();
const finishedTimes = orderedCases.map((c) => c.finishedAt).filter(Boolean).sort();

const summary = {
  task: 'OOP-22',
  target_story: 'OOP-9',
  run: runId,
  sprint: 'Sprint 1',
  web_sha: webSha,
  backend_sha: backendSha,
  pr_url: 'https://github.com/ngnsusinn/aquacare-oosd/pull/24',
  tester,
  environment,
  platform,
  total,
  status: statusCounts,
  pass_rate: concluded > 0 ? Number(((statusCounts.PASSED / concluded) * 100).toFixed(2)) : null,
  conclusion_rate: total > 0 ? Number(((concluded / total) * 100).toFixed(2)) : 0,
  started_at: startedTimes[0] || '',
  finished_at: finishedTimes[finishedTimes.length - 1] || '',
  out_of_scope_not_failed: [
    '3 thẻ cảm biến còn lại (TDS, nhiệt độ, mực nước), chức năng Ẩn/Tắt thẻ, biểu đồ lịch sử (Sprint 3)',
    'Xác minh chữ ký JWT và phân quyền sở hữu ao từ svc-identity (Sprint 2)',
    'Heartbeat tầng ứng dụng trên WebSocket của svc-iot-device cho tình huống mạng im lặng mà socket chưa đóng ở chế độ Kong thật',
  ],
  cases: orderedCases,
};
fs.writeFileSync(path.join(evidenceDir, 'summary.json'), JSON.stringify(summary, null, 2), 'utf8');

// Compute SHA256SUMS.json across all files in evidenceDir (excluding SHA256SUMS.json itself)
function walkFiles(dir, base = dir) {
  const results = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      results.push(...walkFiles(full, base));
    } else {
      const rel = path.relative(base, full).replace(/\\/g, '/');
      if (rel !== 'SHA256SUMS.json') results.push({ rel, full });
    }
  }
  return results.sort((a, b) => a.rel.localeCompare(b.rel));
}

const shaSums = {};
for (const item of walkFiles(evidenceDir)) {
  const buf = fs.readFileSync(item.full);
  shaSums[item.rel] = crypto.createHash('sha256').update(buf).digest('hex');
}
fs.writeFileSync(path.join(evidenceDir, 'SHA256SUMS.json'), JSON.stringify(shaSums, null, 2), 'utf8');

console.log(`Generated ${csvPath} (${total} rows: ${statusCounts.PASSED} PASSED, ${statusCounts.FAILED} FAILED, ${statusCounts.BLOCKED} BLOCKED)`);
