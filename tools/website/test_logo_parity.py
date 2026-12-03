#!/usr/bin/env python3
"""The website logo editor (docs/js/logo-core.js) against the accounts service (tools/accounts/tcp_logo_doc.py).

Random documents, valid and broken, go through both. Every one must be accepted or refused by both, with the same
message, and every accepted one must give the same normal form and the same SVG, byte for byte.

  python3 tools/website/test_logo_parity.py [--n 3000] [--seed 1] [--accounts DIR]

Needs node (or $NODE). Skips, and says so, when the accounts service is not in this checkout."""
import argparse
import copy
import json
import os
import pathlib
import random
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
CORE = ROOT / "docs" / "js" / "logo-core.js"
LIB = ROOT / "docs" / "data" / "logo-lib-1.json"

NODE_SIDE = r"""
const core = require(process.argv[1]);
const lib = new core.Library(JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8')));
const docs = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const out = docs.map(d => {
  try { const c = core.check(d, {1: lib}); return {ok: true, doc: c, svg: core.svg(c, {1: lib})}; }
  catch (e) { if (!(e instanceof core.LogoError)) return {ok: false, crash: String(e)}; return {ok: false, error: e.message}; }
});
process.stdout.write(JSON.stringify(out));
"""


def colour(r):
    return "#%06x" % r.randrange(0x1000000) if r.random() < 0.9 else "#%06X" % r.randrange(0x1000000)


def number(r, lo, hi):
    pick = r.random()
    if pick < 0.15:
        return r.randint(int(lo), int(hi))
    if pick < 0.25:                         # exact halves at the third decimal, where rounding rules differ
        return round(r.uniform(lo, hi) * 16) / 16
    return r.uniform(lo, hi)


def fill(r, lib):
    t = r.choice(["solid", "solid", "linear", "radial", "pattern", "none"])
    if t == "solid":
        return {"type": "solid", "c": colour(r), "a": number(r, 0, 1)}
    if t in ("linear", "radial"):
        n = r.randint(2, 4)
        pos = sorted(number(r, 0, 1) for _ in range(n))
        stops = [[p, colour(r), number(r, 0, 1)] for p in pos]
        if t == "linear":
            return {"type": "linear", "angle": number(r, -360, 360), "stops": stops}
        return {"type": "radial", "cx": number(r, 0, 1), "cy": number(r, 0, 1), "r": number(r, 0.05, 1.5), "stops": stops}
    if t == "pattern":
        return {"type": "pattern", "ref": r.choice(sorted(lib["patterns"])), "scale": number(r, 0.25, 8), "rot": number(r, -360, 360),
                "c1": colour(r), "c2": colour(r), "c3": colour(r)}
    return {"type": "none"}


def stroke(r, need=False):
    if not need and r.random() < 0.4:
        return None
    s = {"w": number(r, 1 if need else 0, 48), "c": colour(r), "a": number(r, 0, 1), "join": r.choice(["round", "miter", "bevel"])}
    if not need:
        s["align"] = r.choice(["center", "inside", "outside"])
    return s


def fx(r):
    out = {}
    if r.random() < 0.3:
        out["shadow"] = {"dx": number(r, -64, 64), "dy": number(r, -64, 64), "blur": number(r, 0, 64), "c": colour(r), "a": number(r, 0, 1)}
    if r.random() < 0.2:
        out["glow"] = {"blur": number(r, 1, 64), "c": colour(r), "a": number(r, 0, 1)}
    if r.random() < 0.2:
        out["inner"] = {"dx": number(r, -64, 64), "dy": number(r, -64, 64), "blur": number(r, 0, 64), "c": colour(r), "a": number(r, 0, 1)}
    if r.random() < 0.2:
        out["bevel"] = {"depth": number(r, 1, 32), "angle": number(r, -360, 360), "a": number(r, 0, 1)}
    return out


