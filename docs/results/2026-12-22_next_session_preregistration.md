# Pre-registration for the next session (written 2026-12-22 about 03:00, revised about 04:00 and 04:30, before any new data)

Builds on the 2026-12-21 session (`docs/results/2026-12-21_posture_distance.md`). Everything below is fixed now;
results that depart from it are reported as deviations. Earlier versions are in the git history (commits 645d138,
37e1fc0). **Revision of about 04:30** (still before any new data): every statistic is computed on amplitudes scaled
**per training field** (each packet's legacy LTF and HT-LTF divided by their own means, as the page's parse_record
does); the night's offline analyses had scaled both fields together, which added a receiver-made noise of 8-13 dB on
yellow and on white with the Mac's Wi-Fi on (study M). The core aim (D-043) is a person who is already inside when the
system starts: the session tests natural sitting first, then the activity rule and the room of a walker, all frozen.

## 0. Processing, statistics and thresholds (fixed now)

- **Scaling:** per training field, 107 subcarriers (k = +1 of the legacy field left out), amplitude.
- **Fast statistic:** per link, lag-1 autocorrelation of each subcarrier over 2 s of consecutive packets (mean and linear
  trend removed), averaged over subcarriers; a window's value is the median over its 2 s values; best of 3 links.
- **Slow statistic (plain):** per link, 4 Hz block means, high-pass at 0.08 Hz, lag-1 per subcarrier, averaged; best of 3.
- **Smooth projection:** the same, after projecting each 4 Hz block on cosines of orders 1-3 across the subcarriers of
  each training field separately (6 components; code `2026-12-22_m_noise_anatomy.py`, `cosine_basis(3)`).
- **V1 (with an empty-house recording):** median + 5 robust spreads (1.4826 x MAD) of the 50 s windows (every 5 s) of a
  10-minute baseline. **J1b-z (no empty-house recording):** a window against its own time-shuffles (100 for fast, 500 for
  slow blocks; one permutation for all subcarriers of a link), z = (real - shuffled median) / (1.4826 x shuffled MAD),
  a link fires at z > 5.
- **Activity rule:** present if the fast or the slow statistic fires (V1 or J1b-z); a present window is **walking if the
  fast statistic is above 0.05** (a fixed magnitude, chosen on the 2026-12-21 and 2026-12-20 data: 36 of 39 walking and
  4 of 28 standing windows above it), else "present, still".
- **Strongest-board room rule:** for a window called walking, the room whose door board has the highest fast statistic
  (orange Room C, white Room B, yellow Room A). The Hallway is out of scope for this rule (no Hallway walks are scored).
- **Chunks:** person recordings and Empty tests lose their first 60 s by rule; the rest is cut into 2-minute chunks.

## Rules for every recording

The Mac's Wi-Fi off, the Mac's Bluetooth off, the phone in flight mode (or out of the house), for person and Empty
recordings alike (D-039). Doors latched (D-024); boards never in a room (D-033); D-015 for the cells. One-person
recordings with nobody else in the house. During Empty recordings the person is out of the house, or at one fixed spot
that is written into the session notes. Before anything else, measure with a tape and write into the site file (D-035):
pink's spot (from the Entrance's west wall and from the hallway door), each board's spot along its wall, the Entrance's
size, the beds, and the direction of each mark row. Instruction for natural sitting and lying: "sit (or lie) as you
naturally would, no phone, no effort to move or to keep still".

## Analysis code (added 2026-12-22 about 08:45, before any recording)

