#!/usr/bin/env python3
"""Hard Cover dev diary: read counts and salutes, without visitor tracking.

The diary page tells this service once that an entry was actually read (the
page waits until the entry has been on screen for a few seconds), and readers
can salute an entry.

  POST /api/diary/view     {"entry": "002"}   count a read
  POST /api/diary/salute   {"entry": "002"}   salute an entry
  GET  /api/diary/counts.json   public figures (schema hc-diary/1): salutes per
                           entry, and reads once an entry has --min-views of them
  GET  /api/diary/health

Privacy: nothing that identifies a reader is ever stored. No cookies, no IP
addresses, no user agents. To count a reader once per day, the service keeps a
keyed hash of (network address, entry) made with a random secret. The secret
and the hashes live in memory only, never on disk, and are thrown away at
midnight UTC and whenever the service restarts. What is written to disk is
per-entry, per-day totals. The rate limit remembers an address for a minute or
two, also in memory only.

Abuse protection: one read and one salute per reader per entry per day, a
per-address rate limit kept in memory, a body size cap, JSON requests from the
site's own pages only, entry numbers checked against the entries actually on
the site (--site-root), and obvious crawlers are ignored.

Python 3.8+ standard library only. Runs behind the web server on the site's own
domain, so the page needs no cross-site requests:

  handle /api/diary/* { reverse_proxy 127.0.0.1:8099 }

  python hc_diary.py --db /var/lib/hc-diary/diary.db --site-root /var/www/site
"""
import argparse
import datetime as dt
import hashlib
import hmac
import ipaddress
import json
import pathlib
import re
import secrets
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

SCHEMA = "hc-diary/1"
MAX_BODY = 256
ENTRY = re.compile(r"^[0-9]{3}$")
ARTICLE = re.compile(r'<article\b[^>]*\bclass="entry\b[^>]*\bid="([0-9]{3})"')
BOTS = re.compile(r"bot|crawl|spider|slurp|preview|fetch|headless|lighthouse|python|curl|wget", re.I)
RATE_WINDOW = 60       # seconds
RATE_MAX = 20          # requests per address per window
MAX_TAGS = 500000      # reader hashes kept for one day; past this nothing new is counted until midnight
PAGE_CACHE = 30        # seconds between looks at the diary page for new entries


def today():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


def network(ip):
    """The address a reader is counted under: IPv4 as is, IPv6 by its /64 (one line, many addresses)."""
    try:
        a = ipaddress.ip_address(ip.strip())
    except ValueError:
        return "invalid"
    if a.version == 6:
        if a.ipv4_mapped:
            return str(a.ipv4_mapped)
        return str(ipaddress.ip_network((int(a) >> 64 << 64, 64)).network_address)
    return str(a)


