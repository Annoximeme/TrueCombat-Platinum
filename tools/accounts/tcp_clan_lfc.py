"""Looking for a clan (accounts 1.8.0): players say they are looking, recruiting clans get a short list of good fits.

A listing (cl_lfc) holds region, up to 3 languages, play times, preferred modes and a 140-character note. It lasts
LISTING_DAYS, renews with one click and ends on its own when the player joins a clan. Only a public profile with
MIN_MATCHES verified matches can list; banned accounts never show.

Play times are 6 blocks in the player's own time zone (weekday afternoons and so on). They are stored as the hours of
the week in UTC (a 168-bit mask), with the blocks and the offset kept so the form can show them again. Clans set the
same blocks and their modes once on their Recruit tab (cl_lfc_clan); a clan that has not set them scores half.

Score, 0 to 100, on request: region 30, a shared language 25, play-time overlap 20, rating within the clan's member
range +-150 15 (ratings come with the stats push; unknown scores half), mode overlap 10. Ties go to recent activity.
Rating only sorts. Players see the 10 best recruiting clans; officers see the 10 best listed players for their clan.

Abuse: at most INVITES_PER_DAY invites a day per clan to listed players (on top of the normal invite limits), "don't
suggest me to this clan", and note reports: REPORTS_TO_HIDE players hide a note until staff look (portal Clans tab).

Routes: website GET/POST /api/account/lfc, POST /api/account/lfc/report; bot via /internal/clans/discord ("lfc");
staff GET /internal/clans/lfc-reports, POST /internal/clans/lfc-staff.
"""
from __future__ import annotations

import re

DDL = """
CREATE TABLE IF NOT EXISTS cl_lfc(account TEXT PRIMARY KEY, region TEXT NOT NULL, langs TEXT NOT NULL,
  slots TEXT NOT NULL DEFAULT '', tz INTEGER NOT NULL DEFAULT 0, hours TEXT NOT NULL DEFAULT '0', modes TEXT NOT NULL DEFAULT '',
  note TEXT NOT NULL DEFAULT '', hidden INTEGER NOT NULL DEFAULT 0, created INTEGER NOT NULL, renewed INTEGER NOT NULL,
  expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS cl_lfc_clan(clan INTEGER PRIMARY KEY, slots TEXT NOT NULL DEFAULT '', tz INTEGER NOT NULL DEFAULT 0,
  hours TEXT NOT NULL DEFAULT '0', modes TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS cl_lfc_skip(account TEXT NOT NULL, clan INTEGER NOT NULL, PRIMARY KEY(account, clan));
CREATE TABLE IF NOT EXISTS cl_lfc_invites(clan INTEGER NOT NULL, account TEXT NOT NULL, at INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS cl_lfc_invites_clan ON cl_lfc_invites(clan, at);
CREATE TABLE IF NOT EXISTS cl_lfc_reports(account TEXT NOT NULL, reporter TEXT NOT NULL, reason TEXT NOT NULL,
  created INTEGER NOT NULL, state TEXT NOT NULL DEFAULT 'open');
CREATE UNIQUE INDEX IF NOT EXISTS cl_lfc_reports_once ON cl_lfc_reports(account, reporter) WHERE state='open';
CREATE TABLE IF NOT EXISTS cl_ratings(account TEXT PRIMARY KEY, rating INTEGER NOT NULL);
"""

LISTING_DAYS = 30
MIN_MATCHES = 5
MAX_LANGS = 3
NOTE_MAX = 140
INVITES_PER_DAY = 20
REPORTS_TO_HIDE = 3
TOP = 10
RATING_SLACK = 150
REASONS = ("offensive", "advertising", "impersonation", "other")
MODES = ("ranked", "casual", "objective", "elimination", "clanmatch")
# the 6 play-time blocks, in local time: (days of the week, 0 = Monday, first hour, hours long)
SLOTS = {
    "wd_afternoon": (range(0, 5), 12, 6),      # Monday to Friday 12:00-18:00
    "wd_evening": (range(0, 5), 18, 5),        # Monday to Friday 18:00-23:00
    "wd_late": (range(0, 5), 23, 4),           # Monday to Friday 23:00-03:00
    "we_morning": (range(5, 7), 8, 4),         # Saturday and Sunday 08:00-12:00
    "we_afternoon": (range(5, 7), 12, 6),      # Saturday and Sunday 12:00-18:00
    "we_evening": (range(5, 7), 18, 9),        # Saturday and Sunday 18:00-03:00
}
POINTS = {"region": 30, "lang": 25, "time": 20, "rating": 15, "modes": 10}


