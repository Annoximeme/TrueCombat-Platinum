#!/usr/bin/env python3
"""Third-person grip audit: is the support hand on the handguard of every two-handed gun, in every row and blend a
rifleman can show?

Reads the game data the way the game does (vfs.py: pk3 order, .weap thirdPerson models, .mdc/.md3 fallback, red-dot
world models), the rows from human_base.script through a port of the game's picker (anim.py), the skeleton with the
engine's bone maths (skel.py: R_CalcBone, LocalAddScaledMatrixTransformVectorTranslate, R_GetBoneTag), and the current
per-gun trim table from tcp_native_weapons.h (the 0.39.0 pmGrip3p tilt).

Measured per sample, in the gun's frame (x forward along the barrel, y left, z up):
  palm   the centre of the left hand's palm-side vertexes as skinned (chosen once on the body mesh) and the palm normal
         (the hand bone's +y axis);
  gap    gun underside above the palm minus the palm height (+ = palm hangs below the gun, - = palm inside the gun);
  along  palm x against the gun's support band (grip sheet, or the automatic proposal);
  side   |palm y|; tilt = angle between the palm normal and the gun's up axis.
Rules (plan section D): -0.4 <= gap <= 0.3, band lo <= x <= band hi, side <= 0.5, tilt <= 25 deg, and in a held row the
palm stays within 0.4 units of one place on the gun (no drift; frame-to-frame steps are below the MDX angle
quantisation, so the spread is measured, not the speed). Rows where the hand works elsewhere (reload,
raise, pain, swim, climb, crawl, death) are listed, not judged.

Usage:
  grip_audit.py --etmain DIR --tcetest DIR --native DIR [--sheet FILE] [--out DIR] [--gate]
  grip_audit.py --selftest ...same data args...
DIR may hold *.pk3 files or folders of extracted pk3s named like the pk3. --native = game_src/native.
Exit 0 = pass (or report only without --gate), 1 = a held sample failed with --gate, 2 = self-test failed / bad input.
"""
import argparse
import json
import math
import os
import re
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim      # noqa: E402
import gunshape  # noqa: E402
import ik        # noqa: E402
import md3lib    # noqa: E402
import skel      # noqa: E402
import vfs as vfsmod  # noqa: E402

RULES = dict(gap_min=-0.4, gap_max=0.3, side_max=0.5, tilt_max=25.0, spread_max=0.4)
PIVOT = np.array([1.5, 0.0, -2.3])     # pmGrip3p pivot in tag_weapon space
HOLD_MOVES = ['idle', 'idlecr', 'walk', 'walkbk', 'walkcr', 'walkcrbk', 'run', 'runbk', 'straferight', 'strafeleft',
              'idleprone']
FREE_MOVES = ['prone', 'pronebk', 'swim', 'swimbk', 'climbup', 'climbdown']
HOLD_EVENTS = [('fireweapon', 'idle'), ('fireweaponprone', 'idleprone'), ('jump', 'idle'), ('jump', 'run')]
FREE_EVENTS = [('raiseweapon', 'idle'), ('raiseweaponprone', 'idleprone'), ('reload', 'idle'), ('reloadprone', 'idleprone')]
NATIVE_HOLD = [('firing_rifle', 'aim (held frame 0)', True), ('prone_rifle_fire', 'prone aim (held frame 0)', True),
               ('sprint_2h', 'sprint', False),
               # the player code's own rows when no script row applies (tcp_player_models.h pmCrouch*)
               ('alert_crchidle_2h', 'crouch idle', False), ('alert_crch_2h', 'crouch walk', False),
               ('firing_crch_2h', 'crouch fire', False), ('firing_crbk_2h', 'crouch move fire', False)]
BLEND_T = (0.25, 0.5, 0.75)
JUMP_STILL = 'jump_nostep_1h'           # TC:E's standing jump torso: one-handed


