import type { ReactNode } from 'react';
import Swimmers from '../water/Swimmers';
import Wave from '../water/Wave';

/** Dải nước xanh đậm chứa tiêu đề trang, kết thúc bằng mép sóng. */
export default function PageBand({ title, sub, actions, titleId }: {
  title: string; sub?: ReactNode; actions?: ReactNode; titleId?: string;
}) {
  return (
    <div className="band">
      <Swimmers fish={[
        { x: 30, y: 22, size: 46, kind: 'blue', pace: 34, delay: -12, far: true },
        { x: 62, y: 3, size: 70, kind: 'koi', pace: 42, delay: -25 },
        { x: 8, y: 6, size: 40, kind: 'blue', pace: 50, delay: -8, back: true, far: true },
      ]}/>
      <div className="wrap band-row">
        <div><h1 id={titleId}>{title}</h1>{sub && <p>{sub}</p>}</div>
        {actions && <div className="row">{actions}</div>}
      </div>
      <Wave under="var(--mist)" back="#28589c"/>
    </div>
  );
}
