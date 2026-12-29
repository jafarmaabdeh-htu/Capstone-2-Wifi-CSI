# Study RB: depth after the Room A blind test (27 December 2026; exploratory, after the test)

**Status:**
- The plan is `docs/results/2026-12-27_rb_plan.md`; each part was committed before its numbers.
- Nothing registered is touched. The blind result (join f5571a9) stands as scored.
- All numbers use yellow alone.

## RB-1. Lying: what is the signal, and does it hold against more empty time?

Plan e4fd7eb; code and output `phase1/analysis/2026-12-27_rb1.py` and `_output.txt` (d5d614d).

**a) A breathing peak.** L2's detector was used unchanged (it passed the public 3DO check on 25 December), on 60 s
windows at 30-90 and 60-120 s.

| Trials | S1 (height over the trial's own background) | Rate at S1's maximum | Movement events (30-120 s) |
|---|---|---|---|
| Lying #4, #10, #16, #27 | 15.0 / 5.6, 15.4 / 8.6, 5.2 / 6.2, 17.3 / 20.2 | **17-19 per minute in all 8 windows** | 1, 0, 0, 0 |
| Sitting #6, #8, #21, #24 | 14.9 / 38.4, 5.4 / 17.9, 8.9 / 7.2, 8.0 / 11.1 | 9-18 per minute | 0, 0, 1, 2 |
| Standing #2, #12, #20, #25 | 51 / 67, 136 / 93, 17 / 23, 109 / 111 | mostly 9-10 per minute | 4, 10, 4, 18 |
| Nobody home #3, #14, #19, #22 | 3.4-5.1 | scattered, 9-30 per minute | 0 everywhere |

- Today's 10-minute empty-house recording (17 windows): S1 median 4.1, largest 5.4.
- **7 of the 8 lying windows lie above every empty window**, and all 8 sitting and standing windows do.
- Each lying trial's maximum sits at a breathing rate of 17-19 per minute, with no movement event.
- The lag-6.7 s autocorrelation stays small (+0.07 to +0.13), so the series is not a clean sine. Still, the spectral
  peak is narrow and sits at the same rate in all four lying trials.
- Standing has many movement events and its largest power at about 9-10 per minute: sway, not breathing.

**b) Without the clamp.**
- Over 30-100 s, the nobody-home trials have r of -0.029 to -0.075 (below zero, so "-40 dB" is only the clamp).
- The lying trials have r of +0.037 to +0.222.
- The margin between the lowest lying and the highest empty is 0.066 in r.

**c) More empty time.** 70 s windows every 10 s from 30 s, yellow's projection.

| Recordings | Windows | Above -27 dB | Above -14.2 dB (today's lowest lying) | Above -12.16 dB | Highest |
|---|---|---|---|---|---|
| Today's empty-house recording | 51 | 2 | 0 | 0 | -21.4 dB |
| Today's four nobody-home trials | 12 | 0 | 0 | 0 | -40 dB (floor) |
| 24 December's four empties | 78 | 19 | 4 | 1 | -12.2 dB |
| 21 December's three empties | 63 | 22 | 5 | 0 | -12.5 dB |

- Within today, the empty house is quiet: 94 % of its windows sit at the floor, and none comes near a lying trial.
- On the two other nights, 9 of 141 empty windows rose above today's lowest lying trial (-14.2 dB). There, lying
  at that level would have been confused with empty.
- Today's three other lying trials (-10.6, -7.9 and -5.4 dB) lie above every empty window of every night.

**d) Why today and not on 21 December** (21 December's Room A steps against today's, 30-100 s):

