"""Builds the clan logo library: every shape, icon, pattern and font outline the logo editor can use.

    python build_logo_lib.py --cache ~/.cache/tcp-logo-src --out ../accounts/logo-lib-1.json

The output is one JSON file. The accounts service checks logo documents against it and draws them from it; the
website's logo editor loads the same file, so what a clan designs is what staff approve and players see.

Sources (pinned by version and SHA-256, fetched from the npm registry into --cache, never run):
  - game-icons.net icons (CC BY 3.0, credited on truecombat.eu/credits.html), a curated set of about 480
  - eight OFL display fonts from Fontsource: outlines of the Latin-1 characters only
  - our own shapes, patterns and letter icons, generated below, and the launcher's starter emblems

A library version never changes once logos use it: a logo names its library version, so an approved logo always
draws the same. New content goes into a new version (logo-lib-2.json) that keeps every id of the last one."""
import argparse
import hashlib
import io
import json
import math
import os
import random
import re
import sys
import tarfile
import urllib.request

LIB_VERSION = 1
CANVAS = 512

SOURCES = {
    "game-icons": ("https://registry.npmjs.org/@iconify-json/game-icons/-/game-icons-1.2.4.tgz",
                   "f5758efb34d91c4f50b941f355f16ee73938625e5996fabc25171288404460a4"),
    "oswald": ("https://registry.npmjs.org/@fontsource/oswald/-/oswald-5.3.0.tgz",
               "27bf46420288bb65bd186638cde54686aa8f9d5dc975b1d597dfe81a7dd472cb"),
    "bebas-neue": ("https://registry.npmjs.org/@fontsource/bebas-neue/-/bebas-neue-5.3.0.tgz",
                   "57928e0ee30b9e8a99033cdd5dc74ad06761007b4ad8fc32173e5d9072ba91fa"),
    "black-ops-one": ("https://registry.npmjs.org/@fontsource/black-ops-one/-/black-ops-one-5.3.0.tgz",
                      "b4fed39b3bb1fccda1f9d0778add663f7d3fccf9422728a166ce4034d2aba7d5"),
    "russo-one": ("https://registry.npmjs.org/@fontsource/russo-one/-/russo-one-5.3.0.tgz",
                  "95d885699fb56aa9a737eb6dcdb60891746ddeaf27a81b73e1ffd82704510fd8"),
    "teko": ("https://registry.npmjs.org/@fontsource/teko/-/teko-5.3.0.tgz",
             "ed90afc402c7939762eaf2a10cda3418187faecfef021f59fc8ea3eee94bc7ea"),
    "anton": ("https://registry.npmjs.org/@fontsource/anton/-/anton-5.3.0.tgz",
              "796d0b1b7a503636458c0869ef9993659411c86443a4e4e7555ead4b29293db4"),
    "orbitron": ("https://registry.npmjs.org/@fontsource/orbitron/-/orbitron-5.3.0.tgz",
                 "a9b5e98a3421cd897d7bc0c1d8683579d07191e03090913381daebbbe735f492"),
    "saira-stencil-one": ("https://registry.npmjs.org/@fontsource/saira-stencil-one/-/saira-stencil-one-5.3.0.tgz",
                          "fa80ae0e57372c67411ca278b0895e07b3717915ed73a7c46fd490c16260e268"),
}

# font id: (display name, weight file)
FONTS = {
    "oswald": ("Oswald", "oswald-latin-700-normal.woff"),
    "bebas-neue": ("Bebas Neue", "bebas-neue-latin-400-normal.woff"),
    "black-ops-one": ("Black Ops One", "black-ops-one-latin-400-normal.woff"),
    "russo-one": ("Russo One", "russo-one-latin-400-normal.woff"),
    "teko": ("Teko", "teko-latin-700-normal.woff"),
    "anton": ("Anton", "anton-latin-400-normal.woff"),
    "orbitron": ("Orbitron", "orbitron-latin-700-normal.woff"),
    "saira-stencil-one": ("Saira Stencil One", "saira-stencil-one-latin-400-normal.woff"),
}
# printable ASCII and the Latin-1 letters (no multiplication or division sign)
CHARS = [chr(c) for c in range(0x20, 0x7F)] + [chr(c) for c in range(0xC0, 0x100) if c not in (0xD7, 0xF7)]

