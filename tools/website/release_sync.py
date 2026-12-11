#!/usr/bin/env python3
"""Bakes the GitHub releases into the website so it is current even without JavaScript.

Run by .github/workflows/website.yml whenever a release is published, edited or
deleted (and once a day), followed by build.py for the Dutch pages. It rewrites:
  - the patch notes between <!--releases--> markers on index.html (newest 5) and news.html (all),
  - the version shown on download buttons and the roadmap ([data-version]),
  - the size, date and link of the newest download ([data-size], [data-date], [data-download]): the newest
    release's installer (TrueCombat-Platinum-Setup.exe) or, from 0.42.2 on, its launcher
    (TrueCombatPlatinum-Launcher.exe); releases from before the installer fall back to their zip.

It also writes docs/releases.json (the newest 30 releases, trimmed to what the page uses).
The browser script (docs/js/site.js) reads that file from truecombat.eu itself, so a
visitor's browser never contacts GitHub just to show the notes.

  GITHUB_TOKEN=... python tools/website/release_sync.py
"""
import html
import json
import os
import pathlib
import re
import sys
import urllib.request

import releases

DOCS = pathlib.Path(__file__).resolve().parents[2] / "docs"
REPO = os.environ.get("GITHUB_REPOSITORY", "Annoximeme/TrueCombat-Platinum")
MONTHS = releases.MONTHS

# Section headings as release notes write them (upper case) -> how the site shows them.
TITLES = {"HUD": "HUD", "UI": "UI", "DX12": "DirectX 12", "DIRECTX 12": "DirectX 12", "STATUS": "Known issues",
          "KNOWN ISSUES": "Known issues", "FIXES": "Fixes", "BUG FIXES": "Fixes",
          "CQB (EXPERIMENTAL)": "CQB (experimental)"}
SKIP = {"DEVELOPMENT"}


def section_title(t):
    t = t.strip()
    if t.upper() in TITLES:
        return TITLES[t.upper()]
    if t != t.upper():
        return t  # mixed case ("New map: Lockgate", "CQB joins the core game") stays as written
    return t[:1].upper() + t[1:].lower()


def clean_summary(text):
    text = re.sub(r"^New download for the native 64-bit sandbox[.,]?\s*(with\s+)?", "", text, flags=re.I)
    return text[:1].upper() + text[1:]


