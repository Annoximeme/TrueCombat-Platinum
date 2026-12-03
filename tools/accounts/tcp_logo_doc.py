"""Clan logo documents (TCPLOGO1): the strict check and the SVG the server draws from them (accounts 1.7.0).

A logo made in the website editor is stored as a small JSON document, never as markup from the browser. check()
accepts only known keys with values in range, ids that exist in the named library version, and text that passes the
clan-name filter; anything else is refused, not dropped. svg() writes the picture from the checked document using
only library paths. The website editor (logo-editor.js) draws with the same rules in the same order, so what a clan
designs is what staff approve.

Document, version 1 (every key optional unless marked; defaults in brackets):
  {v: 1 (required), lib: library version (required), layers: [layer] (1..32, bottom first), groups: [group] (..8)}
  group  {id (required), name [""], hidden [false], opacity [1]}
  layer  {id (required), kind (required): shape | icon | text | line, name [""], group [null], hidden [false],
          locked [false], clip [false]: clipped by the layer below, x [256], y [256], sx [1], sy [1], rot [0],
          skx [0], sky [0], opacity [1], blend [normal], repeat [null], fx [{}],
          shape/icon: ref (required), fill [solid white], stroke [none]
          text: text (required), font (required), size [96], spacing [0], arc [0], fill, stroke
          line: line {type: straight | arc | zigzag, len [256], bend [90], teeth [8], amp [24]}, stroke (w >= 1), cap}
  fill   {type: solid, c, a} | {type: linear, angle, stops} | {type: radial, cx, cy, r, stops}
         | {type: pattern, ref, scale, rot, c1, c2, c3} | {type: none};  stops: [[pos 0..1, "#rrggbb", alpha]] x 2..4
  stroke {w 0..48, c, a, align: center | inside | outside, join: round | miter | bevel}
  repeat {mode: mirror, axis: x | y} | {mode: radial, n: 2..12}
  fx     {shadow: {dx, dy, blur, c, a}, glow: {blur, c, a}, inner: {dx, dy, blur, c, a}, bevel: {depth, angle, a}}
Shapes and icons are drawn in a 512 box centred on (x, y); text and lines are centred on (x, y)."""
import json
import math
import re

DOC_MAX = 64 * 1024
MAX_LAYERS = 32
MAX_GROUPS = 8
MAX_TEXT_LAYERS = 6
TEXT_MAX = 24
NAME_MAX = 24
KINDS = ("shape", "icon", "text", "line")
BLENDS = ("normal", "multiply", "screen", "overlay")
ALIGNS = ("center", "inside", "outside")
JOINS = ("round", "miter", "bevel")
CAPS = ("round", "butt", "square")
LINE_TYPES = ("straight", "arc", "zigzag")
ID_RE = re.compile(r"[a-z0-9]{1,12}")
COLOUR_RE = re.compile(r"#[0-9a-fA-F]{6}")


class LogoError(ValueError):
    """A document that cannot be accepted; the message is safe to show the clan."""


# ---------------------------------------------------------------- the library
class Library:
    """One logo-lib-N.json: the ids a document may use and the paths they draw."""

    def __init__(self, data: dict):
        self.v = int(data["v"])
        self.shapes, self.icons, self.patterns, self.fonts = data["shapes"], data["icons"], data["patterns"], data["fonts"]
        self._local = {}

    @classmethod
    def load(cls, path: str) -> "Library":
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f))

    def local_path(self, kind: str, ref: str) -> tuple[str, str]:
        """A shape's or icon's path moved so the centre of its 512 box is at 0 0, and its fill rule."""
        key = (kind, ref)
        if key not in self._local:
            e = (self.shapes if kind == "shape" else self.icons)[ref]
            self._local[key] = (shift_path(e["d"], -256.0, -256.0), e.get("rule", "nonzero"))
        return self._local[key]


