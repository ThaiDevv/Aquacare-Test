import { Link } from 'react-router-dom';
import Fish from '../components/water/Fish';
import PageBand from '../components/common/PageBand';

export default function NotFoundPage() {
  return <>
    <PageBand title="Không tìm thấy trang" sub="Lỗi 404"/>
    <div className="wrap page">
      <section className="panel lost">
        <Fish kind="koi" size={150}/>
        <p>Đường dẫn bạn truy cập không tồn tại trong hệ thống AquaCare.</p>
        <Link to="/" className="btn btn-primary">Về trang chủ</Link>
      </section>
    </div>
  </>;
}
