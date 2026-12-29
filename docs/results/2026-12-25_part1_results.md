# Part 1 of 24 December: results (plan T's frozen readings, its two descriptive readings, and the dig S8-S9)

**Written 2026-12-25.**

**What is registered and what is exploratory:**
- **Plan T's one pass mark (DM (a)) is registered.** It was frozen as code before the recording (plan T, approved
  24 December 18:29).
- **Plan T's other readings** are exploratory, as the plan says, and so are its two descriptive readings (1e92f67,
  e8ae5f9).
- **The dig (S8-S12)** is exploratory and post hoc for this night. Each part's plan was committed before its numbers:
  1bf7236 and a4ac0d9; 558549a, 4050bbb and e9e0e64; 23691cf; f340495; 8feaf0c.
- Anything chosen after seeing tonight's data needs another night to confirm it, and is marked POST HOC.

**Files:**
- scorer outputs: `phase1/data/2026-12-24_205425_result_T*.txt` (a88779b);
- S8 outputs: `phase1/analysis/2026-12-25_s8*_output.txt` (029f03d);
- S9 outputs: `phase1/analysis/2026-12-25_s9_*_output.txt` (11b03ec);
- S10-S15 outputs: `phase1/analysis/2026-12-25_s1[0-5]_output.txt` (5505c57, 7c53451, 7ccaa42).

## 1. The recording

- **Session `2026-12-24_205425`.** The baseline started at 21:27 and the last step ended at 00:16. The page's step guide
  was used. The user stopped after Part 1.
- **40 recordings, all full length, in the sheet's order:**
  - main step 2 (10-minute baseline, nobody home);
  - DM rounds 1-4 (30 steps) with DM_E1 and DM_E2;
  - DW (4 walks);
  - PM_sit, PM_lie and PM_E (Room B, since W0 passed).
- **Step map:** every plan T step agrees with the recording's `plan_step` (39 of 39). Main step 2 is the baseline.
- **No redo, no skipped step, no note on any DM step.** One pause of 37 minutes inside round 4 (22:51-23:29).
- **Radios:** by the Mac's own log, Wi-Fi was off from 21:04 and Bluetooth off from 21:13, both until 00:19.
  - Packet loss per step was at most 3.4 % on any link (median 0.5-0.9 %).
  - The page's 3 s interference flags (10-12 % in short bursts) did not add up to any lossy step.
- **Timed sounds:** all 66 played within 4 ms of the plan.
- **Typed measurements:** the marks are still there, and the rows are "in front of all rooms' bed end". Room B's bed
  distance and mattress height were left blank.
- **Link levels:**
  - white -59 dBm and yellow -51/-52 dBm in every step (W0 passed: 0.0 dB at both DM Empty tests);
  - **orange moved with Room C's door: -62 to -81 dBm**.
- **Not recorded:** Parts 2 and 3 and D-x. They wait for a later night (section 7).

## 2. Plan T's frozen readings

| Reading | Result | Prediction (before the data) |
|---|---|---|
| **DM (a), the pass mark** | **PASSES.** Room A rho -0.95, p 0.0002; Room C rho -0.77, p 0.0044 (12 steps each). Room B (exploratory) -0.84, p 0.034 | power 77-98 % |
| DM (b) three classes, leave one round out | 21/30 = 0.70 (binomial p < 0.0001): A 12/12, C 7/12, B 2/6 | 0.61-0.75 |
| DM (c) across nights (descriptive) | 14/30 = 0.47 (p 0.09) | (0.56-0.72, written before the switch to side steps) |
| DM (d) F_p | follows the fast level (rho +0.95) and is no better: (a) A -0.95, C -0.71; (b) 19/30 | rho at least 0.7, no better |
| DH still minute noticed | J1b-z 6/6, V1 6/6 | (b) decides whether the answer can be kept |
| DH still minute's own class | 3/6 (chance 2) | at chance |
| DH F_p when still | drops in 6/6 | drops |
| DW long vs short, by duration | AUC 0.70; 6 of 12 long walks gave no duration (5 in Room A) | at least 0.8 |
| DW walked distance | median error 0.40 m (26 %) over 16 walks; long vs short AUC 0.77 | 30-50 % |
| DW direction | fast trend 12/23 (chance); F_s 16/24 (p 0.076); tracker 7/16 | 15-18 of 24 |
| PM sitting, own board (white) | cues 18/18 against controls 7/18 (Fisher p 0.0001); every kind 3/3 | watch and scratch face at most 1/3; controls at most 0.15 |
| PM lying | own board 10/18 against 4/18 (p 0.043); any link 17/18 against 7/18 (p 0.0005) | only the half turn; at most 0.25 |
| PM empty windows | 5.2 % of 8 s windows above the line on any link (23 per hour) | (not predicted) |

