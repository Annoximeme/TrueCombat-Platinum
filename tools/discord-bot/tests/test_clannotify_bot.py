"""Bot 1.7.0: clan notifications by DM (accounts 1.8.0)."""

import asyncio

import discord
from test_flows import FakeBot, make_cfg

from tcpbot.cogs import clannotify as cn
from tcpbot.sources import AccountsUnavailable

OWL = {"tag": "OWL", "showTag": True, "name": "Night *Owls*", "colour": 3, "gone": False}


class User:
    def __init__(self, mode="ok"):
        self.got, self.mode = [], mode

    async def send(self, embed=None, view=None, **kw):
        if self.mode == "closed":
            raise discord.Forbidden(type("R", (), {"status": 403, "reason": "x"})(), "closed")
        if self.mode == "flaky":
            raise discord.HTTPException(type("R", (), {"status": 500, "reason": "x"})(), "boom")
        self.got.append((embed, view))


class Acc:
    ready = True

    def __init__(self, players):
        self.players, self.acks, self.down = players, [], False

    async def clan_dm_batch(self):
        if self.down:
            raise AccountsUnavailable("down")
        return {"players": self.players, "site": "https://hardcovergame.com"}

    async def clan_dm_sent(self, sent, closed):
        self.acks.append((sent, closed))
        return {"ok": True}


def ev(i, kind, **kw):
    return dict({"id": i, "kind": kind, "at": 1700000000 + i, "read": False, "data": {}, "clan": OWL}, **kw)


def make(players, users):
    bot = FakeBot(make_cfg(), {})
    bot.accounts = Acc(players)
    bot.get_user = lambda uid: users.get(int(uid))
    return bot, cn.ClanNotify(bot)


def test_a_burst_is_one_dm_with_one_button():
    users = {11: User()}
    apps = [ev(i, "application", who={"name": "P%d" % i, "pid": None, "you": False}) for i in (1, 2, 3)]
    bot, cog = make([{"discord": "11", "name": "Lead", "events": apps}], users)
    assert asyncio.run(cog.run_once()) == (3, 0)
    (em, view), = users[11].got
    assert em.title == "3 new applications to [OWL] Night \\*Owls\\*"
    assert em.description.count("applied to join") == 3
    assert [b.url for b in view.children] == ["https://hardcovergame.com/clans?tag=OWL"] and view.children[0].label == "Review applications"
    assert bot.accounts.acks == [([1, 2, 3], [])]


def test_closed_dms_are_reported_and_other_failures_are_not_marked():
    users = {11: User("closed"), 12: User("flaky"), 13: User()}
    bot, cog = make([{"discord": "11", "events": [ev(1, "invite")]}, {"discord": "12", "events": [ev(2, "invite")]},
                     {"discord": "13", "events": [ev(3, "invite")]}], users)
    assert asyncio.run(cog.run_once()) == (1, 1)
    assert bot.accounts.acks == [([3], ["11"])]                     # 12 stays pending
    users[12].mode = "ok"
    bot.accounts.players = [{"discord": "12", "events": [ev(2, "invite")]}]
    assert asyncio.run(cog.run_once()) == (0, 0)                     # ...and waits 10 minutes, no retry storm
    cog.wait.clear()
    assert asyncio.run(cog.run_once()) == (1, 0)


def test_wording_for_every_kind_and_privacy():
    s = cn.line
    assert s(ev(1, "role", data={"change": "removed"})) == "You were removed from **[OWL] Night \\*Owls\\***."
    assert "by" not in s(ev(1, "role", data={"change": "removed"}))
    assert s(ev(1, "leader", who={"name": "Me", "you": True})).startswith("You're now the leader")
    assert s(ev(1, "member_left", data={"why": "left"}, who=None)).startswith("**A former member** left")
    assert "Night" not in s(ev(1, "invite", clan={"tag": "X", "showTag": False, "name": "Clan under review"}))
    assert s(ev(1, "logo", data={"decision": "rejected", "reason": "It contains sexual content."})).endswith("wasn't approved. It contains sexual content.")
    assert s(ev(1, "hidden", data={"field": "description", "hidden": True})).startswith("Reports hid the description")
    for k in ("invite", "invite_answer", "application", "application_answer", "member_joined", "member_left", "role", "leader",
              "disbanded", "logo", "hidden", "recruit_done"):
        assert s(ev(1, k)), k
    assert cn.link("https://x", ev(1, "logo"))[1] == "https://x/clan-logo"
    assert cn.link("https://x", ev(1, "disbanded"))[1] == "https://x/clans"


def test_accounts_down_and_unknown_users_send_nothing():
    users = {}
    bot, cog = make([{"discord": "99", "events": [ev(1, "invite")]}, {"discord": "not-a-number", "events": [ev(2, "invite")]}], users)

    async def nobody(uid):
        raise discord.NotFound(type("R", (), {"status": 404, "reason": "x"})(), "gone")
    bot.fetch_user = nobody
    assert asyncio.run(cog.run_once()) == (0, 0) and bot.accounts.acks == []
    bot.accounts.down = True
    asyncio.run(cog.poll.coro(cog))                                  # logged, never raised


def test_against_the_real_account_service():
    """The batch the accounts service really hands out reads well and acknowledges cleanly."""
    import os
    import pathlib
    import sys
    import tempfile

    import pytest
    here = os.environ.get("TCP_ACCOUNTS_DIR") or str(pathlib.Path(__file__).resolve().parents[2] / "accounts")
    if not (pathlib.Path(here) / "tcp_clan_events.py").exists():
        pytest.skip("accounts 1.8.0 is not in this checkout")
    sys.path.insert(0, here)
    import tcp_accounts as A
    acc = A.Accounts({"data_dir": tempfile.mkdtemp(), "clans": {"enabled": True}})
    t = acc.clans.now()
    for i, (aid, name) in enumerate((("a1", "Lead"), ("a2", "Rookie"))):
        acc.store.x("INSERT INTO accounts(id, discord_id, name, skeleton, created, name_changed, last_active, matches, visibility) "
                    "VALUES(?,?,?,?,?,?,?,?,?)", (aid, str(1000 + i), name, A.skeleton(name), t, t, t, 20, "public"))
        acc.store.x("INSERT INTO names(skeleton, account, display) VALUES(?,?,?)", (A.skeleton(name), aid, name))
        acc.store.x("INSERT INTO keys(kid, account, public, label, linked) VALUES(?,?,?,?,?)", ("k%d" % i, aid, "00" * 32, "PC", t))
    acc.clans.act("a1", "create", {"name": "Night Owls", "tag": "OWL", "recruit": "apply"})
    acc.clans.act("a2", "apply", {"clan": "OWL", "note": "hi"})
    batch = acc.clans.events.dm_batch()
    (p,) = batch["players"]
    assert p["discord"] == "1000"
    em, view = cn.dm_embed(batch["site"], p["events"])
    assert em.description == "**Rookie** applied to join **[OWL] Night Owls**." and view.children[0].url.endswith("/clans?tag=OWL")
    acc.clans.events.dm_sent({"sent": [e["id"] for e in p["events"]], "closed": []})
    assert acc.clans.events.dm_batch()["players"] == []
