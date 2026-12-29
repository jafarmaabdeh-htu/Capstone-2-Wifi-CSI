# Blind test of 26 December 2026: pre-registration

**Written on 26 December, committed at about 20:25 (Amman time), before any recording of the night.** This is the
design of 26 December (about 20:10, changed at 20:25): a blind test
of every question tonight, with people count set aside. It is the final recording night. Every rule and constant below
already has earlier evidence, or is produced by a fixed procedure from OLD recordings only. Nothing is fitted on
tonight's blind trials. The code is written after the session from this text, which leaves it no free choice (section 7).

## 1. The design

**Layout as on 24 December:**
- The boards: orange (TX1) on Room C's door, white (TX2) on Room B's door, yellow (TX3) on Room A's door.
- Pink and the Mac stand in the Entrance, in front of the hallway door.
- Doors closed. The Mac's Wi-Fi and Bluetooth off.
- Sheet: `docs/test_day_2026-12-26.md`; guide list: `phase1/plans/2026-12-26_sheet_steps.json`.

**Given to the system (not blind):**
- the baseline: step "main 2", 600 s, nobody home;
- the three set-up walks SW_A, SW_B and SW_C (2 minutes each). Each is mark 1 to mark 3 and back, three times, on the
  page's calls at 0:10, 0:30, 0:50, 1:10, 1:30 and 1:50, as DW_A_long on 24 December.

Nothing else from tonight is given to the system.

**The blind trials:**
- 36 trials, every one 2 minutes, in two halves of 18.
- Each half holds:
  - 3 Empty (out of the building);
  - 6 walking, that is plain side steps on a floor mark: Rooms A, B and C, each near and far. Near is mark 1 (0.50 m)
    in half 1 and mark 2 (1.75 m) in half 2; far is mark 3 (3.70 m) in both halves;
  - 3 standing still on mark 2 (Rooms A, B, C);
  - 3 sitting on the bed, natural (Rooms A, B, C);
  - 3 lying on the bed on the back, natural (Rooms A, B, C).
- Totals: Empty 6; walking 12 (very close 3, close 3, far 6); standing 6; sitting 6; lying 6.

**The order and what the Mac knows:**
- The coordinator drew the order off the Mac, at random within each half, with a seed from the operating system and no
  hand editing.
- The tester holds the list as a file on their phone and reads line N at the Mac.
- **The Mac knows only that trials 2, 11, 12, 21, 26 and 31 are nobody-home**, because their cards need the 90 s delay
  and the words to leave the building. Nothing else about any trial reaches the Mac before the answers are committed.
- A seeded list committed at 20:21 (2e23318) was withdrawn when the design changed (a181a9a). It is not the order.

**How the page records the trials:**
- Each trial is a page Blind test step, "Blind trial N of 36", with plan_step BT_01 to BT_36.
- 2 minutes. Start delay 30 s, or 90 s for the six nobody-home cards.
- Note: "blind: truth on the tester's list".
- For the 30 person trials the sidecar stores no place, no activity, no mark and no truth (null, or empty for the mark).
- The six nobody-home cards get truth Empty after the trial, as on 24 December.
- The page's own model answers every blind test step. Its answers are saved and read only as descriptive (section 9).

## 2. The redo rule and the bug clause (fixed before data)

