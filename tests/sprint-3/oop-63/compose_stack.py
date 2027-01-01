"""Quản lý cụm Docker Compose cô lập cho bộ kiểm chứng OOP-63 (OOP-41, Sprint 3).

Sao chép phần mã cần thiết từ --source (bản checkout ngnsusinn/aquacare-oosd ở commit PR #58)
sang thư mục tạm để không bao giờ ghi sửa vào repo nguồn hay đụng chạm các container cũ.
Mọi mật khẩu, khóa RSA JWT và tài khoản MQTT đều được sinh ngẫu nhiên mỗi lượt chạy.
"""

from __future__ import annotations

import json
import os
import secrets
import shutil
import socket
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import urlopen

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def _selinux_suffix(mode: str = "ro") -> str:
    enforce = Path("/sys/fs/selinux/enforce")
    if enforce.exists():
        try:
            if enforce.read_text(encoding="utf-8").strip() == "1":
                return f":{mode},z"
        except OSError:
            pass
    return f":{mode}"


def _pick_free_port(preferred: int) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", preferred))
            return preferred
        except OSError:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]


def _generate_rsa_pair(directory: Path) -> tuple[Path, Path]:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv = directory / "jwt-private.pem"
    pub = directory / "jwt-public.pem"
    priv.write_bytes(
        key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
    pub.write_bytes(
        key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )
    try:
        os.chmod(priv, 0o644)
        os.chmod(pub, 0o644)
    except OSError:
        pass
    return priv, pub


@dataclass
class StackConfig:
    project_name: str
    workdir: str
    compose_file: str
    env_file: str
    base_url: str
    ws_base_url: str
    identity_url: str
    pond_config_url: str
    iot_device_url: str
    pg_host: str
    pg_port: int
    pg_user: str
    pg_password: str
    pg_db: str
    rmq_api_url: str
    rmq_user: str
    rmq_password: str
    mqtt_host: str
    mqtt_port: int
    mqtt_tls_port: int
    mqtt_svc_user: str
    mqtt_svc_password: str
    node_passwords: dict[str, str]
    seed_user_password: str
    monitor_origin: str
    extra: dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> dict[str, Any]:
        return dict(self.__dict__)

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "StackConfig":
        return cls(**data)


def _write_mosquitto_config(path: Path) -> None:
    """Cấu hình Mosquitto giống bản gốc, bổ sung listener loopback 1883 nội bộ để test bắt dây MQTT."""
    content = (
        "persistence true\n"
        "persistence_location /mosquitto/data/\n"
        "log_dest stdout\n"
        "log_type error\n"
        "log_type warning\n"
        "log_type notice\n"
        "per_listener_settings false\n"
        "allow_anonymous false\n"
        "password_file /mosquitto/data/passwd\n"
        "acl_file /mosquitto/data/acl\n"
        "listener 8883\n"
        "protocol mqtt\n"
        "cafile /mosquitto/certs/ca.crt\n"
        "certfile /mosquitto/certs/server.crt\n"
        "keyfile /mosquitto/certs/server.key\n"
        "tls_version tlsv1.2\n"
        "listener 1883\n"
        "protocol mqtt\n"
    )
    path.write_text(content, encoding="utf-8", newline="\n")


def _write_compose_yaml(
    cfg: StackConfig,
    ro_suffix: str,
    build_source_root: Path,
) -> str:
    pg_init = (build_source_root / "db" / "init").as_posix()
    kong_entry = (build_source_root / "infra" / "kong" / "docker-entrypoint.sh").as_posix()
    kong_tmpl = (build_source_root / "infra" / "kong" / "kong.yml.template").as_posix()
    rmq_entry = (build_source_root / "infra" / "rabbitmq" / "docker-entrypoint.sh").as_posix()
    rmq_conf = (build_source_root / "infra" / "rabbitmq" / "rabbitmq.conf").as_posix()
    rmq_defs = (build_source_root / "infra" / "rabbitmq" / "definitions.json").as_posix()
    mosq_ctx = (build_source_root / "infra" / "mosquitto").as_posix()
    mosq_conf = (Path(cfg.workdir) / "mosquitto-oop63.conf").as_posix()
    svc_root = (build_source_root / "services").as_posix()
    jwt_priv = (Path(cfg.workdir) / "jwt-private.pem").as_posix()
    jwt_pub = (Path(cfg.workdir) / "jwt-public.pem").as_posix()

    kong_port = int(cfg.base_url.rsplit(":", 1)[1])
    kong_tls_port = int(cfg.extra["kong_https_port"])
    id_port = int(cfg.identity_url.rsplit(":", 1)[1])
    pc_port = int(cfg.pond_config_url.rsplit(":", 1)[1])
    iot_port = int(cfg.iot_device_url.rsplit(":", 1)[1])
    rmq_port = int(cfg.rmq_api_url.rsplit(":", 1)[1])
    net_name = f"{cfg.project_name}-net"

    return f"""name: {cfg.project_name}

services:
  postgres:
    image: pgvector/pgvector:pg15
    restart: "no"
    security_opt:
      - no-new-privileges:true
    environment:
      POSTGRES_USER: ${{POSTGRES_USER}}
      POSTGRES_DB: ${{POSTGRES_DB}}
      POSTGRES_PASSWORD: ${{POSTGRES_PASSWORD}}
      DATABASE_URL: ""
      DB_PASSWORD_IDENTITY: ${{DB_PASSWORD_IDENTITY}}
      DB_PASSWORD_POND_CONFIG: ${{DB_PASSWORD_POND_CONFIG}}
      DB_PASSWORD_IOT_DEVICE: ${{DB_PASSWORD_IOT_DEVICE}}
      DB_PASSWORD_FEEDING_VISION: ${{DB_PASSWORD_FEEDING_VISION}}
      DB_PASSWORD_AI_RAG: ${{DB_PASSWORD_AI_RAG}}
      DB_PASSWORD_COMMERCE_OPS: ${{DB_PASSWORD_COMMERCE_OPS}}
      DB_PASSWORD_NOTIFICATION: ${{DB_PASSWORD_NOTIFICATION}}
    ports:
      - "127.0.0.1:{cfg.pg_port}:5432"
    volumes:
      - "{pg_init}:/docker-entrypoint-initdb.d{ro_suffix}"
      - postgres-data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U \\"$${{POSTGRES_USER}}\\" -d \\"$${{POSTGRES_DB}}\\""]
      interval: 4s
      timeout: 3s
      retries: 15
      start_period: 8s
    networks:
      - aquacare-net

  event-bus:
    image: rabbitmq:3.13-management-alpine
    hostname: event-bus
    restart: "no"
    entrypoint: ["sh", "/usr/local/bin/aquacare-rabbitmq-entrypoint.sh"]
    command: ["rabbitmq-server"]
    environment:
      RABBITMQ_NODENAME: rabbit@event-bus
      RABBITMQ_DEFAULT_USER: ${{RABBITMQ_DEFAULT_USER}}
      RABBITMQ_DEFAULT_PASS: ${{RABBITMQ_DEFAULT_PASS}}
      RABBITMQ_DEFAULT_VHOST: /
    ports:
      - "127.0.0.1:{rmq_port}:15672"
    volumes:
      - "{rmq_entry}:/usr/local/bin/aquacare-rabbitmq-entrypoint.sh{ro_suffix}"
      - "{rmq_conf}:/etc/rabbitmq/conf.d/20-aquacare.conf{ro_suffix}"
      - "{rmq_defs}:/etc/rabbitmq/definitions.json{ro_suffix}"
      - rabbitmq-data:/var/lib/rabbitmq
    healthcheck:
      test: ["CMD-SHELL", "su-exec rabbitmq rabbitmq-diagnostics -q check_running && su-exec rabbitmq rabbitmqctl -q list_exchanges -p / name | grep -qx 'aquacare.events'"]
      interval: 5s
      timeout: 8s
      retries: 12
      start_period: 15s
    networks:
      - aquacare-net

  mqtt-broker:
    build:
      context: "{mosq_ctx}"
      dockerfile: Dockerfile
    image: {cfg.project_name}-mosquitto:pr58
    restart: "no"
    environment:
      MQTT_USERNAME: ${{MQTT_USERNAME}}
      MQTT_PASSWORD: ${{MQTT_PASSWORD}}
      MQTT_NODE_ACCOUNTS: ${{MQTT_NODE_ACCOUNTS}}
    ports:
      - "127.0.0.1:{cfg.mqtt_port}:1883"
      - "127.0.0.1:{cfg.mqtt_tls_port}:8883"
    volumes:
      - "{mosq_conf}:/mosquitto/config/mosquitto.conf{ro_suffix}"
      - "{mosq_ctx}/healthcheck.sh:/usr/local/bin/healthcheck.sh{ro_suffix}"
      - mosquitto-data:/mosquitto/data
      - mosquitto-certs:/mosquitto/certs
    healthcheck:
      test: ["CMD", "sh", "/usr/local/bin/healthcheck.sh"]
      interval: 5s
      timeout: 5s
      retries: 10
      start_period: 6s
    networks:
      - aquacare-net

  svc-identity:
    build:
      context: "{svc_root}"
      dockerfile: svc-identity/Dockerfile
    image: {cfg.project_name}-svc-identity:pr58
    restart: "no"
    security_opt:
      - no-new-privileges:true
    depends_on:
      postgres:
        condition: service_healthy
      event-bus:
        condition: service_healthy
    environment:
      SERVER_PORT: "8081"
      DB_HOST: postgres
      DB_PORT: "5432"
      DB_NAME: ${{POSTGRES_DB}}
      DB_SSLMODE: disable
      DB_USER: svc_identity
      DB_PASSWORD: ${{DB_PASSWORD_IDENTITY}}
      FLYWAY_ENABLED: "true"
      FLYWAY_HISTORY_SCHEMA: flyway_admin
      FLYWAY_USER: ${{POSTGRES_USER}}
      FLYWAY_PASSWORD: ${{POSTGRES_PASSWORD}}
      RABBITMQ_HOST: event-bus
      RABBITMQ_PORT: "5672"
      RABBITMQ_USERNAME: ${{RABBITMQ_DEFAULT_USER}}
      RABBITMQ_PASSWORD: ${{RABBITMQ_DEFAULT_PASS}}
      RABBITMQ_VHOST: /
      JWT_ISSUER: aquacare-identity
      JWT_PRIVATE_KEY_LOCATION: file:/run/secrets/jwt-private.pem
      JWT_PUBLIC_KEY_LOCATION: file:/run/secrets/jwt-public.pem
      JWT_ALLOW_EPHEMERAL_KEY: "false"
      POND_CONFIG_BASE_URL: http://svc-pond-config:8082
      LOGIN_MAX_FAILED_ATTEMPTS: "20"
      LOGIN_LOCKOUT_SECONDS: "60"
      AUDIT_CONSUMER_ENABLED: "true"
      SEED_USERS_ENABLED: "true"
      SEED_USER_PASSWORD: ${{SEED_USER_PASSWORD}}
      LOG_LEVEL: INFO
      APP_LOG_LEVEL: INFO
    volumes:
      - "{jwt_priv}:/run/secrets/jwt-private.pem{ro_suffix}"
      - "{jwt_pub}:/run/secrets/jwt-public.pem{ro_suffix}"
    ports:
      - "127.0.0.1:{id_port}:8081"
    healthcheck:
      test: ["CMD", "curl", "-fsS", "--max-time", "4", "http://127.0.0.1:8081/health/ready"]
      interval: 5s
      timeout: 5s
      retries: 18
      start_period: 20s
    networks:
      - aquacare-net

  svc-pond-config:
    build:
      context: "{svc_root}"
      dockerfile: svc-pond-config/Dockerfile
    image: {cfg.project_name}-svc-pond-config:pr58
    restart: "no"
    security_opt:
      - no-new-privileges:true
    depends_on:
      postgres:
        condition: service_healthy
      event-bus:
        condition: service_healthy
    environment:
      SERVER_PORT: "8082"
      DB_HOST: postgres
      DB_PORT: "5432"
      DB_NAME: ${{POSTGRES_DB}}
      DB_SSLMODE: disable
      DB_USER: svc_pond_config
      DB_PASSWORD: ${{DB_PASSWORD_POND_CONFIG}}
      FLYWAY_ENABLED: "true"
      FLYWAY_HISTORY_SCHEMA: flyway_admin
      FLYWAY_USER: ${{POSTGRES_USER}}
      FLYWAY_PASSWORD: ${{POSTGRES_PASSWORD}}
      RABBITMQ_HOST: event-bus
      RABBITMQ_PORT: "5672"
      RABBITMQ_USERNAME: ${{RABBITMQ_DEFAULT_USER}}
      RABBITMQ_PASSWORD: ${{RABBITMQ_DEFAULT_PASS}}
      RABBITMQ_VHOST: /
      JWT_ISSUER: aquacare-identity
      JWT_PUBLIC_KEY_LOCATION: file:/run/secrets/jwt-public.pem
      POND_CONFIG_BASE_URL: http://svc-pond-config:8082
      LOG_LEVEL: INFO
      APP_LOG_LEVEL: INFO
    volumes:
      - "{jwt_pub}:/run/secrets/jwt-public.pem{ro_suffix}"
    ports:
      - "127.0.0.1:{pc_port}:8082"
    healthcheck:
      test: ["CMD", "curl", "-fsS", "--max-time", "4", "http://127.0.0.1:8082/health/ready"]
      interval: 5s
      timeout: 5s
      retries: 18
      start_period: 20s
    networks:
      - aquacare-net

  svc-iot-device:
    build:
      context: "{svc_root}"
      dockerfile: svc-iot-device/Dockerfile
    image: {cfg.project_name}-svc-iot-device:pr58
    restart: "no"
    security_opt:
      - no-new-privileges:true
    depends_on:
      postgres:
        condition: service_healthy
      event-bus:
        condition: service_healthy
      mqtt-broker:
        condition: service_healthy
      svc-pond-config:
        condition: service_healthy
    environment:
      SERVER_PORT: "8083"
      DB_HOST: postgres
      DB_PORT: "5432"
      DB_NAME: ${{POSTGRES_DB}}
      DB_SSLMODE: disable
      DB_USER: svc_iot_device
      DB_PASSWORD: ${{DB_PASSWORD_IOT_DEVICE}}
      FLYWAY_ENABLED: "true"
      FLYWAY_HISTORY_SCHEMA: flyway_admin
      FLYWAY_USER: ${{POSTGRES_USER}}
      FLYWAY_PASSWORD: ${{POSTGRES_PASSWORD}}
      RABBITMQ_HOST: event-bus
      RABBITMQ_PORT: "5672"
      RABBITMQ_USERNAME: ${{RABBITMQ_DEFAULT_USER}}
      RABBITMQ_PASSWORD: ${{RABBITMQ_DEFAULT_PASS}}
      RABBITMQ_VHOST: /
      MQTT_URL: tcp://mqtt-broker:1883
      MQTT_USERNAME: ${{MQTT_USERNAME}}
      MQTT_PASSWORD: ${{MQTT_PASSWORD}}
      MQTT_CLIENT_ID: svc-iot-device-oop63
      JWT_ISSUER: aquacare-identity
      JWT_PUBLIC_KEY_LOCATION: file:/run/secrets/jwt-public.pem
      POND_CONFIG_BASE_URL: http://svc-pond-config:8082
      WS_ALLOWED_ORIGIN_PATTERNS: "http://localhost:5173,http://127.0.0.1:5173,{cfg.monitor_origin}"
      HEARTBEAT_OFFLINE_TIMEOUT_SECONDS: "{cfg.extra.get('offline_timeout_seconds', 90)}"
      HEARTBEAT_OFFLINE_CHECK_INTERVAL_MS: "1000"
      COMMAND_ACK_TIMEOUT_MS: "3000"
      COMMAND_TIMEOUT_CHECK_INTERVAL_MS: "100"
      COMMAND_MQTT_PUBLISH_TIMEOUT_MS: "2000"
      LOG_LEVEL: INFO
      APP_LOG_LEVEL: INFO
    volumes:
      - "{jwt_pub}:/run/secrets/jwt-public.pem{ro_suffix}"
    ports:
      - "127.0.0.1:{iot_port}:8083"
    healthcheck:
      test: ["CMD", "curl", "-fsS", "--max-time", "4", "http://127.0.0.1:8083/health/ready"]
      interval: 5s
      timeout: 5s
      retries: 18
      start_period: 20s
    networks:
      - aquacare-net

  api-gateway:
    image: kong:3.8
    restart: "no"
    entrypoint: ["sh", "/usr/local/bin/aquacare-kong-entrypoint.sh"]
    command: ["kong", "docker-start"]
    depends_on:
      svc-identity:
        condition: service_healthy
      svc-pond-config:
        condition: service_healthy
      svc-iot-device:
        condition: service_healthy
    environment:
      KONG_DATABASE: "off"
      KONG_PROXY_LISTEN: "0.0.0.0:8000, 0.0.0.0:8443 ssl"
      KONG_ADMIN_LISTEN: "off"
      KONG_STATUS_LISTEN: "127.0.0.1:8100"
      KONG_PROXY_ACCESS_LOG: /dev/stdout
      KONG_PROXY_ERROR_LOG: /dev/stderr
      KONG_LOG_LEVEL: notice
      KONG_DNS_ORDER: "LAST,A,CNAME"
      KONG_DNS_NOT_FOUND_TTL: "1"
      KONG_DNS_ERROR_TTL: "1"
      KONG_CORS_ORIGINS: "http://localhost:5173,http://127.0.0.1:5173,{cfg.monitor_origin}"
      KONG_RATE_LIMIT_MINUTE: "600"
      KONG_AUTH_RATE_LIMIT_MINUTE: "120"
      JWT_ISSUER: aquacare-identity
      JWT_PUBLIC_KEY_LOCATION: /run/secrets/jwt-public.pem
    ports:
      - "127.0.0.1:{kong_port}:8000"
      - "127.0.0.1:{kong_tls_port}:8443"
    volumes:
      - "{kong_entry}:/usr/local/bin/aquacare-kong-entrypoint.sh{ro_suffix}"
      - "{kong_tmpl}:/etc/kong/kong.yml.template{ro_suffix}"
      - "{jwt_pub}:/run/secrets/jwt-public.pem{ro_suffix}"
    healthcheck:
      test: ["CMD", "kong", "health"]
      interval: 5s
      timeout: 5s
      retries: 12
      start_period: 10s
    networks:
      - aquacare-net

networks:
  aquacare-net:
    name: {net_name}
    driver: bridge

volumes:
  postgres-data:
  rabbitmq-data:
  mosquitto-data:
  mosquitto-certs:
"""


class IsolatedStack:
    """Quản lý vòng đời cụm Compose cô lập OOP-63."""

    def __init__(self, source_dir: Path, project_name: str = "aquacare-oop63") -> None:
        self.source_dir = source_dir.resolve()
        self.project_name = project_name
        self.workdir = Path(tempfile.mkdtemp(prefix="aquacare-oop63-"))
        self.config: StackConfig | None = None

    def _copy_sources(self) -> Path:
        dst = self.workdir / "src"
        for rel in ("db/init", "infra/kong", "infra/rabbitmq", "infra/mosquitto", "services"):
            src_path = self.source_dir / rel
            if not src_path.exists():
                raise FileNotFoundError(f"Thiếu thư mục nguồn bắt buộc: {src_path}")
            target = dst / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src_path, target)
        # Đảm bảo shell scripts dùng LF khi mount vào container Linux từ Windows
        for sh_file in list(dst.rglob("*.sh")) + list(dst.rglob("*.conf")):
            data = sh_file.read_bytes().replace(b"\r\n", b"\n")
            sh_file.write_bytes(data)
        return dst

    def prepare(self, offline_timeout_seconds: int = 90) -> StackConfig:
        src_copy = self._copy_sources()
        _generate_rsa_pair(self.workdir)
        _write_mosquitto_config(self.workdir / "mosquitto-oop63.conf")

        kong_http = _pick_free_port(18000)
        kong_https = _pick_free_port(18443)
        id_port = _pick_free_port(18081)
        pc_port = _pick_free_port(18082)
        iot_port = _pick_free_port(18083)
        pg_port = _pick_free_port(15432)
        rmq_port = _pick_free_port(15672)
        mqtt_port = _pick_free_port(11883)
        mqtt_tls_port = _pick_free_port(18883)
        mon_port = _pick_free_port(18990)

        node_passwords = {
            "A1B2C3D4E5F6": secrets.token_urlsafe(16),
            "B1B2C3D4E5F6": secrets.token_urlsafe(16),
            "AABBCCDDEE03": secrets.token_urlsafe(16),
        }
        cfg = StackConfig(
            project_name=self.project_name,
            workdir=str(self.workdir),
            compose_file=str(self.workdir / "compose.oop63.yml"),
            env_file=str(self.workdir / ".env"),
            base_url=f"http://127.0.0.1:{kong_http}",
            ws_base_url=f"ws://127.0.0.1:{kong_http}",
            identity_url=f"http://127.0.0.1:{id_port}",
            pond_config_url=f"http://127.0.0.1:{pc_port}",
            iot_device_url=f"http://127.0.0.1:{iot_port}",
            pg_host="127.0.0.1",
            pg_port=pg_port,
            pg_user="postgres",
            pg_password=secrets.token_urlsafe(18),
            pg_db="postgres",
            rmq_api_url=f"http://127.0.0.1:{rmq_port}",
            rmq_user="aquacare_qa",
            rmq_password=secrets.token_urlsafe(18),
            mqtt_host="127.0.0.1",
            mqtt_port=mqtt_port,
            mqtt_tls_port=mqtt_tls_port,
            mqtt_svc_user="svc-iot-device",
            mqtt_svc_password=secrets.token_urlsafe(18),
            node_passwords=node_passwords,
            seed_user_password="Qa" + secrets.token_hex(8) + "!",
            monitor_origin=f"http://127.0.0.1:{mon_port}",
            extra={
                "kong_https_port": kong_https,
                "monitor_port": mon_port,
                "offline_timeout_seconds": offline_timeout_seconds,
            },
        )
        node_accounts = ",".join(f"{mac}:{pw}" for mac, pw in node_passwords.items())
        env_lines = [
            f"POSTGRES_USER={cfg.pg_user}",
            f"POSTGRES_DB={cfg.pg_db}",
            f"POSTGRES_PASSWORD={cfg.pg_password}",
            f"DB_PASSWORD_IDENTITY={secrets.token_urlsafe(18)}",
            f"DB_PASSWORD_POND_CONFIG={secrets.token_urlsafe(18)}",
            f"DB_PASSWORD_IOT_DEVICE={secrets.token_urlsafe(18)}",
            f"DB_PASSWORD_FEEDING_VISION={secrets.token_urlsafe(18)}",
            f"DB_PASSWORD_AI_RAG={secrets.token_urlsafe(18)}",
            f"DB_PASSWORD_COMMERCE_OPS={secrets.token_urlsafe(18)}",
            f"DB_PASSWORD_NOTIFICATION={secrets.token_urlsafe(18)}",
            f"RABBITMQ_DEFAULT_USER={cfg.rmq_user}",
            f"RABBITMQ_DEFAULT_PASS={cfg.rmq_password}",
            f"MQTT_USERNAME={cfg.mqtt_svc_user}",
            f"MQTT_PASSWORD={cfg.mqtt_svc_password}",
            f"MQTT_NODE_ACCOUNTS={node_accounts}",
            f"SEED_USER_PASSWORD={cfg.seed_user_password}",
        ]
        Path(cfg.env_file).write_text("\n".join(env_lines) + "\n", encoding="utf-8")
        ro_suffix = _selinux_suffix("ro")
        Path(cfg.compose_file).write_text(
            _write_compose_yaml(cfg, ro_suffix, src_copy), encoding="utf-8"
        )
        self.config = cfg
        return cfg

    def compose_cmd(self, *args: str) -> list[str]:
        assert self.config is not None
        return [
            "docker",
            "compose",
            "-p",
            self.config.project_name,
            "--env-file",
            self.config.env_file,
            "-f",
            self.config.compose_file,
            *args,
        ]

    def up(self) -> None:
        cmd = self.compose_cmd("up", "-d", "--build", "--wait", "--wait-timeout", "240")
        proc = subprocess.run(cmd, text=True, capture_output=True)
        if proc.returncode != 0:
            raise RuntimeError(
                f"Khởi động cụm Compose thất bại (code {proc.returncode}):\n"
                f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
            )
        self.wait_ready()

    def wait_ready(self, timeout_s: int = 120) -> None:
        assert self.config is not None
        deadline = time.monotonic() + timeout_s
        urls = [
            f"{self.config.identity_url}/health/ready",
            f"{self.config.pond_config_url}/health/ready",
            f"{self.config.iot_device_url}/health/ready",
        ]
        while time.monotonic() < deadline:
            ok = True
            for u in urls:
                try:
                    with urlopen(u, timeout=3) as resp:
                        if resp.status != 200:
                            ok = False
                except (URLError, OSError):
                    ok = False
            if ok:
                return
            time.sleep(1.5)
        raise TimeoutError("Một hoặc nhiều service chưa sẵn sàng sau " + str(timeout_s) + "s")

    def restart(self, *services: str) -> None:
        cmd = self.compose_cmd("restart", *services)
        subprocess.run(cmd, check=True, text=True, capture_output=True)
        self.wait_ready(timeout_s=120)

    def logs(self, service: str, tail: int = 200) -> str:
        cmd = self.compose_cmd("logs", "--no-color", "--tail", str(tail), service)
        proc = subprocess.run(cmd, text=True, capture_output=True)
        return (proc.stdout or "") + (proc.stderr or "")

    def ps_table(self) -> str:
        cmd = self.compose_cmd("ps", "--format", "table {{.Name}}\t{{.Service}}\t{{.Status}}\t{{.Ports}}")
        proc = subprocess.run(cmd, text=True, capture_output=True)
        return (proc.stdout or "").strip()

    def save_state(self, path: Path) -> None:
        assert self.config is not None
        path.write_text(json.dumps(self.config.to_json(), indent=2), encoding="utf-8")

    def down(self, remove_workdir: bool = True) -> None:
        if self.config is not None:
            subprocess.run(
                self.compose_cmd("down", "-v", "--remove-orphans"),
                text=True,
                capture_output=True,
            )
        if remove_workdir and self.workdir.exists():
            shutil.rmtree(self.workdir, ignore_errors=True)
