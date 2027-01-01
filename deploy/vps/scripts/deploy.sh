#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Script triển khai và cập nhật hệ thống AquaCare trên VPS Ubuntu (S3-14)
# Mặc định PULL toàn bộ image dựng sẵn từ GHCR (GitHub Actions), KHÔNG build trên VPS.
#
# Bảo đảm tính nhất quán & an toàn rollback:
#   - Cấu hình Compose/Kong/Mosquitto, PostgreSQL bootstrap SQL (đóng gói sẵn trong
#     image aquacare-postgres), SQL Flyway và Docker images LUÔN dùng cùng một Git
#     revision (đối chiếu Git ref và đủ 10/10 label OCI org.opencontainers.image.revision
#     khi DB_MODE=vps, hoặc 9/9 khi DB_MODE=external).
#   - Mọi lệnh Docker Compose (`config`, `pull`, `build`, `up`, `ps`) đều dùng
#     CÙNG một môi trường đã lọc sạch biến shell, chỉ nhận cấu hình từ vps.env.
#   - Cả bước Flyway validate (read-only) lẫn migrate đều gắn CÙNG bản SQL sạch
#     của commit đích từ worktree tạm (không bị ảnh hưởng bởi file chưa track).
#   - Chỉ ghi IMAGE_TAG mới vào vps.env SAU KHI toàn bộ bước kiểm tra, khởi chạy
#     và xác minh healthy thành công.
# =============================================================================

# Các biến trạng thái dùng trong trap EXIT phải ở phạm vi toàn cục (không khai báo local trong main)
REPO_ROOT=""
ORIG_HEAD=""
ORIG_BRANCH=""
TMP_ROOT=""
STAGE_DIR=""
STAGED_COMMIT=""
REPO_SWITCHED=0
SWITCHED_COMMIT=""
FF_MERGED=0
STACK_TOUCHED=0

main() {
  local SCRIPT_DIR
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  REPO_ROOT="$(cd "${SCRIPT_DIR}/../../.." && pwd)"

  # Nạp thư viện lọc môi trường Compose & đọc dotenv dùng chung
  # shellcheck source=deploy/vps/scripts/lib-compose-env.sh
  source "${SCRIPT_DIR}/lib-compose-env.sh"

  local VPS_ENV_FILE="${VPS_ENV_FILE:-/etc/aquacare/vps.env}"
  local MIGRATION_ENV_FILE="${MIGRATION_ENV_FILE:-/etc/aquacare/migration.env}"
  local DO_UPDATE=0
  local SKIP_MIGRATE=0
  local SKIP_PULL=0
  local LOCAL_BUILD=0
  local TAG_OVERRIDE=""
  local REVISION_OVERRIDE=""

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
      --update) DO_UPDATE=1; shift ;;
      --tag) require_opt_arg "$1" "$#"; TAG_OVERRIDE="$2"; shift 2 ;;
      --revision) require_opt_arg "$1" "$#"; REVISION_OVERRIDE="$2"; shift 2 ;;
      --env-file) require_opt_arg "$1" "$#"; VPS_ENV_FILE="$2"; shift 2 ;;
      --migration-env) require_opt_arg "$1" "$#"; MIGRATION_ENV_FILE="$2"; shift 2 ;;
      --skip-migrate) SKIP_MIGRATE=1; shift ;;
      --skip-pull) SKIP_PULL=1; shift ;;
      --local-build) LOCAL_BUILD=1; shift ;;
      -h|--help)
        cat <<EOF
Cách dùng:
  sudo $0 [--update] [--tag <version-tag>] [--revision <git-ref>] [--env-file /etc/aquacare/vps.env] [--migration-env /etc/aquacare/migration.env] [--skip-migrate] [--skip-pull] [--local-build]

Ví dụ:
  sudo $0                           # Pull tag đang cấu hình trong vps.env và chạy cùng đúng revision
  sudo $0 --update --tag v0.3.0-rc1 # Fetch Git + đồng bộ cấu hình/SQL/image đúng phiên bản v0.3.0-rc1
  sudo $0 --tag sha-1a2b3c4         # Rollback đồng bộ cấu hình, SQL và image về commit 1a2b3c4 (tự chặn nếu schema không tương thích)
