"""Patch-notes blocks and release pages.

The <details class="release"> block markup lives here, and only here on the Python side:
release_sync.py writes the blocks into news.html (all) and index.html (newest five) through
render_block(); docs/js/site.js renders the same markup in the browser (releaseHTML) and the two
must stay identical apart from whitespace (tools/website/test_release_notes.py checks it).

Release pages: one page per version, release-<x-y-z>.html, built from the patch notes that
release_sync.py bakes into news.html. English only, like the patch notes themselves.

build.py calls:
  parse(news_html)                -> releases, newest first
  page_body(rel, rels, posts)     -> title, description, body and share image of one release page
  link_blocks(lang, html)         -> adds a "Release page" link inside every patch-notes block on a page
  spotlight(lang, rels, posts)    -> the "Latest update" card at the top of the news page
"""
import html as htmlmod
import re

import scanbadge

MEDIA = ["hero-village-rooftop", "hero-stadtrand-canal", "map-railhouse", "hero-railhouse-south", "map-northport",
         "hero-village-contact", "map-snow", "map-delta", "map-stadtrand", "hero-village-rooftop", "hero-snow-warehouse"]

LINK = {"en": "Release page", "nl": "Releasepagina", "de": "Release-Seite", "fr": "Page de la version", "pl": "Strona wydania"}

BLOCK = re.compile(r'<details class="release" id="([^"]+)" data-ver="([^"]+)"[^>]*>(.*?)</details>', re.S)
ANY_BLOCK = re.compile(r'<details class="release"(?: id="([^"]+)")? data-ver="([^"]+)"[^>]*>(.*?)</details>', re.S)   # with or without an id
SECTION = re.compile(r'<section(?: data-cat="([a-z]+)")?><h3>(.*?)</h3>(.*?)</section>', re.S)
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
CHEV = ' <svg class="chev" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>'
# English labels baked into the pages; nl.py and i18n/<code>.py translate them as whole spans,
# and site.js carries the same words as relMajor, relPatch, chg1 and chgN.
KIND = {"major": "Major update", "patch": "Patch"}


def slug(ver):
    """v0.35.0 -> release-0-35-0"""
    return "release-" + ver.lstrip("v").replace(".", "-")


def strip(s):
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def kind(ver):
    """x.y.0 is a major update (a feature drop bumps the minor version), x.y.z a patch."""
    m = re.match(r"^v?\d+\.\d+\.(\d+)", ver or "")
    return "patch" if m and int(m.group(1)) else "major"


def category(title):
    """'fixes' or 'known' for the sections the page styles apart, else ''. Takes the plain title."""
    t = title.strip().lower()
    if t.startswith("known issue"):
        return "known"
    if t in ("fixes", "bug fixes", "hotfix", "hotfixes") or t.endswith(" fixes"):
        return "fixes"
    return ""


def changes(n):
    return "<b>%d</b> %s" % (n, "change" if n == 1 else "changes")


def notes_no(build):
    """The public part of the build line: the patch notes number ("#77"). The build name after it
    ("0.41.1-sandbox47") is internal and is never shown."""
    m = re.search(r"#\d+", strip(build or ""))
    return m.group(0) if m else ""


def counted(sections):
    """Sections whose items count as changes: everything but Known issues."""
    return [s for s in sections if (s.get("cat") or category(strip(s["title"]))) != "known"]


def iso_date(text):
    """'4 Dec 2026' -> '2026-12-04' ('' when the text holds no such date)."""
    m = re.search(r"(\d{1,2}) ([A-Z][a-z]{2}) (\d{4})", text or "")
    if not m or m.group(2) not in MONTHS:
        return ""
    return "%s-%02d-%02d" % (m.group(3), MONTHS.index(m.group(2)) + 1, int(m.group(1)))


