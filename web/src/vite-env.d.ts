/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_KONG_BASE_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}

interface Window {
  readonly __AQUACARE_CONFIG__?: {
    readonly VITE_KONG_BASE_URL?: string;
  };
}