import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';

import './styles/global.css';
import './components/water/water.css';
import './layouts/shell.css';
import Brand from './components/common/Brand';

const container = document.getElementById('root')!;

async function bootstrap() {
  const root = createRoot(container);

  try {
    await import('./config/env');

    const { default: App } = await import('./App');

    root.render(
      <StrictMode>
        <App />
      </StrictMode>,
    );
  } catch (error) {
    const message =
      error instanceof Error
        ? error.message
        : 'Không thể khởi động ứng dụng.';

    console.error('[AquaCare] Startup error:', error);

    root.render(
      <main className="solo">
        <div className="solo-card">
          <span className="brand"><Brand /></span>
          <section className="panel" role="alert">
            <h1>Lỗi khởi động ứng dụng</h1>
            <p className="alert">{message}</p>
            <p>Vui lòng kiểm tra cấu hình môi trường và khởi động lại ứng dụng.</p>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => window.location.reload()}
            >
              Thử lại
            </button>
          </section>
        </div>
      </main>,
    );
  }
}

void bootstrap();
