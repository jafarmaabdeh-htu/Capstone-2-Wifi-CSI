# Tonight's new blocks (23 December): plan and frozen analysis, fixed before any recording (2026-12-23, about 14:14)

**Status:** proposed optional blocks, beside the pre-registration
(`docs/results/2026-12-22_next_session_preregistration.md`). They join it once they are approved.
Everything here is exploratory unless a pass mark is named. The frozen script is
`phase1/analysis/2026-12-23_t_tonight.py` (plan name "T"). Its `--before` run re-reads 21 December with the same code
and writes the frozen "before" values, `phase1/analysis/frozen/t_before_2026-12-21.json`. Both are committed with this
text.

**The stated design, as in the published work:**
- Every reading of distance here needs movement.
- Like the state machine of Hu et al. (2024), the distance of a person who has stopped moving is not read. It is carried
  from the last movement while the person stays present.

## Common to every block

**Processing:**
- The frozen loader's packet cleaning and per-field scaling (`score_helper_and_second_place.prep`).
- The statistics of `score_next_session.py`: fast statistic, slow statistic and cosine projection, and J1b-z at
  z > 5.
- Own board: Room A yellow (TX3), Room B white (TX2), Room C orange (TX1).

**Marks:** A1/B1/C1 at 0.5 m, A2/B2/C2 at 1.75 m and A3/B3/C3 at 3.70 m from the room's door board, along the row
direction written on the sheet. The user's classes are very close (under 1 m, mark 1), close (1-2.5 m, mark 2) and far
(over 2.5 m, mark 3).

**Two definitions of a step's level, so that the two sets of numbers are not read as a contradiction:**
- **"fast level"**, the frozen reading here: the own board's fast statistic over 10-55 s of the step (the median of the
  lag-1 statistic over 2 s packet windows).
  - 21 December's circles on this measure (per-field re-run, 10-60 s): A 0.58 / 0.54 / 0.08, C 0.46 / 0.21 / 0.13,
    B 0.32 / 0.41 / 0.21.
- **"10 s chunk median"**, printed beside it: the median over the step's 10 s chunks of the same lag-1 quantity. The
  figures first given on 23 December at 13:36 are of this kind: A 0.69 / 0.60 / 0.12, C 0.56 / 0.28 / 0.22,
  B 0.42 / 0.46 / 0.27.
- Same ordering, different window lengths.

**Stop tests and exclusions:**
- The map must be confirmed (no `_draft` key).
- A link above 150 packets a second stops the run (the registered RATE_STOP).
- A step whose own board has fewer than 200 packets in a reading window is "not testable" for that reading (listed).
- The registered loss-redo rule applies: a step with a link above 10 % loss, recorded again at once, is replaced by its
  redo.
- DM's pass mark needs at least 3 complete rounds in both Room A and Room C, or it is "not testable".

## The "before": 21 December re-read with this code (`--before`; R2)

**Circles, own board, 10-55 s, at 0.5 / 1.75 / 3.70 m:**

| Room | Fast level | 10 s chunk median | F_p |
|---|---|---|---|
| A | 0.578 / 0.535 / 0.069 | 0.674 / 0.581 / 0.135 | 0.544 / 0.510 / 0.046 |
| B | 0.319 / 0.409 / 0.205 | 0.398 / 0.473 / 0.274 | 0.242 / 0.362 / 0.126 |
| C | 0.471 / 0.238 / 0.144 | 0.532 / 0.276 / 0.210 | 0.460 / 0.236 / 0.170 |

- The 13:36 figures (0.69 / 0.60 / 0.12 ...) are the 10 s chunk medians over the whole minute; on 10-55 s they read as
  above.
- **F_p against the fast level over the nine circles: Spearman +0.98.** On our 20 MHz links, F_p is the same
  movement-to-noise quantity as the fast level, as the physics check predicted.
- The two standing rounds (own board, slow statistic, 10-55 s) are the frozen calibration for DH's still part (c).

## W0: white's level (no extra recording)

- White's median RSSI is read over the baseline (main step 2, from 60 s) and over each of DM's two Empty tests.
- If either Empty test differs from step 2 by more than 3 dB, Room B's DM steps after that point are "not testable"
  (white moved).
- Every link's RSSI is printed the same way.
- On 21 December white was about 10 dB off its own baseline during the circles, so Room B could not be read.

## DM: distance while moving (Rooms A and C; Room B exploratory in rounds 1-2)

**Steps:**
- Teach, walking, with the floor mark set; "Record for" 1 min; start delay 20 s.
- On the mark, side steps WITHOUT TURNING: a step or two to one side, then the same to the other side, within about
  half a metre of the mark, facing the door all the time, at a natural slow pace, for the whole minute (amendments
  below: no turning).
