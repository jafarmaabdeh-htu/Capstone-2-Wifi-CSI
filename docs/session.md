# Session page: recording, training and blind tests

`phase1/session/session.py` (page `phase1/session/page.html`, port 8792) is the
tool for working sessions at the new site (D-029). Every step has **Start**, a
start delay, an **auto-stop timer** ("Record for", default 2 min, D-031) and
**Stop**, so one person can record alone. It also records
labelled data (the Phase 1 capture tool, label schema D-020), trains a small
model on it, and scores blind tests. The room demo (`phase1/demo/room_demo.py`,
`tools/room_test.sh`) stays available as a fallback. The step-by-step guide is
`docs/test_day_session.md`.

## Run it

```bash
tools/session.sh
```

Checks the three TXs (`check_stream.py --expect-tx 1,2,3`, plain-word result
per board), then starts the page under `caffeinate` and opens
<http://localhost:8792>. Options: `--lan` (a phone on the same Wi-Fi can open the
page), `--doors closed|open` (stored with every segment, default closed),
`--no-model` (don't load the last trained model), and `--replay FILE.csi.txt
--speed N` (play a recording instead of the RX; used for testing). No internet,
and no external resources.

## Step guide (2026-12-24)

```bash
tools/session.sh --guide            # the steps of the newest plan in phase1/plans
tools/session.sh --guide --trial    # a rehearsal: nothing goes to phase1/data
```

- **What it is.** A card at the top of the right column that walks through a step sheet. For each step it sets the
  page's own fields (button, place, activity, People, floor mark, note, record for, start delay), empties the floor
  mark and the note where the step has none, and says where to go and what to do. You press START yourself (the
  card's START or the page's own, or Space). Off by default: without `--guide` the page is unchanged.
- **The step list** is made from the sheet by `phase1/session/guide_plan.py` (never typed by hand):
  `phase1/plans/2026-12-23_sheet_steps.json` from `docs/test_day_2026-12-23.md`. `guide_plan.py --check` and
  `phase1/analysis/check_sheets_against_plans.py` prove it equal to the sheet and to the scorers' plans. If the sheet
  changes, run `guide_plan.py` again; the page warns when the sheet changed after its list was made.
- **After each step** the card shows the step's packet loss per board, the blind test's answer, and buttons: Next,
  "Truth: Empty, then next" for a blind test, "Record again: redo" and "Record again: loss redo" (adds "redo" or "loss
  redo" to the note, once per step). Board moves and STOP POINTs have cards of their own. "All steps" lists every
  step with a tick when it was recorded; a click goes there. Where you are survives a page reload (kept in the
  browser).
- **Timed actions** (a step's spoken cues): at each action's time from the recording's start, a short tone (Tink,
  unlike START's Submarine and END's Hero), then the action's words, made once at start with macOS's own voice
  (offline). "Tone only" is a setting. "Sound check" plays every action once, after 20 s. Sound cues "off" or
  `--mute` silences them.
- **Checks shown with their numbers** (you decide): white's level after the baseline (saved as a note, W0), the room
  for the sitting and lying steps, the 1-minute check before pink moves back 3.3 m, and the check of every link
  against the baseline before Part 3. Block D's distances and the high board's heights are typed into small boxes
  that fill the step's note in the sheet's wording.
- **Saved with each guided recording** (the sidecar's segment; nothing else changes): `plan_step` (the sheet's step
  code), and for a step with timed actions `timed_cues` (seconds, words), `timed_cue_mode` and `timed_cues_played`
  (each action's planned time, the actual time on the raw stream's clock, `offset` from the recording's start, and
  `late_ms`). The sidecar also names the plan (`guide`). The run log lists every timed action with its lateness.
- **Trial** (`--trial`): every step records 10 s after a 5 s start delay; a step with timed actions plays its first
  two (from 8 s); files go to `phase1/trial/` (git-ignored), with a copy of the model, so that nothing reaches
  `phase1/data` or the page's model.

## The steps

Every step has **Start**, with a start delay (0 to 90 s, default 20 s), **Record
for** (30 s, 1, 2, 3 or 5 min, any other length, or manual; default 2 min: the
step stops by itself), and **Stop** (ends it early, or cancels it during the
delay). The space bar also starts or stops. **Sound cues** (default loud, all
offline: macOS system sounds and the built-in voice): at Start the voice says
where to go and when the recording starts; when it starts, two sonar pings and
"Recording for 2 minutes"; when the timer ends, a fanfare and "Finished. You can
come back". **Test sound** plays both; the page shows the Mac's volume and
warns below 60 %. A big countdown shows the time to the start and the time left.
The timer runs on the data's clock, with a wall-clock fallback if data stop.

| Step | What it is for | Labels |
|---|---|---|
| **Baseline** | Everyone keeps still, or nobody is inside. Gives each link its still level, its motion threshold (2 × the 95th percentile of the still score, at least 0.02), its reference amplitude profile and RSSI. Needed before anything else; redo it whenever a board moves | still / house empty |
| **Teach** | Someone in a place doing something: the labelled data | place (Room A, B, C, Hallway, Entrance), activity (walking, standing, sitting, lying, empty), people (0, 1, 2, 3+), floor mark, note |
| **Blind test** | Start, the person goes somewhere unknown to the page, Stop, then click where they really were | truth (entered afterwards) |

At Stop, each segment is checked and the table shows the results: packets per
second and loss per link (with a hint when a TX runs at half rate, i.e. still on
firmware 0.3.x), "movement during the baseline", "motion seen only 14 % of the
time: this place may be hard to see". Segments can be deleted (left out of
training, kept in the recording) and restored.

**Trims (D-031).** Each segment can ignore its first and last N seconds
(the "Ignore for training" boxes when starting it, or **trim…** afterwards). The
trimmed part is left out of training, of the teach checks, of a baseline's
numbers (recomputed: a trimmed baseline in use changes in place and a model
trained on it is marked for retraining) and of a blind test's answer. To make
that possible, windows store baseline-free ingredients (the 1 s motion and band
values, the 5 s profile, RSSI and slow variation), and the features are computed
against the baseline when training.

**Walk-in / walk-back suggestion.** At Stop, the page looks at each link's 1 s
motion score (in units of its still level) over the segment and the 12 s before
it. A "burst" is one link above max(4 ×, 1.25 × its 99th percentile in the
segment's middle), or two links above max(3 ×, 1.1 × P99) at once. A burst run
that already exists at the start is a walk-in: ignore until it ends plus 5 s
(the long features look back 5 s). A run that reaches the last 12 s is a
walk-back: ignore from 2.5 s before its first strong second. The page offers the
trim; the user accepts it (**use**) or types another. On 2026-12-20 the middles
of the teach segments never went above 4.1 × still, the walk-backs reached 6 to
15 ×, and the two baselines had no burst
(`phase1/analysis/2026-12-20_walkback.py`).

**Review (`--review STAMP_session.json`, port 8793).** Rebuilds a recorded
session from its raw file with the same code (segments started and stopped at
their recorded times; about 17 s for a 42 min session), then shows the
suggestions and whether each segment is usable, and allows trim, delete,
restore, truth and Train. Edits go to `STAMP_session.edits.json`, a model to
`STAMP_session.model.json`; the recording and its sidecar are not changed.
Blind tests are re-answered by nearest door (the live model is not loaded).

The page warns when a link's RSSI stays more than 10 dB from the baseline for
20 s: probably a moved board, so record a new baseline. On 2026-12-19 a moved
board shifted RSSI by 14 to 18 dB, while people moving swung it by up to about 8
dB.

## Features and model

Every 0.5 s, per link, from per-packet-normalised amplitudes on the 107 usable
subcarriers (LLTF 51 + HT-LTF 56), 21 numbers:

- the motion score (1 s window, median over subcarriers of std/mean), and the
  same per subcarrier band (8 bands, LLTF and HT-LTF in quarters);
- the mean amplitude profile over 5 s against the baseline profile, in dB, per
  band (8) and as RMS: the static cue that could reveal a still person;
- RSSI against the baseline, slow variation over 5 s (breathing, sway), and
  the motion score against the still level.

63 features for the three links, available only when all three links are
present. **Train** fits two shrunk linear discriminants (numpy only, with
standardised features and the pooled covariance pulled halfway to its
diagonal, equal priors): **place** (taught places, plus "Empty" from teach
segments with the activity "empty") and **activity**. Only teach segments with
the current baseline count, after their trims. A class needs 10+ windows (5+
s). The page averages the probabilities over the Response setting's pooling
time (0.6 / 1.2 / 2 s) and shows "unknown" unless the average reaches 60 % (or
a first single answer 75 %) and the window is within 1.5 × the 99th-percentile
distance of the training windows.

**The held-out check is by segment, never by window** (leaky-evaluation
pitfall): when every label has 2+ segments, each segment is predicted by a model
trained without it. With only one segment for some label, the check falls back
to training on the first 60 % of every segment and testing on the last 40 %,
and the page says this is optimistic. **Teach each place at least twice.**

MOTION / STILL always comes from the baseline-calibrated detector (with or
without a model). Without a model the room comes from "nearest door", as in the
room demo; the page says "Not trained: rules only" and shows why Train refused.

## Motion detector (D-032)

**Sensitive** (default): per link, the lag-1 autocorrelation of each
subcarrier's amplitude from packet to packet (consecutive sequence numbers
only; mean and linear trend removed), averaged over the 107 subcarriers. Noise
alone gives about 0; a person moving makes the channel change smoothly, so it
rises even when the amplitude spread barely does. The score is the largest
link's rise above its baseline median, median-smoothed; MOTION when it passes
the threshold learned from the Baseline (per Response setting: the highest of
the baseline's 99.7th percentile, median + 4 robust sd, and median + 0.03), or
when the old spread rule fires (strong motion, fast). The per-link levels
(each over its own threshold) name the room. Response setting = window and
smoothing: Fast 1 s / 1 s, Balanced 2 s / 2 s, Steady 5 s / 5 s.

**Rule only**: the old rule (any link's 0.75 s amplitude spread above 2 × its
baseline 95th percentile).

Measured (page code replayed on 2026-12-20; `--detector`, `/detector`):

| Step (motion % of the time) | Rule | Fast | Balanced | Steady |
|---|---|---|---|---|
| 01:50 Room A walk, 3 min, timer | 1 | 99 | 100 | 100 |
| 00:35 Room A ×4 (trimmed) | 0 / 73 / 1 / 31 | 2 / 94 / 1 / 65 | 2 / 100 / 1 / 80 | 100 / 100 / 22 / 100 |
| 00:35 Room B (trimmed) | 0 | 47 | 68 | 100 |
| False alarms on a later baseline, per 5 min | 0.8 | 2.5 | 1.7 | 1.7 |
| Weak synthetic motion: MOTION / STILL after | missed | 0.5 / 1.9 s | 1.0 / 3.6 s | 2.5 / 8.5 s |

Not measured yet: false alarms with someone sitting still in a room.

## Site and person (D-035)

Every session records which place it is (`--site`, default `home-downstairs`, "Home, Down Stairs", the place of all
recordings so far) and who is walking (`--person`, default `P1`; the page's Person field changes it per step).
Each place has a description in `phase1/sites/<site>.json` (layout, wall and door materials,
board positions and distances, door states); a new site name creates a stub to fill in. The sidecar
stores the site, its description and the person; every segment its person; every blind test the
site of the room model in use. A model stores the site it was trained at; at another site the page
warns that its rooms are the other site's, and its blind tests count as cross-site. The metrics
report splits blind tests into in-site and cross-site, and `tools/metrics.py` with several sessions
gives a table per (trained at, tested at) pair. Sessions recorded before D-035 count as `home-downstairs` (first called `site-1`).

## Activities, rooms and floor marks

The room model (D-034) learns rooms from teach steps whose activity is **walking** only: a person standing,
sitting or lying still changes the links too little to tell rooms apart, and mixing those steps in would
blur the rooms. The activity model learns from every teach step (the 63 features: motion and signal shape
against the baseline), with the same honest check, shown on the Model card as "Activity: N % right on steps
it never saw". Its signal-shape features drift over time (D-034), so steps of each activity spread over the
session in a mixed order are needed for a fair score.

Floor marks (Q12, D-021): the Floor marks card stores named marks with measured distances to TX1, TX2, TX3
and RX in `phase1/sites/<site>.json`; a teach step on a mark stores those distances, the nearest board and
far / close / very close (under 1 m, 1 to 2.5 m, over 2.5 m), and the export carries them.

## Interference guard (D-036)

A link that loses more than 10 % of its packets over the last 3 s is left out of the motion decision,
and no room is named until it is back under 6 % for 3 s; with two or more such links the page shows
"INTERFERENCE: paused". The warning bar names the links. The run log and the recording mark the start
and end of each interference period; a blind test stores how much of it was paused (the metrics table
shows it, and a check appears above 5 %). On by default; the "Guard" button or `--no-loss-guard` turns it
off.

## Response setting (D-030)

Fast / Balanced (default) / Steady, top right of the live view (or
`--response`). They differ in update period (0.1 / 0.2 / 0.25 s), motion window
(0.5 / 0.75 / 1 s, each with its own threshold from the baseline), the quiet time
before STILL (0.4 / 0.6 / 1 s) and how long room evidence is pooled (0.6 / 1.2 /
2 s). The room appears as soon as one link clearly leads, without waiting a
fixed time. Measured on the 2026-12-19 recording (50 Hz): MOTION and the room
after 0.26 / 0.41 / 0.50 s, STILL after 1.1 / 1.2 / 2.1 s
(`phase1/analysis/2026-12-19_latency.py`). The trained model always uses the
same 1 s / 5 s features.

## Placement check

After each teach segment the page records how strongly each link reacted
(median motion score over its still level). When two links react the same way
in every taught place (within 25 %), it warns "TXa and TXb react the same way in
every taught place: move them further apart". Two boards that close together
can't tell those places apart (D-024 spacing rule).

## Saved files

Same scheme as the room demo, named `<time>_session`:
`phase1/data/<time>_session.csi.txt` (raw lines with receive times, `#` marks
for every event, git-ignored) and `<time>_session.json` (sidecar: git commit,
door state, board banner, baseline values, every segment with its labels, times,
checks, predictions and truth, the model summary, events), plus
`phase1/logs/session_<time>.log`. Each segment in the sidecar also has its
timer, cues, trim, suggested trim, the seconds used and how it stopped
(`stopped_by`: auto or manual). The model is kept in `phase1/session/model.json`
and loaded at the next start, but only used once a baseline is recorded (and
marked "made with another baseline" until it is retrained).

## Tested (2026-12-19)

The user's first room session (format 3), and the same data converted to
format 4, were replayed through the page at 4 to 6 × speed: baseline, teaching
Room A (twice), B, C and Hallway at the user's real teach times, training, and a
blind test with truth. Results matched the analysis: Room C was barely visible
(motion seen 14 % of the time); the optimistic check gave 71 to 75 %, with Room
C confused with the hallway. Live with the pink RX on 0.4.0, the launcher and
page run. **Not yet tested with real TXs at 100 Hz.**
