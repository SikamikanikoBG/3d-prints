# Vader GPU holder

Vertical holder for a 4th GPU, an **ASUS ROG Strix RTX 3090** (318.5 x 140.1 x 57.8 mm, about 2.2 kg),
standing on the floor of a **Phanteks Enthoo Pro 2 Server** and connected through a PCIe riser.

<p>
<img src="images/v5_front.png" height="360">
<img src="images/v5_side.png" height="360">
<img src="images/v4_back.png" height="360">
</p>

## Parts (one plate)

| Part | What it does |
|---|---|
| `vader_bottom_with_base` | 30 mm base (110 mm deep on the floor, 80 mm at the top, like a laptop stand) fused with the lower part: the card stands on its cap; 3 vertical slots in the spine for the riser board (M3) |
| `vader_top_with_window` | upper part, holds the top of the card; a window in the spine, open towards the front fans, for the 3x 8-pin power cables |
| `vader_strap` | 102 x 12 x 2 mm strap, two slots 80 mm apart (adjustable 70-90 mm): M3 into the first riser slot, other end to a hole in the case |

How it holds the card:

- the spine (motherboard-tray side) plus an L-profile rail on each side of the card at the glass edge: 3 corners along the whole length;
- 5 mm clearance on the fan side (a fan was rubbing with 1 mm), 1 mm on the backplate side;
- a 10 mm lip on the glass side at both ends, so the card cannot slide out towards the glass;
- the two parts join with a 35 mm lap and 6x M3 (2 rows, bolts with nuts); the rails join with a tongue that drops into a sleeve;
- 4 slots in the base for floor screws (head pockets from the top).

## Print

`bambu/vader_one_plate_P2S_PETG.3mf`: all three parts on one P2S plate, sliced.

- Bambu PETG HF, 0.24 mm layers, 3 walls, 12 % gyroid, tree supports (auto), 5 mm outer brim, Textured PEI.
- About **391 g** and **9 h 30 min**.
- Bottom part prints as installed (base on the bed); the top part prints shoe-down with an 11 mm solid footing.
- The sliced G-code passed `skills/print-design/scripts/check_gcode.py`: nothing starts in the air; the only remaining spot is the top of a horizontal M3 hole.

Hardware: 6x M3 x 25 + nuts (lap joint), M3 screws for the riser board, 1-2 screws for the strap, optional 4 floor screws (M4).

## Before you print, check on your own case

- the 8-pin connectors sit at the height of the window (22-31 cm above the floor in this build);
- there are about 5 mm between the back of the spine and the motherboard tray for the strap and a screw head.

## Changing it

`gpu_holder.py` builds everything (comments are in Bulgarian). Main parameters at the top: card size, clearances
(`CLR`, `FAN_EXTRA`), walls, `SPLIT_Z`/`LAP`, base (`BASE_H`, `BASE_D`, `BASE_D_FLOOR`), strap (`STRAP_*`).
`piece_bottom()`, `piece_top()`, `part_strap()` are the printed parts; `assembly_v3()` places them as installed.
`vader_assembly_view.3mf` / `.glb` show the assembled holder. `airflow_sim.py` is a rough airflow check of the card position.

### History, so the same mistakes are not made again

The first print was assembled upside down. The redesign first used a rotation to flip it, which also swapped front and back,
so the fan clearance and the cable window ended up on the wrong side (fixed by mirroring instead, found by an independent review).
A later version dropped the feet of the top part and its floor then started 11 mm in the air: spaghetti. Since then every plate
goes through the G-code check before it is published.
