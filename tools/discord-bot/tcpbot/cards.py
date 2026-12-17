"""Image cards and icon art, drawn with Pillow in the Hard Cover brand style.

Everything here is pure: data in, PNG bytes out. The cogs call these through
asyncio.to_thread so drawing never blocks the bot. Fonts and logos come from the
brand kit (fonts under the SIL Open Font License, see assets/fonts).
"""

from __future__ import annotations

import io
import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from . import text as T

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONTS = ASSETS / "fonts"



def _token(name: str, fallback: tuple[int, int, int]) -> tuple[int, int, int]:
    """A colour from assets/tokens.json, the brand palette."""
    try:
        import json
        value = json.loads((ASSETS / "tokens.json").read_text(encoding="utf-8"))[name].lstrip("#")
        return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    except (OSError, ValueError, KeyError, TypeError):
        return fallback


# Palette: the shared design tokens, with the bot's own extras (medals, card edges) below
INK = _token("bg", (11, 13, 16))
PANEL = _token("panel", (20, 24, 29))
PANEL_HI = _token("panel2", (32, 37, 44))
LINE = _token("line", (43, 50, 59))
TEXT = _token("fg", (250, 247, 238))
MUTED = _token("muted", (149, 155, 162))
RED = _token("red", (235, 16, 45))
AMBER = _token("amber", (217, 164, 65))
GREEN = _token("ok", (95, 185, 138))
FROST = _token("frost", (224, 228, 231))
GREY = (110, 118, 132)

TEAM_COLOURS = {"specops": FROST, "blue": FROST, "terrorists": RED, "red": RED}

# Rank marks are drawn here, one per rank tier (see rank_icon).


def insignia_key(level: int) -> str:
    """Emoji name of the rank mark for a player level."""
    return "rank_" + T.tier_for_level(level or 1)


def insignia(level: int, size: int = 128) -> Image.Image:
    pic = rank_icon(T.tier_for_level(level or 1))
    return pic if size == 128 else pic.resize((size, size), Image.LANCZOS)




# ================================================================ basics
@lru_cache(maxsize=64)
def font(kind: str, size: int, weight: int = 400) -> ImageFont.FreeTypeFont:
    """Barlow Condensed Bold for headlines, IBM Plex Sans for copy (bold from weight 600), DM Mono for labels."""
    name = {"head": "barlow-condensed-700.ttf",
            "body": "ibm-plex-sans-700.ttf" if weight >= 600 else "ibm-plex-sans-400.ttf",
            "mono": "dm-mono-400.ttf"}[kind]
    return ImageFont.truetype(str(FONTS / name), size)


def png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def _fit(text: str, f: ImageFont.FreeTypeFont, width: int) -> str:
    text = text or ""
    if f.getlength(text) <= width:
        return text
    while text and f.getlength(text + "…") > width:
        text = text[:-1]
    return text.rstrip() + "…"


def _tint(c, k: float):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def _mix(a, b, t: float):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _background(w: int, h: int, art: Path | None = None, dim: float = 0.28) -> Image.Image:
    """Dark panel, or the map's artwork dimmed and blurred behind the content."""
    img = Image.new("RGB", (w, h), INK)
    if not (art and art.is_file()):
        art, dim = BRAND / "contours-night.jpg", 0.55
        try:
            img = Image.blend(img, _cover(Image.open(art).convert("RGB"), w, h), dim)
        except OSError:
            pass
    elif art.is_file():
        try:
            pic = Image.open(art).convert("RGB")
            scale = max(w / pic.width, h / pic.height)
            pic = pic.resize((math.ceil(pic.width * scale), math.ceil(pic.height * scale)), Image.LANCZOS)
            left, top = (pic.width - w) // 2, (pic.height - h) // 2
            pic = pic.crop((left, top, left + w, top + h)).filter(ImageFilter.GaussianBlur(3))
            img = Image.blend(img, pic, dim)
        except OSError:
            pass
    # soft vertical shade so text always reads
    shade = Image.new("L", (1, h))
    for y in range(h):
        shade.putpixel((0, y), int(70 + 120 * (y / max(1, h - 1))))
    img.paste(Image.new("RGB", (w, h), INK), (0, 0), shade.resize((w, h)))
    return img


