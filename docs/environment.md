# Environment and hardware

## New site (from 2026-12-19)

All work from Phase 1 on happens at the new site, not in the study house (D-022);
nothing is carried over from the Phase 0 rooms below. Floor plan from the
user's sketch, 2026-12-19 (`docs/img/new_site_floor_plan_2026-12-19.png`). The
sketch is not to scale; D = door:

```
+-------------------+
|      Room C       |
|    4.70 x 5 m     |
|       (bed)       |
|                   +----------+------------------+
|                   D          |      Room A      |
+-------------------+          |     5 x 5 m      |
|      Room B       | Hallway  |       (bed)      |
|    4.70 x 5 m     |  3.80 x  |                  |
|       (bed)       |  4.70 m  |                  |
|                   D          D                  |
+-------------------+------D---+------------------+
|  Entrance (size not given)   |
+------------------------------+
```

| Space | Size | Position and doors |
|---|---|---|
| Room A | 5 × 5 m | East of the hallway. Door on the hallway's east wall, near its south end. A bed. |
| Room B | 4.70 × 5 m | West of the hallway, south of C. Door on the hallway's west wall, near its south end. A bed. |
| Room C | 4.70 × 5 m | North-west, north of B. Door on the hallway's west wall, near its north end. A bed. |
| Hallway | 3.80 m wide (west to east, between the rooms' walls) × 4.70 m long (north to south) | Between B and C (west) and A (east); doors to A, B, C and the entrance. |
| Entrance | About the hallway's size (user's estimate); exact dimensions TBD | South of Room B and the hallway. Door to the hallway in the hallway's south wall, toward its east end. |

| Item | Details |
|---|---|
| Walls | 15 cm standard concrete blocks |
| Ceiling | 2.70 m |
| Furniture | A bed in each of rooms A, B and C; other furniture TBD |
| Doors | Plain wood (user, 2026-12-19) |
| Windows | TBD |
| Board positions | User's constraint (2026-12-19): the board on the Mac's USB cable goes in the entrance, the other three in the hallway. Decided 2026-12-19: 3 TX + 1 RX (D-023), a TX beside each room's door and the RX in the entrance (D-024) |
| A surface for "lying" (Q14) | The beds in rooms A, B and C (but see Q14 and Q16) |
| Neighbours (Q3) | Nobody else is around unless the user asks someone to come |
| People for recordings | The user and a helper; the helper can be alone in the rooms, or both can be; a third person is available on demand (user, 2026-12-19; Q13) |
| A second, clearly different room for Phase 5 (Q2) | TBD |

**RF notes for this site.** 15 cm concrete block walls attenuate 2.4 GHz far
more than the study house's gypsum board (very roughly 10 dB or more per wall),
so the hallway boards see movement inside rooms A to C mainly through the
doorways (Q16). The doors are plain wood, which costs only a few dB, so even a
closed door lets far more through than the wall around it. **Doors stay closed**
during tests and recordings (D-024); log every door's state in each session all
the same: a door that moves changes the multipath.

**Noted on 2026-12-22, 21:09, about the recordings of 19-21 December:**

| Item | Note |
|---|---|
| Nobody-home recordings | In all baselines (and at 2026-12-20 02:26) the user was on the floor above the test rooms, roughly above Room A; nobody else was at home. |
| Doors | The latches of the three room doors are broken: the doors do not close fully, and not the same way every time. |
| Antennas | Each transmitter's sticky Wi-Fi antenna is stuck on its room's door, so a board's antenna moves with the door, and the boards sometimes move. **Since 27 December (found at 07:55): orange's and white's antennas are cut** (the flat sticker antenna or its wire, the user's finding); both boards came in 25-31 dB under 24 December and lost most packets, and they stay off the air until they get new 2.4 GHz antennas with a U.FL plug (also sold as IPEX or MHF1). Yellow's and pink's antennas are intact: yellow read about -50 dBm through the 27 December session. |
| Phone | Always on the floor above, never downstairs; its Wi-Fi and Bluetooth were on. |
| Pink and the Mac | Right in front of the hallway door, in the Entrance. |
| Floor marks | 0.5, 1.75 and 3.70 m. |
| Rooms | No metal inside the rooms; the beds are 70 cm high; lying is on the back. |
| Phase 0 | The user remembers the Phase 0 recordings in the phase0 folder; it holds the logs, the demo and its thresholds, but no raw CSI files (checked 2026-12-22). |

