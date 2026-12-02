#!/usr/bin/env python3
"""Compiles the Platinum Engine world shader variants with Microsoft's FXC (d3dcompiler_47 10.0) under Wine, the way
renderer_dx12 builds them at start-up (Compile(): feature defines first, then kCommonHLSL, the surface block, the body).

  python3 -I shadercheck.py <renderer_dx12 dir> <folder with fc.exe + d3dcompiler_47.dll> [out dir]

fc.exe is built from fxc-fc.c (x86_64-w64-mingw32-gcc -O2 -o fc.exe fxc-fc.c); d3dcompiler_47.dll is Microsoft's, from
the Windows SDK (10.0.26100 or newer), next to it so it wins over Wine's builtin. Kit gates keep both in $FXC10.

Variants (phase 1 paths): per layout 3D / 3D_LM / 3D_MAT the plain, temporal (+surface), static and static temporal
shaders; instanced foliage (plain, temporal); merged world batches (bindless, plain and temporal) for the three layouts;
GPU skinning and mesh compute with and without the cloth buffers. The compile flags and the defines Compile() puts first
are read from the tree itself (dx12_pipelines.inl), so an old tree is checked as it really builds.
Exit 1 when any variant fails; prints one line per variant and the compiler's errors.
"""
import re, subprocess, sys, os
from pathlib import Path

D = Path(sys.argv[1]); FC = Path(sys.argv[2]).resolve(); OUT = Path(sys.argv[3] if len(sys.argv) > 3 else 'shadercheck-out').resolve()
OUT.mkdir(parents=True, exist_ok=True)


def text(name):
    return (D / name).read_text(errors='replace').replace('\r\n', '\n')


def raw(fn, var):
    s = text(fn); i = s.index(var); j = s.index('R"(', i) + 3; k = s.index(')"', j); return s[j:k]


pipelines = text('dx12_pipelines.inl')
comp = pipelines[pipelines.index('bool Compile(const char *body'):]
comp = comp[:comp.index('CachedCompile(')]
FIRST = list(dict.fromkeys(re.findall(r'strstr\(body,"#define (TCP_[A-Z]+)"\)', comp)))   # the defines this tree's Compile() puts first
UNBOUNDED = 'D3DCOMPILE_ENABLE_UNBOUNDED_DESCRIPTOR_TABLES' in pipelines
SURF_SEM = '#define SURF_SV_SURFACE SV_Target4\n#define SURF_SV_SPECULAR SV_Target5\n'
COMMON = raw('dx12_shaders.inl', 'kCommonHLSL =')
SURFACE = SURF_SEM + raw('dx12_surface_hlsl.inl', 'kSurfaceCommonHLSL =')
BODIES = {'3D': raw('dx12_shaders.inl', 'k3DHLSL ='), '3D_LM': raw('dx12_shaders.inl', 'k3DLMHLSL ='),
          '3D_MAT': raw('dx12_shaders.inl', 'k3DMatHLSL =')}
SURFDEF = '#define TCP_SURFACE 1\n'   # SurfaceDefines() with the surface buffer on (r_dx12SurfaceBuffer 1, the default)


def assemble(body):
    pre = ''.join('#define %s 1\n' % m for m in FIRST if '#define ' + m in body)
    return pre + COMMON + (SURFACE if '#define TCP_SURFACE' in body else '') + body


jobs = []   # (name, source, entry, target)
for lay, b in BODIES.items():
    for e, t in (('VSMain', 'vs_5_1'), ('PSMain', 'ps_5_1')):
        jobs.append((f'{lay}', assemble(b), e, t))
        jobs.append((f'{lay}-temporal', assemble('#define TCP_TEMPORAL 1\n' + SURFDEF + b), e, t))
    jobs.append((f'{lay}-static', assemble('#define TCP_STATIC 1\n' + b), 'VSMain', 'vs_5_1'))
    jobs.append((f'{lay}-static-temporal', assemble('#define TCP_TEMPORAL 1\n#define TCP_STATIC 1\n' + b), 'VSMain', 'vs_5_1'))
    for e, t in (('VSMain', 'vs_5_1'), ('PSMain', 'ps_5_1')):
        jobs.append((f'{lay}-batch', assemble('#define TCP_STATIC 1\n#define TCP_BINDLESS 1\n' + b), e, t))
        jobs.append((f'{lay}-batch-temporal', assemble('#define TCP_TEMPORAL 1\n#define TCP_STATIC 1\n#define TCP_BINDLESS 1\n' + SURFDEF + b), e, t))
jobs.append(('foliage', assemble('#define TCP_FOLIAGE 1\n#define TCP_STATIC 1\n' + BODIES['3D']), 'VSMain', 'vs_5_1'))
jobs.append(('foliage-temporal', assemble('#define TCP_TEMPORAL 1\n#define TCP_FOLIAGE 1\n#define TCP_STATIC 1\n' + BODIES['3D']), 'VSMain', 'vs_5_1'))
try:
    skin_common = raw('dx12_skin.inl', 'kSkinCommonHLSL =')
except (OSError, ValueError):
    skin_common = None   # a tree without GPU skinning
for which, var in (('skin', 'kSkinHLSL ='), ('mesh', 'kMeshHLSL =')):
    if skin_common is None:
        break
    body = raw('dx12_skin.inl', var)
    jobs.append((f'{which}', skin_common + body, 'CSMain', 'cs_5_1'))
    jobs.append((f'{which}-nocloth', '#define SKIN_NO_CLOTH 1\n' + skin_common + body, 'CSMain', 'cs_5_1'))

fails = 0
env = dict(os.environ, WINEDEBUG='-all')
for name, src, entry, target in jobs:
    f = OUT / f'{name}-{entry}.hlsl'
    f.write_text(src)
    flags = 0x100000 if (UNBOUNDED and target.endswith('_5_1')) else 0
    r = subprocess.run(['wine', str(FC / 'fc.exe'), str(f), entry, target, hex(flags)], cwd=FC, env=env,
                       capture_output=True, text=True, timeout=300)
    first = (r.stdout.strip().splitlines() or ['no output'])[0]
    ok = r.returncode == 0 and ' OK ' in first
    fails += 0 if ok else 1
    print(f"{'ok  ' if ok else 'FAIL'} {name:28s} {entry} {target}")
    if not ok:
        print('     ' + '\n     '.join(l for l in r.stdout.splitlines()[1:] if 'error' in l)[:1500])
print(f'{len(jobs) - fails} of {len(jobs)} variants compile (Compile() puts first: {", ".join(FIRST)}; unbounded flag: {UNBOUNDED})')
sys.exit(1 if fails else 0)