class Store:
    def __init__(self, path):
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path or ":memory:", check_same_thread=False)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS daily (day TEXT NOT NULL, entry TEXT NOT NULL,
                views INTEGER NOT NULL DEFAULT 0, salutes INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (day, entry));
        """)
        self.db.commit()
        self.day, self.key, self.tags = None, None, set()
        self.roll()

    def roll(self):
        """Start a new day: a fresh secret, and every hash made with the old one is gone."""
        d = today()
        if d != self.day:
            self.day, self.key, self.tags = d, secrets.token_bytes(32), set()

    def _first(self, net, entry, kind):
        """True the first time today that this reader does this to this entry."""
        tag = hmac.new(self.key, ("%s|%s|%s" % (kind, net, entry)).encode(), hashlib.sha256).digest()[:16]
        if tag in self.tags or len(self.tags) >= MAX_TAGS:
            return False
        self.tags.add(tag)
        return True

    def _add(self, entry, column):
        self.db.execute("INSERT OR IGNORE INTO daily (day, entry) VALUES (?,?)", (self.day, entry))
        self.db.execute("UPDATE daily SET %s=%s+1 WHERE day=? AND entry=?" % (column, column), (self.day, entry))
        self.db.commit()

    def view(self, net, entry):
        with self.lock:
            self.roll()
            new = self._first(net, entry, "v")
            if new:
                self._add(entry, "views")
            return new

    def salute(self, net, entry):
        with self.lock:
            self.roll()
            new = self._first(net, entry, "s")
            if new:
                self._add(entry, "salutes")
            n = self.db.execute("SELECT COALESCE(SUM(salutes),0) FROM daily WHERE entry=?", (entry,)).fetchone()[0]
            return new, n

    def totals(self):
        with self.lock:
            rows = self.db.execute("SELECT entry, SUM(views), SUM(salutes) FROM daily GROUP BY entry").fetchall()
        return {e: (v or 0, s or 0) for e, v, s in rows}

    def public(self, min_views, entries=None):
        out = {}
        for entry, (views, salutes) in sorted(self.totals().items()):
            if entries is not None and entry not in entries:
                continue
            p = {"salutes": salutes}
            if views >= min_views:
                p["views"] = views
            out[entry] = p
        return {"schema": SCHEMA, "entries": out}


class Limiter:
    """Per-address request budget, in memory only."""

    def __init__(self, window=RATE_WINDOW, limit=RATE_MAX):
        self.window, self.limit, self.hits, self.lock = window, limit, {}, threading.Lock()
        self.swept = None

    def ok(self, net, now=None):
        now = now if now is not None else time.monotonic()
        with self.lock:
            if self.swept is None:
                self.swept = now
            if now - self.swept >= self.window or len(self.hits) > 50000:
                # forget every address whose window is over
                self.hits = {k: v for k, v in self.hits.items() if v[0] > now - self.window}
                self.swept = now
            start, n = self.hits.get(net, (now, 0))
            if now - start >= self.window:
                start, n = now, 0
            self.hits[net] = (start, n + 1)
            return n < self.limit


class Entries:
    """The entry numbers on the diary page, re-read when the page changes."""

    def __init__(self, site_root, page="updates.html"):
        self.path = pathlib.Path(site_root) / page if site_root else None
        self.lock, self.checked, self.mtime, self.ids = threading.Lock(), 0.0, None, frozenset()

    def all(self, now=None):
        if self.path is None:
            return None
        now = now if now is not None else time.monotonic()
        with self.lock:
            if self.mtime is None or now - self.checked >= PAGE_CACHE:
                self.checked = now
                try:
                    mtime = self.path.stat().st_mtime_ns
                    if mtime != self.mtime:
                        text = self.path.read_text(encoding="utf-8", errors="replace")
                        self.ids, self.mtime = frozenset(ARTICLE.findall(text)), mtime
                except OSError:
                    pass  # mid-deploy: keep the last list
            return self.ids

    def has(self, entry):
        ids = self.all()
        return True if ids is None else entry in ids


def make_handler(store, entries, origins, min_views, limiter):
    class Handler(BaseHTTPRequestHandler):
        server_version = "hc-diary"
        sys_version = ""
        timeout = 30                       # a client that stops sending frees its thread

        def log_message(self, fmt, *a):
            pass

        def client_net(self):
            # the web server sets X-Forwarded-For to the real client; the last entry is the one it added
            fwd = self.headers.get("X-Forwarded-For", "")
            return network(fwd.split(",")[-1] if fwd else self.client_address[0])

        def send_json(self, obj, code=200, cache="no-store"):
            body = json.dumps(obj, separators=(",", ":")).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", cache)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def do_GET(self):
            p = urlparse(self.path).path
            if p == "/api/diary/counts.json":
                return self.send_json(store.public(min_views, entries.all()), cache="public, max-age=30")
            if p == "/api/diary/health":
                ids = entries.all()
                return self.send_json({"ok": True, "entries": -1 if ids is None else len(ids)})
            self.send_json({"error": "not found"}, 404)

        do_HEAD = do_GET

        def do_POST(self):
            p = urlparse(self.path).path
            if p not in ("/api/diary/view", "/api/diary/salute"):
                return self.send_json({"error": "not found"}, 404)
            net = self.client_net()
            if not limiter.ok(net):
                return self.send_json({"error": "slow down"}, 429)
            # only the site's own pages: a JSON body cannot be sent cross-site without a preflight,
            # which this service never grants, and a browser always names the page's origin on a POST
            if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
                return self.send_json({"error": "json only"}, 415)
            if origins and self.headers.get("Origin", "") not in origins:
                return self.send_json({"error": "forbidden"}, 403)
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = 0
            if n <= 0 or n > MAX_BODY:
                return self.send_json({"error": "bad size"}, 413)
            try:
                data = json.loads(self.rfile.read(n).decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                return self.send_json({"error": "bad json"}, 400)
            entry = data.get("entry") if isinstance(data, dict) else None
            if not isinstance(entry, str) or not ENTRY.match(entry) or not entries.has(entry):
                return self.send_json({"error": "unknown entry"}, 404)
            if BOTS.search(self.headers.get("User-Agent", "") or "bot"):
                return self.send_json({"ok": True, "counted": False})
            if p == "/api/diary/view":
                return self.send_json({"ok": True, "counted": store.view(net, entry)})
            counted, total = store.salute(net, entry)
            self.send_json({"ok": True, "counted": counted, "salutes": total})

    return Handler


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default="", help="SQLite file (empty = in memory)")
    ap.add_argument("--listen", default="127.0.0.1:8099")
    ap.add_argument("--site-root", default="", help="folder with updates.html; only the entries on that page are accepted")
    ap.add_argument("--min-views", type=int, default=50, help="reads an entry needs before its read count is public")
    ap.add_argument("--origins", default="https://hardcovergame.com", help="comma-separated origins whose pages may post")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("stats", help="print every total, including read counts below --min-views")
    args = ap.parse_args(argv)

    store = Store(args.db)
    if args.cmd == "stats":
        print(json.dumps({e: {"views": v, "salutes": s} for e, (v, s) in sorted(store.totals().items())}, indent=2))
        return
    host, _, port = args.listen.rpartition(":")
    origins = [o.strip() for o in args.origins.split(",") if o.strip()]
    print("hc-diary on http://%s:%s (reads public from %d)" % (host, port, args.min_views), flush=True)
    handler = make_handler(store, Entries(args.site_root), origins, args.min_views, Limiter())
    ThreadingHTTPServer.request_queue_size = 128   # the default 5 overflows under a burst
    httpd = ThreadingHTTPServer((host, int(port)), handler)
    httpd.daemon_threads = True
    httpd.serve_forever()


if __name__ == "__main__":
    main()