- Four rounds in these orders, drawn with seed 20261223 (the sheet prints them):
  - Round 1: A1, A3, C3, C1, A2, C2, then B2, B3, B1
  - Round 2: A3, C1, A2, C3, A1, C2, then B2, B1, B3
  - Round 3: C3, A3, C1, A1, C2, A2
  - Round 4 (DH, 2 min each): C1, A2, C3, C2, A1, A3
- A 2-minute Empty test (Blind test, truth Empty, start delay 90 s) after round 2 (DM_E1) and after round 4 (DM_E2).

**Readings, all frozen:**
- **(a)** Per room, the Spearman correlation of the fast level with distance over all of the room's DM steps (round 4
  read on 10-55 s), with a within-room permutation p (10,000 shuffles of the distance labels, seed fixed).
- **(b)** Three classes, leaving one round out:
  - the cut-offs are the midpoints between the other rounds' mean level per mark, per board;
  - each step of the held-out round goes to the nearest class;
  - the accuracy is over all steps, with a binomial p against 1/3.
- **(c)** (descriptive since the amendment below) Across nights: the same classes with 21 December's circle levels (from the `--before` file) as the
  calibration, scored on tonight's steps.
- **(d) F_p and F_s** (Hu et al. 2024, arXiv 2404.19182, eq. 4), fixed now where the paper does not say:
  - Per packet, the power response G = |H|^2 per subcarrier, divided by its field's mean.
  - A Hampel filter per subcarrier: 7-packet window, 3 scaled MADs, replaced by the median.
  - The Pearson correlation over time between ADJACENT subcarriers, averaged over the pairs inside a field. Pairs never
    cross the field boundary, the DC gap or the unreliable index 26 (the paper says only "adjacent").
  - 2 s windows (200 packets) stepping 1 s; the step's F_p is the median over 10-55 s.
  - F_s is the least-squares slope of the 1 s F_p series over 5 s.
  - Readings (a)-(c) are repeated with F_p in place of the fast level.
  - The Spearman correlation between F_p and the fast level is printed over all DM steps.
- **(e)** The 10 s chunk medians, printed beside the readings.

