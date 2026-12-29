# Plan RC, DRAFT: a confirmation session in Room A (written 27 December; NOT a registration)

**Status: a draft only.**
- Another session has not been agreed.
- Nothing here is active: no page cards, no page code, no registration.
- If it is agreed, a final version of this text becomes a dated registration before
  any recording.
- Everything above the 19/28 of 27 December is "after the test" (RA, RA-2, RB). A second session with every rule and
  model frozen beforehand turns it into blind numbers.
- It also answers RB-2's open question: is training needed once per place, or every day? 21 December against 27
  December mixed a new night with a new set-up. A second one-sender session separates the two.

## Design (with the decisions of about 11:35)

- One sender (yellow on Room A's door), the same layout, cards and marks as on 27 December.
- Given: main 2 (10 min empty, 90 s delay) and SW_A.
- **Rounds:**
  - Four rounds of the same seven situations, in a new random order drawn off the Mac by the coordinator.
  - The situations: nobody home, side steps on A1, A2 and A3, standing still on A2, sitting on the bed, lying on the
    bed on the back.
  - The tester may stop after any complete round, at least two rounds. The endpoints are stated for however many
    complete rounds were recorded.
  - The rounds stay identical in kind to 27 December's, so the one-round training is untouched.
- **A 30 s person delay on every card** (12 trials of 27 December ran with 10-20 s); 90 s for nobody-home trials.
- **The counting rule as on 27 December:** the last take counts, at least 119 s, yellow at most 10 % loss.
- **An OPTIONAL END BLOCK after the last round** (about 10 minutes): secondary, outside the blind endpoints, and never
  used to train anything.
  - a) **Two trials "standing still beside the bed"**: the place-confound probe. It is placed at the end so that the
    rounds stay as on 27 December. Endpoint: what each method calls it. If the models say sitting or lying, they
    learned the place, not the posture.
  - b) **One or two lying trials with counted breathing:** the tester counts their breaths from the start beep to the
    stop beep and types the number into the page's Notes with the trial's number. That gives a ground truth for the
    breathing rate, which we lack.
    - Criterion fixed now: the detector's strongest rate (L2, the median of its 30-90 s and 60-120 s windows) within 2
      per minute of the counted rate (the count divided by 2).
    - These trials stay out of the registered lying trials, because counting may make breathing more regular.
- **Optional, last:** a second 10-min empty-house recording, more empty time for the breathing criterion's false
  alarms.

## Methods, all fixed now (code committed with this draft; nothing is chosen on the new day)

- **Stage 1**, from the blind Room A export only (`phase1/analysis/2026-12-27_rc_score.py stage1`):
  - **FIXED:** the registered Room A rules (`2026-12-27_roomA_scorer.py`), unchanged. The line pools the new session's
    main 2; the distance cuts come from its SW_A.
  - **M27** (primary among the zero-shot models): RA's C5 fitted on all 28 trials of 27 December and frozen as plain
    numbers (`2026-12-27_rc_M27.json`). LDA, lsqr with shrinkage "auto"; 10 features over 30-100 s (F1, F2, F3, F4 and
    six band log-shares).
  - **M27-z** (secondary): the same with F1, r, F3 and F4 as robust z against the session's own empty recording
    (`2026-12-27_rc_M27z.json`).
    - Why M27 is primary: in RB-2 the z form did not help across nights, and it adds the empty recording's spread as
      a second source of noise.
    - With the same one-sender set-up, the raw features have the better chance.
  - **EDGE:** for every trial whose fast level is above 0.05, the spectral edge (RB-3's measure, 90 % point, 30-100 s)
    with the frozen cuts. Very close under 5.96 Hz, far above 22.70 Hz, close in between. The registered fast-level
    distance stays beside it.
  - **BREATH:** for every trial not called walking, L2's detector on 30-90 and 60-120 s. YES if in either window the
    strongest rate is 12-22 per minute and S1 is above the largest S1 of the session's own empty-house recording (60 s
    windows from 60 s every 30 s).
- **Stage 1 is committed. Only then does the coordinator hand over round 1's truth.**
- **Stage 2** (`stage2`):
  - **ONE-ROUND:** C5 fitted on round 1's 7 trials only, answering every later trial.
  - **M27+R1:** C5 fitted on 27 December's 28 trials together with round 1's 7.
- **Stage 2 is committed. Only then is the list handed over, and the join runs** (`join`).

## Endpoints (exact 95 % intervals; trials not counted are left out and listed)

- **Primary:**
  - ONE-ROUND, five classes right on the trials of rounds 2 onwards. This is the claim of the report: "with a short
    training in place".
  - M27, five classes right on all trials. This is the open question: is training needed every day?
- **Secondary:**
  - FIXED, as on 27 December.
  - M27-z and M27+R1, five classes.
  - Empty or not, per method.
  - EDGE, three classes and far against near on the walking trials, beside the registered fast-level distance.
  - BREATH, lying called breathing, and nobody-home called not breathing.
  - Descriptive: BREATH on sitting and standing.
  - The end block, outside the blind endpoints:
    - what each method calls the two standing-beside-the-bed trials;
    - for each counted-breathing trial, the detector's rate against the counted rate (met if within 2 per
      minute).

## The dry run (27 December's own export as the "new session")

Output `phase1/analysis/2026-12-27_rc_dryrun_output.txt`:
- FIXED: 19/28 and empty or not 27/28, the blind result reproduced.
- ONE-ROUND: 19/21 on rounds 2-4, RA-2's forward-in-time C5 reproduced.
- M27, M27-z and M27+R1: 28/28 and 21/21. These are circular here (trained on these trials) and only prove the
  plumbing.
- EDGE: 12/12 and 12/12 (in sample). The fast-level rule: 8/12 and 12/12.
- BREATH: lying 4/4, nobody-home 4/4 not breathing; sitting 3/4 and standing 0/4 (descriptive).

## Predictions (written before any new recording)

Three rounds, 21 trials, 14 after round 1; 9 walks; 3 lying; 3 nobody-home.

**The coordinator's:**
- fixed rules 13 to 15 of 21;
- M27 zero-shot uncertain, 12 to 17 of 21;
- one round in place 12 to 14 of the 14 later trials;
- spectral-edge three classes 7 to 9 of 9 walks;
- lying found in 2 to 3 of 3.

**Mine:**
- **FIXED:** 14 of 21 (empty 3, walking 9, standing 2; sitting and lying 0 by construction).
- **M27:** 13 to 18 of 21. Empty and walking should carry. Sitting against standing is the risk, as RB-2 saw the
  scale move between nights.
- **M27-z:** 11 to 16 of 21.
- **ONE-ROUND:** 12 to 14 of 14.
- **M27+R1:** 12 to 14 of 14.
- **EDGE:** 7 to 9 of 9 three classes, and 9 of 9 far against near. The fast-level rule: 5 to 7 of 9 three classes,
  and 9 of 9.
- **BREATH:** 2 to 3 of 3 lying; 0 of 3 false alarms on nobody-home.
- **End block (descriptive):**
  - Standing beside the bed: FIXED says standing. M27 and ONE-ROUND are uncertain; if they say sitting, the place
    confound is real.
  - Counted breathing: the detector within 2 per minute in 1 or 2 of 2.
- Four rounds (28 trials, 21 after round 1) widen nothing above: the counts scale with the rounds recorded.
