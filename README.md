# WiFi CSI sensing with ESP32

> **Start here**
>
> - **Results:** [all tests in one table](docs/results/2026-12-27_all_tests_table.md) and the
>   [session of 28 December](docs/results/2026-12-28_rc_results.md). The status table further down was last updated on
>   20 December.
> - **Data for models:** [model_data/](model_data/README.md) has every labelled step ready to load, with an example that
>   trains and tests the project's models.
> - **Recordings:** in the release [recordings-2026-12-28](https://github.com/jafarmaabdeh-htu/Capstone-2-Wifi-CSI/releases/tag/recordings-2026-12-28). [DATA.md](DATA.md) lists them, says how to unpack them, and links the
>   public datasets used for comparison.
> - **Running it elsewhere:** 12 analysis scripts of 20 and 22 December contain the path of the computer they were
>   written on (`/Users/camel/Documents/University/CSIWifi`). Replace it with your own folder.
> - **Firmware:** derived from Espressif's [esp-csi](https://github.com/espressif/esp-csi), Apache License 2.0
>   ([copy](firmware/LICENSE-esp-csi.txt)).

Sensing people from WiFi **Channel State Information** measured by low-cost
ESP32 boards: what a person is doing, which board they are nearest to and how
near, and how many people are in the room, **in any environment, not only the
place it was trained in** (the success criteria below). Cross-environment
generalisation is a core goal (D-035): how well do models trained in one place
work in another, and how much do baseline calibration, a few teaching walks and
domain adaptation close the gap?

## Success criteria

Three targets, each classified from CSI (D-020), and a fourth criterion that applies
to all of them (D-035):

| Target | Question | Classes |
|---|---|---|
| 1. Activity / posture | What is the person doing? | empty, standing, walking, sitting, lying |
| 2. Proximity | Which of the four boards is the person nearest to, and how near? | nearest board (one of four); distance: far / close / very close |
| 3. People count | How many people are in the room? | 1, 2, 3 or more (0 is "empty" in target 1) |
| 4. Other environments | Do targets 1 to 3 still work in a place the system was not trained in? | every target reported in-site and cross-site: train in place 1, test in place 2 with (a) no adaptation, (b) baseline-only calibration, (c) a few teaching walks (k-shot), (d) a domain-adaptation method (CORAL / feature alignment first, DANN later) |

Every recording is labelled for all three targets from Phase 1 on:
`activity`, `nearest_device`, `proximity`, `n_people`, plus the person's
floor-mark ID and the measured distance from that mark to each board, from which
`nearest_device` and `proximity` are computed. Proximity cut-offs: very close
under 1 m, close 1 to 2.5 m, far over 2.5 m (Q12). Room names (Room A, B, C)
are site-specific; the portable location target is the nearest board plus far /
close / very close, and the zone relative to the boards (D-035). Every session
also records a site ID and description, the person ID and the firmware / commit,
and data are split by site, session and person, never by window.

Decided on 2026-12-19: three TXs and one RX (D-023), a TX beside each room's
door and the RX in the entrance (D-024), the proximity cut-offs (Q12), and
firmware 0.3.0 for that setup (D-025), and the link on channel 6 (D-026). Still open: lying on a bed versus where
the boards are (Q14), which classes are recorded where (Q16), the serial line
format (Q17), and power for three TX boards (Q18). The new site is described in
`docs/environment.md`.

## Status

The plan below follows D-023: three TXs and one RX, all three links from Phase 1 on.

| Phase | Goal | Status |
|---|---|---|
| 0 | Toolchain, firmware, 1 TX + 1 RX streaming CSI over serial | **Milestone met** (2026-12-08): end-to-end PASS on battery, CSI reacts to walking. Both boards on fw 0.2.0 (orange TX reflashed 2026-12-19) |
| 1 | Firmware 0.3.0 for 3 TX + 1 RX (`tx_id` on every CSI line, D-023, D-025), so every recording has all three links. Capture tool: CSV/NPY with timestamps and labels for all three targets (`activity`, `nearest_device`, `proximity`, `n_people`, floor mark and distance to each board), start delay so the room can be empty, live heatmap, gap handling (Q11) | **Done** (2026-12-20): firmware 0.4.0 on all four boards, 100 Hz per TX (D-028); session page as the capture tool (auto-stop, labels, floor marks with distances, site and person, trims, review, metrics; D-029 to D-036); export to NPZ + CSV index (`tools/export_session.py`, `docs/data_format.md`) with gap handling (D-037); live heatmap (`/heatmap`) |
| 2 | Target 1, activity / posture (5 classes): variance baseline, then ML classifier | **Started**: walking vs empty with the autocorrelation motion detector (D-032). Standing, sitting and lying not recorded yet |
| 3 | Data-collection protocol; target 2, proximity: nearest device and far / close / very close | **Started early**: which place (Room A/B/C, Hallway) with a shrunk LDA on each link's slow variation, 87 % on held-out walks (D-034). Distances not labelled yet |
| 4 | Localisation and nearest device on the three links; target 3, people count (1 / 2 / 3+) | Not started (one person so far) |
| 5 | **Core (D-035):** cross-environment generalisation and domain adaptation, on all three targets: a second site recorded early (as soon as the protocol is stable) with the same protocol and board roles, ideally a third (the study-house rooms are a candidate); no adaptation / baseline-only / k-shot / CORAL, then DANN | Not started. The motion detector already calibrates from the baseline alone: the first cross-site result to verify. The installed room model (D-034) is site-specific |
| 6 | Write-up | Not started |

## Quick start

Setup (D-023, D-024): the **RX on the MacBook's USB cable** in the entrance (it
streams CSI), the **three TXs on battery** in the hallway (they only need power).
Boards: pink = RX, orange = TX1, the two unlabelled boards = TX2 and TX3. One USB
cable, so boards are flashed one at a time; a TX is never on USB with its cell
connected (D-015).

