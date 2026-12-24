import { useState } from 'react';
import { Link, Navigate, useParams } from 'react-router-dom';
import PhCard from './PhCard';
import './pond.css';

const mock = import.meta.env.DEV && import.meta.env.MODE === 'mock';
// Default mapping in svc-iot-device/application.yml. UUIDs remain editable.
const demoId = '11111111-1111-4111-8111-111111111111';
const secondId = '22222222-2222-4222-8222-222222222222';
const uuid = /^[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$/;

export default function PondPage() {
  const { pondId } = useParams();
  if (mock && pondId !== demoId) return <Navigate to={'/farmer/ponds/' + demoId} replace />;
  return <PondSession key={pondId} pondId={pondId} />;
}

function PondSession({ pondId }: { pondId?: string }) {
  const [selectedId, setSelectedId] = useState(pondId ?? '');
  const [session, setSession] = useState(mock ? { id: demoId, token: 'demo' } : null);
  return (
    <section className="pond">
      <div className="pond-nav">
        <Link className="pond-back" to="/farmer">← Cổng Người nuôi</Link>
        {mock && <span className="pond-demo">Dữ liệu mô phỏng</span>}
      </div>
      <div className="pond-heading">
        <h1>{mock ? 'Ao nuôi 01' : 'Theo dõi ao nuôi'}</h1>
        <p>{mock ? 'Giám sát chất lượng nước · 1 mẫu/giây' : session?.id}</p>
      </div>
      {session ? (
        <>
          <PhCard pondId={session.id} token={session.token} />
          {!mock && (
            <button className="pond-change" onClick={() => setSession(null)}>
              Đổi ao hoặc cập nhật token
            </button>
          )}
        </>
      ) : (
        <form className="pond-form" onSubmit={event => {
          event.preventDefault();
          const data = new FormData(event.currentTarget);
          const id = String(data.get('pond')).trim().toLowerCase();
          const token = String(data.get('token')).trim();
          if (uuid.test(id) && token) setSession({ id, token });
        }}>
          <label>Mã ao (UUID)
            <input name="pond" required value={selectedId}
              onChange={event => setSelectedId(event.target.value)} pattern={uuid.source}
              title="Nhập mã UUID của ao" placeholder={demoId} />
          </label>
          {import.meta.env.DEV && (
            <div className="pond-presets" role="group" aria-label="Ao giả lập OOP-6">
              <button type="button" aria-pressed={selectedId === demoId}
                onClick={() => setSelectedId(demoId)}>Ao 01 · A1B2C3D4E5F6</button>
              <button type="button" aria-pressed={selectedId === secondId}
                onClick={() => setSelectedId(secondId)}>Ao 02 · B1B2C3D4E5F6</button>
            </div>
          )}
          <label>Token kết nối
            <input name="token" type="password" autoComplete="off" required pattern="\S+" />
          </label>
          <p>Kết nối qua Kong. Token chỉ được giữ trong bộ nhớ của phiên xem ao.</p>
          <button type="submit">Kết nối với ao</button>
        </form>
      )}
    </section>
  );
}
