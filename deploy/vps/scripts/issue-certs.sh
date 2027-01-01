#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Cấp chứng chỉ Let's Encrypt lần đầu qua HTTP-01 (cổng 80) và cài deploy-hook
# tự gia hạn cho cả Kong (SAN: WEB_DOMAIN + API_DOMAIN) và Mosquitto (MQTT_DOMAIN).
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../.." && pwd)"

# shellcheck source=deploy/vps/scripts/lib-compose-env.sh
source "${SCRIPT_DIR}/lib-compose-env.sh"

VPS_ENV_FILE="${VPS_ENV_FILE:-/etc/aquacare/vps.env}"
STAGING=0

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
    --env-file) require_opt_arg "$1" "$#"; VPS_ENV_FILE="$2"; shift 2 ;;
    --staging) STAGING=1; shift ;;
    -h|--help)
      echo "Cách dùng: sudo $0 [--env-file /etc/aquacare/vps.env] [--staging]"
      exit 0
      ;;
    *)
      echo "ERROR: Tham số không hợp lệ: $1" >&2
      exit 1
      ;;
  esac
done

if [ "$(id -u)" -ne 0 ]; then
  echo "ERROR: Hãy chạy script bằng quyền root (sudo)." >&2
  exit 1
fi

if ! command -v certbot >/dev/null 2>&1; then
  echo "ERROR: Chưa cài certbot. Chạy: sudo apt-get update && sudo apt-get install -y certbot" >&2
  exit 1
fi

# Kiểm tra env hợp lệ trước (chưa yêu cầu có sẵn file cert)
bash "$SCRIPT_DIR/validate-env.sh" --env-file "$VPS_ENV_FILE"

WEB_DOMAIN="$(read_dotenv_var "$VPS_ENV_FILE" WEB_DOMAIN)"
API_DOMAIN="$(read_dotenv_var "$VPS_ENV_FILE" API_DOMAIN)"
MQTT_DOMAIN="$(read_dotenv_var "$VPS_ENV_FILE" MQTT_DOMAIN)"
CERTBOT_EMAIL="$(read_dotenv_var "$VPS_ENV_FILE" CERTBOT_EMAIL)"
DB_MODE="$(read_dotenv_var "$VPS_ENV_FILE" DB_MODE)"
WEBROOT_DIR="$(read_dotenv_var "$VPS_ENV_FILE" VPS_CERTBOT_WEBROOT)"
WEBROOT_DIR="${WEBROOT_DIR:-/var/www/certbot}"

mkdir -p "$WEBROOT_DIR"
chmod 0755 "$WEBROOT_DIR"

# Khởi động tạm container acme-http (cổng 80) bằng môi trường đã lọc sạch biến shell
echo "Đang khởi động acme-http trên cổng 80..."
cd "$REPO_ROOT"
UNSET_ENV_ARGS=()
collect_compose_unset_args UNSET_ENV_ARGS "$VPS_ENV_FILE" "$REPO_ROOT"
EXTRA_ENV=()
collect_vps_config_hash_env EXTRA_ENV "$REPO_ROOT"
if [ "$DB_MODE" = "external" ]; then
  EXTRA_ENV+=("POSTGRES_PASSWORD=unused_when_external_db")
fi
env "${UNSET_ENV_ARGS[@]}" "${EXTRA_ENV[@]}" docker compose \
  --project-directory "$(to_tool_path "$REPO_ROOT")" \
  --env-file "$(to_tool_path "$VPS_ENV_FILE")" \
  -f "$(to_tool_path "${REPO_ROOT}/docker-compose.yml")" \
  -f "$(to_tool_path "${REPO_ROOT}/docker-compose.vps.yml")" \
  up -d --no-deps acme-http

# Đợi cổng 80 sẵn sàng (dừng sớm nếu không phản hồi sau 15 giây)
ACME_READY=0
for i in $(seq 1 15); do
  if curl -fsS http://127.0.0.1:80/healthz >/dev/null 2>&1; then
    ACME_READY=1
    break
  fi
  sleep 1
done
if [ "$ACME_READY" -ne 1 ]; then
  echo "ERROR: Container acme-http không sẵn sàng trên cổng 80 sau 15 giây. Kiểm tra: docker logs aquacare-acme-http" >&2
  exit 1
fi

SYNC_HOOK="${SCRIPT_DIR}/sync-certs.sh"
chmod +x "$SYNC_HOOK"
if [ "$VPS_ENV_FILE" = "/etc/aquacare/vps.env" ]; then
  DEPLOY_HOOK_CMD="bash $(printf '%q' "$SYNC_HOOK")"
else
  DEPLOY_HOOK_CMD="VPS_ENV_FILE=$(printf '%q' "$VPS_ENV_FILE") bash $(printf '%q' "$SYNC_HOOK")"
fi

EXTRA_ARGS=()
if [ "$STAGING" -eq 1 ]; then
  echo "LƯU Ý: Đang chạy chế độ --staging (chứng chỉ thử nghiệm của Let's Encrypt)."
  EXTRA_ARGS+=(--staging)
fi

echo "1/2: Cấp chứng chỉ SAN Let's Encrypt cho Kong (${WEB_DOMAIN}, ${API_DOMAIN})..."
certbot certonly --webroot \
  -w "$WEBROOT_DIR" \
  --cert-name aquacare-web-api \
  -d "$WEB_DOMAIN" \
  -d "$API_DOMAIN" \
  --email "$CERTBOT_EMAIL" \
  --agree-tos \
  --non-interactive \
  --keep-until-expiring \
  --deploy-hook "$DEPLOY_HOOK_CMD" \
  "${EXTRA_ARGS[@]}"

echo "2/2: Cấp chứng chỉ Let's Encrypt cho Mosquitto (${MQTT_DOMAIN})..."
certbot certonly --webroot \
  -w "$WEBROOT_DIR" \
  --cert-name aquacare-mqtt \
  -d "$MQTT_DOMAIN" \
  --email "$CERTBOT_EMAIL" \
  --agree-tos \
  --non-interactive \
  --keep-until-expiring \
  --deploy-hook "$DEPLOY_HOOK_CMD" \
  "${EXTRA_ARGS[@]}"

# Gọi đồng bộ ngay để tạo file cert cho Kong & Mosquitto kể cả khi cert đã tồn tại sẵn
VPS_ENV_FILE="$VPS_ENV_FILE" bash "$SYNC_HOOK"

# Đảm bảo systemd timer tự gia hạn được bật
if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files certbot.timer >/dev/null 2>&1; then
  systemctl enable --now certbot.timer >/dev/null 2>&1 || true
  echo "Trạng thái tự gia hạn certbot.timer:"
  systemctl status certbot.timer --no-pager -l | head -n 6 || true
fi

echo ""
echo "OK: Đã cấp và đồng bộ chứng chỉ Let's Encrypt cho Kong và Mosquitto."
echo "Bước tiếp theo: sudo ./deploy/vps/scripts/deploy.sh"
