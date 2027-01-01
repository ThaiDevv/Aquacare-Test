import { useCallback, useEffect, useRef, useState } from 'react';
import { REST_API_BASE_URL } from '../../api/gateway';
import type { Pond, WidgetCard, SensorChannelConfig } from '../../api/generated';
import { dashboardDetails, dashboardOwner, saveDashboard, status } from '../access/session';
import type { Pond as Summary } from '../access/model';
import { display, equal, type Card } from './layout';

type Draft<T extends WidgetCard = WidgetCard> = { base: WidgetCard[]; cards: T[] };
type Phase = 'loading' | 'ready' | 'saving' | 'pending' | 'conflict' | 'error';
const keyFor = (id: string) => 'aquacare.layout.v1:' + REST_API_BASE_URL + ':' + dashboardOwner() + ':' + id;

function read(key: string): Draft | undefined {
  const raw = localStorage.getItem(key);
  if (!raw) return;
  const draft = JSON.parse(raw);
  if (![draft.base, draft.cards].every(list => Array.isArray(list) && list.every(c =>
    c && typeof c.widgetType === 'string' && [c.x,c.y,c.w,c.h].every(Number.isInteger)))) {
    throw new Error('Invalid layout');
  }
  return draft;
}

const same = (a: Draft | undefined, b: Draft | undefined) =>
  a === b || (!!a && !!b && equal(a.base,b.base) && equal(a.cards,b.cards));

function locked<T>(key: string, run: () => Promise<T>): Promise<T> {
  return navigator.locks ? navigator.locks.request(key, run) : run();
}

async function reconcile(id: string, key: string, draft?: Draft) {
  if (key !== keyFor(id)) throw new Error('Session changed');
  const pond = await dashboardDetails(id);
  if (pond.id !== id || !Array.isArray(pond.layout)) throw new Error('Invalid pond');
  if (!draft) return { pond, conflict: false };
  // A lost response may mean the previous PUT succeeded. Avoid reapplying it.
  if (!equal(pond.layout, draft.cards)) {
    if (!equal(pond.layout, draft.base) || !same(draft, read(key))) return { pond, conflict: true };
    if (key !== keyFor(id)) throw new Error('Session changed');
    await saveDashboard(id, draft.cards);
  }
  if (same(draft, read(key))) localStorage.removeItem(key);
  return { pond: { ...pond, layout: draft.cards }, conflict: false };
}

// Also flush an offline save if the farmer switches ponds before reconnecting.
export function useOtherLayouts(rows: { id: string }[], selected?: string) {
  useEffect(() => {
    function retry() {
      if (!navigator.onLine || !dashboardOwner()) return;
      for (const { id } of rows) {
        if (id === selected) continue;
        const key = keyFor(id);
        void locked(key, async () => {
          const pending = read(key);
          if (pending) await reconcile(id, key, pending);
        }).catch(() => { /* Preserve the draft and report it when this pond opens. */ });
      }
    }
    retry();
    window.addEventListener('online', retry);
    const timer = window.setInterval(retry, 30000);
    return () => { window.removeEventListener('online', retry); window.clearInterval(timer); };
  }, [rows, selected]);
}

