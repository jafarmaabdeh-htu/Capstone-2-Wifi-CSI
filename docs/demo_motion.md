# Quick demo: motion detected / still

A small local web app built on top of Phase 0: the page turns **green with
"MOTION DETECTED"** while someone moves between the boards and **stays black**
while the room is still. Built on 2026-12-08 as a quick
demo, ahead of Phase 2.

> This is a demo, not the Phase 2 motion detector. Its threshold is set by eye
> from a few seconds of calibration and has not been evaluated on labelled
> data (D-018).

## Run it

Works with firmware 0.3.0 (pink RX on the Mac's cable, up to three TXs on their
batteries; D-023) and with 0.2.0 (one TX).

```bash
~/.venvs/csi-wifi/bin/python phase0/demo/motion_demo.py
```

Then open <http://localhost:8790> and **stay still for the first ~7 seconds**
(2 s settle + 5 s calibration). Stop with Ctrl+C. The demo holds the serial port,
so stop it before running `check_stream.py`.

Options: `--port` (default: the only `/dev/cu.usbserial*` port), `--http-port`
(default 8790), `--window` (seconds per decision, default 1.0), `--calib`
(calibration seconds, default 5), `--threshold` (fixed threshold, skips
calibration), `--tx N` (use only the link from TX N), `--use-saved` (start with
the last saved threshold made with the same `--tx` choice), `--room` (a label
saved with the threshold, default `new-site`).

Thresholds saved before firmware 0.3.0 (the study house, one link) are not
reused: `--use-saved` calibrates instead, so at the new site the demo always
starts by calibrating.

The page also shows the live score and threshold in small text at the bottom, and
a **Recalibrate** button: click it, sit still, and it re-learns the threshold
(2 s settle, then 5 s).

## How it decides

1. Every CSI packet: amplitude on the 51 usable LLTF subcarriers (k = +1 dropped,
   D-017), divided by the packet's own mean amplitude. This removes the per-packet
   gain changes (AGC), keeping only the shape across subcarriers.
2. Every 0.1 s, separately for each TX link, over its last **1 second** of
   packets (~48 at 50 Hz): for each subcarrier, standard deviation divided by mean
   over time; the link's score is the median over subcarriers. This is the
   Phase 0 "temporal variation" metric on a short window.
3. With several links, the demo's **score** is the **highest link score**: motion
   near any one TX counts, which suits a layout with a TX at each room's door
   (D-024). Calibration learns the threshold on that same highest score, so the
   extra chances of a false alarm from three links are part of the still
   baseline. A link needs at least 15 packets in the window and a packet in the
   last 1.5 s to count; `--tx N` uses link N only. The console prints every
   link's score once a second.
4. **Calibration:** during the first 5 s of stillness, threshold-on = max(2 × the
   95th percentile of the still scores, 0.05); threshold-off = 0.7 × threshold-on.
5. **Decision with hysteresis:** green as soon as the score exceeds threshold-on;
   back to black once the score has stayed below threshold-off for 0.8 s. This
   stops flicker at the boundary.
6. No CSI for 1.5 s shows "No CSI data" instead of black, so a dead link never
   looks like a still room.

Architecture: one Python process (`phase0/demo/motion_demo.py`). A thread reads the
serial port (checksums verified, damaged lines discarded), a thread updates the
detector, and a small web server (Python standard library, localhost only)
serves the page and pushes the state 10 times per second with Server-Sent
Events. No extra packages beyond `pyserial` and `numpy`.

## First run (2026-12-08)

Room A, boards in opposite corners. The user sat at the laptop, then walked
between the boards twice. Server log, one status line per second:

```
calibrated: still score median 0.050, 95th percentile 0.105 -> threshold on 0.210, off 0.147
running     score 0.031  threshold 0.210  motion no    97.5 pkt/s
running     score 0.134  threshold 0.210  motion no    99.5 pkt/s     <- starts walking
running     score 0.266  threshold 0.210  motion YES   96.0 pkt/s
running     score 0.223  threshold 0.210  motion YES   95.5 pkt/s
running     score 0.261  threshold 0.210  motion YES   94.5 pkt/s
running     score 0.249  threshold 0.210  motion YES   95.5 pkt/s
running     score 0.115  threshold 0.210  motion YES   97.5 pkt/s     <- hysteresis keeps it green
running     score 0.044  threshold 0.210  motion no    96.5 pkt/s     <- stopped
running     score 0.131  threshold 0.210  motion no    97.5 pkt/s
running     score 0.295  threshold 0.210  motion YES   97.0 pkt/s     <- second walk
running     score 0.178  threshold 0.210  motion YES   96.0 pkt/s
running     score 0.097  threshold 0.210  motion no    95.0 pkt/s
```

- **Seated:** score 0.025 to 0.064 for about 40 s, black throughout, no false
  alarms.
- **Walking:** score 0.22 to 0.30, green within about a second of starting,
  black again about a second after stopping.
- The threshold (0.210) came out high because calibration caught some movement
  (peaks of 0.12 while reading), so walking only just clears it. Recalibrating
  while fully still should give a threshold near 0.10 and a more sensitive demo.

## Known limits

- **Placement-specific:** the threshold is learned for this room and board
  placement; move a board and recalibrate.
- **Anyone, anywhere:** it reacts to any motion that changes the multipath,
  including people in the neighbouring rooms (gypsum walls, Q3) or a fan.
- **Big motions only:** small movements while seated (typing, breathing) are
  meant to stay below the threshold; slow or small gestures may not trigger.
- **One TX-RX link:** it says *that* something moved, not *where*.
