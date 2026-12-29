# L: finding a resting person and telling sitting from lying (plan, 2026-12-25 about 04:27, before any of its numbers)

**Why:** sitting and lying are still not detected reliably. The work has points 0 and L1-L7. **Exploratory.** Recordings and public sets already on disk only. Nothing
flashed, merged, installed or pushed; no scorer, page or sheet change; no registered reading changes. Lines and cuts are
never chosen on the windows they score. Where the answer is no, it is written as no. Point 0 (the geometry table) is
`phase1/analysis/2026-12-25_l0_geometry.txt` (df7cfd9).

Code: `phase1/analysis/2026-12-25_l_resting.py` (parts `l1`, `l3`, `l4`, `l2`, `l5`, `l6`, `l7`), committed after
this plan and before its numbers; outputs `phase1/analysis/2026-12-25_l{1..7}_output.txt`.

## Common

- Loader and statistics as in plan T: `ts.load` (packet cleaning, per-field scaling), the fast statistic, the plain slow
  statistic, the cosine projection (orders 1-3 per field), CM2 (`2026-12-24_s6c_common_mode.window_values`), J1b-z
  (`sns.zlink_arrays`, the window against its own time shuffles).
- dB of m: 10 log10(r / (1 - r)), r clipped to 1e-4..0.9999; a value at the clip is printed as "floor".
- Boards: orange TX1 (Room C's door), white TX2 (Room B's door), yellow TX3 (Room A's door).
- Nobody-home recordings ("nulls"):
  - 24 December (the user out of the building): segment 1 (baseline, 600 s), 20 (DM_E1, 120 s), 33 (DM_E2, 120 s),
    40 (PM_E, 300 s);
  - 21 December (the user awake one floor up): 1, 2, 33 (300 s each);
  - 20 December 22:23: 1 (300 s) and the fifteen 60 s Empty tests 2-16; 20 December 01:39: 1; 20 December 02:07: 2.
- PM's cue grid: cues at 30 + 20k s (k = 0..17) after the step's start; a cue's cut-out is -1 to +8 s; a "gap" is
  +8 to +19 s after a cue (11 s; the 18th gap ends at 389 s).

## L1. Inventory

- Every segment labelled sitting or lying in every sidecar (deleted and replaced segments out): session, segment, room,
  posture, natural or cued, length, the Mac's Wi-Fi and Bluetooth state (from its log or the night's notes; "not
  recorded" where nothing says), each link's median RSSI and packets per second, packet loss.
- **Still time outside the saved step:** per second, the highest of the three links' fast statistic over the 2 s around
  it; a second is "still" at 0.05 or below (the walking cut). Reported: the run of still seconds that ends at the step's
  start (the end of the start delay) and the run that starts at its end. For PM, also the parts of the step outside the
  cut-outs: before the first cue (0-29 s), the 18 gaps and after the last cut-out (378-420 s).
- Totals in minutes: natural sitting, natural lying, cued (and the cued recordings' time between movements).

## L3. Between the movements (24 December, Room B)

- **(a) Time course.** Around each cue, windows centred at -4..+16 s in 1 s steps: the fast statistic over 2 s, and as
  a second row the projection's slow statistic over 6 s (the shortest window that holds 20 blocks); mean over the 18 cues
  per board and posture. Drawn in: the empty level (median of the same windows tiled every 1 s over the 24 December
  nulls from 60 s) and the line (their 99th percentile). The judgement, per board: the 18-cue mean over +10..+16 s
  against the distribution of 18-window means of the null windows (20,000 draws): above its 97.5th percentile is "not
  back to the empty level by +16 s", otherwise "back"; the first second at which the mean enters the null's 95 % band
  is printed.
- **(b) The 18-gap mean against gated nulls.** Per gap and board: plain slow, projection and CM2 projection (dB of m).
  Per recording the 18-gap mean. Null: the same grid laid over each 24 December null at four phases (its start + 60 s
  + 0, 5, 10 or 15 s; gaps while inside the recording); 20,000 draws of 18 null gaps without replacement give the
  distribution of the 18-gap mean. Reported: the percentile and (mean - null mean) / null SD for PM_sit and PM_lie.
- **(c) A reference that does not depend on door state.** Each gap's J1b-z (plain and projection), the 18-gap mean z
  against the same gated null gaps' z (same draws).
- **(d) Still time outside the cues** found in L1 (0-29 s, 378-420 s, and still time before the step's start): per
  stretch and board, the projection and its J1b-z against null windows of the same length (every 5 s from 60 s).

## L4. Truly empty nulls

- Lines from 24 December's nulls only. Windows of 70 s ("30-100 s") and 110 s ("the whole step", 10-120 s); null
  windows of each length tiled every 10 s from 30 s after each null's start.
- Statistics: plain slow, projection, CM2 projection (dB of m), per board and any board (the largest of the three).
- The line per statistic and board is the highest 24 December null window of that length.
- Scored: 21 December's natural sittings (6) and lyings (6) at 30-100 s and 10-120 s, and 21 December's three nulls
  "as if they were test steps" (the same two windows from each null's start, and as a rate over all their tiled windows).
- Reported per statistic and board: k of 6 sittings, k of 6 lyings and k of 3 nulls above every truly empty window, and
  for the others how many dB short of the line.

## L2. A known-answer check of a breathing detector (fixed now, before any of our recordings is read with it)

- **Series:** per link, 5 Hz block means of the per-field-scaled amplitudes (for other hardware: its own amplitudes,
  per field where it has two); projection on cosine orders 1-3 per field; per series the mean removed, the trend under
  0.08 Hz removed by FFT, a Hann taper, the periodogram zero-padded to four times the window.
- **S1 (primary):** each series' periodogram divided by its own median over 0.08-1.0 Hz; S1 = the largest value over
  0.15-0.50 Hz of the mean over the series of P(f) + 0.5 P(2f) (P(2f) interpolated on the grid).
- **S2 (second reading):** the first principal component of the window's high-passed series; its periodogram; S2 = the
  share of the 0.1-0.6 Hz power in the strongest grid bin inside 0.1-0.6 Hz.
- **Windows:** 60 s; where only 10 s samples exist (CSI-Bench), the 10 s sample.
- **Gating (24 December PM):** the cue cut-outs are set to zero after the mean removal and again after the high-pass;
  the nulls get the same cut-outs at the same places relative to the window's start.
- **Public places first:** 3DO lying bouts (60 s windows from 30 s after the bout's start, every 30 s inside the bout)
  against the same day's empty recordings (60 s windows from 60 s, every 30 s); CSI-Bench E09 asleep against the empty
  home (each 10 s sample, per device link); the Intel set's 20 MHz "OneSitting" against its 20 MHz "Empty" (60 s
  windows every 30 s), if its reader on disk reads it. AUC of S1 and S2 per set; where windows nest in recordings, p by
  shuffling whole recordings' labels.
- **Pass:** S1's AUC at least 0.80 with p below 0.05 on at least one public set where a person lies or sleeps (3DO
  lying, CSI-Bench E09). If it fails everywhere, our house is not read and the point stops there.
- **Then our house:** 21 December's lyings (6), sittings (6) and natural standings (segments 4, 20, 24, 29, 30, 31;
  60 s windows at 10-70 and 60-120 s) against every night's nulls (60 s windows from 60 s every 30 s); 24 December's
  PM_lie and PM_sit gated (60 s windows from 0 s every 30 s) against every null with the same gating. Per board and the
  best board: AUC, and windows above the nulls' 99th percentile.
- **Reading:** if it passes in public places and finds nothing here, the limit is the layout, not the method.

## L5. Sitting, one consolidated number

- Sitting recordings: 21 December's six natural sittings; 24 December's PM_sit (cued; reported apart).
- Lines from the other nights only: for 21 December, the highest null window of 20 and 24 December; for 24 December,
  of 20 and 21 December. Best of 3 boards; plain slow, projection, CM2 projection.
- Windows of 30, 60 and 100 s, non-overlapping: in the sittings from 10 s; in the nulls from 60 s (the 120 s DM Empty
  tests from 30 s).
- Reported: found k of n windows (and recordings with at least one), and false alarms per hour of the target night's
  own null time above the same line, with the 95 % upper bound (Clopper-Pearson).
- **Natural rate, 21 December:** 8 s windows every 8 s (from 60 s, as S9.3, and from 10 s), score s = max(z_fast,
  z_slow) on the night's own baseline scale (S9.3); windows above the one-per-hour line (any board, S9.3's
  `2026-12-25_s9_3_lines.json`) and above the high line (9.8, S12), per minute of natural sitting and of natural lying.

## L6. Sitting against lying in Room B by which board answers (24 December; post hoc, one night, one room)

- Per cue window (-2..+6 s), the slow statistic per board in dB of m. Cue 1: D = orange minus white. Cue 2: the
  response size, the larger of orange's and white's. Printed by movement kind.
- The two class medians of D are printed beside the quoted +5.4 dB (lying) and +1.9 dB (sitting).
- **Leave one cue out (36):** D alone (cut at the midpoint of the other 35 cues' two class medians), size alone (the
  same), and both (nearest class centre on the two, each scaled by the other 35's pooled SD). k of 36 with a one-sided
  binomial p against 0.5; the same leaving out one whole repetition (12 cues) at a time.
- Compared with "8 of 12" (21 December's best sitting against lying, chance 6).

## L7. Mirror points on a lying body (geometry only)

- The trunk as a horizontal cylinder along the bed, axis at 0.85 m (a 0.70 m bed), trunk 0.3-1.0 m from the head end.
- A specular point on the trunk exists where (u_board + u_pink) · a = 0, with u the unit vectors from the trunk point
  to the board and to pink and a the axis (head to feet). Reported per bed and board: the sign of this quantity at 0.3
  and 1.0 m and the crossing, if any.
- Beds: Room B's four variants (L0), the body along the middle and 0.4 m from either long edge; Room C (head end at
  x = -1.35, along y = 5.6); Room A (two single beds, heads at x = 8.75, y = 1.5 and 3.5). Boards at 1.0 and 2.0 m.
- The approved Room B test (white (0.05, 2.10, 0.90), pink (-2.00, -0.05, 0.75)): the same test, the chest spot's
  distance from the direct line against the first Fresnel radius there, and the share of the trunk axis inside it.

## Addendum of 2026-12-25 about 04:43 (items A-D; after L3 and L4's outputs, before any number of A-D)

Code: `phase1/analysis/2026-12-25_l3x_aftermath.py`, output `..._l3x_output.txt`. The z of a window is its J1b-z against
its own time shuffles (`sns.zlink_arrays`), projection (primary) and plain.

- **A. The long-average measure on the uncued steps.** Each of 21 December's natural sittings (6) and lyings (6) is cut
  into ten 11 s windows (5-115 s); per board, the mean z over the ten. Nulls: every non-overlapping 2-minute stretch of
  every nobody-home recording of 20, 21 and 24 December (stretches from 30 s every 120 s; the 120 s DM Empty tests whole;
  20 December's 60 s Empty tests are too short and left out), cut and averaged the same way; each is marked "user
  upstairs" (20 and 21 December) or "out of the building" (24 December) and by the Mac's Wi-Fi state where known.
  Reported per step: the mean z per board and the best board's; how many of the 6 + 6 are above every null stretch, and
  above every 24 December stretch.
- **B. Aftermath inside 24 December.** Per gap, the late z (+10..+19 s) against the size of the cue response just before
  it (the projection's slow statistic over -2..+6 s, dB of m, same board): Spearman over the 18 gaps, sitting and lying
  apart, per board; and by movement kind (the mean late z per kind; a permutation test of the kind labels on the
  between-kind variance, 10,000 shuffles). Aftermath predicts a positive relation; a steady source none.
- **C. Orange's own state as the null.** PM_E alone (right after PM_lie): the gated gaps on L3's grid from 10 s at the
  four phases, mean z and mean dB of m per board, beside PM_sit and PM_lie's 18-gap means; and each 24 December null's
  median RSSI per board.
- **D. Time to find.** For N = 1, 2, 3, 5, 9 and 18 consecutive gaps: the share of PM_sit's and PM_lie's contiguous
  N-gap stretches whose mean z is above every contiguous N-gap stretch of the nulls (L3's gated grid at four phases from
  60 s; stretches never cross a recording or a phase). Per board and for the best board (the largest of the three
  boards' N-gap means), against (i) 24 December's nulls and (ii) every night's nulls; the minutes of empty time behind
  each comparison are printed.

## Addendum 2 of 2026-12-25 about 04:50 (items E-G; after L2's output and its post hoc check, before any number of E-G)

Code: `phase1/analysis/2026-12-25_lefg.py`, output `..._lefg_output.txt`. Orange unless stated. Gated windows and nulls
as in L2: 24 December's PM windows from 30 to 330 s, the nulls with the same cut-outs (both patterns).

- **E. Could 21 December have seen the same peak?**
  - (1) Size: per window, a sinusoid fitted by least squares at the window's S1 peak frequency to each of orange's six
    high-passed, gated projection series (kept samples only). Per series, the median amplitude over PM_lie's windows (and
    PM_sit's) and over the gated nulls' windows (each fitted at its own peak); the excess per series is
    sqrt(max(A_PM^2 - A_null^2, 0)).
  - (2) Injection: a tone of that size per series, in phase across the series, at 0.24 Hz, added to orange's projection
    series (after the 5 Hz blocks, before the detector's own steps). Targets: 21 December's natural lyings (60 s windows
    at 10-70 and 60-120 s) and 21 December's empties (60 s windows from 60 s every 30 s). Also at half and twice the
    size. S1 against the uninjected nulls of every night, as in L2: AUC and windows above the nulls' 99th percentile.
  - (3) Orange's band level per night: the mean unwhitened power over 0.15-0.50 Hz of its six series in each night's
    empty windows, in dB (projection units squared), split by the Mac's Wi-Fi state where known.
- **F. Is it one rhythm?**
  - Per gated window, orange's peak frequency (S1's maximum) from the legacy field alone (orders 1-3 on field 0) and
    from the HT field alone; and from the odd and from the even subcarrier positions alone (orders 1-3 per field on each
    half).
  - The share of windows where the two halves agree within 0.02 Hz, for PM_lie, PM_sit and the gated nulls.
  - The chance of k of n peaks inside 0.21-0.28 Hz: binomial with p = 0.07 / 0.35 (an even spread) and with p from the
    gated nulls' own peaks; for 7 of 10 and for the counts seen.
- **G. Does the peak need the movements?**
  - Per gated window, on orange's first principal component (gated, high-passed), at the window's peak frequency: R^2 of
    (i) one sinusoid with one phase over all kept samples (a rhythm running through the cut-outs); (ii) one sinusoid
    whose phase restarts at each cue (time counted from the preceding cue: a transient locked to the cue); (iii) free
    phases per gap (the upper bound).
  - Windows whose peak lies within 0.005 Hz of a multiple of 0.05 Hz are ambiguous (the two models coincide) and set
    apart.
  - Reported: the share of windows where (i) fits better than (ii), and the median ratios to (iii), for PM_lie, PM_sit
    and the gated nulls (phantom cues on the same grid).
