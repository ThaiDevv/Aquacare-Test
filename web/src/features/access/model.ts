export const homes = {
  CUSTOMER: '/farmer', ADMIN: '/admin', WAREHOUSE: '/warehouse',
  DELIVERY: '/installation', MAINTENANCE: '/maintenance', SUPPORT: '/support',
} as const;
export type Role = keyof typeof homes;
export const types = {
  ORNAMENTAL: 'Bể cá cảnh', NURSERY: 'Bể ươm giống',
  COMMERCIAL: 'Ao thương phẩm', RAS: 'Hệ thống RAS',
};
export type Pond = {
  id: string; pondName: string; pondType: keyof typeof types;
  deviceMac?: string;
  layout?: import('../../api/generated').WidgetCard[];
  sensors?: import('../../api/generated').SensorChannelConfig[];
};
export function permitted(role: Role, path: string) {
  return path === homes[role] || (role === 'CUSTOMER' && /^\/farmer\/ponds(\/[^/]+)?$/.test(path));
}
export function macOf(raw: string) {
  const mac = raw.trim().toUpperCase();
  if (/^[0-9A-F]{12}$/.test(mac)) return mac.match(/../g)!.join(':');
  if (/^([0-9A-F]{2}:){5}[0-9A-F]{2}$/.test(mac)) return mac;
  throw Error('MAC cần 12 ký tự từ 0–9 hoặc A–F, ví dụ A1:B2:C3:D4:E5:F8.');
}
export function knownRole(value: unknown): value is Role {
  return typeof value === 'string' && Object.prototype.hasOwnProperty.call(homes, value);
}
// Login and refresh issue fresh JWTs. Both timestamps use the server clock.
export function renewalDelay(token: string, now = Date.now()) {
  const fallback = 14 * 60_000;
  try {
    const payload = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
    const { exp, iat } = JSON.parse(atob(payload));
    if (!Number.isFinite(exp)) return fallback;
    const ttl = Number.isFinite(iat) ? (exp - iat) * 1000 : exp * 1000 - now;
    if (!Number.isFinite(ttl) || ttl <= 0) return fallback;
    const delay = ttl - Math.min(30_000, ttl / 4);
    return Math.min(2_147_483_647, Math.max(10_000, delay));
  } catch {
    return fallback;
  }
}
