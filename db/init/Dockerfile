# Dedicated PostgreSQL 15 + pgvector image with committed AquaCare bootstrap SQL baked in (S3-14).
# Only explicit tracked bootstrap files are copied so VPS never bind-mounts host db/init/
# and untracked files (e.g. db/init/99-scratch.sql) can never execute on an empty volume.
FROM pgvector/pgvector:pg15

COPY 01-init-schemas-roles.sh /docker-entrypoint-initdb.d/01-init-schemas-roles.sh
COPY sql/init-schemas-roles.sql /docker-entrypoint-initdb.d/sql/init-schemas-roles.sql

RUN chmod 0755 /docker-entrypoint-initdb.d/01-init-schemas-roles.sh \
 && chmod 0644 /docker-entrypoint-initdb.d/sql/init-schemas-roles.sql
