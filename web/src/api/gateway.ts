import { env } from '../config/env';

export const REST_API_PREFIX = '/api/v1';

export const REST_API_BASE_URL =
  `${env.kongBaseUrl}${REST_API_PREFIX}`;

function buildGatewayUrl(path: string): URL {
  if (!path.startsWith('/') || path.startsWith('//')) {
    throw new Error('Đường dẫn API không hợp lệ.');
  }

  const url = new URL(path, env.kongBaseUrl);

  if (url.origin !== env.kongBaseUrl) {
    throw new Error(
      'Không được gọi API ngoài Kong Gateway.',
    );
  }

  return url;
}

export function buildRestUrl(path: string): string {
  const url = buildGatewayUrl(path);

  const hasApiPrefix =
    url.pathname === REST_API_PREFIX ||
    url.pathname.startsWith(`${REST_API_PREFIX}/`);

  if (!hasApiPrefix) {
    url.pathname = `${REST_API_PREFIX}${url.pathname}`;
  }

  return url.toString();
}

export function buildWebSocketUrl(path: string): string {
  const url = buildGatewayUrl(path);

  url.protocol =
    url.protocol === 'https:' ? 'wss:' : 'ws:';

  return url.toString();
}