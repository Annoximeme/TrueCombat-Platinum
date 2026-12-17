"""Clans in Discord (bot 1.6.0): a window onto the account clans of the website.

A clan belongs to player accounts (the account service's tcp_clans.py), so it is the same on the website, in the
launcher and here. /clan shows a clan card (with its approved logo) and lets a member act as the account their
Discord id signs in to: invite, join, apply, leave. Starting a clan and its settings stay on the website, where
names, tags and logos are checked. /clan migrate (staff) moves the bot's old teams into account clans once.
"""

from __future__ import annotations

import calendar
import logging
import re
import time
import urllib.parse

import discord
from discord import app_commands
from discord.ext import commands

from .. import embeds
from ..bot import UserFacingError, staff_only
from ..sources import AccountsRefused, AccountsUnavailable, StatsUnavailable
from ..text import clean, map_label, md

log = logging.getLogger("tcpbot.clanhub")
TAG = re.compile(r"[A-Za-z0-9]{2,5}")
HASH = re.compile(r"[0-9a-f]{64}")
# the 22 clan colours, by index, as on the website (CLAN_COLOURS), in the launcher and in the game
COLOURS = (0xE8ECF1, 0xF05F5F, 0x7BD680, 0xF4D05C, 0x73A3FA, 0x61D1F2, 0xDB80EB, 0xB9C0CA, 0xFF9E2E, 0x9AA3AD, 0x59C08F,
           0xC9A76A, 0x4F8AD8, 0xE0607E, 0x9B7BE8, 0x3FB8B0, 0xD9E36A, 0xFF7AA8, 0x8FD1FF, 0xC47B4F, 0x5FD6C3, 0xFFD9A0)
ROLES = {"leader": "Leader", "officer": "Officer", "member": "Member", "recruit": "Recruit"}
RECRUIT = {"open": "Open to all", "apply": "Taking applications", "invite": "Invite only"}
REGIONS = {"EU": "Europe", "NA": "North America", "SA": "South America", "AS": "Asia", "OC": "Oceania", "AF": "Africa"}


def safe(text, limit: int = 36) -> str:
    t = clean(text, limit)
    return md(t) if t else ""


def logo_url(cfg, card: dict, size: int = 128) -> str | None:
    """The approved logo on the media host, only for a well-formed hash (the card's own field, from our service)."""
    h = card.get("logo")
    base = str(cfg["clans"]["media_url"]).rstrip("/")
    if not base or not isinstance(h, str) or not HASH.fullmatch(h):
        return None
    return "%s/%s-%d.png" % (base, h, size)


def clan_url(cfg, tag: str) -> str:
    return "%s/clans?tag=%s" % (cfg.site, re.sub(r"[^A-Za-z0-9]", "", str(tag))[:5])


def record_lines(cfg, st: dict | None) -> tuple[str, str] | None:
    """The clan's record from the stats service: one summary line and up to 5 recent results. Private members are
    counted there but never named, and the bot names nobody here."""
    if not isinstance(st, dict) or not isinstance(st.get("together"), dict):
        return None
    t = st["together"]
    n = int(t.get("all") or 0)
    if n < 3:
        return "No matches together yet.", ""
    parts = ["**%d** matches together" % n, "**%d** in the last 30 days" % int(t.get("d30") or 0),
             "**%d%%** won" % int(100 * int(t.get("wins") or 0) / n + 0.5)]      # rounds like the website
    r = st.get("rating") or {}
    if isinstance(r.get("mean"), int):
        parts.append("average member rating **%s**" % format(r["mean"], ","))
    lines = []
    for m in (st.get("recent") or [])[:5]:
        when = m.get("ended") or ""
        mid = str(m.get("id") or "")
        place = "%s · %s" % (map_label(m.get("map")), safe(m.get("mode"), 24) or "Match")
        if re.fullmatch(r"[0-9a-f]{16}", mid):
            place = "[%s](%s/match?id=%s)" % (place, cfg.site, mid)
        try:
            when = " · <t:%d:d>" % calendar.timegm(time.strptime(str(when)[:19], "%Y-%m-%dT%H:%M:%S"))
        except (ValueError, OverflowError):
            when = ""
        lines.append("%s %s%s" % ("🟢 Win" if m.get("won") else "⚫ Loss", place, when))
    return " · ".join(parts), "\n".join(lines)