def render_block(ver, summary, date_iso, date_text, build, sections, first, github=None, anchor=True):
    """One <details class="release"> block. summary, build and the section titles, labels and items
    are HTML already; sections = [{"title", "groups": [{"label", "items"}]}]. anchor=False leaves out
    the id, as on the two hand-written blocks from before GitHub Releases, which have no release page."""
    e = lambda t: htmlmod.escape(t, quote=True)
    count = sum(len(g["items"]) for s in sections for g in s["groups"] if category(strip(s["title"])) != "known")
    secs = []
    for s in sections:
        cat = category(strip(s["title"]))
        n = sum(len(g["items"]) for g in s["groups"])
        parts = []
        for g in s["groups"]:
            if not g["items"] and g.get("label"):
                continue
            head = "\n            <h4>%s</h4>" % g["label"] if g.get("label") else ""
            parts.append('%s<ul>\n%s\n          </ul>' % (head, "\n".join("            <li>%s</li>" % i for i in g["items"])))
        secs.append('          <section%s><h3>%s<span class="n" aria-hidden="true">%d</span></h3>%s</section>' % (
            ' data-cat="%s"' % cat if cat else "", s["title"], n, "".join(parts) or "<ul>\n\n          </ul>"))
    gh = '\n          <p class="rel-link"><a href="%s">GitHub ↗</a></p>' % e(github) if github else ""
    when = '<time datetime="%s">%s</time>' % (date_iso, date_text) if date_iso else ""
    return ('      <details class="release"%s data-ver="%s" data-type="%s"%s>\n'
            '        <summary><span class="ver">%s<span class="kind">%s</span>%s</span><span class="sum">%s</span>'
            '<span class="meta">%s<span class="cnt">%s</span><span class="bid">%s</span>%s</span></summary>\n'
            '        <div class="body">\n%s%s\n        </div>\n      </details>') % (
        ' id="%s"' % e(ver) if anchor else "", e(ver), kind(ver), " open" if first else "", e(ver), KIND[kind(ver)],
        '<span class="latest">Latest</span>' if first else "", summary, when, changes(count), notes_no(build), CHEV,
        "\n".join(secs), gh)


def _groups(body):
    """The labelled lists of one section: [{"label", "items"}] from '<h4>..</h4><ul>..</ul>' runs."""
    out = []
    for g in re.finditer(r"(?:<h4>(.*?)</h4>\s*)?<ul>(.*?)</ul>", body, re.S):
        out.append({"label": g.group(1).strip() if g.group(1) else None,
                    "items": [i.strip() for i in re.findall(r"<li>(.*?)</li>", g.group(2), re.S)]})
    return out


def parse_block(m):
    """One BLOCK match -> the release as build.py and page_body() use it. Reads the current markup
    and the one before it (a summary meta of '#76 · build · 4 Dec 2026', sections without counts)."""
    inner = m.group(3)
    summ = re.search(r'<span class="sum">(.*?)</span>', inner, re.S)
    bid = re.search(r'<span class="bid">(.*?)</span>', inner, re.S)
    when = re.search(r'<time datetime="([^"]*)">(.*?)</time>', inner, re.S)
    if bid:
        build = strip(bid.group(1))
        date = strip(when.group(2)) if when else ""
        meta_t = " · ".join(x for x in (build, date) if x)
    else:
        meta = re.search(r'<span class="meta">(.*?)<svg', inner, re.S)
        meta_t = strip(meta.group(1)) if meta else ""
        d = re.search(r"(\d{1,2} [A-Z][a-z]{2} \d{4})", meta_t)
        date = d.group(1) if d else ""
        build = re.sub(r"\s*·\s*" + re.escape(date) + r"$", "", meta_t) if date else meta_t
    sections = []
    for s in SECTION.finditer(inner):
        title = re.sub(r'<span class="n"[^>]*>.*?</span>', "", s.group(2)).strip()
        groups = _groups(s.group(3))
        sections.append({"title": title, "cat": s.group(1) or category(strip(title)), "groups": groups,
                         "items": [i for g in groups for i in g["items"]]})
    gh = re.search(r'<p class="rel-link"><a href="([^"]+)"', inner)
    return {"ver": m.group(2), "id": m.group(1), "summary": summ.group(1).strip() if summ else "",
            "meta": meta_t, "build": build, "date": date, "iso": (when.group(1) if when else "") or iso_date(date),
            "sections": sections, "github": htmlmod.unescape(gh.group(1)) if gh else None, "page": slug(m.group(2))}


def parse(news):
    return [r for r in (parse_block(m) for m in BLOCK.finditer(news)) if r["sections"]]


