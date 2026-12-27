import { memo } from 'react';

// Top view. Tail and pectoral fins pivot independently of the body.
function Koi({ accent }: { accent: string }) {
  return (
    <g fill="#fff9e9">
      <g className="koi-tail">
        <path opacity=".86" d="M139 3Q154 -15 184 -15Q176 -4 159 6Q173 10 179 29Q153 23 139 10Z" />
        <path stroke="#76b7b5" strokeWidth=".9" fill="none" d="M146 6L177 -12M146 5L170 -4M146 7L173 24M146 6L170 15" />
      </g>
      <g className="koi-fin" opacity=".82">
        <path d="M37 -14Q43 -39 67 -34Q73 -28 56 -14M32 16Q41 42 61 39Q69 32 54 18" />
        <path stroke="#71abaa" fill="none" d="M42 18L56 36M45 18L59 33M47 -14L60 -32M50 -13L64 -29"/>
      </g>
      <path d="M0 0C1 -15 25 -23 54 -21C98 -18 115 3 146 3L145 10C118 11 88 25 48 24C23 23 0 14 0 0Z"/>
      <path fill={accent} d="M6 -4Q8 -15 27 -16Q39 -13 34 -4T23 10Q10 13 6 -4ZM45 -21Q63 -22 76 -17Q69 -10 81 -6Q92 -2 79 7Q71 12 59 4Q46 4 51 -6Z
        M39 10Q48 3 54 15L68 23Q52 26 33 22ZM96 -10Q105 -6 111 -4L118 11L97 17Q87 10 97 4Q104 1 96 -10ZM128 2L140 3L135 11L124 12Z"/>
      <path d="M11 13Q56 31 114 9L143 8Q91 23 56 24Q26 24 11 13" fill="#095365" opacity=".18"/>
      <path d="M53 0Q74 -6 108 5Q73 7 53 0" fill="#fff" opacity=".64"/>
      <path stroke="#d0a783" strokeWidth="1.1" fill="none" d="M3 -5Q-4 -6 -5 -1M4 6Q-2 10 -6 7"/>
      <circle cx="14" cy="-12" r="2.2" fill="#0c3645"/>
      <circle cx="13" cy="12" r="2.2" fill="#0c3645"/>
    </g>
  );
}

export default memo(function PondArt() {
  return (
    <svg viewBox="0 0 420 240" className="pond-art" fill="none" aria-hidden="true">
      <g stroke="#affff2" opacity=".29" className="pond-ripples">
        {[30, 42, 63, 93, 130].map(r => <circle key={r} cx="332" cy="18" r={r} />)}
      </g>
      <g fill="#124655" opacity=".24">
        <path d="M45 239Q112 208 174 212T343 164T472 184V460H-80Z"/>
        <path d="M152 256Q196 224 271 228T435 191V460H-10Z"/>
      </g>
      <g stroke="#affff2" opacity=".36">
        {[0, 9, 21].map(y =>
          <path key={y} transform={'translate(0 ' + y + ')'} d="M51 248 C115 183 196 256 318 176 Q382 136 469 164" />)}
      </g>
      <g className="koi-main">
        <g transform="translate(130 65) rotate(21) scale(1.15)">
          <Koi accent="#fc7942" />
        </g>
      </g>
      <g className="koi-small">
        <g transform="translate(86 117) rotate(32) scale(.65)">
          <Koi accent="#efb343" />
        </g>
      </g>
      <g className="pond-bubbles" stroke="#d7fff9" opacity=".55">
        <circle cx="100" cy="51" r="5"/><circle cx="86" cy="38" r="2"/>
        <circle cx="74" cy="112" r="3"/><circle cx="338" cy="82" r="4"/>
      </g>
    </svg>
  );
});
