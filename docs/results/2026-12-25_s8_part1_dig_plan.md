# Part 1 of 24 December, the dig (S8): plan fixed before its numbers (2026-12-25, about 00:32)

**Status: exploratory throughout. No pass mark.**

**What was already seen when this was written:**
- the frozen readings of plan T and its two descriptive readings (a88779b);
- the per-step and per-minute RSSI of each link (orange's level changes with Room C's door).

No other number from tonight's recording has been computed. Every choice here is made after those outputs, so a finding
from S8 is post hoc for tonight and needs another night to confirm it.

**Common to every part:**
- **Code:** plan T's frozen loader and statistics: `ts.load`, `fast_level`, `slow_proj` (plain slow statistic and
  projection), `sns.zlink_arrays` (J1b-z at z > 5) and `sns.v1_thresholds`.
- **Own boards:** Room A yellow, Room B white, Room C orange. The walking cut is 0.05 on the best fast statistic.
- **Inputs:** the confirmed T map of the session (`phase1/data/2026-12-24_205425_stepmap_T.json`).
- **DM step levels:** as in plan T (own board, fast statistic, 10-55 s).
- **Script:** `phase1/analysis/2026-12-25_s8_part1_dig.py <part>`, with each part's output written beside it.

## S8a. The whole output flow, end to end (the capstone's output)

**Window lengths:** L = 10, 30 and 60 s, in non-overlapping windows inside each truth span.

**The flow, in order:**
1. **Present (V1 at L).** The line comes from main step 2, from 60 s to its end. Windows are L s long, one every L/10 s
   (the registered V1 uses 50 s windows every 5 s). Take each window's best-of-3 fast value and best-of-3 slow value;
   each line is the median + 5 robust spreads. A window is present if its best fast or its best slow value is above its
   line.
2. **Activity.** A present window is "moving" if its best fast value is above 0.05; otherwise it is "present, still".
3. **Room.** For a moving window: the board with the highest fast value.
4. **Distance class.** For a moving window: the named room's own board's fast value, given the nearest of that room's
   per-mark levels (as DM (b)).
   - For a DM window, the levels are the means of the DM step levels of the other rounds (leave one round out).
   - For any other window, they are the means over all rounds.
   - Room B's levels come from its rounds 1-2.
5. **Still windows.** The room and class are carried from the latest moving window earlier in the same recording. If
   there is none, they stay empty.

**Truth spans and the right answer:**
- **DM rounds 1-3**, 0-60 s: "room, moving, class of the mark".
- **DM round 4**, 0-60 s: the same. Then 60-120 s: "room, still, class of the mark" (the carried answer). The first
  still window includes the stop.
- **DW**, 0-120 s: room only. The person walks and pauses, so activity and class are not scored.
- **PM_sit and PM_lie**, 60-420 s: "present in Room B". The room may come from a moving window or be carried. Activity
  is reported.
- **Empty tests** DM_E1, DM_E2 and PM_E, from 60 s to the end: "empty".

**Reported, per L and per group** (DM rounds 1-3, DM round 4 moving, DM round 4 still, DW, PM_sit, PM_lie, Empty):
- presence right;
- moving or still, as called;
- room right among moving windows (DM, DW);
- class right among moving windows with the right room (DM);
- **the full answer right**: for DM, room, activity and class; for PM, present with Room B named; for Empty, "empty";
- per step, its most frequent full answer, right or wrong (round 4 split into its moving and still halves);
- the confusion of DM's full answers.

**Secondary lines:**
- J1b-z presence (fast, slow or projection, any link, z > 5) on DM round 4's still windows and the Empty windows, at
  each L;
- the set-up-walk cuts (1e92f67) in place of the leave-one-round-out levels, for Rooms A and C.

## S8b. Distance across nights and across rooms

**Data:**
- tonight's 30 DM step levels;
- 21 December's circle levels, one per room and mark (the frozen `--before` file).

**Readings:**
1. Per room and mark: tonight's mean and SD over the rounds, beside 21 December's circle.
2. Across nights, both ways (nearest class, per room):
   - 21 December → tonight (DM (c), printed again);
   - tonight's per-mark means over all rounds → 21 December's 9 circles.
