import { Link } from 'react-router-dom';
import { portals } from '../../config/portals';
import PortalIcon from './PortalIcon';

interface PortalPageProps {
  title: string;
  description: string;
  portalPath: string;
}

export default function PortalPage({
  title,
  description,
  portalPath,
}: PortalPageProps) {
  return (
    <section className="portal-page">
      {/* Page heading */}
      <div className="page-heading">
        <span className="eyebrow">
          TỔNG QUAN KHÔNG GIAN
        </span>

        <h1>{title}</h1>

        <p>{description}</p>
      </div>

      {/* Hero card */}
      <div className="hero-card">
        <div className="hero-content">
          <span className="hero-kicker">
            <span className="status-dot" />
            {' '}AQUACARE / SPRINT 1
          </span>

          <h2>{title}</h2>

          <p>
            {description} Một không gian thống nhất cho các
            chức năng sẽ được triển khai trong những sprint
            tiếp theo.
          </p>

          {portalPath === '/farmer' ? (
            <Link className="pond-link" to="/farmer/ponds">
              Theo dõi pH ao nuôi →
            </Link>
          ) : (
            <span className="hero-tag">Khung ứng dụng</span>
          )}
        </div>

        <div className="hero-art" aria-hidden="true">
          <svg viewBox="0 0 300 200" fill="none">
            <circle
              cx="190"
              cy="100"
              r="83"
              stroke="currentColor"
              opacity=".25"
            />

            <circle
              cx="190"
              cy="100"
              r="65"
              stroke="currentColor"
              opacity=".4"
            />

            <circle
              cx="190"
              cy="100"
              r="47"
              stroke="currentColor"
              opacity=".6"
            />

            <path
              d="M0 130Q50 90 100 130T200 130T300 130M0 160Q50 120 100 160T200 160T300 160M0 190Q50 150 100 190T200 190T300 190"
              stroke="currentColor"
              opacity=".3"
              strokeWidth="2"
            />
          </svg>

          <span className="hero-icon">
            <PortalIcon path={portalPath} size={52} />
          </span>
        </div>
      </div>

      {/* Portal section heading */}
      <div className="section-heading">
        <div>
          <h2>Cổng chức năng</h2>

          <p>
            Điều hướng đến không gian làm việc khác.
          </p>
        </div>

        <span className="count-label">06 cổng</span>
      </div>

      {/* Portal navigation cards */}
      <div className="portal-grid">
        {portals.map((portal) => {
          const isActive = portal.path === portalPath;

          return (
            <Link
              key={portal.path}
              to={portal.path}
              className={`portal-tile ${
                isActive ? 'portal-tile-active' : ''
              }`}
              aria-current={isActive ? 'page' : undefined}
            >
              <span className="tile-icon">
                <PortalIcon path={portal.path} />
              </span>

              <div className="tile-body">
                <h3>{portal.name}</h3>

                <p>{portal.description}</p>

                <span className="tile-link">
                  {isActive ? 'Đang mở' : 'Mở cổng'}

                  {' '}

                  <span aria-hidden="true">
                    {isActive ? '•' : '↗'}
                  </span>
                </span>
              </div>
            </Link>
          );
        })}
      </div>

      {/* Foundation information */}
      <div className="foundation-note">
        <span className="note-icon" aria-hidden="true">
          i
        </span>

        <div>
          <strong>Thông tin phiên bản</strong>

          <p>
            Hiện tại là khung giao diện Sprint 1. Các chức
            năng nghiệp vụ và phân quyền chưa được triển khai.
          </p>
        </div>
      </div>
    </section>
  );
}