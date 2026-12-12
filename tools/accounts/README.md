# Player accounts

Optional accounts for TrueCombat: Platinum. Nobody needs one to play. A player who signs in with Discord gets:

1. **Progress that follows them.** Every PC they link adds to one record in the stats service: one rank, one
   rating history, one set of totals. A new PC or a lost key never resets it: link the new PC and everything is back.
2. **A public profile** at `truecombat.eu/u/<name>` (`player.html?u=<name>`), with their Discord name only if they
   turn it on.
3. **A reserved name.** Official servers keep the name for its owner, look-alikes included.

`tcp_accounts.py` is the whole service: Python 3.10+ standard library, one SQLite file. Tests: `python3 test_accounts.py`
(111 checks), `python3 test_accounts_more.py` (102 checks, everything added in 1.1.0), `python3 test_friends.py` and
`python3 test_comments.py` (102 checks, devlog comments, 1.3.0), `python3 test_clans.py` (95 checks, clans, 1.6.0) and
`python3 test_logos.py` (108 checks, clan logos, 1.7.0+; also needs Pillow and `rsvg-convert`); these need the `cryptography`
package to sign like the launcher, the service itself does not. Passkeys are verified by `tcp_webauthn.py` (standard
library only: CBOR, P-256 ECDSA and the WebAuthn checks).

**1.1.0** adds: phone linking by QR code, passkeys as a second way in, the lost-PC button, the service record,
career and rivals on profiles, a shareable match card, name history, Discord role sync, the weekly report,
looking for a squad, bans that follow the account, an accounts-only ranked board, trusted reserved slots and the
clean-record badge.

## Identity

A PC is identified by the game's private Ed25519 key, `profile/etmain/eacid.key`, the key the game already uses for
the Easy Anti-Cheat sign-in. We never see the private key. The **key id** is the first 40 hex digits of SHA-256 of
the 32-byte public key, the same value as the `sub` of the EOS sign-in service.

`cl_guid` is not used for accounts: it is MD5 of `etkey`, every server sees it, and `etkey` can be rebuilt from it.

## How the parts talk

| From | To | What |
| --- | --- | --- |
| Website (`account.html`) | accounts | Discord sign-in, name, settings, link codes, export, delete |
| Launcher | accounts | `POST /api/account/claim`: signs a link code with `eacid.key` |
| Accounts | stats service | `POST /staff/accounts/aliases` (loopback, own token): which key ids are one account, and when |
| Accounts | game servers on the VPS | writes `<home>/tcetest/accounts/names.txt` (reserved names) |
| Game server | stats service | match reports carry the verified `key` per player (game 0.37.0) |
| Stats service | accounts | the answer to the alias push: when each account last played (keeps its name reserved) |
| Discord bot, staff portal | accounts | `GET /internal/lookup?discord=|name=|pid=` (loopback, `X-Accounts-Token`) |

## Routes

All public routes sit under `/api/account/` on **truecombat.eu** itself (a Caddy `handle`), so the session cookie
(`__Host-tcpacct`, HttpOnly, Secure, SameSite=Lax, 30 days) is first-party. Writes need the `X-CSRF` header from
`/me` and are refused from another Origin.

