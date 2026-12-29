# D-x results: a link that crosses Room B's bed (2026-12-24, model forecast)

**NOT TO BE QUOTED UNTIL MEASURED (dated note of 2026-12-25).** Part 1's data showed that the two-leg model's frame for Room B misses what orange sees of Room B's bed by 5-8 dB, once computed consistently (S9.2, corrected in S10 part 0; `phase1/analysis/2026-12-25_s10_output.txt`). The forecast also lacks the noise term, which would lower D-x's gain over block D by about 2 dB (+9.6 to about +7.6). The numbers below wait for the tape measurements of Room B's bed and of the boards' spots, and the forecast is then re-run. The idea itself, a board near the bed's head outside the room, has its first own-data support: orange, by Room C's door, saw the movements on Room B's bed better than white.

**Dated note of 2026-12-25 (S16, a model only):** with the body as a vertical pole instead of a point, D-x over block D is +7.0 dB lying and +2.8 dB sitting (point law +9.6 and +3.0), before the noise term of about -2 dB. Block D over normal is +13.8 dB lying (point +14.4). A vertical pole is a crude stand-in for a lying body. The registered formulas are unchanged (`phase1/analysis/2026-12-25_s16_output.txt`).

**Exploratory, a model forecast; no data was read. Scope: Room B only.** In Rooms A and C no line from outside the room
crosses a bed (their door boards face the beds' sides, and no outer wall of theirs meets pink's side of the house).
- Plan committed before any number: ed62791, `2026-12-24_dx_crossing_link_plan.md`.
- Code: `phase1/analysis/2026-12-24_dx_crossing_link.py`; output beside it.
- Positions come from the user's floor plan and the model's frame, so all of this is redone when the tape measurements
  arrive.
- Values are white's moving part against its direct path, in dB. The model's error is about 2.6 dB per value.

## Comparisons

Median over the chest spots, then over the four bed variants (gap to the south wall 1.0 or 1.4 m, width 1.6 or 2.0 m).

| Layout | Lying | Sitting | Vertical factor (lying) | White's level at pink |
|---|---|---|---|---|
| (a) Normal: white on the door at 1.0 m, pink at the hallway door | -19.1 | -11.7 | 0 (reference) | -58 dBm (measured) |
| (b) Block D, pink across from the bed (x = -1.0) | -7.7 | -3.2 | +1.6 dB | -53 dBm |
| (b) Block D, pink at S30's D spot (-2.2, -0.3) | -4.8 | -0.8 | +0.9 dB | -58 dBm |
| (c) D2: white at the door's top, 2.0 m | -20.6 | -12.8 | +14.3 dB | -58 dBm |
| **D-x: white behind the bed's head at 0.9 m (y = 2.1 m), pink at the bed's foot end (x = -2.0)** | **+4.8** | **+2.2** | -0.8 dB | **-67 dBm** |

- Block D gains about +14 dB for lying over the normal layout, at its stronger spot. That agrees with its registered
  +13 to +20 dB.
- D2 changes the two-leg value very little. It raises only the vertical factor (+14 dB, D2's own argument).

## The crossing link

- 6,468 placements were scanned; 4,095 of them keep white at -69 dBm or stronger.
- The best one for lying puts white 2.1 m north of the hallway's south wall, 0.90 m up, behind the bed's head, and
  pink on the Entrance side of the south wall, 2.0 m west of the hallway wall (at the bed's foot end).
- **Lying against block D:** +7.5, +8.6, +10.7 and +10.8 dB over the four bed variants, median +9.6 dB.
- **Lying against the normal layout:** +23.9 dB.
- **Sitting:** +13.9 dB against the normal layout, +3.0 dB against block D.
- **The rule's three conditions hold:**
  - (1) the drawing's bed gains +10.7 dB over D;
  - (2) the median over the variants is +9.6 dB;
  - (3) white's level is -66.6 dBm, stronger than -69 dBm.

  So **by the model, the crossing link is clearly better than block D for a lying person.**
- **White's height:** about chest height (0.75 to 1.0 m) is best. Higher costs gain: at 1.5 m +7.4 dB over D, at
  2.0 m +4.9 dB.

## The first Fresnel zone (an effect the model does not hold)

- At the best placement, a spot marked on the bed (chest 1.70 m north of the south wall, 0.55 m from the head wall)
  stays inside the white-to-pink line's first Fresnel zone in 78 % of its ±0.15 m placement errors. There the chest is
  0.16 m from the line, the zone's radius is 0.26 m, and the line passes 0.01 m above the chest.
- With white 0.2 m further north (y = 2.3 m), every placement error stays inside, at a two-leg gain over D of +10.5 dB.
- 543 of the 4,095 placements keep every placement error inside.
- Inside the zone, the person's own movements change the direct path itself, which should add to the forecast above.
  How much is not quantified here.

## Costs

- **Rooms A and C are blind during the block, as in block D.** At pink's new spot orange falls to about -72 dBm and
  yellow to about -82 dBm, both under the -69 dBm limit. Block D gives -71 and -80.
- **White's level** falls to about -67 dBm, against -53 dBm at block D's spot across from the bed. That is within
  about 2 dB of the limit, so it needs a check on the page before recording (as P3 has).
- **White on a wall:** its leg into the room crosses 15 cm of concrete (10 dB) instead of the wooden door (3 dB). This
  is counted above, and the short leg (about 0.6 m) wins it back.
- **Two boards move** instead of one: white to a spot of its own, and pink.

## Reading

- By the model, the gain over the normal layout for lying (+24 dB) roughly matches the 17-40 dB by which lying
  stayed under the detection level on 21 December. Block D's +14 dB does not. With the Fresnel effect on top, a lying
  person could come within reach on white's link.
- This is a forecast from a sketch-based model with about 2.6 dB error per value and positions that are not measured
  yet. It says the test is worth a block. It does not say lying will be seen.
- A draft block D-x, with its prediction written first, needs its own approval. (It became part of plan T,
  `docs/results/2026-12-23_tonight_blocks_plan.md`.)

**Dated note of 2026-12-25 about 04:36:** the coordinator's blocking model, checked against ours, predicts for DX_lie a
level 4-12 dB under the empty recordings, the projection above every empty chunk and one breathing peak at
0.15-0.45 Hz. The predictions are written in plan T's dated section of the same time. Nothing registered changes.
