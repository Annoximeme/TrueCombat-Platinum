"""Animation rows and the TC:E human_base.script row picker, ported from game_src/native/tcp_anim_script.h and
tcp_player_models.h (pmParseAninc, asParse, asFirst) so the audit sees the rows the game really plays."""
import re

MOVES = ["", "idle", "idlecr", "walk", "walkbk", "walkcr", "walkcrbk", "run", "runbk", "swim", "swimbk", "straferight",
         "strafeleft", "turnright", "turnleft", "climbup", "climbdown", "fallen", "prone", "pronebk", "idleprone",
         "idlecrturnright", "idlecrturnleft"]
EVENTS = ["fireweapon", "fireweapon2", "fireweaponprone", "fireweapon2prone", "raiseweapon", "raiseweaponprone", "reload",
          "reloadprone", "jump", "jumpbk", "climbmount", "climbdismount", "death", "pain"]
# 0.49b qagame pickup names by weapon id (tcp_anim_script.h asPickup)
PICKUP = {1: "Knife", 2: "Luger", 3: "MICRO UZI", 4: "Grenade", 5: "GENERIC_TH1", 6: "GENERIC_TH2", 7: "Colt", 8: "MP5",
          9: "Pineapple", 10: "MAC 10", 11: "Syringe", 12: "Ammo Pack", 13: "GENERIC_TH3", 14: "sp5 pistol",
          15: "Dynamite Weapon", 19: "medicheal", 20: "Binoculars", 21: "Special", 22: "smokeGrenade", 23: "K43",
          24: "M1 Garand", 25: "Garand", 26: "Landmine", 27: "Satchel Charge", 28: "Satchel Charge Detonator",
          29: "Tripmine", 30: "Smoke Bomb", 31: "Mobile MG42", 32: "K43 Rifle", 33: "AKSU-74 SD", 35: "Mortar",
          37: "Akimbo Colt", 38: "Akimbo Luger", 39: "Glock", 40: "Deagle", 41: "MP5SD", 42: "UMP45", 43: "AK-47",
          44: "M4", 45: "AKSU-74", 46: "R93", 47: "PSG-1", 48: "M590C", 49: "M3S90", 50: "G3", 51: "M76",
          52: "Silenced Colt", 53: "Silenced Akimbo Colt", 54: "Silenced Akimbo Luger", 55: "GPG40", 56: "GPG40A",
          57: "M1 Garand Scope", 58: "K43 Rifle Scope", 59: "FG42 Scope", 60: "Mounted Mortar",
          61: "Adrenaline Syringe", 62: "Mobile MG42 Bipod", 63: "Artillery"}


def same(a, b):
    return a.lower() == b.lower()


class Row:
    __slots__ = ('name', 'mdx', 'first', 'count', 'loop', 'fps')

    def __init__(self, name, mdx, first, count, loop, fps):
        self.name, self.mdx, self.first, self.count, self.loop, self.fps = name, mdx, first, count, loop, fps


def parse_aninc(text, mdx, rows):
    """pmParseAninc: 'name first length looping fps movespeed transition reversed'; first name wins (pmFindAnim)."""
    for line in text.splitlines():
        line = line.split('//')[0]
        t = line.split()
        if len(t) >= 5 and re.match(r'^[A-Za-z_]\w*$', t[0]) and re.match(r'^-?\d+$', t[1]) and re.match(r'^\d+$', t[2]):
            if not any(same(r.name, t[0]) for r in rows):
                rows.append(Row(t[0], mdx, int(t[1]), int(t[2]), int(t[3]), int(float(t[4])) or 20))


def load_rows(vfs):
    rows = []
    parse_aninc(vfs.read('animations/human/base/body.aninc').decode('latin1'), 'animations/human/base/body.mdx', rows)
    anim = vfs.read('animations/human_base.anim').decode('latin1')
    for m in re.finditer(r'animfile\s+"([^"]+)"\s*\{\s*#include\s+"([^"]+)"', anim):
        mdx, inc = m.group(1), m.group(2)
        if inc.endswith('/body.aninc') or not vfs.exists(inc):
            continue
        parse_aninc(vfs.read(inc).decode('latin1'), mdx, rows)
    # 0.40.0 sprint (pmLoadSprint): the Remastered z_remaster_anim pak adds sprint.aninc / sprint.mdx (row sprint_2h)
    if vfs.exists('animations/human/base/sprint.aninc'):
        parse_aninc(vfs.read('animations/human/base/sprint.aninc').decode('latin1'), 'animations/human/base/sprint.mdx', rows)
    return {r.name.lower(): r for r in rows}


class Item:
    def __init__(self):
        self.weapons = 0; self.moves = 0; self.firing = -1; self.underhand = -1; self.stunned = -1
        self.impact = -1; self.never = False; self.cmds = []