| Route | Who | Does |
| --- | --- | --- |
| `GET login`, `GET callback` | browser | Discord OAuth, scope `identify` only. The Discord token is thrown away after one `/users/@me`. |
| `GET me` | page | signed-in state, account, linked PCs, CSRF token |
| `GET check?name=` | page | is a name free and allowed |
| `POST signup` `{name, visibility, age13}` | page | creates the account and reserves the name |
| `POST name` `{name}` | page | rename: once per 30 days, old name held 30 days; respelling the same name is free |
| `POST settings` `{visibility?, showDiscord?}` | page | public/hidden profile, show Discord name |
| `POST link/start` → `{code, url}` | page | one-time code, 10 minutes; `url` = `truecombat://account/<code>` |
| `GET link/status?code=` | page | `waiting`, `linked`, `expired` |
| `POST claim` `{code, public, signature, label}` | launcher | links the key (hex public key, hex Ed25519 signature) |
| `POST unlink` `{key}` | page | the PC stops counting from now on; matches before stay with the account |
| `GET export` | page | everything about the account as a JSON download |
| `POST delete` `{confirm: name}` | page | removes account, keys, names, sessions, sign-in log |
| `GET profile?u=` | anyone | public profile (name, stats id, Discord if shown) |
| `GET names.json` | anyone | stats id -> account name, public accounts only |
| `GET reserved.txt` | game servers elsewhere | the reserved list (same as `names.txt`) |
| `POST pair/start` `{public, t, signature, label}` → `{pair, url, key}` | launcher | QR linking: `t` = unix time (±300 s), signature over `"TrueCombat account pair v1\n" + t + "\n" + public hex`; `url` = `https://truecombat.eu/account?pair=<32 hex>` for the QR code |
| `GET pair/status?id=` | launcher | `waiting`, `linked` (+ `account`), `refused`, `expired`; poll every 2 s |
| `GET pair/info?id=`, `POST pair/approve`, `POST pair/refuse` `{id}` | page (signed in, on the phone) | shows the PC's label and the first 8 digits of its key id, which the launcher shows too |
| `POST panic` `{confirm: true}` | page | lost or stolen PC: every PC unlinked, every session signed out |
| `POST passkey/register/begin`, `…/finish` | page | add a passkey (max 10). `begin` → `{ticket, options}`; `finish` `{ticket, id, clientDataJSON, attestationObject, label}` |
| `POST passkey/login/begin`, `…/finish` | page | sign in with a passkey (discoverable); sets the session cookie |
| `POST passkey/remove` `{id}` | page | |
| `POST settings` `{weekly}` | page | the opt-in weekly report from the Discord bot |
| `POST lfs` `{on, note, hours}` | page | looking for a squad, 1 to 6 hours, note up to 60 characters |
| `GET lfs.json` | anyone | public accounts looking right now (servers page, bot, launcher server browser) |
| `GET badges.json` | anyone | stats id -> `["clean"]` or `["clean","trusted"]` |
| `GET team.json` | anyone | Team Terminus members with a public account: name, role, stats id (config `team`: Discord id -> role) |
| `GET bans.txt`, `GET trusted.txt` | game servers | see *Bans and trusted slots* |
| `GET /internal/roles`, `/internal/weekly`, `/internal/bans`; `POST /internal/ban`, `/internal/unban` | Discord bot, staff portal (loopback, `X-Accounts-Token`) | role sync, weekly report list, staff sanctions |
| `GET /internal/idle`; `POST /internal/idle/warned` `{discord}` | Discord bot (loopback, `X-Accounts-Token`) | idle-account warnings: see *Idle accounts* below |

## Progress follows you (stats service)

`tools/server-bridge/tcp_stats.py`:

* A tcp-match/2 player with `"key": "<40 hex>"` is filed under `player_id("key:" + key)` instead of the guid id.
* **Learned keys:** a verified match that shows a guid together with a key records the pair (table `guid_keys`),
  and the guid's whole history moves onto the key, so nobody loses what they earned before 0.37.0. A guid seen with
  several keys moves only when those keys are one player (linked to the same account at some time). Otherwise it moves
  to nobody and goes to the review queue: a copied guid cannot carry someone else's history to another key.
* **Aliases** from the account service map a key id to the account's stats id (`player_id("acct:" + account id)`) for
  the time it was linked (`since`, `until`). A change rebuilds the stats (`recompute`).
* Two ids of one player in the same match each keep their own id for that match and go to the review queue.
* Reports are stored with the ids they arrived with (`pid0`), so a rebuild applies the current links again.
* `export_ratings` writes every own id of a merged player with the merged rating, so `g_balanceSkill` still finds them.
* The answer to an alias push carries `seen`: the last match of each account's stats id. The account service counts it
  as activity.

## Reserved names

* 3 to 20 characters after colour codes: letters, digits, space and `- _ . [ ] * |`.
* Compared by a **skeleton**: NFKC, lower case, `0`=o `1 l !`=i `3`=e `4 @`=a `5 $`=s `7`=t `8`=b `9 6`=g `2`=z,
  separators dropped, repeated letters once. `RaziC*`, `r4z1c`, `R a z i c` and `Raazic` collide.
