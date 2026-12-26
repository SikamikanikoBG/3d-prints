# 3d-prints

Parametric, print-tested-in-the-slicer models for a Bambu Lab P2S (PETG), each generated from a Python script,
plus the tools and the Claude Code skill used to design them.

| Model | What it is | Print |
|---|---|---|
| [Vader GPU holder](models/vader-gpu-holder/) | Vertical stand for a 4th GPU (ASUS ROG Strix RTX 3090) on a PCIe riser inside a Phanteks Enthoo Pro 2 Server | 1 plate, ~391 g PETG, ~9.5 h |
| [Footrest](models/footrest/) | Under-desk footrest, two wedges with a shoe-like toe cap that hides your socks from the person across the desk | 2 plates, ~261 g PETG, ~9 h |
| [Arcade console](models/arcade-console/) | Two-player arcade console around an old 15.4" laptop, no screws or glue. **Work in progress, not printed yet**: STL and CAD source only, no Bambu project or generator | 16 pieces, ~2.44 kg PETG, ~61 h |

<p>
<img src="models/vader-gpu-holder/images/v5_front.png" height="320">
<img src="models/footrest/images/v4_user.png" height="320">
</p>

## Printing

Every model folder has:

- `bambu/*.3mf`: a Bambu Studio project, already sliced, with printer, filament and process settings inside.
  Open it, press **Slice** (or keep the slice), then **Send** and start the print from Bambu Handy.
- `stl/`: the same parts as STL, in their print orientation, for any other slicer.
- the generator (`*.py`): change a parameter at the top and re-run to get new STLs.

Defaults used everywhere: Bambu Lab P2S, 0.4 mm nozzle, Bambu PETG HF, Textured PEI plate.
Each model README lists its own process settings.

## Tools

- [`bambu_slice.py`](skills/print-design/scripts/bambu_slice.py): slices a 3MF with the Bambu Studio command line using your installed
  system presets (it resolves the preset inheritance), applies overrides (`--set wall_loops=3 ...`) and prints grams/time per plate.
- [`check_gcode.py`](skills/print-design/scripts/check_gcode.py): reads the sliced G-code layer by layer and reports extrusion that has nothing
  under it (the cause of "spaghetti"): floating starts, cantilevered "bridges", long bridges. Run it before you print.

- [`model_checks.py`](skills/print-design/scripts/model_checks.py): geometry gates - fits the bed, nothing starts in the air,
  joints locate (no rattle), the assembly does not tip over.
- [`fit_coupon.py`](skills/print-design/scripts/fit_coupon.py): 12 g / 30 min clearance test (holes and slots 0.1-0.5 mm) to print before anything that must fit.
- [`preview.py`](skills/print-design/scripts/preview.py): six-view PNG of parts or an assembly.

```
uv run python skills/print-design/scripts/bambu_slice.py models/footrest/bambu/footrest_both_P2S_PETG.3mf out --set wall_loops=2
uv run --with numpy --with scipy python skills/print-design/scripts/check_gcode.py out/footrest_both_P2S_PETG_sliced.3mf 1
```

Generators need: `uv run --with manifold3d --with trimesh --with numpy --with networkx --with lxml --with scipy python <script>.py`

## Claude Code skill

[`skills/print-design`](skills/print-design/SKILL.md) is the workflow these models were made with (requirements ->
picture -> parametric model -> joints -> printability -> slice -> G-code check -> review -> one-plate project), including the
lessons from the prints that failed, plus references for the P2S and PETG (clearances, recipes), structural and
joint rules, and a prompt for an independent design review. It was enriched with ideas from public CAD skills
([flowful-ai/cad-skill](https://github.com/flowful-ai/cad-skill), [gAmUssA/cadquery-skills](https://github.com/gAmUssA/cadquery-skills),
[earthtojake/text-to-cad](https://github.com/earthtojake/text-to-cad), [JonFermin/cadsmith](https://github.com/JonFermin/cadsmith)).
Copy the folder to `~/.claude/skills/` to use it.

## License

MIT, see [LICENSE](LICENSE). Measure your own hardware before printing: the dimensions are for the exact parts named in each README.
