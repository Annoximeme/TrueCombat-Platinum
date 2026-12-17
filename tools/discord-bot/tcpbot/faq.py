"""The answers behind /ask.

Written by hand, from what the website says and how things work on this Discord.
No language model: a question is matched on its words, so an answer is always one
the team wrote. Keep entries short and current, and never answer what has not
been announced. {site} and {invite} are filled in from the config.

There are two sets. COMMON is always on. PRELAUNCH is added while the game is in
development; LIVE replaces it once the servers are up (config "phase").
"""

from __future__ import annotations

import math
import re

# (question, answer, extra words that should also find it, page on the site)
COMMON = [
    ("What is Hard Cover?",
     "A tactical shooter for PC. One life a round, no respawns and no recharging health. Special Operations against "
     "Insurgents in close fights where a rifle puts you down in one or two hits, so the better corner usually beats "
     "the faster trigger.", "about game shooter tactical what kind genre", "/"),
    ("Who makes it?",
     "Team Terminus, which is two people. Gianni builds the game: engine, gameplay code, netcode and servers. RavoC "
     "runs everything with people in it: this Discord, the playtests and the feedback. No publisher, no committee.",
     "developer team who made author terminus studio gianni ravoc dev", "/team"),
    ("What makes it different from other shooters?",
     "Sound you can hunt by: footsteps come through floors and walls. Rounds go through doors, thin walls and "
     "crates. You can shoot out the lights and take a room in the dark. And there is nothing to unlock: every weapon "
     "is on the table from your first round.", "features different special unique why sound ballistics penetration "
     "lights dark wallbang", "/#features"),
    ("Is there anything to unlock or grind?",
     "No. Every weapon is available from your first round. No grind, no daily chores, no login streaks.",
     "unlock grind progression battle pass skins loot weapons level", "/#features"),
    ("Which game modes are there?",
     "Seven, from Team Elimination to Bomb. Kills alone don't win rounds; the objective does.",
     "mode modes bomb elimination objective flag gametype", "/#features"),
    ("Does it have bots?",
     "Yes. The bots move in bounds, cover each other and clear rooms as a fireteam, and you can play them offline.",
     "bots offline singleplayer practice solo training ai", "/#features"),
    ("Is there a mode for clan matches?",
     "Yes, and it needs no plugins. Ready up, knife for sides, swap at half-time and call a timeout that freezes the "
     "whole match. Every match is recorded.", "clan war match mode competitive scrim knife timeout ready esport "
     "league", "/#features"),
    ("How do I suggest a feature?",
     "Use `/suggest`. Your idea goes up in the suggestions channel where everyone gets one vote, and the team marks "
     "what is planned. `/suggestion top` shows the most wanted.", "suggest suggestion idea feature request wish vote",
     ""),
    ("How do I report a bug?",
     "Use `/bug` here. It asks what happened and how to make it happen again, and you get a DM when the team has "
     "looked at it. Screenshots and clips are welcome in chat afterwards.", "bug report issue problem glitch broken "
     "error crash", ""),
    ("How do I choose which pings I get?",
     "`/notify` shows every alert role with a button each. Press one to turn it on, press again to turn it off.",
     "notify notification ping role alert mute pings opt", ""),
]

PRELAUNCH = [
    ("When does it come out?",
     "There is no date yet, and we won't give one until we can keep it. Hard Cover is in development. The first "
     "people to play it will be playtesters from this Discord.", "release date when out launch coming soon eta "
     "early access", "/"),
    ("Can I play it now?",
     "Not yet. There is no public build. Playtest invites go out here first: take the **Playtester** role with "
     "`/notify` and you'll be pinged when a session opens.", "play download install get build demo beta alpha "
     "access key", "/"),
    ("How do I get into a playtest?",
     "Take the **Playtester** role with `/notify`. When a session is planned it appears under `/events` with sign-up "
     "buttons, and everyone with the role gets a ping. Slots are limited, so sign up early.",
     "playtest playtester test tester session invite sign up signup join beta", ""),
    ("Which engine does it run on?",
     "Unreal Engine 5.9, with fully real-time lighting. A dark stairwell stays dark until somebody opens the door.",
     "engine unreal ue5 graphics lumen nanite tech technology made built", "/#engine"),
    ("What do I need to run it?",
     "A PC. Exact system requirements come later, when the game is far enough along for the numbers to mean "
     "something.", "requirements specs system pc hardware gpu minimum recommended console platform", ""),
    ("How much will it cost?",
     "Not announced yet. What we can say now: nothing in the game is unlocked with time or money.",
     "cost price pay buy money free paid store steam", ""),
    ("How do I report someone on this Discord?",
     "Message a member of staff, with a link to the message if you have one. Please don't call people out in "
     "public; it never ends well.", "report player member user someone harass harassment toxic spam rude abuse", ""),
    ("How do I follow development?",
     "Right here. Progress updates and first footage are posted in this Discord before anywhere else. `/notify` "
     "lets you pick which of them ping you.", "follow news update progress devlog development roadmap status "
     "footage trailer", "/"),
]

