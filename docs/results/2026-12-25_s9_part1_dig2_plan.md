# Part 1 of 24 December, the dig's second round (S9): plan fixed before its numbers (2026-12-25, about 00:43)

**Status:** exploratory throughout, no pass mark.

**Written after these had been seen:**
- plan T's frozen readings and its two descriptive readings (a88779b);
- the per-step and per-minute RSSI of each link.

S8's outputs exist on disk but were not read before this was committed. Every finding here is post hoc for tonight and
needs another night to confirm.

**Common to every part:**
- **Code:** plan T's loader and statistics, as in S8 (1bf7236).
- **dB of m:** m = r / (1 - r), with r clipped to 0.0001-0.9999.
- **Script:** `phase1/analysis/2026-12-25_s9_part1_dig2.py <part>`, outputs beside it.

## S9.0. The per-mark forecast (ff4ebce) against the data

**What it checks:** the forecast drops (dB of m, mark 1 to 2 and mark 2 to 3, per room) against tonight's.

**Tonight's drops:** the dB of m of each mark's mean level over the rounds, and per round. Each is printed beside the
forecast's sentences, as written:
- "the level falls from mark 1 to mark 3 in Rooms A and C";
- "the drop from mark 1 to mark 2 will be smaller than the model's";
- "the drop from mark 2 to mark 3 should come closer to the model (about 3 to 12 dB)";
- "Room B ... the order can break".

**Error:** the model's own error is about 3.7 dB per difference.

## S9.1. Orange and Room C

**(a) Does the level follow the board's RSSI?** Within each mark, across the rounds:
- per mark, the Spearman correlation of the own board's level with its median RSSI in the step (n = 4 per mark; n = 2 in
  Room B);
- pooled within marks: each step's deviation from its mark's mean, against its RSSI.

This is done for all three rooms. White and yellow are the controls.

**(b) A correction with no number fitted on tonight.**
- The relative noise is N(P) proportional to 1 + 10^((P0 - P)/10), with P0 = -69 dBm. This is 21 December's finding:
  receiver noise equals the per-packet error floor at about -69 dBm (2026-12-21_posture_distance.md).
- So m scales as 1 / N(P). The corrected level, in dB of m, is dB(r) + 10 log10(1 + 10^((P0 - P)/10)), where P is the
  own board's median RSSI over the step.
- Re-read on that scale, beside the uncorrected dB scale:
  - DM (a): Spearman with a permutation p (10,000 shuffles, seed 20261225);
  - DM (b): leave one round out, three classes.

**(c) Door uses.** One visit to a room is one recorded step there: in through the door and out again.
- Per board, the shift across each visit to its own room: its median RSSI over the first later step in another room,
  minus its median over the last earlier step in another room.
- Reported per board:
  - visits;
  - median and largest |shift|;
  - the share of visits with |shift| > 3 dB;
  - the SD of its per-minute RSSI over stretches of at least 3 minutes with no visit to its room.
- The recommendation on the antennas (door, or the wall or frame beside it) is written after these numbers.

## S9.2. Why orange sees a person lying in Room B

**(a) The model against the data.**
- Two-leg model values (`2026-12-24_dx_crossing_link.py`: 3D distances, walls, DOOR and PINK0 unchanged) for orange
  and for white, at its lying and sitting spots for its four bed variants (median over spots, then over variants).
- A second bed placement, as drawn: the bed's north edge 0.2 m from the Room B / Room C wall, the same four widths.
- **Forecast difference:** orange minus white = the model's difference, minus the difference in noise penalty
  10 log10(1 + 10^((-69 - P)/10)). P is each link's median RSSI over PM_sit or PM_lie (measured; nothing fitted).
- **Measured difference:** per posture, the median over the 18 cue windows of dB(fast, orange) minus dB(fast, white).
  The same is shown for the control windows and for the empty 8 s windows of S8d (the reference).
- **Read:** the forecast is not met if the measured difference departs from it by more than 3.7 dB. If it is not met,
  D-x's comparison table is printed again with the drawn bed placement.

**(b) Naming in the cue windows.**
- In PM's cue windows and control windows: the room named by the strongest-board rule (shares).
- A "zone" rule: the board with the largest z over its own empty 8 s windows. z = (value - median) / robust spread, the
  larger of fast and slow.

**(c) 21 December's still lying in Room B** (segments 5 and 16, no cues; from 60 s):
- per link, the share of 8 s windows above that night's own PM-style line: the 99th percentile of its empty 8 s windows
  (baseline from 60 s, and Empty tests 2 and 33 from 60 s);
- the same for its sitting in Room B (segments 7 and 19);
- the links' RSSI.

## S9.3. How fast a resting person is found from natural small movements

**Score.**
- Per 8 s window and board: s = max(z_fast, z_slow).
- z is taken against that night's own baseline windows (median and robust spread per board and statistic; 8 s windows
  every 4 s, from 60 s).
