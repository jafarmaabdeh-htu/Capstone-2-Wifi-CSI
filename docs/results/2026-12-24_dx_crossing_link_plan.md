# D-x plan: a link that crosses Room B's bed, with both boards outside the room (2026-12-24, before any computation)

**Exploratory, a model forecast; no data is read.** The idea is of
24 December (00:53): does the link need to pass through the bed? Written before any number below is computed; the script
and its output follow in a separate commit.

## Question

Room B's bed: white moves from Room B's door to the hallway side of Room B's east wall, behind the bed's head, and pink
(with the Mac) moves to the Entrance side of Room B's south wall. Is a lying or a sitting person on the bed then seen
better than with:

- (a) the normal layout (white on Room B's door, about 1.0 m up; pink 1 m into the Entrance in front of the hallway
  door);
- (b) block D as registered (white on the door; pink on the Entrance side of the south wall, across from the bed);
- (c) D2's high board (white at the top of Room B's door, about 2.0 m; pink as normal)?

And what does it cost?

## The model (fixed now)

- **Two-leg model** of `2026-12-22_l_two_leg_model.py`, unchanged (as used by S27 and S30; S27's fit error about 2.6 dB
  per value). The moving part of white's link relative to its direct path:
  `v = 20 log10(d / (r_t r_r)) - loss(person, white) - loss(person, pink) + loss(white, pink)`. Distances are taken in
  3D with the heights below; walls (10 dB) and doors (3 dB) are counted in plan view as in that file.
- **Vertical factor** for breathing-like motion (the D2 argument of the pre-registration):
  `F = sin e_t + sin e_r`, with e the elevation of the direction from the chest to white and to pink. It is reported in
  dB against the normal layout's F; it is not added to v.
- **First Fresnel zone** of the white-to-pink line: the chest's distance h from the line in 3D, the zone's radius there
  `r1 = sqrt(lambda d1 d2 / (d1 + d2))` with lambda = 0.125 m, and the line's clearance above the chest. Inside the
  zone, the person's own movements change the direct path itself. The two-leg model does not hold that effect, so it
  is reported, not scored.

## Geometry (from the user's floor plan of 24 December and the model's frame; redone when the tape measurements arrive)

- **Frame:** that of the two-leg model. The origin is the hallway's south-west corner, x points east, y north. Room B
  spans x -4.7 to 0 and y 0 to 3.5; its door is in the hallway's west wall at y 0.3-1.2. The real north-south length
  is not known yet: the drawing is not to scale, and its 4.70 x 5 m labels and the 4.70 m hallway do not fit together.
- **Bed:** head against the hallway wall (x = 0); 2.0 m long; width 1.6 or 2.0 m; its south edge 1.0 or 1.4 m from the
  south wall (the drawing gives about 1.1 to 1.4); mattress top 0.70 m (noted on 22 December).
- **Lying on the back:** the chest's centre 0.55 m from the head wall, 0.85 m up. Its spot across the bed's width is
  scanned over the bed's middle part. For the Fresnel view, a spot marked on the bed, with 0.15 m of placement error.
- **Sitting on the bed's south edge:** the chest 0.25 m inside the edge, 0.4 to 1.6 m from the head wall, 1.10 m up.
- **White, crossing:** 0.05 m from the hallway side of Room B's east wall, anywhere from just north of the door
  (y = 1.3) to y = 3.4, at a height of 0.5 to 2.0 m.
- **Pink:** 0.05 m from the Entrance side of the south wall, anywhere from x = -4.4 to -0.3, at 0.75 m (the Mac's
  table).
- **Other boards and the comparisons:**
  - orange (0.05, 4.05) and yellow (3.75, 0.75), both at 1.0 m, as in S30;
  - (a) white (0.05, 0.75, 1.0) with pink (3.05, -1.0, 0.75);
  - (b) block D: white as in (a), with pink at the south wall across from the bed's middle (x = -1.0), and at S30's
    D spot (-2.2, -0.3);
  - (c) D2: white (0.05, 0.75, 2.0) with pink as in (a).

## Costs (fixed now)

- **Levels at pink**, as in S30b: from the measured medians of 20-21 December (orange -61, white -58, yellow -55 dBm),
  free-space distance and the model's walls. Below -69 dBm the receiver's own noise is no longer a small share (S21).
- **Rooms A and C during the block:** their own links' values for a person in the room's middle, against the normal
  layout.
- **White on a wall instead of a door:** its leg into the room crosses concrete (10 dB) instead of wood (3 dB). The
  model counts this by itself.

## Rule (fixed now)

**"Clearly better than block D for lying"** if all three hold:

1. At the best placement, white's lying value v beats block D's by at least 6 dB (about twice the model's error per
   value). Block D is taken at its stronger spot of the two in (b).
2. The same holds in the median over the bed variants (width, gap to the south wall) and over the chest spots across
   the bed.
3. White's predicted level at pink is -69 dBm or stronger at that placement.

Results:

- If all three hold: a draft block **D-x**, the same steps as block D with white moved behind the bed's head as well,
  both boards back afterwards. Its prediction is written first and its status proposed. It needs its own
  approval, because white moves to a new spot.
- If (1)-(2) fail but the chest lies inside the first Fresnel zone at a marked spot: reported as "possibly better
  through an effect the model does not quantify", with no draft.
- Otherwise: "not better", plainly, with the numbers.

The vertical factor is reported alongside. It decides nothing.

## Measurements that matter most (named now)

1. The bed: its gap to the south wall, its width and its length. These place the chest.
2. Room B's north-south length. It sets how far north white can go along the hallway wall.

Pink's reachable spots along the south wall (the Mac's cable, free wall) come next.
