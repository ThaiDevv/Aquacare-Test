export type Reading = {
  recordedAt: string;
  ph: number | null;
  faultCode: string | null;
};

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

// OOP-7, TelemetryIngestor.livePayload. This is not the RabbitMQ event envelope.
export function readPh(raw: unknown, pondId: string, expectedMac?: string): Reading | null {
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
  if (expectedMac && typeof deviceMac === 'string' && deviceMac.replace(/:/g,'') !== expectedMac.replace(/:/g,'')) return null;
  if (typeof deviceMac !== 'string' || !/^(?:[A-F0-9]{12}|(?:[A-F0-9]{2}:){5}[A-F0-9]{2})$/.test(deviceMac)
      || !Number.isInteger(seq) || !isObject(readings)) return null;
  if (typeof recordedAt !== 'string' || !/^\d{4}-\d\d-\d\dT.*(Z|[+-]\d\d:\d\d)$/.test(recordedAt)
      || !Number.isFinite(Date.parse(recordedAt))) return null;

  // A fault overrides a plausible number. An unrelated channel leaves pH unchanged.
  const faultCode = isObject(faults) && typeof faults.PH === 'string' ? faults.PH.trim() : '';
  if (faultCode) return { recordedAt, ph: null, faultCode };
  if (!('PH' in readings)) return null;

  const value = readings.PH;
  const valid = typeof value === 'number' && Number.isFinite(value) && value >= 0 && value <= 14;
  return { recordedAt, ph: valid ? value : null, faultCode: null };
}
