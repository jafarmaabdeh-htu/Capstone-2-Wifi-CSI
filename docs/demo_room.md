# Room + motion demo

A local web page for the new site (D-022) with three TXs and one RX (D-023 to
D-026). It turns **green with "MOTION DETECTED"** and names the **room** the
motion is in; when the motion stops it shows where it was last seen. It was
built on 2026-12-19 for a blind test: walk into a room
after a delay and see whether the page names it. The step-by-step guide for a
session is `docs/test_day_room_demo.md`.

> This is a demo, not the Phase 2 or Phase 3 classifier. Its rules are
> hand-made and have not been evaluated on labelled data (D-027).

## Run it

```bash
tools/room_test.sh
```

This checks the three TXs first (`check_stream.py --expect-tx 1,2,3`), says in
plain words which board to look at if one is missing, then starts the demo under
`caffeinate` (the Mac stays awake) and opens <http://localhost:8791>. To start
the demo alone:

```bash
~/.venvs/csi-wifi/bin/python phase1/demo/room_demo.py
```

Options: `--lan` (serve on every interface so a phone on the same Wi-Fi can
watch; the URL is printed), `--teach` (teach the places right after
calibrating), `--forget` (ignore places taught before), `--k` and `--floor`
(per-link threshold = max(k × the 95th percentile of still scores, floor),
default 2 and 0.02), `--calib` (still seconds, default 10), `--delay` (seconds to
get into place before teaching or recalibrating, default 10),
`--teach-seconds` (default 15), `--test-delay` (blind test countdown, default
20), `--rooms` and `--boards` (which room and colour each TX ID has, default
TX1 = Room C orange, TX2 = Room B white, TX3 = Room A yellow), `--doors`
(written to the log, default `closed`), `--no-record`. Needs no internet:
the page has no external resources.

## How it decides

1. **Per link**, as in the Phase 0 demo: amplitude on the 51 usable LLTF
   subcarriers of every packet, divided by the packet's mean (AGC removed); over
   the last 1 s of that TX's packets, standard deviation over mean per
   subcarrier, median over subcarriers. One score per TX, 10 times a second.
2. **Calibration** (at start, then on **Recalibrate**): 10 s of stillness gives
   each link its own threshold = max(2 × the 95th percentile of its still
   scores, 0.02). The floor is lower than the Phase 0 demo's 0.05 so that small
   changes through closed doors can still clear it. Each link is then shown as
   its score ÷ its threshold ("× thr"). If a link's 95th percentile comes out
   over 3 × its median, someone moved during calibration: the page says so and
   asks for **Recalibrate**, because the threshold came out too high. A link
   needs at least 10 packets in the 1 s window to be scored.
3. **Motion** starts when any link goes above 1× its threshold and ends once
   every link has stayed below 0.7× for 0.8 s (hysteresis).
4. **Place, "nearest door"** (until rooms are taught): the room of the TX whose
   link is furthest above its own threshold (TX1 → Room C, TX2 → Room B,
   TX3 → Room A). If all three links are above threshold and within 60 % of the
   top one, "Hallway / entrance": motion near the RX or in the middle of the
   hallway moves every link.
5. **Place, "taught"** (after **Teach rooms**): for each place (Room A, B, C,
   Hallway) the user walks around for 15 s; the demo stores the mean *pattern*
   across the three links (log score minus the mean log score, so it ignores how
   hard someone moves and the day's baseline) in `phase1/demo/rooms.json`. While
   motion lasts, the nearest taught pattern names the place.
6. **Smoothing:** the shown place is the majority of the last 2 s of estimates
   and changes only when a new place holds 60 % of them.
7. **Events:** each motion episode is listed with its start time, duration and
   the places it went through; the last place is "where motion was last seen".
   After **Start blind test** (20 s countdown) episodes are marked `TEST`.
   Notes typed on the page go into the same list.

## What gets saved

Every run writes, with the same time stamp:

- `phase1/data/<time>_room_test.csi.txt`: every line from the RX, prefixed
  with the Mac's receive time (`<unix time> <line>`), checksums included; lines
  starting with `#` mark log messages and events. About 65 KB/s, so these files
  stay out of git (`.gitignore`); back them up separately.
- `phase1/data/<time>_room_test.json` (sidecar, in git): start and stop
  times, git commit and whether the tree had changes (D-019), door state, room
  and colour of each TX, settings, the RX boot banner, the calibration (still
  median, 95th percentile and threshold per link), the taught patterns, and every
  event and note. Rewritten every 10 s and at Ctrl+C, so a crash loses little.
- `phase1/logs/room_demo_<time>.log`: the console output.

## Known limits

- **Motion only.** A person sitting or lying still is not seen; the page falls
  back to "last seen". Still postures are Phase 2 work, from the raw data.
- **Closed doors and block walls** (D-024) weaken what the hallway TXs see of a
  room. A person moving inside a room may stay below threshold; teaching the rooms
  helps the place, not the detection.
- **TX3 and the RX are close** (both near the hallway's south-east corner,
  D-024), so the TX3 link is short and strong. Because each link is judged
  against its own threshold, that alone doesn't make Room A win, but motion in
  the entrance or the hallway's south end can look like Room A. The
  "Hallway / entrance" rule and teaching are the counter-measures.
- **Packet loss rises with motion.** On 2026-12-19 the TX3 link lost up to 32
  of 50 frames in a second while someone moved near it, against about 2 % when
  everyone was still. Hence the low minimum of 10 packets per window. The raw
  recordings keep the LINK counters, so loss itself can be studied as a motion
  cue later.
- **Anyone at the Mac is part of the scene**: every link ends at the RX beside
  it. Keep still during calibration and tests, or stay out of the entrance.
- **Placement-specific:** thresholds and taught patterns hold for these board
  spots and door states only.