def upgrade(block):
    """A kept block (a version GitHub no longer lists) in the current markup, closed and without the
    Latest badge. Running it twice changes nothing."""
    m = ANY_BLOCK.search(block)
    if not m:
        return block
    r = parse_block(m)
    if not r["sections"]:
        return block
    return render_block(r["ver"], r["summary"], r["iso"], r["date"], htmlmod.escape(r["build"], quote=False),
                        r["sections"], False, r["github"], anchor=m.group(1) is not None)


def art(rel, rels, posts):
    """The release's image: the devlog post written for that version, else a screenshot by position."""
    v = rel["ver"].lstrip("v")
    for p in posts:
        if p.get("version", "").strip() == v:
            return p["image"].replace(".webp", ""), p
    i = [r["ver"] for r in rels].index(rel["ver"])
    return "img/" + MEDIA[i % len(MEDIA)], None


# Area icons: 24px line icons, picked from the area title (first match wins), drawn in currentColor.
ICONS = [
    ("known", r"^known issue", '<path d="M12 3 2 20h20L12 3z"/><path d="M12 10v4M12 17.2v.1"/>'),
    ("fixes", r"fix|hotfix|stabilit", '<path d="M14.5 6.5a4 4 0 0 0-5.2 5.2L4 17l3 3 5.3-5.3a4 4 0 0 0 5.2-5.2l-2.6 2.6-2.4-.6-.6-2.4z"/>'),
    ("perf", r"performance|frame|speed", '<path d="M4 16a8 8 0 1 1 16 0"/><path d="M12 16l4.5-5"/><circle cx="12" cy="16" r="1.4"/>'),
    ("sound", r"sound|audio|voice", '<path d="M4 10v4h4l5 4V6L8 10H4z"/><path d="M16.5 8.5a5 5 0 0 1 0 7M19 6a8.5 8.5 0 0 1 0 12"/>'),
    ("launch", r"launcher|install|update|storage", '<path d="M12 4v11M7.5 10.5 12 15l4.5-4.5"/><path d="M4 17v3h16v-3"/>'),
    ("ui", r"hud|interface|menu|deploy|kill feed|minimap|look|screen|ui\b", '<rect x="3" y="4" width="18" height="16" rx="1.5"/><path d="M3 9h18M9 9v11"/>'),
    ("sky", r"sky|weather", '<path d="M7 18h10a4 4 0 0 0 .6-8 6 6 0 0 0-11.4 1.6A3.3 3.3 0 0 0 7 18z"/>'),
    ("night", r"time of day|darkness|night", '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>'),
    ("water", r"surface|water|wet", '<path d="M12 3s6 6.6 6 11a6 6 0 0 1-12 0c0-4.4 6-11 6-11z"/>'),
    ("leaf", r"foliage|tree|grass", '<path d="M5 19C5 10 11 5 20 4c-1 9-6 15-15 15z"/><path d="M5 19 13 11"/>'),
    ("burst", r"particle|smoke|destruct|decal|effects", '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M5.6 5.6l2.8 2.8M15.6 15.6l2.8 2.8M5.6 18.4l2.8-2.8M15.6 8.4l2.8-2.8"/>'),
    ("eye", r"image quality|anti-alias|sharp", '<path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>'),
    ("gfx", r"graphic|visual|light|shadow|sky|weather|image|surface|particle|smoke|foliage|destruct|directx|ultra|darkness|physics", '<circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9 7 7M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/>'),
    ("maps", r"\bmaps?\b|lockgate", '<path d="M3 6.5 9 4l6 2.5L21 4v13.5L15 20l-6-2.5L3 20z"/><path d="M9 4v13.5M15 6.5V20"/>'),
    ("combat", r"weapon|aim|gun|combat|firefight|recoil|grenade|ballistic|ammo|friendly fire|kill cam|bomb", '<circle cx="12" cy="12" r="7"/><path d="M12 2v5M12 17v5M2 12h5M17 12h5"/>'),
    ("bots", r"\bbots?\b", '<rect x="5" y="8" width="14" height="11" rx="2"/><path d="M12 4v4M9 13h.01M15 13h.01M9.5 16.5h5"/>'),
    ("match", r"matchmak", '<circle cx="8" cy="8" r="3"/><circle cx="16" cy="16" r="3"/><path d="M10.5 10.5l3 3M16 5v6M13 8h6"/>'),
    ("net", r"server|online|netcode|multiplayer|hit reg", '<rect x="4" y="4" width="16" height="6" rx="1"/><rect x="4" y="14" width="16" height="6" rx="1"/><path d="M8 7h.01M8 17h.01"/>'),
    ("secure", r"security|anti-cheat", '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6l-8-3z"/><path d="m9 12 2 2 4-4"/>'),
    ("move", r"movement|doors|lean", '<path d="M5 12h14M13 6l6 6-6 6"/>'),
    ("people", r"player|account|name|identity|communit|feedback|studio|clan|rank|season|report", '<circle cx="9" cy="8" r="3.2"/><path d="M3 20a6 6 0 0 1 12 0"/><path d="M16 5.2a3 3 0 0 1 0 5.6M18 14.2a6 6 0 0 1 3 5.8"/>'),
    ("modes", r"mode|match|cqb|competitive|gameplay|ping|quality of life", '<path d="M5 21V4M5 4h11l-2 4 2 4H5"/>'),
    ("new", r"new|original|feature|behind the scenes|also", '<path d="M12 3l2.2 5.6L20 9.5l-4.5 3.9L17 19l-5-3-5 3 1.5-5.6L4 9.5l5.8-.9z"/>'),
]
ICON_DEFAULT = '<path d="M12 3 21 12 12 21 3 12z"/>'


