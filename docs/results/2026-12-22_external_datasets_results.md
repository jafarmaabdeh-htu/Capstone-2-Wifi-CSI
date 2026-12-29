# S2-S4 results: our frozen rules on two public datasets (2026-12-22, about 13:30)

**Exploratory.** The plan, the windows and what counts as "carries over" were committed before any outcome was computed
(9585ec5, `2026-12-22_external_datasets_plan.md`). The registered rules of the next session do not change. The two
datasets (3DO and Wallhack1.8k, both by Strohmayer and Kampel, TU Wien) were downloaded on
22 December; their md5 equal Zenodo's; they are kept outside git with a README each. Code:
`phase1/analysis/extdata.py` (reader) and the scripts named below, each with its printed output beside it
(`..._output.txt`). Post-hoc checks, written after a result was seen, are marked as such.

## In short

| Question | 3DO (7.2 m link through two plasterboard walls, directional antennas, three days) | Wallhack1.8k (18 m: a hallway, and five rooms through four 25 cm brick walls; two antenna systems) | Carries over? |
|---|---|---|---|
| Walkers called walking (fast statistic above 0.05) | **51 of 51** 50 s windows (93-100 %), fast +0.60 to +0.88 | **80 of 80** (both windows; 40 of 40 primary, 91-100 %), fast +0.26 to +0.90, every room through every wall | **yes** |
| Empty rooms, no baseline (J1b-z) | fires in **20 of 90** windows (22 %, 14-32 %; 16 an hour) | fires in **40 of 40** (91-100 %) | **no** |
| Empty rooms, with a baseline from the same place (V1) | **0 of 60** (0-6 %; day 1's thresholds on every other empty window: 1 of 80) | **0 of 16** (0-21 %) | **yes** |
| Sitting against empty (projection; 50 s windows) | AUC 0.97-1.00 by day, **0.99 pooled** (p 0.0001); cold start 49 of 49 | not recorded | **yes** (presence) |
| The activity rule's "still" for sitting and lying | **0 of 49** sitters and 1 of 23 lying chunks called still: the rest "walking" | not recorded | **no** (the 0.05 cut belongs to our link) |
| Lying against empty (120 s chunks) | AUC **1.00** (pooled p 0.0001); cold start 23 of 23 | not recorded | our "not seen" **does not** carry over (another geometry) |
| The fast statistic against the walker's distance from the link | falls with distance in **12 of 14** recordings (median Spearman -0.57), under an assumption about the frame | rooms: highest next to either end of the link, lowest mid-way | **yes** (3DO: under assumption A1) |
| Per-field gain steps (S3) | rare (0-3 % of packets) | **8-28 %** of packets, a factor of 2 | **yes**: the same factor-of-2 steps, on ESP32-S3 boards |
| Pink's fixed packet-level pattern (S3) | a weak copy in the HT field (10 % of the noise; \|corr\| 0.96 with ours) | none (patterns of their own at the band edges) | **no** (not universal) |

What it means for the project:

- **The walking detector travels.** Unchanged and untrained, it calls every walker walking on two other links, other
  boards (ESP32-S3), other antennas, other buildings, line of sight and through four brick walls at 18 m.
- **The no-baseline rule does not travel; the baseline rule does.** Our home's empty house is quiet enough that a
  window's own shuffles are a fair null (no false alarm at home: 0 of 39 windows of four sessions); in both other buildings the empty windows vary
  several times more than their shuffles (S2b), so J1b-z fires on empty rooms. With a baseline from the same place (V1)
  the same statistics gave no false alarm and lost no walker. **Lead for block F** (dated note in the pre-registration;
  nothing registered changes): F's headline reading is J1b-z; at a new place it may fail its Empty tests for this reason,
  while the V1 reading printed next to it, from the place's 10-minute baseline, is expected to hold.
- **"Still" against "walking" at 0.05 belongs to our link.** In 3DO a sitter (who moved head, arms and legs by protocol)
  between two directional antennas gives a fast statistic of +0.10 to +0.36, above the cut. S20 found the cut tied to the
  packet rate; this shows it is tied to the link too (the statistic is a signal-to-noise measure).
- **Per-field scaling (D-044) is needed beyond our boards.** The legacy-to-HT level ratio takes only the values 0.25,
  0.51-0.53 and 1.04-1.05 on all three receivers: steps of a factor of 2 (6.0-6.4 dB). Wallhack's receivers step in
  8-28 % of packets; scaling both fields together would raise their noise floor by 6-10 dB.

## S2, 3DO (`2026-12-22_s2_3do.py`)

51 recordings (9 empty, 14 walking, 15 sitting, 13 lying), 1,797,318 packets; one timestamp repaired; loss in the scored
windows 1.0 % median (largest 4.3 %). 50 s windows: walking 51, sitting 49 (11 sitting bouts under 60 s left out, as
planned), lying 13, empty 90; 120 s chunks: lying 23, empty 36.

| | Day 1 | Day 2 | Day 3 | Pooled |
|---|---|---|---|---|
| Walking called walking (J1b-z) | 13 of 13 | 14 of 14 | 24 of 24 | **51 of 51** (93-100 %) |
| the same with V1 (same day's b1; day 1's b1) | 13; 13 | 14; 14 | 24; 24 | 51; 51 |
| Empty 50 s windows, J1b-z fires | 7 of 30 | 3 of 30 | 10 of 30 | **20 of 90** (22 %, 14-32 %) |
| Empty 120 s chunks, the projection's J1b-z fires | 5 of 12 | 0 of 12 | 3 of 12 | 8 of 36 (22 %, 10-39 %) |
| Empty b2 and b3, V1 (same day's b1) | 0 of 20 | 0 of 20 | 0 of 20 | **0 of 60** (0-6 %) |
| Empty, V1 with day 1's b1 (all but day 1's b1) | 0 of 20 | 0 of 30 | 1 of 30 | 1 of 80 (0-7 %) |
| Sitting against empty, projection AUC (p) | 1.000 (0.018) | 1.000 (0.018) | 0.973 (0.018) | **0.991** (0.0001) |
| Sitting, plain slow AUC | 1.000 | 1.000 | 1.000 | 1.000 |
| Sitting, cold start (projection; plain) | 13; 13 of 13 | 19; 19 of 19 | 17; 17 of 17 | 49; 49 of 49 |
| Lying chunks against empty, projection AUC | 1.000 (0.018) | 1.000 (0.018) | 1.000 (not testable: 20 labellings) | **1.000** (0.0001) |
| Lying, cold start (projection) | 10 of 10 | 10 of 10 | 3 of 3 | 23 of 23 |

Medians: fast statistic walking +0.82, sitting +0.21 (+0.10 to +0.36), lying +0.08 (120 s), empty -0.018; projection
sitting +0.67, lying +0.57, empty +0.013. **Distance (under assumption A1: the link along x at y = 0, so |y| is the
distance from the link line):** per 2 s window, the lag-1 value against the walker's |y|: Spearman negative in 12 of 14
recordings (median -0.57; with x, along the link, median -0.08). That x barely matters while |y| does is itself what
A1 predicts; it is still an assumption (the 3DO paper, which would say, was not available).

Caveats: 3DO's sitting included deliberate head, arm and leg movements, and its lying was a fall scenario on the floor
(z about 0.05 m) between two directional antennas: neither is our natural sitting or lying in a bed behind a door. The
empty recordings may hold movement elsewhere in the building; the documentation does not say.

## S2b and S4b (post hoc): why the no-baseline rule fires on their empty rooms

`2026-12-22_s2b_null_width.py`, 50 s windows from 60 s of every empty recording, the same code on ours:

| | Fast statistic: spread across empty windows / the shuffles' spread | Fast z range | Slow statistic, median in empty windows | Slow z above 5 |
|---|---|---|---|---|
| Ours (two recordings, three links) | 0.4-2.2 | -5.6 to +2.5 | -0.05 to -0.01 | 0 of 24 |
| 3DO (nine) | 2.4-9.7 | -15.4 to +14.4 | -0.04 to -0.03 | 1 of 90 |
| Wallhack1.8k (four) | 4.2-17.4 | -24.7 to +25.4 | **+0.36 to +0.61** | 40 of 40 |

- **3DO: the fast part.** Its empty windows' fast statistic varies a little more than ours (SD 0.004-0.017 against
  0.002-0.010), while its shuffles vary far less (0.0016-0.0018 against 0.0026-0.0049): its packet noise is spread evenly
  over the subcarriers (S3: its largest common component carries 9-10 %, ours 41-46 %), so the average over 107
  subcarriers is very steady under shuffling, and ordinary slow wander of the empty channel becomes a z of 5 or more.