def utc_hours(slots, tz_minutes: int) -> int:
    """The hours of the week (UTC, Monday 00:00 = bit 0) the local blocks cover. tz_minutes is the player's offset
    from UTC (+60 for Brussels in winter); local 20:00 at +60 is 19:00 UTC."""
    mask = 0
    shift = round(tz_minutes / 60)
    for s in slots:
        days, first, length = SLOTS[s]
        for d in days:
            for h in range(first, first + length):
                mask |= 1 << ((d * 24 + h - shift) % 168)
    return mask


class ClanLFC:
    def __init__(self, cl):
        self.cl = cl
        self.store = cl.store
        self.Error = cl.Error
        with self.store.lock:
            self.store.db.executescript(DDL)

    def now(self) -> int:
        return self.cl.now()

    # ------------------------------------------------------------ input
    def _slots(self, raw) -> list:
        raw = raw if isinstance(raw, list) else []
        return [s for s in SLOTS if s in {str(x) for x in raw[:12]}]

    def _modes(self, raw) -> list:
        raw = raw if isinstance(raw, list) else []
        return [m for m in MODES if m in {str(x) for x in raw[:12]}]

    @staticmethod
    def _tz(raw) -> int:
        try:
            tz = int(raw)
        except (TypeError, ValueError):
            raise ValueError("bad tz") from None
        if not -720 <= tz <= 840:
            raise ValueError("bad tz")
        return tz

    def _note(self, text) -> str:
        note = re.sub(r"\s+", " ", self.cl.clean(str(text or "").replace("\n", " ")))[:NOTE_MAX].strip()
        if note and self.cl.abusive(note):
            raise self.Error(400, "Please reword the note.")
        return note

    # ------------------------------------------------------------ who may list
    def problem_code(self, a: dict) -> str:
        """Why this account cannot list now ('banned', 'private', 'matches', 'clan'), or ''. The website words it."""
        if self.acc().ban_of(account=a["id"]):
            return "banned"
        if a["visibility"] != "public":
            return "private"
        if (a["matches"] or 0) < MIN_MATCHES:
            return "matches"
        if self.cl.membership(a["id"]):
            return "clan"
        return ""

    def problem(self, a: dict) -> str:
        """The same, in words (the bot and API errors)."""
        return {"banned": "Clans are not available for this account.", "private": "Make your profile public to list yourself.",
                "matches": "Play %d verified matches first (you have %d)." % (MIN_MATCHES, a["matches"] or 0),
                "clan": "You are already in a clan.", "": ""}[self.problem_code(a)]

    def acc(self):
        return self.cl.acc

    def listing(self, account: str, live: bool = True) -> dict | None:
        r = self.store.one("SELECT * FROM cl_lfc WHERE account=?", (account,))
        if not r or (live and r["expires"] <= self.now()):
            return None
        return r

    def looking(self, account: str) -> bool:
        """For the public profile ribbon: an active listing on a public, unbanned account outside any clan."""
        r = self.listing(account)
        return bool(r) and not self.cl.membership(account)

    # ------------------------------------------------------------ the player's side
    def view(self, a: dict) -> dict:
        """What the account page and the clans board show for one player."""
        r = self.listing(a["id"], live=False)
        t = self.now()
        mine = None
        if r:
            mine = {"region": r["region"], "langs": [x for x in r["langs"].split(",") if x], "slots": [x for x in r["slots"].split(",") if x],
                    "tz": r["tz"], "modes": [x for x in r["modes"].split(",") if x], "note": r["note"], "noteHidden": bool(r["hidden"]),
                    "expires": r["expires"], "active": r["expires"] > t}
        out = {"listing": mine, "problem": self.problem(a), "problemCode": self.problem_code(a), "slots": list(SLOTS),
               "modes": list(MODES), "days": LISTING_DAYS, "minMatches": MIN_MATCHES, "matches": a["matches"] or 0, "clans": []}
        if not out["problem"]:
            out["clans"] = self.clans_for(a, r if r and r["expires"] > t else None)
        me = self.cl.membership(a["id"])
        if me and me["role"] in ("leader", "officer"):
            c = self.cl.clan(me["clan"])
            if c:
                out["forClan"] = {"tag": c["tag"], "prefs": self.clan_prefs(c["id"]), "players": self.players_for(c),
                                  "invitesLeft": max(0, INVITES_PER_DAY - self._invites_today(c["id"]))}
        return out

    def act(self, account_id: str, args: dict) -> dict:
        """POST /api/account/lfc and the bot: {action: list|renew|end|skip|unskip|clan_prefs, ...}."""
        self.cl.need_on()
        a = self.acc().account(account_id)
        if not a:
            raise self.Error(409, "Make your account first.")
        args = args if isinstance(args, dict) else {}
        action = str(args.get("action", ""))
        if self.acc().limited("lfc:" + a["id"], 30, 60):
            raise self.Error(429, "Too many requests. Try again in a minute.")
        t = self.now()
        with self.store.lock:
            if action == "list":
                why = self.problem(a)
                if why:
                    raise self.Error(409, why)
                region = args.get("region") if args.get("region") in self.cl_regions() else None
                if not region:
                    raise self.Error(400, "Pick a region.")
                langs = []
                for x in args.get("langs") if isinstance(args.get("langs"), list) else []:
                    if x in self.cl_langs() and x not in langs:
                        langs.append(x)
                if not langs or len(langs) > MAX_LANGS:
                    raise self.Error(400, "Pick 1 to %d languages." % MAX_LANGS)
                slots, modes = self._slots(args.get("slots")), self._modes(args.get("modes"))
                if not slots:
                    raise self.Error(400, "Pick when you usually play.")
                try:
                    tz = self._tz(args.get("tz", 0))
                except ValueError:
                    raise self.Error(400, "Bad time zone.") from None
                note = self._note(args.get("note", ""))
                old = self.listing(a["id"], live=False)
                hidden = 1 if old and old["hidden"] and old["note"] == note else 0     # a hidden note stays hidden
                with self.store.tx() as db:
                    db.db.execute("INSERT OR REPLACE INTO cl_lfc VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                                  (a["id"], region, ",".join(langs), ",".join(slots), tz, format(utc_hours(slots, tz), "x"),
                                   ",".join(modes), note, hidden, old["created"] if old else t, t, t + LISTING_DAYS * 86400))
                    if not hidden:
                        db.db.execute("UPDATE cl_lfc_reports SET state='closed' WHERE account=? AND state='open'", (a["id"],))
            elif action == "renew":
                if not self.listing(a["id"], live=False):
                    raise self.Error(409, "You are not listed.")
                why = self.problem(a)
                if why:
                    raise self.Error(409, why)
                self.store.x("UPDATE cl_lfc SET renewed=?, expires=? WHERE account=?", (t, t + LISTING_DAYS * 86400, a["id"]))
            elif action == "end":
                self.store.x("DELETE FROM cl_lfc WHERE account=?", (a["id"],))
            elif action in ("skip", "unskip"):
                c = self.cl.clan_by_tag(args.get("clan", ""))
                if not c:
                    raise self.Error(404, "No such clan.")
                if action == "skip":
                    self.store.x("INSERT OR IGNORE INTO cl_lfc_skip VALUES(?,?)", (a["id"], c["id"]))
                else:
                    self.store.x("DELETE FROM cl_lfc_skip WHERE account=? AND clan=?", (a["id"], c["id"]))
            elif action == "clan_prefs":
                c = self.cl._need_role(self.cl.membership(a["id"]), "officer")
                slots, modes = self._slots(args.get("slots")), self._modes(args.get("modes"))
                try:
                    tz = self._tz(args.get("tz", 0))
                except ValueError:
                    raise self.Error(400, "Bad time zone.") from None
                self.store.x("INSERT OR REPLACE INTO cl_lfc_clan VALUES(?,?,?,?,?)",
                             (c["id"], ",".join(slots), tz, format(utc_hours(slots, tz), "x"), ",".join(modes)))
            else:
                raise self.Error(400, "Bad request.")
            return self.view(self.acc().account(account_id))

    def cl_regions(self):
        from tcp_clans import REGIONS
        return REGIONS

    def cl_langs(self):
        from tcp_clans import LANGS
        return LANGS

    def clan_prefs(self, clan_id) -> dict:
        r = self.store.one("SELECT * FROM cl_lfc_clan WHERE clan=?", (clan_id,))
        return {"slots": [x for x in (r["slots"] if r else "").split(",") if x], "tz": r["tz"] if r else 0,
                "modes": [x for x in (r["modes"] if r else "").split(",") if x], "set": bool(r)}

    # ------------------------------------------------------------ matching
    def _rating(self, account: str):
        r = self.store.one("SELECT rating FROM cl_ratings WHERE account=?", (account,))
        return r["rating"] if r else None

    def _clan_range(self, clan_id):
        r = self.store.one("SELECT MIN(r.rating) lo, MAX(r.rating) hi FROM cl_members m JOIN cl_ratings r ON r.account=m.account "
                           "WHERE m.clan=?", (clan_id,))
        return (r["lo"], r["hi"]) if r and r["lo"] is not None else None

    def score(self, p: dict, c: dict, prefs: dict | None, rating, rng) -> int:
        """p: a listing row; c: a clan row; prefs: its cl_lfc_clan row or None."""
        s = POINTS["region"] if p["region"] == c["region"] else 0
        s += POINTS["lang"] if c["lang"] in p["langs"].split(",") else 0
        ph = int(p["hours"] or "0", 16)
        ch = int(prefs["hours"] or "0", 16) if prefs else 0
        if ph and ch:
            s += round(POINTS["time"] * bin(ph & ch).count("1") / min(bin(ph).count("1"), bin(ch).count("1")))
        else:
            s += POINTS["time"] // 2
        if rating is not None and rng:
            gap = max(rng[0] - RATING_SLACK - rating, rating - rng[1] - RATING_SLACK, 0)
            s += round(POINTS["rating"] * max(0.0, 1 - gap / (2 * RATING_SLACK)))
        else:
            s += POINTS["rating"] // 2
        pm = {x for x in p["modes"].split(",") if x}
        cm = {x for x in (prefs["modes"] if prefs else "").split(",") if x}
        if pm and cm:
            s += round(POINTS["modes"] * len(pm & cm) / len(pm))
        else:
            s += POINTS["modes"] // 2
        return max(0, min(100, s))

    def clans_for(self, a: dict, listing: dict | None, region: str = "", lang: str = "") -> list:
        """The 10 best recruiting clans for a player: from their listing, or from a region and language picked on the
        board when they have none."""
        p = listing or {"region": region or "EU", "langs": lang or "en", "hours": "0", "modes": ""}
        rating = self._rating(a["id"])
        rows = self.store.all(
            "SELECT c.*, (SELECT COUNT(*) FROM cl_members m WHERE m.clan=c.id) n, "
            "(SELECT MAX(x.last_active) FROM cl_members m JOIN accounts x ON x.id=m.account WHERE m.clan=c.id) seen "
            "FROM cl_clans c WHERE c.disbanded IS NULL AND c.state='active' AND c.recruit IN ('open','apply') "
            "AND c.id NOT IN (SELECT clan FROM cl_blocks WHERE account=?) AND c.id NOT IN (SELECT clan FROM cl_lfc_skip WHERE account=?)",
            (a["id"], a["id"]))
        cap = int(self.cl.cfg("max_members", 0) or 0)
        scored = []
        for c in rows:
            if cap and c["n"] >= cap:
                continue
            if {"name", "tag"} & set(self.cl._hidden(c)):
                continue                          # a name or tag under review is not advertised

            prefs = self.store.one("SELECT * FROM cl_lfc_clan WHERE clan=?", (c["id"],))
            scored.append((self.score(p, c, prefs, rating, self._clan_range(c["id"])), c["seen"] or 0, c))
        scored.sort(key=lambda x: (-x[0], -x[1], x[2]["id"]))
        return [dict(self.cl.card(c, c["n"]), score=s) for s, _, c in scored[:TOP]]

    def players_for(self, c: dict) -> list:
        """The 10 best listed players for a clan (its leader and officers see them on the Recruit tab)."""
        t = self.now()
        acc = self.acc()
        prefs = self.store.one("SELECT * FROM cl_lfc_clan WHERE clan=?", (c["id"],))
        rng = self._clan_range(c["id"])
        rows = self.store.all(
            "SELECT l.*, a.name, a.visibility, a.matches, a.last_active, r.rating FROM cl_lfc l JOIN accounts a ON a.id=l.account "
            "LEFT JOIN cl_ratings r ON r.account=l.account WHERE l.expires>? AND a.visibility='public' "
            "AND l.account NOT IN (SELECT account FROM cl_members) AND l.account NOT IN (SELECT account FROM cl_lfc_skip WHERE clan=?) "
            "AND l.account NOT IN (SELECT account FROM cl_blocks WHERE clan=?)", (t, c["id"], c["id"]))
        scored = []
        for r in rows:
            if (r["matches"] or 0) < MIN_MATCHES or acc.ban_of(account=r["account"]):
                continue
            scored.append((self.score(r, c, prefs, r["rating"], rng), r["last_active"] or 0, r))
        scored.sort(key=lambda x: (-x[0], -x[1], x[2]["name"]))
        invited = {r["account"] for r in self.store.all("SELECT account FROM cl_invites WHERE clan=? AND state='open' AND expires>?",
                                                        (c["id"], t))}
        return [{"pid": self.cl.pid(r["account"]), "name": r["name"], "score": s, "region": r["region"],
                 "langs": [x for x in r["langs"].split(",") if x], "slots": [x for x in r["slots"].split(",") if x],
                 "modes": [x for x in r["modes"].split(",") if x], "note": "" if r["hidden"] else r["note"],
                 "rating": r["rating"], "matches": r["matches"] or 0, "invited": r["account"] in invited}
                for s, _, r in scored[:TOP]]

    # ------------------------------------------------------------ hooks from clans
    def _invites_today(self, clan_id) -> int:
        return self.store.one("SELECT COUNT(*) n FROM cl_lfc_invites WHERE clan=? AND at>?", (clan_id, self.now() - 86400))["n"]

    def on_invite(self, db, clan_id, account) -> None:
        """Inside the invite's transaction: a listed player counts toward the clan's 20 a day."""
        t = self.now()
        if not db.db.execute("SELECT 1 FROM cl_lfc WHERE account=? AND expires>?", (account, t)).fetchone():
            return
        n = db.db.execute("SELECT COUNT(*) FROM cl_lfc_invites WHERE clan=? AND at>?", (clan_id, t - 86400)).fetchone()[0]
        if n >= INVITES_PER_DAY:
            raise self.Error(429, "Your clan sent %d invites to listed players today. Try again tomorrow." % INVITES_PER_DAY)
        db.db.execute("INSERT INTO cl_lfc_invites VALUES(?,?,?)", (clan_id, account, t))

    def on_join(self, db, account) -> None:
        """Joining a clan ends the listing."""
        db.db.execute("DELETE FROM cl_lfc WHERE account=?", (account,))

    def set_ratings(self, by_account: dict) -> None:
        """From the stats push: {account id: rating or None}. Only Ranked ratings with 10+ rated matches arrive."""
        with self.store.tx() as db:
            for acct, rating in by_account.items():
                if isinstance(rating, int) and 0 < rating < 10000:
                    db.db.execute("INSERT OR REPLACE INTO cl_ratings VALUES(?,?)", (acct, rating))
                else:
                    db.db.execute("DELETE FROM cl_ratings WHERE account=?", (acct,))

    # ------------------------------------------------------------ note reports and staff
    def report(self, reporter_id: str, args: dict) -> dict:
        self.cl.need_on()
        args = args if isinstance(args, dict) else {}
        reporter = self.acc().account(reporter_id)
        target = self.cl._account_by_who(args.get("player"))
        reason = args.get("reason") if args.get("reason") in REASONS else None
        if not reporter or not target or not reason or target["id"] == reporter_id:
            raise self.Error(400, "Bad request.")
        if self.acc().ban_of(account=reporter_id):
            raise self.Error(403, "Reports are not available for this account.")
        if self.acc().limited("lfc-report:" + reporter_id, 10, 3600):
            raise self.Error(429, "Too many reports. Try again later.")
        with self.store.tx() as db:
            if not db.db.execute("SELECT 1 FROM cl_lfc WHERE account=? AND note!='' AND hidden=0", (target["id"],)).fetchone():
                return {"ok": True}
            db.db.execute("INSERT OR IGNORE INTO cl_lfc_reports VALUES(?,?,?,?,'open')", (target["id"], reporter_id, reason, self.now()))
            n = db.db.execute("SELECT COUNT(*) FROM cl_lfc_reports WHERE account=? AND state='open'", (target["id"],)).fetchone()[0]
            if n >= REPORTS_TO_HIDE:
                db.db.execute("UPDATE cl_lfc SET hidden=1 WHERE account=?", (target["id"],))
        return {"ok": True}

    def staff_reports(self) -> dict:
        rows = self.store.all(
            "SELECT l.account, l.note, l.hidden, a.name, COUNT(r.reporter) n, GROUP_CONCAT(r.reason) reasons, MAX(r.created) last "
            "FROM cl_lfc_reports r JOIN cl_lfc l ON l.account=r.account JOIN accounts a ON a.id=l.account "
            "WHERE r.state='open' GROUP BY l.account ORDER BY n DESC, last DESC LIMIT 200")
        return {"notes": [{"pid": self.cl.pid(r["account"]), "name": r["name"], "note": r["note"], "hidden": bool(r["hidden"]),
                           "reports": r["n"], "reasons": sorted(set((r["reasons"] or "").split(","))), "last": r["last"]}
                          for r in rows]}

    def staff_act(self, d: dict) -> dict:
        d = d if isinstance(d, dict) else {}
        action = str(d.get("action", ""))
        target = self.cl._account_by_who(d.get("player"))
        if action not in ("clear", "dismiss") or not target:
            raise self.Error(400, "Bad request.")
        with self.store.tx() as db:
            if action == "clear":                 # the note goes; the listing stays
                db.db.execute("UPDATE cl_lfc SET note='', hidden=0 WHERE account=?", (target["id"],))
            else:                                 # nothing wrong: the note shows again
                db.db.execute("UPDATE cl_lfc SET hidden=0 WHERE account=?", (target["id"],))
            db.db.execute("UPDATE cl_lfc_reports SET state=? WHERE account=? AND state='open'",
                          ("resolved" if action == "clear" else "dismissed", target["id"]))
        return {"ok": True}

    # ------------------------------------------------------------ housekeeping, privacy
    def tidy(self) -> dict:
        t = self.now()
        with self.store.tx() as db:
            gone = db.db.execute("DELETE FROM cl_lfc WHERE expires<?", (t - LISTING_DAYS * 86400,)).rowcount
            db.db.execute("DELETE FROM cl_lfc_invites WHERE at<?", (t - 2 * 86400,))
            db.db.execute("DELETE FROM cl_lfc_reports WHERE state!='open' AND created<?", (t - 90 * 86400,))
            db.db.execute("DELETE FROM cl_lfc_clan WHERE clan IN (SELECT id FROM cl_clans WHERE disbanded IS NOT NULL)")
            db.db.execute("DELETE FROM cl_lfc_skip WHERE clan IN (SELECT id FROM cl_clans WHERE disbanded IS NOT NULL)")
        return {"lfc_expired": gone}

    def forget(self, db, account: str) -> None:
        for sql in ("DELETE FROM cl_lfc WHERE account=?", "DELETE FROM cl_lfc_skip WHERE account=?",
                    "DELETE FROM cl_lfc_invites WHERE account=?", "DELETE FROM cl_lfc_reports WHERE account=? OR reporter=?",
                    "DELETE FROM cl_ratings WHERE account=?"):
            db.db.execute(sql, (account,) * sql.count("?"))

    def export(self, account: str) -> dict:
        r = self.store.one("SELECT * FROM cl_lfc WHERE account=?", (account,))
        return {"listing": {k: r[k] for k in ("region", "langs", "slots", "tz", "modes", "note", "created", "expires")} if r else None,
                "notSuggestedTo": [x["tag"] for x in self.store.all("SELECT c.tag FROM cl_lfc_skip s JOIN cl_clans c ON c.id=s.clan "
                                                                     "WHERE s.account=?", (account,))],
                "reportsMade": self.store.all("SELECT reason, created FROM cl_lfc_reports WHERE reporter=?", (account,))}
