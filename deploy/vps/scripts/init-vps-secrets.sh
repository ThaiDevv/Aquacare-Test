#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Khởi tạo bí mật, cặp khóa JWT RS256 và file .env trên VPS (ngoài Git)
# Chạy 1 lần trên VPS Ubuntu:
#   sudo ./deploy/vps/scripts/init-vps-secrets.sh \
#     --web-domain app.mydomain.com \
#     --api-domain api.mydomain.com \
#     --mqtt-domain mqtt.mydomain.com \
#     --email admin@mydomain.com
# =============================================================================

STATE_DIR="${VPS_STATE_DIR:-/etc/aquacare}"
WEBROOT_DIR="${VPS_CERTBOT_WEBROOT:-/var/www/certbot}"
WEB_DOMAIN=""
API_DOMAIN=""
MQTT_DOMAIN=""
CERTBOT_EMAIL=""
NODE_MACS="A1B2C3D4E5F6"
IMAGE_REGISTRY="ghcr.io/ngnsusinn"
IMAGE_TAG="latest"
FORCE=0

require_opt_arg() {
  local opt="$1"
  local argc="$2"
  if [ "$argc" -lt 2 ]; then
    echo "ERROR: Thiếu giá trị cho tham số ${opt}." >&2
    exit 1
  fi
}

while [ $# -gt 0 ]; do
  case "$1" in
    --web-domain) require_opt_arg "$1" "$#"; WEB_DOMAIN="$2"; shift 2 ;;
    --api-domain) require_opt_arg "$1" "$#"; API_DOMAIN="$2"; shift 2 ;;
    --mqtt-domain) require_opt_arg "$1" "$#"; MQTT_DOMAIN="$2"; shift 2 ;;
    --email) require_opt_arg "$1" "$#"; CERTBOT_EMAIL="$2"; shift 2 ;;
    --node-macs) require_opt_arg "$1" "$#"; NODE_MACS="$2"; shift 2 ;;
    --registry) require_opt_arg "$1" "$#"; IMAGE_REGISTRY="$2"; shift 2 ;;
    --image-tag) require_opt_arg "$1" "$#"; IMAGE_TAG="$2"; shift 2 ;;
    --state-dir) require_opt_arg "$1" "$#"; STATE_DIR="$2"; shift 2 ;;
    --force) FORCE=1; shift ;;
    -h|--help)
      cat <<EOF
Cách dùng:
  sudo $0 \\
    --web-domain app.<ten-mien> \\
    --api-domain api.<ten-mien> \\
    --mqtt-domain mqtt.<ten-mien> \\
    --email <email-letsencrypt> \\
    [--node-macs A1B2C3D4E5F6,B1B2C3D4E5F6] \\
    [--registry ghcr.io/ngnsusinn] \\
    [--image-tag latest] \\
    [--state-dir /etc/aquacare] \\
    [--force]
EOF
      exit 0
      ;;
    *)
      echo "ERROR: Tham số không hợp lệ: $1" >&2
      exit 1
      ;;
  esac
done

if [ "$(id -u)" -ne 0 ]; then
  echo "ERROR: Hãy chạy script bằng quyền root (sudo) để thiết lập quyền 0600/0640 và UID container." >&2
  exit 1
fi

for req in WEB_DOMAIN API_DOMAIN MQTT_DOMAIN CERTBOT_EMAIL; do
  if [ -z "${!req}" ]; then
    echo "ERROR: Thiếu tham số bắt buộc cho ${req}. Chạy '$0 --help' để xem hướng dẫn." >&2
    exit 1
  fi
done

if ! command -v openssl >/dev/null 2>&1; then
  echo "ERROR: Chưa cài openssl. Chạy: sudo apt-get update && sudo apt-get install -y openssl" >&2
  exit 1
fi

SECRETS_DIR="${STATE_DIR}/secrets"
JWT_DIR="${SECRETS_DIR}/jwt"
CERTS_DIR="${STATE_DIR}/certs"
VPS_ENV_FILE="${STATE_DIR}/vps.env"
MIG_ENV_FILE="${STATE_DIR}/migration.env"

if [ "$FORCE" -eq 0 ] && { [ -f "$VPS_ENV_FILE" ] || [ -f "$MIG_ENV_FILE" ]; }; then
  echo "ERROR: ${VPS_ENV_FILE} hoặc ${MIG_ENV_FILE} đã tồn tại. Thêm --force nếu chắc chắn muốn sinh lại (cảnh báo: đổi mật khẩu DB cần đồng bộ lại role trong PostgreSQL)." >&2
  exit 1
fi

