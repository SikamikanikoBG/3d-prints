"""Geometry gates for printed parts (manifold3d). Import from a model script or run the self-test.

    from model_checks import bed_fit, floating_starts, mating, tip_over, watertight_stl

All functions return (ok: bool, report: str) and never fix anything silently.
Units: mm. Print orientation: +Z up, bed at the part's lowest Z.
"""
import math
import numpy as np
import manifold3d as mf

M = mf.Manifold

PRINTER_BEDS = {'p2s': (256, 256, 256), 'p1s': (256, 256, 256), 'x1c': (256, 256, 256), 'a1': (256, 256, 256),
                'a1mini': (180, 180, 180), 'h2d': (325, 320, 325)}


def bed_fit(part, printer='p2s', margin=5.0):
    """Part (in print orientation) fits the bed with `margin` free per side; tries a 90 deg turn too."""
    bx, by, bz = PRINTER_BEDS[printer]
    b = part.bounding_box()
    w, d, h = b[3] - b[0], b[4] - b[1], b[5] - b[2]
    ok = h <= bz and ((w <= bx - 2 * margin and d <= by - 2 * margin) or (d <= bx - 2 * margin and w <= by - 2 * margin))
    return ok, f'{w:.1f} x {d:.1f} x {h:.1f} mm on {printer} {bx}x{by}x{bz} (margin {margin}): {"fits" if ok else "DOES NOT FIT"}'


def floating_starts(part, layer=0.2, tol=1.0, min_area=20.0, max_bridge=None):
    """Slice the part (print orientation) and report material that starts with nothing under it.

    A region counts as supported if the layer below has material within `tol` mm (tol 1.0 at 0.2 mm layers
    is ~79 deg, i.e. it only catches real floating starts and flat ceilings; use the G-code check for the rest).
    Returns islands > min_area mm2: these print as spaghetti unless they are short bridges or get supports.
    """
    b = part.bounding_box()
    p = part.translate([0, 0, -b[2]])
    h = b[5] - b[2]
    prev, out = None, []
    z = layer / 2
    while z < h:
        s = p.slice(z)
        if prev is not None:
            new = s - prev.offset(tol, mf.JoinType.Round)
            for isl in new.decompose():
                a = isl.area()
                if a >= min_area:
                    bb = isl.bounds()
                    out.append((round(z, 2), round(a, 1), [round(v, 1) for v in bb]))
        prev = s
        z += layer
    footprint = p.slice(layer / 2).area()
    rep = [f'bed contact {footprint:.0f} mm2']
    rep += [f'  z={z:7.2f}  {a:8.1f} mm2 floating  XY box {bb}' for z, a, bb in out]
    return (not out), '\n'.join(rep)


def mating(fixed, moving, clearance, axes=('x', 'y'), probe=0.1):
    """Assembled position: no collision; and the joint locates: shifting `moving` by clearance+probe along
    each listed axis (both signs) must collide. List only axes the joint itself must hold."""
    vec = {'x': np.array([1, 0, 0]), 'y': np.array([0, 1, 0]), 'z': np.array([0, 0, 1])}
    rep, ok = [], True
    v0 = (fixed ^ moving).volume()
    if v0 > 0.05:
        ok = False
    rep.append(f'collision at rest: {v0:.2f} mm3')
    for ax in axes:
        for sgn in (1, -1):
            d = vec[ax] * sgn * (clearance + probe)
            v = (fixed ^ moving.translate(d.tolist())).volume()
            held = v > 0.05
            ok &= held
            rep.append(f'shift {"+" if sgn > 0 else "-"}{ax} {clearance + probe:.2f} mm: {"held" if held else "RATTLES / falls out"}')
    return ok, '\n'.join(rep)


def tip_over(parts, extra_mass=None, density=1.27e-3, infill_factor=0.35, ratio=1.0):
    """Static stability of an installed assembly standing on Z=0.

    parts: list of manifolds (printed); extra_mass: list of (mass_g, (x, y, z)) for the carried object.
    Printed mass ~ volume * density * infill_factor. Reports the centre of mass and its distance to the edge of
    the floor footprint (convex hull at z<0.5). Rule of thumb: footprint width >= 1.5 x height of the CoM..."""
    tot, mom = 0.0, np.zeros(3)
    for p in parts:
        mesh = p.to_mesh()
        v = np.asarray(mesh.vert_properties)[:, :3]
        t = np.asarray(mesh.tri_verts)
        a, b2, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        vol6 = np.einsum('ij,ij->i', a, np.cross(b2, c))
        cen = (a + b2 + c) / 4.0
        vol = vol6.sum() / 6.0
        if vol <= 0:
            continue
        com = (cen * vol6[:, None]).sum(0) / vol6.sum()
        m = vol * density * infill_factor
        tot += m; mom += m * com
    for m, pos in (extra_mass or []):
        tot += m; mom += m * np.array(pos, float)
    com = mom / tot
    foot = M.batch_boolean(parts, mf.OpType.Add).slice(0.25).hull()
    pts = np.array(foot.to_polygons()[0])
    # signed distance from CoM (projected) to the hull edges
    dmin = 1e9
    for i in range(len(pts)):
        p0, p1 = pts[i], pts[(i + 1) % len(pts)]
        e = p1 - p0
        n = np.array([e[1], -e[0]]) / (np.linalg.norm(e) + 1e-12)
        dmin = min(dmin, abs(np.dot(com[:2] - p0, n)))
    inside = foot.area() > 0 and (CS_point_in(foot, com[:2]))
    # angle it can lean before tipping over the nearest edge
    lean = math.degrees(math.atan2(dmin, com[2])) if inside else 0.0
    ok = inside and lean >= 10.0 * ratio
    return ok, (f'mass ~{tot:.0f} g, centre of mass at ({com[0]:.0f}, {com[1]:.0f}, {com[2]:.0f}) mm, '
                f'{dmin:.0f} mm from the nearest footprint edge -> tips over after ~{lean:.0f} deg of lean '
                f'({"ok" if ok else "TOO TIPPY: widen the base or screw it down"})')


def CS_point_in(cs, xy):
    sq = mf.CrossSection.square([0.01, 0.01]).translate([xy[0] - 0.005, xy[1] - 0.005])
    return (cs ^ sq).area() > 0


def watertight_stl(path):
    import trimesh
    t = trimesh.load(path, force='mesh')
    return t.is_watertight, f'{path}: {"watertight" if t.is_watertight else "NOT watertight"}, {len(t.faces)} faces, extents {np.round(t.extents, 1).tolist()}'


if __name__ == '__main__':
    # self-test: a peg in a hole with 0.3 mm clearance, a floating shelf, a tall thin tower
    base = M.cube([40, 40, 10])
    hole = M.cylinder(20, 5.3).translate([20, 20, 2])
    peg = M.cylinder(15, 5.0).translate([20, 20, 2])
    print(bed_fit(base))
    print(mating(base - hole, peg, 0.3, axes=('x', 'y')))
    shelf = M.cube([10, 10, 10]) + M.cube([30, 10, 2]).translate([0, 0, 15]) + M.cube([2, 10, 15]).translate([0, 0, 0])
    print(floating_starts(shelf))
    tower = M.cube([20, 20, 2]) + M.cube([6, 6, 200]).translate([7, 7, 0])
    print(tip_over([tower]))