EOF
        exit 0
        ;;
      *)
        echo "ERROR: Tham số không hợp lệ: $1" >&2
        exit 1
        ;;
    esac
  done

  if [ ! -f "$VPS_ENV_FILE" ]; then
    echo "ERROR: Không tìm thấy file cấu hình VPS: ${VPS_ENV_FILE}" >&2
    exit 1
  fi

  if [ -n "$TAG_OVERRIDE" ] && ! printf '%s' "$TAG_OVERRIDE" | grep -Eq '^[A-Za-z0-9._-]+$'; then
    echo "ERROR: Giá trị --tag không hợp lệ: '${TAG_OVERRIDE}'" >&2
    exit 1
  fi

  cd "$REPO_ROOT"

  if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "ERROR: ${REPO_ROOT} không phải thư mục Git hợp lệ." >&2
    exit 1
  fi

  ORIG_HEAD="$(git rev-parse HEAD)"
  ORIG_BRANCH="$(git symbolic-ref --quiet --short HEAD || true)"

  TMP_ROOT="$(mktemp -d)"
  mkdir -p "${TMP_ROOT}/private" "${TMP_ROOT}/scripts"
  chmod 0700 "${TMP_ROOT}/private"

  # Lưu bản sao thư viện, validator & migrate.sh hiện tại vào TMP_ROOT để kể cả khi rollback về
  # commit cũ hơn, các cơ chế kiểm tra tương thích schema và bảo mật vẫn hoạt động đầy đủ.
  cp "${SCRIPT_DIR}/lib-compose-env.sh" "${TMP_ROOT}/scripts/lib-compose-env.sh"
  cp "${SCRIPT_DIR}/validate-env.sh" "${TMP_ROOT}/scripts/validate-env.sh"
  cp "${SCRIPT_DIR}/migrate.sh" "${TMP_ROOT}/scripts/migrate.sh"
  local VALIDATOR_SCRIPT="${TMP_ROOT}/scripts/validate-env.sh"
  local MIGRATE_SCRIPT="${TMP_ROOT}/scripts/migrate.sh"

  cleanup() {
    local rc=$?
    if [ -n "${STAGE_DIR:-}" ] && [ -d "${STAGE_DIR}" ]; then
      git -C "${REPO_ROOT}" worktree remove --force "${STAGE_DIR}" >/dev/null 2>&1 || rm -rf "${STAGE_DIR}"
      STAGE_DIR=""
      STAGED_COMMIT=""
    fi
    # Nếu lỗi xảy ra sau khi chuyển REPO_ROOT nhưng trước khi chạy `compose up`,
    # CHỈ tự động khôi phục khi HEAD vẫn đúng commit do script chuyển tới và cả index lẫn working tree còn sạch.
    # Tuyệt đối không dùng `reset --hard` để tránh xóa mất thay đổi cục bộ của tiến trình khác.
    if [ "$rc" -ne 0 ] && [ "${REPO_SWITCHED:-0}" -eq 1 ] && [ "${STACK_TOUCHED:-0}" -eq 0 ]; then
      local cur_head="" cur_branch="" head_matches=0 worktree_clean=0 restored=0
      cur_head="$(git -C "${REPO_ROOT}" rev-parse HEAD 2>/dev/null || true)"
      cur_branch="$(git -C "${REPO_ROOT}" symbolic-ref --quiet --short HEAD 2>/dev/null || true)"

      if [ -n "${SWITCHED_COMMIT:-}" ] && [ "$cur_head" = "${SWITCHED_COMMIT}" ]; then
        if [ "${FF_MERGED:-0}" -eq 1 ]; then
          [ -n "${ORIG_BRANCH:-}" ] && [ "$cur_branch" = "${ORIG_BRANCH}" ] && head_matches=1
        else
          head_matches=1
        fi
      fi

      if git -C "${REPO_ROOT}" diff --quiet 2>/dev/null \
         && git -C "${REPO_ROOT}" diff --cached --quiet 2>/dev/null \
         && [ -z "$(git -C "${REPO_ROOT}" status --porcelain --untracked-files=no 2>/dev/null || printf 'ERR')" ]; then
        worktree_clean=1
      fi

      if [ "$head_matches" -eq 1 ] && [ "$worktree_clean" -eq 1 ]; then
        echo "Đang khôi phục an toàn thư mục Git về revision trước đó (${ORIG_HEAD:0:7})..." >&2
        if [ "${FF_MERGED:-0}" -eq 1 ] && [ -n "${ORIG_BRANCH:-}" ]; then
          if git -C "${REPO_ROOT}" reset -q --merge "${ORIG_HEAD}" 2>/dev/null; then
            restored=1
          fi
        elif [ -n "${ORIG_BRANCH:-}" ] \
             && [ "$(git -C "${REPO_ROOT}" rev-parse --verify --quiet "refs/heads/${ORIG_BRANCH}^{commit}" 2>/dev/null || true)" = "${ORIG_HEAD}" ]; then
          if git -C "${REPO_ROOT}" checkout -q "${ORIG_BRANCH}" 2>/dev/null; then
            restored=1
          fi
        else
          if git -C "${REPO_ROOT}" checkout -q --detach "${ORIG_HEAD}" 2>/dev/null; then
            restored=1
          fi
        fi
      fi

      if [ "$restored" -ne 1 ]; then
        echo "CẢNH BÁO: Không tự động khôi phục thư mục Git ${REPO_ROOT} vì phát hiện thay đổi cục bộ hoặc HEAD đã đổi ngoài ý muốn." >&2
        echo "  - Revision trước khi triển khai : ${ORIG_HEAD:0:7} (full: ${ORIG_HEAD}${ORIG_BRANCH:+, branch: ${ORIG_BRANCH}})" >&2
        echo "  - Revision script đã chuyển tới : ${SWITCHED_COMMIT:0:7} (full: ${SWITCHED_COMMIT})" >&2
        if [ -n "$cur_head" ]; then
          echo "  - HEAD hiện tại                 : ${cur_head:0:7} (full: ${cur_head})" >&2
        else
          echo "  - HEAD hiện tại                 : không xác định" >&2
        fi
        echo "Đã giữ nguyên toàn bộ thay đổi cục bộ. Hãy kiểm tra 'git -C ${REPO_ROOT} status' và xử lý thủ công an toàn." >&2
      fi
    fi
    if [ -n "${TMP_ROOT:-}" ] && [ -d "${TMP_ROOT}" ]; then
      rm -rf "${TMP_ROOT}"
    fi
    if [ -n "${REPO_ROOT:-}" ] && [ -d "${REPO_ROOT}" ]; then
      git -C "${REPO_ROOT}" worktree prune >/dev/null 2>&1 || true
    fi
  }
  trap cleanup EXIT

  local DB_MODE IMAGE_REGISTRY_VAL ENV_IMAGE_TAG IMAGE_TAG_VAL
  DB_MODE="$(read_dotenv_var "$VPS_ENV_FILE" DB_MODE)"
  IMAGE_REGISTRY_VAL="$(read_dotenv_var "$VPS_ENV_FILE" IMAGE_REGISTRY)"
  IMAGE_REGISTRY_VAL="${IMAGE_REGISTRY_VAL:-ghcr.io/ngnsusinn}"
  ENV_IMAGE_TAG="$(read_dotenv_var "$VPS_ENV_FILE" IMAGE_TAG)"
  IMAGE_TAG_VAL="${TAG_OVERRIDE:-$ENV_IMAGE_TAG}"
  IMAGE_TAG_VAL="${IMAGE_TAG_VAL:-latest}"

  ensure_clean_worktree() {
    if ! git -C "$REPO_ROOT" diff --quiet \
       || ! git -C "$REPO_ROOT" diff --cached --quiet \
       || [ -n "$(git -C "$REPO_ROOT" status --porcelain --untracked-files=no)" ]; then
      echo "ERROR: Thư mục Git ${REPO_ROOT} đang có thay đổi chưa commit ở tệp đã được Git theo dõi. Hãy commit/stash/dọn sạch trước khi triển khai." >&2
      exit 1
    fi
  }

  resolve_git_ref_commit() {
    local ref="$1"
    local candidate resolved
    for candidate in \
      "refs/tags/${ref}^{commit}" \
      "refs/remotes/origin/${ref}^{commit}" \
      "refs/heads/${ref}^{commit}" \
      "${ref}^{commit}"
    do
      if resolved="$(git rev-parse --verify --quiet "$candidate" 2>/dev/null)"; then
        printf '%s' "$resolved"
        return 0
      fi
    done
    return 1
  }

  resolve_commit_from_tag() {
    local tag="$1"
    local sha_part resolved
    if [[ "$tag" == sha-* ]]; then
      if [[ ! "$tag" =~ ^sha-([0-9a-fA-F]{7,64})$ ]]; then
        return 3
      fi
      sha_part="${BASH_REMATCH[1]}"
      if resolved="$(git rev-parse --verify --quiet "${sha_part}^{commit}" 2>/dev/null)"; then
        printf '%s' "$resolved"
        return 0
      fi
      if [ "$DO_UPDATE" -eq 1 ]; then
        git fetch --quiet origin "$sha_part" >/dev/null 2>&1 || true
        if resolved="$(git rev-parse --verify --quiet "${sha_part}^{commit}" 2>/dev/null)"; then
          printf '%s' "$resolved"
          return 0
        fi
      fi
      return 2
    fi

    if resolved="$(git rev-parse --verify --quiet "refs/tags/${tag}^{commit}" 2>/dev/null)"; then
      printf '%s' "$resolved"
      return 0
    fi
    if [ "$DO_UPDATE" -eq 1 ] && resolved="$(git rev-parse --verify --quiet "refs/remotes/origin/${tag}^{commit}" 2>/dev/null)"; then
      printf '%s' "$resolved"
      return 0
    fi
    if resolved="$(git rev-parse --verify --quiet "refs/heads/${tag}^{commit}" 2>/dev/null)"; then
      printf '%s' "$resolved"
      return 0
    fi
    if resolved="$(git rev-parse --verify --quiet "refs/remotes/origin/${tag}^{commit}" 2>/dev/null)"; then
      printf '%s' "$resolved"
      return 0
    fi
    return 1
  }

  # Luôn tạo worktree sạch tách biệt cho commit đích (kể cả khi trùng ORIG_HEAD)
  # để cả bước validate, local-build và Flyway migrate chỉ đọc đúng mã nguồn/SQL đã commit,
  # tuyệt đối không dính tệp chưa track như V3__scratch.sql trong thư mục làm việc.
  stage_revision_dir() {
    local target_commit="$1"
    ensure_clean_worktree
    if [ -n "$STAGE_DIR" ] && [ -d "$STAGE_DIR" ] && [ "$STAGED_COMMIT" = "$target_commit" ]; then
      ACTIVE_DIR="$STAGE_DIR"
      return 0
    fi
    if [ -n "$STAGE_DIR" ] && [ -d "$STAGE_DIR" ]; then
      git -C "$REPO_ROOT" worktree remove --force "$STAGE_DIR" >/dev/null 2>&1 || rm -rf "$STAGE_DIR"
      STAGE_DIR=""
      STAGED_COMMIT=""
    fi
    STAGE_DIR="${TMP_ROOT}/stage-${target_commit:0:12}"
    git -C "$REPO_ROOT" worktree add --quiet --detach "$STAGE_DIR" "$target_commit"
    if [ -d "${STAGE_DIR}/services" ]; then
      chmod -R a+rX "${STAGE_DIR}/services"
    fi
    STAGED_COMMIT="$target_commit"
    ACTIVE_DIR="$STAGE_DIR"
  }

  run_compose_in() {
    local work_dir="$1"
    shift
    local -a unset_args=()
    collect_compose_unset_args unset_args "$VPS_ENV_FILE" "$work_dir"

    local -a extra_env=("IMAGE_TAG=${IMAGE_TAG_VAL}")
    collect_vps_config_hash_env extra_env "$work_dir"
    if [ "$DB_MODE" = "external" ]; then
      extra_env+=("POSTGRES_PASSWORD=unused_when_external_db")
    fi

    local -a cmd=(
      docker compose
      --project-directory "$(to_tool_path "$work_dir")"
      --env-file "$(to_tool_path "$VPS_ENV_FILE")"
      -f "$(to_tool_path "${work_dir}/docker-compose.yml")"
      -f "$(to_tool_path "${work_dir}/docker-compose.vps.yml")"
    )
    if [ "$DB_MODE" = "vps" ]; then
      cmd+=(--profile local-db)
    fi
    env "${unset_args[@]}" "${extra_env[@]}" "${cmd[@]}" "$@"
  }

  run_validation() {
    local compose_dir="$1"
    local -a validate_args=(
      --env-file "$VPS_ENV_FILE"
      --compose-dir "$compose_dir"
      --image-tag "$IMAGE_TAG_VAL"
      --check-certs
    )
    if [ "$SKIP_MIGRATE" -eq 0 ]; then
      validate_args+=(--migration-env "$MIGRATION_ENV_FILE")
    fi
    bash "$VALIDATOR_SCRIPT" "${validate_args[@]}"
  }

  # Kiểm tra xem compose tại thư mục chỉ định có dùng image aquacare-postgres tự dựng không.
  # Quy ước mã trả về:
  #   0: DB_MODE=vps và xác nhận Compose dùng đúng image aquacare-postgres tự dựng
  #   1: DB_MODE=external hoặc đã đọc danh sách image và xác nhận bản cũ dùng image PostgreSQL gốc (không dùng aquacare-postgres)
  #   2: Không thể đọc/xác định image PostgreSQL từ `docker compose config --images` (lỗi cấu hình / lệnh thất bại / output không xác định)
  compose_uses_managed_postgres_image() {
    local check_dir="$1"
    if [ "$DB_MODE" = "external" ]; then
      return 1
    fi
    if [ "$DB_MODE" != "vps" ]; then
      echo "ERROR: Giá trị DB_MODE='${DB_MODE}' không hợp lệ; không thể xác định cấu hình image PostgreSQL." >&2
      return 2
    fi
    local raw_images_out images_out expected_img err_file err_out
    expected_img="${IMAGE_REGISTRY_VAL}/aquacare-postgres:${IMAGE_TAG_VAL}"
    err_file="${TMP_ROOT}/private/compose-images.err"
    if ! raw_images_out="$(run_compose_in "$check_dir" config --images 2>"$err_file")"; then
      err_out="$(tr '\n' ' ' < "$err_file" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
      echo "ERROR: Không thể đọc danh sách Docker image từ Compose tại '${check_dir}' (docker compose config --images thất bại${err_out:+: ${err_out}})." >&2
      return 2
    fi
    images_out="$(printf '%s\n' "$raw_images_out" | tr -d '\r')"
    if [ -z "$(printf '%s' "$images_out" | tr -d '[:space:]')" ]; then
      echo "ERROR: Lệnh 'docker compose config --images' tại '${check_dir}' trả về danh sách rỗng; không thể xác định image PostgreSQL." >&2
      return 2
    fi
    if grep -Fx -- "$expected_img" <<< "$images_out" >/dev/null; then
      return 0
    fi
    if grep -Eq '(^|/)aquacare-postgres(:|@|$)' <<< "$images_out"; then
      echo "ERROR: Cấu hình Compose tại '${check_dir}' dùng image aquacare-postgres nhưng không khớp '${expected_img}'." >&2
      return 2
    fi
    if grep -Eq '^(docker\.io/)?(pgvector/pgvector|library/postgres|postgres)(:|@)' <<< "$images_out"; then
      return 1
    fi
    echo "ERROR: Không xác định được image dịch vụ postgres từ 'docker compose config --images' tại '${check_dir}'." >&2
    return 2
  }

  # Kiểm tra xem compose tại thư mục chỉ định có bind-mount host db/init vào /docker-entrypoint-initdb.d không
  compose_mounts_host_db_init() {
    local check_dir="$1"
    [ "$DB_MODE" = "vps" ] || return 1
    local rendered_cfg
    rendered_cfg="$(run_compose_in "$check_dir" config 2>/dev/null)" || return 1
    [[ "$rendered_cfg" == *"/docker-entrypoint-initdb.d"* ]]
  }

  # Bắt buộc kiểm tra đủ toàn bộ image kéo từ registry (10/10 khi DB_MODE=vps dùng
  # aquacare-postgres, hoặc 9/9 khi DB_MODE=external / rollback về commit cũ dùng
  # pgvector/pgvector:pg15) có cùng label OCI org.opencontainers.image.revision hợp lệ;
  # không bỏ qua lỗi docker image inspect hay image thiếu label.
  inspect_images_revision() {
    local check_dir="${1:-$ACTIVE_DIR}"
    local img_names=(
      aquacare-web
      aquacare-mqtt-broker
      aquacare-svc-identity
      aquacare-svc-pond-config
      aquacare-svc-iot-device
      aquacare-svc-commerce-ops
      aquacare-svc-notification
      aquacare-svc-feeding-vision
      aquacare-svc-ai-rag
    )
    local pg_img_rc=0
    compose_uses_managed_postgres_image "$check_dir" || pg_img_rc=$?
    if [ "$pg_img_rc" -eq 0 ]; then
      img_names=(aquacare-postgres "${img_names[@]}")
    elif [ "$pg_img_rc" -ne 1 ]; then
      echo "ERROR: Dừng trước khi tác động tới PostgreSQL/Flyway vì không xác định được cấu hình image PostgreSQL." >&2
      return 2
    fi
    local found_rev="" img full_ref rev err_out rc=0 checked=0
    local inspect_err_file="${TMP_ROOT}/private/inspect.err"
    for img in "${img_names[@]}"; do
      full_ref="${IMAGE_REGISTRY_VAL}/${img}:${IMAGE_TAG_VAL}"
      if ! rev="$(docker image inspect -f '{{if and .Config .Config.Labels}}{{index .Config.Labels "org.opencontainers.image.revision"}}{{end}}' "$full_ref" 2>"$inspect_err_file")"; then
        err_out="$(tr '\n' ' ' < "$inspect_err_file" | tr -d '\r')"
        echo "ERROR: Không thể inspect Docker image '${full_ref}': ${err_out:-docker image inspect thất bại}." >&2
        rc=2
        continue
      fi
      rev="$(printf '%s' "$rev" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
      if [ -z "$rev" ] || [ "$rev" = "<no value>" ]; then
        echo "ERROR: Image '${full_ref}' thiếu label bắt buộc 'org.opencontainers.image.revision'." >&2
        rc=2
        continue
      fi
      if ! printf '%s' "$rev" | grep -Eq '^[0-9a-fA-F]{7,64}$'; then
        echo "ERROR: Image '${full_ref}' có label 'org.opencontainers.image.revision' không hợp lệ ('${rev}')." >&2
        rc=2
        continue
      fi
      rev="$(printf '%s' "$rev" | tr '[:upper:]' '[:lower:]')"
      checked=$((checked + 1))
      if [ -z "$found_rev" ]; then
        found_rev="$rev"
      elif [ "$found_rev" != "$rev" ]; then
        echo "ERROR: Các image của tag '${IMAGE_TAG_VAL}' không cùng Git revision (${found_rev} vs ${rev} ở ${img})." >&2
        rc=2
      fi
    done

    if [ "$rc" -ne 0 ] || [ "$checked" -ne "${#img_names[@]}" ] || [ -z "$found_rev" ]; then
      echo "ERROR: Yêu cầu kiểm tra đủ ${#img_names[@]}/${#img_names[@]} image có cùng label 'org.opencontainers.image.revision' hợp lệ trước khi chuyển phiên bản (hợp lệ: ${checked}/${#img_names[@]})." >&2
      return 2
    fi
    printf '%s' "$found_rev"
    return 0
  }

  wait_container_healthy() {
    local container="$1"
    local timeout="${2:-180}"
    local elapsed=0
    local status=""
    while [ "$elapsed" -lt "$timeout" ]; do
      status="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else if .State.Running}}running{{else}}stopped{{end}}' "$container" 2>/dev/null | tr -d '\r' || echo missing)"
      if [ "$status" = "healthy" ]; then
        return 0
      fi
      if [ "$status" = "stopped" ] || [ "$status" = "missing" ]; then
        echo "ERROR: Container ${container} đã dừng (trạng thái: ${status}). Xem log: docker logs --tail 50 ${container}" >&2
        return 1
      fi
      sleep 3
      elapsed=$((elapsed + 3))
    done
    echo "ERROR: Hết thời gian chờ ${container} healthy (${timeout}s, hiện tại: ${status})." >&2
    return 1
  }

  persist_image_tag() {
    local new_tag="$1"
    if [ ! -w "$VPS_ENV_FILE" ]; then
      echo "Cảnh báo: Không có quyền ghi ${VPS_ENV_FILE}; bỏ qua lưu IMAGE_TAG=${new_tag}." >&2
      return 0
    fi
    local updated_tmp="${TMP_ROOT}/private/vps.env.updated"
    if grep -Eq '^[[:space:]]*(export[[:space:]]+)?IMAGE_TAG=' "$VPS_ENV_FILE"; then
      awk -v tag="$new_tag" '
        BEGIN { updated = 0 }
        /^[[:space:]]*(export[[:space:]]+)?IMAGE_TAG=/ {
          if (!updated) {
            print "IMAGE_TAG=" tag
            updated = 1
          }
          next
        }
        { print }
      ' "$VPS_ENV_FILE" > "$updated_tmp"
    else
      cat "$VPS_ENV_FILE" > "$updated_tmp"
      printf '\nIMAGE_TAG=%s\n' "$new_tag" >> "$updated_tmp"
    fi
    chmod 0600 "$updated_tmp"
    # Ghi đè nội dung trực tiếp để giữ nguyên inode, owner và quyền 0600 của vps.env
    cat "$updated_tmp" > "$VPS_ENV_FILE"
    rm -f "$updated_tmp"
    echo "Đã lưu IMAGE_TAG=${new_tag} vào ${VPS_ENV_FILE} sau khi triển khai thành công."
  }

  # Kiểm tra ngay thay đổi chưa commit ở tệp đã track (kể cả khi tag trùng HEAD),
  # trước khi tác động tới Git refs, image, PostgreSQL hay Flyway.
  ensure_clean_worktree

  # 1. Cập nhật refs/tags từ Git nếu bật --update (CHƯA đổi working tree)
  if [ "$DO_UPDATE" -eq 1 ]; then
    echo "=== [1/7] Tải danh sách nhánh & tag mới nhất từ Git (git fetch --tags --prune origin) ==="
    git fetch --tags --prune origin
  fi

  # 2. Phân giải Git revision đồng bộ cho cấu hình, SQL và image TRƯỚC khi build/pull (CHƯA ghi vps.env)
  echo "=== [2/7] Xác định revision đồng bộ cho cấu hình, SQL và image (tag: ${IMAGE_TAG_VAL}) ==="
  local TARGET_COMMIT=""
  local TAG_COMMIT=""
  local tag_rc=0
  TAG_COMMIT="$(resolve_commit_from_tag "$IMAGE_TAG_VAL")" || tag_rc=$?
  if [ "$tag_rc" -eq 3 ]; then
    echo "ERROR: Tag SHA '${IMAGE_TAG_VAL}' không hợp lệ (bắt buộc dạng sha-<7..64 ký tự hex>)." >&2
    exit 1
  elif [ "$tag_rc" -eq 2 ]; then
    echo "ERROR: Không tìm thấy commit tương ứng với tag '${IMAGE_TAG_VAL}' trong repo Git. Hãy chạy kèm --update." >&2
    exit 1
  fi

  if [ -n "$REVISION_OVERRIDE" ]; then
    if ! TARGET_COMMIT="$(resolve_git_ref_commit "$REVISION_OVERRIDE")"; then
      echo "ERROR: Không tìm thấy Git revision '${REVISION_OVERRIDE}' trong repo cục bộ. Hãy chạy kèm --update." >&2
      exit 1
    fi
    if [ -n "$TAG_COMMIT" ] && [ "$TAG_COMMIT" != "$TARGET_COMMIT" ]; then
      echo "ERROR: Tag '${IMAGE_TAG_VAL}' (commit ${TAG_COMMIT:0:7}) không khớp với --revision '${REVISION_OVERRIDE}' (commit ${TARGET_COMMIT:0:7})." >&2
      exit 1
    fi
  elif [ -n "$TAG_COMMIT" ]; then
    TARGET_COMMIT="$TAG_COMMIT"
  elif [ "$LOCAL_BUILD" -eq 1 ]; then
    if [ "$DO_UPDATE" -eq 1 ] && [ -n "$ORIG_BRANCH" ] && git rev-parse --verify --quiet "refs/remotes/origin/${ORIG_BRANCH}^{commit}" >/dev/null 2>&1; then
      TARGET_COMMIT="$(git rev-parse "refs/remotes/origin/${ORIG_BRANCH}^{commit}")"
    else
      TARGET_COMMIT="$ORIG_HEAD"
    fi
  fi

  local ACTIVE_DIR="$REPO_ROOT"
  if [ -n "$TARGET_COMMIT" ]; then
    stage_revision_dir "$TARGET_COMMIT"
  fi

  # 3. Kiểm tra chặt cấu hình env, 7 role DB, khóa JWT và chứng chỉ TLS trước khi kéo/build image
  echo "=== [3/7] Kiểm tra cấu hình môi trường & chứng chỉ TLS ==="
  run_validation "$ACTIVE_DIR"

  # 4. Kéo toàn bộ image dựng sẵn từ GHCR (không build trên VPS) và đối chiếu đủ label revision (10/10 khi DB_MODE=vps, 9/9 khi DB_MODE=external)
  if [ "$LOCAL_BUILD" -eq 1 ]; then
    echo "=== [4/7] Chế độ dự phòng --local-build: build image cục bộ từ revision ${TARGET_COMMIT:0:7} (tag: ${IMAGE_TAG_VAL}) ==="
    run_compose_in "$ACTIVE_DIR" build
  elif [ "$SKIP_PULL" -eq 0 ]; then
    echo "=== [4/7] Kéo Docker images từ ${IMAGE_REGISTRY_VAL} (tag: ${IMAGE_TAG_VAL}) ==="
    if ! run_compose_in "$ACTIVE_DIR" pull; then
      echo "" >&2
      echo "ERROR: Không kéo được image từ ${IMAGE_REGISTRY_VAL} với tag '${IMAGE_TAG_VAL}'." >&2
      echo "Kiểm tra lại:" >&2
      echo "  1. Workflow 'Publish Docker Images (GHCR)' trên GitHub Actions đã chạy thành công cho tag '${IMAGE_TAG_VAL}' chưa." >&2
      echo "  2. Nếu GHCR packages đang ở chế độ Private, đăng nhập 1 lần trên VPS:" >&2
      echo "     echo \"<GITHUB_PAT_read_packages>\" | sudo docker login ghcr.io -u <github_user> --password-stdin" >&2
      exit 1
    fi
  else
    echo "=== [4/7] Bỏ qua bước pull (--skip-pull) ==="
  fi

  if [ "$LOCAL_BUILD" -eq 0 ]; then
    local IMG_REV="" inspect_rc=0
    IMG_REV="$(inspect_images_revision "$ACTIVE_DIR")" || inspect_rc=$?
    if [ "$inspect_rc" -ne 0 ] || [ -z "$IMG_REV" ]; then
      exit 1
    fi

    local IMG_COMMIT=""
    if ! IMG_COMMIT="$(git rev-parse --verify --quiet "${IMG_REV}^{commit}" 2>/dev/null)"; then
      git fetch --quiet --tags origin >/dev/null 2>&1 || true
      git fetch --quiet origin "$IMG_REV" >/dev/null 2>&1 || true
      if ! IMG_COMMIT="$(git rev-parse --verify --quiet "${IMG_REV}^{commit}" 2>/dev/null)"; then
        echo "ERROR: Image tag '${IMAGE_TAG_VAL}' mang revision ${IMG_REV} nhưng không tìm thấy commit này trong Git. Hãy chạy kèm --update." >&2
        exit 1
      fi
    fi

    if [ -n "$TARGET_COMMIT" ] && [ "$TARGET_COMMIT" != "$IMG_COMMIT" ]; then
      echo "ERROR: Lệch revision giữa Git và Docker image! Tag '${IMAGE_TAG_VAL}' trên registry là commit ${IMG_COMMIT}, nhưng Git ref trỏ tới ${TARGET_COMMIT}." >&2
      echo "Hãy chạy kèm --update để đồng bộ Git với image mới nhất, hoặc dùng tag bất biến sha-<commit> / v*." >&2
      exit 1
    fi

    if [ -z "$TARGET_COMMIT" ]; then
      TARGET_COMMIT="$IMG_COMMIT"
      stage_revision_dir "$TARGET_COMMIT"
      if [ "$TARGET_COMMIT" != "$ORIG_HEAD" ]; then
        echo "Đã nhận diện revision ${TARGET_COMMIT:0:7} từ label OCI của toàn bộ image; kiểm tra lại cấu hình ở revision này..."
        run_validation "$ACTIVE_DIR"
        local active_pg_rc=0 orig_pg_rc=0
        compose_uses_managed_postgres_image "$ACTIVE_DIR" || active_pg_rc=$?
        if [ "$active_pg_rc" -ne 0 ] && [ "$active_pg_rc" -ne 1 ]; then
          echo "ERROR: Không xác định được cấu hình image PostgreSQL ở revision đích (${TARGET_COMMIT:0:7}); dừng trước khi tác động tới PostgreSQL/Flyway." >&2
          exit 1
        fi
        if [ "$active_pg_rc" -eq 0 ]; then
          compose_uses_managed_postgres_image "$REPO_ROOT" || orig_pg_rc=$?
          if [ "$orig_pg_rc" -ne 0 ] && [ "$orig_pg_rc" -ne 1 ]; then
            echo "ERROR: Không xác định được cấu hình image PostgreSQL ở revision hiện tại (${ORIG_HEAD:0:7}); dừng trước khi tác động tới PostgreSQL/Flyway." >&2
            exit 1
          fi
          if [ "$orig_pg_rc" -eq 1 ]; then
            if [ "$SKIP_PULL" -eq 0 ]; then
              run_compose_in "$ACTIVE_DIR" pull postgres
            fi
            IMG_REV="$(inspect_images_revision "$ACTIVE_DIR")" || exit 1
            if [ "$(git rev-parse --verify --quiet "${IMG_REV}^{commit}" 2>/dev/null || true)" != "$TARGET_COMMIT" ]; then
              echo "ERROR: Image aquacare-postgres:${IMAGE_TAG_VAL} không khớp revision ${TARGET_COMMIT}." >&2
              exit 1
            fi
          fi
        fi
      fi
    fi
  fi

  # Đảm bảo luôn có worktree sạch STAGE_DIR cho TARGET_COMMIT trước bước validate & migrate
  stage_revision_dir "$TARGET_COMMIT"

  # Lưu hàm băm nội dung các tệp cấu hình/entrypoint gắn ngoài ở revision gốc và revision đích
  # để chủ động tạo lại container (kể cả khi nâng cấp/rollback qua commit cũ chưa có nhãn hash).
  local -A ORIG_CFG_SHA=()
  local -A TARGET_CFG_SHA=()
  ORIG_CFG_SHA["acme-http"]="$(compute_files_sha256 "$REPO_ROOT" deploy/vps/nginx/acme-http.conf.template)"
  ORIG_CFG_SHA["api-gateway"]="$(compute_files_sha256 "$REPO_ROOT" infra/kong/docker-entrypoint.sh infra/kong/kong.yml.template)"
  ORIG_CFG_SHA["event-bus"]="$(compute_files_sha256 "$REPO_ROOT" infra/rabbitmq/docker-entrypoint.sh infra/rabbitmq/rabbitmq.conf infra/rabbitmq/definitions.json)"
  ORIG_CFG_SHA["mqtt-broker"]="$(compute_files_sha256 "$REPO_ROOT" infra/mosquitto/mosquitto.conf infra/mosquitto/healthcheck.sh)"

  TARGET_CFG_SHA["acme-http"]="$(compute_files_sha256 "$STAGE_DIR" deploy/vps/nginx/acme-http.conf.template)"
  TARGET_CFG_SHA["api-gateway"]="$(compute_files_sha256 "$STAGE_DIR" infra/kong/docker-entrypoint.sh infra/kong/kong.yml.template)"
  TARGET_CFG_SHA["event-bus"]="$(compute_files_sha256 "$STAGE_DIR" infra/rabbitmq/docker-entrypoint.sh infra/rabbitmq/rabbitmq.conf infra/rabbitmq/definitions.json)"
  TARGET_CFG_SHA["mqtt-broker"]="$(compute_files_sha256 "$STAGE_DIR" infra/mosquitto/mosquitto.conf infra/mosquitto/healthcheck.sh)"

  echo "Revision đồng bộ (config + SQL + image): ${TARGET_COMMIT:0:7} (full: ${TARGET_COMMIT}, tag: ${IMAGE_TAG_VAL})"

  # Kiểm tra lại lần nữa worktree sạch trước khi tác động tới PostgreSQL hoặc Flyway
  ensure_clean_worktree

  # 5. Khởi động DB nội bộ (nếu DB_MODE=vps).
  # Trên bản mới, `postgres` dùng image `aquacare-postgres` đã đóng gói sẵn db/init và chỉ gắn named volume
  # `postgres-data` (không bind-mount host `db/init`), nên khởi chạy trực tiếp từ cấu hình của TARGET_COMMIT
  # mà không lo đường dẫn tạm hay tệp chưa track như `db/init/99-scratch.sql` lọt vào volume mới.
  # Khi rollback về commit cũ còn bind-mount `db/init`, chặn ngay nếu `REPO_ROOT/db/init` khác bản đích hoặc có tệp ngoài Git.
  if [ "$DB_MODE" = "vps" ]; then
    echo "=== [5/7] Đảm bảo PostgreSQL 15 nội bộ trên VPS đang sẵn sàng ==="
    if [ "$(docker inspect -f '{{.State.Running}}' aquacare-postgres 2>/dev/null | tr -d '\r' || echo false)" != "true" ]; then
      if compose_mounts_host_db_init "$STAGE_DIR"; then
        if [ -n "$(git -C "$REPO_ROOT" status --porcelain --ignored -- db/init)" ] \
           || ! diff -rq "${REPO_ROOT}/db/init" "${STAGE_DIR}/db/init" >/dev/null 2>&1; then
          echo "ERROR: Revision đích (${TARGET_COMMIT:0:7}) vẫn mount db/init từ host nhưng thư mục ${REPO_ROOT}/db/init khác bản đã commit hoặc có tệp ngoài Git (vd. db/init/99-scratch.sql)." >&2
          echo "Đã dừng trước khi khởi tạo PostgreSQL/volume để tránh chạy SQL ngoài phiên bản." >&2
          exit 1
        fi
        run_compose_in "$REPO_ROOT" up -d --no-build postgres
      elif [ "$TARGET_COMMIT" = "$ORIG_HEAD" ]; then
        run_compose_in "$REPO_ROOT" up -d --no-build postgres
      else
        run_compose_in "$STAGE_DIR" up -d --no-build postgres
      fi
    fi
    wait_container_healthy "aquacare-postgres" 90
    echo "OK: aquacare-postgres đã sẵn sàng."
  else
    echo "=== [5/7] DB_MODE=external: bỏ qua container PostgreSQL cục bộ ==="
  fi

  # 6. Kiểm tra tương thích schema (CHẶN rollback nếu không tương thích) trên bản SQL sạch của TARGET_COMMIT
  if [ "$SKIP_MIGRATE" -eq 0 ]; then
    echo "=== [6/7] Kiểm tra tương thích schema & chạy Flyway migration ở đúng revision ${TARGET_COMMIT:0:7} ==="
    local CURRENT_SVC_SCAN_DIR="$STAGE_DIR"
    if [ "$TARGET_COMMIT" != "$ORIG_HEAD" ]; then
      CURRENT_SVC_SCAN_DIR="${TMP_ROOT}/orig-services"
      mkdir -p "${CURRENT_SVC_SCAN_DIR}/services"
      local orig_svc_path orig_svc_name
      while IFS= read -r orig_svc_path; do
        orig_svc_path="${orig_svc_path%$'\r'}"
        orig_svc_name="${orig_svc_path#services/}"
        case "$orig_svc_name" in
          svc-*) mkdir -p "${CURRENT_SVC_SCAN_DIR}/services/${orig_svc_name}" ;;
        esac
      done < <(git -C "$REPO_ROOT" ls-tree -d --name-only "$ORIG_HEAD" services/ 2>/dev/null || true)
    fi
    bash "$MIGRATE_SCRIPT" \
      --migration-env "$MIGRATION_ENV_FILE" \
      --source-dir "$STAGE_DIR" \
      --current-dir "$CURRENT_SVC_SCAN_DIR" \
      --validate-only
  else
    echo "=== [6/7] Bỏ qua bước migration (--skip-migrate) ==="
    if [ "$TARGET_COMMIT" != "$ORIG_HEAD" ]; then
      echo "Cảnh báo: Đang chuyển revision (${ORIG_HEAD:0:7} -> ${TARGET_COMMIT:0:7}) với --skip-migrate; không kiểm tra tương thích schema." >&2
    fi
  fi

  # Đồng bộ REPO_ROOT sang đúng TARGET_COMMIT để các bind-mount của Kong, Mosquitto, Nginx
  # trỏ cố định về đúng revision đã kiểm chứng (GIỮ NGUYÊN STAGE_DIR cho bước migrate ngay sau đó).
  ensure_clean_worktree
  if [ "$TARGET_COMMIT" != "$ORIG_HEAD" ]; then
    echo "Đang chuyển thư mục triển khai ${REPO_ROOT} sang revision ${TARGET_COMMIT:0:7}..."
    if [ -n "$ORIG_BRANCH" ] && [ "$DO_UPDATE" -eq 1 ] && git merge-base --is-ancestor "$ORIG_HEAD" "$TARGET_COMMIT"; then
      git merge --ff-only "$TARGET_COMMIT"
      FF_MERGED=1
    else
      git checkout --detach "$TARGET_COMMIT"
    fi
    SWITCHED_COMMIT="$TARGET_COMMIT"
    REPO_SWITCHED=1
  fi

  if [ "$(git -C "$REPO_ROOT" rev-parse HEAD)" != "$TARGET_COMMIT" ]; then
    echo "ERROR: HEAD của ${REPO_ROOT} không khớp revision đích ${TARGET_COMMIT}." >&2
    exit 1
  fi

  # Dùng CÙNG bản SQL sạch của commit đích (STAGE_DIR) cho cả validate lẫn migrate
  if [ "$SKIP_MIGRATE" -eq 0 ]; then
    bash "$MIGRATE_SCRIPT" \
      --migration-env "$MIGRATION_ENV_FILE" \
      --source-dir "$STAGE_DIR" \
      --current-dir "$STAGE_DIR"
  fi

  # Giải phóng worktree tạm sau khi hoàn tất cả validate lẫn migrate
  if [ -n "$STAGE_DIR" ] && [ -d "$STAGE_DIR" ]; then
    git -C "$REPO_ROOT" worktree remove --force "$STAGE_DIR" >/dev/null 2>&1 || rm -rf "$STAGE_DIR"
    STAGE_DIR=""
    STAGED_COMMIT=""
  fi

  # Bảo đảm tuyệt đối thư mục REPO_ROOT dùng ở bước `up` sạch, đúng revision đích và khớp bản đã kiểm tra
  ensure_clean_worktree
  if [ "$(git -C "$REPO_ROOT" rev-parse HEAD)" != "$TARGET_COMMIT" ]; then
    echo "ERROR: HEAD của ${REPO_ROOT} đã bị thay đổi trước bước khởi chạy stack." >&2
    exit 1
  fi
  run_validation "$REPO_ROOT"

  # 7. Khởi chạy toàn bộ stack từ ảnh đã pull/build (--no-build) bằng cùng môi trường đã lọc
  echo "=== [7/7] Khởi chạy stack production (--no-build) & kiểm tra trạng thái ==="
  local -A CONFIG_MOUNTED_CONTAINERS=(
    ["acme-http"]="aquacare-acme-http"
    ["api-gateway"]="aquacare-api-gateway"
    ["event-bus"]="aquacare-event-bus"
    ["mqtt-broker"]="aquacare-mqtt-broker"
  )
  local -A PRE_UP_CONTAINER_ID=()
  local -A PRE_UP_CONFIG_LABEL=()
  local cfg_svc cfg_cname pre_label
  for cfg_svc in acme-http api-gateway event-bus mqtt-broker; do
    cfg_cname="${CONFIG_MOUNTED_CONTAINERS[$cfg_svc]}"
    PRE_UP_CONTAINER_ID["$cfg_svc"]="$(docker inspect -f '{{.Id}}' "$cfg_cname" 2>/dev/null | tr -d '\r' || true)"
    pre_label="$(docker inspect -f '{{if and .Config .Config.Labels}}{{index .Config.Labels "aquacare.config.sha256"}}{{end}}' "$cfg_cname" 2>/dev/null | tr -d '\r' || true)"
    [ "$pre_label" = "<no value>" ] && pre_label=""
    PRE_UP_CONFIG_LABEL["$cfg_svc"]="$pre_label"
  done

  STACK_TOUCHED=1
  run_compose_in "$REPO_ROOT" up -d --no-build --remove-orphans

  # Với các container có gắn script/template ngoài (Kong, ACME Nginx, RabbitMQ, Mosquitto):
  # nhãn `aquacare.config.sha256` đã làm đổi Compose config-hash trên các bản mới;
  # nhánh dự phòng dưới đây đảm bảo kể cả khi nâng cấp/rollback qua commit cũ chưa có nhãn này,
  # container vẫn được tạo lại nếu nội dung script/template thực sự đã thay đổi.
  local post_id post_label need_recreate
  for cfg_svc in acme-http api-gateway event-bus mqtt-broker; do
    cfg_cname="${CONFIG_MOUNTED_CONTAINERS[$cfg_svc]}"
    [ -n "${PRE_UP_CONTAINER_ID[$cfg_svc]}" ] || continue
    post_id="$(docker inspect -f '{{.Id}}' "$cfg_cname" 2>/dev/null | tr -d '\r' || true)"
    if [ -n "$post_id" ] && [ "$post_id" != "${PRE_UP_CONTAINER_ID[$cfg_svc]}" ]; then
      continue
    fi
    post_label="$(docker inspect -f '{{if and .Config .Config.Labels}}{{index .Config.Labels "aquacare.config.sha256"}}{{end}}' "$cfg_cname" 2>/dev/null | tr -d '\r' || true)"
    [ "$post_label" = "<no value>" ] && post_label=""
    need_recreate=0
    if [ "${ORIG_CFG_SHA[$cfg_svc]}" != "${TARGET_CFG_SHA[$cfg_svc]}" ]; then
      need_recreate=1
    elif [ -n "${PRE_UP_CONFIG_LABEL[$cfg_svc]}" ] && [ "${PRE_UP_CONFIG_LABEL[$cfg_svc]}" != "${TARGET_CFG_SHA[$cfg_svc]}" ]; then
      need_recreate=1
    elif [ -n "$post_label" ] && [ "$post_label" != "${TARGET_CFG_SHA[$cfg_svc]}" ]; then
      need_recreate=1
    fi
    if [ "$need_recreate" -eq 1 ]; then
      echo "Tệp cấu hình/entrypoint gắn ngoài của ${cfg_svc} đã thay đổi; tạo lại container ${cfg_cname} để áp dụng bản mới..."
      run_compose_in "$REPO_ROOT" up -d --no-build --no-deps --force-recreate "$cfg_svc"
    fi
  done

  local EXPECTED_CONTAINERS=(
    aquacare-acme-http
    aquacare-web
    aquacare-event-bus
    aquacare-mqtt-broker
    aquacare-svc-identity
    aquacare-svc-pond-config
    aquacare-svc-iot-device
    aquacare-svc-commerce-ops
    aquacare-svc-notification
    aquacare-svc-feeding-vision
    aquacare-svc-ai-rag
    aquacare-api-gateway
  )
  if [ "$DB_MODE" = "vps" ]; then
    EXPECTED_CONTAINERS=(aquacare-postgres "${EXPECTED_CONTAINERS[@]}")
  fi

  local c
  for c in "${EXPECTED_CONTAINERS[@]}"; do
    wait_container_healthy "$c" 240
  done

  # Xác minh không container microservice nào giữ tài khoản migration, bật cờ dev hoặc dùng sai DB role
  local RUNTIME_SPECS=(
    "aquacare-svc-identity:svc_identity"
    "aquacare-svc-pond-config:svc_pond_config"
    "aquacare-svc-iot-device:svc_iot_device"
    "aquacare-svc-commerce-ops:svc_commerce_ops"
    "aquacare-svc-notification:svc_notification"
    "aquacare-svc-feeding-vision:svc_feeding_vision"
    "aquacare-svc-ai-rag:svc_ai_rag"
  )
  local spec svc expected_role env_dump actual_db_user
  for spec in "${RUNTIME_SPECS[@]}"; do
    IFS=':' read -r svc expected_role <<< "$spec"
    env_dump="$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$svc" | tr -d '\r')"
    if grep -Eq '^(FLYWAY_USER|FLYWAY_PASSWORD|FLYWAY_URL)=.+' <<< "$env_dump"; then
      echo "ERROR: Phát hiện biến migration trong container runtime ${svc}!" >&2
      exit 1
    fi
    if grep -Eiq '^FLYWAY_ENABLED=true$' <<< "$env_dump"; then
      echo "ERROR: FLYWAY_ENABLED vẫn đang bật trong container runtime ${svc}!" >&2
      exit 1
    fi
    if grep -Eiq '^JWT_ALLOW_EPHEMERAL_KEY=true$' <<< "$env_dump"; then
      echo "ERROR: JWT_ALLOW_EPHEMERAL_KEY vẫn đang bật trong container runtime ${svc}!" >&2
      exit 1
    fi
    if grep -Eiq '^SEED_USERS_ENABLED=true$' <<< "$env_dump"; then
      echo "ERROR: SEED_USERS_ENABLED vẫn đang bật trong container runtime ${svc}!" >&2
      exit 1
    fi
    if grep -Eq '^SEED_USER_PASSWORD=.+' <<< "$env_dump"; then
      echo "ERROR: Phát hiện SEED_USER_PASSWORD trong container runtime ${svc}!" >&2
      exit 1
    fi
    actual_db_user="$(printf '%s\n' "$env_dump" | awk -F= '$1 == "DB_USER" {sub(/^[^=]*=/, ""); print; exit}')"
    if [ "$DB_MODE" = "external" ]; then
      if ! printf '%s' "$actual_db_user" | grep -Eq "^${expected_role}(\\.[A-Za-z0-9][A-Za-z0-9_-]*)?$"; then
        echo "ERROR: Container runtime ${svc} đang dùng DB_USER='${actual_db_user}' (phải là '${expected_role}' hoặc '${expected_role}.<project-ref>')!" >&2
        exit 1
      fi
    elif [ "$actual_db_user" != "$expected_role" ]; then
      echo "ERROR: Container runtime ${svc} đang dùng DB_USER='${actual_db_user}' (bắt buộc '${expected_role}')!" >&2
      exit 1
    fi
  done

  # Chỉ lưu IMAGE_TAG mới vào vps.env SAU KHI toàn bộ kiểm tra triển khai đã thành công
  if [ -n "$TAG_OVERRIDE" ]; then
    persist_image_tag "$TAG_OVERRIDE"
  fi

  echo ""
  run_compose_in "$REPO_ROOT" ps
  echo ""
  echo "OK: Triển khai AquaCare trên VPS thành công (version: ${IMAGE_TAG_VAL}, revision: ${TARGET_COMMIT:0:7})!"
  echo "  - Web : https://$(read_dotenv_var "$VPS_ENV_FILE" WEB_DOMAIN)"
  echo "  - API : https://$(read_dotenv_var "$VPS_ENV_FILE" API_DOMAIN)"
  echo "  - MQTT: tls://$(read_dotenv_var "$VPS_ENV_FILE" MQTT_DOMAIN):8883"
}

main "$@"
