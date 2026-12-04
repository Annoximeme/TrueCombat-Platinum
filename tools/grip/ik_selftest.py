"""Data-free self-test of the support-hand IK (ik.py), for CI: a synthetic shoulder, elbow and hand in random poses
and random gun placements within reach. The palm must land on the spot (within 0.02), face the handguard within
the 25 degree rule, keep the bones rigid (proper rotations, bone lengths kept), and a faded solve must stay between
the row and the full solve. Out-of-reach spots must report reach False and still keep the arm under full stretch.
Exit 0 = pass, 2 = fail."""
import os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ik  # noqa: E402


class FakeMDX:
    """Bone list in the MDX's shape: root, upper arm, forearm, hand."""
    bones = [dict(name='Bip01', parent=-1), dict(name=ik.BONES[0], parent=0), dict(name=ik.BONES[1], parent=1),
             dict(name=ik.BONES[2], parent=2)]


def rand_rot(rng):
    q = rng.normal(size=4)
    q /= np.linalg.norm(q)
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def main():
    rng = np.random.default_rng(20261204)
    palm, normal = np.array([0.5, 1.1, -1.1]), np.array([0.0, 1.0, 0.0])
    arm = ik.Arm(FakeMDX, palm, normal)
    e = dict(rear=6.0, front=20.0, pref=12.0, lo=10.0, hi=15.0, z=1.5, y=0.0, normal=[0.0, 0.0, -1.0], style='under')
    worst = dict(dist=0.0, tilt=0.0, length=0.0, det=0.0, fade=0.0)
    misses = far_bad = 0
    for case in range(400):
        S = np.array([0.0, 6.0, 40.0])
        up, fore = 10.0, 9.0
        d1, d2 = rng.normal(size=3), rng.normal(size=3)
        E = S + up * d1 / np.linalg.norm(d1)
        W = E + fore * d2 / np.linalg.norm(d2)
        mats = [np.eye(3), rand_rot(rng), rand_rot(rng), rand_rot(rng)]
        trans = [np.zeros(3), S, E, W]
        tag_ax = rand_rot(rng)
        reachable = case % 4 != 3
        # the spot: inside reach (2..16 from the shoulder) or well beyond it (25..35)
        dist = rng.uniform(4.0, 15.0) if reachable else rng.uniform(25.0, 35.0)
        dirn = rng.normal(size=3)
        spot = S + dist * dirn / np.linalg.norm(dirn)
        tag_o = spot - np.array([e['pref'], e['y'], e['z'] - ik.GAP]) @ tag_ax
        poses, info = arm.solve(mats, trans, tag_o, tag_ax, e, 1.0)
        m2, t2 = ik.apply_pose(arm.parents, mats, trans, poses)
        for _, R in poses:
            worst['det'] = max(worst['det'], abs(np.linalg.det(R) - 1), float(np.abs(R @ R.T - np.eye(3)).max()))
        worst['length'] = max(worst['length'], abs(np.linalg.norm(t2[2] - t2[1]) - up), abs(np.linalg.norm(t2[3] - t2[2]) - fore))
        p = t2[3] + m2[3] @ palm
        target = tag_o + np.array([info['x'], e['y'], e['z'] - ik.GAP]) @ tag_ax
        if not reachable:
            if info['reach'] or np.linalg.norm(t2[3] - S) > ik.REACH * (up + fore) + 1e-3:
                far_bad += 1
            continue
        if not info['reach']:
            misses += 1
            continue
        worst['dist'] = max(worst['dist'], float(np.linalg.norm(p - target)))
        n = m2[3] @ normal
        nt = -(np.asarray(e['normal']) @ tag_ax)
        worst['tilt'] = max(worst['tilt'], float(np.degrees(np.arccos(np.clip(n @ nt, -1, 1)))))
        # half-faded: every bone turn is exactly half the full one
        half, _ = arm.solve(mats, trans, tag_o, tag_ax, e, 0.5)
        for (_, R), (_, H) in zip(poses, half):
            a = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))
            h = np.arccos(np.clip((np.trace(H) - 1) / 2, -1, 1))
            worst['fade'] = max(worst['fade'], abs(h - a / 2))
    ok = (worst['dist'] <= 0.02 and worst['tilt'] <= 25.0 and worst['length'] <= 1e-6 and worst['det'] <= 1e-6
          and worst['fade'] <= 1e-6 and far_bad == 0 and misses == 0)
    print('ik selftest: palm off %.4f (<= 0.02), palm turned %.1f deg (<= 25), bone length %.1e, rotation %.1e, '
          'fade %.1e, reachable reported out of reach %d, out-of-reach wrong %d: %s'
          % (worst['dist'], worst['tilt'], worst['length'], worst['det'], worst['fade'], misses, far_bad, 'OK' if ok else 'FAIL'))
    sys.exit(0 if ok else 2)


if __name__ == '__main__':
    main()
