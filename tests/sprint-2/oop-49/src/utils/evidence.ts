import crypto from 'node:crypto';
import { appendFileSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import type { ConsoleMessage, Page, Response, WebSocket as PwWebSocket } from '@playwright/test';
import { REPO_ROOT } from './webSource';

export const OOSD_COMMIT_SHA = '8c5668b2a77e242e56997c120e85257829654b0c1e583cec7b5e89cffbb29ae4';

export type TestStatus = 'NOT_RUN' | 'IN_PROGRESS' | 'PASSED' | 'FAILED' | 'BLOCKED' | 'SKIPPED';

export interface CaseDefinition {
  executionId: string;
  testCaseId: string;
  requirementIds: string;
  title: string;
  testLevel: 'UNIT' | 'INTEGRATION' | 'SYSTEM' | 'ACCEPTANCE';
  testType: string;
  executionMode: 'MANUAL' | 'AUTOMATED' | 'HYBRID';
  priority: 'P1' | 'P2' | 'P3' | 'P4';
  preconditions: string;
  testData: string;
  testSteps: string;
  expectedResult: string;
}

export interface CaseExecutionResult extends CaseDefinition {
  actualResult: string;
  status: TestStatus;
  evidenceUrls: string[];
  startedAt: string;
  finishedAt: string;
  durationSeconds: number;
  notes: string;
}

export function isoNowWithOffset(): string {
  const d = new Date();
  const tzOffsetMin = -d.getTimezoneOffset();
  const sign = tzOffsetMin >= 0 ? '+' : '-';
  const abs = Math.abs(tzOffsetMin);
  const hh = String(Math.floor(abs / 60)).padStart(2, '0');
  const mm = String(abs % 60).padStart(2, '0');
  const pad = (n: number, w = 2) => String(n).padStart(w, '0');
  return (
    `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}` +
    `T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}.${pad(d.getMilliseconds(), 3)}${sign}${hh}:${mm}`
  );
}

export function sanitizeLogText(text: string): string {
  return text
    .replace(/(Bearer\s+)[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+/gi, '$1<REDACTED_JWT>')
    .replace(/("(?:password|accessToken|refreshToken|token|stepUpToken)"\s*:\s*")([^"]*)(")/gi, '$1<REDACTED>$3');
}

export class EvidenceRecorder {
  public readonly runId: string;
  public readonly docsTestingRoot: string;
  public readonly runDir: string;
  public readonly results: CaseExecutionResult[] = [];
  private readonly stepsPath: string;

  constructor(runId: string, baseDocsSubdir = path.join('docs', 'testing', 'sprint-2', 'oop-49')) {
    this.runId = runId;
    this.docsTestingRoot = path.join(REPO_ROOT, 'docs', 'testing');
    this.runDir = path.join(REPO_ROOT, baseDocsSubdir, runId);
    mkdirSync(this.runDir, { recursive: true });
    this.stepsPath = path.join(this.runDir, 'steps.jsonl');
  }

  public initRunMetadata(meta: {
    environment: string;
    platform: string;
    tester: string;
    buildCommit?: string;
    notes?: string;
  }): void {
    const runJson = {
      run: this.runId,
      task: 'OOP-49',
      source: 'OOP-30',
      sprint: '2',
      build: meta.buildCommit ?? OOSD_COMMIT_SHA,
      tester: meta.tester,
      title: 'Kiểm thử web: đăng nhập, điều hướng vai trò, danh sách ao (OOP-30)',
      platform: meta.platform,
      environment: meta.environment,
      created_at: isoNowWithOffset(),
      notes: meta.notes ?? '',
    };
    writeFileSync(path.join(this.runDir, 'run.json'), JSON.stringify(runJson, null, 2), 'utf8');
  }

  public caseDir(testCaseId: string): string {
    const dir = path.join(this.runDir, testCaseId);
    mkdirSync(dir, { recursive: true });
    return dir;
  }

  public relativeToDocsTesting(absPath: string): string {
    return path.relative(this.docsTestingRoot, absPath).replace(/\\/g, '/');
  }

  public appendLog(testCaseId: string, line: string, fileName = '01.log'): string {
    const p = path.join(this.caseDir(testCaseId), fileName);
    appendFileSync(p, `[${isoNowWithOffset()}] ${sanitizeLogText(line)}\n`, 'utf8');
    return this.relativeToDocsTesting(p);
  }

  public async captureScreenshot(page: Page, testCaseId: string, filename: string): Promise<string> {
    const p = path.join(this.caseDir(testCaseId), filename);
    await page.screenshot({ path: p, fullPage: true });
    return this.relativeToDocsTesting(p);
  }

  public attachPageLogging(page: Page, testCaseId: string): () => void {
    const onConsole = (msg: ConsoleMessage) => {
      this.appendLog(testCaseId, `[console.${msg.type()}] ${msg.text()}`);
    };
    const onPageError = (err: Error) => {
      this.appendLog(testCaseId, `[pageerror] ${err.message}`);
    };
    const onResponse = (res: Response) => {
      if (res.url().includes('/api/v1/')) {
        this.appendLog(testCaseId, `[http] ${res.request().method()} ${res.url()} -> ${res.status()}`);
      }
    };
    const onWebSocket = (ws: PwWebSocket) => {
      this.appendLog(testCaseId, `[ws.open] ${ws.url()}`);
      ws.on('framesent', (f) => {
        this.appendLog(testCaseId, `[ws.sent] ${String(f.payload)}`);
      });
      ws.on('framereceived', (f) => {
        this.appendLog(testCaseId, `[ws.recv] ${String(f.payload)}`);
      });
    };

    page.on('console', onConsole);
    page.on('pageerror', onPageError);
    page.on('response', onResponse);
    page.on('websocket', onWebSocket);

    return () => {
      page.off('console', onConsole);
      page.off('pageerror', onPageError);
      page.off('response', onResponse);
      page.off('websocket', onWebSocket);
    };
  }

  public recordStep(testCaseId: string, step: string, detail: Record<string, unknown>): void {
    appendFileSync(
      this.stepsPath,
      JSON.stringify({ timestamp: isoNowWithOffset(), testCaseId, step, ...detail }) + '\n',
      'utf8',
    );
  }

  public recordCase(result: CaseExecutionResult): void {
    const idx = this.results.findIndex((r) => r.testCaseId === result.testCaseId);
    if (idx >= 0) this.results[idx] = result;
    else this.results.push(result);
    this.flushSummary();
  }

  public flushSummary(): void {
    const counts: Record<TestStatus, number> = {
      PASSED: 0,
      FAILED: 0,
      BLOCKED: 0,
      SKIPPED: 0,
      NOT_RUN: 0,
      IN_PROGRESS: 0,
    };
    for (const r of this.results) {
      counts[r.status] = (counts[r.status] ?? 0) + 1;
    }
    const denom = counts.PASSED + counts.FAILED;
    const total = this.results.length;
    const passRate = denom > 0 ? `${((counts.PASSED / denom) * 100).toFixed(2)}%` : 'N/A';
    const concludedRate = total > 0 ? `${((denom / total) * 100).toFixed(2)}%` : 'N/A';

    writeFileSync(
      path.join(this.runDir, 'summary.json'),
      JSON.stringify(
        {
          run: this.runId,
          total,
          PASSED: counts.PASSED,
          FAILED: counts.FAILED,
          BLOCKED: counts.BLOCKED,
          SKIPPED: counts.SKIPPED,
          NOT_RUN: counts.NOT_RUN,
          IN_PROGRESS: counts.IN_PROGRESS,
          pass_rate: passRate,
          concluded_rate: concludedRate,
          executions: total,
        },
        null,
        2,
      ),
      'utf8',
    );
    writeFileSync(path.join(this.runDir, 'results.json'), JSON.stringify(this.results, null, 2), 'utf8');
    this.writeSha256Sums();
  }

  public writeSha256Sums(): void {
    const sums: Record<string, string> = {};
    const walk = (dir: string) => {
      for (const entry of readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
        const full = path.join(dir, entry.name);
        if (entry.isDirectory()) walk(full);
        else if (entry.isFile() && entry.name !== 'SHA256SUMS.json') {
          const rel = path.relative(this.runDir, full).replace(/\\/g, '/');
          sums[rel] = crypto.createHash('sha256').update(readFileSync(full)).digest('hex');
        }
      }
    };
    if (existsSync(this.runDir)) walk(this.runDir);
    writeFileSync(path.join(this.runDir, 'SHA256SUMS.json'), JSON.stringify(sums, null, 2), 'utf8');
  }
}
