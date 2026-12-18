#!/bin/sh
# Installs the dev diary counter (read counts and salutes) on the web server.
# Run on the server, from the folder that holds this script and hc_diary.py one level up:
#   sudo sh install.sh            install or update the service, start it, health check
#   sudo sh install.sh --caddy    the same, then route hardcovergame.com/api/diary/* to it
#   sudo sh install.sh --undo     take the route out again and stop the service (counts are kept)
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
SRC="$HERE/.."
CADDYFILE=/etc/caddy/Caddyfile
BACKUP=/etc/caddy/Caddyfile.before-diary
PORT=8099
[ "$(id -u)" -eq 0 ] || { echo "run with sudo"; exit 1; }

reload_caddy() {
	if ! caddy validate --config "$CADDYFILE" --adapter caddyfile >/dev/null 2>&1; then
		echo "Caddyfile does not validate, restoring $BACKUP"
		cp "$BACKUP" "$CADDYFILE"
		exit 1
	fi
	systemctl reload caddy
}

if [ "${1:-}" = "--undo" ]; then
	if grep -q '/api/diary/' "$CADDYFILE"; then
		[ -f "$BACKUP" ] || cp "$CADDYFILE" "$BACKUP"
		python3 - "$CADDYFILE" <<'PY'
import re, sys
path = sys.argv[1]
text = open(path).read()
new = re.sub(r'(?m)^[ \t]*# Dev diary read counts[^\n]*\n(?:[ \t]*#[^\n]*\n)*[ \t]*handle /api/diary/\* \{\n(?:[^\n]*\n)*?\t\}\n', '', text, count=1)
if new == text:
    sys.exit("the /api/diary route is not in the form install.sh wrote; take it out by hand")
open(path, "w").write(new)
PY
		reload_caddy
		echo "route removed"
	fi
	systemctl disable --now hc-diary.service 2>/dev/null || true
	echo "service stopped; counts stay in /var/lib/private/hc-diary"
	exit 0
fi

if ! systemctl is-active --quiet hc-diary.service && ss -ltnH "sport = :$PORT" | grep -q .; then
	echo "port $PORT is already taken by something else; nothing changed"
	exit 1
fi
install -d -m 0755 /opt/hc/diary
install -m 0644 "$SRC/hc_diary.py" /opt/hc/diary/hc_diary.py
install -m 0644 "$HERE/hc-diary.service" /etc/systemd/system/hc-diary.service
systemctl daemon-reload
systemctl enable hc-diary.service >/dev/null 2>&1
systemctl restart hc-diary.service
sleep 1
HEALTH=$(curl -fsS "http://127.0.0.1:$PORT/api/diary/health") || { echo "the service did not answer:"; journalctl -u hc-diary.service -n 20 --no-pager; exit 1; }
echo "service is up: $HEALTH"
case "$HEALTH" in *'"entries":0'*) echo "it found no entries in /var/www/truecombat/updates.html (can it read the site folder?)"; exit 1;; esac

[ "${1:-}" = "--caddy" ] || { echo "service installed; run again with --caddy to add the route"; exit 0; }
if grep -q '/api/diary/' "$CADDYFILE"; then
	echo "Caddyfile already routes /api/diary"
else
	cp "$CADDYFILE" "$BACKUP"
	python3 - "$CADDYFILE" "$HERE/Caddyfile.snippet" <<'PY'
import re, sys
path, snippet = sys.argv[1], open(sys.argv[2]).read()
text = open(path).read()
m = re.search(r'(?m)^(?:https://)?hardcovergame\.com(?::443)?\s*\{[ \t]*\n', text)
if not m:
    sys.exit("no 'hardcovergame.com {' site block found in %s; nothing changed" % path)
open(path, "w").write(text[:m.end()] + snippet + text[m.end():])
PY
	reload_caddy
	echo "route added (backup: $BACKUP)"
fi
sleep 1
curl -fsS --resolve hardcovergame.com:443:127.0.0.1 https://hardcovergame.com/api/diary/counts.json || { echo "no answer through Caddy"; exit 1; }
echo "  live through Caddy"
