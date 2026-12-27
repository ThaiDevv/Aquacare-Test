import type { ReactNode } from 'react';

const shapes: Record<string, ReactNode> = {
  '/farmer': <><path d="M2 8c3 0 3-3 6-3s3 3 6 3 3-3 8-3M2 14c3 0 3-3 6-3s3 3 6 3 3-3 8-3M2 20c3 0 3-3 6-3s3 3 6 3 3-3 8-3"/></>,
  '/admin': <><path d="m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6z"/><path d="m9 12 2 2 4-4"/></>,
  '/warehouse': <><path d="m3 7 9-4 9 4v10l-9 4-9-4zM3 7l9 4 9-4M12 11v10M7.5 5l9 4"/></>,
  '/installation': <><path d="M14 6a5 5 0 0 0-6 6L3 17a2 2 0 0 0 4 4l5-5a5 5 0 0 0 6-6l-3 3-3-3z"/></>,
  '/maintenance': <><circle cx="12" cy="12" r="3"/><path d="m10 3-1 3-3 1-3 3 2 2-2 2 3 3 3 1 1 3h4l1-3 3-1 3-3-2-2 2-2-3-3-3-1-1-3z"/></>,
  '/support': <><path d="M3 13v-2a9 9 0 0 1 18 0v5a4 4 0 0 1-4 4h-3M3 12h3v6H5a2 2 0 0 1-2-2zM21 12h-3v6h1a2 2 0 0 0 2-2z"/></>,
};
export default function PortalIcon({ path, size = 22 }: { path: string; size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{shapes[path] ?? shapes['/farmer']}</svg>;
}
