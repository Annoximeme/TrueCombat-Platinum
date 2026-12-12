#!/usr/bin/env python3
"""Clans (accounts 1.6.0).  python3 test_clans.py
Needs the 'cryptography' package to sign as the launcher (test only)."""
import http.client
import json
import pathlib
import sys
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tcp_accounts as A  # noqa: E402
import tcp_clans as C  # noqa: E402
from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402

checks = []
DAY = 86400


def check(name, ok):
    checks.append((name, bool(ok)))
    print(("ok   " if ok else "FAIL ") + name)


class Clock:
    def __init__(self):
        self.t = int(time.time())

    def __call__(self):
        return self.t


class Player:
    """An account with one linked PC; acts on the website (act) or from the launcher (signed)."""
    n = 0
    ms = int(time.time() * 1000)

    def __init__(self, acc, name, matches=20, visibility="public"):
        Player.n += 1
        self.acc, self.name, self.id = acc, name, "acct%d" % Player.n
        self.key = Ed25519PrivateKey.generate()
        self.public = self.key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
        self.kid = A.key_id(bytes.fromhex(self.public))
        t = acc.clans.now()
        acc.store.x("INSERT INTO accounts(id, discord_id, name, skeleton, created, name_changed, last_active, matches, visibility) "
                    "VALUES(?,?,?,?,?,?,?,?,?)", (self.id, "d%d" % Player.n, name, A.skeleton(name), t, t, t, matches, visibility))
        acc.store.x("INSERT INTO names(skeleton, account, display) VALUES(?,?,?)", (A.skeleton(name), self.id, name))
        acc.store.x("INSERT INTO keys(kid, account, public, label, linked) VALUES(?,?,?,?,?)", (self.kid, self.id, self.public, "PC", t))
        self.pid = A.account_pid(self.id)

    def do(self, action, **args):
        try:
            return self.acc.clans.act(self.id, action, args)
        except A.ApiError as e:
            return {"error": e.message, "status": e.status}

    def signed(self, action, args=None, t=None, tamper=None):
        Player.ms += 11
        body = {"public": self.public, "t": str(t if t is not None else Player.ms), "action": action,
                "args": json.dumps(args or {})}
        body["signature"] = self.key.sign(C.message(body)).hex()
        if tamper:
            body.update(tamper)
        try:
            return self.acc.clans.call(body, "1.2.3.4")
        except A.ApiError as e:
            return {"error": e.message, "status": e.status}


def err(r, status=None):
    return "error" in r and (status is None or r["status"] == status)


