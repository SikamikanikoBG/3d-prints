# Design rules: structure, joints, printability

## Load path first

Before drawing, say where force enters, how it travels, and where it leaves to the floor/wall/case:
"card weight -> cap -> base -> floor", "foot -> top plate -> webs -> floor plate". Material goes along that path,
and every other gram is optional.

- Cantilever: depth at the root >= length / 8; taper toward the tip; ribs or a 45° gusset under it.
- Beam supported at both ends: depth >= span / 15.
- Column: height / smallest width < 15 is safe, > 25 buckles; brace every ~5 widths.
- Panels: ribs 3-5 x panel thickness deep; a 2 mm panel needs support every ~40-50 mm.
- Twisting: closed box sections or members at >= 3 corners; an open section held at one corner is ~100x softer.
- Internal corners: fillet or chamfer >= 2 mm (cracks start at sharp corners).
- Stability: footprint width >= 1.5 x height for a free-standing object (2.5 x if it gets bumped), or screw it down.
  Check with `model_checks.tip_over` including the carried object's mass.
- Layer direction: never let the main load pull layers apart; lay parts so bending stress runs along the layers.

## Joints: what holds it in each direction?

For every joint, write down the 6 directions (+/-X, +/-Y, +/-Z) and what stops each one. If the answer is
"friction" or "nothing", it will come apart.

| Joint | Holds | Weak spot |
|---|---|---|
| One piece (fuse parts that never need to separate) | everything | bed size |
| Gravity drop-in pocket, tongue in sleeve | all but up | lifts out - fine when the load pushes it down |
| Lap joint + bolts and nuts (2 rows) | everything | needs overlap >= 3 x wall, flanges carried through the overlap |
| Glue on a located bed (0.8 mm recess of the exact footprint) | everything | permanent |
| Screw into a printed hole (self-tapping) | ok for light loads | strips after a few cycles; use nuts or heat-set inserts |
| Pin in a hole | only sideways | slides out along its axis -> needs a head, a nut, or something blocking that axis |
| Snap fit in rigid PETG/PLA | rarely | rigid blocks don't flex; only cantilever snaps with a tested coupon |

Prove it with `model_checks.mating(fixed, moving, clearance, axes=...)`: no collision at rest, and a shift of
clearance + 0.1 mm along each axis the joint must hold collides.

## Printability (per part, in its print orientation)

- Every region grows from the bed or the layer below. Check with `model_checks.floating_starts` on the model and
  `check_gcode.py` on the G-code. Removing "useless" feet/bases from a part can leave its floor in the air.
- Overhang <= 45° from vertical; bridges <= 20 mm and anchored at BOTH ends. A ceiling open on one side is a
  cantilever: chamfer it at 45° growing out of the supported side.
- Prefer solid bodies + slicer infill over modelled internal voids under a top skin (modelled honeycomb = many bridges).
- Big first layer (bed contact); chamfer bottom edges (fillets on the bed edge need support).
- Thin long parts warp; tall parts need a brim; parts > bed: split at a natural seam with a lap + bolts,
  or into identical segments, and put all pieces on one plate if they fit.
- Orientation decides strength, supports and time: try lying it on its back, on its side and upright; pick the one
  with no floating starts and the load along the layers. Supports often cost 20 % of the plate.
- Text/labels: raised or engraved >= 0.6 mm deep, >= 6 mm high, on vertical or top faces.

## Turning / mirroring

A rotation by 180° about X turns a part upside down AND swaps front with back (Y). If the user installs a part
upside down, list every "front/back/left/right" feature and check where it ends up. When reprinting anyway,
mirror in Z instead (keeps front/back).

## Weight and time

Material goes where the load path is; then: 0.24 mm layers, 2-3 walls, 12-15 % gyroid, hexagon/diamond windows
(corner up in print) in walls that carry no load, no supports through orientation. Report grams and time from the
slicer, never from volume alone.
