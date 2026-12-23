#!/usr/bin/env python3
"""Hard Cover dev diary: share pages and preview cards.

Every diary entry lives on one page (docs/updates.html). A link to a part of a
page cannot carry its own preview, so each entry also gets a small page of its
own, docs/diary/<number>.html, with that entry's title, summary and preview
card. Visitors who open it land on the entry itself.

  python share.py            write docs/diary/<number>.html for every entry
  python share.py --cards    also draw docs/img/hc/og-diary-<number>.jpg and the
                             small picture for the entry list on the diary page,
                             docs/img/hc/thumb-diary-<number>.jpg
                             (needs Playwright with a Chromium browser)
  python share.py --check    exit 1 if a share page is missing or out of date

An article with data-cover="img/hc/<file>" uses that picture in the entry list
instead of its first one. The opening of the diary page has to show the newest
entry, and the front page the newest three; every run checks that. Phones get a
narrow cut of the opening picture, docs/img/hc/open-diary-NNN.webp.

Run it from anywhere; paths are relative to the repository.
"""
import argparse
import base64
import html
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
SITE = "https://hardcovergame.com"

ARTICLE = re.compile(r'<article\b[^>]*\bclass="entry\b[^>]*\bid="([0-9]{3})"([^>]*)>(.*?)</article>', re.S)
COVER = re.compile(r'\bdata-cover="(img/hc/[A-Za-z0-9._-]+)"')
LATEST = re.compile(r'<a\b[^>]*\bid="latest" href="#([0-9]{3})">(.*?)</a>', re.S)
OPEN = re.compile(r'srcset="img/hc/open-diary-([0-9]{3})\.webp"[^>]*>\s*<img class="shot" src="(img/hc/[A-Za-z0-9._-]+)"')
FRONT = re.compile(r'<a class="card" href="updates#([0-9]{3})">(.*?)</a>', re.S)
TIME = re.compile(r'<time datetime="([0-9]{4}-[0-9]{2}-[0-9]{2})">([^<]+)</time>')
TITLE = re.compile(r"<h2>(.*?)</h2>", re.S)
FIRST = re.compile(r'<p class="first">(.*?)</p>', re.S)
IMAGE = re.compile(r'<img src="(img/hc/[A-Za-z0-9._-]+)"[^>]*\balt="([^"]*)"')
TAG = re.compile(r"<[^>]+>")


def text(fragment):
    """Markup to plain text."""
    return " ".join(html.unescape(TAG.sub("", fragment)).split())


def summary(first, limit=200):
    """The opening paragraph, cut at a sentence end once it runs past the limit."""
    if len(first) <= limit:
        return first
    cut = first[:limit]
    end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
    return cut[:end + 1] if end > 60 else cut[:cut.rfind(" ")].rstrip(",;:") + "…"


def entries(page):
    out = []
    for number, attrs, body in ARTICLE.findall(page):
        when, title, first, image = TIME.search(body), TITLE.search(body), FIRST.search(body), IMAGE.search(body)
        cover = COVER.search(attrs)
        if not (when and title and first):
            sys.exit("entry %s: no date, title or opening paragraph found" % number)
        out.append({
            "number": number,
            "iso": when.group(1),
            "date": when.group(2).strip(),
            "title": text(title.group(1)),
            "summary": summary(text(first.group(1))),
            "image": image.group(1) if image else "",
            "alt": html.unescape(image.group(2)) if image else "",
            "cover": cover.group(1) if cover else image.group(1) if image else "",
        })
    return out


def opening_is_current(page, newest):
    """The opening of the diary page has to name, link and picture the newest entry."""
    latest, picture = LATEST.search(page), OPEN.search(page)
    return bool(latest and picture) and latest.group(1) == picture.group(1) == newest["number"] \
        and newest["title"] in text(latest.group(2)) and "entry " + newest["number"] in text(latest.group(2))