# game-icons.net picks by category; names are the set's own (they are also our icon ids)
ICON_PICKS = {
    "animals": "wolf-head wolf-howl direwolf lion bear-head bear-face polar-bear charging-bull bull buffalo-head bison boar "
               "fox-head fox eagle-head eagle-emblem hawk-emblem raven crow-dive owl barn-owl tiger-head tiger lynx-head "
               "saber-toothed-cat-head feline cobra rattlesnake snake scorpion scorpion-tail spider-alt hanging-spider "
               "shark-fin shark-jaws stag-head deer-head ram-profile goat gorilla rhinoceros-horn mammoth elephant-head "
               "hyena-head vulture rooster octopus giant-squid horse-head hound piranha bee wasp-sting scarab-beetle crab "
               "sperm-whale",
    "mythic": "dragon-head spiked-dragon-head sea-dragon double-dragon wyvern hydra griffin-symbol griffin-shield pegasus "
              "unicorn centaur minotaur cyclops medusa-head anubis horus eye-of-horus greek-sphinx egyptian-sphinx "
              "rock-golem metal-golem-head kraken-tentacle trident flaming-trident thor-hammer thor-fist angel-wings "
              "evil-wings feathered-wing winged-sword winged-shield winged-emblem winged-scepter wingfoot dragon-spiral "
              "werewolf",
    "tactical": "crosshair convergence-target targeting on-target radar-sweep radar-dish binoculars compass night-vision "
                "gas-mask kevlar-vest brodie-helmet spartan-helmet viking-helmet centurion-helmet samurai-helmet "
                "crested-helmet warlord-helmet parachute medal star-medal ribbon-medal rank-1 rank-2 rank-3 police-badge "
                "barbed-wire bunker military-fort ammo-box bullets heavy-bullets grenade stick-grenade flash-grenade "
                "shield round-shield riot-shield templar-shield bordered-shield checked-shield crenulated-shield",
    "weapons": "ak47 rifle winchester-rifle thompson-m1928 uzi shotgun pistol-gun revolver crossed-pistols bowie-knife "
               "trench-knife bayonet switchblade plain-dagger broad-dagger katana broadsword two-handed-sword "
               "crossed-swords crossed-sabres swords-emblem battle-axe war-axe crossed-axes fire-axe tomahawk halberd "
               "spears thrown-spear warhammer spiked-mace crossbow bow-arrow broadhead-arrow winged-arrow arrowhead "
               "missile-launcher rocket mortar cannon dynamite falling-bomb cluster-bomb",
    "elements": "fire flame fireball fire-ring fire-wave flame-tunnel fire-silhouette campfire wildfires lightning-arc "
                "lightning-branches lightning-storm focused-lightning heavy-lightning arcing-bolt thunderball "
                "snowflake-1 snowflake-2 tension-snowflake iceberg ice-spear frostfire water-drop water-splash big-wave "
                "wave-crest waves tornado whirlwind volcano smoking-volcano falling-rocks rock earth-crack "
                "crystal-cluster crystal-growth explosion-rays bright-explosion spiky-explosion blast",
    "tools": "anvil anvil-impact cog gears big-gear tribal-gear wrench monkey-wrench claw-hammer flat-hammer stake-hammer "
             "circular-sawblade drill anchor crossed-chains breaking-chain andromeda-chain key skeleton-key padlock "
             "combination-lock hourglass empty-hourglass lantern old-lantern torch hook pulley-hook rope-coil scales "
             "crown imperial-crown laurel-crown sharp-crown queen-crown ring",
    "celestial": "sun sunrise sunset heraldic-sun barbed-sun striped-sun sun-radiations sunbeams moon evil-moon "
                 "falcon-moon eclipse spiky-eclipse nested-eclipses eclipse-flare comet-spark evil-comet falling-star "
                 "burning-meteor meteor-impact polar-star north-star-shuriken round-star seven-pointed-star "
                 "beveled-star flat-star barbed-star allied-star star-swirl star-formation galaxy ringed-planet orbit "
                 "orbital moon-orbit night-sky",
    "skulls": "death-skull horned-skull crowned-skull fanged-skull broken-skull burning-skull daemon-skull dread-skull "
              "skull-crossed-bones crossed-bones triple-skulls skull-bolt thunder-skull skull-shield medal-skull "
              "spade-skull desert-skull animal-skull t-rex-skull grim-reaper reaper-scythe executioner-hood ghost "
              "floating-ghost skeleton tribal-mask totem-mask ceremonial-mask drama-masks duality-mask iron-mask "
              "ninja-mask ninja-head pirate-skull spartan viking-head black-knight-helm",
    "vehicles": "battle-tank tank great-war-tank apc jeep jet-fighter heavy-fighter light-fighter interceptor-ship biplane "
                "stealth-bomber bomber helicopter airplane commercial-airplane paper-plane battleship "
                "iron-hulled-warship submarine mini-submarine speed-boat sailboat caravel cargo-ship zeppelin truck "
                "race-car f1-car delivery-drone starfighter spaceship scout-ship",
    "nature": "oak pine-tree birch-trees willow-tree palm-tree bonsai-tree forest oak-leaf maple-leaf linden-leaf "
              "ginkgo-leaf leaf-swirl three-leaves laurels rose lotus-flower sunflower thorny-vine vine-leaf wheat "
              "clover mushroom mountains mountaintop feather two-feathers claw claws triple-claws paw-print fangs "
              "bull-horns all-seeing-eye beast-eye third-eye hunter-eyes",
    "abstract": "knot bowen-knot slipknot infinity yin-yang triple-yin heavy-thorny-triskelion light-thorny-triskelion "
                "divided-spiral spiral-bloom oily-spiral moebius-triangle nested-hexagons hexagonal-nut cube cubes "
                "cut-diamond checkered-diamond diamonds triorb orbital-rays maze rune-stone totem totem-head "
                "spiral-arrow zigzag-hieroglyph striking-diamonds",
    "flags": "vertical-banner knight-banner tattered-banner flying-flag black-flag pirate-flag checkered-flag "
             "flag-objective tower-flag party-flags tusks-flag star-flag fleur-de-lys jerusalem-cross cross-flare "
             "boomerang-cross camargue-cross split-cross hospital-cross cross-mark crossed-air-flows crossed-slashes "
             "batwing-emblem condor-emblem steelwing-emblem flower-emblem",
    "map": "castle elven-castle castle-ruins hill-fort watchtower guarded-tower stone-tower white-tower lighthouse "
           "radio-tower control-tower tv-tower water-tower drawbridge medieval-gate dungeon-gate open-gate bridge "
           "stone-bridge suspension-bridge tower-bridge barracks-tent camping-tent factory warehouse windmill well "
           "church pagoda greek-temple",
}
CATEGORY_NAMES = {"shields": "Shields", "circles": "Circles and rings", "polygons": "Polygons", "stars": "Stars",
                  "banners": "Banners and ribbons", "chevrons": "Chevrons", "wings": "Wings", "laurels": "Laurels",
                  "frames": "Frames", "emblems": "Starter emblems", "animals": "Animals", "mythic": "Mythic",
                  "tactical": "Tactical", "weapons": "Weapons", "elements": "Elements", "tools": "Tools and crowns",
                  "letters": "Letters and numerals", "flags": "Flags and crosses", "celestial": "Celestial",
                  "skulls": "Skulls and masks", "vehicles": "Vehicles", "nature": "Nature", "abstract": "Abstract",
                  "map": "Buildings and map symbols"}

# the launcher's and website's starter emblems (64 x 68 box), so a clan can open its preset in the editor
EMBLEM_SHAPES = ["M8 4H56L60 8V40Q60 58 32 66Q4 58 4 40V8Z", "M32 3A31 31 0 1 1 31.9 3Z", "M32 2L60 18V50L32 66L4 50V18Z",
                 "M32 2L62 34L32 66L2 34Z", "M6 6H58V62H6Z", "M4 6H60V44L32 66L4 44Z",
                 "M32 2L41 12H56V27L62 34L56 41V56H41L32 66L23 56H8V41L2 34L8 27V12H23Z",
                 "M20 3H44L61 20V48L44 65H20L3 48V20Z"]
