import { Configuration, FetchError, IdentityApi, IotDeviceApi, PondConfigApi, ResponseError } from '../../api/generated';
import type { ModelError, PatchPondsSensorsRequest, SensorChannel, Pond as ApiPond, PondCreate, TokenPair, WidgetCard } from '../../api/generated';
import { REST_API_BASE_URL } from '../../api/gateway';
import { knownRole, renewalDelay, types, type Pond } from './model';

const key = 'aquacare.session.v1';
const config = new Configuration({
  basePath: REST_API_BASE_URL,
  fetchApi: (url, init) => fetch(url, { ...init, signal: AbortSignal.timeout(15000) }),
});
const identity = new IdentityApi(config);
const ponds = new PondConfigApi(config);
const auth = (token: string) => ({
  headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' },
});

let pair: TokenPair | null = null;
let pending: Promise<TokenPair> | undefined;
let timer: number | undefined;
let retryDelay = 15_000;
let generation = 0;
let message = '';
const listeners = new Set<() => void>();
export const current = () => pair;
export const notice = () => message;
export function subscribe(fn: () => void) {
  listeners.add(fn);
  return () => { listeners.delete(fn); };
}
const notify = () => listeners.forEach(fn => fn());
const expired = 'Phiên đã hết hạn. Vui lòng đăng nhập lại.';
class InvalidData extends Error {}

function clear(reason: string) {
  generation++;
  window.clearTimeout(timer);
  pair = null;
  pending = undefined;
  message = reason;
  sessionStorage.removeItem(key);
  notify();
}

function schedule(delay: number) {
  window.clearTimeout(timer);
  timer = window.setTimeout(() => { void renew().catch(() => {}); }, delay);
}

function accept(next: TokenPair) {
  if (!next?.accessToken || !next.refreshToken || !knownRole(next.role)) {
    throw new InvalidData('Phản hồi đăng nhập thiếu token hoặc có vai trò không hợp lệ.');
  }
  sessionStorage.setItem(key, next.refreshToken);
  pair = next;
  message = '';
  retryDelay = 15_000;
  schedule(renewalDelay(next.accessToken));
  notify();
  return next;
}

function rotate(refreshToken: string) {
  return identity.postAuthRefresh({ postAuthRefreshRequest: { refreshToken } });
}

function renew(): Promise<TokenPair> {
  if (pending) return pending;
  const refreshToken = sessionStorage.getItem(key);
  if (!refreshToken) { clear(expired); return Promise.reject(new InvalidData(expired)); }
  const version = generation;
  window.clearTimeout(timer);
  pending = rotate(refreshToken)
    // A concurrent logout can revoke the new credentials without restoring the UI.
    .then(next => version === generation ? accept(next) : next)
    .catch(error => {
      if (version === generation) {
        if ([401,403,422].includes(status(error))) {
          clear(expired);
        } else {
          message = 'Tạm thời chưa thể làm mới phiên. ' + (pair ? 'Hệ thống sẽ thử lại.' : 'Vui lòng thử lại.');
          if (pair) {
            schedule(retryDelay);
            retryDelay = Math.min(120_000, retryDelay * 2);
          }
          notify();
        }
      }
      throw error;
    }).finally(() => { if (generation === version) pending = undefined; });
  return pending;
}

export async function restore() {
  if (!pair && sessionStorage.getItem(key)) await renew().catch(() => {});
}
export function canRestore() {
  return !pair && Boolean(sessionStorage.getItem(key));
}
export async function signIn(email: string, password: string) {
  const result = await identity.postAuthLogin({ postAuthLoginRequest: { email, password } });
  generation++;
  pending = undefined;
  return accept(result);
}
export async function register(email: string, password: string, fullName: string) {
  await identity.postAuthRegister({ registration: { email, password, fullName } });
}

function revoke(tokens: TokenPair) {
  return identity.postAuthLogout({
    postAuthLogoutRequest: { refreshToken: tokens.refreshToken },
  }, auth(tokens.accessToken));
}
export async function logout() {
  const old = pair;
  const rotating = pending;
  clear('');
  const version = generation;
  if (!old) return;
  try {
    const tokens = rotating ? await rotating.catch(() => old) : old;
    try {
      await revoke(tokens);
    } catch (error) {
      if (status(error) !== 401) throw error;
      await revoke(await rotate(tokens.refreshToken));
    }
  } catch {
    if (generation === version) {
      message = 'Đã thoát trên máy này. Máy chủ chưa xác nhận thu hồi phiên.';
      notify();
    }
  }
}

