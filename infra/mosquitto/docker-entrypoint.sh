#!/bin/sh
set -eu

if [ -z "${MQTT_USERNAME:-}" ] || [ -z "${MQTT_PASSWORD:-}" ]; then
  echo "ERROR: MQTT_USERNAME and MQTT_PASSWORD must be set in .env" >&2
  exit 1
fi

CERT_DIR="/mosquitto/certs"
SAN_MARKER="$CERT_DIR/.dev-san"

mkdir -p /mosquitto/data "$CERT_DIR"

# Generate hashed Mosquitto password file from environment variables (never committed to git)
PASSWD_FILE="/mosquitto/data/passwd"
mosquitto_passwd -c -b "$PASSWD_FILE" "$MQTT_USERNAME" "$MQTT_PASSWORD"

# Tài khoản cho bo thật, dạng MAC:mật_khẩu, nhiều bo cách nhau bằng dấu phẩy (tạm cho tới OOP-52)
OLD_IFS="$IFS"
IFS=','
set -f
for account in ${MQTT_NODE_ACCOUNTS:-}; do
  node_mac="${account%%:*}"
  node_pass="${account#*:}"
  if ! printf '%s' "$node_mac" | grep -Eq '^[0-9A-F]{12}$' || [ -z "$node_pass" ] || [ "$node_pass" = "$account" ]; then
    echo "ERROR: MQTT_NODE_ACCOUNTS phải có dạng MAC:mật_khẩu, MAC gồm 12 ký tự hex viết hoa." >&2
    exit 1
  fi
  mosquitto_passwd -b "$PASSWD_FILE" "$node_mac" "$node_pass"
done
set +f
IFS="$OLD_IFS"

chmod 0600 "$PASSWD_FILE"
chown mosquitto:mosquitto "$PASSWD_FILE"

ACL_FILE="/mosquitto/data/acl"
cat > "$ACL_FILE" <<EOF
user $MQTT_USERNAME
topic read \$SYS/broker/version
topic read aquacare/nodes/+/telemetry
topic read aquacare/nodes/+/heartbeat
topic read aquacare/nodes/+/offline-sync
topic read aquacare/nodes/+/ack
topic write aquacare/nodes/+/commands

pattern write aquacare/nodes/%u/telemetry
pattern write aquacare/nodes/%u/heartbeat
pattern write aquacare/nodes/%u/offline-sync
pattern write aquacare/nodes/%u/ack
pattern read aquacare/nodes/%u/commands
EOF
chmod 0600 "$ACL_FILE"
chown mosquitto:mosquitto "$ACL_FILE"

# Clean up any leftover temporary certificate staging directories from interrupted runs
if [ -w "$CERT_DIR" ]; then
  rm -rf "$CERT_DIR"/.gen.* 2>/dev/null || true
fi

# Build Subject Alternative Name (SAN) list for auto-generated dev TLS certificate.
# Base SAN covers local dev and internal Docker DNS; MQTT_TLS_EXTRA_SAN extends it for
# external/LAN/ESP32 clients (e.g. "DNS:mqtt.aquacare.local,IP:192.168.1.50").
SAN_VALUE="DNS:localhost,DNS:mqtt-broker,IP:127.0.0.1"
if [ -n "${MQTT_TLS_EXTRA_SAN:-}" ]; then
  EXTRA_SAN=""
  OLD_IFS="$IFS"
  IFS=','
  set -f
  for raw_entry in $MQTT_TLS_EXTRA_SAN; do
    entry=$(printf '%s' "$raw_entry" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')
    if [ -z "$entry" ]; then
      continue
    fi
    case "$entry" in
      DNS:*|IP:*)
        val="${entry#*:}"
        if [ -z "$val" ] || printf '%s' "$val" | grep -q '[[:space:],]'; then
          echo "ERROR: Invalid MQTT_TLS_EXTRA_SAN entry '$entry'. Expected DNS:<host> or IP:<addr>." >&2
          exit 1
        fi
        ;;
      *)
        echo "ERROR: Invalid MQTT_TLS_EXTRA_SAN entry '$entry'. Expected comma-separated DNS:<host> or IP:<addr> (e.g. DNS:mqtt.example.com,IP:192.168.1.50)." >&2
        exit 1
        ;;
    esac
    case ",$SAN_VALUE,$EXTRA_SAN," in
      *",$entry,"*) ;;
      *)
        if [ -n "$EXTRA_SAN" ]; then
          EXTRA_SAN="${EXTRA_SAN},${entry}"
        else
          EXTRA_SAN="${entry}"
        fi
        ;;
    esac
  done
  set +f
  IFS="$OLD_IFS"
  if [ -n "$EXTRA_SAN" ]; then
    SAN_VALUE="${SAN_VALUE},${EXTRA_SAN}"
  fi
fi

certs_match() {
  [ -f "$CERT_DIR/ca.crt" ] && [ -f "$CERT_DIR/server.crt" ] && [ -f "$CERT_DIR/server.key" ] || return 1
  openssl verify -CAfile "$CERT_DIR/ca.crt" "$CERT_DIR/server.crt" >/dev/null 2>&1 || return 1
  CERT_PUB=$(openssl x509 -in "$CERT_DIR/server.crt" -pubkey -noout 2>/dev/null) || return 1
  KEY_PUB=$(openssl pkey -in "$CERT_DIR/server.key" -pubout 2>/dev/null) || return 1
  [ -n "$CERT_PUB" ] && [ "$CERT_PUB" = "$KEY_PUB" ]
}