**Pass (the only pass mark of tonight's new blocks):** (a) with p < 0.05 in both Room A and Room C.

**Power** (21 December's round as the truth, round-to-round SD 0.06-0.14): 4 rounds pass with 77-98 %.

**Predictions:**
- (b) 0.61-0.75 and (c) 0.56-0.72 (chance 0.33).
- **Very close against close may not separate in Room A** (0.58 against 0.54 on 21 December); far should.
- F_p tracks the fast level (|rho| at least 0.7), because at 20 MHz the phase between adjacent subcarriers moves only
  0.02-0.06 rad for a path a few metres longer. So F_p measures movement against noise, not range, and does no better
  than the fast level.

**If it fails:** 21 December's order was partly chance, and distance while moving is not readable in this layout at
20 MHz beyond near against far.

## DH: move, then stop (inside DM's round 4)

**Steps:**
- Round 4's steps last 2 min: side steps 0-60 s, then standing still on the mark 60-120 s.
- The user switches at 1:00 on the phone's stopwatch (flight mode), started at the page's start sound.

**Readings, frozen:**
- (a) The class from the moving part, as DM's (b) and (c) on 10-55 s.
- (b) The still part (70-115 s) is "present" by J1b-z (fast, slow or projection on any link, z > 5), and by V1 from
  step 2. V1 is the median + 5 robust spreads of step 2's 50 s windows, per link; the 45 s window is said as a
  deviation.
- (c) The still part's own class, from 21 December's two standing rounds (own board, slow statistic, `--before` file),
  against the true class.
- (d) F_p over the still part against the moving part.

**Prediction:**
- (c) is at chance (21 December: 8 of 18), so the still part "contradicts" in about 2 of 3 steps.
- So the answer must be carried from the movement, and (b) decides whether the system can keep it.
- F_p drops when the person stops, as the paper's own design expects.

## DW: mark-to-mark walks (optional, right after DM; about 10 min)

**Steps:**
- Four steps of 2 min (Teach, walking, mark set to the far end of the walk, start delay 20 s): Room A long (A1 to A3,
  3.20 m), Room A short (A1 to A2, 1.25 m), Room C long, Room C short.
- Schedule from the page's start sound (stopwatch):
  - stand on mark 1 until 0:10;
  - walk out at 0:10, 0:50 and 1:30;
  - walk back at 0:30, 1:10 and 1:50;
  - stand still between walks.
- That gives 6 walks per step and 24 in all.

**Speed was tried two ways before freezing this (23 December, on 21 December's walks):**
- WiSpeed's estimator (arXiv 1712.00348: v = 0.54 lambda / tau at the first local peak of the ACF's differential) is
  decided by noise on our links: empty windows gave the same 2.3 m/s as walking.
- S5's half-decay lag of R(k)/R(1) (HT field), which skips the noise spike at lag 0, is found in 94-96 % of 2.5 s
  windows during movement:
  - room walks: median 35 ms (IQR 28-43);
  - circles: median 52 ms (IQR 40-66);
  - empty windows: mostly not found (only 40 % found, at about 13 ms).
- So the speed readings below use the half-decay lag.

**Readings, frozen (all descriptive; no pass mark):**
- **(i) Duration:**
  - The own board's fast statistic in 0.5 s sub-windows, sliding by 0.1 s, over each walk's slot (1 s before the cue
    to 9 s after).
  - "Moving" means above the median + 5 robust spreads of that step's stand sub-windows (the last 5 s before each cue).
  - The duration runs from the first to the last moving sub-window, plus 0.5 s, needing at least 3 in a row.
- **(ii) Distance walked:**
  - The half-decay lag tau over the moving interval (the HT field, packets exactly k apart).
  - The walked distance is C x duration / tau.
  - C is fitted on one room's 12 walks (the median of tape x tau / duration) and scored on the other room's walks, and
    the reverse.
- **Reported:**
  - the AUC of long against short walks by duration alone, and by C x duration / tau;
  - the median error against the tape, in m and %;
  - direction (out = away from the board, back = towards it): the sign of the own board's fast-level trend and of F_s
    over the slot, right in k of 24 (chance 12, binomial p);
  - descriptive only: the tracker "start very close; after each walk, old position ± walked distance (sign from the
    direction reading)", with its class right at k of 24 stops.

**Predictions:**
- Duration separates long from short (AUC at least 0.8).
- The distance error is about 30-50 %.
- Direction is right in 15-18 of 24.

**If it fails:** at 100 packets a second and 20 MHz our links give movement, not path length. The published speed
methods sampled at 1,500 a second.

## PM: natural movements on cue (Room B if W0 passes, else Room C)

**Steps:**
- Teach, sitting on the bed, "other… 420" (7 min, so that the last cue's control window ends before the step does),
  start delay 30 s. A movement at 0:30, 0:50, …, 6:10 (18 cues), in this fixed order, three times: hand to head, look
  at the watch, shift weight, cross legs, reach to the side, scratch face.
- Then Teach, lying on the bed on your back, 7 min, with cues at the same times in this order, three times: turn head,
  hand to chest, bend a knee, shift shoulders, half turn to the side and back, scratch face.
- Then a Blind test (Empty), "other… 300", start delay 90 s.
- Cues: the phone's stopwatch (flight mode), started at the page's start sound, and the printed list. Allowed timing
  error ±3 s. (Merging the page branch would add sound cues the page plays and logs; not needed, not merged.)

**Readings, frozen:**
- Per cue, a window from 2 s before to 6 s after, and a control window 10-18 s after the same cue.
- Per link: the fast statistic and the slow statistic over the 8 s.
- **Threshold:** the 99th percentile of the same statistic over 8 s windows tiled over PM's Empty test and step 2 (from
  60 s).
- A cue "shows" on a link if the fast or the slow statistic exceeds its threshold.
- **Reported:**
  - per posture, movement type and link: k of 3;
  - per posture, pooled: own board, and best of links, against the controls (Fisher exact p);
  - the watch time to find a naturally resting person with 95 %, at one movement each 20 s:
    20 s x ceil(log 0.05 / log(1 - share));
  - the alarms per hour from the empty windows above the threshold on any link.

**Predictions:**
- Sitting, own board: reach, shift weight and cross legs show in at least 2 of 3; look at the watch and scratch face in
  at most 1 of 3.
- Sitting, pooled share at least 0.4 against controls at most 0.15.
- Lying: only the half turn shows (at least 2 of 3); pooled at most 0.25.

**If it fails:** boards behind doors cannot see a resting person even when they move. Only the layout can help (block
D, HL).

## Layout blocks (approved on 23 December 14:52, one block at a time, boards back after each)

**Block D, first (registered, unchanged, scored by `score_next_session.py`):**
- Pink and the Mac at the Entrance side of Room B's south wall, with the standing probes.
- The registered prediction is computed from the measured positions on the night and written into the step's note
  before recording.
- Caveat for the write-up: orange, one of D's primary links, may be noise-limited at about -72 dBm there (S30). Read
  it with its level beside it.

**HL = registered option D2 (unchanged):**
- White at the top edge of Room B's door (about 2.0 m), so the line passes through the door wood. Lying 5 min, then an
  Empty test 5 min; white back; the same two again.
- S30 forecasts +11 to +15 dB for lying. Lying sat 17-40 dB under detection (S32), so **expect it still not to be
  found.** That would show height alone is not enough.

**P3 (new), pink about 3.3 m straight back from the hallway door:**
- Only if the Entrance is at least about 3.5 m deep.
- **Acceptance check first** (each TX about 100/s, loss under 5 % over 1 min, every link at -69 dBm or stronger). If
  it fails, pink goes back and the block ends.
- Then:
  - Blind test (Empty) 5 min;
  - Teach, Room A, sitting on the bed, 5 min;
  - Teach, Room C, sitting on the bed, 5 min;
  - Blind test (Empty) 5 min;
  - then pink and the Mac go back.
- **Readings:**
  - per room, the own board's projection and slow statistic in 2-minute chunks (60-180 and 180-300 s);
  - "seen" if both chunks are above every P3 Empty-test chunk (block D's style);
  - the sitting chunks' median above the P3 Empty tests' median, in robust spreads of those chunks, beside the same
    for tonight's block A sittings if recorded (else 21 December's, labelled across nights). The forecast's dB is about
    signal power; this reading compares how visible a sitter is in the two layouts, on the same statistic. Each link's
    RSSI change against step 2 is the direct level reading;
  - every link's RSSI against step 2.
- **Forecast:** +5 to +8 dB on every room's own board (S30; good to ±3 dB at best, plausibly +2 to +11). The acceptance
  check and these numbers decide it, not the model.

## Not possible on our boards (one line)

Angle, delay and Doppler tracking (Widar2.0; arXiv 2602.14004, 0.8-0.9 m median error) need several receive antennas
on one receiver; our receiver has one.

## Posture naming across nights (no extra minutes; only if blocks A, B and C are recorded)

- C4's method (statistics relative to the occasion's empty recording, per link; a balanced logistic regression).
- Learned on 21 December's sitting, lying and standing steps, scored on tonight's (block A sitting, block B lying,
  block C standing), and the reverse.