class Script:
    """asParse + asFirst. cmds are (legs row name or None, torso row name or None)."""

    def __init__(self, text):
        self.sets = []           # (name, weapons bits, moves bits)
        self.moves = {m: [] for m in MOVES[1:]}
        self.events = {e: [] for e in EVENTS}
        text = re.sub(r'//[^\n]*', ' ', text)
        text = re.sub(r'/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m.group(0)), text, flags=re.S)
        self._parse(text)

    def weapon_bits(self, name):
        if same(name, 'none'):
            return 1
        for n, w, m in self.sets:
            if w and same(n, name):
                return w
        for i, n in PICKUP.items():
            if same(n, name):
                return 1 << i
        return 0

    def move_bits(self, name):
        for n, w, m in self.sets:
            if m and same(n, name):
                return m
        for i, n in enumerate(MOVES):
            if i and same(n, name):
                return 1 << i
        return 0

    @staticmethod
    def _split_and(s):
        return [p.strip() for p in s.split(' AND ') if p.strip()]

    def _define(self, line):
        m = re.match(r'set\s+(\S+)\s+(\S+)\s*=(.*)$', line)
        if not m:
            return
        kind, name, rest = m.groups()
        w = mv = 0
        for x in self._split_and(rest):
            if same(kind, 'movetype'):
                mv |= self.move_bits(x)
            else:
                w |= self.weapon_bits(x)
        self.sets.append((name, w, mv))

    def _conditions(self, it, text):
        for part in text.split(','):
            part = part.strip()
            if not part:
                continue
            bits = part.split(None, 1)              # sscanf("%31s") then the rest: spaces or tabs
            typ, value = bits[0], (bits[1].strip() if len(bits) > 1 else '')
            if same(typ, 'default'):
                pass
            elif same(typ, 'weapons'):
                for x in self._split_and(value):
                    it.weapons |= self.weapon_bits(x)
                if not it.weapons:
                    it.never = True
            elif same(typ, 'movetype'):
                for x in self._split_and(value):
                    it.moves |= self.move_bits(x)
                if not it.moves:
                    it.never = True
            elif same(typ, 'firing'):
                it.firing = 1
            elif same(typ, 'underhand'):
                it.underhand = 1
            elif same(typ, 'stunned'):
                it.stunned = 1
            elif same(typ, 'impact_point'):
                names = ['', 'head', 'chest', 'gut', 'groin', 'shoulder_right', 'shoulder_left', 'knee_right', 'knee_left']
                it.impact = 0
                for i in range(1, 9):
                    if same(names[i], value):
                        it.impact = i
            else:
                it.never = True      # enemy_position, mounted, gen_bitflag, ...: never set for players

    @staticmethod
    def _command(it, text):
        w = text.split()
        legs = torso = None; any_ = False
        for i in range(0, len(w) - 1, 2):
            k, a = w[i], w[i + 1]
            if same(k, 'both'):
                legs = torso = a; any_ = True
            elif same(k, 'legs'):
                legs = a; any_ = True
            elif same(k, 'torso'):
                torso = a; any_ = True
        if any_:
            it.cmds.append((legs, torso))

    def _parse(self, buf):
        sec = None; depth = 0; state = False; target = None; item = None; pending = ''
        tokens = re.findall(r'\{|\}|[^{}\n]+', buf)
        for tok in tokens:
            if tok == '{':
                depth += 1
                list_level = 2 if sec == 'ANIMS' else 1
                if sec == 'ANIMS' and depth == 1:
                    state = same(pending, 'STATE COMBAT')
                if (sec == 'ANIMS' and state and depth == list_level) or (sec == 'EVENTS' and depth == list_level):
                    target = None
                    key = pending.strip().lower()
                    if sec == 'ANIMS' and key in self.moves:
                        target = self.moves[key]
                    elif sec == 'EVENTS' and key in self.events:
                        target = self.events[key]
                if ((sec == 'ANIMS' and state) or sec == 'EVENTS') and depth == list_level + 1 and target is not None:
                    item = Item(); self._conditions(item, pending); target.append(item)
                pending = ''
                continue
            if tok == '}':
                list_level = 2 if sec == 'ANIMS' else 1
                if depth == list_level + 1:
                    item = None
                if depth == list_level:
                    target = None
                depth = max(0, depth - 1)
                continue
            line = tok.strip()
            if not line:
                continue
            if depth == 0:
                if line == 'DEFINES':
                    sec = 'DEFINES'; continue
                if line == 'ANIMATIONS':
                    sec = 'ANIMS'; continue
                if line == 'EVENTS':
                    sec = 'EVENTS'; continue
                if sec == 'DEFINES' and line.startswith('set '):
                    self._define(line); continue
            if item is not None and depth == (3 if sec == 'ANIMS' else 2):
                self._command(item, line)
            else:
                pending = line

    @staticmethod
    def first(items, anim_id, move=None, firing=0, underhand=0, impact=0, stunned=0):
        """asFirst: the first item whose conditions pass (asCond_t fields default as the game sends them for a rifleman)."""
        mi = MOVES.index(move) if move else 0
        for it in items:
            if it.never or not it.cmds:
                continue
            if it.weapons and not (0 <= anim_id < 64 and (it.weapons >> anim_id) & 1):
                continue
            if it.moves and not ((it.moves >> mi) & 1):
                continue
            if it.firing >= 0 and it.firing != firing:
                continue
            if it.underhand >= 0 and it.underhand != underhand:
                continue
            if it.stunned >= 0 and it.stunned != stunned:
                continue
            if it.impact >= 0 and it.impact != impact:
                continue
            return it
        return None
