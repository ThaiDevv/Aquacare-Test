import { existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

export const OOP49_DIR = path.resolve(__dirname, '../..');
export const REPO_ROOT = path.resolve(OOP49_DIR, '../../..');

const LOCAL_FALLBACK_WEB =
  'C:\\Users\\ngnsusinn\\.gemini\\antigravity-cli\\brain\\e11543b0-4bd4-4d65-8cf2-7582c95e018c\\scratch\\oosd-pr38\\web';

export function resolveWebDir(): string {
  const candidates: Array<{ label: string; dir?: string }> = [
    { label: 'OOSD_WEB_DIR', dir: process.env.OOSD_WEB_DIR?.trim() },
    { label: 'AQUACARE_WEB_DIR', dir: process.env.AQUACARE_WEB_DIR?.trim() },
    { label: 'CI source (.qa-ci-source/web)', dir: path.join(REPO_ROOT, '.qa-ci-source', 'web') },
    { label: 'local fallback (oosd-pr38/web)', dir: LOCAL_FALLBACK_WEB },
  ];

  for (const candidate of candidates) {
    if (candidate.dir && existsSync(path.join(candidate.dir, 'package.json'))) {
      return path.resolve(candidate.dir);
    }
  }

  const searched = candidates
    .map((c) => `${c.label}=${c.dir ?? '<unset>'}`)
    .join(', ');
  throw new Error(`Unable to locate oosd web/ directory. Checked: ${searched}`);
}

export function resolveOosdRoot(): string {
  return path.dirname(resolveWebDir());
}
