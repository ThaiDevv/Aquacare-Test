import type { CSSProperties } from 'react';

export type FishKind = 'silver' | 'blue' | 'koi' | 'navy';

const skins: Record<FishKind, { body: string; belly: string; fin: string }> = {
  navy: { body: 'white', belly: 'white', fin: 'white' },
  silver: { body: '#dbe9f8', belly: '#ffffff', fin: '#a9cdf2' },
  blue: { body: '#4f8fd6', belly: '#8fbdec', fin: '#3673bd' },
  koi: { body: '#fff4ea', belly: '#ffffff', fin: '#ffc3a0' },
};

/** Cá nhìn ngang, đầu quay sang phải. Đuôi và vây vẫy riêng bằng CSS (water.css). */
export default function Fish({ kind = 'silver', size = 96, className = '', style }: {
  kind?: FishKind; size?: number; className?: string; style?: CSSProperties;
}) {
  const skin = skins[kind];
  const ink = kind === 'navy' ? 'var(--navy)' : skin.fin;
  return (
    <svg className={'fish ' + className} style={style} width={size} height={size / 2}
      viewBox="0 0 120 60" aria-hidden="true" focusable="false">
      <path className="fish-tail" fill={skin.fin}
        d="M36 30C26 22 16 12 4 9C10 18 12 24 12 30C12 36 10 43 4 52C16 48 26 38 36 30Z"/>
      <path fill={skin.fin} d="M52 15C58 4 76 3 88 14C78 17 64 18 52 15ZM56 45C60 54 70 56 78 47C70 44 63 43 56 45Z"/>
      <path fill={skin.body} d="M116 31C106 15 82 10 62 14C48 17 38 24 30 30C38 37 48 44 62 46C82 50 106 46 116 31Z"/>
      <path fill={skin.belly} d="M114 33C102 38 74 42 38 34C46 41 54 45 62 46C82 50 104 46 114 33Z"/>
      {(kind === 'koi' || kind === 'navy') && <path fill={kind === 'navy' ? ink : 'var(--koi)'}
        d="M60 14.4C70 12.5 78 12.5 84 14C84 22 76 28 68 25C62 23 59 19 60 14.4ZM40 24C46 20 51 19 53 22C55 27 49 32 42 31C38 30 37 27 40 24ZM100 18C105 21 109 24 112 27C107 28 101 27 98 24C97 21 98 19 100 18Z"/>}
      <path fill="none" stroke={ink} strokeWidth="2" strokeLinecap="round" d="M91 20C86 27 86 35 91 41"/>
      <path className="fish-fin" fill={ink} d="M82 33C76 33 68 36 63 43C72 44 80 41 82 33Z"/>
      <circle cx="102" cy="27" r="3.2" fill={kind === 'navy' ? ink : '#0c2140'}/>
      <circle cx="103" cy="26" r="1" fill="#fff"/>
    </svg>
  );
}