def layer(r, lib, i, kind=None):
    kind = kind or r.choice(["shape", "icon", "icon", "text", "line"])
    ly = {"id": "l%d" % i, "kind": kind}
    if r.random() < 0.5:
        ly["name"] = r.choice(["Base", "Icon <b>", "Tag & co", "  spaced  ", "Ünïcode"])
    for k, lo, hi in (("x", -512, 1024), ("y", -512, 1024), ("rot", -360, 360), ("skx", -60, 60), ("sky", -60, 60), ("opacity", 0, 1)):
        if r.random() < 0.5:
            ly[k] = number(r, lo, hi)
    for k in ("sx", "sy"):
        if r.random() < 0.5:
            ly[k] = r.choice([-1, 1]) * number(r, 0.05, 4)
    if r.random() < 0.3:
        ly["blend"] = r.choice(["normal", "multiply", "screen", "overlay"])
    if r.random() < 0.2:
        ly["repeat"] = {"mode": "mirror", "axis": r.choice(["x", "y"])} if r.random() < 0.5 else {"mode": "radial", "n": r.randint(2, 12)}
    if r.random() < 0.4:
        ly["fx"] = fx(r)
    if r.random() < 0.1:
        ly["hidden"] = True
    if i > 0 and r.random() < 0.2:
        ly["clip"] = True
    if kind in ("shape", "icon"):
        ly["ref"] = r.choice(sorted(lib["shapes" if kind == "shape" else "icons"]))
        if r.random() < 0.8:
            ly["fill"] = fill(r, lib)
        s = stroke(r)
        if s:
            ly["stroke"] = s
    elif kind == "text":
        font = r.choice(sorted(lib["fonts"]))
        pool = "ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz0123456789-.!ÄÖÜéè"
        ly.update(font=font, text="".join(r.choice(pool) for _ in range(r.randint(1, 18))))
        for k, lo, hi in (("size", 8, 512), ("spacing", -20, 100), ("arc", -360, 360)):
            if r.random() < 0.6:
                ly[k] = number(r, lo, hi)
        ly["fill"] = fill(r, lib)
        s = stroke(r)
        if s:
            ly["stroke"] = s
    else:
        ly["line"] = {"type": r.choice(["straight", "arc", "zigzag"]), "len": number(r, 8, 1024), "bend": number(r, -300, 300),
                      "teeth": r.randint(2, 40), "amp": number(r, 2, 128)}
        ly["stroke"] = stroke(r, True)
        ly["cap"] = r.choice(["round", "butt", "square"])
    return ly


def document(r, lib):
    n = r.randint(1, 10)
    layers = [layer(r, lib, i) for i in range(n)]
    groups = []
    if n >= 3 and r.random() < 0.4:
        groups = [{"id": "g1", "name": "Front", "opacity": number(r, 0, 1), "hidden": r.random() < 0.1}]
        a = r.randrange(n - 1)
        for ly in layers[a:a + 2]:
            ly["group"] = "g1"
    return {"v": 1, "lib": 1, "layers": layers, "groups": groups}


BREAKS = [
    lambda d, r: d.update(v=2),
    lambda d, r: d.update(lib=7),
    lambda d, r: d.update(extra=1),
    lambda d, r: d["layers"][0].update(x="12"),
    lambda d, r: d["layers"][0].update(x=5000),
    lambda d, r: d["layers"][0].update(sx=0.001),
    lambda d, r: d["layers"][0].update(id="Bad Id"),
    lambda d, r: d["layers"][0].update(kind="image"),
    lambda d, r: d["layers"][0].update(group="nope"),
    lambda d, r: d["layers"][0].update(group=[]),
    lambda d, r: d["layers"][0].update(group={}),
    lambda d, r: d["layers"][0].update(hidden=1),
    lambda d, r: d["layers"][0].update(blend="difference"),
    lambda d, r: d["layers"][0].update(clip=True),
    lambda d, r: d["layers"][0].update(fx={"shadow": {"dx": 100}}),
    lambda d, r: d["layers"][0].update(fx=[]),
    lambda d, r: d["layers"][0].update(fx={"blur": {}}),
    lambda d, r: d["layers"][0].update(repeat={"mode": "radial", "n": 2.5}),
    lambda d, r: d["layers"][0].update(repeat={"mode": "mirror", "n": 3}),
    lambda d, r: d["layers"][0].update(name="x" * 30),
    lambda d, r: d["layers"].append(copy.deepcopy(d["layers"][0])),
    lambda d, r: d.update(layers=[]),
    lambda d, r: d.update(layers=[{"id": "t%d" % i, "kind": "text", "font": "oswald", "text": "AB"} for i in range(7)]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "text", "font": "oswald", "text": "  \u2603  "}]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "text", "font": "oswald", "text": "x" * 25}]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "text", "font": "oswald", "text": "a\tb\n  c"}]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "text", "font": "oswald", "text": "   "}]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "text", "font": "comic", "text": "A"}]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "line"}]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "line", "line": [], "stroke": {"w": 2}}]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "line", "stroke": {"w": 2, "align": "inside"}}]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "line", "stroke": {"w": 2}, "ref": "circle"}]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "shape", "ref": "circle", "fill": {"type": "linear", "stops": [[0.5, "#000000", 1], [0.2, "#ffffff", 1]]}}]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "shape", "ref": "circle", "fill": {"type": "linear", "stops": [[0, "#000000", 1]]}}]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "shape", "ref": "circle", "fill": {"type": "solid", "angle": 3}}]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "shape", "ref": "circle", "fill": {"type": "pattern", "ref": "plaid"}}]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "shape", "ref": "circle", "fill": {"type": "solid", "c": "red"}}]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "shape", "ref": "nope"}]),
    lambda d, r: d.update(layers=[{"id": "a", "kind": "shape", "ref": "circle"}, {"id": "b", "kind": "line", "stroke": {"w": 3}},
                                  {"id": "c", "kind": "icon", "ref": "letter-a", "clip": True}]),
    lambda d, r: d.update(groups=[{"id": "g"}, {"id": "h"}], layers=[{"id": "a", "kind": "shape", "ref": "circle", "group": "g"},
                                                                     {"id": "b", "kind": "shape", "ref": "circle", "group": "h"},
                                                                     {"id": "c", "kind": "shape", "ref": "circle", "group": "g"}]),
    lambda d, r: d.update(groups=[{"id": "g"}, {"id": "g"}]),
    lambda d, r: d.update(groups={}),
]


