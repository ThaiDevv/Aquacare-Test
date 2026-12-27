import fs from 'node:fs';
import path from 'node:path';
import ts from 'typescript';
import { expect, test } from '@playwright/test';
import { resolveWebDir } from '../../src/utils/processHelpers';
import { saveCaseRecord, toIsoGmt7 } from '../../src/utils/evidenceRecorder';

type Reading = {
  recordedAt: string;
  ph: number | null;
  faultCode: string | null;
};

type ReadPhFn = (raw: unknown, pondId: string) => Reading | null;

const POND_1 = '11111111-1111-4111-8111-111111111111';
const POND_2 = '22222222-2222-4222-8222-222222222222';

async function loadReadPhFromProduct(): Promise<{ readPh: ReadPhFn; filePath: string }> {
  const webDir = resolveWebDir();
  const filePath = path.join(webDir, 'src', 'features', 'pond', 'telemetry.ts');
  const source = fs.readFileSync(filePath, 'utf8');
  const transpiled = ts.transpileModule(source, {
    compilerOptions: {
      module: ts.ModuleKind.ESNext,
      target: ts.ScriptTarget.ES2022,
    },
  });
  const dataUrl = `data:text/javascript;base64,${Buffer.from(transpiled.outputText, 'utf8').toString('base64')}`;
  const mod = (await import(dataUrl)) as { readPh: ReadPhFn };
  return { readPh: mod.readPh, filePath };
}

function makeFrame(overrides: Record<string, unknown> = {}): string {
  return JSON.stringify({
    type: 'telemetry',
    pondId: POND_1,
    deviceMac: 'A1B2C3D4E5F6',
    seq: 1001,
    recordedAt: '2026-12-21T03:00:00.000Z',
    readings: { PH: 7.42, TEMP: 28.0 },
    ...overrides,
  });
}

