# Hard Cover Discord bot

The community bot for the Hard Cover Discord. It runs on our VPS as a small systemd service and
talks to Discord only; everything else it reads is local to the box.

The bot has two phases, set with `phase` in the config:

| `phase` | What runs |
|---|---|
| `prelaunch` (default) | The community side: welcome, opt-in pings, events and playtests, bug reports and suggestions, instant answers, raid watch, staff tools. Nothing that needs a game server. |
| `live` | Everything above plus the game side: live server cards, profiles and leaderboards, account linking, match reports, seasons, the pickup queue, clans, map votes and the chat bridge. |

Switching is one config line and a restart. Commands that belong to the other phase are not registered,
so members never see a command that cannot answer.

## What it does before launch

| | |
|---|---|
| **Welcome** | New members get a welcome card with the short version of what Hard Cover is, where to read up and the ping buttons. |
| **Pings** | Opt-in roles through `/notify` or the get-started panel: **Dev updates**, **Playtester** and **Event alerts**. |
| **Dev diary** | Every new entry on the website's updates page is posted as a card in the devlog channel within a few minutes: picture, title, the opening paragraphs, pull quote, the week in numbers, the author, a link to the full entry and a **Notify me** button for the Dev updates role. `/diary post` posts an entry again or by hand. |
| **Events and playtests** | `/event create` posts a card with Going / Maybe / Can't make it buttons, a live roster, a slot limit with an automatic waitlist, a matching Discord scheduled event and a reminder 15 minutes before. Times are entered in Belgian time and shown to everyone in their own. |
| **Bug reports** | `/bug` opens a short form. Reports land in a private tracker channel as cards staff move through Confirmed, Fixed, Can't reproduce and so on; the reporter gets a DM on every change. Optionally one click files it as a GitHub issue. |
| **Suggestions** | `/suggest` posts an idea with 👍 / 👎 buttons (one vote per member). Staff mark it Planned, In progress, Shipped or Not planned, and `/suggestion top` lists the most wanted. |
| **Instant answers** | `/ask` answers common questions from answers the team wrote in `tcpbot/faq.py`. No language model, so it never makes things up; anything it can't answer goes to staff with one button. |
| **Raid watch** | Eight joins inside a minute alerts staff with the accounts and their ages, and a button that pauses invites for 30 minutes. `/mod automod` creates Discord AutoMod rules for mention floods, spam and slurs. |
| **Staff** | `/staff` runs through the staff portal as the member who typed it, `/health` shows the service watchdog, `/setup check` shows channels, permissions and config at a glance. |

Everything the bot says is written in `tcpbot/embeds.py`, `tcpbot/faq.py` and the module that owns the
feature, so the voice stays consistent.

## Commands

| Phase | Everyone | Staff (Manage Server) |
|---|---|---|
| Both | `/help` · `/notify` · `/events` · `/ask` · `/bug` · `/suggest` · `/suggestion top` | `/setup roles` · `panel` · `check`, `/event create` · `cancel`, `/suggestion status`, `/mod raid` · `automod`, `/staff ...`, `/health now` · `dm`, `/release announce` · `notes`, `/diary post` |
| Live only | `/profile` · `/top` · `/compare` · `/servers` · `/matches` · `/link` · `/unlink` · `/season` · `/recap` · `/achievements` · `/alerts` · `/pickup` · `/team` · `/scrim` · `/tournament` · `/clan` · `/lfc` · `/chat` · `/appeal` | `/admin`, `/link-admin`, `/account`, `/mapvote`, `/pickup end` · `reset` · `servers` |

Staff commands are hidden from members by default. Server owners can fine-tune who sees what under
Server Settings → Integrations.

## First-time setup

1. **Discord Developer Portal**, the app the bot signs in as:
   * **General Information** → name *Hard Cover*, icon `assets/avatar.png`.
   * **Bot** → Reset Token, copy it. Turn on **Server Members Intent**.
   * **Installation** → Guild Install with scopes `bot` and `applications.commands` and the permissions
     View Channels, Send Messages, Embed Links, Attach Files, Read Message History, Manage Roles,
     Manage Events, Create Events. Manage Server is optional: only `/mod raid` and `/mod automod` need it.
2. **Channels**: copy the ids (Developer Mode → right-click → Copy Channel ID) into the config.
   `staff` must be a private channel.
3. **Install on the VPS** (from this folder):

   ```sh
   sudo ./deploy/install.sh                                  # code, venv, service, starter config
   sudoedit /etc/tcp-discord-bot/config.json                 # guild_id and channel ids
   read -rs T && printf '%s' "$T" | sudo ./deploy/install.sh --token-stdin; unset T
   ```

4. In Discord: `/setup roles`, drag the bot's role above the roles it created, `/setup panel` in the
   get-started channel, then `/setup check`.

On start the bot sets its own name (`bot_name`), profile picture (`assets/avatar.png`), profile banner
and About me, and uploads its emoji. Each is only sent again when it changes.