- Three classes (chance 1/3) and sitting against lying (chance 1/2).
- It means something only where the person is found at all.

## After the session (the chain)

1. Run the drafter for plan T, confirm it:

       PY phase1/analysis/draft_step_map.py T <sidecar>
       PY phase1/analysis/confirm_step_map.py <T draft> <T map> "<who>"

2. Run the main draft with T's segments left out, then confirm it and score main as before:

       PY phase1/analysis/draft_step_map.py main <sidecar> --claimed <T map>

3. Run the T script:

       PY phase1/analysis/2026-12-23_t_tonight.py <T map>

- Option G is not recorded tonight: DM replaces it. Its steps are never claimed by the main map.

## Approval of the layout blocks (2026-12-23, 14:52)

Blocks D, D2 (= HL) and P3 may move pink and the Mac, or white, for that block only, then back. P3 still needs
an Entrance about 3.5 m deep and its acceptance check. The sheet and this plan as a whole stay a DRAFT until the
sheet is approved; then this plan joins the pre-registration as its 23 December addendum, unchanged. (Correction,
same afternoon: an earlier line here said it had already joined.)

## Amendment (2026-12-23, about 15:01, before any recording): a square without turning instead of circles

**Why:** no turning.

**What changes:**
- DM's movement on each mark, and DH's first minute in round 4, is a small square stepped around the mark WITHOUT
  TURNING: about 0.5 m a side, always facing the door, one step forward, one to the side, one back, one to the other
  side, at a natural slow pace.
- The body follows nearly the same path around the mark as the circle did, so the movement keeps both its part towards
  the board and its sideways part. But the person never rotates.
- **Named fallback**, so that nothing else needs changing tonight: plain side-to-side steps at the mark, facing the
  door, with "side" written in that step's note. The script lists which steps used it, and reads them the same way.
- An earlier version of this amendment, the same afternoon, said "pacing back and forth". It is replaced by this one
  before any recording.

**What it does to each fixed reading:**
- **(a) order within each room and (b) leave one round out:** within tonight's own rounds, so they stand as written. The
  pass mark stays (a).
- **(c) across nights:** it now compares two movements: a turning body on 21 December against one facing one way
  tonight. It is kept and printed, but **now descriptive**. It no longer carries any weight in the reading of the
  result.
- **The power statement for (a)** still rests on 21 December's circle round, with this caveat: the square's level and
  its round-to-round spread are not known in advance.
- DH, DW, PM and P3: unchanged.
- The page's activity stays "walking", the step names and marks stay, and the chain (draft, confirm, score) is
  unchanged.