* Blocked: studio and staff words anywhere (admin, staff, moderator, official, truecombat, terminus, console, server,
  support, anticheat, devteam), some whole names (mod, gm, dev, owner, system, ...), anything starting with `player`
  (the game's fallback names), and a short abuse list.
* A name with no sign-in and no match for 12 months is released (the account stays). The next sign-in takes it back
  if nobody has claimed it meanwhile; otherwise the account page asks for a new one. A released name is not shown on
  leaderboards (`names.json`).

`names.txt` (also `GET /api/account/reserved.txt`):

```
TCPNAMES2 <unix time written>
<32 hex: sha256("tcp-name:" + skeleton)[:32]> <key tag>,<key tag>   ("-" = nobody may use it)
```

key tag = `sha256("tcp-namekey:" + key id)[:24]` hex. Only hashes are listed: the file names no account, and its key
tags cannot be matched to anyone's stats id (a key's stats id is derived from the key id itself). The file is written
mode 0644 into a setgid `tcpgame` folder.

## Bans, clean record and trusted slots

* A ban (`POST /internal/ban {account|discord|key, kind: ban|suspend, reason, days, by}`) is stored with a hash of the
  Discord id (`sha256("tcp-ban:" + id)[:32]`) and the key ids of the account's PCs. It survives deleting the account,
  so a banned player cannot start over with the same Discord. While it runs: signed out everywhere, profile hidden,
  no signup, no linking, and PCs linked later are banned too. Kept until it ends; permanent bans are kept for good
  (the privacy page must say so: launch checklist).
* `bans.txt`: `TCPBANS1 <time>`, then `<key tag> <until unix time, 0 = permanent>` per line.
* **Clean record** badge: account at least 30 days old, 20 matches, no sanction in 90 days. **Trusted**: clean, 60 days,
  50 matches. `trusted.txt`: `TCPTRUST1 <time>`, then one key tag per line. Official servers let a trusted player take
  a reserved slot.
* `badges.txt`: `TCPBADGES1 <time>`, then `<key tag> clean` or `<key tag> clean,trusted` per line, for the linked PCs
  of public accounts with a badge (hidden accounts are left out, like `badges.json`). The game server shows the
  clean-record tick from it. Written with `names.txt`, `bans.txt` and `trusted.txt` into every `reserved_dirs` folder
  (`<home>/tcetest/accounts/`, mode 0644).
* **Trusted slots** are kept by the game server, not the engine: `g_trustedSlots N` (default 0) holds the last N slots
  after `sv_privateClients` for trusted keys. The engine's `sv_privateClients` slots stay password-only.
* Game protocol (0.37.0): the client answers `tcp_idauth <public hex> <signature hex> <address>`. The third word is the
  address it signed (as in `tcp_staffauth`), so the server can check the signature was made for this server. The client
  also sends its public key in userinfo `tcp_idk`, so a server can see a trusted claim when the player connects; a player
  admitted on that claim and not verified as that key within 10 s is dropped.
* Ranked board with accounts only: stats env `TCP_STATS_RANKED_ACCOUNTS_ONLY=1`, or `leaderboard.json?who=accounts`.

## Profiles (stats service)

`medals.json`, `career.json`, `rivals.json` and `week.json` (`?id=<stats id>`) on the stats API. Medals use the same
keys, names and rules as the Discord bot's achievements. The match page draws a 1200 x 630 share card in the browser.

## Game and launcher (0.37.0)

Nothing here ships in 0.36.0.

**Game server (qagame)**, reusing the staff-badge challenge code and Monocypher already in the game:

1. After the first snapshot the server sends `tcp_idchal <nonce>` (32 random hex). The client answers
   `tcp_idauth <public hex> <signature hex> <address>`, signature = Ed25519 over
   `"TrueCombat identity v1\n" + nonce + "\n" + <cl_currentServerIP>`. Same flood-protect timing as the staff badge.
2. A good answer sets the client's verified key id. The tcp-match/2 writer adds `"key": "<key id>"` to that player.
3. Every 60 s the server re-reads `tcetest/accounts/names.txt` if its mtime changed. On connect, on a name change and
   when the key is verified: skeleton the clean name (same rules as `skeleton()` here; a C test vector file is
   generated from `test_accounts.py`), hash it, and if the hash is listed and the client's verified key is not in its
   list (compare `key_tag(verified key id)`), rename the client to `Player` + 4 digits and print one line: "That name is reserved by its owner." A client
   that has not answered the challenge within 10 s counts as unverified.

**Client (cgame/engine):** answer `tcp_idchal` with `eacid.key` (already loaded for EOS).

