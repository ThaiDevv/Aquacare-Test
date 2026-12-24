#!/bin/sh
set -eu

if [ -z "${RABBITMQ_DEFAULT_USER:-}" ] || [ -z "${RABBITMQ_DEFAULT_PASS:-}" ]; then
  echo "ERROR: RABBITMQ_DEFAULT_USER and RABBITMQ_DEFAULT_PASS must be set in .env" >&2
  exit 1
fi

OUT_FILE="/var/lib/rabbitmq/definitions.generated.json"
TMP_FILE="${OUT_FILE}.tmp"

python3 - "$TMP_FILE" <<'PY'
import base64
import hashlib
import json
import os
import sys

out_path = sys.argv[1]
user = os.environ["RABBITMQ_DEFAULT_USER"]
password = os.environ["RABBITMQ_DEFAULT_PASS"]
vhost = os.environ.get("RABBITMQ_DEFAULT_VHOST") or "/"

# Compute RabbitMQ salted SHA-256 password hash (rabbit_password_hashing_sha256)
salt = os.urandom(4)
digest = hashlib.sha256(salt + password.encode("utf-8")).digest()
pass_hash = base64.b64encode(salt + digest).decode("ascii")

with open("/etc/rabbitmq/definitions.json", "r", encoding="utf-8") as f:
    topology = json.load(f)


def replace_vhost(obj):
    if isinstance(obj, dict):
        return {k: replace_vhost(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [replace_vhost(item) for item in obj]
    if obj == "${RABBITMQ_DEFAULT_VHOST}":
        return vhost
    return obj


topology = replace_vhost(topology)

definitions = {
    "users": [
        {
            "name": user,
            "password_hash": pass_hash,
            "hashing_algorithm": "rabbit_password_hashing_sha256",
            "tags": ["administrator"],
        }
    ],
    "vhosts": [{"name": vhost}],
    "permissions": [
        {
            "user": user,
            "vhost": vhost,
            "configure": ".*",
            "write": ".*",
            "read": ".*",
        }
    ],
}
definitions.update(topology)

with open(out_path, "w", encoding="utf-8") as f:
    json.dump(definitions, f, indent=2, ensure_ascii=False)
    f.write("\n")
PY

chmod 0600 "$TMP_FILE"
chown rabbitmq:rabbitmq "$TMP_FILE" 2>/dev/null || true
mv -f "$TMP_FILE" "$OUT_FILE"

exec docker-entrypoint.sh "$@"