## Amendment (2026-12-23, about 16:12, before any recording): side steps

**No turning: plain side-to-side steps for every DM step** and for round 4's first minute. A step or
two to one side, then the same to the other side, within about half a metre of the mark, facing the door all the time.
The square is not used. Notes are left empty. A note on a DM step marks an exception (something else was done) and is
listed by the script.

**What it does to the readings:**
- **(a) and (b):** within tonight, so they stand. (a) remains the pass mark.
- **(c):** stays descriptive. It now compares 21 December's circles with side steps.
- **The power statement for (a)** still rests on 21 December's circle round, with a larger caveat: how fast and how
  repeatably the side steps' level falls is not known in advance.
- **Expected before the data:** side steps move the body across the line to the board rather than along it, so the
  path lengths change less per step than in the circles.
  - The level should be lower than the circles' at the same mark, and still fall with distance (the movement's size
    against the noise falls with distance from the board).
  - At the far marks it may come close to the noise. That would weaken (a) and (b) there.
- **Unchanged:** step names, marks, the page's activity ("walking"), the chain, and the script's readings. The script
  treats every DM step as side steps and lists any DM step with a note as a possible exception.

## Clarification of 2026-12-24 about 00:49 (before any recording): the night of the session

- As decided on 24 December (00:39), the session planned for the night of 23 December is recorded on the night of
  24 December.
- Nothing else changes. The sheet keeps its name (docs/test_day_2026-12-23.md) and its steps; this plan, its script and
  the registered blocks are unchanged; every "23 December" in step names, file names and dates of writing stays as it is.
- The recording's own file stamp will carry the night it is made (24 or 25 December).

## Clarification of 2026-12-24 about 01:25 (before any recording): the page's step guide and its sounds

- From 24 December, the session page has a step guide
  (`tools/session.sh --guide`). For each step of the sheet it sets the page's own fields (button, place, activity,
  People, floor mark, note, length, start delay); the user presses START. Each recording is saved as if typed by hand,
  plus the sheet's step code (`plan_step`). The steps, their order, lengths, notes and readings are unchanged.
- The timed actions are called out by the page instead of a stopwatch: a short tone, unlike the START and END sounds,
  then the action's words, at the plan's times from the recording's start (DM round 4 at 1:00; DW at 0:10, 0:30, 0:50,
  1:10, 1:30, 1:50; PM at the 18 cue times). The phone's stopwatch is a backup only.
- Each step keeps what was played (`timed_cues_played`: the plan's time, the actual time on the raw stream's clock and
  the lateness). The readings keep the plan's times as frozen (MOVE, STILL, DW_CUES, PM_CUES). In the timed tests the
  tone was launched at most 3.4 ms after the planned time; the player then starts the sound after about 50 to 80 ms,
  the same delay as the START sound's, so the gap between the START sound and a cue is as planned to within about 0.1 s.
  The actual times are reported with the results.
- After the session, the step maps are drafted as before. In a test on the guide's trial recordings, the T draft mapped
  all 43 of plan T's steps to the right recordings. The main draft, which walks the 22 December order, proposed wrong
  steps for 16 of the 21 registered recordings in tonight's order (block D before steps 3-9a, lengths as planned): it
  listed 15 of them to confirm, but not one (it gave D_probe2 the recording of D_probe4). So the confirmer checks every
  mapped step, flagged or not, against the recording's `plan_step` (the sheet's step it was recorded for) before the
  map is confirmed. No drafter or scorer changes.

## Prediction of 2026-12-24 about 01:38 (before any recording): the level steps between the marks, from the floor plan

From the user's floor plan of 24 December:
- Rooms C and B have their mark rows along their south walls, going west from the door.
- Room A's row goes north from the door along the west side.
- So from mark 1 to mark 3 both legs grow: board to person, and person to pink.

The two-leg model (unchanged, 3D distances) gives the following for the own board's moving part, in dB of m
(`phase1/analysis/2026-12-24_dm_marks_forecast.py`, output beside it; the rows' distance from their walls and Room A's
column scanned):

| Room | Drop mark 1 to 2 | Drop mark 2 to 3 | 21 December circles (known before this) |
|---|---|---|---|
| A (yellow) | +14.6 dB (geometry +7 to +28) | +10.2 dB (-4 to +17) | +0.8, +11.9 |
| B (white) | +10.2 dB (+4 to +20) | +9.3 dB (-1 to +9) | -1.7, +4.3 |
| C (orange) | +11.8 dB (+12 to +12) | +8.1 dB (+1 to +8) | +4.5, +2.7 |

The model's own error is about 3.7 dB per difference.

