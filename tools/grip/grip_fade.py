"""grip-03: how the support hand leaves and rejoins the handguard around rows where it works elsewhere
(reload, raise). Replays the game's fade (tcp_gripik_cg.h: smoothstep, GK_FADE_OUT ms out, GK_FADE_IN ms in) with
the reference IK (ik.py) on the real rows, sampled every 5 ms with the engine's frame lerp, and reports per gun and row:
  out     the hand leaving the gun as the row starts: the arm turns it had on the gun decay over the fade (the game
          stores the last full-weight turns and scales them down; it does not re-solve against a gun that is moving
          away), palm peak speed in body space against that row's own peak palm speed;
  in      the hand rejoining the gun on the hold row, rising from GK_APPROACH under the handguard: distance and peak speed;
  inside  the deepest the palm goes into the gun during either fade (gun surface both under and over it).
Pass rule: a fade is never faster than 1.5x the row's own fastest hand move and never pushes the palm into the gun.
Usage: grip_fade.py --etmain DIR --tcetest DIR --native DIR --sheet grip3p.txt [--only m16,...] [--fade-out 120]
       [--fade-in 180] [--out DIR]"""
import argparse, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import grip_audit as ga, grip_sheet, anim, ik, md3lib, gunshape, vfs as vfsmod

STEP = 5.0
APPROACH = 1.0      # tcp_gripik_cg.h GK_APPROACH


def smooth(w):
    w = min(1.0, max(0.0, w))
    return w * w * (3 - 2 * w)


def pose_at(X, row, ms):
    """The row's pose ms after it starts (engine frame lerp; a non-looping row holds its last frame)."""
    f = ms * row.fps / 1000.0
    last = row.count - 1
    if f >= last:
        return X.bones_at(row.first + last)
    i = int(f)
    return ga.blend_bones(X, row.first + i, row.first + i + 1, f - i)


def inside(shape, q, r=0.4):
    """How deep a point is inside the gun: gun surface both under and over it within r, depth to the nearer one
    (0 = outside). A palm over or under the gun is not inside it."""
    s = shape.samples
    m = (np.abs(s[:, 0] - q[0]) < r) & (np.abs(s[:, 1] - q[1]) < r)
    if not m.any():
        return 0.0
    zs = s[m, 2]
    if not (zs.min() < q[2] < zs.max()):
        return 0.0
    return float(min(q[2] - zs.min(), zs.max() - q[2]))


def readable(body, row):
    try:
        body.X(row.mdx)
        return True
    except (FileNotFoundError, ValueError, ga.struct.error):
        return False


def row_ms(row):
    return (row.count - 1) * 1000.0 / row.fps


def run(fs, native, sheet, palm, only, fo, fi, log=print):
    weapons, rd = ga.parse_weapons(native)
    rows = anim.load_rows(fs)
    script = anim.Script(fs.read('animations/scripts/human_base.script').decode('latin1'))
    body = ga.Body(fs)
    body.calibrate(body.X('animations/human/base/body.mdx'), rows['stand_machinegun'].first)
    if float(np.abs(np.asarray(palm[0]) - body.palm_local).max()) > 0.01:
        raise ValueError('sheet palm does not match this body mesh')
    out, fails = [], 0
    for w in weapons:
        if only and w['file'] not in only:
            continue
        variants = [('plain', ga.weap_world_model(fs, w['file']))]
        if w['id'] in rd:
            variants.append(('red dot', 'models/weapons2/reddot/%s_rd.md3' % rd[w['id']]))
        for vname, mpath in variants:
            found = fs.model(mpath) if mpath else None
            if found and found.lower().endswith('.md3') and found.lower() in sheet:
                out_rows, f = one_gun(fs, body, rows, script, w, vname, found, sheet[found.lower()], fo, fi, log)
                out += out_rows
                fails += f
    return out, fails


