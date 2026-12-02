#!/bin/bash
# Kit gate: what a feature kit must pass before the release integrator takes it (release-speed plan, 2026-11-17).
# Runs in a cloud thread's own container (or any Linux box), never on the VPS, never on the release PC:
#   1. compose the base release source and apply the kit's patches in order (git apply, no fuzz)
#   2. metadata scan of the whole tree (C2PA / tool metadata in images, paks, embedded image arrays)
#   2b. shader check: when the kit changes renderer_dx12, every phase 1 world shader variant through Microsoft's FXC
#       under Wine (shadercheck.py, compiler in $FXC10); fails only on variants that compile on the base and not with the kit
#   3. Windows cross-build with -Werror flags as the PC uses, plus the native probes under wine
#   4. Linux dedicated server build
#   5. bots soak on the given maps (crash / hang / no join / no combat fail it), with server CPU per map
#
#   tools/ci/kit-gate.sh <base> <kit folder> ["obj_village obj_snow"] [minutes per map]
#
# <base> is a published release tag (v0.38.0-sandbox34), or, before that release is published, a frozen
# candidate's source as a zip or folder (the integrator keeps the newest one in
# /mnt/project-files/release-speed/base/). With a local base the bots soak uses the game data of DATA_TAG
# (default: the newest published release) under this build's server and game modules.
#
# The kit folder holds patches/*.patch (applied in name order) and optionally files/ (copied over the tree
# afterwards, same relative paths). Result: kit-gate/SUMMARY.md and exit 0 only when every step passed.
# Put the SUMMARY.md next to the kit manifest; the integrator only accepts kits with a passing summary
# that names the same base tag and kit checksum.
#
# Environment: as build-windows.sh (LLVM_MINGW, SL_SDK, EOS_INCLUDE, BUILD_CACHE); TOOLCHAIN (default ~/toolchain) is set up
# on first use with setup-toolchain.sh. SKIP="windows bots" skips steps (the summary then says NOT a full gate).
# FXC10 (default /mnt/project-files/integration/tools/fxc10) holds fc.exe + Microsoft's d3dcompiler_47.dll 10.0.
# SCAN_CHANGED=1 scans only the files the kit changes (for a base that already passed a full scan); DATA
# shares the soak game data between runs (downloaded once).
set -uo pipefail
BASE=${1:?base tag (v0.38.0-sandbox34) or a source zip/folder}; KIT=$(cd "${2:?kit folder}" && pwd); MAPS=${3:-"obj_village obj_snow"}; MIN=${4:-3}
HERE=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$HERE/../.." && pwd)
W=${WORK:-$PWD/kit-gate}; mkdir -p "$W"; S="$W/SUMMARY.md"; SKIP=${SKIP:-}
TOOLCHAIN=${TOOLCHAIN:-$HOME/toolchain}
if [ -e "$BASE" ]; then
  BASE=$(cd "$(dirname "$BASE")" && pwd)/$(basename "$BASE")
  basesum=$( [ -f "$BASE" ] && sha256sum "$BASE" | cut -c1-16 || echo folder)
  DATA_TAG=${DATA_TAG:-$(curl -fsSL https://api.github.com/repos/${GITHUB_REPOSITORY:-Annoximeme/TrueCombat-Platinum}/releases/latest 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["tag_name"])' 2>/dev/null || echo v0.37.3-sandbox33)}
  BASE_LABEL="$(basename "$BASE") (sha256 $basesum; game data $DATA_TAG)"
else
  DATA_TAG=${DATA_TAG:-$BASE}; BASE_LABEL=$BASE
fi
kitsum=$(cd "$KIT" && find . -type f ! -name SUMMARY.md -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -c1-16)
{ echo "# Kit gate: $(basename "$KIT")"; echo; echo "- Base: $BASE_LABEL"; echo "- Kit checksum: $kitsum"
  echo "- Started: $(date -u +%FT%TZ)"; echo; echo "| Step | Result | Time |"; echo "|---|---|---|"; } > "$S"
fail=0
step() {
  local name=$1; shift; local t0=$SECONDS
  case " $SKIP " in *" $name "*) echo "| $name | skipped | |" >> "$S"; return 0;; esac
  if "$@" > "$W/$name.log" 2>&1; then echo "| $name | pass | $((SECONDS - t0)) s |" >> "$S"; echo "== $name pass"
  else echo "| $name | **FAIL** | $((SECONDS - t0)) s |" >> "$S"; echo "== $name FAIL (log $W/$name.log)"; tail -25 "$W/$name.log"; fail=1; return 1; fi
}

compose() {
  rm -rf "$W/src"
  if [ -f "$BASE" ]; then mkdir -p "$W/src" && unzip -q "$BASE" -d "$W/src" || return 1
  elif [ -d "$BASE" ]; then cp -r "$BASE/." "$W/src/" || return 1
  else (cd "$W" && "$HERE/compose-source.sh" "$BASE" src) || return 1; fi
  # a candidate snapshot (experiments/integration/<run>/source) keeps the engine at etlegacy/; releases ship it as reference/etlegacy/
  if [ -d "$W/src/etlegacy" ] && [ ! -d "$W/src/reference/etlegacy" ]; then mkdir -p "$W/src/reference" && mv "$W/src/etlegacy" "$W/src/reference/"; fi
  cd "$W/src" || return 1
  git init -q . && git add -A >/dev/null && git -c user.name=gate -c user.email=gate@localhost commit -qm base || return 1
  for p in $(ls "$KIT"/patches/*.patch 2>/dev/null | sort); do
    echo "apply $(basename "$p")"; git apply --whitespace=nowarn "$p" || { echo "does not apply on $BASE_LABEL: $(basename "$p")"; return 1; }
  done
  [ -d "$KIT/files" ] && cp -r "$KIT/files/." "$W/src/"
  git status --short | wc -l | sed 's/^/files changed by the kit: /'
}
scan_changed() {  # the kit's files only: the base passed a full scan before
  (cd "$W/src" && git add -A >/dev/null && git diff --cached --name-only --diff-filter=d -z) > "$W/changed.lst" || return 1
  echo "scan of the $(tr -cd '\0' < "$W/changed.lst" | wc -c) files the kit changes (base scanned in full before)"
  [ -s "$W/changed.lst" ] || return 0
  (cd "$W/src" && xargs -0 python3 "$HERE/scan_metadata.py" < "$W/changed.lst")
}
shader_tree() {  # $1 tree, $2 out: renderer_dx12 as the Windows build compiles it (dev repo: shipped files on top)
  local m="$1/analysis_scripts/dlss/patch-manifest.json" x="$1/experiments/dlss/source" f
  mkdir -p "$2" && cp -r "$1/reference/etlegacy/src/renderer_dx12/." "$2/" || return 1
  [ -d "$x/src" ] && [ -f "$m" ] || return 0
  for f in $(python3 -c 'import json,sys; print(" ".join(json.load(open(sys.argv[1]))["files"]))' "$m"); do
    case $f in src/renderer_dx12/*) cp "$x/$f" "$2/${f#src/renderer_dx12/}" || return 1;; esac
  done
}
shaders() {  # every phase 1 world shader variant through Microsoft's FXC; fails only on variants the kit breaks
  local FC=${FXC10:-/mnt/project-files/integration/tools/fxc10} D="$W/shaders" new p
  local P="reference/etlegacy/src/renderer_dx12 experiments/dlss/source/src/renderer_dx12 analysis_scripts/dlss/patch-manifest.json"
  (cd "$W/src" && git add -A >/dev/null && git diff --cached --quiet HEAD -- $P) && { echo "the kit does not change renderer_dx12"; return 0; }
  [ -f "$FC/fc.exe" ] && [ -f "$FC/d3dcompiler_47.dll" ] || { echo "no FXC in $FC (fc.exe + d3dcompiler_47.dll, see shadercheck.py); SKIP=shaders gates without it"; return 1; }
  command -v wine >/dev/null || { echo "wine missing (apt-get install wine64)"; return 1; }
  rm -rf "$D" && mkdir -p "$D/base-src" "$D/fxc" && cp "$FC/fc.exe" "$FC/d3dcompiler_47.dll" "$D/fxc/" || return 1
  for p in $P; do  # the base's renderer sources from the gate's base commit
    git -C "$W/src" cat-file -e "HEAD:$p" 2>/dev/null || continue
    git -C "$W/src" archive HEAD "$p" | tar x -C "$D/base-src" || return 1
  done
  shader_tree "$D/base-src" "$D/base" && shader_tree "$W/src" "$D/kit" || return 1
  python3 -I "$HERE/shadercheck.py" "$D/base" "$D/fxc" "$D/base-out" > "$D/base.txt" 2>&1
  python3 -I "$HERE/shadercheck.py" "$D/kit" "$D/fxc" "$D/kit-out" > "$D/kit.txt" 2>&1 && { cat "$D/kit.txt"; return 0; }
  cat "$D/kit.txt"; grep -q ' variants compile ' "$D/kit.txt" || { echo "shadercheck did not finish"; return 1; }
  new=$(comm -13 <(awk '$1=="FAIL"{print $2"/"$3}' "$D/base.txt" | sort) <(awk '$1=="FAIL"{print $2"/"$3}' "$D/kit.txt" | sort))
  [ -n "$new" ] && { echo "the kit breaks:" $new; return 1; }
  echo "every failing variant fails on the base too ($(grep ' variants compile ' "$D/base.txt"))"
}
toolchain() {
  [ -x "$TOOLCHAIN/llvm-mingw/bin/x86_64-w64-mingw32-clang" ] || "$HERE/setup-toolchain.sh" "$TOOLCHAIN" || return 1
  command -v wine >/dev/null || echo "wine missing: probes will not run (apt-get install wine64)"
}
windows() {
  LLVM_MINGW=${LLVM_MINGW:-$TOOLCHAIN/llvm-mingw} SL_SDK=${SL_SDK:-$TOOLCHAIN/streamline} "$HERE/build-windows.sh" "$W/src" "$W/win"
}

step compose compose && {
  if [ "${SCAN_CHANGED:-0}" = 1 ]; then
    step scan scan_changed
  else
    step scan python3 "$HERE/scan_metadata.py" "$W/src"
  fi
  step shaders shaders
  step toolchain toolchain && step windows windows && step scan-built python3 "$HERE/scan_metadata.py" "$W/win/game"
  step linux "$REPO/tools/linux-server/build-linux-server.sh" "$W/src" "$W/linux" && \
    step bots env LOGS="$W/soak-logs" DATA="${DATA:-$W/soak-data}" "$HERE/bots-soak.sh" "$W/linux" "$DATA_TAG" "$MAPS" "$MIN"
}
[ -f "$W/soak-logs/summary.md" ] && { echo; echo "## Bots soak"; echo; cat "$W/soak-logs/summary.md"; } >> "$S"
[ -f "$W/win/summary.md" ] && { echo; echo "## Windows build"; echo; cat "$W/win/summary.md"; } >> "$S"
{ echo; [ -n "$SKIP" ] && echo "Skipped: $SKIP (NOT a full kit gate)."
  [ $fail = 0 ] && echo "**KIT GATE PASSED** $(date -u +%FT%TZ)" || echo "**KIT GATE FAILED** $(date -u +%FT%TZ)"; } >> "$S"
cat "$S"; exit $fail