The next session is scored by `phase1/analysis/score_next_session.py` at commit 307a540: its primary numbers are
whatever that commit prints for the session's step map (the page's segments mapped to the plan's steps after the
session; a step neither mapped nor declared lost, or a segment neither mapped nor declared extra, stops the script). Any
later change to the script is a deviation and is listed as such. Its dry run on 2026-12-21 (stand-in steps; output in
`phase1/analysis/frozen/dry_run_2026-12-21_output.txt`) only shows that it runs; it is not a result.
*Updated 2026-12-22 about 09:10, before any recording, from 6716be4 to badcacc:* the statistics were made callable as pure
functions and checked against the verified code they were copied from and against the page's own scaling by
`phase1/analysis/test_score_next_session.py` (93 checks on four windows of 2026-12-21 and every link: code equal to
1e-9, the page's per-field scaling to 1e-6; output in `phase1/analysis/frozen/test_score_next_session_output.txt`); the
secondary loss reading below was added; block H prints its caveat line. No number of the primary reading changed.
*Updated 2026-12-22 about 09:25, before any recording, from badcacc to 391b535:* the loss redo rule below (the step map
declares originals as "loss_redo <step>"; the script checks them against the sidecar and prints every pair). No number
of the primary reading changed (the dry run prints the same).
*Updated 2026-12-22 about 09:35, before any recording, from 391b535 to cc590ad:* block H's second descriptive measure (the
amendment in block H). No number of the primary reading changed.
*Updated 2026-12-22 about 09:20, before any recording, from cc590ad to 307a540:* the scorer of the Hallway option (block C).
No number of the primary reading changed.
*Added 2026-12-22 about 09:40, before any recording of blocks E and F:* blocks E and F are scored by
`phase1/analysis/score_helper_and_second_place.py` at commit d940198, with the same strictness (the step map checked
against the plan, every segment a step or extra, loss redos checked against the sidecar). Its equality test
`test_score_helper_and_second_place.py` passes all 115 checks: the quiet seconds equal the registered i2 code exactly on
the same amplitudes (and the amplitude cache i2 read, within its float16 storage); rule H's feature replayed at the pinned
page commit 423629a equals the H study's feature cache, and the page installed now equals the pin; rule H's answers equal
the H study's window by window; block C's rules as block F applies them equal block C's code. Dry runs on 2026-12-21
(labelled, not results) are in `phase1/analysis/frozen/`. The times in these dated notes are approximate; the commit
times in git are exact.
*Updated 2026-12-22 about 09:55, before any recording of block E, from d940198 to 7898766:* E1-E3 are expected at 360 s,
and block E prints the descriptive per-link table (no rule); no registered number is computed differently. The equality
test passes all 115 checks again.
*Updated 2026-12-22 about 10:15, before any recording of blocks E and F, from 7898766 to a725e8c:* block F's walking mark
as amended below, with its fixed line; the step-map checks brought in line with `score_next_session.py` (a step cut short
is noted and what was recorded is used, as registered for block A; a segment id must be a number; a loss-redo original
must be a recording of its step and recorded before its redo; the walks' order is noted). Nothing else changed.
*Updated 2026-12-22 about 10:30, before any recording, from 307a540 (main session) and a725e8c (blocks E and F) to
7a73b00:* both scorers refuse an unconfirmed draft step map (a map that still holds a "_draft" or "_to_confirm" key);
nothing else changed. Every stop of both scorers is tested (`test_scorer_stops.py`, 80 checks on synthetic sessions in
the real mode, and the three dry runs on 2026-12-21 end to end). **The reporting format is fixed before any recording
too:** each result is written into its template in `docs/results/templates/` (the scorer's tables in its own order and
words, the primary readings first, the descriptive ones marked, a fixed place for deviations), and the way from the
page's files to the result is `docs/after_the_session.md` (draft step map, confirm, score).
*Updated 2026-12-22 about 11:10, before any recording, from 7a73b00 to db6302d:* both scorers print each link's measured
rate per step and stop above 150 a second (the seatbelt of section R); block R's analysis
(`2026-12-22_r_rate_block.py`) is frozen with section R. Nothing else changed: the equality tests pass 93 of 93 and 115 of
115, the stop test 83 of 83 with the three dry runs.
*Updated 2026-12-22 about 22:35, before any recording of block E, from db6302d to 1340488:* block E prints the secondary
plane-share reading of the amendment in block E (yellow, E2 below E1, AUC at least 0.70, with its size line); its power
forecast is `2026-12-22_e_plane_power.py` (output beside it). Nothing else changed: the equality test passes 115 of 115
and the stop test 88 of 88 with the three dry runs (output identical to the frozen one apart from the run times). Block
E's dry run on 2026-12-21 was run again (`frozen/dry_run_E_2026-12-21_output.txt`); it now also shows the rate line that
db6302d added, which the frozen copy predated. Block L's analysis (`2026-12-22_l_long_lying.py`) is frozen with section
L at the same commit; its dry run on 2026-12-21's 2-minute stand-ins is in `frozen/dry_run_L_2026-12-21_output.txt`.
**Amendment of 2026-12-22 about 09:20 (before any recording): the redo rule for packet loss.** When a step ends, its
line in the page's "Notes and events" panel is read. If it says "TXn lost N % of packets" with N above 10 for any link,
that step is recorded again at once, whatever the page answered and whatever the step was; no other reading of the page
decides a redo for loss. At most one redo per step: a lossy redo stays and is reported as it is. The redo takes the
original's place in both readings; the original is listed in the step map under "extra" as "loss_redo <plan step>", and
the script checks from the sidecar's per-step loss (the page's own count) that the original really had a link above 10 %
over the step, and stops if not; it prints every such pair (original and redo, loss per link, and what the registered
rule said for each). This does not contradict "nothing is excluded for loss": the primary reading excludes nothing by
analysis; a step re-recorded on the spot under this rule is a recording decision made before any result is computed.
Redos for any other reason (a mistake, someone came in) stay as before: declared in the step's note on the night and
mapped as lost or extra with the reason. Expected effect, from the sidecars' per-step loss: on 2026-12-21, 0 of the 36
steps recorded with the Mac's Wi-Fi off would have been redone, and 1 of the 28 with it on (#18, orange 12 %, which was in
fact recorded again that night as #32); on 2026-12-20, 2 of 16 at 22:23 (the Empty tests #9 and #10), 1 of 9 at 02:07,
0 of 3 at 01:39.
**Amendment of 2026-12-22 about 09:05 (before any recording): packet loss.** The primary reading is unchanged: nothing is
excluded for loss, and it alone carries every pass or fail. One secondary reading is added, descriptive, without any
verdict: the same tables with every scored window or chunk left out in which any link lost more than 10 % of its packets
over that window or chunk. That is the page's own interference guard number (D-036, LOSS_ON = 0.10) applied over the
scored span instead of over 3 s, because the guard's 3 s trigger would remove 17 % of 2026-12-21's windows recorded
with the Mac's Wi-Fi off (23 % with it on, 25-37 % on 2026-12-20), while 10 % over the window removes 0 of 54 there (3 of
100 with the Wi-Fi on). Per block it prints k of n with the removed windows named; for block A, the AUC without the
removed chunks, without a p value. It can explain a failure (it fell in a lossy window); it cannot turn a failed mark into
a passed one. Expected effect: with the Mac's Wi-Fi and Bluetooth off, nothing is removed.
**Clarifications made while writing the text as code** (the text was open on these points; each is resolved as follows):
1. V1 is applied to the best-of-3 value of each statistic (thresholds from the baseline windows' best-of-3 values), as in
   the night's code; J1b-z fires per link, as written.
2. The baseline (step 2) also loses its first 60 s before V1's windows (the step sheet: "the first minute of every
   10-minute recording is not counted").
3. J1b-z uses 500 slow shuffles as written (the night's cold-start study had used 1000) and 100 fast shuffles.
4. An Empty test "called resting or empty" means: not present (no V1 threshold exceeded, or no link firing for J1b-z).
5. Block C's room mark counts a walk as right only if it is called walking and its strongest board is its room (the room
   rule names a room only for windows called walking); the strongest board of every walk is printed as secondary.
6. Block A's "room of a sitter": the link with the highest median projection over the recording's chunks.
7. Block A's "time to detect": J1b-z on the projection over the first 30, 60, 120 and 300 s after the first 60 s, per
   recording (detections for sittings, false alarms for nobody-home recordings). Its cold-start counts: per chunk, any
   link's projection z above 5 (slow shuffles only).
8. Block G: the window is 10-60 s of each 60 s circle; the rank correlation is Spearman over the nine circles pooled.
9. Block D's "every nobody-home chunk of the session": the 2-minute chunks (after the first 60 s) of every nobody-home
   recording that has them (steps 2, 4, 7, 9, G's Empty test, D's baseline and Empty test, D2's Empty tests); block H's
   recordings are left out (d142add); the 2-minute Empty tests of C have no 2-minute chunk after the first 60 s.
10. Block D's standing probes: the plain slow statistic on 10-60 s, as in the resolution numbers of 182e161.
11. Block H's plane share uses the hardware response of the four 2026-12-20/21 sessions' static states, frozen in
    `phase1/analysis/frozen/hw_response_2026-12-22.json` (as in `2026-12-22_s5c_share.py` (b)).
12. No packet-loss limit was registered: the primary reading excludes nothing for loss and prints each step's loss per
    link (the secondary reading of the amendment of about 09:05 is the only other one).
13. A step too short for its scored window is treated as lost; for block A the remaining chunks are used, as written. A
    lost block C Empty test makes the "3 of 3" mark not testable; a lost walk or standing step likewise for its mark.
14. Block C's "reported next to it" (H and the installed pooled model) and blocks E and F are not computed by this script.
15. (added about 09:10) V1 uses the fast statistic of section 0 (2 s windows of consecutive packets, the one the 0.05
    walking split was set on), from 60 s after the baseline's start; the night's cold-start study had used the trace's
    per-tick fast statistic from the baseline's start. On 2026-12-21 the two give fast +0.0147 against +0.0108 and slow
    +0.0596 against +0.0629 (5-minute baseline).

## A. Natural sitting (the confirmatory test of the session)

Sitting on the bed (or a chair) in each room, 10 minutes per room; Empty tests of 10 minutes; a 10-minute baseline.
Per 2-minute chunk (4 per recording): **primary, the smooth projection** (best of 3 links); **secondary, the plain
slow statistic**. Reason for the choice: on 2026-12-21's settling-cut windows the projection's margin between the median
sitting value and the highest nobody-home value was 5.7 nobody-home SDs against 2.4 for the plain statistic.
**Pass:** AUC of the 12 sitting chunks against the nobody-home chunks (baseline and Empty tests) at least 0.80, with a
permutation p below 0.05 computed by shuffling whole recordings' labels (3 sitting against 4 nobody-home recordings:
35 arrangements). Reported with it: the cold-start counts (J1b-z on the projection: chunks at z > 5, sitting and
nobody home), the room of a sitter (own board highest, of 3), time to detect (30, 60, 120, 300 s of observation).
Expectation from 2026-12-21 (exploratory, Wi-Fi on): AUC 1.00 on 85 s windows, cold start 4 of 6 with no false alarm.
**Amendment of 2026-12-22 about 05:15 (before any recording): which recordings enter the permutation test.** The
nobody-home side is exactly the four 10-minute nobody-home recordings of the plan before any optional block: the
baseline (step 2), the Empty tests of block A (steps 4 and 7) and the Empty test of block B (step 9); the sitting side
is the three sittings (steps 3, 5, 6). Each recording loses its first 60 s and gives four 2-minute chunks (12 sitting
chunks, 16 nobody-home chunks). The permutation p is the share of the 35 ways to label 3 of the 7 recordings "sitting"
whose chunk AUC is at least the observed one (the observed labelling included, ties counted), so the smallest possible
p is 1/35 = 0.029; the test passes only if the observed labelling has the highest AUC of all 35 and that AUC is at
least 0.80. Recordings of the optional blocks (D, D2, G) never enter it. If a recording is lost or cut short, the
remaining ones are used and the smallest possible p is reported with the result (with 3 against 3 it would be 1/20 =
0.05, and the test could not pass: that case is reported as "not testable", not as a failure). The other registered
pass marks are counts, a binomial p (block C: 5 of 6 walks, p 0.018 against 1/3) or an AUC without a permutation test
(blocks B and E); no other permutation test is registered.

**Option of 2026-12-22 about 06:40 (before any recording; an option, not the plan): a fourth natural
sitting.** A power check by resampling (`2026-12-22_s12_power.py`; recording levels drawn from 2026-12-21's six sittings
and the 5-minute nobody-home recordings of four sessions, chunk noise from their within-recording spread, 70 s windows,
10,000 draws) gives the registered test (3 against 4, best of 35) a pass chance of about 81 % on the projection if
tonight's effect is real (61 % with twice the chunk noise; 98 % if the empty house is as quiet as the lying steps), and
the plain secondary only 23-37 %. With one more 10-minute natural sitting the projection's chance rises to about 96 %
(77 % with twice the noise). If the user takes the option: step 9a, Room A, natural sitting on the bed, 10 minutes,
right after step 9 (block B's Empty test), about 11 minutes more; block A's permutation test then uses the four sittings
(steps 3, 5, 6, 9a) against the four nobody-home recordings (steps 2, 4, 7, 9): 70 labellings, pass if the observed
labelling is among the three with the highest chunk AUC (p at most 3/70 = 0.043, ties counted) and that AUC is at least
0.80. Without the option the text above stands unchanged.

## B. Natural lying, Room B only

Lying on Room B's bed, 10 minutes, with its Empty test. Same measures as A. **Prediction: no separation** (2026-12-21:
AUC 0.33 per field, no body signal in any projection). A pass (AUC at least 0.80 on chunks against the same nobody-home
chunks) would count as new. One room only: two more rooms would spend 20 minutes on a predictable result.

## C. The frozen activity rule and the room of a walker

Walking (anywhere in the room, natural pace) and standing still, 2 minutes each per room, two rounds in mixed order
(6 walks, 6 standing), with three 2-minute Empty tests among them; scored per step from 10 s after the start (50 s
windows), with V1 from the session's 10-minute baseline and with J1b-z.
**Pass, activity:** walks called walking at least 5 of 6, standing called present at least 5 of 6 and standing (not
walking) at least 4 of 6, Empty tests called resting or empty 3 of 3; for V1 and for J1b-z separately.
**Pass, room (strongest board):** the walker's room right in at least 5 of 6 walks (binomial p 0.018 against 1/3).
Reported next to it: H (`2026-12-22_h_labelfree_room.py`, the session's walks as its calibration) and the installed
pooled model (D-040), same walks.

**Amendment of 2026-12-22 about 06:00 (before any recording): nobody-home recordings and the walk upstairs.** On
2026-12-21 the person waited upstairs, on the floor above the test rooms, during every nobody-home recording, and those
recordings carried a small steady slow excess on yellow that the lying steps did not (`2026-12-22_u1_upstairs.py`). So:
(1) during every nobody-home recording the person is out of the building; only if that is impossible, sitting still
upstairs at one fixed spot (no walking around), and the step's note says which ("out" or "upstairs, above Room ...");
(2) every nobody-home recording has a 90 s start delay; (3) the 2-minute Empty tests of block C are scored on the window
60-110 s after their start (50 s, the length of the person steps' windows), so that their first 60 s drop as section 0
already says for Empty tests; the 10-minute ones lose their first 60 s as written; V1 and J1b-z use the same window;
(4) reported next to the registered results, descriptive and without a pass mark: each nobody-home recording's slow
statistic per link against the lying steps', split by where the person waited.

**Option of 2026-12-22 about 09:15 (before any recording; an option, not the plan): a Hallway walk in each round
of block C.** Steps 15a (after step 15) and 22a (after step 22): Teach, Hallway, walking, 2 minutes, along the hallway
between the doors (not into the Entrance); about 6 minutes more. Rule, fixed now: a walk is called "Hallway" if orange's
fast statistic over 10-60 s after its start is above 0.30, the cut that separates the four old sessions' Hallway walks
from their room walks (32 of 32 and 0 of 109 windows of 20 s; with each session held out in turn, 29 of 32 and 1 of 96;
`2026-12-22_ml_followups.py`). **Pass:** both Hallway walks called Hallway and at most one of block C's six room walks.
Reported next to it: the label-free rank rule H. The rule names the hallway side or the Entrance, not the Hallway alone:
it also fired in 14 of 34 windows while the user was busy at the Mac on 2026-12-21. Without the option nothing changes.

## D. Room B layout (optional; needs new positions)

Pink and the Mac in the Entrance right at Room B's south wall, as close as possible to Room B's bed; white at Room B's
door as now. New 10-minute baseline; sitting 5 minutes and lying 5 minutes on Room B's bed; an Empty test of 5 minutes.
Primary links white and orange; measures as in A and B. **Prediction, written before the test:** the two-leg formula's
gain on the shared leg is 20 log10(r_now / r_new) + 10 dB per wall removed; with the sketch it is about +16 dB if pink
now sits near the hallway door (5 m and two walls down to 2.5 m and one wall) and about +2 dB if it already sits under
Room B; the per-field refit of the sketch cannot tell which (its error is flat over the Entrance), so the number is
computed from the measured positions and written into the session file BEFORE the block. **Pass:** both sitting chunks
above every nobody-home chunk of the session on white or orange (projection). ~~Optional row:
white rebuilt to send 250 packets a second for this block (never pink); the per-field floor is proportional and nearly
white, so 2.5 times the packets should lower the slow statistic's noise by about 4 dB.~~ *Removed 2026-12-22 about 10:55,
before any recording: no rate change inside any registered session. Block D is recorded at 100 a second like every other
block. Reasons: the house has no internet, so a flash between blocks would be the user's alone, offline, and again back
to 100 before anything else; D already moves pink, and a rate change on white in the same block would mix two levers;
the main session is the confirmatory one and nothing optional may endanger it or the page's live answers in it. (This
also removes the contradiction found on 22 December between "for this block" here and "done before the session" on the
step sheet.) The question moves to the optional block R below.*

**D2 (optional sub-row, added 2026-12-22 about 05:00 before any recording): a high board for a
lying person.** Reason (geometry, not a measurement): a lying person's chest moves up and down; a reflection's path
changes by the displacement times (cos a1 + cos a2), the angles between the movement and the directions from the chest
to the transmitter and to pink. With the boards about 1 m up (site file and setup sheet) and the chest of a person lying
on a bed at roughly 0.5-0.7 m, both directions are nearly level: cos a1 about 0.1-0.15 at 2.5-4 m, cos a2 under 0.1, so a
5 mm breath changes the path by under about 1.3 mm, some 15-20 dB below the same breath seen along the path; a sitting
person's chest moves forwards and backwards, along the level links. **Recording:** white taped at the top edge of Room
B's door (about 2.0 m, close to the door so that its line to the bed passes through the wooden door and not through the
concrete above it), lying 5 minutes on Room B's bed and an Empty test of 5 minutes; then the same with white at its usual
height, same bed position, same posture (on the back). **Prediction, written now:** cos a1 rises to about 0.45-0.55
(elevation about 28-32 degrees to a chest 2.5-3 m inside), so the breath's path change about doubles to triples: +6 to
+10 dB on white's slow statistic for the lying person, minus up to 7 dB if the line in fact passes through the concrete
above the door. Even +10 dB leaves the median lying step of 2026-12-21 short of the detection level (it sat far below
it), so the measure is the excess itself, not detection. **Pass (for the geometry claim):** white's excess over the
Empty test, in dB of m = phi / (1 - phi) of the plain slow statistic over the 4 minutes after the first 60 s, higher with
the high board by at least 5 dB. The heights of the boards, the beds and the chest are measured and written into the
session file first.

**Amendment of 2026-12-22 about 05:25 (before any recording): resolution of the layout tests, D2 reworded, D3
considered and dropped** (numbers: `phase1/analysis/2026-12-22_probe_repeatability.py`, per field).
- *Resolution.* The same person standing still at the same spot, own board, slow statistic as m = rho / (1 - rho) in dB:
  round 1 against round 2 of 2026-12-21 differ by a median 2.6 dB, SD 5.6 dB (12 pairs; worst C2 13.6 dB); sitting varies
  far more (median 8.1 dB, SD 18 dB, 3 pairs). So a before/after gain is read with a **standing probe**, not with sitting.
- *Block D (pink moved).* Added: a 2-minute standing probe next to Room B's bed (on the spot of the bed's side nearest the
  door), twice before the move (right after block C, same layout) and twice after it (in D). Gain = the difference of
  the two means of m on white and on orange; its SD about 4 dB (5.6 / sqrt 2). The written prediction (about +16 dB from
  the shared leg if pink now sits near the hallway door, about +2 dB if it already sits under Room B) is then readable
  in the first case and not in the second.