LIVE = [
    ("How do the leaderboards and ranks work?",
     "Every completed match on a ranked server counts. You earn XP for kills, headshots, rounds won, objectives and "
     "finishing matches, and XP moves you up the ranks. Your skill rating goes up when you win and down when you lose, "
     "by more when the result was a surprise. `/profile` and `/top` show it here.",
     "leaderboard rank ranking rating elo xp experience level points stats", ""),
    ("How do I link my Discord account to my game profile?",
     "Use `/link` here to get a one-time code and enter it in the game while you're on an official server. Discord "
     "confirms within seconds. No password and no sign-up.", "link connect account verify verified role profile "
     "discord", ""),
    ("How do the seasons work?",
     "A season follows the calendar. Everyone starts from zero, and the XP you earn in ranked matches during the "
     "season is your season score. The winner holds the Season champion role until the next one. `/season` shows "
     "the standings.", "season reset champion monthly standings", ""),
    ("What are achievements?",
     "Milestones for what you do in ranked matches: first win, kill counts, win streaks, standout matches and more. "
     "`/achievements` shows yours and what to go for next.", "achievement badge milestone medal unlock", ""),
    ("How does the pickup queue work?",
     "Press **Join queue** in the pickup channel (or `/pickup join`). When two full teams are in, everyone gets a "
     "60-second ready check. The bot balances the teams on skill rating, sets up a private match server and sends you "
     "your team and a join line by DM.", "pickup pug queue match find game competitive mix", ""),
    ("Where do I find players? When are people online?",
     "Right here. Take the **Match alerts** role with `/notify` to get a ping when a match is filling up, follow a "
     "friend with `/alerts player`, and keep an eye on the live server cards.",
     "players empty nobody online when active population find people", ""),
    ("How do I report a cheater or a player?",
     "Use the report command in the game while you're on the server with them. The report reaches staff with the "
     "match details attached. Please don't accuse players in public channels.", "cheater cheat hacker report player "
     "abuse aimbot wallhack toxic", ""),
    ("I was banned. Can I appeal?",
     "Yes. Use `/appeal` here and tell us what happened. Staff read every appeal and you get the answer by DM.",
     "ban banned appeal unban kicked", ""),
]

STOP = set("a an and are as at be but by can do does for from have how i i'm if in is it it's me my of on or so that the "
           "there this to up was we what when where which who why will with you your not no get got work game".split())
WORD = re.compile(r"[a-z0-9][a-z0-9:+#'-]*")


def words(text: str) -> list[str]:
    out = []
    for w in WORD.findall((text or "").lower()):
        w = w.strip("'-")
        if w in STOP:
            continue
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        if w and w not in STOP:
            out.append(w)
    return out


ENTRIES: list[tuple[str, str, str, str]] = []
INDEX: list[tuple[set, set, set]] = []
# A word found in many entries ("game", "server") says little; a rare one ("engine") says a lot.
_SEEN: dict[str, int] = {}


def select(phase: str) -> None:
    """Chooses the answers for a phase ("prelaunch" or "live") and rebuilds the search index."""
    ENTRIES[:] = COMMON + (LIVE if phase == "live" else PRELAUNCH)
    INDEX[:] = [(set(words(q)), set(words(extra)), set(words(a))) for q, a, extra, _url in ENTRIES]
    _SEEN.clear()
    for t, x, b in INDEX:
        for w in t | x | b:
            _SEEN[w] = _SEEN.get(w, 0) + 1


select("prelaunch")


def _weight(word: str) -> float:
    return math.log(1 + len(INDEX) / _SEEN.get(word, 1))


def search(question: str, limit: int = 3) -> list[tuple[int, float]]:
    """Entry indexes that answer a question, best first, with a score. Empty when nothing fits."""
    asked = set(words(question))
    if not asked:
        return []
    scored = []
    for i, (title, extra, body) in enumerate(INDEX):
        score, strong = 0.0, False
        for w in asked:
            if w in title or w in extra:
                score += _weight(w) * (1.0 if w in title else 0.9)
                strong = True
            elif w in body:
                score += _weight(w) * 0.3
            elif len(w) >= 5 and any(k.startswith(w[:5]) or w.startswith(k) and len(k) >= 5 for k in title | extra):
                score += 1.2                 # near-misses: "installing" finds "install"
                strong = True
        if strong and score >= 1.5:
            scored.append((i, score))
    scored.sort(key=lambda x: -x[1])
    return scored[:limit]
