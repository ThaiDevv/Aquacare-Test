import type { SensorChannelConfig, SensorChannel, RelayCommandResponse } from '../../api/generated';

export type Relay = 'PUMP' | 'AERATOR';
type Switch = { on?: boolean; busy?: boolean; error?: string };
export type Controls = { PUMP: Switch; AERATOR: Switch; mask?: number; maskRevision?: number; invalidBits?: number };
export const idle: Controls = { PUMP: {}, AERATOR: {} };
export const bits = { PH: 1, TDS: 2, TEMP: 4, LEVEL: 8 };

export function pending(sensor: SensorChannelConfig, controls: Controls, after = 0) {
  if (sensor.syncStatus !== 'PENDING_SYNC') return false;
  const { mask, maskRevision } = controls;
  if (!maskRevision || maskRevision <= after) return true;
  if (mask == null || !sensor.channel) return true;
  const bit = bits[sensor.channel];
  return Boolean((controls.invalidBits ?? 0) & bit) || Boolean(mask & bit) !== sensor.isSamplingEnabled;
}

export function safety(channel: SensorChannel, sensors: SensorChannelConfig[]) {
  const off = (key: SensorChannel) => key === channel ||
    sensors.some(s => s.channel === key && s.isSamplingEnabled === false);
  return off('TEMP') ? off('PH') ? 'NO_TEMP_NO_PH' : 'NO_TEMP' : off('PH') ? 'NO_PH' : 'FULL';
}

type Frame = Record<string, unknown>;
type Flight = { id?: string; early: Map<string, Frame>; timer?: ReturnType<typeof setTimeout> };
const normalize = (value: unknown) => typeof value === 'string' ? value.replace(/:/g,'').toUpperCase() : '';