def front_is_current(page, items):
    """The front page has to show the newest three entries, newest first."""
    newest = sorted(items, key=lambda e: e["number"], reverse=True)[:3]
    cards = FRONT.findall(page)
    return len(cards) == len(newest) and all(
        number == e["number"] and e["title"] in text(card) and e["date"] in text(card)
        for (number, card), e in zip(cards, newest))


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | Dev diary {number} | Hard Cover</title>
<meta name="description" content="{summary}">
<meta name="robots" content="noindex, follow">
<meta name="theme-color" content="#0B0D10">
<meta property="og:type" content="article">
<meta property="og:locale" content="en_US">
<meta property="og:site_name" content="Hard Cover">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{summary}">
<meta property="og:url" content="{site}/diary/{number}">
<meta property="og:image" content="{site}/img/hc/og-diary-{number}.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Dev diary {number}: {title}">
<meta property="article:published_time" content="{iso}">
<meta property="article:author" content="Gianni">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{summary}">
<meta name="twitter:image" content="{site}/img/hc/og-diary-{number}.jpg">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<script>location.replace('/updates#{number}')</script>
<style>
@font-face{{font-family:"Barlow Condensed";font-weight:700;font-display:swap;src:url(/fonts/barlow-condensed-700.woff2) format("woff2")}}
@font-face{{font-family:"IBM Plex Sans";font-weight:400;font-display:swap;src:url(/fonts/plex-sans-400.woff2) format("woff2")}}
@font-face{{font-family:"IBM Plex Sans";font-weight:700;font-display:swap;src:url(/fonts/plex-sans-700.woff2) format("woff2")}}
@font-face{{font-family:"DM Mono";font-weight:400;font-display:swap;src:url(/fonts/dm-mono-400.woff2) format("woff2")}}
*{{box-sizing:border-box}}
html{{height:100%;-webkit-text-size-adjust:100%;text-size-adjust:100%}}
body{{min-height:100%;margin:0}}
body{{display:grid;place-items:center;padding:32px 24px;background:#0B0D10 url(/img/hc/hc-contours-night.svg) center/cover no-repeat;color:#E0E4E7;font:17px/1.6 "IBM Plex Sans",Arial,sans-serif}}
main{{max-width:640px}}
.k{{font:400 13px/1.4 "DM Mono",ui-monospace,Menlo,monospace;letter-spacing:.14em;text-transform:uppercase;color:#959BA2;margin:0 0 14px}}
h1{{font:700 clamp(44px,9vw,80px)/.92 "Barlow Condensed",Impact,sans-serif;text-transform:uppercase;color:#FAF7EE;margin:0 0 18px}}
p{{margin:0 0 28px}}
a{{display:inline-flex;align-items:center;min-height:52px;padding:0 26px;background:#BE0A24;color:#FAF7EE;font-weight:700;text-decoration:none}}
a:hover{{background:#A3081F}}
a:focus-visible{{outline:2px solid #FAF7EE;outline-offset:3px}}
</style>
</head>
<body>
<main>
  <p class="k">Dev diary {number} / <time datetime="{iso}">{date}</time></p>
  <h1>{title}</h1>
  <p>{summary}</p>
  <a href="/updates#{number}">Read the entry</a>
</main>
</body>
</html>
"""

INDEX = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dev diary | Hard Cover</title>
<meta name="robots" content="noindex, follow">
<meta http-equiv="refresh" content="0; url=/updates">
<link rel="canonical" href="https://hardcovergame.com/updates">
</head>
<body>
<p><a href="/updates">Hard Cover dev diary</a></p>
</body>
</html>
"""

CARD = """<!doctype html>
<html><head><meta charset="utf-8"><style>
@font-face{{font-family:"Barlow Condensed";font-weight:700;src:url({docs}/fonts/barlow-condensed-700.woff2) format("woff2")}}
@font-face{{font-family:"DM Mono";font-weight:400;src:url({docs}/fonts/dm-mono-400.woff2) format("woff2")}}
*{{box-sizing:border-box;margin:0}}
body{{width:1200px;height:630px;position:relative;overflow:hidden;background:#0B0D10;color:#FAF7EE}}
.bg{{position:absolute;inset:0;background:#20252C url("{image}") center/cover no-repeat}}
.bg::after{{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(11,13,16,.96) 0%,rgba(11,13,16,.86) 46%,rgba(11,13,16,.38) 100%),linear-gradient(0deg,rgba(11,13,16,.7),transparent 45%)}}
.in{{position:absolute;inset:0;padding:64px 72px;display:flex;flex-direction:column}}
.in::before,.in::after{{content:"";position:absolute;width:72px;height:72px;border:5px solid #EB102D}}
.in::before{{left:28px;top:28px;border-right:0;border-bottom:0}}
.in::after{{right:28px;bottom:28px;border-left:0;border-top:0}}
.top{{display:flex;align-items:center;justify-content:space-between}}
.top img{{height:44px;width:auto}}
.k{{font:400 22px/1 "DM Mono",monospace;letter-spacing:.16em;text-transform:uppercase;color:#E0E4E7}}
.k b{{font-weight:400;color:#EB102D}}
h1{{margin-top:auto;max-width:880px;font:700 {size}px/.9 "Barlow Condensed",Impact,sans-serif;text-transform:uppercase;letter-spacing:.005em}}
.by{{margin-top:30px;font:400 22px/1 "DM Mono",monospace;letter-spacing:.14em;text-transform:uppercase;color:#959BA2}}
.by span{{color:#FAF7EE}}
</style></head><body>
<div class="bg"></div>
<div class="in">
  <div class="top"><img src="{docs}/img/hc/hc-wordmark-night.svg" alt=""><p class="k">Dev diary <b>/</b> {number}</p></div>
  <h1>{title}</h1>
  <p class="by"><span>{date}</span> &nbsp;/&nbsp; Written by Gianni &nbsp;/&nbsp; hardcovergame.com</p>
</div>
</body></html>
"""


THUMB = """<!doctype html>
<html><head><meta charset="utf-8"><style>
*{{margin:0}}
body{{width:640px;height:360px;overflow:hidden;background:#20252C url("{image}") center/cover no-repeat}}
</style></head><body></body></html>
"""


def page_for(entry):
    return PAGE.format(site=SITE, **{k: html.escape(v, quote=True) for k, v in entry.items()})


CUT = """async src => {
  const img = new Image(); img.src = src; await img.decode();
  const h = Math.min(900, img.naturalHeight), w = Math.round(h * 760 / 900), c = document.createElement("canvas");
  c.width = w; c.height = h;
  const s = h / img.naturalHeight, x = (img.naturalWidth * s - w) * .42;
  c.getContext("2d").drawImage(img, -x, 0, img.naturalWidth * s, h);
  return c.toDataURL("image/webp", .78).split(",")[1];
}"""


def draw_opening(page, number, source):
    """Cut the phone version of the opening picture, placed the way the page places it."""
    page.goto("about:blank")
    data = base64.b64encode((DOCS / source).read_bytes()).decode()
    out = DOCS / "img" / "hc" / ("open-diary-%s.webp" % number)
    out.write_bytes(base64.b64decode(page.evaluate(CUT, "data:image/webp;base64," + data)))
    print("drew", out.relative_to(ROOT))
    for old in out.parent.glob("open-diary-*.webp"):
        if old != out:
            old.unlink()


def draw_cards(items, opening, browser_path=""):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=browser_path or None)
        page = browser.new_page(viewport={"width": 1200, "height": 630})
        draw_opening(page, *opening)
        for e in items:
            size = 150 if len(e["title"]) <= 20 else 128 if len(e["title"]) <= 30 else 104
            card = CARD.format(docs=DOCS.as_uri(), image=(DOCS / e["image"]).as_uri() if e["image"] else "",
                               number=e["number"], title=html.escape(e["title"]), date=html.escape(e["date"]), size=size)
            tmp = DOCS / "diary" / (".card-%s.html" % e["number"])
            tmp.write_text(card, encoding="utf-8")
            try:
                page.goto(tmp.as_uri())
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(300)
                out = DOCS / "img" / "hc" / ("og-diary-%s.jpg" % e["number"])
                page.screenshot(path=str(out), type="jpeg", quality=88)
                print("drew", out.relative_to(ROOT))
                if e["cover"]:
                    tmp.write_text(THUMB.format(image=(DOCS / e["cover"]).as_uri()), encoding="utf-8")
                    page.set_viewport_size({"width": 640, "height": 360})
                    page.goto(tmp.as_uri())
                    page.wait_for_timeout(200)
                    out = DOCS / "img" / "hc" / ("thumb-diary-%s.jpg" % e["number"])
                    page.screenshot(path=str(out), type="jpeg", quality=80)
                    print("drew", out.relative_to(ROOT))
                    page.set_viewport_size({"width": 1200, "height": 630})
            finally:
                tmp.unlink()
        browser.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cards", action="store_true", help="also draw the preview cards")
    ap.add_argument("--browser", default="", help="path of the Chrome or Chromium to draw with (default: Playwright's own)")
    ap.add_argument("--check", action="store_true", help="change nothing; fail if a share page is missing or stale")
    args = ap.parse_args(argv)

    diary = (DOCS / "updates.html").read_text(encoding="utf-8")
    items = entries(diary)
    if not items:
        sys.exit("no entries found in docs/updates.html")
    wanted = {"index.html": INDEX}
    for e in items:
        wanted["%s.html" % e["number"]] = page_for(e)
    stale = []
    (DOCS / "diary").mkdir(exist_ok=True)
    for name, body in wanted.items():
        path = DOCS / "diary" / name
        if not path.is_file() or path.read_text(encoding="utf-8") != body:
            stale.append(name)
            if not args.check:
                path.write_text(body, encoding="utf-8")
                print("wrote", path.relative_to(ROOT))
    for e in items:
        for name in ["og-diary-%s.jpg" % e["number"]] + (["thumb-diary-%s.jpg" % e["number"]] if e["cover"] else []):
            if args.check and not (DOCS / "img" / "hc" / name).is_file():
                stale.append(name)
    if not opening_is_current(diary, max(items, key=lambda e: e["number"])):
        sys.exit("the opening of docs/updates.html (its picture and the link with id=\"latest\") does not show the newest entry")
    opening = OPEN.search(diary).groups()
    if args.check and not (DOCS / "img" / "hc" / ("open-diary-%s.webp" % opening[0])).is_file():
        stale.append("open-diary-%s.webp" % opening[0])
    if not front_is_current((DOCS / "index.html").read_text(encoding="utf-8"), items):
        sys.exit("the diary cards on docs/index.html do not show the newest three entries")
    if args.check:
        if stale:
            sys.exit("out of date: %s (run tools/diary/share.py --cards)" % ", ".join(stale))
        print("share pages up to date (%d entries)" % len(items))
        return
    if args.cards:
        draw_cards(items, opening, args.browser)


if __name__ == "__main__":
    main()
