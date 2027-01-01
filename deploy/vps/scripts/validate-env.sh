#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Kiểm tra cấu hình môi trường VPS trước khi triển khai (S3-14 AC #5)
# Dừng ngay với exit code 1 và báo rõ TÊN BIẾN nếu:
#   - Thiếu biến môi trường bắt buộc
#   - Còn mật khẩu mặc định / placeholder / mật khẩu yếu (< 12 ký tự)
#     (kiểm tra trên giá trị thực tế đã được Docker Compose phân tích, tránh lọt
#     giá trị có inline comment như `MQTT_PASSWORD=sim-dev-pass # old`)
#   - Role DB của 7 microservice không khớp đúng `svc_*` hoặc dùng role quản trị / migration
#   - Cấu hình CORS / WebSocket / tên miền không đúng hoặc chứa wildcard '*'
#   - Container runtime còn bật Flyway hoặc giữ tài khoản migration
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_REPO_ROOT="$(cd "${SCRIPT_DIR}/../../.." && pwd)"

# Nạp thư viện lọc môi trường Compose & chuẩn hóa đường dẫn dùng chung
# shellcheck source=deploy/vps/scripts/lib-compose-env.sh
source "${SCRIPT_DIR}/lib-compose-env.sh"

VPS_ENV_FILE="${VPS_ENV_FILE:-/etc/aquacare/vps.env}"
MIGRATION_ENV_FILE=""
COMPOSE_DIR="$DEFAULT_REPO_ROOT"
COMPOSE_DIR_EXPLICIT=0
IMAGE_TAG_OVERRIDE=""
SKIP_FILE_CHECKS=0
CHECK_CERTS=0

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
    --env-file)
      require_opt_arg "$1" "$#"
      VPS_ENV_FILE="$2"
      shift 2
      ;;
    --migration-env)
      require_opt_arg "$1" "$#"
      MIGRATION_ENV_FILE="$2"
      shift 2
      ;;
    --compose-dir)
      require_opt_arg "$1" "$#"
      COMPOSE_DIR="$2"
      COMPOSE_DIR_EXPLICIT=1
      shift 2
      ;;
    --image-tag)
      require_opt_arg "$1" "$#"
      IMAGE_TAG_OVERRIDE="$2"
      shift 2
      ;;
    --skip-file-checks)
      SKIP_FILE_CHECKS=1
      shift
      ;;
    --check-certs)
      CHECK_CERTS=1
      shift
      ;;
    -h|--help)
      echo "Cách dùng: $0 [--env-file /etc/aquacare/vps.env] [--migration-env /etc/aquacare/migration.env] [--compose-dir <repo-dir>] [--image-tag <tag>] [--skip-file-checks] [--check-certs]"
      exit 0
      ;;
    *)
      echo "ERROR: Tham số không hợp lệ: $1" >&2
      exit 1
      ;;
  esac
done

if [ ! -f "$VPS_ENV_FILE" ]; then
  echo "ERROR: Không tìm thấy file cấu hình VPS: $VPS_ENV_FILE" >&2
  echo "Hãy tạo từ deploy/vps/.env.vps.example hoặc chạy: sudo ./deploy/vps/scripts/init-vps-secrets.sh" >&2
  exit 1
fi

