import type { CSSProperties } from 'react';
import Fish, { type FishKind } from './Fish';

export type Swimmer = {
  /** vị trí đứng yên theo chiều ngang và chiều sâu, tính bằng % của vùng nước */
  x: number; y: number;
  size: number; kind?: FishKind;
  /** giây để bơi hết một lượt */
  pace: number; delay?: number; back?: boolean; far?: boolean;
};

/** Đàn cá bơi ngang vùng nước chứa nó. Tắt chuyển động thì cá đứng yên tại x, y. */
export default function Swimmers({ fish, bubbles = 0 }: { fish: Swimmer[]; bubbles?: number }) {
  return (
    <div className="swimmers" aria-hidden="true">
      {fish.map((f, i) => (
        <span key={i} className={'swimmer' + (f.back ? ' swimmer-back' : '') + (f.far ? ' swimmer-far' : '')}
          style={{ '--x': f.x + '%', '--y': f.y + '%', '--pace': f.pace + 's', '--delay': (f.delay ?? 0) + 's' } as CSSProperties}>
          <Fish kind={f.kind} size={f.size}/>
        </span>
      ))}
      {Array.from({ length: bubbles }, (_, i) => (
        <i key={'b' + i} className="bubble" style={{
          left: (11 + i * 37) % 92 + '%', '--rise': 7 + (i * 3) % 6 + 's', '--delay': -i * 1.7 + 's',
          '--d': 5 + (i * 5) % 9 + 'px',
        } as CSSProperties}/>
      ))}
    </div>
  );
}