def icon(title):
    t = strip(title).lower()
    path = next((p for _, rx, p in ICONS if re.search(rx, t)), ICON_DEFAULT)
    return ('<svg class="rp-ico" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"'
            ' stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>' % path)


def area_ids(sections):
    """One anchor per area: s-<title>, with -2, -3 when a release has two areas of the same name."""
    seen, out = {}, []
    for s in sections:
        base = "s-" + (re.sub(r"[^a-z0-9]+", "-", strip(s["title"]).lower()).strip("-") or "area")
        seen[base] = seen.get(base, 0) + 1
        out.append(base if seen[base] == 1 else "%s-%d" % (base, seen[base]))
    return out


def cut(text, n):
    """Plain text cut to n characters at a word boundary, with an ellipsis when it was cut."""
    t = strip(text)
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(",.;:") + "…"


def page_body(rel, rels, posts, gh_repo):
    """One release page. Returns (title, description, body html, share image file name in img/)."""
    e = lambda t: htmlmod.escape(t, quote=True)
    i = [r["ver"] for r in rels].index(rel["ver"])
    newer = rels[i - 1] if i > 0 else None
    older = rels[i + 1] if i + 1 < len(rels) else None
    image, post = art(rel, rels, posts)
    latest = i == 0
    num = rel["ver"].lstrip("v")
    k = kind(rel["ver"])
    secs = rel["sections"]
    ids = area_ids(secs)
    cats = [s.get("cat") or category(strip(s["title"])) for s in secs]
    areas = counted(secs)
    count = sum(len(s["items"]) for s in areas)
    fixes = sum(len(s["items"]) for s, c in zip(secs, cats) if c == "fixes")
    known = sum(len(s["items"]) for s, c in zip(secs, cats) if c == "known")
    notes = notes_no(rel["build"])
    gh = rel["github"] or "%s/releases/tag/%s" % (gh_repo, rel["ver"])

    # hero
    cta = ['<a class="btn btn-play" href="download.html">Download the latest version</a>' if latest else
           '<a class="btn btn-play" href="%s">Download %s on GitHub</a>' % (e(gh), e(rel["ver"]))]
    cta.append('<a class="btn btn-ghost" href="devlog-%s.html">Read the devlog</a>' % post["slug"] if post else
               '<a class="btn btn-ghost" href="news.html#%s">All patch notes</a>' % e(rel["id"]))
    when = '<time datetime="%s">%s</time>' % (rel["iso"], rel["date"]) if rel["iso"] else ""
    tags = ['<span class="kind">%s</span>' % KIND[k]] + (['<span class="latest">Latest</span>'] if latest else []) + \
           ([when] if when else []) + (['<span class="rp-no">Patch notes %s</span>' % notes] if notes else [])

    # stats (a tile with nothing to count is left out)
    tiles = [(count, "change" if count == 1 else "changes"), (len(areas), "area" if len(areas) == 1 else "areas"),
             (fixes, "fix" if fixes == 1 else "fixes"), (known, "known issue" if known == 1 else "known issues")]
    stats = "".join('<div%s><dt>%s</dt><dd>%d</dd></div>' % (' class="is-known"' if lbl.startswith("known") else "", lbl, n)
                    for n, lbl in tiles if n)

    # contents rail
    toc = "\n".join('          <li><a href="#%s"%s>%s<span>%s</span><b>%d</b></a></li>' % (
        sid, ' data-cat="%s"' % c if c else "", icon(s["title"]), s["title"], len(s["items"]))
        for s, sid, c in zip(secs, ids, cats))

    # the notes
    def lists(s):
        return "".join('%s\n      <ul>\n%s\n      </ul>' % ("\n      <h3>%s</h3>" % g["label"] if g["label"] else "",
                                                       "\n".join("        <li>%s</li>" % it for it in g["items"]))
                       for g in s["groups"] if g["items"] or not g["label"]) or "<ul>\n      </ul>"
    body_secs = "\n".join(
        '    <section class="rp-sec" id="%s"%s>\n      <h2>%s<span class="rp-t">%s</span><span class="rp-n">%d</span>'
        '<a class="rp-anchor" href="#%s" aria-label="Link to %s">#</a></h2>%s\n    </section>' % (
            sid, ' data-cat="%s"' % c if c else "", icon(s["title"]), s["title"], len(s["items"]), sid, e(strip(s["title"])), lists(s))
        for s, sid, c in zip(secs, ids, cats))

    # download and verify
    scan = scanbadge.release_row(scanbadge.info(rel["ver"]))
    get = ('<a class="btn btn-play" href="download.html">Download the latest version</a>' if latest else
           '<a class="btn btn-play" href="%s">Download %s</a>' % (e(gh), e(rel["ver"])))
    get_note = ("The launcher installs this update for you. A clean install starts from the download page."
                if latest else "Older versions stay on GitHub for testing and server hosts. To play online, use the latest version.")

    gh_link = '<a class="rp-gh" href="%s">Release on GitHub ↗</a>' % e(gh) if latest else ""   # older versions: the button is the GitHub link

    # previous / next
    def card(r, cls, label):
        im, _ = art(r, rels, posts)
        t = '<time datetime="%s">%s</time>' % (r["iso"], r["date"]) if r["iso"] else ""
        return ('<a class="rp-pg %s" href="%s.html" data-type="%s"><img src="%s-640.webp" alt="" width="640" height="360" loading="lazy" decoding="async">'
                '<span class="rp-pg-txt"><span class="rp-pg-k">%s</span><b>%s</b><span class="rp-pg-m"><span class="kind">%s</span>%s</span>'
                '<span class="rp-pg-s">%s</span></span></a>') % (
            cls, r["page"], kind(r["ver"]), im, label, e(r["ver"]), KIND[kind(r["ver"])], t, e(cut(r["summary"], 110)))
    pager = "".join(([card(older, "rp-prev", "Previous release")] if older else []) +
                    ([card(newer, "rp-next", "Next release")] if newer else []))

    body = f"""<section class="rp-hero" data-type="{k}">
  <img class="rp-art" src="{image}-640.webp" srcset="{image}-640.webp 640w, {image}.webp 1280w" sizes="100vw" width="1280" height="720" alt="" fetchpriority="high" decoding="async">
  <div class="wrap rp-hero-in">
    <a class="back" href="news.html">Patch notes</a>
    <p class="rp-tags">{"".join(tags)}</p>
    <h1><span class="rp-game">TrueCombat: Platinum</span> <span class="rp-num">{num}</span></h1>
    <p class="lede">{rel['summary']}</p>
    <div class="hero-cta">{''.join(cta)}</div>
  </div>
</section>

<section class="rp-stats-band" aria-label="This release in numbers">
  <div class="wrap"><dl class="rp-stats">{stats}</dl></div>
</section>

<section class="band rp-body">
  <div class="wrap rp-layout">
    <aside class="rp-rail">
      <nav class="rp-toc" aria-label="In this release">
        <p class="rp-toc-h">In this release</p>
        <ol>
{toc}
        </ol>
      </nav>
      <button type="button" class="btn btn-ghost rp-share" data-share hidden>Copy link to this release</button>
    </aside>
    <div class="rp-main">
{body_secs}
    <section class="rp-get" aria-labelledby="rp-get-h">
      <div class="rp-get-txt"><h2 id="rp-get-h">Download and verify</h2><p>{get_note}</p></div>
      <div class="rp-get-act">{get}{gh_link}</div>
      {scan}
    </section>
    <aside class="post-sign rel-sign" aria-label="Team Terminus">
      <img src="img/team-terminus-horizontal.webp" alt="Team Terminus" width="900" height="257" loading="lazy">
      <div><span class="eyebrow">Released by Team Terminus</span><p>Built, tested and shipped by the studio behind TrueCombat: Platinum. Found a problem? Tell us on Discord.</p><a href="studio.html">Meet the team</a></div>
    </aside>
    <nav class="rp-pager" aria-label="Other releases">{pager}</nav>
    </div>
  </div>
</section>
"""
    title = "TrueCombat: Platinum %s · Release notes" % rel["ver"]
    desc = strip(rel["summary"]) or "Everything that changed in TrueCombat: Platinum %s." % rel["ver"]
    share = "og-devlog-%s.jpg" % post["slug"] if post else "og-news.jpg"
    return title, desc, body, share


