import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import Brand from '../../components/common/Brand';
import Swimmers from '../../components/water/Swimmers';
import photo from '../../assets/images/dan-ca-xanh.webp';
import { describe, register, signIn } from './session';
import './login.css';

export default function Login({registerMode, info}: {registerMode: boolean; info: string}) {
  const navigate = useNavigate();
  const location = useLocation();
  const [registered, setRegistered] = useState(Boolean(location.state?.registered));
  const [email, setEmail] = useState<string>(location.state?.registered ?? '');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [visible, setVisible] = useState(false);
  const [busy, setBusy] = useState(false);
  return <main className="access">
    <section className="access-sea">
      <img src={photo} alt="" width="1200" height="1329"/>
      <Swimmers bubbles={7} fish={[
        { x: 20, y: 40, size: 118, kind: 'koi', pace: 26, delay: -8 },
        { x: 62, y: 52, size: 72, kind: 'silver', pace: 33, delay: -19, back: true },
      ]}/>
      <Link className="brand" to="/"><Brand/></Link>
      <p className="access-line">Theo dõi từng ao,<br/>ngay trên một màn hình.</p>
      {/* Mép nước: dọc trên máy tính, ngang trên điện thoại. */}
      <svg className="access-edge" viewBox="0 0 80 1000" preserveAspectRatio="none" aria-hidden="true">
        <path fill="#fff" d="M80 0H46C16 90 14 160 40 250S66 410 40 500S14 660 40 750S66 910 34 1000H80Z"/></svg>
      <svg className="access-edge-flat" viewBox="0 0 1000 60" preserveAspectRatio="none" aria-hidden="true">
        <path fill="#fff" d="M0 26C120 4 220 4 330 26S560 50 670 28S900 4 1000 24V61H0Z"/></svg>
    </section>
    <section className="access-form">
      <h1>{registerMode ? 'Đăng ký người nuôi' : 'Đăng nhập'}</h1>
      {registered && !info ? <p className="notice" role="status">Đã tạo tài khoản. Hãy đăng nhập để quản lý ao.</p>
        : info && <p className="notice" role="status">{info}</p>}
      <form className="form" onSubmit={async event => {
        event.preventDefault();
        if (busy) return;
        const form = new FormData(event.currentTarget);
        setRegistered(false); setError(''); setBusy(true);
        try {
          if (registerMode) {
            const name = String(form.get('name')).trim();
            if (!name) return setError('Vui lòng nhập họ tên.');
            if (!password.trim()) return setError('Mật khẩu không được chỉ chứa khoảng trắng.');
            if (form.get('confirm') !== password) return setError('Hai mật khẩu chưa khớp.');
            await register(email.trim(), password, name);
            navigate('/login', { replace: true, state: {registered: email.trim(), returnTo: location.state?.returnTo} });
          } else await signIn(email.trim(), password);
        } catch (e) { setError(await describe(e, registerMode ? 'register' : 'login')); }
        finally { setBusy(false); }
      }}>
        {registerMode && <label className="field">Họ và tên<input required name="name" maxLength={120} autoComplete="name"/></label>}
        <label className="field">Email<input required type="email" maxLength={254} autoComplete="username" placeholder="ten@example.com" value={email} onChange={e => setEmail(e.target.value)}/></label>
        <div className="field"><label htmlFor="aq-password">Mật khẩu</label>
          <div className="secret"><input id="aq-password" required minLength={8} maxLength={128} type={visible ? "text" : "password"} autoComplete={registerMode ? 'new-password' : 'current-password'} placeholder="Ít nhất 8 ký tự" value={password} onChange={e => setPassword(e.target.value)}/>
            <button type="button" aria-pressed={visible} aria-label={visible ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'} onClick={() => setVisible(!visible)}>{visible ? 'Ẩn' : 'Hiện'}</button>
          </div></div>
        {registerMode && <label className="field">Nhập lại mật khẩu<input required type={visible ? "text" : "password"} name="confirm" maxLength={128} autoComplete="new-password"/></label>}
        {error && <p className="alert" role="alert">{error}</p>}
        <button className="btn btn-primary" disabled={busy}>{busy ? 'Đang xử lý…' : registerMode ? 'Tạo tài khoản' : 'Đăng nhập →'}</button>
      </form>
      {!busy && <Link className="link" state={{returnTo: location.state?.returnTo}} to={registerMode ? '/login' : '/register'}>{registerMode ? 'Quay lại đăng nhập' : 'Chưa có tài khoản? Đăng ký người nuôi'}</Link>}
    </section>
  </main>;
}