- **Packet loss:** after each trial, if any board lost more than 10 % of its packets (the page's line "TXn lost N % of
  packets"; the sheet's fixed rule), the trial is recorded again at once with the same card and the note "loss redo".
  Only once per trial.
- **Spoiled any other way:** the trial is recorded again once, with the note "redo".
- **A trial counts** when its take ran the full 2 minutes, with every board present and at most 10 % loss on every board.
  - Full 2 minutes: at least 119.0 s of data time between start and stop.
  - Loss: the sidecar's `links[tx].loss` for TX1, TX2 and TX3.
  - A redo replaces the earlier take: the last take of each plan_step counts, and deleted segments are ignored.
  - A trial whose last take fails is listed as not counted and is not scored. Nothing else is dropped.
- **Bug clause:** a plain crash or bug fix after data is recorded as such (its commit and reason), and the answers of
  both versions are reported.

## 3. Blindness after the session (the order of work)

1. Tonight's recordings stay unopened until the scorer is committed. No script reads tonight's raw stream before then.
2. The scorer, one file, is written from this text. Its acceptance test is the dry runs of section 7, on 24 and 21
   December. It is committed.
3. **The blind export** reads the sidecar only for plan_step, start and stop times, deletion and the redo rule's numbers.
   - It writes each counted trial's CSI packet lines under a serial number. The serials are a random permutation drawn
     at export time (seed from `os.urandom`), not the recording order.
   - Every absolute time is removed:
     - each trial's packet times are shifted by a whole number of seconds, so that the trial starts at serial × 1000 s
       plus its own fractional second; this keeps the 4 Hz block grid, so no statistic changes;
     - each board's packet counter is re-based to 0 at its smallest value in the trial;
     - the board's own clock field is replaced by 0;
     - no line other than the CSI packet lines is copied.
   - Nothing else is copied: no plan_step, note, place, activity, mark, truth, cue log, wall time, link summary or page
     answer.
   - The key (serial to recording id and plan_step) goes to a separate git-ignored folder that the scorer never opens.
     It is committed with the join, after the answers.
   - The given recordings (main 2, SW_A, SW_B, SW_C) are exported under their names and re-based the same way.
4. The scorer reads only the export, the given recordings and the old recordings named below. It writes an answers file,
   which is committed.
5. Then the coordinator sends the tester's list. A separate truth-join script reads the committed answers, the key and
   the list, and prints the tables of section 6.

## 4. Windows and statistics (all from earlier code, unchanged)

- **Loader:** `ts.load` (`phase1/analysis/2026-12-23_t_tonight.py`), then `hs.prep`: packet cleaning and per-field
  scaling (D-044).
- **One window per trial:** 30 to 100 s after the trial's start, in data time. The same window for every trial.
- **Fast level of a board:** `ts.fast_level(d, t0 + 30, t0 + 100)`. This is the frozen fast statistic: the lag-1 value
  per 200-packet sub-window, step 50 packets, mean and trend removed, median over the sub-windows.
- **Projection value of a board (the slow statistic on the smooth projection):**
  - The code of `window_values` in `phase1/analysis/2026-12-24_s6c_common_mode.py`: on the 4 Hz blocks that the three
    boards share in the window (at least 40, else the window has no value), the lag-1 mean of the high-passed blocks
    projected on B3.
  - r is that lag-1 value. dB of m = 10 log10(r / (1 - r)), with r clipped to 1e-4 to 0.9999 (key `raw_proj`).
  - "Any board" means the highest of the three. Presence compares dB with the line; posture compares r with the cut. dB
    is monotone in r, so the two give the same order.
- **Board to room:** orange (TX1) is Room C, white (TX2) is Room B, yellow (TX3) is Room A (`ts.OWN`).

## 5. The rules: one answer per trial

**5.1 Walking:** walking if the highest fast level of the three boards is above **0.05**. Sources:
- the walking cut of 21 December (posture_distance.md: walking 36 of 39, standing 24 of 28 below);
- block C's registered split;
- `WALK_CUT` in `2026-12-24_t_setup_walk.py`.

**5.2 Present or empty (when not walking):**
- Present if the any-board projection value (dB of m) is above LINE; otherwise "empty".
- **LINE** is the highest any-board projection value over windows of 70 s, every 10 s from 30 s, in each of:
  - tonight's baseline (main 2);
  - 24 December's four truly empty recordings: segments 1, 20, 33 and 40 of `2026-12-24_205425` (baseline, DM_E1, DM_E2,
    PM_E).
- A window without all three boards is skipped.
- This is L4's form (c17ae3e): 24 December alone gives -12.2 dB from 78 windows. Here it is pooled with tonight's
  baseline (a frozen choice).
- Earlier evidence:
  - L4: with 24 December's line, 21 December's sittings 6/6 above, lyings 0/6.
  - L5 (7ca75fb): with lines from other nights, sitting 6/6 at 100 s, 0 false alarms.

**5.3 Posture of a still person who is present:**
- Standing if the any-board projection value r is above **STAND_CUT**; otherwise sitting.
- STAND_CUT is midway, in r, between the lowest standing value and the highest sitting value among 21 December's
  round-1 two-minute steps, each on its own 30-100 s window, computed by the scorer's own code.
  - The steps: standing 4, 29 and 30, sitting 3, 7 and 11 of `2026-12-21_223210`, with corrections applied.
  - Round 1 is the set R1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30} of `2026-12-23_c4.py` and
    `2026-12-22_fig_activity_size.py`.
  - That figure used another code path, so the cut is recomputed. Its value is printed in the dry run and frozen there.
