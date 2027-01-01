import { Fragment, useId } from 'react';
import Swimmers, { type Swimmer } from '../../components/water/Swimmers';
import Wave from '../../components/water/Wave';
import type { SensorChannelConfig } from '../../api/generated';
import type { usePondLive } from '../pond/usePondPh';
import { channels, type Channel } from '../pond/telemetry';
import { title, code, type Card } from './layout';

const formats: Record<Channel, [number,string]> = {
  PH: [2,'pH'], TEMP: [1,'°C'], TDS: [0,'ppm'], LEVEL: [1,'%'],
};
const paths: Record<string,string> = {
  PH: 'M12 2C10 6 4 11 4 14a8 8 0 0 0 16 0C20 11 14 6 12 2ZM8 14q0 3 3 4',
  TEMP: 'M9 13V5a3 3 0 0 1 6 0v8a5 5 0 1 1-6 0ZM12 9v9m6-12h3m-3 4h2',
  TDS: 'M8 3h8m-6 0v7L4 19q-1 2 2 2h12q3 0 2-2l-6-9V3M8 14h8m-5 3h.2',
  LEVEL: 'M2 10q3-3 7 0t7 0q3-3 6 0M2 15q3-3 7 0t7 0q3-3 6 0M2 20q3-3 7 0t7 0q3-3 6 0M12 2v4m-3-3 3 3 3-3',
  CONNECTION: 'M2 8q10-9 20 0M5 12q7-7 14 0M8 16q4-4 8 0m-4 4h.1',
  PUMP: 'M5 8h9a6 6 0 0 1 0 12H5zM9 8V4h10v4M2 12h3m-3 4h3m9-5a3 3 0 1 0 .1 0',
  AERATOR: 'M2 19q3-3 7 0t7 0q3-3 6 0M8 10a3 3 0 1 0 .1 0M16 3a4 4 0 1 0 .1 0',
};
const indicators = {
  running: 'M12 10a2 2 0 1 0 .01 0M12 7V2a7 7 0 0 1 6 5ZM17 12h5a7 7 0 0 1-5 6ZM12 17v5a7 7 0 0 1-6-5ZM7 12H2a7 7 0 0 1 5-6Z',
  stopped: 'M6 6h12v12H6Z',
  busy: 'M12 3a9 9 0 1 1-9 9',
  warning: 'M12 3 2 21h20ZM12 10v4m0 3v.2',
  off: 'M3 3l18 18M9 3a9 9 0 0 1 12 12M5 6a9 9 0 0 0 13 13',
  sync: 'M3 10a9 9 0 0 1 16-4l2 3m0-5v5h-5M21 14a9 9 0 0 1-16 4l-2-3m0 5v-5h5',
};

function Indicator({ kind }: { kind: keyof typeof indicators }) {
  return <svg className="db-indicator" data-kind-icon={kind} width="18" height="18" viewBox="0 0 24 24"
    fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d={indicators[kind]}/>
  </svg>;
}

const clock = new Intl.DateTimeFormat('vi-VN', {
  timeZone: 'Asia/Ho_Chi_Minh', hour:'2-digit', minute:'2-digit', second:'2-digit',
});
const states = {
  connecting: 'Đang kết nối', lost: 'Mất kết nối', denied: 'Không có quyền',
  waiting: 'Chờ dữ liệu', online: 'Chưa có mẫu mới', stale: 'Chưa có mẫu mới', badPond: 'Mã ao không hợp lệ',
};

type Props = {
  pendingChannels: Channel[];
  editing: boolean; configure?: (channel: Channel) => void;
  card: Card; live: ReturnType<typeof usePondLive>; mac?: string; sensors?: SensorChannelConfig[];
};