**The user's floor plan of 2026-12-24 (00:33), with the marks and the furniture** (`docs/img/floor_plan_2026-12-24_user.png`;
not to scale, no board positions drawn):

| Item | As drawn |
|---|---|
| Rooms | Room C (4.70 × 5 m) north-west; Room B (4.70 × 5 m) directly south of it; the Hallway (3.80 × 4.70 m) east of both; Room A (5 × 5 m) east of the Hallway; the Entrance south of Room B and the Hallway. |
| Doors | Room C's at the south end of its east wall (into the Hallway's north-west corner); Room B's at the south end of its east wall; Room A's at the south end of its west wall; the Hallway's door to the Entrance in the Hallway's south wall. |
| Floor marks | Room C's three marks run along Room C's south wall (the wall shared with Room B), west from the door; Room B's three along Room B's south wall (shared with the Entrance), west from the door; Room A's three north from the door along the west side, between the wardrobe and the beds. Mark 1 is the one nearest the door. |
| Furniture | A wardrobe on the west wall of every room. Room C: a double bed in the middle, head to the east. Room B: a double bed in the east half, head against the Hallway wall, nearer the north wall than the south wall (about 1.4 m off the south wall by the drawing). Room A: two single beds on the east side, heads to the east. |
| Consequences | The mark rows run along walls, not straight into the rooms; Room B's row lies along the Entrance wall, where pink sits; for block D, "across the wall from Room B's bed" is the Entrance side of the south wall at the bed's east-west position, with the bed about 1.4 m behind that wall. |

The session page's step guide draws the marks on its plan from this drawing (schematic). Tape measurements from the
user are to follow (24 December) and go here when they arrive.

**The night of 24 December (Part 1, session `2026-12-24_205425`; added 2026-12-25):**