EMBLEM_ICONS = ["M36 14L22 36H31L27 54L43 30H34L38 14Z", "M32 16L37 29H51L40 38L44 51L32 43L20 51L24 38L13 29H27Z",
                "M32 18L48 50H16Z", "M32 16A18 18 0 1 0 32.1 16ZM32 25A9 9 0 1 1 31.9 25Z",
                "M28 16H36V30H50V38H36V52H28V38H14V30H28Z", "M18 18L32 30L46 18V28L32 40L18 28ZM18 32L32 44L46 32V42L32 54L18 42Z",
                "M32 14L50 34L32 54L14 34Z", "M20 18H44V26H36V50H28V26H20Z",
                "M32 14C42 24 48 30 48 38A16 16 0 0 1 16 38C16 30 22 24 32 14Z", "M18 46L32 16L46 46L32 38Z",
                "M16 30H48V38H16ZM28 18H36V50H28Z", "M24 16H40L46 30L32 54L18 30Z",
                "M32 15L35 31L50 34L35 37L32 53L29 37L14 34L29 31Z", "M16 20H48L40 34L48 48H16L24 34Z",
                "M40 18A18 18 0 1 0 40 50A14 14 0 0 1 40 18Z", "M18 50L30 18H34L46 50H38L32 32L26 50Z",
                "M20 16H44V24L28 44H44V52H20V44L36 24H20Z",
                "M32 16L36 26H46L38 33L41 44L32 37L23 44L26 33L18 26H28ZM24 48H40V54H24Z", "M17 24L32 14L47 24V44L32 54L17 44Z",
                "M22 16H42V22H35V46H42V52H22V46H29V22H22Z", "M18 34A14 14 0 0 1 46 34H40A8 8 0 0 0 24 34ZM29 34H35V52H29Z",
                "M16 40L26 18L32 30L38 18L48 40Z", "M32 16L46 30H38V52H26V30H18Z",
                # the last one is drawn as a 6-wide stroke in the launcher; here it is the same cross as a filled outline
                "M17.9 22.1L22.1 17.9L32 27.8L41.9 17.9L46.1 22.1L36.2 32L46.1 41.9L41.9 46.1L32 36.2L22.1 46.1L17.9 41.9L27.8 32Z"]
EMBLEM_NAMES = ["Shield", "Circle", "Hexagon", "Diamond", "Square", "Pennant", "Badge", "Octagon"]
EMBLEM_ICON_NAMES = ["Bolt", "Star", "Triangle", "Ring", "Cross", "Double chevron", "Diamond", "T", "Flame", "Arrowhead",
                     "Crosshair", "Gem", "Spark", "Bow tie", "Crescent", "A", "Z", "Star and bar", "Hexagon", "I",
                     "Arch", "Crown", "Arrow", "Saltire"]


# ---------------------------------------------------------------- number and path helpers
def n(v: float) -> str:
    """A coordinate with at most one decimal, no trailing zeros, no "-0"."""
    s = ("%.1f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def poly(points, close=True) -> str:
    d = "M" + " ".join("%s %s" % (n(x), n(y)) for x, y in points[:1])
    d += "".join("L%s %s" % (n(x), n(y)) for x, y in points[1:])
    return d + ("Z" if close else "")


def circle(cx, cy, r, ccw=False) -> str:
    s = 0 if ccw else 1
    return "M%s %sA%s %s 0 1 %d %s %sA%s %s 0 1 %d %s %sZ" % (
        n(cx), n(cy - r), n(r), n(r), s, n(cx), n(cy + r), n(r), n(r), s, n(cx), n(cy - r))


def regular(sides, r, cx=256, cy=256, start=-90.0):
    return [(cx + r * math.cos(math.radians(start + 360.0 * i / sides)),
             cy + r * math.sin(math.radians(start + 360.0 * i / sides))) for i in range(sides)]


def star(points, r_out, r_in, cx=256, cy=256, start=-90.0):
    out = []
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(start + 180.0 * i / points)
        out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def rounded_rect(x0, y0, x1, y1, r) -> str:
    return ("M%s %sH%sA%s %s 0 0 1 %s %sV%sA%s %s 0 0 1 %s %sH%sA%s %s 0 0 1 %s %sV%sA%s %s 0 0 1 %s %sZ" % (
        n(x0 + r), n(y0), n(x1 - r), n(r), n(r), n(x1), n(y0 + r), n(y1 - r), n(r), n(r), n(x1 - r), n(y1),
        n(x0 + r), n(r), n(r), n(x0), n(y1 - r), n(y0 + r), n(r), n(r), n(x0 + r), n(y0)))


NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}


def _numbers(d: str, i: int, k: int, arc: bool):
    """k numbers from position i; in an arc the two flags are single digits that may touch the next number."""
    vals = []
    while len(vals) < k:
        while i < len(d) and d[i] in " ,\t\r\n":
            i += 1
        if arc and len(vals) in (3, 4):
            if i >= len(d) or d[i] not in "01":
                raise ValueError("bad arc flag")
            vals.append(float(d[i]))
            i += 1
            continue
        m = NUMBER.match(d, i)
        if not m:
            raise ValueError("short path")
        vals.append(float(m.group(0)))
        i = m.end()
    return vals, i


def path_commands(d: str):
    """Absolute commands [(letter, [numbers])] from any SVG path (relative forms, implicit repeats and compact arc
    flags resolved; S and T stay S and T with absolute points)."""
    out, i, cmd = [], 0, None
    x = y = sx = sy = 0.0
    while True:
        while i < len(d) and d[i] in " ,\t\r\n":
            i += 1
        if i >= len(d):
            break
        if d[i].isalpha():
            cmd = d[i]
            i += 1
            if cmd.upper() not in ARGS:
                raise ValueError("unknown path command " + cmd)
            if cmd in "Zz":
                out.append(("Z", []))
                x, y = sx, sy
                continue
        elif cmd is None or cmd in "Zz":
            raise ValueError("numbers without a command")
        up = cmd.upper()
        vals, i = _numbers(d, i, ARGS[up], up == "A")
        rel = cmd.islower()
        if up == "H":
            x = vals[0] + (x if rel else 0)
            out.append(("L", [x, y]))
        elif up == "V":
            y = vals[0] + (y if rel else 0)
            out.append(("L", [x, y]))
        elif up == "A":
            ex, ey = vals[5] + (x if rel else 0), vals[6] + (y if rel else 0)
            out.append(("A", vals[:5] + [ex, ey]))
            x, y = ex, ey
        else:
            pts = []
            for j in range(0, len(vals), 2):
                pts += [vals[j] + (x if rel else 0), vals[j + 1] + (y if rel else 0)]
            out.append((up, pts))
            x, y = pts[-2], pts[-1]
            if up == "M":
                sx, sy = x, y
                cmd = "l" if rel else "L"           # extra pairs after M are line-tos
    return out


