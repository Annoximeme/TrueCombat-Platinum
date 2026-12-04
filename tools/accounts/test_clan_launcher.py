#!/usr/bin/env python3
"""The launcher's clan calls (accounts 1.9.0): updates and suggestions in every signed answer, find, events_read,
decline_old, invite a friend, errors that name their field, and the friends list's inClan.
python3 test_clan_launcher.py   (needs the 'cryptography' package, like test_clans.py)"""
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tcp_accounts as A  # noqa: E402
from test_clans import Clock, Player, err  # noqa: E402

checks = []
DAY = 86400


def check(name, ok, detail=""):
    checks.append((name, bool(ok)))
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "  " + str(detail)[:400]))


def link(acc, a, b, t):
    """Friends both ways, like an accepted request."""
    for p in (a, b):
        acc.store.x("INSERT OR IGNORE INTO fr_people(id, code, name, name_lower, seen, last_t, created) VALUES(?,?,?,?,?,?,?)",
                    ("a:" + p.id, "C" + p.id.upper(), p.name, p.name.lower(), t, t, t))
    acc.store.x("INSERT OR IGNORE INTO fr_links VALUES(?,?,?)", ("a:" + a.id, "a:" + b.id, t))
    acc.store.x("INSERT OR IGNORE INTO fr_links VALUES(?,?,?)", ("a:" + b.id, "a:" + a.id, t))


def hexed(acc, p, hexid):
    """Real account ids are 16 hex digits; the friends list shows the first 12."""
    for table, col in (("accounts", "id"), ("keys", "account"), ("names", "account")):
        acc.store.x("UPDATE %s SET %s=? WHERE %s=?" % (table, col, col), (hexid, p.id))
    p.id, p.pid = hexid, A.account_pid(hexid)
    return p


