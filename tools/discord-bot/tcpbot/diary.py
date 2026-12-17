"""The dev diary on Discord: every entry on the website's updates page becomes one framed card.

The page is read from the local copy of the site, so nothing is fetched. Each entry is an
<article class="entry" id="001"> with a date, a read time, topic tags, a title, an opening paragraph
and, optionally, pictures, a strip of numbers, a pull quote and a "next entry" line. The card shows
those and links to the entry; the full text stays on the website.
"""

from __future__ import annotations

import datetime as dt
import html
import re
from pathlib import Path

ENTRY = re.compile(r"<article\b([^>]*)>(.*?)</article>", re.S)
ENTRY_CLASS = re.compile(r'\bclass="[^"]*\bentry\b[^"]*"')
ENTRY_ID = re.compile(r'\bid="([A-Za-z0-9_-]{1,32})"')


def _text(fragment: str) -> str:
    """HTML to one line of plain text."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


MD_SPECIAL = re.compile(r"([\\*_~|`])")


def _esc(text: str) -> str:
    """Plain text that Discord shows as written: no stray bold, italics, strike-through or spoilers."""
    return MD_SPECIAL.sub(r"\\\1", text)


def _md(fragment: str) -> str:
    """HTML to one line of Discord markdown: bold and italics kept, anything else that markdown would read escaped."""
    marked = re.sub(r"</?(?:b|strong)\b[^>]*>", "\x01", fragment or "")
    marked = re.sub(r"</?(?:em|i)\b[^>]*>", "\x02", marked)
    text = _esc(_text(marked))
    text = re.sub("\x01(\\s*)\x01", r"\1", text).replace("\x01", "**")
    text = re.sub("\x02(\\s*)\x02", r"\1", text).replace("\x02", "*")
    text = re.sub(r"^(?=[#>-])", r"\\", text)                 # a paragraph must not turn into a heading, quote or list
    return re.sub(r"^(\d+)\.(?=\s)", r"\1\\.", text)


def _excerpt(body: str, want: int = 300, most: int = 750) -> list[str]:
    """The opening paragraphs, whole, until there is enough to read: at least ``want`` characters, at most ``most``."""
    out, size = [], 0
    for cls, inner in re.findall(r'<p(?=[\s>])(?:\s+class="([^"]*)")?[^>]*>(.*?)</p>', body, re.S):
        if cls and "first" not in cls.split():
            continue
        para = _md(inner)
        if not para:
            continue
        if len(para) > most:                                    # clipped as plain text, so no bold is cut in half
            para = _clip(_esc(_text(inner)), most)
        if out and size + len(para) > most:
            break
        out.append(para)
        size += len(para)
        if size >= want:
            break
    return out


def _first(pattern: str, body: str) -> str:
    m = re.search(pattern, body, re.S)
    return m.group(1) if m else ""


def _absolute(site: str, src: str) -> str:
    if src.startswith(("https://", "http://")):
        return src
    return "%s/%s" % (site.rstrip("/"), src.lstrip("./"))


def parse(page: str, site: str, path: str = "updates") -> list[dict]:
    """Entries on the updates page, newest first, as the page lists them."""
    out = []
    for m in ENTRY.finditer(page or ""):
        key, body = ENTRY_ID.search(m.group(1)), m.group(2)
        title = _text(_first(r"<h2[^>]*>(.*?)</h2>", body))
        if key is None or not ENTRY_CLASS.search(m.group(1)) or not title:
            continue
        key = key.group(1)
        date = _first(r'<time[^>]*\bdatetime="(\d{4}-\d{2}-\d{2})"', body)
        nums = []
        for li in re.findall(r"<li>(.*?)</li>", _first(r'<ul class="nums"[^>]*>(.*?)</ul>', body), re.S):
            value = _text(_first(r"<b>(.*?)</b>", li)).replace(" ", "")
            label = _text(re.sub(r"<b>.*?</b>", "", li, flags=re.S))
            if value and label:
                nums.append((value, label))
        images = [(_absolute(site, src), html.unescape(alt)) for src, alt in
                  re.findall(r'<figure>.*?<img[^>]*\bsrc="([^"]+)"[^>]*\balt="([^"]*)"', body, re.S)]
        portrait = _first(r'<p class="sig"[^>]*>\s*<img[^>]*\bsrc="([^"]+)"', body)
        out.append({
            "id": key,
            "title": title,
            "date": date,
            "minutes": int(_first(r"(\d+) min read", body) or 0),
            "tags": [_text(t) for t in re.findall(r"<li>(.*?)</li>", _first(r'<ul class="tags"[^>]*>(.*?)</ul>', body),
                                                  re.S)],
            "lead": _text(_first(r'<p class="first"[^>]*>(.*?)</p>', body)) or _text(_first(r"<p>(.*?)</p>", body)),
            "excerpt": _excerpt(body),
            "nums": nums[:4],
            "nums_title": _text(_first(r'<ul class="nums"[^>]*\baria-label="([^"]*)"', body)),
            "quote": _text(_first(r"<blockquote[^>]*>(.*?)</blockquote>", body)),
            "next": _text(_first(r'<p class="next"[^>]*>(.*?)</p>', body)),
            "next_md": _md(_first(r'<p class="next"[^>]*>(.*?)</p>', body)),
            "author": _text(_first(r'<p class="sig"[^>]*>.*?<b>(.*?)</b>', body)),
            "role": _text(_first(r'<p class="sig"[^>]*>.*?</b>(.*?)</span>', body)),
            "portrait": _absolute(site, portrait) if portrait else "",
            "images": images[:2],
            "url": "%s/%s#%s" % (site.rstrip("/"), path, key),
        })
    return out


def load(site_root: str, site: str, page: str = "updates.html") -> list[dict]:
    """Entries from the local copy of the site; an empty list when the page isn't there."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.html", page or ""):
        return []
    try:
        text = (Path(site_root) / page).read_text(encoding="utf-8", errors="replace")[:600000]
    except OSError:
        return []
    return parse(text, site, page[:-5])