def _label(d: ImageDraw.ImageDraw, x: float, y: float, text: str, size: int = 15, fill=MUTED, right: bool = False):
    """A small mono label in capitals, letter-spaced as in the brand kit. With right, x is its right edge."""
    f, text = font("mono", size), text.upper()
    if right:
        x -= _spaced_len(text, f, 1.5)
    _spaced(d, x, y, text, f, fill, 1.5)


def _header(d: ImageDraw.ImageDraw, w: int, kicker: str, title: str, right: str = "") -> int:
    """Red rule and mono kicker, the title in capitals under it, a corner bracket, an optional note on the right."""
    d.rectangle((40, 44, 86, 46), fill=RED)
    _label(d, 100, 35, kicker, 17)
    f = font("head", 56)
    d.text((40, 58), _fit(title.upper(), f, w - 400), font=f, fill=TEXT)
    s, b = 26, 2                                    # corner bracket, top right
    d.rectangle((w - 24 - s, 24, w - 24, 24 + b), fill=LINE)
    d.rectangle((w - 24 - b, 24, w - 24, 24 + s), fill=LINE)
    if right:
        _label(d, w - 64, 78, right, 20, FROST, right=True)
    return 130


BRAND = ASSETS / "brand"
SITE_LABEL = "hardcovergame.com"


@lru_cache(maxsize=16)
def _brand_art(name: str, height: int) -> Image.Image | None:
    """A brand kit logo (assets/brand) scaled to a height, or None if the file is missing."""
    p = BRAND / name
    if not p.is_file():
        return None
    pic = Image.open(p).convert("RGBA")
    return pic.resize((max(1, round(pic.width * height / pic.height)), height), Image.LANCZOS)


def _footer(d: ImageDraw.ImageDraw, w: int, h: int, left: str = SITE_LABEL):
    """Wordmark on the left, studio and address on the right in mono."""
    d.line((40, h - 46, w - 40, h - 46), fill=LINE, width=1)
    img = getattr(d, "_image", None)
    mark = _brand_art("wordmark.png", 18)
    if mark is not None and img is not None:
        img.paste(mark, (40, h - 33), mark)
    else:
        d.text((40, h - 36), "HARD COVER", font=font("head", 22), fill=TEXT)
    f = font("mono", 15)
    label = "TEAM TERMINUS  /  " + left.upper()
    d.text((w - 40 - f.getlength(label), h - 32), label, font=f, fill=MUTED)


def map_art(site_root: str | None, mapname: str | None) -> Path | None:
    """The website's artwork for a map, read from the local copy of the site."""
    if not site_root or (mapname or "").lower() not in T.MAP_NAMES:
        return None
    label = T.map_label(mapname).lower()
    for rel in ("img/maps/%s-hd.webp" % label, "img/map-%s.webp" % label):
        p = Path(site_root) / rel
        if p.is_file():
            return p
    return None


# ================================================================ icons
# Flat marks in the brand style: ivory and signal red on ink plates, chamfered corners, the down chevron.
def _canvas(size: int = 128):
    img = Image.new("RGBA", (size * 4, size * 4), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img), size * 4


def _done(img: Image.Image, size: int = 128) -> Image.Image:
    return img.resize((size, size), Image.LANCZOS)


def _chevron(d, cx, y, w, h, thick, fill):
    """A down chevron: top edge at y, tip at y + h + thick."""
    d.polygon([(cx - w, y), (cx - w + thick * 1.15, y), (cx, y + h), (cx + w - thick * 1.15, y), (cx + w, y),
               (cx, y + h + thick)], fill=fill)


def _star(d, cx, cy, r, fill, points=5):
    pts = []
    for i in range(points * 2):
        a = math.pi / points * i - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def _plate(d, s, fill, edge=None, cut: float = 0.16, margin: float = 0.06):
    """A square plate with the top-right and bottom-left corners cut, as on the logo's letters."""
    def pts(m):
        c = s * cut
        return [(m, m), (s - m - c, m), (s - m, m + c), (s - m, s - m), (m + c, s - m), (m, s - m - c)]
    m = s * margin
    if edge is not None:
        d.polygon(pts(m), fill=edge)
        m += s * 0.045
    d.polygon(pts(m), fill=fill)


def _diamond(d, cx, cy, r, fill):
    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=fill)