export function useLayout(summary: Summary) {
  const { id } = summary;
  const key = keyFor(id);
  const [pond, setPond] = useState<Pond>();
  const [phase, setPhase] = useState<Phase>('loading');
  const [edit, setEdit] = useState<Draft<Card>>();
  const [message, setMessage] = useState('');
  const [pending, setPending] = useState<Draft>();
  const [changed, setChanged] = useState(false);
  const version = useRef(0);

  const sync = useCallback(async (request?: { draft?: Draft; previous?: Draft; fromEdit?: boolean }) => {
    const run = ++version.current;
    if (request) setPhase('saving');
    let draft: Draft | undefined;
    let stored = false;
    try {
      await locked(key, async () => {
        if (!request && run !== version.current) return;
        if (key !== keyFor(id) || !dashboardOwner()) throw new Error('Session changed');
        const previous = read(key);
        if (request) {
          if (!same(previous, request.previous)) {
            if (run === version.current) {
              setChanged(true);
              setPhase('ready');
              setMessage('Tab khác vừa lưu. Hãy tải bản mới trước khi chỉnh tiếp.');
            }
            return;
          }
          if (request.draft) localStorage.setItem(key, JSON.stringify(request.draft));
          else localStorage.removeItem(key);
        }
        draft = request ? request.draft : previous;
        stored = true;
        if (run === version.current) {
          setPending(draft);
          setEdit(undefined);
          setChanged(false);
        }
        if (!navigator.onLine && draft) throw new Error('Offline');
        if (draft && run === version.current) {
          setMessage('');
          setPhase('saving');
        }
        const { pond: fresh, conflict } = await reconcile(id, key, draft);
        if (run !== version.current) return;
        setPond(fresh);
        setPhase(conflict ? 'conflict' : 'ready');
        if (!conflict) setPending(undefined);
        setMessage(conflict ? 'Bố cục trên máy chủ đã thay đổi. Bạn đang xem bản trên máy này.'
          : draft ? 'Đã lưu bố cục.' : '');
      });
    } catch (e) {
      if (run !== version.current) return;
      // The edit is still in React state until the write succeeds. Only this
      // path has a verified base and can retry via the regular Save button.
      if (!stored && request?.fromEdit) {
        setPhase('ready');
        setMessage(e instanceof DOMException && e.name === 'QuotaExceededError'
          ? 'Bộ nhớ đầy. Giải phóng dung lượng rồi lưu lại.'
          : 'Chưa lưu được. Kiểm tra quyền lưu trữ và phiên đăng nhập rồi lưu lại.');
        return;
      }
      const http = status(e);
      const retryable = !http || http >= 500 || http === 429;
      setPhase(draft && retryable ? 'pending' : 'error');
      setMessage(!stored ? 'Không thể lưu trên trình duyệt. Kiểm tra quyền lưu trữ và phiên đăng nhập.'
        : draft && retryable ? 'Đã lưu tạm trên máy. Sẽ gửi lại khi có mạng.'
        : draft && (http === 404 || http === 405)
          ? 'Không tìm thấy API lưu bố cục của ao. Bản tạm vẫn còn trên máy.'
        : draft ? 'Máy chủ từ chối bố cục. Bản tạm vẫn còn trên máy.'
        : 'Chưa tải được chi tiết ao. Chỉ có thể xem đến khi tải lại thành công.');
    }
  }, [id, key]);

  useEffect(() => {
    void sync();
    const marker = version;
    return () => { marker.current++; };
  }, [sync]);

  useEffect(() => {
    const refresh = () => {
      if (!edit && phase !== 'saving' && phase !== 'conflict' && navigator.onLine) void sync();
    };
    function onStorage(event: StorageEvent) {
      if (event.key !== key || event.newValue !== null) return;
      if (edit) setChanged(true);
      else if (phase !== 'saving') void sync();
    }
    const timer = phase === 'pending' ? window.setTimeout(refresh, 12000) : undefined;
    window.addEventListener('online', refresh);
    window.addEventListener('storage', onStorage);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener('online', refresh);
      window.removeEventListener('storage', onStorage);
    };
  }, [edit, key, phase, sync]);

  // List data is for monitoring only. Only a verified detail response can start an edit.
  const base = pond?.layout ?? summary.layout ?? [];
  const cards = edit?.cards ?? display(pending?.cards ?? base);
  return {
    updateSensor: (sensor: SensorChannelConfig) => setPond(current => current && ({
      ...current, sensors: current.sensors?.map(s => s.channel === sensor.channel ? sensor : s),
    })),
    cards, phase, message, changed, editing: !!edit, sensors: pond?.sensors ?? summary.sensors,
    loaded: !!pond || !!pending || Array.isArray(summary.layout) || !!summary.sensors, pending: !!pending,
    begin: () => { version.current++; setMessage(''); setEdit({ base, cards }); },
    update: (next: Card[]) => setEdit(old => old && { ...old, cards: next }),
    cancel: () => { setEdit(undefined); setMessage(''); if (changed) void sync(); },
    save: () => {
      if (!edit || !pond || phase !== 'ready') return;
      if (equal(edit.cards, display(edit.base))) {
        setEdit(undefined);
        setMessage('');
        if (changed) void sync();
        return;
      }
      void sync({ draft: edit, previous: pending, fromEdit: true });
    },
    retry: () => sync(),
    discard: () => sync({ previous: pending }),
    overwrite: () => sync({ draft: { base, cards }, previous: pending }),
  };
}