- Decision statistics:
  - white alone (Room B's own board);
  - orange alone;
  - any board (the largest s).
- CM2 is not used on 8 s windows: 32 blocks are too few for its regression on 12 other series. This is said in the
  output.

**Lines.** Set on empty recordings that are never scored:
- the baselines and Empty tests (from 60 s) of 2026-12-20_013941, 2026-12-20_020702, 2026-12-20_222340 and
  2026-12-21_223210;
- tonight's main step 2.

Each night's windows are on its own z scale (8 s windows every 4 s). The line for a false rate R of 10, 3, 1 and 0.3
per hour (8 s windows, 450 per hour) is:
- the empirical (1 - R / 450) quantile where the data reach it;
- otherwise an exponential tail fitted to the top 10 % of the windows. Such lines are marked extrapolated.

**Held-out false rate:** tonight's DM_E1, DM_E2 and PM_E (from 60 s; 8 s windows every 8 s), k of n, with a 95 %
Clopper-Pearson interval.

**Detection.** At each line:
- the share of tonight's cue windows (-2 to +6 s) above it, by kind, posture and statistic (white, orange, any);
- the same for the control windows (+10 to +18 s).

**Large movements with known times:**
- before PM_sit: the 60 s before its start (walking in, sitting down);
- between PM_sit and PM_lie: lying down;
- after PM_lie: the 60 s after its end (getting up, walking out).

The largest any-board s in each, against the lines.

**Response length:** after each cue, how long the any-board s (8 s windows stepping 1 s) stays above the 10 per hour
line. Median over the cues, beside the published 12 s of a large movement in sleep (Ibrahim et al. 2023).

**Operating curve, k = 1** (an alarm at the first window above the line; height, not counting). Movement intervals M
are 20 s, 1, 2, 5, 10 and 20 min; spans T are 5, 10, 20 and 30 min. Two ways:
- **(i) From the measured shares**, one window per 8 s:
  - P(found within T) = 1 - (1 - p_move)^n_m (1 - p_q)^n_q;
  - n_m = T / M movement windows (as a chance when M > T), and n_q the rest;
  - p_move is the cue windows' share above the line;
  - p_q is either the control windows' share (upper) or the held-out empty share (lower).
- **(ii) By resampling real windows:**
  - for M = 20 s, PM's own window sequence (cue, control, cue, ...);
  - for M = 40 s, 1, 2 and 5 min, every 2nd, 3rd, 6th and 15th cue window kept, the others replaced by control windows
    of the same recording drawn at random;
  - the sequence is wrapped around for longer spans; 2,000 resamples with random starts;
  - for the empty house, windows drawn with replacement from the held-out empty windows.
- **False alarms per night (8 h):** R x 8 by construction, beside the held-out measured rate.

**The natural rate:** 21 December's 12 natural sitting and lying steps (no cues; from 60 s; that night's own z scale):
the share of 8 s windows above each line, by board, beside tonight's control windows.

## S9.5. Distance, deeper (tonight's DM steps; own board unless said)

**(a) A continuous estimate.** Per room, leaving one round out:
- a monotone (decreasing) fit of distance against level on the other rounds (pool-adjacent-violators);
- prediction by linear interpolation between the fitted points, clipped to their range;
- the error in metres: median and mean, per room and over all.

**(b) The three boards together.**
- Per room: nearest centroid on the three boards' fast levels (10-55 s), each board scaled by the robust spread of its
  training-round values, leaving one round out.
- Beside it, the own board alone (DM (b)).

**(c) Window length.**
- Windows of 5, 10, 20 and 45 s, tiled from 10 s inside 10-55 s.
- Each window gets the nearest per-mark level (other rounds' step levels).
- Accuracy per length, per room and over all.

**(d) Each night's own percentile normalisation.** Within each room and night, each level is replaced by its rank
fraction (ties averaged):
- tonight's steps by tertiles: top third very close, middle close, bottom far (label-free within the night);
- 21 December's circles by their order.

Raw cut-offs across rooms and nights are S8b's.

**(e) Room B:** its six step levels, the marks that fail in DM (b), and the per-mark forecast's Room B sentences. No new
statistic.

## S9.6. Chart data (tables for the report)

1. The own board's fast level per room, mark and round (10-55 s), with round 4's still minute (70-115 s).
2. **The average response around a cue,** per posture and board:
   - the fast statistic on 2 s windows centred at 1 s steps from -4 to +10 s;
   - in dB of m minus the recording's median dB of m over all its 2 s windows;
   - averaged over the 18 cues.
3. Each link's median RSSI per step, with the room visited (S8g's numbers).
4. The operating curve (S9.3).
5. The three-class confusion tables (plan T's DM (b), S8b).

## S9.7. Scoreboard

A dated addition to the five-questions table (A1, 2026-12-22_a1_results.md), with tonight's own-data evidence. It is
written after the numbers, with every open question kept open.

## Clarifications of 2026-12-25 about 00:46 (before any S9 number; after S8's outputs had been read)

**1. S9.3, the window rate.** Both ways use one decision window every 10 s: the 8 s windows of PM's own sequence (cue,
control, cue, ...), and the held-out empty windows taken at the same rate.
- False alarms per night are 2,880 decisions times the window share above the line.
- The lines keep their labels R (false 8 s windows per hour at 450 per hour). At one decision every 10 s, their rate is
  0.8 R per hour. Both figures are printed.