- **Expected in the data:** the level falls from mark 1 to mark 3 in Rooms A and C, as reading (a) needs. The drop from
  mark 1 to mark 2 will be **smaller than the model's**, as on 21 December (0.8 and 4.5 dB). Near the board the moving
  part is as strong as the direct path, and the fast statistic saturates there. The drop from mark 2 to mark 3 should
  come closer to the model (about 3 to 12 dB).
- **Room B differs.** From B2 and B3 the person-to-pink leg crosses only Room B's south wall, straight into the
  Entrance (10 dB). From B1 it goes through the hallway (13 to 20 dB). In the model, B's far drop shrinks to between -1
  and +9 dB, and the order can break, as on 21 December (B2 above B1). Room B is outside reading (a) already, so
  nothing changes there.
- **The floor plan changes no reading of plan T.** The marks keep their registered distances from the boards, and the
  classes are distances from the board. Only the expected sizes above are new. They are descriptive: no pass mark
  depends on them.

## Amendment of 2026-12-24 about 01:43 (before any recording): D-x, a line across Room B's bed (joins plan T only once approved)

- **Why:** lying has not been found on any link. In block D, white stays on Room B's door and its line to pink does
  not cross the bed. In D-x the line runs through the bed's head end, where a lying person's chest is, with no board
  inside the room. The forecast is in `docs/results/2026-12-24_dx_crossing_link_results.md` (plan ed62791, results
  0cce3b2). It applies to Room B only: in Rooms A and C no line from outside the room crosses a bed.
- **Steps** (note tag "DX"), right after block D, as in the sheet:
  - first, white is taped flat on the hallway side of Room B's east wall behind the bed's head, 0.9 m up, and pink and
    the Mac go to the Entrance side of Room B's south wall at the bed's foot end;
  - a chest spot is taped on the bed, then a 1-minute check of white on the page;
  - DX_baseline (600 s, nobody home);
  - DX_probe1 and DX_probe2 (120 s each, standing next to Room B's bed);
  - DX_sit (300 s, natural sitting) and DX_lie (300 s, lying on the back, chest on the taped spot);
  - DX_empty (300 s, Empty test);
  - then both boards go back.
- **Readings:** `phase1/analysis/2026-12-24_dx_block.py`, frozen with this amendment, white's link only.
  - **PRIMARY, pass mark:** both lying chunks of DX_lie above every nobody-home chunk of the session on white
    (projection). This is the form of block D's registered pass for sitting.
  - **Descriptive:**
    - lying and sitting excess over each block's own Empty test, D-x against block D;
    - the standing probes against block D's;
    - white's level.
  - Plan T's own readings ignore the DX steps.
  - The step-map drafter learns the tag "dx", so that D-x's recordings never map to the main plan.
- **Prediction, before any data** (two-leg model):
  - lying: +7.5 to +10.8 dB over block D (median +9.6);
  - sitting: about +3 dB over block D;
  - white's level: about -67 dBm.

  The effect of the chest inside the line's first Fresnel zone is not modelled and could add to the lying gain.
- **"Did not help"** (fixed now): the lying excess is not higher in D-x than in block D by at least 3 dB, and the pass
  fails.

## Proposed descriptive reading of 2026-12-24 about 01:54 (before any recording; pending approval with the rest of plan T): distance classes from DW's long walk as an unlabelled set-up walk

- **Why:** study 5 (ebe375e) named the three classes from a set-up walk's own level percentiles. It reached
  0.54 on CSI-Bench (R1: 0.41 without a set-up, 0.57 with a walk at a known distance) and 7 of 9 circles at home.
  Tomorrow's data can test it with no step changed.
- **Set-up walks:**
  - DW_A_long (A1 to A3 and back, three times) for Room A, on yellow;
  - DW_C_long (C1 to C3 and back) for Room C, on orange.
  - The short walks (A1 to A2, C1 to C2) are not used. They cover only 0.5-1.75 m and would change the walk's shares.
- **Only the walk's moving parts:** its 200-packet sub-windows of the fast statistic (step 50 packets, as the fast
  statistic itself), kept only where the value is above the walking cut 0.05. The standing pauses (the first 10 s, and
  each pause at an end of the row) fall below it, so they do not shift the percentiles.
- **Percentiles from the walk's geometry, fixed now:**
  - The walk runs between 0.5 m and 3.70 m from the board at a steady pace.
  - 0.5 / 3.2 = 15.6 % of its length lies within 1 m, 1.5 / 3.2 = 46.9 % between 1 and 2.5 m, and 1.2 / 3.2 = 37.5 %
    beyond 2.5 m.
  - **Cuts:** "very close" above the walk's 84.4th percentile, "far" below its 37.5th, "close" between.
