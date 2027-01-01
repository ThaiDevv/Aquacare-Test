export type Reading = {
  recordedAt: string;
  ph: number | null;
  faultCode: string | null;
};

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

export const channels = ['PH', 'TEMP', 'TDS', 'LEVEL'] as const;
export type Channel = typeof channels[number];
export type Sample = { recordedAt: string; value: number | null; faultCode: string | null };
export type Samples = Partial<Record<Channel, Sample>>;

// WsTelemetry, as emitted by TelemetryIngestor.livePayload (including faults-only frames).
export function readSamples(raw: unknown, pondId: string, expectedMac?: string): Samples | null {
  if (typeof raw !== 'string') return null;
  let frame: unknown;
  try {
    frame = JSON.parse(raw);
  } catch {
    return null;
  }
  if (!isObject(frame) || frame.type !== 'telemetry' || frame.pondId !== pondId
      || frame.isOfflineSynced === true) return null;

  const { deviceMac, seq, readings, recordedAt, faults } = frame;
  if (expectedMac && typeof deviceMac === 'string' && deviceMac.replace(/:/g,'').toUpperCase() !== expectedMac.replace(/:/g,'').toUpperCase()) return null;
  if (typeof deviceMac !== 'string' || !/^(?:[A-F0-9]{12}|(?:[A-F0-9]{2}:){5}[A-F0-9]{2})$/i.test(deviceMac)
      || !Number.isInteger(seq) || !isObject(readings)) return null;
  if (typeof recordedAt !== 'string' || !/^\d{4}-\d\d-\d\dT.*(Z|[+-]\d\d:\d\d)$/.test(recordedAt)
      || !Number.isFinite(Date.parse(recordedAt))) return null;

  const samples: Samples = {};
  for (const channel of channels) {
    const code = isObject(faults) ? faults[channel] : null;
    const faultCode = typeof code === 'string' ? code.trim() : '';
    if (!faultCode && !(channel in readings)) continue;
    const value = readings[channel];
    const valid = !faultCode && typeof value === 'number' && Number.isFinite(value)
      && (channel !== 'PH' || (value >= 0 && value <= 14))
      && (channel !== 'LEVEL' || (value >= 0 && value <= 100))
      && (channel !== 'TEMP' || (value >= 0 && value <= 60))
      && (channel !== 'TDS' || (value >= 0 && value <= 1000));
    samples[channel] = { recordedAt, value: valid ? value : null, faultCode: faultCode || null };
  }
  return samples;
}

export function readPh(raw: unknown, pondId: string, expectedMac?: string): Reading | null {
  const sample = readSamples(raw, pondId, expectedMac)?.PH;
  return sample ? { recordedAt: sample.recordedAt, ph: sample.value, faultCode: sample.faultCode } : null;
}
