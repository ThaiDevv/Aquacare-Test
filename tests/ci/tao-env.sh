#!/bin/sh
# Sinh mật khẩu và khóa ngẫu nhiên cho một cụm AquaCare. Dùng: sh tao-env.sh <tệp ra>
set -eu
umask 077

mk() { openssl rand -hex 16; }
mot_dong() { awk '{ printf "%s\\n", $0 }'; }

PG=$(mk)
KHOA=$(openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 2>/dev/null)

cat > "$1" <<EOF
COMPOSE_PROFILES=local-db
DB_HOST=postgres
DB_SSLMODE=disable
POSTGRES_PASSWORD=$PG
FLYWAY_USER=postgres
FLYWAY_PASSWORD=$PG
DB_PASSWORD_IDENTITY=$(mk)
DB_PASSWORD_POND_CONFIG=$(mk)
DB_PASSWORD_IOT_DEVICE=$(mk)
DB_PASSWORD_FEEDING_VISION=$(mk)
DB_PASSWORD_AI_RAG=$(mk)
DB_PASSWORD_COMMERCE_OPS=$(mk)
DB_PASSWORD_NOTIFICATION=$(mk)
RABBITMQ_DEFAULT_USER=aquacare
RABBITMQ_DEFAULT_PASS=$(mk)
MQTT_USERNAME=aquacare_iot
MQTT_PASSWORD=$(mk)
JWT_ISSUER=aquacare-identity
JWT_PRIVATE_KEY='$(echo "$KHOA" | mot_dong)'
JWT_PUBLIC_KEY='$(echo "$KHOA" | openssl rsa -pubout 2>/dev/null | mot_dong)'
SEED_USERS_ENABLED=true
SEED_USER_PASSWORD=$(mk)
EOF