TMP_DIR="$(mktemp -d)"
cleanup() {
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

PYTHON_BIN=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import json, sys' >/dev/null 2>&1; then
    PYTHON_BIN="$candidate"
    break
  fi
done

HAS_DOCKER_COMPOSE=0
if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
  HAS_DOCKER_COMPOSE=1
fi

declare -A ENV_MAP=()
declare -A MIG_MAP=()
ERROR_COUNT=0

ALL_MIG_ENV_KEYS=(
  FLYWAY_URL FLYWAY_USER FLYWAY_PASSWORD FLYWAY_HISTORY_SCHEMA
)

add_error() {
  local var_name="$1"
  local message="$2"
  echo "ERROR [${var_name}]: ${message}" >&2
  ERROR_COUNT=$((ERROR_COUNT + 1))
}

# Fallback parser chuẩn hóa theo quy tắc dotenv của Docker Compose
# (bỏ inline comment sau khoảng trắng ở giá trị không ngoặc, và bỏ comment sau dấu ngoặc đóng)
parse_env_file_fallback() {
  local file_path="$1"
  local -n target_map="$2"
  local line key val
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%$'\r'}"
    if [[ "$line" =~ ^[[:space:]]*$ ]] || [[ "$line" =~ ^[[:space:]]*# ]]; then
      continue
    fi
    if [[ "$line" != *"="* ]]; then
      continue
    fi
    key="${line%%=*}"
    val="${line#*=}"
    key="$(printf '%s' "$key" | sed -E 's/^[[:space:]]+//; s/^export[[:space:]]+//; s/^[[:space:]]+//; s/[[:space:]]+$//')"
    if [[ ! "$key" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]]; then
      continue
    fi
    # Bỏ khoảng trắng đầu giá trị
    val="${val#"${val%%[![:space:]]*}"}"
    if [[ "$val" =~ ^\"(([^\"\\]|\\.)*)\"([[:space:]]*(#.*)?)?$ ]]; then
      val="${BASH_REMATCH[1]}"
    elif [[ "$val" =~ ^\'([^\']*)\'([[:space:]]*(#.*)?)?$ ]]; then
      val="${BASH_REMATCH[1]}"
    else
      # Unquoted: bỏ inline comment bắt đầu bằng khoảng trắng + '#' rồi cắt khoảng trắng cuối
      val="$(printf '%s' "$val" | sed -E 's/[[:space:]]+#.*$//; s/[[:space:]]+$//')"
    fi
    target_map["$key"]="$val"
  done < "$file_path"
}

# Dùng chính Docker Compose (--env-file) phân tích file .env để đảm bảo giá trị
# được kiểm tra khớp 100% giá trị Compose truyền vào container (bỏ inline comment,
# xử lý dấu nháy, cắt khoảng trắng, nội suy biến).
parse_env_file_with_compose() {
  local file_path="$1"
  local target_map_name="$2"
  shift 2
  local keys=("$@")

  local probe_file="${TMP_DIR}/probe-${target_map_name}.yml"
  local json_out="${TMP_DIR}/probe-${target_map_name}.json"
  local err_out="${TMP_DIR}/probe-${target_map_name}.err"
  local -a unset_args=()

  collect_compose_unset_args unset_args "$file_path" "" "${keys[@]}"

  {
    echo "services:"
    echo "  probe:"
    echo "    image: scratch"
    echo "    environment:"
    for k in "${keys[@]}"; do
      printf '      %s: "${%s-}"\n' "$k" "$k"
    done
  } > "$probe_file"

  if ! env "${unset_args[@]}" docker compose \
      --env-file "$(to_tool_path "$file_path")" \
      -f "$(to_tool_path "$probe_file")" \
      config --format json > "$json_out" 2> "$err_out"; then
    echo "ERROR [ENV_FILE]: Docker Compose không phân tích được file ${file_path}:" >&2
    cat "$err_out" >&2
    exit 1
  fi

  local parsed_bin="${TMP_DIR}/probe-${target_map_name}.bin"
  if ! "$PYTHON_BIN" - "$(to_tool_path "$json_out")" "$(to_tool_path "$parsed_bin")" <<'PY'
import json
import sys

with open(sys.argv[1], "r", encoding="utf-8") as f:
    data = json.load(f)

env_map = data.get("services", {}).get("probe", {}).get("environment", {}) or {}
with open(sys.argv[2], "wb") as out:
    for k, v in env_map.items():
        val = "" if v is None else str(v)
        out.write(k.encode("utf-8") + b"\0" + val.encode("utf-8") + b"\0")
PY
  then
    echo "ERROR [ENV_FILE]: Không đọc được JSON cấu hình từ Docker Compose." >&2
    exit 1
  fi

  local -n target_map="$target_map_name"
  local key val
  while IFS= read -r -d '' key && IFS= read -r -d '' val; do
    target_map["$key"]="$val"
  done < "$parsed_bin"
}

load_env_file() {
  local file_path="$1"
  local target_map_name="$2"
  shift 2
  if [ "$HAS_DOCKER_COMPOSE" -eq 1 ] && [ -n "$PYTHON_BIN" ]; then
    parse_env_file_with_compose "$file_path" "$target_map_name" "$@"
  else
    parse_env_file_fallback "$file_path" "$target_map_name"
  fi
}

get_env() {
  local key="$1"
  printf '%s' "${ENV_MAP[$key]:-}"
}

get_mig() {
  local key="$1"
  printf '%s' "${MIG_MAP[$key]:-}"
}

require_var() {
  local key="$1"
  local val
  val="$(get_env "$key")"
  if [ -z "$(printf '%s' "$val" | tr -d '[:space:]')" ]; then
    add_error "$key" "thiếu biến môi trường bắt buộc hoặc đang để trống"
    return 1
  fi
  return 0
}

is_weak_or_default_secret() {
  local val="$1"
  local lower
  lower="$(printf '%s' "$val" | tr '[:upper:]' '[:lower:]')"
  if [ "${#val}" -lt 12 ]; then
    return 0
  fi
  case "$lower" in
    change_me*|changeme*|replace_me*|your_*|default*|password*|pass123*|123456*|admin|root|postgres|guest|test|secret|aquacare|sim-dev-pass|iot-dev-pass|example*)
      return 0
      ;;
    *change_me*|*changeme*|*replace_me*)
      return 0
      ;;
  esac
  return 1
}

check_secret_var() {
  local key="$1"
  local val
  if ! require_var "$key"; then
    return
  fi
  val="$(get_env "$key")"
  if is_weak_or_default_secret "$val"; then
    add_error "$key" "còn mật khẩu mặc định/placeholder hoặc quá yếu (< 12 ký tự)"
  fi
}

check_domain_var() {
  local key="$1"
  local val lower
  if ! require_var "$key"; then
    return
  fi
  val="$(get_env "$key")"
  lower="$(printf '%s' "$val" | tr '[:upper:]' '[:lower:]')"
  if ! printf '%s' "$val" | grep -Eq '^[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$'; then
    add_error "$key" "không phải tên miền hợp lệ ('$val')"
    return
  fi
  if printf '%s' "$val" | grep -Eq '^([0-9]{1,3}\.){3}[0-9]{1,3}$'; then
    add_error "$key" "phải là tên miền thật, không dùng địa chỉ IP ('$val')"
    return
  fi
  case "$lower" in
    localhost|*.localhost|*.local|example.com|*.example.com|example.org|*.example.org|example.net|*.example.net)
      add_error "$key" "còn giá trị mẫu/cục bộ ('$val'); hãy thay bằng tên miền thật trên Cloudflare"
      ;;
  esac
}

is_privileged_or_migration_role() {
  local role="$1"
  local pg_user="$2"
  local mig_user="$3"
  local lower base_lower pg_lower mig_lower

  lower="$(printf '%s' "$role" | tr '[:upper:]' '[:lower:]')"
  base_lower="${lower%%.*}"
  pg_lower="$(printf '%s' "$pg_user" | tr '[:upper:]' '[:lower:]')"
  mig_lower="$(printf '%s' "$mig_user" | tr '[:upper:]' '[:lower:]')"

  if [ -n "$pg_lower" ] && { [ "$lower" = "$pg_lower" ] || [ "$base_lower" = "${pg_lower%%.*}" ]; }; then
    return 0
  fi
  if [ -n "$mig_lower" ] && { [ "$lower" = "$mig_lower" ] || [ "$base_lower" = "${mig_lower%%.*}" ]; }; then
    return 0
  fi

  case "$base_lower" in
    postgres|root|admin|superuser|supabase_admin|supabase_auth_admin|supabase_storage_admin|service_role|anon|authenticated|flyway|flyway_admin|migrator|migration|db_migrator)
      return 0
      ;;
    *admin*|*super*|*flyway*|*migrat*)
      return 0
      ;;
  esac
  return 1
}

check_service_db_user() {
  local var_name="$1"
  local svc_name="$2"
  local expected_role="$3"
  local actual_role="$4"
  local db_mode="$5"
  local pg_user="$6"
  local mig_user="$7"

  if [ -z "$actual_role" ]; then
    add_error "$var_name" "role DB của ${svc_name} đang trống; bắt buộc là '${expected_role}'"
    return
  fi

  if is_privileged_or_migration_role "$actual_role" "$pg_user" "$mig_user"; then
    add_error "$var_name" "từ chối role quản trị/migration ('${actual_role}') cho container runtime ${svc_name}; bắt buộc dùng đúng role DML-only '${expected_role}'"
    return
  fi

  if [ "$db_mode" = "external" ]; then
    # Hỗ trợ cả role trực tiếp `svc_<name>` và dạng pooler Supabase `svc_<name>.<project-ref>`
    if ! printf '%s' "$actual_role" | grep -Eq "^${expected_role}(\\.[A-Za-z0-9][A-Za-z0-9_-]*)?$"; then
      add_error "$var_name" "role DB của ${svc_name} là '${actual_role}', không khớp đúng '${expected_role}' (hoặc '${expected_role}.<project-ref>')"
    fi
  else
    if [ "$actual_role" != "$expected_role" ]; then
      add_error "$var_name" "role DB của ${svc_name} là '${actual_role}', bắt buộc phải là '${expected_role}'"
    fi
  fi
}

load_env_file "$VPS_ENV_FILE" ENV_MAP "${ALL_VPS_ENV_KEYS[@]}"

if [ -n "$IMAGE_TAG_OVERRIDE" ]; then
  ENV_MAP["IMAGE_TAG"]="$IMAGE_TAG_OVERRIDE"
fi

# Nạp migration.env sớm nếu được truyền vào để đối chiếu tách biệt role & mật khẩu với runtime
if [ -n "$MIGRATION_ENV_FILE" ]; then
  if [ ! -f "$MIGRATION_ENV_FILE" ]; then
    add_error "MIGRATION_ENV_FILE" "không tìm thấy file cấu hình migration: ${MIGRATION_ENV_FILE}"
  else
    load_env_file "$MIGRATION_ENV_FILE" MIG_MAP "${ALL_MIG_ENV_KEYS[@]}"
    for mvar in FLYWAY_URL FLYWAY_USER FLYWAY_PASSWORD; do
      if [ -z "$(get_mig "$mvar")" ]; then
        add_error "${mvar}" "thiếu biến bắt buộc trong ${MIGRATION_ENV_FILE}"
      fi
    done
    if [ -n "$(get_mig FLYWAY_PASSWORD)" ] && is_weak_or_default_secret "$(get_mig FLYWAY_PASSWORD)"; then
      add_error "FLYWAY_PASSWORD" "trong ${MIGRATION_ENV_FILE} còn mật khẩu mặc định hoặc yếu (< 12 ký tự)"
    fi
  fi
fi

# 1. Tên miền & Certbot email
check_domain_var "WEB_DOMAIN"
check_domain_var "API_DOMAIN"
check_domain_var "MQTT_DOMAIN"

WEB_DOMAIN="$(get_env WEB_DOMAIN)"
API_DOMAIN="$(get_env API_DOMAIN)"
MQTT_DOMAIN="$(get_env MQTT_DOMAIN)"

if [ -n "$WEB_DOMAIN" ] && [ -n "$API_DOMAIN" ] && [ "$WEB_DOMAIN" = "$API_DOMAIN" ]; then
  add_error "API_DOMAIN" "đang trùng WEB_DOMAIN ('$WEB_DOMAIN'); cấu hình tách 2 tên miền yêu cầu WEB_DOMAIN và API_DOMAIN khác nhau"
fi
if [ -n "$MQTT_DOMAIN" ] && { [ "$MQTT_DOMAIN" = "$WEB_DOMAIN" ] || [ "$MQTT_DOMAIN" = "$API_DOMAIN" ]; }; then
  add_error "MQTT_DOMAIN" "tên miền MQTT phải tách riêng khỏi WEB_DOMAIN và API_DOMAIN"
fi

if require_var "CERTBOT_EMAIL"; then
  CERTBOT_EMAIL="$(get_env CERTBOT_EMAIL)"
  LOWER_EMAIL="$(printf '%s' "$CERTBOT_EMAIL" | tr '[:upper:]' '[:lower:]')"
  if ! printf '%s' "$CERTBOT_EMAIL" | grep -Eq '^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$'; then
    add_error "CERTBOT_EMAIL" "không phải địa chỉ email hợp lệ ('$CERTBOT_EMAIL')"
  elif [[ "$LOWER_EMAIL" == *"@example.com" ]] || [[ "$LOWER_EMAIL" == *"@example.org" ]]; then
    add_error "CERTBOT_EMAIL" "còn email mẫu ('$CERTBOT_EMAIL'); hãy điền email thật nhận thông báo Let's Encrypt"
  fi
fi

# 1b. Registry & version tag cho ảnh dựng sẵn từ GHCR (nếu khai báo)
IMG_REG="$(get_env IMAGE_REGISTRY)"
if [ -n "$IMG_REG" ] && ! printf '%s' "$IMG_REG" | grep -Eq '^[a-z0-9][a-z0-9._-]*(/[a-z0-9][a-z0-9._-]*)*$'; then
  add_error "IMAGE_REGISTRY" "định dạng registry không hợp lệ ('${IMG_REG}', ví dụ ghcr.io/ngnsusinn, không chứa '//' hay '/' ở đầu/cuối)"
fi
IMG_TAG="$(get_env IMAGE_TAG)"
if [ -n "$IMG_TAG" ] && ! printf '%s' "$IMG_TAG" | grep -Eq '^[A-Za-z0-9._-]+$'; then
  add_error "IMAGE_TAG" "tag phiên bản image không hợp lệ ('${IMG_TAG}')"
fi

# 2. Web / CORS / WebSocket origin chặt theo đúng tên miền HTTPS
EXPECTED_API_URL="https://${API_DOMAIN}"
EXPECTED_WEB_ORIGIN="https://${WEB_DOMAIN}"

if require_var "VITE_KONG_BASE_URL"; then
  VAL="$(get_env VITE_KONG_BASE_URL)"
  if [ -n "$API_DOMAIN" ] && [ "$VAL" != "$EXPECTED_API_URL" ]; then
    add_error "VITE_KONG_BASE_URL" "phải bằng chính xác '${EXPECTED_API_URL}' (hiện tại: '${VAL}')"
  fi
fi

if require_var "KONG_CORS_ORIGINS"; then
  VAL="$(get_env KONG_CORS_ORIGINS)"
  if [[ "$VAL" == *"*"* ]]; then
    add_error "KONG_CORS_ORIGINS" "không được chứa wildcard '*'"
  elif [ -n "$WEB_DOMAIN" ] && [ "$VAL" != "$EXPECTED_WEB_ORIGIN" ]; then
    add_error "KONG_CORS_ORIGINS" "phải bằng chính xác '${EXPECTED_WEB_ORIGIN}' (hiện tại: '${VAL}')"
  fi
fi

if require_var "WS_ALLOWED_ORIGIN_PATTERNS"; then
  VAL="$(get_env WS_ALLOWED_ORIGIN_PATTERNS)"
  if [[ "$VAL" == *"*"* ]]; then
    add_error "WS_ALLOWED_ORIGIN_PATTERNS" "không được chứa wildcard '*'"
  elif [ -n "$WEB_DOMAIN" ] && [ "$VAL" != "$EXPECTED_WEB_ORIGIN" ]; then
    add_error "WS_ALLOWED_ORIGIN_PATTERNS" "phải bằng chính xác '${EXPECTED_WEB_ORIGIN}' (hiện tại: '${VAL}')"
  fi
fi

MQTT_HC_HOST="$(get_env MQTT_TLS_HEALTHCHECK_HOST)"
if [ -n "$MQTT_HC_HOST" ] && [ -n "$MQTT_DOMAIN" ] && [ "$MQTT_HC_HOST" != "$MQTT_DOMAIN" ]; then
  add_error "MQTT_TLS_HEALTHCHECK_HOST" "phải khớp MQTT_DOMAIN ('${MQTT_DOMAIN}'), hiện tại: '${MQTT_HC_HOST}'"
fi

# 3. RabbitMQ & Mosquitto credentials
if require_var "RABBITMQ_DEFAULT_USER"; then
  if [ "$(printf '%s' "$(get_env RABBITMQ_DEFAULT_USER)" | tr '[:upper:]' '[:lower:]')" = "guest" ]; then
    add_error "RABBITMQ_DEFAULT_USER" "không được dùng tài khoản mặc định 'guest'"
  fi
fi
check_secret_var "RABBITMQ_DEFAULT_PASS"

if [ -n "$(get_env RABBITMQ_USERNAME)" ] && [ "$(printf '%s' "$(get_env RABBITMQ_USERNAME)" | tr '[:upper:]' '[:lower:]')" = "guest" ]; then
  add_error "RABBITMQ_USERNAME" "không được dùng tài khoản mặc định 'guest'"
fi
if [ -n "$(get_env RABBITMQ_PASSWORD)" ] && is_weak_or_default_secret "$(get_env RABBITMQ_PASSWORD)"; then
  add_error "RABBITMQ_PASSWORD" "còn mật khẩu mặc định/placeholder hoặc quá yếu (< 12 ký tự)"
fi

if require_var "MQTT_USERNAME"; then
  if [ "$(printf '%s' "$(get_env MQTT_USERNAME)" | tr '[:upper:]' '[:lower:]')" = "guest" ]; then
    add_error "MQTT_USERNAME" "không được dùng tài khoản mặc định 'guest'"
  fi
fi
check_secret_var "MQTT_PASSWORD"

if require_var "MQTT_NODE_ACCOUNTS"; then
  RAW_NODES="$(get_env MQTT_NODE_ACCOUNTS)"
  IFS=',' read -r -a NODE_ITEMS <<< "$RAW_NODES"
  for item in "${NODE_ITEMS[@]}"; do
    node_mac="${item%%:*}"
    node_pass="${item#*:}"
    if ! printf '%s' "$node_mac" | grep -Eq '^[0-9A-F]{12}$' || [ -z "$node_pass" ] || [ "$node_pass" = "$item" ]; then
      add_error "MQTT_NODE_ACCOUNTS" "mục '${node_mac}' sai định dạng (phải là MAC_12_HEX_HOA:mat_khau)"
    elif is_weak_or_default_secret "$node_pass"; then
      add_error "MQTT_NODE_ACCOUNTS" "bo mạch '${node_mac}' đang dùng mật khẩu mặc định hoặc yếu (< 12 ký tự)"
    fi
  done
fi

# 4. Cơ sở dữ liệu & 7 role runtime (bắt buộc đúng svc_*, từ chối role quản trị/migration)
require_var "DB_MODE" || true
DB_MODE="$(get_env DB_MODE)"
require_var "DB_HOST" || true
if require_var "DB_PORT"; then
  DB_PORT_VAL="$(get_env DB_PORT)"
  if ! printf '%s' "$DB_PORT_VAL" | grep -Eq '^[0-9]+$' || [ "$DB_PORT_VAL" -lt 1 ] || [ "$DB_PORT_VAL" -gt 65535 ]; then
    add_error "DB_PORT" "cổng cơ sở dữ liệu không hợp lệ ('${DB_PORT_VAL}', phải trong khoảng 1..65535)"
  fi
fi
require_var "DB_NAME" || true
require_var "DB_SSLMODE" || true

PG_ADMIN_USER="$(get_env POSTGRES_USER)"
PG_ADMIN_USER="${PG_ADMIN_USER:-postgres}"
PG_ADMIN_PASS="$(get_env POSTGRES_PASSWORD)"
MIG_USER="$(get_mig FLYWAY_USER)"
MIG_PASS="$(get_mig FLYWAY_PASSWORD)"

if [ "$DB_MODE" = "vps" ]; then
  require_var "POSTGRES_USER" || true
  require_var "POSTGRES_DB" || true
  check_secret_var "POSTGRES_PASSWORD"
  if [ "$(get_env DB_HOST)" != "postgres" ]; then
    add_error "DB_HOST" "khi DB_MODE=vps thì DB_HOST phải là 'postgres' (mạng nội bộ Docker)"
  fi
elif [ "$DB_MODE" = "external" ]; then
  if [ "$(get_env DB_HOST)" = "postgres" ] || [ "$(get_env DB_HOST)" = "localhost" ] || [ "$(get_env DB_HOST)" = "127.0.0.1" ]; then
    add_error "DB_HOST" "khi DB_MODE=external thì DB_HOST phải là máy chủ PostgreSQL/Supabase bên ngoài"
  fi
  case "$(get_env DB_SSLMODE)" in
    require|verify-ca|verify-full) ;;
    *)
      add_error "DB_SSLMODE" "khi DB_MODE=external thì DB_SSLMODE phải là require, verify-ca hoặc verify-full"
      ;;
  esac