- **Wallhack: the slow part.** Its empty recordings carry a strong slow structure (+0.36 to +0.61, about the size of a
  sitter in 3DO). S4b (`2026-12-22_s4b_empty_slow.py`): it is not the gain steps: with only the packets at the main
  level it stays at +0.39 to +0.56, with each field's first component removed at +0.22 to +0.48, still firing in 39 or
  40 of the 40 windows; ours with 26 % gain steps (yellow, #33) shows none (-0.044). Something changes slowly in those empty
  recordings (the building or the link); the data cannot say which.
- Either way, a z against a window's own shuffles is calibrated only where the empty channel is as quiet as ours; a
  baseline from the place itself (V1) carries that calibration.

## S3, the receivers (`2026-12-22_s3_receivers.py`, `2026-12-22_s3b_ratio_levels.py`)

Empty recordings from 60 s; ours with the same code (2026-12-20 01:39 #1 and 2026-12-21 #33, three links each).

| | Ours (pink, classic ESP32) | 3DO (ESP32-S3) | Wallhack BQ (ESP32-S3) | Wallhack PIFA (ESP32-S3) |
|---|---|---|---|---|
| (a) level ratio, main level | 0.53 | 0.26 | 0.51 (LOS), 0.26 (NLOS) | 0.51, 0.50 |
| packets 3 dB or more off it | 0.1-0.6 %; yellow #33 26 % | 0-0.2 % (days 1-2), 1.0-3.1 % (day 3) | 28 %, 8 % | 17 %, 13 % |
| the other level, step | 1.04-1.05, +5.8 to +6.0 dB | 0.53, +6.3 dB | 0.25 / 0.53, -6.1 / +6.3 dB | 0.25, -6.1 / -6.2 dB |
| (b) floor per field; scaled together | -25.8 to -32.0 dB; +1.2 to +2.3 (yellow #33 +11.7) | -30.0 to -30.6; +2.3 to +2.7 (day 3 +3.7 to +5.7) | -26.5, -27.0; +10.3, +6.4 | -28.6, -19.5; +9.5, +1.8 |
| (c) first component's share, legacy / HT | 41 % / 46 % | 9 % / 10 % | 51 % / 29 % | 38 % / 20 % |
| the same component across own recordings, \|corr\| | 0.99 / 1.00 | 0.85 / 1.00 | 0.82 / 0.74 | 0.94 / 0.93 |
| \|corr\| with ours (S18b's pattern) | 1.00 / 1.00 | 0.05 / **0.96** (8 of 9; the ninth 0.00) | 0.06 / 0.07 | 0.01 / 0.00 |
| our pattern removes, of the packet-to-packet power | 38 % / 46 % | 7 % / 9 % | 1 % / 2 % | 2 % / 3 % |

(A random direction removes about 2 %.) Plan's verdicts: per-field gain steps "the same behaviour" in Wallhack (4 of
4), not in 3DO (0 of 9; ours 1 of 6); scaling together costs 3 dB or more in Wallhack 3 of 4, 3DO 3 of 9 (day 3), ours 1
of 6. **The same pattern as pink's in both fields: no, for all three.** Wallhack's receivers have strong patterns of
their own, weighted at the band edges (legacy mostly k = +15 to +26, BQ also -26 to -15; HT k = -28 to -18 and +12 to +28); 3DO's packet noise has
no strong pattern, but its weak HT component is pink's (0.96). Read with S18: the pattern is not a property of the chip
family, nor of pink alone; how strongly a receiver shows it differs from board to board (or setup to setup).

## S4, Wallhack1.8k (`2026-12-22_s4_wallhack.py`)

44 files, 737,266 packets; 4 damaged rows dropped (one each in four files); loss in the scored windows 2.3 % median
(largest 8.7 %). Person windows: 10-60 s of each 2-minute file (primary) and 60-110 s (secondary); empty: 50 s windows
from 60 s of the 10-minute recording.

| Link | Walking called walking | Arm-waving called walking | Empty called not present (J1b-z) | Two-class accuracy, J1b-z | V1 (secondary): persons walking; empty after 330 s present |
|---|---|---|---|---|---|
| LOS-BQ | 5 of 5 | 5 of 5 | 0 of 10 | 10 of 20 | 10 of 10; 0 of 4 |
| LOS-PIFA | 5 of 5 | 5 of 5 | 0 of 10 | 10 of 20 | 10 of 10; 0 of 4 |
| NLOS-BQ | 5 of 5 | 5 of 5 | 0 of 10 | 10 of 20 | 10 of 10; 0 of 4 |
| NLOS-PIFA | 5 of 5 | 5 of 5 | 0 of 10 | 10 of 20 | 10 of 10; 0 of 4 |
| Pooled | **20 of 20** (83-100 %) | **20 of 20** (83-100 %) | **0 of 40** (0-9 %) | 40 of 80 (50 %) | **40 of 40; 0 of 16** |

The secondary windows (60-110 s) give the same: 40 of 40 walking. Fast statistic medians: walking +0.89 (LOS-BQ), +0.63
(LOS-PIFA), +0.40 (NLOS-BQ), +0.54 (NLOS-PIFA); empty -0.002 to -0.009 (two LOS-BQ empty windows reach +0.070 and +0.079,
above the cut). NLOS, by room (1 is 1.8 m from the receiver, 5 is 16.6 m, next to the transmitter): fast +0.52 to +0.65
(room 1), +0.31 to +0.40 (2), +0.30 to +0.33 (3), +0.35 to +0.55 (4), +0.61 to +0.72 (5): every room through every
wall, strongest next to either end of the link, as our boards see a walker best near them.

Next to their published numbers, with the caution that the tasks differ (theirs: three classes, walking against walking
with arm-waving, 4 s windows, trained; ours: two classes, 50 s windows, no training): in-domain 86.8-92.0 %, across
domains 30.0-69.6 % over all their tables (BQ trained on LOS and tested on NLOS: 36.4 % without and 58.9 % with their
combined augmentation), chance 33 %. Our rule unchanged across all four domains: every walker called walking; the
two-class accuracy is 50 % with J1b-z (every empty window fires) and 56 of 56 (94-100 %) with V1 from the place's
first 4.5 empty minutes.

## Adaptations and corrections made while running (none changes a measure)

- Four damaged rows in Wallhack (a data field without 256 values) made the first S4 run stop; the reader now drops and
  counts such rows (3DO had none). S4 was run once more in full.
- S3's first run aligned the signs of its per-receiver mean component to the first recording, which in 3DO's HT field is
  the odd one out; the "largest weights" and "between receivers" lines were therefore wrong and are now aligned to the
  medoid. Its verdict line now applies the plan's "in both fields". The plan's measures (shares, agreement, |corr| with
  ours, removed power) did not change between the runs.
- The equality tests of both frozen scorers and the full stop test were rerun on their own Python after the libraries
  were installed in `.venv-ml`: all pass (see the commit message).