test.describe('Unit: web/src/features/pond/telemetry.ts (readPh)', () => {
  let readPh: ReadPhFn;
  let telemetryFile: string;
  const suiteStarted = new Date();
  let passedCount = 0;

  test.beforeAll(async () => {
    const loaded = await loadReadPhFromProduct();
    readPh = loaded.readPh;
    telemetryFile = loaded.filePath;
  });

  test.afterAll(() => {
    const finished = new Date();
    saveCaseRecord({
      testCaseId: 'TC-OOP9-UNIT-TELEMETRY',
      title: 'Unit test bộ phân tích readPh trong web/src/features/pond/telemetry.ts',
      requirementIds: 'FR-MON-001',
      testLevel: 'UNIT',
      testType: 'FUNCTIONAL;CONTRACT',
      executionMode: 'AUTOMATED',
      priority: 'P1',
      preconditions: `Đọc trực tiếp mã nguồn ${path.basename(telemetryFile)} từ bản checkout PR #24`,
      testData: 'Biên 0/14, ngoài dải -1/15/NaN/string, faults.PH, isOfflineSynced=true, kênh chỉ có TEMP, sai pondId/MAC/seq/recordedAt',
      testSteps: '1. Chạy npx playwright test --project=unit trên tests/sprint-1/oop-22/tests/unit/telemetry.unit.spec.ts.',
      expectedResult: 'Toàn bộ 9 nhóm unit assertion đạt 100%, khớp đặc tả telemetry.ts và TC-MON-02.',
      actualResult: `Đạt ${passedCount}/9 unit test cases trên readPh().`,
      status: passedCount === 9 ? 'PASSED' : 'FAILED',
      evidenceFiles: [],
      startedAt: toIsoGmt7(suiteStarted),
      finishedAt: toIsoGmt7(finished),
      durationSeconds: Number(((finished.getTime() - suiteStarted.getTime()) / 1000).toFixed(3)),
      notes: 'Unit test bổ trợ trực tiếp cho TC-OOP9-05 và TC-OOP9-08A (chạy được trong CI không cần backend).',
    });
  });

  test('accepts standard and boundary pH values (0, 7.42, 14)', () => {
    expect(readPh(makeFrame({ readings: { PH: 0 } }), POND_1)).toEqual({
      recordedAt: '2026-12-21T03:00:00.000Z',
      ph: 0,
      faultCode: null,
    });
    expect(readPh(makeFrame({ readings: { PH: 7.42 } }), POND_1)).toEqual({
      recordedAt: '2026-12-21T03:00:00.000Z',
      ph: 7.42,
      faultCode: null,
    });
    expect(readPh(makeFrame({ readings: { PH: 14 } }), POND_1)).toEqual({
      recordedAt: '2026-12-21T03:00:00.000Z',
      ph: 14,
      faultCode: null,
    });
    passedCount++;
  });

  test('marks out-of-range pH (-1, -0.01, 14.01, 15) as ph=null without faultCode', () => {
    for (const invalid of [-1, -0.01, 14.01, 15]) {
      expect(readPh(makeFrame({ readings: { PH: invalid } }), POND_1)).toEqual({
        recordedAt: '2026-12-21T03:00:00.000Z',
        ph: null,
        faultCode: null,
      });
    }
    passedCount++;
  });

  test('marks non-numeric pH values (abc, null, bool, object) as ph=null', () => {
    for (const badVal of ['abc', '', null, true, {}, []]) {
      expect(readPh(makeFrame({ readings: { PH: badVal } }), POND_1)).toEqual({
        recordedAt: '2026-12-21T03:00:00.000Z',
        ph: null,
        faultCode: null,
      });
    }
    passedCount++;
  });

  test('prioritizes faults.PH over valid numeric readings.PH', () => {
    const res = readPh(
      makeFrame({
        readings: { PH: 7.42 },
        faults: { PH: 'PROBE_FAULT' },
      }),
      POND_1,
    );
    expect(res).toEqual({
      recordedAt: '2026-12-21T03:00:00.000Z',
      ph: null,
      faultCode: 'PROBE_FAULT',
    });
    const trimmed = readPh(
      makeFrame({
        readings: { TEMP: 28 },
        faults: { PH: '  CAL_REQUIRED  ' },
      }),
      POND_1,
    );
    expect(trimmed).toEqual({
      recordedAt: '2026-12-21T03:00:00.000Z',
      ph: null,
      faultCode: 'CAL_REQUIRED',
    });
    passedCount++;
  });

  test('ignores blank faults.PH and falls back to readings.PH', () => {
    const res = readPh(
      makeFrame({
        readings: { PH: 7.35 },
        faults: { PH: '   ' },
      }),
      POND_1,
    );
    expect(res).toEqual({
      recordedAt: '2026-12-21T03:00:00.000Z',
      ph: 7.35,
      faultCode: null,
    });
    passedCount++;
  });

  test('filters out isOfflineSynced=true frames while accepting isOfflineSynced=false', () => {
    expect(readPh(makeFrame({ isOfflineSynced: true, readings: { PH: 8.88 } }), POND_1)).toBeNull();
    expect(readPh(makeFrame({ isOfflineSynced: false, readings: { PH: 7.21 } }), POND_1)).toEqual({
      recordedAt: '2026-12-21T03:00:00.000Z',
      ph: 7.21,
      faultCode: null,
    });
    passedCount++;
  });

  test('filters out frames containing only non-PH channels (e.g. TEMP/TDS)', () => {
    expect(readPh(makeFrame({ readings: { TEMP: 28.4, TDS: 350, LEVEL: 80 } }), POND_1)).toBeNull();
    passedCount++;
  });

  test('filters out mismatched pondId, non-telemetry type, invalid MAC, or non-integer seq', () => {
    expect(readPh(makeFrame({ pondId: POND_2 }), POND_1)).toBeNull();
    expect(readPh(makeFrame({ type: 'heartbeat' }), POND_1)).toBeNull();
    expect(readPh(makeFrame({ deviceMac: 'a1b2c3d4e5f6' }), POND_1)).toBeNull();
    expect(readPh(makeFrame({ deviceMac: 'A1:B2:C3:D4:E5:F6' }), POND_1)).toBeNull();
    expect(readPh(makeFrame({ seq: 12.5 }), POND_1)).toBeNull();
    expect(readPh(makeFrame({ seq: '1001' }), POND_1)).toBeNull();
    passedCount++;
  });

  test('filters out invalid recordedAt formats, non-string input, and malformed JSON', () => {
    expect(readPh(makeFrame({ recordedAt: '2026-12-21 03:00:00' }), POND_1)).toBeNull();
    expect(readPh(makeFrame({ recordedAt: '2026-12-21T03:00:00' }), POND_1)).toBeNull();
    expect(readPh(makeFrame({ recordedAt: 'not-a-date' }), POND_1)).toBeNull();
    expect(readPh('{malformed', POND_1)).toBeNull();
    expect(readPh(null, POND_1)).toBeNull();
    expect(readPh(12345, POND_1)).toBeNull();
    passedCount++;
  });
});
