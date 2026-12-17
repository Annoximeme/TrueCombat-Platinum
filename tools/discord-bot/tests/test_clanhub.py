"""Bot 1.6.0: /clan is a window onto the account clans, and the old teams move over once."""

import asyncio
import importlib
import os
import pathlib
import sys
import tempfile
import threading
import time
import types

import aiohttp
import pytest
from test_flows import FakeBot, make_cfg

from tcpbot.bot import UserFacingError
from tcpbot.cogs import clanhub, clans
from tcpbot.sources import AccountsAPI

H = "ab" * 32


def test_clan_card_logo_roster_and_escaping():
    cfg = make_cfg(clans={"media_url": "https://media.hardcovergame.com/clan/"})
    roster = [{"name": "P%d" % i, "role": "member"} for i in range(25)]
    e = clanhub.clan_card(cfg, {"tag": "NRV", "name": "Nerve *Unit*", "colour": 4, "logo": H, "members": 40, "roster": roster,
                                "region": "EU", "recruit": "apply", "created": 1700000000})
    assert e.title == "[NRV] Nerve \\*Unit\\*" and e.colour.value == clanhub.COLOURS[4]
    assert e.thumbnail.url == "https://media.hardcovergame.com/clan/%s-128.png" % H
    fields = {f.name: f.value for f in e.fields}
    assert fields["Members"] == "40" and "and 20 more" in fields["Roster"] and fields["Recruiting"] == "Taking applications"
    for bad in ("AB" * 32, H[:-1], "../x", None, 7):
        assert clanhub.logo_url(cfg, {"logo": bad}) is None
    hidden = clanhub.clan_card(cfg, {"tag": "NRV", "name": "Clan under review", "showTag": False, "colour": 99})
    assert hidden.title == "Clan under review" and hidden.colour.value == clanhub.COLOURS[0] and not hidden.thumbnail.url


def test_closed_teams_take_no_new_players():
    bot = FakeBot(make_cfg(teams={"closed": True}), {})
    cog = clans.Clans(bot)
    with pytest.raises(UserFacingError, match="clans"):
        cog.open_teams()


# ---------------------------------------------------------------- against the real account service, when it is here
def _accounts_module():
    here = os.environ.get("TCP_ACCOUNTS_DIR") or str(pathlib.Path(__file__).resolve().parents[2] / "accounts")
    if not (pathlib.Path(here) / "tcp_clans.py").exists():
        return None
    sys.path.insert(0, here)
    try:
        A = importlib.import_module("tcp_accounts")
    except ImportError:
        return None
    return A if hasattr(importlib.import_module("tcp_clans").Clans, "import_teams") else None


class Resp:
    def __init__(self):
        self.ephemeral = None

    async def defer(self, ephemeral=False, thinking=False):
        self.ephemeral = ephemeral


class Followup:
    def __init__(self):
        self.sent = []

    async def send(self, content=None, embed=None, ephemeral=False, **kw):
        self.sent.append((embed, ephemeral))


def person(uid, inbox=None):
    async def send(embed=None, **kw):
        if inbox is None:
            raise clanhub.discord.Forbidden(types.SimpleNamespace(status=403, reason="closed"), "DMs closed")
        inbox.append((uid, embed))
    return types.SimpleNamespace(id=uid, display_name="U%d" % uid, mention="<@%d>" % uid, send=send)


def inter(uid):
    return types.SimpleNamespace(user=person(uid), response=Resp(), followup=Followup())