| | 21 December | Today |
|---|---|---|
| Yellow's level / noise floor | -50 to -51 / -96 dBm | -50 / -96 dBm |
| Packet spacing: median / spread / 99th percentile | 10.0 / 2.1-2.5 / 15-20 ms | 10.0 / 1.5-1.7 / 14.9 ms |
| Loss (the page's own) | 0.6-2.5 % | 0.0-0.1 % |
| Transmitters on the air | three | one |
| The Mac's Wi-Fi | on for #1-#28, off from #29 | off (by the sheet) |
| Lying: r / S1 | +0.027, -0.007 / 4.4, 6.3 | +0.04 to +0.22 / 5.2-17.3 |

- 21 December's two Wi-Fi-off steps (#29, #31) show the same timing spread as its Wi-Fi-on steps. So the spread
  follows the three transmitters, not the Wi-Fi.

**Verdict (two lines):**
- The level was the same. What changed is a steadier packet stream: one transmitter, almost no loss, more even
  spacing. That stream gives a quieter empty floor, and a lying person's breathing (17-19 per minute) stands out above
  it.
- It remains a guess whether the stream or the person (where and how they lay) made the difference. Recording the
  same lying with one transmitter and then with three would tell.

**A correction found while planning RB:** RA's and the Room A acceptance's 21 December standing sets used #9 and #17.
Both had been replaced by #29 and #31 (21 December's corrections file). RB-1 uses the replacements. RB-2 reports RA's
cross-night test both ways.

## RB-3. Very close against close

Plan 0dee99b; code and output `phase1/analysis/2026-12-27_rb3.py` and `_output.txt`.
- Data: 24 December's 12 Room A distance steps (10-55 s) and today's 12 walking trials (30-100 s), yellow alone.

**Why A2 was as strong as A1 today.**
- The fast level (lag 1) rose on today's steadier stream: packet-spacing spread 1.56 against 2.1-2.4 ms, loss 0.03
  against 0.5-2.3 %. It rose for every mark: A1 0.372 -> 0.515, A2 0.261 -> 0.581, A3 0.057 -> 0.084.
- At about 0.5-0.6 it stops ordering the two near marks: today A2 (0.53-0.60) sat at or above A1 (0.50-0.55).
- At longer lags the order comes back within each night. Lag 10 (100 ms): A1 0.15-0.18 against A2 0.05-0.06 on
  24 December; 0.20-0.25 against 0.08-0.14 today.
- So lag 1 sits near a ceiling for walking right next to the board, and A2's signal decorrelates faster.

**Candidates, fitted on one night (A1 against A2, 4 against 4) and tested on the other night's 8 walks:**

| Candidate | 24 Dec -> today: training / test | today -> 24 Dec: training / test |
|---|---|---|
| K1, the fast level (lag 1) | 8/8 / 4/8 | 6/8 / 4/8 |
| K2 | 8/8 / 4/8 | 6/8 / 4/8 |
| K5 | 8/8 / 4/8 | 8/8 / 4/8 |
| K10 | 8/8 / 6/8 | 8/8 / 5/8 |
| K25 | 6/8 / 4/8 | 6/8 / 5/8 |
| SPREAD (RSSI standard deviation) | 6/8 / 6/8 | 8/8 / 4/8 |
| LEVEL (against the empty house) | 6/8 / 4/8 | 4/8 / 4/8 |
| FADE (5th percentile of RSSI) | 4/8 / 4/8 | 5/8 / 4/8 |
| **DOPPLER (90 % power frequency)** | **8/8 / 8/8** | **8/8 / 8/8** |

- **The Doppler 90 % frequency of the packet-rate series** separates the two near marks on both nights with
  nearly the same cut (6.1 and 5.5 Hz).
  - A1 sat at 3.9-5.1 Hz on both nights.
  - A2 at 6.2-9.8 Hz.
  - A3 at 34-41 Hz: there the white packet noise dominates.
  - Read physically: walking right next to the board puts strong, slow changes into the signal, so its power sits
    low. Farther away the motion is weaker against the flat noise, and the 90 % point moves up. In effect it measures
    the motion's strength against the noise in a form that does not depend on the stream's steadiness the way lag 1
    does.
- **Beyond the plan (descriptive, from the stored values):** with three classes by DOPPLER, cuts fitted on one night
  give 12/12 on the other, both ways. The cuts were 6.15 and 23.8 Hz from 24 December, and 5.75 and 21.6 Hz from
  today.
  - That would answer the user's distance question across nights without a set-up walk.
  - But it is 8 and 12 walks per night, the A1/A2 margin is narrow (5.1 against 6.2 Hz, with 0.39 Hz frequency bins),
    and DOPPLER was chosen from a list on these same data.
  - It needs a fresh night before it is claimed.
- **Nothing found:** RSSI level, spread and fade. RSSI is an integer, and the fade depth sits at -1 dB almost
  everywhere.

## RB-2. Carrying a model to another night without posture training

Plan 5564048; code and output `phase1/analysis/2026-12-27_rb2.py` and `_output.txt`.
- Data: 21 December's corrected Room A set (11 steps; #29 and #31 for #9 and #17) against today's 28.
- The Mac's Wi-Fi on 21 December was off for #29, #31 and #33, and on for the other steps used.

**Result: nothing carries over for posture.**

| Features | Fitted on 21 Dec, tested on today (28) | Standing / sitting named right | Fitted today, tested on 21 Dec (11) |
|---|---|---|---|
| RA's, as RA ran them (21 Dec set with #9, #17; 13 steps) | 12-20/28 | 4/8 | 4-7/13 |
| RA's, the corrected set | 12-19/28 | 4/8 | 4-5/11 |
| **Robust z against each session's own empty recording** | **15-16/28** | 3-4/8 | 5-6/11 |

- Normalising against the empty recording does not close the gap.
  - The order within each night holds: standing above sitting above empty.
  - The scale changes between nights by two to three times. Today's sittings reach z(r) +37 to +47, where 21
    December's reached +6.2 and -0.4. Today's standings reach +48 to +60, against +18 to +27.
  - So every cut learned on one night lands in the wrong place on the other, and sitting is called standing
    throughout.
- On 21 December, lying (z(r) +1.2 and +0.2) was indistinguishable from empty (+1.6, +1.1, -0.7). Today it read +4.3
  to +16.

**Distance with the walk as reference** (the fast level over the session's walk moving median):
- Far against near: 12/12 both ways. Three classes: 8/12 (24 Dec -> today) and 5/12 (today -> 24 Dec).
- The walk ratio does not undo today's A1/A2 inversion: A1 1.49-1.62, A2 1.58-1.78. RB-3's Doppler frequency did.

**So:** without posture training in the place, the five postures do not carry from one night to another, even
against the session's own empty recording. Training in place is the answer, and RA-2's one round (seven trials,
about 20 minutes, about 95 %) is its cost. Far against near carries.

## RB-3b. Is the spectral edge real, and does it carry?

Plan 00cca4f (predictions written first); code and output `phase1/analysis/2026-12-27_rb3b.py` and `_output.txt`.
- The measure is exactly RB-3's.
- One pair of frozen cuts: very close under 5.96 Hz, far above 22.70 Hz (the midpoints of the two nights' cuts).

| Test | n | Right (three classes) | Right (far against near) | My prediction |
|---|---|---|---|---|
| Room A, 24 Dec and today (where the cuts came from; in sample) | 24 | 24/24 | 24/24 | — |
| a) 21 Dec, Room A, small circles, yellow | 3 | 2/3 (A1 read close) | 3/3 | 2-3/3 |
| b) 24 Dec, Room C, side steps, orange | 12 | 8/12 (C2 read very close 3 times, far once) | 11/12 | 6-9/12 |
| b) 24 Dec, Room B, side steps, white | 6 | 4/6 (B1 read close twice) | 6/6 | 3-5/6 |
| b) 21 Dec, Room B, small circles, white | 3 | 1/3 | 2/3 | 3-4/6 (B and C together) |
| b) 21 Dec, Room C, small circles, orange | 3 | 1/3 | 2/3 | (with B) |