// The illustration is decorative. Only the text and badges convey live readings.
const shoal: Swimmer[] = [
  { kind:'navy', size:106, x:47, y:33, pace:15, delay:-7.8 },
  { kind:'navy', size:55, x:68, y:12, pace:15, delay:-11.7 },
  { kind:'navy', size:68, x:29, y:68, pace:15, delay:-8.3, back:true },
];

function Waterline({ level }: { level: boolean }) {
  return <div className="db-waterline" aria-hidden="true">
    <div className="db-pond">
      {level ? <>
        <Wave under="var(--navy)" className="db-surface"/>
        <svg className="db-probe" viewBox="0 0 120 160" fill="none" stroke="white" strokeWidth="1.6">
          <path d="M60 -20V85"/><rect x="53" y="79" width="14" height="34" rx="7" fill="white"/>
          <path d="M56 103h8m-8 4h8" stroke="var(--navy)"/>
          <ellipse cx="60" cy="126" rx="25" ry="5"/><ellipse cx="60" cy="126" rx="43" ry="11"/>
        </svg>
      </> : <>
        <Swimmers fish={shoal} bubbles={9}/>
        <svg className="db-reeds" viewBox="0 0 110 120" fill="white">
          <path d="M94 120C43 57 98 40 67 1C108 26 68 68 94 120M81 120C71 69 33 101 19 46C15 90 51 78 81 120M92 120C111 92 89 68 110 51C77 64 105 91 92 120"/>
          <path d="M86 120Q86 64 37 19M71 120Q49 98 8 101" fill="none" stroke="white" strokeWidth="2"/>
        </svg>
      </>}
      <svg className="db-shore" viewBox="0 0 200 180" preserveAspectRatio="none" fill="none">
        <path fill="white" d="M-1 -1H195C52 31 150 145 -1 182Z"/>
        {[0, 1, 2].map(i => <path key={i} stroke="currentColor" strokeWidth="1.2"
          d={`M0 180C${130-i*11} 139 ${47-i*17} 19 ${177-i*22} -1`}/>)}
      </svg>
    </div>
  </div>;
}

