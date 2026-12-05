"""Offline ET skeletal evaluation (MDM mesh + MDX animation), after ET:Legacy renderer/tr_animation_mdm.c:
R_CalcBone (compressed angles, parent offset angles, parentDist), vertex skinning
(LocalAddScaledMatrixTransformVectorTranslate) and R_GetBoneTag (tag offset and axis through the bone matrix).
Legs and torso use the same frame here (no torso blend); refEntity axes are identity (model space)."""
import math, struct
import numpy as np

SHORT2ANGLE = 360.0 / 65536.0


def angle_vectors_left(a):
    """AngleVectors with the right vector negated (left): returns forward, left, up for pitch, yaw, roll in degrees."""
    p, y, r = (math.radians(v) for v in a)
    sp, cp, sy, cy, sr, cr = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(r), math.cos(r)
    fwd = np.array([cp * cy, cp * sy, -sp])
    right = np.array([-sr * sp * cy + cr * sy, -sr * sp * sy - cr * cy, -sr * cp])
    up = np.array([cr * sp * cy + sr * sy, cr * sp * sy - sr * cy, cr * cp])
    return np.array([fwd, -right, up])


def local_angle_vector(a):
    p, y = math.radians(a[0]), math.radians(a[1])
    return np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), -math.sin(p)])


class MDX:
    def __init__(self, d):
        if d[:4] != b'MDXW':
            raise ValueError('not an MDX')
        self.nframes, self.nbones, self.ofs_frames, self.ofs_bones, self.torso_parent = struct.unpack_from('<5i', d, 72)
        self.bones = []
        for b in range(self.nbones):
            o = self.ofs_bones + b * 80
            name = d[o:o + 64].split(b'\0')[0].decode('latin1')
            parent, tw, pdist, flags = struct.unpack_from('<iffi', d, o + 64)
            self.bones.append(dict(name=name, parent=parent, torsoWeight=tw, parentDist=pdist))
        self.d = d
        self.frame_size = 52 + self.nbones * 12      # bounds 24, localOrigin 12, radius 4, parentOffset 12 + bones

    def bones_at(self, frame):
        d = self.d
        o = self.ofs_frames + frame * self.frame_size
        parent_offset = np.array(struct.unpack_from('<3f', d, o + 40))
        mats, trans = [None] * self.nbones, [None] * self.nbones
        for b, info in enumerate(self.bones):
            sh = struct.unpack_from('<4h2h', d, o + 52 + b * 12)
            angles = [sh[0] * SHORT2ANGLE, sh[1] * SHORT2ANGLE, sh[2] * SHORT2ANGLE]
            ofs = [sh[4] * SHORT2ANGLE, sh[5] * SHORT2ANGLE, 0.0]
            mats[b] = angle_vectors_left(angles)
            if info['parent'] >= 0:
                trans[b] = trans[info['parent']] + info['parentDist'] * local_angle_vector(ofs)
            else:
                trans[b] = parent_offset.copy()
        return mats, trans


class MDM:
    def __init__(self, d):
        if d[:4] != b'MDMW':
            raise ValueError('not an MDM')
        self.nsurf, self.ofs_surf, self.ntags, self.ofs_tags = struct.unpack_from('<4i', d, 80)
        self.surfaces = []
        o = self.ofs_surf
        for _ in range(self.nsurf):
            name = d[o + 4:o + 68].split(b'\0')[0].decode('latin1')
            nverts, ofs_verts, ntris, ofs_tris = struct.unpack_from('<4i', d, o + 144)
            verts, vo = [], o + ofs_verts
            for _ in range(nverts):
                nw, = struct.unpack_from('<i', d, vo + 20)
                ws = []
                for k in range(nw):
                    bi, bw, x, y, z = struct.unpack_from("<if3f", d, vo + 24 + k * 20)
                    ws.append((bi, bw, np.array([x, y, z])))
                verts.append(ws); vo += 24 + nw * 20
            tris = np.frombuffer(d, '<i4', ntris * 3, o + ofs_tris).reshape(-1, 3)
            self.surfaces.append(dict(name=name, verts=verts, tris=tris))
            o += struct.unpack_from('<i', d, o + 172)[0]       # mdmSurface_t.ofsEnd
        self.tags = {}
        o = self.ofs_tags
        for _ in range(self.ntags):
            name = d[o:o + 64].split(b'\0')[0].decode('latin1')
            axis = np.array(struct.unpack_from('<9f', d, o + 64)).reshape(3, 3)
            bone, = struct.unpack_from('<i', d, o + 100)
            off = np.array(struct.unpack_from('<3f', d, o + 104))
            end, = struct.unpack_from('<i', d, o + 124)
            self.tags[name] = (axis, bone, off)
            o += end

    @staticmethod
    def _next(d, o):
        # mdmSurface_t: ident, name[64], shader[64], shaderIndex, minLod, ofsHeader, numVerts, ofsVerts, numTriangles,
        # ofsTriangles, ofsCollapseMap, numBoneReferences, ofsBoneReferences, ofsEnd
        return o + struct.unpack_from('<i', d, o + 4 + 64 + 64 + 4 * 10)[0]

    def skin(self, mats, trans, select=None):
        """Per surface: (points (n,3), triangles, dominant bone per vertex)."""
        out = {}
        for s in self.surfaces:
            if select and not select(s['name']):
                continue
            pts, dom = np.zeros((len(s['verts']), 3)), np.zeros(len(s['verts']), int)
            for i, ws in enumerate(s['verts']):
                p = np.zeros(3); best = (-1, -1)
                for bi, bw, off in ws:
                    p += bw * (mats[bi] @ off + trans[bi])   # engine: LocalAddScaledMatrixTransformVectorTranslate = M @ offset
                    if bw > best[1]:
                        best = (bi, bw)
                pts[i] = p; dom[i] = best[0]
            out[s['name']] = (pts, s['tris'], dom)
        return out

    def tag(self, name, mats, trans):
        axis, bone, off = self.tags[name]
        return trans[bone] + mats[bone] @ off, axis @ mats[bone].T   # engine R_GetBoneTag: origin M@offset, axis[j] = M@axis[j]