**The two descriptive readings:**
- **Set-up walk classes (1e92f67):** rounds 1-3 balanced 0.78 (A 9/9, C 5/9); round 4 5/6.
- **CM2 (e8ae5f9): "the lead held".**
  - CM2's empty spread is narrower on orange and yellow (not white).
  - Sitting: 3/3 chunks above every nobody-home chunk, plain and CM2.
  - Held-out false alarms: plain 2, CM2 1.
  - Only 6 nobody-home chunks, from 2 recordings.

**The per-mark forecast (ff4ebce), S9.0.** Drops in dB of m:

| Room | Tonight, mark 1->2 / 2->3 | Forecast |
|---|---|---|
| A | +2.1 / +7.6 | +14.6 / +10.2 |
| B | +0.6 / +2.9 | +10.2 / +9.3 |
| C | +1.0 / +7.0 | +11.8 / +8.1 |

- The level falls from mark 1 to mark 3 in every room.
- The near drop is 10-12 dB smaller than the model's, as predicted (the statistic saturates near the board).
- The far drop is within the model's error in Rooms A and C, but 6.4 dB under it in Room B.
- Room B's order broke in one of its two rounds, as allowed for. Room C's broke in round 3.

## 3. The dig (exploratory)

### 3.1 The whole output flow (S8a)

The flow, end to end, with tonight's baseline: V1 decides present, then moving if the best fast statistic is above 0.05,
then the strongest board's room, then the distance class (leaving one round out). Still minutes carry the last answer.
Every window is written in the user's format in `phase1/analysis/2026-12-25_s8a_windows_L{10,30,60}.tsv`.

| Group | 60 s windows, full answer right | 10 s windows |
|---|---|---|
| DM rounds 1-3 ("Room A · moving · close") | 15/24 (room 22/24, class 15/22) | 70/144 |
| Round 4, moving minute | 5/6 | 29/36 |
| Round 4, still minute ("Room A · still · close (carried)") | 5/6 | 14/36 |
| Empty tests called empty | 6/6 (J1b-z also 0) | 36/36 |
| PM sitting / lying called present | 6/6 / 6/6, but no room: nothing to carry | 22/36 / 14/36 |

- **The first stage that failed, at 60 s:**
  - rounds 1-3: distance 7, room 2 (A3 and B1 named Room C);
  - round 4: room 1 (A3, carried into its still minute).
- **At 10 s, rounds 1-3:** distance 52, room 18, activity 4.
- **The still minute is noticed:** V1 32/36 (10 s), 12/12 (30 s), 6/6 (60 s); J1b-z 36/36 at 10 s.

### 3.2 Distance (S8b, S9.5, S9.1, S9.8)

**Separation per room** (the gap between neighbouring marks, divided by the within-mark SD):
- Room A: 6.4 and 12.4 SD; all 12 steps apart; continuous error 0.00 m median.
- Room B: 0.5 and 1.8 SD.
- Room C: 0.5 and 2.4 SD.

**The ways tried:**