3. Across rooms, tonight: each room's steps get the per-mark means of the other two rooms' steps.
4. One house-wide set of levels (per-mark means over all rooms, leaving one round out), beside the per-room levels
   (DM (b)).
5. The set-up walk across rooms: Room A's walk cuts on Room C's steps, and Room C's on Room A's (rounds 1-4).
6. Separation per room: the gap between neighbouring marks' means, divided by the pooled within-mark SD.

Each of 2-5 is reported as k of n (chance 1/3) with its confusion table (true by named). No p value carries a verdict.

## S8c. Round 4: the class carried into the still minute

This is part of S8a's flow. For DM round 4's still windows, at each L:
- the share called present (V1, with J1b-z beside it);
- the share with the carried class right;
- the share with the full answer right.

Per step: the share of its still 10 s windows called present.

## S8d. Natural movements on cue: kinds, size and the time between cues

On PM_sit and PM_lie, with plan T's PM line (per link and statistic, the 99th percentile of 8 s windows tiled over PM_E
and main step 2 from 60 s):
1. **Size per movement.** Per kind of movement, posture and link: the cue window's size above the line (-2 to +6 s),
   in dB of m = r / (1 - r) (r clipped to 0.0001-0.9999, as in study 6): dB(value) - dB(line), separately for the fast
   and the slow statistic. Median over the three repetitions.
2. **The time between cues.** The control windows (+10 to +18 s, plan T's), per link and statistic (fast, slow,
   projection):
   - the AUC against the empty 8 s windows (the same tiling);
   - the share above the line.
3. **Reference:** the same AUC for the cue windows.

## S8e. Empty tests with tonight's line and with the lines of 20 and 21 December

**The lines.** V1 (50 s windows every 5 s, from 60 s; best-of-3 fast and slow; median + 5 robust spreads) from three
baselines:
- 2026-12-20_222340, segment 1;
- 2026-12-21_223210, segment 1;
- tonight's main step 2.

**What each line is applied to:** tonight's non-overlapping 50 s windows:
- **nobody home:** DM_E1, DM_E2 and PM_E (from 60 s), and tonight's baseline (from 60 s; for the old lines only);
- **people:**
  - DM rounds 1-4 moving (5-55 s);
  - round 4 still (65-115 s);
  - DW (5-55 and 65-115 s);
  - PM_sit and PM_lie (from 60 s).

**Reported:** per line, the false alarms (k of n) with the hours between the line and the test, and the detections per
group.

## S8f. Room naming on tonight's walking windows

**Windows:** 10 s windows (and 30 and 60 s for DM) inside DM's moving spans and all of DW's 120 s, kept where the window
is called walking (best fast above 0.05).

**Two rules:**
1. **Strongest board:** room right, k of n, per room.
2. **Rule H's ranks** (the label-free form of A2 (ii)): each board's fast value is ranked among the same board's values
   over all of tonight's walking windows at that L, with no labels. The room is the board with the highest rank.

Earlier nights' figures are quoted beside these, not recomputed.

## S8g. Stability of the links

1. Each link's median RSSI over the baselines of 20, 21 and 24 December (from 60 s), and per step tonight.
2. Orange: every change of more than 3 dB between consecutive minutes, beside the steps around it.
3. White and yellow: the largest change between consecutive minutes while recording.
4. **Room C's distance against orange's level:**
   - Over Room C's 12 DM steps: the Spearman correlation of each step's deviation from its mark's mean level with
     orange's median RSSI in that step.
   - Orange's fast level in each nobody-home recording (from 60 s; 10 s windows, median) beside its RSSI there.

**Not done here:** anything that would choose a new rule on tonight's numbers and score it on the same numbers.

## Clarification of 2026-12-25 about 00:39 (before any S8 number)

- S8a writes every window's answer in the page's output format to a table beside its output
  (`phase1/analysis/2026-12-25_s8a_windows_L<L>.tsv`):
  - moving windows: "Room A · moving · close";
  - still windows: "Room A · still · close (carried)";
  - otherwise "empty", or "someone · still · room unknown".
- For every wrong answer it names the first stage of the flow that failed (presence, activity, room, distance), counted
  per L and group. The 60 s windows are printed in that format.
- Nothing else in the plan changes.