def link_blocks(lang, html, up=""):
    """Adds (or refreshes) a link to the release page at the end of every patch-notes block."""
    html = re.sub(r'\n?[ \t]*<p class="rel-page">.*?</p>', "", html)

    def one(m):
        block = m.group(0)
        link = '\n          <p class="rel-page"><a href="%s%s.html">%s →</a></p>' % (up, slug(m.group(2)), LINK.get(lang, LINK["en"]))
        return re.sub(r"(\n\s*</div>\s*</details>)$", lambda x: link + x.group(1), block, count=1)
    return BLOCK.sub(one, html)


def spotlight(lang, rels, posts):
    """The "Latest update" card in the news page header, between <!--rel-spot--> markers. English
    text: build.py translates the page afterwards (nl.py, i18n/<code>.py). Release pages are English
    only and sit in the site root, so a translated page links one folder up."""
    up = "" if lang == "en" else "../"
    if not rels:
        return "<!--rel-spot--><!--/rel-spot-->"
    rel = rels[0]
    image, post = art(rel, rels, posts)
    areas = counted(rel["sections"])
    count = sum(len(s["items"]) for s in areas)
    num = re.search(r"#(\d+)", rel["build"] or "")
    facts = ['<li>%s</li>' % changes(count), '<li><b>%d</b> %s</li>' % (len(areas), "area" if len(areas) == 1 else "areas")]
    if num:
        facts.append('<li>Patch notes <b>#%s</b></li>' % num.group(1))
    cta = ['<a class="btn" href="%s%s.html">Read the full notes</a>' % (up, rel["page"])]
    if post:
        cta.append('<a class="btn btn-ghost" href="devlog-%s.html">Read the devlog</a>' % post["slug"])
    cta.append('<a class="btn btn-ghost" href="download.html">Download</a>')
    when = '<time datetime="%s">%s</time>' % (rel["iso"], rel["date"]) if rel["iso"] else ""
    return f"""<!--rel-spot-->
    <article class="rn-spot" data-type="{kind(rel["ver"])}" aria-labelledby="rn-spot-h">
      <img class="rn-spot-art" src="{image}-640.webp" srcset="{image}-640.webp 640w, {image}.webp 1280w" sizes="(min-width: 1000px) 460px, 100vw" width="640" height="360" alt="" decoding="async">
      <div class="rn-spot-body">
        <p class="rn-spot-k"><span class="rn-spot-eye">Latest update</span><span class="kind">{KIND[kind(rel["ver"])]}</span></p>
        <h2 id="rn-spot-h"><small>TrueCombat: Platinum</small> {rel["ver"].lstrip("v")}</h2>
        <p class="rn-spot-when">{when}</p>
        <p class="rn-spot-sum">{rel["summary"]}</p>
        <ul class="rn-spot-facts">{"".join(facts)}</ul>
        <div class="rn-spot-cta">{"".join(cta)}</div>
      </div>
    </article>
<!--/rel-spot-->"""