def clan_card(cfg, c: dict, mine: bool = False, stats: dict | None = None) -> discord.Embed:
    """A clan as the website shows it: logo, tag in the clan colour, region, recruiting, members, roster."""
    colour = c.get("colour") if isinstance(c.get("colour"), int) and 0 <= c.get("colour") < len(COLOURS) else 0
    name = safe(c.get("name"), 24) or "Clan"
    title = "[%s] %s" % (safe(c.get("tag"), 5), name) if c.get("showTag", True) else name   # a tag under review is not shown
    e = discord.Embed(title=title, colour=COLOURS[colour], url=clan_url(cfg, c.get("tag", "")))
    if c.get("description"):
        e.description = safe(c["description"], 300)
    roster = c.get("roster") or []
    members = int(c.get("members") or len(roster))
    e.add_field(name="Members", value=str(members))
    e.add_field(name="Region", value=REGIONS.get(c.get("region"), str(c.get("region") or "-")))
    e.add_field(name="Recruiting", value=RECRUIT.get(c.get("recruit"), "-"))
    if mine and c.get("role"):
        e.add_field(name="Your role", value=ROLES.get(c["role"], c["role"]))
    if isinstance(c.get("created"), int):
        e.add_field(name="Founded", value="<t:%d:D>" % c["created"])
    if c.get("frozen"):
        e.add_field(name="Status", value="Under review by our team")
    if roster:
        shown = roster[:20]
        lines = ["%s · %s" % (safe(m.get("name")) or "Member", ROLES.get(m.get("role"), "Member")) for m in shown]
        if members > len(shown):
            lines.append("and %d more on [%s](%s)" % (members - len(shown), cfg.site_label, clan_url(cfg, c.get("tag", ""))))
        e.add_field(name="Roster", value="\n".join(lines)[:1024], inline=False)
    rec = record_lines(cfg, stats)
    if rec:
        e.add_field(name="Record", value=rec[0][:1024], inline=False)
        if rec[1]:
            e.add_field(name="Recent", value=rec[1][:1024], inline=False)
    url = logo_url(cfg, c)
    if url:
        e.set_thumbnail(url=url)
    e.set_footer(text="Clans are run on %s/clans and in the launcher" % cfg.site_label)
    return e


def directory_card(cfg, data: dict, q: str = "") -> discord.Embed:
    rows = data.get("clans") or []
    e = discord.Embed(title="Clans" + (" matching “%s”" % safe(q, 24) if q else ""), colour=embeds.RED, url=cfg.site + "/clans")
    if not rows:
        e.description = "No clan found." if q else "No clans yet. Start one on [the clans page](%s/clans)." % cfg.site
        return e
    lines = []
    for c in rows[:15]:
        tag = safe(c.get("tag"), 5) if c.get("showTag", True) else "?"
        lines.append("**[%s]** [%s](%s) · %d member%s · %s" % (tag, safe(c.get("name"), 24), clan_url(cfg, c.get("tag", "")),
                                                             int(c.get("members") or 0), "" if c.get("members") == 1 else "s",
                                                             RECRUIT.get(c.get("recruit"), "")))
    e.description = "\n".join(lines)
    if data.get("more") or len(rows) > 15:
        e.set_footer(text="More on %s/clans" % cfg.site_label)
    return e


SLOTS = {"wd_afternoon": "weekday afternoons", "wd_evening": "weekday evenings", "wd_late": "weekday late nights",
         "we_morning": "weekend mornings", "we_afternoon": "weekend afternoons", "we_evening": "weekend evenings"}
