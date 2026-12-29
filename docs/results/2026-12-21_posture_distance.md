# 2026-12-21 session: posture, distance, and what one night of continuous CSI can and cannot tell

Session `phase1/data/2026-12-21_223210_session.json`, Home, Down Stairs, one person (the user, alone), 22:32 to
02:04. Raw stream continuous from 22:32:13 to 02:03:50 (3.53 h, about 98 packets/s per link, one gap over 2 s:
2.7 s at 00:50:39 while Train ran). Plan: `docs/test_day_2026-12-21.md`. Label corrections:
`phase1/data/2026-12-21_223210_session.corrections.json`. Studies were pre-registered before they were run:
`docs/results/2026-12-21_studies_preregistration.md` (commits dde1b2c, 5ec4c62, 670e50b; amendments 4-6: daff019,
c5bdc03, 76daa73). Figures:
`docs/results/img/2026-12-21_*` (SVG, PNG). Honest checks only (leave one step / walk / room / night out);
numbers marked **exploratory** were found after looking at the data and need a new recording to confirm.

## Where things stand (2026-12-22, updated about 10:05; read this first)

The night's record below is kept in the order it happened, with withdrawals marked. In short, after the per-field
correction (D-044; the page's own scaling):

| Question (the user's flow) | Where it stands | Evidence | Status |
|---|---|---|---|
| Is anyone moving? (walking vs not) | **works** | motion detector 26 of 26; activity rule walking 17 of 17 tonight; cold start 37 of 39 walks with no false alarm in 39 empty windows of four sessions | exploratory for the rule; registered test next session (block C) |
| A person already inside, no empty-house recording (cold start) | **works for walking and standing**; sitting with the smooth projection | each window against its own shuffles: 0 false alarms in 39 nobody-home windows; standing present 27 of 28; sitting 4 of 6 on the projection (that rule's own false alarms: 0 of 83 windows on the two later nights, 6 of 40 on 20 December early; S14) | exploratory; registered next session (blocks A, C) |
| The same in other buildings (S23, 2026-12-22 about 13:55: our four sessions, 3DO, Wallhack1.8k) | **a walker yes, a resting person no** | the fast cut alone calls 2 of 154 empty windows walking (0 at home, 0 in 3DO, 2 on one Wallhack link) and finds walkers 20 of 23, 51 of 51, 80 of 80; for a resting person none of five no-baseline variants keeps our sitters and silences Wallhack's empty rooms, whose slow wander sits at the same time scales as a resting person's signal; with an empty recording of the place (V1) no false alarm (S2/S4) | exploratory (plan e4c96ce); `2026-12-22_s23_results.md` |
| Natural sitting vs nobody home | **visible**, about 1 minute of observation | 30-100 s windows: projection AUC 1.00 (6 of 6), plain 0.83 (4 of 6), against 21 December's nobody-home windows; against all four sessions' 0.94 (projection, 10-60 s), and the 01:39 empty house reaches a sitter's level (S14); own board 5 of 6; not loss, not settling | exploratory; the confirmatory test of the next session (block A) |
| Lying vs nobody home | **not visible in 2-minute steps; borderline** (S32) | AUC 0.11-0.47 in every measure (amplitude, phase, both, projections); no breathing peak; S32 (22 December): no signal measurable, at least 2-13 dB under the registered cuts (6-17 dB at the point estimates); a high board, a 20-minute watch and a truly empty house could cover it, but 15 dB of that is a model | two registered tests failed (K2, 2b); block L (optional, its own session) is the test, D2 a one-shot try |
| Standing vs nobody home | **works** | AUC 1.00 (all settings); 96 % within 6 s | exploratory; replication registered |
| Walking vs standing | **works with a fixed magnitude** | fast statistic above 0.05: walking 36 of 39, standing 24 of 28 still | registered split (block C) |
| Standing vs sitting | **separates by the size of the slow measure** | AUC 0.99-1.00; a cut from round 1 gets 24 of 25 standing and 3 of 3 sitting held out; on 30-100 s the projection names walking, standing, sitting and lying-or-nobody right in every step (figure `_activity_by_size`) | exploratory (second round); not registered |
| A person one floor up | **not clearly seen** | the first minute (the user walking upstairs) is no higher than the rest; a small steady slow excess on yellow in most nobody-home recordings, cause open | optional block H registered (under an even chance at the size seen) |
| Room of a walker | **works**, also with no teaching | pooled model 15 of 16 and 12 of 12; strongest board 14 of 15 and 15 of 17 (Room A 5 of 5); H 25 of 28 | pooled model in use (D-040); strongest board and H registered (blocks C, F) |
| Room of a still person | **partly** | standing: strongest board 18 of 24 (Room A 3 of 8); sitting: own board 5 of 6, but part of a sitter's own-board signal may be the door the person nudges (S28; DT would tell); lying: no | exploratory |
| Time to detect | walking 2 s, standing 6-10 s, sitting about 60 s (72 %), lying never | J3 per field, about 1-2.5 % false alarm per decision | exploratory |
| Distance | **moving person only, Rooms A and C** | circles ordered in A and C (per field -12 and -9 dB per decade); standing on the marks not readable (8 of 18, chance 6); not from the shape across the band, nor from the ratio between links (second round) | exploratory; round 2 registered (G) |
| People count | **counted, not placed: a forecast** | built scenes (S34, S35; 22 December): the whole-house quiet-second share separates two walkers in one room from one (AUC 0.83-0.89) and orders 1 < 2 < 3 walkers; the one-path plane share does not count people through our doors (S34); two people in different rooms are named in about 4 of 10 windows, with many false second rooms (S35); **cannot count sitting people** (a sitting person leaves 98-100 % of seconds quiet, as an empty house; design check, 22 December) | helper session registered (E), scoring frozen as code |
| What limits a resting person | a per-packet error proportional to the signal, -26 to -29 dB per subcarrier; its smooth part is shared by both training fields and partly follows the receiver's gain steps (second round) | flat against RSSI; receiver noise only below about -69 dBm | geometry (D2) and layout (D) to test |
| Door passages (side topic) | entries and exits named by the board passed | held out: 18 of 27 and 14 of 17, 19 of 27 and 14 of 17 (Room A 2 of 9) | registered (amendment 5), side topic |

The second round (next section) adds: standing and sitting separate by the size of the slow measure; a person one floor
up is not clearly seen; distance is not readable from the shape across the band or from the ratio between links; the
simple rules do as well as trained models; and the chance that each of the next session's registered tests passes.

Pre-registered and failed tonight (as run, joint scaling): Study 1 (door change at the Mac), the occupancy and floor-plan
trackers, Study 2 (breathing band), Study 3 (distance rule), cadence, B1 (activity rule on other nights), K2 (small
movements), Study 2b (breathing by the autocorrelation peak). Withdrawn after the correction: the lying blips, the
nobody-home episodes and their clock times, the sketch's placement of pink, "yellow too short and strong".

## What is still weak, and what would fix it (2026-12-22, about 12:20; updated about 23:05)

| Weak point | What it means | What would fix it |
|---|---|---|
| One person only | the rules need no teaching, but their cuts (walking above 0.05, z above 5, the size cut between standing and sitting) were set on the user's own movements | option P (the helper alone); block E (two people) |
| One house | one floor of one house, one furniture layout, the boards at the same spots | block F (a second place); D and D2 move pink or one board. First evidence from two public datasets in other buildings (S2-S4): the walking detector carries over (131 of 131 windows), the no-baseline rule's false-alarm rate does not (22 % and 100 % of empty windows; with a baseline from the place 0 of 76) |
| Found by looking | the walking, standing and sitting findings were made on 20 and 21 December after looking at the data | the next session's blocks A, B and C (steps 2 to 24), with every rule, cut and window fixed in writing and in code before recording |
| False alarms known only coarsely | none in 39 nobody-home windows of four sessions: the true rate could still be up to about 7 % of windows (one-sided 95 %; 9 % two-sided) | option N, a night of windows |
| Nobody home meant "upstairs" | the user was one floor up in every nobody-home recording so far | the leave-the-building rule of the next session; block H measures a person upstairs on purpose |
| Two people: counted, not placed | from built scenes only (S34, S35): the whole-house quiet-second count separates and orders walkers (AUC 0.83-0.89; 1 < 2 < 3), but **two people in different rooms cannot be named with three boards** (about 4 of 10 two-room windows, with a false second room in 18-31 % of one-walker windows); the plane share does not count people through our doors; the planned measure cannot count sitting people | block E (walking scenes; E3 for two rooms); for naming rooms, boards whose lines cross the rooms (not in the plan) |
| Lying: borderline | no lying signal is measurable in 2-minute steps (S32): at least 2-13 dB under the registered cuts (95 % bound), 6-17 dB at the point estimates; the geometry puts a breath seen by a level board 15-20 dB below the same breath along the path; a high board (+15 dB, a model), a 20-minute watch and a truly empty house could cover it | block L (optional, its own session: white on Room B's frame, 20 minutes lying, 20 minutes nobody home); D2 is the one-shot try |
| Distance of a person who is not walking | standing on the marks gives the distance at chance | nothing with this layout and 20 MHz of bandwidth; for a walker, block G tests the order along the marks again |
| Antennas on doors that do not latch | every recording so far had the doors pushed to, not latched (the latches are broken), with each antenna stuck on its door: every door use moved the antenna, and white's largest static jumps were Room B door uses (S26); an open door changes the static channel too | three ways to mount the antennas, still to be chosen; DT (draft) measures the door's share |
| Sitting: the person or the door? | a standing person's signal is the person (S28: other doors' boards see it, AUC 0.94-0.98); for a natural sitter it cannot be told whether the own board's signal is the person or the door the person nudges (S28: AUC 0.44-0.63) | DT (draft for the helper night: the door held and free while the sitter stays seated); or antennas off the door leaf |
| One season, one set of boards | December, the same four boards; the receiver's fixed noise pattern (S18) belongs to pink | not in the plan; the second place uses the same boards |
| The labels are the user's | the truth of every step is the user's own labelling (two mislabels corrected), with no independent record such as video; the user knew each step (the blind tests are blind to the page, not to the person) | not in the plan; Empty tests and walks leave little room for a wrong label |
| Small numbers | 6 natural sittings and 6 lying steps; one Room B sitter sits on the cut and decides 3 against 4 of 6 (S22) | the next session's sittings; the near-tie line on every result page |
| Live against offline | the registered rules run offline on the recordings; the installed page still shows its older model and motion detector | the page branch's live rule (not merged) |

## Two public datasets (2026-12-22, about 12:50-13:30; exploratory, plan 9585ec5 written before any outcome)

Our frozen rules ran unchanged on 3DO (one person behind plasterboard walls, three days, ESP32-S3
boards with directional antennas) and Wallhack1.8k (an 18 m link in a hallway and across five rooms with brick walls):
every walker called walking (51 of 51 and 80 of 80 windows); the no-baseline rule fires on their empty rooms (20 of 90,
40 of 40), the rule with a baseline from the place does not (0 of 60, 0 of 16); a sitter there is seen (AUC 0.99) but
called "walking" (the 0.05 cut belongs to our link); the legacy-to-HT gain steps of a factor of 2 that made us scale the
fields separately happen on their boards too; pink's fixed pattern appears only weakly on one of their receivers. Details,
caveats and what it means for block F: `docs/results/2026-12-22_external_datasets_results.md`. S23 (on our four sessions and both sets): a walker is found with no
empty recording of the place (2 false "walking" calls in 154 empty windows); a resting person needs one, since none of
five no-baseline variants keeps our sitters and silences Wallhack's empty rooms (`docs/results/2026-12-22_s23_results.md`). S24: a
place finds its own empty time when it was empty for 5 minutes in a row, but a bar taken from its quietest stretch is too
strict (15-16 % false alarms in the other buildings), so a resting person still needs a known-empty recording
(`2026-12-22_s24_results.md`). ML-6: trained models moved to a building they never saw lose 0.19 of balanced accuracy on
average; standardising each building with its own windows closes about 40 % of that; the untrained fast cut and V1 need
no such step (`2026-12-22_ml6_results.md`; figures `img/2026-12-22_ext_*`).

## Second round (2026-12-22, 05:20-08:00): what the extra digging found

All **exploratory** (found after looking at the data), per-field scaling throughout, nothing installed, flashed or
merged. Scripts are `phase1/analysis/2026-12-22_<name>.py`. Where a cut was needed it was chosen on one part of the data
and scored on another.

| Question | What the data say | Script |
|---|---|---|
| Standing against sitting, by the size of the slow measure | they separate: AUC 0.99-1.00; a cut chosen on round 1 gets round 2 and the marks right (standing 24 of 25, sitting 3 of 3). With the projection over 30-100 s every class is named right: walking 8/8, standing 6/6, sitting 6/6, lying "nothing seen" 6/6 (figure `img/2026-12-21_activity_by_size`; the presence line is the 99 % level of only 9 nobody-home windows, so the top one touches it) | `s1_stand_sit`, `fig_activity_size` |
| Is a person one floor up seen? (the user waited upstairs in every nobody-home recording) | **not clearly**: the first minute, when the user was still walking up, is no higher than the rest (pooled AUC 0.41-0.63), and the fast statistic never leaves its bias level. What remains: a small steady slow excess on yellow in most nobody-home recordings, none on 20 December at 02:26 (median -0.023 against -0.050 for the lying steps, 21 December), which follows neither level, loss nor gain state and adds no measurable power. Cause open; the optional block H would settle it | `u1_upstairs`, `s7_yellow_excess` |
| The installed page's answers in the Empty tests, replayed | 21 December: 2-3 s motion blips at 135 and 249 s (#2) and 174 s (#33), the threshold's designed 1 % tail. 20 December 22:23: #16 was **not** a false alarm (the page said "no motion seen" and was scored wrong only because "None" is not "Empty"); #9 and #10 were false alarms under the older page during heavy packet loss | `u1_page_replay` |
| Distance from the shape across the band (no teaching) | **not readable**: the fit gives 8-11 m of extra path for almost everything; only the Hallway sits below the rooms (AUC 0.75). It does confirm the physics: a moving person's change lies in one "moving path" plane (share 0.99 walking, 0.93 standing, 0.05 nobody home) | `s5_extract`, `s5_fit` |
| How fast the change decorrelates | on 21 December, free walks in a room in 27-38 ms, every small circle at a mark in 39-114 ms (complete separation); in path-speed terms about 1.0-1.4 m/s for room walks (rich-scattering model) | `s5_fit` |
| A presence test of structure, no baseline | the one-path plane share with a cut fixed on 20 December (0.70): 21 December walking 17 of 17, standing 27 of 28, nobody home 0 of 18 (0 of 39 over four sessions, 20 December's being where the cut was set); partly a test of size (a time-shuffled walk scores 0.42); with a cut set on fewer windows (0.62, the flow comparison below) one false alarm in 27 | `s5c_extract`, `s5c_share` |
| Two looks per packet (legacy against HT field) | no gain: the two fields share a smooth per-packet fluctuation (tilt and curvature across the band, correlation 0.7-0.8), white in time, a receiver effect; only time structure separates it from a person | `s6_two_looks` |
| What drives that fluctuation, and taking it out | partly the receiver's gain steps (the raw levels sit on steps about 1 dB apart; yellow's two gain states do not change the shape at all after per-field scaling) and, on white, a per-packet phase curvature; the relation changes between recordings. Fitted inside each window on packet-to-packet differences and subtracted: about 1.5 dB less smooth noise, sitting plain AUC 0.83 to 0.97, projection median +0.18 to +0.26, standing and walking kept, shuffled copies at the null. Fitted on the series itself it erases half of a standing person. **But across nights it does not help:** it also lifts the empty house's projection (20 December 01:39 median +0.114 to +0.147; 21 December +0.024 to +0.038), so against all 39 nobody-home windows of four sessions the sitting AUC (10-60 s) stays 0.94 on the projection and falls from 0.90 to 0.82 on the plain statistic | `s8_jitter`, `s8b_correction`, `s11_flow_leads` |
| Levels over the night | white falls 9 dB in steps (two of them at Room B visits, 22:57 and 00:32), not a cell running down; all three links drop 6-15 dB together from 00:50 to 01:03 with no step running (most likely the user at the Mac next to pink; the no-baseline rule calls walking in 33 of the 35 windows of that gap and names Room A, B or C: a person busy next to the receiver moves every link); inside the nobody-home recordings RSSI is steady (SD 0.1-0.3 dB) | `s9_levels_night` |
| The whole flow with all the leads, on held-out windows | **not clearly better** than the registered flow: the same on walking (23 of 25 all right), one more standing found and two more rooms right, one of three sittings found against none, one false alarm in 27 against none | `s11_flow_leads` |
| The whole night as one picture | figure `img/2026-12-21_night_timeline`: the no-baseline rule through 3.5 hours: 0 false alarms in 31 nobody-home windows, walking right 27 of 28 (room), standing found 22 of 22, sitting and lying not seen in 50 s windows, the walks to and from the Mac called walking 98 of 130 | `s10_timeline` |
| Distance from the ratio between links (the receiver's leg and the movement's size cancel) | **no**: the standing marks are ordered in 2 of 6 room-rounds (the own board alone 1 of 6), the ratio repeats worse between rounds (SD 9.1 dB against 6.0) and three classes come out at chance (6 of 18); the circles order in Room B only. In Room C the other two boards hardly see the person, so the ratio cannot be formed: orange's room is seen by orange alone | `s13_link_ratio` |
| Trained models against the simple rules, on held-out data | the rules win or tie: room of a walker with one session held out, strongest board 29 of 32 (no training) against 29-30 for trained models; room of a standing person 17 of 21 against 10; five activity classes, shrunk LDA 64 of 83 but 11 of 25 standing called walking (the fixed 0.05 split: 4 of 25) | `s10b_models` |
| The night step by step | every step with the no-baseline rule's call and its fast and slow values: nobody home 0 of 18 windows present; walking 17 of 17 (room 14 of 15); standing present 27 of 28, still 23, room 15 of 20; sitting and lying 0 of 12 in 50 s windows | `s10_step_table` |
| How long must a sitter be watched, with no baseline? | the shuffle rule (z > 5) on the smooth projection, windows from 30 s after the start: sitting 1 of 6 with 30 s, 4 of 6 with 50 and 70 s, 5 of 6 with 90 s; lying never. Nobody home: 0 of 83 windows above it on 20 December 22:23 and 21 December, but 6 of 40 on 20 December early (five in the 01:39 baseline, 01:43-01:46; one at 02:30). So the earlier "no false alarm in 39" for this rule depended on where the windows fell; the 01:39 empty house holds a real slow structure of unknown cause | `s14_sitting_cold_start` |
| Six families of trained models against the simple rules (numpy: logistic regression, LDA, naive Bayes, nearest neighbours, a random forest, a small neural network; 506 windows, 40 features; scored only on steps or sessions never seen) | the rules hold. Presence with a session held out: models 0.75-0.86 balanced accuracy, rules 0.88; walker's room: forest 0.86, strongest board 0.87; distance: chance. With every feature the models seemed to find lying (recall 0.80-0.90): that came from level and gain features that move with the hour (white's level fell over the night) or with the night (yellow's RSSI flicker), not from movement. With movement features only, scaled within the night, trained on round 1 and scored on round 2 with lying counted as "nothing seen", no model beats the four-way rule: 0.74-0.88 against 0.81 (20 s) and 0.98 (50 s, every sitting found). A Hallway walker is recognised by orange's fast statistic alone (one cut, 0.30, on four sessions; 29 of 32 windows with a session held out) | `ml_features`, `ml_models`, `ml_confound`, `ml_followups` |
| What was in the 20 December 01:39 empty-house recording? | a slow, weak, one-path-like movement on all three boards (white and yellow leading) for the whole 5 minutes, ending within 30 s of the recording's end, with no level, loss or gain change; it does not look like a person near the receiver (that gives a strong signal shared by all three boards and lowers their levels 6-15 dB) nor like a walker on the test floor; the 22:23 Empty tests' first 50 s show a weaker one on yellow only (the user still on the stairs). Open | `s16_upstairs_episodes`, `s16b_near_pink` |
| Does the shuffle test's random seed decide anything? (S22: 2026-12-21, the cold-start rule with 20 seeds, 500 and 2,000 slow shuffles) | **one near-tie, no instability.** Of 132 decisions (6 walks, 24 standing, 6 natural sittings by the plain statistic and by the projection, 15 nobody-home windows by both), one depends on the seed: the Room B sitter #19 on the projection, whose z is 4.98 in the median of 20 seeds (4.5-5.8; 4.9-5.4 with 2,000 shuffles) and which fires in 10 of 20 seeds (13 with 2,000). It is the whole difference between "3 of 6" and "4 of 6" sitters in S19 and S21. More shuffles narrow a z but cannot settle a window that sits at the cut; every other decision is far from it | `s22_seed`, `s22_summary` |
| How many boards, and which? (S21: the seven subsets of the three boards, the no-baseline rule J1b-z with the registered cuts, 20 and 21 December, per field; 23 walks, 24 standing, 6 natural sittings, 30 nobody-home windows) | **one board finds a person anywhere; naming the room needs one per room; Room C has only its own.** Orange alone (Room C's door) notices all 23 walks and 22 of 24 standing people in every room with no false alarm in 30 empty windows, but cannot name a room and calls only 12 of 23 walks walking (far walks are weak on its link). White or yellow alone miss Room C almost entirely (walks 1-2 of 7, standing 0-1 of 8): orange's room is seen by orange alone. If one board fails: without orange, Room C goes dark (walks 19 of 23, standing 17 of 24) and its walkers look like nobody to the other two (their best fast statistic -0.007 against +0.366, AUC 1.00); without white or yellow, presence stays complete (23 of 23, 23 of 24) and the other rooms keep their names (15 of 16, 13 of 14), while that room's walkers are given to the neighbours (Room B to A 5, C 2; Room A to B 5, C 4), not flagged (AUC 0.60-0.67). Sitting is seen rarely by any subset with the cold-start rule (projection 1-3 of 6) | `s21_board_subsets`, `s21_summary`; figure `2026-12-22_board_coverage` |
| What does the packet rate buy? (S20: 21 December thinned to 1/2, 1/3, 1/4 and 1/10 of its packets, every phase, renumbered as a slower transmitter would send; the 4 Hz blocks kept; the fast statistic's 200-packet windows either kept (A) or cut to 2 s (B)) | **halving to 50 a second would have cost the sitting person, not the moving one.** At about 49 a second the smooth projection's separation of a natural sitter from the empty house falls from AUC 1.00 to 0.89 (0.85-0.93 over the phases; the plain statistic 0.83 to 0.69), a standing person is noticed within 6 s in 15-16 of 18 windows instead of 18, while walking, standing against nobody home (AUC 1.00 at every rate), the walker's room (6 of 6) and the no-baseline rule's calls hold. The fast statistic's 0.05 cut belongs to about 100 a second: kept in packets (A) it lets standing cross it below 50 a second (3 of 6 still at 33 a second), cut to 2 s (B) it loses walking below 33 a second, while the best cut still separates (a shift of the scale, not of the separation). The slow measures' S/N falls nearly in proportion to the rate (slopes 0.89 sitting projection, 0.93 standing plain, 0.64 standing projection: mostly white-noise limited). EXTRAPOLATED, beyond anything recorded: 250 a second would add about 2.7-4.1 dB (sitting projection -6.6 to -3.8 dB), assuming the noise stays white, loss does not rise and the link carries it; white alone at 250 with the others at 100 is 450 lines a second, the serial link's measured clean ceiling (D-028; 600 a second saturates), and the fast statistic's cut and windows would need to be set again | `s20_packet_rate`, `s20_summary` |
| What the receiver's fixed pattern is worth downstream (S18c: estimated on 20 December's nobody-home recordings only, projected out of every packet of 21 December, scored on windows it never saw) | **a wider margin, no new decision.** The fast statistic rises for every class (nobody home -0.013 to -0.010, standing -0.005 to +0.001, walking +0.35 to +0.47, medians); walking against standing stays perfect with the registered cut (8 of 8 and 6 of 6; no standing window crosses 0.05, the highest is +0.017) and with the best cut, while the gap between the lowest walk and the highest stand grows from 0.14 to 0.19; a standing person is noticed as fast as before (18 of 18 within 6 s before, 17 of 18 after; all within 10 s both ways). The smooth projection does not move (natural sitting at 30-100 s: values within 0.006, AUC 1.00 both): it already ignores this non-smooth pattern, which is part of why it sees a sitter better than the plain statistic; the plain slow statistic moves towards it (sitting AUC 0.83 to 0.87). The pattern does not follow the pilot positions: three of the four (k = -7, +7, +21) carry almost no weight; only -21 lies in a group | `s18c_fixed_pattern_downstream` |
| Does the link pattern tell a sitter from the 01:39 empty house's structure? (S19, the no-baseline rule on the smooth projection, every link's z, 70 s windows from 30 s) | **no.** With these windows the rule finds 4 of 6 natural sittings, no lying, and fires in 1 of 18 nobody-home windows of four sessions (20 December 02:29, white alone; the 01:39 baseline does not fire with 70 s windows, so S14's five false alarms there belonged to its shorter windows). Requiring exactly one link above 5 keeps that false alarm and loses a sitter in Room B whose own board and orange both fire (orange's line responds to Room B, as found before). Not pursued | `s19_sitter_link_pattern` |
| The two hardware puzzles: the resting shape's two "families" and the packet-level group of subcarriers (S18, nobody-home recordings of four sessions) | **two different things.** (a) The families are a smooth tilt of the resting amplitude across the band, identical in both training fields (correlation +1.00); they differ mostly between sessions on orange and yellow (spread 19-20 against 5-9 within a session) and within the session on white, at its level steps; within each link the tilt follows the level, but with opposite signs on different links (yellow -0.94, white +0.66, orange -0.30): that fits each link's static multipath and placement, not a receiver state shared by all links, and not the automatic scaling. (b) The packet-level group is a fixed set of about 20 subcarriers with alternating signs (for example k = -25 to -21, -12 to -8, +14 to +17), the same on every link and night in both fields (correlation 0.95-0.99), white in time, 37 % (legacy) and 48 % (HT) of the packet-to-packet deviation; not the strongest subcarriers, not the scaling, no int8 clipping (largest value 77 of 127), not the training sequence: a property of the receiver. The two are unrelated (correlation 0.02). One fixed pattern, estimated once, projected out of the other 26 recordings removes 31 % (legacy) and 48 % (HT) of the packet-to-packet power: a white floor 1.6 and 2.9 dB lower, useful mainly for the fast statistic (the 4 Hz slow statistics already average it out). Measured on 21 December with the pattern taken from another night (S18b, 10 s windows): the walking median of the fast statistic rises from +0.40 to +0.51 and standing against nobody home from AUC 0.65 to 0.74 on that statistic, while every decision stays the same (walking against standing 1.00 either way; a standing person is found by the slow statistic). A modest lead, not applied to any registered measure | `s18_hardware_shapes`, `s18b_fixed_pattern_gain` |
| Will the next session's tests pass if tonight's effects are real? | block A as registered (projection): about 81 % (61 % with twice the noise); with an optional fourth sitting about 96 %; its plain secondary only 23-37 %. Block C: the activity pass about 64-70 %, the room pass 85 %. Block H: under one half at the size seen, at any length | `s12_power` |

Amendments and options written before any recording (pre-registration and step sheet): nobody-home recordings with
the user out of the building or sitting still upstairs, 90 s start delay, block C's Empty tests scored 60-110 s (779898a);
the optional block H, a person one floor up (d142add); the optional fourth sitting (6d66eab). The next session's
scoring is fixed as code before any recording: `phase1/analysis/score_next_session.py` (its statistics checked equal to
the verified code and to the page's own scaling in 93 checks), with the rules for packet loss and the Hallway option;
see the pre-registration's section "Analysis code". Blocks E (the helper scenes) and F (the second place) are frozen as
code too (`score_helper_and_second_place.py`, 115 checks), with their sheets: the helper block on the step sheet and
`docs/test_day_second_place.md` (drafts).

## What was recorded

| Part | Steps | Notes |
|---|---|---|
| Baseline, Empty test 1 | #1 (5 min), #2 (5 min) | nobody home |
| Posture, two rounds | #3-#28: sitting, standing, lying in rooms A, B, C, walking in every room and the hallway, 2 min each | |
| Redos (Mac Wi-Fi off) | #29 replaces #9, #30 replaces #13, #31 replaces #17, #32 replaces #18 | #9, #13, #17 recorded again because they showed strong movement, cause not established (not a phone or hand movement); #18 packet loss |
| Empty test 2, Train | #33 (5 min, Wi-Fi off), Train at 00:50:40 | |
| Distance | 11 floor marks (A1-3, B1-3, C1-3 at 0.5 / 1.75 / 3.7 m from the room's door board; E1, E2 at 0.5 / 1.75 m from pink); standing round 1 (#34-#45), small circles (#46-#54), standing round 2 (#55-#65), 1 min each | #46, #47 labelled standing by mistake, corrected to walking |

## Main results

| Question | Result | Honest number |
|---|---|---|
| Walking vs still | **works** with the motion detector, and with a training-free rule | 26 of 26 steps; rule: walking 17 of 17, empty 18 of 18 |
| **A person already inside, no empty-house recording (cold start)** | **works for walking and standing** (exploratory) | each window against its own time-shuffles, per field: 0 false alarms in 39 nobody-home windows of four sessions; walking 37 of 39, standing present 27 of 28; sitting 4 of 6 with the smooth projection (false alarms of that rule: see S14 in the second round) |
| Time to detect | walking in 2 s, standing in 6-10 s, sitting in about a minute, lying not | per field: walking 100 % with 2 s; standing 96 % with 6 s; sitting 33 % with 30 s, 72 % with 60 s; at about 1-2.5 % false alarm per decision |
| Room while walking | **works** | pooled model (installed, D-040): 15 of 16 walks it never saw, 12 of 12 blind-test walks; per-session calibration 28 of 28 walks across three sessions; strongest board per field 14 of 15 tonight, 15 of 17 on other nights, no teaching (exploratory) |
| Room with no teaching at all (for a second place) | **promising** (exploratory) | per-link ranks in the session, no room labels: 25 of 28 walks, 17 of 20 on sessions the one threshold never saw |
| A standing person vs nobody home | **works** (exploratory, two methods) | slow lag-1 AUC 1.00 (28 standing vs 24 nobody-home windows); Study 2's ratio 0.93; 22 of 28 within 10 s, 27 of 28 within 30 s |
| A sitting person vs nobody home | **yes, exploratory** (per field; to be confirmed) | settling cut, 85 s: AUC 0.92 plain, 1.00 smooth projection; own board 5 of 6; the registered tests (K2, 2b) failed as run |
| A lying person vs nobody home | **no** | AUC 0.33 per field; K2 and Study 2b failed; no blips per field |
| Standing vs sitting / lying | **partly** | 15 of 18 still steps with slow variation (chance 12) |
| Sitting vs lying | **no** | 8 of 12 at best (chance 6) |
| Room for a still person | **standing and sitting, partly** (exploratory) | standing: strongest board 18 of 24 per field (Room A 3 of 8); sitting: own board highest 5 of 6; lying: no |
| Distance, still | **no** | bins at chance in every check (best 9 of 22, chance 8) |
| Distance, moving | **an ordering in Rooms A and C, not a calibration** (exploratory) | own board's lag-1 falls with distance: A -15 dB per decade, C -11 (bootstrap order 100 % and 96 %); Room B flat (56 %); physical rule (Study 3) failed |
| People count | **not yet; a forecast** | adding one-person recordings: unmixing room patterns fails; quiet moments tell two walkers from one in the same room at AUC 0.80 per field (0.79 joint; simulation); not sitting people (design check) |
| What limits the sensitivity | **a per-packet error proportional to the signal** (after per-field scaling), not receiver noise | floor -27 to -29 dB per subcarrier on every link, flat against RSSI; receiver noise would equal it at about -69 dBm |
| Packet-loss bursts | **cause found** | the Mac's own 2.4 GHz Wi-Fi (D-039): about 1 % per link with it off, up to 10 % with it on and busy |

## Correction (2026-12-22 about 04:30): the two training fields of a packet must be scaled separately

**What happened.** Each packet carries two estimates of the channel: the legacy LTF (52 subcarriers) and the HT-LTF
(56). The page scales each by its own mean (`session.parse_record`). My offline pipelines of this night
(`2026-12-22_raw_trace.py`, the `rawwin` readers, the packet cache) scaled both together. Study M
(`2026-12-22_m_noise_anatomy.py`) found that on yellow, and on white while the Mac's Wi-Fi was on, one shape carried
82-95 % of the packet-to-packet noise: a contrast between the two fields (legacy against HT of the same subcarrier
correlated at -0.90 on yellow). The 802.11n mixed-format preamble has an HT short training field so that the receiver
can set its gain again before the HT-LTF; the two estimates of one packet can therefore sit on different gains, and
scaling them together turns each gain step into opposite errors in the two fields. Removing that one shape lowered
yellow's white floor from -15.7 to -26.9 dB (figure `2026-12-21_field_contrast`: the joint scaling's first shape sits
about 15 dB above every per-field shape; figure `2026-12-21_scaling_finding`: yellow's legacy-to-HT level ratio jumps between two
states, about 0.52 and 0.98, from packet to packet, while orange's stays at one, about 0.53). The ESP-IDF Wi-Fi guide and Espressif's esp-csi documents (local copies,
IDF v5.5.6) describe the fields but carry no such warning: this is a small finding of the project's own.

**The check.** `2026-12-22_pipeline_check.py` runs the page's own code (parse_record, Link, link_acf) and the offline
per-field trace on the same 6 minutes: correlation 1.0000 on all three links, median difference 0.0001 (against the
joint trace: 0.987, 0.993 and 0.908 on yellow); per packet, parse_record equals the per-field cache to float16 rounding.
No other step differs. After per-field scaling the white floor is -27 to -29 dB per subcarrier on every link (about the
-29 dB that Portner et al. measured on an ESP32-S3), flat against RSSI (two-floor fit: proportional part -28.0 dB,
receiver noise equal to it only at about -69 dBm). A non-smooth shape still carries 30-47 % of the white part; it does
not follow the scale state. *(S18, second round: it is not on the strongest subcarriers but on a fixed set of about 20
with alternating signs, the same on every link and night: a property of the receiver.)*

**Never affected (per field all along):** the page and its answers; the motion detector; the room model's features and
the installed pooled model (D-040, no refit needed); the 63 features and the feature cache, so the model comparison, H,
the across-session calibration and the maps; Parts 1 and 2 (posture and distance with the page's features); the page
replays; the 20 December blind tests; `tools/metrics.py`. Study 2 (ratios inside one field) and
`tools/export_session.py` (raw values) are unaffected as well.

**Affected (joint) and re-run per field** (exploratory; registered verdicts stay as they were run):

| Study | As run (joint) | Per field |
|---|---|---|
| B1, the activity rule replicated, frozen procedure | walking 21/22, 20 Dec Empty tests 1/3: FAIL | 21/22, 2/3: FAIL |
| V1, other nights / tonight | walking 20/22, empties 3/3; standing 20/30 | 21/22, empties 2/3; standing 17/30 (12 as walking) |
| J1b-z cold start, 39 nobody-home windows | 0 false alarms; walking 36/39; standing 20/28 | 0 false alarms; walking 37/39; standing 18/28 (present 27/28) |
| Room of a walker, strongest board | tonight 10/15 (Room A 0/5); other nights 15/17 | tonight 14/15 (Room A 5/5); other nights 15/17 |
| Room of a standing person (J4) | raw 17/24 (A 2/8); vs nobody-home 13/24 | raw 18/24 (A 3/8); vs nobody-home 19/24 |
| K2 small movements (registered) | AUC 0.63: FAIL; lying blips 1/min | AUC 0.43: FAIL; no blips with nobody home, sitting or lying |
| Study 2b breathing (registered) | AUC 0.74: FAIL | AUC 0.74; peaks still at the 2 s edge |
| Slow statistic, 50 s: standing / sitting / lying | 1.00 / 0.72 / 0.67 | 1.00 / 0.88 / 0.38 |
| Distance on the circles (own board, dB per decade) | A -15.3, C -10.7 ordered; B flat | A -12.4, C -8.5 ordered, B -2.3 (fast statistic, 2 s median); in 10 s chunks A -12.8, C -7.7, B -2.9 |
| Time to detect, at 1-2.5 % false alarm | walking 80 % at 2 s; standing 73 % at 10 s; sitting 28 % at 60 s | walking 100 % at 2 s; standing 96 % at 6 s; sitting 72 % at 60 s; lying about 0 |
| F0 nobody-home episodes | 10 single-link blips | none in all 9 recordings |
| Noise against RSSI | slopes -0.3 to +0.8 | flat (-0.03 to -0.28); e = -28.0 dB |
| Two-leg sketch | fits pink near the Entrance door | error flat over the Entrance: inconclusive |
| People count by adding recordings | 2 rooms named 4-7/27; quiet seconds AUC 0.79 | 10-13/27 and 5-10/12; quiet seconds AUC 0.80 |

Not re-run: K1, the amendment-3 trackers, Study 1's static changes, Study 3, cadence, the sturdiness grid, G2 (already
divided by each recording's own floor), the door events (side topic).

**Follow-ups per field (exploratory, every variant reported):**
- *Sitting, window 30-100 s* (`2026-12-22_sitting_settling.py --late 100`; leaves out the stop cue): plain AUC 0.83 (exact p
  0.032, 4 of 6 above the highest nobody-home value), smooth projection 1.00 (p 0.001, 6 of 6); own board 5 of 6; margin
  6.6 nobody-home SDs for the projection, 3.5 for plain. Lying 0.11 / 0.25.
- *Walking against standing by decorrelation speed* (`2026-12-22_speed_split.py`; R(k) = rho(k) / rho(1), development and
  held-out halves fixed before looking): medians R(10) 0.43 walking against 0.98 standing; chosen on development R(3) at
  most 0.967; held-out walking 16 of 19 and standing 14 of 14, against 17 of 19 and 12 of 14 for the registered magnitude
  split: not clearly better, not registered.
- *Phase* (`2026-12-22_m3_phase_fit.py`: per packet and field, unwrapped phase minus an amplitude-weighted straight line):
  usable (packet noise -26.7 dB re 1 rad^2 against -28.1 dB for amplitude; legacy and HT +0.16), but no help: sitting 0.58
  (phase) and 0.56 (phase with amplitude) against 0.94 (amplitude); with the projection all about 0.94-1.00; lying 0.17-0.47
  in all six measures; the breathing-peak test on the phase 0.44.
- *Static picture* (`2026-12-22_static_perfield.py`): drift 0.06 dB within 5 minutes, 10 dB over an hour; room of a still
  person by nearest neighbour in the other round: lying 4 of 6, sitting 4 of 6, standing 2 of 6 (chance 2; P = 0.10 for 4).
- *End-to-end, the registered cold-start flow* (`2026-12-22_end_to_end.py`, 50 s windows of four sessions): walking 16 of 17
  tonight and 18 of 22 on 20 December right (activity 3 wrong, room 2 wrong); standing 18 of 28 right (activity 4, room 5,
  missed 1); sitting and lying 0 of 6 (missed; the projection would find 4 of 6 sitting); nobody home 39 of 39 right.
- *Distance per field* (`2026-12-22_distance_perfield.py`): standing on the marks ordered in 1 of 6 room-rounds,
  three-class 8 of 18 with one round as calibration (chance 6): no usable distance for a still person; the circles stay
  ordered in Rooms A and C.

**Numbers behind the correction, with their sources.** White floor (half the mean squared packet-to-packet difference,
consecutive packets, mean over subcarriers, dB re the resting level; `2026-12-22_m_perfield.py`), nobody-home recordings
#1 (baseline 22:34, Wi-Fi on), #2 (Empty test 22:41, Wi-Fi on), #33 (Empty test 00:44, Wi-Fi off):

| Link | Joint #1 / #2 / #33 | Per field #1 / #2 / #33 |
|---|---|---|
| Orange | -25.8 / -25.0 / -26.6 | -27.4 / -26.7 / -28.8 |
| White | -14.6 / -14.0 / -24.4 | -27.9 / -27.6 / -26.3 |
| Yellow | -19.7 / -20.2 / -15.7 | -28.5 / -28.4 / -27.6 |

Yellow's legacy-to-HT level ratio in #33 (300 consecutive packets from 00:45:31) switches between about 0.52 and 1.05,
a factor of 2 (about 6 dB), in roughly one packet of four; orange stays at about 0.53. Per field, the activity chart of
the 75 windows (old rule: thresholds at 99 % of the nobody-home windows, now fast 0.000 and slow 0.011) calls walking 17
of 17, standing 13 of 28 standing and 15 walking (the noise-based fast threshold lets sway count as walking), sitting 5 of
6 standing (present), lying 1 of 6, empty 18 of 18; with the registered walking magnitude (0.05) standing is 24 of 28
still and 4 walking. The small-circle chart per field (lag-1 per 10 s chunk, own board): Room A 0.69 / 0.60 / 0.12,
Room B 0.42 / 0.46 / 0.27 (not in order), Room C 0.56 / 0.28 / 0.22 at 0.5 / 1.75 / 3.7 m, empty house -0.01 (the
first distance table used the raw amplitude, without any per-packet scaling). Lying reads slightly BELOW the empty house
(AUC 0.11-0.25 at 30-100 s): the gap sits on yellow (median -0.049 lying against -0.023 empty; the white-noise level of
the statistic is about -0.036), not on loss or the Mac's Wi-Fi; it is consistent with slight movement near pink during
the Empty recordings (yellow's line runs nearest the Entrance), but that is ruled out: the user waited
upstairs. The cause stays open (second round, S7).
The phase study's amplitude row (sitting 0.94) differs from the sitting checks (0.83) only by dropping weak subcarriers.

**Page branch regression** (each session rebuilt with main's and the branch's code): the 2026-12-20 sessions are
identical (Train and all 15 blind tests of 22:23); on 2026-12-21 the two Empty tests change from a room to Empty (the
intended MIN_NAMED change) and Train's leave-one-segment-out check reads place 91 % / activity 51 % on main, 79 % / 32 %
with the replaced AND floor-mark steps left out, 90 % / 52 % with only the replaced steps left out; the branch now leaves
out only the replaced steps (ad3a570).

**Withdrawn:** the lying blips and every reading built on them (orange's line across Room B); the F0 episodes and the
clock times asked of the user; the sketch's placement of pink near the Entrance door; "yellow is too short and strong"
as the cause of Room A's weakness (the cause was the field contrast).

**New, exploratory: natural sitting** (`2026-12-22_sitting_checks.py`, `2026-12-22_sitting_settling.py`; figure
`2026-12-21_sitting_perfield`). With the first
30 s and the last 5 s of each step and of each nobody-home chunk removed (85 s windows, rules fixed before looking):
sitting against nobody home AUC 0.92 with the plain slow statistic (exact p 0.008; 5 of 6 steps above the highest
nobody-home value) and 1.00 with the smooth projection (cosines of orders 1-3 per training field; p 0.001; 6 of 6);
own board highest in 5 of 6; the cold-start rule on the projection finds 4 of 6 with no false alarm in 39 nobody-home
windows (largest 4.9; corrected in the second round, S14: with windows placed from 30 s after each start, 6 of 40
windows of 20 December early morning, five of them in the 01:39 baseline, go above it; 0 of 83 on the two later nights). The excess does not follow packet loss (the two loss-free sitting steps are among the highest;
the lossy lying step shows nothing). Sitting down is the largest single movement, but the separation survives without
it. All 12 sitting and lying steps were recorded with the Mac's Wi-Fi on; the comparison against Wi-Fi-on nobody-home
windows alone gives AUC 0.85. Lying stays invisible (0.33). **Absolute values do not transfer across nights:** the
2026-12-20 01:39 empty house reaches +0.14 on the projection (median +0.135), as high as the two lowest sitting steps
(+0.133); the other nights stay at or below +0.09. So a sitter is judged against the session's own nobody-home chunks
(as registered) or against the window's own shuffles (largest nobody-home z of four sessions 4.9: a thin margin). The
next session tests natural sitting as its confirmatory test (pre-registration, block A).

## Part 1: posture (script `phase1/analysis/2026-12-21_part1.py`)

**Activity.** The page's 63-feature model scores 9 of 26 steps (32 % of windows) in a leave-one-step-out check, the
same as the page's own 33 %. Walking is right in only 2 of 8 steps, because the model leans on static features
(signal shape and RSSI against the baseline) that shift when doors are used. Door-independent features: 12 of 26;
slow variation alone: 13 of 26; static features alone: 7 of 26 (chance). A plain rule, walking if the motion detector
fired for at least half the step, gets **26 of 26**.

**Standing vs sitting / lying:** slow variation 15 of 18 (85 % of windows; chance 12 of 18). Standing shows more
micro-motion (2-23 % of the step, mean 10 %) than sitting or lying (0-4 %), with overlap. **Sitting vs lying:** not
separable (best 8 of 12, chance 6). The three redone originals (#9, #13, #17; recorded again because they showed strong movement, cause not
established; the user did not use a phone or move their hands unusually) are called walking (93 %, 73 %) or lying by a
model trained on the other steps: their movement looks like walking to that model, not like standing (K1 below).

**Still person.** Still person vs nobody home: no feature set separates them; breathing does not show in the page's
features (Empty tests' micro-motion +0.06 / +0.11, inside the still steps' -0.02 to +0.35). Room for a still person:
static features 13 of 18, door-independent 12 of 18, page 11 of 18 (chance 6), but the same models name a room for
the empty house (Empty test 1: Room A 73-100 %; Empty test 2, just after a Room C walk: Room C 97 % or Room B
98-100 %). Neither presence nor room is established for a still person (D-034's rule stays: a room only while moving).

**Room models** (`2026-12-20_room_model_pooling.py`, `2026-12-22_pooled_room_model.py`): on walks they never saw,
old (2026-12-20 02:07 walks) 85 % of tonight's windows (8 of 9 walks), 93 % of the 12 blind-test walks (12 of 12);
tonight's own 80 % (8 of 9), 71 % on the old walks (5 of 8); pooled 86 % (15 of 16 walks, leave one walk out across
both nights) and 95 % of the blind-test walks (12 of 12). **Installed: pooled (D-040).** Room A is the weak room
(66 % recall pooled): its two walks tonight differed in which other board rose with yellow.

## Part 2: distance (script `phase1/analysis/2026-12-21_part2.py`)

Standing on the marks (22 steps): the distance bin is at chance in every check (leave one step out at most 9 of 22,
round 1 to 2 and back at most 6 of 11, leave one room out at most 9 of 22; chance 8 of 22). The nearest board
(= the room) is above chance with slow variation: 14-16 of 22 leave one step out, 9 of 11 and 8-9 of 11 across
rounds (chance 6 of 22). On the Entrance marks, where no door is involved, E1 (0.5 m from pink) moves orange and
yellow's signal shape by 2.0-3.2 dB against 0.3-1.4 dB at E2 (1.75 m), the same in both rounds (2 steps each).

Small circles (9 steps, one round): nearest board 8 of 9; distance bin 4-6 of 9 leaving each room out (chance 3), not
established. **Exploratory:** the page's own noise-robust motion statistic (lag-1 autocorrelation over consecutive
packets; nobody home: -0.01 on every link) on the room's own board falls with distance in every room:

| Room (board) | 0.5 m | 1.75 m | 3.7 m |
|---|---|---|---|
| A (yellow) | 0.33 | 0.22 | 0.03 |
| B (white) | 0.16 | 0.14 | 0.09 |
| C (orange) | 0.12 | 0.08 | 0.04 |

Rank correlation -1.00 in each room (all three in order by chance: about 1 in 216), -0.73 across rooms; the levels
differ by room, so a single scale does not carry across rooms. Standing: no order (A +0.09, B +0.03, C -0.77).
Found after Study 3 failed, one round only: a second circle round is the test.

## Study 1: door changes and an occupancy tracker (pre-registered; FAILED)

Script `phase1/analysis/2026-12-22_study1_doors_occupancy.py`; figures `2026-12-21_s1a_door_changes`,
`2026-12-21_s1b_tracker_timeline`.

**1a.** Each link's static profile with the person at the Mac before and after every visit (23 visits: 18 through a
room door, 5 controls). Own-door visits against the rest: yellow AUC 0.66 (p 0.14), orange 0.65 (p 0.12), white 0.12;
attribution 5 of 18 (chance). **Fail (0 of 3 boards).** Why: the controls change as much (largest change median
2.9 dB, up to 3.6 dB): where exactly the person stands or sits at the Mac, about 1 m from pink, moves every link by
2-3.6 dB, as on the E1 mark. "The person at the Mac" is not a fixed reference.

**1b.** Replay with the OLD room model (no walk of this night): T0 (the page today) right on 14 % of still-step time
(3 of 36 steps), T1 (hold the last room) 40 % (15 of 36), T2 (hold the room of the last 5 s of motion) 44 % (18 of 36:
postures 6 of 18, marks 12 of 18); with nobody home T1 and T2 claim a room 52 % of the time. **Fail.** The
between-steps numbers of this first run (43 / 83 / 75 %) rested on a replay that skips data far from steps (1.4 h of
3.5 h); they are replaced by the gap-free run below. The room model has no "at the Mac" class, so movement near
pink is named as a room, and holding a room needs an exit rule.

**Follow-up (exploratory): the static change between consecutive still steps** (person in a room, away from
pink). A board's profile changes much more when its own door was used in between: orange 1.41 vs 0.17 dB (AUC 0.94),
white 0.39 vs 0.16 (0.83), yellow 0.65 vs 0.16 (0.96). Caveat: "door used" mostly coincides with the person being in
that room in one of the two steps; in the few clean cases (a room visited only in between) the change is still 2-5
times larger (0.31-0.78 dB, n = 2-4). **White** changed in three step-like jumps, each at a Room B visit: 9.95 dB at
the first entry (#5, 22:55), 1.27 dB leaving after #19 (23:53), about 1 dB around the #30 redo (00:31); its RSSI fell
in the same steps (-4.7, -6, -9.6 dB against the baseline) and stayed. Not gradual, so a weakening cell is unlikely;
the board or Room B's door being disturbed on some visits (3 of about 9) fits. Cause unknown until the user checks
white's position and whether Room B's door touches it.

## Study 3: a physical rule for distance (pre-registered; FAILED)

Script `phase1/analysis/2026-12-22_study3_distance_rule.py`; figure `2026-12-21_s3_distance_rule`. Sensing-SNR
theory (ratio_dB = C - 20 log10(r_T r_R)) with one-point calibration per room: 2 of 18 small-circle predictions in the
right bin (r_T alone and r_T r_R alike; chance about 6), standing 2 of 36. Fitted slope -3.7 dB per decade (theory
-20); standing +3.0. The original rule (fitted power law, leave one room out): 4 of 9 circles, 8 of 18 standing,
with or without normalising by whole-room walking. **Fail.**

Why (exploratory follow-up): the pre-registered ratio (variance / mean^2 per subcarrier) is dominated by noise on
faded subcarriers, set by each link's state, not by the person: with nobody home it is -19.3 dB on yellow and
-14.9 dB on white, as high as walking; Room A still steps sit below the empty house. Subtracting a nobody-home floor
fails too, because the floor moves with each link's state (white's rose about three times after it lost 10 dB). The
"Room A anomaly" (standing far from yellow fluctuating like walking) is this artifact. A correlation-based statistic
does not have the problem (Part 2 table above).

## Study 2: breathing-band presence (pre-registered; FAILED on the AUC)

Script `phase1/analysis/2026-12-22_study2_breathing.py` (run by a helper session from the pre-registration, checked
here; the pipeline was first validated on synthetic CSI: injected 0.25 and 0.4 Hz breathing came back at 14.4 and
24.0 per minute, noise alone scored Q 0.08); figures `2026-12-21_s2_roc`, `_scores`, `_example_spectra`. Primary
(cross-subcarrier ratio, SA-WiSense; pair chosen on the first 25 s, scored on the last 25 s, the same selection on
nobody-home chunks): 40 still vs 18 nobody-home chunks of 50 s, **AUC 0.783** (pass 0.8), permutation p 0.0005; all 25
detected rates inside 10-25 per minute (median 13.2). **Fail.** By posture (primary / secondary amplitude / phase):
lying 0.41 / 0.58 / 0.68, sitting 0.51 / 0.86 / 0.66, standing (Part 1) 0.89 / 0.53 / 0.89, standing on marks
0.93 / 0.74 / 0.86. Detected: lying 1 of 6, sitting 0 of 6, standing 4 of 6, marks 20 of 22. The room's own board
scores highest in 22 of 36 room chunks (61 %, binomial p 0.0006; B 9 of 12, C 8 of 12, A 5 of 12). What it detects
is a **standing** person (body sway shares the 0.1-0.5 Hz band with breathing; the top chunk's spectrum is a slow
drift, not a breathing peak), not breathing. Caveats: all sitting and lying steps were recorded with the Mac's Wi-Fi
on and all Wi-Fi-off still steps are standing (a post-hoc check says posture, not Wi-Fi, makes the difference: the
empty chunks score the same either way); no nobody-home recording covers Part 2, where 20 of 25 detections are.

## A still person, exploratory: the slow lag-1 statistic

Script `phase1/analysis/2026-12-22_slow_lag1.py`. The lag-1 motion statistic (WiDetect, IMWUT 2019) on 4 Hz block
means with the trend below 0.08 Hz removed, over the whole step; method written before running. Nobody home: about
-0.03 on every link (the slow noise is white; drift does not fake a signal).

| Chunks | Nobody home | Lying | Sitting | Standing | AUC still vs nobody home |
|---|---|---|---|---|---|
| Part 1, 105 s (best link) | -0.02 | -0.00 | +0.00 | +0.42 | all 0.80 (p 0.018); standing 1.00 (p 0.0008), sitting 0.72, lying 0.67 (n.s.) |
| Part 2 marks, 50 s | +0.01 | | | +0.51 | standing 1.00 (p 0.0001), every room and the Entrance |

The room's own board is the highest for 6 of 6 Room C marks, 5 of 6 Room B marks, 2 of 6 Room A marks. With Study 2
this is two independent methods agreeing: **a standing person is visible from body sway, with no learning; a sitting
or lying person is not**, through closed doors with these boards. Posture from the way in and out (the movement
before and after stillness, `2026-12-22_posture_transitions.py`) does not help: sitting vs lying 6 of 12 (chance 6).

*Later (the per-field correction, 04:30):* with each training field scaled on its own, a **sitting** person is visible
after all (85 s windows: AUC 0.92 plain, 1.00 with the smooth projection; exploratory); lying stays invisible. The
paragraph above holds for the joint scaling it was run on.

## Distance for a moving person, exploratory refinements

Script `phase1/analysis/2026-12-22_lag1_refinements.py`. In physical units (motion-to-static ratio phi * var/mean^2),
group means per link: nobody home phi -0.007; still postures 0.005 (-39 to -46 dB); standing marks 0.04-0.06 (-34 to
-42 dB); small circles 0.07-0.22 (-29 to -35 dB); whole-room walks 0.09-0.33 (-28 to -33 dB). Own board, slope against
log10(distance) with a bootstrap over 10 s chunks: **Room A -15.3 dB per decade (95 % -21.4 to -12.7), order held in
100 % of resamples; Room C -10.7 (-12.0 to -8.8), 96 %; Room B -2.8 (-3.6 to +0.7), 56 %.** The order survives lags 2
and 3 (speed is not the cause; figure `2026-12-21_lag_check`). The three-link pattern does not beat the own board (bins 2
of 9 vs 5 of 9, chance 3). Feasible: "nearer or farther than before" on the own board in Rooms A and C; not yet:
calibrated very close / close / far; Room B is flat while white is weakened. Zones over time during whole-room walks
(figure `2026-12-21_zones_untested`) are drawn from this one round and are untested.

## Structure, generalisation, cadence (exploratory)

**Maps** (`2026-12-22_explore_CE.py`, figures `2026-12-21_pca_*`): of the variance in the first two principal
components, static features put 51 % between white's state epochs (22:55, 23:53, 00:31) and 32 % between rooms;
door-independent features put 63 % between rooms and 11 % between epochs. Static features follow time and board
state, motion features follow the room.

**Across sessions** (room for a walker; 2026-12-20 02:07 walks, 2026-12-20 22:23 room blind tests, tonight's walks;
one session left out): the page's baseline-relative features 5 of 8, 12 of 12, 7 of 8 walks; per-session z-scores
7 of 8, 12 of 12, 8 of 8; per-session ranks **8 of 8, 12 of 12, 8 of 8**. The per-session normalisations use the
held-out session's own walking windows without their room labels (two variants tried). **Correction (label-free
check, `2026-12-22_calibration_labelfree.py`):** normalising with ALL of a session's windows instead gives 8 of 8,
11 of 12 and only 3 of 8 (tonight); with windows of steps where the motion detector fired for half the step, tonight
7 of 8. So the calibration needs a reference that is known to be walking: a short calibration walk through the rooms
(no room labels), not any recording. **Data need:** 10 s of walking per room from the other sessions
already gives 77 % of tonight's windows (6.5 of 8 walks), 160 s gives 82 %: the limit is the shift between sessions,
not the amount of teaching.

**Cadence** (`2026-12-22_explore_FG.py`, pre-registered primary): 4 of 17 walking steps show a 1.3-2.5 Hz peak above
the nobody-home 95th percentile. **Fail.** Short-time spectra (first principal component, 0.5-50 Hz) have the same
band shares for walking, the redone originals, standing and nobody home (about 5 / 22 / 72 %): the amplitude's first
component is noise at these rates; the movement lives in the slow, correlated part that the lag-1 statistics see.

## The receiver and the firmware (no change made)

The RX logs per packet: RSSI, noise floor (a fixed -96 on the classic ESP32), flags (signal mode, bandwidth, STBC,
first-word-invalid, RX state, channel, MCS, rate) and the CSI. It sets `manu_scale = false`: the ESP32 scales each
packet's CSI automatically, so absolute amplitudes are not comparable between packets (the analyses normalise each
packet), and int8 rounding weighs most on faded subcarriers. The classic ESP32 does not expose its receiver gain.
White's shape shifts come with RSSI steps and change the profile across subcarriers, which a gain change would not
(normalisation cancels it): they are physical. Proposal (next-session pre-registration, item 5): a fixed scale. The
scaling keeps the raw |CSI| at about 25 units at every RSSI, and the noise floor of the normalised amplitude does not
follow RSSI (see "What limits the sensitivity" below). Each transmitter's rate is a build-time constant (`--rate`, 10-250
per second, dividing 1000): one transmitter at 250 per second needs a rebuild and reflash of that transmitter only.

## Placement: why the rooms are hard, and a test layout (proposal)

**Today's layout** (sketch, not to scale; `docs/img/new_site_floor_plan_2026-12-19.png`): hallway 3.8 x 4.7 m; Room C
north-west, Room B south-west, Room A east; the Entrance along the south, below Room B and the hallway, with the
door to the hallway in the hallway's south wall. Orange (TX1) beside Room C's door near the north end of the
hallway's west wall, white (TX2) beside Room B's door near the south end of the west wall, yellow (TX3) beside
Room A's door near the south end of the east wall, all about 1 m up; pink (RX) on the Mac in the Entrance (exact
spot not recorded). As far as the sketch and the site file show (to be confirmed by the user and tested by the placement experiment),
every transmitter-to-pink line runs inside the hallway and the Entrance and **no line of sight crosses a room**, so a
person in a room would be off to the side of every link and seen only through the doorway. Rooms
A and B have facing doors at the south end of the hallway, about 3.5 m apart, with yellow and white beside them;
walking just inside Room A's door raises white too (lag-1 0.17 against yellow's 0.33), which fits Room A being the
room most often confused with B.

**Update 2026-12-22 about 04:00:** the placement test was redesigned for both legs short (pink at Room B's south wall,
next-session pre-registration item 3, with the expected gain written down; *note of 2026-12-22 about 23:05: that spot,
block D, lies across the wall from Room B's bed on the Entrance side; it helps Room B but likely costs Rooms A and C,
S30, S31*); the west-end layout below is kept as the
first idea. **Test layout, first idea** (the layout rules hold: pink on the Mac in the Entrance, the three transmitters in the hallway,
nothing inside a room, doors closed): pink and the Mac at the **west end of the Entrance**. Then orange-to-pink and
white-to-pink would cross Room B through two block walls (to be confirmed on site), while Room A stays side-on to
every link. A short test (next-session pre-registration, item 3): a still person standing, sitting and lying on the
estimated line in Room B, 1 m off it and 2 m off it, and the same distances in Room A, plus nobody-home chunks.
**Prediction fixed in advance:** on the line a sitting or lying person shows a slow lag-1 above every nobody-home
chunk on the crossing link; off the line and in Room A, not. If it holds, it is a design rule (a link must cross the
room for a still person to be seen) and tells the user what more boards or positions would buy. Cost: a new baseline
and new teaching of the rooms (the installed pooled model belongs to today's layout). Heights: chest height (1 to
1.2 m, today about 1 m); about 1 m from walls where possible (the wall-proximity paper).

**Options that need a decision** (not proposed for tonight's rules): a fourth transmitter, or boards outside
the hallway (for example outside a room's outer wall), so that lines cross Rooms A and C as well.

**Two definitions of the lag-1 statistic** (figure `2026-12-21_lag_check`): on the raw amplitude it carries the
ESP32's per-packet rescaling noise (C1 circle 0.14 at lag 1, the first distance table) and keeps changes of the total
power (yellow's A1: 0.35 raw against 0.29 normalised); on the per-packet normalised amplitude it keeps only changes of
the profile's shape (C1 0.44, falling smoothly by about a tenth per lag). Nobody home: about 0 at every lag in both.
The distance order holds at lags 1-3 in both; tables say which definition they use.

## Floor-plan tracker and the whole night (amendment 3; FAILED)

Scripts `2026-12-22_raw_trace.py`, `2026-12-22_night_tracker_rule.py`, `2026-12-22_night_tracker_zscore.py`; figures
`2026-12-21_tracker_timeline`, `2026-12-21_whole_night`. Deviation: the inputs come from a trace computed straight
from the raw stream (the page's replay could not run gap-free within memory); recorded in the pre-registration file.
Room model trained on the two 2026-12-20 sessions only; tonight is held out. Per 0.5 s tick, against the known
sequence (still steps in rooms: 36; room-claimed columns: lower is better):

| Tracker | Still steps right (postures / marks) | Room claimed, nobody home | Room claimed, between steps | Walking right | Per tick |
|---|---|---|---|---|---|
| T0, the page today | 0 / 36 (0 / 0) | 3 % | 28 % | 41 % | 10 % |
| T1, hold the last room | 11 / 36 (5 / 6) | 100 % | 72 % | 43 % | 21 % |
| T2, hold the last 5 s | 13 / 36 (6 / 7) | 100 % | 70 % | 43 % | 23 % |
| HMM, floor plan | 15 / 36 (6 / 9) | 100 % | 73 % | 41 % | 24 % |
| HMM, uniform (control) | 13 / 36 (5 / 8) | 100 % | 71 % | 43 % | 21 % |
| HMM, floor plan, features z-scored per session (exploratory) | 16 / 36 (7 / 9) | 100 % | 54 % | 70 % | 37 % |

The room model transfers badly to tonight with these features (43 % of moving ticks; Entrance 2 %, Room A 3 %);
z-scoring per session (no labels) lifts it to 62 % (Room A 82 %, Hallway 95 %, Entrance 21 %). The floor plan adds
2-3 points per tick. All holding trackers keep a room after the person has left the house: nothing in the signal
marks leaving through the Entrance, and a still person cannot be told from an empty house. **Fail.** These numbers
replace Study 1b's between-steps figures, which came from a replay with gaps.

## A training-free activity rule (exploratory)

Thresholds only from nobody-home windows of the same length (99th percentile; 50 s: fast lag-1 0.016, slow lag-1
0.084), nothing learned from labelled steps: fast lag-1 above its threshold means walking; else slow lag-1 above its
threshold means standing; else resting or empty. Every step, 50 s from 10 s after its start; nobody-home steps cut
into 50 s chunks.

| Truth | Walking | Standing | Resting or empty |
|---|---|---|---|
| Walking (17) | 17 | 0 | 0 |
| Standing (28) | 6 | 21 | 1 |
| Sitting (6) | 1 | 1 | 4 |
| Lying (6) | 0 | 0 | 6 |
| Empty (18 chunks) | 0 | 0 | 18 |

Walking or standing is flagged as occupied in 44 of 45 steps, and no empty chunk is flagged. The strongest board
names the room for walking 10 of 15 (Room A 0 of 5, B 5 of 5, C 5 of 5) and standing 12 of 18 (A 1 of 6, B 5 of 6,
C 6 of 6). Time to detect a standing person: 22 of 28 within a 10 s window, 25 of 28 within 20 s, 27 of 28 within
30 s; sitting or lying flagged 1 of 12 (2 of 12 at 60 s). Against the page's 63-feature activity model (33 % honest,
walking 2 of 8), this rule separates walking, standing and "resting or empty" without any teaching; it cannot tell
sitting, lying and an empty house apart. *(Joint scaling. Per field the strongest board names the walker's room 14 of
15, Room A 5 of 5; see the correction section.)*

**Where the thresholds come from matters** (`2026-12-22_rule_cross_session.py`). From tonight's own 5-minute baseline
alone (51 windows: fast 0.009, slow 0.084) the result is practically the same: walking 17 of 17, standing 20 of 28 (7
more as walking), empty 18 of 18, lying 6 of 6 and sitting 4 of 6 as resting. From another night's nobody-home
recordings it is not: the fast threshold comes out slightly negative (-0.005 and -0.007, as that statistic's noise
level shifts a little between sessions), so 22 of 28 standing and 5 of 18 empty windows are called walking; the slow
threshold transfers better (0.109 and 0.052). The rule needs no labelled teaching, but it does need the session's own
baseline, which the page records first anyway.

## Replication of the activity rule and the standing result (amendment 4)

**B1, the 2026-12-20 sessions, frozen procedure** (thresholds from each session's own first baseline;
`2026-12-22_rule_replication.py`): walking windows called walking 21 of 22 (95 %; 01:39 2 of 2, 02:07 7 of 8, 22:23
blind tests 12 of 12), but only 1 of the 3 held-out Empty blind tests called resting or empty (2 called walking).
**Fail.** B1b, tonight's 0.016 / 0.084 applied literally: walking 19 of 22 (86 %, 3 called standing), nobody home 3 of
3. **Fail.** Room from the strongest board on walking windows (exploratory): 22:23 blind tests 9 of 9, 01:39 2 of 2,
02:07 4 of 6, tonight 4 of 6. **B2** (another building) and **B3** (standing on another night) were not possible: no
Phase 0 raw recordings are kept, and the other sessions hold no standing person.

**Why the fast statistic's nobody-home level moves** (`2026-12-22_fast_null_level.py`): its centre is a fixed bias of
removing the mean and trend from a 2 s window (-0.011 to -0.044 per link against the theoretical -1/T of about -0.005);
packet loss and gaps do not explain it (correlation with loss -0.01; a version using only pairs inside runs of 5 or
more consecutive packets is practically identical). What moves the thresholds is the tail: occasional motion-like
episodes in some nobody-home recordings, by link and night (99th percentile 0.11-0.18 on white and yellow in 22:23's
Empty test #16 and in tonight's baseline, 0.03-0.05 elsewhere). A 99th-percentile threshold copies whatever happened
in that one baseline. Next session: thresholds as the median plus a few robust spreads and/or motion that persists
over consecutive windows, pre-registered, and a longer baseline.

**C, sturdiness of the standing result inside tonight** (`2026-12-22_standing_sturdiness.py`, exploratory): AUC
standing vs nobody home 0.98-1.00 over block rates 2 / 4 / 5 Hz and trend cuts 0.05 / 0.08 / 0.1 Hz (27-28 of 28
detected; sitting or lying flagged 0-3 of 12); thresholds from the early nobody-home recordings find 22 of 22 late
standing steps, from the late one 6 of 6 early steps; detection 27 of 28 in the first 20 s and 27 of 28 in the last
20 s of a step (no fading). Sturdy inside this night; another night with a standing person is still missing.

## The person already inside: cold start, time to detect, room (J1, G, J3, J4; exploratory)

The real case (D-043): someone went into a room at 10:00, the system is switched on at
11:00 and must say where they are and what they do. No door event, no history, and possibly no empty-house recording of
that deployment.

**G, the statistics on white noise** (`2026-12-22_j1_cold_start.py`; each link's measured per-subcarrier noise level,
300 windows of 50 s through the exact code): fast lag-1 -0.010 per link (99th percentile of the best of 3 links
-0.006), slow lag-1 -0.036 per link (-0.016), the slow value matching the theory of the 0.08 Hz high-pass (-0.037 to
-0.042). Nobody home, same code, four sessions: fast -0.016 to -0.018 per link (more negative than white noise: the
receiver's noise is slightly anti-correlated from packet to packet) with wider tails (99th +0.014 at most); slow -0.012
to -0.035 per link with a 99th percentile of the best link of +0.049 to +0.116: **the empty house has real slow
fluctuations (0.08-2 Hz) that white noise lacks.** Thresholds from noise theory alone (J1a) therefore fail: 24 false
standing and 5 false walking calls in 39 nobody-home windows.

**J1b, each window against its own time-shuffles.** The packets of the window shuffled in time (one permutation for
all subcarriers of a link, so the amplitude distribution and the correlation between subcarriers stay; 100 shuffles
for fast, the 4 Hz blocks shuffled 1000 times for slow); a link fires at z > 5 robust spreads above the shuffled median.
No empty-house recording is used anywhere.

| Rule (thresholds) | Tonight: walking / standing / sitting / lying / empty | 2026-12-20 walks (22) | All 39 nobody-home windows, 4 sessions |
|---|---|---|---|
| J1b-z (own shuffles, z > 5) | 17/17 walking; 20/28 standing (7 walking, 1 missed); 6/6 and 6/6 resting; 18/18 empty | 19 walking, 2 standing, 1 missed | **39/39 resting or empty** |
| J1b-p (above 99 % of shuffles) | 17/17; 14/28 (14 walking); 3/6, 6/6; 18/18 | 21, 1, 0 | 33/39 (1 walking, 5 standing) |
| J1a (white-noise 99th percentiles) | 17/17; 6/28 (22 walking); 0/6; 0/6; 5/18 | 21, 1, 0 | 10/39 |
| V1 (10-min style: baseline median + 5 robust spreads) | 17/17; 20/28 (5 walking, 3 missed); 6/6, 6/6; 18/18 | 20, 1, 1 | 38/39 (1 walking; baselines in-sample) |

So the cold-start rule J1b-z matches the baseline-based V1 without any empty-house recording. Slow drift in a truly
empty house does lift the slow statistic above its own shuffles (median z +0.8 to +2.5 per session, highest 4.8 in the
01:39 session): z > 5 survives, by a thin margin there, and anything looser fires. The fast statistic of empty windows
sits at or below its shuffles (median z -0.6 to +0.4, highest 3.1). J1b-z goes into the next session's
pre-registration as the cold-start rule, scored next to V1 on every block.

**J3, time to detect** (`2026-12-22_j2_j3.py`; joint figure `2026-12-21_J3_time_to_detect`, per-field figure
`2026-12-21_J3_time_to_detect_perfield` with the numbers of the correction section): detection with t seconds of
observation, at a per-decision false alarm of about 1-2 % (thresholds per t from the nobody-home windows), windows
starting 10, 30 and 50 s into each step (this table is the joint scaling; per field: walking 100 % at 2 s, standing
96 % at 6 s, sitting 72 % at 60 s, lying about 0):

| Observation | 2 s | 6 s | 10 s | 15 s | 20 s | 30 s | 60 s |
|---|---|---|---|---|---|---|---|
| Walking (17 steps x 3) | 80 % | 92 % | 94 % | 100 % | 100 % | 100 % | 100 % |
| Standing (28 x 3) | 11 % | 48 % | 73 % | 89 % | 94 % | 97 % | 100 % |
| Standing, redone originals (3 x 3) | 22 % | 56 % | 78 % | 89 % | 89 % | 100 % | 100 % |
| Sitting (6 x 3) | 0 % | 0 % | 11 % | 0 % | 6 % | 11 % | 28 % |
| Lying (6 x 3) | 0 % | 0 % | 0 % | 6 % | 6 % | 0 % | 0 % |
| Nobody home (false alarm) | 1.1 % | 2.3 % | 2.1 % | 2.3 % | 2.4 % | 2.5 % | 2.2 % |

**J4, the room of a standing person** (slow statistic, tonight's 24 standing windows in rooms, 3 variants): the link
with the highest raw value 17 of 24 (A 2 of 8, B 7 of 8, C 8 of 8); the highest z against the window's own shuffles 15;
the highest z against the link's nobody-home windows 13; **the highest rank among the session's standing windows 18 of
24 (A 7 of 8, B 6 of 8, C 5 of 8)**: the per-link rank fixes Room A and costs Room C.

## Small natural movements and breathing, second attempt (amendment 6; both FAILED)

The user did not use a phone or move their hands unusually during the steps (noted at 03:22): the 12 sitting and
lying steps are natural sitting and lying, and the redone originals 9, 13 and 17 were recorded again because they
showed strong movement, cause not established.

**K1, the redone originals** (`2026-12-22_k1_originals.py`): #13 (Room B, standing) moved continuously on its own
board only (white's 2 s lag-1 +0.024 to +0.052 in every 20 s part, the other links at or below 0, white's loss 0.5-1.1 %,
slow 0.50 on white): natural body movement, seen and placed correctly, the night's best example. #17 (Room A, standing)
was raised on all three links all through (medians +0.01 to +0.07, slow 0.43-0.48 on all three), the same all-link
pattern as walking in Room A; orange (Room C's link) was highest and also lost 7-11 % of packets to the Mac's Wi-Fi.
#9 was weak (short bursts on different links, loss rising to 7-8 %). The Mac's Wi-Fi does not move the fast statistic's
level (nobody home with it on and off: the same medians and 0.5-2 % moving ticks) but makes the 2 s values noisier:
in still steps with it on, ticks with 5 %+ loss crossed the motion threshold 9 times (orange) and 4 times (white) as
often as clean ticks. A median score (the activity rule) is not inflated by it; a blip score can be.

**K2, small movements against an empty house** (pre-registered, `2026-12-22_k2_k3.py`): score = the highest z of the
110 s chunk (2 s windows, any link, robust spreads above the link's nobody-home median); the 12 sitting and lying
steps against the 6 nobody-home chunks: **AUC 0.625, exact permutation p 0.22: FAIL** (pass 0.80 and p < 0.05). The
empty chunks' own rare blips (F0) reach the same heights (10.6 and 8.2). Own board alone 0.39; sitting 0.56; lying
0.69; standing 0.67 for comparison; SMARS-style squared weighting 0.51; with the 2026-12-20 baselines added 0.65.
Blips per minute (z > 5, any link) and silent share P0: nobody home 0.13-0.19 (P0 0.994-0.996), **lying 1.01 (P0
0.969)**, sitting 0.28 (0.992), standing 1.01-1.28 (0.95-0.97); on the own board: lying 0.09, sitting 0.09, standing
0.55-0.73. **Exploratory lead, WITHDRAWN after the per-field correction (no blips per field):** the lying excess survives with lossy windows left out (under 5 % loss: 10 blips in 9.5
min against 1 in 13.8 min, exact p about 0.001; under 2 %: 5 in 6.6 min against 1 in 9.7). It sits in 4 of 6 lying
steps (Room B #5 and #16, Room A #12 and #21; none in Room C), mostly on orange (Room C's link), once on the own board.
Orange blips per minute by room (`2026-12-22_lying_blips.py`): lying B 1.66, A 0.29, C 0.00; standing C 1.56 (all 13 of
Room C's standing blips on orange), A 0.48, B 0.47. The two heaviest-traffic lying steps (#16: 32 % of ticks with 5 %+
loss, #21: 24 %; the empty recordings 7-9 %) carry 7 of the 10 blips, and the empty recordings never had traffic that
heavy, so a Mac-side effect is not excluded there; the light-traffic steps #5 and #12 still have 3 blips. Under a Poisson
model, telling one lying person from an empty house at 95 % detection and 5 % false alarm would need about 8 minutes of
observation (sitting about 110 minutes): the next session gives natural lying and sitting 10 minutes per room.

**Study 2b, breathing by the autocorrelation peak** (pre-registered; SMARS's maximal-ratio combining: per subcarrier the
autocorrelation of the 10 Hz power, weighted by its lag-1 value; score = height of the first peak in 2-7.5 s, best of 3
links): **AUC 0.736, exact p 0.062: FAIL.** Sitting alone 0.89, lying 0.58; prominence 0.33. The sanity check shows
these are not breathing peaks: almost every "first peak", in steps and empty chunks alike, sits at 2.0-2.4 s (25-30 per
minute), the bottom edge of the range, where resting breathing is 12-20 per minute (3-5 s). Variant 2, the slow
statistic with SMARS's squared weighting over 110 s: worse than plain (sitting 0.31 against 0.83, lying 0.36 against
0.58, standing 1.00 both). Side observation (counted variant, 6 against 6): the plain slow lag-1 over 110 s separates
sitting from empty at AUC 0.83, against 0.72 with 50 s windows: longer observation may help a sitter.

**Orange's line and Room B** (`2026-12-22_orange_line_probe.py`, exploratory; positions not recorded): at the Room B
marks orange responds at all three (slow +0.10 to +0.52, circles +0.12 to +0.17) about as much at the far mark as at
the near one, with a repeatable resting-level change only at B1 (-2.5 dB, both rounds) and a similar one at A3; white
does not respond to any Room C mark. Orange's 0.1-0.6 Hz spectrum: peaks over the band median +1.3 to +4.7 dB in the
sitting and lying steps against +1.5 to +3.1 in empty chunks (4 of 12 above the empties' maximum where about 2 would
be by chance; frequencies scattered): no breathing peak. Orange's 0.1-0.6 Hz power was 6-8 dB above every empty chunk
in #16 and about 3 dB in #21, the two heaviest-traffic lying steps.

## Where each activity lives: the spectral fingerprint (G2)

**Per field (the version to use; figures `2026-12-21_G2_spectrum_RoomA_perfield`, `_RoomB_perfield`, `_RoomC_perfield`).**
Level relative to nobody home (dB), each recording divided by its own 20-40 Hz floor, median over the steps:

| Room, group | 0.05-0.15 Hz | 0.15-0.5 Hz | 0.5-3 Hz | 3-30 Hz |
|---|---|---|---|---|
| A lying / sitting | -0.5 / +0.2 | -0.2 / +0.5 | -0.3 / +0.4 | -0.3 / +0.4 |
| A standing / walking | +14.1 / +17.3 | +11.3 / +15.1 | +1.3 / +9.1 | -0.4 / +3.1 |
| B lying / sitting | -0.8 / +0.9 | -0.8 / +0.6 | -1.1 / -0.3 | -0.8 / -0.1 |
| B standing / walking | +15.3 / +14.6 | +10.3 / +14.0 | +1.4 / +9.1 | +0.5 / +3.6 |
| C lying / sitting | +0.8 / +0.7 | +1.1 / +0.1 | +1.2 / -0.4 | +0.9 / -0.3 |
| C standing / walking | +10.2 / +15.8 | +8.7 / +12.9 | +1.1 / +7.6 | +0.5 / +2.2 |

Room A's own board now shows walking as clearly as the others (+9 dB at 0.5-3 Hz, against +1.8 with the joint scaling).
Sitting stays within 1 dB of the empty house in every band on the median spectrum (2 steps per room): its excess is
small and slow, which the lag-1 statistics pick up better than band power. The joint version follows for the record.


`2026-12-22_g2_spectra.py`, figures `2026-12-21_G2_spectrum_RoomA/B/C`: Welch spectra (50 s segments, median over
subcarriers) of the per-packet normalised amplitude on each room's own board, each recording divided by its own 20-40
Hz noise floor (white's level changed between recordings by up to 12 dB; the raw table is in the script's output).
Level relative to nobody home (dB), median over the steps (2 sitting, 2 lying, 8 standing, 5 walking per room):

| Room, group | 0.05-0.15 Hz | 0.15-0.5 Hz | 0.5-3 Hz | 3-30 Hz |
|---|---|---|---|---|
| A lying / sitting | -0.5 / -0.3 | -0.8 / +0.2 | 0.0 / +0.6 | +0.2 / +0.7 |
| A standing / walking | +9.1 / +7.8 | +5.8 / +5.3 | +0.3 / +1.8 | -0.2 / -0.1 |
| B lying / sitting | +2.0 / +1.3 | -0.9 / +1.8 | -0.7 / 0.0 | -0.7 / 0.0 |
| B standing / walking | +15.2 / +13.8 | +8.8 / +11.5 | +1.4 / +7.8 | +0.5 / +3.0 |
| C lying / sitting | 0.0 / 0.0 | +0.4 / -0.3 | +1.1 / -0.3 | +0.8 / -0.3 |
| C standing / walking | +6.5 / +13.7 | +6.4 / +11.4 | +0.9 / +6.3 | +0.4 / +1.6 |

Walking lifts everything from 0.05 Hz to about 10 Hz; standing only below about 1 Hz (body sway); sitting and lying
stay within about 2 dB of the empty house in every band, the breathing band included. The empty-house line itself rises
towards low frequencies (a few dB from 1 Hz to 0.04 Hz), and on white it shows a small bump near 0.4 Hz with nobody
home: an environmental source in the breathing band.

## What limits the sensitivity, and why Room A moves every link (L; superseded by the per-field correction above)

**Noise floor against RSSI** (`2026-12-22_noise_vs_rssi.py`): over the whole night, in still 10 s windows, the
white-noise floor of the normalised amplitude (from consecutive packets) against the link's RSSI. A receiver-noise limit
would make it rise 1 dB per dB of RSSI lost. It does not: orange -0.15 to -0.30 dB per dB over -68 to -58 dBm; white
-0.5 (Wi-Fi off, -66 to -61) and +0.6 (Wi-Fi on, -67 to -54); yellow +0.8 (-58 to -50). The raw int8 CSI stays at a
median |CSI| of about 25-27 units on every link at every RSSI (the automatic scaling), so int8 rounding alone would give
about -36 dB per subcarrier; the measured floor is about -25 dB (orange and white -28 to -23, yellow -27 to -15), a
per-packet error proportional to the signal. Against that floor, on the own board over 110 s: walking's motion power
in 0.08-10 Hz is +4 dB above the noise, standing -6 dB, sitting and lying below -30 dB; the slow statistic's excess
over the empty house is walking -1.7 dB, standing -2.4, sitting -13.6, lying -20.3, with the detection threshold near
-11 to -6 dB.

**Two-leg sketch** (`2026-12-22_l_two_leg_model.py`): the moving part of link k relative to its direct path scales
like (d_k / (r_Tk r_R))^2 with wall and door losses (concrete 10 dB, wooden door 3 dB; fixed, not fitted), positions
from the sketch (+-1 m). The one number chosen by comparison is pink's east-west position in the Entrance (not
recorded): with pink about 2.5 m east of the hallway's west wall (near the Entrance door) the model gives the measured
walking profiles (orange / white / yellow, dB below the strongest): Room A 0 / -6 / -3 against measured -1 / 0 / 0,
Room B -6 / 0 / -23 against -5 / 0 / -16, Room C 0 / -28 / -23 against 0 / -24 / -24 (squared error 61 dB^2, other
positions 88-422). Reading: the shared leg cancels between links; ~~yellow's own direct path is then the shortest (about
2 m), so its relative sensitivity is the lowest even for people in its own room~~ (withdrawn, see the correction at the
end of this paragraph). The setup sheet's "at least 3 m from
every transmitter" would instead put pink under Room B: the measured positions decide. *(Correction of
2026-12-22 about 21:35, S30: pink did stand near the hallway door (noted on 22 December; S27), and yellow's direct path is
the shortest (about 1.9 m) with the highest level (-55 dBm), but over four sessions with each field scaled on its own
yellow's own-room ratio is not the lowest: walking -2.7 dB and standing +1.6 dB against white's -3.1 and +2.0 and
orange's -7.8 and -1.1. Room C on orange is the weakest room, as the sketch itself also gives.)*

## A room rule with no teaching (H; exploratory)

`2026-12-22_h_labelfree_room.py`: per link, the room model's slow-variation feature as its rank among the session's
own walking windows (no room labels); the room of the link with the highest rank, "Hallway" when all three ranks are
above h. h = 0.35 was fixed on the 02:07 session (8 of 8 there) and applied unchanged: 22:23 blind tests 10 of 12,
tonight 7 of 8, **17 of 20 on the sessions h never saw, 25 of 28 in all (Room A 6 of 7, B 6 of 7, C 6 of 7, Hallway 7
of 7)**; z-scores instead of ranks give the same. For comparison, leave-one-session-out LDA (which uses the other
sessions' room labels): page features 24 of 28, per-session z-scores 27, per-session ranks 28. Its only need is a short
calibration walk through all rooms (no labels), so that each link's rank has a reference: now block F's rule H at the
second place. A design check found a calibration walk of about 30 s per place as good as ranking among all walks (14
of 16 either way; `2026-12-22_f6_calibration_check.py`).

## People count, a forecast by adding recordings (I, I2; exploratory, not a measurement)

For small movements the amplitude changes add, so two-person windows were approximated by adding the fluctuations of
two one-person windows (per link and subcarrier; the noise is added twice, shadowing ignored), with patterns from one
half of the walks and test sums from the other half only. **Unmixing average powers fails** (`2026-12-22_i_two_people.py`):
one walker named exactly right in 2-3 of 9 (and 1-3 of 6 in the other direction), two walkers in two rooms 4-7 of 27,
three walkers 0-4 of 27; Room A spreads over all links, a walker's power changes about tenfold with the distance to its
board, and link noise moves between recordings. **Time instead of averages** (`2026-12-22_i2_time_features.py`): the
three links of ONE real walker are already nearly uncorrelated over time (pairwise correlation of per-second log power
+0.04 to +0.10), so independent time courses do not count people (AUC 0.44-0.54); quiet moments do, modestly: two walkers
in the same room against one (with the doubled-noise control), 10th percentile / median of per-second motion AUC 0.73,
share of quiet seconds AUC 0.79 (total power 0.67-0.72; 0.80 per field). Real two-person recordings are the only test:
block E registers the share of quiet seconds, two walkers in one room against one, pass at AUC 0.70. A design check of
22 December: with this rule a sitting person leaves 98-100 % of seconds quiet, as an empty house does, so it cannot
count sitting people.

## Nobody-home episodes and a robust threshold (F0; exploratory; the episodes are WITHDRAWN: none per field)

`2026-12-22_f0_episodes.py`: in the 9 nobody-home recordings of the four sessions, 10 runs of 2 s windows above the
recording's median + 5 robust spreads on a link: every one a 2-3 s blip on ONE link, none on two links together, none
with a static step; 2 within 20 s of a recording's start or end (the user leaving), 1 with 22 % packet loss, 7 brief
movements from elsewhere at any time. Biggest: 2026-12-20 23:15:27 (yellow), 2026-12-21 22:44:18 (orange), 22:35:24
(yellow), 2026-12-22 00:47:22 (orange) and 00:48:41 (white), 2026-12-20 02:27:52 (orange). The page's 2 s "Room C" blip in
Empty test 2 is the 00:47:22 episode; the two Empty tests of 22:23 that the frozen rule called walking were not episodes
but plain noise scraping over a threshold of -0.009. Robust thresholds from each session's own baseline
(`2026-12-22_rule_robust.py`, 3 variants): **V1, median + 5 robust spreads**: no false alarm in the 15 held-out
nobody-home windows (3 on the other nights, 12 tonight), walking 20 of 22 on the other nights, tonight walking 8 of 8 and
standing 20 of 30; the frozen 99th percentile called 2 of the 3 other-night Empty tests walking; a persistence rule
(half the ticks of a window above the per-tick 99th percentile) gave walking 19 of 22, standing 27 of 30, but 2 false
calls in tonight's 12. V1 with a 10-minute baseline is pre-registered.

## Side study: door passages as events (F; memory of a past event, not sensing)

This is not part of the core results: it remembers how a person entered, it does not sense a person already inside.
`2026-12-22_door_events.py`, figure `2026-12-21_door_passages`: per 0.5 s tick and link m = lag1 / (1 - lag1); entry =
the last 5 s of motion in the 25 s before a step, exit = the first 5 s of motion in the 20 s after it; the top link's
room if it beats the second by 1.5, else "no door". 12 variants were tried on the steps before 01:00 (development: room
steps entries 17 of 28, exits 20 of 28); the rule was frozen in amendment 5 (commit c5bdc03) and run once on each
held-out set. **Tonight from 01:00: entries 18 of 27, exits 19 of 27 (pass mark 2 of 3: met, entries exactly at it);
Room A 2 of 9 and 2 of 9, Room B 7 and 8 of 9, Room C 9 and 9 of 9. The 2026-12-20 sessions: 14 of 17 and 14 of 17**
(deviation: the first run scored the 22:23 room blind tests as "no door" because they carry their room as the test's
truth; the scoring was fixed and rerun once, the rule unchanged). A tracker built on the rule held 19 of 36 still steps
but claimed a room 96 % of the time with nobody home (it has no exit), so it was not pursued.

## Model comparison and ablations (exploration A, B)

A helper session compared 8 models (the page's shrunk LDA, nearest centroid, logistic regression, k-NN, random Fourier
features, random forest, gradient boosting, a one-layer MLP; all numpy, tuning only inside nested inner splits) on 5
feature sets (the room model's 3, the page's 63, 33 door-independent, slow 3, static 30), whole steps held out
(`2026-12-22_explore_AB.py`; figures `2026-12-21_AB_task1_room`, `_task2_walking`, `_task3_standing`, `_task4_board`,
`_task5_distance`, `_ablation`, `_permutation`). Variants: 39 exploratory pairs for the room task per scheme, 31-33 for
the others. **Nothing beats the simple rules beyond noise.**

| Task (steps, chance) | Primary (pre-registered) | Best exploratory | Honest inner-CV pick |
|---|---|---|---|
| Room for a walker (28, 7) | LDA on P: 26/28 leaving one walk out, 24/28 leaving one session out (permutation p <= 0.001) | nearest centroid on raw slow 3: 28/28 both (McNemar p 0.50, 0.125; 1.0 after Bonferroni; one-session-out window accuracy +0.12, p about 0.04 after correction) | 28/28, 24/28 |
| Walking vs still (26, 18) | motion-share rule 26/26 | logistic on door-independent 33: 23/26 | 21/26 |
| Standing vs sitting / lying (18, 12) | LDA on slow 3: 15/18 (permutation p 0.012) | k-NN / boosting on slow 3: 16/18 (n.s.) | 13/18 |
| Nearest board, standing (22, 6) | LDA on slow 3: 14/22 | MLP on door-independent 33: 16/22 (n.s.) | 15/22 |
| Distance bin, small circles (9, 3) | - | at or below chance (leave one step out recognises the circle's room: anti-learning) | 0/9, 3/9 |

Ablations and permutation importance: slow variation carries almost everything; **static features hurt every task**
(removing them helps); white and yellow matter most, orange least. Room A and Room B, whose doors face each other across
the hallway, each raise the other's board next (A walking: white +0.85; B walking: yellow +0.88 in the room model's
features), which is where all the room confusions are (A with B); Room C barely registers on the other links. Room A's
marks are the nearest-board failure (1 of 6, answered as the receiver in 4). No 1D-CNN was run (no deep-learning
library installed).

## Every study and check of the night

Values as each study was run: those run before the per-field correction show the joint scaling (their per-field values
are in the correction section).

| # | Question | n | Chance | Result | Registered? |
|---|---|---|---|---|---|
| P1 | Activity, page's 63 features (leave one step out) | 26 steps | 31 % | 9 of 26 | analysis plan |
| P1 | Walking vs still, motion-share rule | 26 | 31 % | **26 of 26** | analysis plan |
| P1 | Standing vs sitting / lying, slow variation | 18 | 12 of 18 | 15 of 18 | analysis plan |
| P1 | Sitting vs lying | 12 | 6 | 8 of 12 at best | analysis plan |
| P1 | Still person vs nobody home (page features) | 20 | 18 of 20 | both empties wrong | analysis plan |
| P1 | Room for a walker, pooled model (installed) | 16 walks + 12 blind | - | 15 of 16, 12 of 12 | D-040 |
| P2 | Distance bin, still | 22 | 8 | 9 of 22 at best | analysis plan |
| P2 | Nearest board, still | 22 | 6 | 14-16 of 22 | analysis plan |
| P2 | Distance bin, small circles | 9 | 3 | 4-6 of 9 | analysis plan |
| S1a | Door change at the Mac | 23 visits | AUC 0.5 | 0.12-0.66; **fail** | yes |
| S1b | Occupancy tracker (replay with gaps) | 36 still steps | - | 18 of 36 at best; **fail** | yes |
| S2 | Breathing band (cross-subcarrier ratio) | 40 vs 18 chunks | AUC 0.5 | AUC 0.78; **fail** (detects standing) | yes |
| S3 | Sensing-SNR distance rule | 18 predictions | about 6 | 2 of 18; **fail** | yes |
| D | Floor-plan tracker (gap-free) | 36 still steps | - | 15 of 36, nobody home 100 %; **fail** | yes (amendment 3) |
| F | Walking cadence | 17 walks | - | 4 of 17; **fail** | yes (amendment 2) |
| x | Static change between still steps vs own door | 17 pairs | AUC 0.5 | AUC 0.83-0.96 (confounded) | exploratory |
| x | Slow lag-1, standing vs nobody home | 28 vs 24 | AUC 0.5 | **AUC 1.00** | exploratory |
| x | Slow lag-1, sitting / lying vs nobody home | 12 vs 6 | AUC 0.5 | 0.72 / 0.67 (n.s.) | exploratory |
| x | Lag-1 order of distance, small circles | 3 rooms | 1 in 6 each | A, C ordered (bootstrap 100 %, 96 %); B not | exploratory |
| x | Training-free activity rule | 75 windows | - | walking 17/17, standing 21/28, empty 18/18 | exploratory |
| x | Room across sessions, per-session ranks | 28 walks | 7 of 28 | **28 of 28** (page features: 24 of 28) | exploratory |
| x | Posture from the way in and out | 12 | 6 | 6 of 12 | exploratory |
| B1 | Activity rule replicated, other nights, frozen procedure | 22 walks, 3 empties | - | walking 21/22, empties 1/3; **fail** | yes (amendment 4) |
| C | Standing result, sturdiness grid | 28 vs 18 | AUC 0.5 | AUC 0.98-1.00 in all 9 settings | exploratory |
| M | Noise anatomy; joint-subcarrier detectors (16 variants, picked on half) | 12-24 windows | AUC 0.5 | field-contrast noise found; A6 held-out 0.50 / 0.67: no gain | exploratory |
| S | Natural sitting per field, settling cut (85 s) | 6 vs 6 | AUC 0.5 | **AUC 0.92 plain, 1.00 smooth projection**; cold start 4 of 6 | exploratory |
| F0 | Nobody-home episodes | 9 recordings | - | 10 single-link blips (joint); none per field: **withdrawn** | exploratory |
| V1 | Robust thresholds (median + 5 robust spreads), 3 variants | 22 walks, 15 empties | - | walking 20/22, no false alarm | exploratory |
| F | Door passages as events, frozen rule (side study) | 27 + 17 room steps held out | 1 in 3 | entries 18/27 and 14/17, exits 19/27 and 14/17 (pass 2/3, met); Room A 2/9 | yes (amendment 5) |
| K1 | What moved in the redone originals | 3 steps | - | #13 own board, #17 all links (body); Wi-Fi adds noise, not level | exploratory |
| K2 | Small natural movements vs an empty house | 12 vs 6 chunks | AUC 0.5 | AUC 0.63; **fail** | yes (amendment 6) |
| 2b | Breathing by the autocorrelation peak (SMARS) | 12 vs 6 chunks | AUC 0.5 | AUC 0.74; **fail** (peaks at the 2 s edge) | yes (amendment 6) |
| x | Lying blips per minute vs nobody home | 9.5 vs 13.8 min clean | - | 10 vs 1 (joint); none per field: **withdrawn** | exploratory |
| G | The statistics on white noise | 300 windows | - | slow -0.036 as theory; the empty house is above it | exploratory |
| J1 | Cold start: each window vs its own shuffles, 4 variants | 75 + 22 + 39 windows | - | **0 of 39 false alarms**, walking 36/39, standing 20/28 | exploratory |
| J3 | Time to detect | 51-84 windows per class | - | walking 94 % in 10 s, standing 73 % in 10 s, 97 % in 30 s | exploratory |
| J4 | Room of a standing person, 3 variants | 24 | 8 | raw 17/24; per-link rank 18/24 (A 7/8) | exploratory |
| G2 | Spectral fingerprint per room | 41 steps, 6 empty | - | sitting and lying within 2 dB of empty in every band | descriptive |
| H | Room with no teaching (per-link ranks), 2 variants | 28 walks | 7 | **25/28; 17/20 unseen sessions** | exploratory |
| I | Two people by adding recordings, 2 rules x 2 directions | 15-27 scenes per kind | - | unmixing fails (2 rooms exactly 4-7/27) | exploratory forecast |
| I2 | Count from time courses, 4 scores | 15 vs 30-75 scenes | AUC 0.5 | link correlation 0.44-0.54; quiet moments 0.73-0.79 | exploratory forecast |
| L | Two-leg physics sketch, pink's position scanned | 3 room profiles | - | fits with pink near the Entrance door (1 number chosen) | exploratory |
| x | Noise floor against RSSI | 412-619 windows per link | slope -1 if receiver noise | -0.3 to +0.8: proportional error | exploratory |
| A/B | Model comparison, 8 models x 5 feature sets | 28 / 26 / 18 / 22 / 9 steps | as listed | nothing beats the simple rules beyond noise | exploratory |

## What works, what does not, what to record next

**Works:** walking vs still (the motion detector, 26 of 26, and the training-free rule, 17 of 17 with 18 of 18 empty
chunks clean); **the cold-start version of that rule, with no empty-house recording at all (each window against its own
time-shuffles: no false alarm in 39 nobody-home windows of four sessions; exploratory)**; the room of a walker (pooled
model 15 of 16 walks it never saw, 12 of 12 blind tests; per-session calibration 28 of 28 across three sessions; with no
room labels at all, 25 of 28, exploratory); a **standing** person against an empty house (two independent methods, AUC
0.93-1.00, 73 % within 10 s and 97 % within 30 s, no teaching), with the room from the strongest board in B and C and
from per-link ranks in A; a moving person nearer or farther from the board in Rooms A and C (exploratory, one round).
The Mac's Wi-Fi was the cause of the packet-loss bursts (D-039).

**Does not work (through closed doors with these boards):** a lying person (presence, room, breathing: two more
pre-registered tests failed, small movements AUC 0.63 and breathing by the autocorrelation peak 0.74; the spectra stay
within 2 dB of the empty house); a sitting person by the registered tests as they were run (joint scaling; per field,
sitting is a lead, below); distance bins for a still person; a calibrated distance law; the room model's static features
(they follow door and board states); holding a room for a still person without an exit signal; cadence; counting people
by unmixing average powers (forecast). Room A was the weak room only under the joint scaling (the field contrast on
yellow; "too short and strong" was withdrawn); per field its walks are named 5 of 5, a standing person there is still
the hardest (3 of 8), and its door faces Room B's.

**Leads (exploratory, to be tested):** natural sitting is visible per field (85 s windows, AUC 0.92 plain and 1.00 with
the smooth projection; the registered tests ran on the joint scaling and failed); the lying blips were withdrawn;
quiet moments count two walkers in one room at AUC 0.80 per field (simulation; not sitting people); the floor of the measurement is a per-packet
error proportional to the signal, so a shorter person-to-receiver leg and a weaker direct path should help (+16 to +17
dB predicted for Room B with pink at its south wall, block D; S30 and S31: that spot likely costs Rooms A and C).

**Page (branch `page/2026-12-22-proposals`, not merged):** the live activity rule
as pre-registered (V1, walking above 0.05, strongest board), movement cues with saved times, a 10-minute step, the Wi-Fi
and Bluetooth warnings, Train leaving out only the replaced steps, blind tests naming a room only if it was named for at
least 10 % of the test, Clear model only unloading at another place, and a launcher for the second place; a replay with
the page's own code agrees with the offline per-field rule in 63 of 63 steps tonight and 14 of 15 on 2026-12-20 22:23
(`phase1/analysis/2026-12-22_rule_replay_check.py` on the branch).

**Next session:** `docs/results/2026-12-22_next_session_preregistration.md` (revised before any new data; its scoring
frozen as code) and the step sheet `docs/test_day_next_session.md` (a draft): natural sitting first
(block A), lying (B), walking and standing with Empty tests between (C), every nobody-home recording with the user out of the
building, the Mac's Wi-Fi and Bluetooth off; V1 with a 10-minute baseline and the cold-start rule J1b-z on every block;
about 2 h 25 min. Options G, D, D2, H, 9a, 15a and 22a are extra. The helper scenes (block E) and the second
place (block F, `docs/test_day_second_place.md`) are days of their own.

## Figures

`docs/results/img/`: `2026-12-21_whole_night` (the night at a glance), `_tracker_timeline`, `_pca_static_epoch`,
`_pca_static_room`, `_pca_doorfree_room`, `_pca_doorfree_epoch`, `_learning_curve`, `_s1a_door_changes`,
`_s1b_tracker_timeline`, `_s2_roc`, `_s2_scores`, `_s2_example_spectra`, `_s3_distance_rule`, `_lag_check`,
`_spectra_bands`, `_zones_untested`, `_J3_time_to_detect`, `_G2_spectrum_RoomA`, `_G2_spectrum_RoomB`,
`_G2_spectrum_RoomC`, `_G2_spectrum_RoomA_perfield` (and B, C), `_J3_time_to_detect_perfield`, `_field_contrast`, `_scaling_finding`, `_sitting_perfield`, `_door_passages`, `_AB_task1_room` to `_AB_task5_distance`, `_AB_ablation`, `_AB_permutation`, `_night_timeline` (the whole night: truth above, the no-baseline rule below), `_activity_by_size` (each activity on the slow smooth projection, 30-100 s), `2026-12-22_ml_vs_rules` (the rules against the best trained model, task by task), `2026-12-22_receiver_pattern` (the receiver's fixed packet-level pattern: the same subcarriers on every link and night, S18), `2026-12-22_packet_rate_snr` and `_packet_rate_auc` (what the packet rate buys, S20; 250 per second marked as an extrapolation), `2026-12-22_board_coverage` (which board sees a person in which room, one board alone, S21)
(SVG and PNG).
