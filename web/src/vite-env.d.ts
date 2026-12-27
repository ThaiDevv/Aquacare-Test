/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_KONG_BASE_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}