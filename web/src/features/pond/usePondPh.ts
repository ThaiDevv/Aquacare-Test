import { useCallback, useSyncExternalStore } from 'react';
import { current as session, sendRelay, status as httpStatus } from '../access/session';
import { buildWebSocketUrl } from '../../api/gateway';
import { channels, readSamples, type Channel, type Samples } from './telemetry';
import { bits, controller, idle, type Controls, type Relay } from './controls';

type Connection = 'connecting' | 'waiting' | 'online' | 'stale' | 'lost' | 'denied' | 'badPond';
type State = { controls: Controls; toggle?: (relay: Relay) => void; online?: boolean; connection: Connection; samples: Samples; lastHeartbeatAt?: number; lastMeasuredAt: string | null };
const initial: State = { controls: idle, connection: 'connecting', samples: {}, lastMeasuredAt: null };
const mock = import.meta.env.DEV && import.meta.env.MODE === 'mock';
const OPEN_TIMEOUT_MS = 4500;
// OOP-6 publishes every 5s by default. OOP-7 has no application heartbeat or auth ACK.
const SAMPLE_TIMEOUT_MS = mock ? 4500 : 12000;

const bindingListeners = new Set<() => void>();
export function onBindingChange(listener: () => void) {
  bindingListeners.add(listener);
  return () => { bindingListeners.delete(listener); };
}

function deviceFrame(raw: unknown, pondId: string, receive?: ReturnType<typeof controller>['receive']) {
  if (typeof raw !== 'string') return;
  try {
    const data = JSON.parse(raw);
    if (data?.pondId !== pondId) return;
    if (data.type === 'command_result') receive?.(data);
    if (data.type !== 'device_status') return;
    if (data.status === 'UNBOUND') return { status: 'UNBOUND', mac: '' } as const;
    if (typeof data.deviceMac !== 'string') return;
    const mac = data.deviceMac.replace(/:/g, '').toUpperCase();
    if (!/^[0-9A-F]{12}$/.test(mac)) return;
    if ((data.status === 'ONLINE' && data.online === true) || (data.status === 'OFFLINE' && data.online === false)) receive?.(data);
    const time = typeof data.lastHeartbeatAt === 'string' ? Date.parse(data.lastHeartbeatAt) : NaN;
    const lastHeartbeatAt = Number.isFinite(time) ? time : undefined;
    if (data.status === 'ONLINE' && data.online === true) return { status: 'ONLINE', mac, lastHeartbeatAt } as const;
    if (data.status === 'OFFLINE' && data.online === false) return { status: 'OFFLINE', mac, lastHeartbeatAt } as const;
  } catch { return; }
}

export function readStatus(raw: unknown, pondId: string, mac?: string) {
  const frame = deviceFrame(raw, pondId);
  if (frame && (!frame.mac || frame.mac === mac?.replace(/:/g, '').toUpperCase())) return frame.status;
}