def fetch():
    req = urllib.request.Request("https://api.github.com/repos/%s/releases?per_page=100" % REPO,
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "truecombat-website"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    return [x for x in data if not x.get("draft") and not x.get("prerelease")]


def is_label(line):
    """A plain line ending in a colon names the list below it ("Already fixed for the next update:").
    Markup, comments and sign-offs never end that way; site.js uses the same rule."""
    return len(line) < 80 and line.endswith(":") and not re.match(r"^[<#*_>|\[!]", line)


def parse(body):
    """Release notes in either style the studio posts: Discord bold headings ("**Fixes**") or
    Markdown headings ("# TrueCombat: Platinum 0.42.0", "## Fixes"). site.js parseNotes() is the twin."""
    out = {"num": "", "build": "", "summary": "", "sections": []}
    sec = None
    for raw in (body or "").replace("\r", "").split("\n"):
        line = raw.strip()
        if not line:
            continue
        md = re.match(r"^(#{1,6})\s+(.*?)\s*#*$", line)
        if md:
            if len(md.group(1)) > 1 and md.group(2):   # "# Title" names the release; "## Area" opens an area
                sec = {"title": section_title(md.group(2)), "groups": [{"label": None, "items": []}]}
                if md.group(2).upper() not in SKIP:
                    out["sections"].append(sec)
            continue
        h = re.match(r"^\*\*([^*]+)\*\*\s*(.*)$", line)
        if h and not h.group(2):
            t = h.group(1).strip()
            num = re.search(r"Patch Notes\s*#(\d+)", t, re.I)
            if num:
                out["num"] = num.group(1)
                continue
            if re.match(r"^TRUECOMBAT", t, re.I):
                continue
            if sec is None and not out["summary"] and re.search(r"[.!?]$", t):
                out["summary"] = clean_summary(t)   # a bold sentence before the first area is the summary line
                continue
            sec = {"title": section_title(t), "groups": [{"label": None, "items": []}]}
            if t.upper() not in SKIP:
                out["sections"].append(sec)
            continue
        if h and re.search(r"Packaged Native Sandbox", h.group(1), re.I):
            out["build"] = h.group(2).strip()
            continue
        if h:
            continue
        if re.match(r"^[-*]\s+", line):
            if sec is not None:
                sec["groups"][-1]["items"].append(re.sub(r"^[-*]\s+", "", line))
            continue
        if sec is not None and is_label(line):
            # "Being worked on:" inside Known issues starts a labelled list of its own
            if sec["groups"][-1]["items"] or sec["groups"][-1]["label"]:
                sec["groups"].append({"label": None, "items": []})
            sec["groups"][-1]["label"] = line[:-1].strip()
            continue
        if sec is None and not out["summary"]:
            out["summary"] = clean_summary(line)
    # an area heading with nothing under it (a divider such as "### Platinum Engine: Phase 2") is not an area
    out["sections"] = [s for s in out["sections"] if any(g["items"] for g in s["groups"])]
    return out


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", t)


def version(rel):
    m = re.match(r"^v?(\d+\.\d+\.\d+)", rel.get("tag_name", ""))
    return "v" + m.group(1) if m else rel.get("tag_name", "")


def fmt_date(iso):
    y, mo, d = int(iso[:4]), int(iso[5:7]), int(iso[8:10])
    return "%d %s %d" % (d, MONTHS[mo - 1], y)


def release_html(rel, first, link):
    n = parse(rel.get("body"))
    if not n["sections"]:
        return ""
    build = ("#%s · " % n["num"] if n["num"] else "") + html.escape(n["build"] or rel["tag_name"])
    sections = [{"title": html.escape(s["title"]),
                 "groups": [{"label": inline(g["label"]) if g["label"] else None, "items": [inline(i) for i in g["items"]]}
                            for g in s["groups"]]} for s in n["sections"]]
    return releases.render_block(version(rel), inline(n["summary"]), rel["published_at"][:10], fmt_date(rel["published_at"]),
                                 build, sections, first, rel["html_url"] if link else None)


def put(text, rels, limit):
    blocks = [b for b in (release_html(r, i == 0, limit > 5) for i, r in enumerate(rels[:limit])) if b]
    if not blocks:
        return text
    # keep hand-written entries for versions GitHub no longer lists (older releases were removed)
    current = re.search(r"<!--releases-->(.*?)<!--/releases-->", text, re.S)
    seen = {version(r) for r in rels}
    for m in re.finditer(r'[ \t]*<details class="release"[^>]*data-ver="([^"]+)".*?</details>', current.group(1) if current else "", re.S):
        if m.group(1) not in seen and len(blocks) < limit:
            blocks.append(releases.upgrade(m.group(0)))
            seen.add(m.group(1))
    block = "\n\n".join(blocks)
    return re.sub(r"<!--releases-->.*?<!--/releases-->", lambda m: "<!--releases-->\n" + block + "\n<!--/releases-->", text, count=1, flags=re.S)


def slim(rels, limit=30):
    """The release fields docs/js/site.js uses, newest first."""
    return [{"tag_name": r.get("tag_name"), "name": r.get("name"), "html_url": r.get("html_url"),
             "published_at": r.get("published_at"), "body": r.get("body"),
             "assets": [{"name": a["name"], "size": a["size"], "browser_download_url": a["browser_download_url"]}
                        for a in r.get("assets", [])]} for r in rels[:limit]]


def main():
    rels = fetch()
    if not rels:
        sys.exit("no releases returned")
    latest = version(rels[0])
    zip_rel, zip_asset = None, None
    # newest release first: an older release's installer must not win over a newer release's launcher
    for r in rels:
        for pattern in (r"^TrueCombat-Platinum-Setup\.exe$", r"^TrueCombatPlatinum-Launcher\.exe$"):
            z = [a for a in r.get("assets", []) if re.search(pattern, a["name"], re.I)]
            if z:
                zip_rel, zip_asset = r, z[0]
                break
        if zip_asset:
            break
    if not zip_asset:
        for r in rels:
            z = [a for a in r.get("assets", []) if re.search(r"Windows-x64\.zip$", a["name"], re.I)]
            if z:
                zip_rel, zip_asset = r, z[0]
                break
    for name, limit in (("index.html", 5), ("news.html", 999)):
        path = DOCS / name
        text = put(path.read_text(encoding="utf-8"), rels, limit)
        text = re.sub(r"(<[^>]*\bdata-version\b[^>]*>)[^<]*(</)", lambda m: m.group(1) + latest + m.group(2), text)
        if zip_asset:
            mb = "{:,} MB".format(max(1, round(zip_asset["size"] / 1048576)))
            text = re.sub(r"(<span data-size>)[^<]*(</span>)", lambda m: m.group(1) + mb + m.group(2), text)
            text = re.sub(r"(<span data-date>)[^<]*(</span>)", lambda m: m.group(1) + fmt_date(zip_rel["published_at"]) + m.group(2), text)
            text = re.sub(r'(<a [^>]*data-download[^>]*href=")[^"]*(")', lambda m: m.group(1) + zip_asset["browser_download_url"] + m.group(2), text)
            name = zip_asset["name"].lower()
            kinds = ({"long": "Windows launcher", "short": "Launcher"} if name == "truecombatplatinum-launcher.exe" else
                     {"long": "Windows installer", "short": "Installer"} if name.endswith(".exe") else
                     {"long": "Full game, zip", "short": "Full game, zip"})
            text = re.sub(r'(<span data-kind="(long|short)">)[^<]*(</span>)', lambda m: m.group(1) + kinds[m.group(2)] + m.group(3), text)
        path.write_text(text, encoding="utf-8")
    (DOCS / "releases.json").write_text(json.dumps(slim(rels), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print("website synced to %s (%d releases, download %s)" % (latest, len(rels), zip_asset["name"] if zip_asset else "none"))


if __name__ == "__main__":
    main()
