"""Fit-test coupon: tells you the real clearance of YOUR printer + filament before a big print.

Prints in ~30 min, ~12 g (P2S, PETG, 0.2 mm, 3 walls). One plate, two parts:
  - bar with 5 round holes (pin + 0.10 .. 0.50 mm on the diameter) and 5 slots (tab + 0.10 .. 0.50 mm),
    the clearance step is marked by 1..5 notches on the edge next to each hole/slot;
  - a test key: an 8 mm pin and a 3 mm tab on one handle.
Push the pin into each hole and the tab into each slot: the tightest one that still slides is your
sliding clearance; the one before it is your press fit. Put the numbers into the model's CLR parameters.

usage: uv run --with manifold3d --with trimesh --with numpy python fit_coupon.py out_dir [pin_d] [tab_t]
"""
import os, sys
import numpy as np
import manifold3d as mf
import trimesh

M = mf.Manifold
mf.set_circular_segments(96)
STEPS = [0.10, 0.20, 0.30, 0.40, 0.50]


def box(x0, x1, y0, y1, z0, z1):
    return M.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def coupon(pin_d=8.0, tab_t=3.0, h=6.0):
    pitch = 15.0
    L = pitch * len(STEPS) + 6
    bar = box(0, L, 0, 34, 0, h)
    for i, c in enumerate(STEPS):
        x = 3 + pitch * (i + 0.5)
        bar -= M.cylinder(h + 2, (pin_d + c) / 2).translate([x, 9, -1])
        bar -= box(x - 5, x + 5, 22 - (tab_t + c) / 2, 22 + (tab_t + c) / 2, -1, h + 1)
        for k in range(i + 1):                                      # 1..5 notches = 0.1..0.5 mm
            xn = x - 4 + k * 2.0
            bar -= box(xn, xn + 1.0, 33, 35, h - 1.0, h + 1)
    key = box(0, 40, 0, 12, 0, 4)                                   # handle, flat on the bed
    key += M.cylinder(12, pin_d / 2).translate([8, 6, 4])           # pin stands up
    key += box(24, 34, 6 - tab_t / 2, 6 + tab_t / 2, 4, 16)         # tab stands up
    return bar, key


def to_tm(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    pin_d = float(sys.argv[2]) if len(sys.argv) > 2 else 8.0
    tab_t = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
    os.makedirs(out, exist_ok=True)
    bar, key = coupon(pin_d, tab_t)
    tb, tk = to_tm(bar), to_tm(key)
    tb.apply_translation([128 - tb.extents[0] / 2, 100, 0])
    tk.apply_translation([128 - tk.extents[0] / 2, 150, 0])
    sc = trimesh.Scene()
    sc.add_geometry(tb, node_name='fit_bar', geom_name='fit_bar')
    sc.add_geometry(tk, node_name='fit_key', geom_name='fit_key')
    sc.export(os.path.join(out, 'fit_coupon.3mf'))
    trimesh.util.concatenate([tb, tk]).export(os.path.join(out, 'fit_coupon.stl'))
    print('wrote', os.path.join(out, 'fit_coupon.3mf'), f'(pin {pin_d} mm, tab {tab_t} mm, steps {STEPS})')