- **Scored:**
  - DM's side steps of rounds 1-3 in Rooms A and C. Mark 1, 2 and 3 are very close, close and far. Each step's level
    is its fast statistic over 10-55 s, as in DM's reading.
  - A second look: round 4's moving minute (10-55 s).
- **Reported:** each step's class against its mark's; the balanced accuracy over rounds 1-3 per room and together; round
  4 apart. Descriptive, no pass mark.
- **Caveats:**
  - The walk's turns and the side steps' different motion can shift the levels.
  - Each room gives one set-up walk.

## Proposed descriptive reading of 2026-12-24 about 02:00 (before any recording; pending approval with the rest of plan T): the boards compared with each other (CM2), beside the plain projection

- **Why:** study 6 (06c26a4) found that CM2 narrowed the empty house's spread on all three boards (2.7-5.9 dB) and
  found 5 of 6 sittings with 1 false alarm in 18, against the plain projection's 4 of 6 and 2. That was on a scale
  chosen after its first output, so tomorrow's data is the fair test.
- **CM2, fixed now:** per window and link, the 4 Hz blocks (0.08 Hz high-pass) on the blocks that the three links
  share.
  - The link's projection series (cosine orders 1-3 per field) is regressed, at the same instant and with a constant,
    on the other two links' projection series.
  - The value is the lag-1 mean of what is left, on the raw lag-1 scale r (not dB of m).
  - It is always shown beside the plain projection on the same windows and scale, never instead of it.
- **Where:**
  - (i) PM_sit and PM_lie against PM_E and the session's other nobody-home recordings;
  - (ii) block D's D_sit and D_lie against D_empty, and D-x's DX_sit and DX_lie against DX_empty if D-x is recorded;
  - (iii) a secondary descriptive line for Part 3's sittings and lying against its nobody-home recordings. The
    pre-registration's primary readings are untouched.
- **Windows:** each resting step and nobody-home recording in 2-minute chunks from 60 s, as the registered blocks are
  read.
- **Per board, reported:**
  - the empty spread (robust spread of the nobody-home chunks);
  - the resting chunks above every nobody-home chunk (own board and highest board);
  - the AUC against the nobody-home chunks.
- **"The lead held"** if all three hold:
  - CM2's empty spread is narrower than the plain projection's on at least two of the three boards;
  - CM2 finds at least as many sitting chunks above every nobody-home chunk;
  - with each nobody-home recording held out in turn and the cut at the other recordings' highest chunk, CM2 puts no
    more of the held-out chunks above the cut.
- **"It did not"** if any of the three fails.
- Lying is reported, not judged: nothing has found it so far.

## Approval (2026-12-24, 18:29 Amman time, recorded about 18:37, before any recording)

- **What was approved:** tonight's steps, which count as registered, and one more optional test of about 45 minutes: a
  link across Room B's bed, with white on the hallway wall behind Room B's headboard.
- **What it covers:**
  - The sheet (`docs/test_day_2026-12-23.md`) and this plan T are approved. Plan T joins the pre-registration, and
    the sheet is no longer a draft.
  - D-x (the amendment of about 01:43 above) is approved as an optional block of plan T, merged as ba384f1.
- **The two proposed descriptive readings** (01:54, the set-up-walk distance classes, f45bff3 and 1e92f67; 02:00, CM2,
  19a4f2b and e8ae5f9) were not part of that approval. They stand as descriptive readings, fixed before any data,
  with no pass mark. They change no registered result and are run as
  descriptive after the session.
- **Nothing else is covered:** no flashing, no other page branch, no drafter change beyond the "dx" tag, no older draft.

## Clarification of 2026-12-25 about 00:58 (after Part 1, before any recording of Parts 2 and 3 or D-x): which session holds which part

