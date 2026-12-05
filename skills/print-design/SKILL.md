---
name: print-design
description: Design a 3D-printable part or holder from scratch (parametric Python CAD with manifold3d), slice it with the Bambu Studio command line and prove it prints before the user spends filament - geometry gates, G-code support check, fit coupon, independent review, one-plate Bambu project. Use when the user asks for a model/STL/3MF to print, a holder, stand, bracket, mount, enclosure, case, organiser, or changes to one, or mentions Bambu, P2S, PETG, PLA, "print it".
---

# Print design: a part that prints right the first time

The goal is a part the user prints **once**. Every rule here comes from real failures in this repo's history
(pins that slid out, a floor that started 11 mm in the air, front/back swapped by a rotation, a warped strap,
a honeycomb base that went to spaghetti) or from the best public CAD skills (see references/p2s-petg.md).

Never say "it is good / ready" until all gates in step 6 pass. Report what was verified and what is assumed.

Files in this skill:
- `scripts/model_checks.py`: bed_fit, floating_starts, mating, tip_over, watertight_stl (import into the model script)
- `scripts/preview.py`: six-view PNG of parts/assemblies for self-review and for the user
- `scripts/bambu_slice.py`: Bambu Studio CLI slice with installed presets + overrides -> sliced project, grams, time
- `scripts/check_gcode.py`: layer-by-layer check of the sliced G-code for extrusion with nothing under it
- `scripts/fit_coupon.py`: 12 g / 30 min clearance test (holes + slots, 0.1-0.5 mm)
- `references/p2s-petg.md` (printer, material, clearances, recipes), `references/design-rules.md` (load path,
  joints, printability, flips), `references/review-agent.md` (prompt for the independent reviewer)

Run Python with: `uv run --with manifold3d --with trimesh --with numpy --with networkx --with lxml --with scipy --with pyvista --with pillow python ...`

## 1. Requirements (one batch of questions, with options)

Ask only what changes the design, in one AskUserQuestion batch with typical answers as options:
what it holds and its real dimensions/mass, where it goes and how it mounts, what must stay free (cables, airflow,
fans, buttons), printer + nozzle + material (default P2S, 0.4, PETG HF), budget (grams/time), look.

- **Research real dimensions** of any bought object (web search "<product> dimensions mm", datasheets, 2 sources)
  and put them as commented parameters with the source. Ask the user for the one measurement only they can take;
  photos with a tape measure work. Never guess a mating dimension.
- Write down the installed orientation in the user's words: front/back/up, which side faces what.

## 2. Concept picture, then approval

Show a concept (quick render or SVG) with the main dimensions; get a yes before CAD. Name parts the way the user
sees them ("the part with the 3 slots"), and keep those names.

## 3. Parametric model in phases (show each phase)

Script layout: PARAMETERS (all dimensions, units, sources) -> one function per printed part -> `assembly()` that
places every part as installed, with the real object as a solid -> print orientation per part -> export.

- Phase 1 base shape -> `preview.py` -> show the user. Phase 2 features -> show. Phase 3 finish -> gates -> deliver.
- Think load path and joints before features (references/design-rules.md): what holds each joint in all 6 directions.
- Prefer one-piece parts, drop-in pockets, tongue-in-sleeve, lap + bolts with nuts, located glue beds.
  No snap fits / press-fit pins without a fit coupon.
- Flipping a design: a rotation also swaps front/back; mirror in Z when reprinting anyway; re-check every side.

## 4. Print orientation and plate

For each part try back / side / upright; choose: no floating starts, big bed contact, load along the layers,
fewest supports. Parts larger than 246 mm: split at a natural seam (lap + bolts) and put all pieces on ONE plate
(>= 20-25 mm apart, or the slicer refuses with "G-code conflicts").

## 5. Fit coupon when anything must fit

If a joint depends on clearance (pins, sleeves, slots, press fits), the first print is `fit_coupon.py` (12 g, 30 min).
Put the result into the CLR parameters. Skip only for drop-in/gravity joints with >= 0.4 mm per side.

## 6. Gates (all must pass before "ready")

1. `model_checks.bed_fit` per part, and the mesh is watertight.
2. `model_checks.mating` for every joint (no collision; locates along the axes it must hold) and clearance shifts
   against the real object on every side. Print the numbers.
3. `model_checks.floating_starts` per part in print orientation (catches floors in the air, flat ceilings).
4. `model_checks.tip_over` for free-standing assemblies, with the carried object's mass.
5. `bambu_slice.py plate.3mf out --set ...` -> must print `Success`; take grams/time from it.
6. `check_gcode.py out/plate_sliced.3mf <plate>` -> 0 `RISK`, or each remaining one explained (e.g. the top of a
   3 mm horizontal hole). This is the gate that would have caught every spaghetti so far.
7. Independent review subagent (references/review-agent.md) for load-bearing parts, multi-part assemblies,
   after flips, and after any failed print. Fix what it finds, re-run gates 1-6.

## 7. Delivery

- Sliced Bambu project 3MF (all parts on one plate where possible) -> open it in Bambu Studio for the user:
  `start "" "C:\Program Files\Bambu Studio\bambu-studio.exe" <file>.3mf` -> Send -> start from Bambu Handy.
- One STL with everything if asked; per-part STLs; the generator; a six-view preview; delete superseded files.
- Message: what it is, a parameter table (only what the user would change), the 3-line print recipe
  (material, layer, walls, infill, supports, orientation + why), grams and time from the slicer, what was verified,
  what the user must check on the real object, and "watch the first 2-3 cm".
- If the user keeps the model: publish to their repo `models/<name>/` (README with print settings, history of
  failures and fixes) - see the 3d-prints repo layout.