**Launcher 2.2.0:** handle `truecombat://account/<32 hex>`: show "Link this PC to your TrueCombat account?" with
Link / Cancel, then sign `"TrueCombat account link v1\n" + code + "\n" + <public hex>` with `eacid.key` and POST
`{code, public, signature, label}` to `https://truecombat.eu/api/account/claim`; `label` = the Windows computer name
unless the player edits it. Show the account name from the answer. Bump `platinum_launcher_version.h`.

**Launcher 2.2.0, more:** *Link with phone* (POST `pair/start`, show the `url` as a QR code plus the 8-digit key code,
poll `pair/status`); a profile switcher for shared PCs (one `eacid.key` per Windows-side profile folder, picked before
launch); the servers tab shows `lfs.json`.

**Game server, more:** re-read `bans.txt` and `trusted.txt` like `names.txt`; drop a client whose verified key tag is
banned ("This PC is banned from TrueCombat: Platinum."); when a server is full except its reserved slots
(`sv_privateClients`), a trusted key may take one. The scoreboard shows the clean-record tick from `badges.json`
(pushed by the server bridge as a configstring).

## Friends (1.2.0, launcher 3.0)

Opt-in presence and friends lists, in `tcp_friends.py`, same database. `POST /api/account/friends`, signed with the PC's
identity key like pairing (`TrueCombat friends v1`, a millisecond stamp that must grow, 5 minutes clock skew).
Actions: sync, add (friend code `ABCD-1234` or an exact name), accept, decline, remove, invite, leave. A PC linked to an
account is the account, so friends follow the player; linking later moves the PC's friends over. "Leave" (Turn off
Friends in the launcher) deletes every row about the player; a year without the launcher does the same. Privacy:
show online, show server, accept requests, all sent by the launcher and enforced here. Rate limits per IP and per
player; bans by key also close Friends.

## Deploy (VPS)

Needs Gianni's typed go. From the PC: copy `tools/accounts` to the VPS, then

```
sudo ./deploy/install.sh inspect       # port 8095 free? stats code has the alias route? secret present?
sudo ./deploy/install.sh install       # user tcpaccounts, /opt/tcp/accounts, tcp-accounts.service on 127.0.0.1:8095
sudo ./deploy/install.sh stats-link    # token + tcp-bridge drop-in 70-accounts.conf, restarts tcp-bridge
sudo ./deploy/install.sh caddy         # /api/account/* and /u/<name> in the truecombat.eu block (backup + validate)
```

1.2.0 (friends for launcher 3.0) on top of 1.1.1: `install.sh install` again (now also copies `tcp_friends.py`; the
friends tables are added on start, nothing else changes). Test: `python3 test_friends.py`.

1.1.1 (audit fixes) on top of 1.1.0: `install.sh install` again, and `deploy/tcp_stats-accounts-1.1.1.patch` (cache for the
profile routes) against the 1.1.0 stats code.

1.1.0 on top of a running 1.0.x: `install.sh install` again (copies `tcp_accounts.py` and `tcp_webauthn.py`, keeps
the database; new tables are added on start), and patch the stats code with `deploy/tcp_stats-accounts-1.1.0.patch`
(against the 1.0.2 stats code; back up `stats.db` first).

The VPS stats code is **not** a main checkout: patch the `tcp_stats.py` hunks from this change into
`/opt/tcp/server-bridge`, never copy main over it. Back up `stats.db` first; the first alias push rebuilds the stats.

The Discord app is the staff portal's (client id 1569008112407683072); its redirect list has
`https://truecombat.eu/api/account/callback`. The client secret is copied from the staff portal on install.

If the site's Content-Security-Policy header limits `connect-src`, it must include `'self'`.

## Launch checklist (with 0.37.0)

1. Privacy page: a section on accounts (what is kept, why, how long, export and delete, passkeys, how long bans are
   kept) in all five languages.
2. Nav: an *Account* entry; devlog post; roadmap item moves to shipped.
3. Official servers on 0.37.0 (key challenge + reserved names), launcher 2.2.0 live.
4. Discord bot reads Discord links from `/internal/lookup` (no in-game `/link` code needed for account holders).

## Idle accounts

