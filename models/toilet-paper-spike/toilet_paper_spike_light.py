"""Vertical toilet-paper spike for a 200x200 mm niche. Wall = plane y=0, part grows to -y, z up = print orientation."""
import sys, os
import numpy as np, manifold3d as mf, trimesh, pyvista as pv
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'skills', 'print-design', 'scripts'))
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
import model_checks as mc
M, C = mf.Manifold, mf.CrossSection
def cyl(h, a, b=None): return M.cylinder(h, a, a if b is None else b, 96)
def circ(r): return C.circle(r, 96)
# PARAMETERS (mm)
HOLE_D = 100      # between wall hole centres (user)
SCREW = 4.5       # clearance for 4 mm screw (user)
HEAD = 9.0        # countersink diameter (assumed 8 mm head)
ROLL_D, ROLL_H, CORE = 120, 100, 40   # assumed standard roll
GAP = 9           # roll to plate
PT, PH, PW = 5, 42, 122   # plate thickness, height, width
HZ = 28           # hole height above the underside
ST = 8            # shelf thickness
SD, SW, SH = 30, 2.4, 115  # spike outer diameter, wall, height above shelf (15 above a 100 mm roll)
YC = -(PT + GAP + ROLL_D / 2)

def box(x0, x1, y0, y1, z0, z1):
    return M.cube([x1-x0, y1-y0, z1-z0]).translate([x0, y0, z0])
def cone(h, r0, r1, z): return cyl(h, r0, r1).translate([0, YC, z])

def holder():
    r = 6
    prof = C.square([PW, PH]).translate([-PW/2, 0])
    prof = prof.offset(-r, mf.JoinType.Round).offset(r, mf.JoinType.Round) + C.square([PW, r]).translate([-PW/2, 0])
    notch = C([[(-20, 20), (20, 20), (32, PH+1), (-32, PH+1)]])
    plate = M.extrude(prof - notch, PT).rotate([90, 0, 0])
    disc = circ(34).translate([0, YC])
    out = C.batch_hull([disc, C.square([92, PT]).translate([-46, -PT])])
    win = out.offset(-12, mf.JoinType.Round) - circ(25).translate([0, YC]) - C.square([200, 12]).translate([-100, -12])
    win = win.offset(-2, mf.JoinType.Round).offset(2, mf.JoinType.Round)
    body = plate + M.extrude(out - win, ST)
    for s in (-1, 1):   # gussets, kept outside the roll
        g = M.extrude(C([[(0, 0), (16, 0), (0, 32)]]), 4)      # x=out, y=up
        g = g.rotate([90, 0, -90]).translate([s*38 + 2, -PT + .01, ST - .01])
        body += g
    R, tip = SD/2, 9
    zt = ST + SH
    body += cone(zt - tip, R, R, 0) + cone(tip, R, R - tip, zt - tip) + cone(4, R + 4, R, ST)
    ri = R - SW
    zi = zt - SW*1.4 - ri         # 45 deg closed ceiling
    zi = min(zi, zt - tip - 1)
    body -= cone(zi + 1, ri, ri, -1) + cone(ri, ri, 0.01, zi)
    for s in (-1, 1):
        x = s*HOLE_D/2
        body -= cyl(PT+2, SCREW/2, SCREW/2).rotate([90, 0, 0]).translate([x, 1, HZ])
        body -= cyl(2.6, SCREW/2, HEAD/2).rotate([90, 0, 0]).translate([x, -PT + 2.59, HZ])
    return body

def tm(m):
    g = m.to_mesh(); return trimesh.Trimesh(np.array(g.vert_properties)[:, :3], np.array(g.tri_verts))
h = holder()
roll = (cyl(ROLL_H, ROLL_D/2) - cyl(ROLL_H+2, CORE/2).translate([0, 0, -1])).translate([0, YC, ST+.05])
t = tm(h); t.export(os.path.join(HERE, 'stl', 'toilet_paper_spike_light.stl')); tm(h.translate([128, 128+54, 0])).export(os.path.join(HERE, 'out', 'toilet_paper_spike_light.3mf'))
print('watertight', t.is_watertight, 'parts', len(h.decompose()), 'vol cm3', h.volume()/1000)
print('bbox', h.bounding_box())
print(mc.bed_fit(h)); print(mc.floating_starts(h))
bigroll = cyl(ROLL_H, 62.5).translate([0, YC, ST+4.1]) - cyl(300, CORE/2).translate([0, YC, -1])
print('roll collision mm3 (above the base fillet)', (h ^ roll).volume(), 'dia125', (h ^ bigroll).volume())
pl = pv.Plotter(off_screen=True, shape=(1, 3), window_size=(1800, 700))
for i, (d, wr) in enumerate([((.8, -1, .7), 0), ((.8, -1, .7), 1), ((.7, -.8, -.9), 0)]):
    pl.subplot(0, i); pl.set_background('white')
    pl.add_mesh(pv.wrap(t), color='#ee7d22', specular=.2)
    if wr: pl.add_mesh(pv.wrap(tm(roll)), color='#9aa7b8', opacity=.35)
    c = np.array([0, -55, 60]); pl.camera_position = [tuple(c+np.array(d)*400), tuple(c), (0, 0, 1)]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = 110
pl.screenshot(os.path.join(HERE, 'images', 'preview_light.png'))
# strength, hand calc: 50 N sideways at the spike top
F = 50.; Mb = F*SH
Z_tube = np.pi/32*(SD**4-(SD-2*SW)**4)/SD
mid = h.slice(ST/2); strip = mid ^ C.square([200, .1]).translate([-100, -30])
b = strip.area()/.1; Z_arm = b*ST**2/6
print(f'tube {Mb/Z_tube:.1f} MPa across layers; arms width {b:.1f} mm total: {Mb/Z_arm:.1f} MPa along layers')
print('screw head/driver D12 hits:', sum((h ^ M.cylinder(150, 6, 6, 48).rotate([90,0,0]).translate([s*50, -PT-.01, HZ])).volume() for s in (-1,1)))
