"""Support-hand IK, reference implementation. tcp_gripik_cg.h does the same steps in the cgame; the grip audit runs
this one on every row and blend to prove the result before anything is built.

Model space throughout (the engine's bone space: a skinned point is M @ offset + translation). Poses are model-space
rotations applied root to leaf about each bone's joint, to the bone and everything below it, exactly as the engine's
R_TcpApplyBonePose does with trap_TcpBonePose.
"""
import numpy as np

GAP = 0.05          # palm this far under the handguard surface (the audit accepts -0.4..0.3)
TWIST = 0.5         # share of the wrist's turn about the forearm that the forearm takes (no candy-wrapper wrist)
SLACK = np.radians(15.0)   # the palm may stay this far off square to the handguard (rule: 25), so the wrist bends less
REACH = 0.97        # never straighten the arm past this share of upper arm + forearm
SLIDE = 0.25        # step when the hand spot is out of reach and slides back along the band
BONES = ('Bip01 L UpperArm', 'Bip01 L Forearm', 'Bip01 L Hand')


def rot_between(a, b):
    """Smallest rotation taking direction a to direction b."""
    a = a / np.linalg.norm(a)
    b = b / np.linalg.norm(b)
    c = np.cross(a, b)
    s, d = np.linalg.norm(c), float(a @ b)
    if s < 1e-7:
        if d > 0:
            return np.eye(3)
        p = np.cross(a, [1.0, 0.0, 0.0])
        if np.linalg.norm(p) < 1e-3:
            p = np.cross(a, [0.0, 1.0, 0.0])
        return axis_angle(p / np.linalg.norm(p), np.pi)
    return axis_angle(c / s, np.arctan2(s, d))


def axis_angle(k, ang):
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * (K @ K)


def scale_rot(R, w):
    """The same rotation turned by share w of its angle (fades the IK in and out)."""
    if w >= 1.0:
        return R
    ang = np.arccos(np.clip((np.trace(R) - 1) / 2, -1.0, 1.0))
    if ang < 1e-7 or w <= 0.0:
        return np.eye(3)
    if np.pi - ang < 1e-4:            # 180 degrees: the axis is the longest column of R + I
        C = R + np.eye(3)
        i = int(np.argmax(np.linalg.norm(C, axis=0)))
        k = C[:, i] / np.linalg.norm(C[:, i])
    else:
        k = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * np.sin(ang))
    return axis_angle(k, ang * w)


def twist_angle(R, f):
    """Angle of R's turn about unit axis f (swing-twist split, from R's quaternion), in -pi..pi."""
    w = np.sqrt(max(0.0, 1.0 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    if w > 1e-6:
        v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (4 * w)
    else:                                   # 180 degrees: any sign of the axis will do
        C = R + np.eye(3)
        i = int(np.argmax(np.linalg.norm(C, axis=0)))
        v = C[:, i] / np.linalg.norm(C[:, i])
    a = 2 * np.arctan2(float(v @ f), w)
    return (a + np.pi) % (2 * np.pi) - np.pi


def apply_pose(parents, mats, trans, poses):
    """R_TcpApplyBonePose: poses = [(bone, R)], applied in bone order about the bone's current joint."""
    mats = [m.copy() for m in mats]
    trans = [t.copy() for t in trans]
    n = len(parents)
    for b in range(n):
        for bone, R in poses:
            if bone != b:
                continue
            pivot = trans[b].copy()
            for j in range(b, n):
                p = j
                while p > b:
                    p = parents[p]
                if p != b:
                    continue
                trans[j] = pivot + R @ (trans[j] - pivot)
                mats[j] = R @ mats[j]
    return mats, trans


class Arm:
    def __init__(self, X, palm_local, normal_local):
        ix = {b['name']: i for i, b in enumerate(X.bones)}
        self.US, self.FA, self.LH = (ix[n] for n in BONES)
        self.parents = [b['parent'] for b in X.bones]
        self.palm_local = np.asarray(palm_local, float)
        self.normal_local = np.asarray(normal_local, float)

    def face(self, H, nt):
        """Hand frame H turned the least way until its palm is within SLACK of facing nt."""
        n0 = H @ self.normal_local
        off = np.arccos(np.clip(n0 @ nt, -1.0, 1.0))
        if off <= SLACK:
            return H
        return scale_rot(rot_between(n0, nt), (off - SLACK) / off) @ H

    def reach_arm(self, S, E, W, Hn, tag_o, tag_ax, e):
        """Upper arm and forearm rotations that bring the wrist where the palm of hand frame Hn lands on the spot."""
        a, b = np.linalg.norm(E - S), np.linalg.norm(W - E)
        off = Hn @ self.palm_local
        x, reach = e['pref'], True
        while True:
            T = tag_o + np.array([x, e['y'], e['z'] - GAP]) @ tag_ax
            Wt = T - off
            d = np.linalg.norm(Wt - S)
            if d <= REACH * (a + b) or x - SLIDE < e['lo']:
                break
            x -= SLIDE                                # out of reach: slide back along the handguard
        if d > REACH * (a + b):
            reach = False
            Wt = S + (Wt - S) * (REACH * (a + b) / d)
            d = REACH * (a + b)
        d = max(d, abs(a - b) + 1e-3)
        u = (Wt - S) / np.linalg.norm(Wt - S)
        pole = (E - S) - ((E - S) @ u) * u            # the row's own elbow direction keeps its style
        if np.linalg.norm(pole) < 1e-4:
            pole = np.cross(u, [0.0, 0.0, 1.0])
        pole /= np.linalg.norm(pole)
        ca = np.clip((a * a + d * d - b * b) / (2 * a * d), -1.0, 1.0)
        En = S + a * (ca * u + np.sqrt(1 - ca * ca) * pole)
        R1 = rot_between(E - S, En - S)
        R2 = rot_between(S + R1 @ (W - S) - En, Wt - En)
        return R1, R2, En, Wt, x, reach

    def solve(self, mats, trans, tag_o, tag_ax, e, weight=1.0):
        """Rotations for upper arm, forearm and hand that put the palm on the sheet's spot (e: grip sheet entry).
        The hand first keeps the row's own wrist; a second pass keeps the wrist as the moved forearm carries it, so
        the wrist bends only as far as the palm must turn. Returns ([(bone, R)], info)."""
        if weight <= 0.0:
            return [], dict(reach=True, x=None)
        S, E, W = trans[self.US], trans[self.FA], trans[self.LH]
        MH = mats[self.LH]
        nt = -(np.asarray(e['normal']) @ tag_ax)
        nt /= np.linalg.norm(nt)
        R1, R2, En, Wt, x, reach = self.reach_arm(S, E, W, self.face(MH, nt), tag_o, tag_ax, e)
        Hn = self.face(R2 @ R1 @ MH, nt)
        R1, R2, En, Wt, x, reach = self.reach_arm(S, E, W, Hn, tag_o, tag_ax, e)
        f = (Wt - En) / np.linalg.norm(Wt - En)
        R2 = axis_angle(f, TWIST * twist_angle(Hn @ (R2 @ R1 @ MH).T, f)) @ R2    # the forearm rolls with the hand
        R3 = Hn @ (R2 @ R1 @ MH).T
        poses = [(self.US, scale_rot(R1, weight)), (self.FA, scale_rot(R2, weight)), (self.LH, scale_rot(R3, weight))]
        return poses, dict(reach=reach, x=x)