gen_secret() {
  # 32 ký tự hex ngẫu nhiên (128 bit entropy), không dùng pipe tránh SIGPIPE với pipefail
  openssl rand -hex 16
}

umask 077
mkdir -p "$JWT_DIR" "${CERTS_DIR}/kong" "${CERTS_DIR}/mosquitto" "$WEBROOT_DIR"
chmod 0755 "$STATE_DIR" "$SECRETS_DIR" "$JWT_DIR" "$CERTS_DIR" "${CERTS_DIR}/kong" "${CERTS_DIR}/mosquitto" "$WEBROOT_DIR"

# 1. Cặp khóa RSA-2048 (PKCS#8) cho JWT RS256 (chỉ sinh mới nếu chưa có hoặc --force)
if [ "$FORCE" -eq 1 ] || [ ! -f "${JWT_DIR}/jwt-private.pem" ] || [ ! -f "${JWT_DIR}/jwt-public.pem" ]; then
  echo "Đang sinh cặp khóa RSA-2048 PKCS#8 cho JWT..."
  openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out "${JWT_DIR}/jwt-private.pem"
  openssl rsa -pubout -in "${JWT_DIR}/jwt-private.pem" -out "${JWT_DIR}/jwt-public.pem" 2>/dev/null
fi
# UID 10001 là user 'aquacare' trong toàn bộ 7 container microservices; Kong (UID 1000) chỉ đọc jwt-public.pem
chown root:10001 "${JWT_DIR}/jwt-private.pem"
chmod 0640 "${JWT_DIR}/jwt-private.pem"
chown root:root "${JWT_DIR}/jwt-public.pem"
chmod 0644 "${JWT_DIR}/jwt-public.pem"

# 2. Sinh mật khẩu ngẫu nhiên mạnh cho từng dịch vụ và từng MAC bo mạch
PG_ADMIN_PASS="$(gen_secret)"
RMQ_PASS="$(gen_secret)"
MQTT_SVC_PASS="$(gen_secret)"

PW_IDENTITY="$(gen_secret)"
PW_POND_CONFIG="$(gen_secret)"
PW_IOT_DEVICE="$(gen_secret)"
PW_FEEDING_VISION="$(gen_secret)"
PW_AI_RAG="$(gen_secret)"
PW_COMMERCE_OPS="$(gen_secret)"
PW_NOTIFICATION="$(gen_secret)"

NODE_ACCOUNTS_STR=""
IFS=',' read -r -a MAC_LIST <<< "$NODE_MACS"
for raw_mac in "${MAC_LIST[@]}"; do
  clean_mac="$(printf '%s' "$raw_mac" | tr '[:lower:]' '[:upper:]' | tr -d ': -')"
  if ! printf '%s' "$clean_mac" | grep -Eq '^[0-9A-F]{12}$'; then
    echo "ERROR: MAC không hợp lệ trong --node-macs: '${raw_mac}' (yêu cầu 12 ký tự hex)" >&2
    exit 1
  fi
  node_pass="$(gen_secret)"
  if [ -n "$NODE_ACCOUNTS_STR" ]; then
    NODE_ACCOUNTS_STR="${NODE_ACCOUNTS_STR},${clean_mac}:${node_pass}"
  else
    NODE_ACCOUNTS_STR="${clean_mac}:${node_pass}"
  fi
done
if [ -z "$NODE_ACCOUNTS_STR" ]; then
  echo "ERROR: --node-macs không được để trống (yêu cầu ít nhất 1 địa chỉ MAC 12 ký tự hex)." >&2
  exit 1
fi

# 3. Ghi file cấu hình runtime (/etc/aquacare/vps.env) — KHÔNG chứa tài khoản migration
cat > "$VPS_ENV_FILE" <<EOF
# Sinh tự động bởi init-vps-secrets.sh — KHÔNG commit lên Git
WEB_DOMAIN=${WEB_DOMAIN}
API_DOMAIN=${API_DOMAIN}
MQTT_DOMAIN=${MQTT_DOMAIN}
CERTBOT_EMAIL=${CERTBOT_EMAIL}

IMAGE_REGISTRY=${IMAGE_REGISTRY}
IMAGE_TAG=${IMAGE_TAG}

VPS_SECRETS_DIR=${SECRETS_DIR}
VPS_CERTS_DIR=${CERTS_DIR}
VPS_CERTBOT_WEBROOT=${WEBROOT_DIR}

VITE_KONG_BASE_URL=https://${API_DOMAIN}
KONG_CORS_ORIGINS=https://${WEB_DOMAIN}
WS_ALLOWED_ORIGIN_PATTERNS=https://${WEB_DOMAIN}
KONG_LOG_LEVEL=notice
KONG_RATE_LIMIT_MINUTE=240
KONG_AUTH_RATE_LIMIT_MINUTE=20

