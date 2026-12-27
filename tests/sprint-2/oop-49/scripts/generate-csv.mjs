import crypto from 'node:crypto';
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

const CSV_HEADERS = [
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

function csvEscape(value) {
  const str = value === null || value === undefined ? '' : String(value);
  if (/[",\r\n]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

function parseArgs(argv) {
  let runDir = null;
  let ciJson = null;
  let outPath = null;
  let buildCommit =
    process.env.RESOLVED_SHA ||
    process.env.EXPECTED_SHA ||
    '8c5668b2a77e242e56997c120e85257829654b0c1e583cec7b5e89cffbb29ae4';
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--run-dir' && argv[i + 1]) {
      runDir = path.resolve(argv[i + 1]);
      i++;
    } else if (argv[i] === '--ci-json' && argv[i + 1]) {
      ciJson = path.resolve(argv[i + 1]);
      i++;
    } else if (argv[i] === '--out' && argv[i + 1]) {
      outPath = path.resolve(argv[i + 1]);
      i++;
    } else if (argv[i] === '--sha' && argv[i + 1]) {
      buildCommit = argv[i + 1];
      i++;
    }
  }
  if (!runDir && !ciJson) {
    throw new Error(
      'Usage: node scripts/generate-csv.mjs --run-dir <dir> | --ci-json <playwright.json> --out <csv>',
    );
  }
  return { runDir, ciJson, outPath, buildCommit };
}

function writeCsv(outFile, dataRows) {
  const lines = [CSV_HEADERS.map(csvEscape).join(',')];
  for (const row of dataRows) {
    lines.push(row.map(csvEscape).join(','));
  }
  mkdirSync(path.dirname(outFile), { recursive: true });
  writeFileSync(outFile, '\uFEFF' + lines.join('\r\n') + '\r\n', 'utf8');
  process.stdout.write(`Generated ${outFile} (${dataRows.length} rows, UTF-8 BOM + CRLF)\n`);
}

function collectSpecs(suite, acc = []) {
  for (const spec of suite.specs ?? []) {
    acc.push(spec);
  }
  for (const child of suite.suites ?? []) {
    collectSpecs(child, acc);
  }
  return acc;
}

const args = parseArgs(process.argv.slice(2));

if (args.runDir) {
  const runJsonPath = path.join(args.runDir, 'run.json');
  const resultsJsonPath = path.join(args.runDir, 'results.json');
  if (!existsSync(runJsonPath) || !existsSync(resultsJsonPath)) {
    throw new Error(`Missing run.json or results.json in ${args.runDir}`);
  }
  const runMeta = JSON.parse(readFileSync(runJsonPath, 'utf8'));
  const results = JSON.parse(readFileSync(resultsJsonPath, 'utf8'));

  const dataRows = results.map((r) => [
    r.executionId,
    runMeta.run,
    `Sprint ${runMeta.sprint ?? '2'}`,
    runMeta.build,
    runMeta.environment ?? 'LOCAL',
    runMeta.platform,
    r.requirementIds,
    r.testCaseId,
    r.testCaseVersion ?? '1.0',
    r.title,
    r.testLevel,
    r.testType,
    r.executionMode,
    r.priority,
    r.preconditions,
    r.testData,
    r.testSteps,
    r.expectedResult,
    r.actualResult,
    r.status,
    Array.isArray(r.evidenceUrls) ? r.evidenceUrls.join(';') : r.evidenceUrls ?? '',
    runMeta.tester,
    r.startedAt,
    r.finishedAt,
    r.durationSeconds,
    '',
    r.notes || runMeta.notes || '',
  ]);
  const finalOut = args.outPath ?? path.join(args.runDir, 'test-results.csv');
  writeCsv(finalOut, dataRows);
  const sums = {};
  const walk = (dir) => {
    for (const entry of readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(full);
      else if (entry.isFile() && entry.name !== 'SHA256SUMS.json') {
        const rel = path.relative(args.runDir, full).replace(/\\/g, '/');
        sums[rel] = crypto.createHash('sha256').update(readFileSync(full)).digest('hex');
      }
    }
  };
  walk(args.runDir);
  writeFileSync(path.join(args.runDir, 'SHA256SUMS.json'), JSON.stringify(sums, null, 2), 'utf8');
} else {
  const pw = JSON.parse(readFileSync(args.ciJson, 'utf8'));
  const specs = (pw.suites ?? []).flatMap((s) => collectSpecs(s));
  const ciRunId = process.env.GITHUB_RUN_ID ? `CI-${process.env.GITHUB_RUN_ID}` : 'CI-LOCAL';
  const dataRows = specs.map((spec, idx) => {
    const testEntry = spec.tests?.[0];
    const result = testEntry?.results?.[0];
    const rawStatus = result?.status ?? 'skipped';
    const status =
      rawStatus === 'passed' ? 'PASSED' : rawStatus === 'failed' || rawStatus === 'timedOut' ? 'FAILED' : 'SKIPPED';
    const tcMatch = /^(TC-OOP30-\d+):\s*(.*)$/.exec(spec.title ?? '');
    const tcId = tcMatch ? tcMatch[1] : `CI-CASE-${idx + 1}`;
    const tcTitle = tcMatch ? tcMatch[2] : spec.title ?? tcId;
    const startIso = result?.startTime ?? new Date().toISOString();
    const durSec = Number(((result?.duration ?? 0) / 1000).toFixed(3));
    const endIso = new Date(Date.parse(startIso) + (result?.duration ?? 0)).toISOString();

    return [
      `EXE-OOP-49-${ciRunId}-${String(idx + 1).padStart(4, '0')}`,
      ciRunId,
      'Sprint 2',
      args.buildCommit,
      'QA',
      `GitHub Actions ${process.platform}; Chromium; Node ${process.version}`,
      'FR-AUTH-001;FR-POND-001',
      tcId,
      '1.0',
      tcTitle,
      'INTEGRATION',
      'FUNCTIONAL',
      'AUTOMATED',
      'P1',
      'Vite dev + MockGateway (CI-safe)',
      'Mocked 6 role accounts & provisioned MAC catalog',
      'npx playwright test tests/e2e/mock-and-ui.spec.ts',
      'All UI assertions pass against MockGateway',
      status === 'PASSED' ? 'Passed in CI-safe MockGateway run' : `CI status: ${rawStatus}`,
      status,
      'qa-evidence/oop49/playwright-mock.json',
      'Nguyễn Sun Sin (CI: oop49-verification)',
      startIso,
      endIso,
      durSec,
      '',
      'CI-safe mock-UI verification run; does not replace live Kong Docker integration run.',
    ];
  });
  writeCsv(args.outPath ?? path.join(path.dirname(args.ciJson), 'test-results.csv'), dataRows);
}
