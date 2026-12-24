#!/bin/sh
set -eu

CA_FILE="/mosquitto/certs/ca.crt"
CERT_FILE="/mosquitto/certs/server.crt"

if [ ! -f "$CA_FILE" ] || [ ! -f "$CERT_FILE" ]; then
  echo "ERROR: TLS certificate files not found in /mosquitto/certs" >&2
  exit 1
fi

# Determine TLS verification target:
# 1. Explicit MQTT_TLS_HEALTHCHECK_HOST (DNS hostname or IP address)
# 2. Otherwise auto-detect from server.crt SAN: exact IP 127.0.0.1, else first DNS SAN, else first IP SAN
TARGET=$(printf '%s' "${MQTT_TLS_HEALTHCHECK_HOST:-}" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')
TARGET_TYPE=""

if [ -z "$TARGET" ]; then
  SAN_LINE=$(openssl x509 -in "$CERT_FILE" -noout -ext subjectAltName 2>/dev/null | tr '\n' ',' | sed 's/X509v3 Subject Alternative Name://g' || true)
  PARSED=$(printf '%s' "$SAN_LINE" | awk -F',' '
    {
      for (i = 1; i <= NF; i++) {
        gsub(/^[[:space:]]+|[[:space:]]+$/, "", $i)
        if ($i == "IP Address:127.0.0.1") {
          has_loopback = 1
        } else if (first_dns == "" && substr($i, 1, 4) == "DNS:") {
          first_dns = substr($i, 5)
        } else if (first_ip == "" && substr($i, 1, 11) == "IP Address:") {
          first_ip = substr($i, 12)
        }
      }
    }
    END {
      if (has_loopback) {
        print "ip 127.0.0.1"
      } else if (first_dns != "") {
        print "dns " first_dns
      } else if (first_ip != "") {
        print "ip " first_ip
      } else {
        print "ip 127.0.0.1"
      }
    }
  ')
  TARGET_TYPE="${PARSED%% *}"
  TARGET="${PARSED#* }"
  if [ "$TARGET_TYPE" = "dns" ]; then
    case "$TARGET" in
      \*.*) TARGET="healthcheck.${TARGET#\*.}" ;;
    esac
  fi
else
  if printf '%s' "$TARGET" | grep -Eq '^([0-9]{1,3}\.){3}[0-9]{1,3}$|^[0-9A-Fa-f:.]*:[0-9A-Fa-f:.]*$'; then
    TARGET_TYPE="ip"
  else
    TARGET_TYPE="dns"
  fi
fi

# 1. Verify external TLS listener (8883) with strict CA chain and hostname/IP verification
if [ "$TARGET_TYPE" = "ip" ]; then
  openssl s_client -connect 127.0.0.1:8883 -CAfile "$CA_FILE" \
    -verify_ip "$TARGET" -verify_return_error </dev/null >/dev/null 2>&1
else
  openssl s_client -connect 127.0.0.1:8883 -CAfile "$CA_FILE" \
    -servername "$TARGET" -verify_hostname "$TARGET" -verify_return_error </dev/null >/dev/null 2>&1
fi

# 2. Verify MQTT broker authentication and subscription readiness
if [ "$TARGET" = "127.0.0.1" ]; then
  mosquitto_sub -h 127.0.0.1 -p 8883 --cafile "$CA_FILE" \
    -u "$MQTT_USERNAME" -P "$MQTT_PASSWORD" \
    -t '$SYS/broker/version' -C 1 -W 3 >/dev/null 2>&1
else
  mosquitto_sub -h 127.0.0.1 -p 1883 \
    -u "$MQTT_USERNAME" -P "$MQTT_PASSWORD" \
    -t '$SYS/broker/version' -C 1 -W 3 >/dev/null 2>&1
fi
