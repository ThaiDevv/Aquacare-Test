import './pond.css';
import { usePondPh } from './usePondPh';
import PondArt from './PondArt';

const labels = {
  connecting: 'Đang kết nối',
  online: 'Đã kết nối',
  waiting: 'Đang chờ dữ liệu',
  stale: 'Chưa có mẫu mới',
  badPond: 'Mã ao không hợp lệ',
  lost: 'Mất kết nối',
  denied: 'Không có quyền truy cập',
};

const hints = {
  connecting: 'Đang mở kết nối qua cổng dữ liệu…',
  waiting: 'Đã mở WebSocket. Đang chờ mẫu pH…',
  stale: 'Chưa nhận được pH trong 12 giây qua.',
  badPond: 'Kiểm tra lại UUID của ao.',
  online: 'pH phải là số từ 0 đến 14.',
  lost: 'Đang tự kết nối lại…',
  denied: 'Kiểm tra mã ao và token.',
};

const clock = new Intl.DateTimeFormat('vi-VN', {
  hour: '2-digit', minute: '2-digit', second: '2-digit',
  day: '2-digit', month: '2-digit', year: 'numeric', timeZone: 'Asia/Ho_Chi_Minh',
});

export default function PhCard({ pondId, token, mac }: { pondId: string; token?: string; mac?: string }) {
  const { connection, sample, lastMeasuredAt } = usePondPh(pondId, token, mac);
  const value = sample?.ph;
  const fault = value === null;
  const display = value?.toFixed(2);

  return (
    <article className="ph-card" aria-labelledby="ph-heading" data-state={fault ? 'fault' : connection}>
      <div className="ph-head">
        <h2 id="ph-heading">
          <svg width="23" height="25" viewBox="0 0 24 26" fill="none" aria-hidden="true">
            <path d="M12 2C10 6 3 12 3 16a9 9 0 0 0 18 0C21 12 14 6 12 2Z" fill="#cdf6ee" stroke="#087f83" strokeWidth="1.8"/>
            <path d="M7 16q0 4 5 5" stroke="#087f83" strokeWidth="2" strokeLinecap="round"/>
          </svg>
          Độ pH
        </h2>
        <span role="status" className={'ph-badge ' + connection}>{labels[connection]}</span>
      </div>

      <div className="ph-water">
        <PondArt />
        {value != null ? (
          <div className="ph-number"><strong key={display}>{display}</strong> pH</div>
        ) : (
          <div className={fault ? 'ph-error' : 'ph-notice'} role={fault ? 'alert' : undefined}>
            <svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor"
              strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              {connection === 'lost' ? (
                <path d="M2 2l20 20M2 9q2-2 5-3M11 5q6 0 11 4M5 13q3-3 6-3M16 11l3 2M9 17q3-3 6 0M12 21h.01"/>
              ) : (
                <><circle cx="12" cy="12" r="10"/><path d="M12 7v6M12 17h.01"/></>
              )}
            </svg>
            <strong>{fault ? 'Lỗi đầu dò' : labels[connection]}</strong>
            <p>{sample?.faultCode ? 'Mã lỗi pH · ' + sample.faultCode : hints[connection]}</p>
          </div>
        )}
      </div>

      <div className="ph-scale" aria-hidden="true">
        <div>{value != null && <i style={{ left: (value / 14) * 100 + '%' }} />}</div>
        <span>0 · Axit</span><span>7 · Trung tính</span><span>Kiềm · 14</span>
      </div>
      <div className="ph-time">
        <span>
          <svg width="17" height="17" viewBox="0 0 20 20" fill="none" stroke="currentColor"
            strokeWidth="1.5" strokeLinecap="round" aria-hidden="true">
            <circle cx="10" cy="10" r="8"/><path d="M10 5v5l3 2"/>
          </svg>
          {value == null ? 'Mẫu hợp lệ gần nhất' : 'Thời điểm đo'} (GMT+7)
        </span>
        {lastMeasuredAt ? (
          <time dateTime={lastMeasuredAt}>{clock.format(new Date(lastMeasuredAt))}</time>
        ) : 'Chưa có dữ liệu'}
      </div>
    </article>
  );
}