# ---------------------------------------------------------------- game code tables
def parse_weapons(native):
    text = open(os.path.join(native, 'tcp_native_weapons.h'), encoding='latin1').read()
    gear = {}
    for m in re.finditer(r'\{(\d+),"(\w+)","([\w]+)","([^"]+)",(\w+),(\w+),(\d+),', text):
        gear[int(m.group(1))] = dict(id=int(m.group(1)), tag=m.group(2), file=m.group(3), name=m.group(4),
                                     category=int(m.group(7)))
    ext = {}
    for m in re.finditer(r'\{(\d+),(\d+),(\d+),([\w|]+),(?:NULL|"\w+")\}', text):
        flags = m.group(4)
        ext[int(m.group(1))] = dict(like=int(m.group(2)), onehand='TCP_GF_ONEHAND3P' in flags)
    trim = {int(a): (float(b), float(c)) for a, b, c in re.findall(r'\{(\d+),(-?[\d.]+)f,(-?[\d.]+)f\}, /\*', text)}
    weapons = []
    for wid, g in sorted(gear.items()):
        e = ext.get(wid, {})
        if g['category'] in (0, 1, 2) or e.get('onehand'):
            continue                      # PM_SET_PISTOL / PM_SET_AKIMBO: one-handed rows, not audited here
        g['like'] = e.get('like') or wid
        g['trim'] = trim.get(wid)
        weapons.append(g)
    rd = {}
    rtext = open(os.path.join(native, 'tcp_reddot_cg.h'), encoding='latin1').read()
    for m in re.finditer(r'\{(\d+),"(\w+)",', rtext[rtext.find('rdGuns[]'):]):
        rd[int(m.group(1))] = m.group(2)
    return weapons, rd


def weap_world_model(fs, file):
    path = 'custom/default/weapons/%s.weap' % file
    if not fs.exists(path):
        return None
    t = fs.read(path).decode('latin1')
    t = re.sub(r'//[^\n]*', '', t)
    i = t.lower().find('thirdperson')
    if i < 0:
        return None
    m = re.search(r'\bmodel\s+"([^"]+)"', t[i:])
    return m.group(1) if m else None


# ---------------------------------------------------------------- skeleton helpers
def blend_bones(X, f0, f1, t):
    """R_CalcBone between two frames: per-bone angle lerp with wrap (the engine's backlerp), offset angles likewise."""
    d = X.d
    o0 = X.ofs_frames + f0 * X.frame_size
    o1 = X.ofs_frames + f1 * X.frame_size
    po = (1 - t) * np.array(struct.unpack_from('<3f', d, o0 + 40)) + t * np.array(struct.unpack_from('<3f', d, o1 + 40))
    mats, trans = [None] * X.nbones, [None] * X.nbones

    def la(a, b):
        return a + t * (((b - a + 180.0) % 360.0) - 180.0)
    for b, info in enumerate(X.bones):
        s0 = struct.unpack_from('<4h2h', d, o0 + 52 + b * 12)
        s1 = struct.unpack_from('<4h2h', d, o1 + 52 + b * 12)
        ang = [la(s0[i] * skel.SHORT2ANGLE, s1[i] * skel.SHORT2ANGLE) for i in range(3)]
        ofs = [la(s0[4] * skel.SHORT2ANGLE, s1[4] * skel.SHORT2ANGLE), la(s0[5] * skel.SHORT2ANGLE, s1[5] * skel.SHORT2ANGLE), 0.0]
        mats[b] = skel.angle_vectors_left(ang)
        trans[b] = trans[info['parent']] + info['parentDist'] * skel.local_angle_vector(ofs) if info['parent'] >= 0 else po.copy()
    return mats, trans