elif [ -n "$DB_MODE" ]; then
  add_error "DB_MODE" "chỉ chấp nhận 'vps' hoặc 'external' (hiện tại: '${DB_MODE}')"
fi

SERVICE_DB_SPECS=(
  "svc-identity:DB_USER_IDENTITY:DB_PASSWORD_IDENTITY:svc_identity"
  "svc-pond-config:DB_USER_POND_CONFIG:DB_PASSWORD_POND_CONFIG:svc_pond_config"
  "svc-iot-device:DB_USER_IOT_DEVICE:DB_PASSWORD_IOT_DEVICE:svc_iot_device"
  "svc-feeding-vision:DB_USER_FEEDING_VISION:DB_PASSWORD_FEEDING_VISION:svc_feeding_vision"
  "svc-ai-rag:DB_USER_AI_RAG:DB_PASSWORD_AI_RAG:svc_ai_rag"
  "svc-commerce-ops:DB_USER_COMMERCE_OPS:DB_PASSWORD_COMMERCE_OPS:svc_commerce_ops"
  "svc-notification:DB_USER_NOTIFICATION:DB_PASSWORD_NOTIFICATION:svc_notification"
)

for spec in "${SERVICE_DB_SPECS[@]}"; do
  IFS=':' read -r svc_name user_var pass_var expected_role <<< "$spec"
  raw_role="$(get_env "$user_var")"
  effective_role="${raw_role:-$expected_role}"
  check_service_db_user "$user_var" "$svc_name" "$expected_role" "$effective_role" "$DB_MODE" "$PG_ADMIN_USER" "$MIG_USER"

  check_secret_var "$pass_var"
  svc_pw="$(get_env "$pass_var")"
  if [ -n "$svc_pw" ]; then
    if [ "$DB_MODE" = "vps" ] && [ -n "$PG_ADMIN_PASS" ] && [ "$svc_pw" = "$PG_ADMIN_PASS" ]; then
      add_error "$pass_var" "không được dùng chung mật khẩu với tài khoản quản trị PostgreSQL (POSTGRES_PASSWORD)"
    elif [ -n "$MIG_PASS" ] && [ "$svc_pw" = "$MIG_PASS" ]; then
      add_error "$pass_var" "không được dùng chung mật khẩu với tài khoản migration (FLYWAY_PASSWORD)"
    fi
  fi