LANGS = {"en": "English", "nl": "Dutch", "de": "German", "fr": "French", "pl": "Polish", "es": "Spanish", "it": "Italian",
         "pt": "Portuguese", "other": "Other"}


def lfc_card(cfg, v: dict) -> discord.Embed:
    """/lfc: the player's own listing and the 3 best-fitting recruiting clans (accounts 1.8.0)."""
    li = v.get("listing") if isinstance(v.get("listing"), dict) else None
    e = discord.Embed(title="Looking for a clan", colour=embeds.RED, url=cfg.site + "/account#lfc")
    why = safe(v.get("problem"), 120)
    if why:
        e.description = why
        return e
    if not li:
        e.description = ("You're not listed. Set up your listing on [your account page](%s/account#lfc): region, languages, "
                         "when you play (in your own time zone) and a short note. Recruiting clans then see you." % cfg.site)
    else:
        until = li.get("expires") if isinstance(li.get("expires"), int) else 0
        state = ("Listed until <t:%d:D>." % until) if li.get("active") else ("Your listing ran out <t:%d:R>. `/lfc renew` brings it back." % until)
        e.description = state + " `/lfc end` takes you off the list."
        e.add_field(name="Region", value=REGIONS.get(li.get("region"), "-"))
        e.add_field(name="Languages", value=", ".join(LANGS.get(x, "-") for x in (li.get("langs") or [])[:3]) or "-")
        e.add_field(name="Plays", value=(", ".join(SLOTS.get(x, "") for x in (li.get("slots") or []) if x in SLOTS) or "-").capitalize(), inline=False)
        if li.get("note") and not li.get("noteHidden"):
            e.add_field(name="Note", value=safe(li["note"], 140), inline=False)
    clans = [c for c in (v.get("clans") or []) if isinstance(c, dict)][:3]
    if clans:
        e.add_field(name="Clans for you", value="\n".join(
            "**%d%%** [%s%s](%s) · %s" % (int(c.get("score") or 0), ("[%s] " % safe(c.get("tag"), 5)) if c.get("showTag", True) else "",
                                         safe(c.get("name"), 24), clan_url(cfg, c.get("tag", "")), RECRUIT.get(c.get("recruit"), ""))
            for c in clans), inline=False)
    return e


def lfc_browse_card(cfg, v: dict) -> discord.Embed:
    """/lfc browse: the 10 best listed players for the officer's clan."""
    fc = v.get("forClan") if isinstance(v.get("forClan"), dict) else None
    if not fc:
        return embeds.notice("Suggested players", "Only a clan's leader and officers see suggested players.")
    tag = safe(fc.get("tag"), 5)
    e = discord.Embed(title="Suggested players for [%s]" % tag, colour=embeds.RED, url=clan_url(cfg, fc.get("tag", "")))
    rows = [p for p in (fc.get("players") or []) if isinstance(p, dict)][:10]
    if not rows:
        e.description = "Nobody who fits is looking right now."
        return e
    lines = []
    for p in rows:
        bits = [REGIONS.get(p.get("region"), "-"), ", ".join(LANGS.get(x, "-") for x in (p.get("langs") or [])[:3])]
        if isinstance(p.get("rating"), int):
            bits.append("rating %s" % format(p["rating"], ","))
        line = "**%d%%** [%s](%s/player?u=%s) · %s%s" % (int(p.get("score") or 0), safe(p.get("name"), 24), cfg.site,
                                                     urllib.parse.quote(str(p.get("name") or "")), " · ".join(bits),
                                                     " · invited" if p.get("invited") else "")
        if p.get("note"):
            line += "\n> " + safe(p["note"], 140)
        lines.append(line)
    e.description = "\n".join(lines)[:4000]
    e.set_footer(text="Invite from the clan page's Recruit tab. %d invites to listed players left today." % int(fc.get("invitesLeft") or 0))
    return e