// One tracker per live pond binding, shared by duplicate cards and retained across renders.
export function controller(pondId: string, mac: string, publish: (value: Controls) => void,
  send: (relay: Relay, on: boolean) => Promise<RelayCommandResponse>, failure: (e: unknown) => string) {
  let value = idle;
  let online = false;
  let needsSnapshot = true;
  // Keep correlation for late HTTP/ACK responses. Only busy requests own the switch.
  const flights = new Map<Relay, Flight>();
  // Board state can advance while the local switch is still locked.
  const confirmed: Partial<Record<Relay, { on: boolean; time: number }>> = {};
  let maskStamp = -Infinity;
  let revision = 0;

  function update(relay: Relay, state: Switch) {
    value = { ...value, [relay]: state };
    publish(value);
  }
  function observe(relay: Relay, on: boolean, time: number) {
    const previous = confirmed[relay]?.time ?? -Infinity;
    if (time < previous) return;
    confirmed[relay] = { on, time: Number.isFinite(time) ? time : previous };
  }

  function finish(relay: Relay, error?: string, keepForLateAck = false) {
    clearTimeout(flights.get(relay)?.timer);
    if (!keepForLateAck) flights.delete(relay);
    const on = confirmed[relay]?.on ?? value[relay].on;
    // A different confirmed position supersedes the old command's error.
    update(relay, { on, error: on === value[relay].on ? error : undefined });
  }
  function timeout(relay: Relay) {
    finish(relay, 'Không phản hồi', true);
  }
  function result(relay: Relay, data: Frame) {
    const job = flights.get(relay);
    const id = data.commandId;
    if (typeof id !== 'string' || !id || data.status === 'PENDING') return;
    const applied = data.status === 'APPLIED' || data.status === 'DUPLICATE';
    if (applied && typeof data.confirmedOn !== 'boolean') return;
    const busy = value[relay].busy;
    const time = Date.parse(String(data.updatedAt));
    const fresh = Number.isFinite(time) && time > (confirmed[relay]?.time ?? -Infinity);
    // Record foreign ACKs even before the POST returns, but never let them
    // resolve a pending command. Correlation still requires its commandId.
    if (applied && fresh && typeof data.confirmedOn === 'boolean') {
      observe(relay, data.confirmedOn, time);
    }
    // A fast board can acknowledge before fetch resolves with the command id.
    if (job && !job.id && (busy || !applied || !fresh)) {
      const previous = job.early.get(id);
      if (previous?.status === 'APPLIED' || previous?.status === 'DUPLICATE') return;
      if (previous || job.early.size < 32) job.early.set(id, data);
      return;
    }
    const matches = job?.id === id;
    if (busy && !matches) return;
    if (applied && typeof data.confirmedOn === 'boolean') {
      // After timeout a newer ACK from another tab supersedes the old request.
      if (!matches && !fresh) return;
      if (matches && !Number.isFinite(time)) {
        observe(relay, data.confirmedOn, time);
      }
      finish(relay);
      return;
    }
    if (!busy || !matches) return;
    if (data.status === 'TIMEOUT') {
      timeout(relay);
    } else if (data.status === 'REJECTED_LOCAL' || data.status === 'SUPERSEDED') {
      finish(relay, data.status === 'SUPERSEDED' ? 'Lệnh đã được thay thế' : 'Bo từ chối lệnh. Kiểm tra thiết bị.');
    }
  }

  function receive(data: Frame) {
    if (!mac || data.pondId !== pondId || normalize(data.deviceMac) !== normalize(mac)) return;
    if (data.type === 'device_status') {
      online = data.online === true && data.status === 'ONLINE';
      const late = data.reconciledRelayAck as Frame | undefined;
      for (const relay of ['PUMP','AERATOR'] as const) {
        // A heartbeat also carries a bitmap. Only an attributed reconciliation
        // may update a known relay between initial snapshots.
        const reconciled = late?.relay === relay &&
          (late.status === 'APPLIED' || late.status === 'DUPLICATE');
        if (!reconciled && !needsSnapshot && value[relay].on !== undefined) continue;
        const states = data.relays as Frame | undefined;
        const bit = relay === 'PUMP' ? 1 : 2;
        const on = states?.[relay] ?? (typeof data.relayBitmap === 'number'
          ? Boolean(data.relayBitmap & bit) : undefined);
        const time = Date.parse(String(data.updatedAt));
        if (reconciled) {
          if (typeof late.commandId !== 'string' || !late.commandId.trim()) continue;
          if (!Number.isFinite(time) || time <= (confirmed[relay]?.time ?? -Infinity)) continue;
          const bitmap = data.relayBitmap;
          if (bitmap != null && (typeof bitmap !== 'number' || !Number.isInteger(bitmap) ||
              bitmap < 0 || bitmap > 255 || Boolean(bitmap & bit) !== on)) continue;
          result(relay, { commandId: late.commandId, status: late.status,
            confirmedOn: on, updatedAt: data.updatedAt });
          continue;
        }
        if (time < (confirmed[relay]?.time ?? -Infinity)) continue;
        if (typeof on !== 'boolean') {
          if (!value[relay].busy && value[relay].on !== undefined) update(relay, {});
          continue;
        }
        observe(relay, on, time);
        if (!value[relay].busy) finish(relay);
      }
      needsSnapshot = false;
    } else if (data.type === 'command_result' && data.cmd === 'RELAY') {
      if (data.relay === 'PUMP' || data.relay === 'AERATOR') result(data.relay, data);
      return;
    } else if (data.type !== 'command_result' || data.cmd !== 'SET_MASK') return;

    const time = Date.parse(String(data.updatedAt));
    if (time < maskStamp) return;
    if (data.maskSyncStatus === 'PENDING_SYNC') {
      if (Number.isFinite(time)) maskStamp = time;
      // Invalidate changed channels without undoing a prior sync on unrelated ones.
      const active = data.activeAdcMask;
      const desired = data.desiredAdcMask;
      const changed = typeof active === 'number' && typeof desired === 'number' && value.mask != null
        ? (active ^ desired) | (active ^ value.mask) : 15;
      const invalidBits = (value.invalidBits ?? 0) | changed;
      if (invalidBits !== value.invalidBits) {
        value = { ...value, invalidBits };
        publish(value);
      }
      return;
    }
    if (data.type === 'device_status' ? !online :
      data.status !== 'APPLIED' && data.status !== 'DUPLICATE') return;
    const mask = data.activeAdcMask;
    if (typeof mask !== 'number' || !Number.isInteger(mask) || mask < 0 || mask > 15 ||
        data.maskSyncStatus !== 'SYNCED' || mask !== data.desiredAdcMask) return;
    if (time === maskStamp && data.type === 'device_status') return;
    if (Number.isFinite(time)) maskStamp = time;
    value = { ...value, mask, maskRevision: ++revision, invalidBits: 0 };
    publish(value);
  }

  async function toggle(relay: Relay) {
    const { busy, on } = value[relay];
    if (!online || busy || on === undefined) return;
    const job: Flight = { early: new Map() };
    flights.set(relay, job);
    // The HTTP round trip counts towards the same three-second deadline.
    job.timer = setTimeout(() => {
      if (flights.get(relay) === job) timeout(relay);
    }, 3000);
    update(relay, { on, busy: true });
    try {
      const reply = await send(relay, !on);
      if (flights.get(relay) !== job) return;
      if (!reply.commandId || reply.pondId !== pondId || normalize(reply.deviceMac) !== normalize(mac)
          || reply.relay !== relay || reply.desiredOn !== !on) {
        finish(relay, 'Lệnh không khớp. Tải lại ao.');
        return;
      }
      job.id = reply.commandId;
      const early = job.early.get(job.id);
      job.early.clear();
      if (early) result(relay, early);
    } catch (error) {
      if (flights.get(relay) === job) finish(relay, failure(error));
    }
  }
  function disconnect() {
    online = false;
    needsSnapshot = true;
  }
  function close() {
    disconnect();
    flights.forEach(job => clearTimeout(job.timer));
    flights.clear();
  }
  return { receive, toggle, disconnect, close };
}