def test_clan_commands_and_migration_against_the_account_service():
    A = _accounts_module()
    if A is None:
        pytest.skip("accounts 1.6.0+ with the team import is not in this checkout")
    from http.server import ThreadingHTTPServer
    acc = A.Accounts({"data_dir": tempfile.mkdtemp(), "internal_token": "itok", "clans": {"enabled": True}})
    t = int(time.time())
    for i, (discord_id, name) in enumerate((("111", "Captain"), ("222", "Mate"), ("444", "Newbie"))):
        aid = "acct%d" % i
        acc.store.x("INSERT INTO accounts(id, discord_id, name, skeleton, created, name_changed, last_active, matches, visibility) "
                    "VALUES(?,?,?,?,?,?,?,?,?)", (aid, discord_id, name, A.skeleton(name), t, t, t, 20, "public"))
        acc.store.x("INSERT INTO names(skeleton, account, display) VALUES(?,?,?)", (A.skeleton(name), aid, name))
    lg = acc.clans.logos                                       # an approved logo, without running the image worker
    lg.enabled, lg.collect, lg.public_logo = (lambda: True), (lambda: 0), (lambda c: H)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), A.make_handler(acc))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    inbox = []

    async def go():
        async with aiohttp.ClientSession() as s:
            bot = FakeBot(make_cfg(), {})
            bot.accounts = AccountsAPI(s, "http://127.0.0.1:%d" % srv.server_address[1], "itok")
            bot.get_user = lambda uid: person(uid, inbox) if uid == 333 else None
            tid = bot.store.team_create("Iron Saints", "ISN", 111)
            bot.store.team_join(tid, 222)
            bot.store.team_join(tid, 333)                     # no account
            bot.store.team_update(tid, rating=1100.0, wins=3)
            cog = clanhub.ClanHub(bot)
            out = {}

            it = inter(1)
            await cog.migrate.callback(cog, it, False)
            out["dry"] = it.followup.sent[0][0].description
            out["dry_clan"] = acc.clans.clan_by_tag("ISN")
            it = inter(1)
            await cog.migrate.callback(cog, it, True)
            out["applied"] = it.followup.sent[0][0].description
            it = inter(5)
            await cog.info.callback(cog, it, "isn")
            out["card"] = it.followup.sent[0][0]
            it = inter(222)
            await cog.info.callback(cog, it, None)
            out["mine"] = it.followup.sent[0]
            it = inter(111)
            await cog.invite.callback(cog, it, person(444, inbox))
            out["invited"] = it.followup.sent[0][0].description
            it = inter(444)
            await cog.join.callback(cog, it, "ISN")
            out["joined"] = it.followup.sent[0][0].description
            try:
                await cog.leave.callback(cog, inter(444), "NOPE")
                out["wrong_confirm"] = None
            except UserFacingError as e:
                out["wrong_confirm"] = str(e)
            await cog.leave.callback(cog, inter(444), "[isn]")
            try:
                await cog.invite.callback(cog, inter(222), person(444, inbox))
                out["member_invite"] = None
            except UserFacingError as e:
                out["member_invite"] = str(e)
            try:
                await cog.info.callback(cog, inter(5), "ZZZ")
                out["missing"] = None
            except UserFacingError as e:
                out["missing"] = str(e)
            it = inter(5)
            await cog.list_.callback(cog, it, "iron")
            out["list"] = it.followup.sent[0][0].description
            return out

    try:
        out = asyncio.run(go())
    finally:
        srv.shutdown()
    assert "1 would create" in out["dry"] and out["dry_clan"] is None
    assert "1 created" in out["applied"] and "Told 1 member" in out["applied"]
    assert any(uid == 333 and "30 days" in e.description for uid, e in inbox)
    card = out["card"]
    assert card.title == "[ISN] Iron Saints" and card.thumbnail.url.endswith("%s-128.png" % H)
    assert "Captain · Leader" in {f.name: f.value for f in card.fields}["Roster"]
    mine, ephemeral = out["mine"]
    assert ephemeral and {f.name: f.value for f in mine.fields}["Your role"] == "Member"
    assert "invited to **[ISN]**" in out["invited"] and any(uid == 444 for uid, _ in inbox)
    assert "You're in **[ISN] Iron Saints**" in out["joined"]
    assert out["wrong_confirm"] and "ISN" in out["wrong_confirm"]
    assert acc.store.one("SELECT COUNT(*) n FROM cl_members")["n"] == 2
    assert out["member_invite"] and "officer" in out["member_invite"].lower()
    assert out["missing"] and "ZZZ" in out["missing"]
    assert "Iron Saints" in out["list"]


def test_roster_rows_never_end_bare():
    e = clanhub.clan_card(make_cfg(), {"tag": "NRV", "name": "", "roster": [{"name": "", "role": "chief"}]})
    roster = {f.name: f.value for f in e.fields}["Roster"]
    assert e.title == "[NRV] Clan" and roster == "Member · Member"


def test_clan_card_shows_the_record_from_verified_matches():
    cfg = make_cfg()
    st = {"together": {"all": 24, "d30": 14, "wins": 15}, "rating": {"mean": 1184},
          "recent": [{"id": "00000000000003e8", "ended": "2026-12-03T20:11:00Z", "map": "obj_hamlet", "mode": "Objective", "won": True,
                      "members": [{"id": None, "name": None}]},
                     {"id": "bad id](x)", "ended": "2026-12-02T20:11:00Z", "map": "obj_depot", "mode": "Team *elimination*", "won": False}]}
    f = {x.name: x.value for x in clanhub.clan_card(cfg, {"tag": "OWL", "name": "Night Owls"}, stats=st).fields}
    assert f["Record"] == "**24** matches together · **14** in the last 30 days · **63%** won · average member rating **1,184**"
    rec = f["Recent"].split("\n")
    assert rec[0] == "🟢 Win [Hamlet · Objective](%s/match?id=00000000000003e8) · <t:1796328660:d>" % cfg.site
    assert rec[1].startswith("⚫ Loss Depot · ") and "](x)" not in rec[1] and "*elimination*" not in rec[1]
    few = {x.name: x.value for x in clanhub.clan_card(cfg, {"tag": "OWL", "name": "N"}, stats={"together": {"all": 2}}).fields}
    assert few["Record"] == "No matches together yet." and "Recent" not in few
    none = {x.name for x in clanhub.clan_card(cfg, {"tag": "OWL", "name": "N"}, stats=None).fields}
    assert "Record" not in none and "Recent" not in none


