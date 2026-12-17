"""The pre-launch phase: which modules and commands exist, what members read, and that nothing in the
bot still carries the old name or its art."""

import asyncio
import json
import pathlib
import re
import tempfile
import types

import discord
import pytest

from tcpbot import cards, config, embeds
from tcpbot import emoji as E
from tcpbot.bot import COMMUNITY_EXTENSIONS, EXTENSIONS, TCPBot, extensions_for
from tcpbot.cogs import community, core
from tcpbot.store import Store

ROOT = pathlib.Path(__file__).resolve().parents[1]


def make_cfg(**raw):
    p = pathlib.Path(tempfile.mkdtemp()) / "config.json"
    p.write_text(json.dumps(dict({"guild_id": 123}, **raw)))
    return config.load(str(p))


def texts(obj) -> str:
    """Every string a view or embed shows, joined."""
    if isinstance(obj, discord.Embed):
        return json.dumps(obj.to_dict())
    return json.dumps(obj.to_components())


def test_default_phase_is_prelaunch_and_needs_no_servers():
    cfg = make_cfg()
    assert cfg["phase"] == "prelaunch" and not cfg.live and cfg.problems == []
    assert cfg.site == "https://hardcovergame.com" and cfg.site_label == "hardcovergame.com"
    assert not cfg["releases"]["enabled"] and not cfg["devlog"]["enabled"]
    assert any("phase" in p for p in make_cfg(phase="beta").problems)
    live = make_cfg(phase="live")
    assert live.live and any("channels.status" in p for p in live.problems)       # live does need its channels
    assert any("releases.repo" in p for p in make_cfg(releases={"enabled": True}).problems)
    assert extensions_for("prelaunch") == COMMUNITY_EXTENSIONS and extensions_for("live") == EXTENSIONS
    assert len(set(EXTENSIONS)) == len(EXTENSIONS)


def test_prelaunch_command_tree():
    async def go():
        bot = TCPBot(make_cfg(), Store())
        await bot.load_phase()
        payloads = [c.to_dict(bot.tree) for c in bot.tree.get_commands()]
        cogs = sorted(bot.cogs)
        for cog in list(bot.cogs.values()):
            await bot.remove_cog(cog.qualified_name)
        return payloads, cogs

    payloads, cogs = asyncio.run(go())
    assert sorted(p["name"] for p in payloads) == sorted([
        "help", "notify", "events", "event", "setup", "release", "bug", "suggest", "suggestion", "ask", "mod",
        "staff", "health", "diary"])
    assert cogs == ["Community", "Core", "Feedback", "Health", "News", "StaffPortal", "Support"]
    for p in payloads:
        assert 1 <= len(p["description"]) <= 100, p["name"]


def test_welcome_and_panel_follow_the_phase():
    member = types.SimpleNamespace(mention="<@7>", display_name="Fox",
                                   display_avatar=types.SimpleNamespace(url="https://cdn.example/a.png"))
    pre, live = make_cfg(), make_cfg(phase="live", channels={"status": 1})
    for build in (lambda c: community.welcome_layout(c, member), community.panel_layout,
                  lambda c: embeds.welcome(c, member), embeds.onboarding_panel):
        a, b = texts(build(pre)), texts(build(live))
        assert "/link" not in a and "/servers" not in a and "Download" not in a and "Match alerts" not in a
        assert "Playtester" in a and "Dev updates" in a
        assert "Match alerts" in b
        assert "https://hardcovergame.com" in a
    assert community.opt_in_keys(pre) == ("devlog", "playtester", "events")
    assert set(community.opt_in_keys(live)) == set(community.OPT_IN)
    ids = [c.custom_id for c in community.opt_in_view(pre).children if c.custom_id]
    assert ids == ["tcp:role:devlog", "tcp:role:playtester", "tcp:role:events"]       # ids older panels already use
    for cfg in (pre, live):
        assert len(embeds.welcome_steps(cfg)) == 3


