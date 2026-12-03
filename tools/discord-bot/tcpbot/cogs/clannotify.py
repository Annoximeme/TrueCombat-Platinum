"""Clan notifications by Discord DM (accounts 1.8.0, tcp_clan_events.py).

Every 30 seconds the bot asks the account service which clan events to send now. The service has already applied each
player's switches, a 2-minute cooldown per player, a cap of 10 DMs a day and a 1-hour staleness limit, and it groups
the rows per player, so a burst becomes one message ("3 new applications to [OWL] Night Owls"). The bot sends one DM
per player, with one button to the right page on the website, and reports back what went out and whose DMs are closed.
A player whose DMs are closed gets nothing for a week (the service backs off), so nothing retries in a loop.
"""

from __future__ import annotations

import asyncio
import logging
import time
import urllib.parse

import discord
from discord.ext import commands, tasks

from .. import embeds
from ..sources import AccountsUnavailable

log = logging.getLogger("tcpbot.clannotify")

RETRY_AFTER = 600    # a DM that failed for another reason (Discord trouble) is tried again after 10 minutes
FIELD = {"name": "name", "tag": "tag", "description": "description", "emblem": "emblem", "logo": "logo"}


def clan_name(c: dict | None) -> str:
    if not c:
        return "your clan"
    return discord.utils.escape_markdown(("[%s] " % c["tag"] if c.get("showTag", True) else "") + str(c.get("name") or ""))


def who(e: dict) -> str:
    w = e.get("who")
    return discord.utils.escape_markdown(w["name"]) if w and w.get("name") else "A former member"


def line(e: dict) -> str:
    """One event in English, the way the website bell says it."""
    k, d, c = e["kind"], e.get("data") or {}, clan_name(e.get("clan"))
    if k == "invite":
        return "**%s** invited you to join." % c
    if k == "invite_answer":
        return "**%s** %s the invite to **%s**." % (who(e), "accepted" if d.get("answer") == "accepted" else "declined", c)
    if k == "application":
        return "**%s** applied to join **%s**." % (who(e), c)
    if k == "application_answer":
        return ("**%s** accepted your application. Welcome aboard." % c if d.get("answer") == "accepted"
                else "**%s** declined your application." % c)
    if k == "member_joined":
        return "**%s** joined **%s**." % (who(e), c)
    if k == "member_left":
        return "**%s** %s **%s**." % (who(e), "was removed from" if d.get("why") == "removed" else "left", c)
    if k == "role":
        if d.get("change") == "removed":
            return "You were removed from **%s**." % c
        if d.get("change") == "demoted":
            return "You're no longer an officer of **%s**." % c
        if d.get("role") == "officer":
            return "You're now an officer of **%s**." % c
        return "Your recruit week in **%s** ended early. You're now a full member." % c
    if k == "leader":
        if (e.get("who") or {}).get("you"):
            return "You're now the leader of **%s**." % c
        return "**%s** is now the leader of **%s**." % (who(e), c)
    if k == "disbanded":
        return "**%s** was disbanded." % c
    if k == "logo":
        if d.get("decision") == "approved":
            return "The logo of **%s** was approved and is now live." % c
        verb = "was taken down" if d.get("decision") == "removed" else "wasn't approved"
        reason = (" " + str(d["reason"])) if d.get("reason") else ""
        return "The logo of **%s** %s.%s" % (c, verb, reason)
    if k == "hidden":
        f = FIELD.get(d.get("field"), "details")
        return ("Reports hid the %s of **%s** until our team reviews it." % (f, c) if d.get("hidden")
                else "Our team reviewed **%s**. Its %s shows again." % (c, f))
    if k == "recruit_done":
        return "Your recruit week in **%s** is over. You're now a full member." % c
    return ""


