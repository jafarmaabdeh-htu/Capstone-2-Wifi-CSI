# The Room A blind test of 27 December, and plan RA after it (yellow alone)

Session `phase1/data/2026-12-27_084520`, one transmitter: yellow on Room A's door. Orange's and white's antennas
were found cut before the session, so both were off the air.

## 1. The registered blind result (unchanged; join f5571a9)

**Procedure:**
- Rules frozen before the first recording (00fc54e). The cards were made after the trial order reached the Mac
  (35f7524).
- 28 trials of 2 minutes, all counted (yellow lost at most 0.1 %).
- The answers were committed before any comparison with the list (7edf141).
- Deviations: none changes a truth (65d4cb8).

**Results** (exact two-sided 95 % intervals):

| Endpoint | Result |
|---|---|
| Empty called empty | 4/4 (0.40-1.00); no false alarm in any 30 s window |
| Person found: walking / standing / sitting / lying | 12/12 (0.74-1.00) / 4/4 / 4/4 / 3/4 |
| A person found, all 24 person trials (sum of the rows above) | 23/24 (0.79-1.00) |
| Empty or not right, all 28 trials (sum of the rows above) | 27/28 (0.82-1.00) |
| Walking called walking | 12/12 (0.74-1.00), the four far walks on A3 included |
| Far against near (primary; secondary by the house cut) | 12/12 (0.74-1.00); 12/12 |
| Three distance classes | 8/12 (0.35-0.90): close 4/4, far 4/4, very close 0/4 (called close) |
| Posture named: standing / sitting / lying | 3/4 / 0/4 (all called standing) / 0/4 (never named by design; 3 called sitting, 1 empty) |
| Whole answer, with far / near | **19/28 (0.48-0.84)** |
| Whole answer, with the three classes | 15/28 (0.34-0.72) |

**Against the predictions written before the data:**
- Walking (12 against about 10), far against near (12 against 10) and sitting found (4 against 2) did better than
  predicted.
- Sitting named (0 against about 2) and the three classes (8 against 9 to 10) did worse.
- Whole answer: 19 against about 18.

## 2. Plan RA: tuning and other models AFTER the blind test (not a blind result)

**Set-up:** plan 770395b, committed before the join; code and output `phase1/analysis/2026-12-27_ra.py` and
`_output.txt` (ecf4f3a).
- Features: four dynamic ones from yellow alone on 30-100 s.
  - **F1** the fast level;
  - **F2** the projection value (dB);
  - **F3** the breathing-band share (0.10-0.50 Hz of the projected blocks' power);
  - **F4** the share of moving sub-windows.
  - One candidate adds six spectral band shares.
- No static level or profile feature, because the door and antenna differ between person and nobody-home trials.

**Within the session**, leave one round out (4 folds; each round holds the seven situations once). The intervals are
wide: 28 trials.

| Candidate | Five classes right | Balanced (chance 0.20) | Lying named |
|---|---|---|---|
| C1: the registered rules, cuts refitted | 21/28 (0.55-0.89) | 0.65 | 0/4 (by design) |
| C2: nearest centroid, F1-F4 | 26/28 (0.76-0.99) | 0.90 | 4/4 |
| C3: LDA, F1-F4 | 27/28 (0.82-1.00) | 0.95 | 4/4 |
| C4: tree of depth 2, F1-F4 | 19/28 (0.48-0.84) | 0.58 | 0/4 |
| C5: LDA, F1-F4 and the fine spectrum | 28/28 (0.88-1.00) | 1.00 | 4/4 |
| **Improved model** (chosen by inner leave-one-round-out: C3 in round 1, C5 in rounds 2-4) | **28/28 (0.88-1.00)** | **1.00** | 4/4 |

- The variant window 30-120 s: C5 27/28, the improved model 26/28.
- Presence: all candidates but C4 called every empty trial empty (4/4) and every person present (24/24).
- Distance on the 12 walks, refitted on the training rounds: three classes 10/12 (0.52-0.98); far against near 12/12
  (0.74-1.00).

**Across nights (the honest limit):**
- 24 December's distance cuts (0.324 / 0.154) on today's walks: three classes 8/12, far against near 12/12. The house
  cut 0.2178: 12/12.
- Models fitted on 21 December's 13 Room A steps and tested on today's 28:
  - C1 16/28, C2 14/28, C3 12/28, C4 20/28.
  - The reverse, fitted today and tested on 21 December: 4 to 7 of 13.
- The features move between nights. Today's sittings had r 0.56 to 0.72, against -0.02 and 0.19 on 21 December.
  So a model needs a few minutes of training in place. It does not carry from another night.

**Lying:**
- Three of the four lying trials were above the registered line: -10.6, -5.4 and -7.9 dB against -12.16. The fourth
  was at -14.2.
- Every empty trial was at -40 dB (r at or below 0). Lying r was 0.04 to 0.22, and the breathing share 0.28-0.37
  against 0.19-0.22 for the empty trials.
- Lying against empty, nearest centroid, leave one round out: 8/8 (0.63-1.00). Within this session, a lying person
  is told from an empty room. This is not yet tested across nights.

**Why today's distance cuts were 0.601 / 0.248 (24 December: 0.324 / 0.154):**
- Today's set-up walk and today's walking trials gave higher fast levels throughout:
  - the walk's moving sub-windows: median 0.337 against 0.214;
  - the A1 and A2 trials: 0.50-0.60 against 0.25-0.38;
  - A3: 0.08-0.09 against 0.04-0.08.
- The packet rate was 100.0 against 98.1 per second, with only one transmitter on the air.
- A2 was as strong as A1 or stronger today (unlike 24 December). Very close against close is not told apart by the
  level today, under any cut.
- The far mark always stands apart.

## 3. In one paragraph

- **Blind and registered:** an empty room, walking and far against near were all right, and 19 of 28 whole answers.
  Sitting and lying were found but not named.
- **After the test:** a small model trained on three rounds of this session's own trials named all five postures in
  the fourth round, 28/28 by leave-one-round-out with the model chosen inside the training rounds. Lying is included.
- The same models trained on another night fall to 12-20 of 28.
- So posture by Wi-Fi works here with a short training in place, not out of the box.

## 4. RA-2: checks of the 28 of 28 (added after RA's outcome was seen; plan a82f0b7, code and output 052fb00)

RA's procedure is unchanged: the same features, the same candidates and the same inner choice. Nothing was tuned
anew.

**Leakage audit** (code `phase1/analysis/2026-12-27_ra.py`):
- Each trial's features come from its own packets between 30 and 100 s after its recording started (`feats`, lines
  42-44).