def norm_path(d: str) -> str:
    """The path with absolute, explicit commands only (M L C S Q T A Z) and one-decimal numbers."""
    parts = []
    for c, v in path_commands(d):
        if c == "A":
            parts.append("A%s %s %s %d %d %s %s" % (n(v[0]), n(v[1]), n(v[2]), int(v[3]), int(v[4]), n(v[5]), n(v[6])))
        else:
            parts.append(c + " ".join(n(x) for x in v))
    return "".join(parts)


def path_map(d: str, scale: float, dx: float, dy: float) -> str:
    """The path scaled uniformly and moved: (x, y) -> (x * scale + dx, y * scale + dy)."""
    parts = []
    for c, v in path_commands(d):
        if c == "Z":
            parts.append("Z")
        elif c == "A":
            parts.append("A%s %s %s %d %d %s %s" % (n(v[0] * scale), n(v[1] * scale), n(v[2]), int(v[3]), int(v[4]),
                                                     n(v[5] * scale + dx), n(v[6] * scale + dy)))
        else:
            parts.append(c + " ".join(n(v[j] * scale + (dx if j % 2 == 0 else dy)) for j in range(len(v))))
    return "".join(parts)


def path_bounds(d: str):
    """The outline's box: C and Q curves are sampled (their control points may lie far outside); S, T and arcs
    count by their end points, which is close enough for fitting and checks."""
    xs, ys = [], []
    x = y = sx = sy = 0.0
    for c, v in path_commands(d):
        if c == "C" or c == "Q":
            ctrl = [(x, y)] + [(v[j], v[j + 1]) for j in range(0, len(v), 2)]
            for k in range(1, 17):
                t = k / 16.0
                pts = ctrl
                while len(pts) > 1:            # de Casteljau
                    pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(pts, pts[1:])]
                xs.append(pts[0][0])
                ys.append(pts[0][1])
        elif c != "Z":
            xs.append(v[-2])
            ys.append(v[-1])
        if c == "M":
            sx, sy = v[0], v[1]
        if c == "Z":
            x, y = sx, sy                          # a closed subpath returns to its start
        else:
            x, y = v[-2], v[-1]
    return min(xs), min(ys), max(xs), max(ys)


# ---------------------------------------------------------------- our own shapes
def leaf(x0, y0, angle, length, width) -> str:
    """A pointed leaf or feather from (x0, y0) along angle (degrees)."""
    a = math.radians(angle)
    ux, uy, px, py = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
    tx, ty = x0 + ux * length, y0 + uy * length
    mx, my = x0 + ux * length * 0.45, y0 + uy * length * 0.45
    return "M%s %sQ%s %s %s %sQ%s %s %s %sZ" % (
        n(x0), n(y0), n(mx + px * width), n(my + py * width), n(tx), n(ty),
        n(mx - px * width), n(my - py * width), n(x0), n(y0))


def capsule(x0, y0, angle, length, width) -> str:
    """A feather: a band from (x0, y0) along angle (degrees) ending in a rounded point."""
    a = math.radians(angle)
    ux, uy, px, py = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
    h = width / 2
    bx, by = x0 + ux * (length - width), y0 + uy * (length - width)      # where the tip starts to narrow
    tx, ty = x0 + ux * length, y0 + uy * length
    return "M%s %sL%s %sQ%s %s %s %sQ%s %s %s %sL%s %sZ" % (
        n(x0 + px * h * 0.6), n(y0 + py * h * 0.6), n(bx + px * h), n(by + py * h),
        n(tx + px * h * 0.9), n(ty + py * h * 0.9), n(tx), n(ty), n(tx - px * h * 0.2), n(ty - py * h * 0.2),
        n(bx - px * h), n(by - py * h), n(x0 - px * h * 0.6), n(y0 - py * h * 0.6))


def mirror_x(d: str) -> str:
    out = []
    for c, v in path_commands(d):
        if c == "Z":
            out.append("Z")
        elif c == "A":
            out.append("A%s %s %s %d %d %s %s" % (n(v[0]), n(v[1]), n(-v[2]), int(v[3]), 1 - int(v[4]), n(512 - v[5]), n(v[6])))
        else:
            out.append(c + " ".join(n(512 - v[j]) if j % 2 == 0 else n(v[j]) for j in range(len(v))))
    return "".join(out)


def subpaths(d: str) -> list:
    """Absolute commands split per subpath, each starting with its M."""
    out = []
    for c, v in path_commands(d):
        if c == "M" or not out:
            out.append([])
        out[-1].append((c, v))
    return out


def _signed_area(sub) -> float:
    pts, x, y = [], 0.0, 0.0
    for c, v in sub:
        if c == "Z":
            continue
        if c in ("C", "Q"):
            ctrl = [(x, y)] + [(v[j], v[j + 1]) for j in range(0, len(v), 2)]
            for k in range(1, 9):
                t, q = k / 8.0, ctrl
                while len(q) > 1:
                    q = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(q, q[1:])]
                pts.append(q[0])
        else:
            pts.append((v[-2], v[-1]))
        x, y = v[-2], v[-1]
    return sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts))) / 2


def _reverse(sub) -> list:
    """The same outline drawn the other way round (M, L, Q, C and A only)."""
    pts = [(sub[0][1][0], sub[0][1][1])]
    segs = []
    for c, v in sub[1:]:
        if c == "Z":
            continue
        start = pts[-1]
        segs.append((c, v, start))
        pts.append((v[-2], v[-1]))
    out = [("M", list(pts[-1]))]
    for c, v, start in reversed(segs):
        if c == "L":
            out.append(("L", list(start)))
        elif c == "Q":
            out.append(("Q", [v[0], v[1], start[0], start[1]]))
        elif c == "C":
            out.append(("C", [v[2], v[3], v[0], v[1], start[0], start[1]]))
        elif c == "A":
            out.append(("A", [v[0], v[1], v[2], v[3], 1 - v[4], start[0], start[1]]))
        else:
            raise ValueError("cannot reverse " + c)
    out.append(("Z", []))
    return out


