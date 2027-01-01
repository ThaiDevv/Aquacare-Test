import { useState, type CSSProperties } from 'react';
import Fish, { type FishKind } from '../../components/water/Fish';

/**
 * Cổng an toàn cho ăn của FR-FEED-002, hồ sơ FULL: chỉ tổ hợp cả năm điều kiện đều đạt mới được xả.
 * Đây là bản minh họa trên trang chủ, không gửi lệnh nào tới thiết bị.
 */
const conditions = [
  { id: 'temp', label: 'Nhiệt độ nước trong ngưỡng', off: 'nhiệt độ nước đang ra ngoài ngưỡng' },
  { id: 'ph', label: 'Độ pH trong ngưỡng', off: 'độ pH đang ra ngoài ngưỡng' },
  { id: 'pump', label: 'Máy bơm đã nghỉ, mặt nước lặng', off: 'máy bơm vừa chạy, mặt nước chưa lặng' },
  { id: 'window', label: 'Đúng khung giờ, đã nghỉ đủ giữa hai bữa', off: 'chưa tới giờ hoặc chưa nghỉ đủ giữa hai bữa' },
  { id: 'quota', label: 'Còn hạn mức thức ăn trong ngày', off: 'đã hết hạn mức thức ăn hôm nay' },
] as const;
type Id = typeof conditions[number]['id'];

/** Vị trí từng con cá khi tụ lại ăn (near) và khi tản ra (far), theo % mặt ao. Góc tính bằng độ. */
const shoal: { kind: FishKind; size: number; near: [number, number, number]; far: [number, number, number] }[] = [
  { kind: 'koi', size: 104, near: [31, 45, 4], far: [7, 14, -24] },
  { kind: 'silver', size: 88, near: [35, 63, -28], far: [14, 82, 158] },
  { kind: 'blue', size: 82, near: [55, 66, -132], far: [78, 86, 12] },
  { kind: 'koi', size: 84, near: [64, 48, 182], far: [84, 34, -58] },
  { kind: 'silver', size: 92, near: [57, 29, 126], far: [70, 9, -14] },
  { kind: 'blue', size: 76, near: [37, 28, 52], far: [36, 6, 172] },
  { kind: 'silver', size: 70, near: [46, 73, -88], far: [45, 90, 190] },
];
const pellets = [[46, 46], [51, 43], [54, 50], [48, 54], [43, 51], [51, 57], [56, 45], [45, 41]];

export default function FeedingGate() {
  const [ok, setOk] = useState<Record<Id, boolean>>({ temp: true, ph: true, pump: true, window: true, quota: true });
  const failed = conditions.filter(c => !ok[c.id]);
  const open = failed.length === 0;
  return (
    <div className="gate" data-ui>
      <div className="gate-panel">
        <ul>
          {conditions.map(c => (
            <li key={c.id}>
              <button type="button" role="switch" aria-checked={ok[c.id]} className="gate-switch"
                onClick={() => setOk(old => ({ ...old, [c.id]: !old[c.id] }))}>
                <span>{c.label}</span><i aria-hidden="true"/>
              </button>
            </li>
          ))}
        </ul>
        <p className="gate-verdict" role="status" data-open={open}>
          <strong>{open ? 'Được phép cho ăn' : 'Chưa cho ăn'}</strong>
          <span>{open ? 'Cả năm điều kiện đều đạt. Máy nhả thức ăn, cá tụ lại.'
            : 'Vì ' + failed.map(c => c.off).join('; ') + '.'}</span>
        </p>
      </div>
      <div className="gate-pond" data-open={open} aria-hidden="true">
        <span className="gate-ring"/><span className="gate-ring gate-ring-2"/>
        {pellets.map(([x, y], i) => <i key={i} className="pellet"
          style={{ left: x + '%', top: y + '%', transitionDelay: open ? 250 + i * 70 + 'ms' : '0ms' }}/>)}
        {shoal.map((f, i) => {
          const [x, y, turn] = open ? f.near : f.far;
          return <span key={i} className="shoal" style={{ '--sx': x + '%', '--sy': y + '%', '--turn': turn + 'deg', '--lag': i * 45 + 'ms' } as CSSProperties}>
            <span><Fish kind={f.kind} size={f.size}/></span></span>;
        })}
      </div>
    </div>
  );
}
