function getKongBaseUrl(): string {
  const runtimeValue =
    typeof window !== 'undefined'
      ? window.__AQUACARE_CONFIG__?.VITE_KONG_BASE_URL?.trim()
      : undefined;
  const value = runtimeValue || import.meta.env.VITE_KONG_BASE_URL?.trim();

  if (!value) {
    throw new Error(
      'Thiếu biến môi trường VITE_KONG_BASE_URL. ' +
      'Hãy tạo file .env.local từ .env.example.',
    );
  }

  let url: URL;

  try {
    url = new URL(value);
  } catch {
    throw new Error(
      'VITE_KONG_BASE_URL không phải địa chỉ URL hợp lệ.',
    );
  }

  if (url.protocol !== 'http:' && url.protocol !== 'https:') {
    throw new Error(
      'VITE_KONG_BASE_URL phải sử dụng HTTP hoặc HTTPS.',
    );
  }

  if (
    url.username ||
    url.password ||
    url.search ||
    url.hash ||
    url.pathname !== '/'
  ) {
    throw new Error(
      'VITE_KONG_BASE_URL phải là địa chỉ gốc của Kong Gateway.',
    );
  }

  return url.origin;
}

export const env = Object.freeze({
  kongBaseUrl: getKongBaseUrl(),
});