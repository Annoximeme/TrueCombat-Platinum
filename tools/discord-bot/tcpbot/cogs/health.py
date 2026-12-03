"""Service alerts from the account service's watchdog (accounts 1.8.0, tcp_health.py).

Every minute the bot reads the watchdog's new events on loopback and posts them in the staff alerts channel
(channels.health, else channels.staff). Staff who switch it on with `/health dm on` also get critical alerts and their
recoveries by DM. `/health` shows every check now. The watchdog decides what is worth an alert (cooldowns,
reminders); the bot only delivers, so restarting the bot never repeats or loses an alert.
"""

from __future__ import annotations

import logging
import time

import discord
from discord import app_commands
from discord.ext import commands, tasks

from .. import embeds
from ..bot import UserFacingError, staff_only
from ..sources import AccountsUnavailable

log = logging.getLogger("tcpbot.health")

STATE = {"ok": ("OK", embeds.GREEN), "info": ("Note", embeds.BLUE), "warn": ("Warning", embeds.AMBER),
         "crit": ("Critical", embeds.RED)}
KIND = {"alert": "", "reminder": "Still failing", "recovered": "Recovered"}
CURSOR = "health_cursor"
DM_KEY = "health_dm"
MERGE = 5            # more events than this in one pass become one summary


def event_embed(cfg, e: dict) -> discord.Embed:
    word, colour = STATE.get(e["state"], ("", embeds.BLUE))
    if e["kind"] == "recovered":
        word, colour = "Recovered", embeds.GREEN
    elif e["kind"] == "reminder":
        word = "Still failing"
    em = discord.Embed(title="%s · %s" % (e.get("title") or e["name"], word), description=str(e.get("detail") or "")[:1000],
                       colour=colour)
    em.add_field(name="Since", value="<t:%d:R>" % int(e["at"]), inline=True)
    portal = (cfg.get("portal") or {}).get("public_url", "https://staff.truecombat.eu").rstrip("/")
    em.add_field(name="Details", value="[Health in the staff portal](%s/#/health)" % portal, inline=True)
    return embeds._brand(em, "Service alert", stamp=False)


def summary_embed(cfg, events: list) -> discord.Embed:
    worst = max(events, key=lambda e: {"ok": 0, "info": 1, "warn": 2, "crit": 3}.get(e["state"], 0))
    lines = []
    for e in events[-12:]:
        word = KIND.get(e["kind"]) or STATE.get(e["state"], ("",))[0]
        lines.append("**%s** · %s · %s" % (e.get("title") or e["name"], word, str(e.get("detail") or "")[:120]))
    em = discord.Embed(title="%d service alerts" % len(events), description="\n".join(lines)[:4000],
                       colour=STATE.get(worst["state"], ("", embeds.BLUE))[1])
    return embeds._brand(em, "Service alerts", stamp=True)


def snapshot_embed(cfg, snap: dict) -> discord.Embed:
    word, colour = STATE.get(snap.get("state", "ok"), ("OK", embeds.GREEN))
    em = discord.Embed(title="Service health · %s" % word, colour=colour)
    for c in snap.get("checks") or []:
        em.add_field(name="%s · %s" % (c["title"], STATE.get(c["state"], ("?",))[0]),
                     value="%s\nsince <t:%d:R>" % (str(c.get("detail") or "")[:200], int(c.get("since") or 0)), inline=False)
    if not snap.get("checks"):
        em.description = "No checks have run yet."
    return embeds._brand(em, "Service health", stamp=True)


class Health(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cfg = bot.cfg
        self.dm_last: dict[int, float] = {}

    async def cog_load(self):
        self.poll.start()

    async def cog_unload(self):
        self.poll.cancel()

    def channel(self):
        return self.bot.text_channel(self.cfg.channel("health", "staff"))

    @tasks.loop(seconds=60)
    async def poll(self):
        acc = self.bot.accounts
        if not acc or not acc.ready:
            return
        cursor = self.bot.store.get(CURSOR)
        try:
            if cursor is None:                                  # first run: start from now, never replay the backlog
                d = await acc.health_events(0)
                self.bot.store.set(CURSOR, int(d.get("last") or 0))
                return
            d = await acc.health_events(int(cursor))
        except AccountsUnavailable as e:
            log.debug("health: %s", e)                          # the accounts service down is its own problem;
            return                                              # the VPS OnFailure marker reports it once it is back
        events = d.get("events") or []
        if not events:
            return
        ch = self.channel()
        if ch is not None:
            try:
                if len(events) > MERGE:
                    await ch.send(embed=summary_embed(self.cfg, events))
                else:
                    for e in events:
                        await ch.send(embed=event_embed(self.cfg, e))
            except discord.HTTPException as e:
                log.warning("health: posting failed: %s", e)
                return                                          # keep the cursor: try again next minute
        self.bot.store.set(CURSOR, int(events[-1]["id"]))
        await self.dm(events)

    @poll.before_loop
    async def _ready(self):
        await self.bot.wait_until_ready()

    async def dm(self, events: list) -> None:
        """Critical alerts, and the recovery of one, to staff who switched DMs on; at most one DM per 2 minutes each."""
        worth = [e for e in events if e["state"] == "crit" or (e["kind"] == "recovered" and e.get("prev") == "crit")]
        if not worth:
            return
        now = time.monotonic()
        for uid in list(self.bot.store.get(DM_KEY) or []):
            if now - self.dm_last.get(uid, -1e9) < 120:
                continue
            user = self.bot.get_user(int(uid))
            if user is None:
                continue
            try:
                await user.send(embed=event_embed(self.cfg, worth[-1]) if len(worth) == 1 else summary_embed(self.cfg, worth))
                self.dm_last[uid] = now
            except discord.HTTPException:
                log.info("health: DMs closed for %s", uid)

    group = app_commands.Group(name="health", description="Service health (staff)",
                               default_permissions=discord.Permissions(manage_messages=True))

    @group.command(name="now", description="Every service check right now")
    @staff_only()
    async def now(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True, thinking=True)
        acc = self.bot.accounts
        if not acc or not acc.ready:
            raise UserFacingError("The account service is not linked to this bot.")
        try:
            snap = await acc.health()
        except AccountsUnavailable:
            raise UserFacingError("The account service is not answering. That is itself the problem: check it on the VPS.")
        await interaction.followup.send(embed=snapshot_embed(self.cfg, snap), ephemeral=True)

    @group.command(name="dm", description="Critical service alerts by DM: on or off")
    @app_commands.choices(setting=[app_commands.Choice(name="on", value="on"), app_commands.Choice(name="off", value="off")])
    @staff_only()
    async def dm_setting(self, interaction: discord.Interaction, setting: str):
        ids = [int(x) for x in self.bot.store.get(DM_KEY) or []]
        uid = interaction.user.id
        if setting == "on" and uid not in ids:
            ids.append(uid)
        if setting == "off" and uid in ids:
            ids.remove(uid)
        self.bot.store.set(DM_KEY, ids)
        await interaction.response.send_message(
            "Critical service alerts will come to you by DM." if setting == "on" else "No more service alerts by DM.", ephemeral=True)


async def setup(bot):
    await bot.add_cog(Health(bot))