done

# 5. Cô lập tài khoản migration & tắt các cờ dev nguy hiểm trên runtime
require_var "JWT_ISSUER" || true

FLYWAY_ENABLED_VAL="$(printf '%s' "$(get_env FLYWAY_ENABLED)" | tr '[:upper:]' '[:lower:]')"
if [ -n "$FLYWAY_ENABLED_VAL" ] && [ "$FLYWAY_ENABLED_VAL" != "false" ]; then
  add_error "FLYWAY_ENABLED" "phải đặt là 'false' trên môi trường VPS (chạy migration riêng bằng migrate.sh)"
fi

for forbidden_mig_var in FLYWAY_USER FLYWAY_PASSWORD FLYWAY_URL; do
  if [ -n "$(get_env "$forbidden_mig_var")" ]; then
    add_error "$forbidden_mig_var" "không được lưu tài khoản/URL migration trong file env runtime; hãy chuyển sang /etc/aquacare/migration.env"
  fi
done

EPHEMERAL_VAL="$(printf '%s' "$(get_env JWT_ALLOW_EPHEMERAL_KEY)" | tr '[:upper:]' '[:lower:]')"
if [ -n "$EPHEMERAL_VAL" ] && [ "$EPHEMERAL_VAL" != "false" ]; then
  add_error "JWT_ALLOW_EPHEMERAL_KEY" "phải đặt là 'false' trên VPS"
