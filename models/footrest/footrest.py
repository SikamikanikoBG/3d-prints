"""Version 4: one piece per foot, a wedge that stands flat on the floor, with a curved toe cap at the front.

The whole part is one side profile (Y, Z) extruded across the width (X), so it prints lying on its side
(X up) with no supports: floor plate, top plate, zigzag webs, front wall and toe cap are all walls in print.
Windows/holes are hexagons and diamonds with a corner pointing up in print, so they need no bridging.

World: X across the foot, Y from the front (0, colleagues) to the back (+, you), Z up, floor at 0.
Run: uv run --with manifold3d --with trimesh --with numpy python shoe.py
"""
import math, os, sys
import numpy as np
import manifold3d as mf
import trimesh
HERE = os.path.dirname(os.path.abspath(__file__))
M, CS = mf.Manifold, mf.CrossSection
mf.set_circular_segments(40)
RHO = 1.27e-3

W = 160.0                  # width of one foot
L = 250.0                  # depth
THETA = 10.5               # tilt of the top surface
H_BACK = 14.0              # top surface height at the back edge
H_FRONT = H_BACK + L * math.tan(math.radians(THETA))
T_TOP, T_BOT, T_WEB, T_CAP = 1.4, 1.2, 1.2, 1.6
T_CAP_LIP = 1.2            # the toe cap above the top surface carries no load
N_WEB = 6                  # zigzag webs between floor and top plate
CAP = [(0.0, 0.0), (-1.5, 18.0), (1.0, 32.0), (8.0, 42.0), (19.0, 48.0), (30.0, 50.0)]  # toe cap, relative to the front top corner


def ztop(y):
    return H_FRONT - (H_FRONT - H_BACK) * y / L


def seg(a, b, t):
    return (CS.circle(t / 2).translate(a) + CS.circle(t / 2).translate(b)).hull()


def poly(pts, t):
    return CS.batch_boolean([seg(pts[i], pts[i + 1], t) for i in range(len(pts) - 1)], mf.OpType.Add)


def profile():
    top = seg((0, ztop(0) - T_TOP / 2), (L, ztop(L) - T_TOP / 2), T_TOP)
    bot = seg((0, T_BOT / 2), (L, T_BOT / 2), T_BOT)
    front = seg((T_CAP / 2, 0), (T_CAP / 2, ztop(0)), T_CAP)
    back = seg((L - T_WEB / 2, 0), (L - T_WEB / 2, ztop(L)), T_WEB)
    webs = []
    for i in range(N_WEB):
        y0, y1 = i * L / N_WEB, (i + 1) * L / N_WEB
        a, b = ((y0, T_BOT), (y1, ztop(y1) - T_TOP)) if i % 2 == 0 else ((y0, ztop(y0) - T_TOP), (y1, T_BOT))
        webs.append(seg(a, b, T_WEB))
    fy, fz = T_CAP / 2, ztop(0)
    cap = poly([(fy + dy, fz + dz) for dy, dz in CAP], T_CAP_LIP)
    p = CS.batch_boolean([top, bot, front, back, cap] + webs, mf.OpType.Add)
    # keep everything at or above the floor and inside the depth
    return p ^ CS.square([L + 20, 200]).translate([-10, 0])


def extrude_x(cs, w):
    # profile (Y, Z) extruded along X from 0 to w
    return cs.extrude(w).transform([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]])


def prism_z(cs2d_xy, z0, z1):
    return cs2d_xy.extrude(z1 - z0).translate([0, 0, z0])


def hex_grid(x0, x1, y0, y1, r, bar):
    """Hexagons with a corner along X (that is 'up' in the print)."""
    flat = r * math.sqrt(3)
    px, py = 1.5 * r + bar * 0.87, flat + bar
    out, i = [], 0
    x = x0 + r
    while x + r <= x1:
        y = y0 + flat / 2 + (py / 2 if i % 2 else 0)
        while y + flat / 2 <= y1:
            out.append(CS.circle(r, 6).translate([x, y]))
            y += py
        x += px; i += 1
    return CS.batch_boolean(out, mf.OpType.Add)


