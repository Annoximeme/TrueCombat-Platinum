#!/usr/bin/env python3
"""View your clan as a visitor (accounts 1.9.1).  python3 test_clan_public_view.py
GET clan.json?tag=X&as=public is the signed-out answer for anyone, members included."""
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
from test_clans import Clock, Player  # noqa: E402

checks = []
CARD = {"tag", "showTag", "name", "colour", "emblem", "logo", "region", "lang", "recruit", "members", "created", "frozen"}
ROW = {"name", "pid", "role", "joined"}


def check(name, ok, detail=""):
    checks.append(bool(ok))
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "\n     " + str(detail)[:600]))


class Web:
    def __init__(self, port):
        self.port = port

    def get(self, path, sid=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request("GET", path, headers={"Cookie": "tcpacct=" + sid} if sid else {})
        r = c.getresponse()
        body = r.read()
        c.close()
        try:
            data = json.loads(body)
        except ValueError:
            data = None
        return r.status, data, {k.lower(): v for k, v in r.getheaders()}


def main():
    tmp = tempfile.mkdtemp()
    acc = A.Accounts({"data_dir": tmp, "clans": {"enabled": True}, "reserved_dirs": [str(pathlib.Path(tmp) / "srv")]})
    clock = Clock()
    acc.clans.now = acc.clans.events.now = acc.clans.lfc.now = clock
    srv = ThreadingHTTPServer(("127.0.0.1", 0), A.make_handler(acc))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    web = Web(srv.server_address[1])

    def session(p):
        return acc.new_session(acc.account(p.id)["discord_id"], p.name, "", "203.0.113.9")

    # a clan with every role, public and private members
    lead = Player(acc, "Lantern")
    lead.do("create", name="Night Owls", tag="OWL", region="EU", lang="en", recruit="apply", description="We play nights.")
    off, mem, rec = Player(acc, "Officer One"), Player(acc, "Quiet Member", visibility="hidden"), Player(acc, "Rookie Recruit")
    owl = acc.store.one("SELECT id FROM cl_clans WHERE tag='OWL'")["id"]
    for p, role in ((off, "officer"), (mem, "member"), (rec, "recruit")):
        acc.store.x("INSERT INTO cl_members(clan, account, role, joined, eligible_from) VALUES(?,?,?,?,?)",
                    (owl, p.id, role, clock.t, clock.t + 86400))
    other = Player(acc, "Elsewhere")
    other.do("create", name="Day Hawks", tag="HWK", region="EU", lang="en", recruit="open")
    invited, applicant, banned = Player(acc, "Invited One"), Player(acc, "Applicant One"), Player(acc, "Banned One")
    lead.do("invite", who=invited.pid)
    applicant.do("apply", clan="OWL", note="hello")
    acc.store.x("INSERT INTO bans(kind, discord_hash, account, kids, created) VALUES('ban', ?, ?, '', ?)",
                (acc.discord_hash("b"), banned.id, clock.t))
    viewers = {"leader": lead, "officer": off, "member (private profile)": mem, "recruit": rec, "member of another clan": other,
               "invited": invited, "applicant": applicant, "banned": banned}
    sids = {k: session(p) for k, p in viewers.items()}

    def anon():
        st, d, h = web.get("/api/account/clan.json?tag=owl")
        return d

    def as_public(sid=None):
        st, d, h = web.get("/api/account/clan.json?tag=owl&as=public", sid)
        return st, d, h

    states = [
        ("normal", ""),
        ("name under review", "name"), ("tag under review", "tag"), ("description under review", "description"),
        ("emblem under review", "emblem"), ("everything under review", "description,emblem,name,tag"),
        ("hidden by reports", "description,description:report"),
    ]
    for label, hidden in states:
        acc.store.x("UPDATE cl_clans SET hidden=? WHERE id=?", (hidden, owl))
        want = anon()
        for who, sid in sids.items():
            st, got, h = as_public(sid)
            got = dict(got or {})
            ok = st == 200 and got.pop("as", None) == "public" and got == want
            check("%s: %s sees the visitor page" % (label, who), ok, (st, got, want))
        st, got, h = as_public()
        got = dict(got or {})
        check("%s: as=public signed out equals signed out" % label, st == 200 and got.pop("as", None) == "public" and got == want)
    acc.store.x("UPDATE cl_clans SET hidden='' WHERE id=?", (owl,))

    for state in ("frozen",):
        acc.store.x("UPDATE cl_clans SET state=? WHERE id=?", (state, owl))
        st, got, h = as_public(sids["leader"])
        check("frozen clan: preview says frozen like a visitor", got.get("frozen") is True and {k: v for k, v in got.items() if k != "as"} == anon())
        acc.store.x("UPDATE cl_clans SET state='active' WHERE id=?", (owl,))
    for recruit in ("open", "invite", "apply"):
        acc.store.x("UPDATE cl_clans SET recruit=? WHERE id=?", (recruit, owl))
        st, got, h = as_public(sids["officer"])
        check("recruiting %s: preview equals visitor" % recruit, {k: v for k, v in got.items() if k != "as"} == anon())

    # what a member gets without as=public is still the member answer
    st, member_view, h = web.get("/api/account/clan.json?tag=owl", sids["leader"])
    names = [r["name"] for r in member_view["roster"]]
    check("without as=public a member still sees a private member's name", "Quiet Member" in names, names)
    st, pv, h = as_public(sids["leader"])
    names = [r["name"] for r in pv["roster"]]
    check("in the preview the private member is a Private member", "Quiet Member" not in names and "Private member" in names, names)
    priv = [r for r in pv["roster"] if r["name"] == "Private member"][0]
    check("the private row has no player id", priv["pid"] is None)
    st, pv, h = as_public(sids["member (private profile)"])
    check("a private member previewing sees themself as a Private member",
          "Quiet Member" not in [r["name"] for r in pv["roster"]])

    # nothing member-only can appear
    st, pv, h = as_public(sids["leader"])
    check("allowed keys only: card, description, roster, as", set(pv) <= CARD | {"description", "roster", "as"}, sorted(set(pv) - CARD))
    check("allowed row keys only", all(set(r) <= ROW for r in pv["roster"]), [sorted(r) for r in pv["roster"]])
    flat = json.dumps(pv)
    check("no member-only field anywhere", not any(k in flat for k in ('"eligible', '"underReview"', '"logoReview"', '"applications"',
                                                                         '"invitesOut"', '"nameChangeIn"', '"you"')))
    st, anon_d, h = web.get("/api/account/clan.json?tag=owl")
    check("the signed-out answer follows the same key rules", set(anon_d) <= CARD | {"description", "roster"}
          and all(set(r) <= ROW for r in anon_d["roster"]))

    # headers, errors
    st, d, h = as_public(sids["leader"])
    check("as=public is cacheable for everyone", h.get("cache-control") == "public, max-age=30" and "vary" not in h, h)
    st, d, h = web.get("/api/account/clan.json?tag=owl", sids["leader"])
    check("the member answer is private and varies by cookie", h.get("cache-control") == "private, max-age=30" and h.get("vary") == "Cookie", h)
    st, d, h = web.get("/api/account/clan.json?tag=owl&as=member", sids["leader"])
    check("as takes only public: 400", st == 400, (st, d))
    st, d, h = web.get("/api/account/clan.json?tag=NONE&as=public")
    check("an unknown clan is 404 with as=public", st == 404)
    st, d, h = web.get("/api/account/clan.json?tag=NONE")
    check("and 404 without", st == 404)

    # rate limit: 300 a 10 minutes per address, then 429
    acc.rate.clear()
    codes = [web.get("/api/account/clan.json?tag=owl&as=public")[0] for _ in range(300)]
    check("300 reads in 10 minutes are fine", set(codes) == {200}, set(codes))
    check("the 301st is 429", web.get("/api/account/clan.json?tag=owl&as=public")[0] == 429)
    acc.rate.clear()
    check("it resets", web.get("/api/account/clan.json?tag=owl&as=public")[0] == 200)

    srv.shutdown()
    print("%d checks, %d failed" % (len(checks), checks.count(False)))
    return 1 if False in checks else 0


if __name__ == "__main__":
    sys.exit(main())