An account with no sign-in and no match for two years (`IDLE_DELETE_DAYS` = 730) is deleted, the same way as the
Delete button. It is never deleted without a warning: from 700 idle days `GET /internal/idle` lists it, the Discord
bot sends a DM and reports back with `POST /internal/idle/warned` (a closed DM still counts, there is no other way to
reach the player). The hourly tidy deletes it once it has been warned at least 30 days (`IDLE_WARN_DAYS`) and is
still idle. Signing in or playing again clears the warning. Without the bot running, nothing is ever deleted.
A year of inactivity still releases the reserved name, as before.

## Devlog comments (1.3.0)

`tcp_comments.py`, same database and sign-in. Players with an account comment under devlog posts on truecombat.eu;
anyone can read. One conversation per post slug, shared by every language of the site. Routes and states are listed
at the top of `tcp_comments.py`.

* **Text:** plain, 2 to 1,000 characters, line breaks kept. The page escapes it; links are never made clickable.
* **Replies** one level deep, **likes** (not your own), **edit** for 15 minutes, **delete** any time,
  **report** (spam, abuse, cheats, other; 10 a day).
* **Held for staff:** the first comment of an account with no linked PC (until staff publish one), a word-filter
  hit (the abuse list for names plus config `comments.words`), a link from an account with no linked PC.
  Team Terminus (config `team`) is never held or rate limited.
* **Pace:** 1 comment per 20 s, 8 an hour, 30 a day per account; 20 an hour per address (memory only); the same text
  twice in a day is refused; 60 likes an hour.
* **Reports:** 3 open reports from different accounts hide a comment until staff decide (team comments excepted).
* **Staff** (portal, loopback, token `comments-token` that reaches `/internal/comments/*` and, from 1.7.0, the clan staff routes `/internal/clans/*`
  except `discord`): publish, hide,
  restore, remove, dismiss reports, pin one comment per post, pause a player (days or for good), close a post,
  reply as themselves.
* **Which posts:** with `comments.site_root` set, a slug is open only when `<site_root>/devlog-<slug>.html` exists and
  carries `data-comments="on"` (build.py writes it; front matter `comments: off` writes `off`). Staff can also close
  a post. Read again every 5 minutes.
* **Privacy:** no IP addresses stored. Deleting the account (by the player or the two-year idle rule) deletes its
  comments; one with replies stays as an empty, nameless "deleted" line while replies hang under it. Likes, reports,
  pauses go too. Staff-removed comments are kept 90 days (appeals), closed reports 90 days, held comments nobody
  reviewed 30 days. `GET export` includes comments, likes, reports sent and any pause. Deleting an account now also
  removes its Friends data (before 1.3.0 it waited for the one-year purge).
* **Sign-in from a post:** `GET login?next=/devlog-<slug>.html` (any language folder) returns the player to the post's
  comments; a new player makes the account first and `account.html?next=` sends them back.

Deploy: `install.sh install` (copies `tcp_comments.py`, makes `comments-token`), then `install.sh comments` (sets
`site_root`, restarts), then the staff portal's `install.sh accounts-link`.

## Clans (1.6.0)

`tcp_clans.py`, same database and sign-in. Off until config `clans.enabled` is true (every player-facing clan route answers 404
until then). Actions and routes are listed at the top of `tcp_clans.py`.

* **A clan belongs to accounts.** One clan per account. Starting one needs a linked PC and 10 verified matches
  (`clans.min_matches`), one new clan per 30 days. No limit on members (`clans.max_members` sets one if ever needed); 5 officers, one more per
  10 members past 50.
* **Staff clans:** Team Terminus (config `team`, or Discord ids in `clans.staff`) start a clan without a linked PC, the
  match count or the 30-day wait, and may use the reserved words (TT, Terminus, Staff ...) for an official clan. The
  name filter still applies; the clan's audit log marks the creation as staff.
* **Name** 3 to 24 characters, **tag** 2 to 5 letters or digits, both matched by look-alike skeleton against live
  clans, the reserved list (built in plus staff additions) and the name filter. Leaders change each once per 90 days;
  a dropped name or tag stays with its clan for 30 days, a disbanded clan's for 30 days.
* **Roles:** leader, officer, member, recruit (the first 7 days, or until an officer promotes). Officers invite, take
  applications, edit settings, promote recruits and remove members and recruits; the leader also makes and demotes
  officers, renames, retags, hands over and disbands (typing the clan name). A leader who leaves passes the lead to the
  longest-serving officer, else member; a leader idle 30 days passes it to an active member. An empty clan disbands.
