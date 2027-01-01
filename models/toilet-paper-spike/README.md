# Toilet paper spike

Wall-mounted vertical toilet paper holder for a tight spot (made for a 200 x 200 mm niche). The roll drops on from
above; the spike stands 15 mm proud of a 100 mm tall roll.

- One piece, 122 x 108 x 123 mm, no supports; the spike is a hollow tube (30 mm, 2.4 mm wall)
- Two 4 mm countersunk screws (head up to 9 mm), 100 mm apart, horizontal
- Rolls up to 125 mm diameter; a 120 mm roll reaches ~135 mm from the wall
- Needs ~200 mm free above the screw holes to lift the roll off, and 30 mm below them

## Print (PETG HF, P2S 0.4, textured PEI)
`bambu/toilet_paper_spike_P2S_PETG.3mf`: 0.20 mm layers, 3 walls, 15 % gyroid, no supports, printed as installed.
**64.6 g, 2 h 28 min.**

Parameters are at the top of `toilet_paper_spike.py` (hole spacing, roll size, spike height).

## Checks
Watertight, bed fit, no floating starts, G-code check 0 risks, roll and screwdriver clearance. Hand calculation for
50 N sideways at the spike top: 4 MPa across the layers in the tube, 22 MPa along the layers in the arms.
Not load-tested, not independently reviewed, not printed yet.
