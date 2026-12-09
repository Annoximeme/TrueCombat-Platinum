#!/usr/bin/env python3
"""Offline checks for the patch-notes markup (no network, no files written).

  python tools/website/test_release_notes.py [releases.json ...]

1. release_sync.py (Python) and docs/js/site.js (browser, run in Node) render every release body
   to the same <details class="release"> block, whitespace aside.
2. releases.parse() reads every block back: titles, labelled Known issues lists, change counts.
3. releases.upgrade() turns a block in the previous markup into the current one, and is idempotent.
4. Labels such as "Being worked on:" become lists of their own; comments and sign-offs stay out.
   Notes written with Markdown headings ("## Fixes") split into the same areas as bold headings.
5. Every release page (releases.page_body) from docs/news.html: no build name, the contents rail
   matches the areas, and the change count leaves out Known issues.

Uses docs/releases.json plus tools/website/testdata/release-mock.json (Discord bold headings) and
release-mock-md.json (Markdown headings); pass other GitHub API
release lists to test those too. Needs node on PATH for check 1.
"""
import json
import pathlib
import re
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
DOCS = HERE.parents[1] / "docs"
sys.path.insert(0, str(HERE))
import release_sync  # noqa: E402
import releases  # noqa: E402

FAILS = []


def check(ok, what):
    if not ok:
        FAILS.append(what)
        print("FAIL", what)


def squash(h):
    """Whitespace between tags aside, and quotes in text: Python escapes them in titles only, site.js everywhere."""
    h = h.replace("&quot;", '"').replace("&#x27;", "'")
    return re.sub(r">\s+<", "><", re.sub(r"\n\s*", "\n", h)).replace("\n", "").strip()