- **The scorer never outputs "lying".** No rule with earlier evidence names a lying person in a new trial (L results,
  01d5292 and be0745b).
  - A lying trial can be right on "person found" only if it is called present.
  - Its posture can never be right.

**5.4 Room:**
- Walking: the board with the highest fast level.
- A still person who is present: the board with the highest projection value.
- Empty: no room.
- Earlier evidence:
  - walkers: the strongest board 27/30 at 60 s on 24 December (S8f);
  - still: 21 December standing 5/6 and sitting 4/6 by the strongest projection board (S6c);
  - Room B's bed was named Room C on 24 December (S9.10).

**5.5 Distance, PRIMARY (walking answers only):** per-room cuts from the NAMED room's set-up walk.
- The walk's own-board fast sub-windows are taken over its whole recording (200 packets, step 50; `subwindows` of
  `2026-12-24_t_setup_walk.py`). Only those above 0.05 are kept.
- If at least 10 are kept, the trial's own-board fast level (the named room's board, 30-100 s) is classed as:
  - very close if above their 84.4th percentile (HI_Q = 1 - 0.5/3.2);
  - far if below their 37.5th percentile (LO_Q = 1.2/3.2);
  - close in between (numpy quantile, linear).
- Far against near: far if below the 37.5th percentile, otherwise near.
- **Fallback:** if the named room's walk has fewer than 10 kept sub-windows, is missing, or does not count, far against
  near uses the house cut (5.6), and there is no three-class answer (counted wrong).
