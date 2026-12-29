# Distance classes from one unlabelled set-up walk: results (2026-12-24, exploratory)

- **Plan:** e59ead9, committed before any number.
- **Code:** `phase1/analysis/2026-12-24_s5d_setup_walk_distance.py`; output beside it.
- **Classes:** very close < 1 m, close 1-2.5 m, far > 2.5 m (chance 0.33). The level is our fast statistic, as dB of m.

## Answer: yes for V1 (quantile cuts); no for V2 (dB steps)

| Reading | CSI-Bench, three-class balanced (mean over 48 home x device groups) | Our house, 21 December: the nine circles at the marks / every 2 s window |
|---|---|---|
| **V1: cuts at the set-up walk's own 75th and 25th (CSI-Bench) or 37.5th (house) percentiles** | **0.54** (median 0.52; 77 % of groups above 0.41; pooled 0.56) | **7 of 9 right** (balanced 0.78) / 0.68 (225 windows) |
| V2: 6 and 14 dB below the walk's top level | 0.36 (pooled 0.41) | 4 of 9 (0.44) / 0.42 |
| R1, no set-up (known before) | 0.41 | — |
| R1, one walk at a known 1.5 m (known before) | 0.57 | — |

- **V1 meets the plan's bar.** It beats R1's no-set-up 0.41 by 0.13, comes close to the known-walk 0.57 without a
  tape measure or a label, and is far above chance in our house.
- **V2 fails, as predicted.** The fast statistic's dB scale is compressed near the board, so fixed dB steps from the
  two-leg law put most samples in "very close" or "close". Plan T's mark prediction says the same.

## In our house

- The set-up walk was the room's ordinary walks of 21 December, which went around the room, not from the board to the
  far end.
- V1 named A1, A3, B2, B3, C1, C2 and C3 right. It called A2 "very close" (its level is as high as A1's) and B1 "far".
  Room B's row is the one the floor plan says behaves differently.

## Limits

- **In CSI-Bench the "walk" is built from the group's own samples,** which hold each distance equally. Its shares
  (25 / 50 / 25 %) therefore match the quantiles exactly, which flatters V1. A real walk's shares depend on the room
  and on the path walked.
- **Our house gives nine steps.** That is encouraging, not evidence.
- Only while the person moves, like every distance reading so far.

## Proposal (not added to anything)

A set-up step for a new place: one slow walk through each room, from the door board to the far end and back. The class
cuts are that walk's own 75th and 37.5th percentiles. It needs no tape measure and no labels.

- Tomorrow's data could test it without changing any step. DW's long walks (A1 to A3 and back, C1 to C3 and back)
  would be the set-up walk, and DM's side steps the scored steps.
- The DW walks hold standing pauses, which would have to be left out (windows below the presence line). That makes it
  a reading to define before tomorrow's data, if it is wanted, as a dated descriptive addition
  to plan T.

## Robustness (plan a57e11f, committed before computing; `2026-12-24_s5d_robustness.py`, output beside it)

The cuts stay at the 75th and 25th percentiles. The set-up pool is rebuilt with uneven distance shares, standing in
for an installer who walks unevenly.

| Set-up walk | V1, mean over groups (median) | Groups above R1's 0.41 |
|---|---|---|
| Equal shares (study 5's construction, reseeded) | 0.55 (0.55) | 77 % of 48 |
| (a) Random shares, 20 draws per group | 0.51 (0.53) | 73 % of 48 |
| (b) The farthest distance missing | 0.54 (0.49) | 76 % of 38 |
| (c) The nearest distance missing | 0.53 (0.54) | 66 % of 41 |

- **V1 tolerates an uneven walk** by the plan's reading (a ≥ 0.50, b and c ≥ 0.45). Most of the 0.54 survives.
- In (b) and (c), groups lacking any of the remaining distances drop out (38 and 41 of 48), so those rows stand on
  fewer groups.
- In (b) the median falls to 0.49: a walk that stops short of the far wall does cost something.
- **Instruction kept simple:** "walk from the board to the far wall and back, once". A steady pace helps, but the
  result does not hinge on it.