RANK_MARKS = {"enlisted": 1, "nco": 2, "officer": 3, "general": 3}


def rank_icon(tier: str) -> Image.Image:
    """Rank mark per tier: one, two or three chevrons on an ink plate; generals carry a red centre chevron."""
    img, d, s = _canvas()
    _plate(d, s, PANEL, LINE)
    n = RANK_MARKS.get(tier, 1)
    cx, w, h, thick = s / 2, s * 0.27, s * 0.17, s * 0.075
    gap = s * 0.135
    top = s * 0.5 - (h + thick + gap * (n - 1)) / 2
    for i in range(n):
        col = RED if (tier == "general" and i == 1) else TEXT
        _chevron(d, cx, top + gap * i, w, h, thick, col)
    return _done(img)


def medal_icon(place: int) -> Image.Image:
    img, d, s = _canvas()
    fill, ink = {1: (RED, TEXT), 2: (FROST, INK), 3: (MUTED, INK)}.get(place, (GREY, INK))
    _plate(d, s, fill)
    f = ImageFont.truetype(str(FONTS / "barlow-condensed-700.ttf"), int(s * 0.74))
    d.text((s / 2, s * 0.53), str(place), font=f, fill=ink, anchor="mm")
    return _done(img)


def team_icon(team: str) -> Image.Image:
    """Team plate with the side's initial: frost for Special Operations, signal red for Insurgents."""
    key = {"blue": "specops", "red": "terrorists", "insurgents": "terrorists"}.get(team, team)
    img, d, s = _canvas()
    if key == "specops":
        fill, ink, letter = FROST, INK, "S"
    elif key == "terrorists":
        fill, ink, letter = RED, TEXT, "I"
    else:
        fill, ink, letter = GREY, INK, "?"
    _plate(d, s, fill)
    f = ImageFont.truetype(str(FONTS / "barlow-condensed-700.ttf"), int(s * 0.74))
    d.text((s / 2, s * 0.53), letter, font=f, fill=ink, anchor="mm")
    return _done(img)


def dot_icon(colour) -> Image.Image:
    """Status pip: a diamond, as on the logo's rule."""
    img, d, s = _canvas()
    _diamond(d, s / 2, s / 2, s * 0.40, _tint(colour, 0.38))
    _diamond(d, s / 2, s / 2, s * 0.27, colour)
    return _done(img)


def star_icon(colour=RED) -> Image.Image:
    img, d, s = _canvas()
    _plate(d, s, PANEL, LINE)
    _star(d, s / 2, s * 0.52, s * 0.32, colour)
    return _done(img)


EMOJI_PREFIX = "hc_"


def icon_set() -> dict[str, Image.Image]:
    """Every bot emoji, by name. Names are prefixed so they never clash with server emoji."""
    out = {EMOJI_PREFIX + "rank_" + k: rank_icon(k) for k in RANK_MARKS}
    out.update({EMOJI_PREFIX + "medal%d" % i: medal_icon(i) for i in (1, 2, 3)})
    out.update({EMOJI_PREFIX + "specops": team_icon("specops"), EMOJI_PREFIX + "insurgents": team_icon("terrorists")})
    out.update({EMOJI_PREFIX + "live": dot_icon(GREEN), EMOJI_PREFIX + "filling": dot_icon(AMBER),
                EMOJI_PREFIX + "empty": dot_icon(GREY), EMOJI_PREFIX + "offline": dot_icon(RED),
                EMOJI_PREFIX + "mvp": star_icon(RED)})
    return out


# ================================================================ cards
def _tier_badge(img: Image.Image, level: int, x: int, y: int, size: int):
    badge = insignia(level, size)
    img.paste(badge, (x, y), badge)