fi

SEED_VAL="$(printf '%s' "$(get_env SEED_USERS_ENABLED)" | tr '[:upper:]' '[:lower:]')"
if [ -n "$SEED_VAL" ] && [ "$SEED_VAL" != "false" ]; then
  add_error "SEED_USERS_ENABLED" "phải đặt là 'false' trên VPS"
fi
if [ -n "$(get_env SEED_USER_PASSWORD)" ]; then
  add_error "SEED_USER_PASSWORD" "không được đặt mật khẩu seed dev trên VPS"
fi

# 6. Kiểm tra cấu hình thực tế sau khi Docker Compose phân tích docker-compose.yml + docker-compose.vps.yml
if [ "$COMPOSE_DIR_EXPLICIT" -eq 1 ] && { [ ! -f "${COMPOSE_DIR}/docker-compose.yml" ] || [ ! -f "${COMPOSE_DIR}/docker-compose.vps.yml" ]; }; then
  add_error "COMPOSE_DIR" "không tìm thấy docker-compose.yml hoặc docker-compose.vps.yml tại ${COMPOSE_DIR}"
fi

if [ "$ERROR_COUNT" -eq 0 ] && [ "$HAS_DOCKER_COMPOSE" -eq 1 ] && [ -n "$PYTHON_BIN" ] \
   && [ -f "${COMPOSE_DIR}/docker-compose.yml" ] && [ -f "${COMPOSE_DIR}/docker-compose.vps.yml" ]; then
  RENDERED_JSON="${TMP_DIR}/rendered-compose.json"
  RENDERED_ERR="${TMP_DIR}/rendered-compose.err"
  COMPOSE_ARGS=(
    --project-directory "$(to_tool_path "$COMPOSE_DIR")"
    --env-file "$(to_tool_path "$VPS_ENV_FILE")"
    -f "$(to_tool_path "${COMPOSE_DIR}/docker-compose.yml")"
    -f "$(to_tool_path "${COMPOSE_DIR}/docker-compose.vps.yml")"
  )
  if [ "$DB_MODE" = "vps" ]; then
    COMPOSE_ARGS+=(--profile local-db)
  fi

  UNSET_ENV_ARGS=()
  collect_compose_unset_args UNSET_ENV_ARGS "$VPS_ENV_FILE" "$COMPOSE_DIR"
  EXTRA_COMPOSE_ENV=()
  collect_vps_config_hash_env EXTRA_COMPOSE_ENV "$COMPOSE_DIR"
  if [ -n "$IMAGE_TAG_OVERRIDE" ]; then
    EXTRA_COMPOSE_ENV+=("IMAGE_TAG=${IMAGE_TAG_OVERRIDE}")
  fi
  if [ "$DB_MODE" = "external" ]; then
    EXTRA_COMPOSE_ENV+=("POSTGRES_PASSWORD=unused_when_external_db")
  fi

  if ! env "${UNSET_ENV_ARGS[@]}" "${EXTRA_COMPOSE_ENV[@]}" docker compose "${COMPOSE_ARGS[@]}" config --format json > "$RENDERED_JSON" 2> "$RENDERED_ERR"; then
    add_error "COMPOSE_CONFIG" "Docker Compose báo lỗi khi phân tích cấu hình thực tế: $(tr '\n' ' ' < "$RENDERED_ERR")"
  else
    RENDERED_CHECKS="${TMP_DIR}/rendered-checks.tsv"
    if ! CHECK_DB_MODE="$DB_MODE" \
      CHECK_WEB_DOMAIN="$WEB_DOMAIN" \
      CHECK_API_DOMAIN="$API_DOMAIN" \
      CHECK_PG_USER="$PG_ADMIN_USER" \
      CHECK_PG_PASS="$PG_ADMIN_PASS" \
      CHECK_MIG_USER="$MIG_USER" \
      CHECK_MIG_PASS="$MIG_PASS" \
      "$PYTHON_BIN" - "$(to_tool_path "$RENDERED_JSON")" > "$RENDERED_CHECKS" <<'PY'
