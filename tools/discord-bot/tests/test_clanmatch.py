"""Clan matches (bot 1.8.0): the roster lock file, and the flow from /clanmatch start to the end of the match against
a fake match server (real UDP on 127.0.0.1) and a fake account service."""

import asyncio
import os
import random
import types

import pytest

from tcpbot.bot import UserFacingError
from tcpbot.cogs import clanmatch, pickup
from test_flows import FakeBot, FakeChannel, make_cfg
from test_pickup import start_server

OWL, FOX = 12, 13


def test_match_file_format():
    t = clanmatch.match_file("cm7", 1800000000, (OWL, "OWL"), (FOX, "FOX"), written=1700000000)
    assert t == "TCPCLANMATCH1 1700000000\nmatch cm7 1800000000\nside a 12 OWL\nside b 13 FOX\n"
    for bad in (("cm 7", (OWL, "OWL"), (FOX, "FOX")), ("cm7", (OWL, "OWL"), (OWL, "OWL")),
                ("cm7", (0, "OWL"), (FOX, "FOX")), ("cm7", (OWL, "owl"), (FOX, "FOX")),
                ("cm7", (OWL, "TOOLONG"), (FOX, "FOX")), ("x" * 25, (OWL, "OWL"), (FOX, "FOX"))):
        with pytest.raises(ValueError):
            clanmatch.match_file(bad[0], 1, bad[1], bad[2])


def test_mentions():
    assert clanmatch.mentions("<@111111111111111111> <@!222222222222222222>, <@111111111111111111> x") == \
        [111111111111111111, 222222222222222222]
    assert clanmatch.mentions("nobody") == []


class FakeAccounts:
    ready = True

    def __init__(self, members):
        self.members = members

    async def clans_staff(self, q):
        return {"clans": [{"id": OWL, "tag": "OWL", "state": "active"}, {"id": FOX, "tag": "FOX", "state": "active"},
                          {"id": 99, "tag": "OWLS", "state": "active"}]}

    async def clan_act(self, uid, action, args=None):
        tag = self.members.get(uid)
        return {"clan": {"tag": tag} if tag else None}


def _setup(tmp_path, port, with_dir=True):
    rfile = tmp_path / "rcon-match1"
    rfile.write_text("s3cret\n")
    server = {"key": "match1", "host": "127.0.0.1", "port": port, "public_address": "2.24.59.195:27963",
              "rcon_file": str(rfile)}
    if with_dir:
        server["clanmatch_dir"] = str(tmp_path / "home" / "tcetest" / "clanmatch")
    cfg = make_cfg(pickup={"enabled": True, "channel": 50, "team_size": 2, "map_load_seconds": 0, "servers": [server]})
    ch = FakeChannel(50)
    bot = FakeBot(cfg, {50: ch})
    bot.accounts = FakeAccounts({1: "OWL", 2: "OWL", 3: "FOX", 4: "FOX", 5: "FOX"})

    async def recent(fresh=False):
        return {"matches": []}

    bot.stats = types.SimpleNamespace(recent=recent)
    pk = pickup.Pickup(bot)
    pk.rng = random.Random(1)
    cm = clanmatch.ClanMatch(bot)
    bot.cogs = {"Pickup": pk, "ClanMatch": cm}
    return bot, ch, pk, cm, tmp_path / "home" / "tcetest" / "clanmatch" / "current.txt"


def test_clan_match_flow(tmp_path):
    async def go():
        t, srv, port = await start_server()
        try:
            bot, ch, pk, cm, current = _setup(tmp_path, port)
            with pytest.raises(UserFacingError, match="not in \\[FOX\\]"):
                await cm.start("OWL", "FOX", [1], [3, 2], None, 50)
            with pytest.raises(UserFacingError, match="no clan"):
                await cm.start("OWL", "ZZZ", [1], [3], None, 50)
            with pytest.raises(UserFacingError, match="two different"):
                await cm.start("OWL", "owl", [1], [3], None, 50)
            m = await cm.start("[owl]", "FOX", [1, 2], [3, 4], "obj_snow", 50)
            text = current.read_text()
            lines = text.split("\n")
            assert lines[0].startswith("TCPCLANMATCH1 ") and lines[1].startswith("match cm%d " % m["id"])
            assert lines[2:4] == ["side a 12 OWL", "side b 13 FOX"]
            expires = int(lines[1].split(" ")[2])
            assert 3 * 3600 - 60 < expires - int(lines[0].split(" ")[1]) <= 3 * 3600 + 5
            assert oct(os.stat(current).st_mode & 0o777) == "0o644"
            assert srv.commands[-2:] == ["set g_clanMatch 1", "clanmatch reload"]
            assert 'match name r "[OWL]"' in srv.commands and m["red"] == [1, 2] and m["blue"] == [3, 4]
            assert m["meta"]["clanmatch"] == {"tags": ["OWL", "FOX"], "ids": [OWL, FOX]}
            # the match ends: lock lifted, g_clanMatch off, end posted
            await pk.finish(str(m["id"]), None)
            assert not current.exists()
            assert "set g_clanMatch 0" in srv.commands
            assert any(x.kwargs["embed"].title == "Clan match · [OWL] vs [FOX]" for x in ch.sent if x.kwargs.get("embed"))
            assert pk.state()["matches"] == {}
        finally:
            t.close()

    asyncio.run(go())


def test_no_clanmatch_dir_refuses(tmp_path):
    async def go():
        t, srv, port = await start_server()
        try:
            bot, ch, pk, cm, current = _setup(tmp_path, port, with_dir=False)
            with pytest.raises(UserFacingError, match="clanmatch_dir"):
                await cm.start("OWL", "FOX", [1], [3], None, 50)
            assert pk.state()["matches"] == {} and not srv.commands
        finally:
            t.close()

    asyncio.run(go())


def test_unwritable_dir_calls_the_match_off(tmp_path):
    async def go():
        t, srv, port = await start_server()
        try:
            bot, ch, pk, cm, current = _setup(tmp_path, port)
            blocker = tmp_path / "home"
            blocker.write_text("not a folder")          # makedirs fails: the roster lock cannot be written
            with pytest.raises(UserFacingError, match="could not take"):
                await cm.start("OWL", "FOX", [1], [3], None, 50)
            assert pk.state()["matches"] == {}
            assert "set g_clanMatch 1" not in srv.commands and "set g_clanMatch 0" in srv.commands
            assert any("called off" in (x.kwargs["embed"].description or "") for x in ch.sent if x.kwargs.get("embed"))
        finally:
            t.close()

    asyncio.run(go())
