#!/bin/sh
set -eu

TEMPLATE_PATH="/etc/kong/kong.yml.template"
RENDERED_PATH="/tmp/kong.rendered.yml"

if [ ! -f "$TEMPLATE_PATH" ]; then
  echo "ERROR: Missing Kong template at $TEMPLATE_PATH" >&2
  exit 1
fi

# 1. Validate JWT issuer
JWT_ISSUER_VAL="$(printf '%s' "${JWT_ISSUER:-aquacare-identity}" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
if [ -z "$JWT_ISSUER_VAL" ]; then
  echo "ERROR: JWT_ISSUER must not be blank" >&2
  exit 1
fi
case "$JWT_ISSUER_VAL" in
  *\"*|*\\*|*\'*)
    echo "ERROR: JWT_ISSUER contains unsupported quote/backslash characters" >&2
    exit 1
    ;;
esac

# 2. Load RSA public key from JWT_PUBLIC_KEY (inline PEM) or JWT_PUBLIC_KEY_LOCATION (file path)
PEM_TMP="/tmp/jwt-public.pem"
rm -f "$PEM_TMP"

RAW_KEY="${JWT_PUBLIC_KEY:-}"
RAW_LOC="${JWT_PUBLIC_KEY_LOCATION:-}"

if [ -n "$(printf '%s' "$RAW_KEY" | tr -d '[:space:]')" ]; then
  printf '%s' "$RAW_KEY" | sed 's/\\n/\n/g' | tr -d '\r' > "$PEM_TMP"
elif [ -n "$(printf '%s' "$RAW_LOC" | tr -d '[:space:]')" ]; then
  KEY_PATH="$(printf '%s' "$RAW_LOC" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//;s|^file:||')"
  if [ ! -r "$KEY_PATH" ]; then
    echo "ERROR: JWT_PUBLIC_KEY_LOCATION '$KEY_PATH' does not exist or is not readable" >&2
    exit 1
  fi
  tr -d '\r' < "$KEY_PATH" > "$PEM_TMP"
else
  echo "ERROR: Missing RS256 JWT public key for Kong. Set JWT_PUBLIC_KEY or JWT_PUBLIC_KEY_LOCATION in .env (see .env.example)." >&2
  exit 1
fi

if ! grep -q '^-----BEGIN PUBLIC KEY-----$' "$PEM_TMP" || ! grep -q '^-----END PUBLIC KEY-----$' "$PEM_TMP"; then
  echo "ERROR: JWT public key must be a valid PEM SubjectPublicKeyInfo (-----BEGIN PUBLIC KEY----- ... -----END PUBLIC KEY-----)" >&2
  rm -f "$PEM_TMP"
  exit 1
fi

# 3. Validate strict CORS origins (wildcard '*' is forbidden per OOP-27)
RAW_ORIGINS="$(printf '%s' "${KONG_CORS_ORIGINS:-http://localhost:5173,http://127.0.0.1:5173}" | tr -d '\r')"
ORIGINS_TMP="/tmp/kong-cors-origins.yml"
rm -f "$ORIGINS_TMP"
ORIGIN_COUNT=0

OLD_IFS="$IFS"
set -f
IFS=','
for item in $RAW_ORIGINS; do
  origin="$(printf '%s' "$item" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
  [ -z "$origin" ] && continue
  case "$origin" in
    *\**)
      echo "ERROR: KONG_CORS_ORIGINS must not contain wildcard '*' — specify explicit project web origins only." >&2
      exit 1
      ;;
    *\"*|*\\*|*\'*)
      echo "ERROR: Invalid characters in CORS origin '$origin'" >&2
      exit 1
      ;;
    http://*|https://*)
      ;;
    *)
      echo "ERROR: Invalid CORS origin '$origin' in KONG_CORS_ORIGINS (must start with http:// or https://)" >&2
      exit 1
      ;;
  esac
  printf '        - "%s"\n' "$origin" >> "$ORIGINS_TMP"
  ORIGIN_COUNT=$((ORIGIN_COUNT + 1))
done
IFS="$OLD_IFS"
set +f