- **Part 1 was recorded on the night of 24 December** (session `2026-12-24_205425`). It holds main step 2 (that
  night's baseline), DM rounds 1-4 with DM_E1 and DM_E2, DW, PM_sit, PM_lie and PM_E. The user stopped after Part 1.
- Part 1 was scored as frozen (a88779b): its T map is confirmed (39 of 39 steps agree with each recording's plan_step),
  and the main map of that night holds only step 2. That main map is left as a draft, unconfirmed and unscored, because
  the registered main blocks were not recorded.
- **Parts 2 and 3 and D-x are recorded on a later night, as a session of their own.**
  - As the pre-registration's amendment of 23 December (about 14:16) says, that night's own step 2 is its first
    recording.
  - Its steps 2, 4, 7 and 9 enter the main plan's tests, and the night is scored as its own session.
  - D-x reads that night's nobody-home recordings.
- Nothing in Part 1's readings or in any plan changes.

## Prediction of 2026-12-25 about 01:32 (before any recording of HL or of a lowered antenna; a model only; not a change to any registered reading)

**Source:** S16's finite-pole model (`phase1/analysis/2026-12-25_s16_addendum_output.txt`): the two-leg geometry and
walls, the body as a pole 1.7 m tall, nothing fitted.

**What the model gives at different antenna heights:**
- Tonight's flat first step (mark 1 to 2: A +2.1, B +0.6, C +1.0 dB) is what it gives for antennas at about 1.9-2.05 m,
  above head height.
- For antennas at 0.8-1.7 m it gives +10 to +11 dB (A), +4 to +6 (B) and +5 to +8 (C).
- The antenna heights are not yet measured. The tape decides between the two.

**Prediction 1:** if the antennas sit near the top of the doors, an antenna lowered to chest height (1.0-1.2 m) should
open the first step by roughly 6-9 dB. If they already sit at chest height, this explanation is wrong.

**Prediction 2 (the high board, for a standing person; HL's registered reading is about lying and stays as it is):**
white at the top of Room B's door (2.0 m) against 1.0 m:
- the echo changes by -13.3 dB at B1, -3.9 dB at B2 and -2.8 dB at B3;
- the steps go from +6.4 / +5.4 to -3.0 / +4.3 dB.

## Prediction of 2026-12-25 about 04:36 (before any recording of Parts 2 and 3 or D-x; models only; no step, reading, scorer or page changed)

**Source:** the coordinator's model (a Kirchhoff sum over the body's shadow for blocking, checked against the knife edge;
scalar physical optics for mirroring), checked against our geometry in `phase1/analysis/2026-12-25_l_checks_output.txt`:
- the mirror points agree: in block D with pink at the foot end, white's is at x = -0.70 / -0.81 m for boards at
  1.0 / 1.95 m (the coordinator: -0.62 to -0.82);
- the walls agree: in block D, white's direct path and its echo pass the same door and wall (13 dB each);
- one knife edge gives the Room B test's level drop as -8 to -10 dB (the coordinator: -12 dB). It gives the ripple of a
  5 mm rise 6-10 dB smaller than the Kirchhoff sum (-32 against -22 dB re the received amplitude).

**Predictions:**
- (i) DX_lie: white's level 4-12 dB under DX_baseline and DX_empty.
- (ii) DX_lie: white's projection above every empty chunk; the plain statistic not.
- (iii) The breathing detector fixed in the L plan (71c8d1c) shows one peak between 0.15 and 0.45 Hz in DX_lie, the
  same in both halves of the step.
- (iv) Block D lying, if pink stands at the bed's foot end: white's projection above the empty chunks, weaker than in
  the Room B test. The sheet places pink "across the wall from the bed", so this applies only to a foot-end spot.
- (v) The present layout: nothing (as measured).

**What the outcomes would mean:**
- If (i) fails, the body is not on the line.
- If (i) holds and (ii)-(iii) fail, the blocking model is wrong.

**An idea only, no step:** a line 0.3-0.5 m above the mattress plus the body passes over a lying person and through a
sitting one. For white at 1.3 m: lying +0.2 dB, sitting -4 dB. At 0.9 m both block.

## Proposed descriptive readings of 2026-12-25 about 04:56 (before any recording of Parts 2 and 3 or D-x; no pass mark; no registered reading changes)

**What:** two readings from tonight's L study, run after the next session on its confirmed maps, as description only.
- **S1**, the breathing detector fixed in the L plan (71c8d1c), unchanged.
- **The long-average z** of the L plan's addendum (af8695f, item A): per 2-minute stretch, the mean J1b-z of ten 11 s
  windows.

**Where:** the lying steps B-8 (main 8), D_lie and DX_lie, with the Room B sittings beside them (main 5, D_sit, DX_sit).
Against every nobody-home recording of the session.

**Script:** `phase1/analysis/2026-12-25_l_next_night.py` (committed with this note). Its dry run on 21 December's
stand-ins exercises the code only.

**What the frozen scorers already read:**
- `score_next_session.py` reads B-8 against the nobody-home recordings 2, 4, 7 and 9 (block B, registered: an AUC of
  at least 0.80 would count as new) and block D's D_sit (its pass).
- D_lie is read only by the CM2 descriptive reading (`2026-12-24_t_cm2.py`).
- DX_lie is read by `2026-12-24_dx_block.py` (its primary pass mark).

**Expected from tonight's data (exploratory):**
- **B-8, present layout:** no separation, as registered. Natural lying sat near z = 0 on 21 December. No present board
  has a mirror point on a lying trunk. The radio of 21 December could have shown half the cued peak.
- **DX_lie:** see the dated predictions of about 04:36 above.