def test_help_lists_only_what_is_on():
    pre, live = make_cfg(), make_cfg(phase="live", channels={"status": 1})
    a, b = texts(core.help_embed(pre, False)), texts(core.help_embed(live, False))
    assert "/profile" not in a and "/pickup" not in a and "/appeal" not in a and "/notify" in a and "/ask" in a
    assert "/profile" in b and "/pickup join" in b and "/appeal" in b
    assert "Staff" not in a and "/setup roles" in texts(core.help_embed(pre, True))
    assert "/admin" not in texts(core.help_embed(pre, True)) and "/admin" in texts(core.help_embed(live, True))


OLD = re.compile(r"true ?combat|platinum|tc:e\b|\btce\b|enemy territory|wolfenstein|terminator|groove ?six|razic|"
                 r"obj_(delta|northport|railhouse|snow|stadtrand|village)", re.I)
# The two places the old name must stay: the staff portal's real address and the names of AutoMod rules
# that earlier versions created on the server.
ALLOWED = {"tcpbot/config.py": ["https://staff.truecombat.eu", "/var/www/truecombat"],
           "tcpbot/cogs/support.py": ['OLD_RULE_PREFIXES = ("TrueCombat · ",)'],
           "tests/test_health_bot.py": ["staff.truecombat.eu"],
           "tests/test_prelaunch.py": None}


def test_nothing_carries_the_old_name():
    hits = []
    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT).as_posix()
        if not path.is_file() or "__pycache__" in rel or rel.startswith((".", "previews/")):
            continue
        if path.suffix.lower() in (".png", ".jpg", ".ttf", ".webp"):
            if OLD.search(rel):
                hits.append(rel)
            continue
        allowed = ALLOWED.get(rel, [])
        if allowed is None:
            continue
        for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            rest = line
            for ok in allowed:
                rest = rest.replace(ok, "")
            if OLD.search(rest):
                hits.append("%s:%d: %s" % (rel, n, line.strip()[:90]))
    assert not hits, "\n".join(hits[:40])
    assert not (ROOT / "assets" / "game-icons").exists()


def test_emoji_art_is_ours_and_old_emoji_are_retired():
    names = set(cards.icon_set())
    assert all(n.startswith("hc_") for n in names) and len(names) == 14

    class Emoji:
        def __init__(self, name, eid):
            self.name, self.id, self.deleted = name, eid, False

        async def delete(self):
            self.deleted = True

    old = [Emoji("tcp_rank04", 1), Emoji("tcp_specops", 2)]
    kept = Emoji("hc_live", 3)
    made = []

    class Bot:
        store = Store()

        async def fetch_application_emojis(self):
            return old + [kept]

        async def create_application_emoji(self, name, image):
            made.append(name)
            return Emoji(name, 100 + len(made))

    bot = Bot()
    bot.store.set("emoji_hashes", {"tcp_rank04": "x", "hc_live": "stale"})
    try:
        asyncio.run(E.sync(bot))
        assert all(e.deleted for e in old) and kept.deleted                  # stale art is replaced too
        assert set(made) == names and E.get("live").startswith("<:hc_live:")
        assert not any(k.startswith("tcp_") for k in bot.store.get("emoji_hashes"))
        made.clear()
        asyncio.run(E.sync(Bot()))                                           # a fresh store keeps what is there
    finally:
        E.load({})


def test_bot_renames_itself_once_and_backs_off():
    calls = []

    class User:
        name = "OldBot"

        async def edit(self, **kw):
            calls.append(kw)
            if len(calls) == 1:
                raise discord.HTTPException(types.SimpleNamespace(status=400, reason="Bad Request"), "too fast")
            self.name = kw["username"]

    fake = types.SimpleNamespace(cfg=make_cfg(), store=Store(), user=User())
    asyncio.run(TCPBot.sync_name(fake))
    asyncio.run(TCPBot.sync_name(fake))                 # inside the back-off hour: no second call
    assert len(calls) == 1 and fake.user.name == "OldBot"
    fake.store.set("name_retry_after", 0)
    asyncio.run(TCPBot.sync_name(fake))
    asyncio.run(TCPBot.sync_name(fake))                 # already right: nothing to do
    assert calls[-1] == {"username": "Hard Cover"} and len(calls) == 2 and fake.user.name == "Hard Cover"
