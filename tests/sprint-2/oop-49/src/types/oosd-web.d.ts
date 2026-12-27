declare module '@oosd-web/features/access/model' {
  export const homes: {
    readonly CUSTOMER: '/farmer';
    readonly ADMIN: '/admin';
    readonly WAREHOUSE: '/warehouse';
    readonly DELIVERY: '/installation';
    readonly MAINTENANCE: '/maintenance';
    readonly SUPPORT: '/support';
  };
  export type Role = keyof typeof homes;
  export const types: {
    readonly ORNAMENTAL: string;
    readonly NURSERY: string;
    readonly COMMERCIAL: string;
    readonly RAS: string;
  };
  export type Pond = {
    id: string;
    pondName: string;
    pondType: keyof typeof types;
    deviceMac?: string;
  };
  export function permitted(role: Role, path: string): boolean;
  export function macOf(raw: string): string;
  export function knownRole(value: unknown): value is Role;
  export function renewalDelay(token: string, now?: number): number;
}

declare module '@oosd-web/config/env' {
  export const env: Readonly<{ kongBaseUrl: string }>;
}

declare module '@oosd-web/api/gateway' {
  export const REST_API_PREFIX: string;
  export const REST_API_BASE_URL: string;
  export function buildRestUrl(path: string): string;
  export function buildWebSocketUrl(path: string): string;
}

declare module '@oosd-web/features/pond/telemetry' {
  export type Reading = {
    recordedAt: string;
    ph: number | null;
    faultCode: string | null;
  };
  export function readPh(raw: unknown, pondId: string, expectedMac?: string): Reading | null;
}

declare module '@oosd-web/features/pond/usePondPh' {
  export function readStatus(
    raw: unknown,
    pondId: string,
    mac?: string,
  ): 'UNBOUND' | 'ONLINE' | 'OFFLINE' | undefined;
}
