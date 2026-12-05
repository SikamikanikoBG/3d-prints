# Footrest with toe cap

Under-desk footrest: one wedge per foot, flat on the floor, 10.5° tilt, and a curved toe cap at the front (like the toe of
a shoe) so the person across the desk does not see your socks. One piece per foot, nothing to assemble.

<p>
<img src="images/v4_user.png" height="300">
<img src="images/v4_front.png" height="300">
<img src="images/v4_side.png" height="300">
</p>

- 160 x 250 mm per foot; top surface 14 mm above the floor at the heel, 60 mm at the front; toe cap 50 mm above the deck.
- Inside it is a truss (zigzag webs between floor plate and top plate), so it is stiff but light; hexagon openings everywhere.
- Made for someone 183 cm tall on a 47 cm chair at a 75 cm desk.

## Print

`bambu/footrest_both_P2S_PETG.3mf`: two plates (right and left foot), sliced.

- Bambu PETG HF, 0.24 mm layers, 2 walls, 15 % gyroid, no supports, auto brim, Textured PEI.
- **130.7 g** and **4 h 33 min** per foot (about 261 g / 9 h for both).
- Each foot prints lying on its side: the whole part is one side profile extruded across the width, so every feature is a wall
  and the hexagon/diamond holes have a corner pointing up. The G-code passed `skills/print-design/scripts/check_gcode.py` (no floating extrusion).

## Changing it

`footrest.py`: width `W`, depth `L`, tilt `THETA`, heel height `H_BACK`, wall thicknesses, number of webs `N_WEB`,
and the toe-cap shape `CAP` (points relative to the front top corner).

### History

This is version 4. Versions 1-3 (adjustable decks on snap-fit frames, then floor rails, then integrated legs with a separate
front screen) are not included: their pins and snap clips had untested clearances and simply slid apart. Lesson kept in the skill:
say what holds every joint in every direction, and prefer one-piece parts.
