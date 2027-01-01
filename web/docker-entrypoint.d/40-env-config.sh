#!/bin/sh
set -eu

# Inject runtime VITE_KONG_BASE_URL so a single pre-built GHCR image works on any VPS domain.
OUT_FILE="/usr/share/nginx/html/env-config.js"
KONG_URL="${VITE_KONG_BASE_URL:-}"
ESCAPED_URL="$(printf '%s' "$KONG_URL" | tr -d '\r\n' | sed 's/\\/\\\\/g; s/"/\\"/g')"

cat > "$OUT_FILE" <<EOF
window.__AQUACARE_CONFIG__ = {
  VITE_KONG_BASE_URL: "${ESCAPED_URL}"
};
EOF