import json
import os
import re
import sys

with open(sys.argv[1], "r", encoding="utf-8") as f:
    cfg = json.load(f)

services = cfg.get("services", {}) or {}
db_mode = os.environ.get("CHECK_DB_MODE", "")
web_domain = os.environ.get("CHECK_WEB_DOMAIN", "")
api_domain = os.environ.get("CHECK_API_DOMAIN", "")
pg_user = os.environ.get("CHECK_PG_USER", "")
pg_pass = os.environ.get("CHECK_PG_PASS", "")
mig_user = os.environ.get("CHECK_MIG_USER", "")
mig_pass = os.environ.get("CHECK_MIG_PASS", "")

WEAK_EXACT = {
    "admin", "root", "postgres", "guest", "test", "secret",
    "aquacare", "sim-dev-pass", "iot-dev-pass",
}
WEAK_PREFIXES = (
    "change_me", "changeme", "replace_me", "your_",
    "default", "password", "pass123", "123456", "example",
)
WEAK_SUBSTR = ("change_me", "changeme", "replace_me")
PRIVILEGED_ROLES = {
    "postgres", "root", "admin", "superuser", "supabase_admin",
    "supabase_auth_admin", "supabase_storage_admin", "service_role",
    "anon", "authenticated", "flyway", "flyway_admin",
    "migrator", "migration", "db_migrator",
}

def is_weak(val):
    if not val or len(val) < 12:
        return True
    low = val.lower()
    if low in WEAK_EXACT or low.startswith(WEAK_PREFIXES):
        return True
    return any(s in low for s in WEAK_SUBSTR)

def is_privileged_role(role):
    low = (role or "").lower()
    base = low.split(".", 1)[0]
    for ref in (pg_user, mig_user):
        ref_low = (ref or "").lower()
        if ref_low and (low == ref_low or base == ref_low.split(".", 1)[0]):
            return True
    if base in PRIVILEGED_ROLES:
        return True
    return any(tok in base for tok in ("admin", "super", "flyway", "migrat"))

def svc_env(name):
    raw = (services.get(name) or {}).get("environment") or {}
    return {k: ("" if v is None else str(v)) for k, v in raw.items()}

def emit(var_name, msg):
    print(f"{var_name}\t{msg}")

# 1. Kiểm tra DB_USER, DB_PASSWORD và cô lập migration trên toàn bộ 7 microservice thực tế
svc_specs = [
    ("svc-identity",       "DB_USER_IDENTITY",       "DB_PASSWORD_IDENTITY",       "svc_identity"),
    ("svc-pond-config",    "DB_USER_POND_CONFIG",    "DB_PASSWORD_POND_CONFIG",    "svc_pond_config"),
    ("svc-iot-device",     "DB_USER_IOT_DEVICE",     "DB_PASSWORD_IOT_DEVICE",     "svc_iot_device"),
    ("svc-feeding-vision", "DB_USER_FEEDING_VISION", "DB_PASSWORD_FEEDING_VISION", "svc_feeding_vision"),
    ("svc-ai-rag",         "DB_USER_AI_RAG",         "DB_PASSWORD_AI_RAG",         "svc_ai_rag"),
    ("svc-commerce-ops",   "DB_USER_COMMERCE_OPS",   "DB_PASSWORD_COMMERCE_OPS",   "svc_commerce_ops"),
    ("svc-notification",   "DB_USER_NOTIFICATION",   "DB_PASSWORD_NOTIFICATION",   "svc_notification"),
]