generate_ca() {
  echo "Generating self-signed development CA for Mosquitto..."
  TMP_CA_DIR=$(mktemp -d "$CERT_DIR/.gen.XXXXXX")
  trap 'rm -rf "$TMP_CA_DIR"' EXIT INT TERM

  openssl req -x509 -newkey rsa:2048 -nodes -sha256 -days 365 \
    -subj "/CN=AquaCare-Dev-CA" \
    -addext "basicConstraints=critical,CA:TRUE" \
    -addext "keyUsage=critical,keyCertSign,cRLSign" \
    -keyout "$TMP_CA_DIR/ca.key" \
    -out "$TMP_CA_DIR/ca.crt"

  chmod 0644 "$TMP_CA_DIR/ca.crt"
  chmod 0600 "$TMP_CA_DIR/ca.key"
  mv -f "$TMP_CA_DIR/ca.key" "$CERT_DIR/ca.key"
  mv -f "$TMP_CA_DIR/ca.crt" "$CERT_DIR/ca.crt"

  rm -rf "$TMP_CA_DIR"
  trap - EXIT INT TERM
}

generate_server_cert() {
  echo "Generating Mosquitto development server TLS certificate (SAN: ${SAN_VALUE})..."
  TMP_DIR=$(mktemp -d "$CERT_DIR/.gen.XXXXXX")
  trap 'rm -rf "$TMP_DIR"' EXIT INT TERM

  openssl req -newkey rsa:2048 -nodes \
    -subj "/CN=mqtt-broker" \
    -keyout "$TMP_DIR/server.key" \
    -out "$TMP_DIR/server.csr"

  cat > "$TMP_DIR/server.ext" <<EOF
authorityKeyIdentifier=keyid,issuer
basicConstraints=CA:FALSE
keyUsage = digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = ${SAN_VALUE}
EOF

  openssl x509 -req -sha256 -days 365 \
    -in "$TMP_DIR/server.csr" \
    -CA "$CERT_DIR/ca.crt" \
    -CAkey "$CERT_DIR/ca.key" \
    -CAcreateserial \
    -CAserial "$TMP_DIR/ca.srl" \
    -extfile "$TMP_DIR/server.ext" \
    -out "$TMP_DIR/server.crt"

  # Validate the staged key/cert pair before replacing active files in $CERT_DIR
  openssl verify -CAfile "$CERT_DIR/ca.crt" "$TMP_DIR/server.crt" >/dev/null
  NEW_CERT_PUB=$(openssl x509 -in "$TMP_DIR/server.crt" -pubkey -noout)
  NEW_KEY_PUB=$(openssl pkey -in "$TMP_DIR/server.key" -pubout)
  if [ -z "$NEW_CERT_PUB" ] || [ "$NEW_CERT_PUB" != "$NEW_KEY_PUB" ]; then
    echo "ERROR: Generated server certificate and private key do not match." >&2
    exit 1
  fi

  printf '%s\n' "$SAN_VALUE" > "$TMP_DIR/.dev-san"
  chmod 0644 "$TMP_DIR/server.crt" "$TMP_DIR/.dev-san"
  chmod 0600 "$TMP_DIR/server.key"

  mv -f "$TMP_DIR/server.key" "$CERT_DIR/server.key"
  mv -f "$TMP_DIR/server.crt" "$CERT_DIR/server.crt"
  mv -f "$TMP_DIR/.dev-san" "$SAN_MARKER"

  rm -rf "$TMP_DIR"
  trap - EXIT INT TERM
}

# Auto-generate or update self-signed development CA and server certificate if external certs are not provided
if [ ! -f "$CERT_DIR/ca.crt" ] || [ ! -f "$CERT_DIR/server.crt" ] || [ ! -f "$CERT_DIR/server.key" ]; then
  if [ ! -f "$CERT_DIR/ca.crt" ] || [ ! -f "$CERT_DIR/ca.key" ]; then
    generate_ca
  fi
  generate_server_cert
elif [ -f "$CERT_DIR/ca.key" ]; then
  CURRENT_SAN=""
  if [ -f "$SAN_MARKER" ]; then
    CURRENT_SAN=$(cat "$SAN_MARKER")
  fi
  if [ "$CURRENT_SAN" != "$SAN_VALUE" ] || ! certs_match; then
    generate_server_cert
  fi
elif [ -n "${MQTT_TLS_EXTRA_SAN:-}" ]; then
  echo "INFO: External TLS certificates detected in $CERT_DIR (no ca.key); ignoring MQTT_TLS_EXTRA_SAN."
fi

chown -R mosquitto:mosquitto /mosquitto/data
if [ -w "$CERT_DIR" ]; then
  chown -R mosquitto:mosquitto "$CERT_DIR" 2>/dev/null || true
fi

exec /usr/sbin/mosquitto -c /mosquitto/config/mosquitto.conf
