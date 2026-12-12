"""Clan matches (bot 1.8.0, game 0.43.0, accounts 1.10.0): staff start a match between two account clans on a free
pickup match server.

The pickup module picks the server, sets it up (password, competitive rules, pickup teams, map, team names) and sends
each listed player the join details. This module then writes the roster lock the game reads,
<clanmatch_dir>/current.txt (TCPCLANMATCH1, see game_src/native/tcp_clans_core.h), and sets g_clanMatch 1 by rcon:
from then on only verified members of the two clans (ready for clan matches, from clans.txt) can play, each on their
clan's side, and the match does not move anyone's personal Ranked rating. When the match ends (or is called off) the
file is removed and g_clanMatch goes back to 0.

Needs, per pickup server, "clanmatch_dir": the clanmatch folder in that server's home (for example
/var/lib/tcpgame/match1/home/tcetest/clanmatch), writable by the bot's user. Without it a server is not used for
clan matches.
"""

from __future__ import annotations

import logging
import os
import re
import tempfile
import time

import discord
from discord import app_commands
from discord.ext import commands

from .. import embeds
from ..bot import UserFacingError, staff_only
from ..sources import AccountsRefused, AccountsUnavailable

log = logging.getLogger("tcpbot.clanmatch")
TAG = re.compile(r"[A-Z0-9]{2,5}")
MENTION = re.compile(r"<@!?(\d{15,21})>")
MAX_SIDE = 8


