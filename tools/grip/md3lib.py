"""Minimal MD3 reader/writer for the grip work: frames, tags per frame, surfaces with per-frame vertices and triangles."""
import struct
import numpy as np


class MD3:
    def __init__(self, data):
        self.raw = bytes(data)
        d = self.raw
        if d[:4] != b'IDP3':
            raise ValueError('not an MD3')
        (self.version,) = struct.unpack_from('<i', d, 4)
        self.name = d[8:72]
        self.flags, self.nframes, self.ntags, self.nsurf, self.nskins = struct.unpack_from('<5i', d, 72)
        self.ofs_frames, self.ofs_tags, self.ofs_surf, self.ofs_end = struct.unpack_from('<4i', d, 92)
        self.tags = []          # per frame: {name: (origin[3], axis[3][3])}
        for f in range(self.nframes):
            fr = {}
            for t in range(self.ntags):
                o = self.ofs_tags + (f * self.ntags + t) * 112
                name = d[o:o + 64].split(b'\0')[0].decode('latin1')
                vals = struct.unpack_from('<12f', d, o + 64)
                fr[name] = (np.array(vals[0:3]), np.array(vals[3:12]).reshape(3, 3))
            self.tags.append(fr)
        self.surfaces = []      # dicts: name, ofs, nverts, tris (n,3), xyz (frames, n, 3) floats, xyz offset in file
        o = self.ofs_surf
        for _ in range(self.nsurf):
            name = d[o + 4:o + 68].split(b'\0')[0].decode('latin1')
            flags, nfr, nsh, nv, ntri, otri, osh, ost, oxyz, oend = struct.unpack_from('<10i', d, o + 68)
            tris = np.frombuffer(d, '<i4', ntri * 3, o + otri).reshape(-1, 3)
            raw = np.frombuffer(d, '<i2', nfr * nv * 4, o + oxyz).reshape(nfr, nv, 4)
            self.surfaces.append(dict(name=name, ofs=o, nverts=nv, nframes=nfr, tris=tris, xyz=raw[..., :3].astype(np.float64) / 64.0,
                                      oxyz=o + oxyz))
            o += oend

    def tag(self, frame, name):
        return self.tags[min(frame, self.nframes - 1)].get(name)

    def verts(self, frame, names=None, exclude=()):
        """(points, triangles) of the selected surfaces at a frame, in model space."""
        pts, tris, base = [], [], 0
        for s in self.surfaces:
            n = s['name'].lower()
            if names is not None and not any(n.startswith(x) for x in names):
                continue
            if any(n.startswith(x) for x in exclude):
                continue
            p = s['xyz'][min(frame, s['nframes'] - 1)]
            pts.append(p); tris.append(s['tris'] + base); base += len(p)
        if not pts:
            return np.zeros((0, 3)), np.zeros((0, 3), int)
        return np.concatenate(pts), np.concatenate(tris)

    def write_with_offset(self, select, offset_per_frame):
        """Copy of the file with the vertices of the selected surfaces moved by offset_per_frame[f] (model units)."""
        b = bytearray(self.raw)
        for s in self.surfaces:
            if not select(s['name'].lower()):
                continue
            for f in range(s['nframes']):
                off = offset_per_frame[min(f, len(offset_per_frame) - 1)]
                base = s['oxyz'] + f * s['nverts'] * 8
                xyz = np.frombuffer(bytes(b[base:base + s['nverts'] * 8]), '<i2').reshape(-1, 4).copy()
                q = np.rint(xyz[:, :3] + np.asarray(off) * 64.0)
                if np.abs(q).max() > 32767:
                    raise ValueError('offset leaves the MD3 coordinate range')
                xyz[:, :3] = q.astype('<i2')
                b[base:base + s['nverts'] * 8] = xyz.astype('<i2').tobytes()
        return bytes(b)


def place(points, tag):
    """Part vertices (part space) into the parent's space through a tag (pmOnTag with an identity parent)."""
    origin, axis = tag
    return origin + points @ axis


def point_tri_dist(p, a, b, c):
    """Distance from points p (n,3) to triangles (m,3) vectorised: returns (n,) min distance."""
    best = np.full(len(p), np.inf)
    for i in range(0, len(a), 256):
        A, B, C = a[i:i + 256], b[i:i + 256], c[i:i + 256]
        ab, ac = B - A, C - A
        n = np.cross(ab, ac); nl = np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; n = n / nl
        P = p[:, None, :]
        ap = P - A[None]
        dist_plane = np.einsum('pmk,mk->pm', ap, n)
        proj = P - dist_plane[..., None] * n[None]
        # barycentric inside test
        v0, v1, v2 = ab[None], ac[None], proj - A[None]
        d00 = (v0 * v0).sum(-1); d01 = (v0 * v1).sum(-1); d11 = (v1 * v1).sum(-1); d20 = (v2 * v0).sum(-1); d21 = (v2 * v1).sum(-1)
        den = d00 * d11 - d01 * d01 + 1e-12
        v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; u = 1 - v - w
        inside = (u >= 0) & (v >= 0) & (w >= 0) & (nl[:, 0] > 1e-6)[None]   # degenerate triangles: edges only
        d = np.where(inside, np.abs(dist_plane), np.inf)
        # edges
        for X, Y in ((A, B), (B, C), (C, A)):
            e = Y - X; t = np.clip(np.einsum('pmk,mk->pm', P - X[None], e) / ((e * e).sum(-1)[None] + 1e-12), 0, 1)
            q = X[None] + t[..., None] * e[None]
            d = np.minimum(d, np.linalg.norm(P - q, axis=-1))
        best = np.minimum(best, d.min(1))
    return best
