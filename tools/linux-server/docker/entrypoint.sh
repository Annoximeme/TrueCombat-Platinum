#!/bin/sh
# First start: fetch and verify the game data into /data, write server.cfg from the
# environment. Later starts: only refresh the binaries from the image. Your own edits to
# /data/home/tcetest/server.cfg are never overwritten (delete the file to regenerate it).
set -eu
DATA=${DATA_DIR:-/data}
TAG=${RELEASE:-$(cat "${KIT_DIR:-/opt/kit}/RELEASE" 2>/dev/null || echo latest)}
# Release server unreachable: start anyway when /data already holds this release in full (install.sh removes
# RELEASE once it has the manifest, before it touches a pak or the server, and writes it back only at the end).
if ! "${KIT_DIR:-/opt/kit}/install.sh" "$DATA" "$TAG"; then
  [ "$(cat "$DATA/RELEASE" 2>/dev/null)" = "$TAG" ] && [ -x "$DATA/server/platinum-server.x86_64" ] || exit 1
  echo "could not refresh from the release, starting with the installed $TAG data" >&2
fi
CFG="$DATA/home/tcetest/server.cfg"
if [ ! -f "$DATA/home/tcetest/.generated" ] || [ "${REGENERATE_CONFIG:-0}" = 1 ]; then
  plain() { printf '%s' "$1" | tr -d '"\;\r\n' | cut -c1-"${2:-64}"; }
  # clean also drops '\' (an info string refuses a value with one: such a server name lists as none);
  # plain keeps it for the rcon password, which is not in an info string
  clean() { plain "$1" "${2:-64}" | tr -d '\\'; }
  num() { v=$(printf '%s' "$1" | tr -d ' \t\r\n')
    case "$v" in ''|*[!0-9]*) echo "$3 is not a number, using $2" >&2; echo "$2" ;; *) echo "$v" ;; esac; }
  cat > "$CFG" <<CFG
// Written from the container environment. Edit freely; delete .generated to rewrite it from the environment.
set sv_hostname "$(clean "${SERVER_NAME:-TrueCombat: Platinum community server}")"
set sv_maxclients $(num "${MAX_PLAYERS:-16}" 16 MAX_PLAYERS)
set rconpassword "$(plain "${RCON_PASSWORD:-}" 40)"
set g_password "$(clean "${SERVER_PASSWORD:-}" 32)"
set sv_pure 0
set tcp_native_rounds $(num "${MODE:-2}" 2 MODE)
set tcp_roundtime $(num "${ROUND_TIME:-300}" 300 ROUND_TIME)
set g_roundlimit $(num "${ROUND_LIMIT:-10}" 10 ROUND_LIMIT)
set sv_mapRotationTime $(num "${MAP_TIME:-20}" 20 MAP_TIME)
set sv_mapRotation "$(clean "${MAP_ROTATION:-obj_village obj_railhouse obj_snow obj_delta obj_northport obj_stadtrand}" 400)"
set sv_fps 128
set g_antilag 1
set sv_timeout 20
set bot_minplayers $(num "${BOTS:-0}" 0 BOTS)
set bot_skill $(num "${BOT_SKILL:-3}" 3 BOT_SKILL)
set g_maxPing $(num "${MAX_PING:-0}" 0 MAX_PING)
set sv_autoDemo $(num "${RECORD_DEMOS:-0}" 0 RECORD_DEMOS)
$( [ -n "${DOWNLOAD_URL:-}" ] && printf 'set sv_wwwBaseURL "%s"\nset sv_wwwDownload 1\nset sv_allowDownload 1\n' "$(clean "$DOWNLOAD_URL" 200)" )
$( [ "${LIST_PUBLICLY:-1}" = 1 ] || printf 'set sv_master1 ""\n' )
map $(clean "${START_MAP:-obj_village}" 48)
CFG
  : > "$DATA/home/tcetest/.generated"
  echo "server.cfg written from the environment"
fi
export HOME_DIR="$DATA/home"
exec "$DATA/start.sh"