def test_clan_record_is_optional_when_stats_are_away():
    from tcpbot.sources import StatsUnavailable

    class Down:
        async def clan(self, tag):
            raise StatsUnavailable()

    class Up:
        async def clan(self, tag):
            return {"together": {"all": 5}, "tag": tag}

    class Bot:
        cfg = make_cfg()
        stats = Down()

    cog = clanhub.ClanHub(Bot())
    assert asyncio.run(cog._record("OWL")) is None
    Bot.stats = Up()
    assert asyncio.run(cog._record("OWL"))["tag"] == "OWL"
    Bot.stats = None
    assert asyncio.run(cog._record("OWL")) is None


def test_lfc_cards():
    cfg = make_cfg()
    e = clanhub.lfc_card(cfg, {"problem": "Make your profile public to list yourself."})
    assert e.description == "Make your profile public to list yourself." and not e.fields
    e = clanhub.lfc_card(cfg, {"listing": None, "problem": "", "clans": [{"tag": "OWL", "name": "Night Owls", "score": 91, "recruit": "apply"}]})
    assert "not listed" in e.description and "account#lfc" in e.description
    assert {f.name: f.value for f in e.fields}["Clans for you"].startswith("**91%** [[OWL] Night Owls](")
    li = {"active": True, "expires": 1800000000, "region": "EU", "langs": ["nl", "en"], "slots": ["wd_evening", "we_afternoon", "bogus"],
          "note": "Calm *player*", "noteHidden": False}
    e = clanhub.lfc_card(cfg, {"listing": li, "problem": "", "clans": []})
    f = {x.name: x.value for x in e.fields}
    assert "<t:1800000000:D>" in e.description and f["Region"] == "Europe" and f["Languages"] == "Dutch, English"
    assert f["Plays"] == "Weekday evenings, weekend afternoons" and "*player*" not in f["Note"]
    e = clanhub.lfc_card(cfg, {"listing": dict(li, active=False, noteHidden=True), "problem": ""})
    assert "/lfc renew" in e.description and "Note" not in {x.name for x in e.fields}
    b = clanhub.lfc_browse_card(cfg, {"listing": None})
    assert "leader and officers" in b.description
    fc = {"tag": "OWL", "invitesLeft": 18, "players": [{"name": "Scout One", "score": 95, "region": "EU", "langs": ["en"], "rating": 1210,
                                                         "note": "Evenings", "invited": True}]}
    b = clanhub.lfc_browse_card(cfg, {"forClan": fc})
    assert b.title == "Suggested players for [OWL]" and "**95%** [Scout One](" in b.description and "player?u=Scout%20One" in b.description
    assert "rating 1,210" in b.description and "invited" in b.description and "> Evenings" in b.description and "18 invites" in b.footer.text
    assert "Nobody" in clanhub.lfc_browse_card(cfg, {"forClan": dict(fc, players=[])}).description


def test_lfc_commands_call_the_account_service():
    calls = []

    class Api:
        ready = True

        async def clan_act(self, uid, action, args):
            calls.append((uid, action, args))
            return {"listing": {"active": True, "expires": 1800000000, "region": "EU"}, "problem": ""}

    class Bot:
        cfg = make_cfg()
        accounts = Api()

    Bot.cfg["clans"]["enabled"] = True
    cog = clanhub.ClanHub(Bot())

    class Resp:
        async def defer(self, **k):
            pass

    class Follow:
        def __init__(self):
            self.sent = []

        async def send(self, **k):
            self.sent.append(k)

    class Inter:
        def __init__(self):
            self.user = types.SimpleNamespace(id=42)
            self.response = Resp()
            self.followup = Follow()

    for cmd, want in ((cog.lfc_status, {}), (cog.lfc_renew, {"action": "renew"}), (cog.lfc_end, {"action": "end"}), (cog.lfc_browse, {})):
        it = Inter()
        asyncio.run(cmd.callback(cog, it))
        assert calls[-1] == (42, "lfc", want) and it.followup.sent[0]["ephemeral"] is True
