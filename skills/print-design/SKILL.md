---
name: print-design
description: Design a 3D-printable part from scratch (parametric Python CAD with manifold3d), slice it with the Bambu Studio command line, and prove it prints before the user spends filament - G-code support check, fit checks, one-plate Bambu project. Use when the user asks for a model/STL/3MF to print, a holder, stand, bracket, enclosure, or changes to one, or says "Bambu", "P2S", "PETG", "print it".
---

# Print design: from idea to a file that actually prints

Every rule below comes from real failed prints: snap pins that slid out, a top part that turned into
spaghetti because its floor started 11 mm in the air, front/back swapped by a rotation, a thin strap that warped.
A model is not done until it passed **all** gates in step 5. Never tell the user "it is good" on geometry alone.

## 1. Requirements, then a picture

- Ask only what changes the design: what it holds/supports and the real dimensions (measure, don't guess),
  printer + nozzle + material, budget (grams/time), how it mounts, what must stay free (cables, airflow, fans).
- Show the concept visually (render or SVG) and get a yes **before** writing CAD code.
- Write the plan in the user's terms: which side is front/back/up **in the installed position**.

## 2. Parametric model (Python + manifold3d)

`uv run --with manifold3d --with trimesh --with numpy --with networkx --with lxml --with scipy python model.py`

- All dimensions as named parameters at the top; one function per printed part; an `assembly()` that places
  every part where it sits in real life, with the real object (card, foot, device) as a solid for checks.
- Turning a part over: think about which axes swap. A rotation about X also swaps front and back (Y).
  If the parts get reprinted anyway, mirror in Z instead. After any flip, re-check every "this side" feature.
- Keep the user's names for parts (e.g. "the part with the 3 slots"), not internal function names.

## 3. Joints: say what holds each joint in every direction

- Prefer: one-piece parts, gravity drop-in pockets, tongue-in-sleeve, screws with nuts, glue beds that locate the part.
- Avoid snap fits and press-fit pins in rigid PETG/PLA blocks unless a fit-test coupon was printed first.
- A pin in a hole holds nothing along its axis. Two loose side frames spread and the pins fall out.
- Long thin members fixed at one end do nothing - join both ends or use an L-profile.

## 4. Printability rules (per part, in its print orientation)

- Every region must grow from the bed or from the layer below: no floating starts. Overhangs ≤ 45-50°.
- Bridges only if anchored at both ends and ≤ ~25 mm. A "bridge" open on one side is a cantilever -> chamfer 45°.
- Prefer solid bodies + slicer infill over modelled internal voids (a modelled honeycomb under a top skin made bridges).
- Big first-layer contact; brim for tall or thin parts; thin long parts (straps) warp - brim + glue or center of bed.
- Fit the bed (P2S: 256 x 256 x 256 mm). If it cannot fit, split with a lap joint + bolts, and put all pieces on one plate.
- Weight/time: lay parts so supports disappear (supports cost a lot), 0.24 mm layers, 2-3 walls, 12-15% gyroid.

## 5. Gates before telling the user it is ready (all must pass)

1. **Geometry**: no part intersects another or the real object; clearances on every side as intended
   (move the object 0.5-5 mm each way and test). Print the clearances.
2. **Slice for real**: `python scripts/bambu_slice.py plate.3mf out_dir --set wall_loops=3 ...`
   Must say `Success`. "G-code conflicts" = parts too close on the plate -> move them apart and re-slice.
3. **G-code support check**: `python scripts/check_gcode.py out_dir/plate_sliced.3mf [plate]`
   (needs numpy + scipy). Zero `RISK` lines, or explain each remaining one (e.g. top of a 3 mm horizontal hole).
4. **Independent review**: for anything load-bearing or that failed before, have a fresh subagent review
   the generator critically (failure points, which side each feature is on in the installed position).
5. Report: grams, time, what was verified and what is an assumption the user must check on the real thing.

## 6. Delivery

- One Bambu project 3MF per plate set (sliced, settings embedded) -> Bambu Studio -> Send -> start from Bambu Handy.
- Also one STL with all parts if asked; keep the generator next to it; delete superseded files so the user
  cannot print an old version by accident.
- Open the result in Bambu Studio for the user: `start "" "C:\Program Files\Bambu Studio\bambu-studio.exe" file.3mf`.