def clockwise(d: str) -> str:
    """Every subpath turned to the same direction, so overlapping parts add up under the nonzero rule instead of
    cutting holes into each other."""
    out = []
    for sub in subpaths(d):
        if _signed_area(sub) < 0:
            sub = _reverse(sub)
        for c, v in sub:
            if c == "Z":
                out.append("Z")
            elif c == "A":
                out.append("A%s %s %s %d %d %s %s" % (n(v[0]), n(v[1]), n(v[2]), int(v[3]), int(v[4]), n(v[5]), n(v[6])))
            else:
                out.append(c + " ".join(n(t) for t in v))
    return "".join(out)


def wing(mirror: bool, lift: float) -> str:
    """A right wing: seven feathers drooping from the shoulder line, under a covert. mirror gives the left wing."""
    parts = []
    for i in range(7):
        ang = -28 - lift + i * 11
        length = 236 - i * 20
        parts.append(capsule(268 + i * 9, 222 + i * 14, ang, length, 44))
    a = math.radians(4 - lift)
    cx, cy = 300 + 60 * math.cos(a), 262 + 60 * math.sin(a)
    cov = [(cx + 112 * math.cos(math.radians(t)) * math.cos(a) - 70 * math.sin(math.radians(t)) * math.sin(a),
            cy + 112 * math.cos(math.radians(t)) * math.sin(a) + 70 * math.sin(math.radians(t)) * math.cos(a))
           for t in range(0, 360, 30)]
    d = clockwise("".join(parts) + smooth(cov))
    return clockwise(mirror_x(d)) if mirror else d


def laurel_branch(mirror: bool, start: float, end: float) -> str:
    out = []
    cx, cy, r = 256, 256, 196
    steps = 9
    for i in range(steps):
        t = start + (end - start) * i / (steps - 1)
        a = math.radians(t)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        tangent = t + (90 if end < start else -90)
        out.append(leaf(x, y, tangent + 35, 70, 17))
        out.append(leaf(x, y, tangent - 35, 70, 17))
    # the stem: a thin band along the arc
    a0, a1 = math.radians(start), math.radians(end)
    large = 1 if abs(end - start) > 180 else 0
    sweep_out = 1 if end > start else 0
    ro, ri = r + 5, r - 5
    stem = "M%s %sA%s %s 0 %d %d %s %sL%s %sA%s %s 0 %d %d %s %sZ" % (
        n(cx + ro * math.cos(a0)), n(cy + ro * math.sin(a0)), n(ro), n(ro), large, sweep_out,
        n(cx + ro * math.cos(a1)), n(cy + ro * math.sin(a1)), n(cx + ri * math.cos(a1)), n(cy + ri * math.sin(a1)),
        n(ri), n(ri), large, 1 - sweep_out, n(cx + ri * math.cos(a0)), n(cy + ri * math.sin(a0)))
    d = clockwise(stem + "".join(out))
    return clockwise(mirror_x(d)) if mirror else d