- *D2 (high board) reworded as a one-shot try with no pass mark.* Lying sat 17 to 40 dB under the detection level on
  2026-12-21, so with the board low its excess is below the measurement floor and a gain of 6-10 dB cannot be read from
  it; a standing probe sways mostly sideways and would not test the vertical geometry. So: if a lying person shows on
  white with the board high, that is a finding; if not, nothing is learned about the geometry. The earlier pass mark of
  D2 is withdrawn.
- *D3 (a metal sheet about 3 cm behind a door board's antenna, on the hallway side) considered and dropped.* From the
  sketch only Room B shares a wall with the Entrance, so only white's room has a way to pink that does not go back
  through the hallway; white's direct path is the most dominant (its amplitude profile across the HT field is the
  flattest; orange Rician K about 16 dB, yellow about 9 dB, white higher than can be estimated) but its level (-61 to -66
  dBm) is already within a few dB of the -69 dBm where receiver noise takes over, so the gain is capped near 3-6 dB,
  about the standing probe's resolution. Yellow has the headroom (-50 dBm) but Room A has no wall with the Entrance. Not
  worth the user's time this session; worth reconsidering if the measured positions differ from the sketch.

## E. People count (helper session, descriptive)

Two people in the same room and one per room, walking 5 minutes per scene (6 minutes for E1-E3 by the amendment of about 09:50 below); natural sitting with 1, 2 and 3 people, 10
minutes per scene; Empty tests between; the helper out of the house for one-person recordings. **The one registered
measure:** the share of quiet seconds (`2026-12-22_i2_time_features.py`: per second, the summed motion power under
twice the window's own noise), two walkers in the same room against one; forecast from adding recordings AUC 0.80
(per field); pass AUC at least 0.70. Also reported, descriptively: for natural sitting the silent share P0 and
N = ln P0(N) / ln P0(1) (Korany and Mostofi, MobiSys 2021).

**Clarifications of 2026-12-22 about 09:50 (before any recording), from writing block E as code:**
- E1. Every scene is scored on 50 s windows from 60 s after its start (five per 5-minute scene), as every other
  registered recording drops its first minute.
- E2. The empty house's band-to-floor ratio per link (the quiet-second rule's noise reference) comes from the same
  session's nobody-home scenes E4 and E7.
