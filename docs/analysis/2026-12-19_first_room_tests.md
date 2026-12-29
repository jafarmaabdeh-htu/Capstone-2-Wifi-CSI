# First room tests: what the data says (2026-12-19, 21:10 to 21:34)

The user's first session with all three TXs sending at once, recorded by the room
demo (firmware 0.3.1, 3 × 50 Hz, channel 6, doors closed). The data is in
`phase1/data/2026-12-19_211058_room_test.csi.txt` (raw, 55 MB, not in git) and
`.json` (sidecar). The scripts are `phase1/analysis/2026-12-19_first_room_tests.py`
and `2026-12-19_timeline.py`, and the full numbers are in
`phase1/analysis/2026-12-19_first_room_tests_output.txt`.

> **Context:** this session was at home, before the trip, not at the new site.
> Where "Room A/B/C" were at home, and where the boards stood, is not recorded,
> so the room names below are the user's labels and say nothing about the new
> site's layout. No notes were typed during the session, so the blind tests
> can't be scored.

## What happened, from the recording

| Time | What the data shows |
|---|---|
| 21:11:01 to 21:11:11 | Calibration, all three TXs on (setup 1) |
| 21:11 to 21:13:28 | Short motion episodes, page answers flip between rooms |
| 21:13:28 to 21:21:02 | TXs switched off one by one, then back on: every TX restarted (sequence numbers back to 0) and its signal strength changed (TX1 -49 to -63 dBm, TX2 -39 to -57 dBm), so the boards were moved (setup 2) |
| 21:19:46 to 21:32:55 | Setup 2, **never recalibrated**: the demo kept setup 1's thresholds |
| 21:26:23 to 21:27:12 | "Start blind test" pressed 6 times in 12 s (each press restarted the 20 s countdown) |
| 21:27:36 to 21:27:39 | "Teach rooms" pressed 3 times (each press restarted the sequence) |
| 21:27:50 to 21:29:40 | Teaching: Room A (twice), B, C, Hallway, 15 s each |
| 21:29:40 to 21:32:55 | Test episodes, page answers flip between Room C and A |

The repeated presses and the missing recalibration after moving the boards
are the "calibration control" problem the user describes: the timed buttons
gave no sense of when something started or stopped.

## 1. Link health with three TXs: good

| | TX1 | TX2 | TX3 |
|---|---|---|---|
| Rate while on | ~49.6/s of 50 | ~49.6/s | ~49.5/s |
| Lost over the air | 0.80 % | 0.44 % | 1.13 % |
| Longest gap | 40 ms | 40 ms | 60 ms |
| Signal, setup 2 | -63 dBm | -57 dBm | -39 dBm |

- Serial link: 6 of 130,956 lines failed the checksum (0.005 %), 0 queue drops,
  queue never above 1 of 64. The RX's LINK counters match the lines received,
  so no record was lost between the RX and the Mac.
- Losses happen before the RX's CSI callback (over the air or in the radio).
  In this session they did **not** rise with motion (0.3 to 1.0 % in both still
  and moving 1 s windows; worst single second 12 to 20 %). The 32-in-50 burst
  seen at 21:02 was another layout, with someone right next to TX3.

## 2. How strongly each link reacts

Still level in setup 2 (median / 95th percentile of the 1 s score): TX1
0.021/0.038, TX2 0.022/0.034, TX3 0.025/0.035. The thresholds actually in use
(from setup 1) were TX1 0.124, TX2 0.042, TX3 0.084: far too high for TX1 and
barely above still for TX2. So in setup 2, TX2 fired at the slightest
movement and TX1 almost never did. That alone explains most of the "Room B"
answers.

While someone walked in each taught place: the median score as a multiple of
the setup-2 still median (and the share of 1 s windows above 2 × the still 95th
percentile):

| Walking in | TX1 | TX2 | TX3 |
|---|---|---|---|
| Room A (1st) | 2.3× (39 %) | 1.4× (18 %) | 0.8× (0 %) |
| Room A (2nd) | 1.4× (18 %) | 1.0× (14 %) | 0.8× (0 %) |
| Room B | 1.6× (11 %) | 2.4× (25 %) | 0.9× (0 %) |
| Room C | 1.4× (0 %) | 1.3× (0 %) | 0.9× (0 %) |
| Hallway | 2.6× (29 %) | 2.5× (18 %) | 0.9× (0 %) |