- The start delay lies before that start, so it never enters a feature.
- No feature uses the empty-house recording, the set-up walk, the list, the trial's number, its clock time or another
  trial.
- Every trial ran 120.0-120.2 s, so every window is complete.
- Standardising (`Centroid.fit`, line 96) and LDA's covariance and shrinkage are fitted on the training rows only,
  inside the inner folds too (`fitpred` line 111, `improved` line 122).
- C5 uses 10 features against 21 training trials: LDA with Ledoit-Wolf shrinkage (line 107), no other reduction.
- Order within a class cannot be ruled out with four trials per class.
  - Sitting's projection fell over the morning: +4.0, +2.5, +1.6, +1.1 dB.
  - The rounds balance time over the classes.
  - Within-class rank values of +1.00 for features that tie (every empty trial at -40 dB, and a movement share of
    0.00) are artefacts of the ties, not drift.

**Shuffle test** of the whole nested procedure, labels shuffled within each round, 1000 runs:
- The model scored 28/28. With mixed-up labels it scored at most 16/28 in 1000 runs (median 7, 95th percentile 12).
  None reached 28: p = 0.001 (the smallest possible with 1000 runs).
- Presence: median 20, largest 26, p = 0.001.
- Lying against empty (nearest centroid, 8 trials), the exact test over all 16 swaps within rounds: 2 of 16 reach 8 of
  8 (the real labels and the full swap, by symmetry): **p = 0.125**. Four pairs cannot show more than that.

**Less training, forward in time** (trained first, used after):

| Trained on | Tested on | C2 | C3 | C5 | Plain rule C6 | Improved |
|---|---|---|---|---|---|---|
| round 1 | rounds 2-4 (21) | 19/21 | 20/21 | 19/21 | 19/21 | (needs two rounds) |
| rounds 1-2 | rounds 3-4 (14) | 14/14 | 13/14 | 14/14 | 12/14 | 14/14 (C5) |
| rounds 1-3 | round 4 (7) | 7/7 | 7/7 | 7/7 | 6/7 | 7/7 (C5) |
| every single round, pooled | 84 | 74/84 | 79/84 | **80/84** (0.88-0.99) | 74/84 | — |
| every pair of rounds, pooled | 84 | 79/84 | 79/84 | **82/84** (0.92-1.00) | 76/84 | 81/84 (0.90-0.99) |

- In every case Empty was 12/12 and walking 36/36 (or 9/9, 6/6, 3/3). Most misses were standing called sitting.
- One round of training in place (seven trials, about 20 minutes) already gives 94-95 % on the rest of the session
  with LDA.

**A plain rule the user can explain** (C6; cuts refitted on the training rounds), leave one round out: **25/28**
(0.72-0.98). Empty 4/4, walking 12/12, standing 2/4, sitting 3/4, lying 4/4.

| Fold (test round) | Walking if fast level above | Empty if projection at or under | Lying if projection at or under | Sitting if r at or under |
|---|---|---|---|---|
| 1 | +0.026 | -27.1 dB | -2.2 dB | 0.685 |
| 2 | +0.029 | -25.3 dB | -2.2 dB | 0.723 |
| 3 | +0.030 | -27.1 dB | -3.4 dB | 0.792 |
| 4 | +0.029 | -27.1 dB | -1.9 dB | 0.723 |

Fitted on all 28, for the picture only (not a test): walking above 0.029; empty at or under -27.1 dB; lying at or
under -2.2 dB; sitting if r at or under 0.723; otherwise standing.

**Limits:**
- **The place:** standing was always on mark A2, sitting and lying always on the bed. Part of what a model learns may
  be the place, not the posture.
- **One person, one room, one morning;** four trials per still class.
- **The set-up changed between nights:**
  - today one transmitter on the air (yellow);
  - on 21 December three transmitters, with the Mac's Wi-Fi on for steps #1-#28 and off from #29 (21 December's
    document);
  - today the sheet had the Wi-Fi off, and no message reached the Mac between 08:20 and 10:49.
  So the drop across nights mixes a change of set-up with a change of night.
- **Other nights:** 21 December is the only other night with still postures in Room A. On 24 December sitting and
  lying were on Room B's bed, and Room A had only walks.