- E3. The registered test: E2's windows against E1's windows, fewer quiet seconds meaning two people; pass if the AUC of
  -quiet(E2) against -quiet(E1) is at least 0.70, no permutation test. Printed under it: the windows come from one
  recording per condition, so the AUC compares two single recordings and is read as a description of them.
- E4. The sitting scenes' N = ln P0(N) / ln P0(1) takes P0(1) from step 3 (natural sitting, Room A) of the same session
  when the helper scenes follow the main session on the same night. If the helper scenes are their own day, the user may
  record OPTION E0 (the user sitting naturally alone in Room A, 10 minutes, the helper out of the building; about 11
  minutes); without it, P0(1) comes from step 3 of the other night and is labelled so, with the reminder that a number
  from another night did not transfer for sitting. The step map declares which.
- *Correction of 2026-12-22 about 09:40 (before any recording):* in E1, "five per 5-minute scene" was an arithmetic slip:
  from 60 s a 300 s scene holds four 50 s windows (60-260 s); the code takes as many as fit. *Design check at the same
  time (old data, not a result):* with the registered quiet-second rule a sitting or standing person is quiet in 98-100 %
  of seconds (2026-12-21: 12 sitting and 8 standing windows), as the empty house is, while one walker is quiet in 12-84 %
  (mean 60 %) of seconds; so for natural sitting P0(1) is likely 1 and N undefined, and the script then prints
  "N undefined". The registered measure is unchanged.
- *Amendment of 2026-12-22 about 09:50 (before any recording):* **E1, E2 and E3 are recorded for 360 s** (six minutes
  instead of five): six 50 s windows from 60 s each, so the registered AUC rests on 36 pairs instead of 16; about 3
  minutes more in all. E4 and E7 stay 300 s (four windows each). The caveat line stays.
- *Decision of 2026-12-22 about 09:50 (before any recording):* **the planned count measure cannot count sitting
  people**, because a sitting person leaves 98 to 100 % of seconds quiet, as an empty house does. No new quiet-second rule
  is registered for sitting (a rule invented now has no evidence behind it); for E5, E6 and E8 the script prints
  "N undefined" when P0(1) is 1.
- *Added at the same time, descriptive, no rule:* for every scene, per link (orange, white, yellow), the fast statistic,
  the plain slow statistic, the projection and the plane share on the scene's windows, next to the nobody-home scenes E4
  and E7, and per window which links are above the registered cuts (fast above 0.05; present by J1b-z of block C; the
  projection's J1b-z of block A). No pass mark and no count are claimed. It is the first look at the target flow's
  branch "two people in different rooms: name each room" (E3 and E6 against E2 and E5). The dry run on old data (one
  person in every stand-in) already shows that one walker in Room A passes the fast cut and J1b-z on all three links, so
  counts of links above the cuts alone cannot show how many rooms are occupied; the per-link medians are the part to read.
- *Amendment of 2026-12-22 about 22:35 (before any block E recording; analysis only; no
  registered measure or pass mark changes):* **a secondary reading of the plane share.**
  - **What.** The slow plane share that the per-link table already prints (`plane_share_window`, 50 s windows from 60 s)
    gets a direction: two walkers in Room A (E2) against one (E1), a lower share meaning two people. It is read on
    **yellow, Room A's own board**. Pass if the AUC of -plane(E2) against -plane(E1) is at least 0.70 (36 pairs), with
    no permutation test and the same caveat line as E3.
  - **Printed with it:** the drop (E1's median minus E2's) against one walker's between-recording spread on yellow
    (0.005). Orange and white, and E3 against E1, are printed beside it, descriptive.
  - **Why:** S33 (WiCount, a public ESP32-S3 recording, one link in line of sight). The one-path plane share fell from
    one mover to two to three: by file, 1 against 2 AUC 1.00 (exact p 0.001), the slow version 0.98, with no drift with
    the clock inside a count. A second independent mover adds a second moving path, which no single one-path plane
    holds.
  - **What does not carry over:**
    - their line of sight, with the movers 1-2 m from a 1.25 m link;
    - continuous mixed movement;
    - one evening, with the count tied to the clock;
    - a flat hardware response;
    - here a door and walls stand between the walkers and yellow, our walkers are 9-14 dB weaker on the fast statistic,
      and one walker can shadow the other.
  - **Power, from our own one-walker recordings** (`2026-12-22_e_plane_power.py`: 50 s windows from 10 s of every walk
    in a room on 20 and 21 December):

    | Board | A walker in Room A gives | Spread within a recording / between recordings | Drop shown with 80 % chance | Pass chance with no drop |
    |---|---|---|---|---|
    | yellow | 0.993 (0.981-0.997; 9 recordings, 18 windows) | 0.002 / 0.005 | 0.01 | about 41 % |
    | orange | 0.972 | 0.038 / 0.034 | 0.08 | about 30 % |
    | white | 0.986 | 0.099 / 0.053 | 0.16 | about 23 % |

    Six windows each, one recording per condition. The pass chance with no drop is high because the
    recording-to-recording offset is larger than the window noise.
  - **So a pass alone does not show a second person.** It is read with the printed size: a drop under about 0.02 (four
    between-recording spreads on yellow) is within what two single one-walker recordings differ by.
  - The size a second walker gives through a door is not known (S34 estimates it from synthetic sums of our own
    recordings). WiCount's drop from one mover to two was 0.09-0.15.
- *Added 2026-12-22 about 22:50 (before any block E recording; analysis text and a template
  line only; no registered measure or pass mark changes):*
  - **S34's forecast for the secondary plane-share reading.** On two-walker scenes built from our own recordings (S34,
    `2026-12-22_s34_results.md`), the plane share on yellow does not fall from one walker to two in Room A: drop
    +0.002, AUC 0.58 on 50 s windows, against the 0.01 its pass needs for an 80 % chance. A pass would most likely be
    the two recordings' offset (about 41 % with no drop); a fail is the expected outcome. Read so, the reading tests
    whether S33's line-of-sight result carries through a door, which S34 forecasts it does not.
  - **A descriptive reading for E3 against E1, no rule.** For E3 (one walker in Room A, one in Room B) and for E1, the
    number of 50 s windows in which both yellow and white are above the fast cut (0.05), read from the per-window board
    lines that block E already prints. S34's forecast: 14 of 20 windows with walkers in Rooms A and B, against 11 of 26
    one-walker windows in which the other room's own board was above the cut (walkers in A or B). It is the first look
    at the target's branch "each room with its motion".

