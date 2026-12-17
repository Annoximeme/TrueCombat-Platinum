"""Commands every phase has: /help, listing only what is switched on right now."""

from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from .. import embeds


def help_embed(cfg, staff: bool) -> discord.Embed:
    e = discord.Embed(title="Hard Cover bot", colour=embeds.RED)
    if cfg.live:
        e.description = (
            "`/profile` · rank, rating and recent form, yours or anyone's\n"
            "`/top` · `/season` · the all-time board and this season's race\n"
            "`/achievements` · what you've unlocked and what's next\n"
            "`/compare` · two players side by side\n"
            "`/servers` · `/matches` · `/recap` · who is on, the latest matches, the week in numbers\n"
            "`/link` · connect your game profile for your rank role")
        e.add_field(name="Play together", value=(
            "`/pickup join` · queue for a balanced competitive match\n"
            "`/clan info` · `/clan list` · clans and their rosters\n"
            "`/scrim challenge` · `/tournament bracket` · `/tournament play`\n"
            "`/events` · upcoming events and playtests"), inline=False)
        e.add_field(name="Stay in the loop", value=(
            "`/notify` · choose your pings\n"
            "`/alerts player` · `/alerts map` · `/alerts rank` · personal alerts by DM"), inline=False)
        e.add_field(name="Help and feedback", value=(
            "`/ask` · instant answers about the game\n"
            "`/bug` · `/suggest` · `/suggestion top`\n"
            "`/appeal` · appeal a game ban"), inline=False)
    else:
        e.description = (
            "Hard Cover is in development, so for now this bot keeps you close to it.\n\n"
            "`/notify` · choose your pings: news, playtests, events\n"
            "`/events` · upcoming playtests and community nights\n"
            "`/ask` · instant answers about the game\n"
            "`/suggest` · `/suggestion top` · ideas, and what the community wants most\n"
            "`/bug` · report a problem from a playtest build")
        e.set_footer(text="Stats, ranks, pickup matches and clans switch on when the servers do.")
    if staff:
        lines = ["`/event create` · `/event cancel`",
                 "`/setup roles` · `/setup panel` · `/setup check`",
                 "`/suggestion status` · `/mod raid` · `/mod automod`",
                 "`/diary post` · `/release announce` · `/release notes`",
                 "`/staff ...` · `/health now` · `/health dm`"]
        if cfg.live:
            lines += ["`/admin ...` · `/link-admin` · `/pickup end` · `/pickup reset` · `/pickup servers`",
                      "`/tournament create` · `start` · `result` · `cancel` · `/scrim result`",
                      "`/mapvote start` · `/mapvote close` · `/chat`"]
        e.add_field(name="Staff", value="\n".join(lines), inline=False)
    return e


class Core(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="help", description="What this bot can do")
    async def help(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            embed=help_embed(self.bot.cfg, self.bot.is_staff(interaction.user)), ephemeral=True)


async def setup(bot):
    await bot.add_cog(Core(bot))
