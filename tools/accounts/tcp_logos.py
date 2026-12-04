"""Clan logos (accounts 1.7.0): editor logos and uploaded images, each shown only after staff approve it.

Nothing a player sends is stored as-is, served or opened by a person. The service checks a submission, puts it in the
image worker's inbox and forgets the bytes; the worker (tcp_logo_worker.py, its own sandboxed service) redraws it as
fresh PNGs at 512, 256, 128, 64 and 32 px. Staff see only those PNGs. An approved logo's PNGs are copied to the media
folder under their SHA-256 (media.truecombat.eu/clan/<sha256>-<size>.png); a clan's card names that hash.

Folders (config "logos"):
  spool/inbox    this service writes <id>.job (+ <id>.bin for an upload); the worker takes them
  spool/outbox   the worker writes <id>/ with the PNGs and result.json; this service moves it to store/
  store/<id>/    the redrawn PNGs of every submission still kept (pending, approved, or decided less than 30 days ago)
  media/         approved PNGs by hash, served by the media host

States: processing -> pending -> approved | rejected | withdrawn;  processing -> failed;
        approved -> replaced (a newer one was approved) | revoked (staff)."""
import errno
import hashlib
import json
import logging
import os
import re
import secrets
import shutil
import threading
import time

import tcp_logo_doc as D

log = logging.getLogger("tcp-accounts")

SIZES = (512, 256, 128, 64, 32)
UPLOAD_MAX = 2 * 1024 * 1024
DOC_BODY_MAX = D.DOC_MAX + 4096
PER_CLAN_DAY = 3                  # submissions per clan per 24 h, editor and uploads together (failed ones aside)
PER_IP_DAY = 10                   # uploads per address per 24 h
AUTO_LOCK_REJECTS = 3             # this many rejections within AUTO_LOCK_WINDOW lock submissions for AUTO_LOCK_DAYS
AUTO_LOCK_WINDOW = 7 * 86400
AUTO_LOCK_DAYS = 7
ABUSE_LOCK_DAYS = 30              # staff "reject and lock"
PROCESS_TIMEOUT = 120             # a submission the worker has not answered by then fails
KEEP_DAYS = 30                    # PNGs of decided submissions, and media of logos no longer in use
HISTORY = 10                      # submissions a clan sees, newest first
SIMILAR_BITS = 10                 # difference hash distance that counts as "looks like a rejected logo"
REJECT_REASONS = {"offensive": "It contains offensive or hateful content.",
                  "sexual": "It contains sexual content.",
                  "copyright": "It uses artwork or a brand that belongs to someone else.",
                  "impersonation": "It looks like staff, TrueCombat or another clan.",
                  "unreadable": "It does not read well at the sizes logos are shown.",
                  "other": "It cannot be used as a clan logo."}
MAGIC = ((b"\x89PNG\r\n\x1a\n", "png"), (b"\xff\xd8\xff", "jpeg"))

DDL = """
CREATE TABLE IF NOT EXISTS cl_logos(id TEXT PRIMARY KEY, clan INTEGER NOT NULL, kind TEXT NOT NULL, doc TEXT,
  texts TEXT NOT NULL DEFAULT '[]', state TEXT NOT NULL, sha TEXT, dhash TEXT, by_whom TEXT NOT NULL, created INTEGER NOT NULL,
  decided INTEGER, decided_by TEXT, reason TEXT, note TEXT, flag TEXT NOT NULL DEFAULT '', similar_to TEXT, files INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS cl_logos_clan ON cl_logos(clan, created);
CREATE INDEX IF NOT EXISTS cl_logos_state ON cl_logos(state, created);
CREATE TABLE IF NOT EXISTS cl_logo_locks(clan INTEGER PRIMARY KEY, until INTEGER NOT NULL, reason TEXT NOT NULL);
"""


def image_kind(head: bytes) -> str | None:
    for sig, kind in MAGIC:
        if head.startswith(sig):
            return kind
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    return None