**Option P, another person alone (added 2026-12-22 about 11:20, before any recording; an option, not the
plan).** Every recording so far is of one body, the user's: the rules need no teaching, but their cuts (walking above
0.05, z above 5, the size cut between standing and sitting) were set on that one person, and block E has no scene with
the helper alone inside. P is recorded on the helper night: the user leaves the building once for the whole block (the
nobody-home rule) and the helper runs the page alone, exactly as the user does on a solo night (Person field "P2"; each
step started with the sheet's start delay, so that the walk to the place falls before the start, and the first 10 s of
a walk or a stand, 30 s of a sitting, are not scored anyway). **Rows (about 28 minutes with the overhead):** P1 walking
in Room A 2 min; P2 standing in Room B 2 min; P3 walking in Room C 2 min; P4 standing in Room A 2 min; P5 walking in Room
B 2 min; P6 natural sitting in Room B 10 min. (P5 is added to the first draft so that the helper walks in every room
once: a wrong room can then be put down to the room or to the body.) Both people's heights are written on the sheet,
nothing more. **Scoring, with the registered rules and cuts unchanged, as counts with no pass mark:** J1b-z (no baseline
on the helper night): walks called walking (best fast above 0.05) and their room by the strongest board; standing
present and called still; sitting found at 30-100 s by the cold-start rule on the plain slow statistic and on the
projection (z above 5); each beside the user's own steps of the same kind that night (walking: E1; sitting: E0, or step
3 of the main session through p0_one; standing: none that night, so 2026-12-21 only); and per step one descriptive line:
where the helper's fast and slow sizes (best of 3) fall against the range of the user's steps of that kind on 2026-12-21
and that night. **Prediction, written first:** the walks are called walking (3 of 3) and their rooms are right (3 of 3);
the stands are present and called still (2 of 2); sitting is uncertain, written as a number: the user's own rate with the
same rule on 2026-12-21 (cold start, 30-100 s): projection 3 to 4 of 6 (two runs of the shuffle test, S19 and S21: near
z 5 the shuffles decide) and plain 0 of 6, against which one recording is read, not as a pass or a fail (the
first figures, 4 of 6 plain and 6 of 6 projection, belong to the comparison with the nobody-home chunks, not
to the cold-start rule); the sizes may differ with body size and gait, which is the point of P. *Added at the
same time:* against 2026-12-21 the size comparison mixes person and night (the boards are
taped anew and the levels differ), which the printout says on every such line; the clean pair is P1 against E1 (same
night, same room, both walking in Room A), printed first as the headline of the size lines; P6 against E0 is the clean
sitting pair when E0 is recorded, with the caution that sitting does not repeat well even for one person (about 8 dB
between rounds); when the main session is recorded the same night, the map names its block C walks and standings and
its sittings, and the script uses them next to 2026-12-21. Scored by its own frozen script
(`2026-12-22_p_helper_alone.py`, at commit 6ade3dc, with the user's 2026-12-21 ranges frozen beside it in
`phase1/analysis/frozen/p_user_ranges_2026-12-21.json`), which imports the frozen scorers' functions unchanged; the E step
map lists P's segments as extra. If the helper would rather not run the page, the user starts each step with the 90 s delay and leaves
the building each time (about 7 minutes more).

## F. The second place (its own trip; can run on any later day, rules frozen now)

Boards placed the same way (one transmitter beside each room's door in the shared space, the receiver in the entrance
area at least 3 m from each transmitter), positions measured; the rules for every recording as above. Recording:
10-minute baseline; a 2-minute calibration walk through all rooms (no labels used by any rule); 4 test walks of 60 s per
room and 4 in the shared space, mixed order; natural sitting 10 minutes in two rooms; two Empty tests of 10 minutes.
**Pass:** strongest-board rule at least 75 % of the room walks right (chance 1/3); H at least 75 % of all test walks right
and at least 2 of 4 in every room; the activity rule no false alarm on the Empty tests and walks called walking at
least 90 %. Reported next to them: the home model as it is and with per-session ranks.
**Clarifications of 2026-12-22 about 09:50 (before any recording), from writing block F as code:**
- F1. The activity rule is judged twice, as in block C: J1b-z (no baseline) is F's headline reading, since it needs
  nothing from the place and is the core case (a person already inside, no history); V1 (from the place's 10-minute
  baseline) is printed next to it with its own verdict.
- F2. The 60 s test walks (rooms and shared space) are scored on 10-60 s after their start, block C's window.
- F3. "No false alarm on the Empty tests" is scored as block C scores its Empty tests: one answer per Empty test, from its
  60-110 s window (so that F's marks compare with block C's). On the same line the script prints the count over every
  50 s window from 60 s of both Empty tests (about 20 windows) with its exact 95 % interval: that rate, not the verdict,
  is the number to quote for false alarms at a new place.
- F4. "Walks called walking at least 90 %" counts all 16 test walks (12 room walks and 4 in the shared space).
- F5. The strongest-board mark counts the 12 room walks; a walk not called walking counts as wrong (as clarification 5);
  the strongest board of every walk is printed as secondary.
- F6. Rule H ranks each link's feature among the windows of the calibration walk alone, as written (primary), with
  h = 0.35; the version that ranks among all of the session's walking windows (no labels either, as in the H study) is
  printed next to it as secondary. A design check on the old sessions (`2026-12-22_f6_calibration_check.py`; about 30 s
  of one walk per place as the stand-in calibration walk) gave 14 of 16 remaining walks right, the same as the
  transductive ranks on the same walks (14 of 16; 25 of 28 on all walks), so the 2-minute calibration walk is kept.
