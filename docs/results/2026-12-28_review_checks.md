# Review checks for the paper: the plan (28 December 2026, about 18:05 Amman time)

**After the fact (review checks, 28 Dec).** None of these is a blind result. They answer the paper review's required
changes. There are five checks: C1, C5, C6, C7 and C8.

This note is committed before any of the five checks is computed. All of them are computed afterwards by ONE script,
`phase1/analysis/review_2026-12-28/review_checks.py`, in ONE run. That run writes `review_checks.json` and its printed
output. Every outcome is reported, including unfavourable ones. No variant is chosen after the results are seen.

Nothing frozen changes: the scorers, thresholds, stored models, registrations, lists and registered results stay as
they are. The script imports the frozen code and does not edit it. The held check of the Session 5 model on Sessions
1 to 4 is not part of this work.

## Common to all checks

- **Link:** TX3 (yellow, on Room A's door) only, in every session.
- **Loading:** the frozen loader `ts.load` of `2026-12-23_t_tonight.py`:
  - raw lines with a valid checksum;
  - packets sorted by counter, with repeats dropped;
  - each training field divided by its own mean per packet;
  - the stored corrections applied.
- **F1:** `ts.fast_level` on the look.
- **r:** the frozen one-board r, `proj_r1` of `2026-12-27_roomA_scorer.py`. It uses TX3's own 4 Hz blocks in the look
  (at least 40 blocks). The blocks are projected on the six cosine shapes B3 and high-passed at 0.08 Hz by FFT. r is
  the mean lag-1 correlation of the six series. "Raw r" is this value unclamped.
- **Level:** `mdb(r)` of `2026-12-26_blind_scorer.py`, with r clipped to [1e-4, 1 - 1e-4], so the floor is -40 dB.
- **The FIXED answer of a look:** the frozen `answer()` of `2026-12-26_blind_scorer.py` on TX3 alone:
  - walking if F1 > 0.05;
  - otherwise empty if the level is at or under the line;
  - otherwise standing if r > STAND_CUT (0.5157), else sitting.
  - Distance is not used here.
- **The line, in the registered form:** `line_from1` of `2026-12-27_roomA_scorer.py`. It is the highest TX3 level over
  windows of 70 s, every 10 s from second 30, in the reference recording or recordings.

## C1. False alarms of the FIXED rule on empty-house signal that did not set its own line

**Looks:** non-overlapping looks of 70 s from second 30 of each scored recording: [30, 100), [100, 170), and so on,
as long as the look ends inside the recording. A 2-minute trial has one look (30-100 s, as registered); a 5-minute
recording has three.

**Line A, every session:** from the session's reference recording alone.

**Line B, Sessions 5 and 6 only:** the registered line of the blind tests. It is the reference pooled with
24 December's four empty-house recordings (2026-12-24_205425 #1, #20, #33 and #40). The stored values are -12.156 dB
(Session 5) and -10.939 dB (Session 6), and the run recomputes them.

**Recordings (session file, segment ids):**

| Session | Reference (sets the line) | Scored |
|---|---|---|
| 1 (2026-12-20_013941 and 2026-12-20_020702) | two 5-minute empty-house recordings of two page sessions, 013941 #1 and 020702 #2; neither is the other's reference, so each is scored against the line of the other (both directions) | the other one |
| 2 (2026-12-20_222340) | #1 (300 s) | the three empty-house blind tests #9, #10 and #16 (60 s each) |
| 3 (2026-12-21_223210) | #1 (300 s) | #2 and #33 (300 s each) |
| 4 (2026-12-24_205425) | #1, main 2 (600 s) | #20 DM_E1 and #33 DM_E2 (120 s each), #40 PM_E (300 s) |
| 5 (2026-12-27_084520) | #3, main 2 (600 s) | the nobody-home trials BT_03, BT_14, BT_19 and BT_22 (segments 7, 21, 27 and 30) |
| 6 (2026-12-28_053714) | #1, main 2 (600 s) | the nobody-home trials BT_02 and BT_12 (segments 4 and 18) |

**Session 2 cannot be read as written.** A 70 s look does not fit a 60 s test. The nearest mechanical reading is one
look per test over its whole length (from 0 s to its end), against the line in the registered form with windows of
60 s (every 10 s from second 30) of #1.

**Reported:**
- per session: the line or lines and the number of windows behind each;
- per scored recording: minutes scored (looks x 70 s, or the test length in Session 2), the number of looks, and each
  look's answer with its F1, raw r and level;
- per session: looks answered "not empty", what they were answered, and the rate per minute scored.

**Which recordings set thresholds** (from the registrations; restated in the output):
- Session 4's four empty recordings set 24 December's part of the registered line of Sessions 5 and 6.
- Session 5's and Session 6's main 2 entered their own registered lines. Session 6's main 2 also set its breathing
  threshold.
- Session 2's #1 was the page's own live baseline in Session 2.
- Session 3's empty recordings set no threshold of the fixed rules; they served as checks (D1, A1). The walking cut and
  STAND_CUT come from Session 3's person recordings.

## C5. The level beside a ratio of movement to noise, and r of the empty-house recordings

**The 42 registered trials:** Session 5's 28 and Session 6's 14, found through the committed keys
`2026-12-27_roomA_key.json` and `2026-12-28_rc_key.json`. Look 30-100 s.

- F1, raw r and the level.
- P_trial: the mean of P squared over the look's blocks and the six shapes. P is the high-passed, projected TX3 4 Hz
  series that r is computed from: the same series, band and look.
- P_empty: the mean of the same quantity over the non-overlapping 70 s looks from second 30 of the same day's main 2
  (8 looks in 600 s).
- Ratio: 10 log10(P_trial / P_empty) in dB. P_trial and P_empty are also reported.

**The empty-house recordings of Sessions 3, 4, 5 and 6** (2026-12-21_223210 #1; 2026-12-24_205425 #1;
2026-12-27_084520 #3; 2026-12-28_053714 #1):
- raw r on the line's windows (70 s every 10 s from second 30, so they overlap);
- the number of windows, the mean, the sample standard deviation (ddof 1) and the maximum.

## C6. The registered breathing criterion of Session 6, on Session 5 and on the empty-house recordings

**The criterion, unchanged:** `breath_windows` and `empty_windows` of `2026-12-27_rc_score.py`.
- Windows 30-90 s and 60-120 s of a trial.
- 5 Hz blocks (`blocks5` of `2026-12-25_l_resting.py`), projected on the six shapes, then `periodo_rate` of
  `2026-12-27_rb1.py`, which gives S1 and the rate per minute.
- The threshold is the largest S1 of the same day's main 2, over 60 s windows from second 60, every 30 s.
- YES if F1 (30-100 s) is at or under 0.05, and in either window the rate is 12-22 per minute and S1 is above the
  threshold.

**Session 5's 16 trials whose truth is not walking** (4 nobody home, 4 standing, 4 sitting, 4 lying):
- S1 and the rate of both windows, F1, and YES or no;
- the threshold is Session 5's own main 2.
- This is after the fact: the criterion was fixed after Session 5, partly from Session 5's lying trials (RB-1).

**The empty-house recordings of Sessions 5 and 6:** non-overlapping 60 s looks from second 60 (60-120, 120-180, ...,
540-600: 9 looks each), with S1 and the rate of each. Three readings:
- (a) against the same day's threshold. No look can exceed it, because every look is one of the windows that set it.
  This is stated and not counted.
- (b) against the other day's threshold.
- (c) the rate condition alone (12-22 per minute).

## C7. Standing at different places, Session 3, Room A (descriptive)

Session 3 (2026-12-21_223210), Room A, TX3. These are all the recordings whose activity is standing in Room A after
the frozen corrections:
- #9, #17, #29 and #31: 2 minutes each, no floor mark stored;
- #34 at A1, #40 at A3, #44 at A2, #57 at A1, #60 at A3 and #63 at A2: 60 s each.

**Looks:** 30-100 s for the 2-minute recordings. A 70 s look does not fit the 60 s recordings, so the nearest reading
is from second 10 to their end. That is the person-step window of the frozen block C (C_WIN 10-60 s in
`score_next_session.py`).

**Values:** `feats` of `2026-12-27_ra.py` on the look: raw r, the level, F3 and the six band log-shares.

A shorter look gives coarser bands (0.02 Hz bins instead of 0.014 Hz). RB-2 replaced #9 and #17 by #29 and #31 in its
Room A set; its plan 5564048 gives the reason.

## C8. The "strongest board" rule on Session 2's blind walking tests

**Tests:** Session 2 (2026-12-20_222340), the 12 blind tests whose stored truth is a place: #2-#8 and #11-#15.
Their truth: Room A 3, Room B 3, Room C 3, Hallway 3.

**The rule (5.4 of the 26 December registration, the walking branch):**
- the fast level (`ts.fast_level`) of TX1, TX2 and TX3 over the whole test, from 0 s to its end (about 60 s); the
  registered 30-100 s look does not fit;
- the answer is the room of the board with the highest fast level: TX1 Room C, TX2 Room B, TX3 Room A;
- no training and no threshold.
- The rule has no "Hallway" answer, so the three hallway tests are wrong by construction. They are reported as they
  come out.

**Reported for each test:** the three fast levels, whether the highest is above 0.05, the answer, the truth and the
page's live answer (the sidecar's `predicted`).

## Run

`.venv-ml/bin/python -I phase1/analysis/review_2026-12-28/review_checks.py`

The run writes `phase1/analysis/review_2026-12-28/review_checks.json` and `review_checks_output.txt`. Both are
committed with the script, and the JSON is also given as a private artifact.