def shapes() -> dict:
    s = {}

    def add(sid, name, cat, d, rule=None):
        s[sid] = {"n": name, "cat": cat, "d": d}
        if rule:
            s[sid]["rule"] = rule

    # shields
    add("shield-heater", "Heater shield", "shields", "M96 40H416V230C416 360 340 430 256 480C172 430 96 360 96 230Z")
    add("shield-wide", "Wide heater", "shields", "M56 48H456V220C456 360 364 440 256 484C148 440 56 360 56 220Z")
    add("shield-round", "Round-bottom shield", "shields", "M88 40H424V296A168 168 0 0 1 88 296Z")
    add("shield-arched", "Arched shield", "shields", "M80 72Q256 8 432 72V250C432 370 350 440 256 484C162 440 80 370 80 250Z")
    add("shield-kite", "Kite shield", "shields", "M256 24C350 24 420 90 420 180C420 300 330 410 256 488C182 410 92 300 92 180C92 90 162 24 256 24Z")
    add("shield-scutum", "Scutum", "shields", rounded_rect(128, 24, 384, 488, 48))
    add("shield-tower", "Tower shield", "shields", "M104 32H408V420L256 488L104 420Z")
    add("shield-tactical", "Tactical shield", "shields", "M256 24L440 92V260C440 370 360 440 256 488C152 440 72 370 72 260V92Z")
    add("shield-notched", "Notched shield", "shields", "M72 40H200L256 80L312 40H440V250C440 370 350 440 256 484C162 440 72 370 72 250Z")
    add("shield-concave", "Concave shield", "shields", "M64 40H448Q400 160 448 280C420 380 340 440 256 484C172 440 92 380 64 280Q112 160 64 40Z")
    add("shield-crest", "Crest", "shields", "M96 72Q256 0 416 72Q456 280 256 488Q56 280 96 72Z")
    add("shield-badge", "Police badge", "shields", poly(star(12, 232, 188, start=-90)))
    # circles and rings
    add("circle", "Circle", "circles", circle(256, 256, 232))
    add("ring", "Ring", "circles", circle(256, 256, 232) + circle(256, 256, 176), "evenodd")
    add("ring-thin", "Thin ring", "circles", circle(256, 256, 232) + circle(256, 256, 208), "evenodd")
    add("ring-double", "Double ring", "circles", circle(256, 256, 232) + circle(256, 256, 212) + circle(256, 256, 192)
        + circle(256, 256, 160), "evenodd")
    gear = []
    for t in range(24):                                  # 24 teeth: root, tip, tip, root
        for off, r in ((-6.0, 206), (-3.5, 232), (3.5, 232), (6.0, 206)):
            a = math.radians(-90 + t * 15 + off)
            gear.append((256 + r * math.cos(a), 256 + r * math.sin(a)))
    add("ring-gear", "Gear ring", "circles", poly(gear) + circle(256, 256, 160), "evenodd")
    add("ring-dotted", "Dotted ring", "circles", "".join(circle(256 + 216 * math.cos(math.radians(i * 15)),
                                                                256 + 216 * math.sin(math.radians(i * 15)), 14) for i in range(24)))
    # polygons
    names = {3: "Triangle", 5: "Pentagon", 6: "Hexagon", 7: "Heptagon", 8: "Octagon", 9: "Nonagon", 10: "Decagon",
             11: "Hendecagon", 12: "Dodecagon"}
    for k in (3, 5, 6, 7, 8, 9, 10, 11, 12):
        start = -90 if k != 8 else -90 + 22.5
        add("poly-%d" % k, names[k], "polygons", poly(regular(k, 232 if k != 3 else 256, cy=256 if k != 3 else 296, start=start)))
    add("square", "Square", "polygons", "M64 64H448V448H64Z")
    add("diamond", "Diamond", "polygons", poly(regular(4, 240)))
    add("square-rounded", "Rounded square", "polygons", rounded_rect(56, 56, 456, 456, 72))
    # stars
    inner = {4: 0.36, 5: 0.42, 6: 0.5, 7: 0.52, 8: 0.56, 9: 0.6, 10: 0.62, 11: 0.64, 12: 0.66}
    for k in range(4, 13):
        add("star-%d" % k, "%d-point star" % k, "stars", poly(star(k, 240, 240 * inner[k])))
    add("sunburst", "Sunburst", "stars", poly(star(24, 240, 168)))
    # banners and ribbons
    add("ribbon", "Ribbon", "banners", "M16 232H120V320H16L52 276Z" "M496 232H392V320H496L460 276Z"
                                     "M96 208H416V296H96Z" "M96 296L120 320V296Z" "M416 296L392 320V296Z")
    add("ribbon-arched", "Arched ribbon", "banners", "M72 288Q256 176 440 288V376Q256 264 72 376Z"
                                                    "M24 316L84 296V384L24 404L48 360Z" "M488 316L428 296V384L488 404L464 360Z")
    add("scroll", "Scroll", "banners", "M104 192H408V320H104Z" + circle(104, 256, 64) + circle(408, 256, 64))
    add("pennant", "Pennant", "banners", "M64 48H88V488H64Z" "M88 64L456 168L88 272Z")
    add("swallowtail", "Swallowtail flag", "banners", "M64 48H88V488H64Z" "M88 64H456L384 168L456 272H88Z")
    add("banner-vertical", "Hanging banner", "banners", "M120 24H392V440L256 376L120 440Z")
    # chevrons
    add("chevron", "Chevron", "chevrons", "M56 280L256 112L456 280V384L256 216L56 384Z")
    add("chevron-double", "Double chevron", "chevrons", "M56 216L256 56L456 216V304L256 144L56 304Z"
                                                        "M56 352L256 192L456 352V440L256 280L56 440Z")
    add("chevron-triple", "Triple chevron", "chevrons", "M56 176L256 32L456 176V244L256 100L56 244Z"
                                                        "M56 296L256 152L456 296V364L256 220L56 364Z"
                                                        "M56 416L256 272L456 416V484L256 340L56 484Z")
    add("chevron-rocker", "Chevrons and rocker", "chevrons", "M56 160L256 32L456 160V224L256 96L56 224Z"
                                                             "M56 264L256 136L456 264V328L256 200L56 328Z"
                                                             "M56 376Q256 312 456 376V440Q256 376 56 440Z")
    add("spearhead", "Spearhead", "chevrons", "M256 32L464 304H352L256 176L160 304H48Z" "M256 232L392 440H120Z")
    # wings
    add("wings", "Wings", "wings", wing(False, 0) + wing(True, 0))
    add("wings-raised", "Raised wings", "wings", wing(False, 30) + wing(True, 30))
    add("wing", "Single wing", "wings", path_map(wing(False, 10), 1.0, -110, 0))
    # laurels
    add("laurel", "Laurel wreath", "laurels", laurel_branch(False, 104, 296) + laurel_branch(True, 104, 296))
    add("laurel-low", "Low laurels", "laurels", laurel_branch(False, 104, 230) + laurel_branch(True, 104, 230))
    # frames
    add("frame-square", "Square frame", "frames", "M48 48H464V464H48Z" "M96 96H416V416H96Z", "evenodd")
    add("frame-rounded", "Rounded frame", "frames", rounded_rect(48, 48, 464, 464, 72) + rounded_rect(96, 96, 416, 416, 40), "evenodd")
    add("frame-hexagon", "Hexagon frame", "frames", poly(regular(6, 236)) + poly(regular(6, 188)), "evenodd")
    add("frame-octagon", "Octagon frame", "frames", poly(regular(8, 236, start=-67.5)) + poly(regular(8, 188, start=-67.5)), "evenodd")
    add("frame-diamond", "Diamond frame", "frames", poly(regular(4, 244)) + poly(regular(4, 188)), "evenodd")
    add("frame-shield", "Shield frame", "frames", "M96 40H416V230C416 360 340 430 256 480C172 430 96 360 96 230Z"
                                                  "M136 80H376V230C376 330 320 390 256 432C192 390 136 330 136 230Z", "evenodd")
    # the starter emblems, as the website and launcher draw them (64 x 68 box, centre 32 34)
    for i, d in enumerate(EMBLEM_SHAPES):
        add("emblem-%d" % i, EMBLEM_NAMES[i], "emblems", path_map(d, 7.0, 256 - 32 * 7.0, 256 - 34 * 7.0))
    return s


# ---------------------------------------------------------------- patterns (c2 drawn over a c1 tile; d3 in c3)
def blob(rng, cx, cy, r, points=9) -> list:
    pts = []
    for i in range(points):
        a = 2 * math.pi * i / points
        rr = r * rng.uniform(0.6, 1.25)
        pts.append((cx + rr * math.cos(a) * rng.uniform(0.9, 1.6), cy + rr * math.sin(a)))
    return pts


def smooth(pts) -> str:
    """A closed Catmull-Rom curve through the points, as cubic Beziers."""
    k = len(pts)
    d = "M%s %s" % (n(pts[0][0]), n(pts[0][1]))
    for i in range(k):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % k], pts[(i + 2) % k]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += "C%s %s %s %s %s %s" % (n(c1[0]), n(c1[1]), n(c2[0]), n(c2[1]), n(p2[0]), n(p2[1]))
    return d + "Z"