def _bar(d, x, y, w, h, share, colour, back=PANEL_HI):
    d.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=back)
    if share > 0:
        d.rounded_rectangle((x, y, x + max(h, int(w * min(1.0, share))), y + h), radius=h // 2, fill=colour)


def _stat(d, x, y, label, value, colour=TEXT, w=230):
    _label(d, x, y, label)
    d.text((x, y + 22), _fit(value, font("head", 40), w), font=font("head", 40), fill=colour)


def profile_card(p: dict, site_root: str | None = None) -> bytes:
    W, H = 1200, 630
    recent = p.get("recent") or []
    art = map_art(site_root, recent[0]["map"]) if recent else None
    img = _background(W, H, art, 0.22)
    d = ImageDraw.Draw(img)
    rank = p.get("rank") or {}
    pos = p.get("position")
    _header(d, W, "Player profile", T.clean(p.get("name"), 32) or "Unknown",
            ("Rank #%d" % pos) if pos else "Unranked")

    # rank block
    _tier_badge(img, rank.get("level") or 1, 40, 140, 120)
    d.text((180, 146), (rank.get("title") or "Recruit").upper(), font=font("head", 40), fill=TEXT)
    d.text((180, 192), "Level %d" % (rank.get("level") or 1), font=font("body", 22, 500), fill=MUTED)
    xp, lo, hi = rank.get("xp") or 0, rank.get("xpThis") or 0, rank.get("xpNext")
    share = 1.0 if not hi or hi <= lo else (xp - lo) / float(hi - lo)
    _bar(d, 180, 232, 560, 14, share, FROST)
    d.text((750, 226), ("%s / %s XP" % (T.num(xp), T.num(hi))) if hi else "%s XP · top rank" % T.num(xp),
           font=font("mono", 18), fill=MUTED)

    # headline stats
    matches = p.get("matches") or 0
    stats = [("Skill rating", T.num(p.get("rating")), TEXT),
             ("K/D", str(p.get("kd", 0)), TEXT),
             ("Win rate", T.pct(p.get("wins", 0), matches), TEXT),
             ("Headshots", T.pct(p.get("headshots", 0), p.get("kills", 0)), TEXT),
             ("Matches", T.num(matches), TEXT)]
    x = 40
    for label, value, colour in stats:
        _stat(d, x, 290, label, value, colour, 200)
        x += 228

    # weapons
    _label(d, 40, 386, "Weapons")
    weapons = [w for w in p.get("weapons") or [] if w.get("kills")][:4]
    top = max([w["kills"] for w in weapons] or [1])
    y = 414
    for wpn in weapons:
        d.text((40, y), _fit(wpn["name"], font("body", 22, 500), 200), font=font("body", 22, 500), fill=TEXT)
        _bar(d, 250, y + 9, 260, 10, wpn["kills"] / float(top), RED)
        d.text((524, y + 1), "%s" % T.num(wpn["kills"]), font=font("mono", 19), fill=MUTED)
        y += 38
    if not weapons:
        d.text((40, y), "No kills recorded yet", font=font("body", 22), fill=MUTED)

    # recent form
    _label(d, 640, 386, "Recent matches")
    y = 414
    for m in recent[:4]:
        won = m.get("won")
        d.polygon([(640, y), (670, y), (676, y + 6), (676, y + 28), (646, y + 28), (640, y + 22)],
                  fill=FROST if won else LINE)
        d.text((658, y + 14), "W" if won else "L", font=font("head", 24), fill=INK if won else MUTED, anchor="mm")
        d.text((690, y + 1), T.map_label(m.get("map")), font=font("body", 22, 500), fill=TEXT)
        d.text((860, y + 2), "%d-%d" % (m.get("kills", 0), m.get("deaths", 0)), font=font("mono", 19), fill=MUTED)
        ch = int(m.get("ratingChange") or 0)
        t = T.signed(ch)
        f = font("mono", 19)
        d.text((W - 40 - f.getlength(t), y + 2), t, font=f, fill=GREEN if ch > 0 else (RED if ch < 0 else MUTED))
        y += 38
    if not recent:
        d.text((640, y), "No ranked matches yet", font=font("body", 22), fill=MUTED)
    _footer(d, W, H)
    return png(img)


def leaderboard_card(board: dict, sort: str = "rating", period: str = "all") -> bytes:
    players = (board.get("players") or [])[:10]
    W = 1200
    H = 200 + 56 * max(1, len(players)) + 60
    img = _background(W, H)
    d = ImageDraw.Draw(img)
    label = T.SORT_LABELS.get(sort, "Skill rating")
    _header(d, W, "Leaderboard" + ("  /  last 30 days" if period == "30d" else ""), label,
            "%s matches" % T.num(board.get("matches")) if board.get("matches") else "")
    y = 140
    cols = [(40, "#"), (120, "PLAYER"), (640, "RANK"), (960, label.split(" ")[0].upper())]
    for x, t in cols:
        _label(d, x, y, t)
    y += 34

    def value(p):
        return {"rating": T.num(p["rating"]), "xp": T.num(p["rank"]["xp"]), "kills": T.num(p["kills"]),
                "kd": "%.2f" % p["kd"], "headshots": T.num(p["headshots"]), "wins": T.num(p["wins"])}.get(sort, "")

    if not players:
        d.text((40, y + 6), "Nobody has qualified yet. Finish a ranked match to get on the board.",
               font=font("body", 24), fill=MUTED)
    for i, p in enumerate(players):
        if i % 2 == 0:
            d.rectangle((30, y - 6, W - 30, y + 46), fill=PANEL)
        place = p.get("position") or i + 1
        if place <= 3:
            m = medal_icon(place).resize((40, 40), Image.LANCZOS)
            img.paste(m, (36, y - 1), m)
        else:
            d.text((44, y), str(place), font=font("head", 32), fill=MUTED)
        d.text((120, y), _fit(T.clean(p["name"], 32), font("head", 32), 500), font=font("head", 32), fill=TEXT)
        _tier_badge(img, p["rank"].get("level") or 1, 640, y, 36)
        d.text((686, y + 4), _fit(p["rank"]["title"], font("body", 22, 500), 260), font=font("body", 22, 500), fill=TEXT)
        v = value(p)
        f = font("head", 32)
        d.text((W - 60 - f.getlength(v), y), v, font=f, fill=TEXT)
        y += 56
    _footer(d, W, H)
    return png(img)


def match_card(row: dict, detail: dict | None, site_root: str | None = None) -> bytes:
    m = detail or row
    players = (detail or {}).get("players") or []
    teams: dict[str, list[dict]] = {}
    for p in players:
        teams.setdefault(p.get("team") or "", []).append(p)
    winner = m.get("winner")
    order = sorted(teams, key=lambda t: (t != winner, t))[:2] or ["specops", "terrorists"]
    rows = max([min(8, len(teams.get(t, []))) for t in order] or [0])
    W, H = 1200, 300 + 44 * max(rows, 1) + 120
    img = _background(W, H, map_art(site_root, m.get("map")), 0.35)
    d = ImageDraw.Draw(img)
    sub = "  /  ".join(x for x in (m.get("mode"), "%d rounds" % m["rounds"] if m.get("rounds") else "",
                                 T.duration(m["duration"]) if m.get("duration") else "") if x)
    _header(d, W, "Match report" + ("  /  " + sub if sub else ""), T.map_label(m.get("map")))

    # scoreline
    score = (detail or {}).get("score") or {}
    names = {t: _team_name(t) for t in order}
    cx = W // 2
    left, right = (order + ["", ""])[:2]
    fs = font("head", 84)
    a, b = str(score.get(left, "")), str(score.get(right, ""))
    if a and b:
        d.text((cx - 40 - fs.getlength(a), 118), a, font=fs, fill=TEAM_COLOURS.get(left, TEXT))
        d.text((cx - 10, 130), "–", font=font("head", 60), fill=MUTED)
        d.text((cx + 40, 118), b, font=fs, fill=TEAM_COLOURS.get(right, TEXT))
    fh = font("head", 34)
    for t, x, align in ((left, cx - 150, "r"), (right, cx + 150, "l")):
        if not t:
            continue
        label = names[t].upper()
        tx = x - fh.getlength(label) if align == "r" else x
        d.text((tx, 150), label, font=fh, fill=TEXT)
        icon = team_icon(t).resize((56, 56), Image.LANCZOS)
        ix = int(tx - 70) if align == "r" else int(tx + fh.getlength(label) + 14)
        img.paste(icon, (ix, 143), icon)
        if t == winner:
            _label(d, x, 196, "Winner", 15, RED, right=align == "r")

    # team tables
    y0 = 250
    best = max(players, key=lambda p: (p.get("xp") or 0, p["kills"])) if players else None
    for i, t in enumerate(order):
        x0 = 40 if i == 0 else cx + 20
        wcol = cx - 60
        col = TEAM_COLOURS.get(t, GREY)
        d.rectangle((x0, y0, x0 + wcol, y0 + 4), fill=col)
        _label(d, x0, y0 + 14, "Player", 14)
        for lx, lab in ((x0 + wcol - 190, "K-D"), (x0 + wcol - 70, "Rating")):
            _label(d, lx, y0 + 14, lab, 14)
        y = y0 + 40
        for p in sorted(teams.get(t, []), key=lambda p: (-p["kills"], p["deaths"]))[:8]:
            star = best is not None and p is best
            nm = _fit(T.clean(p["name"], 24), font("body", 24, 500), wcol - 250)
            d.text((x0, y), nm, font=font("body", 24, 500), fill=TEXT)
            if star:
                s = star_icon().resize((24, 24), Image.LANCZOS)
                img.paste(s, (int(x0 + font("body", 24, 500).getlength(nm) + 8), y + 5), s)
            d.text((x0 + wcol - 190, y + 2), "%d-%d" % (p["kills"], p["deaths"]), font=font("mono", 21), fill=TEXT)
            ch = int(p.get("ratingChange") or 0)
            d.text((x0 + wcol - 70, y + 2), T.signed(ch), font=font("mono", 21),
                   fill=GREEN if ch > 0 else (RED if ch < 0 else MUTED))
            y += 44
    if not players:
        d.text((40, y0 + 40), "The full scoreboard isn't available for this match.", font=font("body", 24), fill=MUTED)
    if best:
        bits = ["%d kills" % best["kills"]]
        if best.get("headshots"):
            bits.append("%d headshots" % best["headshots"])
        if best.get("topWeapon"):
            bits.append(best["topWeapon"])
        y = H - 100
        s = star_icon().resize((30, 30), Image.LANCZOS)
        img.paste(s, (40, y + 2), s)
        _label(d, 80, y, "Player of the match", 14)
        d.text((80, y + 20), "%s · %s" % (T.clean(best["name"], 32), ", ".join(bits)), font=font("body", 22, 500),
               fill=TEXT)
    _footer(d, W, H)
    return png(img)


def _team_name(key: str) -> str:
    return {"specops": "Special Operations", "terrorists": "Insurgents", "red": "Red", "blue": "Blue"}.get(
        (key or "").lower(), (key or "Team").title())


def banner(site_root: str | None = None) -> bytes:
    """The bot's profile banner: the brand kit's Discord profile banner, as shipped."""
    return (BRAND / "profile-banner.png").read_bytes()


# ================================================================ release briefing banner
STEEL = _token("steel", (149, 155, 162))
INK_DEEP = _token("ink", (11, 13, 16))


def jpeg(img: Image.Image, quality: int = 90) -> bytes:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
    return buf.getvalue()


def _spaced(d: ImageDraw.ImageDraw, x: float, y: float, text: str, f, fill, tracking: float = 0.0,
            anchor: str = "la") -> float:
    """Text with letter spacing (Pillow has none); returns the end x."""
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill, anchor=anchor)
        x += f.getlength(ch) + tracking
    return x