def js_render(rels):
    """releaseHTML() from site.js, run in Node with the English strings."""
    src = (DOCS / "js" / "site.js").read_text(encoding="utf-8")
    helpers = src[src.index("  function esc(t)"):src.index("  function $all(")]
    chev = re.search(r"  var CHEV = .*?;\n", src).group(0)
    notes = src[src.index("  /* same headings as tools/website/release_sync.py */"):src.index("  /* the home page shows the latest notes folded")]
    en = src[src.index("    en: {"):]
    strings = {}
    for key in ("latest", "relMajor", "relPatch", "chg1", "chgN"):
        strings[key] = re.search(r"\b%s: '([^']*)'" % key, en).group(1)
    strings["months"] = release_sync.MONTHS
    prog = ("var L = %s;\n%s%s%s\nvar rels = %s;\nprocess.stdout.write(JSON.stringify(rels.map(function (r, i) { return releaseHTML(r, i === 0, true); })));"
            % (json.dumps(strings), helpers, chev, notes, json.dumps(rels)))
    out = subprocess.run(["node", "-"], input=prog, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def main():
    files = [pathlib.Path(a) for a in sys.argv[1:]] or [DOCS / "releases.json"]
    rels = [json.loads((HERE / "testdata" / name).read_text(encoding="utf-8")) for name in ("release-mock.json", "release-mock-md.json")]
    for f in files:
        rels += [r for r in json.loads(f.read_text(encoding="utf-8")) if not r.get("draft") and not r.get("prerelease")]
    py = [release_sync.release_html(r, i == 0, True) for i, r in enumerate(rels)]

    # 1. Python and JavaScript agree
    if shutil.which("node"):
        js = js_render(rels)
        for r, a, b in zip(rels, py, js):
            check(squash(a) == squash(b), "python and site.js differ for %s" % r["tag_name"])
    else:
        print("note: node not found, skipped the site.js comparison")

    # 2. parse() reads the blocks back
    page = "\n\n".join(b for b in py if b)
    parsed = releases.parse(page)
    check(len(parsed) == len([b for b in py if b]), "parse() lost blocks: %d of %d" % (len(parsed), len([b for b in py if b])))
    for r, b in zip(rels, py):
        if not b:
            continue
        n = release_sync.parse(r["body"])
        got = next(p for p in parsed if p["ver"] == release_sync.version(r))
        want = sum(len(g["items"]) for s in n["sections"] for g in s["groups"])
        check(sum(len(s["items"]) for s in got["sections"]) == want, "%s: item count" % r["tag_name"])
        changes = sum(len(g["items"]) for s in n["sections"] for g in s["groups"] if releases.category(releases.strip(s["title"])) != "known")
        check(re.search(r'<span class="cnt"><b>%d</b> ' % changes, b) is not None, "%s: change count in summary leaves out Known issues" % r["tag_name"])
        check("sandbox" not in releases.strip(b), "%s: no build name in the visible text" % r["tag_name"])
        check([s["title"] for s in got["sections"]] == [release_sync.html.escape(s["title"]) for s in n["sections"]], "%s: section titles" % r["tag_name"])
        check(got["date"] == release_sync.fmt_date(r["published_at"]), "%s: date" % r["tag_name"])
        check(got["iso"] == r["published_at"][:10], "%s: iso date" % r["tag_name"])
        check(not re.search(r"[.!?]$", releases.strip(" ".join(s["title"] for s in got["sections"]))) and not got["summary"].startswith("#"),
              "%s: the summary line is not read as an area or shown as a heading" % r["tag_name"])

    # 3. the mock release: groups, categories, kind, summary markup, DEVELOPMENT and sign-off left out
    mock = parsed[0]
    check(mock["ver"] == "v9.9.1", "mock version")
    check('data-type="patch"' in py[0] and '<span class="kind">Patch</span>' in py[0], "mock is a patch")
    known = [s for s in mock["sections"] if s["cat"] == "known"]
    check(len(known) == 1 and [g["label"] for g in known[0]["groups"]] == ["Already fixed for the next update", "Being worked on"],
          "known issues groups: %r" % (known and [g["label"] for g in known[0]["groups"]]))
    check(known and [len(g["items"]) for g in known[0]["groups"]] == [1, 2], "known issues group sizes")
    check([s["cat"] for s in mock["sections"]] == ["", "", "fixes", "known"], "categories: %r" % [s["cat"] for s in mock["sections"]])
    check("Never shown" not in py[0] and "Thank you for playing" not in py[0] and "chips:" not in py[0], "development, sign-off and comments stay out")
    check("<b>bold</b>" in mock["summary"] and "<code>code</code>" in mock["summary"], "summary markup")
    check("&lt;b&gt;are&lt;/b&gt;" in py[0], "raw HTML in notes is escaped")
    check(mock["meta"] == "#99 · 5 Dec 2026", "meta text for release pages: %r" % mock["meta"])

    # 3b. the Markdown mock: "## Area" headings split the areas, the bold line is the summary,
    #     the "# Title" line and an empty divider heading are no areas, Development stays out
    md = parsed[1]
    check(md["ver"] == "v9.9.0" and md["summary"].startswith("A test update written with Markdown"), "markdown mock summary: %r" % md["summary"])
    check([s["title"] for s in md["sections"]] == ["Voice &amp; Radio", "Fixes", "Known issues"], "markdown mock areas: %r" % [s["title"] for s in md["sections"]])
    check([s["cat"] for s in md["sections"]] == ["", "fixes", "known"], "markdown mock categories")
    mdk = md["sections"][-1]
    check([g["label"] for g in mdk["groups"]] == ["Already fixed for the next update", "Being worked on"], "markdown mock known issues groups")
    check('<span class="cnt"><b>3</b> changes</span>' in py[1], "markdown mock change count leaves out Known issues")
    check("Never shown" not in py[1] and "TrueCombat: Platinum 9.9.0" not in py[1], "markdown mock: no Development area, no title line")

    # 4. upgrade(): the previous markup in, the current markup out, twice the same
    old = ('      <details class="release" id="v0.1.0" data-ver="v0.1.0" open>\n'
           '        <summary><span class="ver">v0.1.0<span class="latest">Latest</span></span><span class="sum">First build.</span>'
           '<span class="meta">#1 · 0.1.0-sandbox1 · 3 Feb 2026' + releases.CHEV + '</span></summary>\n'
           '        <div class="body">\n          <section><h3>Fixes</h3><ul>\n            <li>One.</li>\n            <li>Two.</li>\n          </ul></section>\n'
           '          <p class="rel-page"><a href="release-0-1-0">Release page →</a></p>\n        </div>\n      </details>')
    up = releases.upgrade(old)
    check(up == releases.upgrade(up), "upgrade() is idempotent")
    check(' open' not in up.split("\n")[0] and 'class="latest"' not in up, "upgrade() closes the block and drops Latest")
    u = releases.parse(up)[0]
    check(u["meta"] == "#1 · 3 Feb 2026" and u["iso"] == "2026-02-03", "upgrade() keeps the notes number and date, drops the build name: %r" % u["meta"])
    check(u["sections"][0]["cat"] == "fixes" and len(u["sections"][0]["items"]) == 2, "upgrade() keeps sections")
    o = releases.parse(old)[0]
    check(releases.notes_no(o["build"]) == "#1" and o["date"] == u["date"], "parse() reads the previous markup")
    bare = releases.upgrade(old.replace(' id="v0.1.0"', "").replace(" · 3 Feb 2026", ""))
    check(' id=' not in bare.split("\n")[0] and 'data-ver="v0.1.0"' in bare and "<time" not in bare, "upgrade() keeps a block without id or date that way")
    check(bare == releases.upgrade(bare), "upgrade() is idempotent without id")

    # 5. release pages: built from news.html, no build name, rail and notes agree, Known issues are not changes
    news = (DOCS / "news.html").read_text(encoding="utf-8")
    real = releases.parse(news)
    check(len(real) > 0, "news.html has releases")
    for r in real:
        title, desc, body, share = releases.page_body(r, real, [], "https://github.com/x/y")
        text = releases.strip(body)
        check("sandbox" not in text, "%s page: no build name" % r["ver"])
        toc = re.findall(r'<li><a href="#([^"]+)"', body)
        ids = re.findall(r'<section class="rp-sec" id="([^"]+)"', body)
        check(toc == ids and len(ids) == len(set(ids)) == len(r["sections"]), "%s page: rail links match the areas" % r["ver"])
        stats = dict((k, int(v)) for v, k in [(m[1], m[0]) for m in re.findall(r"<dt>([a-z ]+)</dt><dd>(\d+)</dd>", body)])
        want = sum(len(s["items"]) for s in releases.counted(r["sections"]))
        check(stats.get("changes", stats.get("change", 0)) == want, "%s page: change count %r, want %d" % (r["ver"], stats, want))
        known = sum(len(s["items"]) for s in r["sections"] if s["cat"] == "known")
        check(stats.get("known issues", stats.get("known issue", 0)) == known, "%s page: known issues count" % r["ver"])
        check(body.count("<h1>") == 1 and "fetchpriority" in body, "%s page: one h1, hero image first" % r["ver"])

    # 6. the label rule
    for line, want in (("Being worked on:", True), ("Already fixed for the next update:", True), ("<!-- discord", False),
                       ("summary: Fixes | Wet ground", False), ("### Platinum Engine: Phase 2", False), ("*Thanks:*", False), ("x" * 80 + ":", False)):
        check(release_sync.is_label(line) == want, "is_label(%r)" % line)

    print("%d releases checked, %d failure(s)" % (len(rels), len(FAILS)))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
