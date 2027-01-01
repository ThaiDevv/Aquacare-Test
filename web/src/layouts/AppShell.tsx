import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import Brand from '../components/common/Brand';

/** Khung của các trang sau đăng nhập. Mỗi trang tự đặt PageBand ngay dưới thanh trên cùng. */
export default function AppShell({ home, portalName, onLogout, children }: {
  home: string; portalName: string; onLogout: () => void; children: ReactNode;
}) {
  return (
    <div className="shell">
      <header className="shell-bar">
        <div className="wrap row">
          <Link className="brand" to={home}><Brand/></Link>
          <Link className="shell-portal" to={home}>{portalName}</Link>
          <button className="btn btn-ghost shell-out" onClick={onLogout}>Đăng xuất</button>
        </div>
      </header>
      <main>{children}</main>
    </div>
  );
}
