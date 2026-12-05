"""Six-view preview of STL/3MF files or of manifolds placed in an assembly, for self-review and for the user.

usage: uv run --with trimesh --with numpy --with pyvista --with pillow --with networkx --with lxml python preview.py out.png part1.stl [part2.stl ...]
       (from Python: preview.render(out_png, [(trimesh_or_path, '#rrggbb'), ...]))
Views: iso front-right, iso back-left, front, side, top, bottom. Footer: overall size in mm.
"""
import sys
import numpy as np
import pyvista as pv
import trimesh
from PIL import Image, ImageDraw

PAL = ['#4a4f58', '#ee7d22', '#2f6fde', '#3aa66a', '#a64ac9', '#c9a64a']


def _load(x):
    if isinstance(x, str):
        t = trimesh.load(x, force='mesh')
    else:
        t = x
    return t


def render(out_png, items, size=520):
    items = [(it, PAL[i % len(PAL)]) if not isinstance(it, tuple) else it for i, it in enumerate(items)]
    meshes = [(_load(m), c) for m, c in items]
    allv = np.vstack([m.vertices for m, _ in meshes])
    lo, hi = allv.min(0), allv.max(0)
    c = (lo + hi) / 2
    r = float(np.linalg.norm(hi - lo)) * 1.3 + 1
    views = [('iso', (1, -1, 0.8)), ('iso back', (-1, 1, 0.8)), ('front', (0, -1, 0)),
             ('side', (1, 0, 0)), ('top', (0, 0, 1)), ('bottom', (0, 0, -1))]
    tiles = []
    for name, d in views:
        p = pv.Plotter(off_screen=True, window_size=(size, size))
        p.set_background('white')
        for m, col in meshes:
            p.add_mesh(pv.wrap(m), color=col, specular=0.3)
        d = np.array(d, float); d /= np.linalg.norm(d)
        up = (0, 1, 0) if abs(d[2]) > 0.9 else (0, 0, 1)
        p.camera_position = [tuple(c + d * r), tuple(c), up]
        p.enable_parallel_projection()
        p.camera.parallel_scale = float(np.linalg.norm(hi - lo)) * 0.55
        img = Image.fromarray(p.screenshot(return_img=True))
        p.close()
        ImageDraw.Draw(img).text((8, 8), name, fill=(60, 60, 60))
        tiles.append(img)
    W = Image.new('RGB', (size * 3, size * 2 + 28), 'white')
    for i, t in enumerate(tiles):
        W.paste(t, ((i % 3) * size, (i // 3) * size))
    ext = hi - lo
    ImageDraw.Draw(W).text((10, size * 2 + 8), f'size {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm  ({len(meshes)} part(s))', fill=(0, 0, 0))
    W.save(out_png)
    return out_png


if __name__ == '__main__':
    print(render(sys.argv[1], sys.argv[2:]))