def main():
    tmp = tempfile.mkdtemp()
    out_dir = pathlib.Path(tmp) / "srv"
    acc = A.Accounts({"data_dir": tmp, "clans": {"enabled": False}, "reserved_dirs": [str(out_dir)]})
    clock = Clock()
    acc.clans.now = clock
    alpha = Player(acc, "Alpha")
    check("clans closed until enabled", err(alpha.do("view"), 404))
    acc.cfg["clans"]["enabled"] = True

    # ---- create
    fresh = Player(acc, "Fresh", matches=3)
    r = fresh.do("create", name="Fresh Clan", tag="FRSH")
    check("create needs 10 verified matches", err(r, 409) and "10" in r["error"])
    nopc = Player(acc, "NoPC")
    acc.store.x("UPDATE keys SET retired=1 WHERE account=?", (nopc.id,))
    check("create needs a linked PC", err(nopc.do("create", name="No PC", tag="NOPC"), 409))
    check("bad tag refused", err(alpha.do("create", name="Night Owls", tag="N!"), 400))
    check("reserved tag refused", err(alpha.do("create", name="Night Owls", tag="STAFF"), 400))
    check("reserved word in name refused", err(alpha.do("create", name="Terminus Elite", tag="NO1"), 400))
    check("abusive name refused", err(alpha.do("create", name="Hitler Youth", tag="HY"), 400))
    check("bad name refused", err(alpha.do("create", name="!!", tag="OWL"), 400))
    r = alpha.do("create", name="Night Owls", tag="owl", description="We play\n\n\nlate.", recruit="apply", region="EU")
    check("create works, tag upper-cased", r.get("clan") and r["clan"]["tag"] == "OWL" and r["clan"]["role"] == "leader")
    check("description keeps one line break", r["clan"]["description"] == "We play\nlate.")
    owl = r["clan"]
    pc = (acc.profile("Alpha") or {}).get("clan") or {}
    check("profile shows the clan: tag, name, role, colour", pc.get("tag") == "OWL" and pc.get("showTag") is True and
          pc.get("name") == "Night Owls" and pc.get("role") == "leader" and isinstance(pc.get("colour"), int))
    check("profile clan carries emblem and logo keys", "emblem" in pc and pc.get("logo") is None)
    check("founder not rated-eligible for 72 h", owl["roster"][0]["eligible"] is False)
    bravo = Player(acc, "Bravo")
    check("profile of a player with no clan has clan null", "clan" in acc.profile("Bravo") and acc.profile("Bravo")["clan"] is None)
    check("look-alike name refused", err(bravo.do("create", name="NIGHT 0WLS", tag="NO2"), 400))
    check("look-alike tag refused", err(bravo.do("create", name="Day Hawks", tag="0WL"), 400))
    check("one clan per account", err(alpha.do("create", name="Second", tag="SEC"), 409))

    # ---- invites
    charlie, delta, echo = Player(acc, "Charlie"), Player(acc, "Delta"), Player(acc, "Echo", visibility="hidden")
    check("invite unknown player", err(alpha.do("invite", who="Nobody"), 404))
    r = alpha.do("invite", who="charlie")
    check("invite by name", [i["name"] for i in r["clan"]["invitesOut"]] == ["Charlie"])
    alpha.do("invite", who=delta.pid)
    check("invite by player id", len(alpha.do("view")["clan"]["invitesOut"]) == 2)
    v = charlie.do("view")
    check("invitee sees the invite", [i["tag"] for i in v["invites"]] == ["OWL"])
    r = charlie.do("accept_invite", clan="owl")
    check("accept invite joins as recruit", r["clan"] and r["clan"]["role"] == "recruit")
    check("a recruit cannot invite", err(charlie.do("invite", who="Echo"), 403))
    r = delta.do("decline_invite", clan="OWL")
    check("decline invite", r["clan"] is None and r["invites"] == [])
    check("declined invite cannot be accepted", err(delta.do("accept_invite", clan="OWL"), 404))
    # block
    delta.do("block", clan="OWL")
    alpha.do("invite", who="Delta")
    check("blocked clan's invites never arrive", delta.do("view")["invites"] == [])
    delta.do("unblock", clan="OWL")

    # ---- applications
    check("apply to an apply clan", echo.do("apply", clan="OWL", note="Hi, I play nights").get("applications"))
    apps = alpha.do("view")["clan"]["applications"]
    check("officers see applications", [x["name"] for x in apps] == ["Echo"])
    r = alpha.do("accept_app", member=apps[0]["pid"])
    check("accept application", len(r["clan"]["roster"]) == 3)
    check("abusive note refused", err(delta.do("apply", clan="OWL", note="you retard"), 400))
    delta.do("apply", clan="OWL", note="hello")
    alpha.do("decline_app", member=delta.pid)
    check("declined applicant waits before applying again", err(delta.do("apply", clan="OWL", note="again"), 409))

    # ---- privacy on public roster
    pub = acc.clans.public("OWL")
    names = [m["name"] for m in pub["roster"]]
    check("hidden member is Private member to outsiders", "Private member" in names and "Echo" not in names)
    check("no eligibility shown publicly", all("eligible" not in m for m in pub["roster"]))
    inside = acc.clans.public("OWL", charlie.id)
    check("members see each other", "Echo" in [m["name"] for m in inside["roster"]])

    # ---- roles
    check("officer promotion only by leader", err(charlie.do("promote", member=echo.pid), 403))
    r = alpha.do("promote", member=charlie.pid)
    check("leader ends recruit week early", [m["role"] for m in r["clan"]["roster"] if m["pid"] == charlie.pid] == ["member"])
    r = alpha.do("promote", member=charlie.pid)
    check("leader makes an officer", [m["role"] for m in r["clan"]["roster"] if m["pid"] == charlie.pid] == ["officer"])
    check("officer cannot kick officer or leader", err(charlie.do("kick", member=alpha.pid), 403))
    check("officer cannot rename", err(charlie.do("rename", name="Day Owls"), 403))
    r = charlie.do("edit", description="Weekly scrims", recruit="invite")
    check("officer edits settings", r["clan"]["description"] == "Weekly scrims" and r["clan"]["recruit"] == "invite")
    check("rename locked 90 days", err(alpha.do("rename", name="Dusk Owls"), 409))

    # ---- clans.txt
    acc.push()
    txt = (out_dir / "clans.txt").read_text()
    lines = txt.strip().split("\n")
    check("clans.txt header", lines[0].startswith("TCPCLANS1 "))
    tag_a = A.key_tag(alpha.kid)
    ready = acc.store.one("SELECT eligible_from FROM cl_members WHERE account=?", (alpha.id,))["eligible_from"]
    check("clans.txt line per key, with the time clan matches open", ("%s %d OWL 0 l %d" % (tag_a, owl_id(acc), ready)) in lines and
          len(lines) == 4 and ready > 0)
    check("clans.txt lines have six words", all(len(x.split(" ")) == 6 for x in lines[1:]))
    check("clans.txt is world-readable", (out_dir / "clans.txt").stat().st_mode & 0o777 == 0o644)

    # ---- clanlogos.txt (1.10.0)
    art = (out_dir / "clanlogos.txt").read_text().strip().split("\n")
    check("clanlogos.txt header", art[0].startswith("TCPCLANART1 "))
    em = json.loads(acc.store.one("SELECT emblem FROM cl_clans WHERE id=?", (owl_id(acc),))["emblem"])
    check("clanlogos.txt line per clan: emblem, no logo", ("%d %d %d %d %d -" % (owl_id(acc), em["shape"], em["icon"], em["c1"], em["c2"]))
          in art and len(art) == 2)
    check("clanlogos.txt is world-readable", (out_dir / "clanlogos.txt").stat().st_mode & 0o777 == 0o644)
    acc.store.x("UPDATE cl_clans SET hidden='emblem' WHERE id=?", (owl_id(acc),))
    check("hidden emblem: no clanlogos line, the tag stays", len(acc.clans.clanlogos_txt().strip().split("\n")) == 1 and
          tag_a in acc.clans.clans_txt())
    acc.store.x("UPDATE cl_clans SET hidden='tag' WHERE id=?", (owl_id(acc),))
    check("hidden tag: in neither list", len(acc.clans.clanlogos_txt().strip().split("\n")) == 1 and tag_a not in acc.clans.clans_txt())
    acc.store.x("UPDATE cl_clans SET hidden='' WHERE id=?", (owl_id(acc),))

    # ---- the launcher
    r = charlie.signed("view")
    check("signed view", r.get("clan") and r["clan"]["tag"] == "OWL")
    r = charlie.signed("edit", {"region": "NA"})
    check("signed action", r["clan"]["region"] == "NA")
    check("replay refused", err(charlie.signed("view", t=Player.ms - 5), 409))
    check("bad signature refused", err(charlie.signed("view", tamper={"action": "leave"}), 401))
    check("old clock refused", err(charlie.signed("view", t=int(time.time() * 1000) - 10 * 60 * 1000), 400))
    check("big args refused", err(charlie.signed("edit", {"description": "x" * 3000}), 400))
    stranger = Ed25519PrivateKey.generate()
    pub_hex = stranger.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()
    Player.ms += 11
    body = {"public": pub_hex, "t": str(Player.ms), "action": "view", "args": ""}
    body["signature"] = stranger.sign(C.message(body)).hex()
    try:
        acc.clans.call(body, "1.2.3.4")
        check("unlinked PC refused", False)
    except A.ApiError as e:
        check("unlinked PC refused", e.status == 409)

    # ---- time: recruits, eligibility, rename window
    clock.t += 8 * DAY
    acc.tidy()
    roster = alpha.do("view")["clan"]["roster"]
    check("recruits become members after 7 days", all(m["role"] != "recruit" for m in roster))
    check("eligible after 72 h", all(m["eligible"] for m in roster))
    clock.t += 90 * DAY
    for p in (alpha, charlie, echo):
        acc.store.x("UPDATE accounts SET last_active=? WHERE id=?", (clock.t, p.id))
    r = alpha.do("retag", tag="NOWL")
    check("retag after 90 days", r["clan"]["tag"] == "NOWL")
    check("old tag held for the clan", err(bravo.do("create", name="Old Tag", tag="OWL"), 400))
    r = alpha.do("retag", tag="NOWL")
    check("same tag again is a no-op", r["clan"]["tag"] == "NOWL")

    # ---- leaving, the 7-day lock across clans
    r = echo.do("leave")
    check("leave", r["clan"] is None)
    acc.store.x("UPDATE accounts SET matches=20 WHERE id=?", (bravo.id,))
    bravo.do("create", name="Day Hawks", tag="HAWK", recruit="open")
    r = echo.do("join", clan="HAWK")
    m = [x for x in r["clan"]["roster"] if x["name"] == "Echo"][0]
    check("left 0 days ago: rated lock is 7 days, not 72 h", 6 * DAY < m["eligibleIn"] <= 7 * DAY)
    check("cannot join a second clan", err(echo.do("join", clan="NOWL"), 409))

    # ---- reports hide a field
    newbies = [Player(acc, "Newbie%d" % i, matches=1) for i in range(3)]
    for p in newbies:
        p.do("report", clan="HAWK", field="name", reason="offensive")
    check("reports from brand-new accounts do not hide a name", acc.clans.public("HAWK")["name"] == "Day Hawks")
    reporters = [Player(acc, "Rep%d" % i) for i in range(3)]
    for p in reporters[:2]:
        p.do("report", clan="HAWK", field="name", reason="offensive")
    check("two reports keep the name", acc.clans.public("HAWK")["name"] == "Day Hawks")
    reporters[0].do("report", clan="HAWK", field="name", reason="offensive")
    check("same reporter counts once", acc.clans.public("HAWK")["name"] == "Day Hawks")
    reporters[2].do("report", clan="HAWK", field="name", reason="offensive")
    check("three reports hide the name", acc.clans.public("HAWK")["name"] == "Clan under review")
    pc = (acc.profile("Bravo") or {}).get("clan") or {}
    check("profile hides a reported name too", pc.get("name") == "Clan under review" and pc.get("tag") == "HAWK")
    check("a hidden member's profile stays private", acc.profile("Echo") is None)
    check("own clan cannot be reported", err(echo.do("report", clan="HAWK", field="name", reason="other"), 409))
    acc.clans.staff_act({"action": "unhide", "clan": acc.clans.clan_by_tag("HAWK")["id"], "field": "name", "by": "mod"})
    check("staff unhide", acc.clans.public("HAWK")["name"] == "Day Hawks")
    for p in reporters:
        p.do("report", clan="HAWK", field="tag", reason="offensive")
    pc = (acc.profile("Bravo") or {}).get("clan") or {}
    check("hidden tag: profile keeps the tag for the link but says not to show it", pc.get("showTag") is False and pc.get("tag") == "HAWK")
    acc.clans.staff_act({"action": "unhide", "clan": acc.clans.clan_by_tag("HAWK")["id"], "field": "tag", "by": "mod"})
    check("tag unhidden on the profile", ((acc.profile("Bravo") or {}).get("clan") or {}).get("showTag") is True)

    # ---- staff
    hid = acc.clans.clan_by_tag("HAWK")["id"]
    acc.clans.staff_act({"action": "freeze", "clan": hid, "by": "mod"})
    check("frozen clan: no roster changes", err(bravo.do("invite", who="Delta"), 423))
    check("frozen clan: members may still leave", echo.do("leave")["clan"] is None)
    check("frozen clan cannot be disbanded by its leader", err(bravo.do("disband", confirm="Day Hawks"), 423))
    acc.clans.staff_act({"action": "unfreeze", "clan": hid, "by": "mod"})
    acc.clans.staff_act({"action": "retag", "clan": hid, "value": "HWK", "by": "mod"})
    check("staff retag skips the 90-day wait", acc.clans.clan_by_tag("HWK") is not None)
    acc.clans.staff_act({"action": "reserve", "word": "Blocked", "by": "mod"})
    check("staff reserve list", err(delta.do("create", name="Blocked", tag="BLK"), 400))
    # bot 1.6.0: its old Discord teams become clans, once
    cap1, mate1, mate2, cap2 = Player(acc, "Teamcap"), Player(acc, "Mateone"), Player(acc, "Matetwo"), Player(acc, "Capfree", matches=0)
    teams = [{"id": 7, "name": "Iron Saints", "tag": "ISN", "captain": cap1.id.replace("acct", "d"),
              "members": [cap1.id.replace("acct", "d"), mate1.id.replace("acct", "d"), mate2.id.replace("acct", "d"), "99999"],
              "rating": 1234.5, "wins": 6, "losses": 2},
             {"id": 8, "name": "No Captain", "tag": "NCP", "captain": "88888", "members": []},
             {"id": 9, "name": "Night Owls", "tag": "NOW", "captain": cap2.id.replace("acct", "d"), "members": []},
             {"id": 10, "name": "Free Agents", "tag": "FRA", "captain": cap2.id.replace("acct", "d"), "members": [alpha.id.replace("acct", "d")]}]
    r = acc.clans.import_teams({"teams": teams})
    by = {x["team"]: x for x in r["teams"]}
    check("import: a dry run by default changes nothing", r["dryRun"] and by[7]["result"] == "would create"
          and acc.clans.clan_by_tag("ISN") is None)
    check("import: members with accounts listed, the rest named back", by[7]["members"] == ["Mateone", "Matetwo"]
          and by[7]["noAccount"] == ["99999"])
    check("import: no captain account, skipped", by[8]["result"] == "skipped" and "account" in by[8]["why"])
    check("import: a taken name is skipped with the reason", by[9]["result"] == "skipped")
    check("import: a member already in a clan stays where they are", by[10]["inClan"] == [alpha.id.replace("acct", "d")])
    r = acc.clans.import_teams({"teams": teams, "dry_run": False})
    by = {x["team"]: x for x in r["teams"]}
    isn = acc.clans.clan_by_tag("ISN")
    roles = {m["account"]: m["role"] for m in acc.store.all("SELECT account, role FROM cl_members WHERE clan=?", (isn["id"],))}
    check("import: the clan is made with the captain leading and the members in",
          by[7]["result"] == "created" and roles == {cap1.id: "leader", mate1.id: "member", mate2.id: "member"})
    check("import: the creation bar does not apply", by[10]["result"] == "created")
    aud = acc.store.one("SELECT * FROM cl_audit WHERE clan=? AND action='import'", (isn["id"],))
    check("import: the ladder record is kept in the audit log", aud and '"wins": 6' in aud["detail"] and '"rating": 1234.5' in aud["detail"])
    check("import: a second run does nothing", acc.clans.import_teams({"teams": teams, "dry_run": False})["teams"][0]["result"] == "done")
    for t in ("ISN", "FRA"):
        acc.clans.staff_act({"action": "disband", "clan": acc.clans.clan_by_tag(t)["id"], "by": "mod"})
    # no limit on clan size; the officer limit grows with the clan
    check("officer limit: 5 up to 50 members, one more per 10 past that",
          [C.officer_limit(n) for n in (0, 30, 50, 59, 60, 120, 1000)] == [5, 5, 5, 5, 6, 12, 100])
    with acc.store.tx() as db:
        for i in range(40):
            acc.clans._add_member(db, hid, "acct-bulk-%02d" % i, "member")
    big = acc.store.one("SELECT COUNT(*) n FROM cl_members WHERE clan=?", (hid,))["n"]
    check("a clan grows past 30 members", big >= 40)
    acc.cfg["clans"]["max_members"] = big
    try:
        with acc.store.tx() as db:
            acc.clans._add_member(db, hid, "acct-bulk-over", "member")
        capped = False
    except A.ApiError as e:
        capped = e.status == 409
    check("clans.max_members still sets a limit when staff want one", capped)
    del acc.cfg["clans"]["max_members"]
    acc.store.x("DELETE FROM cl_members WHERE account LIKE 'acct-bulk-%'")
    lst = acc.clans.staff_list()
    check("staff list", {c["tag"] for c in lst["clans"]} >= {"NOWL", "HWK"})
    check("staff clan view has audit", len(acc.clans.staff_clan(hid)["audit"]) > 0)

    # ---- leader leaves: lead passes to the officer
    alpha.do("leave")
    r = charlie.do("view")
    check("leader leaves: officer leads", r["clan"]["role"] == "leader")
    check("one leader", [m["role"] for m in r["clan"]["roster"]].count("leader") == 1)
    # handover and kick
    charlie.do("invite", who="Alpha")
    clock.t += 1
    alpha.do("accept_invite", clan="NOWL")
    r = charlie.do("handover", member=alpha.pid)
    check("handover", r["clan"]["role"] == "officer" and [m["role"] for m in r["clan"]["roster"]].count("leader") == 1)
    r = alpha.do("kick", member=charlie.pid)
    check("leader kicks officer", len(r["clan"]["roster"]) == 1)

    # ---- inactive leader passes on
    alpha.do("invite", who="Delta")
    delta.do("accept_invite", clan="NOWL")
    acc.store.x("UPDATE accounts SET last_active=? WHERE id=?", (clock.t - 31 * DAY, alpha.id))
    acc.store.x("UPDATE accounts SET last_active=? WHERE id=?", (clock.t, delta.id))
    acc.store.x("UPDATE accounts SET last_active=? WHERE id=?", (clock.t - 31 * DAY, delta.id))
    acc.tidy()
    check("idle leader stays when nobody active can take over", alpha.do("view")["clan"]["role"] == "leader")
    acc.store.x("UPDATE accounts SET last_active=? WHERE id=?", (clock.t, delta.id))
    acc.tidy()
    check("idle leader: lead passes on", delta.do("view")["clan"]["role"] == "leader")

    # ---- bans
    acc.store.x("INSERT INTO bans(kind, discord_hash, account, kids, created) VALUES('ban', ?, ?, '', ?)",
                (acc.discord_hash("x"), delta.id, int(time.time())))
    check("banned account cannot act", err(delta.do("edit", region="EU"), 403))
    acc.dirty.set()
    acc.push()
    txt = (out_dir / "clans.txt").read_text()
    check("banned member not in clans.txt", A.key_tag(delta.kid) not in txt)
    check("banned account may still leave", delta.do("leave").get("clan") is None)
    check("lead passed again", alpha.do("view")["clan"]["role"] == "leader")

    # ---- disband
    check("disband needs the name", err(alpha.do("disband", confirm="wrong"), 400))
    r = alpha.do("disband", confirm="night owls")
    check("disband", r["clan"] is None and acc.clans.clan_by_tag("NOWL") is None)
    check("disbanded name held 30 days", err(charlie.do("create", name="Night Owls", tag="NO3"), 400))
    clock.t += 31 * DAY
    acc.tidy()
    acc.store.x("UPDATE accounts SET matches=20 WHERE id=?", (charlie.id,))
    r = charlie.do("create", name="Night Owls", tag="NO3")
    check("name free after the hold", r.get("clan") and r["clan"]["name"] == "Night Owls")

    # ---- export, delete
    ex = acc.export(acc.account(charlie.id))
    check("export has the clan", ex["clan"]["membership"]["clan"] == "NO3")
    acc.delete(acc.account(charlie.id))
    check("deleting the only member disbands", acc.clans.clan_by_tag("NO3") is None)
    check("audit no longer names a deleted account",
          not acc.store.one("SELECT 1 FROM cl_audit WHERE actor=? OR detail LIKE ?", (charlie.id, "%" + charlie.pid + "%")))

    # ---- directory
    d = acc.clans.directory()
    check("directory lists live clans", [c["tag"] for c in d["clans"]] == ["HWK"])
    check("directory search", acc.clans.directory(q="hawk")["clans"] and not acc.clans.directory(q="zzz")["clans"])

    # ---- rosters for the stats service (clan page numbers)
    ro = acc.clans.stats_rosters()
    live = acc.store.all("SELECT m.account, m.joined, a.name, a.visibility FROM cl_members m JOIN cl_clans c ON c.id=m.clan "
                         "JOIN accounts a ON a.id=m.account WHERE c.disbanded IS NULL")
    check("rosters: live clans only", [c["tag"] for c in ro] == ["HWK"])
    check("rosters: every member by stats id and join time",
          sorted((m["id"], m["joined"]) for c in ro for m in c["members"]) == sorted((acc.clans.pid(r["account"]), r["joined"]) for r in live))
    check("rosters: public member named", ro[0]["members"][0]["name"] == "Bravo")
    acc.store.x("UPDATE accounts SET visibility='hidden' WHERE id=?", (bravo.id,))
    check("rosters: hidden profile is not named", acc.clans.stats_rosters()[0]["members"][0]["name"] is None)
    acc.store.x("UPDATE accounts SET visibility='public' WHERE id=?", (bravo.id,))

    # ---- Discord
    r = acc.clans.for_discord("d%d" % int(echo.id[4:]), "view", {})
    check("bot acts for a Discord user", "clan" in r)
    try:
        acc.clans.for_discord("nobody", "view", {})
        check("bot: no account", False)
    except A.ApiError as e:
        check("bot: no account", e.status == 409)

    # ---- staff: an official clan without the player requirements (Gianni, 3 Dec)
    boss = Player(acc, "Boss", matches=0)
    acc.store.x("UPDATE keys SET retired=1 WHERE account=?", (boss.id,))                # no linked PC, no matches
    joe = Player(acc, "Joe", matches=0)
    check("not staff: requirements apply", err(joe.do("create", name="Joe Squad", tag="JOE"), 409))
    acc.cfg["team"] = {boss.acc.account(boss.id)["discord_id"]: "Founder"}
    check("staff are told they may start one", boss.do("view").get("canCreate") is True)
    r = boss.do("create", name="Team Terminus", tag="TT", recruit="invite")
    check("staff start a clan with no PC, no matches and a reserved name and tag", "error" not in r and boss.do("view")["clan"]["tag"] == "TT")
    tt = acc.store.one("SELECT id FROM cl_clans WHERE tag='TT'")["id"]
    check("the staff creation is in the audit log",
          json.loads(acc.store.one("SELECT detail FROM cl_audit WHERE clan=? AND action='create'", (tt,))["detail"]).get("staff") is True)
    boss.do("leave")
    clock.t += 1
    check("abusive names are still refused for staff", err(boss.do("create", name="Hitler Youth", tag="HY"), 400))
    check("no 30-day wait for staff", "error" not in boss.do("create", name="Terminus Staff", tag="TTS"))
    check("a player who is not staff cannot use the reserved words", err(Player(acc, "Boss2").do("create", name="Terminus Two", tag="TT2"), 400))
    acc.cfg["team"] = {}
    acc.cfg["clans"]["staff"] = [acc.account(joe.id)["discord_id"]]
    check("clans.staff in the config also counts", "error" not in joe.do("create", name="TT Officials", tag="TTO"))
    acc.cfg["clans"]["staff"] = []
    other = Player(acc, "Other")
    check("players still cannot take the reserved words", err(other.do("create", name="Terminus Fans", tag="TTF"), 400))

    # ---- HTTP
    srv = ThreadingHTTPServer(("127.0.0.1", 0), A.make_handler(acc))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1])
    c.request("GET", "/api/account/clans.json")
    res = c.getresponse()
    data = json.loads(res.read())
    check("GET clans.json", res.status == 200 and data["clans"][0]["tag"] == "HWK")
    c.request("GET", "/api/account/clan.json?tag=hwk")
    res = c.getresponse()
    check("GET clan.json", res.status == 200 and json.loads(res.read())["tag"] == "HWK")
    Player.ms += 11
    body = {"public": bravo.public, "t": str(Player.ms), "action": "view", "args": ""}
    body["signature"] = bravo.key.sign(C.message(body)).hex()
    c.request("POST", "/api/account/clans", json.dumps(body), {"Content-Type": "application/json"})
    res = c.getresponse()
    check("POST clans from the launcher (no Origin)", res.status == 200 and json.loads(res.read())["clan"]["tag"] == "HWK")
    c.request("POST", "/api/account/clan/act", json.dumps({"action": "view"}),
              {"Content-Type": "application/json", "Origin": "https://evil.example"})
    res = c.getresponse()
    res.read()
    check("website action from another site refused", res.status == 403)
    c.request("POST", "/api/account/clan/act", json.dumps({"action": "view"}), {"Content-Type": "application/json"})
    res = c.getresponse()
    res.read()
    check("website action needs sign-in", res.status == 401)
    srv.shutdown()
    bad = [n for n, ok in checks if not ok]
    print("%d checks, %d failed" % (len(checks), len(bad)))
    return 1 if bad else 0


def owl_id(acc):
    return acc.store.one("SELECT id FROM cl_clans WHERE tag='OWL'")["id"]


if __name__ == "__main__":
    sys.exit(main())