type Stream = { value: State; listeners: Set<() => void>; close: () => void };
const streams = new Map<string, Stream>();
// The list badge and all dashboard cards share one authenticated connection per pond.
export function subscribePond(pondId: string, token: string | undefined, mac: string | undefined, notify: () => void) {
  const key = JSON.stringify([pondId, mac]);
  let stream = streams.get(key);
  if (!stream) {
    const entry: Stream = { value: initial, listeners: new Set(), close: () => {} };
    streams.set(key, entry);
    entry.close = connectPond(pondId, token, mac, update => {
      entry.value = typeof update === 'function' ? update(entry.value) : update;
      entry.listeners.forEach(fn => fn());
    });
    stream = entry;
  }
  const active = stream;
  active.listeners.add(notify);
  return () => {
    active.listeners.delete(notify);
    if (!active.listeners.size) {
      active.close();
      streams.delete(key);
    }
  };
}
function useStream<T>(pondId: string, token: string | undefined, mac: string | undefined, select: (s: State) => T) {
  const subscribe = useCallback((notify: () => void) => subscribePond(pondId, token, mac, notify), [pondId, token, mac]);
  return useSyncExternalStore(subscribe, () => select(streams.get(JSON.stringify([pondId, mac]))?.value ?? initial));
}
export function useDeviceStatus(pondId: string, mac?: string) {
  return useStream(pondId, undefined, mac, s => s.online);
}
export function usePondLive(pondId: string, token: string | undefined, mac?: string) {
  return useStream(pondId, mock ? token : undefined, mac, s => s);
}
// Retain the single-channel demo without opening a second socket.
export function usePondPh(pondId: string, token: string | undefined, mac?: string) {
  const state = usePondLive(pondId, token, mac);
  const ph = state.samples.PH;
  return { ...state, sample: ph ? { ph: ph.value, faultCode: ph.faultCode } : null };
}
function connectPond(pondId: string, token: string | undefined, mac: string | undefined,
  setState: (value: State | ((previous: State) => State)) => void) {
  const url = buildWebSocketUrl('/ws/v1/ponds/' + encodeURIComponent(pondId) + '/live');
  let socket: WebSocket | undefined;
  let watchdog: number;
  let retry: number;
  let delay = 500;
  let disposed = false;
  const controls = controller(pondId, mac ?? '',
    value => setState(previous => {
      const samples = { ...previous.samples };
      if (value.mask != null && previous.controls.mask != null) {
        const changed = value.mask ^ previous.controls.mask;
        for (const key of channels) if (changed & bits[key]) delete samples[key];
      }
      return { ...previous, samples, controls: value, toggle: controls.toggle };
    }),
    (relay, on) => sendRelay(pondId, relay, on),
    error => httpStatus(error) === 409 ? 'Bo ngoại tuyến hoặc lệnh bị từ chối. Tải lại ao.'
      : httpStatus(error) === 503 ? 'Chưa gửi được lệnh. Thử lại sau.'
      : 'Không xác nhận được lệnh. Kiểm tra kết nối.');
  const latest = new Map<Channel, number>();
  const expiry = new Map<Channel, number>();
  function clearTimers() {
    window.clearTimeout(watchdog);
    expiry.forEach(id => window.clearTimeout(id));
    expiry.clear();
  }

  function detach() {
    clearTimers();
    if (!socket) return;
    socket.onopen = socket.onclose = socket.onerror = socket.onmessage = null;
    socket.close();
    socket = undefined;
  }

  function disconnect(code?: number) {
    detach();
    if (disposed) return;
    if (code === 1007 || (code && [1008, 4401, 4403].includes(code))) {
      controls.close();
      setState({ ...initial, connection: code === 1007 ? 'badPond' : 'denied' });
      return;
    }
    controls.disconnect();
    setState(previous => ({ ...previous, connection: 'lost', samples: {}, online: undefined }));
    retry = window.setTimeout(connect, delay);
    delay = Math.min(4000, delay * 2);
  }

  function waitForFrame() {
    window.clearTimeout(watchdog);
    watchdog = window.setTimeout(() => {
      // In the 1 Hz mock, "silent" explicitly simulates a broken transport.
      if (mock) return disconnect();
      // Silence does not imply that the device is offline.
      setState(previous => ({ ...previous, connection: 'stale', samples: {} }));
    }, SAMPLE_TIMEOUT_MS);
  }

  function connect() {
    if (disposed) return;
    try {
      socket = new WebSocket(url);
    } catch {
      disconnect();
      return;
    }
    const current = socket;
    let device: ReturnType<typeof readStatus>;
    const expected = mac?.replace(/:/g, '').toUpperCase() ?? '';
    let observed = expected;
    watchdog = window.setTimeout(() => disconnect(), OPEN_TIMEOUT_MS);
    current.onopen = () => {
      const credential = mock ? token : session()?.accessToken;
      if (!credential) return disconnect(4401);
      current.send(JSON.stringify({ type: 'auth', token: credential }));
      setState(previous => ({ ...previous, connection: 'waiting', samples: {} }));
      window.clearTimeout(watchdog);
      if (mock || mac) waitForFrame();
    };
    current.onclose = event => disconnect(event.code);
    // Wait for close after an error so the server close code is preserved.
    current.onmessage = event => {
      const frame = deviceFrame(event.data, pondId, controls.receive);
      if (frame) {
        // REST owns the profile. Never apply readings for a replacement MAC to the old board.
        if (observed !== frame.mac) {
          observed = frame.mac;
          bindingListeners.forEach(listener => listener());
        }
        const status = observed === expected ? frame.status : 'UNBOUND';
        delay = 500;
        const heartbeat = frame.status === 'UNBOUND' ? undefined : frame.lastHeartbeatAt;
        if (status === device) {
          if (status !== 'UNBOUND' && heartbeat !== undefined) {
            setState(previous => heartbeat > (previous.lastHeartbeatAt ?? -Infinity)
              ? { ...previous, lastHeartbeatAt: heartbeat } : previous);
          }
          return;
        }
        device = status;
        const online = status === 'UNBOUND' ? undefined : status === 'ONLINE';
        clearTimers();
        if (online) waitForFrame();
        setState(previous => ({ ...previous, online, samples: {}, connection: 'waiting',
          lastHeartbeatAt: status === 'UNBOUND' ? undefined : heartbeat ?? previous.lastHeartbeatAt }));
        return;
      }
      if ((!mock && !mac) || device === 'OFFLINE' || device === 'UNBOUND') return;
      const batch = readSamples(event.data, pondId, mac);
      if (!batch) return;
      const fresh: Samples = {};
      for (const key of channels) {
        const sample = batch[key];
        if (!sample) continue;
        const time = Date.parse(sample.recordedAt);
        if (time < (latest.get(key) ?? -Infinity)) continue;
        latest.set(key, time);
        fresh[key] = sample;
        window.clearTimeout(expiry.get(key));
        expiry.set(key, window.setTimeout(() => {
          setState(previous => {
            const samples = { ...previous.samples };
            delete samples[key];
            return { ...previous, samples };
          });
        }, SAMPLE_TIMEOUT_MS));
      }
      if (!Object.keys(fresh).length) return;
      waitForFrame();
      delay = 500;
      setState(previous => ({
        ...previous, connection: 'online',
        samples: { ...previous.samples, ...fresh },
        lastMeasuredAt: fresh.PH?.value != null ? fresh.PH.recordedAt : previous.lastMeasuredAt,
      }));
    };
  }

  // StrictMode mounts twice in development. Only open a socket for a retained effect.
  retry = window.setTimeout(connect, 0);
  return () => {
    disposed = true;
    controls.close();
    window.clearTimeout(retry);
    detach();
  };
}
