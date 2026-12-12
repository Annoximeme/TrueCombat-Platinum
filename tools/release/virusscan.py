#!/usr/bin/env python3
"""Virus scans every release with VirusTotal and records the SHA-256 of each download.

Runs on GitHub Actions (.github/workflows/virus-scan.yml) when a release is published,
when fast_publish.py asks for a draft to be checked, and once a day. For each release it
looks at the file players download from the website (the installer,
TrueCombat-Platinum-Setup.exe, or from 0.42.2 on the launcher itself,
TrueCombatPlatinum-Launcher.exe) and every program file the launcher installs (.exe and
.dll assets, the engine and server .bin files, Linux .so):

  * the SHA-256 comes from GitHub's own asset digest (no download needed);
  * VirusTotal is asked about that hash first. Files it already knows cost one lookup;
  * unknown files are downloaded from the release and uploaded to VirusTotal
    (files over 32 MB go through VirusTotal's large-file upload URL), then polled
    until all engines have reported.

Results go to tools/website/scans.json, which build.py turns into the scan badge next
to the download buttons, the checksum panel on the download page and the check on each
release page. Without a VT_API_KEY the checksums are still recorded and shown.

The free VirusTotal API allows 4 requests a minute and 500 a day; this script waits
16 s between requests and stops at --budget requests, leaving the rest for the next run.

    VT_API_KEY=... GITHUB_TOKEN=... python tools/release/virusscan.py            # published releases
    VT_API_KEY=... GITHUB_TOKEN=... python tools/release/virusscan.py --tag v0.38.0-sandbox34   # also a draft
    VT_API_KEY=... python tools/release/virusscan.py --file TrueCombat-Platinum-Setup.exe       # one local file

VirusTotal keeps showing a file's last analysis until somebody asks for a new one, so a lookup alone never
finds a late verdict. Once a day our own programs in the newest published release are analysed again.

--alert FILE writes a short Markdown report to FILE when a file of the newest published release (what the
website and the launcher hand out right now) carries a detection nobody has reported yet. Verdicts often
arrive days after a release, so the daily run fails on such a report and GitHub mails the owner. Once the false-positive reports are sent,
list the engines under the file's SHA-256 in tools/release/av-acknowledged.json; a new engine, or a new file,
alerts again.
"""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid

ROOT = pathlib.Path(__file__).resolve().parents[2]
STORE = ROOT / "tools" / "website" / "scans.json"
ACKNOWLEDGED = ROOT / "tools" / "release" / "av-acknowledged.json"
REPO = os.environ.get("GITHUB_REPOSITORY", "Annoximeme/TrueCombat-Platinum")
VT = "https://www.virustotal.com/api/v3"
SETUP = "TrueCombat-Platinum-Setup.exe"
LAUNCHER = "TrueCombatPlatinum-Launcher.exe"
DOWNLOADS = (SETUP, LAUNCHER)  # the website's download: the installer where a release has one, else the launcher (0.42.2 on)

PROGRAM = re.compile(r"\.(exe|dll|so)$|platinum-(engine|server)\.bin$", re.I)
# Programs we build ourselves: new, unsigned files, the ones that pick up late detections.
OWN = re.compile(r"(^|__)(TrueCombat-Platinum-Setup\.exe|TrueCombatPlatinum(-Launcher)?\.exe|platinum-(engine|server)\.bin"
                 r"|renderer_\w+\.dll|(cgame|qagame|ui)[\w.]*\.(dll|so))$", re.I)
GAP = 16.0                    # seconds between VirusTotal requests (free tier: 4 a minute)
DIRECT_MAX = 32 * 1024 * 1024  # bigger uploads need /files/upload_url
VT_MAX = 650 * 1024 * 1024     # VirusTotal does not take bigger files
REFRESH = datetime.timedelta(hours=72)  # re-read the newest release's results this often
SETTLE = datetime.timedelta(hours=6)
RESCAN = datetime.timedelta(hours=20)   # ask for a new analysis of our own current programs when the last is older
REFRESH_ALL = False                     # --refresh: re-read the newest release's results now    # a fresh analysis is re-read once after this, as late engines report


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def load():
    if STORE.exists():
        data = json.loads(STORE.read_text(encoding="utf-8"))
    else:
        data = {}
    data.setdefault("format", "tcp-scans/1")
    data.setdefault("files", {})
    data.setdefault("releases", {})
    return data


