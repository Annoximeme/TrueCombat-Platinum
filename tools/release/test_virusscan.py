"""Checks for virusscan.py and candidate_scan.py without the network: python tools/release/test_virusscan.py"""
import contextlib
import datetime
import io
import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import virusscan as vs  # noqa: E402

T0 = datetime.datetime(2026, 12, 12, 12, 0, tzinfo=datetime.timezone.utc)
LIVE = "v0.42.1-sandbox49"


class FakeVT:
    """Knows a stale clean verdict for every file; a new analysis turns it into `late`."""

    def __init__(self, clock, late, left=110, polls=2, refuse=()):
        self.clock, self.late, self.left, self.polls, self.refuse = clock, late, left, polls, refuse
        self.asked, self.done = [], set()

    def spend(self):
        if self.left <= 0:
            raise vs.Budget()
        self.left -= 1

    def reanalyse(self, sha):
        self.spend()
        if sha in self.refuse:
            raise RuntimeError("HTTP 409")
        self.asked.append(sha)
        return "a-" + sha

    def analysis_done(self, analysis):
        self.spend()
        self.polls -= 1
        if self.polls < 0:
            self.done.add(analysis[2:])
        return self.polls < 0

    def report(self, sha):
        self.spend()
        flags = self.late.get(sha, []) if sha in self.done else []
        when = self.clock.now if sha in self.done else T0 - datetime.timedelta(days=2)
        return {"malicious": len(flags), "suspicious": 0, "engines": 69, "analysed": vs.iso(when), "flagged_by": flags}


class Clock:
    def __init__(self):
        self.now = T0

    def sleep(self, seconds):
        self.now += datetime.timedelta(seconds=seconds)


def entry(name, hours):
    at = vs.iso(T0 - datetime.timedelta(hours=hours))
    return {"name": name, "bytes": 1, "malicious": 0, "suspicious": 0, "engines": 70, "analysed": at,
            "checked": at, "flagged_by": [], "settle": False}


def store(hours=46, draft=False):
    files = {vs.SETUP: "setup", "f__TrueCombatPlatinum.exe": "launcher", "TrueCombatPlatinum-Launcher.exe": "launcher",
             "f__TrueCombatPlatinum_EAC.exe": "eac", "f__engine__renderer_dx12_x64.dll": "dx12",
             "f__engine__dlss__nvngx_dlss.dll": "dlss"}
    data = {"files": {sha: entry(name, hours) for name, sha in files.items()},
            "releases": {LIVE: {"published": "2026-12-11T01:57:01Z", "draft": False, "setup": "setup", "files": files}}}
    if draft:
        data["files"]["new"] = entry("TrueCombatPlatinum.exe", 1)
        data["releases"]["v-next"] = {"published": "", "draft": True, "setup": "new", "files": {"f__TrueCombatPlatinum.exe": "new"}}
    return data


class Scan(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        for patch in (mock.patch.object(vs, "now", lambda: self.clock.now),
                      mock.patch.object(vs.time, "sleep", self.clock.sleep),
                      mock.patch.object(vs.time, "time", lambda: self.clock.now.timestamp())):
            patch.start()
            self.addCleanup(patch.stop)

    def run_scan(self, data, vt, order=(LIVE,), latest=(LIVE,)):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            vs.scan(data, vt, list(order), set(latest))
        return out.getvalue()

    def test_late_detection_on_the_launcher_is_found_and_alerts(self):
        data = store()
        self.run_scan(data, FakeVT(self.clock, {"launcher": ["Avast: Win64:MalwareX-gen [Bd]"]}))
        found = vs.unreported(data, LIVE, {})
        self.assertEqual([f["sha256"] for f in found], ["launcher"])
        self.assertEqual(vs.unreported(data, LIVE, {"launcher": {"engines": ["Avast"]}}), [])

    def test_only_our_own_programs_once_each_download_first(self):
        vt = FakeVT(self.clock, {})
        self.run_scan(store(), vt)
        self.assertEqual(vt.asked, ["setup", "launcher", "dx12"])
        data = store()
        data["releases"][LIVE]["download"] = "TrueCombatPlatinum-Launcher.exe"
        self.assertEqual([i[2] for i in vs.stale(data, LIVE)][0], "launcher")

    def test_recent_analysis_is_not_repeated(self):
        vt = FakeVT(self.clock, {})
        self.run_scan(store(hours=5), vt)
        self.assertEqual(vt.asked, [])

    def test_draft_check_does_not_wait(self):
        vt = FakeVT(self.clock, {})
        self.run_scan(store(draft=True), vt, ("v-next", LIVE), ("v-next", LIVE))
        self.assertEqual(vt.asked, [])

    def test_draft_reusing_an_old_launcher_is_analysed_again(self):
        data = store(draft=True)
        data["releases"]["v-next"]["files"]["TrueCombatPlatinum-Launcher.exe"] = "launcher"
        data["releases"]["v-next"]["download"] = "TrueCombatPlatinum-Launcher.exe"
        vt = FakeVT(self.clock, {"launcher": ["Microsoft: Trojan:Win32/Wacatac.B!ml"]})
        self.run_scan(data, vt, ("v-next", LIVE), ("v-next", LIVE))
        self.assertEqual(vt.asked, ["launcher"])
        self.assertEqual(vs.flagged(data["files"]["launcher"]), 1)
        self.assertEqual(vs.summary(data, "v-next")["files_flagged"], 1)

    def test_refused_or_endless_analysis_keeps_the_old_result(self):
        data = store()
        out = self.run_scan(data, FakeVT(self.clock, {}, polls=10 ** 6, left=10 ** 6, refuse=("setup",)))
        self.assertIn("refused", out)
        self.assertIn("not finished", out)
        self.assertEqual(data["files"]["launcher"]["engines"], 70)
        self.assertLess(self.clock.now - T0, datetime.timedelta(minutes=17))

    def test_small_budget_does_not_crash(self):
        for left in range(0, 25):
            self.run_scan(store(), FakeVT(self.clock, {}, left=left))

    def test_no_published_release(self):
        self.assertEqual(vs.stale(store(), None), [])

    def test_fresh_report(self):
        old = {"malicious": 0, "suspicious": 0, "engines": 70, "analysed": vs.iso(T0), "flagged_by": []}
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(vs.fresh_report(FakeVT(self.clock, {"x": ["Avira: BDS"]}), "x", old)["malicious"], 1)
            self.assertIs(vs.fresh_report(FakeVT(self.clock, {}, refuse=("x",)), "x", old), old)
            self.assertIs(vs.fresh_report(FakeVT(self.clock, {}, polls=10 ** 6, left=10 ** 6), "x", old), old)


if __name__ == "__main__":
    unittest.main()