- **TX3 never reacted** to anyone, anywhere (0.8 to 0.9×). Its link was the
  strongest (-39 dBm): the RX sat close to it. When the direct path is short
  and strong, a person's reflection changes it very little. At the new site TX3
  also ends up near the RX (D-024): moving TX3 to the hallway's north-east
  corner (D-024's fallback) or the RX further from it should help.
- **"Room C"** barely registered on any link: a person there was mostly
  invisible to this simple score through the closed door.
- Whether "nearest door = strongest link" holds can't be judged here, because
  the home layout isn't known. What can be said: the strongest-reacting link
  depends as much on the link's own geometry (long, weaker links react more)
  as on where the person is.
- The taught patterns for Room A and Hallway came out almost identical (three
  log-scores: +0.38/+0.33/−0.72 against +0.35/+0.33/−0.68), and "Room C" was taught
  on frames with no motion visible (1 of 145 above threshold). So after teaching
  the page could not separate A from the hallway, and anything weak became "Room
  C". Three numbers per moment are not enough to tell rooms apart.

## 3. Is 50 Hz limiting? Partly

Spectrum of the per-packet-normalised LLTF amplitude on a 50 Hz grid (by
sequence number), power during motion relative to the still stretch, same band:

| Segment, link | 0.2–2 Hz | 2–5 | 5–10 | 10–15 | 15–20 | 20–25 Hz |
|---|---|---|---|---|---|---|
| Room B, TX2 | 70× | 28× | 19× | 6.2× | 4.5× | 3.6× |
| Hallway, TX1 | 6× | 20× | 11× | 6.9× | 6.1× | 4.6× |
| Long episode, TX1 | 51× | 67× | 38× | 14× | 6.6× | 4.2× |
| Long episode, TX2 | 20× | 18× | 9.4× | 5.5× | 4.3× | 4.2× |

Share of the power that motion adds, long episode: TX1 has 82 % below 5 Hz and 2.8
% in 15 to 25 Hz; TX2 has 68 % below 5 Hz and **10.7 % in 15 to 25 Hz**.

- Most of the motion signal is slow (below 5 to 10 Hz). The simple variance
  score lives there, so for it 50 Hz is enough.
- But on the more sensitive links the power is still 3.6 to 4.6 times the still
  level right up at the 25 Hz limit, and flat rather than falling. The spectrum
  goes on above 25 Hz and is being folded back (aliased) at 50 Hz.
  **Doppler-style features (walking speed, gait, limb motion) need the higher
  rate.** 100 Hz per TX doubles the clean range to 50 Hz. The 100 Hz data will
  show whether there is anything above 50 Hz.

## 4. Static (non-motion) differences: promising, not proven

Mean per-packet-normalised amplitude profile, RMS difference over subcarriers in dB:

| | TX1 | TX2 | TX3 |
|---|---|---|---|
| Calm stretch, 1st vs 2nd half (drift) | 0.10 | 0.15 | 0.60 |
| 5 s profile noise | 0.07 | 0.09 | 0.29 |
| Someone walking in a room vs calm | 1.7 to 2.7 | 0.4 to 2.0 | 0.2 to 0.5 |
| Setup 1 vs setup 2 (boards moved) | 5.4 | 2.4 | 0.9 |

- Over short times the still profile is stable to about 0.1 dB on TX1 and TX2.
  A person somewhere in the house shifts it by 0.4 to 2.7 dB depending on room
  and link: 4 to 25 times the drift. The *mean* profile, not just its
  fluctuation, carries information about where a person is. That is the cue
  that could let a still person (sitting, lying) be seen.
- Not proven: this session has no "person still in a room" segments and no
  "house empty" segments, and drift over many minutes or hours is unknown. The
  next session must record labelled segments: empty, person still in each
  room, person lying on each bed.
- A moved board changes the profile by 2 to 5 dB at once, far more than
  anything else. The software can detect it and ask for a new baseline.

## 5. LLTF against HT-LTF

On the same packets the two fields agree closely: amplitude-profile
correlation 0.96 to 0.98 on shared subcarriers. HT-LTF is scaled about 1.9 ×
higher, and its still noise is equal or a little higher (TX1 0.090 against
0.074, TX3 0.048 against 0.033). LLTF is no worse, so there is no reason to drop
it. Keep both (D-007).

## What this changes

1. **Manual control:** a baseline that the user starts and stops, redone
   whenever boards move (and detected automatically when they do); teaching and
   tests with explicit Start/Stop; no timers unless chosen. This is the new
   session page.
2. **Richer features and a trained model:** per-subcarrier fluctuation and the
   mean profile against the baseline, per link, instead of three scores, with
   segment-wise hold-out to see honestly what works.
3. **100 Hz per TX** (firmware 0.4.0, compact lines), measured against the
   serial link's real headroom.
4. **Board placement:** keep the RX away from any single TX. A short, strong
   link like TX3's is blind.
5. **Data to collect next:** labelled empty / still / lying / walking segments
   per room, so the static cue can be tested.

## Addendum: how the test felt in use (2026-12-19, evening)

Reactions were **slow**, and detections were **sometimes wrong,
especially between Room B and C**, with the B and C devices (TX2 and TX1) only
**about 1 m apart**. They will be moved further apart.

What the data adds:
- **B against C:** while someone walked in "Room C", no link rose much (TX1
  1.4×, TX2 1.3× their still level, no 1 s window above 2 × the still 95th
  percentile). So whichever link happened to be noisier named the room. In
  setup 2, TX2's stale threshold (0.042 against a still 95th percentile of
  0.034) also favoured "Room B". The two links were not identical: over the
  session their scores correlated about 0.5, and they reacted differently to
  Room A (2.3× against 1.4×) and Room B (1.6× against 2.4×). But starting only 1
  m apart they share most of their paths, which leaves little to tell B from C.
- **Slow:** the room demo judged motion over 1 s, waited 0.8 s before
  "still", and pooled 2 s of votes before changing the room. The miscalibration
  made it worse: TX2 sat above its threshold for minutes (episodes of 67 s and
  127 s).

Changes: a spacing rule in D-024 (TXs about 3 m or more apart, the RX about 3 m
or more from every TX); response settings on the session page with measured
reaction times (D-030: MOTION and the room after 0.26 / 0.41 / 0.50 s on this
recording for Fast / Balanced / Steady); and a warning when two links react the
same way in every taught place.