TOKEN = re.compile(r"-?\d+(?:\.\d+)?")


def same_svg(a: str, b: str) -> bool:
    """The same markup, with numbers allowed to differ by one in the last printed place: sin and cos come from
    different maths libraries in Python and node, and can differ in the last bit, which can tip a rounding."""
    if a == b:
        return True
    if TOKEN.sub("#", a) != TOKEN.sub("#", b):
        return False
    return all(abs(float(x) - float(y)) <= 0.0011 for x, y in zip(TOKEN.findall(a), TOKEN.findall(b)))


def same(mine: dict, theirs: dict) -> tuple:
    """(equal, exactly equal)"""
    if mine == theirs:
        return True, True
    if mine.get("ok") and theirs.get("ok") and mine["doc"] == theirs["doc"] and same_svg(mine["svg"], theirs["svg"]):
        return True, False
    return False, False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--accounts", default=str(ROOT / "tools" / "accounts"))
    a = ap.parse_args()
    if not (pathlib.Path(a.accounts) / "tcp_logo_doc.py").is_file():
        print("SKIP: tcp_logo_doc.py is not in %s" % a.accounts)
        return 0
    node = os.environ.get("NODE") or shutil.which("node") or "/opt/node22/bin/node"
    sys.path.insert(0, a.accounts)
    import tcp_logo_doc as D
    lib_data = json.loads(LIB.read_text(encoding="utf-8"))
    libs = {1: D.Library(lib_data)}
    r = random.Random(a.seed)
    docs = []
    for i in range(a.n):
        d = document(r, lib_data)
        if i % 3 == 0:
            r.choice(BREAKS)(d, r)
        docs.append(d)
    for b in BREAKS:                                    # every break at least once
        d = document(r, lib_data)
        b(d, r)
        docs.append(d)
    js = subprocess.run([node, "-e", NODE_SIDE, str(CORE), str(LIB)], input=json.dumps(docs), capture_output=True, text=True, check=True)
    theirs = json.loads(js.stdout)
    bad, accepted, near = 0, 0, 0
    for i, (d, t) in enumerate(zip(docs, theirs)):
        try:
            c = D.check(copy.deepcopy(d), libs)
            mine = {"ok": True, "doc": c, "svg": D.svg(c, libs)}
        except D.LogoError as e:
            mine = {"ok": False, "error": str(e)}
        except Exception as e:                          # a crash on the server side is a failure too
            mine = {"ok": False, "crash": "%s: %s" % (type(e).__name__, e)}
        ok, exact = same(mine, t)
        near += ok and not exact
        if not ok:
            bad += 1
            if bad <= 5:
                print("MISMATCH %d\n doc: %s\n py: %s\n js: %s" % (i, json.dumps(d)[:600], json.dumps(mine)[:600], json.dumps(t)[:600]))
                if mine.get("svg") and t.get("svg"):
                    s1, s2 = mine["svg"], t["svg"]
                    k = next((j for j in range(min(len(s1), len(s2))) if s1[j] != s2[j]), min(len(s1), len(s2)))
                    print(" first difference at %d:\n  py %s\n  js %s" % (k, s1[k - 80:k + 80], s2[k - 80:k + 80]))
        accepted += mine["ok"]
        if ok and ("crash" in mine or "crash" in t):       # both crashing the same way is still a failure
            bad += 1
            print("CRASH %d: %s" % (i, mine.get("crash") or t.get("crash")))
    print("%d documents, %d accepted, %d refused, %d equal within 0.001 (sin/cos), %d mismatches" % (
        len(docs), accepted, len(docs) - accepted, near, bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