RABBITMQ_DEFAULT_USER=aquacare_bus
RABBITMQ_DEFAULT_PASS=${RMQ_PASS}
RABBITMQ_DEFAULT_VHOST=/

MOSQUITTO_TLS_PORT=8883
MQTT_USERNAME=aquacare_iot
MQTT_PASSWORD=${MQTT_SVC_PASS}
MQTT_TLS_HEALTHCHECK_HOST=${MQTT_DOMAIN}
MQTT_NODE_ACCOUNTS=${NODE_ACCOUNTS_STR}

DB_MODE=vps
POSTGRES_USER=postgres
POSTGRES_DB=postgres
POSTGRES_PASSWORD=${PG_ADMIN_PASS}

DB_HOST=postgres
DB_PORT=5432
DB_NAME=postgres
DB_SSLMODE=disable

DB_USER_IDENTITY=svc_identity
DB_USER_POND_CONFIG=svc_pond_config
DB_USER_IOT_DEVICE=svc_iot_device
DB_USER_FEEDING_VISION=svc_feeding_vision
DB_USER_AI_RAG=svc_ai_rag
DB_USER_COMMERCE_OPS=svc_commerce_ops
DB_USER_NOTIFICATION=svc_notification

DB_PASSWORD_IDENTITY=${PW_IDENTITY}
DB_PASSWORD_POND_CONFIG=${PW_POND_CONFIG}
DB_PASSWORD_IOT_DEVICE=${PW_IOT_DEVICE}
DB_PASSWORD_FEEDING_VISION=${PW_FEEDING_VISION}
DB_PASSWORD_AI_RAG=${PW_AI_RAG}
DB_PASSWORD_COMMERCE_OPS=${PW_COMMERCE_OPS}
DB_PASSWORD_NOTIFICATION=${PW_NOTIFICATION}

FLYWAY_ENABLED=false
FLYWAY_HISTORY_SCHEMA=flyway_admin

JWT_ISSUER=aquacare-identity
JWT_KEY_ID=
JWT_ALLOW_EPHEMERAL_KEY=false
JWT_JWK_SET_URI=http://svc-identity:8081/.well-known/jwks.json
POND_CONFIG_BASE_URL=http://svc-pond-config:8082

LOGIN_MAX_FAILED_ATTEMPTS=5
LOGIN_LOCKOUT_SECONDS=900
AUDIT_CONSUMER_ENABLED=true
LOG_LEVEL=INFO
APP_LOG_LEVEL=INFO

SEED_USERS_ENABLED=false
EOF
chmod 0600 "$VPS_ENV_FILE"
chown root:root "$VPS_ENV_FILE"

# 4. Ghi file riêng cho Flyway migration (/etc/aquacare/migration.env)
cat > "$MIG_ENV_FILE" <<EOF
# Sinh tự động bởi init-vps-secrets.sh — CHỈ dùng cho migrate.sh (container tạm --rm)
FLYWAY_URL=jdbc:postgresql://postgres:5432/postgres?sslmode=disable
FLYWAY_USER=postgres
FLYWAY_PASSWORD=${PG_ADMIN_PASS}
FLYWAY_HISTORY_SCHEMA=flyway_admin
EOF
chmod 0600 "$MIG_ENV_FILE"
chown root:root "$MIG_ENV_FILE"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash "$SCRIPT_DIR/validate-env.sh" --env-file "$VPS_ENV_FILE" --migration-env "$MIG_ENV_FILE"

echo ""
echo "Hoàn tất khởi tạo bí mật trên VPS:"
echo "  - Runtime env   : ${VPS_ENV_FILE} (0600)"
echo "  - Migration env : ${MIG_ENV_FILE} (0600)"
echo "  - JWT keys      : ${JWT_DIR}/jwt-{private,public}.pem"
echo ""
echo "Bước tiếp theo:"
echo "  1. Trỏ 3 bản ghi A trên Cloudflare (DNS only / Mây xám): ${WEB_DOMAIN}, ${API_DOMAIN}, ${MQTT_DOMAIN} -> IP VPS."
echo "  2. Cấp chứng chỉ Let's Encrypt: sudo ./deploy/vps/scripts/issue-certs.sh"
echo "  3. Triển khai hệ thống        : sudo ./deploy/vps/scripts/deploy.sh"
echo "  4. Xem mật khẩu bo mạch cho bộ giả lập: sudo grep '^MQTT_NODE_ACCOUNTS=' ${VPS_ENV_FILE}"