**2. Additions marked POST HOC, chosen after S8's outputs were seen.** The planned readings stay as written and are
printed first.
- **S9.1 (b), form B:** "only the direct path changes", with no fitted number. The corrected level is
  dB(r) + P + 10 log10(1 + 10^((P0 - P)/10)), P0 = -69 dBm. Chosen after S8g's sign: in Room C, a weaker orange gave a
  higher level, Spearman -0.69, the opposite of form A's noise floor.
- **S9.2 (a): the slow statistic** beside the fast, for the measured difference. S8d showed that the fast statistic of
  these small movements sits at its floor.
- **S9.6 (2):** the slow statistic on 6 s windows at 1 s steps beside the fast, for the same reason.

## Addendum of 2026-12-25 about 00:50 (before any S9 number): three more parts

### S9.8. The echo itself (F1, F2)

**POST HOC.** Suggested after S8g's sign (a weaker orange gave a higher fast level). The idea: the door changes the
steady path, the denominator of the fast statistic, not the person's echo.

**Definitions:**
- **F1:** per 200-packet sub-window (step 50, inside 10-55 s), the lag-1 autocovariance of the per-field-scaled
  amplitude: the fast statistic's own code without its division by the variance, so white packet noise drops out. Its
  mean over the subcarriers; the step's F1 is the median over its sub-windows. It measures the echo relative to the
  steady path.
- **F2** (primary) = 10 log10(F1) + P, the echo in absolute terms. P is the own board's median RSSI over the step, in
  dBm.
- **Beside it, the odds form:** dB of m + P, which is the same under fixed-share noise.

**Readings:**
- (i) Per room: the Spearman correlation of F2's deviation from its mark's mean with the board's RSSI. If the idea is
  right, Room C's -0.69 goes to about zero.
- (ii) DM (a) and DM (b) with F2.
- (iii) **The fair tests:**
  - 21 December's nine circles (own board, 10-55 s; the circles as selected by plan T's --before code): does F2 put
    each room in order, Room B above all (fast level 0.319 / 0.409 / 0.205, not in order)?
  - Tonight's Room A must keep its 12 of 12.
- (iv) **Portability with F2** in place of the fast level: across rooms (S8b 3), across nights both ways (S8b 2), one
  house-wide set (S8b 4). The CSI-Bench distance homes only if their files hold a level per sample; otherwise this is
  said.
- (v) **The assumption:** in tonight's four nobody-home recordings (orange at different levels), each board's white
  packet noise relative to the signal (per sub-window, variance minus lag-1 autocovariance, mean over subcarriers,
  median), in dB against its RSSI.
  - Fixed-share noise gives a slope near 0 dB per dB; receiver noise gives a slope near -1.
  - If F2 fails these tests, it is said and dropped.

### S9.9. Does the slow statistic ring after a movement?

1. **The code.** Each window's slow statistic and projection come from that window's own 4 Hz blocks (`ts.sel`, then the
   high-pass by FFT inside the window), so a movement can only change windows that contain it. Shown with the code
   reference, not a new number.
2. **Large movements followed by an empty house.** At DM_E1, DM_E2 and PM_E the person walks out during the 90 s delay.
   - On the raw stream, from the START press to 60 s after the start: any-board s and the projection's own z (8 s
     windows stepping 1 s, tonight's baseline scale as S9.3).
   - The time of the last window above the 10 per hour line, and the share above it afterwards.
3. **The cue response curve** (S9.6 2, slow, 6 s windows): the first lag after the cue at which the mean response is back
   within 1 dB of the recording's median.

**Rule, fixed now:** the control windows (+10 to +18 s) count as "between movements" only if (2) shows the empty level
within one window length of the last motion and (3) is back by +10 s. If not, the natural-rate question rests on
21 December's uncued steps.

### S9.10. A room for a resting person (no walk first)

**Windows.** 85 s, as in the earlier still-person reading:
- 21 December's standing, sitting and lying steps, 30-115 s;
- tonight's PM_sit and PM_lie at 60-145, 145-230, 230-315 and 315-400 s.

**Per board,** the plain slow statistic, and its z over that night's baseline windows of 85 s (every 5 s from 60 s).

**Rules:**
- (a) the strongest board on the slow statistic;
- (b) the largest z (each board's zone, the space near it);
- (c) for PM, the board with the strongest cue response (the highest median S9.3 s over the cue windows).

**Reported:** what each rule names, as k of n per room and activity (21 December) and per posture (tonight, truth
Room B).
