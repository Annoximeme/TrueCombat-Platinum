"""Clan notifications (accounts 1.8.0). One event feed drives every outlet, so they cannot drift apart.

Clans and logos write a row per person to tell, inside the same transaction as the change itself (note()). Outlets:
  website   GET  /api/account/clan/events        the bell: the last 30 events and the unread count
            POST /api/account/clan/events/read   {upto}: everything up to that id is read
            GET  /api/account/clan/notify        Discord DM preferences
            POST /api/account/clan/notify        {dm?, kinds?: {kind: bool}}
  Discord   GET  /internal/clan-events/dm         the bot: rows to send now, already filtered (preferences, cooldown,
                                                  daily cap, closed DMs), grouped per player
            POST /internal/clan-events/sent       {sent: [ids], closed: [discord ids]}
  launcher  item 4 (a later release) reads the same website routes through the signed clans call.

A row names a person only by account (subject); names are looked up when read, so a rename shows the new name and a
deleted account shows nobody. Kicks never say who kicked. Rows go after KEEP_DAYS.
"""
from __future__ import annotations

import json
import re

DDL = """
CREATE TABLE IF NOT EXISTS cl_events(id INTEGER PRIMARY KEY AUTOINCREMENT, account TEXT NOT NULL, kind TEXT NOT NULL,
  clan INTEGER, subject TEXT, data TEXT NOT NULL DEFAULT '{}', created INTEGER NOT NULL, seen INTEGER,
  dm INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS cl_events_account ON cl_events(account, id);
CREATE INDEX IF NOT EXISTS cl_events_dm ON cl_events(dm, created);
CREATE TABLE IF NOT EXISTS cl_notify_prefs(account TEXT PRIMARY KEY, dm INTEGER NOT NULL DEFAULT 1,
  kinds TEXT NOT NULL DEFAULT '{}', closed_until INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS cl_notify_dms(account TEXT NOT NULL, at INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS cl_notify_dms_account ON cl_notify_dms(account, at);
"""

# kind: (DM by default, DM possible at all). Web notifications are always on: they are only the bell.
KINDS = {
    "invite": (True, True),               # the invitee: a clan invited you
    "invite_answer": (False, True),       # leader and officers: an invite was accepted or declined
    "application": (True, True),          # leader and officers: a player applied
    "application_answer": (True, True),   # the applicant: accepted or declined
    "member_joined": (False, False),      # leader and officers
    "member_left": (False, False),        # leader and officers (left, or removed)
    "role": (True, True),                 # that member: promoted, demoted or removed from the clan
    "leader": (True, True),               # the whole clan: a new leader
    "disbanded": (True, True),            # everyone who was in it
    "logo": (True, True),                 # leader and officers: logo approved, rejected or taken down (with the reason)
    "hidden": (True, True),               # the leader: name, tag, description, emblem or logo hidden by reports, or shown again
    "recruit_done": (False, False),       # that member: the recruit week is over
}
KEEP_DAYS = 90
LIST_MAX = 30
DM_COOLDOWN = 120          # at most one Discord DM per player per 2 minutes (bursts merge into one)
DM_DAY_CAP = 10            # and at most 10 per day
DM_STALE = 3600            # a DM that could not go out within an hour is not sent late (the bell still has it)
CLOSED_BACKOFF = 7 * 86400  # the player's DMs were closed: no tries for a week
DM_PENDING, DM_SENT, DM_SKIPPED = 0, 1, 2


