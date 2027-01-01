#!/usr/bin/env python3
"""Bootstrap an isolated Docker Compose stack for OOP-62 without modifying source files."""

from __future__ import annotations

import argparse
import secrets
import shutil
import subprocess
from pathlib import Path


def copy_lf(src_dir: Path, dst_dir: Path) -> None:
    exts = {".sh", ".conf", ".yml", ".yaml", ".template", ".json", ".sql"}
    shutil.copytree(src_dir, dst_dir)
    for p in dst_dir.rglob("*"):
        if p.is_file() and (p.suffix in exts or p.name.endswith(".template")):
            data = p.read_bytes()
            if b"\r\n" in data:
                p.write_bytes(data.replace(b"\r\n", b"\n"))


def pw(length: int = 20) -> str:
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def bootstrap(source: Path, stack_dir: Path) -> None:
    mounts = stack_dir / "mounts"
    keys = stack_dir / "keys"
    if mounts.exists():
        shutil.rmtree(mounts)
    if keys.exists():
        shutil.rmtree(keys)
    mounts.mkdir(parents=True)
    keys.mkdir(parents=True)

    copy_lf(source / "db" / "init", mounts / "db-init")
    copy_lf(source / "infra" / "kong", mounts / "kong")
    copy_lf(source / "infra" / "rabbitmq", mounts / "rabbitmq")
    copy_lf(source / "infra" / "mosquitto", mounts / "mosquitto")

    subprocess.run([
        "docker", "build", "-t", "aquacare-mosquitto:oop62-pr53", str(mounts / "mosquitto"),
    ], check=True)
    subprocess.run([
        "docker", "run", "--rm", "--entrypoint", "sh",
        "-v", f"{keys}:/out",
        "aquacare-mosquitto:oop62-pr53",
        "-c",
        "openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out /out/jwt_private.pem && "
        "openssl rsa -pubout -in /out/jwt_private.pem -out /out/jwt_public.pem && "
        "chmod 644 /out/jwt_private.pem /out/jwt_public.pem",
    ], check=True)

    env_vars = {
        "POSTGRES_USER": "postgres",
        "POSTGRES_DB": "postgres",
        "POSTGRES_PASSWORD": pw(24),
        "DB_PASSWORD_IDENTITY": pw(20),
        "DB_PASSWORD_POND_CONFIG": pw(20),
        "DB_PASSWORD_IOT_DEVICE": pw(20),
        "DB_PASSWORD_FEEDING_VISION": pw(20),
        "DB_PASSWORD_AI_RAG": pw(20),
        "DB_PASSWORD_COMMERCE_OPS": pw(20),
        "DB_PASSWORD_NOTIFICATION": pw(20),
        "RABBITMQ_DEFAULT_USER": "aquacare",
        "RABBITMQ_DEFAULT_PASS": pw(20),
        "MQTT_USERNAME": "aquacare_iot",
        "MQTT_PASSWORD": pw(20),
        "MQTT_SIM_PASS": pw(20),
        "SEED_USER_PASSWORD": pw(20),
        "CUSTOMER_A_PASS": pw(20),
        "CUSTOMER_B_PASS": pw(20),
    }
    (stack_dir / ".env").write_text(
        "\n".join(f"{k}={v}" for k, v in env_vars.items()) + "\n", encoding="utf-8",
    )

    svc_dir = source.resolve().joinpath("services").as_posix()
    m_dir = mounts.resolve().as_posix()
    k_dir = keys.resolve().as_posix()

    compose = f"""name: aquacare-oop62

services:
  postgres:
    image: pgvector/pgvector:pg15
    container_name: oop62-postgres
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
    volumes:
      - {m_dir}/db-init:/docker-entrypoint-initdb.d:ro
      - oop62-pg-data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d postgres"]
      interval: 4s
      timeout: 3s
      retries: 15
    networks: [oop62-net]

  event-bus:
    image: rabbitmq:3.13-management-alpine
    container_name: oop62-event-bus
    hostname: event-bus
    entrypoint: ["sh", "/usr/local/bin/aquacare-rabbitmq-entrypoint.sh"]
    command: ["rabbitmq-server"]
    environment:
      RABBITMQ_NODENAME: rabbit@event-bus
      RABBITMQ_DEFAULT_USER: ${{RABBITMQ_DEFAULT_USER}}
      RABBITMQ_DEFAULT_PASS: ${{RABBITMQ_DEFAULT_PASS}}
      RABBITMQ_DEFAULT_VHOST: /
    ports:
      - "127.0.0.1:15673:15672"
    volumes:
      - {m_dir}/rabbitmq/docker-entrypoint.sh:/usr/local/bin/aquacare-rabbitmq-entrypoint.sh:ro
      - {m_dir}/rabbitmq/rabbitmq.conf:/etc/rabbitmq/conf.d/20-aquacare.conf:ro
      - {m_dir}/rabbitmq/definitions.json:/etc/rabbitmq/definitions.json:ro
      - oop62-rmq-data:/var/lib/rabbitmq
    healthcheck:
      test: ["CMD-SHELL", "su-exec rabbitmq rabbitmq-diagnostics -q check_running && su-exec rabbitmq rabbitmqctl -q list_exchanges -p / name | grep -qx 'aquacare.events'"]
      interval: 5s
      timeout: 10s
      retries: 12
      start_period: 15s
    networks: [oop62-net]

  mqtt-broker:
    image: aquacare-mosquitto:oop62-pr53
    container_name: oop62-mqtt-broker
    entrypoint: ["sh", "/usr/local/bin/oop62-mosq-entrypoint.sh"]
    environment:
      MQTT_USERNAME: ${{MQTT_USERNAME}}
      MQTT_PASSWORD: ${{MQTT_PASSWORD}}
      MQTT_NODE_ACCOUNTS: A1B2C3D4E5F6:${{MQTT_SIM_PASS}}
    ports:
      - "127.0.0.1:18883:8883"
    volumes:
      - {m_dir}/mosquitto/docker-entrypoint.sh:/usr/local/bin/oop62-mosq-entrypoint.sh:ro
      - {m_dir}/mosquitto/mosquitto.conf:/mosquitto/config/mosquitto.conf:ro
      - {m_dir}/mosquitto/healthcheck.sh:/usr/local/bin/healthcheck.sh:ro
      - oop62-mqtt-data:/mosquitto/data
      - oop62-mqtt-certs:/mosquitto/certs
    healthcheck:
      test: ["CMD", "sh", "/usr/local/bin/healthcheck.sh"]
      interval: 5s
      timeout: 5s
      retries: 10
      start_period: 5s
    networks: [oop62-net]

  svc-identity:
    build:
      context: {svc_dir}
      dockerfile: svc-identity/Dockerfile
    image: aquacare-svc-identity:oop62-pr53
    container_name: oop62-svc-identity
    depends_on:
      postgres: {{ condition: service_healthy }}
      event-bus: {{ condition: service_healthy }}
    environment:
      SERVER_PORT: "8081"
      DB_HOST: postgres
      DB_PORT: "5432"
      DB_NAME: postgres
      DB_SSLMODE: disable
      DB_USER: svc_identity
      DB_PASSWORD: ${{DB_PASSWORD_IDENTITY}}
      FLYWAY_ENABLED: "true"
      FLYWAY_HISTORY_SCHEMA: flyway_admin
      FLYWAY_USER: postgres
      FLYWAY_PASSWORD: ${{POSTGRES_PASSWORD}}
      RABBITMQ_HOST: event-bus
      RABBITMQ_PORT: "5672"
      RABBITMQ_USERNAME: ${{RABBITMQ_DEFAULT_USER}}
      RABBITMQ_PASSWORD: ${{RABBITMQ_DEFAULT_PASS}}
      RABBITMQ_VHOST: /
      JWT_ISSUER: aquacare-identity
      JWT_PRIVATE_KEY_LOCATION: file:/run/keys/jwt_private.pem
      JWT_PUBLIC_KEY_LOCATION: file:/run/keys/jwt_public.pem
      JWT_ALLOW_EPHEMERAL_KEY: "false"
      AUDIT_CONSUMER_ENABLED: "true"
      SEED_USERS_ENABLED: "true"
      SEED_USER_PASSWORD: ${{SEED_USER_PASSWORD}}
      POND_CONFIG_BASE_URL: http://svc-pond-config:8082
    volumes:
      - {k_dir}:/run/keys:ro
    healthcheck:
      test: ["CMD", "curl", "-fsS", "--max-time", "4", "http://127.0.0.1:8081/health/ready"]
      interval: 5s
      timeout: 5s
      retries: 20
      start_period: 15s
    networks: [oop62-net]

  svc-pond-config:
    build:
      context: {svc_dir}
      dockerfile: svc-pond-config/Dockerfile
    image: aquacare-svc-pond-config:oop62-pr53
    container_name: oop62-svc-pond-config
    depends_on:
      postgres: {{ condition: service_healthy }}
      event-bus: {{ condition: service_healthy }}
      svc-identity: {{ condition: service_healthy }}
    environment:
      SERVER_PORT: "8082"
      DB_HOST: postgres
      DB_PORT: "5432"
      DB_NAME: postgres
      DB_SSLMODE: disable
      DB_USER: svc_pond_config
      DB_PASSWORD: ${{DB_PASSWORD_POND_CONFIG}}
      FLYWAY_ENABLED: "true"
      FLYWAY_HISTORY_SCHEMA: flyway_admin
      FLYWAY_USER: postgres
      FLYWAY_PASSWORD: ${{POSTGRES_PASSWORD}}
      RABBITMQ_HOST: event-bus
      RABBITMQ_PORT: "5672"
      RABBITMQ_USERNAME: ${{RABBITMQ_DEFAULT_USER}}
      RABBITMQ_PASSWORD: ${{RABBITMQ_DEFAULT_PASS}}
      RABBITMQ_VHOST: /
      JWT_ISSUER: aquacare-identity
      JWT_PUBLIC_KEY_LOCATION: file:/run/keys/jwt_public.pem
      JWT_JWK_SET_URI: http://svc-identity:8081/.well-known/jwks.json
    volumes:
      - {k_dir}:/run/keys:ro
    healthcheck:
      test: ["CMD", "curl", "-fsS", "--max-time", "4", "http://127.0.0.1:8082/health/ready"]
      interval: 5s
      timeout: 5s
      retries: 20
      start_period: 15s
    networks: [oop62-net]

  svc-iot-device:
    build:
      context: {svc_dir}
      dockerfile: svc-iot-device/Dockerfile
    image: aquacare-svc-iot-device:oop62-pr53
    container_name: oop62-svc-iot-device
    depends_on:
      postgres: {{ condition: service_healthy }}
      event-bus: {{ condition: service_healthy }}
      mqtt-broker: {{ condition: service_healthy }}
      svc-identity: {{ condition: service_healthy }}
    environment:
      SERVER_PORT: "8083"
      DB_HOST: postgres
      DB_PORT: "5432"
      DB_NAME: postgres
      DB_SSLMODE: disable
      DB_USER: svc_iot_device
      DB_PASSWORD: ${{DB_PASSWORD_IOT_DEVICE}}
      FLYWAY_ENABLED: "true"
      FLYWAY_HISTORY_SCHEMA: flyway_admin
      FLYWAY_USER: postgres
      FLYWAY_PASSWORD: ${{POSTGRES_PASSWORD}}
      RABBITMQ_HOST: event-bus
      RABBITMQ_PORT: "5672"
      RABBITMQ_USERNAME: ${{RABBITMQ_DEFAULT_USER}}
      RABBITMQ_PASSWORD: ${{RABBITMQ_DEFAULT_PASS}}
      RABBITMQ_VHOST: /
      MQTT_URL: tcp://mqtt-broker:1883
      MQTT_USERNAME: ${{MQTT_USERNAME}}
      MQTT_PASSWORD: ${{MQTT_PASSWORD}}
      MQTT_CLIENT_ID: oop62-svc-iot-device
      JWT_ISSUER: aquacare-identity
      JWT_PUBLIC_KEY_LOCATION: file:/run/keys/jwt_public.pem
      JWT_JWK_SET_URI: http://svc-identity:8081/.well-known/jwks.json
    volumes:
      - {k_dir}:/run/keys:ro
    healthcheck:
      test: ["CMD", "curl", "-fsS", "--max-time", "4", "http://127.0.0.1:8083/health/ready"]
      interval: 5s
      timeout: 5s
      retries: 20
      start_period: 15s
    networks: [oop62-net]

  api-gateway:
    image: kong:3.8
    container_name: oop62-api-gateway
    entrypoint: ["sh", "/usr/local/bin/aquacare-kong-entrypoint.sh"]
    command: ["kong", "docker-start"]
    depends_on:
      svc-identity: {{ condition: service_healthy }}
      svc-pond-config: {{ condition: service_healthy }}
      svc-iot-device: {{ condition: service_healthy }}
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
      KONG_CORS_ORIGINS: http://localhost:5173,http://127.0.0.1:5173
      KONG_RATE_LIMIT_MINUTE: "600"
      KONG_AUTH_RATE_LIMIT_MINUTE: "120"
      JWT_ISSUER: aquacare-identity
      JWT_PUBLIC_KEY_LOCATION: /run/keys/jwt_public.pem
    ports:
      - "127.0.0.1:18000:8000"
      - "127.0.0.1:18443:8443"
    volumes:
      - {m_dir}/kong/docker-entrypoint.sh:/usr/local/bin/aquacare-kong-entrypoint.sh:ro
      - {m_dir}/kong/kong.yml.template:/etc/kong/kong.yml.template:ro
      - {k_dir}:/run/keys:ro
    healthcheck:
      test: ["CMD", "kong", "health"]
      interval: 5s
      timeout: 5s
      retries: 10
      start_period: 10s
    networks: [oop62-net]

networks:
  oop62-net:
    name: oop62-net
    driver: bridge

volumes:
  oop62-pg-data:
  oop62-rmq-data:
  oop62-mqtt-data:
  oop62-mqtt-certs:
"""
    (stack_dir / "docker-compose.oop62.yml").write_text(compose, encoding="utf-8")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--source", required=True)
    p.add_argument("--stack-dir", required=True)
    args = p.parse_args()
    bootstrap(Path(args.source), Path(args.stack_dir))


if __name__ == "__main__":
    main()