# ---------------------------------------------------------------- numbers
def num(v: float) -> str:
    """Up to three decimals, no trailing zeros, never "-0" or an exponent."""
    s = ("%.3f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}


def shift_path(d: str, dx: float, dy: float) -> str:
    """A library path moved by (dx, dy). Library paths are absolute with explicit commands (the builder writes them
    that way), so every coordinate pair moves and arc radii, angles and flags stay."""
    out, i, cmd = [], 0, None
    while i < len(d):
        c = d[i]
        if c.isalpha():
            cmd = c
            if cmd not in ARGS:
                raise ValueError("library path is not absolute: " + d[:40])
            out.append(cmd)
            i += 1
            k, vals = ARGS[cmd], []
            while len(vals) < k:
                while i < len(d) and d[i] in " ,":
                    i += 1
                m = NUMBER.match(d, i)
                if not m:
                    raise ValueError("bad library path")
                vals.append(float(m.group(0)))
                i = m.end()
            if cmd == "A":
                vals[5] += dx
                vals[6] += dy
            elif cmd == "H":
                vals[0] += dx
            elif cmd == "V":
                vals[0] += dy
            else:
                for j in range(0, k, 2):
                    vals[j] += dx
                    vals[j + 1] += dy
            out.append(" ".join(num(v) if not (cmd == "A" and j in (3, 4)) else str(int(v)) for j, v in enumerate(vals)))
            continue
        if c in " ,":
            i += 1
            continue
        raise ValueError("library path has implicit repeats: " + d[:40])
    return "".join(out)


def affine_path(d: str, m: tuple) -> str:
    """A glyph outline (absolute M, L, Q, C and Z only) through the matrix (a, b, c, d, e, f)."""
    a, b, c, dd, e, f = m
    out, i = [], 0
    while i < len(d):
        ch = d[i]
        if ch in "MLQCZ":
            out.append(ch)
            i += 1
            k, vals = ARGS[ch], []
            while len(vals) < k:
                while i < len(d) and d[i] in " ,":
                    i += 1
                mt = NUMBER.match(d, i)
                if not mt:
                    raise ValueError("bad glyph outline")
                vals.append(float(mt.group(0)))
                i = mt.end()
            pts = []
            for j in range(0, k, 2):
                x, y = vals[j], vals[j + 1]
                pts += [num(a * x + c * y + e), num(b * x + dd * y + f)]
            out.append(" ".join(pts))
        elif ch in " ,":
            i += 1
        else:
            raise ValueError("glyph outline uses " + ch)
    return "".join(out)


# ---------------------------------------------------------------- the check
def _keys(obj, allowed: set, where: str) -> dict:
    if not isinstance(obj, dict):
        raise LogoError("%s is not an object." % where)
    extra = set(obj) - allowed
    if extra:
        raise LogoError("%s has an unknown setting: %s." % (where, sorted(extra)[0][:24]))
    return obj


def _num(obj: dict, key: str, lo: float, hi: float, default: float, where: str) -> float:
    if key not in obj:
        return default
    v = obj[key]
    try:
        ok = not isinstance(v, bool) and isinstance(v, (int, float)) and math.isfinite(v)
    except OverflowError:                       # an integer too large for a float
        ok = False
    if not ok:
        raise LogoError("%s: %s must be a number." % (where, key))
    if not lo <= v <= hi:
        raise LogoError("%s: %s must be between %s and %s." % (where, key, num(lo), num(hi)))
    return round(float(v), 3)


def _int(obj: dict, key: str, lo: int, hi: int, default: int, where: str) -> int:
    v = _num(obj, key, lo, hi, default, where)
    if v != int(v):
        raise LogoError("%s: %s must be a whole number." % (where, key))
    return int(v)


def _bool(obj: dict, key: str, where: str) -> bool:
    v = obj.get(key, False)
    if not isinstance(v, bool):
        raise LogoError("%s: %s must be true or false." % (where, key))
    return v


def _choice(obj: dict, key: str, options: tuple, where: str) -> str:
    v = obj.get(key, options[0])
    if v not in options:
        raise LogoError("%s: %s must be one of %s." % (where, key, ", ".join(options)))
    return v


def _colour(obj: dict, key: str, default: str, where: str) -> str:
    v = obj.get(key, default)
    if not isinstance(v, str) or not COLOUR_RE.fullmatch(v):
        raise LogoError("%s: %s must be a colour like #1a2b3c." % (where, key))
    return v.lower()


def _label(obj: dict, key: str, where: str) -> str:
    v = obj.get(key, "")
    if not isinstance(v, str) or len(v) > NAME_MAX:
        raise LogoError("%s: %s must be text of at most %d characters." % (where, key, NAME_MAX))
    return re.sub(r"[\x00-\x1f\x7f<>&\"']", "", v).strip()


def _stops(obj: dict, where: str) -> list:
    stops = obj.get("stops")
    if not isinstance(stops, list) or not 2 <= len(stops) <= 4:
        raise LogoError("%s: a gradient needs 2 to 4 colour stops." % where)
    out, last = [], -1.0
    for s in stops:
        if not isinstance(s, list) or len(s) != 3:
            raise LogoError("%s: a stop is [position, colour, opacity]." % where)
        pos = _num({"p": s[0]}, "p", 0, 1, 0, where)
        if pos < last:
            raise LogoError("%s: gradient stops must be in order." % where)
        last = pos
        out.append([pos, _colour({"c": s[1]}, "c", "", where), _num({"a": s[2]}, "a", 0, 1, 1, where)])
    return out


def _fill(obj, lib: Library, where: str) -> dict:
    if obj is None:
        return {"type": "solid", "c": "#ffffff", "a": 1.0}
    where += " fill"
    t = _keys(obj, {"type", "c", "a", "angle", "stops", "cx", "cy", "r", "ref", "scale", "rot", "c1", "c2", "c3"}, where)
    kind = _choice(t, "type", ("solid", "linear", "radial", "pattern", "none"), where)
    allowed = {"solid": {"type", "c", "a"}, "linear": {"type", "angle", "stops"}, "radial": {"type", "cx", "cy", "r", "stops"},
               "pattern": {"type", "ref", "scale", "rot", "c1", "c2", "c3"}, "none": {"type"}}[kind]
    _keys(t, allowed, where)
    if kind == "solid":
        return {"type": "solid", "c": _colour(t, "c", "#ffffff", where), "a": _num(t, "a", 0, 1, 1, where)}
    if kind == "linear":
        return {"type": "linear", "angle": _num(t, "angle", -360, 360, 90, where), "stops": _stops(t, where)}
    if kind == "radial":
        return {"type": "radial", "cx": _num(t, "cx", 0, 1, 0.5, where), "cy": _num(t, "cy", 0, 1, 0.5, where),
                "r": _num(t, "r", 0.05, 1.5, 0.5, where), "stops": _stops(t, where)}
    if kind == "pattern":
        ref = t.get("ref")
        if not isinstance(ref, str) or ref not in lib.patterns:
            raise LogoError("%s: that pattern is not in the library." % where)
        return {"type": "pattern", "ref": ref, "scale": _num(t, "scale", 0.25, 8, 1, where), "rot": _num(t, "rot", -360, 360, 0, where),
                "c1": _colour(t, "c1", "#4f5b3a", where), "c2": _colour(t, "c2", "#2b3320", where),
                "c3": _colour(t, "c3", "#a59a6a", where)}
    return {"type": "none"}


def _stroke(obj, where: str, need: bool = False) -> dict:
    where += " outline"
    if obj is None:
        if need:
            raise LogoError("%s: a line needs a width." % where)
        return {"w": 0.0, "c": "#000000", "a": 1.0, "align": "center", "join": "round"}
    t = _keys(obj, {"w", "c", "a", "align", "join"}, where)
    w = _num(t, "w", 1 if need else 0, 48, 1 if need else 0, where)
    return {"w": w, "c": _colour(t, "c", "#000000", where), "a": _num(t, "a", 0, 1, 1, where),
            "align": _choice(t, "align", ALIGNS, where), "join": _choice(t, "join", JOINS, where)}


def _fx(obj, where: str) -> dict:
    where += " effects"
    t = _keys(obj or {}, {"shadow", "glow", "inner", "bevel"}, where)
    out = {}
    if t.get("shadow") is not None:
        s = _keys(t["shadow"], {"dx", "dy", "blur", "c", "a"}, where + " shadow")
        out["shadow"] = {"dx": _num(s, "dx", -64, 64, 6, where), "dy": _num(s, "dy", -64, 64, 6, where),
                         "blur": _num(s, "blur", 0, 64, 8, where), "c": _colour(s, "c", "#000000", where),
                         "a": _num(s, "a", 0, 1, 0.6, where)}
    if t.get("glow") is not None:
        s = _keys(t["glow"], {"blur", "c", "a"}, where + " glow")
        out["glow"] = {"blur": _num(s, "blur", 1, 64, 12, where), "c": _colour(s, "c", "#ffffff", where),
                       "a": _num(s, "a", 0, 1, 0.8, where)}
    if t.get("inner") is not None:
        s = _keys(t["inner"], {"dx", "dy", "blur", "c", "a"}, where + " inner shadow")
        out["inner"] = {"dx": _num(s, "dx", -64, 64, 3, where), "dy": _num(s, "dy", -64, 64, 3, where),
                        "blur": _num(s, "blur", 0, 64, 6, where), "c": _colour(s, "c", "#000000", where),
                        "a": _num(s, "a", 0, 1, 0.5, where)}
    if t.get("bevel") is not None:
        s = _keys(t["bevel"], {"depth", "angle", "a"}, where + " bevel")
        out["bevel"] = {"depth": _num(s, "depth", 1, 32, 6, where), "angle": _num(s, "angle", -360, 360, 135, where),
                        "a": _num(s, "a", 0, 1, 0.6, where)}
    return out


def _repeat(obj, where: str):
    if obj is None:
        return None
    t = _keys(obj, {"mode", "axis", "n"}, where + " repeat")
    mode = _choice(t, "mode", ("mirror", "radial"), where)
    if mode == "mirror":
        _keys(t, {"mode", "axis"}, where + " repeat")
        return {"mode": "mirror", "axis": _choice(t, "axis", ("x", "y"), where)}
    _keys(t, {"mode", "n"}, where + " repeat")
    return {"mode": "radial", "n": _int(t, "n", 2, 12, 4, where)}


def check(doc, libs: dict, text_problem=None, raw_size: int = 0) -> dict:
    """The document in its complete, normal form, or LogoError. libs maps library versions to Library;
    text_problem(text) returns why a text is not allowed, or None."""
    if raw_size > DOC_MAX:
        raise LogoError("The logo is too large to save.")
    d = _keys(doc, {"v", "lib", "layers", "groups"}, "The logo")
    if d.get("v") != 1:
        raise LogoError("This logo was made with a newer editor. Reload the page.")
    lib = libs.get(d.get("lib")) if isinstance(d.get("lib"), int) and not isinstance(d.get("lib"), bool) else None
    if lib is None:
        raise LogoError("This logo uses a library version we do not have. Reload the page.")
    groups_in = d.get("groups", [])
    layers_in = d.get("layers")
    if not isinstance(groups_in, list) or len(groups_in) > MAX_GROUPS:
        raise LogoError("A logo has at most %d groups." % MAX_GROUPS)
    if not isinstance(layers_in, list) or not 1 <= len(layers_in) <= MAX_LAYERS:
        raise LogoError("A logo has 1 to %d layers." % MAX_LAYERS)
    groups, gids = [], set()
    for i, g in enumerate(groups_in):
        where = "Group %d" % (i + 1)
        g = _keys(g, {"id", "name", "hidden", "opacity"}, where)
        gid = g.get("id")
        if not isinstance(gid, str) or not ID_RE.fullmatch(gid) or gid in gids:
            raise LogoError("%s needs its own short id." % where)
        gids.add(gid)
        groups.append({"id": gid, "name": _label(g, "name", where), "hidden": _bool(g, "hidden", where),
                       "opacity": _num(g, "opacity", 0, 1, 1, where)})
    layers, ids, texts = [], set(), []
    for i, ly in enumerate(layers_in):
        where = "Layer %d" % (i + 1)
        ly = _keys(ly, {"id", "kind", "name", "group", "hidden", "locked", "clip", "x", "y", "sx", "sy", "rot", "skx", "sky",
                        "opacity", "blend", "repeat", "fx", "ref", "fill", "stroke", "text", "font", "size", "spacing",
                        "arc", "line", "cap"}, where)
        lid = ly.get("id")
        if not isinstance(lid, str) or not ID_RE.fullmatch(lid) or lid in ids:
            raise LogoError("%s needs its own short id." % where)
        ids.add(lid)
        kind = ly.get("kind")
        if kind not in KINDS:
            raise LogoError("%s: unknown layer kind." % where)
        group = ly.get("group")
        if group is not None and (not isinstance(group, str) or group not in gids):
            raise LogoError("%s belongs to a group that does not exist." % where)
        out = {"id": lid, "kind": kind, "name": _label(ly, "name", where), "group": group,
               "hidden": _bool(ly, "hidden", where), "locked": _bool(ly, "locked", where), "clip": _bool(ly, "clip", where),
               "x": _num(ly, "x", -512, 1024, 256, where), "y": _num(ly, "y", -512, 1024, 256, where),
               "sx": _num(ly, "sx", -16, 16, 1, where), "sy": _num(ly, "sy", -16, 16, 1, where),
               "rot": _num(ly, "rot", -360, 360, 0, where), "skx": _num(ly, "skx", -60, 60, 0, where),
               "sky": _num(ly, "sky", -60, 60, 0, where), "opacity": _num(ly, "opacity", 0, 1, 1, where),
               "blend": _choice(ly, "blend", BLENDS, where), "repeat": _repeat(ly.get("repeat"), where),
               "fx": _fx(ly.get("fx"), where)}
        if abs(out["sx"]) < 0.01 or abs(out["sy"]) < 0.01:
            raise LogoError("%s is scaled down to nothing." % where)
        own = {"shape": {"ref", "fill", "stroke"}, "icon": {"ref", "fill", "stroke"},
               "text": {"text", "font", "size", "spacing", "arc", "fill", "stroke"}, "line": {"line", "stroke", "cap"}}[kind]
        stray = set(ly) & ({"ref", "fill", "stroke", "text", "font", "size", "spacing", "arc", "line", "cap"} - own)
        if stray:
            raise LogoError("%s: %s does not apply to this kind of layer." % (where, sorted(stray)[0]))
        if kind in ("shape", "icon"):
            ref = ly.get("ref")
            table = lib.shapes if kind == "shape" else lib.icons
            if not isinstance(ref, str) or ref not in table:
                raise LogoError("%s: that %s is not in the library." % (where, kind))
            out.update(ref=ref, fill=_fill(ly.get("fill"), lib, where), stroke=_stroke(ly.get("stroke"), where))
        elif kind == "text":
            font = ly.get("font")
            if not isinstance(font, str) or font not in lib.fonts:
                raise LogoError("%s: that font is not in the library." % where)
            text = ly.get("text")
            if not isinstance(text, str):
                raise LogoError("%s: the text is missing." % where)
            text = re.sub(r"\s+", " ", text).strip()
            if not 1 <= len(text) <= TEXT_MAX:
                raise LogoError("%s: text is 1 to %d characters." % (where, TEXT_MAX))
            glyphs = lib.fonts[font]["g"]
            bad = [ch for ch in text if ch not in glyphs]
            if bad:
                raise LogoError("%s: the font has no \"%s\"." % (where, bad[0] if bad[0].isprintable() else "?"))
            texts.append(text)
            out.update(text=text, font=font, size=_num(ly, "size", 8, 512, 96, where),
                       spacing=_num(ly, "spacing", -20, 100, 0, where), arc=_num(ly, "arc", -360, 360, 0, where),
                       fill=_fill(ly.get("fill"), lib, where), stroke=_stroke(ly.get("stroke"), where))
        else:
            ln = _keys(ly.get("line") or {}, {"type", "len", "bend", "teeth", "amp"}, where + " line")
            out.update(line={"type": _choice(ln, "type", LINE_TYPES, where), "len": _num(ln, "len", 8, 1024, 256, where),
                             "bend": _num(ln, "bend", -300, 300, 90, where), "teeth": _int(ln, "teeth", 2, 40, 8, where),
                             "amp": _num(ln, "amp", 2, 128, 24, where)},
                       stroke=_stroke(ly.get("stroke"), where, need=True), cap=_choice(ly, "cap", CAPS, where))
            if out["stroke"]["align"] != "center":
                raise LogoError("%s: a line's outline is always centred." % where)
        if out["clip"]:
            if i == 0:
                raise LogoError("%s: the bottom layer has nothing below it to clip to." % where)
            if layers[-1]["kind"] == "line":
                raise LogoError("%s: a line cannot be used to clip the layer above it." % where)
        layers.append(out)
    if len(texts) > MAX_TEXT_LAYERS:
        raise LogoError("A logo has at most %d text layers." % MAX_TEXT_LAYERS)
    # a group's layers sit together, so the group can be drawn as one
    seen, last = set(), object()
    for ly in layers:
        g = ly["group"]
        if g != last:
            if g is not None and g in seen:
                raise LogoError("The layers of a group must sit together.")
            seen.add(g)
            last = g
    if text_problem and texts:
        # each text alone, and all of them read together (a word split over two layers)
        for t in texts + [" ".join(texts), "".join(texts)]:
            why = text_problem(t)
            if why:
                raise LogoError(why)
    return {"v": 1, "lib": lib.v, "layers": layers, "groups": groups}


def texts_of(doc: dict) -> list:
    """The text layers' words, for the staff review (a checked document)."""
    return [ly["text"] for ly in doc["layers"] if ly["kind"] == "text"]


# ---------------------------------------------------------------- the picture
def _esc(v: str) -> str:
    return v.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


class _Writer:
    def __init__(self, lib: Library):
        self.lib, self.defs, self.ids = lib, [], 0

    def new_id(self, prefix: str) -> str:
        self.ids += 1
        return "%s%d" % (prefix, self.ids)

    # -- geometry: [(d, transform or "", rule)] in the layer's own space, centred on 0 0
    def geometry(self, ly: dict) -> list:
        if ly["kind"] in ("shape", "icon"):
            d, rule = self.lib.local_path(ly["kind"], ly["ref"])
            return [(d, "", rule)]
        if ly["kind"] == "text":
            return self.text_geometry(ly)
        return [(self.line_path(ly["line"]), "", "nonzero")]

    def text_geometry(self, ly: dict) -> list:
        """The whole text as one outline in the layer's space, so a gradient or pattern spans every letter."""
        f = self.lib.fonts[ly["font"]]
        k = ly["size"] / f["upm"]
        gap = ly["spacing"] * ly["size"] / 100.0
        advs = [f["g"][ch][0] * k for ch in ly["text"]]
        width = sum(advs) + gap * (len(advs) - 1)
        base = f["cap"] * k / 2.0                       # capitals centred on the layer's middle
        parts, x = [], -width / 2.0
        arc = ly["arc"]
        radius = width / math.radians(abs(arc)) if arc and width > 0 else 0.0
        for ch, adv in zip(ly["text"], advs):
            d = f["g"][ch][1]
            if d:
                if radius:
                    theta = (x + adv / 2.0) / radius              # radians along the arc, at the letter's middle
                    sign = 1.0 if arc > 0 else -1.0               # up: the circle's centre is below; down: above
                    px, py = radius * math.sin(theta), sign * (radius - radius * math.cos(theta))
                    rot = sign * theta
                    cs, sn = math.cos(rot), math.sin(rot)
                    # translate(px py) rotate(rot) translate(-adv/2 base) scale(k)
                    m = (k * cs, k * sn, -k * sn, k * cs, px + cs * (-adv / 2.0) - sn * base, py + sn * (-adv / 2.0) + cs * base)
                else:
                    m = (k, 0.0, 0.0, k, x, base)
                parts.append(affine_path(d, m))
            x += adv + gap
        return [("".join(parts) or "M0 0Z", "", "nonzero")]

    @staticmethod
    def line_path(ln: dict) -> str:
        length = ln["len"]
        half = length / 2.0
        if ln["type"] == "straight":
            return "M%s 0L%s 0" % (num(-half), num(half))
        if ln["type"] == "zigzag":
            teeth, amp = ln["teeth"], ln["amp"]
            pts = ["M%s %s" % (num(-half), num(0))]
            for i in range(1, teeth * 2 + 1):
                x = -half + length * i / (teeth * 2)
                y = 0 if i == teeth * 2 else (-amp / 2 if i % 2 else amp / 2)
                pts.append("L%s %s" % (num(x), num(y)))
            return "".join(pts)
        bend = ln["bend"]
        if abs(bend) < 1:
            return "M%s 0L%s 0" % (num(-half), num(half))
        r = half / math.sin(math.radians(min(abs(bend), 359.0) / 2.0))
        r = abs(r)
        large = 1 if abs(bend) > 180 else 0
        sweep = 1 if bend > 0 else 0
        return "M%s 0A%s %s 0 %d %d %s 0" % (num(-half), num(r), num(r), large, sweep, num(half))

    @staticmethod
    def transform(ly: dict) -> str:
        parts = ["translate(%s %s)" % (num(ly["x"]), num(ly["y"]))]
        if ly["rot"]:
            parts.append("rotate(%s)" % num(ly["rot"]))
        if ly["skx"]:
            parts.append("skewX(%s)" % num(ly["skx"]))
        if ly["sky"]:
            parts.append("skewY(%s)" % num(ly["sky"]))
        if ly["sx"] != 1 or ly["sy"] != 1:
            parts.append("scale(%s %s)" % (num(ly["sx"]), num(ly["sy"])))
        return " ".join(parts)

    @staticmethod
    def copies(ly: dict) -> list:
        """The transforms of the repeat copies around the canvas centre ("" = the layer itself)."""
        r = ly["repeat"]
        if not r:
            return [""]
        if r["mode"] == "mirror":
            return ["", "matrix(-1 0 0 1 512 0)" if r["axis"] == "x" else "matrix(1 0 0 -1 0 512)"]
        return [""] + ["rotate(%s 256 256)" % num(360.0 * k / r["n"]) for k in range(1, r["n"])]

    # -- paint
    def paint(self, fill: dict) -> str:
        t = fill["type"]
        if t == "none":
            return ' fill="none"'
        if t == "solid":
            return ' fill="%s"%s' % (fill["c"], ' fill-opacity="%s"' % num(fill["a"]) if fill["a"] != 1 else "")
        gid = self.new_id("p")
        if t == "pattern":
            p = self.lib.patterns[fill["ref"]]
            w, h = p["w"], p["h"]
            body = '<rect width="%s" height="%s" fill="%s"/><path d="%s" fill="%s"/>' % (num(w), num(h), fill["c1"], p["d"], fill["c2"])
            if p.get("d3"):
                body += '<path d="%s" fill="%s"/>' % (p["d3"], fill["c3"])
            self.defs.append('<pattern id="%s" patternUnits="userSpaceOnUse" width="%s" height="%s" '
                             'patternTransform="rotate(%s) scale(%s)">%s</pattern>' % (
                                 gid, num(w), num(h), num(fill["rot"]), num(fill["scale"]), body))
            return ' fill="url(#%s)"' % gid
        stops = "".join('<stop offset="%s" stop-color="%s"%s/>' % (num(s[0]), s[1], ' stop-opacity="%s"' % num(s[2]) if s[2] != 1 else "")
                        for s in fill["stops"])
        if t == "linear":
            a = math.radians(fill["angle"])
            dx, dy = math.cos(a) / 2.0, math.sin(a) / 2.0
            self.defs.append('<linearGradient id="%s" x1="%s" y1="%s" x2="%s" y2="%s">%s</linearGradient>' % (
                gid, num(0.5 - dx), num(0.5 - dy), num(0.5 + dx), num(0.5 + dy), stops))
        else:
            self.defs.append('<radialGradient id="%s" cx="%s" cy="%s" r="%s">%s</radialGradient>' % (
                gid, num(fill["cx"]), num(fill["cy"]), num(fill["r"]), stops))
        return ' fill="url(#%s)"' % gid

    def filter(self, fx: dict) -> str:
        if not fx:
            return ""
        fid = self.new_id("f")
        p, under, over = [], [], []

        def coloured(src: str, dx: float, dy: float, blur: float, c: str, a: float, name: str) -> None:
            p.append('<feGaussianBlur in="%s" stdDeviation="%s"/>' % (src, num(blur / 2.0)))
            p.append('<feOffset dx="%s" dy="%s" result="%so"/>' % (num(dx), num(dy), name))
            p.append('<feFlood flood-color="%s" flood-opacity="%s"/>' % (c, num(a)))
            p.append('<feComposite in2="%so" operator="in" result="%s"/>' % (name, name))

        def inner(dx: float, dy: float, blur: float, c: str, a: float, name: str) -> None:
            coloured("inv", dx, dy, blur, c, a, name + "x")
            p.append('<feComposite in="%sx" in2="SourceAlpha" operator="in" result="%s"/>' % (name, name))
            over.append(name)

        if "inner" in fx or "bevel" in fx:
            p.append('<feComponentTransfer in="SourceAlpha" result="inv"><feFuncA type="table" tableValues="1 0"/>'
                     '</feComponentTransfer>')
        if "shadow" in fx:
            s = fx["shadow"]
            coloured("SourceAlpha", s["dx"], s["dy"], s["blur"], s["c"], s["a"], "sh")
            under.append("sh")
        if "glow" in fx:
            s = fx["glow"]
            coloured("SourceAlpha", 0, 0, s["blur"], s["c"], s["a"], "gl")
            under.append("gl")
        if "inner" in fx:
            s = fx["inner"]
            inner(s["dx"], s["dy"], s["blur"], s["c"], s["a"], "in")
        if "bevel" in fx:
            s = fx["bevel"]
            a = math.radians(s["angle"])
            dx, dy = math.cos(a) * s["depth"] / 2.0, math.sin(a) * s["depth"] / 2.0
            inner(-dx, -dy, s["depth"], "#ffffff", s["a"], "bl")      # light falls from the angle's direction
            inner(dx, dy, s["depth"], "#000000", s["a"], "bd")
        merge = "".join('<feMergeNode in="%s"/>' % x for x in under + ["SourceGraphic"] + over)
        self.defs.append('<filter id="%s" filterUnits="userSpaceOnUse" x="-64" y="-64" width="640" height="640" '
                         'color-interpolation-filters="sRGB">%s<feMerge>%s</feMerge></filter>' % (fid, "".join(p), merge))
        return ' filter="url(#%s)"' % fid

    # -- one layer
    def shapes(self, ly: dict, attrs: str) -> str:
        """The layer's geometry, every repeat copy, each path with the given paint attributes."""
        t = self.transform(ly)
        geo = "".join('<path d="%s"%s%s%s/>' % (d, ' transform="%s"' % gt if gt else "",
                                                 ' fill-rule="evenodd"' if rule == "evenodd" else "", attrs)
                      for d, gt, rule in self.geometry(ly))
        return "".join('<g transform="%s">%s</g>' % ((c + " " + t).strip(), geo) for c in self.copies(ly))

    def clip_of(self, ly: dict) -> str:
        cid = self.new_id("c")
        t = self.transform(ly)
        geo = "".join('<path d="%s" transform="%s"%s/>' % (
            d, (c + " " + t + " " + gt).strip(), ' clip-rule="evenodd"' if rule == "evenodd" else "")
            for c in self.copies(ly) for d, gt, rule in self.geometry(ly))
        self.defs.append('<clipPath id="%s" clipPathUnits="userSpaceOnUse">%s</clipPath>' % (cid, geo))
        return cid

    def layer(self, ly: dict, below) -> str:
        scale = math.sqrt(abs(ly["sx"] * ly["sy"])) or 1.0
        st = ly["stroke"]
        if ly["kind"] == "line":
            body = self.shapes(ly, ' fill="none" stroke="%s"%s stroke-width="%s" stroke-linecap="%s" stroke-linejoin="%s"' % (
                st["c"], ' stroke-opacity="%s"' % num(st["a"]) if st["a"] != 1 else "", num(st["w"] / scale), ly["cap"], st["join"]))
        else:
            fill = self.paint(ly["fill"])
            stroke = ""
            if st["w"] > 0:
                w = st["w"] * (1 if st["align"] == "center" else 2) / scale
                stroke = ' stroke="%s"%s stroke-width="%s" stroke-linejoin="%s"' % (
                    st["c"], ' stroke-opacity="%s"' % num(st["a"]) if st["a"] != 1 else "", num(w), st["join"])
            if not stroke:
                body = self.shapes(ly, fill)
            elif st["align"] == "center":
                body = self.shapes(ly, fill + stroke)
            elif st["align"] == "outside":
                body = self.shapes(ly, fill + stroke + ' paint-order="stroke"')
            else:                                              # inside: the doubled outline, cut by the shape itself
                cid = self.clip_of(ly)
                body = self.shapes(ly, fill) + '<g clip-path="url(#%s)">%s</g>' % (cid, self.shapes(ly, ' fill="none"' + stroke))
        attrs = ""
        if ly["opacity"] != 1:
            attrs += ' opacity="%s"' % num(ly["opacity"])
        if ly["blend"] != "normal":
            attrs += ' style="mix-blend-mode:%s"' % ly["blend"]
        attrs += self.filter(ly["fx"])
        out = "<g%s>%s</g>" % (attrs, body)
        if ly["clip"] and below is not None:
            out = '<g clip-path="url(#%s)">%s</g>' % (self.clip_of(below), out)
        return out

    def document(self, doc: dict) -> str:
        groups = {g["id"]: g for g in doc["groups"]}
        parts, current, run = [], None, []

        def flush():
            if not run:
                return
            if current is None:
                parts.extend(run)
            else:
                g = groups[current]
                if not g["hidden"]:
                    parts.append("<g%s>%s</g>" % (' opacity="%s"' % num(g["opacity"]) if g["opacity"] != 1 else "", "".join(run)))
            run.clear()

        below = None
        for ly in doc["layers"]:
            if ly["group"] != current:
                flush()
                current = ly["group"]
            if not ly["hidden"]:
                run.append(self.layer(ly, below))
            below = ly
        flush()
        self.defs.insert(0, '<clipPath id="canvas"><rect width="512" height="512"/></clipPath>')
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">'
                '<defs>%s</defs><g clip-path="url(#canvas)" style="isolation:isolate">%s</g></svg>' % ("".join(self.defs), "".join(parts)))


def svg(doc: dict, libs: dict) -> str:
    """The picture of a checked document, as SVG with nothing but paths, paints and filters."""
    return _Writer(libs[doc["lib"]]).document(doc)


def starter(emblem: dict, colours: list) -> dict:
    """The editor document of a clan's preset emblem (shape in c1 with a faint light outline, icon in c2)."""
    c1 = colours[emblem.get("c1", 0) % len(colours)]
    c2 = colours[emblem.get("c2", 1) % len(colours)]
    return {"v": 1, "lib": 1, "groups": [], "layers": [
        {"id": "base", "kind": "shape", "name": "Shape", "ref": "emblem-%d" % emblem.get("shape", 0),
         "fill": {"type": "solid", "c": c1, "a": 1}, "stroke": {"w": 10.5, "c": "#ffffff", "a": 0.28, "align": "center", "join": "round"}},
        {"id": "icon", "kind": "icon", "name": "Icon", "ref": "emblem-%d" % emblem.get("icon", 0),
         "fill": {"type": "solid", "c": c2, "a": 1}}]}
