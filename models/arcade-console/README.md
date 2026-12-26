# Arcade console around an old laptop

Portable two-player arcade console. An old 15.4" laptop (Acer TravelMate 2300) lies inside with its lid open, and a printed hood
turns the lid into the screen. No screws and no glue in the printed parts. This is stage 1, the top that works on any desk. Stage 2,
a table with four wooden legs, is not designed yet.

<p>
<img src="images/v1_iso.png" height="300">
<img src="images/v1_cut_through.png" height="300">
<img src="images/v1_under.png" height="300">
</p>

> **Status: untested, nothing has been printed. Print only `stl/joint_test.stl` for now.** The laptop, joystick, button, USB board and
> speaker sizes are guesses. The other parts must be regenerated once the real ones are measured.

- 560 x 411 x 78 mm body, plus 10 mm feet and the screen hood. 16 printed pieces.
- Joysticks 314 mm apart, 6 buttons per player and 4 start/credit buttons in the middle.
- Two lift-off covers give access to the laptop keyboard and power button.

## Measure first

| What | Assumed |
|---|---|
| Joystick | mounting plate 97 x 53 x 2 mm, body 65 mm wide and 65 mm deep below the deck |
| Buttons | 30 mm and 28 mm holes |
| Laptop, open | 364 x 279 x 28 mm base, 12 mm lid, leaning back 20° |
| Picture on the lid | 332 x 208 mm, starting 42 mm above the hinge |
| USB encoder boards | 78 x 38 mm |
| Speakers | 66 x 100 x 60 mm |
| Rubber feet | push-in, 8 mm stem |

The right joystick clears the laptop by only 0.5 mm, and the laptop tilts in with 1-2 mm to spare, so small errors matter.

## Print

Textured PEI, 0.24 mm layers, no supports, one large part per plate. STLs are in print orientation.

| File | Walls / infill | PETG | Time |
|---|---|---|---|
| **`joint_test.stl` (first)** | 4 / 25 % | 37 g | 1 h |
| `front_left`, `front_right` | 4 / 20 % | 354 + 359 g | 8 h each |
| `side_left`, `side_right` | 3 / 15 % | 281 g each | 6.5 h each |
| `middle` | 3 / 15 % | 95 g | 2.6 h |
| `cover_left`, `cover_right` | 3 / 15 % | 125 g each | 2.9 h each |
| `hood_left`, `hood_right` (5 mm brim) | 3 / 15 % | 160 + 150 g | 3.7 + 3.1 h |
| `tie_front`, `tie_rear` | 4 / 80 % | 165 + 163 g | 5.8 + 5.5 h |
| `lock_left`, `lock_right` | 4 / 60 % | 65 g each | 1.9 h each |
| `fork_print_2` (print twice) | 4 / 40 % | 19 g each | 0.6 h each |
| `vent` | 3 / 15 % | 11 g | 0.3 h |
| **Console, without the test** | | **about 2.44 kg** | **about 61 h** |

Figures come from PrusaSlicer 2.7 with generic PETG settings and P2S-like speeds, not from Bambu Studio, so treat the hours as rough.
There is no Bambu project yet.

`check_gcode.py` passes on every part except these, which are to be fixed when the parts are regenerated:

- `front_left`: ledges of about 12 x 5 mm at z 13.4 and 6 x 2 mm at z 47.3
- `front_right`: a 6 x 2 mm ledge at z 47.3
- `tie_front`, `tie_rear`: two feet each overhang an air opening by about 5 mm
- `tie_rear`: two grooves 3.5 mm wide are bridged lengthwise (27 mm)

## How it holds together

- **Dovetails** join the player modules to the middle piece and to the side modules.
- **Two tie plates** slide in from below and hold the left and right halves together. The front one also traps the middle piece.
- **Two orange locks** slide 60 mm under the front/back joint and stop the halves lifting apart. Only a click bump keeps them in place.
- **A fork** slides under each joystick plate. The buttons, once fitted, stop it sliding out.

## Assembly

1. Player modules face down on a towel: joystick (ball off), fork, buttons, USB board.
2. Join them with the middle piece, then slide in the front tie plate.
3. Side modules face down: vent in its grooves, rear tie plate, both locks pushed back, speakers.
4. Lower the back half onto the front half. Push both locks forward until they click.
5. Feet in, turn it over, balls on.
6. Lower in the open laptop, front edge first at about 17°. Connect the cables.
7. Keyboard covers on, then the two hood halves over the lid.

Reverse it to take it apart. Carry it level with two hands under the sides, never by the hood, and check both locks first.

## Heat and the old battery

- Take the laptop battery out and run it from the mains only. Do not use a swollen battery at all.
- Cooling is **not tested**. The rear grille has only about 12 cm² of opening, so the laptop's own fan has to do most of the work.
- Stay with it for the first hour, on a hard desk. Stop if it shuts down or a panel feels hot or soft.
- Keep the power brick outside, and switch off at the wall after playing.

## Checks so far (calculated, not measured)

- Six single-part stress estimates are above a 2x target. The lowest is 2.29, for a 100 N pull on the left joystick. Layer bonding,
  wear and the assembled joints are not covered. The rear plate result assumes the side ledges carry most of the laptop.
- Simulated on a desk, a 20 N joystick push and a 40 N button slam do not move it. A 60 N yank slides it about 15 cm without tipping.

Have someone qualified check the design before it is used.

## Changing it

Unlike the other models here, this one has no Python generator. `cad/` holds the parametric source in Partdown, the text format of
Claude's 3D Builds, with the guessed sizes as `param` lines (`laptop.part.txt`, `front.part.txt`, `side.part.txt`, `hood_left.part.txt`).
`pebble_assembled.step` opens in any CAD program and includes the laptop.
