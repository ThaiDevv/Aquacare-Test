import { useEffect, useRef, useState } from 'react';
import type { PatchPondsSensorsRequest, SensorChannelConfig } from '../../api/generated';
import { changeSensor, status } from '../access/session';
import { safety } from '../pond/controls';
import type { Channel } from '../pond/telemetry';
import { labels } from './layout';

type Props = {
  pondId: string; channel: Channel; sensors: SensorChannelConfig[]; bound: boolean;
  close: () => void; saved: (sensor: SensorChannelConfig) => void;
};

export default function SensorDialog({ pondId, channel, sensors, bound, close, saved }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const cancel = useRef<HTMLButtonElement>(null);
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const sensor = sensors.find(s => s.channel === channel);
  const off = sensor?.isSamplingEnabled === false;
  const hidden = !!sensor?.isHidden;
  const profile = safety(channel, sensors);
  const skipped = profile === 'NO_TEMP_NO_PH' ? 'nhiệt độ và pH' : channel === 'PH' ? 'pH' : 'nhiệt độ';
  const hideHelp = 'Chỉ đổi hiển thị. Cảm biến đang bật vẫn đo và ghi dữ liệu.';
  const stopHelp = hidden ? 'Bo ngừng đo sau khi đồng bộ. Thẻ vẫn ẩn.'
    : 'Bo ngừng đo kênh này sau khi đồng bộ. Thẻ vẫn ở trên bảng.';
  useEffect(() => {
    const element = dialog.current!;
    element.showModal();
    return () => element.close();
  }, []);
  useEffect(() => { if (confirm) cancel.current?.focus(); }, [confirm]);

  async function save(patch: PatchPondsSensorsRequest) {
    if (busy) return;
    setBusy(true);
    setError('');
    try {
      const next = await changeSensor(pondId, channel, patch);
      if (next.channel !== channel) throw new Error();
      saved(next);
      close();
    } catch (err) {
      setError(status(err) === 409 ? 'Cấu hình đã thay đổi. Tải lại ao rồi thử lại.'
        : 'Chưa xác nhận được thay đổi. Kiểm tra kết nối và tải lại ao.');
      setBusy(false);
    }
  }
  function sampling() {
    if (!off && (channel === 'PH' || channel === 'TEMP')) {
      setError('');
      setConfirm(true);
    } else void save({ isSamplingEnabled: off });
  }

  return <dialog className="db-dialog" ref={dialog} aria-labelledby="sensor-title"
    aria-describedby={confirm ? 'sensor-warning' : undefined}
    onCancel={event => { event.preventDefault(); if (!busy) close(); }}>
    <h2 id="sensor-title">{confirm ? 'Tắt cảm biến ' + (channel === 'PH' ? 'pH' : 'nhiệt độ') + '?' : labels[channel]}</h2>
    {confirm ? <p id="sensor-warning">Hồ sơ an toàn cho ăn sẽ chuyển sang <strong>{profile}</strong>.
      Hệ thống sẽ không còn kiểm tra {skipped} trước khi xả thức ăn.</p> : <>
      <div className="db-option">
        <button className="btn" disabled={busy} title={hideHelp} aria-describedby="hide-help"
          onClick={() => save({ isHidden: !hidden })}>{hidden ? 'Hiện thẻ' : 'Ẩn thẻ'}</button>
        <p id="hide-help">{hideHelp}</p>
      </div>
      <div className="db-option">
        <button className="btn" disabled={busy || !bound} aria-describedby="sample-help"
          title={off ? 'Cho bo lấy mẫu lại' : stopHelp} onClick={sampling}>{off ? 'Bật cảm biến' : 'Tắt cảm biến'}</button>
        <p id="sample-help">{!bound ? 'Cần gắn bo để thay đổi lấy mẫu.' : off ?
          'Bo sẽ đo lại sau khi đồng bộ.' : stopHelp}</p>
      </div>
    </>}
    {error && <p role="alert">{error}</p>}
    <div className="db-actions">
      {busy && <span role="status">Đang lưu…</span>}
      <button className="btn" ref={cancel} disabled={busy} onClick={close}>{confirm ? 'Hủy' : 'Đóng'}</button>
      {confirm && <button className="btn btn-primary" disabled={busy}
        onClick={() => save({ isSamplingEnabled: false, confirmSafetyProfileChange: true })}>Xác nhận tắt</button>}
    </div>
  </dialog>;
}