- F7. H's feature is the installed page's own slow-variation place vector, computed by replaying the session through the
  page's code (review mode) at the commit pinned in the script; the equality test checks the replayed feature against the
  feature cache the H study used.
  *Added 2026-12-22 about 09:40 (before any recording), from writing the code:* each test walk is named by the majority of
  its 0.5 s windows within 10-60 s after its start (F2's window); the calibration walk counts with all of its windows.
- F8. H's "at least 2 of 4 in every room" counts every place with four walks, the shared space included.
- F9. "The home model as it is and with per-session ranks" is reported next to F by its own scripts, not by the frozen
  code.
- F10. The natural sitting (two rooms, 10 minutes each) is descriptive: block A's measures against the place's Empty-test
  chunks, no pass mark.
- F11. The Hallway cut 0.30 belongs to orange's spot in this house; at a new place each board's fast statistic on the
  shared-space walks against the room walks is described, with no rule.
- F12. Packet loss as in the main session: the primary reading excludes nothing; the descriptive 10 % reading; the redo
  rule.
- *Clarifications of 2026-12-22 about 10:05 (before any recording), from reading the second-place sheet as the user
  will:* the calibration walk F2 is about 30 s walking in each of the three rooms (door opened, closed behind) and about
  30 s along the shared space, two minutes in all, as in the F6 design check; at the second place a nobody-home recording
  (F1, F11, F22) means waiting outside the place's front door, never in the shared space or a room, where the boards are
  (the home rule's fallback, sitting still upstairs, has no counterpart there).
- *Clarification of 2026-12-22 about 11:45 (before any recording), from S21 and the noise finding:* before the baseline
  F1, the receiver or a board may be moved along its wall until every link shows about 100 packets a second, loss under
  5 % and a level of -69 dBm or stronger (the level below which the receiver's own noise is no longer a small share of
  the per-packet error); every move is written on the sheet; nothing moves once F1 has started. The receiver sits in the
  entrance area or elsewhere in the shared space, where the lines from the boards cross the shared space past the other
  rooms' doors, at least 3 m from every board ("the receiver in the entrance area" above is read so).

**Amendment of 2026-12-22 about 10:10 (before any recording): block F's walking mark.** The mark "walks called walking at
least 90 %" (345f5fa), that is 15 of the 16 test walks, is replaced by **at least 14 of the 16 walks called walking**
(with walks lost, the same share, 87.5 %, rounded up). The reason, as operating characteristics (exact binomial;
`2026-12-22_f_power.py`):
- at the home rate (0.90: 36 of 39 walking windows, per field) the replaced mark passes 51.5 % of the time (52.8 % at the
  smoothed rate 0.902), so a fail would say almost nothing about the new place;
- 14 of 16 passes 78.9 % of the time at the home rate and 9.9 % if the true rate at the new place were 0.70, so it
  separates "as at home" from "clearly worse"; 13 of 16 would pass a rate of 0.70 one time in four (24.6 %): too lenient;
- 14 of 16 is block C's own share (5 of 6) rounded up, so the two blocks are scored alike, which is what block F is for.
The scorer prints under the walking mark one fixed line: the count k of 16, the amended mark, and whether the replaced
mark (15 of 16) would have been met. The room mark (9 of 12), the Empty-test marks and rule H's marks stay as registered.

*Dated note of 2026-12-22 about 13:30 (a lead from public data; nothing registered changes):* our frozen rules on two
public ESP32-S3 datasets in other buildings (S2-S4, `2026-12-22_external_datasets_results.md`, plan 9585ec5) called every
walker walking (51 of 51 and 80 of 80 windows), but the no-baseline rule J1b-z fired in 20 of 90 empty windows (3DO) and
in 40 of 40 (Wallhack1.8k): there the empty windows vary several times more than their own shuffles allow, which our
home's empty house does not (0 of 39). With a baseline from the same place (V1) the same windows gave 0 of 60 and 0 of
16. So F's headline reading (J1b-z, F1) may fail its Empty-test mark at a new place for this reason alone, while the V1
reading printed next to it, from the place's 10-minute baseline F1, is the one these data say should hold. Read F's
result with this in mind; the marks, the rules and which reading is the headline stay as registered.

## How the marks behave (a forecast, 2026-12-22 about 10:15, before any recording)

The chance that each pass mark of blocks C and F passes at the home rate, next to a clearly worse rate (0.70 for every
per-step rate; for the Empty tests a per-window false-alarm rate of 20 %). Home rates per field, smoothed (k+1)/(n+2),
marks one at a time (`2026-12-22_f_power.py`, output in `phase1/analysis/frozen/f_power_2026-12-22_output.txt`). A new
place can only be worse, so for block F the home column is an upper bound. This is a forecast, not a result.

| Block | Mark | Home rate | Passes at the home rate | Clearly worse rate | Passes at the worse rate |
|---|---|---|---|---|---|
| C | walks called walking, at least 5 of 6 | 0.90 | 89 % | 0.70 | 42 % |
| C | standing present, at least 5 of 6 | 0.93 | 94 % | 0.70 | 42 % |
| C | standing called still, at least 4 of 6 | 0.80 | 90 % | 0.70 | 74 % |
| C | Empty tests not present, 3 of 3 (J1b-z) | 0.98 | 93 % | 0.80 | 51 % |
| C | Empty tests not present, 3 of 3 (V1) | 0.95 | 86 % | 0.80 | 51 % |
| C | room, at least 5 of 6 walks (called walking and named right) | 0.80 | 65 % | 0.70 | 42 % |
| F | walks called walking, at least 14 of 16 (amended) | 0.90 | 80 % | 0.70 | 10 % |
| F |    the replaced mark, at least 15 of 16 (90 %) | 0.90 | 53 % | 0.70 | 3 % |
| F | room, at least 9 of 12 walks (called walking and named right) | 0.80 | 78 % | 0.70 | 49 % |
| F | both Empty tests not present (J1b-z) | 0.98 | 95 % | 0.80 | 64 % |
| F | both Empty tests not present (V1) | 0.95 | 90 % | 0.80 | 64 % |
| F | rule H, at least 12 of 16 and 2 of 4 in every place | 0.87 | 93 % | 0.70 | 42 % |

What a pass or a fail can say: block C's marks, with six steps each, pass a clearly worse rule about four times in ten,
so a pass of block C says less than a pass of block F's amended walking mark (10 % at 0.70); a single Empty-test mark
passes a rule with a 20 % per-window false-alarm rate about half (block C) or two thirds (block F) of the time, which is
why block F's count over every 50 s window, with its exact interval, is the number to quote for false alarms; block C's
room mark passes only 65 % at the home rate, because a walk counts for it only if it is also called walking.

## R. What a higher packet rate gives (optional, its own session file; added 2026-12-22 about 10:55, before any recording)

**When:** only after every registered block of that day is finished and the page has been stopped, or on another day;
never inside a registered session. **Boards:** white at 200 packets a second, orange and yellow at 100 (400 lines a
second on pink's serial link, inside the range measured clean, D-028); boards and pink at their registered spots. White
is flashed upstairs, where the Mac has internet, with pink unplugged; right after R it
is flashed back to 100, and its banner must read `rate_hz=100` before any other recording. **Person:** in Room B.
**Rows (about 45 minutes):** R1 nobody home 10 min (the Baseline button; out of the building, 90 s start delay); R2 sitting naturally in Room B 10
min; R3 standing still next to Room B's bed 4 min (one recording instead of the two 2-minute probes first proposed: four
50 s windows instead of two, for a narrower interval on the same total time); R4 lying on the back in Room B 10 min; R5
walking in Room B 2 min. **Page:** started with its own site name and its own model file, `--no-model`, as for the
second place, so that it cannot touch the home model; no Train, no blind tests; the page's live room and walking answers
are ignored in R, because white's fast statistic is on another scale at 200 a second.

**Analysis (no scorer; `phase1/analysis/2026-12-22_r_rate_block.py`, frozen with this text):** white's plain slow
statistic and smooth projection on each window at the full 200 a second and on the copy thinned to 100 by sequence
number (S20's thinning: every second packet, renumbered), both phases averaged; the S/N m = r / (1 - r) in dB; per
window the paired difference (200 minus 100). Windows: R2 and R4 70 s windows from 60 s; R3 50 s windows from 10 s; R1
70 s windows from 60 s. **Predictions, written now from S20's slopes:** white's sitting projection +2.7 dB (range 1.9 to
3.5); standing plain +2.8 dB; standing projection +1.9 dB; lying still not found at 200 (white's projection, lying
against R1's windows, AUC below 0.80); loss under 10 % on every link in every row; no receiver queue drops at about 400
lines a second, and damaged serial lines no more frequent than at 300 lines a second (2026-12-21: about 0.02 % of lines,
225 an hour; a first wording, "no damaged lines", was corrected before any recording because the old rate already has some). **Reading rule, fixed now:** the mean paired difference over a row's
windows with its 95 % t-interval; a prediction is met if the interval excludes zero and overlaps the predicted range;
windows where either r is 0 or less are left out of the dB difference and counted. Descriptive: no pass mark for the
project's targets.

**Seatbelt for the registered sessions (added at the same time):** both scorers print each link's measured rate per
step (the median of its packets per 10 s) and STOP if any link's rate in a registered step is above 150 a second. The
remedy, fixed now: that link is thinned to every second packet (even sequence numbers, S20's thinning) before any
measure, and the step is listed as a deviation. The scorers do not thin by themselves.

## N. A night with nobody downstairs (optional; its own session file; added 2026-12-22 about 11:50, before any recording)

**Why:** a presence system is judged by its false alarms per day, and the nobody-home windows so far (0 of 39, 0 of 30)
only say "under about 5 % of windows". Several unattended hours narrow that about tenfold and show interference
episodes and drift. **Feasibility, checked before writing (read-only):** the installed page records until STOP with
"Record for: manual (STOP)"; one hour of raw stream is about 370 MB (2026-12-21: 1.30 GB in 3.53 hours), a night about
3 GB, with 585 GB free; `tools/session.sh` keeps the Mac awake (caffeinate -dims: no idle, display or disk sleep, and
no system sleep on mains power), so the Mac must stay on its charger with the lid open (closing the lid sleeps it); the
page keeps a running step's per-step lists in memory (some hundred MB for a night) and writes only a small sidecar every
10 s; a step still running at Ctrl+C has no stop time, so STOP is pressed first (else the analysis takes the last packet
as the end). **Power:** one charge is known for 3.5 hours without weakening; for a whole night each transmitter may run
from a USB wall charger with its cell OUT (D-015 allows it; never USB with the cell in). How a charger and its cable
change a link's level is not known from our recordings (a cable near the board can shift the level by a few dB); the
night's own first 10 minutes are its V1 reference and the cold-start rule needs none, so a shift against other
sessions does not enter. With cells, the analysis ends where the first link stops. **Recording:** boards and pink at the
registered spots, doors closed, Wi-Fi and Bluetooth off, the page started with its own site and model file
(`--site home-night --no-model --model-file phase1/session/model_night.json`), no Train; one Baseline with "manual
(STOP)" and the 90 s start delay; the user upstairs for the night; in the morning STOP, then Ctrl+C.
**Analysis, fixed now (`2026-12-22_n_night_soak.py`, frozen with this text; the frozen functions, no pass mark):**
non-overlapping 50 s windows from 60 s after the start to the end, ending early at the first two windows in a row in
which a link brings less than half its usual packets. PRIMARY: windows on which the registered cold-start rule fires
(J1b-z, fast or plain slow z above 5 on any link), with the exact 95 % interval and as alarms per hour. SECONDARY: V1
with the first 10 minutes after the first 60 s as its baseline, scored on the later windows; the projection's J1b-z. Every
alarm listed with its clock time, its links and the loss around it, so that the user can say what happened then; link
levels and loss per hour as a description. **Prediction, written first:** fewer than 1 % of windows. This measures
"nobody on this floor": people upstairs are part of the real world the system is meant to stay quiet for.

## L. A long lying test with a high board (optional; its own session file; added 2026-12-22 about 22:35, before any recording)

**Why.** S32 found lying borderline:
- No lying signal can be measured in our 2-minute steps. Its bound lies 2-13 dB under the cuts, and its point
  estimates (where above zero) 6-17 dB under them.
- The biggest lever, white at about 2.0 m, is a model (+14.7 dB, S30), never measured.
- One recording decides it. Step 16 (D2) keeps its registered wording; L is its own session and does not replace it.
  *(Correction of 2026-12-22 about 23:05, wording only: "step 16" names block D's optional sub-row D2 as the
  list numbers it; on the step sheet step 16 is a block C Empty test. Nothing else changes.)*

**When:** never inside a registered session: after every registered block of that day is
finished and the page has been stopped, or on another day.

**Page:** started with its own site and model file, so that the home model cannot be touched:
`tools/session.sh --site home-lying --no-model --model-file phase1/session/model_lying.json`. No Train, no blind tests
besides L2. The page's live answers are ignored.

**Setup:**
1. Before white's antenna is moved, **mark its place on Room B's door with tape** (the outline of the antenna and the
   path of its cable), so that it goes back to exactly the same place afterwards.
2. Tape white's antenna to the **top piece of Room B's door frame**, on the hallway side, centred over the door, at
   about 1.9-2.0 m. It sits just below the top edge of the closed door leaf, so that its line into the room passes
   through the wooden door, not the concrete above it.
3. Measure its height (floor to antenna) and write it in L0's note and in the step map.
4. Room B's door shut and held with a wedge or tape (its latch is broken). Orange, yellow and pink stay where they are.

**Rows (about 50 minutes with setup):**
- **L0:** standing still next to Room B's bed, 2 min. The check that the high mount sees the room.
- **L1:** lying on the back on Room B's bed, naturally, **20 minutes**.
- **L2:** nobody home, 20 minutes, with **the user OUT OF THE BUILDING** (not upstairs), 90 s start delay, note "L2
  out".
- Then white's antenna goes back onto its taped mark on the door.
- **L3:** standing still next to the bed, 2 min. A descriptive check against L0 that white is back.

**Analysis, fixed now** (`phase1/analysis/2026-12-22_l_long_lying.py`, frozen with this text; no scorer):
- **PRIMARY: white's smooth projection.**
  1. Over the whole of L1 against the whole of L2, each from 60 s to the end.
  2. In non-overlapping 100 s windows from 60 s (eleven each): the AUC of L1's windows against L2's (L1 above L2), and
     how many of L1's windows lie above the V1-style cut from L2's windows (median + 5 robust spreads).
- **"Lying seen":** the AUC is at least 0.80, at least 3 of L1's windows lie above L2's cut, and the whole-L1
  projection is above the whole-L2 projection.
- **"Not seen":** the whole-L1 projection is not above the whole-L2 projection, or the AUC is below 0.65.
- **"Cannot tell":**
  - white's projection on L0 does not fire J1b-z (the high mount does not see a standing person);
  - white loses more than 10 % of its packets in L1 or L2;
  - L1 or L2 holds less than 600 s after its first 60 s;
  - or the result falls between "seen" and "not seen".
- **Descriptive:**
  - the whole recordings' J1b-z z values (over 19 minutes the shuffle null is very narrow, and the empty house can fire
    it: S32);
  - the same lines for white's plain slow statistic and S32's breathing measure;
  - orange (its line responds to Room B, S21) and yellow;
  - the excess L1 minus L2 in dB of m = r / (1 - r);
  - L3 against L0.

**Prediction, written now:**
- **From S32 (white at about 1 m, 2-minute steps):**
  - plain slow statistic: point estimate -23 to -19 dB in m, bound -16 to -15 dB;
  - projection: no excess, bound -14 to -28 dB.
- **With the model's +14.7 dB (+-3):**
  - white's plain slow excess (L1 over L2) about -12 to -1 dB in m;
  - white's projection excess at most about +1 dB, with no central value, since there was no excess to scale.
- **Outcome:** "lying seen" about as likely as not (S32: borderline).
  - "Not seen" with L0 seeing the standing person would mean the model's gain did not appear. Lying is then dropped
    as a target for this hardware and these places.
  - "Seen" would make a high board on Room B's frame the way to see a lying person.

## G. Kept from the first version (optional, in this order if time allows)

1. **Second small-circle round** (A1-3, B1-3, C1-3, 60 s each, order B1, C3, A2, B3, C1, A3, B2, C2, A1): own board's fast
   statistic per field; pass: phi(0.5) > phi(1.75) > phi(3.7) in at least 2 of 3 rooms and rank correlation with distance
   -0.6 or lower (2026-12-21 per field: A and C ordered, B not).
2. **The door-event rule** of amendment 5 on every room step and trip (side topic, memory of a past event, not sensing):
   room steps right in at least 2 of 3 for entries and for exits.
3. **Line-of-sight distance** in the Hallway and the Entrance (marks at 0.5, 1, 2, 3 m; slope between -25 and -10 dB per
   decade, 13 of 18 bins).
4. **Firmware options** (only with the user's agreement, never on pink without checking its MAC): fixed CSI scaling; one
   transmitter at 250 packets a second (`tools/fw.sh build tx --id N --rate 250`). Forced receiver gain is not offered on
   the classic ESP32 (Espressif's csi_recv example enables gain control only on the S3, C3, C5, C6 and C61).

## H. A person one floor up (optional; amendment of 2026-12-22 about 06:10, before any recording)

Why: in the old nobody-home recordings the person waited upstairs, and those recordings carried a small steady slow
excess on yellow (median -0.023 against -0.050 for the lying steps, 70 s windows, AUC 1.00; 17-21 % of 20 s windows
above the lying 95th percentile against 5 % expected) and more temporal structure than their own shuffled copies (28 of
39 windows) (`2026-12-22_u1_upstairs.py`, `2026-12-22_s5c_share.py`). Block H tells the readings apart.
Recordings (alone, all doors closed, every nobody-home rule, Start delay 90 s; Blind tests with truth Empty, found by
their notes and kept out of every registered nobody-home pool): **H1** the person out of the building (step 9 counts
as H1 when H2 and H3 follow right after it; otherwise 7 minutes); **H2** the person walking around upstairs, over the
test rooms, the whole 7 minutes; **H3** the person sitting still upstairs at the written-down spot, 7 minutes. Five
minutes would leave three 70 s windows per recording, and 3 against 3 cannot reach p < 0.05; 7 minutes leaves five.
**Measures and windows (fixed now):** every recording loses its first 60 s; primary: yellow's plain slow statistic on
consecutive 70 s windows from 60 s after the start (60-130, 130-200, ... s); secondary, descriptive, every link: the
plain slow statistic on 20 s windows stepped by 10 s as a share of windows above the 95th percentile of the same
session's lying recording (block B, same windows) and as a signal-to-noise ratio 10 log10(excess over the lying median
/ (1 - value)) in dB; the slow plane share of `2026-12-22_s5c_share.py` (b) on 50 s windows, and the same window's real
minus shuffled share.
**Prediction:** if the old excess was the person upstairs, H2 sits on yellow at or above the old nobody-home level
(about -0.02, or 15-25 % of 20 s windows above the lying 95th percentile) and H1 at the lying level (about -0.05, about 5
%). **Pass mark (H2 seen):** H2 above H1 on yellow's 70 s windows with AUC at least 0.80 and an exact permutation p
below 0.05 (windows as units). The same test for H3 against H1 (H3 seen).
**Second descriptive measure (amendment of 2026-12-22 about 09:30, before any recording; no pass mark):** per link, the
smooth projection's J1b-z (500 block shuffles) on the same 70 s windows, and the AUC of H2 (and of H3) against H1 on it,
for yellow and for the best of the three links, without a p value. Reason: in the old recordings the projection saw what
the primary measure missed: the 2026-12-20 01:39 baseline carries projection z 8-10 on white and yellow over 4.5 minutes
with the plain statistic's z at most 2.7, and 22:23's 1-minute Empty tests show yellow projection z 4.4-5.1 in their
first 50 s with the plain z at most 2.5 (`2026-12-22_s16_upstairs_episodes.py`). The primary measure and its pass mark
stay as they are.
**Caveat (added 2026-12-22 about 09:00, before any recording; printed under H's p value):** H's windows come from one
recording per condition, so they are not independent draws: the test compares two single recordings and is read as a
description; its chance to pass is under one half even if the effect seen in the old recordings is real
(`2026-12-22_s12_power.py`).
**What each outcome means:** H2 not above H1: the trace in the old recordings was not the person upstairs (if H1 also
sits above the session's lying level, it is a property of the link or the hour). H2 above H1 and H3 not: a walker one
floor up is seen and a still person is not. H3 above H1: even sitting upstairs leaves a trace. Any of these is a
finding for a building with neighbours above.

## Page changes needed before the session (branch `page/2026-12-22-proposals`)

- A step of 10 minutes (Empty tests, natural sitting and lying), not only 1-5 minutes; the first 60 s marked as settling.
- The live activity rule next to the room: present / walking / still, with V1 or J1b-z chosen in the settings, and the
  strongest-board room for walking windows.
- A cue option (a beep at a set interval, the times written to the session file) for a later calibrated small-movement
  block.
- The Wi-Fi warning (D-039) and Train leaving out replaced and floor-mark steps: done on the branch.

## Session plan in recording order (one person; Wi-Fi off, Bluetooth off, phone in flight mode)

| Block | What | Minutes |
|---|---|---|
| 0 | Boards on their spots, cells in, positions measured with a tape, doors latched | 20 |
| 1 | Baseline, nobody home | 11 |
| A | Sitting A 10; Empty 10; sitting B 10; sitting C 10; Empty 10 (walking between) | 55 |
| B | Lying in Room B 10; Empty 10 | 22 |
| C | Walking and standing, 2 min each per room, two rounds, three 2-minute Empty tests among them | 32 |
| D | Optional: Room B layout (pink moved), its baseline, sitting 5, lying 5, Empty 5 | 35 |
| G | Optional: small circles round 2 (9 x 60 s) and an Empty test | 20 |
| D2 | Optional: white at the top edge of Room B's door, lying 5 and Empty 5, then the same at the usual height (one-shot, no pass mark) | 25 |
| H | Optional: a person one floor up, H1 out (or step 9), H2 walking upstairs, H3 sitting upstairs, 7 min each | 17-26 |
| 9a | Option: a fourth natural sitting, Room A, right after step 9 | 11 |
| 15a, 22a | Option: a 2-minute Hallway walk in each round of block C | 6 |

Blocks 0 to C take about 2 h 20 min with walking between (about 2 h 25 min with the 90 s start delays of the
amendment of 05:46, 779898a); D, D2, G, H and 9a only if the user agrees and has time (rows added 2026-12-22 about
07:00, before any recording, to list the options written in the amendments above). The helper
scenes (E) and the second place (F) are separate days.

## Amendment of 2026-12-23 about 14:16 (before any recording): blocks A and B after other blocks, or on another night

On 23 December, blocks A and B may be recorded after the new blocks of that night (plan T,
`docs/results/2026-12-23_tonight_blocks_plan.md`) and after block D, option D2 or P3. They may also move to another
night. Which recordings count does not change; when they are recorded does.

**The permutation test's recordings stay those named on 22 December:**
- Nobody-home side: the baseline (step 2), block A's Empty tests (steps 4 and 7) and block B's Empty test (step 9).
- Sitting side: the three sittings (steps 3, 5 and 6), and 9a with the option.
- Step 2 is the night's first baseline, recorded at the start of the session, even when blocks A and B come hours
  later.
- Recordings of plan T, and of the optional blocks, never enter it (as already written for D, D2 and G).

**If pink, the Mac or white moved for block D, P3 or D2:**
- Blocks A and B start only after they are back at their marked spots.
- Before them, one 2-minute Blind test, nobody home, note "check", must show every link's median RSSI within 3 dB of
  its level in step 2.
- If it does not, the scorer reports A and B with that difference as a deviation.
- The "check" recording enters no test.

**If blocks A and B are recorded on another night:** that night's own steps 2, 4, 7 and 9 are used, and the night is
scored as its own session.

**Option G** is not recorded on 23 December: plan T's DM replaces it.

Nothing else changes.

## Approval of 2026-12-23, 14:52 (recorded about 14:53, before any recording)

Pink or white may be moved for single test blocks tonight, then back.

**What this allows tonight:**
- Block D: pink and the Mac across the wall from Room B's bed.
- Option D2 (= HL): white at the top of Room B's door.
- P3: pink about 3.3 m back.
- Each moves a board for its own block only, and the board goes back after it, as the sheet `docs/test_day_2026-12-23.md`
  says.

**Plan T** (`docs/results/2026-12-23_tonight_blocks_plan.md`, frozen script `phase1/analysis/2026-12-23_t_tonight.py`)
joins this pre-registration, unchanged, once the sheet is approved. Until then the sheet and plan T stay a
DRAFT. (Correction, same afternoon: the first wording of this entry said it had already joined.)
- P3 still needs an Entrance about 3.5 m deep and its acceptance check.

**Nothing else changes.** The antennas' mounting stays the default (on the doors, doors held shut at a floor mark).

## Clarification of 2026-12-23 about 00:15 (before any recording): block D's predicted gain on 23 December

Block D's registered prediction is written into the session before the block, as the 22 December text requires. It is
computed in exactly one of two ways, fixed now:
- **From the D_baseline step's Note.** The user types the measured distances from pink to Room B's bed and the walls
  between them, at the old spot and at the new one ("pink to bed before ___ m (___ walls), after ___ m (___ walls)").
  The prediction is the registered formula: gain = 20 log10(distance before / distance after) + 10 dB for each wall
  removed. It is computed from that Note before any data of block D is looked at, and printed with the result.
- **If the Note says "(sketch)"** ("predicted gain 16 dB (sketch)"): the prediction is +16 dB, the sketch's value
  written on 22 December.

Nothing else in block D changes. Its pass mark stays as registered.

## Clarification of 2026-12-24 about 00:49 (before any recording): the night of the session

As decided on 24 December (00:39), the session planned for the night of 23 December (docs/test_day_2026-12-23.md)
is recorded on the night of 24 December. Nothing else changes: the same sheet, steps, order, lengths and readings.

## Clarification of 2026-12-24 about 01:25 (before any recording): the page's step guide

From 24 December, the session page has a step guide (`tools/session.sh --guide`) that sets the page's
own fields for each step of docs/test_day_2026-12-23.md and saves the sheet's step code with each recording
(`plan_step`). Blocks D and D2 and steps 2-9a are recorded as registered: same steps, order, lengths and readings; they
have no timed actions. The draft main step map proposes steps by the 22 December order; in tonight's order every mapped step is
checked against its recording's `plan_step` before the map is confirmed (plan T's clarification of the same time).

## Approval of tonight's sheet (2026-12-24, 18:29 Amman time, recorded about 18:37, before any recording)

- Tonight's sheet and plan T are approved, with one more optional test of about 45 minutes: a link across Room B's bed,
  with white on the hallway wall behind Room B's headboard.
- **Plan T joins the pre-registration from now on** (docs/results/2026-12-23_tonight_blocks_plan.md, with its dated
  amendments, D-x included).
- Its two proposed descriptive readings stay descriptive: no pass mark, and no registered result changes.
- Blocks D and D2 and steps 2-9a stay as registered.
