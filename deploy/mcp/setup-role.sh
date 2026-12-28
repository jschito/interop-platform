#!/usr/bin/env bash
# Creates or updates the role mcp_reader of the MCP service «geo-kurs»
# (docs/ARCHITECTURE.md §5.6). Run on the host from the repository (or release) root,
# with the stack up:
#   bash deploy/mcp/setup-role.sh
#
# Needs MCP_DB_PASSWORD in deploy/.env (generate: openssl rand -base64 36 | tr -d '/+=').
# The password travels only through stdin — never argv.
# Which stack: the one deploy/.env names (COMPOSE_FILE); to override:
#   COMPOSE_PROJECT=… COMPOSE_FILES="-f a.yml -f b.yml"
set -euo pipefail

cd "$(dirname "$0")/../.."
ENV_FILE=deploy/.env
[ -f "$ENV_FILE" ] || { echo "ERROR: $ENV_FILE missing" >&2; exit 1; }
# A key that is not in the file is an empty value, not an error.
env_value() { { grep -E "^$1=" "$ENV_FILE" || true; } | tail -1 | cut -d= -f2- | tr -d '\r'; }
MCP_DB_PASSWORD=$(env_value MCP_DB_PASSWORD)
[ -n "$MCP_DB_PASSWORD" ] || {
  echo "ERROR: MCP_DB_PASSWORD is not set in $ENV_FILE." >&2
  exit 1
}
# Letters and digits only: it is handed to psql as a \set value.
case "$MCP_DB_PASSWORD" in *[!A-Za-z0-9]*)
  echo "ERROR: MCP_DB_PASSWORD may contain letters and digits only." >&2; exit 1 ;;
esac
COURSE_DB=$(env_value COURSE_DB_NAME); COURSE_DB=${COURSE_DB:-interop_course}
SUPERUSER=$(env_value POSTGRES_SUPERUSER); SUPERUSER=${SUPERUSER:-postgres}

# deploy/.env written by deploy/init_env.py names the compose files and the project
# itself (COMPOSE_FILE, COMPOSE_PROJECT_NAME). Otherwise: the base file, project interop.
if [ -z "${COMPOSE_FILES:-}" ] && [ -n "$(env_value COMPOSE_FILE)" ]; then
  COMPOSE=(docker compose --env-file "$ENV_FILE")
else
  # shellcheck disable=SC2206
  COMPOSE=(docker compose -p "${COMPOSE_PROJECT:-interop}" ${COMPOSE_FILES:--f deploy/docker-compose.yml} --env-file "$ENV_FILE")
fi

echo "== role mcp_reader"
{
  printf '\set mcp_password %s\n' "$MCP_DB_PASSWORD"
  printf '\set course_db %s\n' "$COURSE_DB"
  cat deploy/mcp/mcp-role.sql
} | "${COMPOSE[@]}" exec -T db psql -v ON_ERROR_STOP=1 -q -U "$SUPERUSER" -d "$COURSE_DB" -f -
unset MCP_DB_PASSWORD
echo "== done"
