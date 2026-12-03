"""Watchdog for the clan and logo services (accounts 1.8.0).

Every minute the accounts service runs the checks below. Each check is ok, info, warn or crit. A change of state
becomes an event; the Discord bot and the staff portal read the events and the current state on loopback
(/internal/health, /internal/health/events). Nothing here is public.

Signals, all readable from inside the accounts sandbox (no systemctl, no D-Bus):
  worker      the logo worker's heartbeat (spool/outbox/.heartbeat, rewritten every 15 s): its age, and how often the
              worker started in the last 10 minutes (a crash loop)
  units       marker files tcp-alert@.service writes when systemd gives up on a unit (OnFailure=, /var/lib/tcp-alerts)
  logo_queue  jobs waiting in the inbox the worker has not picked up, submissions that timed out
  collect     failures moving the worker's answers into the store (tcp_logos.collect)
  requests    the share of clan and logo requests that ended in a 500
  media       the newest approved logo on the media host answers 200
  disk        the logo spool, the logo store and the account data each under 85 % full
  review      a logo waiting for staff for over 24 hours (info: a reminder, not a failure)
"""
from __future__ import annotations

import collections
import json
import logging
import os
import shutil
import threading
import time
import urllib.error
import urllib.request

log = logging.getLogger("tcp-accounts")

DDL = """
CREATE TABLE IF NOT EXISTS health_state(name TEXT PRIMARY KEY, state TEXT NOT NULL, since INTEGER NOT NULL,
  checked INTEGER NOT NULL, detail TEXT NOT NULL DEFAULT '', alerted INTEGER NOT NULL DEFAULT 0, alerted_state TEXT);
CREATE TABLE IF NOT EXISTS health_events(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, state TEXT NOT NULL,
  prev TEXT NOT NULL, detail TEXT NOT NULL, at INTEGER NOT NULL, kind TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS health_events_at ON health_events(at);
"""

LEVEL = {"ok": 0, "info": 1, "warn": 2, "crit": 3}
TITLES = {
    "worker": "Logo worker", "units": "Services", "logo_queue": "Logo queue", "collect": "Logo hand-over",
    "requests": "Clan requests", "media": "Logo images", "disk": "Disk space", "review": "Logo reviews",
}
ORDER = list(TITLES)
COOLDOWN = 1800          # a check alerts at most once per 30 minutes, unless it gets worse or recovers
REMIND = 6 * 3600        # still failing: one reminder every 6 hours
KEEP = 7 * 86400         # events are kept a week (the portal's Health tab history)
HEARTBEAT_STALE = 90     # the worker rewrites its heartbeat every 15 s
CRASH_LOOP = 3           # this many worker starts within 10 minutes
INBOX_STUCK = 120        # a job nobody picked up for 2 minutes
DISK_WARN = 0.85
DISK_CRIT = 0.95


