import { useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import Brand from '../../components/common/Brand';
import Swimmers from '../../components/water/Swimmers';
import Wave from '../../components/water/Wave';
import hero from '../../assets/images/dan-ca-bac.webp';
import heroTall from '../../assets/images/dan-ca-bac-doc.webp';
import pond from '../../assets/images/ao-thuong-pham.webp';
import nursery from '../../assets/images/be-uom-giong.webp';
import koi from '../../assets/images/be-ca-canh.webp';
import ras from '../../assets/images/he-thong-ras.webp';
import FeedingGate from './FeedingGate';
import { credits } from './credits';
import './home.css';

const probes = [
  { name: 'Mực nước', value: '82', unit: '%', note: 'Biết sớm khi ao cạn hoặc sắp tràn.' },
  { name: 'Nhiệt độ', value: '28,4', unit: '°C', note: 'Trời trở lạnh, cá ăn ít đi.' },
  { name: 'Độ pH', value: '7,42', unit: 'pH', note: 'Từ 0 đến 14, càng gần 7 càng trung tính.' },
  { name: 'TDS', value: '351', unit: 'ppm', note: 'Tổng chất rắn hòa tan trong nước.' },
];

const models = [
  { photo: pond, w: 1500, h: 1000, name: 'Ao thương phẩm', text: 'Lắp đủ bốn cảm biến, camera và máy cho ăn tự động.', alt: 'Ao nuôi rộng có giàn quạt nước đang nổi giữa mặt ao' },
  { photo: nursery, w: 1100, h: 825, name: 'Bể ươm giống', text: 'Chỉ cần pH và nhiệt độ. Cổng không dùng thì tắt trên web.', alt: 'Hai dãy bể ươm tròn xếp dọc nhà trại' },
  { photo: ras, w: 1100, h: 622, name: 'Hệ thống tuần hoàn RAS', text: 'Theo dõi cả bốn chỉ số suốt ngày đêm.', alt: 'Các bể tròn màu xanh nối ống nước tuần hoàn trong nhà' },
  { photo: koi, w: 1100, h: 773, name: 'Bể cá cảnh', text: 'Màn hình gọn, chỉ hiện những số bạn muốn xem.', alt: 'Một con koi vàng nhô lên từ làn nước tối' },
];

const questions = [
  { q: 'Mất WiFi thì có mất số liệu không?', a: 'Không. Bo mạch tự lưu số đo khi rớt mạng, thiết kế cho tối đa 72 giờ, rồi gửi bù khi có mạng trở lại.' },
  { q: 'Cổng cảm biến bỏ trống có báo động giả không?', a: 'Không, nếu bạn tắt cảm biến đó trên web. Tắt nghĩa là bo ngừng đo cổng ấy. Còn “ẩn thẻ” chỉ giấu số trên màn hình, bo vẫn đo và vẫn cảnh báo.' },
  { q: 'Máy cho ăn có tự xả quá tay không?', a: 'Thức ăn được nhả từng đợt ngắn. Cá tản ra hoặc thức ăn còn dư dưới đáy thì máy dừng sớm. Mỗi ngày có một hạn mức do bạn đặt.' },
  { q: 'Tôi không biết lập trình thì dùng được không?', a: 'Được. Bật tắt cảm biến và chỉnh ngưỡng cảnh báo đều làm trên web, bằng điện thoại hoặc máy tính, không phải nạp lại bo mạch.' },
];

export default function HomePage({ info }: { info: string }) {
  const page = useRef<HTMLDivElement>(null);
  // Mỗi phần hiện dần một lần khi cuộn tới. Không có IntersectionObserver thì hiện hết.
  useEffect(() => {
    const parts = page.current!.querySelectorAll('[data-rise]');
    if (!('IntersectionObserver' in window)) { parts.forEach(el => el.classList.add('risen')); return; }
    const seen = new IntersectionObserver(entries => entries.forEach(entry => {
      if (!entry.isIntersecting) return;
      entry.target.classList.add('risen');
      seen.unobserve(entry.target);
    }), { rootMargin: '0px 0px -8% 0px' });
    parts.forEach(el => seen.observe(el));
    return () => seen.disconnect();
  }, []);

  return <div className="home" ref={page}>
    <header className="hero">
      <picture>
        <source media="(max-width:640px)" srcSet={heroTall}/>
        <img className="hero-photo" src={hero} alt="Đàn cá bạc bơi trong làn nước xanh đậm" width="1920" height="1280"/>
      </picture>
      <nav className="wrap hero-nav" aria-label="Điều hướng chính">
        <Link className="brand" to="/"><Brand/></Link>
        <a href="#nuoc">Theo dõi nước</a>
        <a href="#cho-an">Cho ăn</a>
        <a href="#mo-hinh">Mô hình nuôi</a>
        <a href="#hoi-dap">Hỏi đáp</a>
        <Link className="btn btn-white" to="/login">Đăng nhập</Link>
      </nav>
      <div className="wrap hero-text">
        {info && <p className="notice" role="status">{info}</p>}
        <h1>Trông ao cá từ xa</h1>
        <p>AquaCare đo nước trong ao, báo khi có điều bất thường và chỉ cho cá ăn khi nước an toàn.</p>
        <Link className="btn btn-white btn-big" to="/register">Tạo tài khoản</Link>
      </div>
      <Wave under="#fff" back="#ffffff59" className="hero-wave"/>
    </header>

    <main>
      <section id="nuoc" className="water" aria-labelledby="nuoc-title">
        <div className="wrap split" data-rise>
          <h2 id="nuoc-title">Bốn chỉ số, <b>một mặt ao</b></h2>
          <p>Đầu dò nằm trong nước, số hiện trên điện thoại. Số vượt ngưỡng bạn đặt thì AquaCare nhắn ngay, qua web hoặc email.</p>
        </div>
        <Wave under="var(--navy)" back="var(--foam)"/>
        <div className="depth">
          <Swimmers bubbles={12} fish={[
            { x: 6, y: 26, size: 150, kind: 'koi', pace: 30, delay: -11 },
            { x: 70, y: 48, size: 104, kind: 'silver', pace: 38, delay: -24, back: true },
            { x: 40, y: 66, size: 84, kind: 'blue', pace: 44, delay: -6, far: true },
            { x: 84, y: 12, size: 62, kind: 'blue', pace: 52, delay: -33, far: true },
          ]}/>
          <dl className="wrap probes">
            {probes.map(p => <div key={p.name} className="probe" data-rise>
              <i aria-hidden="true"/>
              <dt>{p.name}</dt>
              <dd><strong>{p.value}</strong> {p.unit}</dd>
              <dd className="probe-note">{p.note}</dd>
            </div>)}
          </dl>
          <p className="wrap probes-foot">Số liệu minh họa.</p>
        </div>
      </section>

      <section id="cho-an" className="feeding" aria-labelledby="cho-an-title">
        <div className="wrap">
          <div className="split" data-rise>
            <h2 id="cho-an-title">Đủ năm điều{'\u00a0'}kiện <b>mới cho ăn</b></h2>
            <p>Trước mỗi lần nhả thức ăn, AquaCare kiểm tra năm điều. Thử tắt một điều xem đàn cá phản ứng ra sao.</p>
          </div>
          <div data-rise><FeedingGate/></div>
        </div>
      </section>

      <section id="mo-hinh" className="models" aria-labelledby="mo-hinh-title">
        <div className="wrap">
          <h2 id="mo-hinh-title" data-rise>Một bộ thiết bị, <b>bốn kiểu nuôi</b></h2>
          <ul>
            {models.map(m => <li key={m.name} data-rise>
              <figure>
                <div className="model-photo"><img src={m.photo} alt={m.alt} width={m.w} height={m.h} loading="lazy"/></div>
                <figcaption><h3>{m.name}</h3><p>{m.text}</p></figcaption>
              </figure>
            </li>)}
          </ul>
        </div>
      </section>

      <section id="hoi-dap" className="wrap questions" aria-labelledby="hoi-dap-title">
        <h2 id="hoi-dap-title" data-rise>Người nuôi <b>hay hỏi</b></h2>
        <div>
          {questions.map((item, i) => <details key={item.q} open={i === 0} data-rise>
            <summary>{item.q}</summary><p>{item.a}</p>
          </details>)}
        </div>
      </section>
    </main>

    <footer className="close">
      <Wave under="var(--navy)" back="var(--foam)"/>
      <div className="close-water">
        <div className="close-main">
        <Swimmers bubbles={9} fish={[
          { x: 40, y: 10, size: 170, kind: 'koi', pace: 32, delay: -17 },
          { x: 76, y: 48, size: 110, kind: 'silver', pace: 40, delay: -8, back: true },
          { x: 52, y: 62, size: 76, kind: 'blue', pace: 48, delay: -30, far: true },
        ]}/>
        <div className="wrap" data-rise>
          <h2>Bắt đầu với <b>ao đầu tiên</b></h2>
          <p>Tạo tài khoản, đặt tên cho ao, rồi nhập mã MAC in trên nhãn bo mạch.</p>
          <div className="row">
            <Link className="btn btn-white btn-big" to="/register">Tạo tài khoản</Link>
            <Link className="btn btn-ghost btn-big" to="/login">Đăng nhập</Link>
          </div>
        </div>
        </div>
        <div className="wrap foot">
          <span className="brand"><Brand/></span>
          <details className="credits"><summary>Nguồn ảnh</summary>
            <ul>{credits.map(c => <li key={c.url}><a href={c.url}>{c.title}</a>, {c.author}, <a href={c.terms}>{c.licence}</a></li>)}</ul>
            <p>Ảnh từ Wikimedia Commons, đã thu nhỏ. Hai ảnh đàn cá được chỉnh sang tông xanh.</p>
          </details>
        </div>
      </div>
    </footer>
  </div>;
}