## Config

`/etc/tcp-discord-bot/config.json` (root:tcpbot, 0640). `deploy/config.example.json` is the pre-launch
starter; `tcpbot/config.py` lists every option with its default. The ones worth knowing:

| Key | Default | |
|---|---|---|
| `phase` | `prelaunch` | `prelaunch` or `live` |
| `guild_id` | none | The Discord server |
| `channels.*` | 0 | `welcome`, `announcements`, `staff`, `events`, `bugs`, `suggestions`, `support`. Each falls back to a sensible channel (`/setup check` lists them); `/suggest` stays off until `suggestions` is set |
| `site_url` / `invite_url` | hardcovergame.com / our invite | Used in buttons and footers |
| `staff_role_ids` | none | Roles that count as staff besides Manage Server |
| `moderation.raid_joins` / `raid_seconds` | 8 / 60 | What counts as a join wave |
| `feedback.github_repo` | "" | `owner/repo` to enable **File on GitHub** on bug cards; the token is stored with `install.sh --secret-stdin github-token` |
| `diary.enabled` / `page` | on / `updates.html` | The dev diary watcher; reads the page from `devlog.site_root` and posts to `channels.devlog` |
| `releases.enabled` / `repo` / `mode` | off / "" / `draft` | Patch-note posts from a GitHub repository's releases. `draft` waits for Publish in the staff channel |
| `timezone` | Europe/Brussels | How staff-entered event times are read |

Live-phase settings (`servers`, `maps`, `linking`, `reports`, `pickup`, `seasons`, `map_votes`,
`chat_bridge`, `clans`, `accounts`) are documented next to their defaults in `tcpbot/config.py`. In the
live phase `python -m tcpbot check` refuses to start until the servers and their channels are set.

The token lives in `/etc/tcp-discord-bot/token` (root, 0600) and reaches the bot as a systemd credential.
It is never in the config, on a command line or in the logs.

## Operations

```sh
journalctl -u tcp-discord-bot -f                      # live log
sudo systemctl restart tcp-discord-bot                # after a config change
sudo -u tcpbot TCPBOT_CONFIG=/etc/tcp-discord-bot/config.json \
     /opt/tcp/discord-bot/venv/bin/python -m tcpbot check      # validate the config
```

State (opt-ins, events, tickets, card message ids) is a single SQLite file, `/var/lib/tcp-discord-bot/bot.db`.
Updating is copying the new code and running `sudo ./deploy/install.sh` again; config, token and state are kept.
`sudo ./deploy/uninstall.sh` removes the service and code, `--purge` also removes config, token and state.

The service runs as the unprivileged `tcpbot` user with a read-only system, no home folder and write
access only to its state folder.

## Look

- **Palette and type** come from the Hard Cover brand kit and live in `assets/tokens.json`: Ink, Ivory,
  Signal red, Steel, Frost, Graphite. Barlow Condensed for headlines, IBM Plex Sans for copy, DM Mono
  for labels (`assets/fonts`, SIL Open Font License).
- **Bot emoji** are drawn by the bot (`tcpbot/cards.py`) and uploaded as application emoji on start
  (`tcpbot/emoji.py`): rank marks, medals, the two team plates and status pips. They use none of the
  server's emoji slots, and changed art is re-uploaded by itself.
- **Welcome and get-started** use Discord's newer message layout (framed card with banner, choices
  and buttons).
- **Image cards** (`/profile`, `/top`, match reports, patch-note banners) are drawn with Pillow. If
  drawing ever fails the bot posts the text version instead.

## Patch-note posts

With `releases.enabled`, each GitHub release of `releases.repo` becomes one framed card: a banner drawn
by the bot, the first sentence of the intro as the heading, up to four headline features, one short line
per remaining section, and **Full patch notes** / **Notify me** buttons. In draft mode staff see the exact
card in the staff channel with Publish / Add patch notes / Skip.

Everything comes from the release body. For a hand-picked post, add this block to it. It is an HTML
comment, so GitHub does not show it:

```
<!-- discord
title: Close Quarters
chips: New map | Battlefield pickups | Firing range
headline: Battlefield pickups | Weapons now drop when a player falls. ... | pickups.webp
summary: Aim and Performance | Instant ADS zoom · New Aim speed option
-->
```

Every line is optional. `headline` is `title | text | picture` (four at most), `summary` is
`section | short line` and replaces the automatic summaries.

## Development

```sh
python -m venv .venv && .venv/bin/pip install --require-hashes -r requirements.lock pytest
.venv/bin/python -m pytest -q
```

The tests build the command tree for both phases offline (Discord's limits on names, descriptions and
options), render every message against Discord's embed limits, and run the background jobs against
fake channels. The pickup queue and a full scrim run against a fake game server on real UDP.
`tests/test_prelaunch.py` also scans the whole folder for names and art that must not come back.