def hamming(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


class Logos:
    def __init__(self, clans):
        self.cl, self.acc, self.store, self.Error, self.now = clans, clans.acc, clans.store, clans.Error, clans.now
        with self.store.lock:
            self.store.db.executescript(DDL)
            cols = {r[1] for r in self.store.db.execute("PRAGMA table_info(cl_clans)")}
            if "logo" not in cols:
                self.store.db.execute("ALTER TABLE cl_clans ADD COLUMN logo TEXT")
        self.libs = {}
        self.collect_lock = threading.Lock()
        if self.enabled():
            self._dirs()
            self.load_libs()

    # ------------------------------------------------------------ config and files
    def cfg(self, key: str, default=None):
        c = self.acc.cfg.get("logos") or {}
        return c.get(key, default) if isinstance(c, dict) else default

    def enabled(self) -> bool:
        return bool(self.cfg("enabled", False)) and self.cl.enabled()

    def need_on(self) -> None:
        self.cl.need_on()
        if not self.enabled():
            raise self.Error(404, "Clan logos are not open yet.")
        if not self.libs:                          # turned on after the service started
            self._dirs()
            self.load_libs()

    def _dirs(self) -> None:
        for key in ("inbox", "outbox", "store", "media"):
            os.makedirs(self.path(key), exist_ok=True)

    def path(self, key: str, *more: str) -> str:
        spool = self.cfg("spool", "/var/lib/tcp-logos")
        base = {"inbox": os.path.join(spool, "inbox"), "outbox": os.path.join(spool, "outbox"),
                "store": self.cfg("store", os.path.join(self.acc.cfg.get("data_dir", "/var/lib/tcp-accounts"), "logos")),
                "media": self.cfg("media", "/var/lib/tcp-media/clan")}[key]
        return os.path.join(base, *more)

    def load_libs(self) -> None:
        folder = self.cfg("lib_dir", os.path.dirname(os.path.abspath(__file__)))
        for name in sorted(os.listdir(folder)):
            m = re.fullmatch(r"logo-lib-(\d+)\.json", name)
            if m:
                lib = D.Library.load(os.path.join(folder, name))
                if lib.v != int(m.group(1)):
                    raise SystemExit("%s says it is library %d" % (name, lib.v))
                self.libs[lib.v] = lib
        if not self.libs:
            raise SystemExit("no logo library (logo-lib-N.json) in " + folder)

    def media_url(self) -> str:
        return str(self.cfg("media_url", "https://media.truecombat.eu/clan/"))

    # ------------------------------------------------------------ what cards and views carry
    def public_logo(self, c: dict) -> str | None:
        """The approved logo's hash for a clan card, unless reports hide it while staff look again."""
        if not c.get("logo") or "logo" in self.cl._hidden(c):
            return None
        row = self.store.one("SELECT sha FROM cl_logos WHERE id=? AND state='approved'", (c["logo"],))
        return row["sha"] if row else None

    def _row(self, r: dict, mine: bool) -> dict:
        out = {"id": r["id"], "kind": r["kind"], "state": r["state"], "created": r["created"], "decided": r["decided"]}
        if r["state"] in ("rejected", "revoked"):
            out["reason"] = REJECT_REASONS.get(r["reason"] or "other", REJECT_REASONS["other"])
            out["note"] = r["note"] or ""
        if r["state"] == "failed":
            out["reason"] = r["note"] or "The image could not be read."
        if r["state"] in ("approved", "replaced") and r["sha"]:
            out["sha"] = r["sha"]
        if mine and r["kind"] == "editor" and r["doc"]:
            out["doc"] = json.loads(r["doc"])
        out["preview"] = bool(r["files"])
        return out

    def lock_of(self, clan_id: int) -> dict | None:
        row = self.store.one("SELECT until, reason FROM cl_logo_locks WHERE clan=?", (clan_id,))
        return row if row and row["until"] > self.now() else None

    def state(self, account_id: str) -> dict:
        """The website editor's view: the clan's logo, its recent submissions, and whether a new one may go in."""
        self.need_on()
        self.collect()
        me = self.cl.membership(account_id)
        if not me:
            raise self.Error(409, "You are not in a clan.")
        c = self.cl.clan(me["clan"])
        rows = self.store.all("SELECT * FROM cl_logos WHERE clan=? ORDER BY created DESC LIMIT ?", (c["id"], HISTORY))
        officer = self.cl_rank(me) >= 2
        lock = self.lock_of(c["id"])
        why = self._submit_problem(c, me) if officer else "Only the clan leader and officers can change the logo."
        return {"logo": self.public_logo(c), "mediaUrl": self.media_url(), "libs": sorted(self.libs),
                "history": [self._row(r, True) for r in rows], "lockedUntil": lock["until"] if lock else None,
                "canSubmit": why is None, "why": why, "role": me["role"], "starter": json.loads(self.cl._emblem(c["emblem"])),
                "hiddenByReports": "logo" in self.cl._hidden(c)}

    @staticmethod
    def cl_rank(me: dict) -> int:
        return {"leader": 3, "officer": 2, "member": 1, "recruit": 0}[me["role"]]

    # ------------------------------------------------------------ submitting
    def _submit_problem(self, c: dict, me: dict) -> str | None:
        if c["state"] == "frozen":
            return "This clan is frozen by staff."
        lock = self.lock_of(c["id"])
        if lock:
            return "Logo changes are paused for this clan until %s." % time.strftime("%d %b %Y", time.gmtime(lock["until"]))
        if self.store.one("SELECT 1 FROM cl_logos WHERE clan=? AND state IN ('processing','pending')", (c["id"],)):
            return "A logo is already waiting for review. Withdraw it first to send another."
        # images the worker could not use do not count: the clan only learns why after sending
        n = self.store.one("SELECT COUNT(*) n FROM cl_logos WHERE clan=? AND created>? AND state<>'failed'",
                           (c["id"], self.now() - 86400))["n"]
        if n >= PER_CLAN_DAY:
            return "A clan can send %d logos a day. Try again tomorrow." % PER_CLAN_DAY
        return None

    def _officer_clan(self, account_id: str) -> tuple[dict, dict, dict]:
        a = self.acc.account(account_id)
        if not a:
            raise self.Error(409, "Make your account first.")
        if self.acc.ban_of(account=a["id"]):
            raise self.Error(403, "Clans are not available for this account.")
        me = self.cl.membership(a["id"])
        c = self.cl._need_role(me, "officer")
        return a, me, c

    def text_problem(self, text: str) -> str | None:
        sk = self.cl.skeleton(text)
        if self.cl.abusive(text):
            return "The text \"%s\" is not allowed in a logo." % text[:24]
        if sk and (any(self.cl.skeleton(w) in sk for w in ("terminus", "truecombat")) or self.cl._reserved(sk)
                   or any(self.cl.skeleton(w) == sk for w in ("staff", "admin", "moderator", "official"))):
            return "Logos cannot name TrueCombat, its team or staff."
        return None

    def submit_doc(self, account_id: str, doc, raw_size: int) -> dict:
        self.need_on()
        if self.acc.limited("logo-doc:" + account_id, 20, 3600):
            raise self.Error(429, "Too many requests. Try again later.")
        try:
            checked = D.check(doc, self.libs, self.text_problem, raw_size)
        except D.LogoError as e:
            raise self.Error(400, str(e)) from e
        job = {"id": secrets.token_hex(16), "kind": "editor", "doc": checked}
        return self._enqueue(account_id, job, None, D.texts_of(checked))

    def submit_upload(self, account_id: str, data: bytes, ip: str) -> dict:
        self.need_on()
        if len(data) > UPLOAD_MAX:
            raise self.Error(413, "The image is larger than 2 MB.")
        if len(data) < 64 or not image_kind(data[:16]):
            raise self.Error(415, "Upload a PNG, JPEG or WebP image.")
        job = {"id": secrets.token_hex(16), "kind": "upload"}
        return self._enqueue(account_id, job, data, [], ip)

    def _enqueue(self, account_id: str, job: dict, data: bytes | None, texts: list, ip: str = "") -> dict:
        with self.store.lock:                      # the checks and the new row are one step
            a, me, c = self._officer_clan(account_id)
            why = self._submit_problem(c, me)
            if why:
                raise self.Error(409, why)
            if data is not None and self.acc.limited("logo-ip:" + ip, PER_IP_DAY, 86400):
                raise self.Error(429, "Too many uploads from this connection today.")
            inbox = self.path("inbox")
            try:
                if data is not None:
                    self._write(os.path.join(inbox, job["id"] + ".bin"), data)
                self._write(os.path.join(inbox, job["id"] + ".job"), json.dumps(job, separators=(",", ":")).encode())
            except OSError as e:
                for ext in (".bin", ".job"):
                    try:
                        os.unlink(os.path.join(inbox, job["id"] + ext))
                    except OSError:
                        pass
                raise self.Error(503, "Logos cannot be sent right now. Try again in a few minutes.") from e
            with self.store.tx() as db:
                db.db.execute("INSERT INTO cl_logos(id, clan, kind, doc, texts, state, by_whom, created) VALUES(?,?,?,?,?,?,?,?)",
                              (job["id"], c["id"], job["kind"], json.dumps(job["doc"], separators=(",", ":")) if "doc" in job else None,
                               json.dumps(texts), "processing", a["id"], self.now()))
                self.cl._audit(db, c["id"], a["id"], "logo_submit", {"logo": job["id"], "kind": job["kind"]})
        return self.state(account_id)

    @staticmethod
    def _write(path: str, data: bytes) -> None:
        """Written under a temporary name and renamed, so the worker never sees half a file; owner and group only."""
        tmp = path + ".part"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o640)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            os.replace(tmp, path)
        except OSError:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    def withdraw(self, account_id: str) -> dict:
        self.need_on()
        with self.store.lock:
            a, me, c = self._officer_clan(account_id)
            row = self.store.one("SELECT * FROM cl_logos WHERE clan=? AND state IN ('processing','pending')", (c["id"],))
            if not row:
                raise self.Error(404, "No logo is waiting for review.")
            if me["role"] != "leader" and row["by_whom"] != a["id"]:
                raise self.Error(403, "Only the leader or the officer who sent it can withdraw this logo.")
            with self.store.tx() as db:
                db.db.execute("UPDATE cl_logos SET state='withdrawn', decided=?, decided_by=? WHERE id=?", (self.now(), a["id"], row["id"]))
                self.cl._audit(db, c["id"], a["id"], "logo_withdraw", {"logo": row["id"]})
        return self.state(account_id)

    # ------------------------------------------------------------ the worker's answers
    def collect(self) -> int:
        """Moves finished work from the outbox into the store and marks it pending (or failed). Safe to call often."""
        if not self.enabled() or not self.collect_lock.acquire(blocking=False):
            return 0
        done = 0
        try:
            outbox = self.path("outbox")
            for name in sorted(os.listdir(outbox)):
                if not re.fullmatch(r"[0-9a-f]{32}", name):
                    continue                                  # the worker's half-written folders end in .tmp
                src = os.path.join(outbox, name)
                row = self.store.one("SELECT * FROM cl_logos WHERE id=?", (name,))
                result = self._result(src)
                if not row or row["state"] != "processing":
                    shutil.rmtree(src, ignore_errors=True)    # withdrawn while the worker ran, or unknown
                    continue
                if result.get("ok"):
                    dst = self.path("store", name)
                    shutil.rmtree(dst, ignore_errors=True)
                    self._take(src, dst)
                    self._pending(row, result)
                else:
                    shutil.rmtree(src, ignore_errors=True)
                    self.store.x("UPDATE cl_logos SET state='failed', decided=?, note=? WHERE id=?",
                                 (self.now(), str(result.get("why") or "The image could not be read.")[:200], name))
                done += 1
            # the worker never answered (stopped, or the job crashed it): fail, so the clan can try again
            self.store.x("UPDATE cl_logos SET state='failed', decided=?, note=? WHERE state='processing' AND created<?",
                         (self.now(), "The image took too long to process. Try a smaller or simpler image.",
                          self.now() - PROCESS_TIMEOUT))
        except OSError as e:                                  # logged: a clan only sees its logo time out
            log.warning("logo collect failed: %s", e)
            self.collect_errors = getattr(self, "collect_errors", 0) + 1     # 1.8.0: the watchdog counts these
        finally:
            self.collect_lock.release()
        return done

    @staticmethod
    def _take(src: str, dst: str) -> None:
        """Moves a worker answer into the store. Under systemd the outbox and the store are separate mounts
        (ReadWritePaths), so a rename fails with EXDEV; then the files are copied one by one. shutil.move would copy
        the folder's setgid mode as well, which the unit's RestrictSUIDSGID refuses."""
        try:
            os.rename(src, dst)
            return
        except OSError as e:
            if e.errno != errno.EXDEV:
                raise
        part = dst + ".part"
        shutil.rmtree(part, ignore_errors=True)
        os.makedirs(part)
        for name in os.listdir(src):
            shutil.copyfile(os.path.join(src, name), os.path.join(part, name))     # bytes only, no modes
        os.replace(part, dst)
        shutil.rmtree(src, ignore_errors=True)

    @staticmethod
    def _result(folder: str) -> dict:
        try:
            with open(os.path.join(folder, "result.json"), encoding="utf-8") as f:
                r = json.load(f)
        except (OSError, ValueError):
            return {"ok": False}
        if not isinstance(r, dict):
            return {"ok": False}
        if r.get("ok"):
            sha, dh = str(r.get("sha", "")), str(r.get("dhash", ""))
            if not re.fullmatch(r"[0-9a-f]{64}", sha) or not re.fullmatch(r"[0-9a-f]{16}", dh):
                return {"ok": False}
            for s in SIZES:
                if not os.path.isfile(os.path.join(folder, "%d.png" % s)):
                    return {"ok": False}
            return {"ok": True, "sha": sha, "dhash": dh}
        return {"ok": False, "why": str(r.get("why", ""))[:200]}

    def _pending(self, row: dict, result: dict) -> None:
        similar = None
        for r in self.store.all("SELECT id, dhash FROM cl_logos WHERE state IN ('rejected','revoked') AND dhash IS NOT NULL"):
            if hamming(r["dhash"], result["dhash"]) <= SIMILAR_BITS:
                similar = r["id"]
                break
        self.store.x("UPDATE cl_logos SET state='pending', sha=?, dhash=?, files=1, flag=?, similar_to=? WHERE id=?",
                     (result["sha"], result["dhash"], "similar" if similar else "", similar, row["id"]))

    # ------------------------------------------------------------ pictures for the clan and for staff
    def png(self, logo_id: str, size) -> bytes:
        if not re.fullmatch(r"[0-9a-f]{32}", str(logo_id or "")):
            raise self.Error(404, "Not found.")
        size = int(size) if str(size).isdigit() and int(size) in SIZES else 128
        try:
            with open(self.path("store", logo_id, "%d.png" % size), "rb") as f:
                return f.read()
        except OSError as e:
            raise self.Error(404, "Not found.") from e

    def own_png(self, account_id: str, logo_id: str, size) -> bytes:
        """A clan member's look at one of the clan's own submissions (pending or decided, while kept)."""
        self.need_on()
        me = self.cl.membership(account_id)
        row = self.store.one("SELECT clan FROM cl_logos WHERE id=?", (str(logo_id or ""),))
        if not me or not row or row["clan"] != me["clan"]:
            raise self.Error(404, "Not found.")
        return self.png(logo_id, size)

    # ------------------------------------------------------------ staff
    def queue(self) -> dict:
        self.collect()
        rows = self.store.all("SELECT l.*, c.tag, c.name, c.created clan_created, c.hidden, c.state clan_state, "
                              "(SELECT COUNT(*) FROM cl_members m WHERE m.clan=l.clan) members, a.name by_name "
                              "FROM cl_logos l JOIN cl_clans c ON c.id=l.clan LEFT JOIN accounts a ON a.id=l.by_whom "
                              "WHERE l.state='pending' ORDER BY l.created")
        # approved logos that reports took down: staff look again
        rows += self.store.all("SELECT l.*, c.tag, c.name, c.created clan_created, c.hidden, c.state clan_state, "
                               "(SELECT COUNT(*) FROM cl_members m WHERE m.clan=l.clan) members, a.name by_name "
                               "FROM cl_clans c JOIN cl_logos l ON l.id=c.logo LEFT JOIN accounts a ON a.id=l.by_whom "
                               "WHERE c.disbanded IS NULL AND (',' || c.hidden || ',') LIKE '%,logo:report,%' ORDER BY l.created")
        out = []
        for r in rows:
            leader = self.store.one("SELECT a.name FROM cl_members m JOIN accounts a ON a.id=m.account WHERE m.clan=? AND m.role='leader'",
                                    (r["clan"],))
            reports = self.store.all("SELECT reason, created FROM cl_reports WHERE clan=? AND field='logo' AND state='open'", (r["clan"],))
            past = self.store.all("SELECT id, kind, state, reason, note, created, decided FROM cl_logos WHERE clan=? AND id<>? "
                                  "ORDER BY created DESC LIMIT 10", (r["clan"], r["id"]))
            out.append({"id": r["id"], "kind": r["kind"], "texts": json.loads(r["texts"] or "[]"), "created": r["created"],
                        "recheck": r["state"] == "approved", "flag": r["flag"], "similarTo": r["similar_to"],
                        "clan": {"id": r["clan"], "tag": r["tag"], "name": r["name"], "created": r["clan_created"],
                                 "members": r["members"], "leader": leader["name"] if leader else None, "frozen": r["clan_state"] == "frozen"},
                        "by": r["by_name"], "reports": reports, "history": past})
        return {"logos": out, "reasons": REJECT_REASONS}

    def stale(self, hours: int = 12) -> dict:
        self.collect()
        r = self.store.one("SELECT COUNT(*) n, MIN(created) oldest FROM cl_logos WHERE state='pending'")
        old = self.store.one("SELECT COUNT(*) n FROM cl_logos WHERE state='pending' AND created<?", (self.now() - hours * 3600,))
        return {"pending": r["n"], "oldest": r["oldest"], "older": old["n"]}

    def official(self, clan_id: int) -> bool:
        """An official clan: one that staff started without the player requirements (its create audit says so)."""
        return bool(self.store.one("SELECT 1 AS x FROM cl_audit WHERE clan=? AND action='create' AND detail LIKE '%\"staff\": true%'",
                                   (clan_id,)))

    def _staff_guard(self, clan_id: int, d: dict) -> None:
        """Staff never decide on their own clan's logo, except on an official clan that staff started (the team's
        own clan, e.g. Team Terminus). The portal names them by Discord id, tests by account id."""
        staff_account = str(d.get("account") or "")
        if not staff_account and str(d.get("discord") or "").isdigit():
            a = self.acc.by_discord(str(d["discord"]))
            staff_account = a["id"] if a else ""
        if staff_account:
            me = self.cl.membership(staff_account)
            if me and me["clan"] == clan_id and not (self.official(clan_id) and self.cl.is_staff(self.acc.account(staff_account))):
                raise self.Error(403, "You cannot review your own clan's logo.")

    def decide(self, d: dict) -> dict:
        d = d if isinstance(d, dict) else {}
        decision = d.get("decision")
        by = "staff:" + str(d.get("by", "?"))[:40]
        reason = d.get("reason")
        note = re.sub(r"[\x00-\x1f\x7f]", " ", str(d.get("note") or ""))[:300].strip()
        if decision not in ("approve", "reject", "lock"):
            raise self.Error(400, "Bad decision.")
        if decision != "approve" and reason not in REJECT_REASONS:
            raise self.Error(400, "Give a reason.")
        with self.store.lock:
            row = self.store.one("SELECT * FROM cl_logos WHERE id=?", (str(d.get("id", "")),))
            if not row:
                raise self.Error(404, "No such logo.")
            c = self.store.one("SELECT * FROM cl_clans WHERE id=?", (row["clan"],))
            if not c or c["disbanded"]:
                raise self.Error(409, "That clan no longer exists.")
            self._staff_guard(c["id"], d)
            # an approved logo comes back only when reports took it down
            recheck = row["state"] == "approved" and c["logo"] == row["id"] and "logo:report" in c["hidden"].split(",")
            if row["state"] != "pending" and not recheck:
                raise self.Error(409, "That logo was already decided.")
            t = self.now()
            with self.store.tx() as db:
                if decision == "approve":
                    if recheck:
                        self._unhide(db, c)
                    else:
                        self._publish(row)
                        if c["logo"]:
                            db.db.execute("UPDATE cl_logos SET state='replaced', decided=? WHERE id=?", (t, c["logo"]))
                        self._unhide(db, c)                      # reports were about the old logo
                        db.db.execute("UPDATE cl_logos SET state='approved', decided=?, decided_by=?, reason=NULL, note=? WHERE id=?",
                                      (t, by, note, row["id"]))
                        db.db.execute("UPDATE cl_clans SET logo=? WHERE id=?", (row["id"], c["id"]))
                else:
                    new_state = "revoked" if recheck else "rejected"
                    db.db.execute("UPDATE cl_logos SET state=?, decided=?, decided_by=?, reason=?, note=? WHERE id=?",
                                  (new_state, t, by, reason, note, row["id"]))
                    if recheck:
                        db.db.execute("UPDATE cl_clans SET logo=NULL WHERE id=?", (c["id"],))
                        self._unhide(db, c)
                    self._maybe_lock(db, c["id"], decision == "lock", t)
                self.cl._audit(db, c["id"], by, "logo_" + decision + ("_recheck" if recheck else ""),
                               {"logo": row["id"], "reason": reason if decision != "approve" else None})
                ev = self.cl.events
                ev.note(db, "logo", c["id"], ev.heads(db, c["id"]),
                        data={"decision": "approved" if decision == "approve" else ("removed" if recheck else "rejected"),
                              "reason": None if decision == "approve" else REJECT_REASONS.get(reason, REJECT_REASONS["other"]),
                              "reasonId": None if decision == "approve" else reason, "paused": decision == "lock"})
        self.acc.dirty.set()
        return {"ok": True}

    def revoke(self, d: dict) -> dict:
        d = d if isinstance(d, dict) else {}
        reason = d.get("reason")
        if reason not in REJECT_REASONS:
            raise self.Error(400, "Give a reason.")
        by = "staff:" + str(d.get("by", "?"))[:40]
        note = re.sub(r"[\x00-\x1f\x7f]", " ", str(d.get("note") or ""))[:300].strip()
        with self.store.lock:
            c = self.store.one("SELECT * FROM cl_clans WHERE id=? AND disbanded IS NULL", (d.get("clan"),))
            if not c or not c["logo"]:
                raise self.Error(404, "That clan has no logo.")
            self._staff_guard(c["id"], d)
            t = self.now()
            with self.store.tx() as db:
                db.db.execute("UPDATE cl_logos SET state='revoked', decided=?, decided_by=?, reason=?, note=? WHERE id=?",
                              (t, by, reason, note, c["logo"]))
                db.db.execute("UPDATE cl_clans SET logo=NULL WHERE id=?", (c["id"],))
                self._unhide(db, c)
                self._maybe_lock(db, c["id"], bool(d.get("lock")), t)
                self.cl._audit(db, c["id"], by, "logo_revoke", {"logo": c["logo"], "reason": reason})
                ev = self.cl.events
                ev.note(db, "logo", c["id"], ev.heads(db, c["id"]),
                        data={"decision": "removed", "reason": REJECT_REASONS.get(reason, REJECT_REASONS["other"]),
                              "reasonId": reason, "paused": bool(d.get("lock"))})
        self.acc.dirty.set()
        return {"ok": True}

    def _unhide(self, db, c: dict) -> None:
        hidden = {h for h in c["hidden"].split(",") if h} - {"logo", "logo:report"}
        db.db.execute("UPDATE cl_clans SET hidden=? WHERE id=?", (",".join(sorted(hidden)), c["id"]))
        db.db.execute("UPDATE cl_reports SET state='closed' WHERE clan=? AND field='logo' AND state='open'", (c["id"],))

    def _maybe_lock(self, db, clan_id: int, abuse: bool, t: int) -> None:
        if abuse:
            until, why = t + ABUSE_LOCK_DAYS * 86400, "staff"
        else:
            n = db.db.execute("SELECT COUNT(*) FROM cl_logos WHERE clan=? AND state IN ('rejected','revoked') AND decided>?",
                              (clan_id, t - AUTO_LOCK_WINDOW)).fetchone()[0]
            if n < AUTO_LOCK_REJECTS:
                return
            until, why = t + AUTO_LOCK_DAYS * 86400, "rejections"
        old = db.db.execute("SELECT until FROM cl_logo_locks WHERE clan=?", (clan_id,)).fetchone()
        if not old or old["until"] < until:
            db.db.execute("INSERT OR REPLACE INTO cl_logo_locks VALUES(?,?,?)", (clan_id, until, why))

    def unlock(self, d: dict) -> dict:
        d = d if isinstance(d, dict) else {}
        with self.store.tx() as db:
            if db.db.execute("DELETE FROM cl_logo_locks WHERE clan=?", (d.get("clan"),)).rowcount:
                self.cl._audit(db, d.get("clan"), "staff:" + str(d.get("by", "?"))[:40], "logo_unlock", {})
        return {"ok": True}

    def _publish(self, row: dict) -> None:
        """Copies the approved PNGs to the media folder under their hash (written first, then renamed)."""
        if sha256_file(self.path("store", row["id"], "512.png")) != row["sha"]:
            raise self.Error(409, "The logo's files changed since it was processed. Ask the clan to send it again.")
        media = self.path("media")
        for s in SIZES:
            dst = os.path.join(media, "%s-%d.png" % (row["sha"], s))
            if os.path.exists(dst):
                continue
            tmp = dst + ".part"
            shutil.copyfile(self.path("store", row["id"], "%d.png" % s), tmp)
            os.chmod(tmp, 0o644)
            os.replace(tmp, dst)

    def clan_history(self, clan_id) -> dict:
        return {"logos": self.store.all("SELECT id, kind, state, texts, reason, note, by_whom, created, decided, decided_by, flag "
                                        "FROM cl_logos WHERE clan=? ORDER BY created DESC LIMIT 50", (clan_id,)),
                "lock": self.lock_of(int(clan_id)) if str(clan_id).isdigit() else None}

    # ------------------------------------------------------------ housekeeping, privacy
    def tidy(self) -> dict:
        if not self.enabled():
            return {}
        self.collect()
        t = self.now()
        old = t - KEEP_DAYS * 86400
        out = {"files": 0, "media": 0}
        for r in self.store.all("SELECT id FROM cl_logos WHERE files=1 AND state IN ('rejected','withdrawn','failed','replaced','revoked') "
                                "AND decided<?", (old,)):
            shutil.rmtree(self.path("store", r["id"]), ignore_errors=True)
            self.store.x("UPDATE cl_logos SET files=0 WHERE id=?", (r["id"],))
            out["files"] += 1
        # disbanded clans keep no logo
        for r in self.store.all("SELECT id, logo FROM cl_clans WHERE disbanded IS NOT NULL AND logo IS NOT NULL"):
            self.store.x("UPDATE cl_logos SET state='replaced', decided=? WHERE id=?", (t, r["logo"]))
            self.store.x("UPDATE cl_clans SET logo=NULL WHERE id=?", (r["id"],))
        live = {r["sha"] for r in self.store.all("SELECT l.sha FROM cl_logos l JOIN cl_clans c ON c.logo=l.id")}
        recent = {r["sha"] for r in self.store.all("SELECT sha FROM cl_logos WHERE sha IS NOT NULL AND decided>=?", (old,))}
        media = self.path("media")
        for name in os.listdir(media):
            m = re.fullmatch(r"([0-9a-f]{64})-\d+\.png", name)
            if m and m.group(1) not in live and m.group(1) not in recent:
                try:
                    os.unlink(os.path.join(media, name))
                    out["media"] += 1
                except OSError:
                    pass
        # queued jobs whose rows are gone (a crash between writing and saving)
        for name in os.listdir(self.path("inbox")):
            m = re.fullmatch(r"([0-9a-f]{32})\.(job|bin)", name)
            if m and not self.store.one("SELECT 1 FROM cl_logos WHERE id=?", (m.group(1),)):
                try:
                    if os.path.getmtime(os.path.join(self.path("inbox"), name)) < time.time() - 3600:
                        os.unlink(os.path.join(self.path("inbox"), name))
                except OSError:
                    pass
        self.store.x("DELETE FROM cl_logo_locks WHERE until<?", (t,))
        return out

    def forget(self, account: str) -> None:
        self.store.x("UPDATE cl_logos SET by_whom='deleted' WHERE by_whom=?", (account,))
        self.store.x("UPDATE cl_logos SET decided_by='deleted' WHERE decided_by=?", (account,))

    def export(self, account: str) -> list:
        return self.store.all("SELECT c.tag, l.kind, l.state, l.created FROM cl_logos l JOIN cl_clans c ON c.id=l.clan "
                              "WHERE l.by_whom=? ORDER BY l.created", (account,))


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()