* **Ways in:** invite by exact name, player id or friend code (7 days, 20 open per clan, 10 sent an hour), application
  (3 open per player, 14 days, a 140-character note, 7 days before re-applying after a decline), or open join.
  A player can block a clan: its invites never arrive and the inviter is not told.
* **Rated play:** a member can play clan matches 72 hours after joining, and not within 7 days of leaving a clan
  (`eligible`, `eligibleIn` on the roster, members only).
* **Moderation:** reports on name, tag, description, emblem or conduct (10 a day). Reports from 3 established players
  (the creation bar) hide that field until staff decide; a hidden tag also leaves `clans.txt`. Staff (portal,
  `/internal/clans/*`): rename, retag, clear text, freeze (no roster or settings changes, no disband), unfreeze,
  disband, remove a member, reserve words, unhide, close reports. Every change is in the clan's audit log (1 year).
* **Game servers:** `clans.txt` next to `names.txt` in every `reserved_dirs` folder: `TCPCLANS1 <time>`, then
  `<key tag> <clan id> <TAG> <colour 0-21> <role l|o|m|r> <ready from>` per linked PC of every member (`<ready from>`,
  1.10.0: the unix time the member may play clan matches from). Banned accounts are left out. `clanlogos.txt` beside
  it (1.10.0): `TCPCLANART1 <time>`, then `<clan id> <shape 0-7> <icon 0-23> <c1 0-21> <c2 0-21> <logo sha256 or ->`
  per clan in `clans.txt` whose emblem is not hidden.
* **Launcher:** `POST /api/account/clans`, signed with the PC key like Friends (`TrueCombat clans v1`, fields `t`,
  `public`, `action`, `args` as a JSON string up to 2 KB; the stamp must grow per PC; 5 minutes clock skew).
* **Website:** `GET clans.json` (directory: `q`, `region`, `recruit`, `offset`), `GET clan.json?tag=`, `GET clan/me`,
  `POST clan/act` (`{action, args}`, CSRF). Public rosters show accounts set to hidden as "Private member".
* **Discord bot:** `POST /internal/clans/discord` `{discord, action, args}` acts for the account that Discord user
  signs in with. Once, bot 1.6.0 moves its old teams over with `POST /internal/clans/import {teams, dry_run}` (the bot's
  token only; a dry run unless `dry_run` is false): a team whose captain has an account becomes a clan with its name and
  tag when both pass the checks, members with an account join, the ladder record goes to the clan's audit log, and
  members without an account are named back. A team is imported at most once.
* **Privacy:** deleting an account takes it out of its clan and removes its invites, applications, blocks and reports;
  the audit log keeps the action under "deleted". `GET export` has a `clan` section. Closed invites and applications
  go after 30 days, a disbanded clan's description and emblem after 90.

Deploy: `install.sh install` (now also copies `tcp_clans.py`; tables are added on start), then set
`"clans": {"enabled": true}` when the website and launcher pages are live. Needs Gianni's typed go.

## Clan logos (1.7.0)

1.7.1: the image worker no longer sets the setgid bit on its answer folders. The worker unit's `RestrictSUIDSGID=yes`
refused that call, so every job crashed the worker. The folders inherit setgid and group `tcplogo` from the outbox, and
`test_logos.py` now runs under the same rule.

1.7.2: the service copies a finished logo from the worker's outbox into the store file by file. Under systemd these
are separate mounts, so a rename fails, and `shutil.move`'s fallback copied the folder's setgid mode, which the
unit's `RestrictSUIDSGID` refuses. Every logo then timed out as "took too long". The tests now run with setgid
spool folders and refuse such a move like the unit does.

1.7.3: staff may review the logo of an official clan that staff started (the team's own clan). The rule that
staff never review their own clan's logo still holds for every player clan.

1.7.4: a public profile's `clan` now carries the clan card the website draws: `tag` (always, for the link to the
clan page), `showTag` (false while reports hide the tag), `name`, `colour`, `emblem`, `logo` and the player's `role`.
Before, a hidden tag came back as null and the colour, emblem and logo were missing.

