#!/usr/bin/env bash
# Builds everything the knowledge graph reads (docs/ARCHITECTURE.md §5.5).
#
# Run on the host from the repository (or release) root, with the stack up:
#   bash deploy/kg/load-reference.sh
#
#   --skip-import   keep kg_kgs / kg_isos, only rebuild schema kg, the role and the graph
#
# Steps:
#   0. The KGS and ISOS inventories are downloaded from the federal geodata service, unless
#      an administrator did that already on the page «Federal data». To take over a new release:
#      download it there, then run this script again.
#   1. ili2pg imports the KGS and ISOS inventories into the schemas
#      kg_kgs and kg_isos of interop_course (dropped and rebuilt every time).
#   2. deploy/kg/kg-schema.sql builds schema kg — the tables the mapping reads, in WGS 84
#      with GiST indexes — and the read-only login role kg_reader.
#   3. Ontop materialises the virtual graph into ${DATA_ROOT}/kg/kg-materialized.ttl,
#      the snapshot the triple store loads.
#   4. kg and triplestore are (re)started.
#
# Needs KG_DB_PASSWORD in deploy/.env (generate: openssl rand -base64 36 | tr -d '/+=').
# The password travels only through stdin and the containers' environment — never argv.
#
# Which stack: the one deploy/.env names (COMPOSE_FILE, written by deploy/init_env.py);
# without that, the base file and project interop. To override:
#   COMPOSE_PROJECT=… COMPOSE_FILES="-f a.yml -f b.yml"
set -euo pipefail

# Git Bash on Windows rewrites arguments that look like POSIX paths (/material/...)
# into Windows paths before docker sees them. These are paths inside containers.
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*'
# A host directory the way Docker wants it: on Git Bash the Windows form, else as is.
host_path() { (cd "$1" && { pwd -W 2>/dev/null || pwd; }); }

cd "$(dirname "$0")/../.."
SKIP_IMPORT=false
[ "${1:-}" = "--skip-import" ] && SKIP_IMPORT=true

ENV_FILE=deploy/.env
[ -f "$ENV_FILE" ] || { echo "ERROR: $ENV_FILE missing" >&2; exit 1; }
# A key that is not in the file is an empty value, not an error.
env_value() { { grep -E "^$1=" "$ENV_FILE" || true; } | tail -1 | cut -d= -f2- | tr -d '\r'; }
KG_DB_PASSWORD=$(env_value KG_DB_PASSWORD)
[ -n "$KG_DB_PASSWORD" ] || {
  echo "ERROR: KG_DB_PASSWORD is not set in $ENV_FILE." >&2
  exit 1
}
# Letters and digits only: it is handed to psql as a \set value.
case "$KG_DB_PASSWORD" in *[!A-Za-z0-9]*)
  echo "ERROR: KG_DB_PASSWORD may contain letters and digits only." >&2; exit 1 ;;