def save(data):
    data["releases"] = dict(sorted(data["releases"].items(), key=lambda kv: kv[1].get("published") or "9", reverse=True))
    data["files"] = dict(sorted(data["files"].items()))
    STORE.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- GitHub
def github(path):
    req = urllib.request.Request("https://api.github.com/" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "truecombat-release-tools"})
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def releases(tags):
    """Published releases, plus the drafts named in tags (drafts need a token that can see them)."""
    out = []
    for page in range(1, 6):
        batch = github("repos/%s/releases?per_page=100&page=%d" % (REPO, page))
        out += batch
        if len(batch) < 100:
            break
    return [r for r in out if (not r.get("draft") and not r.get("prerelease")) or r.get("tag_name") in tags]


def download_asset(asset, folder):
    """Downloads a release asset through the API (works for drafts too)."""
    req = urllib.request.Request(asset["url"], headers={"Accept": "application/octet-stream", "User-Agent": "truecombat-release-tools"})
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    path = pathlib.Path(folder) / asset["name"]
    with urllib.request.urlopen(req, timeout=600) as r, open(path, "wb") as f:
        while True:
            block = r.read(1 << 20)
            if not block:
                break
            f.write(block)
    return path


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download_name(names):
    """The file of a release that the website hands out, or None for a release from before the installer."""
    return next((n for n in DOWNLOADS if n in names), None)


# ---------------------------------------------------------------- VirusTotal
class Budget(Exception):
    pass


class VirusTotal:
    def __init__(self, key, budget):
        self.key, self.left, self.last = key, budget, 0.0

    def call(self, method, url, body=None, headers=None, timeout=120):
        if self.left <= 0:
            raise Budget()
        for attempt in range(4):
            wait = self.last + GAP - time.time()
            if wait > 0:
                time.sleep(wait)
            self.last = time.time()
            self.left -= 1
            req = urllib.request.Request(url if url.startswith("http") else VT + url, data=body, method=method,
                                         headers={"x-apikey": self.key, "Accept": "application/json", **(headers or {})})
            try:
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    return json.load(r)
            except urllib.error.HTTPError as error:
                if error.code == 404:
                    return None
                if error.code == 429 and attempt < 3:   # quota: back off a minute, then try again
                    print("  VirusTotal rate limit, waiting 60 s", flush=True)
                    time.sleep(60)
                    if self.left <= 0:
                        raise Budget()
                    continue
                raise RuntimeError("VirusTotal %s %s: HTTP %d %s" % (method, url[:60], error.code, error.read()[:200]))
        raise Budget()

    def report(self, sha):
        """The file's latest analysis, or None if VirusTotal has never seen it."""
        data = self.call("GET", "/files/" + sha)
        if not data:
            return None
        attrs = data["data"]["attributes"]
        stats = attrs.get("last_analysis_stats") or {}
        if not attrs.get("last_analysis_date") or not stats:
            return None
        return {"malicious": stats.get("malicious", 0), "suspicious": stats.get("suspicious", 0),
                "engines": sum(stats.get(k, 0) for k in ("malicious", "suspicious", "undetected", "harmless")),
                "analysed": iso(datetime.datetime.fromtimestamp(attrs["last_analysis_date"], datetime.timezone.utc)),
                # which engines raised a flag and what they called it, for false-positive reports
                "flagged_by": sorted("%s: %s" % (engine, r.get("result") or r.get("category"))
                                     for engine, r in (attrs.get("last_analysis_results") or {}).items()
                                     if r.get("category") in ("malicious", "suspicious"))}

    def upload(self, path):
        size = path.stat().st_size
        if size > VT_MAX:
            raise RuntimeError("%s is too large for VirusTotal" % path.name)
        target = "/files"
        if size > DIRECT_MAX:
            target = self.call("GET", "/files/upload_url")["data"]
        boundary = uuid.uuid4().hex
        head = ('--%s\r\nContent-Disposition: form-data; name="file"; filename="%s"\r\n'
                'Content-Type: application/octet-stream\r\n\r\n' % (boundary, path.name)).encode()
        body = head + path.read_bytes() + ("\r\n--%s--\r\n" % boundary).encode()
        data = self.call("POST", target, body, {"Content-Type": "multipart/form-data; boundary=" + boundary}, timeout=900)
        return data["data"]["id"]

    def analysis_done(self, analysis_id):
        data = self.call("GET", "/analyses/" + analysis_id)
        return bool(data) and data["data"]["attributes"].get("status") == "completed"

    def reanalyse(self, sha):
        data = self.call("POST", "/files/%s/analyse" % sha, b"")
        return data["data"]["id"] if data else None


