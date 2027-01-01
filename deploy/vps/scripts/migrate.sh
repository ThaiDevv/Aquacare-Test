#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Chạy Flyway migration độc lập bằng container tạm (--rm) trên aquacare-net.
# Container microservice runtime KHÔNG BAO GIỜ giữ tài khoản migration (S3-14).
#
# Hỗ trợ:
#   --source-dir <dir>   : thư mục chứa mã nguồn/SQL của revision đích (mặc định: repo root)
#   --current-dir <dir>  : thư mục revision hiện tại để quét đủ bảng lịch sử khi rollback
#   --validate-only      : chỉ kiểm tra tương thích schema (read-only), không chạy migrate
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../.." && pwd)"

# shellcheck source=deploy/vps/scripts/lib-compose-env.sh
source "${SCRIPT_DIR}/lib-compose-env.sh"

MIGRATION_ENV_FILE="${MIGRATION_ENV_FILE:-/etc/aquacare/migration.env}"
FLYWAY_IMAGE="${FLYWAY_IMAGE:-flyway/flyway:10}"
SOURCE_DIR="$REPO_ROOT"
CURRENT_DIR="$REPO_ROOT"
VALIDATE_ONLY=0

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
    --migration-env) require_opt_arg "$1" "$#"; MIGRATION_ENV_FILE="$2"; shift 2 ;;
    --source-dir) require_opt_arg "$1" "$#"; SOURCE_DIR="$2"; shift 2 ;;
    --current-dir) require_opt_arg "$1" "$#"; CURRENT_DIR="$2"; shift 2 ;;
    --validate-only) VALIDATE_ONLY=1; shift ;;
    -h|--help)
      echo "Cách dùng: sudo $0 [--migration-env /etc/aquacare/migration.env] [--source-dir <dir>] [--current-dir <dir>] [--validate-only]"
      exit 0
      ;;
    *)
      echo "ERROR: Tham số không hợp lệ: $1" >&2
      exit 1
      ;;
  esac
done

if [ ! -f "$MIGRATION_ENV_FILE" ]; then
  echo "ERROR: Không tìm thấy file cấu hình migration: ${MIGRATION_ENV_FILE}" >&2
  exit 1
fi

if [ ! -d "$SOURCE_DIR" ]; then
  echo "ERROR: Không tìm thấy thư mục nguồn migration: ${SOURCE_DIR}" >&2
  exit 1
fi

FLYWAY_URL_VAL="$(read_dotenv_var "$MIGRATION_ENV_FILE" FLYWAY_URL)"
FLYWAY_USER_VAL="$(read_dotenv_var "$MIGRATION_ENV_FILE" FLYWAY_USER)"
FLYWAY_PASS_VAL="$(read_dotenv_var "$MIGRATION_ENV_FILE" FLYWAY_PASSWORD)"
HISTORY_SCHEMA="$(read_dotenv_var "$MIGRATION_ENV_FILE" FLYWAY_HISTORY_SCHEMA)"
HISTORY_SCHEMA="${HISTORY_SCHEMA:-flyway_admin}"

for req in FLYWAY_URL_VAL FLYWAY_USER_VAL FLYWAY_PASS_VAL; do
  if [ -z "${!req}" ]; then
    echo "ERROR: Thiếu biến ${req%_VAL} trong ${MIGRATION_ENV_FILE}" >&2
    exit 1
  fi
done

DOCKER_NET_ARGS=()
if docker network inspect aquacare-net >/dev/null 2>&1; then
  DOCKER_NET_ARGS=(--network aquacare-net)
elif printf '%s' "$FLYWAY_URL_VAL" | grep -Eq '^jdbc:postgresql://(postgres|aquacare-postgres)([:/?]|$)'; then
  echo "ERROR: Chưa có mạng Docker 'aquacare-net' cho PostgreSQL nội bộ. Hãy chạy qua deploy.sh hoặc khởi động postgres trước." >&2
  exit 1
fi

