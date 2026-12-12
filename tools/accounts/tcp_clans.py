"""Clans (accounts 1.6.0). Part of the accounts service, same database, same sign-in.

A clan belongs to accounts: one account is in at most one clan. Members wear the clan tag in game only through
clans.txt, which this module writes for the game servers next to names.txt: one line per linked PC key of every
member, so a server shows a tag only for a key it has verified (tcp_clans.h).

Roles: leader (one), officer (officer_limit(): 5, one more per 10 members past 50), member, recruit (the first RECRUIT_DAYS days). Every member can
play rated matches ELIGIBLE_HOURS after joining, and not within LEFT_DAYS of leaving another clan.

Three ways in, one set of actions (act):
  website   POST /api/account/clan/act   {action, ...}            cookie + CSRF + Origin (tcp_accounts.py)
  launcher  POST /api/account/clans      signed with the PC key (call), body:
            {public, t, action, args, signature}; args is a JSON object as a string (at most 2048 bytes);
            signature = Ed25519 over CLANS_TAG + "\\n".join(t, public, action, args); t in ms must grow per key.
  bot/staff /internal/clans/*            loopback + token (internal)

Actions (args):
  create {name, tag, recruit?, region?, lang?, description?, emblem?, colour?}
  edit {description?, emblem?, colour?, recruit?, region?, lang?}       officer+
  rename {name} | retag {tag} | handover {member} | disband {confirm}   leader
  invite {who} | uninvite {who} | accept_app {member} | decline_app {member}
  promote {member} | demote {member} | kick {member}                    officer+ (rules per role below)
  accept_invite {clan} | decline_invite {clan} | apply {clan, note} | withdraw {clan} | join {clan}
  leave | report {clan, field, reason} | block {clan} | unblock {clan}
A member is named by its public player id (pid); a clan by its tag. Answers are the caller's view (view()).
"""
import json
import re
import time

import tcp_clan_events
import tcp_clan_lfc
import tcp_logos
from tcp_friends import norm_code

CLANS_TAG = b"TrueCombat clans v1\n"
CLANS_SKEW = 300 * 1000
NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._'-]{1,22}[A-Za-z0-9]")
TAG_RE = re.compile(r"[A-Z0-9]{2,5}")
ROLES = ("leader", "officer", "member", "recruit")
RANK = {"leader": 3, "officer": 2, "member": 1, "recruit": 0}
ROLE_CODE = {"leader": "l", "officer": "o", "member": "m", "recruit": "r"}
RECRUIT_MODES = ("open", "apply", "invite")
REGIONS = ("EU", "NA", "SA", "AS", "OC", "AF")
LANGS = ("en", "nl", "de", "fr", "pl", "es", "it", "pt", "other")
FIELDS = ("name", "tag", "description", "emblem", "logo")
REPORT_FIELDS = FIELDS + ("conduct",)
REPORT_REASONS = ("offensive", "impersonation", "cheating", "harassment", "other")
COLOURS = 22                    # the launcher's name colours, already without the staff orange
SHAPES, ICONS = 8, 24
MAX_MEMBERS = 0                 # no limit on clan size; clans.max_members > 0 sets one if ever needed
MAX_OFFICERS = 5                # the base; officer_limit() grows it with the clan
MAX_OPEN_INVITES = 20
MAX_OPEN_APPLICATIONS = 3
INVITE_DAYS = 7
APPLICATION_DAYS = 14
DECLINE_OLD_DAYS = 7            # 1.9.0: "Decline all older than 7 days" (open applications expire at 14 on their own)
REAPPLY_DAYS = 7                # after a decline
CLOSED_KEEP_DAYS = 30           # closed invites and applications are kept this long, then deleted
RECRUIT_DAYS = 7
ELIGIBLE_HOURS = 72
LEFT_DAYS = 7
CHANGE_DAYS = 90                # name or tag change
HOLD_DAYS = 30                  # a dropped name or tag stays reserved for its clan
CREATE_DAYS = 30                # one new clan per account per 30 days
LEADER_IDLE_DAYS = 30
REPORTS_TO_HIDE = 3
AUDIT_DAYS = 365
DESCRIPTION_MAX = 300
NOTE_MAX = 140
def officer_limit(members: int) -> int:
    """5 officers, and one more for every 10 members past 50 (a clan of 120 has 12)."""
    return MAX_OFFICERS + max(0, int(members) - 50) // 10


RESERVED = ("TT", "TCP", "TERMINUS", "TEAMTERMINUS", "STAFF", "ADMIN", "ADMINS", "MOD", "MODS", "MODERATOR", "DEV",
            "DEVS", "DEVELOPER", "OFFICIAL", "EAC", "ANTICHEAT", "BOT", "BOTS", "TRUECOMBAT", "PLATINUM", "SYSTEM",
            "SERVER", "RAZIC", "RAVOC")
ACTIONS = ("create", "edit", "rename", "retag", "handover", "disband", "invite", "uninvite", "accept_app", "decline_app",
           "promote", "demote", "kick", "accept_invite", "decline_invite", "apply", "withdraw", "join", "leave",
           "report", "block", "unblock", "view", "find", "events_read", "decline_old")
STAFF_ACTIONS = ("rename", "retag", "clear", "freeze", "unfreeze", "disband", "remove", "reserve", "unreserve",
                 "unhide", "close_reports")

DDL = """
CREATE TABLE IF NOT EXISTS cl_clans(id INTEGER PRIMARY KEY, name TEXT NOT NULL, name_skel TEXT NOT NULL, tag TEXT NOT NULL,
  tag_skel TEXT NOT NULL, colour INTEGER NOT NULL DEFAULT 0, emblem TEXT NOT NULL DEFAULT '{}', description TEXT NOT NULL DEFAULT '',
  region TEXT NOT NULL DEFAULT 'EU', lang TEXT NOT NULL DEFAULT 'en', recruit TEXT NOT NULL DEFAULT 'apply',
  state TEXT NOT NULL DEFAULT 'active', hidden TEXT NOT NULL DEFAULT '', created INTEGER NOT NULL,
  name_changed INTEGER NOT NULL, tag_changed INTEGER NOT NULL, disbanded INTEGER);
CREATE UNIQUE INDEX IF NOT EXISTS cl_clans_name ON cl_clans(name_skel) WHERE disbanded IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS cl_clans_tag ON cl_clans(tag_skel) WHERE disbanded IS NULL;
CREATE TABLE IF NOT EXISTS cl_members(account TEXT PRIMARY KEY, clan INTEGER NOT NULL, role TEXT NOT NULL,
  joined INTEGER NOT NULL, eligible_from INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS cl_members_clan ON cl_members(clan);
CREATE TABLE IF NOT EXISTS cl_invites(clan INTEGER NOT NULL, account TEXT NOT NULL, by_whom TEXT NOT NULL,
  created INTEGER NOT NULL, expires INTEGER NOT NULL, state TEXT NOT NULL DEFAULT 'open', closed INTEGER,
  PRIMARY KEY(clan, account));
CREATE INDEX IF NOT EXISTS cl_invites_account ON cl_invites(account);
CREATE TABLE IF NOT EXISTS cl_applications(clan INTEGER NOT NULL, account TEXT NOT NULL, note TEXT NOT NULL DEFAULT '',
  created INTEGER NOT NULL, state TEXT NOT NULL DEFAULT 'open', closed INTEGER, PRIMARY KEY(clan, account));
CREATE INDEX IF NOT EXISTS cl_applications_account ON cl_applications(account);
CREATE TABLE IF NOT EXISTS cl_holds(skel TEXT NOT NULL, kind TEXT NOT NULL, clan INTEGER, until INTEGER NOT NULL,
  PRIMARY KEY(skel, kind));
CREATE TABLE IF NOT EXISTS cl_left(account TEXT PRIMARY KEY, clan INTEGER NOT NULL, left_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS cl_blocks(account TEXT NOT NULL, clan INTEGER NOT NULL, created INTEGER NOT NULL,
  PRIMARY KEY(account, clan));
CREATE TABLE IF NOT EXISTS cl_reports(id INTEGER PRIMARY KEY, clan INTEGER NOT NULL, account TEXT NOT NULL,
  field TEXT NOT NULL, reason TEXT NOT NULL, created INTEGER NOT NULL, state TEXT NOT NULL DEFAULT 'open');
CREATE UNIQUE INDEX IF NOT EXISTS cl_reports_once ON cl_reports(clan, account, field) WHERE state='open';
CREATE TABLE IF NOT EXISTS cl_audit(id INTEGER PRIMARY KEY, clan INTEGER, actor TEXT NOT NULL, action TEXT NOT NULL,
  detail TEXT NOT NULL DEFAULT '{}', at INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS cl_audit_clan ON cl_audit(clan, at);
CREATE INDEX IF NOT EXISTS cl_audit_actor ON cl_audit(actor, action, at);
CREATE TABLE IF NOT EXISTS cl_reserved(skel TEXT PRIMARY KEY, word TEXT NOT NULL, by_whom TEXT, created INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS cl_clock(kid TEXT PRIMARY KEY, last_t INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS cl_imports(team INTEGER PRIMARY KEY, clan INTEGER, at INTEGER NOT NULL);
"""


def message(body: dict) -> bytes:
    parts = [str(body.get(k, "")) for k in ("t", "public", "action", "args")]
    return CLANS_TAG + "\n".join(parts).encode("utf-8")


