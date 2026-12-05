# Bambu Lab P2S + PETG: numbers to design with

Sources: Bambu Lab P2S FAQ (wiki.bambulab.com/en/p2s/manual/p2s-faq), Bambu Studio CLI wiki, public CAD skills
(flowful-ai/cad-skill, gAmUssA/cadquery-skills, earthtojake/text-to-cad), tolerance guides (UF makerspace, Snapmaker,
Sovol, QIDI), and the prints in this repo. Vendor numbers are starting points: the fit coupon decides.

## Printer (P2S)

| Item | Value | Design consequence |
|---|---|---|
| Build volume | 256 x 256 x 256 mm | keep 5 mm free per side for brim/purge -> plan for 246 x 246 footprint; check with `model_checks.bed_fit` |
| Nozzle | 0.4 mm (stock), max 300 °C | min feature 0.8 mm, walls in multiples of ~0.42 mm (0.8 / 1.2 / 1.6 ...) |
| Bed | max 110 °C; Textured PEI (default here) | PETG on smooth PEI bonds too hard: glue stick; textured PEI leaves a grippy texture on the bed face |
| Chamber | enclosed, no active chamber heater (FAQ) | PETG/PLA fine; ABS/ASA warp on big parts |
| Speed | up to 600 mm/s, 20 000 mm/s² | tall thin parts wobble at speed: brim, or slow the outer wall on tall parts |
| Plate layout | objects too close -> slicer refuses: "G-code conflicts" | keep >= 20-25 mm between parts; if refused, move apart and re-slice |

## PETG (Bambu PETG HF)

- Strong and tough, slightly flexible; layer adhesion is good but still the weak direction (roughly half the in-plane strength).
- Stringy and sticky: add +0.1 mm to fit clearances compared to PLA; no tight press fits without a coupon test.
- Shrink ~0.2-0.5 %: irrelevant for most parts, matters for >200 mm mating lengths (leave 0.5 mm extra there).
- Bridges sag more than PLA: keep bridges <= 20 mm; chamfer ceilings at 45° instead.
- Long thin flat parts (straps < 3 mm) curl at the ends: brim, glue, place in the middle of the bed.
- Heat: fine inside a PC (GPU backplates ~60-80 °C), not for direct contact with >75 °C parts.

## Clearances (start values, then trust the coupon)

| Fit | Gap per side / on diameter |
|---|---|
| Press fit (needs a test) | 0.10-0.15 on diameter |
| Snug / locating | 0.15-0.20 per side |
| Sliding (lid, tongue in sleeve) | 0.25-0.30 per side |
| Drop-in, gravity held | 0.4-0.5 per side |
| Around a bought object (card, phone, PCB) | 0.5-1.0 per side, more where it must go in and out easily |
| Print-in-place | >= 0.4-0.5, never on the first layer |
| Screw clearance | M3 3.4, M4 4.5; self-tapping M3 into plastic 2.7 |

Holes print slightly small (polygonisation + squish); horizontal holes print oval at the top: use a teardrop or 45° roof
for horizontal holes > 8 mm.

## Process recipes (Bambu Studio presets + overrides)

| Use | Recipe |
|---|---|
| Default functional part | 0.20 Standard, 2-3 walls, 15 % gyroid |
| Big/heavy functional part, fast | 0.24 Standard, 3 walls, 12 % gyroid (good PETG strength, ~15-20 % faster than 0.20) |
| Load-bearing bracket/hook | 4 walls, 25-40 % infill, orient so layers are not pulled apart |
| Tall or thin parts | brim 5 mm outer only |
| Supports | tree (auto) only where the model check says so; the G-code check then decides |

Bambu Studio CLI: presets must be complete (flatten the `inherits` chain) - `scripts/bambu_slice.py` does it.
`--slice 0` slices all plates; several input files are merged onto ONE plate (no multi-plate from the CLI, so build
a multi-plate project by merging single-plate 3MFs, or put everything on one plate).
