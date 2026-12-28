#!/bin/sh
# db-gate — opens and closes the published PostgreSQL port with the course calendar.
#
# Docker keeps the port published at all times (HOST_BIND=0.0.0.0). What changes
# is whether the host lets traffic from outside reach it. The decision comes from
# the API (GET /api/v1/public/db-access), fetched through the reverse proxy on loopback, so
# this container holds no database credentials. It runs on the host network with
# NET_ADMIN because that is the only way to change the host's packet filter from a
# container — which is exactly why it does nothing else.
#
# Its rule lives in a chain of its own, INTEROP-DB-GATE, jumped to from
# DOCKER-USER: the chain Docker reserves for this and does not rewrite. Other
# chains may hang off DOCKER-USER already (a host's own egress rules, say); this
# script only ever inserts its own jump and replaces its own chain, nothing else.
#
# Environment:
#   DB_GATE_HOST      public host name of the platform (the proxy routes by it)
#   DB_GATE_PORT      published database port                    (default 5432)
#   DB_GATE_INTERVAL  seconds between checks                     (default 300)
#   DB_GATE_MODE      auto | open | closed                       (default auto)
#                     open and closed pin the state, e.g. for maintenance.
#   DB_GATE_CHAIN     chain name                      (default INTEROP-DB-GATE)
#   DB_GATE_ONCE      1 = apply once and exit (for testing)

set -u

HOST="${DB_GATE_HOST:?set DB_GATE_HOST}"
PORT="${DB_GATE_PORT:-5432}"
INTERVAL="${DB_GATE_INTERVAL:-300}"
MODE="${DB_GATE_MODE:-auto}"
CHAIN="${DB_GATE_CHAIN:-INTEROP-DB-GATE}"
ONCE="${DB_GATE_ONCE:-0}"
URL="https://${HOST}/api/v1/public/db-access"

log() { printf '%s db-gate: %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }

case "$MODE" in
  auto | open | closed) ;;
  *) log "DB_GATE_MODE must be auto, open or closed, not '$MODE'"; exit 2 ;;
esac

# The state the host is in right now, read from the chain itself. A restarted
# gate — every deploy restarts it — carries on from there instead of guessing.
current_state() {
  if ! iptables -S "$CHAIN" >/dev/null 2>&1; then
    echo none
  elif iptables -S "$CHAIN" | grep -q -- '-j DROP'; then
    echo closed
  else
    echo open
  fi
}

# Replace the chain's contents in one atomic step. With --noflush,
# iptables-restore leaves every other chain alone and flushes only the one it
# declares, so there is no moment in which a closed port is briefly open.
write_chain() {
  {
    echo '*filter'
    echo ":$CHAIN - [0:0]"
    if [ "$1" = closed ]; then
      # Traffic from the host itself and between containers is never ours to stop.
      echo "-A $CHAIN -i lo -j RETURN"
      echo "-A $CHAIN -i docker0 -j RETURN"
      echo "-A $CHAIN -i br-+ -j RETURN"
      # New connections from outside to the published port. The original
      # destination port is the one the client dialled, before Docker's DNAT.
      # Sessions that are already open are left to finish on their own.
      echo "-A $CHAIN -p tcp -m conntrack --ctstate NEW --ctorigdstport $PORT --ctdir ORIGINAL -j DROP"
    fi
    echo "-A $CHAIN -j RETURN"
    echo 'COMMIT'
  } | iptables-restore --noflush
}

# Docker, and whatever else manages the host's firewall, rebuild DOCKER-USER's entry points from
# time to time; re-check the jump on every cycle rather than trusting it stayed.
ensure_jump() {
  iptables -C DOCKER-USER -j "$CHAIN" 2>/dev/null || iptables -I DOCKER-USER 1 -j "$CHAIN"
}

wanted_state() {
  case "$MODE" in
    open | closed) echo "$MODE"; return 0 ;;
  esac
  body=$(curl -fsS --max-time 20 --resolve "${HOST}:443:127.0.0.1" "$URL") || return 1
  case "$(printf '%s' "$body" | jq -r '.open' 2>/dev/null)" in
    true) echo open ;;
    false) echo closed ;;
    *) return 1 ;;
  esac
}

stop() {
  # Deliberately no cleanup: a stopped gate must not open the port.
  log "stopping; the port stays $(current_state)"
  exit 0
}
trap stop TERM INT

state=$(current_state)
log "starting: mode=$MODE port=$PORT interval=${INTERVAL}s chain=$CHAIN host state=$state"

# A host without the chain — the very first start, or after a reboot — is closed
# until the API says otherwise, and asks again quickly so a deploy does not leave
# the port shut for a whole interval.
fast=0
if [ "$state" = none ]; then
  write_chain closed
  state=closed
  fast=1
  log "no previous state on this host — closed until the course calendar answers"
fi
ensure_jump

reachable=1
while :; do
  if want=$(wanted_state); then
    [ "$reachable" = 0 ] && log "course calendar readable again"
    reachable=1
    fast=0
  else
    want=$state
    [ "$reachable" = 1 ] && log "cannot read the course calendar — keeping the port $state"
    reachable=0
  fi

  if [ "$want" != "$state" ] || [ "$(current_state)" != "$want" ]; then
    write_chain "$want"
    state=$want
    log "port $PORT is now $state to the outside"
  fi
  ensure_jump

  [ "$ONCE" = 1 ] && exit 0
  if [ "$fast" = 1 ]; then sleep 10 & else sleep "$INTERVAL" & fi
  wait $!
done