1.8.0: a watchdog for clans and logos (`tcp_health.py`). Every minute it checks the logo worker's heartbeat
(`outbox/.heartbeat`, and a crash loop: 3 starts in 10 minutes), systemd failure markers (`/var/lib/tcp-alerts`, written by
`tcp-alert@.service` through `OnFailure=`; `install.sh health`), logos stuck in the inbox or timed out, failures handing
logos to the review queue, the share of clan requests that end in a 500, the media host, disk space, and logos waiting for
review over a day. A change of state becomes an event (30 minutes quiet after an alert, a reminder every 6 hours while it
lasts, one "recovered"). The bot and the staff portal read `GET /internal/health`, `GET /internal/health/events?after=` and
acknowledge systemd failures with `POST /internal/health/ack`. The watchdog also moves finished logos on every minute, so
they reach the review queue without anyone opening a page. Config: `"health": {"enabled", "alerts_dir", "media_check",
"media_url"}`, all optional.

1.8.0: clan notifications (`tcp_clan_events.py`). Clan and logo changes write one row per person to tell into
`cl_events`, in the same transaction as the change, never to the person who acted. Kinds: `invite` (the invitee),
`invite_answer`, `application`, `member_joined`, `member_left` (leader and officers), `application_answer` (the applicant),
`role` (promoted, demoted, removed; a removal never says by whom), `leader` and `disbanded` (the whole clan), `logo`
(approved, rejected or taken down, with the reason; leader and officers), `hidden` (a field hidden by reports or shown
again; the leader) and `recruit_done`. Rows hold the person's account, not a name, so the feed shows the current name and
a deleted account shows nobody. Website: `GET clan/events` (the last 30, unread count), `POST clan/events/read {upto}`,
`GET`/`POST clan/notify` (Discord DM switches: a master switch and one per kind; on by default for invites,
applications, answers, roles, leader, disbanded, logo and hidden). The bot: `GET /internal/clan-events/dm` hands out the
rows to send now, grouped per player, after the preferences, a 2-minute cooldown per player (bursts merge), a cap of 10
DMs a day and a 1-hour staleness limit; `POST /internal/clan-events/sent {sent, closed}` marks them, and a closed DM backs
off for a week (switching DMs on again lifts it). Rows go after 90 days; account deletion and export include them.
The portal's token does not reach the bot routes.

1.8.0: clan records. Every alias push to the stats service also carries `clans`: each live clan's id, tag and members
(stats id, join time, and the name only for a public profile). The stats service builds the clan page's numbers from it
(`GET /clan.json?tag=` and `GET /clans-activity.json` on the stats bridge).

1.8.0: looking for a clan (`tcp_clan_lfc.py`). A public account with 5+ verified matches and no clan lists itself
(`GET`/`POST lfc`: region, up to 3 languages, play times as 6 local blocks stored as UTC hours, modes, a 140-character
note through the same filter as clan descriptions). A listing lasts 30 days, renews with one click and ends when the
player joins a clan. Fit score 0-100: region 30, shared language 25, play-time overlap 20, rating within the clan's member
range +-150 15 (Ranked ratings with 10+ rated matches arrive with the stats push; unknown scores half), modes 10; a clan
sets its own play times and modes on its Recruit tab (`clan_prefs`), unset scores half. Players see the 10 best
recruiting clans (frozen clans and names or tags under review are left out), leaders and officers the 10 best listed
players (`forClan`). At most 20 invites a day per clan go to listed players. "Not for me" (`skip`) hides a clan from a
player and the player from that clan. `POST lfc/report` by 3 players hides a note until staff clear or dismiss it
(`/internal/clans/lfc-reports`, `/internal/clans/lfc-staff`, portal token). The public profile carries
`lookingForClan`. The bot uses `/internal/clans/discord` with action `lfc`. Tidy, export and account deletion cover it.

1.9.0: the launcher's Clan page (launcher 4.3.0). Every signed launcher answer (`POST /api/account/clans`) also carries
`events` (the unread count and the 10 newest clan updates, as on the website) and, for a player without a clan,
`suggest`: the 3 recruiting clans that fit them best, from their looking-for-clan listing or else by region. The
website's own answers are unchanged. New actions: `find {q}` (leader and officers: up to 8 public profiles whose name
starts with, then contains, 2+ letters or digits, each with rating, matches and "clan" or "invited"), `events_read
{upto}` and `decline_old` (every open application older than 7 days and not yet expired, the applicants told as usual; audited). `invite`
also takes `{friend}`, the 12-character id the friends list shows, which reaches only an account on the inviter's own
friends list. A `create` error about the name or the tag carries `field: "name"` or `"tag"`. The friends list marks
each friend with `account` (a TrueCombat account, not only a PC) and `inClan`, so the launcher offers "Invite to clan"
only where it can work.