def tiled(d_fn, w, h):
    """A shape drawn at its place and at every wrap-around offset, so the tile repeats without seams."""
    return "".join(d_fn(ox, oy) for ox in (-w, 0, w) for oy in (-h, 0, h))


def patterns() -> dict:
    p = {}
    rng = random.Random(1201)

    def add(pid, name, w, h, d, d3=None):
        p[pid] = {"n": name, "w": w, "h": h, "d": d}
        if d3:
            p[pid]["d3"] = d3

    add("stripes", "Stripes", 32, 32, "M0 0H16V32H0Z")
    add("stripes-wide", "Wide stripes", 96, 96, "M0 0H56V96H0Z")
    add("chevrons", "Chevrons", 64, 32, "M0 0L32 16L64 0V12L32 28L0 12Z")
    r = 16.0
    w = math.sqrt(3) * r

    def hex_ring(cx, cy):
        return poly(regular(6, r, cx, cy)) + poly(list(reversed(regular(6, r - 3, cx, cy))))
    add("hex", "Hex", round(w, 2), 48, "".join(hex_ring(cx, cy) for cx, cy in
                                               ((0, 0), (w, 0), (w / 2, 24), (0, 48), (w, 48), (-w / 2, 24), (w * 1.5, 24))))
    add("carbon", "Carbon fibre", 16, 16, "M0 0H8V4H0Z" "M8 0H12V8H8Z" "M0 8H4V16H0Z" "M8 12H16V16H8Z", None)
    # camo: two colours of soft blobs over the base
    add("camo-woodland", "Woodland camo", 256, 256,
        "".join(tiled(lambda ox, oy, b=b: smooth([(x + ox, y + oy) for x, y in b]), 256, 256)
                for b in [blob(rng, rng.uniform(0, 256), rng.uniform(0, 256), rng.uniform(20, 34)) for _ in range(11)]),
        "".join(tiled(lambda ox, oy, b=b: smooth([(x + ox, y + oy) for x, y in b]), 256, 256)
                for b in [blob(rng, rng.uniform(0, 256), rng.uniform(0, 256), rng.uniform(12, 22)) for _ in range(10)]))
    add("camo-desert", "Desert camo", 256, 256,
        "".join(tiled(lambda ox, oy, b=b: smooth([(x + ox, y + oy) for x, y in b]), 256, 256)
                for b in [blob(rng, rng.uniform(0, 256), rng.uniform(0, 256), rng.uniform(30, 46), 7) for _ in range(6)]),
        "".join(tiled(lambda ox, oy, c=c: circle(c[0] + ox, c[1] + oy, c[2]), 256, 256)
                for c in [(rng.uniform(0, 256), rng.uniform(0, 256), rng.uniform(3, 6)) for _ in range(26)]))
    cells2, cells3 = [], []
    for y in range(0, 128, 8):
        for x in range(0, 128, 8):
            u, w = 2 * math.pi * x / 128, 2 * math.pi * y / 128      # whole periods across the tile: no seams
            v = math.sin(2 * u + w) + 0.8 * math.sin(3 * w - u) + rng.uniform(-0.6, 0.6)
            if v > 0.55:
                cells2.append("M%d %dh8v8h-8Z" % (x, y))
            elif v < -0.75:
                cells3.append("M%d %dh8v8h-8Z" % (x, y))
    add("camo-digital", "Digital camo", 128, 128, "".join(cells2), "".join(cells3))

    def stripe(x, y, length, width):
        return "M%s %sQ%s %s %s %sQ%s %s %s %sZ" % (n(x), n(y), n(x + length / 2), n(y - width), n(x + length), n(y),
                                                    n(x + length / 2), n(y + width * 0.4), n(x), n(y))
    add("camo-tiger", "Tiger stripe", 256, 128,
        "".join(tiled(lambda ox, oy, s=s: stripe(s[0] + ox, s[1] + oy, s[2], s[3]), 256, 128)
                for s in [(rng.uniform(0, 256), rng.uniform(0, 128), rng.uniform(60, 120), rng.uniform(8, 14)) for _ in range(12)]),
        "".join(tiled(lambda ox, oy, s=s: stripe(s[0] + ox, s[1] + oy, s[2], s[3]), 256, 128)
                for s in [(rng.uniform(0, 256), rng.uniform(0, 128), rng.uniform(30, 60), rng.uniform(4, 8)) for _ in range(8)]))
    add("dots", "Dots", 24, 24, circle(6, 6, 4) + circle(18, 18, 4))
    add("checks", "Checks", 32, 32, "M0 0H16V16H0Z" "M16 16H32V32H16Z")
    add("scales", "Scales", 32, 32, "".join("M%s %sA16 16 0 0 1 %s %sL%s %sA12 12 0 0 0 %s %sZ" % (
        n(x - 16), n(y), n(x + 16), n(y), n(x + 12), n(y), n(x - 12), n(y))
        for x, y in ((16, 16), (0, 32), (32, 32), (16, 48), (0, 0), (32, 0))))
    lines = []
    for _ in range(70):
        x, y, ln = rng.uniform(0, 128), rng.randrange(0, 64), rng.uniform(20, 90)
        lines.append(tiled(lambda ox, oy, x=x, y=y, ln=ln: "M%s %sh%sv1h-%sZ" % (n(x + ox), n(y + oy), n(ln), n(ln)), 128, 64))
    add("brushed", "Brushed metal", 128, 64, "".join(lines))
    noise = []
    for y in range(0, 64, 2):
        for x in range(0, 64, 2):
            if rng.random() < 0.3:
                noise.append("M%d %dh2v2h-2Z" % (x, y))
    add("noise", "Noise", 64, 64, "".join(noise))
    add("crosshatch", "Crosshatch", 16, 16, "M0 0L2 0L16 14L16 16L14 16L0 2Z" "M14 0L16 0L16 2L2 16L0 16L0 14Z")
    add("diamond-plate", "Diamond plate", 32, 32, "M6 2L10 6L4 14L0 10Z" "M22 18L26 22L20 30L16 26Z"
                                                  "M26 2L32 10L28 14L22 6Z" "M10 18L16 26L12 30L6 22Z")
    return p