if [ "$ORIGIN_COUNT" -eq 0 ]; then
  echo "ERROR: KONG_CORS_ORIGINS must contain at least one explicit origin" >&2
  exit 1
fi

# 4. Validate positive integer rate limits
RATE_MIN="$(printf '%s' "${KONG_RATE_LIMIT_MINUTE:-120}" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
AUTH_RATE_MIN="$(printf '%s' "${KONG_AUTH_RATE_LIMIT_MINUTE:-20}" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"

case "$RATE_MIN" in
  ''|*[!0-9]*)
    echo "ERROR: KONG_RATE_LIMIT_MINUTE must be a positive integer, got '$RATE_MIN'" >&2
    exit 1
    ;;
esac
if [ "$RATE_MIN" -le 0 ]; then
  echo "ERROR: KONG_RATE_LIMIT_MINUTE must be > 0, got '$RATE_MIN'" >&2
  exit 1
fi
case "$AUTH_RATE_MIN" in
  ''|*[!0-9]*)
    echo "ERROR: KONG_AUTH_RATE_LIMIT_MINUTE must be a positive integer, got '$AUTH_RATE_MIN'" >&2
    exit 1
    ;;
esac
if [ "$AUTH_RATE_MIN" -le 0 ]; then
  echo "ERROR: KONG_AUTH_RATE_LIMIT_MINUTE must be > 0, got '$AUTH_RATE_MIN'" >&2
  exit 1
fi

# 5. Optional VPS domain routing (split WEB_DOMAIN + API_DOMAIN, S3-14)
# When both KONG_WEB_DOMAIN and KONG_API_DOMAIN are empty, Kong renders local dev routes unchanged.
validate_domain() {
  var_name="$1"
  val="$2"
  if ! printf '%s' "$val" | grep -Eq '^[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$'; then
    echo "ERROR: $var_name must be a valid DNS hostname (got '$val')" >&2
    exit 1
  fi
}

WEB_DOMAIN_VAL="$(printf '%s' "${KONG_WEB_DOMAIN:-}" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
API_DOMAIN_VAL="$(printf '%s' "${KONG_API_DOMAIN:-}" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
WEB_UPSTREAM_VAL="$(printf '%s' "${KONG_WEB_UPSTREAM_URL:-http://web:80}" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"

API_HOSTS_TMP="/tmp/kong-api-hosts.yml"
WEB_SERVICE_TMP="/tmp/kong-web-service.yml"
: > "$API_HOSTS_TMP"
: > "$WEB_SERVICE_TMP"

if [ -n "$WEB_DOMAIN_VAL" ] || [ -n "$API_DOMAIN_VAL" ]; then
  if [ -z "$WEB_DOMAIN_VAL" ] || [ -z "$API_DOMAIN_VAL" ]; then
    echo "ERROR: Both KONG_WEB_DOMAIN and KONG_API_DOMAIN must be set together (or both left empty for local dev)." >&2
    exit 1
  fi
  validate_domain "KONG_WEB_DOMAIN" "$WEB_DOMAIN_VAL"
  validate_domain "KONG_API_DOMAIN" "$API_DOMAIN_VAL"
  if [ "$(printf '%s' "$WEB_DOMAIN_VAL" | tr '[:upper:]' '[:lower:]')" = "$(printf '%s' "$API_DOMAIN_VAL" | tr '[:upper:]' '[:lower:]')" ]; then
    echo "ERROR: KONG_WEB_DOMAIN and KONG_API_DOMAIN must be distinct hostnames (both are '$WEB_DOMAIN_VAL')." >&2
    exit 1
  fi
  case "$WEB_UPSTREAM_VAL" in
    http://*|https://*)
      ;;
    *)
      echo "ERROR: KONG_WEB_UPSTREAM_URL must start with http:// or https:// (got '$WEB_UPSTREAM_VAL')" >&2
      exit 1
      ;;
  esac
  case "$WEB_UPSTREAM_VAL" in
    *\"*|*\\*|*\'*|*[[:space:]]*)
      echo "ERROR: Invalid characters in KONG_WEB_UPSTREAM_URL" >&2
      exit 1
      ;;
  esac

  cat > "$API_HOSTS_TMP" <<EOF
        hosts:
          - "${API_DOMAIN_VAL}"