def _date(value: str) -> str:
    try:
        d = dt.date.fromisoformat(value)
    except ValueError:
        return ""
    return "%d %s %d" % (d.day, d.strftime("%B"), d.year)


def _clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def layout(entry: dict, ping: str = "", notify=None):
    """The card: picture, title and opening paragraphs, the pull quote, the numbers, who wrote it, buttons.
    ``ping`` is a role mention shown above the card, ``notify`` an optional button (the opt-in toggle)."""
    import discord

    from .embeds import RED

    ui = discord.ui
    parts: list = []
    if entry["images"]:
        src, alt = entry["images"][0]
        parts.append(ui.MediaGallery(discord.MediaGalleryItem(src, description=_clip(alt, 250) or None)))
    facts = [x for x in (_date(entry["date"]), "%d min read" % entry["minutes"] if entry["minutes"] else "",
                         ", ".join(_esc(_clip(t, 30)) for t in entry["tags"][:5])) if x]
    head = "-# DEV DIARY  \u00b7  ENTRY %s\n# %s" % (entry["id"], _esc(_clip(entry["title"], 200)))
    if facts:
        head += "\n-# %s" % "  \u00b7  ".join(facts)
    parts.append(ui.TextDisplay(head))
    paras = entry.get("excerpt") or ([_esc(entry["lead"])] if entry["lead"] else [])
    if paras:
        parts.append(ui.TextDisplay(_clip("\n\n".join(paras), 900)))
    if entry["quote"]:
        quote = _esc(_clip(entry["quote"], 400))
        parts.append(ui.TextDisplay("> ### \u201c%s\u201d" % quote if len(quote) <= 90 else "> *%s*" % quote))
    if entry["nums"]:
        nums = ["**%s** %s" % (_esc(_clip(v, 12)), _esc(_clip(label, 40).lower())) for v, label in entry["nums"]]
        title = (entry.get("nums_title") or "In numbers").upper()
        parts.append(ui.Separator(spacing=discord.SeparatorSpacing.large))
        parts.append(ui.TextDisplay("-# %s\n%s" % (_esc(_clip(title, 60)), "\n".join(
            "\u2003\u00b7\u2003".join(nums[i:i + 2]) for i in range(0, len(nums), 2)))))
    parts.append(ui.Separator(spacing=discord.SeparatorSpacing.large))
    by = "**%s**" % _esc(_clip(entry["author"] or "Team Terminus", 80))
    if entry["role"]:
        by += "\n-# %s" % _esc(_clip(entry["role"], 80))
    nxt = entry.get("next_md") or ""
    if len(nxt) > 200 or not nxt:                               # too long to clip safely, or no markdown version
        nxt = _esc(_clip(entry["next"], 200)) if entry["next"] else ""
    if nxt:
        by += "\n\n\u25b8 %s" % nxt
    if entry["portrait"]:
        parts.append(ui.Section(ui.TextDisplay(by), accessory=ui.Thumbnail(entry["portrait"],
                                                                         description=entry["author"] or None)))
    else:
        parts.append(ui.TextDisplay(by))
    row = [ui.Button(label="Read the full entry", url=entry["url"])]
    if notify is not None:
        row.append(notify)
    parts.append(ui.ActionRow(*row))
    v = ui.LayoutView(timeout=None)
    if ping:
        v.add_item(ui.TextDisplay(ping))
    v.add_item(ui.Container(*parts, accent_colour=RED))
    return v
