"""Bot 1.7.0: service alerts from the account service's watchdog."""

import asyncio

from test_flows import FakeBot, make_cfg

from tcpbot.cogs import health
from tcpbot.sources import AccountsUnavailable


class Chan:
    def __init__(self):
        self.sent = []

    async def send(self, embed=None, **kw):
        self.sent.append(embed)


class User:
    def __init__(self, fail=False):
        self.got, self.fail = [], fail

    async def send(self, embed=None, **kw):
        import discord
        if self.fail:
            raise discord.Forbidden(type("R", (), {"status": 403, "reason": "x"})(), "closed")
        self.got.append(embed)


class Acc:
    ready = True

    def __init__(self):
        self.events, self.down = [], False

    async def health_events(self, after):
        if self.down:
            raise AccountsUnavailable("down")
        ev = [e for e in self.events if e["id"] > after]
        return {"events": ev, "last": self.events[-1]["id"] if self.events else 0}

    async def health(self):
        return {"state": "crit", "checks": [{"name": "worker", "title": "Logo worker", "state": "crit", "since": 1700000000,
                                             "detail": "The logo worker has not reported in."}]}


def ev(i, state="crit", kind="alert", name="worker", prev="ok"):
    return {"id": i, "name": name, "title": "Logo worker", "state": state, "prev": prev, "detail": "detail %d" % i,
            "at": 1700000000 + i, "kind": kind}


def make():
    ch = Chan()
    bot = FakeBot(make_cfg(), {30: ch})
    bot.accounts = Acc()
    users = {1: User(), 2: User(fail=True)}
    bot.get_user = lambda uid: users.get(int(uid))
    return bot, ch, users, health.Health(bot)


def test_first_run_skips_the_backlog_then_posts_new_events():
    bot, ch, users, cog = make()
    bot.accounts.events = [ev(1), ev(2)]
    asyncio.run(cog.poll.coro(cog))
    assert ch.sent == [] and bot.store.get(health.CURSOR) == 2
    bot.accounts.events.append(ev(3, "warn", name="disk"))
    asyncio.run(cog.poll.coro(cog))
    assert len(ch.sent) == 1 and "Warning" in ch.sent[0].title and bot.store.get(health.CURSOR) == 3
    asyncio.run(cog.poll.coro(cog))
    assert len(ch.sent) == 1                                     # nothing new, nothing posted


def test_recovered_and_reminder_wording_and_colours():
    from tcpbot import embeds
    cfg = make_cfg()
    r = health.event_embed(cfg, ev(5, "ok", "recovered", prev="crit"))
    assert r.title.endswith("Recovered") and r.colour.value == embeds.GREEN
    m = health.event_embed(cfg, ev(6, "crit", "reminder"))
    assert m.title.endswith("Still failing") and m.colour.value == embeds.RED
    assert "staff.truecombat.eu/#/health" in m.fields[1].value


def test_bursts_merge_and_dms_go_to_opted_in_staff_only():
    bot, ch, users, cog = make()
    bot.store.set(health.CURSOR, 0)
    bot.store.set(health.DM_KEY, [1, 2])
    bot.accounts.events = [ev(i, "warn" if i % 2 else "crit") for i in range(1, 9)]
    asyncio.run(cog.poll.coro(cog))
    assert len(ch.sent) == 1 and ch.sent[0].title == "8 service alerts"
    assert len(users[1].got) == 1 and users[2].got == []          # closed DMs are skipped quietly
    bot.accounts.events.append(ev(9))
    asyncio.run(cog.poll.coro(cog))
    assert len(users[1].got) == 1                                 # at most one DM per 2 minutes
    bot.accounts.events.append(ev(10, "warn", name="disk"))
    cog.dm_last.clear()
    asyncio.run(cog.poll.coro(cog))
    assert len(users[1].got) == 1                                 # warnings never DM


def test_accounts_down_keeps_the_cursor():
    bot, ch, users, cog = make()
    bot.store.set(health.CURSOR, 4)
    bot.accounts.down = True
    asyncio.run(cog.poll.coro(cog))
    assert bot.store.get(health.CURSOR) == 4 and ch.sent == []


def test_snapshot_embed():
    cfg = make_cfg()
    e = health.snapshot_embed(cfg, asyncio.run(Acc().health()))
    assert e.title == "Service health · Critical" and e.fields[0].name == "Logo worker · Critical"
    assert "No checks" in health.snapshot_embed(cfg, {"state": "ok", "checks": []}).description
