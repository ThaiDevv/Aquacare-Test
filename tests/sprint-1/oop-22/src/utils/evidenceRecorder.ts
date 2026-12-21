import fs from 'node:fs';
import path from 'node:path';

export interface RecordedCase {
  testCaseId: string;
  title: string;
  requirementIds: string;
  testLevel: 'UNIT' | 'INTEGRATION' | 'SYSTEM' | 'ACCEPTANCE';
  testType: string;
  executionMode: 'MANUAL' | 'AUTOMATED' | 'HYBRID';
  priority: 'P1' | 'P2' | 'P3' | 'P4';
  preconditions: string;
  testData: string;
  testSteps: string;
  expectedResult: string;
  actualResult: string;
  status: 'PASSED' | 'FAILED' | 'BLOCKED' | 'SKIPPED';
  evidenceFiles: string[];
  startedAt: string;
  finishedAt: string;
  durationSeconds: number;
  notes: string;
  metrics?: Record<string, unknown>;
}

export function getEvidenceDir(): string {
  const dir = process.env.OOP22_EVIDENCE_DIR;
  if (dir) {
    fs.mkdirSync(dir, { recursive: true });
    return path.resolve(dir);
  }
  const fallback = path.resolve(process.cwd(), 'test-results', 'evidence');
  fs.mkdirSync(fallback, { recursive: true });
  return fallback;
}

export function toIsoGmt7(date: Date = new Date()): string {
  const offsetMs = 7 * 60 * 60 * 1000;
  const shifted = new Date(date.getTime() + offsetMs);
  const iso = shifted.toISOString().replace('Z', '+07:00');
  return iso;
}

export function saveCaseRecord(record: RecordedCase): void {
  const evidenceDir = getEvidenceDir();
  const casesDir = path.join(evidenceDir, 'records');
  fs.mkdirSync(casesDir, { recursive: true });
  const safeName = record.testCaseId.replace(/[^A-Za-z0-9_-]/g, '_');
  const outFile = path.join(casesDir, `${safeName}.json`);
  fs.writeFileSync(outFile, JSON.stringify(record, null, 2), 'utf8');
}

export function evidencePath(relativeName: string): string {
  const full = path.join(getEvidenceDir(), relativeName);
  fs.mkdirSync(path.dirname(full), { recursive: true });
  return full;
}