def _spaced_len(text: str, f, tracking: float = 0.0) -> float:
    return sum(f.getlength(ch) + tracking for ch in text) - (tracking if text else 0)


def _cover(pic: Image.Image, w: int, h: int, focus_x: float = 0.5, focus_y: float = 0.5) -> Image.Image:
    scale = max(w / pic.width, h / pic.height)
    pic = pic.resize((math.ceil(pic.width * scale), math.ceil(pic.height * scale)), Image.LANCZOS)
    left = int((pic.width - w) * focus_x)
    top = int((pic.height - h) * focus_y)
    return pic.crop((left, top, left + w, top + h))


def _wrap_title(title: str, width: int, sizes=(142, 124, 108, 94, 82, 72)) -> tuple[list[str], ImageFont.FreeTypeFont, int]:
    words = title.upper().split()
    for size in sizes:
        f = font("head", size)
        track = size * 0.03
        lines, line = [], ""
        for w in words:
            cand = (line + " " + w).strip()
            if _spaced_len(cand, f, track) <= width or not line:
                line = cand
            else:
                lines.append(line)
                line = w
        lines.append(line)
        if len(lines) <= 2 and all(_spaced_len(l, f, track) <= width for l in lines):
            return lines, f, size
    f = font("head", sizes[-1])
    return [_fit(l, f, width) for l in lines[:2]], f, sizes[-1]


