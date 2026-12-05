"""Patch-notes blocks and release pages.

The <details class="release"> block markup lives here, and only here on the Python side:
release_sync.py writes the blocks into news.html (all) and index.html (newest five) through
render_block(); docs/js/site.js renders the same markup in the browser (releaseHTML) and the two
must stay identical apart from whitespace (tools/website/test_release_notes.py checks it).

Release pages: one page per version, release-<x-y-z>.html, built from the patch notes that
release_sync.py bakes into news.html. English only, like the patch notes themselves.

build.py calls:
  parse(news_html)                -> releases, newest first
  page_body(rel, rels, posts)     -> the <main> body of one release page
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
    count = sum(len(g["items"]) for s in sections for g in s["groups"])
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
        '<span class="latest">Latest</span>' if first else "", summary, when, changes(count), build, CHEV,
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


def page_body(rel, rels, posts, gh_repo):
    e = lambda t: htmlmod.escape(t, quote=True)
    i = [r["ver"] for r in rels].index(rel["ver"])
    newer = rels[i - 1] if i > 0 else None
    older = rels[i + 1] if i + 1 < len(rels) else None
    image, post = art(rel, rels, posts)
    count = sum(len(s["items"]) for s in rel["sections"])
    latest = i == 0
    actions = ['<a class="btn" href="download.html">Download the latest version</a>' if latest else
               '<a class="btn btn-ghost" href="%s">Download this version</a>' % e(rel["github"] or "%s/releases/tag/%s" % (gh_repo, rel["ver"]))]
    if post:
        actions.append('<a class="btn btn-ghost" href="devlog-%s.html">Read the devlog</a>' % post["slug"])
    actions.append('<a class="btn btn-ghost" href="news.html#%s">All patch notes</a>' % e(rel["id"]))
    glance = "\n".join(
        '      <li><a href="#%s"><b>%s</b><span>%d %s</span><p>%s</p></a></li>' % (
            "s-" + re.sub(r"[^a-z0-9]+", "-", strip(s["title"]).lower()).strip("-"), s["title"], len(s["items"]),
            "change" if len(s["items"]) == 1 else "changes", e(strip(s["items"][0])[:150].rsplit(" ", 1)[0] + ("…" if len(strip(s["items"][0])) > 150 else "")))
        for s in [x for x in rel["sections"] if x["items"]][:6])
    def lists(s):
        return "".join('%s<ul>\n%s\n    </ul>' % ("\n      <h3>%s</h3>" % g["label"] if g["label"] else "",
                                                   "\n".join("      <li>%s</li>" % it for it in g["items"]))
                       for g in s["groups"] if g["items"] or not g["label"]) or "<ul>\n\n    </ul>"
    notes = "\n".join(
        '    <section class="rel-sec" id="%s"%s><h2>%s</h2>%s</section>' % (
            "s-" + re.sub(r"[^a-z0-9]+", "-", strip(s["title"]).lower()).strip("-"),
            ' data-cat="%s"' % s["cat"] if s["cat"] else "", s["title"], lists(s))
        for s in rel["sections"])
    pager = []
    if older:
        pager.append('<a class="rel-prev" href="%s.html"><span>Previous release</span><b>%s</b></a>' % (older["page"], older["ver"]))
    if newer:
        pager.append('<a class="rel-next" href="%s.html"><span>Next release</span><b>%s</b></a>' % (newer["page"], newer["ver"]))
    body = f"""<section class="page-head rel-head">
  <div class="head-art" style="--art: url({image}.webp); --art-s: url({image}-640.webp)" aria-hidden="true"></div>
  <div class="wrap">
    <a class="pf-back" href="news.html">← Patch notes</a>
    <span class="eyebrow">Release{' · Latest' if latest else ''}{' · ' + rel['date'] if rel['date'] else ''}</span>
    <h1>TrueCombat: Platinum {rel["ver"].lstrip("v")}</h1>
    <p class="lede">{rel['summary']}</p>
    <p class="rel-facts"><span>{count} changes</span><span>{len(rel['sections'])} areas</span><span>{e(rel['meta'])}</span></p>
    <div class="hero-cta">{''.join(actions)}</div>
    {scanbadge.release_row(scanbadge.info(rel["ver"]))}
  </div>
</section>

<section class="band rel-glance">
  <div class="wrap">
    <h2 class="eyebrow">At a glance</h2>
    <ul class="rel-cards">
{glance}
    </ul>
  </div>
</section>

<section class="band band-alt rel-notes">
  <div class="wrap">
{notes}
    <aside class="post-sign rel-sign" aria-label="Team Terminus">
      <img src="img/team-terminus-horizontal.webp" alt="Team Terminus" width="900" height="257" loading="lazy">
      <div><span class="eyebrow">Released by Team Terminus</span><p>Built, tested and shipped by the studio behind TrueCombat: Platinum. Found a problem? Tell us on Discord.</p><a href="studio.html">Meet the team</a></div>
    </aside>
    <nav class="rel-pager" aria-label="Other releases">{''.join(pager)}</nav>
  </div>
</section>
"""
    title = "TrueCombat: Platinum %s · Release notes" % rel["ver"]
    desc = strip(rel["summary"]) or "Everything that changed in TrueCombat: Platinum %s." % rel["ver"]
    return title, desc, body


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
    count = sum(len(s["items"]) for s in rel["sections"])
    num = re.match(r"#(\d+)", rel["build"] or "")
    facts = ['<li>%s</li>' % changes(count), '<li><b>%d</b> %s</li>' % (len(rel["sections"]), "area" if len(rel["sections"]) == 1 else "areas")]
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
