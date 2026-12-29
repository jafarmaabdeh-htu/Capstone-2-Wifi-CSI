# Registration RC: a second Room A session, to confirm (registered 27 December 2026)

Registered before the coordinator's list of trials existed on the Mac and before any recording. It replaces the draft
`docs/results/2026-12-27_rc_plan_DRAFT.md` (09a52a9), which stays as it was.

**Agreed** on 27 December at 21:25: three rounds (about 1.5 h). The session will be at a later hour or day.

## 1. What it is for

- The 19/28 of 27 December is the blind result. Everything above it (RA, RA-2, RB) was found after the test, on the same
  28 trials. RC repeats the session with every rule, model and cut fixed now. Those numbers then become blind numbers, or
  they fail.
- It also answers RB-2's open question: is training needed once per place, or every day? 21 December against 27 December
  mixed a new night with a new set-up. A second one-sender session with the same set-up separates the two.

## 2. The session

- **Boards:** yellow (TX3) alone on Room A's door, as on 27 December; pink receives on the Mac's USB. Orange and white
  stay off (their antennas are cut). The same layout, marks A1 to A3 and bed.
- **Given recordings, first:** "main 2", the empty house for 10 minutes (90 s to leave the building); then the set-up walk
  "SW_A", as on 27 December.
- **Trials BT_01 to BT_28:** four rounds of the same seven situations, in the coordinator's random order, drawn off the Mac
  after this registration is committed.
  - The situations: nobody home; side steps on A1, A2 and A3; standing still on A2; sitting on the bed; lying on the bed
    on the back.
  - The rounds are identical in kind to 27 December's, so the one-round training is untouched.
- **Person delay:** 30 s on every person card (12 trials of 27 December ran with 10 to 20 s); 90 s on nobody-home cards.
  Every trial records 2 minutes and the page stops by itself, as on 27 December.
- **Stop rule:** the list holds four rounds. The tester plans three and may stop after any complete round, at least two.
  Every complete round counts.
- **A complete round:** all seven of its trials were recorded (each has a take, whether or not it counts). The trials of a
  round that was not completed stay out of every endpoint and are listed with their answers.
- **Counting rule, as on 27 December:** a trial counts when its last take ran at least 119.0 s with yellow at most 10 %
  loss; a redo replaces the earlier take. A trial that does not count is left out and listed with the reason; its round
  still counts as complete.
- **Fewer than two complete rounds:** no endpoint is stated, and everything is reported as descriptive.

## 3. The optional end block

It comes after the last round. It is outside the blind endpoints and never trains anything.

- **EB_1 and EB_2:** "stand still beside the bed, at the middle of its long side" (2 minutes each, 30 s delay).
  - This is the place-confound probe. It sits at the end so that the rounds stay as on 27 December.
  - Endpoint: what each method calls these two trials. If the models say sitting or lying, they learned the place, not
    the posture.
- **EB_3 and an optional EB_4:** "lie on the bed on your back as before and count your breaths from the start sound to the
  stop sound; then type the number into Notes, for example: breaths 35" (2 minutes each, 30 s delay).
  - This gives a ground truth for the breathing rate, which we lack.
  - Criterion: L2's strongest rate within 2 per minute of the counted rate (the count divided by 2). The strongest rate
    is the median over its 30-90 s and 60-120 s windows.
  - These trials stay out of the registered lying trials, because counting may make breathing more regular.
  - How a typed count is read: from the page's note events in the raw file.
    - A note gives a count when it holds "breath" and a number, or is a number alone.
    - It belongs to the trial it names (EB_3 or EB_4). A note that names neither belongs to whichever of the two stopped
      most recently before the note was typed (its last take).
    - The last such note counts.
- **"main 3", optional and last:** a second 10-minute empty-house recording (90 s delay).
  - Endpoint (descriptive): the breathing criterion's false alarms, against main 2's largest S1.
  - It is measured on 60 s windows starting at 60 s, every 30 s.

## 4. Methods (all fixed now; code in section 7)

