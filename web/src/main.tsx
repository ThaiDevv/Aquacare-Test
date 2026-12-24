import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';

import './styles/global.css';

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
      <main className="startup-error">
        <section
          className="startup-error-card"
          role="alert"
        >
          <div className="startup-error-icon">!</div>

          <span className="startup-error-label">
            AQUACARE / CONFIGURATION
          </span>

          <h1>Lỗi khởi động ứng dụng</h1>

          <p>{message}</p>

          <div className="startup-error-help">
            Vui lòng kiểm tra cấu hình môi trường
            và khởi động lại ứng dụng.
          </div>

          <button
            type="button"
            onClick={() => window.location.reload()}
          >
            Thử lại
          </button>
        </section>
      </main>,
    );
  }
}

void bootstrap();