**1. Sensitivity** (Room A; cuts fitted on one night, tested on the other):
- The 80, 85 and 90 % points: A1 against A2 8/8 both ways, three classes 12/12 both ways.
- The 95 % point fails: 4/8 and 4/8; 8/12 and 7/12. The highest tail is packet noise.
- The 90 % point on window halves: 8/8 and 7/8 (first half), 8/8 and 8/8 (second half); three classes 11-12/12.
- So the result does not hang on the exact 90 % choice anywhere from 80 to 90 %, nor on the full window. It breaks
  at 95 %.

**2. Luck over the whole list of nine candidates:**
- With the A1/A2 labels shuffled within each night, no candidate reached 8/8 both ways in any of 1000 runs: **p =
  0.001**, corrected for picking from the list.
- With the real labels, only DOPPLER did.

**3. Out of sample:**
- Far against near carries: 24 December's Rooms B and C on their own boards, 17 of 18.
- Very close against close does not carry to other rooms or boards with Room A's cuts:
  - Room C's close mark read "very close" 3 times;
  - Room B's very close read "close" twice;
  - 21 December's 60 s small circles fared worst, 1-2 of 3 per room.
- **So the measure is a Room A side-step result.** Each room and board would need its own cuts, and a circle is not a
  side step.

**c) Free walks:**
- Today's SW_A: 23 windows of 10 s, very close 0, close 11, far 12.
- 24 December's long Room A walk: 0, 9 and 14.
- Very close never appears. It needs sustained steps right at the board; a walk passing through, with its standing
  pauses, reads close or far.