- Earlier evidence (24 December, the same night's unlabelled walk):
  - far against near: Room A 12/12, Room C 11/12 (S11 (d), 7c53451);
  - three classes: 14/18 in rounds 1-3 and 5/6 in round 4 (plan T's reading).
  - Room B never had a set-up walk.

**5.6 Distance, SECONDARY (registered, reported beside the primary):**
- Far if the named room's own-board fast level (30-100 s) is below HOUSE_CUT, otherwise near.
- HOUSE_CUT is the midpoint of the mean mark-2 and mean mark-3 levels of 24 December's 30 DM steps (own board of the true
  room, fast level over 10-55 s), as `cut_of` in `2026-12-25_s11_s12.py` (printed 0.218).
- The scorer recomputes it with its own code. It must reproduce 0.218 to three decimals in the dry run.
- Earlier evidence: across rooms on 24 December, Room B 6/6 (cut 0.215); across nights with 21 December's circles, 9/9 one
  way and 25/30 the other.

**5.7 Answer fields:**
- presence: empty or present;
- activity: walking, standing or sitting (never lying);
- room: A, B, C, or none;
- for walking answers: far or near (primary), three classes (primary), and far or near (secondary).

## 6. Endpoints

All endpoints are counts with exact two-sided 95 % Clopper-Pearson intervals, and every trial is listed.

| Endpoint | Denominator |
|---|---|
| Empty called empty | the 6 Empty trials |
| Person found (called present), by class | walking 12, standing 6, sitting 6, lying 6 |
| Room right | walking 12, standing 6, sitting 6; lying is reported as descriptive |
| Posture label right: the 5 x 5 table (truth Empty / walking / standing / sitting / lying against the answer), and its diagonal | 36 |
| Far against near right, primary; the same for the secondary | the 12 walking trials |
| Three classes right, primary | the 12 walking trials |
| Whole answer right, per class and in all | 36 |

**What counts as right:**
- A trial called empty has no room, so it counts as room wrong.
- A walking trial that is not called walking, or has no distance answer, counts as distance wrong.
- **A whole answer** is right when:
  - Empty: called "empty";
  - walking: walking, the right room and the right far or near (counted again with the three classes);
  - standing: standing and the right room;
  - sitting: sitting and the right room;
  - lying: never, because the scorer never says lying.

There are no pass marks beyond the dated predictions.

## 7. The scorer's acceptance test (dry runs, before tonight's data is opened)

The scorer's own functions run on old recordings, with the windows on record. They must reproduce:

| | What | On record |
|---|---|---|
| D1 | The line from 24 December's truly empty windows at 30-100 s; 21 December's sittings, lyings and nulls against it | -12.2 dB from 78 windows; sitting 6/6, lying 0/6, nulls 0/3 (L4, c17ae3e) |
| D2 | 21 December's two-minute steps on 30-100 s: walking above the fast cut; standing and sitting by STAND_CUT | walking 8/8, standing 6/6, sitting 6/6 (posture_distance.md; the activity-by-size figure) |
| D3 | The set-up walk cuts from DW_A_long and DW_C_long; DM classes on 10-55 s | Room A 0.324 / 0.154 and Room C 0.576 / 0.266; rounds 1-3 14/18, round 4 5/6 (`phase1/data/2026-12-24_205425_result_T_setup_walk.txt`); far against near Room A 12/12 and Room C 11/12 (S11 (d)) |
| D4 | HOUSE_CUT from 24 December's DM levels | 0.218 (S11 (b)) |
| D5 | The room named by the strongest projection board on 21 December's two-minute steps (30-100 s) | standing 5/6, sitting 4/6 (S6c, raw projection) |
| D6 | The export changes no number: the scorer's values on an exported copy of 24 December steps equal those on the original recording | equal to 1e-9 |

If a dry run does not reproduce, the scorer is fixed, never the rule, before tonight's data is opened. Any remaining
difference is reported.

## 8. Dated predictions (before data)

**The coordinator's predictions (26 December, about 20:10):**
- Empty 6 of 6 (at least 5).
- Walking: found 12 of 12; room 10 to 11 of 12; far against near about 10 of 12; three classes 6 to 8 of 12, with the
  two near classes mixed.
- Standing: found 6 of 6; named standing 4 to 5; room 4 to 5.
- Sitting: found 5 to 6 of 6; room about half (Room B's bed was named Room C on 24 December).
- Lying still: found 0 to 1 of 6 (called Empty).

**Mine, beside them:**
- **Empty:** 6 of 6 called empty (at least 5).
- **Walking:** found 12 of 12. Room 10 of 12; Room A is the weak room, and in S15 the room was the weakest stage.
  Far against near: primary 10 to 11 of 12, secondary about 10 of 12. Three classes 7 of 12; Room B is untested, and Room
  C's near classes mixed on 24 December.
- **Standing:** found 6 of 6; one or two may cross 0.05 and be called walking (4 of 28 windows did on 21 December). Named
  standing 4 of 6 (the cut is from another night). Room 4 of 6.
- **Sitting:** found 5 of 6 (pooling tonight's baseline can raise the line). Named sitting 4 of 6. Room 3 of 6: Room B's
  bed goes to Room C, and Room A is weak.
- **Lying:** found 1 of 6 (that one called sitting or standing); the other five called empty. Posture right 0 of 6 by
  construction.
- **Whole answer:** about 20 of 36: Empty 6, walking about 9, standing about 3, sitting about 2, lying 0.

## 9. Descriptive readings, fixed before data (no claim)

- **Shorter windows, "how soon":** each trial's answer from its first 30 s (0-30 s) and first 60 s (0-60 s). The lines
  are recomputed at those lengths from the same truly empty recordings (windows of that length, every 10 s from 30 s). The
  posture cut and the walking cut are unchanged.
- **The six Empty trials per 30 s window** (0-30, 30-60, 60-90 and 90-120 s): present or not, against the 30 s line.
- **The six lying trials:**
  - the breathing detector S1 of L2 (`det_window` in `2026-12-25_l_resting.py`, under .venv-ml, its fixed settings);
  - the long-average z of L3x (`2026-12-25_l3x_aftermath.py`'s form);
  - both against tonight's baseline and 24 December's truly empty recordings.

  Natural lying with the Wi-Fi off and a truly empty baseline on the same night was never recorded before.
- **The page's own answers** (the model installed on 22 December) on all 36 trials, from the sidecar, after the join.
- **The distance stage alone:** the same distance rules on the TRUE room's board for the 12 walking trials, after the
  join.

## 10. The bed test (registered, unchanged)

- It comes last and is recorded whole or not at all, at -69 dBm.
- It is read by its frozen script, `2026-12-24_dx_block.py`, with confirmed maps:
  - a T map holding the six DX steps;
  - a main map whose step "2" is tonight's baseline (the 23 December amendment: a night's own baseline is its step 2).
- It is not part of the blind scoring. It is read after the truth join.

## 11. Not done tonight

- No people count.
- No page model is trained.
- No frozen scorer is changed.

## Addendum of 26 December about 20:33 (before any recording of the night): the code is ready before the data

- The blind export, the ONE scorer and the truth join were written from this text and committed before the night,
  ahead of the plan, which allowed them after the session (6bf7af0):
  - `phase1/analysis/2026-12-26_blind_export.py`;
  - `phase1/analysis/2026-12-26_blind_scorer.py`;
  - `phase1/analysis/2026-12-26_blind_truth_join.py`.
- **The acceptance test of section 7: D1-D6 all reproduced** (`phase1/analysis/2026-12-26_blind_dryrun_output.txt`):
  - D1: the line -12.16 dB from 78 windows; sitting 6/6, lying 0/6, nulls 0/3.
  - D2: walking 8/8, standing 6/6, sitting 6/6.
  - D3: cuts 0.324 / 0.154 and 0.576 / 0.266; 14/18 and 5/6; 12/12 and 11/12.
  - D4: the house cut 0.2178.
  - D5: room 5/6 and 4/6.
  - D6: the export changes no number (largest difference 3.7e-16).
- **Frozen from old recordings by the procedures of section 5:**
  - STAND_CUT = 0.5157: midway between round 1's lowest standing, 0.6713, and its highest sitting, 0.3601.
  - HOUSE_CUT = 0.2178.
  - 24 December's part of the line is -12.16 dB; tonight's baseline is pooled in at scoring time.
- Nothing in section 5 changed.

## Clarification of 26 December about 20:39 (before any recording of the night)

- **The tester's list:** the join reads it exactly as the coordinator keeps it, without conversion:
  `{"seed", "trials": [{"trial", "half", "kind", "room", "mark"}]}`, with kind empty / walk / stand / sit / lie, room A /
  B / C, and mark 1 to 3 for walk and stand.
- **The tester's deviations** come as a second file, applied on top of the list with every change printed:
  - "done" replaces the line of that trial with what was really done;
  - "repeated" says the trial was recorded again.
- **A page restart:** if the page is restarted during the night, the night has more than one session file. The export
  reads all of them. For every plan_step, the trials and the given recordings alike, the last take across them counts.
  - A restarted page needs a new empty-house recording ("main 2") before its first blind trial. That recording is then
    the baseline that is pooled into LINE.
  - The bed test is read from the session file that holds its steps, with that file's own "main 2" as its step 2.
- **A counted trial the scorer cannot answer** is printed as NO ANSWER with its reason, and is counted wrong. It is never
  dropped.

## Amendment of 26 December about 20:50 (before any recording): the bed test's 1-minute check in two tiers, by the tester's choice only

- **Proposed** on 25 December and again on 26 December (about 20:10).
- **The reason:** the forecast for white at the bed-test spot is about -67 dBm, close to the sheet's -69 dBm limit. The
  tester is alone, and the Mac is offline during the night.
- **The tiers, fixed before data:**
  - **Tier 1:** white about 100/s, loss under 5 %, and a level of -69 dBm or stronger. The test runs as registered.
  - **Tier 2:** white between -69 and -80 dBm, with loss under 5 %. The test may run **only at the tester's own choice**,
    made before the night or at the check card on the night.
  - **Weaker than -80 dBm, or loss of 5 % or more:** move white 0.2 m along the wall and look again. If it still fails,
    put both back and skip, as before.
- The frozen script `2026-12-24_dx_block.py` and its pass rule are untouched.
- **How a tier-2 run is reported (fixed now):**
  - Every number carries white's level beside it: the median RSSI of DX_baseline, the script's descriptive item 4.
  - Every number is labelled "weak link".
  - A pass counts as a pass.
  - A miss is reported as a miss, together with the margin that S10's noise model
    (`phase1/analysis/2026-12-25_s10_output.txt`) says the weak link costs. The model is
    penalty(P) = 10 log10(1 + 10^((-69 - P)/10)) dB. The cost is penalty(P) minus penalty(-67), against the forecast's
    +7.5 to +10.8 dB lying excess. At -69, -72, -75, -78 and -80 dBm that is 0.9, 2.6, 4.8, 7.4 and 9.2 dB lost.
- No other rule changes.
- The sheet's check card says the two tiers in plain words (`docs/test_day_2026-12-26.md`, D-x).

## Correction of the sheet, same time (before any recording): deviations stay on the tester's list

- The sheet had asked for a deviation to be typed into the trial's note on the page. That would put the truth of that
  trial on the Mac.
- It now says: "write what you really did beside that line on your own list, never on the page".
- The page's note carries only neutral words: "redo", "loss redo" or "cell changed" (and "upstairs" on a nobody-home
  recording). Deviations reach the join only through the tester's deviations file (clarification above).

## Note of 26 December about 20:53 (before any recording): tier 2 of the bed test's check is chosen

- **When:** at 20:52:10 Amman time on 26 December (17:52:10 UTC), by the tester.
- **What was chosen:** 36 blind trials first, then the bed test if at least 50 minutes are left. The bed test may run with
  white down to -80 dBm if packet loss stays under 5 %.
- **So tier 2 of the amendment above is chosen before any recording.** Nothing else changes.

## Note of 27 December about 05:22 (before any recording): recorded on the morning of 27 December instead

- **Nothing was recorded on the night of 26 December.** The evidence is the inventory of 27 December 05:21:
  - there is no session file of that night in phase1/data;
  - there is no board-check log of tools/session.sh after 24 December;
  - no project file changed after this document's note of 20:53.
- **The session is recorded on the morning of 27 December instead.** Unchanged:
  - every rule, constant, window, endpoint and prediction above;
  - the sheet and its guide cards;
  - the tester's list;
  - the choice of 26 December 20:52 (tier 2 of the bed test's check).
- **Where a morning session touches the text, stated as it is (no rule changed):**
  - **"Tonight" in the sheet and on the cards** means this session. The stop cards' "time since tonight's first recording"
    counts from the session's first recording, as before.
  - **The pooled line (5.2)** uses the session's own baseline ("main 2", recorded that morning) together with 24
    December's four truly empty recordings, which were recorded at night. Daytime sounds and movement outside the house,
    or people elsewhere in the building, reach the line only through the morning baseline and the six nobody-home
    trials. If anyone besides the tester is in the building during a recording, that departs from the sheet ("you
    alone"). The tester notes it on their own list, and it is reported. No rule changes.
  - **File names:** the session's files will carry the stamp 2026-12-27_HHMMSS, while the export folder and the answers
    file keep the plan's date (blind_2026-12-26, 2026-12-26_blind_answers.json). These are names only: the export takes
    the session file paths as arguments.

## Amendment of 27 December about 06:22 (before any recording): the trial order is on the cards

- **Why:** the tester should not need the sheet, the Word file or the phone during the trials. So each numbered person
  trial's line is shown on its own card.
- **The order:** drawn outside the Mac by the coordinator, with an operating-system seed (941555118871345251),
  `make_list.py` in the project files, and no hand editing.
  - It reached the Mac at about 06:22 on 27 December.
  - It is stored unchanged as the join's list, `phase1/analysis/2026-12-26_blind_list.json` (sha256 e0993ff21c18af31...),
    in this same commit, before any recording.
  - It agrees with the coordinator's text list on all 36 trials and with the design: 3 Empty, 6 walking (near is mark 1
    in half 1 and mark 2 in half 2, far is mark 3), 3 standing, 3 sitting and 3 lying per half; the nobody-home trials are
    2, 11, 12, 21, 26 and 31.
- **What is given up:** the list is no longer held by the tester alone. From now on the Mac holds the order (the sheet,
  the guide list and the list file). So a bug fix after the data would be made with the truth on the Mac.
- **What stays:**
  - The export, the scorer, the join and their acceptance test were committed before the order reached the Mac (6bf7af0
    and 62affe9). Their sha256 now:
    - `2026-12-26_blind_export.py` f6e6d64eee436b66...
    - `2026-12-26_blind_scorer.py` 0bdc58324f691092...
    - `2026-12-26_blind_truth_join.py` 29f2cd6a120f0af6...
    - `2026-12-26_blind_dryrun_output.txt` ba2b19b810e0bd24...
  - Constants: STAND_CUT 0.5157, HOUSE_CUT 0.2178, and 24 December's part of the line, -12.16 dB. Nothing in them
    changes.
  - The page stores no place, activity, mark or truth for a numbered trial.
  - The export strips everything but the CSI packets, under random serial numbers.
  - The answers are committed before the join.
  - I do not consult the order while I export and score.
  - Any fix after the data is reported with both versions' answers, as registered (section 2).
- **The cards:**
  - Each of the 30 person cards reads "Blind trial N of 36: <line>".
  - The six nobody-home cards are unchanged.
  - Every recording field is exactly as tested: Blind test, no place, activity or mark, 2 min, 30 s, plan_step BT_NN.
  - The note "blind: truth on the tester's list" is kept unchanged. It is only a tag now.
  - No page code changed. The page's own grey start line on a person card still says "go to the place on that line
    of your list ... it stays on your list"; the card's heading gives the line.
- **Deviations:** the tester has no list to write on now.
  - The sheet says: "If you did something other than the card says, write what you really did in the page's Notes
    ("Notes and events", Add note) with the trial's number, after the trial. Never a truth click, never a room button."
  - After the answers are committed, I collect those notes into the deviations file and print every change. The
    coordinator confirms them with the tester.

## Amendment of 27 December about 08:12 (before any recording): the test becomes a Room A test on yellow alone

- **Why:** the start checks of 07:51 to 07:54 heard orange and white 25 to 31 dB under 24 December's levels (-84 to
  -90 dBm against -63 and -59), losing 7 to 99.5 % of their packets; yellow was normal. At 07:55 to
  07:57 the tester found both boards' flat antennas cut. Blind tests of which room already exist, so the test keeps to
  posture and distance in one room. Decided at about 08:10: a Room A test on yellow alone, the design below.
- **Nothing recorded before this:** the page the user opened at 07:59:40 holds no recorded step (checked 08:03); that
  session file is not used. The test's recordings start on a new page, after this commit.
- **Set-up facts:** orange and white are off the air (cells out) for the whole session. Yellow stays on Room A's door
  with its antenna as on 24 December. Pink and the Mac stay at their marked spot. The page is started past its failed
  start check (two boards not heard).
- **Design (the coordinator's):**
  - Given to the system, as registered: main 2 (empty house, 600 s, 90 s delay) and SW_A (the Room A set-up walk, mark
    A3).
  - 28 blind trials of 2 min, 30 s delay, in four rounds of seven. Each round holds each situation once, in random
    order: nobody home (90 s delay, truth Empty), side steps on A1, on A2, on A3, standing still on A2, sitting on the
    bed, lying on the bed on the back. Totals: Empty 4; walking 12 (very close 4 on A1, close 4 on A2, far 4 on A3);
    standing 4; sitting 4; lying 4.
  - The order was drawn outside the Mac at 08:07 from an operating-system seed, with no hand editing. The Mac knows only
    the nobody-home positions now: trials 3, 14, 19 and 22. The full order reaches the Mac after this commit.
  - Cards BT_01 to BT_28 read "Blind trial N of 28: <line>". A break after BT_14. After BT_21 a card: "Round 4 is the
    last round. If time or the cell is short you may stop here; the test counts as it is." A stop point after BT_28.
- **Stop rule:** the tester may stop after any complete round and decides without seeing any result. Every recorded
  trial that passes the counting rule is scored.
- **Counting rule:** a trial counts when its last take ran at least 119 s with yellow at most 10 % loss. One redo; a redo
  replaces the first take. Orange and white are not checked. Only yellow's packet lines are exported.
- **Rules:** registered rules 5.1 to 5.5 with yellow alone, the window 30 to 100 s:
  - walking if yellow's fast level is above 0.05;
  - otherwise present if yellow's projection value (dB of m) is above the LINE. The LINE is the registered line's form,
    the highest 70 s window (every 10 s from 30 s) of yellow's values over 24 December's four truly empty recordings
    (-12.16 dB from 78 windows) pooled with this session's main 2;
  - standing if yellow's r is above STAND_CUT 0.5157, otherwise sitting. Never lying;
  - distance for walking trials, as registered for Room A (its own board is yellow). PRIMARY: three classes from SW_A's
    moving sub-windows (very close above the 84.4th percentile, far below the 37.5th; far against near from the 37.5th;
    the house cut if fewer than 10). SECONDARY: far against near by HOUSE_CUT 0.2178;
  - a walking trial that is not called walking gets no distance answer and counts wrong for distance;
  - NO ANSWER counts wrong. The room is not answered: with one board every present answer names Room A.
- **The one change in the statistic:** the frozen proj_r's formula for yellow, on yellow's own 4 Hz blocks (at least
  40) instead of the blocks all three boards share. The frozen code takes each board's value on its own; only the block
  times were shared.
- **Code (frozen files untouched):**
  - `phase1/analysis/2026-12-27_roomA_scorer.py` (sha256 48e778569191962f...) imports the frozen scorer unchanged
    (0bdc58324f691092...).
  - `phase1/analysis/2026-12-27_roomA_export.py` (sha256 c83fd175879b51fd...) imports the frozen export unchanged
    (f6e6d64eee436b66...) and replaces two pieces: the counting rule, and yellow's lines only.
  - The Room A join (the endpoints below) is written after the session, before its recordings are opened.
- **Acceptance on old recordings** (`2026-12-27_roomA_dryrun_output.txt`, sha256 01e57ae8361f4d6b...), all reproduced:
  - A1: the line -12.16 dB from 78 windows. 21 December, Room A, above it: sitting 1 of 2, lying 0 of 2, nulls 0 of 3.
  - A2: 21 December, Room A, 30 to 100 s: walking 2 of 2; standing 3 of 4 (one called walking); sitting 1 of 2 (the
    other called empty); lying called empty 2 of 2.
  - A3: Room A set-up walk cuts 0.324 / 0.154 (99 moving sub-windows of 24 December's long walk). Room A's 12 distance
    steps: far against near 12 of 12, three classes 12 of 12, as the distance stage alone.
  - A4: HOUSE_CUT 0.2178.
  - A5, descriptive: walking seen by yellow alone on 24 December's distance steps: A1 4 of 4, A2 4 of 4, A3 2 of 4;
    Room B 5 of 6; Room C 0 of 12.
- **Endpoints:** with exact 95 % intervals; trials not counted are listed and left out of the denominators.
  - Empty called empty, of 4.
  - Person found: walking of 12, standing of 4, sitting of 4, lying of 4.
  - Posture label: truth against answer.
  - Walking: three classes right (primary), far against near (primary and secondary).
  - Whole answer: Empty right; walking = called walking and its distance right (two forms: far against near, three
    classes); standing and sitting = the posture right; lying never right.
- **Not tested:** which room; Rooms B and C; the people count. The bed test is left out: its frozen script reads white
  only, and white is off the air.
- **Predictions, before any recording.**
  - The coordinator's: Empty 4 of 4 called empty (at least 3). Walking called walking 9 to 11 of 12 (A1 and A2 nearly
    always, A3 about half). Standing found 4 of 4, named standing 3. Sitting found 2 of 4 (1 to 3). Lying found 0 or 1
    of 4. Distance: three classes right in 6 to 8 of 12, far against near 9 or 10 of 12.
  - Mine, from the numbers above:
    - Empty 4 of 4 called empty. 21 December's nulls stayed under the line; pooling this session's baseline can only
      raise it.
    - Walking called walking 10 of 12: A1 4, A2 4, A3 2 (two of 24 December's four A3 walks fell under 0.05).
    - Distance: three classes right 9 to 10 of 12; far against near 10 of 12, primary and secondary. The missed A3
      walks count wrong; today's cuts come from today's SW_A.
    - Standing found 4 of 4, named standing 3.
    - Sitting found 2 of 4, named sitting when found.
    - Lying found 0 of 4.
    - Whole answer about 18 of 28: Empty 4, walking 9, standing 3, sitting 2, lying 0.

## Note of 27 December about 08:16 (before any recording): the Room A order reached the Mac at 08:14, after 00fc54e

- **The order:** drawn outside the Mac by the coordinator at 08:07, with an operating-system seed (9677799476723891981)
  and no hand editing. It reached the Mac at 08:14, after the scorer, the export and the
  amendment above were committed (00fc54e, 08:12).
- **Stored unchanged** as the join's list, `phase1/analysis/2026-12-27_roomA_list.json` (sha256 e21022ded57e4f82...).
  - It agrees with the coordinator's text list on all 28 trials and with the design: each round holds each of the seven
    situations once; the nobody-home trials are 3, 14, 19 and 22; totals: Empty 4, walking 12 (4 on each of A1, A2,
    A3), standing 4, sitting 4, lying 4.
- **The cards:** the sheet `docs/test_day_2026-12-27.md` and its guide list `phase1/plans/2026-12-27_sheet_steps.json`,
  made by `phase1/session/guide_plan.py 2026-12-27`. The page's guide picks it as the newest list.
  - The 30 recording cards (main 2, SW_A, BT_01 to BT_28) carry exactly the recording fields of the tested 26 December
    cards of their kind, checked field by field: kind, truth, record length, delay, note, place, activity, people,
    mark, the empty flag, the timed cues and the page text.
  - Each person card reads "Blind trial N of 28: <line>", with no place, activity, mark or truth. The four nobody-home
    cards have a 90 s delay and "Truth: Empty".
  - Stop points after BT_14 (the break), after BT_21 (the round-4 card) and after BT_28.
  - No page code changed.
- **The sheet adds:**
  - orange and white with cells out, and a fresh cell in yellow;
  - the start check's "TX1 and TX2 not heard" is expected (press Enter);
  - only yellow's loss counts for the redo rule, and "no data from TX1, TX2" after a step is expected.
- **What the Mac holds now:** the order (sheet, guide list, list file), as in the amendment of 06:22. The Room A scorer
  and export were committed before it arrived: sha256 48e778569191962f... and c83fd175879b51fd....