def match_file(match_id: str, expires: int, a: tuple[int, str], b: tuple[int, str], written: int | None = None) -> str:
    """The roster lock: side a starts as the Terrorists (the pickup's red team), side b as the SpecOps."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,24}", match_id):
        raise ValueError("bad match id")
    for cid, tag in (a, b):
        if not (isinstance(cid, int) and 1 <= cid <= 999999999 and TAG.fullmatch(tag or "")):
            raise ValueError("bad clan")
    if a[0] == b[0]:
        raise ValueError("a clan cannot play itself")
    return "TCPCLANMATCH1 %d\nmatch %s %d\nside a %d %s\nside b %d %s\n" % (
        int(written if written is not None else time.time()), match_id, int(expires), a[0], a[1], b[0], b[1])


def write_atomic(folder: str, text: str) -> str:
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".current-", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="ascii") as f:
            f.write(text)
        os.chmod(tmp, 0o644)
        path = os.path.join(folder, "current.txt")
        os.replace(tmp, path)
        return path
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def mentions(text: str) -> list[int]:
    out = []
    for m in MENTION.finditer(text or ""):
        uid = int(m.group(1))
        if uid not in out:
            out.append(uid)
    return out


class ClanMatch(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cfg = bot.cfg

    @property
    def api(self):
        return getattr(self.bot, "accounts", None)

    def pickup(self):
        p = self.bot.get_cog("Pickup")
        if p is None or not self.cfg["pickup"]["enabled"]:
            raise UserFacingError("The pickup match servers are off, so clan matches cannot run.")
        return p

    def folder(self, server_key: str) -> str:
        s = next((s for s in self.cfg["pickup"]["servers"] if s.get("key") == server_key), None) or {}
        return str(s.get("clanmatch_dir") or "")

    async def clan_id(self, tag: str) -> int:
        """The id of a live clan by its exact tag (staff list, /internal/clans/list)."""
        try:
            rows = (await self.api.clans_staff(tag)).get("clans", [])
        except AccountsRefused as e:
            raise UserFacingError(str(e)) from e
        except AccountsUnavailable as e:
            raise UserFacingError("The clan service did not answer. Try again in a minute.") from e
        for r in rows:
            if r.get("tag") == tag and r.get("state") in ("active", "frozen"):
                return int(r["id"])
        raise UserFacingError("There is no clan [%s]." % tag)

    async def clan_of(self, uid: int) -> str | None:
        try:
            v = await self.api.clan_act(uid, "view")
        except (AccountsRefused, AccountsUnavailable):
            return None
        return ((v or {}).get("clan") or {}).get("tag")

    async def start(self, tag_a: str, tag_b: str, red: list[int], blue: list[int], mapname: str | None,
                    channel_id: int) -> dict:
        if self.api is None or not self.api.ready:
            raise UserFacingError("Clans are not connected to the bot yet.")
        p = self.pickup()
        if not any(self.folder(s["key"]) for s in self.cfg["pickup"]["servers"]):
            raise UserFacingError("No pickup server has a clanmatch_dir in the config, so clan matches cannot run.")
        tag_a, tag_b = tag_a.strip().strip("[]").upper(), tag_b.strip().strip("[]").upper()
        if not (TAG.fullmatch(tag_a) and TAG.fullmatch(tag_b)) or tag_a == tag_b:
            raise UserFacingError("Name two different clan tags (2 to 5 letters or digits).")
        if not red or not blue or len(red) > MAX_SIDE or len(blue) > MAX_SIDE or set(red) & set(blue):
            raise UserFacingError("Mention 1 to %d players for each clan, nobody on both." % MAX_SIDE)
        ids = (await self.clan_id(tag_a), await self.clan_id(tag_b))
        wrong = []
        for tag, team in ((tag_a, red), (tag_b, blue)):
            for uid in team:
                if await self.clan_of(uid) != tag:
                    wrong.append("<@%d> is not in [%s]" % (uid, tag))
        if wrong:
            raise UserFacingError("Only members can play for a clan: " + "; ".join(wrong[:6]) + ".")
        meta = {"clanmatch": {"tags": [tag_a, tag_b], "ids": list(ids)}}
        match = await p.start_custom("ClanMatch", "Clan match · %s vs %s" % (tag_a, tag_b), red, blue,
                                     ["[%s]" % tag_a, "[%s]" % tag_b], channel_id, mapname, meta)
        if match is None:
            raise UserFacingError("Every match server is busy. Try again when a match ends.")
        if match.get("failed"):
            raise UserFacingError("The match server didn't respond. Try again in a minute, or tell staff.")
        folder = self.folder(match["server"])
        hours = float(self.cfg["clans"].get("match_hours", 3))
        text = match_file("cm%d" % match["id"], int(time.time() + hours * 3600), (ids[0], tag_a), (ids[1], tag_b))
        server = next((s for s in p.servers() if s["key"] == match["server"]), None)
        try:
            if not folder:
                raise OSError("no clanmatch_dir for %s" % match["server"])
            write_atomic(folder, text)
        except OSError as e:
            log.error("clan match %s: could not write the roster lock: %s", match["id"], e)
            await p.finish(str(match["id"]), "The roster lock could not be written on the match server, so the "
                                             "clan match was called off. Staff: check clanmatch_dir.")
            raise UserFacingError("The match server could not take the clan match. Staff have the details in the log.")
        if server is None or await p.rc(server, "set g_clanMatch 1") is None or \
                await p.rc(server, "clanmatch reload") is None:
            await p.finish(str(match["id"]), "The match server didn't take the clan match settings, so the match "
                                             "was called off.")
            raise UserFacingError("The match server didn't respond. Try again in a minute, or tell staff.")
        log.info("clan match %s: [%s] %d vs [%s] %d on %s", match["id"], tag_a, ids[0], tag_b, ids[1], match["server"])
        return match

    async def on_team_match(self, m: dict, row: dict | None, detail: dict | None, note: str | None):
        """Called by the pickup module when the match ends or is called off: lift the roster lock, post the end."""
        folder = self.folder(m.get("server", ""))
        if folder:
            try:
                os.unlink(os.path.join(folder, "current.txt"))
            except FileNotFoundError:
                pass
            except OSError as e:
                log.error("clan match %s: could not remove the roster lock: %s", m.get("id"), e)
        p = self.bot.get_cog("Pickup")
        server = next((s for s in p.servers() if s["key"] == m.get("server")), None) if p else None
        if server:
            await p.rc(server, "set g_clanMatch 0")
        tags = ((m.get("meta") or {}).get("clanmatch") or {}).get("tags") or ["?", "?"]
        title = "Clan match · [%s] vs [%s]" % (tags[0], tags[1])
        if note:
            body = note
        elif row:
            body = "Finished on %s. The result is on the clan pages; personal Ranked ratings did not change." % (
                row.get("map") or m.get("map"))
        else:
            body = "Finished. The result reaches the clan pages when the stats service has it."
        ch = self.bot.text_channel(m.get("channel") or 0) or (p.channel() if p else None)
        if ch:
            await ch.send(embed=embeds.notice(title, body, embeds.STEEL if note else embeds.GOLD))

    group = app_commands.Group(name="clanmatch", description="Clan matches on the pickup match servers (staff)")

    @group.command(name="start", description="Start a clan match: two clan tags and the players for each")
    @app_commands.describe(clan_a="Tag of the clan that starts as the Terrorists", clan_b="Tag of the other clan",
                           players_a="Mention the players for clan A", players_b="Mention the players for clan B",
                           map="Map (optional)")
    @staff_only()
    async def cmd_start(self, interaction: discord.Interaction, clan_a: str, clan_b: str, players_a: str,
                        players_b: str, map: str | None = None):  # noqa: A002
        await interaction.response.defer(ephemeral=True)
        if map and map not in self.cfg["pickup"]["maps"]:
            raise UserFacingError("Pick one of: %s." % ", ".join(self.cfg["pickup"]["maps"]))
        m = await self.start(clan_a, clan_b, mentions(players_a), mentions(players_b), map,
                             interaction.channel_id or 0)
        await interaction.followup.send("Clan match #%d is set up on %s. Players have their join details." % (
            m["id"], m["server"]), ephemeral=True)


async def setup(bot):
    await bot.add_cog(ClanMatch(bot))