def fresh_report(vt, sha, result, minutes=15):
    """Asks VirusTotal to analyse a file it already knows again. The new result, or `result` when that fails."""
    try:
        analysis = vt.reanalyse(sha)
        deadline = time.time() + minutes * 60
        while analysis and time.time() < deadline:
            if vt.analysis_done(analysis):
                return vt.report(sha) or result
            time.sleep(30)
    except (RuntimeError, OSError) as error:
        print("  new analysis failed: %s" % error, flush=True)
        return result
    print("  new analysis not finished; using the result of %s" % result["analysed"], flush=True)
    return result


def flagged(entry):
    return entry.get("malicious", 0) + entry.get("suspicious", 0)


# ---------------------------------------------------------------- the scan
def record_releases(data, rels):
    """Writes the asset -> SHA-256 map of every release. Needs no VirusTotal key."""
    for rel in rels:
        wanted = [a for a in rel.get("assets", []) if a.get("state", "uploaded") == "uploaded"
                  and (a["name"] in DOWNLOADS or PROGRAM.search(a["name"]))]
        main = download_name([a["name"] for a in wanted])
        if not main:
            continue   # releases from before the installer are not shown with a scan
        files = {}
        for a in wanted:
            digest = (a.get("digest") or "")
            if digest.startswith("sha256:"):
                files[a["name"]] = digest[7:]
            else:
                with tempfile.TemporaryDirectory() as tmp:
                    files[a["name"]] = sha256_file(download_asset(a, tmp))
            data["files"].setdefault(files[a["name"]], {"name": a["name"].replace("f__", "").split("__")[-1], "bytes": a["size"]})
        data["releases"][rel["tag_name"]] = {
            "published": rel.get("published_at") or "", "draft": bool(rel.get("draft")),
            "setup": files[main], "download": main, "files": dict(sorted(files.items())),
            "assets": {name: next(a for a in wanted if a["name"] == name) for name in files}}


def todo(data, order, latest):
    """Hashes to look at, in two groups: the newest release (and any draft asked for) first,
    the download (installer or launcher) first, then older releases, downloads before program files."""
    seen, first, rest = set(), [], []
    groups = [(first, [t for t in order if t in latest], None), (rest, [t for t in order if t not in latest], True),
              (rest, [t for t in order if t not in latest], False)]
    for out, tags, setup_only in groups:
        for tag in tags:
            main = data["releases"][tag].get("download", SETUP)
            names = sorted(data["releases"][tag]["files"], key=lambda n: n != main)
            for name in names:
                sha = data["releases"][tag]["files"][name]
                if setup_only is not None and (name == main) != setup_only:
                    continue
                if sha in seen:
                    continue
                seen.add(sha)
                entry = data["files"][sha]
                checked = entry.get("checked")
                if entry.get("too_large"):
                    continue
                if "engines" not in entry or entry.get("pending"):
                    out.append((tag, name, sha))
                elif REFRESH_ALL and tag in latest:
                    out.append((tag, name, sha))
                elif tag in latest and checked:
                    age = now() - parse_iso(checked)
                    if age > REFRESH or (entry.get("settle") and age > SETTLE):
                        out.append((tag, name, sha))
    return first, rest


