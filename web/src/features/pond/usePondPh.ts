import { useEffect, useState } from 'react';
import { buildWebSocketUrl } from '../../api/gateway';
import { readPh, type Reading } from './telemetry';

type Connection = 'connecting' | 'waiting' | 'online' | 'stale' | 'lost' | 'denied' | 'badPond';
type State = { connection: Connection; sample: Reading | null; lastMeasuredAt: string | null };
const initial: State = { connection: 'connecting', sample: null, lastMeasuredAt: null };
const mock = import.meta.env.DEV && import.meta.env.MODE === 'mock';
const OPEN_TIMEOUT_MS = 4500;
// OOP-6 publishes every 5s by default. OOP-7 has no application heartbeat or auth ACK.
const PH_TIMEOUT_MS = mock ? 4500 : 12000;

export function usePondPh(pondId: string, token: string) {
  const [state, setState] = useState<State>(initial);

  useEffect(() => {
    setState(initial);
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
      setState(previous => ({ ...previous, connection: 'lost', sample: null }));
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
      watchdog = window.setTimeout(() => disconnect(), OPEN_TIMEOUT_MS);
      current.onopen = () => {
        current.send(JSON.stringify({ type: 'auth', token }));
        setState(previous => ({ ...previous, connection: 'waiting', sample: null }));
        waitForPh();
      };
      current.onclose = event => disconnect(event.code);
      current.onerror = () => disconnect();
      current.onmessage = event => {
        const sample = readPh(event.data, pondId);
        if (!sample) return;
        const time = Date.parse(sample.recordedAt);
        if (time < latest) return;
        latest = time;
        waitForPh();
        delay = 500;
        setState(previous => ({
          connection: 'online',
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
  }, [pondId, token]);

  return state;
}
