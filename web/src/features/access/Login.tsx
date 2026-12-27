import PortalIcon from '../../components/common/PortalIcon';
import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import PondArt from '../pond/PondArt';
import { describe, register, signIn } from './session';

export default function Login({registerMode, info}: {registerMode: boolean; info: string}) {
  const navigate = useNavigate();
  const location = useLocation();
  const [registered, setRegistered] = useState(Boolean(location.state?.registered));
  const [email, setEmail] = useState<string>(location.state?.registered ?? '');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [visible, setVisible] = useState(false);
  const [busy, setBusy] = useState(false);
  return <div className="aq"><main className="aq-access">
    <section className="aq-sea"><strong className="aq-brand"><span><PortalIcon path="/farmer" size={24}/></span>AquaCare</strong>
      <div><small>QUẢN LÝ AO NUÔI</small><p className="aq-slogan">Theo dõi từng ao,<br/>ngay trên một màn hình.</p></div><PondArt/></section>
    <section className="aq-form">
      <small>AQUACARE / TÀI KHOẢN</small>
      <h1>{registerMode ? 'Đăng ký người nuôi' : 'Đăng nhập'}</h1>
      {registered && !info ? <p role="status">Đã tạo tài khoản. Hãy đăng nhập để quản lý ao.</p>
        : info && <p role="status">{info}</p>}
      <form onSubmit={async event => {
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
        {registerMode && <label>Họ và tên<input required name="name" maxLength={120} autoComplete="name"/></label>}
        <label>Email<input required type="email" maxLength={254} autoComplete="username" placeholder="ten@example.com" value={email} onChange={e => setEmail(e.target.value)}/></label>
        <label htmlFor="aq-password">Mật khẩu</label>
        <div className="aq-pass"><input id="aq-password" required minLength={8} maxLength={128} type={visible ? "text" : "password"} autoComplete={registerMode ? 'new-password' : 'current-password'} placeholder="Ít nhất 8 ký tự" value={password} onChange={e => setPassword(e.target.value)}/>
          <button type="button" aria-pressed={visible} aria-label={visible ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'} onClick={() => setVisible(!visible)}>{visible ? 'Ẩn' : 'Hiện'}</button>
        </div>
        {registerMode && <label>Nhập lại mật khẩu<input required type={visible ? "text" : "password"} name="confirm" maxLength={128} autoComplete="new-password"/></label>}
        {error && <p role="alert">{error}</p>}
        <button className="aq-primary" disabled={busy}>{busy ? 'Đang xử lý…' : registerMode ? 'Tạo tài khoản' : 'Đăng nhập →'}</button>
      </form>
      {!busy && <Link state={{returnTo: location.state?.returnTo}} to={registerMode ? '/login' : '/register'}>{registerMode ? 'Quay lại đăng nhập' : 'Chưa có tài khoản? Đăng ký người nuôi'}</Link>}
    </section>
  </main></div>;
}