def _read(data, vt, sha, tag, name):
    """Reads VirusTotal's result for a hash into the store. True when there is one."""
    entry = data["files"][sha]
    result = vt.report(sha)
    if not result:
        return False
    if "engines" in entry and flagged(result) != flagged(entry):
        print("  %s: detections changed %d -> %d" % (name, flagged(entry), flagged(result)), flush=True)
    fresh = now() - parse_iso(result["analysed"]) < SETTLE
    entry.pop("pending", None)
    entry.update(result, checked=iso(now()), settle=fresh)
    print("  %s %s: %d/%d" % (tag, name, flagged(result), result["engines"]), flush=True)
    return True


def _group(data, vt, items, minutes):
    """Looks up each file, uploads the ones VirusTotal has not seen, then waits for those.
    Uploads stop while the budget is needed to read back the files already sent."""
    waiting = []
    for tag, name, sha in items:
        entry = data["files"][sha]
        if _read(data, vt, sha, tag, name):
            continue
        if entry.get("pending"):
            waiting.append((tag, name, sha))
            continue
        asset = data["releases"][tag].get("assets", {}).get(name)
        if not asset:
            continue
        if asset["size"] > VT_MAX:
            print("  %s: too large for VirusTotal, checksum only" % name, flush=True)
            entry.update({"too_large": True, "checked": iso(now())})
            continue
        if vt.left < 3 * (len(waiting) + 1) + 4:
            print("  %s: left for the next run (budget kept for results)" % name, flush=True)
            continue
        print("  %s %s: new to VirusTotal, uploading %.1f MB" % (tag, name, asset["size"] / 1e6), flush=True)
        with tempfile.TemporaryDirectory() as folder:
            path = download_asset(asset, folder)
            if sha256_file(path) != sha:
                raise RuntimeError("%s: downloaded file does not match its GitHub digest" % name)
            entry["pending"] = vt.upload(path)
        waiting.append((tag, name, sha))
    deadline = time.time() + minutes * 60
    while waiting and time.time() < deadline:
        time.sleep(45)
        waiting = [w for w in waiting if not _read(data, vt, w[2], w[0], w[1])]
    if waiting:
        print("%d upload(s) still being analysed; the next run reads them" % len(waiting), flush=True)


def stale(data, tag, older=None):
    """Our own programs in release `tag` whose last analysis is older than `older` (default RESCAN),
    the website's download first."""
    out, seen = [], set()
    rel = data["releases"].get(tag, {})
    files, main = rel.get("files", {}), rel.get("download", SETUP)
    for name in sorted(files, key=lambda n: (n != main, n)):
        sha = files[name]
        entry = data["files"][sha]
        if sha in seen or not OWN.search(name) or "engines" not in entry or entry.get("pending"):
            continue
        seen.add(sha)
        if not entry.get("analysed") or now() - parse_iso(entry["analysed"]) > (older or RESCAN):
            out.append((tag, name, sha))
    return out


def rescan(data, vt, items, minutes):
    """Has VirusTotal analyse known files again and reads the new verdicts."""
    waiting = []
    for tag, name, sha in items:
        if vt.left < 3 * (len(waiting) + 1) + 4:
            print("  %s: new analysis left for the next run" % name, flush=True)
            continue
        try:
            analysis = vt.reanalyse(sha)
        except (RuntimeError, OSError) as error:
            print("  %s: new analysis refused: %s" % (name, error), flush=True)
            continue
        if analysis:
            waiting.append((tag, name, sha, analysis))
    deadline = time.time() + minutes * 60
    while waiting and time.time() < deadline:
        time.sleep(45)
        left = []
        for tag, name, sha, analysis in waiting:
            try:
                if vt.analysis_done(analysis) and _read(data, vt, sha, tag, name):
                    continue
            except (RuntimeError, OSError) as error:
                print("  %s: %s" % (name, error), flush=True)
            left.append((tag, name, sha, analysis))
        waiting = left
    for tag, name, sha, analysis in waiting:
        print("  %s: new analysis not finished; the next run tries again" % name, flush=True)


