# Part B, group 4 results: "Exposing the CSI" S6, the office (2026-12-23, about 05:23)

**Exploratory.** Structure note d8fa480, committed before scoring. The walking-cut test was fixed in 4161167.
- The reader was written after the note and run before being committed.
- Outputs: `phase1/analysis/2026-12-23_b_score_office_output.txt`, `..._c8_office_output.txt`,
  `..._office_walking_secondary_output.txt`. Per-window values: `phase1/analysis/c_features/office_s6.json`.

**Data.**
- One person in one office: 12 links (three routers x four antennas), 160 MHz, thinned to 75 a second.
- 6 windows of 10 s per activity (the note said 7; the 80 s recording holds six whole windows from 10 s).
- 72 windows in all.
- **The empty recording is one 80 s capture, so T1 rests on 2 windows.** Every number here is small.

## 1. Empty?

- The no-setup rule fires on 5 of 6 empty windows (balanced 0.58).
- The empty office is far from quiet for our statistics: its fast statistic sits at about 0.45, where our walking cut
  is 0.05.
- The five-spread line from 2 empty windows gives 0 false alarms in 4, but finds few (balanced 0.63). With three
  spreads, 0.87 (hindsight).

## 3. Walking: the first fair test of a quarter of the way (fixed in 4161167)

| Cut | Walking against everything else (as fixed) | Walking against resting postures and empty (labelled secondary) |
|---|---|---|
| 0.05 | 0.52 (62 of 64 others called walking) | 0.55 (every sitting, standing and lying window called walking) |
| f = 0.5 | 0.66 | **0.84** |
| **f = 0.25** | **0.66** | **0.84** |

- **Reading rule fixed in advance:** f = 0.25 within 0.03 of the better of the other two, and not below 0.05 by more
  than 0.03.
- **On this set it holds:** 0.66 and 0.84, equal to f = 0.5, both far above 0.05.
- **The predictions were too optimistic on levels:** 0.05 was predicted 0.70-0.85, f 0.5 0.85-0.95, f 0.25 0.80-0.92.
  "Everything else" includes running, jumping, clapping and other movement, which pass any walking cut. Their order
  held.
- "Standing" here moves more than walking (fast statistic 0.86 against 0.78), so it may be standing up and sitting
  down. The README does not say.
- CSI-Bench's room localisation, the second fair test, is still downloading.

## 4. Postures against the empty office

| Posture (6 windows each) | Found, no-setup rule | Found, five spreads (2 empty windows) | AUC against empty, slow (fast) |
|---|---|---|---|
| standing | 6 of 6 | 1 of 6 | 0.78 (fast 1.00) |
| sitting | 6 of 6 | 0 of 6 | **0.97** (0.36) |
| lying ("lay down") | 6 of 6 | 0 of 6 | **0.33** (0.33): lying is quieter than this empty recording |

- **The sitter separates from the empty office on the slow statistic (AUC 0.97), in the room with the receivers.**
- Lying does not: its windows are quieter than the empty recording, which was itself not quiet.
- The no-setup rule's "found 6 of 6" means little here, since it also fires on 5 of 6 empty windows.

## What it adds for a new building

- **The empty recording must be quiet and long enough.** This one was neither, and both lines suffer.
- **A walking cut from the place's own levels is needed:** 0.05 is meaningless where the empty level is at 0.45.
- **A sitter in the room with the receivers is visible (AUC 0.97)**, as in Brescia and 3DO. Lying is not, against this
  empty recording.
