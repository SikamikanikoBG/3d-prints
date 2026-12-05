"""Print check on the real G-code: finds extrusion that has nothing under it (-> spaghetti).

For every layer, the extruded paths are drawn into a 0.4 mm grid. A cell counts as supported when the layer
below has material within ~0.4 mm (about a 60 deg overhang at 0.24 mm layers).
Unsupported islands are reported with the slicer's feature name (bridges are expected, but must be short and
anchored on both sides; anything else that floats is a failure).

uv run --with numpy --with scipy python check_gcode.py <sliced.3mf> [plate]
"""
import re, sys, zipfile
import numpy as np
from scipy import ndimage

CELL = 0.4
N = int(260 / CELL)


def layers(gcode):
    z, feat, x, y = 0.0, '', None, None
    cur = []
    out = []
    for line in gcode.splitlines():
        if line.startswith('; Z_HEIGHT:'):
            if cur:
                out.append((z, cur))
            cur = []
            z = float(line.split(':')[1])
            continue
        if line.startswith('; FEATURE:'):
            feat = line.split(':', 1)[1].strip()
            continue
        if not (line.startswith('G1') or line.startswith('G0') or line.startswith('G2') or line.startswith('G3')):
            continue
        m = dict(re.findall(r'([XYZEF])(-?[\d.]+)', line.split(';')[0]))
        nx = float(m['X']) if 'X' in m else x
        ny = float(m['Y']) if 'Y' in m else y
        e = float(m.get('E', 0))
        if e > 0 and x is not None and nx is not None and (nx != x or ny != y):
            cur.append((x, y, nx, ny, feat))
        x, y = nx, ny
    if cur:
        out.append((z, cur))
    return out


FEATS = {}


def raster(segs):
    g = np.zeros((N, N), bool)
    f = np.zeros((N, N), np.int16)
    for x0, y0, x1, y1, feat in segs:
        fid = FEATS.setdefault(feat, len(FEATS) + 1)
        n = max(2, int(np.hypot(x1 - x0, y1 - y0) / (CELL / 2)) + 1)
        xs = np.clip((np.linspace(x0, x1, n) / CELL).astype(int), 0, N - 1)
        ys = np.clip((np.linspace(y0, y1, n) / CELL).astype(int), 0, N - 1)
        g[ys, xs] = True
        f[ys, xs] = fid
    return g, f


def check(path, plate=1, min_area=6.0, max_bridge=25.0):
    z = zipfile.ZipFile(path)
    gcode = z.read(f'Metadata/plate_{plate}.gcode').decode('utf8', 'ignore')
    L = layers(gcode)
    names = {}
    prev = None
    infill_zone = np.zeros((N, N), bool)
    problems = []
    struct = np.ones((3, 3), bool)
    for i, (zh, segs) in enumerate(L):
        g, f = raster(segs)
        g = ndimage.binary_closing(g, struct)          # fill gaps between neighbouring lines
        # sparse infill carries the layers above it (internal bridges over infill are normal)
        sp = np.zeros((N, N), bool)
        sid = FEATS.get('Sparse infill')
        if sid:
            sp = ndimage.binary_fill_holes(ndimage.binary_closing(f == sid, struct, iterations=10))
        if prev is not None:
            support = ndimage.binary_dilation(prev, struct, iterations=1) | infill_zone
            loose = g & ~support
            lab, n = ndimage.label(loose, struct)
            if n:
                areas = ndimage.sum(loose, lab, range(1, n + 1)) * CELL * CELL
                for k, a in enumerate(areas, 1):
                    if a < min_area:
                        continue
                    ys, xs = np.nonzero(lab == k)
                    fe = f[ys, xs]
                    fe = fe[fe > 0]
                    inv = {v: kk for kk, v in FEATS.items()}
                    main = inv.get(int(np.bincount(fe).argmax()), '?') if len(fe) else '?'
                    span = max(xs.max() - xs.min(), ys.max() - ys.min()) * CELL
                    isl = lab == k
                    ring = ndimage.binary_dilation(isl, struct, iterations=2) & ~isl
                    if 'Bridge' in main and g[ring].mean() > 0.97:
                        continue                                # internal bridge: closed in by material of the same layer
                    if not ndimage.binary_erosion(isl, struct).any():
                        continue                                # sliver <= ~1 mm wide along a supported edge: harmless
                    bad = zh > 0.35 and main != 'Brim' and not ('Bridge' in main and span <= max_bridge) and 'Support' not in main
                    problems.append((zh, a, main, span, xs.min() * CELL, xs.max() * CELL, ys.min() * CELL, ys.max() * CELL, bad))
        prev = g
        infill_zone = sp
    return L, problems


if __name__ == '__main__':
    path = sys.argv[1]
    plate = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    L, P = check(path, plate)
    bad = [p for p in P if p[8]]
    print(f'{len(L)} layers, {len(P)} unsupported islands >= 6 mm2, {len(bad)} of them are a print risk')
    for zh, a, main, span, x0, x1, y0, y1, b in sorted(P, key=lambda p: -p[1])[:25]:
        print(f'  {"RISK" if b else "ok  "} z={zh:6.2f}  {a:7.1f} mm2  span {span:5.1f} mm  {main:22s} X {x0:5.0f}..{x1:5.0f}  Y {y0:5.0f}..{y1:5.0f}')
    sys.exit(1 if bad else 0)