| Method | Three classes right |
|---|---|
| Per room, leave one round out (plan T's DM (b)) | 21/30 |
| One house-wide set, leave one round out | 21/30 |
| Fitted on two rooms, scored on the third | 19/30 |
| 21 Dec's circles on tonight / tonight on 21 Dec's circles | 14/30 / 6/9 |
| Set-up walk of the other room (A->C, C->A) | 7/12, 6/12 |
| The three boards together (nearest centroid) | 19/30 |
| **Each night's own tertiles (no labels; assumes equal shares of the three marks)** | **24/30** (A 12/12, B 4/6, C 8/12); 21 Dec 7/9 |
| Window length 5 / 10 / 20 / 45 s | 0.64 / 0.68 / 0.70 / 0.70 (Room A 0.85 -> 1.00 from 20 s) |
| Continuous estimate (monotone fit) | median error 0.20 m, mean 0.41 m (a constant guess 1.07 m) |

- **Room C.** Its level follows orange's level downwards within each mark (pooled Spearman -0.69).
  - The planned noise-floor correction makes it worse (rho -0.44).
  - A direct-path correction (POST HOC) helps a little: 8/12 instead of 7/12.
  - The echo feature F2 (POST HOC) fails its fair tests and is dropped:
    - 21 Dec's Room B stays out of order;
    - Room A drops to 10/12;
    - portability gets worse (across rooms 11/30, one house-wide set 12/30).
  - Orange's packet noise rises 8.5 dB from -63 to -78 dBm, exactly as the noise model predicts, yet its level rises.
    So the door changes the echo too (the antenna's direction), and no correction from the level alone fixes it.
- **Room B.** B1 and B2 swap between its only two rounds, with the person-to-pink leg as the per-mark forecast warned.

### 3.3 Room naming (S8f, S9.10)

- **A walker,** windows called walking:
  - strongest board 0.86 at 10 s (A 0.77, B 0.78, C 1.00) and 27/30 at 60 s;
  - rule H's ranks 0.90 and 27/30;
  - DW 24/26 and 25/26.
- **A resting person without a walk first** (85 s windows):
  - 21 Dec sitting 5/6 (both rules), standing 4/6 and 3/6, lying 2/6 and 3/6.
  - Tonight's Room B bed is named **Room C** by every rule (orange's room).

### 3.4 Natural movements and a resting person (S8d, S9.2, S9.3, S9.9)

- **The slow statistic carries the cue response.** Sitting: +5 to +15 dB of m above the line on orange and white.
  Lying: orange +5 to +12, white -4 to +6.5.
- **Orange, not white, sees the person on Room B's bed best:**
  - by +5.4 dB lying and +1.9 dB sitting (slow statistic, POST HOC);
  - computed consistently (S10 part 0), the model's frame expected -1.8 to +0.5 dB lying and -6.2 to -4.6 dB sitting,
    so it misses by 5-8 dB (its own error is about 3.7 dB per difference);
  - S9.2's first figure, about 18 dB, mixed the model's anchor level with tonight's level and is withdrawn.
  - This is the first own-data support for D-x's idea: a board near the bed's head, outside the room. But D-x's number
    waits for the tape.
- **Ringing:**
  - Windows are computed from their own packets only.
  - Walking out before an Empty test left 0 of 84-129 later windows above the line.
  - The cue response is back by +6 to +7 s on orange.
  - So the control windows (+10..+18 s) do count as "between movements" for orange. But 21 Dec's uncued still lying
    showed 0 of 42 windows above any line. The visibility after a cue is most likely settling.
- **Lines set on unscored empty recordings** (any board; z on each night's own scale):
  - 3.0 for 10 false windows per hour, 4.0 for 3/h, 4.2 for 1/h (extrapolated), 4.8 for 0.3/h (extrapolated);
  - held-out empty: 0/44 above any of them.
- **Cued movements above the 1/h line:** sitting 1.00, lying 0.89 (orange alone 0.89, white alone 0.33).
- **Large movements** (sitting down, lying down, getting up) reach s = 75-87, 15-20 times the lines.

**P(found within T), lying, any board, 1/h line, gaps between movements invisible:**

| One movement every | 5 min | 10 min | 20 min | 30 min |
|---|---|---|---|---|
| 20 s, 1 min | 1.00 | 1.00 | 1.00 | 1.00 |
| 2 min | 0.99 | 1.00 | 1.00 | 1.00 |
| 5 min | 0.89 | 0.99 | 1.00 | 1.00 |
| 10 min | 0.44 | 0.89 | 0.99 | 1.00 |
| 20 min | 0.22 | 0.44 | 0.89 | 0.94 |

- That line implies about 6 false windows per night at one decision every 10 s. At the 0.3/h line (about 2 per night),
  with one movement every 10 min: 0.36 / 0.72 / 0.92 / 0.98.
- The movement intervals on the axis come from published sleep and desk studies. They are other people's measurements
  with other sensors, so they only anchor the axis:
  - movements of any size in sleep: about 11 per hour;
  - large movements in sleep: 6.8 per hour;
  - a desk sitter's posture shifts: one every 5 minutes.

### 3.5 A weak direct path (S10, POST HOC)

- **In Room C, the level at a fixed mark rose as orange weakened,** by 0.4-0.9 dB per dB down to -78 dBm.
  - That is more than the direct path alone explains (the pure reading predicts 0.2-0.4 dB per dB there).
  - The absolute echo F2 itself rose by 0.2-0.95 dB per dB. The door that weakens orange's direct path also turns its
    antenna into Room C.
- **Detection was never at risk:** every Room C step stood 76-1,489 robust spreads above the empty recording with the
  same orange level.
- **Packet loss does not grow as orange weakens:** median 0.6 % at -76 to -82 dBm; the weakest step, -81 dBm, lost
  0.6 %.
  - The -69 dBm limit in the P3 and D-x checks comes from the noise model, not from loss.
- **The lying result is the movements, not orange's state:**
  - 21 December's still lying sat about 31 dB under orange's line;
  - orange's change of state is worth about +3 dB;
  - white, in the same state on both nights, shows the same contrast between still and cued.
- **21 December's standing rounds** give no test: the RSSI changed by at most 3 dB.

### 3.6 Far against near (S11, POST HOC)

| Test | Right (balanced) |
|---|---|
| Plan T's three-class output, at the 2.5 m border | 29/30 (far 10/10, near 19/20) |
| Across rooms | 28/30 (0.95) |
| One house-wide cut, leave one round out | 29/30 (0.97) |
| Across nights: 21 Dec -> tonight / tonight -> 21 Dec | 23-25/30 (0.82-0.88) / 8-9/9 |
| Set-up walk, own room / other room | 23/24 / 20/24 |
| Each night's own percentiles | 30/30 and 9/9 |
| Window length 5 / 10 / 20 / 45 s | balanced 0.91 / 0.93 / 0.94 / 0.95 |
| CSI-Bench homes held out / own percentiles | 0.62 / 0.70 (a 2.5 against 3.5 m border) |

- Where the border was fitted on labelled whole steps, every error is a near step named far. There are two exceptions:
  - Room A's set-up walk used in Room C named two far steps near: DM2_C3 (0.161) and DM3_C3 (0.169), both above
    that walk's cut of 0.154;
  - shorter windows named a few far windows near: 6/90 at 5 s, 2/40 at 10 s, 1/20 at 20 s.

### 3.7 Large movements and a high line (S12, POST HOC)

- **The high line** is twice the highest window over every nobody-home minute of the four nights: 39 minutes, line
  9.8.
  - Zero false windows over 39 minutes is measured. That bounds the rate below 4.6 per hour, no lower.
- **Above it:** all 6 known large movements (s 20-87) and 13 of 36 cued small ones.
- **At the published rate of large movements in sleep** (6.8 per hour), a sleeper is found within 20 minutes with 0.90,
  and within 30 minutes with 0.97, if their large movements are as large as these. At 3.4 per hour: 0.68 and 0.82.
- **To confirm lower rates:** 1 per hour needs 3 empty hours with no crossing; 0.3 per hour needs 10. Block N's frozen
  analysis reads 50 s windows, so it would need a dated addition.

### 3.8 Near the board (S14, POST HOC)

**Why very close and close blur.**
- The scaled series' correlation falls equally slowly at every mark (rho2/rho1 0.94-0.97). So the movement's own
  correlation is not a ceiling.
- The level itself (RSSI) does not split the near marks either:
  - its lag-1 is equal at marks 1 and 2 in every room (A 0.735 / 0.725, B 0.856 / 0.848, C 0.909 / 0.823);
  - its SD grows from mark 2 to mark 1 by only -0.6 / +0.7 / +3.1 dB.
- The scaling hypothesis (M2) predicted about +10 dB and a lag-1 far apart, so M2 is not supported at that size.
  The echo itself seems to stop growing near a door-mounted antenna.
- In Room A the level's fluctuation at A1 also shows on white's link, so it is the body by the hallway door, not
  yellow's door shaking.

**The level as a near-distance estimator** (L1 on the RSSI, L2 on a rebuilt fine level) does not help by the fixed mark:
- 21-22/30 three classes, with Room A down from 12 to 7-8;
- 2 spreads between very close and close only in Room C.
- Room C improves (10/12), a post hoc lead.
- The RSSI's whole-dB steps are too coarse for a strong link: about 0.1-0.25 dB would be needed, which the firmware
  does not log.

### 3.9 The whole chain with near/far distance (S15, POST HOC)

- At 60 s the full answer ("Room A · moving · far") is right in **21/24** one-minute windows of rounds 1-3. With three
  classes it was 15/24.
  - Round 4: 5/6 moving, 5/6 still (carried).
  - Empty: 6/6.
- The room is then the weakest stage: DM1_A3 and DM2_B1 named Room C; one distance error (DM1_C2 named far).
- At 30 s: 40/48. At 10 s: 108-111/144.

### 3.10 The body is not a point (S16, a model only, POST HOC)

**The two steps** (mark 1 to 2 / mark 2 to 3, dB) by each law in the per-mark forecast's own geometry, with no number
fitted to tonight:

| Room | Point (old) | Pole | Plate | Data |
|---|---|---|---|---|
| A | +14.6 / +10.2 | +10.2 / +7.5 | +5.7 / +4.8 | +2.1 / +7.6 |
| B | +10.2 / +9.3 | +5.7 / +6.6 | +1.1 / +3.9 | +0.6 / +2.9 |
| C | +11.8 / +8.1 | +7.2 / +5.5 | +2.4 / +2.9 | +1.0 / +7.0 |

- **The second step fits the pole law** within the model's error in Rooms A and C (-0.1 and -1.5 dB off).
- **The first step fits the plate law** (2.4 to 3.6 dB off in A and C, 0.5 dB in B), and the pole law misses it by 5-8
  dB. (Withdrawn as the explanation by the finite-pole addendum below: a round body does not act as a plate.) At 0.5 m the first Fresnel radius is 0.23 m, narrower than a body, so a near body reflects like a plate. Its echo
  grows only a few dB from mark 2. That explains the "saturation" without fitting.
- **In the other forecasts,** the pole law changes D-x over block D to +7.0 dB lying (+9.6 with the point law), before
  the noise term. Block D over normal barely changes (+13.8 against +14.4).
- **Orange's antenna:**
  - on the frame's head piece at 1.9 m, the mirror height on a standing body is 1.81 / 1.67 / 1.55 m at C1 / C2 / C3,
    above the head at C1 and above any sitting or lying person;
  - on the frame's side piece at chest height (1.0-1.2 m) it stays on the trunk at every mark (0.92-1.17 m) and on a
    sitting person.
  - Both spots are on the fixed frame.
  - The model cannot pin today's antenna heights from the mirror height alone. Any height below about 1.7 m puts the
    mirror point on a standing body.
- **The finite pole** (addendum 25dfeb3: the pole law times the Fresnel integral along a 1.7 m body; nothing fitted):
  - Tonight's flat first step is what the model gives for antennas at about 1.9-2.05 m, above head height: for
    example Room A +1.7 / +5.2 at 2.05 m, Room B -0.0 / +5.3 at 1.9 m.
  - At chest height it gives +10 to +11 dB (A) for the first step.
  - This agrees with the coordinator's physical-optics check: a round body does not act as a plate, and the plate
    line above is withdrawn as the explanation.
  - So either the antennas sit high on the doors, which the tape decides, or the flat first step stays unexplained.
  - The prediction is written in plan T: lowering an antenna to chest height should open the first step by 6-9 dB.

### 3.11 The lines of other nights (S8e)

The V1 lines of 20 and 21 December, 71-98 hours old, gave 0 false alarms in tonight's 16 nobody-home 50 s windows. They
found every DM step, every still minute, every DW window, sitting 7/7 and lying 6/7, the same as tonight's own line.

## 4. What it means

1. **Distance while moving is readable in our house when the board is steady (Room A: perfect).** The registered test
   passes in Rooms A and C.
   - Three classes: 0.70 by the registered method, 0.80 with each night's own tertiles.
   - It does not carry across nights or rooms without calibration (0.47 and 0.63).
   - It needs a stable antenna: Room C's door moved orange by up to 19 dB, and its classes blurred.
2. **The whole flow gives the full answer, "Room A · moving · close", in 15 of 24 one-minute windows.**
   - The still minute after it keeps the answer in 5 of 6.
   - The empty house was never named.
   - Distance is the weakest stage; the room comes next.
3. **A resting person is found by their movements, not by their stillness.**
   - Small movements while sitting (all) and lying (nine in ten) stand above a line set for about one false window per
     hour.
   - A lying person who does not move is not seen (0 of 42 windows).
   - With one movement every 5-10 minutes, the person is found within 10-20 minutes with 0.9-0.99, if the extrapolated
     line holds.
4. **Which board sees a bed matters more than which room it belongs to.** Orange, by Room C's door, sees Room B's bed
   better than Room B's own board. That is good for finding the person and bad for naming the room.
5. **Far against near carries in our house:** 0.95-1.00 across rooms, nights and without labels. Where the border was
   fitted on labelled steps, every error was a near step named far; the exception is Room A's set-up walk used in Room
   C (two far steps named near). In public homes it is weaker (0.62-0.70) at a narrower border.
6. **A sleeper's large movements stand far above a line no empty minute crossed.** At published rates the sleeper is
   found within 20-30 minutes with 0.9 or more. The false-alarm side rests on 39 empty minutes, and more are needed.
7. **A weak direct path did not hurt and may help.** Loss stayed low down to -81 dBm, and Room C's echo grew as orange's
   direct path weakened. P3 is the planned test.
8. **The whole answer with two distance classes** is right in 21 of 24 one-minute windows. With three classes it is
   15 of 24.
9. **Very close against close stays out of reach with this hardware.** The echo stops growing near the door-mounted
   antennas, and the RSSI is too coarse to carry the rest (S14).
10. **Nothing improved** over the planned methods:
   - rule H over the strongest board;
   - set-up-walk cuts over leave-one-round-out levels;
   - a house-wide set over per-room levels;
   - three boards over one;
   - F2 or the odds form over the fast level (the odds form helps Room C only post hoc, and fails Room B and 21 Dec).

## 5. Scoreboard (addition to the five questions, A1 of 2026-12-22)

| Question | Before (our own data) | Tonight's own data |
|---|---|---|
| 1. Is it empty? | 0 false alarms in 24 windows (J1b-z) | 0 false alarms at 10/30/60 s; lines 3-4 days old still hold (0/16) |
| 2. Which room? (walking) | 0.73-0.87 | 0.86-0.90 (rule H the same) |
| 2b. Which room? (resting, no walk) | standing 0.77, sitting 0.33, lying 0.25 | sitting 5/6 (21 Dec, 85 s); lying no; Room B's bed named Room C |
| 3. Walking or not | 0.94 | side steps called moving 140/144 (10 s); walks with pauses mostly "still" at 60 s |
| 4. Other postures | sitting 0-6/12, lying 0/12 | **moving while resting: sitting 1.00, lying 0.89 per small movement at a ~1/h line; still lying: still not seen** |
| 5. More than one person | built scenes only | not tested tonight |
| Distance (the user's three classes) | ordering in A and C (21 Dec) | **registered pass (A, C); 0.70 (0.80 with each night's tertiles); Room A 12/12; continuous median error 0.20 m** |
| Distance, far against near | not answered | **29/30; across rooms 0.95, one house-wide cut 0.97, across nights 0.82-1.00, own percentiles 1.00; CSI-Bench 0.62-0.70** |
| A resting person, how fast | not answered | **found by movements: about 1 per hour line (extrapolated) 0.89-1.00 per small movement; a high line (no crossing in 39 empty minutes) crossed by every large movement; sleeper within 20-30 min with 0.9+ at published rates** |
| The whole answer, near / far | not measured | **21/24 one-minute answers right** (three classes 15/24); the room is then the weakest stage |

**Still open:**
- a still, lying person;
- the number of people;
- the second place;
- naming the room of a resting person;
- distance across nights without calibration;
- Room C's antenna mounting.

## 6. Recommendation on the antennas (open since 22 December)

- **Move orange's antenna off Room C's door,** onto the door frame's SIDE piece on the hallway side at chest height (about
  1.0-1.2 m), still outside the room. This replaces the head piece recommended earlier: by S16's pole model, at 1.9 m the
  mirror point rises above a very close standing person's head and above any sitting or lying person.
  - Its level jumped at Room C door uses only (median 5 dB, up to 19 dB), and Room C's distance classes blurred.
  - I am fairly sure the move removes the jumps. I am less sure about sensitivity: a mount on the wall beside the door
    sends the leg into the room through 10 dB of wall instead of 3 dB of door. A spot on the frame at the doorway
    avoids most of that (the model's walls are in plan view and cannot tell the head piece from the side piece).
  - On the jamb, take the side away from where the open door would cover the antenna.
- **Keep white and yellow as they are.** On their doors they did not move by more than 1 dB over 14 visits, and Room
  A's distance reading was perfect.
- **If nothing is to move,** a firmer wedge on Room C's door is the cheap alternative.

## 7. Before Parts 2, 3 and D-x on a later night

1. **That night's own step 2 first:** a 10-minute baseline with nobody home. This is in the pre-registration's
   amendment of 23 December and on the sheet.
   - With the guide: the set-up card, then step 2, then "All steps" to jump to Part 2 (block D) or Part 3.
   - Part 1's steps are not repeated.
2. **A dated note:** written already (plan T, clarification of 2026-12-25, commit 422a209). Part 1 is in session
   `2026-12-24_205425`; Parts 2, 3 and D-x will be a session of their own, scored with their own step 2.
3. **D-x:**
   - the tape measurements first: Room B's bed (distance from the door wall and from the hallway wall, mattress
     height), white's spot behind the bed's head, and pink's spot at the foot end;
   - also still missing from the sheet's fill-in table: the antenna heights (orange, white, yellow), the Entrance's
     depth behind pink (P3) and pink's position from the hallway door;
   - then the forecast re-run (the model's frame for Room B was off by about 18 dB tonight);
   - then the page's 1-minute check of white.
4. **Block D:** the pink-to-bed distances and walls in the D_baseline note, as the sheet asks.
5. **Part 3:** fresh cells. Boards back on their marks, with the "check" recording if anything moved.
6. **The antenna decision** before that night's baseline, written into the site notes if anything moves.
7. **The same radio rule as tonight** (Wi-Fi and Bluetooth off). It worked.

## 8. Proposals (nothing changed or recorded)

1. **Orange's antenna** onto the door frame's side piece on the hallway side at chest height (section 6; S16).
2. **The -69 dBm limit** in P3's and D-x's checks: replace it by a loss limit (under 5 %) and a floor of about -80 dBm.
   Tonight a moving person was never at risk at -81 dBm (S10).
3. **P3 as the test of the weak-direct-path idea,** with its forecast carrying the noise term: +3 to +6 dB instead of
   +5 to +8.
4. **Ways to weaken one board's direct path without touching its path into the room:**
   - turn the antenna so the dipole's axis points at pink;
   - a spot around a corner from pink;
   - a small foil-on-card shield between that antenna and pink.
5. **A dated addition to block N** (the night soak) reading 8 s windows against S9.3's lines and S12's high line, so
   that one night measures the false-alarm side. It must be written before any such night is recorded.

## 9. Deviations and caveats

- **The Mac:** the page was left running after the last step until the user stopped it at 00:22. Nothing was lost; the
  scores were re-run on the final files and agree.
- **The main map** of this night holds only step 2. It is left as a draft and unscored (section 7).
- **The dig chose its methods after plan T's outputs were seen.** Every number in section 3 is exploratory, with its plan
  committed before its numbers.
- **The low false-alarm lines (1/h, 0.3/h)** are extrapolated from 488 empty windows. The held-out test (44 windows)
  cannot confirm rates that low.
- **The PM movements were cued and deliberate.**
- **Room B has two DM rounds;** its numbers are thin.
- **Orange's instability** is a property of Room C's door tonight. It may differ on another night.