def main():
    tmp = tempfile.mkdtemp()
    acc = A.Accounts({"data_dir": tmp, "clans": {"enabled": True}, "reserved_dirs": [str(pathlib.Path(tmp) / "srv")]})
    clock = Clock()
    acc.clans.now = clock
    acc.clans.events.now = clock
    acc.clans.lfc.now = clock
    lead = Player(acc, "Lantern")

    # ---- the launcher answer carries updates and suggestions
    r = lead.signed("view")
    check("signed view has events with unread and items", r.get("events") == {"unread": 0, "items": []}, r.get("events"))
    check("no clan yet: suggest is a list", r.get("suggest") == [], r.get("suggest"))
    check("the website's act() answer stays as it was", "events" not in lead.do("view") and "suggest" not in lead.do("view"))

    # ---- create errors name their field
    r = lead.signed("create", {"name": "!!", "tag": "OK"})
    check("bad name: error under name", err(r, 400), r)
    e = None
    try:
        acc.clans.act(lead.id, "create", {"name": "!!", "tag": "OK"})
    except A.ApiError as x:
        e = x
    check("ApiError carries field=name", e is not None and e.field == "name", e and e.field)
    try:
        acc.clans.act(lead.id, "create", {"name": "Good Name", "tag": "N!"})
        e = None
    except A.ApiError as x:
        e = x
    check("bad tag: field=tag", e is not None and e.field == "tag", e and e.field)
    try:
        acc.clans.act(Player(acc, "Rookie", matches=2).id, "create", {"name": "Rookie Clan", "tag": "RK"})
        e = None
    except A.ApiError as x:
        e = x
    check("other errors have no field", e is not None and e.field is None, e and e.field)

    r = lead.signed("create", {"name": "Lantern Corps", "tag": "lnt", "region": "EU", "lang": "en", "recruit": "apply", "colour": 4,
                               "emblem": {"shape": 2, "icon": 5, "c1": 12, "c2": 18}, "description": ""})
    clan = r.get("clan") or {}
    check("create from the launcher with an emblem", clan.get("tag") == "LNT" and clan.get("emblem") == {"shape": 2, "icon": 5, "c1": 12, "c2": 18}
          and clan.get("colour") == 4, clan)
    check("a player in a clan gets no suggestions", "suggest" not in r, r.get("suggest"))

    # ---- suggestions for a player without a clan
    other = Player(acc, "Wanderer")
    r = other.signed("view")
    check("suggest lists the recruiting clan", [c["tag"] for c in r.get("suggest", [])] == ["LNT"], r.get("suggest"))
    check("a suggestion has a fit score and a card", isinstance(r["suggest"][0].get("score"), int) and "emblem" in r["suggest"][0], r["suggest"][0])
    acc.store.x("UPDATE cl_clans SET recruit='invite' WHERE tag='LNT'")
    check("invite-only clans are not suggested", other.signed("view").get("suggest") == [])
    acc.store.x("UPDATE cl_clans SET recruit='apply' WHERE tag='LNT'")

    # ---- find
    for n in ("Kestrel", "Kestrel Two", "Hollow", "Kes Private"):
        Player(acc, n, visibility="hidden" if "Private" in n else "public")
    r = lead.signed("find", {"q": "kes"})
    names = [x["name"] for x in r.get("found", [])]
    check("find: name starts with what was typed", names[:2] == ["Kestrel", "Kestrel Two"] or sorted(names) == ["Kestrel", "Kestrel Two"], names)
    check("find: private profiles never show", "Kes Private" not in names, names)
    check("find answers with the view too", r.get("clan", {}).get("tag") == "LNT")
    check("find: one letter is too short", lead.signed("find", {"q": "k"}).get("found") == [])
    check("find: rows carry pid, matches, rating and state", set(r["found"][0]) == {"pid", "name", "rating", "matches", "state"}, r["found"][0])
    check("find: never yourself", "Lantern" not in [x["name"] for x in lead.signed("find", {"q": "lant"})["found"]])
    member = Player(acc, "Member")
    check("find: members cannot", err(member.signed("find", {"q": "kes"}), 409))
    lead.signed("invite", {"who": "Kestrel"})
    st = {x["name"]: x["state"] for x in lead.signed("find", {"q": "kes"})["found"]}
    check("find: invited state", st.get("Kestrel") == "invited" and st.get("Kestrel Two") == "", st)
    acc.store.x("UPDATE accounts SET skeleton=? WHERE name='Hollow'", (A.skeleton("Hollow"),))
    check("find: contains, not only starts", "Hollow" in [x["name"] for x in lead.signed("find", {"q": "llo"})["found"]])

    # ---- invite a friend by the friends list's short id
    pal = hexed(acc, Player(acc, "Pal"), "0123456789abcdef")
    stranger = hexed(acc, Player(acc, "Stranger"), "fedcba9876543210")
    link(acc, lead, pal, clock())
    r = lead.signed("invite", {"friend": ("a:" + pal.id)[2:14]})
    check("invite a friend by short id", "Pal" in [i["name"] for i in r["clan"]["invitesOut"]], r)
    r = lead.signed("invite", {"friend": ("a:" + stranger.id)[2:14]})
    check("a non-friend cannot be reached by short id", err(r, 404), r)
    check("bad short id refused", err(lead.signed("invite", {"friend": "zz"}), 404))
    fv = acc.friends._view("a:" + pal.id, clock())
    row = [f for f in fv["friends"] if f["name"] == "Lantern"][0]
    check("friends list: an account friend in a clan says so", row["account"] is True and row["inClan"] is True, row)
    fv = acc.friends._view("a:" + lead.id, clock())
    row = [f for f in fv["friends"] if f["name"] == "Pal"][0]
    check("friends list: a friend without a clan", row["account"] is True and row["inClan"] is False, row)

    # ---- updates: the invite reached Pal, then events_read clears it
    r = pal.signed("view")
    ev = r["events"]
    check("the invite is an unread update", ev["unread"] >= 1 and ev["items"][0]["kind"] == "invite", ev)
    check("at most 10 items", len(ev["items"]) <= 10)
    r = pal.signed("events_read", {"upto": ev["items"][0]["id"]})
    check("events_read marks them read", r["events"]["unread"] == 0 and r["events"]["items"][0]["read"] is True, r["events"])
    check("events_read with a bad id refused", err(pal.signed("events_read", {"upto": "x"}), 400))

    # ---- decline_old
    a1, a2 = Player(acc, "Applicant One"), Player(acc, "Applicant Two")
    a1.signed("apply", {"clan": "LNT", "note": "old"})
    clock.t += 8 * DAY
    a2.signed("apply", {"clan": "LNT", "note": "new"})
    r = lead.signed("decline_old")
    check("decline_old declines only the ones older than 7 days", r.get("declined") == 1 and
          [x["name"] for x in r["clan"]["applications"]] == ["Applicant Two"], (r.get("declined"), r["clan"].get("applications")))
    ev = a1.signed("view")["events"]
    check("the applicant is told", ev["items"] and ev["items"][0]["kind"] == "application_answer" and ev["items"][0]["data"].get("answer") == "declined", ev)
    check("nothing old left: 0 declined", lead.signed("decline_old").get("declined") == 0)
    a3 = Player(acc, "Applicant Three")
    a3.signed("apply", {"clan": "LNT", "note": "ancient"})
    acc.store.x("UPDATE cl_applications SET created=? WHERE account=?", (clock() - 15 * DAY, a3.id))
    check("an application past its 14 days is left to expire", lead.signed("decline_old").get("declined") == 0 and
          acc.store.one("SELECT state FROM cl_applications WHERE account=?", (a3.id,))["state"] == "open")
    member.signed("view")
    check("decline_old needs an officer", err(Player(acc, "Nobody Here").signed("decline_old"), 409))
    audit = acc.store.one("SELECT detail FROM cl_audit WHERE action='decline_old'")
    check("decline_old is in the audit log", audit and '"count": 1' in audit["detail"], audit)

    failed = [n for n, ok in checks if not ok]
    print("%d checks, %d failed" % (len(checks), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
