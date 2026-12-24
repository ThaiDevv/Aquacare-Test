import { Link } from 'react-router-dom';

export default function NotFoundPage() {
  return (
    <section className="not-found">
      <span className="error-code">404</span>

      <h1>Không tìm thấy trang</h1>

      <p>
        Đường dẫn bạn truy cập không tồn tại trong hệ thống AquaCare.
      </p>

      <Link to="/farmer" className="primary-button">
        Về trang chủ
      </Link>
    </section>
  );
}