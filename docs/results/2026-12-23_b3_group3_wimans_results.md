# Part B, group 3 results: WiMANS classroom, 0-5 people (2026-12-23, about 02:00)

**Exploratory.** Adaptation note `2026-12-23_b3_group3_wimans_adaptation.md`, committed (632e2a5) before scoring.
- The reader (in `2026-12-23_b_features.py`) and the scoring changes (in `2026-12-23_b_score.py`) were written after
  the note and run before being committed. They follow the note.
- Output: `phase1/analysis/2026-12-23_b_score_group3_output.txt`. Per-window values:
  `phase1/analysis/b_features/wimans.json`.
- **One place only:** the 575 classroom samples on disk, 2.4 and 5 GHz, 0-5 people. The download is paused.
- Samples are 3 s long, so only the fast statistic is used. Its 9 antenna pairs are taken as links, best of 9.

## The two bands are not the same signal

- **2.4 GHz is buried in packet-to-packet noise.** Each packet's scaled shape changes by about 0.47 from one packet to
  the next, against 0.04 at 5 GHz. In an empty sample the amplitude moves ±8-10 on about 60, against ±1 at 5 GHz.
- With the plan's thinning (keep every 9th packet), **at 2.4 GHz our statistics see nobody at all.** Walkers are not
  seen either: every class has a fast statistic of about 0 and z about 0.
- **Post hoc (labelled), averaging each 9 packets instead** finds some of the walkers at 2.4 GHz. Found 53 % in all;
  two walkers 11 of 11. One person standing still is still not found (AUC 0.52). Output:
  `..._group3_posthoc_averaged_output.txt`.
- Our own boards are clean at 2.4 GHz, so this is WiMANS's Intel 5300 at 2.4 GHz in that room, not the band itself.

## 5 GHz, as planned

| Question | T0 | T1 | Notes |
|---|---|---|---|
| 1. Empty? | balanced 0.96, false alarms 2 of 50 | 0.96, 0 of 30 | T3 (other sets) 0.97 |
| 3. Walking, one person, against the other actions | 0.81 (precision 0.21) | 0.79 | the place's own cut (0.66) gives 0.90; sitting down, standing up and the others also pass our 0.05 |
| 4. One person standing still against the empty classroom | found 6 of 10 | 3 of 10 | AUC 0.93; about 3 robust spreads above empty |
| 4. Sitting down, lying down, standing up (movements) | found 5 of 5 each | 5 of 5 each | movements, not postures |

**5. More than one person** (the fast statistic relative to the empty classroom, median per count):

| People | 1 | 2 | 3 | 4 | 5 | 2 or more against 1 (AUC) |
|---|---|---|---|---|---|---|
| all standing still | +3.2 | +15.1 | +17.0 | +16.8 | +16.5 | **0.91** |
| all walking | +31.3 | +32.6 | +35.9 | +36.4 | +35.9 | **0.91** |
| any mix | | | | | | 0.71 |

Neighbouring counts 2-3, 3-4 and 4-5 have AUC 0.33-0.79, so not separable.

**Reading:**
- In this classroom at 5 GHz, one person is told from two or more at AUC 0.91, whether they stand still or walk.
- Beyond two, the signal saturates. So there is no head count, only "one or several".
- With the actions mixed, the signal reflects what people do more than how many there are (0.71).
- The numbers per cell are small (3-11 samples for 2-5 people per kind).

**The T3 pool.** With WiMANS added, some other buildings' T3 changed (3DO d1 0.94 → 0.83). T3 depends on which other
sets are in the pool. T0 and T1 did not change.

## What group 3 adds for a new building

- **More than one person:**
  - One against several is possible where the link is strong and inside the room: WiMANS 5 GHz, 0.91. Brescia's
    office could not, where people sat at desks and our statistics saturated with one.
  - No set gives a count beyond "several".
- **A person standing still:** found 6 of 10 in the classroom at 5 GHz.
- **Hardware and band can make a place unusable for our method:** WiMANS 2.4 GHz. A quick check of packet-to-packet
  noise in the empty recording (T1) would show it at set-up.

## The other two rooms (added 2026-12-23, about 03:09, after the download finished; read as in the addendum 20bc03f)

All 1,725 drawn files are in (`data/external/wimans_kaggle/amp/SHA256SUMS`).
- Output: `phase1/analysis/2026-12-23_b_score_wimans_all_rooms_output.txt`, with the post-hoc averaged reading beside
  it.
- C3 on these rooms: `..._c3_all_rooms_output.txt`.

| Room, 5 GHz | Empty? T0 / T1 (false alarms) | One person standing still found (AUC) | Walking, ours / own cut | One against several (AUC): all still / all walking / any mix |
|---|---|---|---|---|
| classroom | 0.96 (2 of 50) / 0.96 (0 of 30) | 6 of 10 (0.93) | 0.81 / 0.90 | 0.91 / 0.91 / 0.71 |
| empty room | **0.99** (1 of 50) / 0.99 (0 of 30) | **9 of 10 (0.98)** | 0.80 / 0.90 | **0.92** / 0.77 / 0.70 |
| meeting room | **1.00** (0 of 50) / 0.99 (0 of 30) | **9 of 10 (1.00)** | 0.81 / 0.89 | **0.90** / 0.69 / 0.68 |

People standing still, change from empty in robust spreads, per count (1 / 2 / 3 / 4 / 5):

| Room | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| empty room | +7 | +19 | +19 | +19 | +22 |
| meeting room | +9 | +19 | +15 | +18 | +22 |

**At 2.4 GHz, all three rooms are the same as the classroom:** our method sees nobody, not even walkers. Post hoc,
averaging packets finds about half of the people, but not a person standing still.

## Reading

**The classroom's findings hold in the two other rooms at 5 GHz:**
- presence 0.96-1.00;
- one person standing still found 6-9 of 10;
- one against several people standing still at AUC 0.90-0.92, saturating after two.

Walkers separate less in the two other rooms (0.69-0.77): one walker already gives most of the change. C3's rule (f
from the classroom) gives 0.54-0.65 in the other rooms and stays a failure.