class Body:
    def __init__(self, fs, char='characters/temperate/allied/soldier.char'):
        c = fs.read(char).decode('latin1')
        mesh = re.search(r'\bmesh\s+"([^"]+)"', c).group(1)
        self.mesh_path = mesh
        self.M = skel.MDM(fs.read(mesh))
        self.mdx = {}
        self.fs = fs
        self.palm_local = None

    def X(self, path):
        if path not in self.mdx:
            self.mdx[path] = skel.MDX(self.fs.read(path))
        return self.mdx[path]

    def calibrate(self, X, frame):
        """Palm point and normal on Bip01 L Hand from the mesh, in the bone's own frame (the engine skins a vertex as
        M @ offset + translation, so a model point p is (p - t) @ M in bone coordinates). The hand bone's x runs
        along the fingers and its +y is the palm side (it faces the handguard in every TC:E rifle hold). The palm
        point is the centre of the palm-side vertexes that move with the hand bone alone (weight >= 0.95), so the
        arm IK can place exactly the point the audit measures; finger vertexes follow their own bones. Done once per
        body mesh, so a remastered hand gets its own palm."""
        ix = {b['name']: i for i, b in enumerate(X.bones)}
        self.LH = ix['Bip01 L Hand']
        surf = [s for s in self.M.surfaces if s['name'] == 'u_lfthand'][0]
        rigid = np.array([any(bi == self.LH and bw >= 0.95 for bi, bw, _ in ws) for ws in surf['verts']])
        if rigid.sum() < 3:
            raise ValueError('left hand mesh: fewer than 3 vertexes move with Bip01 L Hand alone')
        mats, trans = X.bones_at(frame)
        p = self.M.skin(mats, trans, select=lambda s: s == 'u_lfthand')['u_lfthand'][0]
        loc = (p - trans[self.LH]) @ mats[self.LH]
        ys = np.where(rigid, loc[:, 1], -np.inf)
        side = rigid & (ys > ys.max() - 0.6)
        self.palm_local = loc[side].mean(0)
        self.palm_idx = np.nonzero(side)[0]
        self.palm_normal_local = np.array([0.0, 1.0, 0.0])

    def sample(self, mats, trans):
        """Palm as drawn: the centre of the same palm-side vertexes, skinned with all their bone weights (fingers and
        wrist pull them a little off the hand bone), and the hand bone's palm normal; both in the gun's frame."""
        o, ax = self.M.tag('tag_weapon', mats, trans)
        inv = np.linalg.inv(ax)
        skin = self.M.skin(mats, trans, select=lambda s: s == 'u_lfthand')['u_lfthand'][0]
        palm = skin[self.palm_idx].mean(0)
        nrm = mats[self.LH] @ self.palm_normal_local
        return (palm - o) @ inv, nrm @ inv


def trim_gun(p, trim):
    if not trim:
        return p
    dz, pitch = trim
    a = math.radians(pitch)
    c, s = math.cos(a), math.sin(a)
    R = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
    return (p - PIVOT) @ R.T + PIVOT + np.array([0, 0, dz])


# ---------------------------------------------------------------- audit
def row_frames(row, held_first):
    return [row.first] if held_first else list(range(row.first, row.first + row.count))


def collect_rows(fs, rows, script, anim_id):
    """(label, row, kind, held_first) for every row a rifleman of this animation id can show."""
    out = []
    seen = set()

    def add(label, name, kind, held=False):
        if not name:
            return
        r = rows.get(name.lower())
        if r is None:
            out.append((label, None, kind, held, name))
            return
        key = (r.name.lower(), held)
        if key in seen:
            return
        seen.add(key)
        out.append((label, r, kind, held, name))
    for mv in HOLD_MOVES + FREE_MOVES:
        it = script.first(script.moves[mv], anim_id, mv)
        if it:
            add('move ' + mv, it.cmds[0][1], 'hold' if mv in HOLD_MOVES else 'free')
    idle = script.first(script.moves['idle'], anim_id, 'idle')
    for ev, mv in HOLD_EVENTS + FREE_EVENTS:
        it = script.first(script.events[ev], anim_id, mv)
        if it:
            for legs, torso in it.cmds:
                if ev == 'jump' and torso and torso.lower() == JUMP_STILL and idle:
                    torso = idle.cmds[0][1]    # grip-02 cgame: a two-handed gun keeps its own hold in a standing jump
                add('event %s (%s)' % (ev, mv), torso, 'hold' if (ev, mv) in HOLD_EVENTS else 'free')
    for name, label, held in NATIVE_HOLD:
        if name.lower() in rows:
            add('native ' + label, name, 'hold', held)
    return out