**Stage 1**, from the blind export only (serial numbers and packets, no labels):
- **FIXED:** the registered Room A rules (`2026-12-27_roomA_scorer.py`, unchanged).
  - Walking if the fast level is above 0.05.
  - Otherwise present if the slow level in dB is above the line. The line pools 24 December's four empty recordings with
    the session's main 2.
  - Standing if r is above 0.5157, otherwise sitting; never lying.
  - Distance from SW_A's own cuts (its 84.4th and 37.5th percentiles), with the house cut 0.2178 as the secondary.
- **M27** (primary among the zero-shot models): RA's C5 fitted on all 28 trials of 27 December and frozen as plain numbers
  (`2026-12-27_rc_M27.json`).
  - LDA (lsqr, shrinkage "auto") on 10 features over 30-100 s.
  - The features: fast level F1, slow level F2, breathing share F3, moving share F4, and six band log-shares.
- **M27-z** (secondary): the same, with F1, r, F3 and F4 as robust z against the session's own main 2
  (`2026-12-27_rc_M27z.json`).
  - M27 is primary because in RB-2 the z form did not help across nights.
  - The z form also adds the empty recording's spread as a second source of noise.
- **EDGE:** for every trial whose fast level is above 0.05, the spectral edge with the frozen cuts.
  - The edge is RB-3's measure: the 90 % power point over 0.5-50 Hz, over 30-100 s.
  - Very close under 5.96 Hz, far above 22.70 Hz, close in between.
  - The registered fast-level distance stays beside it.
- **BREATH:** for every trial whose fast level is at or under 0.05, L2's detector on 30-90 s and on 60-120 s.
  - YES if, in either window, the strongest rate is 12-22 per minute and S1 is above the largest S1 of the session's own
    main 2.
  - main 2's windows: 60 s long, starting at 60 s, every 30 s.

**Stage 2** runs after stage 1 is committed, on the coordinator's word. It uses round 1's rows of the stored list only.
- **ONE-ROUND:** C5 fitted on round 1's counted trials only, answering every later trial.
- **M27+R1:** C5 fitted on 27 December's 28 trials (`2026-12-27_rc_train27.json`) together with round 1's.

**The end block:** as in section 3, with the same methods (ONE-ROUND and M27+R1 fitted as in stage 2).

## 5. Endpoints

All use exact 95 % intervals, on the counted trials of the complete rounds.

**Primary:**
- **ONE-ROUND:** five classes right on the trials of rounds 2 onwards. This is the claim of the report: "with a short
  training in place".
- **M27:** five classes right on all trials. This is the open question: is training needed every day?

**Secondary:**
- FIXED, as on 27 December (five classes; empty or not).
- M27-z and M27+R1, five classes.
- Empty or not, per method.
- EDGE: three classes, and far against near, on the walking trials, beside the registered fast-level distance.
- BREATH: lying called breathing, and nobody-home called not breathing.

**Descriptive:** BREATH on sitting and standing; the end block (section 3).

## 6. Predictions

These were written before any order or recording and are unchanged from the draft (09a52a9).

For three rounds: 21 trials, 14 of them after round 1; 9 walks; 3 lying; 3 nobody-home.

**The coordinator's:**
- fixed rules 13 to 15 of 21;
- M27 zero-shot uncertain, 12 to 17 of 21;
- one round in place 12 to 14 of the 14 later trials;
- spectral-edge three classes 7 to 9 of 9 walks;
- lying found in 2 to 3 of 3.

**Mine:**
- **FIXED:** 14 of 21 (empty 3, walking 9, standing 2; sitting and lying 0 by construction).
- **M27:** 13 to 18 of 21.
  - Empty and walking should carry.
  - Sitting against standing is the risk, as RB-2 saw the scale move between nights.