| Item | Value |
|---|---|
| The set-up note typed on the page (21:13) | "Floor marks A1-A3, B1-B3, C1-C3 at 0.5 / 1.75 / 3.70 m from each room's door board: still there \| Direction of each row (straight in from the door? towards the bed?): All Rows are infornt of all rooms bed end \| Room B's bed: distance from the door wall ___ ; mattress height ___:" |
| Tape measurements | **Not yet:** Room B's bed distance and mattress height were left blank. The D-x forecast was therefore not re-run. The row direction does not enter the model. |
| Radios | The Mac's own log: Wi-Fi off from 21:04, Bluetooth off from 21:13, both until 00:19. Packet loss per step was at most 3.4 % on any link (median 0.5-0.9 %). |
| Link levels at pink (median dBm, orange / white / yellow) | Baseline -63 / -59 / -52 (20 December -65 / -56 / -56; 21 December -63 / -54 / -50). White stayed at -58 to -59 and yellow at -51 to -52 in every step. |
| Orange and Room C's door | Orange moved with Room C's door: -62 to -81 dBm from step to step. Per visit to Room C the median shift was 5 dB and the largest 19 dB (6 of 11 visits above 3 dB). The level was flat between uses. White (3 visits) and yellow (11 visits) did not shift by more than 1 dB. (S9.1, `phase1/analysis/2026-12-25_s9_1_output.txt`.) |
| The model's frame for Room B | Computed consistently (S10 part 0), the frame expects orange minus white of -1.8 to +0.5 dB lying and -6.2 to -4.6 dB sitting. Tonight orange saw the movements on the bed better than white: +5.4 dB lying, +1.9 dB sitting (slow statistic). The frame misses by 5-8 dB, against its own error of about 3.7 dB per difference. S9.2's first figure, about 18 dB, mixed the model's anchor level with tonight's and is withdrawn. Forecasts that rest on the frame (D-x) wait for the tape. |
| Tape numbers still missing (the sheet's fill-in table and D-x) | Room B's bed: distance from the door wall, distance from the hallway wall, mattress height. Antenna heights: orange, white, yellow. The Entrance's depth straight back from the hallway door (for P3). Pink's position from the hallway door. For D-x: white's spot behind the bed's head and pink's spot at the bed's foot end. For block D: pink to the bed and the walls between, before and after the move. |

### RF survey log (new site)

From the RX boot survey (passive scan, 200 ms per channel; `SCAN` lines, shown as
a table by `check_stream.py`). `HT40` = access points using 40 MHz.

**2026-12-19, about 20:00 local time**, pink RX on the Mac's cable, firmware
0.2.0, exact spot not recorded
(`phase1/logs/2026-12-19_01_check_rx_alone_new_site_fw0.2.0.txt`): 8 access
points heard.

| Channel | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| APs | 2 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 1 | 3 | 0 | 0 |
| Strongest (dBm) | -66 | - | - | - | - | -96 | - | - | -94 | -94 | -39 | - | - |
| HT40 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 |

OFDM frames from other devices on channel 11: about 55 per second. A second
boot about 20 minutes later (firmware 0.3.0,
`phase1/logs/2026-12-19_04_check_rx_alone_fw0.3.0.txt`) again heard 8: channel
11 three APs, strongest -33 dBm, about 52 frames/s; channel 1 three at -67 dBm;
channel 6 none.

Far quieter than the study house overall, but channel 11, the link channel
until then, carries the strongest access point (-33 to -39 dBm, probably the one
in this flat) and the most traffic, while channel 6 is nearly empty. **The link
moved to channel 6** (firmware 0.3.1, D-026). A third boot, with the RX on
channel 6 (`phase1/logs/2026-12-19_07_check_rx_alone_fw0.3.1_ch6.txt`), heard 6
access points, none on channel 6, and **0 frames/s** of other traffic on it.
Still to do: a 60 s loss comparison, channel 6 against 11, once the TXs run
(Q6).

## Phase 0 site: the study house (historical)

Rooms A and B were used for Phase 0 only (2026-12-08). Their descriptions and RF
surveys stay as the record of where the Phase 0 results were measured; nothing
new is based on them (D-022).

### Rooms

| Room | Description | Status |
|---|---|---|
| **A** (primary) | Study room, floor 2.0 × 2.0 m, ceiling 3.0 m. Three walls gypsum board, one wall is a glass door. | Phase 0 (2026-12-08); not used from 2026-12-19 |
| **B** | The room on the right of A: ours, same dimensions and materials. | Was the candidate second environment; not used |
| Left neighbour | Not ours; people may be active there. | Interference source during Phase 0 (Q3) |

### RF notes on these rooms

- **Wavelength** on channel 11 (2.462 GHz): λ = c / f ≈ 12.2 cm. A reflecting
  body that moves about 6 cm lengthens its reflected path by about 12 cm (in and
  out), a full phase cycle. CSI is very sensitive to small movements.
- **Gypsum board** walls attenuate 2.4 GHz only a few dB each. Signals, and
  movement, leak between rooms A, B and the left neighbour (Q3).
- **Glass**: plain glass is nearly transparent; metal-coated (low-E) glass
  reflects strongly. We don't know which kind the door is. Note whether it is
  open or closed in every session: an open/closed door changes the multipath.
- **Small room, rich multipath.** At 20 MHz bandwidth, delay resolution is
  1/20 MHz = 50 ns, about 15 m of path length. Every reflection in a 2 m room
  arrives within that window, so CSI sees their sum, not separate paths. That sum
  differs from subcarrier to subcarrier, which is why the amplitude profile across
  subcarriers has a "shape" (frequency-selective fading).

### RF survey log

From the RX boot survey (passive scan, 200 ms per channel). `HT40` = access points
using 40 MHz, which also occupy a neighbouring channel.

**2026-12-08, Room A, about 15:50 local time**: 29 access points heard.

| Channel | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| APs | 5 | 1 | 0 | 1 | 2 | 3 | 0 | 8 | 2 | 1 | 5 | 0 | 1 |
| Strongest (dBm) | -51 | -75 | - | -92 | -65 | -72 | - | -48 | -62 | -58 | -52 | - | -95 |
| HT40 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 7 | 0 | 0 | 1 | 0 | 0 |

OFDM frames from other devices on channel 11: about 10 per second.

**2026-12-08, Room A, about 16:35 local time** (RX moved to a corner): 20
access points heard.

| Channel | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| APs | 7 | 0 | 1 | 0 | 2 | 1 | 0 | 1 | 0 | 1 | 6 | 1 | 0 |
| Strongest (dBm) | -46 | - | -88 | - | -47 | -57 | - | -54 | - | -58 | -40 | -92 | - |
| HT40 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

OFDM frames from other devices on channel 11: about 13 per second. Channel 8's
cluster from the first survey has mostly vanished; surveys are snapshots.

## Hardware inventory

| Label | Role | Factory MAC | Chip | Flash | USB-serial | Notes |
|---|---|---|---|---|---|---|
| **Pink** | RX (D-023; was RX1) | `88:13:bf:00:26:28` | ESP32-D0WD-V3, rev 3.1 | 4 MB | CH340 | Runs `csi_rx` **0.4.0** (2026-12-19, channel 6, compact lines). `first_word_invalid` set on 100 % of packets |
| **Orange** | TX1 (D-023), beside Room C's door | `40:22:d8:08:9f:90` | ESP32-D0WDQ6, rev 1.0 | 4 MB | CH340 | Runs `csi_tx` **0.4.0**, `--id 1`, 100 Hz (2026-12-19; check PASS, 100.0 sends/s, 0 errors of 1000). Label it "TX1". Older chip revision than pink |
| **White** | TX2 (D-023), beside Room B's door | `40:22:d8:08:c8:04` | ESP32-D0WDQ6, rev 1.0 | 4 MB | CH340 | Runs `csi_tx` **0.4.0**, `--id 2`, 100 Hz (2026-12-19; check PASS, 100.0 sends/s, 0 errors of 1000). Label it "TX2" |
| **Yellow** | TX3 (D-023), beside Room A's door | `88:13:bf:00:9d:64` | ESP32-D0WD-V3, rev 3.1 | 4 MB | CH340 | Runs `csi_tx` **0.4.0**, `--id 3`, 100 Hz (2026-12-19; check PASS, 100.0 sends/s, 0 errors of 1000). Label it "TX3". Same chip and MAC prefix as pink: tell them apart by the full MAC |

All four boards run firmware 0.4.0 since 2026-12-19 (TXs at 100 Hz); 0.3.x TXs would still work with a 0.4.0 RX, at 50 Hz. From firmware 0.3.0
on, TX n transmits with the locally administered MAC `1a:00:00:00:00:0n`
(`csi_link.h`), not its factory MAC; its boot banner prints both, plus its
`tx_id` (D-025).

- Boards: 4 × ESP32-WROOM-32UE dev boards, external antennas on U.FL connectors
  (antennas attached and tested by the user before Phase 0).
- Power: 4 × 18650 Li-ion cells (3.7 V nominal), each in a single-cell
  "18650-1" holder with two female Dupont leads: a bare cell with no regulator
  and no protection. Wiring and safety rules: D-015 in `DECISIONS.md`.
- Cables: **1 USB data cable**. Boards are flashed one at a time; an end-to-end
  test needs the TX on battery while the RX uses the cable.
- Laptop: MacBook Pro, Apple M5, macOS 26.6.2. A USB hub sits between the Mac
  and the board.

### Identifying a board

```bash
source tools/idf_env.sh
esptool.py -p /dev/cu.usbserial-1240 flash_id     # prints chip, MAC and flash size
```

Expected (pink board):

```
Chip is ESP32-D0WD-V3 (revision v3.1)
MAC: 88:13:bf:00:26:28
Detected flash size: 4MB
```
