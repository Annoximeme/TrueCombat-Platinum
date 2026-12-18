#!/usr/bin/env python3
"""Tests for hc_diary.py: python test_hc_diary.py"""
import http.client
import json
import os
import pathlib
import sqlite3
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer

import hc_diary as hd

PAGE = '<article class="entry rv" id="002"></article>\n<article class="entry rv" id="001"></article>\n<article class="other" id="009"></article>'
ORIGIN = "https://hardcovergame.com"
UA = "Mozilla/5.0 (X11; Linux x86_64) Firefox/140.0"


class Service:
    def __init__(self, tmp, min_views=3, limit=1000, db=""):
        self.root = pathlib.Path(tmp)
        (self.root / "updates.html").write_text(PAGE, encoding="utf-8")
        self.store = hd.Store(db)
        self.entries = hd.Entries(str(self.root))
        handler = hd.make_handler(self.store, self.entries, [ORIGIN], min_views, hd.Limiter(limit=limit))
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.store.db.close()

    def call(self, method, path, body=None, ip="198.51.100.7", headers=None, raw=None):
        h = {"X-Forwarded-For": ip, "User-Agent": UA}
        if method == "POST":
            h.update({"Content-Type": "application/json", "Origin": ORIGIN})
        h.update(headers or {})
        h = {k: v for k, v in h.items() if v is not None}
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        c.request(method, path, body=data, headers=h)
        r = c.getresponse()
        text = r.read().decode("utf-8")
        c.close()
        return r.status, (json.loads(text) if text else None), dict(r.getheaders())


class DiaryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.s = Service(self.tmp.name)

    def tearDown(self):
        self.s.close()
        self.tmp.cleanup()

    def counts(self):
        return self.s.call("GET", "/api/diary/counts.json")[1]["entries"]

    def test_view_counts_once_per_reader_per_day(self):
        self.assertEqual(self.s.call("POST", "/api/diary/view", {"entry": "002"})[1], {"ok": True, "counted": True})
        self.assertEqual(self.s.call("POST", "/api/diary/view", {"entry": "002"})[1], {"ok": True, "counted": False})
        self.assertEqual(self.s.call("POST", "/api/diary/view", {"entry": "001"})[1]["counted"], True)
        self.assertEqual(self.s.store.totals(), {"001": (1, 0), "002": (1, 0)})

    def test_views_hidden_until_minimum(self):
        for i in range(2):
            self.s.call("POST", "/api/diary/view", {"entry": "002"}, ip="203.0.113.%d" % i)
        self.assertEqual(self.counts(), {"002": {"salutes": 0}})
        self.s.call("POST", "/api/diary/view", {"entry": "002"}, ip="203.0.113.9")
        self.assertEqual(self.counts(), {"002": {"salutes": 0, "views": 3}})

    def test_salute_once_and_returns_total(self):
        self.assertEqual(self.s.call("POST", "/api/diary/salute", {"entry": "001"})[1], {"ok": True, "counted": True, "salutes": 1})
        self.assertEqual(self.s.call("POST", "/api/diary/salute", {"entry": "001"})[1], {"ok": True, "counted": False, "salutes": 1})
        self.assertEqual(self.s.call("POST", "/api/diary/salute", {"entry": "001"}, ip="203.0.113.1")[1]["salutes"], 2)
        self.assertEqual(self.counts(), {"001": {"salutes": 2}})

    def test_view_and_salute_are_separate(self):
        self.s.call("POST", "/api/diary/view", {"entry": "001"})
        self.assertTrue(self.s.call("POST", "/api/diary/salute", {"entry": "001"})[1]["counted"])
        self.assertEqual(self.s.store.totals(), {"001": (1, 1)})

    def test_ipv6_counts_per_64(self):
        self.s.call("POST", "/api/diary/salute", {"entry": "001"}, ip="2001:db8:1:2::1")
        self.assertFalse(self.s.call("POST", "/api/diary/salute", {"entry": "001"}, ip="2001:db8:1:2:ffff::9")[1]["counted"])
        self.assertTrue(self.s.call("POST", "/api/diary/salute", {"entry": "001"}, ip="2001:db8:1:3::1")[1]["counted"])

    def test_forwarded_for_uses_last_hop(self):
        self.s.call("POST", "/api/diary/salute", {"entry": "001"}, ip="1.1.1.1, 198.51.100.7")
        self.assertFalse(self.s.call("POST", "/api/diary/salute", {"entry": "001"}, ip="9.9.9.9, 198.51.100.7")[1]["counted"])

    def test_unknown_and_malformed_entries(self):
        for entry in ("003", "009", "2", "0002", "abc", "", None, 2, ["002"], "002\n"):
            self.assertEqual(self.s.call("POST", "/api/diary/view", {"entry": entry})[0], 404, entry)
        self.assertEqual(self.s.call("POST", "/api/diary/view", ["002"])[0], 404)
        self.assertEqual(self.s.call("POST", "/api/diary/view", raw=b"{nope")[0], 400)
        self.assertEqual(self.s.call("POST", "/api/diary/view", raw=b"\xff\xfe")[0], 400)
        self.assertEqual(self.s.store.totals(), {})

    def test_new_entry_is_picked_up(self):
        self.assertEqual(self.s.call("POST", "/api/diary/view", {"entry": "003"})[0], 404)
        p = self.s.root / "updates.html"
        p.write_text(PAGE + '<article class="entry" id="003">', encoding="utf-8")
        os.utime(p, ns=(1, 1))
        self.s.entries.checked = -1e9
        self.assertEqual(self.s.call("POST", "/api/diary/view", {"entry": "003"})[0], 200)

    def test_missing_page_keeps_last_list(self):
        self.s.call("POST", "/api/diary/view", {"entry": "002"})
        (self.s.root / "updates.html").unlink()
        self.s.entries.checked = -1e9
        self.assertEqual(self.s.call("POST", "/api/diary/salute", {"entry": "002"})[0], 200)

    def test_only_own_pages_may_post(self):
        self.assertEqual(self.s.call("POST", "/api/diary/salute", {"entry": "001"}, headers={"Origin": "https://evil.example"})[0], 403)
        self.assertEqual(self.s.call("POST", "/api/diary/salute", {"entry": "001"}, headers={"Origin": None})[0], 403)
        self.assertEqual(self.s.call("POST", "/api/diary/salute", {"entry": "001"}, headers={"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.s.call("POST", "/api/diary/salute", {"entry": "001"}, headers={"Content-Type": "application/json; charset=utf-8"})[0], 200)
        self.assertEqual(self.s.store.totals(), {"001": (0, 1)})

    def test_body_size(self):
        self.assertEqual(self.s.call("POST", "/api/diary/view", raw=b"")[0], 413)
        self.assertEqual(self.s.call("POST", "/api/diary/view", raw=b'{"entry":"002","x":"' + b"a" * 300 + b'"}')[0], 413)

    def test_crawlers_are_not_counted(self):
        for ua in ("Googlebot/2.1", "curl/8.5", "HeadlessChrome", None):
            r = self.s.call("POST", "/api/diary/view", {"entry": "002"}, headers={"User-Agent": ua})
            self.assertEqual(r[1], {"ok": True, "counted": False})
        self.assertEqual(self.s.store.totals(), {})

    def test_rate_limit(self):
        s = Service(self.tmp.name, limit=3)
        try:
            codes = [s.call("POST", "/api/diary/view", {"entry": "002"})[0] for _ in range(5)]
            self.assertEqual(codes, [200, 200, 200, 429, 429])
            self.assertEqual(s.call("POST", "/api/diary/view", {"entry": "002"}, ip="203.0.113.5")[0], 200)
        finally:
            s.close()

    def test_limiter_forgets_addresses(self):
        lim = hd.Limiter(window=60, limit=2)
        self.assertEqual([lim.ok("a", 0), lim.ok("a", 1), lim.ok("a", 2)], [True, True, False])
        self.assertTrue(lim.ok("b", 30))
        self.assertTrue(lim.ok("c", 61))          # a's window is over: swept
        self.assertEqual(sorted(lim.hits), ["b", "c"])
        self.assertTrue(lim.ok("a", 62))

    def test_get_routes_and_headers(self):
        status, body, headers = self.s.call("GET", "/api/diary/counts.json")
        self.assertEqual((status, body), (200, {"schema": "hc-diary/1", "entries": {}}))
        self.assertEqual(headers["Cache-Control"], "public, max-age=30")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(self.s.call("GET", "/api/diary/health")[1], {"ok": True, "entries": 2})
        self.assertEqual(self.s.call("GET", "/api/diary/nope")[0], 404)
        self.assertEqual(self.s.call("POST", "/api/diary/counts.json", {"entry": "002"})[0], 404)
        self.assertEqual(self.s.call("HEAD", "/api/diary/health")[0], 200)
        self.assertNotIn("Python", headers.get("Server", ""))

    def test_removed_entry_leaves_public_counts(self):
        self.s.call("POST", "/api/diary/salute", {"entry": "001"})
        (self.s.root / "updates.html").write_text('<article class="entry" id="002">', encoding="utf-8")
        os.utime(self.s.root / "updates.html", ns=(2, 2))
        self.s.entries.checked = -1e9
        self.assertEqual(self.counts(), {})

    def test_new_day_forgets_readers_and_keeps_totals(self):
        self.s.call("POST", "/api/diary/view", {"entry": "002"})
        old_key = self.s.store.key
        self.s.store.day = "2000-01-01"
        self.assertTrue(self.s.call("POST", "/api/diary/view", {"entry": "002"})[1]["counted"])
        self.assertNotEqual(self.s.store.key, old_key)
        self.assertEqual(len(self.s.store.tags), 1)
        self.assertEqual(self.s.store.totals(), {"002": (2, 0)})

    def test_tag_cap_stops_counting(self):
        old, hd.MAX_TAGS = hd.MAX_TAGS, 1
        try:
            self.assertTrue(self.s.call("POST", "/api/diary/view", {"entry": "002"})[1]["counted"])
            self.assertFalse(self.s.call("POST", "/api/diary/view", {"entry": "002"}, ip="203.0.113.5")[1]["counted"])
        finally:
            hd.MAX_TAGS = old

    def test_disk_holds_totals_only(self):
        db = os.path.join(self.tmp.name, "d.db")
        s = Service(self.tmp.name, db=db)
        try:
            s.call("POST", "/api/diary/view", {"entry": "002"}, ip="198.51.100.77")
            s.call("POST", "/api/diary/salute", {"entry": "002"}, ip="198.51.100.77")
        finally:
            s.close()
        con = sqlite3.connect(db)
        self.assertEqual([r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")], ["daily"])
        self.assertEqual(con.execute("SELECT entry, views, salutes FROM daily").fetchall(), [("002", 1, 1)])
        con.close()
        self.assertNotIn(b"198.51.100.77", pathlib.Path(db).read_bytes())
        # a restart keeps the totals
        again = hd.Store(db)
        self.assertEqual(again.totals(), {"002": (1, 1)})
        again.db.close()

    def test_network(self):
        self.assertEqual(hd.network(" 198.51.100.7 "), "198.51.100.7")
        self.assertEqual(hd.network("::ffff:198.51.100.7"), "198.51.100.7")
        self.assertEqual(hd.network("2001:db8:a:b:c:d:e:f"), "2001:db8:a:b::")
        self.assertEqual(hd.network("not an address"), "invalid")


if __name__ == "__main__":
    unittest.main()
