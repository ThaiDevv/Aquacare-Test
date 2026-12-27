#!/bin/sh
# db/init/01-init-schemas-roles.sh
# Task: OOP-3 [S1-04] | Refs: SRS CON-MICRO-001, SW-002, SW-ENV-003, NFR-SEC-002
# Idempotent bootstrap for BOTH Docker (pgvector/pgvector:pg15 /docker-entrypoint-initdb.d)
# and Supabase PostgreSQL 15+ (via `sh /db/init/01-init-schemas-roles.sh`).
# Computes RFC 7677 SCRAM-SHA-256 verifiers client-side so plaintext passwords NEVER enter SQL or server logs.
# Wrapped in a subshell so it is safe whether executed directly or sourced by docker-entrypoint.sh.

(
set -eu

# Locate companion SQL file (prefer sibling sql/ beside script, then Docker initdb.d / /db/init mounts)
SQL_FILE=""
for candidate in \
    "$(dirname "$0")/sql/init-schemas-roles.sql" \
    "/docker-entrypoint-initdb.d/sql/init-schemas-roles.sql" \
    "/db/init/sql/init-schemas-roles.sql"
do
    if [ -f "$candidate" ]; then
        SQL_FILE="$candidate"
        break
    fi
done

if [ -z "$SQL_FILE" ]; then
    echo "ERROR: Could not locate sql/init-schemas-roles.sql next to 01-init-schemas-roles.sh" >&2
    exit 1
fi

# Compute RFC 7677 SCRAM-SHA-256 verifier (4096 iterations, 16-byte CSPRNG salt from /dev/urandom)
# Reads password directly from environment memory (never passed via CLI argv / ps)
compute_scram_verifier() {
    var_name="$1"
    SCRAM_INPUT_VAR="$var_name" perl -e '
        use strict;
        use warnings;
        use Digest::SHA qw(sha256 hmac_sha256);
        use MIME::Base64 qw(encode_base64);

        my $var = $ENV{SCRAM_INPUT_VAR};
        my $pwd = $ENV{$var};
        if (!defined $pwd) {
            die "Missing environment variable $var\n";
        }
        $pwd =~ s/\r$//;
        if ($pwd =~ /^\s*$/) {
            die "Empty environment variable $var\n";
        }

        # Allow pre-computed SCRAM-SHA-256 verifier directly
        if ($pwd =~ /^SCRAM-SHA-256\$[0-9]+:[A-Za-z0-9+\/]+=*\$[A-Za-z0-9+\/]+=*:[A-Za-z0-9+\/]+=*$/) {
            print $pwd;
            exit 0;
        }

        open my $urand, "<:raw", "/dev/urandom" or die "Cannot open /dev/urandom: $!\n";
        my $salt;
        my $n = sysread($urand, $salt, 16);
        close $urand;
        die "Failed to read 16 random bytes from /dev/urandom\n" unless defined($n) && $n == 16;

        my $iter = 4096;
        my $u = hmac_sha256($salt . pack("N", 1), $pwd);
        my $salted = $u;
        for (my $i = 1; $i < $iter; $i++) {
            $u = hmac_sha256($u, $pwd);
            $salted ^= $u;
        }

        my $client_key = hmac_sha256("Client Key", $salted);
        my $stored_key = sha256($client_key);
        my $server_key = hmac_sha256("Server Key", $salted);

        print "SCRAM-SHA-256\$${iter}:"
            . encode_base64($salt, "")
            . "\$"
            . encode_base64($stored_key, "")
            . ":"
            . encode_base64($server_key, "");
    '
}

DB_SCRAM_IDENTITY="$(compute_scram_verifier DB_PASSWORD_IDENTITY)"
DB_SCRAM_POND_CONFIG="$(compute_scram_verifier DB_PASSWORD_POND_CONFIG)"
DB_SCRAM_IOT_DEVICE="$(compute_scram_verifier DB_PASSWORD_IOT_DEVICE)"
DB_SCRAM_FEEDING_VISION="$(compute_scram_verifier DB_PASSWORD_FEEDING_VISION)"
DB_SCRAM_AI_RAG="$(compute_scram_verifier DB_PASSWORD_AI_RAG)"
DB_SCRAM_COMMERCE_OPS="$(compute_scram_verifier DB_PASSWORD_COMMERCE_OPS)"
DB_SCRAM_NOTIFICATION="$(compute_scram_verifier DB_PASSWORD_NOTIFICATION)"

CLEAN_DATABASE_URL="$(printf '%s' "${DATABASE_URL:-}" | tr -d '\r')"
CLEAN_MIGRATOR_ROLE="$(printf '%s' "${DB_MIGRATOR_ROLE:-}" | tr -d '\r')"

export DB_SCRAM_IDENTITY \
       DB_SCRAM_POND_CONFIG \
       DB_SCRAM_IOT_DEVICE \
       DB_SCRAM_FEEDING_VISION \
       DB_SCRAM_AI_RAG \
       DB_SCRAM_COMMERCE_OPS \
       DB_SCRAM_NOTIFICATION
export DB_MIGRATOR_ROLE="$CLEAN_MIGRATOR_ROLE"

# Strip plaintext DB_PASSWORD_* variables before invoking psql so psql only sees SCRAM verifiers
if [ -n "$CLEAN_DATABASE_URL" ]; then
    env -u DB_PASSWORD_IDENTITY \
        -u DB_PASSWORD_POND_CONFIG \
        -u DB_PASSWORD_IOT_DEVICE \
        -u DB_PASSWORD_FEEDING_VISION \
        -u DB_PASSWORD_AI_RAG \
        -u DB_PASSWORD_COMMERCE_OPS \
        -u DB_PASSWORD_NOTIFICATION \
        psql -v ON_ERROR_STOP=1 "$CLEAN_DATABASE_URL" -f "$SQL_FILE"
else
    PG_USER="${POSTGRES_USER:-postgres}"
    PG_DB="${POSTGRES_DB:-$PG_USER}"
    env -u DB_PASSWORD_IDENTITY \
        -u DB_PASSWORD_POND_CONFIG \
        -u DB_PASSWORD_IOT_DEVICE \
        -u DB_PASSWORD_FEEDING_VISION \
        -u DB_PASSWORD_AI_RAG \
        -u DB_PASSWORD_COMMERCE_OPS \
        -u DB_PASSWORD_NOTIFICATION \
        psql -v ON_ERROR_STOP=1 --username "$PG_USER" --dbname "$PG_DB" -f "$SQL_FILE"
fi
)
