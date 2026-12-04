"""Third-person gun shape for the grip tools: surface samples, underside profile, proposed support band.

Coordinates are the world model's own (= tag_weapon space when held): x forward along the barrel, y left, z up.
"""
import numpy as np


def surface_samples(p, t, spacing=0.25, cap=80):
    """Points over every triangle no more than about `spacing` apart (long handguard triangles get as many as small
    ones would), so the underside lookup never misses a surface."""
    a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
    edge = np.maximum(np.maximum(np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1)), np.linalg.norm(a - c, axis=1))
    out = []
    count = np.clip(np.ceil(edge / spacing).astype(int) + 1, 2, cap)
    for n in np.unique(count):
        sel = count == n
        u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n))
        m = (u + v) <= 1 + 1e-9
        u, v = u[m], v[m]
        w = 1 - u - v
        A, B, C = a[sel], b[sel], c[sel]
        out.append((A[:, None] * w[None, :, None] + B[:, None] * u[None, :, None] + C[:, None] * v[None, :, None]).reshape(-1, 3))
    return np.concatenate(out) if out else np.zeros((0, 3))


class GunShape:
    """Underside lookup and the automatic support-band proposal (grip-01 reviews every proposal by eye)."""
    STEP = 0.5

    def __init__(self, points, tris, ylim=1.2):
        s = surface_samples(points, tris)
        self.samples = s
        self.length = float(points[:, 0].max() - points[:, 0].min())
        core = s[np.abs(s[:, 1]) < ylim]
        if len(core) == 0:
            core = s                 # a gun built off the bore line: use all of it rather than crash
        self.x0 = float(np.floor(core[:, 0].min()))
        nb = int(np.ceil((core[:, 0].max() - self.x0) / self.STEP)) + 1
        idx = ((core[:, 0] - self.x0) / self.STEP).astype(int)
        self.lo = np.full(nb, np.nan)
        self.hi = np.full(nb, np.nan)
        for i in range(nb):
            m = idx == i
            if m.any():
                self.lo[i] = core[m, 2].min()
                self.hi[i] = core[m, 2].max()
        self.core = core
        self.band = self._propose()

    def xs(self):
        return self.x0 + (np.arange(len(self.lo)) + 0.5) * self.STEP

    def underside(self, x, y, r=0.6):
        """Lowest gun surface over (x, y) within r: the surface the support palm must meet. nan = no gun above."""
        s = self.samples
        m = (np.abs(s[:, 0] - x) < r) & (np.abs(s[:, 1] - y) < r)
        return float(s[m, 2].min()) if m.any() else float('nan')

    def nearest(self, point):
        """Distance from a point to the gun surface (for the 'no gun above' case: how far the palm is from the gun)."""
        return float(np.linalg.norm(self.samples - np.asarray(point), axis=1).min())

    def _propose(self):
        xs, lo, hi = self.xs(), self.lo, self.hi
        mag = [x for x, l in zip(xs, lo) if 1.0 < x < 14.0 and l < -1.5]
        start = max(max(mag) + 0.75, 2.0) if mag else 2.0
        seg = [(x, l, h) for x, l, h in zip(xs, lo, hi) if x >= start and not np.isnan(l)]
        if not seg:
            return None
        top = float(np.median([h for x, l, h in seg[:max(3, len(seg) // 3)]]))
        end = seg[0][0]
        for x, l, h in seg:
            if h - l < 1.6 or h > top + 0.8 or l < -1.5:
                break
            end = x
        rear, front = start, end
        if front - rear < 2.0:
            return None
        span = front - rear
        return dict(rear=rear, front=front, lo=rear + 0.20 * span, hi=rear + 0.65 * span, pref=rear + 0.40 * span,
                    source='auto')
