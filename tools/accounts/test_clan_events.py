#!/usr/bin/env python3
"""Clan notifications (accounts 1.8.0).  python3 test_clan_events.py"""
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
import tcp_clan_events as E  # noqa: E402
from test_clans import Clock, Player, check, checks  # noqa: E402

DAY = 86400


def kinds(acc, p, unread_only=False):
    rows = acc.clans.events.feed(p.id)["events"]
    return [r["kind"] for r in rows if not (unread_only and r["read"])]


def last(acc, p):
    return acc.clans.events.feed(p.id)["events"][0]


def main():
    tmp = tempfile.mkdtemp()
    acc = A.Accounts({"data_dir": tmp, "clans": {"enabled": True}, "internal_token": "tok-internal", "comments_token": "tok-portal"})
    clock = Clock()
    acc.clans.now = clock
    ev = acc.clans.events
    lead, off, mem, joe, pat, priv = (Player(acc, "Lead"), Player(acc, "Offi"), Player(acc, "Memb"), Player(acc, "Joe"),
                                      Player(acc, "Pat"), Player(acc, "Privy", visibility="hidden"))
    lead.do("create", name="Night Owls", tag="OWL", recruit="apply")
    check("creating a clan tells nobody", acc.store.one("SELECT COUNT(*) n FROM cl_events")["n"] == 0)

    # ---- invites
    lead.do("invite", who="Offi")
    check("invite: the invitee is told", kinds(acc, off) == ["invite"])
    e = last(acc, off)
    check("invite names the clan, not the inviter", e["clan"]["tag"] == "OWL" and e["clan"]["name"] == "Night Owls" and "who" not in e)
    lead.do("invite", who="Offi")
    check("inviting again does not ping twice", kinds(acc, off) == ["invite"])
    check("the actor is never told about their own action", kinds(acc, lead) == [])
    off.do("accept_invite", clan="OWL")
    check("invite accepted: the leader is told, with the name", kinds(acc, lead) == ["invite_answer"] and
          last(acc, lead)["who"]["name"] == "Offi" and last(acc, lead)["data"]["answer"] == "accepted")
    lead.do("promote", member=off.pid)
    lead.do("promote", member=off.pid)
    check("promotions: the member is told each time", kinds(acc, off)[:2] == ["role", "role"] and
          last(acc, off)["data"] == {"change": "promoted", "role": "officer"})
    lead.do("invite", who="Joe")
    joe.do("decline_invite", clan="OWL")
    check("invite declined: leader and officers told", kinds(acc, lead)[0] == "invite_answer" and kinds(acc, off)[0] == "invite_answer"
          and last(acc, off)["data"]["answer"] == "declined")
    # blocked: nothing reaches the player
    joe.do("block", clan="OWL")
    n = len(kinds(acc, joe))
    lead.do("invite", who="Joe")
    check("a blocked clan's invite writes no event", len(kinds(acc, joe)) == n)

    # ---- applications
    before_lead = len(kinds(acc, lead))
    mem.do("apply", clan="OWL", note="hi")
    check("application: leader and officers told", len(kinds(acc, lead)) == before_lead + 1 and kinds(acc, off)[0] == "application")
    mem.do("apply", clan="OWL", note="hi again")
    check("editing an open application pings nobody", len(kinds(acc, lead)) == before_lead + 1)
    off.do("accept_app", member=mem.pid)
    check("accepted: the applicant is told", kinds(acc, mem)[0] == "application_answer" and last(acc, mem)["data"]["answer"] == "accepted")
    check("accepted: the leader sees the join, the accepting officer does not", kinds(acc, lead)[0] == "member_joined"
          and kinds(acc, off)[0] == "application")
    pat.do("apply", clan="OWL")
    lead.do("decline_app", member=pat.pid)
    check("declined: the applicant is told", kinds(acc, pat) == ["application_answer"] and last(acc, pat)["data"]["answer"] == "declined")
    n = len(kinds(acc, pat))
    lead.do("decline_app", member=pat.pid)
    check("declining a closed application tells nobody", len(kinds(acc, pat)) == n)

    # ---- private accounts in others' feeds
    priv.do("apply", clan="OWL")
    e = last(acc, lead)
    check("a private applicant: named for the clan's heads (as on the Clan page) but no profile link",
          e["who"]["name"] == "Privy" and e["who"]["pid"] is None)
    lead.do("accept_app", member=priv.pid)

    # ---- kicks and leaving
    lead.do("kick", member=priv.pid)
    e = last(acc, priv)
    check("kicked: told it was removed, never by whom", e["kind"] == "role" and e["data"] == {"change": "removed"} and "who" not in e)
    check("kicked: the officer sees who left, the kicking leader does not", kinds(acc, off)[0] == "member_left"
          and kinds(acc, lead)[0] != "member_left")
    mem.do("leave")
    check("left: heads told, and it says left", last(acc, lead)["kind"] == "member_left" and last(acc, lead)["data"]["why"] == "left")

    # ---- leadership
    lead.do("handover", member=off.pid)
    check("handover: the clan is told, the old leader is not", kinds(acc, off)[0] == "leader" and kinds(acc, lead)[0] != "leader"
          and last(acc, off)["who"]["name"] == "Offi")
    off.do("leave")
    e = [x for x in acc.clans.events.feed(lead.id)["events"][:2] if x["kind"] == "leader"]
    check("leader leaves: the next in line becomes leader and is told", e and e[0]["data"]["why"] == "left"
          and e[0]["who"]["name"] == "Lead")

    # ---- reports hide a field
    raters = [Player(acc, "Rater%d" % i) for i in range(4)]
    for r in raters[:3]:
        r.do("report", clan="OWL", field="name", reason="offensive")
    check("reports hide the name: the leader is told once", last(acc, lead)["kind"] == "hidden" and
          last(acc, lead)["data"] == {"field": "name", "hidden": True})
    n = len(kinds(acc, lead))
    raters[3].do("report", clan="OWL", field="name", reason="offensive")
    check("a fourth report on a hidden name is not news", len(kinds(acc, lead)) == n)
    check("the clan shows as under review in the feed", last(acc, lead)["clan"]["name"] == "Clan under review")
    cid = acc.store.one("SELECT id FROM cl_clans WHERE tag='OWL'")["id"]
    acc.clans.staff_act({"action": "unhide", "clan": cid, "field": "name", "by": "Mod"})
    check("staff show it again: the leader is told", last(acc, lead)["data"] == {"field": "name", "hidden": False})

    # ---- recruit week
    joe.do("unblock", clan="OWL")
    lead.do("edit", recruit="open")
    joe.do("join", clan="OWL")
    check("open join: the leader is told", last(acc, lead)["kind"] == "member_joined" and last(acc, lead)["data"]["via"] == "open")
    clock.t += 8 * DAY
    acc.store.x("UPDATE accounts SET last_active=?", (clock.t,))
    acc.tidy()
    check("recruit week over: the recruit is told", kinds(acc, joe)[0] == "recruit_done")

    # ---- the bell
    f = ev.feed(joe.id)
    check("feed has the unread count", f["unread"] == len(f["events"]) > 0)
    r = ev.read(joe.id, f["events"][0]["id"])
    check("read up to an id clears the count", r["unread"] == 0 and all(x["read"] for x in ev.feed(joe.id)["events"]))
    check("read with a bad id is refused", err_of(lambda: ev.read(joe.id, "x"), 400))
    check("someone else's events are untouched", ev.feed(lead.id)["unread"] > 0)
    for _ in range(40):
        acc.store.x("INSERT INTO cl_events(account, kind, clan, created) VALUES(?,?,?,?)", (joe.id, "recruit_done", cid, clock.t))
    check("the bell lists at most 30", len(ev.feed(joe.id)["events"]) == E.LIST_MAX)

    # ---- preferences
    p = ev.prefs(pat.id)
    check("defaults: DMs on for the 'DM on' rows (N1)", p["dm"] and p["kinds"]["invite"] and p["kinds"]["application"]
          and not p["kinds"]["invite_answer"])
    check("web-only kinds have no DM switch", "member_joined" not in p["kinds"] and "recruit_done" not in p["kinds"])
    p = ev.set_prefs(pat.id, {"kinds": {"invite": False, "invite_answer": True, "member_joined": True, "bogus": True}})
    check("per-kind switches stick; unknown and web-only ignored", not p["kinds"]["invite"] and p["kinds"]["invite_answer"]
          and "member_joined" not in p["kinds"])
    p = ev.set_prefs(pat.id, {"kinds": {"invite": "yes"}})
    check("non-boolean values ignored", not p["kinds"]["invite"])
    check("dm must be a real boolean", ev.set_prefs(pat.id, {"dm": "false"})["dm"] is True)
    check("a huge read id is clamped, not a crash", ev.read(pat.id, 10 ** 30)["unread"] == 0)
    p = ev.set_prefs(pat.id, {"dm": False})
    check("master switch off", p["dm"] is False and not ev.wants_dm(ev._prefs_row(pat.id), "application_answer"))

    # ---- the bot's DM loop
    acc.store.x("UPDATE cl_events SET dm=2")             # start clean
    gina, hank = Player(acc, "Gina"), Player(acc, "Hank")
    hank.do("create", name="Hank Crew", tag="HNK", recruit="apply")
    gina.do("apply", clan="HNK")
    pat.do("apply", clan="HNK")
    acc.store.x("UPDATE cl_events SET dm=2 WHERE account=? AND kind='application'", ("nobody",))
    b = ev.dm_batch()
    hb = [x for x in b["players"] if x["discord"] == acc.account(hank.id)["discord_id"]]
    check("two applications are one DM for the leader", len(hb) == 1 and len(hb[0]["events"]) == 2 and b["site"])
    ids = [e["id"] for e in hb[0]["events"]]
    ev.dm_sent({"sent": ids})
    check("sent rows are not handed out again", not ev.dm_batch()["players"])
    raters[0].do("apply", clan="HNK")
    check("a DM within 2 minutes of the last waits (merged later)", not ev.dm_batch()["players"])
    clock.t += 121
    check("after the cooldown it goes", len(ev.dm_batch()["players"]) == 1)
    # the daily cap
    for i in range(E.DM_DAY_CAP):
        acc.store.x("INSERT INTO cl_notify_dms VALUES(?,?)", (hank.id, clock.t - 3600 - i))
    raters[1].do("apply", clan="HNK")
    clock.t += 121
    b = ev.dm_batch()
    check("over 10 DMs a day: skipped, still on the bell", not [x for x in b["players"] if x["name"] == "Hank"]
          and ev.feed(hank.id)["events"][0]["kind"] == "application"
          and acc.store.one("SELECT dm FROM cl_events WHERE account=? ORDER BY id DESC LIMIT 1", (hank.id,))["dm"] == E.DM_SKIPPED)
    # preferences and closed DMs
    dan = Player(acc, "Dan")
    hank.do("invite", who="Pat")
    hank.do("invite", who="Dan")
    b = ev.dm_batch()
    check("master switch off: no DM", not [x for x in b["players"] if x["name"] == "Pat"])
    dd = [x for x in b["players"] if x["name"] == "Dan"]
    check("default on: the invite goes", len(dd) == 1 and dd[0]["events"][0]["kind"] == "invite")
    ev.dm_sent({"closed": [acc.account(dan.id)["discord_id"]]})
    check("closed DMs back off a week", ev.prefs(dan.id)["closedUntil"] > clock.t + 6 * DAY)
    hank.do("uninvite", who="Dan")
    hank.do("invite", who="Dan")
    clock.t += 121
    check("closed: nothing is tried meanwhile", not [x for x in ev.dm_batch()["players"] if x["name"] == "Dan"])
    ev.set_prefs(dan.id, {"dm": True})
    check("switching DMs on again lifts the back-off", ev.prefs(dan.id)["closedUntil"] == 0)
    # stale
    gina2 = Player(acc, "Gina2")
    gina2.do("apply", clan="HNK")
    clock.t += E.DM_STALE + 1
    check("a DM not sent within an hour is dropped", not [x for x in ev.dm_batch()["players"] if x["name"] == "Hank"])
    check("dm_sent ignores junk", ev.dm_sent({"sent": ["x", None, 5.5], "closed": ["abc"]}) == {"ok": True})

    # ---- logos
    import tcp_logos
    hid = acc.store.one("SELECT id FROM cl_clans WHERE tag='HNK'")["id"]
    with acc.store.tx() as db:
        ev.note(db, "logo", hid, ev.heads(db, hid), data={"decision": "rejected", "reason": tcp_logos.REJECT_REASONS["sexual"],
                                                           "reasonId": "sexual", "paused": False})
    check("logo events carry the reason text", last(acc, hank)["data"]["reason"].startswith("It contains sexual"))
    check("an unknown kind is a bug, not a silent row", err_of(lambda: ev.note(None, "nope", 1, [hank.id]), None, ValueError))

    # ---- disband
    hank.do("edit", recruit="open")
    gina.do("withdraw", clan="HNK")
    gina.do("join", clan="HNK")
    hank.do("disband", confirm="Hank Crew")
    e = last(acc, gina)
    check("disband: members told, the clan shows as gone", e["kind"] == "disbanded" and e["clan"]["gone"] is True)
    check("disband: the leader who did it is not", last(acc, hank)["kind"] != "disbanded")

    # ---- privacy: deletion, export, retention
    exp = acc.clans.export(gina.id)
    check("export lists notifications and preferences", exp["notifications"]["events"] and "preferences" in exp["notifications"])
    with acc.store.tx() as db:
        ev.forget(db, hank.id)
    check("deleted: own events go", ev.feed(hank.id)["events"] == [])
    check("deleted: events about it point at nobody", acc.store.one("SELECT COUNT(*) n FROM cl_events WHERE subject=?", (hank.id,))["n"] == 0)
    clock.t += E.KEEP_DAYS * DAY + 1
    acc.tidy()
    check("tidy: events after 90 days go", acc.store.one("SELECT COUNT(*) n FROM cl_events")["n"] == 0)

    # ---- HTTP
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
            return r.status, json.loads(data or b"{}"), r
        except ValueError:
            return r.status, {}, r

    ck = {"Cookie": "tcpacct=" + sid}
    with acc.store.tx() as db:
        ev.note(db, "recruit_done", cid, [joe.id])
    st, d, r = req("GET", "/api/account/clan/events", headers=ck)
    check("GET clan/events", st == 200 and d["unread"] == 1 and r.getheader("Cache-Control") == "no-store")
    check("GET clan/events needs sign-in", req("GET", "/api/account/clan/events")[0] == 401)
    check("POST read needs the CSRF token", req("POST", "/api/account/clan/events/read", {"upto": 10 ** 9}, ck)[0] == 403)
    st, d, _ = req("POST", "/api/account/clan/events/read", {"upto": 10 ** 9}, dict(ck, **{"X-CSRF": csrf}))
    check("POST read", st == 200 and d["unread"] == 0)
    st, d, _ = req("POST", "/api/account/clan/notify", {"kinds": {"invite": False}}, dict(ck, **{"X-CSRF": csrf}))
    check("POST notify", st == 200 and d["kinds"]["invite"] is False)
    check("GET notify", req("GET", "/api/account/clan/notify", headers=ck)[1]["kinds"]["invite"] is False)
    check("POST notify from another site refused",
          req("POST", "/api/account/clan/notify", {"dm": False}, dict(ck, **{"X-CSRF": csrf, "Origin": "https://evil.example"}))[0] == 403)
    check("bot route needs the internal token", req("GET", "/internal/clan-events/dm")[0] == 404)
    check("the portal's token does not reach the bot route",
          req("GET", "/internal/clan-events/dm", headers={"X-Accounts-Token": "tok-portal"})[0] == 404)
    st, d, _ = req("GET", "/internal/clan-events/dm", headers={"X-Accounts-Token": "tok-internal"})
    check("bot route with the internal token", st == 200 and "players" in d)
    st, d, _ = req("POST", "/internal/clan-events/sent", {"sent": [], "closed": []}, {"X-Accounts-Token": "tok-internal"})
    check("bot ack route", st == 200 and d == {"ok": True})
    acc.cfg["clans"]["enabled"] = False
    check("clans off: the bell answers 404", req("GET", "/api/account/clan/events", headers=ck)[0] == 404)
    acc.cfg["clans"]["enabled"] = True
    srv.shutdown()

    bad = [n for n, ok in checks if not ok]
    print("%d checks, %d failed" % (len(checks), len(bad)))
    return 1 if bad else 0


def err_of(fn, status, kind=A.ApiError):
    try:
        fn()
    except kind as e:
        return status is None or getattr(e, "status", None) == status
    return False


if __name__ == "__main__":
    sys.exit(main())
