"""Accounts 1.8.0: the clan and logo watchdog (tcp_health.py).

    python3 test_health.py
"""
import http.client
import json
import os
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tcp_accounts as A  # noqa: E402
import tcp_health as H  # noqa: E402
import tcp_logo_worker as W  # noqa: E402
from test_clans import Clock, Player  # noqa: E402

FAILED = []
N = [0]


def check(name, ok):
    N[0] += 1
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        FAILED.append(name)


def main():
    tmp = tempfile.mkdtemp(prefix="tcp-health-")
    spool, alerts = os.path.join(tmp, "spool"), os.path.join(tmp, "alerts")
    os.makedirs(alerts)
    cfg = {"data_dir": tmp, "clans": {"enabled": True}, "internal_token": "tok-internal", "comments_token": "tok-portal",
           "logos": {"enabled": True, "spool": spool, "store": os.path.join(tmp, "store"), "media": os.path.join(tmp, "media"),
                     "lib_dir": os.path.dirname(os.path.abspath(__file__))},
           "health": {"alerts_dir": alerts, "media_check": False}}
    acc = A.Accounts(cfg)
    clock = Clock()
    acc.clans.now = acc.clans.logos.now = clock
    h = H.Health(acc, cfg["health"], clock=clock)
    acc.health = h
    lg = acc.clans.logos
    lg.enabled() and lg._dirs()
    outbox = lg.path("outbox")

    def run():
        return {k: v[0] for k, v in h.run().items()}

    def kinds(after):
        return [(e["name"], e["kind"], e["state"]) for e in h.events(after)["events"]]

    # ---- worker heartbeat
    r = run()
    check("no heartbeat: the worker is critical", r["worker"] == "crit")
    check("everything else starts ok", all(v == "ok" for k, v in r.items() if k != "worker"))
    ev = kinds(0)
    check("a first problem is one alert event", ev == [("worker", "alert", "crit")])
    last = h.events(0)["last"]
    W.heartbeat(outbox, clock.t - 5, 0)
    os.utime(os.path.join(outbox, ".heartbeat"))
    # heartbeat() stamps the real time; the test clock is the real time too
    r = run()
    check("a fresh heartbeat: ok", r["worker"] == "ok")
    check("and a recovered event", kinds(last) == [("worker", "recovered", "ok")])
    last = h.events(0)["last"]
    check("the accounts service ignores the heartbeat file", lg.collect() == 0 and os.path.exists(os.path.join(outbox, ".heartbeat")))
    clock.t += 100
    r = run()
    check("a heartbeat over 90 s old is critical", r["worker"] == "crit")
    check("within 30 minutes of the last alert a new failure stays quiet", kinds(last) == [])
    clock.t += H.COOLDOWN
    run()
    check("after 30 minutes it alerts again", kinds(last) == [("worker", "alert", "crit")])
    last = h.events(0)["last"]

    def beat(started):
        with open(os.path.join(outbox, ".heartbeat"), "w") as f:
            f.write(json.dumps({"at": clock.t, "started": started, "pid": 1, "jobs": 0}))

    beat(clock.t)
    check("ok again", run()["worker"] == "ok")
    last = h.events(0)["last"]
    for i in range(3):
        clock.t += 60
        beat(clock.t)
        r = run()
    check("three restarts in 10 minutes: a crash loop", r["worker"] == "crit" and "times in 10 minutes" in h.snapshot()["checks"][0]["detail"])
    clock.t += 700
    beat(clock.t - 690)
    beat(clock.t)
    # the old starts fall out of the 10-minute window
    with open(os.path.join(outbox, ".heartbeat"), "w") as f:
        f.write(json.dumps({"at": clock.t, "started": clock.t - 2000, "pid": 1, "jobs": 3}))
    r = run()
    check("old restarts age out", r["worker"] in ("ok", "warn"))
    clock.t += 60
    beat_doc = {"at": clock.t, "started": clock.t - 2000, "pid": 1, "jobs": 3}
    open(os.path.join(outbox, ".heartbeat"), "w").write(json.dumps(beat_doc))
    check("steady worker: ok", run()["worker"] == "ok")

    # ---- inbox and time-outs
    job = lg.path("inbox", "a" * 32 + ".job")
    open(job, "w").write("{}")
    os.utime(job, (clock.t - 200, clock.t - 200))
    open(os.path.join(outbox, ".heartbeat"), "w").write(json.dumps(dict(beat_doc, at=clock.t)))
    check("a job nobody picked up for 2 minutes is critical", run()["logo_queue"] == "crit")
    os.unlink(job)
    check("an empty inbox is ok", run()["logo_queue"] == "ok")

    # ---- collect failures
    lg.collect_errors = getattr(lg, "collect_errors", 0) + 2
    check("collect failures warn", run()["collect"] == "warn" and "2 failures" in h.snapshot()["checks"][3]["detail"])
    check("one failure stays one warning for 10 minutes", run()["collect"] == "warn")
    clock.t += 601
    open(os.path.join(outbox, ".heartbeat"), "w").write(json.dumps(dict(beat_doc, at=clock.t)))
    check("and clears after 10 minutes with none new", run()["collect"] == "ok")

    # ---- requests
    for i in range(30):
        h.request("/api/account/clan/act", 500 if i == 0 else 200)
    h.request("/api/account/me", 500)
    check("one failed clan request in 10 minutes warns; other routes do not count", run()["requests"] == "warn")
    for i in range(3):
        h.request("/api/account/clan/logo", 500)
    check("over 5 % failed across 20+ requests is critical", run()["requests"] == "crit")
    clock.t += 700
    h.request("/api/account/clans.json", 200)
    check("old requests age out", run()["requests"] == "ok")

    # ---- systemd markers and acknowledge
    open(os.path.join(alerts, "tcp-logo-worker.service.failed"), "w").write(str(clock.t))
    open(os.path.join(alerts, "old.service.failed"), "w").write(str(clock.t - 2 * 86400))
    r = run()
    snap = h.snapshot()
    units = [c for c in snap["checks"] if c["name"] == "units"][0]
    check("a fresh OnFailure marker is critical, an old one is not named", r["units"] == "crit" and "tcp-logo-worker" in units["detail"]
          and "old" not in units["detail"] and ".service" not in units["detail"])
    clock.t += 1
    h.ack_units("Gianni")
    check("staff acknowledge clears it", run()["units"] == "ok")

    # ---- review reminder (info)
    leader = Player(acc, "Lead")
    leader.do("create", name="Iron Wolves", tag="IRW")
    clan = acc.store.one("SELECT id FROM cl_clans WHERE tag='IRW'")["id"]
    open(os.path.join(outbox, ".heartbeat"), "w").write(json.dumps(dict(beat_doc, at=clock.t)))
    acc.store.x("INSERT INTO cl_logos(id, clan, kind, state, by_whom, created) VALUES(?,?,?,?,?,?)",
                ("b" * 32, clan, "upload", "pending", leader.id, clock.t - 90000))
    check("a logo waiting over a day is info, not a failure", run()["review"] == "info" and h.snapshot()["state"] == "info")
    acc.store.x("UPDATE cl_logos SET state='approved', sha=? WHERE id=?", ("c" * 64, "b" * 32))
    check("decided: ok", run()["review"] == "ok")

    # ---- reminders
    open(os.path.join(outbox, ".heartbeat"), "w").write(json.dumps(dict(beat_doc, at=clock.t - 1000)))
    clock.t += H.COOLDOWN
    run()
    last = h.events(0)["last"]
    clock.t += 3600
    open(os.path.join(outbox, ".heartbeat"), "w").write(json.dumps(dict(beat_doc, at=clock.t - 1000)))
    run()
    check("still failing after an hour: no reminder yet", kinds(last) == [])
    clock.t += H.REMIND
    run()
    check("after 6 hours: one reminder", kinds(last) == [("worker", "reminder", "crit")])

    # ---- a broken check is a warning, never a dead watchdog
    orig = h.check_disk
    h.check_disk = lambda lg: 1 / 0
    check("a check that raises becomes a warning", run()["disk"] == "warn")
    h.check_disk = orig

    # ---- disk
    import shutil as SH
    real = SH.disk_usage
    SH.disk_usage = lambda p: real.__class__ and type("U", (), {"total": 100, "used": 96, "free": 4})()
    check("over 95 % full is critical", run()["disk"] == "crit")
    SH.disk_usage = lambda p: type("U", (), {"total": 100, "used": 86, "free": 14})()
    check("over 85 % full warns", run()["disk"] == "warn")
    SH.disk_usage = real
    check("normal disk is ok", run()["disk"] == "ok")

    # ---- events api and retention
    e = h.events(0, limit=2)
    check("events page by cursor", len(e["events"]) == 2 and e["last"] >= e["events"][-1]["id"])
    clock.t += H.KEEP + 10
    run()
    check("events older than a week are deleted", all(x["at"] > clock.t - H.KEEP for x in h.events(0, 200)["events"]))

    # ---- logos off: their checks are skipped
    lg.cfg = lambda k, d=None: False if k == "enabled" else d
    off = h.run()
    check("with logos off only the general checks run", set(off) == {"units", "requests", "disk"})
    del lg.cfg

    # ---- HTTP: loopback, token only
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), A.make_handler(acc))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    port = httpd.server_address[1]

    def get(path, token=None, method="GET", body=None):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        hd = {"X-Accounts-Token": token} if token else {}
        if body is not None:
            hd["Content-Type"] = "application/json"
        c.request(method, path, body=json.dumps(body) if body is not None else None, headers=hd)
        r = c.getresponse()
        return r.status, json.loads(r.read() or b"{}")

    check("no token: not found", get("/internal/health")[0] == 404)
    st, d = get("/internal/health", "tok-internal")
    check("the bot's token reads the state", st == 200 and {c["name"] for c in d["checks"]} >= {"units", "disk"})
    st, d = get("/internal/health/events?after=0&limit=5", "tok-portal")
    check("the portal's token reads the events", st == 200 and "last" in d)
    st, d = get("/internal/health/ack", "tok-portal", "POST", {"by": "Gianni"})
    check("the portal can acknowledge", st == 200 and "checks" in d)
    check("the public health route still shows only the version", get("/api/account/health")[1].keys() == {"ok", "version"})
    st, _ = get("/api/account/clan/me")
    check("a clan request is counted by the watchdog", st in (401, 403, 404) and len(h.requests) >= 1)
    httpd.shutdown()

    print("%d checks, %d failed" % (N[0], len(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