export default function Tile({ card, live, mac, sensors, configure, editing, pendingChannels }: Props) {
  const description = useId();
  const key = code(card);
  const heading = <h4><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.8" aria-hidden="true"><path d={paths[key]}/></svg>{title(card)}</h4>;
  const status = !mac ? 'Chưa gắn bo' : live.online === false ? 'Offline'
    : live.online ? 'Online' : live.connection === 'online' ? 'Đang nhận mẫu' : states[live.connection];
  if (key === 'CONNECTION') return <div className="db-content db-link">
    <div className="db-current" aria-hidden="true">
      <Swimmers fish={[{ kind:'navy', size:65, x:32, y:4, pace:13, delay:-6.5 }]}/>
      <svg className="db-waves" viewBox="0 0 320 84" preserveAspectRatio="none" fill="none" stroke="currentColor">
        {[0, 10, 20, 30, 40].map(y => <path key={y} transform={'translate(0 '+y+')'}
          d="M0 20q40 -23 80 0t80 0t80 0t80 0"/>)}
      </svg>
    </div>
    {heading}
    <strong><i aria-hidden="true" className={mac && live.online ? 'db-on' : ''}/>{status}</strong>
    <small>{live.lastHeartbeatAt != null && mac ? 'Liên lạc cuối lúc ' + clock.format(live.lastHeartbeatAt) : 'Chưa liên lạc'}</small>
  </div>;
  if (key === 'PUMP' || key === 'AERATOR') {
    const { on, busy, error } = live.controls[key];
    const unavailable = !mac ? 'Chưa gắn bo' : live.online === false ? 'Bo offline · Không thể gửi lệnh'
      : !live.online || on === undefined ? 'Chờ trạng thái bo' : '';
    const message = unavailable || (busy ? 'Đang chuyển…' : error || (on ? 'Đang chạy' : 'Đang dừng'));
    const icon = unavailable ? 'off' : busy ? 'busy' : error ? 'warning' : on ? 'running' : 'stopped';
    const retry = !editing && !unavailable && !busy && error === 'Không phản hồi';
    return <div className="db-content db-switch">
      {heading}
      <button type="button" role="switch" aria-label={title(card)} aria-checked={on ?? false}
        data-unknown={on === undefined} aria-describedby={description} aria-busy={!!busy}
        disabled={editing || !!busy || !!unavailable} onClick={() => live.toggle?.(key)}><span/></button>
      <small id={description} role="status">
        <span className="db-state"><Indicator kind={icon}/>{message}</span>
        {retry && <span className="db-retry">Nhấn công tắc để thử lại</span>}
      </small>
    </div>;
  }
  const channel = channels.find(c => c === key);
  if (!channel) return <div className="db-content">{heading}<small>Thẻ chưa được hỗ trợ</small></div>;
  const sensor = sensors?.find(s => s.channel === key);
  const menu = configure && sensor ? <button className="db-configure" type="button" aria-haspopup="dialog"
    aria-label={'Cài đặt ' + title(card)} title="Ẩn thẻ hoặc bật, tắt cảm biến"
    onClick={() => configure(channel)}>•••</button> : null;
  const head = <div className="db-sensor-head">{heading}{menu}</div>;
  const waiting = pendingChannels.includes(channel);
  if (sensor?.isSamplingEnabled === false || waiting || (editing && sensor?.isHidden)) {
    return <div className="db-content db-reading">
      {head}
      <b className="db-state">
        {waiting ? <Indicator kind="sync"/> : !sensor?.isSamplingEnabled && <Indicator kind="off"/>}
        {sensor?.isHidden ? 'Thẻ ẩn' : sensor?.isSamplingEnabled === false ? waiting ? 'Đang tắt' : 'Đã tắt' : 'Đang bật'}
      </b>
      <small role="status">{waiting ? 'Chờ đồng bộ (Pending Sync)' : sensor?.isSamplingEnabled === false ? 'Ngừng lấy mẫu' : 'Vẫn lấy mẫu'}</small>
    </div>;
  }
  const sample = mac && live.online !== false ? live.samples[channel] : undefined;
  const [digits, unit] = formats[channel];
  const range = sensor?.threshold;
  const value = sample?.value;
  const direction = value != null && range && value < range.min ? 'low'
    : value != null && range && value > range.max ? 'high' : undefined;
  const label = direction === 'low' ? 'Dưới ngưỡng' : direction === 'high' ? 'Trên ngưỡng' :
    range ? 'Trong ngưỡng' : 'Đã nhận';
  const fault = value === null;
  const state = fault ? ' db-fault' : direction ? ' db-warning' : '';
  return <div className={'db-content db-reading' + state}>
    {head}
    {card.w > 1 && value != null && <Waterline level={key === 'LEVEL'}/>}
    {value != null ? <strong><span className="db-number">{value.toFixed(digits)}</span> <span className="db-unit">{unit}</span></strong>
      : <b>{fault ? 'Lỗi đầu dò' : !mac || live.online === false ? status : states[live.connection]}</b>}
    {range && !fault && (card.h > 1 || (card.w > 1 && value != null)) &&
      <div className={'db-range' + (card.h === 1 ? ' db-wide-range' : '')}>
        Ngưỡng <span>{range.min} – {range.max} {unit}</span>
      </div>}
    {sample && <small>
      {fault ? <span className="db-code">{sample.faultCode
        ? sample.faultCode.split('_').map((part,i) => <Fragment key={i}>{i > 0 && <>_<wbr/></>}{part}</Fragment>)
        : 'Mẫu không hợp lệ'}</span>
        : <span className="db-label" data-level={direction}>{label}</span>}
      <time dateTime={sample.recordedAt} title={sample.recordedAt}>{clock.format(Date.parse(sample.recordedAt))}</time>
    </small>}
  </div>;
}
