# Multi-stage non-root Dockerfile for svc-feeding-vision (Python 3.11 + FastAPI)
FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:${PATH}"

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:${PATH}" \
    SERVER_PORT=8084

RUN groupadd --gid 10001 aquacare \
  && useradd --uid 10001 --gid aquacare --no-create-home --shell /usr/sbin/nologin aquacare

WORKDIR /app

# Keep runtime code and virtual environment owned by root:root (read-only for uid 10001)
COPY --from=builder /opt/venv /opt/venv
COPY app ./app
RUN chmod -R a+rX /opt/venv /app/app

USER 10001:10001

EXPOSE 8084

HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=5 \
  CMD python -c "import os, sys, urllib.request; r = urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"SERVER_PORT\", \"8084\")}/health/ready', timeout=3); sys.exit(0 if r.status == 200 else 1)"

ENTRYPOINT ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port \"${SERVER_PORT:-8084}\" --no-access-log"]