TMP_DIR="$(mktemp -d)"
cleanup() {
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

# Tạo env-file đã chuẩn hóa (bỏ comment/ngoặc) với quyền 0600 để truyền an toàn vào docker run
CLEAN_MIG_ENV="${TMP_DIR}/migration.clean.env"
EMPTY_SQL_DIR="${TMP_DIR}/empty-sql"
mkdir -p "$EMPTY_SQL_DIR"
chmod 0755 "$EMPTY_SQL_DIR"
umask 077
cat > "$CLEAN_MIG_ENV" <<EOF
FLYWAY_URL=${FLYWAY_URL_VAL}
FLYWAY_USER=${FLYWAY_USER_VAL}
FLYWAY_PASSWORD=${FLYWAY_PASS_VAL}
FLYWAY_HISTORY_SCHEMA=${HISTORY_SCHEMA}
EOF
chmod 0600 "$CLEAN_MIG_ENV"

# Thu thập đầy đủ danh sách dịch vụ (7 dịch vụ chuẩn + mọi svc-* ở revision đích và revision hiện tại)
# để phát hiện cả trường hợp dịch vụ mới thêm migration ở bản mới nhưng chưa có file SQL ở bản rollback.
declare -A SVC_SET=()
for base_svc in \
  svc-identity \
  svc-pond-config \
  svc-iot-device \
  svc-feeding-vision \
  svc-ai-rag \
  svc-commerce-ops \
  svc-notification
do
  SVC_SET["$base_svc"]=1
done

for scan_root in "$SOURCE_DIR" "$CURRENT_DIR"; do
  [ -d "${scan_root}/services" ] || continue
  for d in "${scan_root}"/services/svc-*; do
    [ -d "$d" ] || continue
    s="$(basename "$d")"
    [ "$s" = "svc-common" ] && continue
    SVC_SET["$s"]=1
  done
done

mapfile -t ALL_SERVICES < <(printf '%s\n' "${!SVC_SET[@]}" | sort)

run_flyway() {
  local sql_dir="$1"
  local history_table="$2"
  shift 2
  docker run --rm \
    "${DOCKER_NET_ARGS[@]}" \
    --env-file "$(to_tool_path "$CLEAN_MIG_ENV")" \
    -v "$(to_tool_path "$sql_dir"):/flyway/sql:ro" \
    "$FLYWAY_IMAGE" \
    -defaultSchema="$HISTORY_SCHEMA" \
    -schemas="$HISTORY_SCHEMA" \
    -table="$history_table" \
    "$@"
}

# Pha 1: Kiểm tra tương thích schema (read-only) trên toàn bộ dịch vụ trước khi áp bất kỳ migration nào.
# Chặn rollback nếu DB đã áp migration mới hơn (missing applied migration), sai checksum hoặc có bản ghi lỗi.
echo "Đang kiểm tra tương thích schema Flyway với nguồn ${SOURCE_DIR}..."
SERVICES_WITH_SQL=()
for svc_name in "${ALL_SERVICES[@]}"; do
  mig_dir="${SOURCE_DIR}/services/${svc_name}/src/main/resources/db/migration"
  history_table="flyway_history_$(printf '%s' "$svc_name" | tr '-' '_')"

  if [ -d "$mig_dir" ] && [ -n "$(find "$mig_dir" -maxdepth 1 -type f \( -name 'V*.sql' -o -name 'R__*.sql' \) -print -quit)" ]; then
    sql_mount="$mig_dir"
    SERVICES_WITH_SQL+=("$svc_name")
  else
    sql_mount="$EMPTY_SQL_DIR"
  fi

  validate_log="${TMP_DIR}/validate-${svc_name}.log"
  if ! run_flyway "$sql_mount" "$history_table" \
      -ignoreMigrationPatterns="*:pending" \
      -outOfOrder=false \
      validate > "$validate_log" 2>&1; then
    echo "ERROR: Schema CSDL hiện tại KHÔNG tương thích với revision nguồn (${SOURCE_DIR}) tại dịch vụ '${svc_name}' (bảng ${HISTORY_SCHEMA}.${history_table})." >&2
    echo "Đã chặn triển khai/rollback để tránh chạy image cũ trên schema mới hơn hoặc lệch checksum migration." >&2
    cat "$validate_log" >&2
    exit 1
  fi
done

echo "OK: Schema CSDL tương thích với toàn bộ ${#ALL_SERVICES[@]} dịch vụ tại ${SOURCE_DIR}."

if [ "$VALIDATE_ONLY" -eq 1 ]; then
  exit 0
fi

# Pha 2: Chạy Flyway migrate cho từng dịch vụ có tệp V*.sql ở revision đích
MIGRATED_COUNT=0
for svc_name in "${SERVICES_WITH_SQL[@]}"; do
  mig_dir="${SOURCE_DIR}/services/${svc_name}/src/main/resources/db/migration"
  history_table="flyway_history_$(printf '%s' "$svc_name" | tr '-' '_')"

  echo "Đang chạy Flyway migration cho ${svc_name} (bảng lịch sử: ${HISTORY_SCHEMA}.${history_table})..."
  run_flyway "$mig_dir" "$history_table" \
    -validateOnMigrate=true \
    -outOfOrder=false \
    -baselineOnMigrate=true \
    -baselineVersion=0 \
    -createSchemas=false \
    migrate

  MIGRATED_COUNT=$((MIGRATED_COUNT + 1))
done

echo "OK: Đã hoàn tất Flyway migration cho ${MIGRATED_COUNT} dịch vụ (container tạm đã tự xóa)."