esac
DATA_ROOT=$(env_value DATA_ROOT); DATA_ROOT=${DATA_ROOT:-/data/interop}
case "$DATA_ROOT" in /*) ;; *) DATA_ROOT="deploy/${DATA_ROOT#./}" ;; esac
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
psql_super() { "${COMPOSE[@]}" exec -T db psql -v ON_ERROR_STOP=1 -q -U "$SUPERUSER" -d "$COURSE_DB" "$@"; }

# ------------------------------------------------------------------ 1. ili2pg
# The flag set of the platform's own schema import (backend/app/services/tools.py),
# so the tables look exactly like the ones the course exercises produce.
ili2pg() {
  local schema=$1; shift
  # Runs in a worker container: it has Java, ili2pg and the course material at
  # /material, and reads the API role's password from its own environment.
  "${COMPOSE[@]}" run --rm --no-deps -T worker sh -c '
    exec java -Xmx2g -jar /opt/ili2pg/ili2pg.jar \
      --dbhost db --dbport 5432 --dbdatabase "$COURSE_DB_NAME" \
      --dbusr "$APP_DB_USER" --dbpwd "$APP_DB_PASSWORD" \
      --dbschema "$0" --modeldir "/material;http://models.interlis.ch/" "$@"' "$schema" "$@"
}
SCHEMA_FLAGS=(--coalesceCatalogueRef --createNumChecks --createUnique --createFk --createFkIdx
  --coalesceMultiSurface --coalesceMultiLine --coalesceMultiPoint --coalesceArray
  --beautifyEnumDispName --createGeomIdx --createMetaInfo --expandMultilingual
  --createTypeConstraint --createEnumTabsWithId --createTidCol --smart2Inheritance
  --strokeArcs --createBasketCol=true --defaultSrsAuth EPSG --defaultSrsCode 2056
  --createNlsTab)

load() {
  local schema=$1 model=$2 catalogue=$3 data=$4
  echo "== $schema: $model"
  psql_super -c "DROP SCHEMA IF EXISTS $schema CASCADE"
  ili2pg "$schema" --schemaimport "${SCHEMA_FLAGS[@]}" --models "$model"
  ili2pg "$schema" --import --importTid --dataset catalogues "$catalogue"
  ili2pg "$schema" --import --importTid --dataset inventory "$data"
}

if [ "$SKIP_IMPORT" = false ]; then
  echo "== federal inventories"
  "${COMPOSE[@]}" run --rm --no-deps -T worker \
    python3 -m app.services.federal_data kgs isos --if-missing
  load kg_kgs KGS_PBC_V2_2 /data/material/KGS_2056/KGS_PBC_Catalogues_V2_2.xml \
       /data/material/KGS_2056/KGS_PBC_V2_2.xtf
  load kg_isos ISOS_V2 /data/material/ISOS_2056/ISOS_Catalogues_V2.xml \
       /data/material/ISOS_2056/ISOS_V2.xtf
fi

# ------------------------------------------------------- 2. schema kg + role
echo "== schema kg and role kg_reader"
{
  printf '\\set kg_password %s\n' "$KG_DB_PASSWORD"
  printf '\\set course_db %s\n' "$COURSE_DB"
  cat deploy/kg/kg-schema.sql
} | psql_super -f -
unset KG_DB_PASSWORD

# The MCP service's role reads these schemas too; DROP SCHEMA took its grants along.
if [ -n "$(env_value MCP_DB_PASSWORD)" ]; then
  bash deploy/mcp/setup-role.sh
fi

# ----------------------------------------------------------- 3. materialise
echo "== materialising the graph"
OUT="$DATA_ROOT/kg"
mkdir -p "$OUT" 2>/dev/null || true
# When the triple store started before this script ever ran, Docker created the
# bind-mount directory as root. Take it over from a throwaway root container, as
# deploy-remote.ps1 does for the data directory — no sudo needed.
if [ ! -w "$OUT" ]; then
  docker run --rm -v "$(host_path "$OUT"):/d" alpine:3.20 chown "$(id -u):$(id -g)" /d
fi
# Ontop logs to stdout, so the graph goes to a file (-o), written as the calling
# user. It picks the file name itself (it replaces or adds the extension), hence a
# scratch directory and whatever single .ttl file appears there.
TMP="$OUT/.materialize"
rm -rf "$TMP"; mkdir -p "$TMP"
"${COMPOSE[@]}" run --rm --no-deps -T --user "$(id -u):$(id -g)" \
  -v "$(host_path "$TMP"):/out" kg ontop materialize \
  -p /kg/ontop.properties -m /kg/mapping.obda -t /kg/ontology.ttl -a /kg/facts.ttl \
  -f turtle -o /out/graph
GRAPH=$(find "$TMP" -maxdepth 1 -name '*.ttl' -size +0 | head -1)
[ -n "$GRAPH" ] || { echo "ERROR: Ontop wrote no graph into $TMP" >&2; exit 1; }
mv "$GRAPH" "$OUT/kg-materialized.ttl"
rm -rf "$TMP"
echo "   $(grep -c ' \.$' "$OUT/kg-materialized.ttl" || true) statements (approx.)"

# ---------------------------------------------------------------- 4. restart
# The pause lets a bind mount that lags behind the host (Docker Desktop) show the
# new file before Fuseki reads it; on the Linux host it costs two seconds.
sync; sleep 2
"${COMPOSE[@]}" up -d --no-deps --force-recreate kg triplestore
echo "== done"