- **M27-z:** 11 to 16 of 21.
- **ONE-ROUND:** 12 to 14 of 14.
- **M27+R1:** 12 to 14 of 14.
- **EDGE:** three classes, 7 to 9 of 9; far against near, 9 of 9.
- **The fast-level rule:** three classes, 5 to 7 of 9; far against near, 9 of 9.
- **BREATH:** lying, 2 to 3 of 3; false alarms on nobody-home, 0 of 3.
- **End block (descriptive):**
  - Standing beside the bed: FIXED says standing. M27 and ONE-ROUND are uncertain; if they say sitting, the place
    confound is real.
  - Counted breathing: the detector within 2 per minute in 1 or 2 of 2.
- Two or four rounds change none of these rates; the counts scale with the rounds recorded.

## 7. Frozen files

`phase1/analysis/2026-12-27_rc_frozen_files.json` lists, with full sha256, every file the chain read in the dry run and
the end-to-end test:
- 20 code files;
- the 3 model files;
- 6 data files of 21 and 24 December, behind the line, STAND_CUT and HOUSE_CUT.

The JSON's own sha256 is 905d4f09fa6abd2d. The main files (first 16 hex digits):

| File (phase1/analysis/) | Role | sha256 |
|---|---|---|
| `2026-12-27_rc_score.py` | stage 1, stage 2, the join, the end block | b12d814e6cba490d |
| `2026-12-27_rc_export.py` | the blind export (the Room A export, unchanged) and the end block's export | 3e45fd9d010487c4 |
| `2026-12-27_rc_M27.json` | M27 | 18700ed8881b4f99 |
| `2026-12-27_rc_M27z.json` | M27-z | cf0c0eadce38ae7a |
| `2026-12-27_rc_train27.json` | 27 December's 28 trials, for M27+R1 | bc82ffe01a00e272 |
| `2026-12-27_roomA_export.py` | the Room A export (yellow only; the counting rule) | c83fd175879b51fd |
| `2026-12-26_blind_export.py` | the frozen export it imports | f6e6d64eee436b66 |
| `2026-12-27_roomA_scorer.py` | the registered fixed rules | 48e778569191962f |
| `2026-12-26_blind_scorer.py` | the frozen scorer they import | 0bdc58324f691092 |
| `2026-12-27_rb3b.py` | the spectral edge and its cuts | 9c33708713a4d156 |
| `2026-12-27_ra.py` | the 10 features | 672c620e57708d69 |
| `2026-12-27_rb2.py` | the z against the empty recording | e8700ce96bc3a04b |
| `2026-12-27_rb1.py` | the breathing rate | 6bea1779509e188e |
| `2026-12-25_l_resting.py` | L2's blocks and detector | 5115ea306e0d6fe1 |

**Constants:**
- walking cut 0.05;
- STAND_CUT 0.5157;
- HOUSE_CUT 0.2178;
- edge cuts 5.96 and 22.70 Hz;
- breathing rates 12-22 per minute;
- end-block tolerance 2 per minute;
- window 30-100 s;
- at least two complete rounds.

**Checks run before this commit:**
- **The dry run on 27 December's own export** (`2026-12-27_rc_dryrun_output.txt`):
  - It reproduces the blind result: FIXED 19/28, empty or not 27/28.
  - It reproduces RA-2's one-round result: 19/21.
  - Stage 1's and stage 2's answers are identical to the draft's.
- **The end-to-end test** (`2026-12-27_rc_e2e_output.txt`) passes 18 of 18 checks:
  - The stop rule: stopping two trials into round 4 leaves rounds 1-3 complete and those two trials outside the
    endpoints.
  - The commit guards.
  - The end block on stand-ins.
  - The reading of typed counts.

Environment: Python 3.14.8, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.10.0.

## 8. The order of commits

1. **This registration**, with the files of section 7.
2. **The list and the cards**, all before any recording.
   - The coordinator's list is stored unchanged as `phase1/analysis/2026-12-27_rc_list.json`, in the format of
     `2026-12-27_roomA_list.json` (trial, round, half, kind, room, mark).
   - Then the sheet and the page's cards: main 2, then SW_A, then BT_01 to BT_28 in the list's order, with 27 December's
     card text for each kind.
   - Also a break card after trial 14, a card after trial 21 ("three rounds done as planned; round 4 is optional"), and a
     stop after 28.
   - Then the end block, as its own titled block.
   - Every card is checked field by field against 27 December's tested card of the same kind.
