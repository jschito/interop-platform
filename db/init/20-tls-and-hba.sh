#!/bin/bash
# =====================================================================
#  TLS + pg_hba for a database port that is reachable from the internet.
#
#  Rules:
#    - anything arriving over the network must be TLS ("hostssl" only, no "host")
#    - the superuser is never reachable from off-host
#    - scram-sha-256 everywhere
# =====================================================================
set -euo pipefail

PGDATA_DIR="${PGDATA:-/var/lib/postgresql/data}"
CERT="${DB_SSL_CERT_FILE:-}"
KEY="${DB_SSL_KEY_FILE:-}"

# Self-signed fallback: good enough for sslmode=require. Swap in the Let's Encrypt
# certificate for the database host name to make sslmode=verify-full work
# (see docs/DNS_AND_EXPOSURE.md §3).
if [ -z "$CERT" ] || [ ! -f "$CERT" ]; then
  CERT="$PGDATA_DIR/server.crt"
  KEY="$PGDATA_DIR/server.key"
  echo "[init] generating self-signed certificate for ${DB_PUBLIC_HOSTNAME:-localhost}"
  openssl req -new -x509 -days 825 -nodes -text \
    -out "$CERT" -keyout "$KEY" \
    -subj "/CN=${DB_PUBLIC_HOSTNAME:-localhost}" >/dev/null 2>&1
fi

chmod 600 "$KEY"
chown postgres:postgres "$CERT" "$KEY"

cat >> "$PGDATA_DIR/postgresql.conf" <<-EOCONF

	# --- added by db/init/20-tls-and-hba.sh ---
	ssl = on
	ssl_cert_file = '${CERT}'
	ssl_key_file = '${KEY}'
	ssl_min_protocol_version = 'TLSv1.2'
	password_encryption = 'scram-sha-256'

	# A participant with an open QGIS project holds connections for hours.
	max_connections = 200
	idle_in_transaction_session_timeout = '5min'
	# Deliberately generous: an ili2pg schema import is slow. Per-seat roles get a
	# tighter statement_timeout during provisioning.
	statement_timeout = '30min'

	log_connections = on
	log_disconnections = on
	log_min_duration_statement = 10000
EOCONF

cat > "$PGDATA_DIR/pg_hba.conf" <<-EOHBA
	# TYPE   DATABASE   USER            ADDRESS        METHOD

	# Local socket — container init and maintenance only.
	local    all        all                            trust
	host     all        all             127.0.0.1/32   scram-sha-256
	host     all        all             ::1/128        scram-sha-256

	# The superuser must not be reachable over the network, published port or not.
	hostssl  all        ${POSTGRES_USER}  0.0.0.0/0    reject
	hostssl  all        ${POSTGRES_USER}  ::/0         reject
	host     all        ${POSTGRES_USER}  0.0.0.0/0    reject
	host     all        ${POSTGRES_USER}  ::/0         reject

	# Everyone else: TLS mandatory. Plain "host" lines are intentionally absent,
	# so a non-TLS connection attempt is rejected rather than silently accepted.
	hostssl  all        all             0.0.0.0/0      scram-sha-256
	hostssl  all        all             ::/0           scram-sha-256
EOHBA

chown postgres:postgres "$PGDATA_DIR/pg_hba.conf"
chmod 600 "$PGDATA_DIR/pg_hba.conf"

echo "[init] TLS enabled, pg_hba written (hostssl only)"