export function status(error: unknown) {
  return error instanceof ResponseError ? error.response.status : 0;
}
type Action = 'login'|'register'|'read'|'create'|'edit'|'bind'|'unbind';
export async function describe(error: unknown, action: Action) {
  const saving = ['create','edit','bind','unbind'].includes(action);
  if (error instanceof InvalidData) return error.message;
  if (error instanceof FetchError) return saving
    ? 'Mất kết nối khi lưu. Chưa xác nhận kết quả. Kiểm tra mạng và danh sách trước khi thử lại.'
    : 'Không thể kết nối dịch vụ. Kiểm tra mạng và thử lại.';
  if (!(error instanceof ResponseError)) return saving
    ? 'Phản hồi khi lưu không hợp lệ. Tải lại danh sách để kiểm tra kết quả.'
    : 'Dữ liệu phản hồi không hợp lệ. Vui lòng thử lại.';
  const http = error.response.status;
  if (saving && http === 504)
    return 'Hết thời gian chờ (504). Chưa xác định được kết quả lưu. Dữ liệu có thể đã được lưu. Hãy đối chiếu danh sách ao trước khi gửi lại.';
  if (http >= 500) return 'Dịch vụ tạm thời không khả dụng. Vui lòng thử lại sau.';
  const body: Partial<ModelError> | null = await error.response.clone().json().catch(() => null);
  const detail = typeof body?.message === 'string' ? body.message.trim() : '';
  switch (body?.code) {
    case 'ACCOUNT_LOCKED': return detail || 'Tài khoản bị khóa. Vui lòng liên hệ hỗ trợ.';
    case 'POND_ALREADY_BOUND':
    case 'POND_ALREADY_HAS_MAC': return detail || 'Ao đã gắn bo khác. Hãy tải lại danh sách.';
    case 'MAC_ALREADY_BOUND': return detail || 'MAC đang được sử dụng ở ao khác.';
    case 'MAC_NOT_PROVISIONED': return detail || 'MAC lạ. Kiểm tra mã trên bo.';
    case 'MAC_NOT_READY': return detail || 'Bo chưa sẵn sàng để gắn vào ao.';
  }
  if (body?.code && detail) return detail;
  if (http === 401) return action === 'login' ? 'Email hoặc mật khẩu chưa đúng.' : expired;
  if (http === 403) return 'Bạn không có quyền thực hiện thao tác này.';
  if (http === 404) return 'Không tìm thấy dữ liệu. Hãy tải lại danh sách.';
  if (http === 409) {
    if (action === 'register') return 'Email đã được đăng ký.';
    if (action === 'create') return 'MAC đang được sử dụng ở ao khác.';
    return 'Thông tin ao hoặc bo đã thay đổi. Hãy tải lại danh sách.';
  }
  if (http === 422) return action === 'create' || action === 'bind'
    ? 'Kiểm tra lại mã trên bo và thông tin ao.' : 'Kiểm tra lại các thông tin đã nhập.';
  if (http === 429) return 'Bạn thử quá nhiều lần. Vui lòng đợi rồi thử lại.';
  return 'Không thể thực hiện yêu cầu. Vui lòng thử lại.';
}

async function authorized<T>(run: (token: string) => Promise<T>): Promise<T> {
  const original = pair;
  const version = generation;
  if (!original) throw new InvalidData(expired);
  try { return await run(original.accessToken); }
  catch (e) {
    if (status(e) !== 401 || generation !== version) throw e;
    const updated = original === pair ? await renew() : pair;
    if (!updated || generation !== version || updated.role !== original.role) throw e;
    try { return await run(updated.accessToken); }
    catch (retry) {
      if (status(retry) === 401 && version === generation) clear(expired);
      throw retry;
    }
  }
}
function toPond(value: ApiPond): Pond {
  const { id, pondName, pondType, deviceMac } = value ?? {};
  if (!id || !pondName || !pondType || !Object.prototype.hasOwnProperty.call(types, pondType))
    throw new InvalidData('Dữ liệu ao không hợp lệ. Hãy tải lại danh sách.');
  return { id, pondName, pondType, deviceMac, layout: value.layout, sensors: value.sensors };
}
export const listPonds = () => authorized(async token =>
  (await ponds.getPonds(auth(token))).map(toPond));
export const createPond = (pondCreate: PondCreate) => authorized(async token =>
  toPond(await ponds.postPonds({ pondCreate }, auth(token))));
export const editPond = (pondId: string, pondName: string, pondType: Pond['pondType']) =>
  authorized(async token => toPond(await ponds.patchPond({
    pondId, pondUpdate: { pondName, pondType },
  }, auth(token))));
export const bindMac = (pondId: string, deviceMac: string) => authorized(token =>
  ponds.putPondMac({ pondId, putPondMacRequest: { deviceMac } }, auth(token)));
export const unbindMac = (pondId: string, expectedMac: string) => authorized(token =>
  ponds.deleteConfirmedPondMac({ pondId, expectedMac }, auth(token)));

export const dashboardDetails = (pondId: string) => authorized(token =>
  ponds.getPond({ pondId }, { ...auth(token), cache: 'no-store' }));
export const saveDashboard = (pondId: string, widgetCard: WidgetCard[]) => authorized(token =>
  ponds.putPondsLayout({ pondId, widgetCard }, auth(token)));

// Only namespaces local layouts. The service authorizes every read and write.
export function dashboardOwner() {
  try {
    const payload = pair?.accessToken.split('.')[1];
    if (!payload) return;
    const { sub } = JSON.parse(atob(payload.replace(/-/g, '+').replace(/_/g, '/')));
    if (typeof sub === 'string' && sub) return sub;
  } catch { return; }
}

// Preserve generated headers (especially Idempotency-Key) on the initial call and JWT retry.
const iot = new IotDeviceApi(config);
const bearer = (token: string) => async ({ init }: { init: RequestInit }) => {
  const headers = new Headers(init.headers);
  headers.set('Authorization', 'Bearer ' + token);
  return { headers };
};

// On a phone using a LAN development URL, randomUUID may require HTTPS.
function commandKey() {
  if (typeof crypto.randomUUID === 'function') return crypto.randomUUID();
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  return Array.from(bytes, (b, i) => ([4,6,8,10].includes(i) ? '-' : '') +
    b.toString(16).padStart(2,'0')).join('');
}

export function sendRelay(pondId: string, relay: 'PUMP' | 'AERATOR', on: boolean) {
  const idempotencyKey = commandKey();
  return authorized(token => iot.postPondsRelays({
    pondId, relay, idempotencyKey, postPondsRelaysRequest: { on },
  }, bearer(token)));
}

export function changeSensor(pondId: string, channel: SensorChannel, patch: PatchPondsSensorsRequest) {
  const idempotencyKey = commandKey();
  return authorized(token => ponds.patchPondsSensors({
    pondId, channel, idempotencyKey, patchPondsSensorsRequest: patch,
  }, bearer(token)));
}
