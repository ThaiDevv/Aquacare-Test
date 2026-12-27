import path from 'node:path';
import { defineConfig } from 'vitest/config';
import { REPO_ROOT, resolveWebDir } from './src/utils/webSource';

const webDir = resolveWebDir();

export default defineConfig({
  resolve: {
    alias: {
      '@oosd-web': path.join(webDir, 'src'),
    },
  },
  server: {
    fs: {
      allow: [REPO_ROOT, webDir],
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    include: ['tests/unit/**/*.spec.ts'],
    clearMocks: true,
    restoreMocks: true,
  },
});