ROW_WEIGHTS = {}     # grip3p_rows.txt, as the game reads it; a row not listed has IK weight 0


def grip_weight(row_name, kind):
    """IK weight of a row, from the shipped row table (the game uses the same table)."""
    return ROW_WEIGHTS.get(row_name.lower(), 0.0)


def judge(m, band):
    fails = []
    if m['gap'] is None:
        fails.append('palm %.1f away from the gun' % m['dist'])
    else:
        if m['gap'] > RULES['gap_max']:
            fails.append('palm %.1f below the gun' % m['gap'])
        if m['gap'] < RULES['gap_min']:
            fails.append('palm %.1f inside the gun' % -m['gap'])
    if band is None:
        fails.append('no support band')
    elif not (band['lo'] <= m['x'] <= band['hi']):
        fails.append('palm at x %.1f, band %.1f..%.1f' % (m['x'], band['lo'], band['hi']))
    if m['side'] > RULES['side_max']:
        fails.append('palm %.1f off the bore line' % m['side'])
    if m['tilt'] > RULES['tilt_max']:
        fails.append('palm turned %.0f deg' % m['tilt'])
    return fails


def measure(shape, palm, nrm):
    u = shape.underside(palm[0], palm[1])
    gap = None if math.isnan(u) else u - palm[2]
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, nrm[2] / (np.linalg.norm(nrm) + 1e-9)))))
    return dict(x=float(palm[0]), y=float(palm[1]), z=float(palm[2]), gap=None if gap is None else float(gap),
                side=abs(float(palm[1])), tilt=tilt, dist=None if gap is not None else shape.nearest(palm))


