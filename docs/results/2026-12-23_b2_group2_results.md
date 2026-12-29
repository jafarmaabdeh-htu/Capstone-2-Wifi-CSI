# Part B, group 2 results: Brescia 0-5 people, one office (2026-12-23, about 00:55)

**Exploratory.** Adaptation note `2026-12-23_b2_group2_adaptation.md`, committed (dbbe04f) before scoring.
- The reader (in `2026-12-23_b_features.py`) and the scoring changes (in `2026-12-23_b_score.py`) were written after
  the note, and run before being committed. They follow the note.
- Output: `phase1/analysis/2026-12-23_b_score_group2_output.txt`. Per-window values:
  `phase1/analysis/b_features/brescia.json`.

**Data.** 310 windows of 50 s from 33 captures. One link (two 802.11ax access points), about 31 packets a second, so
the slow statistics only.

| Bandwidth | nobody | 1 (sitting at the desk) | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| 20 MHz | 78 | 24 | | | 31 | |
| 40 MHz | 30 | 11 | 22 | 10 | 22 | 20 |
| 80 MHz | 10 | 11 | 21 | 10 | 9 | 1 |

## 1. Is it empty?

| Place | T0 (our numbers): balanced, false alarms | T1 (short empty recording): balanced, false alarms | T3 (model from the other sets) |
|---|---|---|---|
| Brescia 20 MHz | 0.95; **8 of 78** | **1.00; 0 of 47** | 0.50 |
| Brescia 40 MHz | 0.82; **11 of 30** | **0.50: nobody found (0 of 85)**, 0 false alarms | 0.50 |
| Brescia 80 MHz | 0.90; 2 of 10 | 0.92; 1 of 6 | 0.50 |

**Where T0's false alarms come from.**
- 20 MHz: all 8 on 12 July, when "people walk down the corridor outside the closed office door" (8 of 40). At night,
  24 July, 0 of 38.
- 40 MHz: the empty office at 3 PM, 30 July, 11 of 30.
- 80 MHz: corridor traffic, 2 August, 2 of 10.
- So our no-baseline rule fires on movement outside the room.

**Why T1 fails at 40 MHz.**
- Its empty recording (30 July, afternoon) varies a lot, so five robust spreads put the line above every person.
  The people were recorded 1-2 August.
- The separation itself is perfect: the sitter's slow statistic is above every empty window (AUC 1.00).
- With one spread instead of five, balanced accuracy is 1.00.
- **So group 1's "V1's five spreads carry everywhere" does not hold here.** An empty recording taken in a busy
  afternoon makes T1 blind.

**T3 fails on this set (0.50).** The models from the other sets lean on the fast statistic, which this set cannot give
at 31 packets a second, so they call every window empty.

## 4. A person sitting at a desk, working on a laptop

| Place | Found at T0 | Found at T1 | AUC against the empty office |
|---|---|---|---|
| 20 MHz | **24 of 24** | 24 of 24 | slow 1.00, projection 1.00 |
| 40 MHz | **11 of 11** | 0 of 11 (T1 too strict, above) | 1.00 |
| 80 MHz | **11 of 11** | 11 of 11 | 1.00 |

The same-day comparisons:
- 12 July (20 MHz): the sitter's slow statistic is 11 robust spreads above the empty office.
- 2 August (80 MHz): also 11 spreads above.

**A sitting person IS found here.** They are in the room with both access points, typing and moving a little. In our
house the sitter is in a room behind a door, off every link's line, and is not found (0 of 12). Neither is Intel's
sitter at a computer (2 of 9).

## 5. More than one person (B3)

| Place | Quiet-second share, median per count | Slow statistic relative to the empty office, median per count | 2 or more against 1 (AUC): quiet share / slow |
|---|---|---|---|
| 20 MHz | 1: 0.22, 4: 0.00 (different days) | 1: +11.1 (12 Jul), 4: +9.1 (24 Jul) | 1.00 / 0.03 |
| 40 MHz | 0.00 for every count 1-5 | same day, 1 Aug: 2: +4.1, 3: +3.6, 4: +2.3, 5: +3.9 | 0.48 / 0.37 |
| 80 MHz | 0.00 for every count 1-5 | 2 Aug: 1: +10.8, 2: +10.8; 1 Aug: 3: +10.0, 4: +10.9, 5: +9.8 | 0.58 / 0.46 |

**Our statistics do not count people in this office.**
- One person already gives the full change. Two to five give no more, on the same day.
- The quiet-second share is 0.00 for every count at 40 and 80 MHz.
- Our built-scene cut (0.85) calls everyone "two or more" (balanced 0.50).
- The 20 MHz split (0.22 against 0.00) compares two different days, so it cannot be read as a count.

**Beside it (group 1 sets):** where the extra people move, the fast statistic relative to the empty place separates
one from two or more:
- WiCount 0.94;
- Intel 0.83, with only 2 two-person windows.

So more people means more movement, not more people as such.

## The T3 correction (whole set left out), for group 1

| Building | Group 1 as committed | Other sets only (now) |
|---|---|---|
| Our house | 0.81 | 0.83 |
| 3DO d1 / d2 / d3 | 0.89 / 1.00 / 0.89 | 0.94 / 1.00 / 0.94 |
| TU Wien DP LOS / NLOS | 0.96 / 0.99 | 1.00 / **0.90** |
| Wallhack LOS / NLOS | 1.00 / 0.92 | **0.67 / 0.75** |
| Intel | 0.44 | 0.61 |
| WiCount | 1.00 | 1.00 |

Group 1's T3 was helped by the same set's other scenario (Wallhack, TU Wien). The model from other places is weaker
than group 1 said. The training pool also grew with Brescia, so not every change is the correction.

## What group 2 adds to the answers for a new building

- **Empty?**
  - A short empty recording is still the key: 20 MHz 1.00, 80 MHz 0.92.
  - But it must be quiet. A busy-afternoon recording made our five-spread line blind (40 MHz).
  - Movement outside the room (a corridor) causes our no-baseline rule's false alarms.
- **Sitting:** found (100 %) when the person is in the room with the link and works at a desk.
- **More than one person:** not counted by our statistics when people sit. Where they walk, more people means more
  fast change (WiCount, Intel).