class ClanEvents:
    def __init__(self, cl):
        self.cl = cl
        self.acc = cl.acc
        self.store = cl.store
        self.Error = cl.Error
        with self.store.lock:
            self.store.db.executescript(DDL)

    def now(self) -> int:
        return self.cl.now()                         # the clans clock, so tests that move it move this too

    # ------------------------------------------------------------ writing (inside the caller's transaction)
    def note(self, db, kind: str, clan_id, accounts, subject: str | None = None, data: dict | None = None,
             actor: str | None = None) -> int:
        """One row per account to tell, never the actor. Returns how many rows were written."""
        if kind not in KINDS:
            raise ValueError("unknown clan event kind %r" % kind)
        t, seen, n = self.now(), set(), 0
        blob = json.dumps(data or {}, sort_keys=True)[:1000]
        dm = DM_PENDING if KINDS[kind][1] else DM_SKIPPED
        for a in accounts:
            if not a or a == actor or a in seen:
                continue
            seen.add(a)
            db.db.execute("INSERT INTO cl_events(account, kind, clan, subject, data, created, dm) VALUES(?,?,?,?,?,?,?)",
                          (a, kind, clan_id, subject, blob, t, dm))
            n += 1
        return n

    @staticmethod
    def heads(db, clan_id: int) -> list:
        """The leader and the officers."""
        return [r["account"] for r in db.db.execute("SELECT account FROM cl_members WHERE clan=? AND role IN ('leader','officer')",
                                                    (clan_id,)).fetchall()]

    @staticmethod
    def everyone(db, clan_id: int) -> list:
        return [r["account"] for r in db.db.execute("SELECT account FROM cl_members WHERE clan=?", (clan_id,)).fetchall()]

    @staticmethod
    def leader(db, clan_id: int) -> list:
        return [r["account"] for r in db.db.execute("SELECT account FROM cl_members WHERE clan=? AND role='leader'",
                                                    (clan_id,)).fetchall()]

    # ------------------------------------------------------------ reading
    def _render(self, r: dict) -> dict:
        """What every outlet shows: the clan as its public card shows it, the person by their current name."""
        out = {"id": r["id"], "kind": r["kind"], "at": r["created"], "read": bool(r["seen"])}
        try:
            out["data"] = json.loads(r["data"] or "{}")
        except ValueError:
            out["data"] = {}
        c = self.store.one("SELECT * FROM cl_clans WHERE id=?", (r["clan"],)) if r["clan"] else None   # disbanded ones too
        if c:
            card = self.cl.card(c, 0)                    # the public card: whatever reports hide stays hidden here too
            out["clan"] = {k: card[k] for k in ("tag", "showTag", "name", "colour", "emblem", "logo")}
            out["clan"]["gone"] = bool(c["disbanded"])
        if r["subject"]:
            a = self.acc.account(r["subject"])
            out["who"] = {"name": a["name"], "pid": self.cl.pid(a["id"]) if a["visibility"] == "public" else None,
                          "you": a["id"] == r["account"]} if a else None
        return out

    def feed(self, account: str) -> dict:
        self.cl.need_on()
        rows = self.store.all("SELECT * FROM cl_events WHERE account=? ORDER BY id DESC LIMIT ?", (account, LIST_MAX))
        unread = self.store.one("SELECT COUNT(*) n FROM cl_events WHERE account=? AND seen IS NULL", (account,))["n"]
        return {"events": [self._render(r) for r in rows], "unread": unread}

    def read(self, account: str, upto) -> dict:
        self.cl.need_on()
        try:
            upto = max(0, min(int(upto), 2 ** 62))       # SQLite integers are 64-bit
        except (TypeError, ValueError) as e:
            raise self.Error(400, "Bad request.") from e
        self.store.x("UPDATE cl_events SET seen=? WHERE account=? AND id<=? AND seen IS NULL", (self.now(), account, upto))
        return {"ok": True, "unread": self.store.one("SELECT COUNT(*) n FROM cl_events WHERE account=? AND seen IS NULL",
                                                    (account,))["n"]}

    # ------------------------------------------------------------ preferences
    def _prefs_row(self, account: str) -> dict:
        r = self.store.one("SELECT * FROM cl_notify_prefs WHERE account=?", (account,))
        if not r:
            return {"dm": 1, "kinds": {}, "closed_until": 0}
        try:
            kinds = json.loads(r["kinds"] or "{}")
        except ValueError:
            kinds = {}
        return {"dm": r["dm"], "kinds": kinds if isinstance(kinds, dict) else {}, "closed_until": r["closed_until"]}

    def wants_dm(self, prefs: dict, kind: str) -> bool:
        if not prefs["dm"] or not KINDS[kind][1]:
            return False
        v = prefs["kinds"].get(kind)
        return KINDS[kind][0] if v is None else bool(v)

    def prefs(self, account: str) -> dict:
        self.cl.need_on()
        p = self._prefs_row(account)
        return {"dm": bool(p["dm"]), "kinds": {k: self.wants_dm(dict(p, dm=1), k) for k, (_d, can) in KINDS.items() if can},
                "closedUntil": p["closed_until"] if p["closed_until"] > self.now() else 0}

    def set_prefs(self, account: str, d: dict) -> dict:
        self.cl.need_on()
        d = d if isinstance(d, dict) else {}
        p = self._prefs_row(account)
        if isinstance(d.get("dm"), bool):
            p["dm"] = 1 if d["dm"] else 0
            if p["dm"]:
                p["closed_until"] = 0                   # switching DMs on again is the player saying "try again"
        kinds = d.get("kinds")
        if isinstance(kinds, dict):
            for k, v in kinds.items():
                if k in KINDS and KINDS[k][1] and isinstance(v, bool):
                    p["kinds"][k] = v
        p["kinds"] = {k: v for k, v in p["kinds"].items() if k in KINDS and KINDS[k][1] and v != KINDS[k][0]}
        self.store.x("INSERT OR REPLACE INTO cl_notify_prefs VALUES(?,?,?,?)",
                     (account, p["dm"], json.dumps(p["kinds"], sort_keys=True), p["closed_until"]))
        return self.prefs(account)

    # ------------------------------------------------------------ the bot's DM loop
    def dm_batch(self, limit: int = 50) -> dict:
        """Rows to send now, grouped per player. Rows a player does not want, rows over the daily cap and rows too old to
        send are marked skipped here, so they never come back. A player still in their cooldown waits for the next pass."""
        t = self.now()
        out = []
        with self.store.lock:
            with self.store.tx() as db:
                db.db.execute("UPDATE cl_events SET dm=? WHERE dm=? AND created<?", (DM_SKIPPED, DM_PENDING, t - DM_STALE))
                accounts = [r["account"] for r in db.db.execute(
                    "SELECT account, MIN(id) first FROM cl_events WHERE dm=? GROUP BY account ORDER BY first LIMIT ?",
                    (DM_PENDING, max(1, min(200, int(limit))))).fetchall()]
            for account in accounts:
                rows = self.store.all("SELECT * FROM cl_events WHERE account=? AND dm=? ORDER BY id", (account, DM_PENDING))
                p = self._prefs_row(account)
                a = self.acc.account(account)
                drop = [r["id"] for r in rows if not a or p["closed_until"] > t or not self.wants_dm(p, r["kind"])]
                keep = [r for r in rows if r["id"] not in drop]
                if keep:
                    last = self.store.one("SELECT MAX(at) m FROM cl_notify_dms WHERE account=?", (account,))["m"] or 0
                    if t - last < DM_COOLDOWN:
                        keep = []                         # merged into the next DM instead
                    elif self.store.one("SELECT COUNT(*) n FROM cl_notify_dms WHERE account=? AND at>?",
                                        (account, t - 86400))["n"] >= DM_DAY_CAP:
                        drop += [r["id"] for r in keep]
                        keep = []
                if drop:
                    self.store.x("UPDATE cl_events SET dm=? WHERE id IN (%s)" % ",".join("?" * len(drop)), [DM_SKIPPED] + drop)
                if keep:
                    out.append({"discord": a["discord_id"], "name": a["name"], "events": [self._render(r) for r in keep]})
        return {"players": out, "site": self.acc.cfg.get("site_url", "https://truecombat.eu").rstrip("/")}

    def dm_sent(self, d: dict) -> dict:
        """The bot's answer: rows it sent (one DM per player), and players whose DMs are closed."""
        d = d if isinstance(d, dict) else {}
        t = self.now()
        sent = [int(x) for x in (d.get("sent") or []) if isinstance(x, int) or str(x).isdigit()][:1000]
        closed = [str(x) for x in (d.get("closed") or []) if re.fullmatch(r"\w{1,32}", str(x))][:200]
        with self.store.lock:
            with self.store.tx() as db:
                if sent:
                    marks = ",".join("?" * len(sent))
                    for r in db.db.execute("SELECT DISTINCT account FROM cl_events WHERE id IN (%s) AND dm=?" % marks,
                                           sent + [DM_PENDING]).fetchall():
                        db.db.execute("INSERT INTO cl_notify_dms VALUES(?,?)", (r["account"], t))
                    db.db.execute("UPDATE cl_events SET dm=? WHERE id IN (%s) AND dm=?" % marks, [DM_SENT] + sent + [DM_PENDING])
                for discord in closed:
                    a = db.db.execute("SELECT id FROM accounts WHERE discord_id=?", (discord,)).fetchone()
                    if not a:
                        continue
                    old = db.db.execute("SELECT * FROM cl_notify_prefs WHERE account=?", (a["id"],)).fetchone()
                    db.db.execute("INSERT OR REPLACE INTO cl_notify_prefs VALUES(?,?,?,?)",
                                  (a["id"], old["dm"] if old else 1, old["kinds"] if old else "{}", t + CLOSED_BACKOFF))
                    db.db.execute("UPDATE cl_events SET dm=? WHERE account=? AND dm=?", (DM_SKIPPED, a["id"], DM_PENDING))
        return {"ok": True}

    # ------------------------------------------------------------ housekeeping, privacy
    def tidy(self) -> dict:
        t = self.now()
        with self.store.tx() as db:
            n = db.db.execute("DELETE FROM cl_events WHERE created<?", (t - KEEP_DAYS * 86400,)).rowcount
            db.db.execute("DELETE FROM cl_notify_dms WHERE at<?", (t - 86400,))
        return {"events": n}

    def forget(self, db, account: str) -> None:
        """A deleted account: its own events and preferences go; events about it no longer point at it."""
        db.db.execute("DELETE FROM cl_events WHERE account=?", (account,))
        db.db.execute("UPDATE cl_events SET subject=NULL WHERE subject=?", (account,))
        db.db.execute("DELETE FROM cl_notify_prefs WHERE account=?", (account,))
        db.db.execute("DELETE FROM cl_notify_dms WHERE account=?", (account,))

    def export(self, account: str) -> dict:
        return {"events": [{"kind": r["kind"], "at": r["created"], "read": bool(r["seen"])}
                           for r in self.store.all("SELECT kind, created, seen FROM cl_events WHERE account=? ORDER BY id",
                                                   (account,))],
                "preferences": self.prefs(account) if self.cl.enabled() else None}