def scan(data, vt, order, latest):
    first, rest = todo(data, order, latest)
    print("VirusTotal: %d file(s) for this release, %d older, %d requests allowed this run"
          % (len(first), len(rest), vt.left), flush=True)
    try:
        _group(data, vt, first, 20)
        drafts = [t for t in order if t in latest and data["releases"][t]["draft"]]
        for tag in drafts:   # a release about to go out: an old verdict on a reused file proves nothing today
            rescan(data, vt, stale(data, tag, SETTLE), 15)
        if not drafts:   # a draft check must not wait for the daily rescan
            newest = next((t for t in order if not data["releases"][t]["draft"]), None)
            rescan(data, vt, stale(data, newest), 15)
        _group(data, vt, rest, 10)
    except Budget:
        print("request budget used up; the next run carries on", flush=True)


# Where each vendor takes false-positive reports (VirusTotal keeps the full list at
# https://docs.virustotal.com/docs/false-positive-contacts).
FP_SUBMIT = {
    "Microsoft": "https://www.microsoft.com/en-us/wdsi/filesubmission (Software developer, Incorrectly detected as malware)",
    "Avast": "https://www.avast.com/false-positive-file-form.php",
    "AVG": "https://www.avg.com/submit-sample (False positive)",
    "Avira": "https://www.avira.com/en/analysis/submit (False positive)",
    "Bkav": "email fpreport@bkav.com (Cc bkav@bkav.com) with the SHA-256 and the VirusTotal link",
    "F-Secure": "https://www.withsecure.com/en/support/contact-support/submit-a-sample",
    "GData": "https://www.gdata.de/help/en/general/GeneralInformation/submitFileAppURL/",
    "BitDefender": "https://www.bitdefender.com/submit",
    "Kaspersky": "https://support.kaspersky.com/viruses/answers/1870",
    "Elastic": "https://discuss.elastic.co/t/submitting-false-positives/232322",
    "TrendMicro": "https://www.trendmicro.com/en_us/about/legal/detection-reevaluation.html",
    "VIPRE": "https://helpdesk.vipre.com/hc/en-us/requests/new",
    "Emsisoft": "https://www.emsisoft.com/en/support/contact/",
}


def vendor(label):
    """'Avast: Win64:MalwareX-gen [Bd]' -> 'Avast'."""
    return label.split(":", 1)[0].strip()


def unreported(data, tag, acknowledged):
    """Detections on the files of release `tag` that are not listed in av-acknowledged.json, one entry per file."""
    rel = data["releases"].get(tag)
    if not rel:
        return []
    names = {}
    for name, sha in rel["files"].items():
        names.setdefault(sha, []).append(name)
    out = []
    main = rel.get("download", SETUP)
    for sha, files in sorted(names.items(), key=lambda kv: main not in kv[1]):
        entry = data["files"].get(sha, {})
        if "engines" not in entry or entry.get("pending") or not flagged(entry):
            continue
        known = set(acknowledged.get(sha, {}).get("engines", []))
        labels = entry.get("flagged_by") or ["(engines not recorded): %d flagged" % flagged(entry)]
        new = [label for label in labels if vendor(label) not in known]
        if new:
            out.append({"files": sorted(files), "sha256": sha, "flagged": flagged(entry), "engines": entry["engines"],
                        "analysed": entry.get("analysed"), "new": new})
    return out


def alert_text(tag, found):
    lines = ["### Antivirus detections on the current download (%s)" % tag, "",
             "These files are what players download right now. Each engine below flags a file and has not been "
             "reported as a false positive yet.", "",
             "| File | Detections | Not reported yet | VirusTotal |", "|---|---|---|---|"]
    for f in found:
        lines.append("| %s | %d/%d (analysed %s) | %s | [report](https://www.virustotal.com/gui/file/%s) |"
                     % (", ".join(f["files"]), f["flagged"], f["engines"], f["analysed"] or "?",
                        "<br>".join(f["new"]), f["sha256"]))
    vendors = sorted({vendor(label) for f in found for label in f["new"]})
    lines += ["", "Where to report:"]
    lines += ["- %s: %s" % (v, FP_SUBMIT.get(v, "https://docs.virustotal.com/docs/false-positive-contacts")) for v in vendors]
    lines += ["", "After sending the reports, add the engines under each SHA-256 in tools/release/av-acknowledged.json "
              "(for example {\"<sha256>\": {\"engines\": [\"Avast\"], \"reported\": \"YYYY-MM-DD\"}}). "
              "The daily scan alerts again for any new engine or new file."]
    return "\n".join(lines) + "\n"