for svc, uvar, pvar, expected_role in svc_specs:
    if svc not in services:
        emit(uvar, f"không tìm thấy service '{svc}' trong cấu hình Compose thực tế")
        continue
    env = svc_env(svc)
    actual_user = env.get("DB_USER", "")
    actual_pass = env.get("DB_PASSWORD", "")

    if is_privileged_role(actual_user):
        emit(uvar, f"Compose đang truyền role quản trị/migration '{actual_user}' vào {svc} (DB_USER); bắt buộc là '{expected_role}'")
    elif db_mode == "external":
        if not re.fullmatch(rf"{re.escape(expected_role)}(\.[A-Za-z0-9][A-Za-z0-9_-]*)?", actual_user):
            emit(uvar, f"Compose đang truyền DB_USER='{actual_user}' vào {svc}, không khớp '{expected_role}'")
    else:
        if actual_user != expected_role:
            emit(uvar, f"Compose đang truyền DB_USER='{actual_user}' vào {svc}, bắt buộc là '{expected_role}'")

    if is_weak(actual_pass):
        emit(pvar, f"Compose đang truyền DB_PASSWORD yếu/mặc định vào {svc}")
    elif db_mode == "vps" and pg_pass and actual_pass == pg_pass:
        emit(pvar, f"Compose đang truyền DB_PASSWORD trùng POSTGRES_PASSWORD vào {svc}")
    elif mig_pass and actual_pass == mig_pass:
        emit(pvar, f"Compose đang truyền DB_PASSWORD trùng FLYWAY_PASSWORD vào {svc}")

    if env.get("FLYWAY_ENABLED", "").lower() == "true":
        emit("FLYWAY_ENABLED", f"container runtime {svc} vẫn nhận FLYWAY_ENABLED=true trong Compose")
    for fvar in ("FLYWAY_USER", "FLYWAY_PASSWORD", "FLYWAY_URL"):
        if env.get(fvar, ""):
            emit(fvar, f"container runtime {svc} vẫn nhận biến migration {fvar} trong Compose")
    if env.get("JWT_ALLOW_EPHEMERAL_KEY", "").lower() == "true":
        emit("JWT_ALLOW_EPHEMERAL_KEY", f"container runtime {svc} vẫn bật JWT_ALLOW_EPHEMERAL_KEY=true")
    if env.get("SEED_USERS_ENABLED", "").lower() == "true":
        emit("SEED_USERS_ENABLED", f"container runtime {svc} vẫn bật SEED_USERS_ENABLED=true")
    if env.get("SEED_USER_PASSWORD", ""):
        emit("SEED_USER_PASSWORD", f"container runtime {svc} vẫn nhận SEED_USER_PASSWORD")

# 2. Kiểm tra thông tin broker / gateway / web sau khi Compose phân tích
mqtt_env = svc_env("mqtt-broker")
if is_weak(mqtt_env.get("MQTT_PASSWORD", "")):
    emit("MQTT_PASSWORD", "Compose đang truyền MQTT_PASSWORD yếu/mặc định cho mqtt-broker")
if mqtt_env.get("MQTT_USERNAME", "").lower() == "guest":
    emit("MQTT_USERNAME", "Compose đang truyền MQTT_USERNAME=guest cho mqtt-broker")
rendered_nodes = mqtt_env.get("MQTT_NODE_ACCOUNTS", "").strip()
if not rendered_nodes:
    emit("MQTT_NODE_ACCOUNTS", "Compose đang truyền MQTT_NODE_ACCOUNTS trống cho mqtt-broker")
else:
    for item in rendered_nodes.split(","):
        if not item:
            continue
        if ":" not in item:
            emit("MQTT_NODE_ACCOUNTS", f"Compose đang truyền mục MQTT_NODE_ACCOUNTS sai định dạng cho mqtt-broker: '{item}'")
            continue
        nmac, npass = item.split(":", 1)
        if not re.fullmatch(r"[0-9A-F]{12}", nmac) or not npass:
            emit("MQTT_NODE_ACCOUNTS", f"Compose đang truyền mục '{nmac}' sai định dạng cho mqtt-broker")
        elif is_weak(npass):
            emit("MQTT_NODE_ACCOUNTS", f"Compose đang truyền mật khẩu yếu/mặc định cho bo mạch '{nmac}' trên mqtt-broker")

iot_env = svc_env("svc-iot-device")
if is_weak(iot_env.get("MQTT_PASSWORD", "")):
    emit("MQTT_PASSWORD", "Compose đang truyền MQTT_PASSWORD yếu/mặc định cho svc-iot-device")

rmq_env = svc_env("event-bus")
if is_weak(rmq_env.get("RABBITMQ_DEFAULT_PASS", "")):
    emit("RABBITMQ_DEFAULT_PASS", "Compose đang truyền RABBITMQ_DEFAULT_PASS yếu/mặc định cho event-bus")
if rmq_env.get("RABBITMQ_DEFAULT_USER", "").lower() == "guest":
    emit("RABBITMQ_DEFAULT_USER", "Compose đang truyền RABBITMQ_DEFAULT_USER=guest cho event-bus")

for jsvc in ("svc-identity", "svc-pond-config", "svc-iot-device"):
    jenv = svc_env(jsvc)
    if jenv.get("RABBITMQ_USERNAME", "").lower() == "guest":
        emit("RABBITMQ_DEFAULT_USER", f"Compose đang truyền RABBITMQ_USERNAME=guest cho {jsvc}")
    if is_weak(jenv.get("RABBITMQ_PASSWORD", "")):
        emit("RABBITMQ_DEFAULT_PASS", f"Compose đang truyền RABBITMQ_PASSWORD yếu/mặc định cho {jsvc}")