class Health:
    def __init__(self, acc, cfg: dict | None = None, clock=time.time):
        self.acc = acc
        self.cfg = cfg or {}
        self.now = lambda: int(clock())
        self.store = acc.store
        with self.store.lock:
            self.store.db.executescript(DDL)
        self.lock = threading.Lock()
        self.requests = collections.deque()          # (time, failed) of clan and logo requests
        self.starts = collections.deque()            # start times of the worker after a restart we saw happen
        self.last_started = None
        self.collect_seen = 0                        # tcp_logos.Logos.collect_errors when last looked at
        self.collect_recent = collections.deque()    # (time, new failures)
        self.run_lock = threading.Lock()             # the minute loop and a staff acknowledge never run at once
        self.media_ok = (0, True, "")                # (checked, ok, detail): the media host is asked every 5 minutes

    def enabled(self) -> bool:
        return bool(self.cfg.get("enabled", True))

    # ------------------------------------------------------------ inputs from the request handler
    def request(self, path: str, status: int) -> None:
        if "/clan" not in path and "/logo" not in path:
            return
        t = self.now()
        with self.lock:
            self.requests.append((t, status >= 500))
            while self.requests and self.requests[0][0] < t - 600:
                self.requests.popleft()

    # ------------------------------------------------------------ the checks
    def _logos(self):
        cl = getattr(self.acc, "clans", None)
        lg = getattr(cl, "logos", None) if cl else None
        return lg if lg is not None and lg.enabled() else None

    def check_worker(self, lg):
        path = lg.path("outbox", ".heartbeat")
        try:
            with open(path, encoding="utf-8") as f:
                hb = json.loads(f.read() or "{}")
            at, started = int(hb.get("at") or 0), int(hb.get("started") or 0)
        except (OSError, ValueError):
            return "crit", "The logo worker has not reported in. It may be stopped."
        t = self.now()
        if started and started != self.last_started:
            if self.last_started is not None:        # the first one seen is just the worker that was running
                self.starts.append(started)
            self.last_started = started
        while self.starts and self.starts[0] < t - 600:
            self.starts.popleft()
        if t - at > HEARTBEAT_STALE:
            return "crit", "The logo worker last reported %s ago." % ago(t - at)
        restarts = len(self.starts)
        if restarts >= CRASH_LOOP:
            return "crit", "The logo worker restarted %d times in 10 minutes." % restarts
        if restarts:                                  # a deploy or one crash: worth a line, not an alert
            return "ok", "Running; restarted %s in the last 10 minutes." % ("once" if restarts == 1 else "twice")
        return "ok", "Running, last report %s ago." % ago(t - at)

    def check_units(self, _lg):
        folder = self.cfg.get("alerts_dir", "/var/lib/tcp-alerts")
        bad = []
        try:
            for name in sorted(os.listdir(folder)):
                if name.endswith(".failed"):
                    try:
                        with open(os.path.join(folder, name), encoding="utf-8") as f:
                            when = int(f.read().strip() or 0)
                    except (OSError, ValueError):
                        when = 0
                    if when > max(self.now() - 86400, self.units_ack()):
                        bad.append(name[:-len(".failed")].replace(".service", ""))
        except OSError:
            return "ok", "No failures recorded."
        if bad:
            return "crit", "systemd gave up on %s in the last 24 hours." % ", ".join(bad)
        return "ok", "No failures recorded."

    def units_ack(self) -> int:
        r = self.store.one("SELECT v FROM meta WHERE k='health_units_ack'")
        return int(r["v"]) if r else 0

    def ack_units(self, by: str = "") -> dict:
        """Staff looked at a systemd failure and fixed it: markers up to now no longer count."""
        self.store.x("INSERT OR REPLACE INTO meta VALUES('health_units_ack', ?)", (str(self.now()),))
        log.info("health: unit failures acknowledged by %s", by or "staff")
        self.run()
        return self.snapshot()

    def check_logo_queue(self, lg):
        lg.collect()                                 # finished work moves on (and stuck work times out) even when nobody looks
        t, oldest = self.now(), None
        try:
            for name in os.listdir(lg.path("inbox")):
                if name.endswith(".job"):
                    m = os.stat(lg.path("inbox", name)).st_mtime
                    oldest = m if oldest is None else min(oldest, m)
        except OSError as e:
            return "crit", "The logo inbox cannot be read: %s" % e.strerror
        timed = self.store.one("SELECT COUNT(*) n FROM cl_logos WHERE state='failed' AND decided>? AND note LIKE 'The image took too long%'",
                               (t - 1800,))["n"]
        if oldest is not None and t - oldest > INBOX_STUCK:
            return "crit", "A logo has waited %s for the worker." % ago(t - int(oldest))
        if timed:
            return "crit", "%d logo%s timed out in the last 30 minutes." % (timed, "" if timed == 1 else "s")
        return "ok", "Nothing waiting."

    def check_collect(self, lg):
        n, t = getattr(lg, "collect_errors", 0), self.now()
        if n > self.collect_seen:
            self.collect_recent.append((t, n - self.collect_seen))
            self.collect_seen = n
        while self.collect_recent and self.collect_recent[0][0] < t - 600:
            self.collect_recent.popleft()
        new = sum(k for _, k in self.collect_recent)
        if new:                                       # stays a warning for 10 minutes, so one failure is one alert
            return "warn", "%d failure%s handing finished logos to the review queue in the last 10 minutes (see the service log)." % (
                new, "" if new == 1 else "s")
        return "ok", "Finished logos reach the review queue."

    def check_requests(self, _lg):
        with self.lock:
            total = len(self.requests)
            failed = sum(1 for _, f in self.requests if f)
        if total >= 20 and failed / total > 0.05:
            return "crit", "%d of the last %d clan requests failed." % (failed, total)
        if failed:
            return "warn", "%d clan request%s failed in the last 10 minutes." % (failed, "" if failed == 1 else "s")
        return "ok", "%d clan requests in the last 10 minutes, none failed." % total

    def check_media(self, lg):
        if not self.cfg.get("media_check", True):
            return "ok", "Not checked."
        t = self.now()
        if t - self.media_ok[0] < 300:
            return ("ok" if self.media_ok[1] else "warn"), self.media_ok[2]
        row = self.store.one("SELECT sha FROM cl_logos WHERE state='approved' AND sha IS NOT NULL ORDER BY decided DESC LIMIT 1")
        if not row:
            self.media_ok = (t, True, "No approved logos yet.")
        else:
            url = "%s/%s-128.png" % (self.cfg.get("media_url", "https://media.truecombat.eu/clan").rstrip("/"), row["sha"])
            try:
                req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "tcp-accounts-health"})
                with urllib.request.urlopen(req, timeout=3) as r:
                    ok = r.status == 200
                self.media_ok = (t, ok, "Logo images load." if ok else "The media host answered %d." % r.status)
            except urllib.error.HTTPError as e:
                self.media_ok = (t, False, "The media host answered %d." % e.code)
            except (urllib.error.URLError, OSError) as e:
                self.media_ok = (t, False, "The media host did not answer: %s" % getattr(e, "reason", e))
        return ("ok" if self.media_ok[1] else "warn"), self.media_ok[2]

    def check_disk(self, lg):
        worst, detail = 0.0, ""
        places = {"account data": self.acc.cfg.get("data_dir", "/var/lib/tcp-accounts")}
        if lg:
            places.update({"logo spool": lg.path("inbox"), "logo store": lg.path("store")})
        for label, path in places.items():
            try:
                u = shutil.disk_usage(path)
            except OSError:
                continue
            share = u.used / u.total if u.total else 0
            if share > worst:
                worst, detail = share, "%s is %d %% full." % (label[0].upper() + label[1:], round(share * 100))
        if worst >= DISK_CRIT:
            return "crit", detail
        if worst >= DISK_WARN:
            return "warn", detail
        return "ok", detail or "Plenty of room."

    def check_review(self, lg):
        r = self.store.one("SELECT COUNT(*) n, MIN(created) oldest FROM cl_logos WHERE state='pending' AND created<?",
                           (self.now() - 86400,))
        if r["n"]:
            return "info", "%d logo%s waiting for review for over a day (oldest %s)." % (
                r["n"], "" if r["n"] == 1 else "s", ago(self.now() - r["oldest"]))
        return "ok", "No logo waits longer than a day."

    # ------------------------------------------------------------ one pass
    def run(self) -> dict:
        """Runs every check once and records what changed. Returns {name: (state, detail)}."""
        if not self.enabled():
            return {}
        with self.run_lock:
            return self._run()

    def _run(self) -> dict:
        lg = self._logos()
        out = {}
        for name in ORDER:
            if name in ("worker", "logo_queue", "collect", "media", "review") and not lg:
                continue                                   # logos are off: nothing to watch there
            try:
                state, detail = getattr(self, "check_" + name)(lg)
            except Exception as e:  # noqa: BLE001  a broken check is itself worth an alert, never a dead watchdog
                log.exception("health check %s failed", name)
                state, detail = "warn", "The check itself failed: %s" % type(e).__name__
            out[name] = (state, detail)
            self._record(name, state, detail)
        self.store.x("DELETE FROM health_events WHERE at<?", (self.now() - KEEP,))
        return out

    def _record(self, name: str, state: str, detail: str) -> None:
        t = self.now()
        with self.store.tx() as db:
            row = db.one("SELECT * FROM health_state WHERE name=?", (name,))
            if not row:
                db.x("INSERT INTO health_state(name, state, since, checked, detail) VALUES(?,?,?,?,?)", (name, state, t, t, detail))
                if state != "ok":
                    self._event(db, name, state, "ok", detail, "alert")
                return
            kind = None
            if state != row["state"]:
                db.x("UPDATE health_state SET state=?, since=?, checked=?, detail=? WHERE name=?", (state, t, t, detail, name))
                if state == "ok":
                    if row["alerted_state"]:
                        kind = "recovered"
                elif row["alerted_state"] and LEVEL[state] > LEVEL[row["alerted_state"]]:
                    kind = "alert"                         # worse than what staff were told: say so at once
                elif not row["alerted_state"] and t - row["alerted"] >= COOLDOWN:
                    kind = "alert"                         # a new problem; a flapping check stays quiet for 30 minutes
            else:
                db.x("UPDATE health_state SET checked=?, detail=? WHERE name=?", (t, detail, name))
                if state in ("warn", "crit") and row["alerted_state"] and t - row["alerted"] >= REMIND:
                    kind = "reminder"
                elif state != "ok" and not row["alerted_state"] and t - row["alerted"] >= COOLDOWN:
                    kind = "alert"                         # held back while it flapped, still not ok: tell staff now
            if kind:
                self._event(db, name, state, row["state"], detail, kind)

    def _event(self, db, name, state, prev, detail, kind) -> None:
        t = self.now()
        db.x("INSERT INTO health_events(name, state, prev, detail, at, kind) VALUES(?,?,?,?,?,?)", (name, state, prev, detail, t, kind))
        if kind == "recovered":
            db.x("UPDATE health_state SET alerted_state=NULL WHERE name=?", (name,))
        else:
            db.x("UPDATE health_state SET alerted=?, alerted_state=? WHERE name=?", (t, state, name))

    # ------------------------------------------------------------ readers (loopback)
    def snapshot(self) -> dict:
        rows = {r["name"]: r for r in self.store.all("SELECT * FROM health_state")}
        checks = [{"name": n, "title": TITLES[n], "state": rows[n]["state"], "since": rows[n]["since"],
                   "checked": rows[n]["checked"], "detail": rows[n]["detail"]} for n in ORDER if n in rows]
        worst = max((LEVEL[c["state"]] for c in checks), default=0)
        events = self.store.all("SELECT * FROM health_events WHERE at>? ORDER BY id DESC LIMIT 200", (self.now() - KEEP,))
        return {"state": [k for k, v in LEVEL.items() if v == worst][0], "checks": checks,
                "events": [self._ev(e) for e in events], "at": self.now()}

    def events(self, after: int = 0, limit: int = 50) -> dict:
        rows = self.store.all("SELECT * FROM health_events WHERE id>? ORDER BY id LIMIT ?", (int(after), max(1, min(200, limit))))
        last = self.store.one("SELECT MAX(id) m FROM health_events")["m"] or 0
        return {"events": [self._ev(e) for e in rows], "last": last}

    @staticmethod
    def _ev(e: dict) -> dict:
        return {"id": e["id"], "name": e["name"], "title": TITLES.get(e["name"], e["name"]), "state": e["state"],
                "prev": e["prev"], "detail": e["detail"], "at": e["at"], "kind": e["kind"]}

    def loop(self, stop: threading.Event, every: int = 60) -> None:
        stop.wait(20)                                       # let the service settle after a restart
        while not stop.is_set():
            try:
                self.run()
            except Exception:  # noqa: BLE001
                log.exception("health pass failed")
            stop.wait(every)


def ago(sec: int) -> str:
    sec = max(0, int(sec))
    if sec < 90:
        return "%d s" % sec
    if sec < 5400:
        return "%d min" % round(sec / 60)
    if sec < 172800:
        return "%d h" % round(sec / 3600)
    return "%d days" % round(sec / 86400)