3. **The recording.**
4. **The session files are committed.** Then the blind export: `rc_export.py blind <session files>` into
   `phase1/export/blind_rc_roomA` (git-ignored, with the key apart).
5. **Stage 1** (`rc_score.py stage1`), committed with its output before any truth of the session is read.
6. **Stage 2**, on the coordinator's word (`rc_score.py stage2`).
   - It uses round 1's rows of the stored list only.
   - Its output is committed.
   - The code refuses to run while stage 1's output is not committed.
7. **The join** (`rc_score.py join`).
   - It reads the whole list and the key.
   - It is committed with its output and the key.
   - The code refuses to run while stage 2's output is not committed.
8. **The end block:** `rc_export.py endblock <session files>`, then `rc_score.py endblock`; committed.
9. **The protocol questions to the user**, as on 27 December (delays, anything unusual). Their answers are listed beside
   the endpoints and never change a rule.

**Why the order matters:** the page's cards show each trial's situation, because the tester needs them. So the order is
on the Mac from step 2 on. The test stays blind because everything that decides an answer is fixed in step 1:
- every rule, model, cut and line of code;
- and the scorer reads only the blind export.

## 9. What this does not change

- Nothing is flashed, pushed or merged.
- page.html and session.py are not changed. Step 2 adds the new sheet's entry to the page's plan, as on 27 December.
- The frozen files of 26 and 27 December are not changed.
- Safety for the session (D-015, verbatim): "Never plug USB into a transmitter while its 18650 cell is connected. Never use
  3V3: red to 5V/VIN, black to GND. Wires first, then the cell. Cells out after the session. Pink (the receiver, MAC
  88:13:bf:00:26:28) is on the Mac's USB and never gets a cell."

## Amendment 1 (27 December, 21:52; committed before the coordinator's list was stored in any file)

- **The rule**, added to the stop rule of section 2:
  > "If round 1 lacks a counted trial of any of the five classes (empty, walking, standing, sitting, lying), ONE-ROUND and
  > M27+R1 are not stated as endpoints and are reported as descriptive only."
  - The page's redo rule makes this unlikely.
  - The four exact rules stand as written: complete rounds; fewer than two complete
    rounds; the end-block codes and how typed counts are read; the list's file and format.
- **The code:**
  - The join applies the rule. `2026-12-27_rc_score.py` has sha256 46658aee968dff6d…, which replaces b12d814e6cba490d.
  - The end-to-end test gains a check: round 1's lying trial is cut to 100 s, so it is not counted and round 1 lacks
    lying. Only ONE-ROUND and M27+R1 are then marked descriptive. 21 of 21 checks pass.
  - The dry run is unchanged apart from one new line, "round 1's counted trials hold all five classes".
- **The frozen-files list is regenerated:** `2026-12-27_rc_frozen_files.json`, sha256 e71f2b25be0b33a5…, which replaces
  905d4f09fa6abd2d. Only the scorer's hash and the test's hash changed.
- **Timing:**
  - The coordinator's list reached the Mac at 21:48 (18:48:29 UTC), together with this rule. That was after 432985f.
  - This amendment was written and committed before the list was stored in any file.
  - The rule does not depend on the order: the order holds every situation once per round.

## Note (27 December, 23:50; before the first recording of the session; no rule changed)

- Four rounds are now planned (28 trials; three at least, as planned before). This was decided on 27 December at 23:50,
  before the first recording. The wish was for 30 trials. It is read as all four rounds, because a
  round is seven trials and loose trials would not count.
- The stop rule and the counting rule stay as registered.
- The list, the cards, the scorer and every frozen file are unchanged. The tester simply goes on with round 4 after the
  card that follows trial 21.
