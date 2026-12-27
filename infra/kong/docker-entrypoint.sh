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

# 5. Render Kong declarative YAML atomically
KEY_INDENTED_TMP="/tmp/jwt-public-indented.pem"
sed 's/^/          /' "$PEM_TMP" > "$KEY_INDENTED_TMP"

RENDER_TMP="/tmp/kong.rendered.yml.tmp"
awk \
  -v issuer="$JWT_ISSUER_VAL" \
  -v rate_min="$RATE_MIN" \
  -v auth_rate_min="$AUTH_RATE_MIN" \
  -v key_file="$KEY_INDENTED_TMP" \
  -v origins_file="$ORIGINS_TMP" '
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
    gsub(/__JWT_ISSUER__/, issuer)
    gsub(/__KONG_RATE_LIMIT_MINUTE__/, rate_min)
    gsub(/__KONG_AUTH_RATE_LIMIT_MINUTE__/, auth_rate_min)
    print
  }
' "$TEMPLATE_PATH" > "$RENDER_TMP"

rm -f "$PEM_TMP" "$KEY_INDENTED_TMP" "$ORIGINS_TMP"
mv "$RENDER_TMP" "$RENDERED_PATH"
chmod 0644 "$RENDERED_PATH"

export KONG_DECLARATIVE_CONFIG="$RENDERED_PATH"

# Validate declarative config syntax before starting Kong
KONG_DATABASE=off kong config parse "$RENDERED_PATH" >/dev/null

exec /docker-entrypoint.sh "$@"
