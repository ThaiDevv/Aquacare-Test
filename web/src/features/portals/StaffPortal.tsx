import PageBand from '../../components/common/PageBand';
import Swimmers from '../../components/water/Swimmers';
import type { Portal } from '../../config/portals';
import './portals.css';

/** Khung cổng nhân sự: nêu trình tự công việc theo SRS, chưa có chức năng nghiệp vụ. */
export default function StaffPortal({ portal }: { portal: Portal }) {
  return <>
    <PageBand title={'Cổng ' + portal.name} sub={portal.description}/>
    <div className="wrap page staff">
      <section className="panel" aria-labelledby="jobs-title">
        <h2 id="jobs-title">Công việc của cổng này</h2>
        <ol className="jobs">
          {portal.jobs.map(job => <li key={job.title}><h3>{job.title}</h3><p>{job.detail}</p></li>)}
        </ol>
      </section>
      <aside className="staff-tank">
        <Swimmers bubbles={6} fish={[
          { x: 12, y: 52, size: 120, kind: 'koi', pace: 24, delay: -9 },
          { x: 58, y: 66, size: 78, kind: 'silver', pace: 30, delay: -20, back: true },
          { x: 40, y: 82, size: 58, kind: 'blue', pace: 36, delay: -4, far: true },
        ]}/>
        <h2>Đang xây dựng</h2>
        <p>Các chức năng bên cạnh chưa dùng được. Chúng sẽ lần lượt mở ở những sprint sau.</p>
      </aside>
    </div>
  </>;
}
