"""Read-only game file system in ET search order, for the grip tools.

Sources are pk3 files or folders that hold an extracted pk3 (folder name = pk3 name without .pk3). Inside one game
folder (etmain, tcetest) later pk3 names win; ET sorts pk3 names with FS_PathCmp, which upper-cases letters, so '_'
(0x5F) sorts after every letter (z_remaster_* beats zz_*). tcetest wins over etmain. Lookups are case-insensitive.
"""
import os
import zipfile


def _sort_key(name):
    return name.upper()


class VFS:
    def __init__(self, folders):
        """folders: list of (label, path) lowest priority first, e.g. [('etmain', ...), ('tcetest', ...)].
        Each path holds *.pk3 files and/or extracted pk3 folders."""
        self.order = []          # (label, pakname, kind, handle) lowest priority first
        for label, path in folders:
            entries = []
            for e in os.listdir(path):
                full = os.path.join(path, e)
                if e.lower().endswith('.pk3') and os.path.isfile(full):
                    entries.append((e[:-4], 'zip', full))
                elif os.path.isdir(full) and not e.startswith('.'):
                    entries.append((e, 'dir', full))
            for pak, kind, full in sorted(entries, key=lambda t: _sort_key(t[0])):
                self.order.append((label, pak, kind, full))
        self._index = {}         # lower name -> (pak index, real name)
        for i, (label, pak, kind, full) in enumerate(self.order):
            if kind == 'zip':
                with zipfile.ZipFile(full) as z:
                    names = [n for n in z.namelist() if not n.endswith('/')]
            else:
                names = []
                for root, _, files in os.walk(full):
                    for f in files:
                        names.append(os.path.relpath(os.path.join(root, f), full).replace(os.sep, '/'))
            for n in names:
                self._index[n.lower()] = (i, n)
        self._zips = {}

    def where(self, name):
        hit = self._index.get(name.lower())
        return None if hit is None else self.order[hit[0]][1]

    def exists(self, name):
        return name.lower() in self._index

    def read(self, name):
        hit = self._index.get(name.lower())
        if hit is None:
            raise FileNotFoundError(name)
        i, real = hit
        label, pak, kind, full = self.order[i]
        if kind == 'dir':
            with open(os.path.join(full, real), 'rb') as f:
                return f.read()
        z = self._zips.get(full)
        if z is None:
            z = self._zips[full] = zipfile.ZipFile(full)
        return z.read(real)

    def model(self, name):
        """R_RegisterModel by name, then the other of .mdc/.md3 (tcp_weapon_media.h wmModel). Returns the found name."""
        if self.exists(name):
            return name
        low = name.lower()
        for a, b in (('.mdc', '.md3'), ('.md3', '.mdc')):
            if low.endswith(a) and self.exists(name[:-4] + b):
                return name[:-4] + b
        return None