def link(site: str, e: dict) -> tuple[str, str]:
    """The one button: where the player acts on it."""
    c = e.get("clan") or {}
    if e["kind"] == "logo":
        return "Open the logo page", site + "/clan-logo"
    if e["kind"] in ("invite", "disbanded") or not c or c.get("gone"):
        return "Open Clans", site + "/clans"
    if e["kind"] == "application":
        return "Review applications", site + "/clans?tag=" + urllib.parse.quote(c["tag"])
    return "Open the clan page", site + "/clans?tag=" + urllib.parse.quote(c["tag"])


def title(events: list) -> str:
    kinds = {e["kind"] for e in events}
    if len(events) == 1:
        return {"invite": "Clan invite", "application": "New application", "application_answer": "Your application",
                "logo": "Clan logo", "leader": "New clan leader", "disbanded": "Clan disbanded", "role": "Your clan role",
                "hidden": "Clan under review", "invite_answer": "Invite answered"}.get(events[0]["kind"], "Clan news")
    if kinds == {"application"}:
        clans = {clan_name(e.get("clan")) for e in events}
        return "%d new applications%s" % (len(events), (" to " + next(iter(clans))) if len(clans) == 1 else "")
    return "%d clan updates" % len(events)


def dm_embed(site: str, events: list) -> tuple[discord.Embed, discord.ui.View]:
    lines = [ln for ln in (line(e) for e in events[-10:]) if ln]
    if len(events) > 10:
        lines.insert(0, "…and %d earlier updates on the website." % (len(events) - 10))
    colour = embeds.RED if any(e["kind"] in ("invite", "application") for e in events) else embeds.BLUE
    em = discord.Embed(title=title(events), description="\n".join(lines)[:4000], colour=colour)
    em.add_field(name="Settings", value="Choose which clan news reaches you here on your [account page](%s/account#notify)." % site,
                 inline=False)
    label, url = link(site, events[-1])
    view = discord.ui.View()
    view.add_item(discord.ui.Button(label=label, url=url))
    return embeds._brand(em, "Clan notifications", stamp=True), view


class ClanNotify(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cfg = bot.cfg
        self.wait: dict[str, float] = {}             # discord id -> monotonic time before which we do not try again

    async def cog_load(self):
        self.poll.start()

    async def cog_unload(self):
        self.poll.cancel()

    @tasks.loop(seconds=30)
    async def poll(self):
        try:
            await self.run_once()
        except AccountsUnavailable as e:
            log.debug("clan DMs: %s", e)
        except Exception:  # noqa: BLE001
            log.exception("clan DMs failed")

    @poll.before_loop
    async def _ready(self):
        await self.bot.wait_until_ready()

    async def run_once(self) -> tuple[int, int]:
        """One pass; returns (sent, closed)."""
        acc = self.bot.accounts
        if not acc or not acc.ready:
            return 0, 0
        batch = await acc.clan_dm_batch()
        site = str(batch.get("site") or self.cfg.site).rstrip("/")
        sent, closed = [], []
        for p in batch.get("players") or []:
            events = p.get("events") or []
            if not events or not str(p.get("discord", "")).isdigit():
                continue
            if self.wait.get(str(p["discord"]), 0) > time.monotonic():
                continue
            user = self.bot.get_user(int(p["discord"]))
            if user is None:
                try:
                    user = await self.bot.fetch_user(int(p["discord"]))
                except discord.HTTPException:
                    continue                               # unknown for now: the row waits, then goes stale after an hour
            em, view = dm_embed(site, events)
            try:
                await user.send(embed=em, view=view)
                sent += [e["id"] for e in events]
            except discord.Forbidden:
                closed.append(str(p["discord"]))           # DMs closed: the service backs off for a week
            except discord.HTTPException as e:
                log.info("clan DM to %s failed: %s", p["discord"], e)
                self.wait[str(p["discord"])] = time.monotonic() + RETRY_AFTER       # no retry storm; stale after an hour
            await asyncio.sleep(0.5)                       # well under Discord's DM rate limits
        if sent or closed:
            await acc.clan_dm_sent(sent, closed)
        return len(sent), len(closed)


async def setup(bot):
    await bot.add_cog(ClanNotify(bot))
