#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Certbot --deploy-hook: Đồng bộ chứng chỉ Let's Encrypt sang Kong & Mosquitto
# và tải lại 2 container để dùng ngay chứng chỉ mới (S3-14 AC #4).
#
# Lưu ý kỹ thuật:
#   - Dereference symlink bằng 'cp -L' vì /etc/letsencrypt/live/* là symlink.
#   - Kong (UID 1000) đọc /etc/aquacare/certs/kong/{fullchain.pem,privkey.pem}.
#   - Mosquitto (UID 1883) đọc /etc/aquacare/certs/mosquitto/{ca.crt,server.crt,server.key}.
#     Trong đó ca.crt là kho Root CA hệ thống (chứa ISRG Root X1/X2) để
#     infra/mosquitto/healthcheck.sh xác minh chuỗi chứng chỉ bằng openssl -verify_return_error.
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "${SCRIPT_DIR}/lib-compose-env.sh" ]; then
  # shellcheck source=deploy/vps/scripts/lib-compose-env.sh
  source "${SCRIPT_DIR}/lib-compose-env.sh"
fi

VPS_ENV_FILE="${VPS_ENV_FILE:-/etc/aquacare/vps.env}"
VPS_CERTS_DIR="${VPS_CERTS_DIR:-/etc/aquacare/certs}"
SYSTEM_CA_BUNDLE="${SYSTEM_CA_BUNDLE:-/etc/ssl/certs/ca-certificates.crt}"
LE_LIVE_DIR="${LE_LIVE_DIR:-/etc/letsencrypt/live}"

KONG_CERT_NAME="${KONG_CERT_NAME:-aquacare-web-api}"
MQTT_CERT_NAME="${MQTT_CERT_NAME:-aquacare-mqtt}"