```bash
tools/fw.sh ports
```

```bash
tools/fw.sh flash rx /dev/cu.usbserial-1240
```

```bash
tools/fw.sh flash tx /dev/cu.usbserial-1240 --id 1
```

```bash
~/.venvs/csi-wifi/bin/python tools/check_stream.py --port /dev/cu.usbserial-1240
```

On the RX port, `--expect-tx 1,2,3` makes the check fail unless all three TXs
are heard.

`tools/fw.sh` loads ESP-IDF by itself. To use `idf.py` or `esptool.py`
directly, run `source tools/idf_env.sh` once per terminal.

**Quick demo:** a web page that turns green with "MOTION DETECTED" when someone
moves (stay still for the first ~7 s while it calibrates; details in
`docs/demo_motion.md`):

```bash
~/.venvs/csi-wifi/bin/python phase0/demo/motion_demo.py
```

Then open <http://localhost:8790>.

**Session page** (new site, three TXs; the main tool from 2026-12-19): record a
baseline, teach places and activities with manual Start/Stop, train, run scored
blind tests (`docs/session.md`; step-by-step guide: `docs/test_day_session.md`):

```bash
tools/session.sh
```

**Room demo** (the earlier, simpler page, kept as a fallback): names the room the motion is
in, for a blind test. One command checks the three TXs, starts it at
<http://localhost:8791> and records everything (`docs/demo_room.md`; step-by-step
guide for a session without internet: `docs/test_day_room_demo.md`):

```bash
tools/room_test.sh
```

## Layout

```
README.md            this file
requirements.txt     Python packages for tools/
docs/
  DECISIONS.md       every decision with its reasons, open questions, pitfalls
  phase0_setup.md    Phase 0 runbook: install, build, flash, verify, troubleshooting
  environment.md     rooms, RF survey, hardware inventory
  csi_primer.md      RF and CSI concepts, added as they come up
  papers.md          related work and how each paper relates to this project
  demo_motion.md     quick "motion detected" web demo: how it works, first run
  session.md         session page: manual recording, model, blind tests
  test_day_session.md  step-by-step guide for a session without internet
  analysis/          write-ups of recorded sessions (2026-12-19_first_room_tests.md)
  demo_room.md       room + motion demo for the new site: how it works
  test_day_room_demo.md  step-by-step guide for a demo session without internet
  img/               pictures, such as the new site's floor plan
firmware/
  README.md          firmware design, TX IDs and the serial line format
  csi_tx/            TX firmware (ESP-IDF project)
  csi_rx/            RX firmware (ESP-IDF project)
  components/csi_common/include/csi_link.h   settings shared by every board
tools/
  fw.sh              build / flash / monitor firmware
  idf_env.sh         load ESP-IDF into a shell
  check_stream.py    stream health check per TX (PASS/FAIL)
  session.sh         one command for a session: check TXs, start the session page, open it
  room_test.sh       the same for the room demo
  serial_loadtest.py measure the serial link with the --loadtest RX build (D-028)
phase0/
  demo/motion_demo.py   quick motion demo web app (http://localhost:8790)
  demo/thresholds.json  saved demo thresholds (used with --use-saved)
  logs/                 Phase 0 build, flash and test logs (study house)
phase1/
  session/session.py    session page (http://localhost:8792), page.html, model.json (after Train)
  analysis/             scripts and outputs behind docs/analysis/
  demo/room_demo.py     room + motion demo web app (http://localhost:8791)
  demo/rooms.json       places taught in the room demo (created by Teach rooms)
  data/                 raw recordings (*.csi.txt, not in git) and their JSON sidecars
  logs/                 logs from the new site on: surveys, builds, flashes, checks
```

Hardware: 4 × ESP32-WROOM-32UE with external antennas, 4 × 18650 cells,
MacBook Pro M5 (macOS 26). Software: ESP-IDF v5.5.6, firmware derived from
Espressif's esp-csi.