- My prediction (all three classes appear) failed.

**4. A still person and the empty house:** standing, sitting, lying and empty all read 42-45 Hz ("far"): the packet
noise. **The measure is a distance for a walking person only.**

## RB-4. How fast

Plan 0b95e6c; code and output `phase1/analysis/2026-12-27_rb4.py` and `_output.txt`.
- Windows start at second 30 of each trial, after the person has settled, and last L seconds. Yellow alone.
- Each cell gives empty or not / walking / five classes, right of 28.

| L | The registered rules (line refitted per L) | The improved model (RA's procedure, leave one round out) |
|---|---|---|
| 10 s | 12 / 12 / 12 of 28; 16 NO ANSWER (too few 4 Hz blocks for the projection) | not computable |
| 20 s | 23 / **28** / 21 | **27** / **28** / 23 |
| 30 s | 24 / 28 / 22 | 27 / 28 / 24 |
| 50 s | 27 / 27 / 21 | **28** / 28 / 25 |
| 70 s (registered) | 27 / 27 / 19 (as the blind test) | 28 / 28 / **28** |

- **Walking:** right for all 28 trials after 20 s of watching.
- **Empty or not:** 27/28 after 20 s with the model; the registered rules need 50 s.
- **The five postures:** 23-25/28 after 20-50 s; all 28 need the full 70 s. The slow statistics need about a
  minute, as on 21 December.
- 10 s is too short for the projection statistic (it needs 40 blocks of 0.25 s).

## RB-5. Numbers for figures, and the spectral edge beside the fast level per room

Plan d2db6da; code, output and figure data: `phase1/analysis/2026-12-27_rb5.py`, `_output.txt` and
`2026-12-27_rb5_figures.json`.

**The spectral edge against the fast level, 24 December's side steps, each room on its own board with its own cuts**
(leave one round out, the nearest training-round class median):

| Room (board, walks) | Spectral edge: rho with distance / three classes | Fast level: rho / three classes |
|---|---|---|
| A (yellow, 12) | +0.95 / 12/12 | -0.95 / 12/12 |
| C (orange, 12) | +0.72 / 8/12 | -0.77 / 5/12 (the registered DM (b) rule gave 7/12) |
| B (white, 6) | +0.96 / 5/6 | -0.84 / 2/6 |

- With a room's own cuts, the spectral edge is at least as good as the fast level in every room: equal in A, better in
  C and B.
- So the measure is not a Room A effect. What failed in RB-3b was carrying Room A's cuts to other rooms and boards.

**Typical spectra today** (the trial with the lower middle S1 of its class):
- lying #4: peak at 0.29 Hz (17.5 per minute);
- standing #2: 0.13 Hz (7.8 per minute, sway);
- sitting #24: a low drift at 0.05 Hz;
- empty #14: no peak (0.66 Hz, noise).
- The points are in the JSON, along with the per-trial unclamped r, breathing share and movement share, and every
  walk's spectral edge and fast level for 21, 24 and 27 December.