EOF

  cat > "$WEB_SERVICE_TMP" <<EOF

  # 8. web-spa: Production React SPA served over HTTPS via Kong (S3-14)
  - name: web-spa
    url: ${WEB_UPSTREAM_VAL}
    retries: 0
    connect_timeout: 5000
    read_timeout: 15000
    write_timeout: 15000
    routes:
      - name: web-spa-root
        protocols: [https]
        hosts:
          - "${WEB_DOMAIN_VAL}"
        paths:
          - /
        strip_path: false
EOF
fi

# 6. Validate external TLS certificate pair if configured (VPS Let's Encrypt)
SSL_CERT_VAL="$(printf '%s' "${KONG_SSL_CERT:-}" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
SSL_KEY_VAL="$(printf '%s' "${KONG_SSL_CERT_KEY:-}" | tr -d '\r' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
if [ -n "$SSL_CERT_VAL" ] || [ -n "$SSL_KEY_VAL" ]; then
  if [ -z "$SSL_CERT_VAL" ] || [ -z "$SSL_KEY_VAL" ]; then
    echo "ERROR: Both KONG_SSL_CERT and KONG_SSL_CERT_KEY must be set together." >&2
    exit 1
  fi
  if [ ! -r "$SSL_CERT_VAL" ]; then
    echo "ERROR: KONG_SSL_CERT '$SSL_CERT_VAL' does not exist or is not readable." >&2
    exit 1
  fi
  if [ ! -r "$SSL_KEY_VAL" ]; then
    echo "ERROR: KONG_SSL_CERT_KEY '$SSL_KEY_VAL' does not exist or is not readable." >&2
    exit 1
  fi
fi

# 7. Render Kong declarative YAML atomically
KEY_INDENTED_TMP="/tmp/jwt-public-indented.pem"
sed 's/^/          /' "$PEM_TMP" > "$KEY_INDENTED_TMP"

RENDER_TMP="/tmp/kong.rendered.yml.tmp"
awk \
  -v issuer="$JWT_ISSUER_VAL" \
  -v rate_min="$RATE_MIN" \
  -v auth_rate_min="$AUTH_RATE_MIN" \
  -v key_file="$KEY_INDENTED_TMP" \
  -v origins_file="$ORIGINS_TMP" \
  -v api_hosts_file="$API_HOSTS_TMP" \
  -v web_service_file="$WEB_SERVICE_TMP" '
  {
    if ($0 == "__JWT_PUBLIC_KEY_INDENTED__") {
      while ((getline line < key_file) > 0) print line
      close(key_file)
      next
    }
    if ($0 == "__KONG_CORS_ORIGINS_YAML__") {
      while ((getline line < origins_file) > 0) print line
      close(origins_file)
      next
    }
    if ($0 == "__KONG_API_HOSTS_YAML__") {
      while ((getline line < api_hosts_file) > 0) print line
      close(api_hosts_file)
      next
    }
    if ($0 == "__KONG_WEB_SERVICE_YAML__") {
      while ((getline line < web_service_file) > 0) print line
      close(web_service_file)
      next
    }
    gsub(/__JWT_ISSUER__/, issuer)
    gsub(/__KONG_RATE_LIMIT_MINUTE__/, rate_min)
    gsub(/__KONG_AUTH_RATE_LIMIT_MINUTE__/, auth_rate_min)
    print
  }
' "$TEMPLATE_PATH" > "$RENDER_TMP"

rm -f "$PEM_TMP" "$KEY_INDENTED_TMP" "$ORIGINS_TMP" "$API_HOSTS_TMP" "$WEB_SERVICE_TMP"
mv "$RENDER_TMP" "$RENDERED_PATH"
chmod 0644 "$RENDERED_PATH"

export KONG_DECLARATIVE_CONFIG="$RENDERED_PATH"

# Validate declarative config syntax before starting Kong
KONG_DATABASE=off kong config parse "$RENDERED_PATH" >/dev/null

exec /docker-entrypoint.sh "$@"
