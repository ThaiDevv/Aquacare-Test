export interface LatencyStats {
  count: number;
  minMs: number;
  medianMs: number;
  p95Ms: number;
  maxMs: number;
  meanMs: number;
  samplesMs: number[];
}

export function computeLatencyStats(samplesMs: number[]): LatencyStats {
  if (samplesMs.length === 0) {
    throw new Error('Cannot compute latency stats on empty sample list');
  }
  const sorted = [...samplesMs].sort((a, b) => a - b);
  const n = sorted.length;
  const mid = Math.floor(n / 2);
  const medianMs =
    n % 2 === 1 ? sorted[mid] : Number(((sorted[mid - 1] + sorted[mid]) / 2).toFixed(2));
  const p95Idx = Math.min(n - 1, Math.ceil(0.95 * n) - 1);
  const p95Ms = sorted[p95Idx];
  const sum = sorted.reduce((acc, v) => acc + v, 0);
  return {
    count: n,
    minMs: Number(sorted[0].toFixed(2)),
    medianMs: Number(medianMs.toFixed(2)),
    p95Ms: Number(p95Ms.toFixed(2)),
    maxMs: Number(sorted[n - 1].toFixed(2)),
    meanMs: Number((sum / n).toFixed(2)),
    samplesMs: samplesMs.map((v) => Number(v.toFixed(2))),
  };
}

const vnFormatter = new Intl.DateTimeFormat('vi-VN', {
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  timeZone: 'Asia/Ho_Chi_Minh',
});

export function formatExpectedGmt7(isoTimestamp: string): string {
  return vnFormatter.format(new Date(isoTimestamp));
}