if db_mode == "vps":
    pg_env = svc_env("postgres")
    if is_weak(pg_env.get("POSTGRES_PASSWORD", "")):
        emit("POSTGRES_PASSWORD", "Compose đang truyền POSTGRES_PASSWORD yếu/mặc định cho postgres")

kong_env = svc_env("api-gateway")
expected_web_origin = f"https://{web_domain}"
expected_api_url = f"https://{api_domain}"
if kong_env.get("KONG_CORS_ORIGINS", "") != expected_web_origin or "*" in kong_env.get("KONG_CORS_ORIGINS", ""):
    emit("KONG_CORS_ORIGINS", f"Compose đang truyền KONG_CORS_ORIGINS='{kong_env.get('KONG_CORS_ORIGINS', '')}' cho api-gateway (phải là '{expected_web_origin}')")
if iot_env.get("WS_ALLOWED_ORIGIN_PATTERNS", "") != expected_web_origin or "*" in iot_env.get("WS_ALLOWED_ORIGIN_PATTERNS", ""):
    emit("WS_ALLOWED_ORIGIN_PATTERNS", f"Compose đang truyền WS_ALLOWED_ORIGIN_PATTERNS='{iot_env.get('WS_ALLOWED_ORIGIN_PATTERNS', '')}' cho svc-iot-device (phải là '{expected_web_origin}')")
web_env = svc_env("web")
if web_env.get("VITE_KONG_BASE_URL", "") != expected_api_url:
    emit("VITE_KONG_BASE_URL", f"Compose đang truyền VITE_KONG_BASE_URL='{web_env.get('VITE_KONG_BASE_URL', '')}' cho web (phải là '{expected_api_url}')")

# 3. Kiểm tra chỉ mở đúng các cổng công khai 80, 443, 8883 (từ chối cả cổng ngẫu nhiên không ghi published)
allowed_ports = {"80", "443", "8883"}
for svc_name, svc_def in services.items():
    for port in (svc_def or {}).get("ports") or []:
        pub = str(port.get("published", "") or "") if isinstance(port, dict) else str(port)
        if pub not in allowed_ports:
            emit("COMPOSE_PORTS", f"service '{svc_name}' đang publish cổng không được phép ra host: {pub or '(ephemeral)'}")
PY
    then
      add_error "COMPOSE_CONFIG" "Không phân tích được kết quả JSON từ Docker Compose."
    else
      while IFS=$'\t' read -r err_var err_msg; do
        err_var="${err_var%$'\r'}"
        err_msg="${err_msg%$'\r'}"
        [ -z "$err_var" ] && continue
        add_error "$err_var" "$err_msg"
      done < "$RENDERED_CHECKS"
    fi
  fi
fi

# 7. Kiểm tra tệp khóa JWT & chứng chỉ TLS trên VPS
if [ "$SKIP_FILE_CHECKS" -eq 0 ]; then
  SECRETS_DIR="${ENV_MAP[VPS_SECRETS_DIR]:-/etc/aquacare/secrets}"
  CERTS_DIR="${ENV_MAP[VPS_CERTS_DIR]:-/etc/aquacare/certs}"

  JWT_PRIV="${SECRETS_DIR}/jwt/jwt-private.pem"
  JWT_PUB="${SECRETS_DIR}/jwt/jwt-public.pem"

  if [ ! -r "$JWT_PRIV" ]; then
    add_error "VPS_SECRETS_DIR" "thiếu hoặc không đọc được khóa ký JWT: ${JWT_PRIV}"
  elif grep -q '^-----BEGIN RSA PRIVATE KEY-----$' "$JWT_PRIV"; then
    add_error "VPS_SECRETS_DIR" "${JWT_PRIV} ở định dạng PKCS#1; svc-identity yêu cầu PKCS#8 (-----BEGIN PRIVATE KEY-----)"
  elif ! grep -q '^-----BEGIN PRIVATE KEY-----$' "$JWT_PRIV"; then
    add_error "VPS_SECRETS_DIR" "${JWT_PRIV} không phải file PKCS#8 PEM hợp lệ"
  fi

  if [ ! -r "$JWT_PUB" ]; then
    add_error "VPS_SECRETS_DIR" "thiếu hoặc không đọc được khóa công khai JWT: ${JWT_PUB}"
  elif ! grep -q '^-----BEGIN PUBLIC KEY-----$' "$JWT_PUB"; then
    add_error "VPS_SECRETS_DIR" "${JWT_PUB} không phải file X.509 PEM PUBLIC KEY hợp lệ"
  fi

  if [ "$CHECK_CERTS" -eq 1 ]; then
    for cert_path in \
      "${CERTS_DIR}/kong/fullchain.pem" \
      "${CERTS_DIR}/kong/privkey.pem" \
      "${CERTS_DIR}/mosquitto/ca.crt" \
      "${CERTS_DIR}/mosquitto/server.crt" \
      "${CERTS_DIR}/mosquitto/server.key"
    do
      if [ ! -r "$cert_path" ]; then
        add_error "VPS_CERTS_DIR" "thiếu hoặc không đọc được tệp chứng chỉ TLS: ${cert_path} (chạy issue-certs.sh trước)"
      fi
    done
    if [ -e "${CERTS_DIR}/mosquitto/ca.key" ]; then
      add_error "VPS_CERTS_DIR" "phát hiện ${CERTS_DIR}/mosquitto/ca.key — không đặt ca.key khi dùng chứng chỉ CA công khai"
    fi
  fi
fi

if [ "$ERROR_COUNT" -gt 0 ]; then
  echo "FAIL: Phát hiện ${ERROR_COUNT} lỗi cấu hình môi trường VPS. Đã dừng triển khai." >&2
  exit 1
fi

echo "OK: Cấu hình môi trường VPS hợp lệ (${VPS_ENV_FILE})."