def _int(v, lo: int, hi: int, default: int) -> int:
    try:
        n = int(v)
    except (TypeError, ValueError):
        return default
    return n if lo <= n <= hi else default


class Clans:
    def __init__(self, acc, error, verify, key_id, key_tag, skeleton, display_name, abusive, account_pid, now):
        self.acc, self.Error, self.verify, self.key_id, self.key_tag = acc, error, verify, key_id, key_tag
        self.skeleton, self.clean, self.abusive, self.pid, self.now = skeleton, display_name, abusive, account_pid, now
        self.store = acc.store
        with self.store.lock:
            self.store.db.executescript(DDL)
        self.logos = tcp_logos.Logos(self)
        self.events = tcp_clan_events.ClanEvents(self)       # 1.8.0: notifications
        self.lfc = tcp_clan_lfc.ClanLFC(self)                # 1.8.0: looking for a clan

    # ------------------------------------------------------------ config
    def cfg(self, key: str, default):
        c = self.acc.cfg.get("clans") or {}
        return c.get(key, default) if isinstance(c, dict) else default

    def enabled(self) -> bool:
        return bool(self.cfg("enabled", False))

    def need_on(self) -> None:
        if not self.enabled():
            raise self.Error(404, "Clans are not open yet.")

    # ------------------------------------------------------------ lookups
    def clan(self, clan_id) -> dict | None:
        return self.store.one("SELECT * FROM cl_clans WHERE id=? AND disbanded IS NULL", (clan_id,))

    def clan_by_tag(self, tag: str) -> dict | None:
        tag = str(tag or "").strip().upper()
        if not TAG_RE.fullmatch(tag):
            return None
        return self.store.one("SELECT * FROM cl_clans WHERE tag=? AND disbanded IS NULL", (tag,))

    def membership(self, account: str) -> dict | None:
        return self.store.one("SELECT * FROM cl_members WHERE account=?", (account,))

    def members(self, clan_id: int) -> list:
        return self.store.all("SELECT m.*, a.name, a.visibility, a.last_active FROM cl_members m JOIN accounts a "
                              "ON a.id=m.account WHERE m.clan=? ORDER BY m.joined, m.account", (clan_id,))

    def member_by_pid(self, clan_id: int, pid: str) -> dict | None:
        for m in self.members(clan_id):
            if self.pid(m["account"]) == str(pid or ""):
                return m
        return None

    def _account_by_who(self, who: str) -> dict | None:
        """An account by its exact name, its public player id or a friend code of an account."""
        who = str(who or "").strip()[:40]
        if not who:
            return None
        if re.fullmatch(r"[0-9a-f]{16}", who):
            for a in self.store.all("SELECT * FROM accounts"):
                if self.pid(a["id"]) == who:
                    return a
        code = norm_code(who)
        if code:
            row = self.store.one("SELECT id FROM fr_people WHERE code=?", (code,))
            if row and str(row["id"]).startswith("a:"):
                return self.acc.account(row["id"][2:])
        return self.acc.by_name(who)

    # ------------------------------------------------------------ checks
    def is_staff(self, account: dict | None) -> bool:
        """Team Terminus staff: the accounts in config "team" (the studio's own list, Discord id -> role) or in
        "clans": {"staff": [Discord ids]}. Staff start clans without the player requirements and may use the reserved
        words (TT, Terminus, Staff ...) for an official clan. A banned account is never staff."""
        if not account or self.acc.ban_of(account=account["id"]):
            return False
        raw = self.cfg("staff", []) or []
        ids = {str(x).strip() for x in ([raw] if isinstance(raw, (str, int)) else raw) if str(x).strip()}
        return str(account.get("discord_id") or "") in ids or bool(self.acc.team_role(account))

    def _reserved(self, sk: str) -> bool:
        if sk in {self.skeleton(w) for w in RESERVED}:
            return True
        return bool(self.store.one("SELECT 1 FROM cl_reserved WHERE skel=?", (sk,)))

    def _held(self, sk: str, kind: str, clan_id) -> bool:
        row = self.store.one("SELECT clan, until FROM cl_holds WHERE skel=? AND kind=?", (sk, kind))
        return bool(row and row["until"] > self.now() and (row["clan"] is None or row["clan"] != clan_id))

    def name_problem(self, name: str, clan_id=None, staff: bool = False) -> str | None:
        name = re.sub(r"\s+", " ", self.clean(name))
        if not NAME_RE.fullmatch(name):
            return "Use 3 to 24 characters: letters, digits, spaces and . _ ' - (start and end with a letter or digit)."
        sk = self.skeleton(name)
        if len(sk) < 3:
            return "The clan name needs at least 3 letters or digits."
        if self.abusive(name) or (not staff and (self._reserved(sk) or any(self.skeleton(w) in sk for w in ("terminus", "truecombat")))):
            return "That clan name is not allowed."
        row = self.store.one("SELECT id FROM cl_clans WHERE name_skel=? AND disbanded IS NULL", (sk,))
        if (row and row["id"] != clan_id) or self._held(sk, "name", clan_id):
            return "That clan name, or one that looks like it, is taken."
        return None

    def tag_problem(self, tag: str, clan_id=None, staff: bool = False) -> str | None:
        tag = str(tag or "").strip().upper()
        if not TAG_RE.fullmatch(tag):
            return "A tag is 2 to 5 letters or digits."
        sk = self.skeleton(tag) or tag.lower()
        if self.abusive(tag) or (not staff and (self._reserved(sk) or self._reserved(tag.lower()))):
            return "That tag is not allowed."
        row = self.store.one("SELECT id FROM cl_clans WHERE tag_skel=? AND disbanded IS NULL", (sk,))
        if (row and row["id"] != clan_id) or self._held(sk, "tag", clan_id):
            return "That tag, or one that looks like it, is taken."
        return None

    def create_problem(self, account: dict) -> str | None:
        if self.membership(account["id"]):
            return "Leave your clan before you start a new one."
        if self.acc.ban_of(account=account["id"]):
            return "Clans are not available for this account."
        if self.is_staff(account):
            return None                     # staff: no linked PC, match count or 30-day wait (an official clan)
        if not self.acc.keys_of(account["id"], active_only=True):
            return "Link a PC to your account first."
        need = int(self.cfg("min_matches", 10))
        if (account.get("matches") or 0) < need:
            return "Play %d verified matches before you start a clan." % need
        since = self.now() - CREATE_DAYS * 86400
        if self.store.one("SELECT 1 FROM cl_audit WHERE actor=? AND action='create' AND at>?", (account["id"], since)):
            return "You can start one clan every %d days." % CREATE_DAYS
        return None

    @staticmethod
    def _emblem(v) -> str:
        if isinstance(v, str):
            try:
                v = json.loads(v)
            except ValueError:
                v = {}
        v = v if isinstance(v, dict) else {}
        e = {"shape": _int(v.get("shape"), 0, SHAPES - 1, 0), "icon": _int(v.get("icon"), 0, ICONS - 1, 0),
             "c1": _int(v.get("c1"), 0, COLOURS - 1, 0), "c2": _int(v.get("c2"), 0, COLOURS - 1, 1)}
        return json.dumps(e, sort_keys=True, separators=(",", ":"))

    def _description(self, text) -> tuple[str, bool]:
        """Plain text, one paragraph break kept, at most DESCRIPTION_MAX characters; True when the filter trips."""
        raw = str(text or "").replace("\r", "")
        lines = [re.sub(r"\s+", " ", self.clean(line)) for line in raw.split("\n")]
        out = "\n".join(line for line in lines if line)
        out = re.sub(r"\n{2,}", "\n", out)[:DESCRIPTION_MAX].strip()
        return out, bool(out and self.abusive(out))

    def _audit(self, db, clan_id, actor: str, action: str, detail: dict | None = None) -> None:
        db.db.execute("INSERT INTO cl_audit(clan, actor, action, detail, at) VALUES(?,?,?,?,?)",
                      (clan_id, actor, action, json.dumps(detail or {}, sort_keys=True)[:2000], self.now()))

    def _eligible_from(self, db, account: str, joined: int) -> int:
        left = db.db.execute("SELECT left_at FROM cl_left WHERE account=?", (account,)).fetchone()
        t = joined + ELIGIBLE_HOURS * 3600
        return max(t, left["left_at"] + LEFT_DAYS * 86400) if left else t

    def _add_member(self, db, clan_id: int, account: str, role: str) -> None:
        if db.db.execute("SELECT 1 FROM cl_members WHERE account=?", (account,)).fetchone():
            raise self.Error(409, "That player is already in a clan.")
        n = db.db.execute("SELECT COUNT(*) FROM cl_members WHERE clan=?", (clan_id,)).fetchone()[0]
        cap = int(self.cfg("max_members", MAX_MEMBERS) or 0)
        if cap > 0 and n >= cap:
            raise self.Error(409, "The clan is full.")
        t = self.now()
        db.db.execute("INSERT INTO cl_members VALUES(?,?,?,?,?)", (account, clan_id, role, t, self._eligible_from(db, account, t)))
        db.db.execute("UPDATE cl_invites SET state='joined', closed=? WHERE account=? AND state='open'", (t, account))
        db.db.execute("UPDATE cl_applications SET state='joined', closed=? WHERE account=? AND state='open'", (t, account))
        self.lfc.on_join(db, account)
        self.acc.dirty.set()

    def _remove_member(self, db, m: dict, why: str, actor: str) -> None:
        """Takes a member out; a leader's place passes on (longest-serving officer, else member, else recruit); an empty
        clan disbands."""
        t = self.now()
        db.db.execute("DELETE FROM cl_members WHERE account=?", (m["account"],))
        db.db.execute("INSERT OR REPLACE INTO cl_left VALUES(?,?,?)", (m["account"], m["clan"], t))
        self._audit(db, m["clan"], actor, why, {"member": self.pid(m["account"])})
        if m["role"] == "leader":
            self._succeed(db, m["clan"], actor)
        if why != "deleted":                             # a deleted account is not named, and has nobody to tell
            if why != "leave":                           # removed: told without who did it
                self.events.note(db, "role", m["clan"], [m["account"]], data={"change": "removed"})
            self.events.note(db, "member_left", m["clan"], self.events.heads(db, m["clan"]), subject=m["account"],
                             data={"why": "left" if why == "leave" else "removed"}, actor=actor)
        if not db.db.execute("SELECT 1 FROM cl_members WHERE clan=?", (m["clan"],)).fetchone():
            self._disband(db, m["clan"], actor, "empty")
        self.acc.dirty.set()

    def _succeed(self, db, clan_id: int, actor: str, active_since: int = 0) -> str | None:
        """The lead passes to the longest-serving officer, else member, else recruit; with active_since, only to someone
        active since then."""
        row = db.db.execute("SELECT m.account FROM cl_members m JOIN accounts a ON a.id=m.account WHERE m.clan=? "
                            "AND m.role!='leader' AND a.last_active>=? ORDER BY CASE m.role WHEN 'officer' THEN 0 "
                            "WHEN 'member' THEN 1 ELSE 2 END, m.joined, m.account LIMIT 1", (clan_id, active_since)).fetchone()
        if not row:
            return None
        db.db.execute("UPDATE cl_members SET role='member' WHERE clan=? AND role='leader'", (clan_id,))
        db.db.execute("UPDATE cl_members SET role='leader' WHERE account=?", (row["account"],))
        self._audit(db, clan_id, actor, "leader_passed", {"to": self.pid(row["account"])})
        self.events.note(db, "leader", clan_id, self.events.everyone(db, clan_id), subject=row["account"],
                         data={"why": "idle" if active_since else "left"})
        return row["account"]

    def _disband(self, db, clan_id: int, actor: str, why: str) -> None:
        c = db.db.execute("SELECT * FROM cl_clans WHERE id=?", (clan_id,)).fetchone()
        if not c or c["disbanded"]:
            return
        t = self.now()
        self.events.note(db, "disbanded", clan_id, self.events.everyone(db, clan_id), data={"why": why}, actor=actor)
        for skel, kind in ((c["name_skel"], "name"), (c["tag_skel"], "tag")):
            db.db.execute("INSERT OR REPLACE INTO cl_holds VALUES(?,?,NULL,?)", (skel, kind, t + HOLD_DAYS * 86400))
        for m in db.db.execute("SELECT account FROM cl_members WHERE clan=?", (clan_id,)).fetchall():
            db.db.execute("INSERT OR REPLACE INTO cl_left VALUES(?,?,?)", (m["account"], clan_id, t))
        db.db.execute("DELETE FROM cl_members WHERE clan=?", (clan_id,))
        db.db.execute("UPDATE cl_invites SET state='closed', closed=? WHERE clan=? AND state='open'", (t, clan_id))
        db.db.execute("UPDATE cl_applications SET state='closed', closed=? WHERE clan=? AND state='open'", (t, clan_id))
        db.db.execute("UPDATE cl_clans SET disbanded=?, state='disbanded' WHERE id=?", (t, clan_id))
        self._audit(db, clan_id, actor, "disband", {"why": why})
        self.acc.dirty.set()

    def _need_role(self, me: dict | None, least: str) -> dict:
        if not me:
            raise self.Error(409, "You are not in a clan.")
        if RANK[me["role"]] < RANK[least]:
            raise self.Error(403, "Only the clan %s can do that." % ("leader" if least == "leader" else "leader and officers"))
        c = self.clan(me["clan"])
        if not c:
            raise self.Error(409, "You are not in a clan.")
        return c

    def _not_frozen(self, c: dict) -> None:
        if c["state"] == "frozen":
            raise self.Error(423, "This clan is frozen by staff. Roster and settings cannot change for now.")

    # ------------------------------------------------------------ actions
    def act(self, account_id: str, action: str, args: dict) -> dict:
        self.need_on()
        Error = self.Error
        if action not in ACTIONS:
            raise Error(400, "Bad request.")
        args = args if isinstance(args, dict) else {}
        a = self.acc.account(account_id)
        if not a:
            raise Error(409, "Make your account first.")
        if action == "view":
            return self.view(a)
        if self.acc.ban_of(account=a["id"]) and action not in ("leave", "decline_invite", "withdraw", "block"):
            raise Error(403, "Clans are not available for this account.")
        if self.acc.limited("clans:" + a["id"], 30, 60):
            raise Error(429, "Too many requests. Try again in a minute.")
        with self.store.lock:          # the role read and the change are one step: nothing else writes in between
            me = self.membership(a["id"])
            extra = getattr(self, "_a_" + action)(a, me, args)
            out = self.view(self.acc.account(account_id))
            if isinstance(extra, dict):                  # 1.9.0: find and decline_old answer with the view plus their result
                out.update(extra)
            return out

    def _a_create(self, a, me, args):
        why = self.create_problem(a)
        if why:
            raise self.Error(409, why)
        name = re.sub(r"\s+", " ", self.clean(args.get("name", "")))
        tag = str(args.get("tag", "")).strip().upper()
        staff = self.is_staff(a)
        why = self.name_problem(name, staff=staff)
        if why:
            raise self.Error(400, why, field="name")     # 1.9.0: the launcher shows it under the field
        why = self.tag_problem(tag, staff=staff)
        if why:
            raise self.Error(400, why, field="tag")
        desc, flagged = self._description(args.get("description", ""))
        recruit = args.get("recruit") if args.get("recruit") in RECRUIT_MODES else "apply"
        region = args.get("region") if args.get("region") in REGIONS else "EU"
        lang = args.get("lang") if args.get("lang") in LANGS else "en"
        with self.store.tx() as db:
            if db.db.execute("SELECT 1 FROM cl_members WHERE account=?", (a["id"],)).fetchone():
                raise self.Error(409, "Leave your clan before you start a new one.")
            cid = self._insert_clan(db, name, tag, _int(args.get("colour"), 0, COLOURS - 1, 0), self._emblem(args.get("emblem")),
                                    desc, region, lang, recruit, "description" if flagged else "")
            self._add_member(db, cid, a["id"], "leader")
            # a founder is no new joiner: they may play rated matches once the 72 h lock has passed, like everyone
            self._audit(db, cid, a["id"], "create", dict({"name": name, "tag": tag}, **({"staff": True} if staff else {})))

    def _insert_clan(self, db, name, tag, colour, emblem, desc, region, lang, recruit, hidden) -> int:
        t = self.now()
        try:
            cur = db.db.execute(
                "INSERT INTO cl_clans(name, name_skel, tag, tag_skel, colour, emblem, description, region, lang, recruit, "
                "hidden, created, name_changed, tag_changed) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (name, self.skeleton(name), tag, self.skeleton(tag) or tag.lower(), colour, emblem, desc, region, lang, recruit,
                 hidden, t, t, t))
        except Exception as e:  # noqa: BLE001  (a unique index: someone took the name or tag a moment ago)
            if "UNIQUE" in str(e):
                raise self.Error(409, "That clan name or tag was just taken.") from e
            raise
        db.db.execute("DELETE FROM cl_holds WHERE skel IN (?,?) AND clan IS NULL AND until<=?",
                      (self.skeleton(name), self.skeleton(tag) or tag.lower(), t))
        return cur.lastrowid

    def _a_edit(self, a, me, args):
        c = self._need_role(me, "officer")
        self._not_frozen(c)
        sets, vals, detail = [], [], {}
        if "description" in args:
            desc, flagged = self._description(args.get("description"))
            hidden = {h for h in c["hidden"].split(",") if h}
            if flagged:
                hidden.add("description")                # the filter tripped: hidden until it is clean again
            elif "description:report" not in hidden:
                hidden.discard("description")            # hidden by reports: staff decide, not a new text
            sets += ["description=?", "hidden=?"]
            vals += [desc, ",".join(sorted(hidden))]
            detail["description"] = True
        if "emblem" in args:
            sets.append("emblem=?")
            vals.append(self._emblem(args.get("emblem")))
            detail["emblem"] = True
        if "colour" in args:
            sets.append("colour=?")
            vals.append(_int(args.get("colour"), 0, COLOURS - 1, c["colour"]))
            detail["colour"] = vals[-1]
        for key, allowed in (("recruit", RECRUIT_MODES), ("region", REGIONS), ("lang", LANGS)):
            if key in args:
                if args[key] not in allowed:
                    raise self.Error(400, "Bad %s." % key)
                sets.append(key + "=?")
                vals.append(args[key])
                detail[key] = args[key]
        if not sets:
            return
        with self.store.tx() as db:
            db.db.execute("UPDATE cl_clans SET %s WHERE id=?" % ", ".join(sets), (*vals, c["id"]))
            self._audit(db, c["id"], a["id"], "edit", detail)
        self.acc.dirty.set()

    def _a_rename(self, a, me, args):
        c = self._need_role(me, "leader")
        self._not_frozen(c)
        self._change(a["id"], c, "name", args.get("name", ""))

    def _a_retag(self, a, me, args):
        c = self._need_role(me, "leader")
        self._not_frozen(c)
        self._change(a["id"], c, "tag", args.get("tag", ""))

    def _change(self, actor: str, c: dict, kind: str, value: str, staff: bool = False) -> None:
        t = self.now()
        value = re.sub(r"\s+", " ", self.clean(value)) if kind == "name" else str(value or "").strip().upper()
        if value == c[kind]:
            return
        if not staff and t - c[kind + "_changed"] < CHANGE_DAYS * 86400:
            days = (CHANGE_DAYS * 86400 - (t - c[kind + "_changed"])) // 86400 + 1
            raise self.Error(409, "The clan %s can change again in %d days." % (kind, days))
        official = staff or self.is_staff(self.acc.account(actor) if actor else None)
        if kind == "name":
            why, sk = self.name_problem(value, c["id"], official), self.skeleton(value)
        else:
            why, sk = self.tag_problem(value, c["id"], official), self.skeleton(value) or value.lower()
        if why:
            raise self.Error(400, why)
        old_sk = c[kind + "_skel"]
        with self.store.tx() as db:
            if old_sk != sk:
                db.db.execute("INSERT OR REPLACE INTO cl_holds VALUES(?,?,?,?)", (old_sk, kind, c["id"], t + HOLD_DAYS * 86400))
                db.db.execute("DELETE FROM cl_holds WHERE skel=? AND kind=? AND (clan=? OR until<=?)", (sk, kind, c["id"], t))
            db.db.execute("UPDATE cl_clans SET %s=?, %s_skel=?, %s_changed=? WHERE id=?" % (kind, kind, kind),
                          (value, sk, c[kind + "_changed"] if staff else t, c["id"]))
            hidden = {h for h in c["hidden"].split(",") if h} - {kind, kind + ":report"}
            db.db.execute("UPDATE cl_clans SET hidden=? WHERE id=?", (",".join(sorted(hidden)), c["id"]))
            db.db.execute("UPDATE cl_reports SET state='resolved' WHERE clan=? AND field=? AND state='open'", (c["id"], kind))
            self._audit(db, c["id"], actor, "staff_" + kind if staff else kind, {"from": c[kind], "to": value})
        self.acc.dirty.set()

    def _a_handover(self, a, me, args):
        c = self._need_role(me, "leader")
        self._not_frozen(c)
        m = self.member_by_pid(c["id"], args.get("member"))
        if not m or m["account"] == a["id"]:
            raise self.Error(404, "No such member.")
        with self.store.tx() as db:
            db.db.execute("UPDATE cl_members SET role='officer' WHERE account=?", (a["id"],))
            db.db.execute("UPDATE cl_members SET role='leader' WHERE account=?", (m["account"],))
            self._audit(db, c["id"], a["id"], "handover", {"to": self.pid(m["account"])})
            self.events.note(db, "leader", c["id"], self.events.everyone(db, c["id"]), subject=m["account"],
                             data={"why": "handover"}, actor=a["id"])
        self.acc.dirty.set()

    def _a_disband(self, a, me, args):
        c = self._need_role(me, "leader")
        self._not_frozen(c)                              # a clan under review cannot vanish before staff decide
        if self.skeleton(str(args.get("confirm", ""))) != c["name_skel"]:
            raise self.Error(400, "Type the clan name to confirm.")
        with self.store.tx() as db:
            self._disband(db, c["id"], a["id"], "leader")

    def _a_invite(self, a, me, args):
        c = self._need_role(me, "officer")
        self._not_frozen(c)
        target = self._friend_account(a["id"], args.get("friend")) if args.get("friend") else self._account_by_who(args.get("who"))
        if not target or target["id"] == a["id"]:
            raise self.Error(404, "No player with that name or friend code.")
        if self.acc.limited("clan-invite:" + a["id"], 10, 3600):
            raise self.Error(429, "You sent a lot of invites. Try again in an hour.")
        t = self.now()
        with self.store.tx() as db:
            if db.db.execute("SELECT 1 FROM cl_members WHERE account=?", (target["id"],)).fetchone():
                raise self.Error(409, "That player is already in a clan.")
            if db.db.execute("SELECT 1 FROM cl_blocks WHERE account=? AND clan=?", (target["id"], c["id"])).fetchone():
                return                                   # blocked: the inviter is not told, nothing reaches the player
            n = db.db.execute("SELECT COUNT(*) FROM cl_invites WHERE clan=? AND state='open' AND expires>?",
                              (c["id"], t)).fetchone()[0]
            if n >= MAX_OPEN_INVITES:
                raise self.Error(409, "The clan has %d open invites. Wait for answers first." % MAX_OPEN_INVITES)
            was = db.db.execute("SELECT 1 FROM cl_invites WHERE clan=? AND account=? AND state='open' AND expires>?",
                                (c["id"], target["id"], t)).fetchone()
            if not was:
                self.lfc.on_invite(db, c["id"], target["id"])        # listed players: 20 a day per clan
            db.db.execute("INSERT OR REPLACE INTO cl_invites VALUES(?,?,?,?,?,'open',NULL)",
                          (c["id"], target["id"], a["id"], t, t + INVITE_DAYS * 86400))
            self._audit(db, c["id"], a["id"], "invite", {"player": self.pid(target["id"])})
            if not was:                                  # inviting again only renews the invite: no second ping
                self.events.note(db, "invite", c["id"], [target["id"]])

    def _a_uninvite(self, a, me, args):
        c = self._need_role(me, "officer")
        target = self._account_by_who(args.get("who"))
        if target:
            with self.store.tx() as db:
                db.db.execute("UPDATE cl_invites SET state='withdrawn', closed=? WHERE clan=? AND account=? AND state='open'",
                              (self.now(), c["id"], target["id"]))

    def _open_app(self, clan_id: int, account: str):
        return self.store.one("SELECT * FROM cl_applications WHERE clan=? AND account=? AND state='open' AND created>?",
                              (clan_id, account, self.now() - APPLICATION_DAYS * 86400))

    def _a_accept_app(self, a, me, args):
        c = self._need_role(me, "officer")
        self._not_frozen(c)
        target = self._account_by_who(args.get("member"))
        if not target or not self._open_app(c["id"], target["id"]):
            raise self.Error(404, "No such application.")
        with self.store.tx() as db:
            self._add_member(db, c["id"], target["id"], "recruit")
            self._audit(db, c["id"], a["id"], "accept_app", {"player": self.pid(target["id"])})
            self.events.note(db, "application_answer", c["id"], [target["id"]], data={"answer": "accepted"})
            self.events.note(db, "member_joined", c["id"], self.events.heads(db, c["id"]), subject=target["id"],
                             data={"via": "application"}, actor=a["id"])

    def _a_decline_app(self, a, me, args):
        c = self._need_role(me, "officer")
        target = self._account_by_who(args.get("member"))
        if target:
            with self.store.tx() as db:
                n = db.db.execute("UPDATE cl_applications SET state='declined', closed=? WHERE clan=? AND account=? AND state='open'",
                                  (self.now(), c["id"], target["id"])).rowcount
                if n:
                    self.events.note(db, "application_answer", c["id"], [target["id"]], data={"answer": "declined"})

    def _friend_account(self, account: str, short) -> dict | None:
        """1.9.0: a friend of this account by the short id the friends list shows (the launcher's "Invite to clan"),
        only when that friend is an account. Nobody outside the friends list can be reached this way."""
        short = str(short or "")
        if not re.fullmatch(r"[0-9a-f]{12}", short):
            return None
        row = self.store.one("SELECT b FROM fr_links WHERE a=? AND b LIKE 'a:%' AND substr(b, 3, 12)=?", ("a:" + account, short))
        return self.acc.account(row["b"][2:]) if row else None

    def _a_find(self, a, me, args):
        """1.9.0, the launcher's Invite players box: up to 8 public profiles whose name starts with (then contains) what
        was typed, at least 2 letters or digits. Private profiles never show; each row says whether the player is in a
        clan already or has this clan's invite."""
        c = self._need_role(me, "officer")
        q = re.sub(r"\s+", " ", self.clean(args.get("q", "")))[:24]
        sk = self.skeleton(q)
        if len(sk) < 2:
            return {"found": [], "q": q}
        t = self.now()
        rows = self.store.all(
            "SELECT a.id, a.name, a.matches, r.rating, (SELECT 1 FROM cl_members m WHERE m.account=a.id) inclan, "
            "(SELECT 1 FROM cl_invites i WHERE i.account=a.id AND i.clan=? AND i.state='open' AND i.expires>?) invited "
            "FROM accounts a LEFT JOIN cl_ratings r ON r.account=a.id WHERE a.visibility='public' AND a.id!=? "
            "AND a.skeleton LIKE ? ORDER BY (substr(a.skeleton, 1, ?)=?) DESC, a.last_active DESC LIMIT 20",
            (c["id"], t, a["id"], "%" + sk + "%", len(sk), sk))
        out = []
        for r in rows:
            if self.acc.ban_of(account=r["id"]):
                continue
            out.append({"pid": self.pid(r["id"]), "name": r["name"], "rating": r["rating"], "matches": r["matches"] or 0,
                        "state": "clan" if r["inclan"] else "invited" if r["invited"] else ""})
            if len(out) == 8:
                break
        return {"found": out, "q": q}

    def _a_events_read(self, a, me, args):
        """1.9.0: the launcher's Updates list was seen up to this event."""
        self.events.read(a["id"], args.get("upto"))

    def _a_decline_old(self, a, me, args):
        """1.9.0: decline every open application older than DECLINE_OLD_DAYS in one go (the applicants are told, as for one).
        Applications expire by themselves after APPLICATION_DAYS, so the expired ones are left alone."""
        c = self._need_role(me, "officer")
        t = self.now()
        cut, floor = t - DECLINE_OLD_DAYS * 86400, t - APPLICATION_DAYS * 86400
        with self.store.tx() as db:
            rows = db.db.execute("SELECT account FROM cl_applications WHERE clan=? AND state='open' AND created<=? AND created>?",
                                 (c["id"], cut, floor)).fetchall()
            for r in rows:
                db.db.execute("UPDATE cl_applications SET state='declined', closed=? WHERE clan=? AND account=? AND state='open'",
                              (t, c["id"], r["account"]))
                self.events.note(db, "application_answer", c["id"], [r["account"]], data={"answer": "declined"})
            if rows:
                self._audit(db, c["id"], a["id"], "decline_old", {"count": len(rows)})
        return {"declined": len(rows)}

    def _target_member(self, c: dict, me: dict, args: dict) -> dict:
        m = self.member_by_pid(c["id"], args.get("member"))
        if not m or m["account"] == me["account"]:
            raise self.Error(404, "No such member.")
        return m

    def _a_promote(self, a, me, args):
        c = self._need_role(me, "officer")
        self._not_frozen(c)
        m = self._target_member(c, me, args)
        if m["role"] == "recruit":
            new = "member"                               # an officer may end the recruit week early
        elif m["role"] == "member" and me["role"] == "leader":
            officers = self.store.one("SELECT COUNT(*) n FROM cl_members WHERE clan=? AND role='officer'", (c["id"],))["n"]
            members = self.store.one("SELECT COUNT(*) n FROM cl_members WHERE clan=?", (c["id"],))["n"]
            if officers >= officer_limit(members):
                raise self.Error(409, "A clan of %d has at most %d officers." % (members, officer_limit(members)))
            new = "officer"
        else:
            raise self.Error(403, "Only the leader can make officers; hand over leadership to pass the lead.")
        with self.store.tx() as db:
            db.db.execute("UPDATE cl_members SET role=? WHERE account=?", (new, m["account"]))
            self._audit(db, c["id"], a["id"], "promote", {"member": self.pid(m["account"]), "role": new})
            self.events.note(db, "role", c["id"], [m["account"]], data={"change": "promoted", "role": new})
        self.acc.dirty.set()

    def _a_demote(self, a, me, args):
        c = self._need_role(me, "leader")
        self._not_frozen(c)
        m = self._target_member(c, me, args)
        if m["role"] != "officer":
            raise self.Error(409, "Only officers can be demoted.")
        with self.store.tx() as db:
            db.db.execute("UPDATE cl_members SET role='member' WHERE account=?", (m["account"],))
            self._audit(db, c["id"], a["id"], "demote", {"member": self.pid(m["account"])})
            self.events.note(db, "role", c["id"], [m["account"]], data={"change": "demoted", "role": "member"})
        self.acc.dirty.set()

    def _a_kick(self, a, me, args):
        c = self._need_role(me, "officer")
        self._not_frozen(c)
        m = self._target_member(c, me, args)
        if RANK[m["role"]] >= RANK[me["role"]]:
            raise self.Error(403, "You can only remove members below your own role.")
        with self.store.tx() as db:
            self._remove_member(db, m, "kick", a["id"])

    def _invite_for(self, account: str, args: dict) -> dict:
        c = self.clan_by_tag(args.get("clan"))
        row = c and self.store.one("SELECT * FROM cl_invites WHERE clan=? AND account=? AND state='open' AND expires>?",
                                   (c["id"], account, self.now()))
        if not row:
            raise self.Error(404, "That invite is no longer open.")
        return c

    def _a_accept_invite(self, a, me, args):
        c = self._invite_for(a["id"], args)
        if me:
            raise self.Error(409, "Leave your clan first.")
        self._not_frozen(c)
        with self.store.tx() as db:
            self._add_member(db, c["id"], a["id"], "recruit")
            self._audit(db, c["id"], a["id"], "join", {"via": "invite"})
            self.events.note(db, "invite_answer", c["id"], self.events.heads(db, c["id"]), subject=a["id"],
                             data={"answer": "accepted"}, actor=a["id"])

    def _a_decline_invite(self, a, me, args):
        c = self._invite_for(a["id"], args)
        with self.store.tx() as db:
            db.db.execute("UPDATE cl_invites SET state='declined', closed=? WHERE clan=? AND account=?",
                          (self.now(), c["id"], a["id"]))
            self.events.note(db, "invite_answer", c["id"], self.events.heads(db, c["id"]), subject=a["id"],
                             data={"answer": "declined"}, actor=a["id"])

    def _a_apply(self, a, me, args):
        if me:
            raise self.Error(409, "Leave your clan first.")
        c = self.clan_by_tag(args.get("clan"))
        if not c:
            raise self.Error(404, "No such clan.")
        if c["recruit"] != "apply":
            raise self.Error(409, "This clan is not taking applications." if c["recruit"] == "invite"
                             else "This clan is open: join it directly.")
        note = re.sub(r"\s+", " ", self.clean(args.get("note", "")))[:NOTE_MAX]
        if note and self.abusive(note):
            raise self.Error(400, "That note is not allowed.")
        t = self.now()
        with self.store.tx() as db:
            old = db.db.execute("SELECT state, closed FROM cl_applications WHERE clan=? AND account=?", (c["id"], a["id"])).fetchone()
            if old and old["state"] == "declined" and (old["closed"] or 0) > t - REAPPLY_DAYS * 86400:
                raise self.Error(409, "This clan declined your application. You can apply again later.")
            n = db.db.execute("SELECT COUNT(*) FROM cl_applications WHERE account=? AND state='open' AND created>?",
                              (a["id"], t - APPLICATION_DAYS * 86400)).fetchone()[0]
            if n >= MAX_OPEN_APPLICATIONS:
                raise self.Error(409, "You have %d open applications. Withdraw one first." % MAX_OPEN_APPLICATIONS)
            was = db.db.execute("SELECT 1 FROM cl_applications WHERE clan=? AND account=? AND state='open' AND created>?",
                                (c["id"], a["id"], t - APPLICATION_DAYS * 86400)).fetchone()
            db.db.execute("INSERT OR REPLACE INTO cl_applications VALUES(?,?,?,?,'open',NULL)", (c["id"], a["id"], note, t))
            if not was:                                  # editing the note of an open application pings nobody
                self.events.note(db, "application", c["id"], self.events.heads(db, c["id"]), subject=a["id"])

    def _a_withdraw(self, a, me, args):
        c = self.clan_by_tag(args.get("clan"))
        if c:
            with self.store.tx() as db:
                db.db.execute("UPDATE cl_applications SET state='withdrawn', closed=? WHERE clan=? AND account=? AND state='open'",
                              (self.now(), c["id"], a["id"]))

    def _a_join(self, a, me, args):
        if me:
            raise self.Error(409, "Leave your clan first.")
        c = self.clan_by_tag(args.get("clan"))
        if not c:
            raise self.Error(404, "No such clan.")
        if c["recruit"] != "open":
            raise self.Error(409, "This clan does not take players directly.")
        self._not_frozen(c)
        with self.store.tx() as db:
            self._add_member(db, c["id"], a["id"], "recruit")
            self._audit(db, c["id"], a["id"], "join", {"via": "open"})
            self.events.note(db, "member_joined", c["id"], self.events.heads(db, c["id"]), subject=a["id"],
                             data={"via": "open"}, actor=a["id"])

    def _a_leave(self, a, me, args):
        if not me:
            raise self.Error(409, "You are not in a clan.")
        with self.store.tx() as db:
            self._remove_member(db, me, "leave", a["id"])

    def _a_report(self, a, me, args):
        c = self.clan_by_tag(args.get("clan"))
        field = args.get("field")
        reason = args.get("reason")
        if not c or field not in REPORT_FIELDS or reason not in REPORT_REASONS:
            raise self.Error(400, "Bad request.")
        if me and me["clan"] == c["id"]:
            raise self.Error(409, "You cannot report your own clan.")
        if self.acc.limited("clan-report:" + a["id"], 10, 86400):
            raise self.Error(429, "You sent a lot of reports today.")
        with self.store.tx() as db:
            db.db.execute("INSERT OR IGNORE INTO cl_reports(clan, account, field, reason, created) VALUES(?,?,?,?,?)",
                          (c["id"], a["id"], field, reason, self.now()))
            if field in FIELDS:
                # only reports from established players (the clan-creation bar) hide a field on their own
                n = db.db.execute("SELECT COUNT(DISTINCT r.account) FROM cl_reports r JOIN accounts a ON a.id=r.account "
                                  "WHERE r.clan=? AND r.field=? AND r.state='open' AND a.matches>=?",
                                  (c["id"], field, int(self.cfg("min_matches", 10)))).fetchone()[0]
                if n >= REPORTS_TO_HIDE:
                    hidden = {h for h in c["hidden"].split(",") if h} | {field, field + ":report"}
                    if field not in self._hidden(c):     # the first hide is news; more reports on a hidden field are not
                        self.events.note(db, "hidden", c["id"], self.events.leader(db, c["id"]), data={"field": field, "hidden": True})
                    db.db.execute("UPDATE cl_clans SET hidden=? WHERE id=?", (",".join(sorted(hidden)), c["id"]))
                    self._audit(db, c["id"], "system", "hide", {"field": field, "reports": n})
                    self.acc.dirty.set()

    def _a_block(self, a, me, args):
        c = self.clan_by_tag(args.get("clan"))
        if not c:
            raise self.Error(404, "No such clan.")
        with self.store.tx() as db:
            db.db.execute("INSERT OR IGNORE INTO cl_blocks VALUES(?,?,?)", (a["id"], c["id"], self.now()))
            db.db.execute("UPDATE cl_invites SET state='blocked', closed=? WHERE clan=? AND account=? AND state='open'",
                          (self.now(), c["id"], a["id"]))

    def _a_unblock(self, a, me, args):
        c = self.clan_by_tag(args.get("clan"))
        if c:
            self.store.x("DELETE FROM cl_blocks WHERE account=? AND clan=?", (a["id"], c["id"]))

    # ------------------------------------------------------------ the launcher (signed with the PC key)
    def call(self, body: dict, ip: str) -> dict:
        Error = self.Error
        self.need_on()
        if self.acc.limited("clans-ip:" + ip, 240, 3600):
            raise Error(429, "Too many requests. Try again later.")
        public_hex = str(body.get("public", "")).lower()
        sig_hex = str(body.get("signature", "")).lower()
        action = str(body.get("action", ""))
        stamp = str(body.get("t", ""))
        args_text = body.get("args", "")
        if (not re.fullmatch(r"[0-9a-f]{64}", public_hex) or not re.fullmatch(r"[0-9a-f]{128}", sig_hex)
                or not re.fullmatch(r"[0-9]{12,14}", stamp) or action not in ACTIONS
                or not isinstance(args_text, str) or len(args_text.encode("utf-8")) > 2048):
            raise Error(400, "Bad request.")
        t_ms = int(stamp)
        if abs(time.time() * 1000 - t_ms) > CLANS_SKEW:
            raise Error(400, "Your PC's clock is off. Set it to the right time and try again.")
        public = bytes.fromhex(public_hex)
        if not self.verify(public, message(body), bytes.fromhex(sig_hex)):
            raise Error(401, "The signature does not match this key.")
        try:
            args = json.loads(args_text) if args_text else {}
        except ValueError as e:
            raise Error(400, "Bad request.") from e
        if not isinstance(args, dict):
            raise Error(400, "Bad request.")
        kid = self.key_id(public)
        with self.store.tx() as db:                       # every call is newer than the last one from this PC: no replays
            row = db.db.execute("SELECT last_t FROM cl_clock WHERE kid=?", (kid,)).fetchone()
            if row and t_ms <= row["last_t"]:
                raise Error(409, "That request was already handled.")
            db.db.execute("INSERT OR REPLACE INTO cl_clock VALUES(?,?)", (kid, t_ms))
        if self.acc.ban_of(kid=kid):
            raise Error(403, "Clans are not available for this PC.")
        row = self.store.one("SELECT account FROM keys WHERE kid=? AND retired IS NULL", (kid,))
        if not row:
            raise Error(409, "Link this PC to a TrueCombat account to use clans.")
        out = self.act(row["account"], action, args)
        return self.launcher_extras(row["account"], out)

    def launcher_extras(self, account: str, out: dict) -> dict:
        """1.9.0, only for the launcher: its 10 newest clan updates with the unread count, and for a player without a
        clan the 3 recruiting clans that fit them best (from their looking-for-clan listing, else their region)."""
        feed = self.events.feed(account)
        out["events"] = {"unread": feed["unread"], "items": feed["events"][:10]}
        a = self.acc.account(account)
        if a and not out.get("clan") and not self.acc.ban_of(account=account):
            listing = self.lfc.listing(account)
            out["suggest"] = self.lfc.clans_for(a, listing)[:3]
        return out

    # ------------------------------------------------------------ what people see
    def _hidden(self, c: dict) -> set:
        return {h for h in c["hidden"].split(",") if h and ":" not in h}

    def card(self, c: dict, count: int | None = None) -> dict:
        hidden = self._hidden(c)
        if count is None:
            count = self.store.one("SELECT COUNT(*) n FROM cl_members WHERE clan=?", (c["id"],))["n"]
        return {"tag": c["tag"], "showTag": "tag" not in hidden,
                "name": "Clan under review" if "name" in hidden else c["name"], "colour": c["colour"],
                "emblem": json.loads(self._emblem(c["emblem"])) if "emblem" not in hidden else None,
                "logo": self.logos.public_logo(c) if self.logos.enabled() else None,
                "region": c["region"], "lang": c["lang"], "recruit": c["recruit"], "members": count,
                "created": c["created"], "frozen": c["state"] == "frozen"}

    def roster(self, c: dict, inside: bool) -> list:
        """Public: hidden accounts are "Private member" with no id. Inside the clan everyone sees names and eligibility."""
        t, out = self.now(), []
        for m in self.members(c["id"]):
            private = m["visibility"] != "public" and not inside
            row = {"name": "Private member" if private else m["name"], "pid": None if private else self.pid(m["account"]),
                   "role": m["role"], "joined": m["joined"]}
            if inside:
                row["eligible"] = m["eligible_from"] <= t
                row["eligibleIn"] = max(0, m["eligible_from"] - t)
            out.append(row)
        out.sort(key=lambda r: (-RANK[r["role"]], r["joined"]))
        return out

    def public(self, tag: str, viewer: str | None = None) -> dict:
        self.need_on()
        c = self.clan_by_tag(tag)
        if not c:
            raise self.Error(404, "No such clan.")
        me = self.membership(viewer) if viewer else None
        inside = bool(me and me["clan"] == c["id"])
        out = self.card(c)
        out["description"] = "" if "description" in self._hidden(c) else c["description"]
        out["roster"] = self.roster(c, inside)
        return out

    def directory(self, q: str = "", region: str = "", recruit: str = "", offset: int = 0) -> dict:
        self.need_on()
        q = re.sub(r"\s+", " ", self.clean(q))[:24]
        sql = ("SELECT c.*, (SELECT COUNT(*) FROM cl_members m WHERE m.clan=c.id) n FROM cl_clans c "
               "WHERE c.disbanded IS NULL")
        args = []
        if q:
            sql += " AND (c.name_skel LIKE ? OR c.tag LIKE ?)"
            args += ["%" + (self.skeleton(q) or q.lower()) + "%", "%" + q.upper() + "%"]
        if region in REGIONS:
            sql += " AND c.region=?"
            args.append(region)
        if recruit in RECRUIT_MODES:
            sql += " AND c.recruit=?"
            args.append(recruit)
        sql += " ORDER BY n DESC, c.created LIMIT 51 OFFSET ?"
        args.append(max(0, min(int(offset or 0), 10000)))
        rows = self.store.all(sql, args)
        return {"clans": [self.card(r, r["n"]) for r in rows[:50]], "more": len(rows) > 50}

    def view(self, a: dict) -> dict:
        """What the website account page and the launcher Clan page show for one account."""
        t = self.now()
        me = self.membership(a["id"])
        out = {"clan": None, "invites": [], "applications": [], "canCreate": None}
        if me:
            c = self.clan(me["clan"])
            card = self.card(c)
            card["description"] = c["description"]
            card["role"] = me["role"]
            card["you"] = self.pid(a["id"])
            card["roster"] = self.roster(c, True)
            card["nameChangeIn"] = max(0, CHANGE_DAYS * 86400 - (t - c["name_changed"]))
            card["tagChangeIn"] = max(0, CHANGE_DAYS * 86400 - (t - c["tag_changed"]))
            card["underReview"] = sorted(self._hidden(c))
            if self.logos.enabled():
                self.logos.collect()
                last = self.store.one("SELECT * FROM cl_logos WHERE clan=? ORDER BY created DESC LIMIT 1", (c["id"],))
                card["logoReview"] = self.logos._row(last, False) if last and last["state"] != "replaced" else None
            if RANK[me["role"]] >= RANK["officer"]:
                card["applications"] = [
                    {"pid": self.pid(r["account"]), "name": r["name"], "note": r["note"], "at": r["created"]}
                    for r in self.store.all("SELECT p.*, a.name FROM cl_applications p JOIN accounts a ON a.id=p.account "
                                            "WHERE p.clan=? AND p.state='open' AND p.created>? ORDER BY p.created",
                                            (c["id"], t - APPLICATION_DAYS * 86400))]
                card["invitesOut"] = [
                    {"pid": self.pid(r["account"]), "name": r["name"], "expires": r["expires"]}
                    for r in self.store.all("SELECT i.*, a.name FROM cl_invites i JOIN accounts a ON a.id=i.account "
                                            "WHERE i.clan=? AND i.state='open' AND i.expires>? ORDER BY i.created",
                                            (c["id"], t))]
            out["clan"] = card
        else:
            out["canCreate"] = self.create_problem(a) or True
        out["invites"] = [self.card(c) for c in self.store.all(
            "SELECT c.* FROM cl_invites i JOIN cl_clans c ON c.id=i.clan WHERE i.account=? AND i.state='open' AND i.expires>? "
            "AND c.disbanded IS NULL ORDER BY i.created", (a["id"], t))]
        out["applications"] = [self.card(c) for c in self.store.all(
            "SELECT c.* FROM cl_applications p JOIN cl_clans c ON c.id=p.clan WHERE p.account=? AND p.state='open' "
            "AND p.created>? AND c.disbanded IS NULL ORDER BY p.created", (a["id"], t - APPLICATION_DAYS * 86400))]
        return out

    def of_account(self, account: str) -> dict | None:
        """The clan line on a player page: the public card (tag, name, colour, emblem, logo) plus the player's role.
        "tag" is always there, because the clan page is found by it; "showTag" says whether it may be shown."""
        m = self.membership(account)
        c = m and self.clan(m["clan"])
        if not c:
            return None
        card = self.card(c)
        return {"tag": card["tag"], "showTag": card["showTag"], "name": card["name"], "colour": card["colour"],
                "emblem": card["emblem"], "logo": card["logo"], "role": m["role"]}

    # ------------------------------------------------------------ game servers
    def clans_txt(self) -> str:
        """TCPCLANS1 <time>, then "<key tag> <clan id> <TAG> <colour> <role l|o|m|r> <ready from>" per linked PC key of
        every member of a clan whose tag is not under review. Banned accounts are left out. <ready from> (1.10.0) is the
        unix time the member may play clan matches from (eligible_from); a reader of the first five words is
        unaffected (game servers read clans.txt from 0.43.0)."""
        lines = []
        rows = self.store.all("SELECT m.account, m.role, m.eligible_from, c.id, c.tag, c.colour, c.hidden FROM cl_members m "
                              "JOIN cl_clans c ON c.id=m.clan WHERE c.disbanded IS NULL")
        for r in rows:
            if "tag" in {h for h in r["hidden"].split(",") if h} or self.acc.ban_of(account=r["account"]):
                continue
            for k in self.acc.keys_of(r["account"], active_only=True):
                lines.append("%s %d %s %d %s %d" % (self.key_tag(k["kid"]), r["id"], r["tag"], r["colour"], ROLE_CODE[r["role"]],
                                                    max(0, int(r["eligible_from"] or 0))))
        return "\n".join(["TCPCLANS1 %d" % self.now()] + sorted(lines)) + "\n"

    def clanlogos_txt(self) -> str:
        """TCPCLANART1 <time>, then "<clan id> <shape> <icon> <c1> <c2> <logo>" (1.10.0) for every live clan whose
        tag is not under review (as in clans.txt): its emblem (indexes into the site's EMB_SHAPES, EMB_ICONS and CLAN_COLOURS) and the SHA-256 of its approved
        512 px logo on the media host, or "-". A clan whose emblem is hidden while staff look at a report gets no line
        (the game then shows its tag only); a hidden logo is "-". Game servers 0.43.0 and newer read it."""
        lines = []
        logos = self.logos.enabled()
        for c in self.store.all("SELECT * FROM cl_clans WHERE disbanded IS NULL ORDER BY id"):
            hidden = self._hidden(c)
            if "tag" in hidden or "emblem" in hidden:
                continue
            e = json.loads(self._emblem(c["emblem"]))
            sha = self.logos.public_logo(c) if logos else None
            sha = sha if isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha) else "-"
            lines.append("%d %d %d %d %d %s" % (c["id"], e["shape"], e["icon"], e["c1"], e["c2"], sha))
        return "\n".join(["TCPCLANART1 %d" % self.now()] + lines) + "\n"

    def stats_rosters(self) -> list:
        """For the stats service (1.8.0, with every alias push): each live clan's members by stats id, when they joined,
        and their name only when their profile is public. The stats service builds the clan page's numbers from it."""
        if not self.enabled():
            return []
        out = {}
        for r in self.store.all("SELECT c.id, c.tag, m.account, m.joined, a.name, a.visibility FROM cl_members m "
                                "JOIN cl_clans c ON c.id=m.clan JOIN accounts a ON a.id=m.account WHERE c.disbanded IS NULL"):
            c = out.setdefault(r["id"], {"id": r["id"], "tag": r["tag"], "members": []})
            c["members"].append({"id": self.pid(r["account"]), "joined": r["joined"],
                                 "name": r["name"] if r["visibility"] == "public" else None})
        return [out[k] for k in sorted(out)]

    # ------------------------------------------------------------ housekeeping, privacy
    def tidy(self) -> dict:
        t = self.now()
        out = {}
        with self.store.tx() as db:
            for r in db.db.execute("SELECT account, clan FROM cl_members WHERE role='recruit' AND joined<?",
                                   (t - RECRUIT_DAYS * 86400,)).fetchall():
                self.events.note(db, "recruit_done", r["clan"], [r["account"]])
            out["recruits"] = db.db.execute("UPDATE cl_members SET role='member' WHERE role='recruit' AND joined<?",
                                            (t - RECRUIT_DAYS * 86400,)).rowcount
            db.db.execute("UPDATE cl_invites SET state='expired', closed=? WHERE state='open' AND expires<=?", (t, t))
            db.db.execute("UPDATE cl_applications SET state='expired', closed=? WHERE state='open' AND created<=?",
                          (t, t - APPLICATION_DAYS * 86400))
            gone = t - CLOSED_KEEP_DAYS * 86400
            db.db.execute("DELETE FROM cl_invites WHERE state!='open' AND closed<?", (gone,))
            db.db.execute("DELETE FROM cl_applications WHERE state!='open' AND closed<?", (gone,))
            db.db.execute("DELETE FROM cl_holds WHERE until<?", (t,))
            db.db.execute("DELETE FROM cl_left WHERE left_at<?", (t - LEFT_DAYS * 86400,))
            db.db.execute("DELETE FROM cl_audit WHERE at<?", (t - AUDIT_DAYS * 86400,))
            db.db.execute("DELETE FROM cl_clock WHERE last_t<?", ((t - 86400) * 1000,))
            # disbanded clans' pages go after 90 days; the row stays (match history names it) without its text
            db.db.execute("UPDATE cl_clans SET description='', emblem='{}' WHERE disbanded IS NOT NULL AND disbanded<?",
                          (t - 90 * 86400,))
            passed = 0
            for row in db.db.execute("SELECT m.clan FROM cl_members m JOIN accounts a ON a.id=m.account "
                                     "WHERE m.role='leader' AND a.last_active<?", (t - LEADER_IDLE_DAYS * 86400,)).fetchall():
                if self._succeed(db, row["clan"], "system", t - LEADER_IDLE_DAYS * 86400):
                    passed += 1
            out["leaders_passed"] = passed
        out["logos"] = self.logos.tidy()
        out["events"] = self.events.tidy()
        out.update(self.lfc.tidy())
        if out["recruits"] or passed:
            self.acc.dirty.set()
        return out

    def forget(self, account: str) -> None:
        """A deleted account: out of its clan (the lead passes on), its invites, applications, blocks and reports go,
        and the audit log no longer names it."""
        with self.store.tx() as db:
            m = db.db.execute("SELECT * FROM cl_members WHERE account=?", (account,)).fetchone()
            if m:
                self._remove_member(db, dict(m), "deleted", "deleted")
            self.events.forget(db, account)
            self.lfc.forget(db, account)
            for table in ("cl_invites", "cl_applications", "cl_blocks", "cl_reports", "cl_left"):
                db.db.execute("DELETE FROM %s WHERE account=?" % table, (account,))
            db.db.execute("UPDATE cl_invites SET by_whom='deleted' WHERE by_whom=?", (account,))
            db.db.execute("UPDATE cl_audit SET actor='deleted' WHERE actor=?", (account,))
            pid = self.pid(account)
            for r in db.db.execute("SELECT id, detail FROM cl_audit WHERE detail LIKE ?", ("%" + pid + "%",)).fetchall():
                db.db.execute("UPDATE cl_audit SET detail=? WHERE id=?", (r["detail"].replace(pid, "deleted"), r["id"]))
        self.logos.forget(account)

    def export(self, account: str) -> dict:
        m = self.membership(account)
        c = m and self.store.one("SELECT * FROM cl_clans WHERE id=?", (m["clan"],))
        return {
            "membership": {"clan": c["tag"], "name": c["name"], "role": m["role"], "joined": m["joined"]} if c else None,
            "invites": self.store.all("SELECT c.tag, i.created, i.state FROM cl_invites i JOIN cl_clans c ON c.id=i.clan "
                                      "WHERE i.account=?", (account,)),
            "applications": self.store.all("SELECT c.tag, p.note, p.created, p.state FROM cl_applications p JOIN cl_clans c "
                                           "ON c.id=p.clan WHERE p.account=?", (account,)),
            "blocked": [r["tag"] for r in self.store.all("SELECT c.tag FROM cl_blocks b JOIN cl_clans c ON c.id=b.clan "
                                                         "WHERE b.account=?", (account,))],
            "reports": self.store.all("SELECT c.tag, r.field, r.reason, r.created FROM cl_reports r JOIN cl_clans c "
                                      "ON c.id=r.clan WHERE r.account=?", (account,)),
            "actions": self.store.all("SELECT action, at FROM cl_audit WHERE actor=? ORDER BY at", (account,)),
            "logos": self.logos.export(account),
            "notifications": self.events.export(account),
            "lookingForClan": self.lfc.export(account),
        }

    # ------------------------------------------------------------ staff (portal) and the bot, loopback only
    def staff_list(self, q: str = "", state: str = "") -> dict:
        sql = ("SELECT c.*, (SELECT COUNT(*) FROM cl_members m WHERE m.clan=c.id) n, (SELECT COUNT(*) FROM cl_reports r "
               "WHERE r.clan=c.id AND r.state='open') reports FROM cl_clans c WHERE 1=1")
        args = []
        if q:
            sql += " AND (c.name LIKE ? OR c.tag LIKE ?)"
            args += ["%" + q[:24] + "%", "%" + q[:5].upper() + "%"]
        if state in ("active", "frozen", "disbanded"):
            sql += " AND c.state=?"
            args.append(state)
        sql += " ORDER BY reports DESC, c.created DESC LIMIT 200"
        return {"clans": [{"id": r["id"], "tag": r["tag"], "name": r["name"], "state": r["state"], "members": r["n"],
                           "reports": r["reports"], "hidden": r["hidden"], "created": r["created"],
                           "logo": r.get("logo")}
                          for r in self.store.all(sql, args)]}

    def staff_clan(self, clan_id) -> dict:
        c = self.store.one("SELECT * FROM cl_clans WHERE id=?", (clan_id,))
        if not c:
            raise self.Error(404, "No such clan.")
        return {"clan": c, "roster": [{"account": m["account"], "pid": self.pid(m["account"]), "name": m["name"],
                                       "role": m["role"], "joined": m["joined"]} for m in self.members(c["id"])],
                "reports": self.store.all("SELECT r.*, a.name reporter FROM cl_reports r LEFT JOIN accounts a ON a.id=r.account "
                                          "WHERE r.clan=? ORDER BY r.created DESC LIMIT 200", (c["id"],)),
                "audit": self.store.all("SELECT * FROM cl_audit WHERE clan=? ORDER BY at DESC LIMIT 300", (c["id"],)),
                "logos": self.logos.clan_history(c["id"])}

    def staff_act(self, d: dict) -> dict:
        with self.store.lock:
            return self._staff_act(d if isinstance(d, dict) else {})

    def _staff_act(self, d: dict) -> dict:
        action, by = str(d.get("action", "")), "staff:" + str(d.get("by", "?"))[:40]
        if action not in STAFF_ACTIONS:
            raise self.Error(400, "Bad action.")
        if action in ("reserve", "unreserve"):
            word = re.sub(r"\s+", " ", self.clean(d.get("word", "")))[:24]
            sk = self.skeleton(word) or word.lower()
            if not sk:
                raise self.Error(400, "Give a word.")
            if action == "reserve":
                self.store.x("INSERT OR REPLACE INTO cl_reserved VALUES(?,?,?,?)", (sk, word, by, self.now()))
            else:
                self.store.x("DELETE FROM cl_reserved WHERE skel=?", (sk,))
            return {"ok": True}
        c = self.store.one("SELECT * FROM cl_clans WHERE id=? AND disbanded IS NULL", (d.get("clan"),))
        if not c:
            raise self.Error(404, "No such clan.")
        if action in ("rename", "retag"):
            kind = "name" if action == "rename" else "tag"
            self._change(by, c, kind, d.get("value", ""), staff=True)
            return {"ok": True}
        with self.store.tx() as db:
            if action == "clear":
                field = d.get("field")
                if field not in ("description", "emblem"):
                    raise self.Error(400, "Clear description or emblem.")
                db.db.execute("UPDATE cl_clans SET %s=? WHERE id=?" % field, ("" if field == "description" else "{}", c["id"]))
            elif action in ("freeze", "unfreeze"):
                db.db.execute("UPDATE cl_clans SET state=? WHERE id=?", ("frozen" if action == "freeze" else "active", c["id"]))
            elif action == "disband":
                self._disband(db, c["id"], by, "staff")
            elif action == "remove":
                m = db.db.execute("SELECT * FROM cl_members WHERE account=? AND clan=?", (d.get("account"), c["id"])).fetchone()
                if not m:
                    raise self.Error(404, "No such member.")
                self._remove_member(db, dict(m), "staff_remove", by)
            elif action == "unhide":
                field = d.get("field")
                if field in self._hidden(c):
                    self.events.note(db, "hidden", c["id"], self.events.leader(db, c["id"]), data={"field": field, "hidden": False})
                hidden = {h for h in c["hidden"].split(",") if h} - {field, str(field) + ":report"}
                db.db.execute("UPDATE cl_clans SET hidden=? WHERE id=?", (",".join(sorted(hidden)), c["id"]))
                db.db.execute("UPDATE cl_reports SET state='dismissed' WHERE clan=? AND field=? AND state='open'",
                              (c["id"], field))
            elif action == "close_reports":
                db.db.execute("UPDATE cl_reports SET state='closed' WHERE clan=? AND state='open'", (c["id"],))
            detail = {k: str(d.get(k))[:200] for k in ("field", "reason") if d.get(k)}
            if d.get("account"):
                detail["member"] = self.pid(str(d["account"]))
            self._audit(db, c["id"], by, "staff_" + action, detail)
        self.acc.dirty.set()
        return {"ok": True}

    def import_teams(self, d: dict) -> dict:
        """Bot 1.6.0, once: the Discord bot's teams become clans. A team whose captain has an account becomes a clan with
        the same name and tag when both pass the usual checks (the creation bar does not apply: these teams exist
        already); members with an account and no clan join as members; the team's ladder record is kept in the clan's
        audit log. Members without an account are named back so the bot can tell them. dry_run (the default) changes
        nothing and answers what would happen. A team is imported at most once."""
        teams = d.get("teams") if isinstance(d.get("teams"), list) else []
        dry = d.get("dry_run", True) is not False
        out = []
        for tm in teams[:500]:
            if not isinstance(tm, dict):
                continue
            team_id = _int(tm.get("id"), 1, 2 ** 62, 0)
            name = re.sub(r"\s+", " ", self.clean(str(tm.get("name", ""))[:40]))
            tag = str(tm.get("tag", "")).strip().upper()[:8]
            r = {"team": team_id, "name": name, "tag": tag}
            out.append(r)
            if not team_id:
                r.update(result="skipped", why="No team id.")
                continue
            done = self.store.one("SELECT clan FROM cl_imports WHERE team=?", (team_id,))
            if done:
                r.update(result="done", why="Imported before.", clan=done["clan"])
                continue
            cap = self.acc.by_discord(str(tm.get("captain", "")))
            if not cap:
                r.update(result="skipped", why="The captain has no TrueCombat account.")
                continue
            if self.store.one("SELECT 1 AS x FROM cl_members WHERE account=?", (cap["id"],)):
                r.update(result="skipped", why="The captain is in a clan already.")
                continue
            why = self.name_problem(name) or self.tag_problem(tag)
            if why:
                r.update(result="skipped", why=why)
                continue
            joiners, no_account, busy, seen = [], [], [], {cap["id"]}
            for m in (tm.get("members") or [])[:500]:
                a = self.acc.by_discord(str(m))
                if not a:
                    no_account.append(str(m))
                elif a["id"] in seen:
                    continue
                elif self.store.one("SELECT 1 AS x FROM cl_members WHERE account=?", (a["id"],)):
                    busy.append(str(m))
                else:
                    joiners.append(a)
                    seen.add(a["id"])
            r.update(leader=cap["name"], members=[a["name"] for a in joiners], noAccount=no_account, inClan=busy)
            if dry:
                r["result"] = "would create"
                continue
            record = {"team": team_id, "rating": tm.get("rating"), "wins": tm.get("wins"), "losses": tm.get("losses")}
            record = {k: v for k, v in record.items() if isinstance(v, (int, float))}
            try:
                with self.store.tx() as db:
                    cid = self._insert_clan(db, name, tag, 0, self._emblem(None), "", "EU", "en", "invite", "")
                    self._add_member(db, cid, cap["id"], "leader")
                    for a in joiners:
                        self._add_member(db, cid, a["id"], "member")
                    db.db.execute("INSERT INTO cl_imports VALUES(?,?,?)", (team_id, cid, self.now()))
                    self._audit(db, cid, "staff:import", "import", dict(record, name=name, tag=tag))
            except self.Error as e:
                r.update(result="skipped", why=e.message if hasattr(e, "message") else str(e))
                continue
            r.update(result="created", clan=cid)
        return {"dryRun": dry, "teams": out}

    def for_discord(self, discord_id: str, action: str, args: dict) -> dict:
        """The bot acts for a Discord user as the account that Discord id signs in to."""
        a = self.acc.by_discord(str(discord_id or ""))
        if not a:
            raise self.Error(409, "Make a TrueCombat account first: https://truecombat.eu/account.html")
        return self.act(a["id"], action, args if isinstance(args, dict) else {})