def audit(fs, native, sheet=None, only=None, blends=True, log=print, use_ik=False, palm=None):
    """use_ik: put the left arm through ik.py on every held sample first (grip-02), as the game will.
    palm: the sheet's default palm line; it must match this body mesh's calibration (else the sheet is stale)."""
    weapons, rd = parse_weapons(native)
    rows = anim.load_rows(fs)
    script = anim.Script(fs.read('animations/scripts/human_base.script').decode('latin1'))
    body = Body(fs)
    base = body.X('animations/human/base/body.mdx')
    body.calibrate(base, rows['stand_machinegun'].first)
    if palm is not None and float(np.abs(np.asarray(palm[0]) - body.palm_local).max()) > 0.01:
        raise ValueError('grip3p.txt palm %s does not match this body mesh (%s): rebuild the sheet'
                         % (palm[0], body.palm_local.round(3).tolist()))
    # without IK every (row, frame) pose is the same for every gun: sample once
    poses, bones, arms = {}, {}, {}

    def arm(X):
        if id(X) not in arms:
            arms[id(X)] = ik.Arm(X, body.palm_local, body.palm_normal_local)
        return arms[id(X)]

    def with_ik(X, mats, trans, e, weight):
        """The arm IK on one pose (the gun's sheet entry e), then the palm as drawn."""
        o, ax = body.M.tag('tag_weapon', mats, trans)
        a = arm(X)
        pz, info = a.solve(mats, trans, o, ax, e, weight)
        return body.sample(*ik.apply_pose(a.parents, mats, trans, pz)), info

    def pose(row, f, e=None, weight=0.0):
        X = body.X(row.mdx)
        if e is not None and weight > 0:
            k = (row.mdx, f)
            if k not in bones:
                bones[k] = X.bones_at(f)
            return with_ik(X, *bones[k], e, weight)
        k = (row.mdx, f)
        if k not in poses:
            poses[k] = body.sample(*X.bones_at(f))
        return poses[k], None

    def readable(row):
        try:
            body.X(row.mdx)
            return True
        except (FileNotFoundError, ValueError, struct.error):
            return False
    guns = []
    for w in weapons:
        if only and w['file'] not in only:
            continue
        variants = [('plain', weap_world_model(fs, w['file']))]
        if w['id'] in rd:
            variants.append(('red dot', 'models/weapons2/reddot/%s_rd.md3' % rd[w['id']]))
        for vname, mpath in variants:
            found = fs.model(mpath) if mpath else None
            guns.append((w, vname, mpath, found))
    # the red-dot models ship in a client-only pak: server game data (the kit gate's soak data) has none of them
    reddot_data = any(found for w, vname, mpath, found in guns if vname == 'red dot')
    report = dict(rules=RULES, mesh=body.mesh_path, palm_local=body.palm_local.round(3).tolist(), guns=[])
    row_cache = {}
    for w, vname, mpath, found in guns:
        entry = dict(id=w['id'], file=w['file'], name=w['name'], variant=vname, model=mpath, found=found,
                     pak=fs.where(found) if found else None, trim=w['trim'], fails=0, held=0, held_fail=0,
                     spread_fails=0, blend_fails=0, rows=[])
        report['guns'].append(entry)
        if not found and vname == 'red dot' and not reddot_data:
            entry['skipped'] = 'no red-dot models in this game data (client pak): not checked'
            continue
        if not found or not found.lower().endswith('.md3'):
            entry['error'] = 'world model missing' if not found else 'MDC world model: not readable by the audit'
            entry['fails'] = 1
            continue
        pts, tris = md3lib.MD3(fs.read(found)).verts(0, exclude=('flash', 'muzzle', 'tag_'))
        pts = trim_gun(pts, None if sheet else w['trim'])   # the grip sheet replaces the pmGrip3p tilt
        shape = gunshape.GunShape(pts, tris)
        band = shape.band
        if sheet:
            s = sheet.get(found.lower())
            band = s if s else None
            entry['sheet'] = bool(s)
        entry['band'] = band
        entry['length'] = round(shape.length, 1)
        anim_id = w['like']
        key = anim_id
        if key not in row_cache:
            row_cache[key] = collect_rows(fs, rows, script, anim_id)
        held_rows = []
        reach_fails = 0
        e_ik = band if (use_ik and band is not None) else None
        for label, row, kind, held, name in row_cache[key]:
            if row is None or not readable(row):
                entry['rows'].append(dict(label=label, row=name, kind=kind,
                                          error='row not in any .aninc' if row is None else 'animation file missing: ' + row.mdx))
                if kind == 'hold':
                    entry['fails'] += 1
                continue
            frames = row_frames(row, held)
            if not frames:
                entry['rows'].append(dict(label=label, row=name, kind=kind, error='row has no frames'))
                if kind == 'hold':
                    entry['fails'] += 1
                continue
            worst, worst_score = None, -1.0
            fails = []
            pts = []
            for f in frames:
                (palm, nrm), info = pose(row, f, e_ik, grip_weight(row.name, kind))
                if info is not None and not info['reach']:
                    reach_fails += 1
                m = measure(shape, palm, nrm)
                fl = judge(m, band)
                pts.append(palm)
                if fl:
                    fails.append((f, fl))
                score = 99.0 if m['gap'] is None else abs(m['gap'])
                if band is not None:
                    score += max(0.0, band['lo'] - m['x'], m['x'] - band['hi'])
                if score > worst_score:
                    worst, worst_score = m, score
            pts = np.array(pts)
            spread = float(np.linalg.norm(pts - pts.mean(0), axis=1).max())
            spread_fail = kind == 'hold' and spread > RULES['spread_max']
            rr = dict(label=label, row=row.name, kind=kind, frames=len(frames), worst=worst, spread=round(spread, 2),
                      failed_frames=len(fails), spread_fail=spread_fail,
                      first_fail=fails[0][1] if fails else (['palm wanders %.1f on the gun' % spread] if spread_fail else None))
            if kind == 'hold':
                entry['held'] += len(frames)
                entry['held_fail'] += len(fails)
                entry['spread_fails'] += int(spread_fail)
                entry['fails'] += len(fails) + int(spread_fail)
                held_rows.append(row)
            entry['rows'].append(rr)
        if blends:
            bl = []
            uniq = []
            for r in held_rows:
                if r.mdx == 'animations/human/base/body.mdx' and r.name not in [u.name for u in uniq]:
                    uniq.append(r)
            Xb = body.X('animations/human/base/body.mdx')
            for i in range(len(uniq)):
                for j in range(i + 1, len(uniq)):
                    a, b = uniq[i], uniq[j]
                    for t in BLEND_T:
                        mats, trans = blend_bones(Xb, a.first, b.first, t)
                        if e_ik is not None:
                            (palm, nrm), _ = with_ik(Xb, mats, trans, e_ik, 1.0)
                        else:
                            palm, nrm = body.sample(mats, trans)
                        m = measure(shape, palm, nrm)
                        fl = judge(m, band)
                        if fl:
                            bl.append(dict(a=a.name, b=b.name, t=t, fail=fl, gap=m['gap'], x=m['x']))
            entry['blend_fails'] = len(bl)
            entry['blend_examples'] = bl[:6]
            entry['fails'] += len(bl)
        entry['reach_fails'] = reach_fails
        log('%-16s %-8s fails %4d / held %4d  band %s' % (w['file'], vname, entry['fails'], entry['held'],
                                                       '-' if not band else '%.1f..%.1f' % (band['lo'], band['hi'])))
    return report


