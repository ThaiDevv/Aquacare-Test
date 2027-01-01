import NotFoundPage from '../pages/NotFoundPage';
import Brand from '../components/common/Brand';
import Fish from '../components/water/Fish';
import PageBand from '../components/common/PageBand';
import AppShell from '../layouts/AppShell';
import { useEffect, useState, useSyncExternalStore } from 'react';
import { BrowserRouter, Link, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { portals } from '../config/portals';
import { homes, permitted } from '../features/access/model';
import { current, notice, subscribe, logout, restore, canRestore } from '../features/access/session';
import Login from '../features/access/Login';
import Ponds from '../features/access/Ponds';
import PondPage from '../features/pond/PondPage';
import HomePage from '../features/home/HomePage';
import StaffPortal from '../features/portals/StaffPortal';

function pondIdFrom(path: string) {
  const segment = path.split('/')[3];
  if (!segment) return undefined;
  try { return decodeURIComponent(segment); }
  catch { return segment; }
}

function Workspace() {
  const [ready, setReady] = useState(false);
  const user = useSyncExternalStore(subscribe, current);
  const info = useSyncExternalStore(subscribe, notice);
  const { pathname, state } = useLocation();
  const path = pathname.replace(/\/+$/, '') || '/';
  useEffect(() => { void restore().finally(() => setReady(true)); }, []);
  if (!ready) return <main className="solo"><div className="solo-wait">
    <Fish kind="koi" size={92}/><p role="status">Đang kiểm tra phiên…</p></div></main>;
  if (!user && canRestore()) return <main className="solo"><div className="solo-card">
    <span className="brand"><Brand/></span>
    <section className="panel">
      <h1>Chưa mở lại được phiên</h1>
      <p className="alert" role="alert">{info}</p>
      <div className="row">
        <button className="btn btn-primary" onClick={() => {
          setReady(false);
          void restore().finally(() => setReady(true));
        }}>Thử lại</button>
        <button className="btn" onClick={() => void logout()}>Về trang đăng nhập</button>
      </div>
    </section></div></main>;
  if (!user && path === '/') return <HomePage info={info}/>;
  if (!user) return path === '/login' || path === '/register'
    ? <Login key={path} registerMode={path === '/register'} info={info}/>
    : <Navigate replace to="/login" state={{returnTo: path}}/>;
  const home = homes[user.role];
  if (['/', '/login', '/register'].includes(path)) {
    const target = state?.returnTo;
    const allowed = typeof target === 'string' && permitted(user.role, target)
      && !/[?#\\]/.test(target) && !/\/{1,2}\.{1,2}$/.test(target);
    return <Navigate replace to={allowed ? target : home}/>;
  }
  const found = Object.keys(homes).some(role => permitted(role as keyof typeof homes, path));
  const portal = portals.find(item => item.path === home)!;
  return <AppShell home={home} portalName={portal.name} onLogout={() => void logout()}>
    {info && <div className="wrap"><p className="notice shell-info" role="status">{info}</p></div>}
    {!found ? <NotFoundPage/> : !permitted(user.role, path)
      ? <><PageBand title="Không có quyền truy cập"/>
        <div className="wrap page"><section className="panel lost">
          <p role="alert">Tài khoản {portal.name} không thể mở trang này.</p>
          <Link className="btn btn-primary" to={home}>Về cổng {portal.name} →</Link></section></div></>
      : user.role === 'CUSTOMER' ? <Ponds id={pondIdFrom(path)}/>
      : <StaffPortal portal={portal}/>}
  </AppShell>;
}
export default function AppRouter() {
  return <BrowserRouter>
    {import.meta.env.DEV && import.meta.env.MODE === 'mock'
      ? <Routes><Route path="/farmer/ponds/:pondId?" element={<PondPage/>}/><Route path="*" element={<Navigate replace to="/farmer/ponds"/>}/></Routes>
      : <Workspace/>}
  </BrowserRouter>;
}
