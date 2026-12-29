# Pre-registration: three studies on the 2026-12-21 session (written before running them)

Session `phase1/data/2026-12-21_223210_session.json` (Home, Down Stairs, one person, 22:32 to 02:04). The raw
stream is continuous: 22:32:13 to 02:03:50, about 98 packets/s per link, one gap over 2 s (2.7 s at 00:50:39,
while Train ran). Labels: the sidecar plus `2026-12-21_223210_session.corrections.json` (steps 46/47 walking;
redos 29-32 replace 9/13/17/18; replaced steps are left out unless stated). Metrics, data splits and pass rules
below are fixed before any of these studies was run; anything changed afterwards is reported as a deviation.

## Study 1: door changes as a sensor, and occupancy tracking

**1a. Do door uses leave a change on the door's board?** For every visit to a place (the person leaves the Mac,
goes to the step's place, comes back), compare each link's static profile (per-packet normalised amplitude, dB,
108 subcarriers, median over the window) in the 20 s before the step's Start press with the 20 s after the person
is back at the Mac (from the step's end + 40 s, until the next press), i.e. with the person at the same spot
(the Mac). Change = RMS dB difference. Visits to Room A, B, C use that room's door twice (truth: the door used);
visits to the Hallway, the Entrance marks and the empty tests (the person leaves the house) use no room door
(controls). Metric: per link, the change after visits that used its door vs visits that did not (ROC AUC,
permutation test 10,000 shuffles); attribution = the link with the largest change, scored against the door used
(chance: 1 in 3). Pass: AUC >= 0.8 with p < 0.01 on at least two of the three boards.

**1b. Occupancy tracker** (replay of the whole night with the page's own code and the OLD room model, 02:07
walks, so no walk of this night trains it). Variants, decided now:
- T0 (the page today): a room only while motion is seen.
- T1: keep the room named by the room model during the last motion episode (majority of its named ticks).
- T2: keep the room named during the last 5 s of named motion before the motion stopped (where the walk ended).
Scored per 0.2 s tick: (i) on still steps in rooms (Part 1 sitting / standing / lying, redos included,
replaced steps out; Part 2 standing on room marks), the share of the step's time with the right room, and the
steps with at least 50 % right; (ii) between steps (step end + 30 s until the next Start press; the person is at
the Mac or walking to it), the share of time a room A / B / C is claimed (lower is better); (iii) nobody home
(baseline, both Empty tests), the share of time a room is claimed. Compared with direct sensing of a still
person (Part 1: 12-13 of 18 steps, but rooms named for an empty house). Pass for "room while still": T1 or T2
right on at least 80 % of still steps with at most 10 % room claims between steps.

## Study 2: breathing-band presence

Chunks of 50 s: still steps from 10 s after the start (Part 1 lying / sitting / standing, replaced steps out:
18; Part 2 standing on marks: 22); nobody home: the baseline and both Empty tests cut into 50 s chunks (18).
Per link: amplitude per subcarrier on a 10 Hz grid, mean and linear trend removed, band-pass 0.1-0.6 Hz (FFT
mask), first principal component, periodogram (Hann). Score = highest power in 0.15-0.5 Hz divided by the median
power in 0.1-0.6 Hz. The same for phase: per packet, unwrapped phase across subcarriers (LLTF and HT-LTF each)
minus its straight-line fit (removes the per-packet offset and slope). Primary score: the highest of the three
links' amplitude scores. Metric: ROC AUC still vs nobody home, permutation p (10,000 shuffles); the same per
posture and per room; the rate (peak frequency x 60) of still chunks above the empty chunks' 95th percentile.
Artifact checks: peak frequencies of empty chunks (a fixed instrument line), score vs packet loss, Wi-Fi on vs
off. Pass: AUC >= 0.8, p < 0.01, and detected rates inside 10-25 per minute.

## Study 3: a physical rule for distance

Motion energy of a step on a link = median over its 1 s windows of the mean over subcarriers of the variance of
the per-packet normalised amplitude. Steps: the 9 small circles (A, B, C at 0.5 / 1.75 / 3.7 m to the room's
board) and the 22 standing steps. Model: log(energy on the nearest link) = a + b log(distance), b shared.
Normalisation: divide by that board's energy during Part 1 walking in the same room (whole-room walking).
Metric: leave one room out (fit a and b on two rooms, predict the third room's distances, then bins very close
< 1 m, close 1-2.5 m, far > 2.5 m), with and without normalisation; per-room rank correlation; compared with the
black-box classifiers of the Part 2 analysis (moving bin 4-6 of 9 leave one room out, still at chance). Pass for
moving: at least 7 of 9 steps in the right bin, leave one room out (binomial p < 0.01 against 1/3). Room B carries
a caveat: white sat 9-11 dB below its baseline RSSI through Part 2. E1/E2 (the receiver side) are reported
descriptively (4 steps).

## Amendment 1 (2026-12-22 about 02:35, before Studies 2 and 3 were run; Study 1 was running)

After a literature pass (references checked on arXiv, `docs/papers.md`), Studies 2 and 3 get methods built for
this hardware. The methods above stay as **secondary** results; the ones below are **primary**. Pass rules are
unchanged unless stated.

**Study 2, primary: cross-subcarrier CSI ratio** (SA-WiSense, arXiv:2507.17623). Per packet, the ratio
R = H(m1) / H(m2) of two subcarriers of the same packet and the same training field (cancels the per-packet random
phase and common gain); candidate pairs m2 - m1 in {1, 2, 4, 8, 16} within LLTF and within HT-LTF. The ratio is
put on a 10 Hz grid (complex mean); its magnitude and its unwrapped phase are two signals per pair. Quality Q =
energy in 0.167-0.5 Hz divided by energy in 0.5-5 Hz (FFT of the detrended, Hann-windowed signal). **Selection on
the first 25 s, score on the last 25 s of each 50 s chunk**: the pair and signal with the highest Q in the first
half; the score is that pair's Q in the second half. Exactly the same selection runs on the nobody-home chunks.
Chunk score = the highest of the three links; also the room's own board. Rate = the peak frequency in 0.167-0.5 Hz
of the chosen pair over the whole 50 s, x 60. Metric and pass rule as above (AUC still vs nobody home, permutation
test, per posture and room; own board vs others; rates 10-25 per minute).

**Study 3, primary: the sensing-SNR model with a theoretical slope, one-point calibration** (Wang et al.,
"Placement Matters", IMWUT 2022; Wang, Ge, Ho, "Wall-Proximity Matters", arXiv:2412.13208). Dynamic-to-static
ratio of a step on a link, in dB = 10 log10 of the step's median over 1 s windows of the mean over subcarriers of
var(normalised amplitude) / mean(normalised amplitude)^2. Theory: ratio_dB = C_board - 20 log10(r_T * r_R).
**Primary uses r_T alone** (the taped distance to the room's board), because r_R (mark to pink) can only be
estimated from the not-to-scale sketch; r_T * r_R with r_R from the sketch is secondary. One-point calibration: in
each room, one mark sets C_board, the other two marks' distances are predicted with the -20 dB per decade slope and
put in bins; every mark serves as the calibration once (3 rooms x 3 x 2 = 18 predictions per round). Metrics: bins
right of 18 and the median distance error, for the small circles (primary) and the standing rounds (control,
expected to fail); the fitted slope (room intercepts, shared slope) against -20 dB per decade. Pass for moving: at
least 13 of 18 bins right (the 18 predictions share steps, so the binomial p is only indicative).

## Amendment 2: exploration track, ground rules (fixed before running it)

Everything in the exploration track is **exploratory** except one primary result per task, fixed now:
- A. Room for a walker: shrunk LDA on the 3 slow-variation features (the page's), leave one walk out and leave one
  night out. Walking vs still: the motion-share rule. Standing vs sitting/lying: shrunk LDA on slow variation (3),
  leave one step out. Nearest board for a still person: shrunk LDA on slow variation (3). Distance bin for circles:
  the Study 3 rule. Other models (logistic regression, k-NN, an RBF model, random forest, gradient boosting, a small
  MLP; numpy implementations, no new packages) are exploratory, tuned only inside nested folds, reported with the
  number of variants tried.
- D. A floor-plan tracker (hidden Markov model: Room A, B, C only through the hallway): primary = per-update
  accuracy of the online forward filter over the whole night with the layout prior against the same filter without
  it (uniform transitions), the room model being the OLD (02:07) one.
- E. Cross-night: primary = leave one night out with the page's baseline-relative features; other normalisations
  exploratory.
- F. Walking cadence: primary = the share of walking steps whose own board shows a spectral peak in 1.3-2.5 Hz
  above the nobody-home chunks' 95th percentile.
- B, C and G are descriptive; G (zones inside a room) is untested without a second circle round.

## Amendment 3 (2026-12-22 about 02:45): floor-plan tracker with an Entrance class (exploration D), fixed before running

Study 1b's between-steps numbers rested on a replay that skips data far from steps (1.4 h of 3.5 h); everything
below uses gap-free replays (`phase1/analysis/2026-12-22_replay_trace.py --full`).
- **Free labels:** "Entrance, at the Mac" = the 8 s before every Start press ([press - 8, press - 1] s); rooms and
  Hallway from walking steps and room blind tests. The start delay (press to step start) is not scored.
- **Room model with an Entrance class:** shrunk LDA on the page's 3 slow-variation features plus a common-mode cue
  (smallest / largest of the three links' motion scores) on moving ticks, classes Room A, B, C, Hallway, Entrance.
  For tonight it is trained only on the other two nights (2026-12-20 02:07 walks and presses, 22:23 room blind tests
  and presses), so tonight is fully held out; cross-night accuracy is reported both ways.
- **Tracker:** hidden Markov model, states Away, Entrance, Hallway, Room A, B, C; neighbours only Away-Entrance,
  Entrance-Hallway, Hallway-Room A / B / C. Per 0.2 s: on moving ticks each neighbour gets 0.05, on still ticks
  0.0005 (a still person stays). Observation on moving ticks: the room model's probability over the class prior;
  Away explains movement with 0.02 of the largest; still or lossy ticks carry no room evidence. Online forward filter,
  answer = most likely state. Same filter with uniform transitions (any state to any) as the "no layout" control.
- **Scored per tick against the known sequence:** still steps in rooms (Part 1 postures and Part 2 room marks):
  share of time right and steps at least half right; between steps (step end + 30 s to the next press, person at the
  Mac): share with a room A / B / C claimed; nobody home (baseline, both Empty tests): share with a room claimed;
  walking steps right; per-tick accuracy over all scored ticks (6 states). T0 / T1 / T2 are recomputed on the same
  gap-free trace with the same room model minus the Entrance class.
- **Pass:** the tracker right on at least 80 % of still steps (at least half their time), at most 10 % room claims
  between steps and at most 10 % with nobody home. Primary of Amendment 2 (D): per-tick accuracy with the layout
  against without it. No parameter is tuned on tonight's data.

### Deviation from amendment 3 (recorded 2026-12-22 about 03:05, after the run)

The page's review replay could not run gap-free within time and memory (it skips data far from steps; without
skipping it grew past 10 GB and was stopped). The tracker's inputs were therefore computed straight from the raw
stream (`phase1/analysis/2026-12-22_raw_trace.py`): each link's fast lag-1 (2 s) as the motion statistic, motion
when a clean link exceeds its 99th percentile with nobody home, and the D-034-style slow variation against the
baseline median as room features. Ticks are 0.5 s, so the transition probabilities were scaled to keep amendment
3's per-second rates (0.125 and 0.00125 per tick). Everything else as fixed. After the pre-registered run failed,
an exploratory rerun z-scored the room features per session (the session's own moving ticks, no labels).

## Amendment 4 (2026-12-22 about 03:15): replication of the training-free activity rule, fixed before running

**Frozen procedure** (not the two numbers): in each session, thresholds = the 99th percentile over 50 s windows (5 s
steps) of that session's own FIRST nobody-home baseline, for the fast statistic (median over the window of each
link's 2 s lag-1, highest link) and the slow statistic (lag-1 of 4 Hz block means with the trend below 0.08 Hz
removed, highest link). A window is walking if fast > its threshold, else standing if slow > its threshold, else
resting or empty. Test windows: 50 s from 10 s after each step's start. Inputs: `2026-12-22_raw_trace.py`.

- **B1, the 2026-12-20 sessions** (01:39: 2 walks; 02:07: 8 walks; 22:23: 12 room blind tests with a person walking, 3
  Empty blind tests). **Pass:** at least 95 % of the 22 walking windows called walking, and every one of the 3 held-out
  nobody-home windows (the Empty blind tests) called resting or empty. False "walking" and false "standing" calls are
  reported separately. Exploratory alongside: the room from the strongest board.
- **B1b, literal variant** (expected to be fragile): tonight's numbers 0.016 and 0.084 applied unchanged to those sessions.
- **B2, another building: not possible.** No Phase 0 raw recordings were kept on this Mac (only logs); stated as such.
- **B3, a standing person on another night: not possible.** The other sessions hold walking and nobody-home only.
- **The fast statistic's noise level between sessions** (exploratory): per session, the nobody-home level and spread
  against the theoretical -1/T, packet loss and gaps, the Mac's Wi-Fi state; then the same with pairs next to a gap
  left out (only pairs inside runs of at least 5 consecutive packets), to see whether one threshold could hold across
  nights.
- **C, sturdiness of the standing result inside tonight** (exploratory, a grid, no tuning): block rate 2, 4, 5 Hz x
  trend cut 0.05, 0.08, 0.1 Hz (AUC standing vs nobody home, thresholds per setting from the nobody-home windows);
  thresholds from the early nobody-home recordings (22:34-22:46) applied to the late steps, and from the late one
  (00:44) to the early steps; the first 20 s against the last 20 s of each standing step.

## Amendment 5 (2026-12-22 about 03:35): the door-event rule, frozen after the development part, before the held-out look

Exploratory study F (`phase1/analysis/2026-12-22_door_events.py`). Developed on the steps that started before 01:00 (33
steps: 28 room steps, 5 with no door); 12 variants tried (last 2 / 3 / 5 s of motion or the peak, r = 1.5 / 2 / 3).
**Frozen rule:** per 0.5 s tick and link, m = lag1 / (1 - lag1) of the fast statistic (lag-1 clipped to +-0.99; a link losing
10 %+ of packets left out); motion = a clean link above its 99th percentile with nobody home (that session's nobody-home
recordings). Entry of a step: the motion ticks from 25 s before its start to the start, the LAST 5 s of them; exit: the
motion ticks from its end to 20 s after, the FIRST 5 s of them. Score per link = mean m over those ticks; the door is the
room at the top link if its score is at least 1.5 times the second link's, else "no door". Development result: room steps
entries 17 of 28, exits 20 of 28 (chance about 1 in 3).
**Held-out tests, each run once:** (1) tonight's steps from 01:00 on (Part 2: room marks, small circles, Entrance marks);
(2) the 2026-12-20 sessions (01:39 and 02:07 walks, 22:23 room blind tests and Empty tests) with each session's own
nobody-home thresholds. Pass (stated now): room steps right in at least 2 of 3 for entries and for exits, in each held-out
set. Room B is reported separately (white about 10 dB down in Part 2).

## Amendment 6 (2026-12-22 about 03:35): small natural movements (K2) and breathing by the autocorrelation peak (Study 2b), fixed before running

Context: the user did not use a phone and did not move their hands in any unusual way during the steps
(noted at 03:22). The 12 sitting and lying steps of Part 1 are therefore natural sitting and lying, with whatever small movements a
person makes; the redone originals 9, 13 and 17 were recorded again because they showed strong movement, cause not
established. Neither K2 nor Study 2b has been computed on these steps before this amendment (the earlier analyses used
the 50 s median statistics, Study 2 the 0.1-0.5 Hz band ratio).

**Data, both tests.** Tonight's session. Positives: the 12 sitting and lying steps (6 each, two per room; not replaced),
from 10 s after the start to the stop (110 s). Negatives: the nobody-home chunks of the same length, [start + 10,
start + 120] and [start + 120, start + 230] of the baseline (#1) and both Empty tests (#2, #33): 6 chunks. AUC
(Mann-Whitney, ties half) of the score; one-sided exact permutation p over all 18 564 ways to choose the 6 negatives from
the 18. **Pass: AUC at least 0.80 and p below 0.05.** Robustness (reported, not the test): the 2026-12-20 baselines (01:39,
02:07, 22:23) added as 6 more negatives, each normalised by its own session.

**K2, small movements.** Per link, the fast statistic in 2 s windows every 1 s (F0's definition: per-packet normalised
amplitude, consecutive packets only, mean and linear trend removed, lag-1 averaged over the 107 subcarriers; a window needs
100 packets and 30 consecutive pairs), expressed in robust spreads above that link's nobody-home median: z = (value -
median) / (1.4826 x MAD) over all of the session's nobody-home 2 s windows. **Score: the highest z of the chunk over its
windows and the three links.** Also reported (not the test): the own board alone; sitting and lying separately; blips per
minute (windows with z above 5, merged when under 3 s apart) and the silent share P0 (windows with no blip) per group, on
any board and on the own board; the standing steps for comparison. Counted variant 1: the same with the SMARS weighting
(the mean over subcarriers of the squared lag-1 instead of the lag-1).

**Study 2b, breathing (method after Zhang et al., SMARS, same group as WiDetect).** Per link and subcarrier: the per-packet
normalised power (normalised amplitude squared), averaged in 0.1 s blocks (10 Hz; empty blocks filled by linear
interpolation), mean and linear trend over the chunk removed, autocorrelation rho_f(tau) for tau = 0 to 10 s.
Maximal-ratio combining: w_f = rho_f(0.1 s), C(tau) = sum of w_f rho_f(tau) over the subcarriers with w_f > 0, divided by
the sum of those w_f (C(0) = 1). **Score per link: the height of the first local maximum of C in tau = 2.0 to 7.5 s (8 to
30 breaths a minute); -1 if there is none. Best of the three links.** Secondary: the peak's prominence (its height minus
the lowest C between 0.1 s and the peak). Sanity check: the breathing rate 60 / tau_peak from the first and the second
half (55 s each) of a chunk, on the link that is best over the whole chunk, agree within 2 breaths a minute; the share of
agreeing chunks, steps against empty. Counted variant 2: the slow statistic with the SMARS weighting (4 Hz blocks, high-pass
at 0.08 Hz, the mean over subcarriers of the squared lag-1), on standing, sitting, lying and empty chunks of 110 s.
