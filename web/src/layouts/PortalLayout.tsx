import { useState } from 'react';
import { Link, matchPath, NavLink, Outlet, useLocation } from 'react-router-dom';
import { portals } from '../config/portals';
import PortalIcon from '../components/common/PortalIcon';

export default function PortalLayout() {
  const [menuOpen, setMenuOpen] = useState(false);
  const { pathname } = useLocation();
  const active = portals.find((portal) =>
    matchPath(portal.path, pathname) ||
    (portal.path === '/farmer' && matchPath('/farmer/ponds/:pondId?', pathname)),
  );
  return (
    <div className="app-shell">
      <header className="app-header">
        <NavLink to="/" className="mobile-brand" onClick={() => setMenuOpen(false)}><span className="brand-symbol"><PortalIcon path="/farmer" /></span><strong>AquaCare</strong></NavLink>
        <div className="breadcrumb"><span>Không gian làm việc</span><span aria-hidden="true"> / </span><strong>{active?.name ?? 'Không tìm thấy trang'}</strong></div>
        <div className="header-meta"><span className="sprint-label"><span className="status-dot"/> Sprint 1</span><span className="header-avatar" aria-hidden="true">AC</span></div>
        <button type="button" className="menu-toggle" aria-label={menuOpen ? 'Đóng menu' : 'Mở menu'} aria-expanded={menuOpen} aria-controls="portal-navigation" onClick={() => setMenuOpen(v => !v)}>{menuOpen ? '✕' : '☰'}</button>
      </header>
      <aside id="portal-navigation" className={`sidebar ${menuOpen ? 'sidebar-open' : ''}`}>
        <NavLink to="/" className="brand" onClick={() => setMenuOpen(false)}><span className="brand-symbol"><PortalIcon path="/farmer" size={26}/></span><span className="brand-text"><strong>AquaCare</strong><small>AQUACULTURE PLATFORM</small></span></NavLink>
        <div className="workspace"><span className="workspace-icon">AC</span><div><strong>AquaCare Workspace</strong><small>Không gian phát triển</small></div></div>
        <p className="sidebar-heading">CỔNG CHỨC NĂNG</p>
        <nav aria-label="Điều hướng các cổng">
          {portals.map((portal) => {
            const isActive = active?.path === portal.path;

            return (
              <Link
                key={portal.path}
                to={portal.path}
                className={`nav-link ${isActive ? 'nav-link-active' : ''
                  }`}
                aria-current={isActive ? 'page' : undefined}
                onClick={() => setMenuOpen(false)}
              >
                <PortalIcon path={portal.path} />

                <span>{portal.name}</span>

                <span
                  className="nav-arrow"
                  aria-hidden="true"
                >
                  ›
                </span>
              </Link>
            );
          })}
        </nav>
        <div className="sidebar-footer"><span className="status-dot"/> Phiên bản nền tảng · Sprint 1</div>
      </aside>
      <div className="app-body"><main className="main-content"><Outlet/></main><footer className="app-footer"><span>© AquaCare · OOSD</span><span>IoT &amp; Computer Vision Platform</span></footer></div>
    </div>
  );
}