def release_banner(version: str, title: str = "", chips: list[str] | None = None,
                   art: Path | None = None) -> bytes:
    """The Briefing post's banner, 1600x640 (shown about 600 wide): artwork on the right (contour lines
    when the release has none), wordmark, kicker, the update's title (or its version) and the headline
    features on the left."""
    W, H = 1600, 640
    img = Image.new("RGB", (W, H), INK)
    if not (art and Path(art).is_file()):
        art = BRAND / "contours-night.jpg"
    try:
        pic = _cover(Image.open(art).convert("RGB"), W, H, 0.62, 0.5)
        img = Image.blend(img, pic, 0.92)
    except OSError:
        pass
    # left-to-right and bottom shades so the text always reads
    ramp = [(0.0, 0.96), (0.30, 0.86), (0.62, 0.25), (0.80, 0.0), (1.0, 0.0)]
    row = Image.new("L", (W, 1))
    for x in range(W):
        t = x / (W - 1)
        for (a, va), (b, vb) in zip(ramp, ramp[1:]):
            if a <= t <= b:
                row.putpixel((x, 0), int(255 * (va + (vb - va) * (t - a) / (b - a))))
                break
    col = Image.new("L", (1, H))
    for y in range(H):
        t = (y - H * 0.6) / (H * 0.4)
        col.putpixel((0, y), int(255 * 0.7 * max(0.0, min(1.0, t))))
    mask = ImageChops.lighter(row.resize((W, H)), col.resize((W, H)))
    img.paste(Image.new("RGB", (W, H), INK_DEEP), (0, 0), mask)
    d = ImageDraw.Draw(img)

    wm_path = BRAND / "wordmark.png"
    if wm_path.is_file():
        wm = Image.open(wm_path).convert("RGBA")
        wm = wm.resize((300, round(wm.height * 300 / wm.width)), Image.LANCZOS)
        img.paste(wm, (72, 64), wm)
    else:
        d.text((72, 64), "HARD COVER", font=font("head", 48), fill=TEXT)

    if title:
        lines, f, size = _wrap_title(title, 820)
        step = int(size * 0.9)
        first = 540 - step * (len(lines) - 1)      # baselines; the last line sits just above the chips
    else:
        f, size, lines, first = font("head", 230), 230, [], 540
    cap = -f.getbbox("H", anchor="ls")[1]
    y = first
    for line in lines:
        _spaced(d, 68, y, line, f, (255, 255, 255), size * 0.03, "ls")
        y += step
    if not title:
        head, _, last = version.rpartition(".")
        x = _spaced(d, 66, first, head, f, (255, 255, 255), 2, "ls")
        x = _spaced(d, x, first, ".", f, RED, 2, "ls")
        _spaced(d, x, first, last, f, (255, 255, 255), 2, "ls")

    mono = font("mono", 24, 500)
    kb = first - cap - 34                           # kicker baseline, just above the title
    d.rectangle((72, kb - 10, 118, kb - 8), fill=RED)
    kicker = ("Update %s  /  Patch notes" % version) if title else "Hard Cover  /  Patch notes"
    _spaced(d, 134, kb, kicker.upper(), mono, STEEL, 2.0, "ls")

    if chips:
        body = font("body", 24)
        d.text((72, 592), _fit("  ·  ".join(chips), body, 960), font=body, fill=MUTED, anchor="ls")

    # red hairline fading out to the right, HUD corner brackets, address
    for x in range(int(W * 0.7)):
        a = 1.0 - x / (W * 0.7)
        d.line((x, H - 3, x, H), fill=_mix(INK_DEEP, RED, a))
    b, s = 2, 34
    edge = _mix(INK_DEEP, TEXT, 0.6)
    d.rectangle((W - 40 - s, 40, W - 40, 40 + b), fill=edge)
    d.rectangle((W - 40 - b, 40, W - 40, 40 + s), fill=edge)
    d.rectangle((W - 40 - s, H - 40 - b, W - 40, H - 40), fill=edge)
    d.rectangle((W - 40 - b, H - 40 - s, W - 40, H - 40), fill=edge)
    small = font("mono", 18)
    _spaced(d, W - 92 - _spaced_len(SITE_LABEL, small, 1.5), H - 64, SITE_LABEL, small, edge, 1.5)
    return jpeg(img)
