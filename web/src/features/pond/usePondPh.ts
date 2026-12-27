import { useCallback, useSyncExternalStore } from 'react';
import { current as session } from '../access/session';
import { buildWebSocketUrl } from '../../api/gateway';
import { readPh, type Reading } from './telemetry';

type Connection = 'connecting' | 'waiting' | 'online' | 'stale' | 'lost' | 'denied' | 'badPond';
type State = { online?: boolean; connection: Connection; sample: Reading | null; lastMeasuredAt: string | null };
const initial: State = { connection: 'connecting', sample: null, lastMeasuredAt: null };
const mock = import.meta.env.DEV && import.meta.env.MODE === 'mock';
const OPEN_TIMEOUT_MS = 4500;
// OOP-6 publishes every 5s by default. OOP-7 has no application heartbeat or auth ACK.
const PH_TIMEOUT_MS = mock ? 4500 : 12000;

const bindingListeners = new Set<() => void>();
export function onBindingChange(listener: () => void) {
  bindingListeners.add(listener);
  return () => { bindingListeners.delete(listener); };
}

function deviceFrame(raw: unknown, pondId: string) {
  if (typeof raw !== 'string') return;
  try {
    const data = JSON.parse(raw);
    if (data?.type !== 'device_status' || data.pondId !== pondId) return;
    if (data.status === 'UNBOUND') return { status: 'UNBOUND', mac: '' } as const;
    if (typeof data.deviceMac !== 'string') return;
    const mac = data.deviceMac.replace(/:/g, '').toUpperCase();
    if (!/^[0-9A-F]{12}$/.test(mac)) return;
    if (data.status === 'ONLINE' && data.online === true) return { status: 'ONLINE', mac } as const;
    if (data.status === 'OFFLINE' && data.online === false) return { status: 'OFFLINE', mac } as const;
  } catch { return; }
}

export function readStatus(raw: unknown, pondId: string, mac?: string) {
  const frame = deviceFrame(raw, pondId);
  if (frame && (!frame.mac || frame.mac === mac?.replace(/:/g, '').toUpperCase())) return frame.status;
}

type Stream = { value: State; listeners: Set<() => void>; close: () => void };
const streams = new Map<string, Stream>();
// The list badge and the pH card share one authenticated connection per pond.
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
export function usePondPh(pondId: string, token: string | undefined, mac?: string) {
  return useStream(pondId, mock ? token : undefined, mac, s => s);
}
function connectPond(pondId: string, token: string | undefined, mac: string | undefined,
  setState: (value: State | ((previous: State) => State)) => void) {
  const url = buildWebSocketUrl('/ws/v1/ponds/' + encodeURIComponent(pondId) + '/live');
  let socket: WebSocket | undefined;
  let watchdog: number;
  let retry: number;
  let delay = 500;
  let disposed = false;
  let latest = -Infinity;

  function detach() {
    window.clearTimeout(watchdog);
    if (!socket) return;
    socket.onopen = socket.onclose = socket.onerror = socket.onmessage = null;
    socket.close();
    socket = undefined;
  }

  function disconnect(code?: number) {
    detach();
    if (disposed) return;
    if (code === 1007 || (code && [1008, 4401, 4403].includes(code))) {
      setState({ ...initial, connection: code === 1007 ? 'badPond' : 'denied' });
      return;
    }
    setState(previous => ({ ...previous, connection: 'lost', sample: null, online: undefined }));
    retry = window.setTimeout(connect, delay);
    delay = Math.min(4000, delay * 2);
  }

  function waitForPh() {
    window.clearTimeout(watchdog);
    watchdog = window.setTimeout(() => {
      // In the 1 Hz mock, "silent" explicitly simulates a broken transport.
      if (mock) return disconnect();
      // Real frames can contain other sensors only. Do not tear down a healthy socket.
      setState(previous => ({ ...previous, connection: 'stale', sample: null }));
    }, PH_TIMEOUT_MS);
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
      setState(previous => ({ ...previous, connection: 'waiting', sample: null }));
      if (mock || mac) waitForPh();
    };
    current.onclose = event => disconnect(event.code);
    // Wait for close after an error so the server close code is preserved.
    current.onmessage = event => {
      const frame = deviceFrame(event.data, pondId);
      if (frame) {
        // REST owns the profile. Never apply readings for a replacement MAC to the old board.
        if (observed !== frame.mac) {
          observed = frame.mac;
          bindingListeners.forEach(listener => listener());
        }
        const status = observed === expected ? frame.status : 'UNBOUND';
        delay = 500;
        if (status === device) return;
        device = status;
        const online = status === 'UNBOUND' ? undefined : status === 'ONLINE';
        if (online) waitForPh();
        else window.clearTimeout(watchdog);
        setState(previous => ({ ...previous, online, sample: null, connection: 'waiting' }));
        return;
      }
      if ((!mock && !mac) || device === 'OFFLINE' || device === 'UNBOUND') return;
      const sample = readPh(event.data, pondId, mac);
      if (!sample) return;
      const time = Date.parse(sample.recordedAt);
      if (time < latest) return;
      latest = time;
      waitForPh();
      delay = 500;
      setState(previous => ({
        ...previous, connection: 'online',
        sample,
        lastMeasuredAt: sample.ph === null ? previous.lastMeasuredAt : sample.recordedAt,
      }));
    };
  }

  // StrictMode mounts twice in development. Only open a socket for a retained effect.
  retry = window.setTimeout(connect, 0);
  return () => {
    disposed = true;
    window.clearTimeout(retry);
    detach();
  };
}