def summary(data, tag):
    rel = data["releases"].get(tag)
    if not rel:
        return None
    files = [data["files"][sha] for sha in dict.fromkeys(rel["files"].values())]
    setup = data["files"][rel["setup"]]
    done = [f for f in files if "engines" in f and not f.get("pending")]
    return {"tag": tag, "download": rel.get("download", SETUP), "setup_sha256": rel["setup"], "setup_flagged": flagged(setup) if "engines" in setup else None,
            "setup_engines": setup.get("engines"), "files": len(files), "files_scanned": len(done),
            "files_flagged": sum(1 for f in done if flagged(f)),
            "flagged": sorted("%s (%d/%d)" % (f["name"], flagged(f), f["engines"]) for f in done if flagged(f)),
            "report": "https://www.virustotal.com/gui/file/" + rel["setup"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tag", action="append", default=[], help="also scan this release, even as a draft")
    parser.add_argument("--file", help="scan one local file and print the result (no store update)")
    parser.add_argument("--refresh", action="store_true", help="re-read the newest release's results now")
    parser.add_argument("--budget", type=int, default=110, help="most VirusTotal requests this run (about 30 min)")
    parser.add_argument("--summary", help="write the --tag release's result as JSON to this file")
    parser.add_argument("--alert", help="write a Markdown report to this file when the newest published release has unreported detections")
    args = parser.parse_args()
    key = os.environ.get("VT_API_KEY", "").strip()

    if args.file:
        if not key:
            sys.exit("set VT_API_KEY")
        vt, path = VirusTotal(key, args.budget), pathlib.Path(args.file)
        sha = sha256_file(path)
        result = vt.report(sha)
        if not result:
            analysis = vt.upload(path)
            while not vt.analysis_done(analysis):
                time.sleep(30)
            result = vt.report(sha)
        print(json.dumps({"file": path.name, "sha256": sha, **result, "flagged": flagged(result),
                          "report": "https://www.virustotal.com/gui/file/" + sha}, indent=1))
        return

    data = load()
    rels = releases(set(args.tag))
    for tag in args.tag:
        if not any(r["tag_name"] == tag for r in rels):
            sys.exit("release %s not found" % tag)
    # drafts that were deleted or published under another tag drop out of the store
    live = {r["tag_name"] for r in rels}
    for tag in [t for t, r in data["releases"].items() if r.get("draft") and t not in live]:
        del data["releases"][tag]
    record_releases(data, rels)
    order = [r["tag_name"] for r in sorted(rels, key=lambda r: (not r.get("draft"), r.get("published_at") or ""), reverse=True)
             if r["tag_name"] in data["releases"]]
    order = [t for t in order if t in args.tag] + [t for t in order if t not in args.tag]
    latest = set(args.tag) | {next((t for t in order if not data["releases"][t]["draft"]), None)}
    if key:
        global REFRESH_ALL
        REFRESH_ALL = args.refresh
        scan(data, VirusTotal(key, args.budget), order, latest)
    else:
        print("no VT_API_KEY: checksums recorded, virus scan skipped", flush=True)
    for rel in data["releases"].values():
        rel.pop("assets", None)
    # hashes no release uses any more are dropped
    used = {sha for rel in data["releases"].values() for sha in rel["files"].values()}
    data["files"] = {sha: f for sha, f in data["files"].items() if sha in used}
    save(data)
    for tag in args.tag:
        result = summary(data, tag)
        print("RESULT " + json.dumps(result), flush=True)
        if args.summary:
            pathlib.Path(args.summary).write_text(json.dumps(result, indent=1), encoding="utf-8")
    if args.alert:
        newest = next((t for t in order if not data["releases"][t]["draft"]), None)
        acknowledged = json.loads(ACKNOWLEDGED.read_text(encoding="utf-8")) if ACKNOWLEDGED.exists() else {}
        found = unreported(data, newest, acknowledged) if newest else []
        alert = pathlib.Path(args.alert)
        if found:
            alert.write_text(alert_text(newest, found), encoding="utf-8")
            print("ALERT: %d file(s) of %s carry unreported detections" % (len(found), newest), flush=True)
        else:
            alert.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
