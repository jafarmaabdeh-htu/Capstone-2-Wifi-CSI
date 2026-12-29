# Common mode across the three boards: results (2026-12-24, exploratory)

- **Plan:** 9779fe0, committed before any number.
- **Code:** `phase1/analysis/2026-12-24_s6c_common_mode.py` (as planned) and
  `2026-12-24_s6c_common_mode_rscale.py` (POST HOC, see below); outputs beside them.
- **Data:** 18 nobody-home windows (four sessions, 70 s), the six natural sittings and the standing steps of 21 December.

## The planned reading could not be read on its scale

- Most nobody-home windows have a slow lag-1 value at or below zero. The planned dB of m transform clips those to its
  floor, so the planned spreads came out as zero.
- **Post hoc** (added after the first output, said so): the same study on the raw lag-1 scale r. Nothing else changed.

## Results (r scale, post hoc)

**1. The empty spread** (robust spread over the 18 windows; change from raw to CM2 as 20 log10 of the ratio):

| | orange | white | yellow |
|---|---|---|---|
| Projection, raw → CM2 | 0.029 → 0.017 (**-4.6 dB**) | 0.074 → 0.037 (**-5.9 dB**) | 0.039 → 0.028 (**-2.7 dB**) |
| Plain, raw → CM2 | +1.7 dB | -2.3 dB | +1.4 dB |

- With CM2 (each link's slow series after what the other two links' projections explain, inside the window), the
  projection's empty spread narrows on all three boards.
- On yellow the worst window also comes down, from 0.141 to 0.050 above the median. On white it goes from 0.125 to
  0.084; orange's worst rises a little, from 0.029 to 0.044.
- The plain statistic does not narrow.
- **CM1** (each link minus what the other two links' values predict, fitted on other sessions) does not help: it widens
  white's and yellow's spread.

**2. The six sittings** (the projection, the registered detector for a sitter):

| | AUC own board / highest board | Above every 21 Dec nobody-home window (own board) | Cut at the other sessions' highest nobody-home window: found / false alarms |
|---|---|---|---|
| Raw | 0.87 / 0.93 | 5 of 6 | 4 of 6 / 2 of 18 |
| **CM2** | 0.86 / **0.97** | 5 of 6 | **5 of 6 / 1 of 18** |
| CM1 | 0.81 / 0.91 | 5 of 6 | 2 of 6 / 2 of 18 |

On the planned dB scale, where ties at the floor count, CM2 was also the best: highest board 0.97, 5 of 6 found, 1 false
alarm.

**3. The room named** (the board with the highest value; raw = the strongest board):

| | Raw | CM2 | CM1 |
|---|---|---|---|
| Sitting (6) | plain 5, projection 4 | plain 5, projection 4 | 4, 4 |
| Standing, 2 min (6) | plain 4, projection 5 | **5, 5** | 4, 3 |
| Standing, 1 min at the marks (18) | 14, 14 | 13, 11 | 12, 6 |

**The room is not named better.** CM2 helps the two-minute standing steps by one and costs the one-minute steps one to
three. Room A stays the hard room (3 of 6 at the marks, raw and CM2).

## Reading

- By the plan's bar, CM2 on the projection is **worth proposing on the post hoc scale**:
  - the spread narrows by at least 2 dB on all three links;
  - no sitting is lost (5 found against 4);
  - fewer false alarms (1 against 2 of 18).
- **The numbers are small** (18 empty windows, 6 sittings), and the scale was changed after the first output. It is a
  lead for a planned check, not a rule.
- **Proposal (nothing added):** a descriptive reading on tomorrow's data, CM2's projection beside the plain projection.
  - For the sitting and lying steps of the movements block (PM) and their Empty test;
  - on another night, for block A's registered sittings.
  - Fixed on the r scale before the data.
- A common part of the empty house's slow wander does exist across the boards. It shows on the projection, the smooth
  part of the signal, and not on the plain statistic. That fits a building-wide slow change (or the receiver)
  rather than a door.
