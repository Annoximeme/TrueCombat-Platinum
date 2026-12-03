#!/usr/bin/env python3
"""Looking for a clan (accounts 1.8.0).  python3 test_clan_lfc.py"""
import http.client
import json
import pathlib
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tcp_accounts as A  # noqa: E402
import tcp_clan_lfc as F  # noqa: E402
from test_clans import Clock, Player, check, checks  # noqa: E402

DAY = 86400


def lfc(acc, p, **args):
    try:
        return acc.clans.lfc.act(p.id, args)
    except A.ApiError as e:
        return {"error": e.message, "status": e.status}


def bits(mask):
    return [i for i in range(168) if mask >> i & 1]


def main():
    tmp = tempfile.mkdtemp()
    acc = A.Accounts({"data_dir": tmp, "clans": {"enabled": True}, "internal_token": "tok-internal", "comments_token": "tok-portal"})
    clock = Clock()
    acc.clans.now = clock
    L = acc.clans.lfc

    # ---- time-zone conversion
    eve = F.utc_hours(["wd_evening"], 60)                 # Brussels winter: local 18-23 is 17-22 UTC
    check("weekday evenings at UTC+1 are 17:00-22:00 UTC", bits(eve)[:5] == [17, 18, 19, 20, 21] and len(bits(eve)) == 25)
    check("UTC-5 shifts the other way", bits(F.utc_hours(["wd_evening"], -300))[:5] == [23, 24, 25, 26, 27])
    late = bits(F.utc_hours(["wd_late"], 0))
    check("late nights run past midnight", late[:4] == [23, 24, 25, 26])
    wrap = bits(F.utc_hours(["we_evening"], 60))
    check("Sunday night wraps to Monday morning UTC", 0 in wrap and 1 in wrap and 2 not in wrap and 161 in wrap and 160 not in wrap)
    check("Friday late night ends on Saturday", 4 * 24 + 26 in late and 4 * 24 + 27 not in late)
    check("half-hour offsets round to the hour", F.utc_hours(["wd_evening"], 330) == F.utc_hours(["wd_evening"], 300 + 60))

    # ---- who may list
    lead, off, ana, ben, cas, newbie, priv = (Player(acc, "Lead"), Player(acc, "Offi"), Player(acc, "Ana"), Player(acc, "Ben"),
                                              Player(acc, "Cas"), Player(acc, "Newbie", matches=3), Player(acc, "Privy", visibility="hidden"))
    lead.do("create", name="Night Owls", tag="OWL", recruit="apply", region="EU", lang="nl")
    lead.do("invite", who="Offi")
    off.do("accept_invite", clan="OWL")
    clock.t += 8 * DAY
    lead.do("promote", member=off.pid)
    lead.do("promote", member=off.pid)
    good = dict(action="list", region="EU", langs=["nl", "en"], slots=["wd_evening", "we_afternoon"], tz=60, modes=["ranked", "objective"],
                note="Calm player, objective first.")
    check("fewer than 5 matches cannot list", "5 verified matches" in lfc(acc, newbie, **good).get("error", ""))
    check("a private profile cannot list", "public" in lfc(acc, priv, **good).get("error", ""))
    check("a clan member cannot list", "already in a clan" in lfc(acc, off, **good).get("error", ""))
    check("region required", lfc(acc, ana, **dict(good, region="XX"))["status"] == 400)
    check("1 to 3 languages", lfc(acc, ana, **dict(good, langs=[]))["status"] == 400 and
          lfc(acc, ana, **dict(good, langs=["en", "nl", "de", "fr"]))["status"] == 400)
    check("play times required", lfc(acc, ana, **dict(good, slots=["nope"]))["status"] == 400)
    check("time zone checked", lfc(acc, ana, **dict(good, tz=5000))["status"] == 400 and lfc(acc, ana, **dict(good, tz="x"))["status"] == 400)
    check("abusive note refused", lfc(acc, ana, **dict(good, note="you are a nigger"))["status"] == 400)
    v = lfc(acc, ana, **good)
    li = v["listing"]
    check("listing stored", li and li["active"] and li["region"] == "EU" and li["langs"] == ["nl", "en"] and li["tz"] == 60
          and li["slots"] == ["wd_evening", "we_afternoon"] and li["modes"] == ["ranked", "objective"])
    check("listing lasts 30 days", li["expires"] == clock.t + 30 * DAY)
    check("note cleaned and capped", len(lfc(acc, ben, **dict(good, note="x" * 400))["listing"]["note"]) == 140)
    check("unknown modes dropped", lfc(acc, cas, **dict(good, modes=["ranked", "hax"]))["listing"]["modes"] == ["ranked"])
    check("profile ribbon on", acc.profile("Ana").get("lookingForClan") is True)
    check("no ribbon without a listing", "lookingForClan" not in acc.profile("Lead"))

    # ---- score maths
    owl = acc.clans.clan_by_tag("OWL")
    row = acc.store.one("SELECT * FROM cl_lfc WHERE account=?", (ana.id,))
    check("unset clan prefs and unknown rating score half", L.score(row, owl, None, None, None) == 30 + 25 + 10 + 7 + 5)
    lfc(acc, lead, action="clan_prefs", slots=["wd_evening"], tz=60, modes=["objective", "casual"])
    prefs = acc.store.one("SELECT * FROM cl_lfc_clan WHERE clan=?", (owl["id"],))
    check("full time overlap with the clan's evening", L.score(row, owl, prefs, None, None) == 30 + 25 + 20 + 7 + 5)
    lfc(acc, lead, action="clan_prefs", slots=["wd_evening"], tz=-300, modes=["objective"])       # same local block, 6 h apart
    prefs = acc.store.one("SELECT * FROM cl_lfc_clan WHERE clan=?", (owl["id"],))
    s = L.score(row, owl, prefs, None, None)
    check("time zones lower the overlap", 30 + 25 + 0 + 7 + 5 <= s < 30 + 25 + 20 + 7 + 5)
    lfc(acc, lead, action="clan_prefs", slots=["wd_evening"], tz=60, modes=["objective"])
    prefs = acc.store.one("SELECT * FROM cl_lfc_clan WHERE clan=?", (owl["id"],))
    check("rating inside the range +-150 gets 15", L.score(row, owl, prefs, 1100, (1200, 1300)) == 30 + 25 + 20 + 15 + 5)
    check("rating 300 past the slack gets 0", L.score(row, owl, prefs, 1700, (1200, 1250)) == 30 + 25 + 20 + 0 + 5)
    other = dict(row, region="NA", langs="de")
    check("no region, no language", L.score(other, owl, prefs, 1200, (1200, 1200)) == 0 + 0 + 20 + 15 + 5)
    check("score stays in 0..100", 0 <= L.score(row, owl, prefs, 1250, (1200, 1300)) <= 100)
    check("officers only for clan prefs", lfc(acc, ana, action="clan_prefs", slots=[], tz=0)["status"] == 409)

    # ---- ratings arrive with the stats push
    acc.played({}, {A.account_pid(ana.id): {"matches": 20, "rating": 1210}, A.account_pid(lead.id): {"matches": 20, "rating": 1250},
                    A.account_pid(ben.id): {"matches": 20, "rating": None}})
    check("ratings stored for rated players only", L._rating(ana.id) == 1210 and L._rating(ben.id) is None)
    check("clan range from members' ratings", L._clan_range(owl["id"]) == (1250, 1250))

    # ---- boards
    iron = Player(acc, "Ironman")
    iron.do("create", name="Iron Wolves", tag="IRON", recruit="open", region="NA", lang="en")
    shut = Player(acc, "Shut")
    shut.do("create", name="Closed Door", tag="SHUT", recruit="invite", region="EU", lang="nl")
    v = L.view(acc.account(ana.id))
    tags = [c["tag"] for c in v["clans"]]
    check("player board: recruiting clans only, best first", tags == ["OWL", "IRON"])
    check("board cards carry a score", v["clans"][0]["score"] > v["clans"][1]["score"])
    acc.store.x("UPDATE cl_clans SET hidden='name' WHERE tag='IRON'")
    check("a clan whose name is under review is not suggested", [c["tag"] for c in L.view(acc.account(ana.id))["clans"]] == ["OWL"])
    acc.store.x("UPDATE cl_clans SET hidden='' WHERE tag='IRON'")
    lfc(acc, ana, action="skip", clan="OWL")
    check("don't suggest me to this clan: gone from the board", [c["tag"] for c in L.view(acc.account(ana.id))["clans"]] == ["IRON"])
    sug = L.view(acc.account(lead.id))["forClan"]
    names = [p["name"] for p in sug["players"]]
    check("skipped clan no longer sees the player", "Ana" not in names and "Ben" in names)
    lfc(acc, ana, action="unskip", clan="OWL")
    sug = L.view(acc.account(off.id))["forClan"]
    check("officers see suggestions too", sug["tag"] == "OWL" and "Ana" in [p["name"] for p in sug["players"]])
    p0 = [p for p in sug["players"] if p["name"] == "Ana"][0]
    check("suggestion shows rating, note, times", p0["rating"] == 1210 and p0["note"] == "Calm player, objective first." and p0["slots"])
    check("a plain member sees no suggestions", "forClan" not in L.view(acc.account(Player(acc, "Tmp").id)))
    v = L.view(acc.account(newbie.id))
    check("someone who cannot list gets the reason and no board", v["problem"] and v["clans"] == [])
    acc.store.x("UPDATE accounts SET visibility='hidden' WHERE id=?", (cas.id,))
    check("hidden profile drops out of suggestions", "Cas" not in [p["name"] for p in L.players_for(owl)])
    check("hidden profile: no ribbon", "lookingForClan" not in (acc.profile("Cas") or {}))
    acc.store.x("UPDATE accounts SET visibility='public' WHERE id=?", (cas.id,))
    lfc(acc, ana, action="skip", clan="NOPE")
    check("skip of an unknown clan refused", lfc(acc, ana, action="skip", clan="NOPE")["status"] == 404)
    joe = Player(acc, "Joe")
    lfc(acc, joe, **good)
    joe.do("block", clan="OWL")
    check("a player who blocked the clan is not suggested to it", "Joe" not in [p["name"] for p in L.players_for(owl)])

    # ---- invites: 20 a day to listed players
    lead.do("invite", who="Ana")
    check("invite flag in suggestions", [p for p in L.players_for(owl) if p["name"] == "Ana"][0]["invited"])
    check("invites left counts down", L.view(acc.account(lead.id))["forClan"]["invitesLeft"] == 19)
    acc.store.x("UPDATE cl_lfc_invites SET at=? WHERE clan=?", (clock.t, owl["id"]))
    with acc.store.tx() as db:
        for i in range(19):
            db.db.execute("INSERT INTO cl_lfc_invites VALUES(?,?,?)", (owl["id"], "x%d" % i, clock.t))
    acc.limited = lambda *a, **k: False                      # the hourly invite limit is tested elsewhere
    r = lead.do("invite", who="Ben")
    check("21st invite to a listed player in a day refused", r.get("status") == 429 and "listed players" in r["error"])
    check("inviting an unlisted player still works", "error" not in lead.do("invite", who="Newbie"))
    clock.t += DAY + 1
    check("a day later the clan may invite again", "error" not in lead.do("invite", who="Ben"))

    # ---- joining ends the listing
    ana.do("accept_invite", clan="OWL")
    check("joining a clan ends the listing", acc.store.one("SELECT 1 x FROM cl_lfc WHERE account=?", (ana.id,)) is None)
    check("ribbon gone after joining", "lookingForClan" not in acc.profile("Ana"))

    # ---- expiry and renew
    clock.t += 31 * DAY
    v = L.view(acc.account(ben.id))
    check("listing expires after 30 days", v["listing"] and not v["listing"]["active"])
    check("expired listing is not suggested", "Ben" not in [p["name"] for p in L.players_for(owl)])
    check("expired: no ribbon", "lookingForClan" not in acc.profile("Ben"))
    v = lfc(acc, ben, action="renew")
    check("renew with one click", v["listing"]["active"] and v["listing"]["expires"] == clock.t + 30 * DAY)
    check("renew needs a listing", lfc(acc, newbie, action="renew")["status"] == 409)
    clock.t += 61 * DAY
    acc.clans.tidy()
    check("tidy drops listings 30 days past expiry", acc.store.one("SELECT 1 x FROM cl_lfc WHERE account=?", (ben.id,)) is None)
    lfc(acc, ben, **good)
    check("end", lfc(acc, ben, action="end")["listing"] is None)
    check("bad action", lfc(acc, ben, action="hack")["status"] == 400)

    # ---- note reports
    lfc(acc, cas, **dict(good, note="Selling cheap accounts at example dot com"))
    reporters = [Player(acc, "Rep%d" % i) for i in range(3)]
    for i, rp in enumerate(reporters[:2]):
        L.report(rp.id, {"player": "Cas", "reason": "advertising"})
    check("two reports do not hide the note", not acc.store.one("SELECT hidden FROM cl_lfc WHERE account=?", (cas.id,))["hidden"])
    L.report(reporters[0].id, {"player": "Cas", "reason": "advertising"})
    check("one reporter counts once", not acc.store.one("SELECT hidden FROM cl_lfc WHERE account=?", (cas.id,))["hidden"])
    L.report(reporters[2].id, {"player": "Cas", "reason": "offensive"})
    check("three players hide the note", acc.store.one("SELECT hidden FROM cl_lfc WHERE account=?", (cas.id,))["hidden"] == 1)
    check("hidden note not shown to clans", [p for p in L.players_for(owl) if p["name"] == "Cas"][0]["note"] == "")
    q = L.staff_reports()["notes"]
    check("staff see the reported note", q and q[0]["name"] == "Cas" and q[0]["reports"] == 3 and q[0]["hidden"]
          and q[0]["reasons"] == ["advertising", "offensive"])
    lfc(acc, cas, **dict(good, note="Selling cheap accounts at example dot com"))
    check("relisting the same note keeps it hidden", acc.store.one("SELECT hidden FROM cl_lfc WHERE account=?", (cas.id,))["hidden"] == 1)
    L.staff_act({"action": "clear", "player": "Cas"})
    r = acc.store.one("SELECT note, hidden FROM cl_lfc WHERE account=?", (cas.id,))
    check("staff clear removes the note and keeps the listing", r["note"] == "" and r["hidden"] == 0 and not L.staff_reports()["notes"])
    try:
        L.report(reporters[0].id, {"player": "Cas", "reason": "nope"})
        check("bad reason refused", False)
    except A.ApiError as e:
        check("bad reason refused", e.status == 400)
    try:
        L.report(cas.id, {"player": "Cas", "reason": "other"})
        check("no self-reports", False)
    except A.ApiError as e:
        check("no self-reports", e.status == 400)

    # ---- privacy
    check("account export carries it", acc.export(acc.account(cas.id))["clan"]["lookingForClan"]["listing"] is not None)
    lf = acc.clans.export(cas.id)["lookingForClan"]
    check("export includes the listing", lf["listing"] and lf["listing"]["region"] == "EU")
    check("export includes reports made", acc.clans.export(reporters[2].id)["lookingForClan"]["reportsMade"])
    acc.clans.forget(cas.id)
    check("forget removes the listing", acc.store.one("SELECT 1 x FROM cl_lfc WHERE account=?", (cas.id,)) is None)
    check("forget removes the rating", acc.store.one("SELECT 1 x FROM cl_ratings WHERE account=?", (cas.id,)) is None)
    acc.clans.forget(reporters[2].id)
    check("forget removes reports made", not acc.store.one("SELECT 1 x FROM cl_lfc_reports WHERE reporter=?", (reporters[2].id,)))

    # ---- HTTP: website, bot and staff routes
    srv = ThreadingHTTPServer(("127.0.0.1", 0), A.make_handler(acc))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    sid = acc.new_session(acc.account(joe.id)["discord_id"], "x", "", "1.1.1.1")
    csrf = acc.session(sid)["csrf"]

    def req(method, path, body=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        c.request(method, path, json.dumps(body).encode() if body is not None else None, headers or {})
        r = c.getresponse()
        data = r.read()
        c.close()
        try:
            return r.status, json.loads(data or b"{}")
        except ValueError:
            return r.status, {}

    ck = {"Cookie": "tcpacct=" + sid}
    st, d = req("GET", "/api/account/lfc", headers=ck)
    check("GET lfc", st == 200 and "listing" in d and d["slots"] == list(F.SLOTS))
    check("GET lfc needs sign-in", req("GET", "/api/account/lfc")[0] == 401)
    joe.do("unblock", clan="OWL")
    lfc(acc, joe, action="end")
    st, d = req("GET", "/api/account/lfc?region=NA&lang=en", headers=ck)
    check("not listed: the board ranks by the picked region and language", st == 200 and d["clans"] and d["clans"][0]["tag"] == "IRON")
    check("POST lfc needs the CSRF token", req("POST", "/api/account/lfc", good, ck)[0] == 403)
    st, d = req("POST", "/api/account/lfc", good, dict(ck, **{"X-CSRF": csrf}))
    check("POST lfc lists", st == 200 and d["listing"]["active"])
    check("POST from another site refused", req("POST", "/api/account/lfc", good, dict(ck, **{"X-CSRF": csrf, "Origin": "https://evil.example"}))[0] == 403)
    st, d = req("POST", "/api/account/lfc/report", {"player": "Ben", "reason": "other"}, dict(ck, **{"X-CSRF": csrf}))
    check("POST lfc/report", st == 200 and d == {"ok": True})
    st, d = req("POST", "/internal/clans/discord", {"discord": acc.account(joe.id)["discord_id"], "action": "lfc", "args": {}},
                {"X-Accounts-Token": "tok-internal"})
    check("bot: /lfc view", st == 200 and d["listing"]["active"])
    st, d = req("POST", "/internal/clans/discord", {"discord": acc.account(joe.id)["discord_id"], "action": "lfc", "args": {"action": "renew"}},
                {"X-Accounts-Token": "tok-internal"})
    check("bot: /lfc renew", st == 200 and d["listing"]["active"])
    st, d = req("POST", "/internal/clans/discord", {"discord": "nobody", "action": "lfc", "args": {}}, {"X-Accounts-Token": "tok-internal"})
    check("bot: unknown Discord user told to make an account", st == 409)
    check("the portal reaches the note reports", req("GET", "/internal/clans/lfc-reports", headers={"X-Accounts-Token": "tok-portal"})[0] == 200)
    check("the portal can clear a note",
          req("POST", "/internal/clans/lfc-staff", {"action": "dismiss", "player": "Joe"}, {"X-Accounts-Token": "tok-portal"})[0] == 200)
    check("the portal token does not act for Discord users",
          req("POST", "/internal/clans/discord", {"discord": "x", "action": "lfc"}, {"X-Accounts-Token": "tok-portal"})[0] == 404)
    acc.cfg["clans"]["enabled"] = False
    check("clans off: lfc answers 404", req("GET", "/api/account/lfc", headers=ck)[0] == 404)
    acc.cfg["clans"]["enabled"] = True
    srv.shutdown()

    bad = [n for n, ok in checks if not ok]
    print("%d checks, %d failed" % (len(checks), len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