# ---------------------------------------------------------------- self-test
def selftest(fs, native):
    """The audit must fail what we know is wrong and pass what we know is right."""
    ok = True
    rows = anim.load_rows(fs)
    body = Body(fs)
    X = body.X('animations/human/base/body.mdx')
    f = rows['stand_machinegun'].first
    body.calibrate(X, f)
    palm, nrm = body.sample(*X.bones_at(f))
    # a flat 'handguard' slab, 20 x 2 x 2, under which the palm should sit
    def slab(x0, x1, zb):
        v = np.array([[x, y, z] for x in (x0, x1) for y in (-1.0, 1.0) for z in (zb, zb + 2.0)])
        t = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6],
                      [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])
        return v, t
    cases = []
    v, t = slab(palm[0] - 6, palm[0] + 9, palm[2])                  # palm exactly on the underside, inside the band
    cases.append(('palm on the underside', v, t, True))
    v, t = slab(palm[0] - 6, palm[0] + 9, palm[2] + 1.6)            # the 0.41.0 hang: 1.6 below
    cases.append(('palm 1.6 below (0.41.0 hang)', v, t, False))
    v, t = slab(palm[0] + 2, palm[0] + 20, palm[2])                  # gun extends far ahead: palm behind its band
    cases.append(('palm behind the band (long gun)', v, t, False))
    v, t = slab(palm[0] - 6, palm[0] + 9, palm[2] - 1.0)             # palm 1.0 inside the gun
    cases.append(('palm 1.0 inside', v, t, False))
    v, t = slab(palm[0] - 6, palm[0] + 9, palm[2] + 0.1)
    cases.append(('palm just under, flat hand (ok)', v, t, True))
    on_bore = palm * np.array([1.0, 0.0, 1.0])                         # the same palm, centred under the bore
    for name, v, t, want in cases:
        shape = gunshape.GunShape(v, t, ylim=2.0)
        band = dict(lo=v[:, 0].min() + 0.2 * (v[:, 0].max() - v[:, 0].min()), hi=v[:, 0].min() + 0.65 * (v[:, 0].max() - v[:, 0].min()))
        got = not judge(measure(shape, on_bore, nrm), band)
        print('selftest %-34s expect %-4s got %-4s %s' % (name, 'pass' if want else 'fail', 'pass' if got else 'fail',
                                                        'OK' if got == want else 'WRONG'))
        ok &= got == want
    # the hand bone's frame must carry the palm: the rigid palm point stays near the skinned palm (catches a transposed bone matrix)
    for rn in ('alert_run_2h', 'alert_bk_2h', 'alert_crbk_2h', 'firing_rifle'):   # held rows (finger bones move the palm skin elsewhere)
        if rn not in rows:
            continue
        Xr = body.X(rows[rn].mdx)
        mats, trans = Xr.bones_at(rows[rn].first + rows[rn].count // 2)
        skin = body.M.skin(mats, trans, select=lambda s: s == 'u_lfthand')['u_lfthand'][0]
        M = mats[body.LH]
        p = trans[body.LH] + M @ body.palm_local
        drift = float(np.linalg.norm(skin[body.palm_idx].mean(0) - p))
        got = drift < 1.0         # the old transposed reading was 1.9 to 3 units off here
        print('selftest hand bone frame %-21s %s (rigid palm %.2f from the skinned palm)' % (rn, 'OK' if got else 'WRONG', drift))
        ok &= got
    # real data: the 0.41.0 M16 standing hold must fail
    rep = audit(fs, native, only={'m16'}, blends=False, log=lambda *a: None)
    m16 = [g for g in rep['guns'] if g['variant'] == 'plain' and 'error' not in g]
    stand = [r for r in (m16[0]['rows'] if m16 else []) if r['row'] == 'stand_machinegun']
    got = bool(stand) and stand[0]['failed_frames'] == stand[0]['frames']
    print('selftest %-34s expect fail got %-4s %s' % ('0.41.0 M16 (shipped data)', 'fail' if got else 'pass', 'OK' if got else 'WRONG'))
    ok &= got
    return ok


def to_markdown(rep):
    L = ['# Third-person grip audit', '',
         'Body mesh `%s`; palm point on Bip01 L Hand %s. Rules: gap %.1f..%.1f, inside the support band, side <= %.1f, '
         'tilt <= %.0f deg.' % (rep['mesh'], rep['palm_local'], RULES['gap_min'], RULES['gap_max'], RULES['side_max'], RULES['tilt_max']),
         '', '| Gun | Model (pak) | Band x | Held frames failing | Blend samples failing | Worst held row |',
         '| --- | --- | --- | --- | --- | --- |']
    for g in sorted(rep['guns'], key=lambda g: -g['fails']):
        if 'error' in g or 'skipped' in g:
            L.append('| %s %s | %s | - | %s | - | - |' % (g['name'], '' if g['variant'] == 'plain' else '(red dot)', g['model'],
                                                         g.get('error') or g['skipped']))
            continue
        held = [r for r in g['rows'] if r['kind'] == 'hold' and r.get('failed_frames')]
        worst = max(held, key=lambda r: r['failed_frames'] / max(1, r['frames']), default=None)
        b = g.get('band')
        L.append('| %s%s | %s (%s) | %s | %d of %d | %s | %s |' % (
            g['name'], '' if g['variant'] == 'plain' else ' (red dot)', g['found'], g['pak'],
            '-' if not b else '%.1f..%.1f' % (b['lo'], b['hi']), g['held_fail'], g['held'],
            g.get('blend_fails', '-'), '-' if not worst else '%s: %s' % (worst['row'], '; '.join(worst['first_fail']))))
    L += ['', '## Rows for the M16, MP5, SPAS-12 and PSG-1 (guns that share a stock twin share these rows)', '',
          '| Gun | Row | Use | Kind | Frames | Failing | Worst palm x / gap |', '| --- | --- | --- | --- | --- | --- | --- |']
    for g in rep['guns']:
        if 'error' in g or g['variant'] != 'plain' or g['file'] not in ('m16', 'mp5', 'spas12', 'psg1'):
            continue
        for r in g['rows']:
            if 'error' in r:
                L.append('| %s | %s | %s | %s | - | row missing | - |' % (g['name'], r['row'], r['label'], r['kind']))
                continue
            w = r['worst'] or {}
            gap = w.get('gap')
            L.append('| %s | %s | %s | %s | %d | %d | %.1f / %s |' % (g['name'], r['row'], r['label'], r['kind'], r['frames'],
                                                                     r['failed_frames'], w.get('x', 0), '-' if gap is None else '%.1f' % gap))
    return '\n'.join(L) + '\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--etmain', required=True)
    ap.add_argument('--tcetest', required=True)
    ap.add_argument('--native', required=True, help='game_src/native')
    ap.add_argument('--sheet', help='grip sheet: scripts/grip3p.txt or grip3p.json (grip-01); without it, automatic bands and the 0.41 tilt')
    ap.add_argument('--only', help='comma list of weapon files')
    ap.add_argument('--out', default='.')
    ap.add_argument('--gate', action='store_true', help='exit 1 when any held or blend sample fails')
    ap.add_argument('--selftest', action='store_true')
    ap.add_argument('--no-blends', action='store_true')
    ap.add_argument('--ik', action='store_true', help='solve the left arm with ik.py first (needs --sheet), as the game will')
    ap.add_argument('--rows', help='row weights; default grip3p_rows.txt beside the --sheet .txt')
    a = ap.parse_args()
    try:
        fs = vfsmod.VFS([('etmain', a.etmain), ('tcetest', a.tcetest)])
        if a.selftest:
            sys.exit(0 if selftest(fs, a.native) else 2)
        sheet = palm = None
        if a.sheet:
            if a.sheet.lower().endswith('.txt'):
                import grip_sheet
                text = open(a.sheet, encoding='latin1').read()
                sheet = grip_sheet.read_txt(text)
                palm = grip_sheet.read_palms(text)['*']
                rows_path = a.rows or os.path.join(os.path.dirname(a.sheet), 'grip3p_rows.txt')
                ROW_WEIGHTS.update(grip_sheet.read_rows(open(rows_path, encoding='latin1').read()))
            else:
                sheet = {k.lower(): v for k, v in json.load(open(a.sheet)).items()}
        if a.ik and (not sheet or palm is None):
            raise ValueError('--ik needs --sheet scripts/grip3p.txt (with its palm line and grip3p_rows.txt)')
        rep = audit(fs, a.native, sheet=sheet, only=set(a.only.split(',')) if a.only else None, blends=not a.no_blends,
                    use_ik=a.ik, palm=palm)
    except (OSError, KeyError, ValueError, AttributeError, struct.error) as e:
        print('GRIP AUDIT ERROR: bad input: %s: %s' % (type(e).__name__, e))
        sys.exit(2)          # never 1: a broken input must not read as an ordinary gate failure
    os.makedirs(a.out, exist_ok=True)
    json.dump(rep, open(os.path.join(a.out, 'grip-audit.json'), 'w'), indent=1, default=float)
    open(os.path.join(a.out, 'grip-audit.md'), 'w').write(to_markdown(rep))
    total = sum(g['fails'] for g in rep['guns'])
    skipped = sum(1 for g in rep['guns'] if 'skipped' in g)
    print('GRIP AUDIT %s: %d failing samples over %d guns%s' % ('FAIL' if total else 'PASS', total, len(rep['guns']) - skipped,
                                                            ' (%d red-dot models not in this game data)' % skipped if skipped else ''))
    sys.exit(1 if (a.gate and total) else 0)


if __name__ == '__main__':
    main()