def one_gun(fs, body, rows, script, w, vname, found, e, fo, fi, log):
    out, fails = [], 0
    pts, tris = md3lib.MD3(fs.read(found)).verts(0, exclude=('flash', 'muzzle', 'tag_'))
    shape = gunshape.GunShape(pts, tris)
    crow = ga.collect_rows(fs, rows, script, w['like'])
    hold = {}
    for label, row, kind, held, name in crow:
        if row is not None and kind == 'hold' and not held:
            hold.setdefault(label.split(' (')[-1].rstrip(')') if label.startswith('event') else label.split()[-1], row)
    for label, row, kind, held, name in crow:
        if row is None or kind != 'free' or not label.startswith('event') or not readable(body, row):
            continue
        back = 'idleprone' if 'prone' in label else 'idle'
        hrow = hold.get(back)
        if hrow is None:
            continue
        X, Xh = body.X(row.mdx), body.X(hrow.mdx)
        arm, armh = ik.Arm(X, body.palm_local, body.palm_normal_local), ik.Arm(Xh, body.palm_local, body.palm_normal_local)

        def solve(a, mats, trans):
            """Full-weight turns for this pose (the game stores them each frame the row holds the gun)."""
            o, ax = body.M.tag('tag_weapon', mats, trans)
            return a.solve(mats, trans, o, ax, e, 1.0)[0]

        def drawn(a, mats, trans, turns, wt):
            """Palm in body space and in the gun's frame, with the turns faded to wt."""
            pz = [(b, ik.scale_rot(R, wt)) for b, R in turns] if wt > 0 else []
            m2, t2 = ik.apply_pose(a.parents, mats, trans, pz)
            o, ax = body.M.tag('tag_weapon', m2, t2)
            g = body.sample(m2, t2)[0]
            return g @ ax + o, g

        def path(samples):
            pb = np.array([q[0] for q in samples])
            pg = [q[1] for q in samples]
            v = np.linalg.norm(np.diff(pb, axis=0), axis=1) / (STEP / 1000.0)
            deep = max(inside(shape, q) for q in pg)
            return pb, float(v.max()) if len(v) else 0.0, deep
        # the row's own hand speed (no IK), in body space
        nat = [drawn(arm, *pose_at(X, row, t), [], 0.0) for t in np.arange(0, row_ms(row) + STEP, STEP)]
        _, own, _ = path(nat)
        # out: the row starts; the turns the hold row last had (its pose at the switch) decay over the fade
        hm = Xh.bones_at(hrow.first)
        held_turns = solve(armh, *hm)
        _, vout, dout = path([drawn(arm, *pose_at(X, row, t), held_turns, smooth(1 - t / fo)) for t in np.arange(0, fo + 40, STEP)])
        # in: back on the hold row's first frame, solved each frame and faded in
        def rising(t):
            w = smooth(t / fi)
            e2 = dict(e, z=e['z'] - (1 - w) * APPROACH)      # GK_APPROACH: up from under the handguard
            o, ax = body.M.tag('tag_weapon', *hm)
            return drawn(armh, *hm, armh.solve(*hm, o, ax, e2, 1.0)[0], w)
        pin, vin, din = path([rising(t) for t in np.arange(0, fi + 40, STEP)])
        dist_in = float(np.linalg.norm(pin[-1] - pin[0]))
        lim = max(1.5 * own, 1.0)
        bad = []
        if vout > lim:
            bad.append('leaves %.0f u/s (row %.0f)' % (vout, own))
        if vin > lim:
            bad.append('rejoins %.0f u/s (row %.0f)' % (vin, own))
        for nm, d in (('out', dout), ('in', din)):
            if d > -ga.RULES['gap_min']:
                bad.append('palm %.1f inside the gun on the way %s' % (d, nm))
        fails += len(bad)
        out.append(dict(gun=w['file'], variant=vname, row=row.name, back=hrow.name, row_ms=round(row_ms(row)), own_peak=round(own, 1),
                        out_peak=round(vout, 1), in_peak=round(vin, 1), in_dist=round(dist_in, 2),
                        inside=round(max(dout, din), 2),
                        fails=bad))
        log('%-10s %-7s %-22s own %6.1f  out %6.1f  in %6.1f (%.1f u)  %s' % (w['file'], vname, row.name, own, vout, vin, dist_in,
                                                                     '; '.join(bad) or 'ok'))
    return out, fails


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--etmain', required=True)
    ap.add_argument('--tcetest', required=True)
    ap.add_argument('--native', required=True)
    ap.add_argument('--sheet', required=True)
    ap.add_argument('--only')
    ap.add_argument('--fade-out', type=float, default=120.0)
    ap.add_argument('--fade-in', type=float, default=180.0)
    ap.add_argument('--out')
    a = ap.parse_args()
    fs = vfsmod.VFS([('etmain', a.etmain), ('tcetest', a.tcetest)])
    text = open(a.sheet, encoding='latin1').read()
    rep, fails = run(fs, a.native, grip_sheet.read_txt(text), grip_sheet.read_palms(text)['*'],
                     set(a.only.split(',')) if a.only else None, a.fade_out, a.fade_in)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        json.dump(dict(fade_out=a.fade_out, fade_in=a.fade_in, rows=rep), open(os.path.join(a.out, 'grip-fade.json'), 'w'), indent=1)
    print('GRIP FADE %s: %d findings over %d rows' % ('FAIL' if fails else 'PASS', fails, len(rep)))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