1.9.1: view your clan as a visitor. `GET clan.json?tag=X&as=public` is the signed-out answer for anyone, a member of
the clan included: the session is never read, so it can only hold what a visitor gets, plus `"as": "public"`. It is
sent `Cache-Control: public, max-age=30`. Without `as` the answer still depends on the session (members see the names
of private members) and now carries `Vary: Cookie` next to `private, max-age=30`. Any other `as` is a 400. Both forms
share a limit of 300 reads per 10 minutes per address (429 after). `test_clan_public_view.py` checks that the preview
equals the signed-out answer for every clan state and every kind of viewer, and that no member-only field can appear.

1.10.0: clans in game (game 0.43.0). `clans.txt` lines carry a sixth word, the time the member may play clan
matches from (`eligible_from`: 72 hours after joining, not within 7 days of leaving a clan); a reader of five words
is unaffected. New `clanlogos.txt` in every `reserved_dirs` folder, written with the other lists (only when it
changed): each clan's emblem by index (the site's `EMB_SHAPES`, `EMB_ICONS`, `CLAN_COLOURS`) and the SHA-256 of its
approved 512 px logo, which game clients fetch from the media host by that hash and check before showing it. A hidden
emblem leaves the line out, a hidden logo is `-`. Staff can read it at `GET /internal/clans/art`.

`tcp_logos.py` (submissions, review, files), `tcp_logo_doc.py` (the editor document check and the SVG drawn from it),
`tcp_logo_worker.py` (the image worker, its own service) and `logo-lib-1.json` (every shape, icon, pattern and font
outline; built by `tools/logos/build_logo_lib.py`). Off until `logos.enabled` (and `clans.enabled`).

* **Two kinds of logo, one review.** Leaders and officers send a logo made in the website editor (a TCPLOGO1 JSON
  document, checked key by key against the library; see the top of `tcp_logo_doc.py`) or upload a PNG, JPEG or WebP
  (2 MB, 128 to 4096 px a side, no animation). Nothing shows publicly until staff approve it; the clan keeps its
  current logo, or its preset emblem, meanwhile.
* **Uploads never reach a person or a page as sent.** The service checks the signature bytes and hands the file to the
  worker's inbox. The worker (no network, its own user, a system-call filter, 256 MB) decodes it with Pillow limited to
  the three formats, refuses bombs, animation, damage, empty and one-colour images, and draws a brand-new 512 px picture
  from the pixels; it writes PNGs at 512, 256, 128, 64 and 32 px with no metadata, and the original is deleted. Editor
  logos are checked again in the worker and drawn from our own SVG with `rsvg-convert`.
* **Limits:** one logo waiting per clan, 3 a day per clan, 10 uploads a day per address; 3 rejections in 7 days pause
  the clan for 7 days, staff "reject and lock" for 30.
* **Staff** (`/internal/clans/logos/*`): `queue` (with the clan, the logo's words, reports, history and a flag when it
  looks like an earlier rejected logo), `png?id=&size=`, `decide {id, decision: approve|reject|lock, reason, note, by,
  account}`, `revoke {clan, reason, note, by, account, lock}`, `unlock {clan}`, `stale?hours=` (for the bot), `clan?id=`.
  Staff cannot decide on their own clan's logo. 3 reports take an approved logo down until staff look again.
* **Serving:** approved PNGs are copied to `logos.media` as `<sha256>-<size>.png` and served by `media.truecombat.eu`
  (`deploy/Caddyfile.media.snippet`). Clan cards carry `logo` (the hash) for the website, the launcher and the bot.
* **Website:** `GET clan/logo` (state, history with the clan's own documents, whether it may send), `POST clan/logo`
  `{doc}`, `POST clan/logo/upload` (the raw image as the body, CSRF), `POST clan/logo/withdraw`,
  `GET clan/logo/png?id=&size=` (the clan's own submissions only).
* **Housekeeping:** files of decided logos go after 30 days, media no clan uses after 30 days; a rejected logo keeps
  only its 64-bit difference hash.

Deploy: `install.sh install`, then `install.sh logos` (Pillow, librsvg, the worker), the DNS record for
`media.truecombat.eu`, `install.sh logos-caddy`, and `"logos": {"enabled": true}`. Needs Gianni's typed go.