def part():
    body = extrude_x(profile(), W)
    cuts = []
    # top plate: hexagon holes, cut only through the plate (vertical prisms clipped to a slab under the top surface)
    holes = prism_z(hex_grid(6, W - 6, 8, L - 6, 10.0, 2.2), -5, 200)
    slab = extrude_x(seg((0, ztop(0) - T_TOP / 2), (L, ztop(L) - T_TOP / 2), T_TOP + 0.2), W)
    cuts.append(holes ^ slab)
    # floor plate: big hexagon windows, keep a solid rim and strips under the web feet
    win = []
    for i in range(N_WEB // 2):
        yc = (2 * i + 1) * L / N_WEB if True else 0
    feet = [i * L / N_WEB for i in range(0, N_WEB + 1, 2)]
    for a, b in zip(feet[:-1], feet[1:]):
        win.append(hex_grid(9, W - 9, a + 6, b - 6, 18.0, 3.0))
    cuts.append(prism_z(CS.batch_boolean(win, mf.OpType.Add), -1, T_BOT + 0.01))
    # webs: diamond windows in the middle part of each web
    for i in range(N_WEB):
        y0, y1 = i * L / N_WEB, (i + 1) * L / N_WEB
        a, b = ((y0, T_BOT), (y1, ztop(y1) - T_TOP)) if i % 2 == 0 else ((y0, ztop(y0) - T_TOP), (y1, T_BOT))
        ln = math.dist(a, b)
        if ln < 30:
            continue
        # the web's own plane, shrunk at both ends; cut diamonds in X along it
        mid = seg((a[0] + (b[0] - a[0]) * 0.22, a[1] + (b[1] - a[1]) * 0.22),
                  (a[0] + (b[0] - a[0]) * 0.78, a[1] + (b[1] - a[1]) * 0.78), T_WEB + 0.4)
        web_slab = extrude_x(mid, W)
        dia = CS.batch_boolean([CS.circle(15, 4).translate([x, 0]) for x in np.arange(20, W - 14, 24)], mf.OpType.Add)
        dia = dia.extrude(600).translate([0, 0, -300]).rotate([90, 0, 0])   # diamonds in the XZ plane, long in Y
        dia = M.batch_boolean([dia.translate([0, 0, z]) for z in (0,)], mf.OpType.Add)
        cuts.append(web_slab ^ (dia.translate([0, 0, (a[1] + b[1]) / 2])))
    # front wall under the top surface: nobody sees under the deck, so it gets hexagon windows too
    fw = hex_grid(8, W - 8, 6, ztop(0) - 8, 7.0, 2.2).extrude(6).translate([0, 0, -4])
    cuts.append(fw.transform([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]]))
    return body - M.batch_boolean(cuts, mf.OpType.Add)


def to_tm(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.array(mesh.vert_properties)[:, :3], np.array(mesh.tri_verts), process=False)


def printable(m, mirror=False):
    """Lie it on its side: X up."""
    if mirror:
        m = m.mirror([1, 0, 0])
    p = m.rotate([0, -90, 0])
    b = p.bounding_box()
    return p.translate([-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]])


if __name__ == '__main__':
    m = part()
    b = m.bounding_box()
    print(f'size {b[3]-b[0]:.0f} x {b[4]-b[1]:.0f} x {b[5]-b[2]:.0f} mm (X x Y x Z), top: back {H_BACK:.0f} mm, front {H_FRONT:.0f} mm, toe cap to {b[5]:.0f} mm')
    print(f'solid volume {m.volume()*RHO:.0f} g, genus {m.genus()}')
    floor = m ^ M.cube([400, 400, 0.3]).translate([-50, -50, -0.01])
    print(f'floor contact {floor.volume()/0.3:.0f} mm2 over {W:.0f} x {L:.0f} mm')
    p = printable(m)
    pb = p.bounding_box()
    print(f'print on side: {pb[3]-pb[0]:.0f} x {pb[4]-pb[1]:.0f} x {pb[5]-pb[2]:.0f} mm')
    os.makedirs(os.path.join(HERE, 'stl'), exist_ok=True)
    to_tm(p).export(os.path.join(HERE, 'stl', 'shoe.stl'))
