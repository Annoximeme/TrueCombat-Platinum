#!/bin/sh
# Accounts 1.8.0: runs the clan logo pipeline under the real systemd sandbox, as on the VPS, before anything ships.
# Unit tests fake the sandbox (EPERM on setgid chmod, EXDEV across mounts); this proves it against systemd itself:
# the logo worker runs from deploy/tcp-logo-worker.service unchanged, and the accounts side runs with every
# [Service] setting of deploy/tcp-accounts.service plus the logos drop-in install.sh writes.
#
#   sudo sh tools/accounts/smoke/smoke_sandbox.sh        (a throwaway machine: CI, a VM. It adds users and units.)
set -eu
SRC=$(cd "$(dirname "$0")/.." && pwd)
APP=/opt/tcp/accounts
SPOOL=/var/lib/tcp-logos
MEDIA=/var/lib/tcp-media
DATA=/var/lib/tcp-accounts
ETC=/etc/tcp-accounts
[ "$(id -u)" = 0 ] || { echo "run as root"; exit 1; }

# users and folders exactly as install.sh install + logos make them
getent group tcpgame >/dev/null || groupadd --system tcpgame
getent group tcpaccounts >/dev/null || groupadd --system tcpaccounts
id tcpaccounts >/dev/null 2>&1 || useradd --system --gid tcpaccounts --home-dir $DATA --shell /usr/sbin/nologin tcpaccounts
getent group tcplogo >/dev/null || groupadd --system tcplogo
id tcplogo >/dev/null 2>&1 || useradd --system --gid tcplogo --home-dir $SPOOL --shell /usr/sbin/nologin tcplogo
usermod -a -G tcplogo tcpaccounts
install -d -m 0755 /opt/tcp "$APP"
cp "$SRC"/*.py "$SRC"/logo-lib-*.json "$APP"/
install -d -m 0755 "$APP/smoke" && cp "$SRC"/smoke/smoke_driver.py "$APP/smoke/"
install -d -m 0750 -o root -g tcpaccounts $ETC
install -d -m 0750 -o tcpaccounts -g tcpaccounts $DATA
install -d -m 0750 -o root -g tcplogo $SPOOL
install -d -m 2770 -o tcpaccounts -g tcplogo $SPOOL/inbox
install -d -m 2770 -o tcplogo -g tcplogo $SPOOL/outbox
install -d -m 0755 -o root -g root $MEDIA
install -d -m 0755 -o tcpaccounts -g tcpaccounts $MEDIA/clan
install -d -m 0770 -o tcpaccounts -g tcplogo $DATA/logos
cat > $ETC/smoke.json <<JSON
{"data_dir": "$DATA", "clans": {"enabled": true},
 "logos": {"enabled": true, "spool": "$SPOOL", "store": "$DATA/logos", "media": "$MEDIA/clan", "lib_dir": "$APP"},
 "health": {"alerts_dir": "/var/lib/tcp-alerts", "media_check": false}}
JSON
chmod 0640 $ETC/smoke.json && chgrp tcpaccounts $ETC/smoke.json

# the worker: its unit file as shipped
install -m 0644 "$SRC/deploy/tcp-logo-worker.service" /etc/systemd/system/tcp-logo-worker.service
systemctl daemon-reload
systemctl restart tcp-logo-worker.service
sleep 2
systemctl is-active -q tcp-logo-worker.service || { journalctl -u tcp-logo-worker --no-pager | tail -30; echo "FAIL the worker did not start"; exit 1; }

# the accounts side: every [Service] line of its unit (bar how it starts and its secrets) plus the logos drop-in
PROPS=$(python3 - "$SRC/deploy/tcp-accounts.service" <<'PY'
import shlex, sys
skip = ("ExecStart", "Type", "Restart", "RestartSec", "LoadCredential", "StateDirectory", "StateDirectoryMode")
props, inside = [], False
for line in open(sys.argv[1], encoding="utf-8"):
    line = line.strip()
    if line.startswith("["):
        inside = line == "[Service]"
        continue
    if inside and line and not line.startswith("#") and "=" in line and line.split("=", 1)[0] not in skip:
        props.append(line)
props += ["SupplementaryGroups=tcplogo", "ReadWritePaths=/var/lib/tcp-logos/inbox /var/lib/tcp-logos/outbox /var/lib/tcp-media/clan",
          "ReadWritePaths=/var/lib/tcp-accounts"]
print(" ".join("-p " + shlex.quote(p) for p in props))
PY
)
echo "accounts sandbox: $PROPS"
status=0
eval systemd-run --wait --pipe --collect --quiet --unit=tcp-accounts-smoke $PROPS \
  -p WorkingDirectory=$APP /usr/bin/python3 $APP/smoke/smoke_driver.py $ETC/smoke.json || status=$?

restarts=$(systemctl show -p NRestarts --value tcp-logo-worker.service)
echo "worker restarts: $restarts"
if journalctl -u tcp-logo-worker --no-pager | grep -q "Traceback"; then
  journalctl -u tcp-logo-worker --no-pager | tail -40; echo "FAIL the worker logged a traceback"; status=1
fi
[ "$restarts" = 0 ] || { journalctl -u tcp-logo-worker --no-pager | tail -40; echo "FAIL the worker restarted"; status=1; }
[ $status = 0 ] && echo "SMOKE OK" || echo "SMOKE FAILED"
exit $status