class ClanHub(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cfg = bot.cfg

    @property
    def api(self):
        return getattr(self.bot, "accounts", None)

    async def _record(self, tag):
        """The clan's record, or None when the stats service is away: the card still shows without it."""
        st = getattr(self.bot, "stats", None)
        if not st or not tag:
            return None
        try:
            return await st.clan(tag)
        except StatsUnavailable:
            return None

    def _need(self):
        if not self.cfg["clans"]["enabled"] or self.api is None or not self.api.ready:
            raise UserFacingError("Clans are not connected to the bot yet.")

    async def _act(self, user_id: int, action: str, args: dict | None = None) -> dict:
        self._need()
        try:
            return await self.api.clan_act(user_id, action, args)
        except AccountsRefused as e:
            raise UserFacingError(str(e)) from e
        except AccountsUnavailable as e:
            raise UserFacingError("The clan service did not answer. Try again in a minute.") from e

    async def _tag_of(self, user_id: int) -> str | None:
        v = await self._act(user_id, "view")
        return (v.get("clan") or {}).get("tag")

    @staticmethod
    def _tag(tag: str) -> str:
        tag = (tag or "").strip().strip("[]").upper()
        if not TAG.fullmatch(tag):
            raise UserFacingError("A clan tag is 2 to 5 letters or digits.")
        return tag

    group = app_commands.Group(name="clan", description="Clans: find one, join one, see yours")
    lfc = app_commands.Group(name="lfc", description="Looking for a clan: your listing, and suggested players for officers")

    async def _lfc(self, user_id: int, args: dict) -> dict:
        self._need()
        try:
            return await self.api.clan_act(user_id, "lfc", args)
        except AccountsRefused as e:
            raise UserFacingError(str(e)) from e
        except AccountsUnavailable as e:
            raise UserFacingError("The clan service did not answer. Try again in a minute.") from e

    @lfc.command(name="status", description="Your looking-for-clan listing and the clans that fit you best")
    async def lfc_status(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        await interaction.followup.send(embed=lfc_card(self.cfg, await self._lfc(interaction.user.id, {})), ephemeral=True)

    @lfc.command(name="renew", description="Keep your listing up for another 30 days")
    async def lfc_renew(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        await interaction.followup.send(embed=lfc_card(self.cfg, await self._lfc(interaction.user.id, {"action": "renew"})), ephemeral=True)

    @lfc.command(name="end", description="Take yourself off the looking-for-clan list")
    async def lfc_end(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        await self._lfc(interaction.user.id, {"action": "end"})
        await interaction.followup.send(embed=embeds.notice("Looking for a clan", "You're off the list. Set it up again any time on "
                                                            "[your account page](%s/account#lfc)." % self.cfg.site), ephemeral=True)

    @lfc.command(name="browse", description="Suggested players for your clan (leader and officers)")
    async def lfc_browse(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        await interaction.followup.send(embed=lfc_browse_card(self.cfg, await self._lfc(interaction.user.id, {})), ephemeral=True)

    @group.command(name="info", description="A clan's card: logo, roster and how it recruits (yours without a tag)")
    @app_commands.describe(tag="The clan's tag, for example NRV")
    async def info(self, interaction: discord.Interaction, tag: str | None = None):
        self._need()
        if tag is not None:
            tag = self._tag(tag)                     # before the (public) answer starts, so a typo is told privately
        await interaction.response.defer(ephemeral=tag is None)
        if tag is None:
            v = await self._act(interaction.user.id, "view")
            c = v.get("clan")
            if not c:
                n = len(v.get("invites") or [])
                text = "You're not in a clan. Find one with `/clan list` or on [the clans page](%s/clans)." % self.cfg.site
                if n:
                    text += " You have %d clan invite%s: `/clan join`." % (n, "" if n == 1 else "s")
                await interaction.followup.send(embed=embeds.notice("Clans", text), ephemeral=True)
                return
            await interaction.followup.send(embed=clan_card(self.cfg, c, mine=True, stats=await self._record(c.get("tag"))), ephemeral=True)
            return
        try:
            c = await self.api.clan(tag)
        except AccountsRefused as e:                  # clans not open yet, and the like: the service's own words
            raise UserFacingError(str(e)) from e
        except AccountsUnavailable as e:
            raise UserFacingError("The clan service did not answer. Try again in a minute.") from e
        if not c:
            raise UserFacingError("There's no clan with the tag **%s**." % md(tag[:8]))
        await interaction.followup.send(embed=clan_card(self.cfg, c, stats=await self._record(c.get("tag"))))

    @group.command(name="list", description="Clans by size, or the ones matching a name or tag")
    @app_commands.describe(search="Part of a clan name or tag")
    async def list_(self, interaction: discord.Interaction, search: app_commands.Range[str, 0, 24] = ""):
        self._need()
        await interaction.response.defer()
        try:
            data = await self.api.clans(search)
        except AccountsRefused as e:                  # clans not open yet, and the like: the service's own words
            raise UserFacingError(str(e)) from e
        except AccountsUnavailable as e:
            raise UserFacingError("The clan service did not answer. Try again in a minute.") from e
        await interaction.followup.send(embed=directory_card(self.cfg, data, search))

    @group.command(name="invite", description="Invite a member to your clan (officers and the leader)")
    @app_commands.describe(member="The Discord member to invite; they need a Hard Cover account")
    async def invite(self, interaction: discord.Interaction, member: discord.Member):
        await interaction.response.defer(ephemeral=True)
        self._need()
        try:
            target = await self.api.lookup(member.id)
        except AccountsUnavailable as e:
            raise UserFacingError("The clan service did not answer. Try again in a minute.") from e
        if not target or not target.get("name"):
            raise UserFacingError("%s has no Hard Cover account yet. They can make one on %s/account." % (member.mention, self.cfg.site))
        v = await self._act(interaction.user.id, "invite", {"who": target["name"]})
        tag = (v.get("clan") or {}).get("tag", "")
        text = "%s is invited to **[%s]**. They accept with `/clan join %s`, on the website or in the launcher." % (
            member.mention, safe(tag, 5), safe(tag, 5))
        await interaction.followup.send(embed=embeds.notice("Invite sent", text, embeds.GREEN), ephemeral=True)
        try:
            await member.send(embed=embeds.notice("Clan invite", "**%s** invited you to **[%s] %s**. Accept with `/clan join %s` "
                                                  "or on [the clans page](%s)." % (
                                                      safe(interaction.user.display_name), safe(tag, 5),
                                                      safe((v.get("clan") or {}).get("name"), 24), safe(tag, 5), clan_url(self.cfg, tag))))
        except (discord.Forbidden, discord.HTTPException):
            pass                                     # DMs closed: the invite is waiting for them anyway

    @group.command(name="join", description="Accept a clan's invite, or join a clan that is open to all")
    @app_commands.describe(tag="The clan's tag")
    async def join(self, interaction: discord.Interaction, tag: str):
        await interaction.response.defer(ephemeral=True)
        tag = self._tag(tag)
        v = await self._act(interaction.user.id, "view")
        action = "accept_invite" if any((i.get("tag") or "").upper() == tag for i in v.get("invites") or []) else "join"
        r = await self._act(interaction.user.id, action, {"clan": tag})
        c = r.get("clan") or {}
        text = "You're in **[%s] %s**." % (safe(c.get("tag"), 5), safe(c.get("name"), 24))
        await interaction.followup.send(embed=embeds.notice("Welcome", text, embeds.GREEN), ephemeral=True)

    @group.command(name="apply", description="Apply to a clan that takes applications")
    @app_commands.describe(tag="The clan's tag", note="A short note for its officers")
    async def apply(self, interaction: discord.Interaction, tag: str, note: app_commands.Range[str, 0, 140] = ""):
        await interaction.response.defer(ephemeral=True)
        tag = self._tag(tag)
        await self._act(interaction.user.id, "apply", {"clan": tag, "note": note})
        text = "Your application to **[%s]** is with its officers. They answer on the website or in the launcher." % md(tag)
        await interaction.followup.send(embed=embeds.notice("Application sent", text, embeds.GREEN), ephemeral=True)

    @group.command(name="leave", description="Leave your clan")
    @app_commands.describe(confirm="Type your clan's tag to confirm")
    async def leave(self, interaction: discord.Interaction, confirm: str):
        await interaction.response.defer(ephemeral=True)
        mine = await self._tag_of(interaction.user.id)
        if not mine:
            raise UserFacingError("You're not in a clan.")
        if confirm.strip().strip("[]").upper() != mine.upper():
            raise UserFacingError("Type your clan's tag, **%s**, to confirm." % md(mine))
        await self._act(interaction.user.id, "leave")
        e = embeds.notice("You left the clan", "Clan matches stay locked for 7 days after leaving a clan.")
        await interaction.followup.send(embed=e, ephemeral=True)

    # ------------------------------------------------------------ staff: the old teams move over, once
    @group.command(name="migrate", description="Move the bot's old teams into account clans (staff; a dry run first)")
    @app_commands.describe(apply="Off: only show what would happen. On: make the clans and tell members without an account")
    @staff_only()
    async def migrate(self, interaction: discord.Interaction, apply: bool = False):
        await interaction.response.defer(ephemeral=True)
        self._need()
        teams = self.team_payload()
        if not teams:
            raise UserFacingError("There are no old teams to move.")
        try:
            r = await self.api.import_teams(teams, dry_run=not apply)
        except AccountsUnavailable as e:
            raise UserFacingError("The clan service refused: %s" % e) from e
        rows = r.get("teams") or []
        counts = {}
        for x in rows:
            counts[x.get("result")] = counts.get(x.get("result"), 0) + 1
        lines = []
        for x in rows[:20]:
            line = "**[%s] %s**: %s" % (safe(x.get("tag"), 5), safe(x.get("name"), 24), x.get("result"))
            if x.get("why"):
                line += " (%s)" % safe(x["why"], 80)
            elif x.get("noAccount"):
                line += ", %d without an account" % len(x["noAccount"])
            lines.append(line)
        head = ", ".join("%d %s" % (n, k) for k, n in sorted(counts.items()))
        told = 0
        if apply:
            told = await self.tell_unlinked(rows)
        text = head + "\n\n" + "\n".join(lines)
        if apply:
            text += "\n\nTold %d member%s without an account by DM. Set `teams.closed` to true in the config to close the old teams." % (
                told, "" if told == 1 else "s")
        else:
            text += "\n\nNothing changed. Run `/clan migrate apply:True` to do it."
        e = embeds.notice("Team migration" + ("" if apply else " (dry run)"), text[:4000])
        await interaction.followup.send(embed=e, ephemeral=True)

    def team_payload(self) -> list[dict]:
        out = []
        for t in self.bot.store.teams("", 500):
            out.append({"id": t["id"], "name": t["name"], "tag": t["tag"], "captain": str(t["captain"]),
                        "members": [str(u) for u in self.bot.store.team_members(t["id"])],
                        "rating": float(t["rating"]), "wins": int(t["wins"]), "losses": int(t["losses"])})
        return out

    async def tell_unlinked(self, rows: list[dict]) -> int:
        told = 0
        for x in rows:
            if x.get("result") != "created":
                continue
            for uid in x.get("noAccount") or []:
                user = self.bot.get_user(int(uid)) if str(uid).isdigit() else None
                if user is None:
                    continue
                try:
                    await user.send(embed=embeds.notice(
                        "Your team is now a clan",
                        "**[%s] %s** moved to Hard Cover clans. Make a free account on %s/account within 30 days and ask an officer "
                        "for an invite to stay on the roster." % (safe(x.get("tag"), 5), safe(x.get("name"), 24), self.cfg.site)))
                    told += 1
                except (discord.Forbidden, discord.HTTPException):
                    pass
        return told


async def setup(bot):
    await bot.add_cog(ClanHub(bot))