if [ -f "$VPS_ENV_FILE" ]; then
  if declare -F read_dotenv_var >/dev/null 2>&1; then
    ENV_CERTS_DIR="$(read_dotenv_var "$VPS_ENV_FILE" VPS_CERTS_DIR)"
  else
    ENV_CERTS_DIR="$(awk -F= '$1 == "VPS_CERTS_DIR" {sub(/^[^=]*=/, ""); gsub(/\r$/, ""); gsub(/^["\047]|["\047]$/, ""); val=$0} END {print val}' "$VPS_ENV_FILE")"
  fi
  if [ -n "$ENV_CERTS_DIR" ]; then
    VPS_CERTS_DIR="$ENV_CERTS_DIR"
  fi
fi

if [ "$(id -u)" -ne 0 ]; then
  echo "ERROR: sync-certs.sh cần chạy bằng quyền root (sudo hoặc Certbot deploy-hook)." >&2
  exit 1
fi

if [ ! -r "$SYSTEM_CA_BUNDLE" ]; then
  echo "ERROR: Không tìm thấy kho Root CA hệ thống tại ${SYSTEM_CA_BUNDLE}. Cài gói ca-certificates trước." >&2
  exit 1
fi

verify_keypair() {
  local cert_file="$1"
  local key_file="$2"
  local cert_pub key_pub
  cert_pub="$(openssl x509 -in "$cert_file" -pubkey -noout)"
  key_pub="$(openssl pkey -in "$key_file" -pubout)"
  if [ -z "$cert_pub" ] || [ "$cert_pub" != "$key_pub" ]; then
    echo "ERROR: Chứng chỉ (${cert_file}) và khóa bí mật (${key_file}) không khớp!" >&2
    return 1
  fi
}

container_running() {
  local name="$1"
  command -v docker >/dev/null 2>&1 \
    && [ "$(docker inspect -f '{{.State.Running}}' "$name" 2>/dev/null | tr -d '\r' || echo false)" = "true" ]
}

wait_healthy() {
  local name="$1"
  local timeout="${2:-60}"
  local elapsed=0
  local status=""
  while [ "$elapsed" -lt "$timeout" ]; do
    status="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else if .State.Running}}running{{else}}stopped{{end}}' "$name" 2>/dev/null | tr -d '\r' || echo missing)"
    if [ "$status" = "healthy" ] || [ "$status" = "running" ]; then
      echo "OK: ${name} ở trạng thái ${status}."
      return 0
    fi
    if [ "$status" = "stopped" ] || [ "$status" = "missing" ]; then
      echo "ERROR: ${name} đã dừng sau khi tải lại chứng chỉ (trạng thái: ${status})." >&2
      return 1
    fi
    sleep 2
    elapsed=$((elapsed + 2))
  done
  echo "ERROR: ${name} không trở lại trạng thái healthy sau ${timeout}s (hiện tại: ${status})." >&2
  return 1
}

SYNCED_KONG=0
SYNCED_MQTT=0

# 1. Đồng bộ chứng chỉ SAN (WEB_DOMAIN + API_DOMAIN) cho Kong
KONG_SRC="${LE_LIVE_DIR}/${KONG_CERT_NAME}"
if [ -r "${KONG_SRC}/fullchain.pem" ] && [ -r "${KONG_SRC}/privkey.pem" ]; then
  KONG_DST="${VPS_CERTS_DIR}/kong"
  mkdir -p "$KONG_DST"
  chmod 0755 "$KONG_DST"

  TMP_DIR="$(mktemp -d "${KONG_DST}/.sync.XXXXXX")"
  trap 'rm -rf "$TMP_DIR"' EXIT
  cp -L "${KONG_SRC}/fullchain.pem" "${TMP_DIR}/fullchain.pem"
  cp -L "${KONG_SRC}/privkey.pem" "${TMP_DIR}/privkey.pem"
  verify_keypair "${TMP_DIR}/fullchain.pem" "${TMP_DIR}/privkey.pem"

  chown root:1000 "${TMP_DIR}/fullchain.pem" "${TMP_DIR}/privkey.pem"
  chmod 0644 "${TMP_DIR}/fullchain.pem"
  chmod 0640 "${TMP_DIR}/privkey.pem"

  mv -f "${TMP_DIR}/fullchain.pem" "${KONG_DST}/fullchain.pem"
  mv -f "${TMP_DIR}/privkey.pem" "${KONG_DST}/privkey.pem"
  rm -rf "$TMP_DIR"
  trap - EXIT

  KONG_SERIAL="$(openssl x509 -in "${KONG_DST}/fullchain.pem" -noout -serial -enddate | tr '\n' ' ')"
  echo "Đã đồng bộ chứng chỉ Kong (${KONG_DST}): ${KONG_SERIAL}"
  SYNCED_KONG=1
fi

# 2. Đồng bộ chứng chỉ MQTT_DOMAIN cho Mosquitto
MQTT_SRC="${LE_LIVE_DIR}/${MQTT_CERT_NAME}"
if [ -r "${MQTT_SRC}/fullchain.pem" ] && [ -r "${MQTT_SRC}/privkey.pem" ]; then
  MQTT_DST="${VPS_CERTS_DIR}/mosquitto"
  mkdir -p "$MQTT_DST"
  chmod 0755 "$MQTT_DST"

  TMP_DIR="$(mktemp -d "${MQTT_DST}/.sync.XXXXXX")"
  trap 'rm -rf "$TMP_DIR"' EXIT
  cp -L "${MQTT_SRC}/fullchain.pem" "${TMP_DIR}/server.crt"
  cp -L "${MQTT_SRC}/privkey.pem" "${TMP_DIR}/server.key"
  cp -L "$SYSTEM_CA_BUNDLE" "${TMP_DIR}/ca.crt"

  verify_keypair "${TMP_DIR}/server.crt" "${TMP_DIR}/server.key"
  if [ -r "${MQTT_SRC}/chain.pem" ]; then
    openssl verify -CAfile "${TMP_DIR}/ca.crt" -untrusted "${MQTT_SRC}/chain.pem" "${TMP_DIR}/server.crt" >/dev/null
  else
    openssl verify -CAfile "${TMP_DIR}/ca.crt" "${TMP_DIR}/server.crt" >/dev/null
  fi

  chown root:1883 "${TMP_DIR}/ca.crt" "${TMP_DIR}/server.crt" "${TMP_DIR}/server.key"
  chmod 0644 "${TMP_DIR}/ca.crt" "${TMP_DIR}/server.crt"
  chmod 0640 "${TMP_DIR}/server.key"

  rm -f "${MQTT_DST}/ca.key"
  mv -f "${TMP_DIR}/ca.crt" "${MQTT_DST}/ca.crt"
  mv -f "${TMP_DIR}/server.crt" "${MQTT_DST}/server.crt"
  mv -f "${TMP_DIR}/server.key" "${MQTT_DST}/server.key"
  rm -rf "$TMP_DIR"
  trap - EXIT

  MQTT_SERIAL="$(openssl x509 -in "${MQTT_DST}/server.crt" -noout -serial -enddate | tr '\n' ' ')"
  echo "Đã đồng bộ chứng chỉ Mosquitto (${MQTT_DST}): ${MQTT_SERIAL}"
  SYNCED_MQTT=1
fi

if [ "$SYNCED_KONG" -eq 0 ] && [ "$SYNCED_MQTT" -eq 0 ]; then
  echo "ERROR: Không tìm thấy chứng chỉ Let's Encrypt tại ${KONG_SRC} hoặc ${MQTT_SRC}." >&2
  exit 1
fi

# 3. Khởi động lại Kong & Mosquitto nếu container đang chạy để nạp chứng chỉ mới
if [ "$SYNCED_KONG" -eq 1 ] && container_running "aquacare-api-gateway"; then
  echo "Đang khởi động lại aquacare-api-gateway để nạp chứng chỉ mới..."
  docker restart aquacare-api-gateway >/dev/null
  wait_healthy "aquacare-api-gateway" 60
fi

if [ "$SYNCED_MQTT" -eq 1 ] && container_running "aquacare-mqtt-broker"; then
  echo "Đang khởi động lại aquacare-mqtt-broker để nạp chứng chỉ mới..."
  docker restart aquacare-mqtt-broker >/dev/null
  wait_healthy "aquacare-mqtt-broker" 60
fi

echo "OK: Đồng bộ chứng chỉ Let's Encrypt hoàn tất."
