"""Toilet paper spike, soft minimal styling. Wall = plane y=0, part grows to -y, z up = print orientation."""
import sys, os
import numpy as np, manifold3d as mf, trimesh, pyvista as pv
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(HERE, '..', '..', 'skills', 'print-design', 'scripts'), os.path.expanduser('~/.claude/skills/print-design/scripts')):
    if os.path.isdir(p): sys.path.insert(0, p); break
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
import model_checks as mc
M, C = mf.Manifold, mf.CrossSection
# PARAMETERS (mm)
HOLE_D, SCREW, HEAD, HZ = 100, 4.5, 9.0, 28   # hole spacing, screw clearance, countersink, hole height
ROLL_D, ROLL_H, CORE, GAP = 120, 100, 40, 9   # roll; gap from roll to plate
PW, PH, PT, PR = 126, 46, 5, 22               # plate width, height, thickness, top corner radius
ST, DR, ER = 5, 42, 2.0                       # shelf thickness, front radius, soft edge radius
COVE = 8                                      # fillet between plate and shelf
SD, SW, SH = 30, 2.4, 115                     # spike diameter, wall, height above shelf
YC = -(PT + GAP + ROLL_D/2)
N = 128
def cyl(h, r, r2=None): return M.cylinder(h, r, r if r2 is None else r2, N)
def circ(r): return C.circle(r, N)
def slab(cs, t, r, bot=0.5):
    """extrude a convex outline with a rounded top edge and a small bottom chamfer"""
    J = mf.JoinType.Round
    parts = [M.extrude(cs.offset(-bot, J), .01), M.extrude(cs, t - r - bot).translate([0, 0, bot])]
    for a in np.linspace(0, np.pi/2, 9)[1:]:
        parts.append(M.extrude(cs.offset(-r*(1-np.cos(a)) - 1e-3, J), .01).translate([0, 0, t - r + r*np.sin(a) - .01]))
    return M.batch_hull(parts)
def holder():
    px = PW/2
    prof = C.batch_hull([C.square([PW, 1]).translate([-px, 0])] + [circ(PR).translate([s*(px-PR), PH-PR]) for s in (-1, 1)])
    plate = slab(prof, PT, ER, .01).rotate([90, 0, 0])
    out = C.batch_hull([circ(DR).translate([0, YC]), C.square([PW, PT]).translate([-px, -PT])])
    body = plate + slab(out, ST, ER)
    cove = C.square([COVE+1, COVE+1]).translate([-1, -1]) - circ(COVE).translate([COVE, COVE])
    cove = M.extrude(cove, PW).rotate([90, 0, -90]).translate([px, -PT, ST])
    body += cove ^ M.extrude(out.offset(-ER, mf.JoinType.Round), 60)
    R, zt, ri = SD/2, ST + SH, SD/2 - SW
    k = 4   # cove at the spike base
    a = np.linspace(0, np.pi/2, 12)
    d = np.linspace(0, np.pi/2, 32)
    poly = [(0, 0.5), (R+k, 0.5), (R+k, ST)] + [(R+k - k*np.sin(t), ST + k - k*np.cos(t)) for t in a[1:]]
    poly += [(R*np.cos(t), zt - R + R*np.sin(t)) for t in d]
    body += M.revolve(C([poly]), N).translate([0, YC, 0])
    zi = zt - R - 2
    body -= (cyl(zi+1, ri).translate([0, 0, -1]) + cyl(ri, ri, .01).translate([0, 0, zi])).translate([0, YC, 0])
    for s in (-1, 1):
        x = s*HOLE_D/2
        body -= cyl(PT+2, SCREW/2).rotate([90, 0, 0]).translate([x, 1, HZ])
        body -= cyl(2.6, SCREW/2, HEAD/2).rotate([90, 0, 0]).translate([x, -PT+2.59, HZ])
    return body
def tm(m):
    g = m.to_mesh(); return trimesh.Trimesh(np.array(g.vert_properties)[:, :3], np.array(g.tri_verts))
h = holder(); t = tm(h)
t.export(os.path.join(HERE, 'stl', 'toilet_paper_spike.stl')); tm(h.translate([128, 182, 0])).export(os.path.join(HERE, 'out', 'toilet_paper_spike.3mf'))
print('watertight', t.is_watertight, 'parts', len(h.decompose()), 'bbox', [round(v, 1) for v in h.bounding_box()])
print(mc.bed_fit(h)); print(mc.floating_starts(h))
for D in (120, 125):
    r = (cyl(ROLL_H, D/2) - cyl(300, CORE/2).translate([0, 0, -1])).translate([0, YC, ST+.05])
    print('roll', D, 'collision mm3', round((h ^ r).volume(), 2))
print('driver D12 hits', sum((h ^ cyl(150, 6).rotate([90, 0, 0]).translate([s*50, -PT-.01, HZ])).volume() for s in (-1, 1)))
Mb = 50*SH
print(f'50 N at top: tube {Mb/(np.pi/32*(SD**4-(SD-2*SW)**4)/SD):.1f} MPa, shelf {Mb/(2*DR*ST**2/6):.1f} MPa, plate root {Mb/(PW*PT**2/6):.1f} MPa')
roll = tm((cyl(ROLL_H, ROLL_D/2) - cyl(300, CORE/2).translate([0, 0, -1])).translate([0, YC, ST+.05]))
pl = pv.Plotter(off_screen=True, shape=(1, 3), window_size=(1800, 700), border=False)
for i, (d, wr) in enumerate([((.8, -1, .6), 0), ((.8, -1, .6), 1), ((0, -1, .12), 0)]):
    pl.subplot(0, i); pl.set_background('#dfe5e3')
    kw = dict(smooth_shading=True, split_sharp_edges=True, feature_angle=35)
    pl.add_mesh(pv.wrap(t), color='#f4f2ec', specular=.1, ambient=.15, **kw)
    if wr: pl.add_mesh(pv.wrap(roll), color='#8fb0c4', opacity=.4)
    c = np.array([0, -55, 58]); pl.camera_position = [tuple(c+np.array(d)*400), tuple(c), (0, 0, 1)]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = 105
pl.screenshot(os.path.join(HERE, 'images', 'preview.png'))