# ---------------------------------------------------------------- sources
def fetch(cache: str, key: str) -> bytes:
    url, sha = SOURCES[key]
    path = os.path.join(cache, os.path.basename(url))
    if not os.path.exists(path):
        os.makedirs(cache, exist_ok=True)
        with urllib.request.urlopen(url, timeout=60) as r:       # noqa: S310 (a fixed https URL)
            data = r.read()
        with open(path + ".part", "wb") as f:
            f.write(data)
        os.replace(path + ".part", path)
    data = open(path, "rb").read()
    if hashlib.sha256(data).hexdigest() != sha:
        raise SystemExit("%s: checksum does not match the pinned one; refusing to use it" % key)
    return data


def member(tgz: bytes, name: str) -> bytes:
    """One file out of a package tarball, read in memory (nothing is extracted to disk)."""
    with tarfile.open(fileobj=io.BytesIO(tgz), mode="r:gz") as t:
        m = t.getmember("package/" + name)
        if not m.isfile():
            raise SystemExit("unexpected member type: " + name)
        return t.extractfile(m).read()


def icons(cache: str) -> tuple[dict, dict]:
    data = json.loads(member(fetch(cache, "game-icons"), "icons.json"))
    if data.get("width", 512) != 512 or data.get("height", 512) != 512:
        raise SystemExit("game-icons: the icon box is no longer 512")
    out, seen = {}, set()
    for cat, names in ICON_PICKS.items():
        for name in names.split():
            if name in seen:
                raise SystemExit("icon picked twice: " + name)
            seen.add(name)
            body = data["icons"][name]["body"]
            m = re.fullmatch(r'<path fill="currentColor" d="([^"]+)"/>', body)
            if not m:
                raise SystemExit("icon %s is not a single path" % name)
            d = norm_path(m.group(1))
            out[name] = {"n": name.replace("-", " ").capitalize(), "cat": cat, "d": d, "src": "gi"}
    credit = {"gi": {"title": "game-icons.net", "url": "https://game-icons.net/",
                     "licence": "CC BY 3.0", "licenceUrl": "https://creativecommons.org/licenses/by/3.0/",
                     "by": "Lorc, Delapouite and the game-icons.net contributors"}}
    return out, credit


def font_outlines(cache: str) -> tuple[dict, dict]:
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.ttLib import TTFont
    fonts, credits = {}, {}
    for fid, (name, fname) in FONTS.items():
        tgz = fetch(cache, fid)
        f = TTFont(io.BytesIO(member(tgz, "files/" + fname)))
        upm = f["head"].unitsPerEm
        cmap = f.getBestCmap()
        gs = f.getGlyphSet()
        os2 = f["OS/2"]
        glyphs = {}
        for ch in CHARS:
            gname = cmap.get(ord(ch))
            if not gname:
                continue
            pen = SVGPathPen(gs, ntos=n)
            gs[gname].draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))     # y down, baseline at 0
            d = norm_path(pen.getCommands()) if pen.getCommands() else ""
            if set(re.findall(r"[A-Za-z]", d)) - set("MLQCZ"):
                raise SystemExit("%s %r: glyph outline uses more than M L Q C Z" % (fid, ch))
            glyphs[ch] = [round(gs[gname].width), d]
        cap = getattr(os2, "sCapHeight", 0) or round(upm * 0.7)
        fonts[fid] = {"n": name, "upm": upm, "asc": os2.sTypoAscender, "desc": os2.sTypoDescender, "cap": cap, "g": glyphs}
        credits["font-" + fid] = {"title": name, "url": "https://fontsource.org/fonts/" + fid, "licence": "SIL Open Font License 1.1",
                                  "licenceUrl": "https://openfontlicense.org/"}
    return fonts, credits


def letter_icons(fonts: dict) -> dict:
    """A to Z and 0 to 9 from Black Ops One, each centred and fitted to a 400 px tall box."""
    f = fonts["black-ops-one"]
    out = {}
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
        d = f["g"][ch][1]
        x0, y0, x1, y1 = path_bounds(d)
        k = min(400.0 / (y1 - y0), 400.0 / (x1 - x0))
        dx, dy = 256 - (x0 + x1) / 2 * k, 256 - (y0 + y1) / 2 * k
        out["letter-" + ch.lower()] = {"n": ch, "cat": "letters", "d": path_map(d, k, dx, dy)}
    return out


def emblem_icons() -> dict:
    out = {}
    for i, d in enumerate(EMBLEM_ICONS):
        out["emblem-%d" % i] = {"n": EMBLEM_ICON_NAMES[i], "cat": "emblems",
                                "d": path_map(d, 7.0, 256 - 32 * 7.0, 256 - 34 * 7.0), "rule": "evenodd"}
    return out


def build(cache: str) -> dict:
    fonts, font_credits = font_outlines(cache)
    gi, gi_credit = icons(cache)
    ic = {}
    ic.update(emblem_icons())
    ic.update(letter_icons(fonts))
    for k, v in gi.items():
        if k in ic:
            raise SystemExit("icon id clash: " + k)
        ic[k] = v
    sh = shapes()
    pt = patterns()
    for v in pt.values():
        for key in ("d", "d3"):
            if key in v:
                v[key] = norm_path(v[key])
    for table in (sh, ic):
        for k, v in table.items():
            v["d"] = norm_path(v["d"])                 # the accounts service moves these without a full parser
            x0, y0, x1, y1 = path_bounds(v["d"])
            if x0 < -16 or y0 < -16 or x1 > 528 or y1 > 528:
                raise SystemExit("%s reaches far outside the canvas" % k)
    cats = {}
    for table in (sh, ic):
        for v in table.values():
            cats[v["cat"]] = CATEGORY_NAMES[v["cat"]]
    credits = dict(gi_credit)
    credits.update(font_credits)
    return {"v": LIB_VERSION, "canvas": CANVAS, "categories": cats, "shapes": sh, "icons": ic, "patterns": pt,
            "fonts": fonts, "credits": credits}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cache", default=os.path.expanduser("~/.cache/tcp-logo-src"))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    lib = build(a.cache)
    text = json.dumps(lib, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    with open(a.out + ".part", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(a.out + ".part", a.out)
    print("%s: %d shapes, %d icons, %d patterns, %d fonts, %d KB" % (
        a.out, len(lib["shapes"]), len(lib["icons"]), len(lib["patterns"]), len(lib["fonts"]), len(text.encode()) // 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
