# DRAFT — next session step sheet

Home, Down Stairs, one person. Registered plan: `docs/results/2026-12-22_next_session_preregistration.md`
(blocks 0, 1, A, B, C; optional G, D, D2, H, step 9a and the Hallway walks 15a and 22a; helper
block E, with its option P, on its own night or after C; R, N and L are sessions of their own on other occasions). This
sheet works offline.

## Rules for every recording (person and nobody home alike)

- All room doors closed and latched (D-024). No board inside a room (D-033). *Note of 22 December, about 23:05: the
  latches are broken, so the doors cannot be latched. How each door is held shut and where the antennas
  go is still to be chosen (three cases); this line changes with that choice.*
- The Mac's **Wi-Fi OFF**, the Mac's **Bluetooth OFF**, the **phone in flight mode** (or out of the building). The page,
  saving and the board check all work offline. Turn Wi-Fi back on only after the session to send the results.
- During every nobody-home recording (Baseline, Blind test "nobody home"): be **out of the building**. Only if that is
  not possible: go upstairs during the start delay and **sit still at one fixed spot**, the same every time (no walking
  around up there, never at the Mac), and write in the step's note where you were: "out" or "upstairs, above Room …".
  The recording counts only once you are out or sitting still there: that is what the 90 s start delay and the
  dropped first minute are for. (On 21 December, with you upstairs, the nobody-home recordings carried a small steady
  extra signal on yellow that the lying steps did not; whether that was you moving upstairs is what this rule settles.)
- **Packet-loss redo (a fixed rule, not a choice):** when a step ends, read its line in the page's **Notes and events**
  panel (for steps that stop by themselves this is the only place; the message at the bottom right appears only when
  you press Stop). If it says "TXn lost N % of packets" with N **above 10** for any TX, record that step again at once,
  whatever the page answered. Only once per step: if the redo shows loss too, keep it and go on. In the redo's note
  write "loss redo of #...". No other reason to redo for loss.
- The first minute of every 10-minute recording and of every 2-minute Empty test is not counted (sitting down,
  settling, the walk out or upstairs). Just start and stay.
- **Natural sitting:** sit on the bed (or a chair) as you naturally would. No phone. No effort to move, and no effort to
  keep still.
- **Natural lying:** lie **on your back** on the bed as you naturally would. No phone. No effort to move or to keep
  still. Eyes open or closed as you like.

## Battery rules (D-015)

- Never plug USB into a transmitter while its 18650 cell is connected.
- Never use 3V3: red to 5V/VIN, black to GND.
- Wires first, then the cell. Cells out after the session.
- Pink (the receiver, MAC 88:13:bf:00:26:28) is on the Mac's USB and never gets a cell.

**Cells (from our own recording; D-015 above is unchanged):** charge all three cells fully before each session. One
charge has run 3.5 hours with no sign of weakening (21 December: no transmitter rebooted, and in the last hour every
link kept 98.7-99.2 packets a second, 0.8-1.3 % loss and a steady level). Longer is not known: if the main session and
the helper scenes, or the second place, fall on the same day, recharge the cells in between or bring a charged spare set.
The freshest cell goes on **orange**: Room C is seen by orange alone, while losing white or yellow costs only that room's
name (S21).

## On the session page

- Start with `tools/session.sh` (checks the three transmitters, then opens the page; no internet needed).
- **Baseline** button: nobody home. **Teach** button: choose Place and Activity, People 1. **Blind test** button:
  nobody home here; afterwards press the truth button **Empty** on its card.
- **Record for:** 2 min is in the list. For **10 minutes** choose **other…** and type **600** (works on the installed
  page). The page branch adds a "10 min" item, an "experimental activity rule" line under the room, movement cues and
  Wi-Fi / Bluetooth warnings; those exist only if the user merges the branch.
- **Start delay:** **90 s** for nobody-home recordings (time to leave the building, or to get upstairs and sit down),
  30 s for sitting and lying, 20 s for walking and standing. The installed page's "Start delay" list has 0, 5, 10, 20,
  30, 45, 60 and 90 s, with 20 preselected: pick **90** for every Baseline and nobody-home Blind test, every time.
- **Sound cues:** loud (you hear the start and the end through a closed door).
- **Before the first START:** at the top of the page, each of the three transmitter lines (TX1 orange, TX2 white, TX3
  yellow) shows about **100/s**.

## Step 1: measurements (fill in with a tape before the first recording)

| What | Wall or room | From which corner or edge (m) | Height above the floor (m) | Notes (antenna up?) |
|---|---|---|---|---|
| Pink (receiver) | Entrance | from the west wall: ___ ; from the hallway door: ___ | ___ | |
| The Mac | Entrance | ___ | ___ | |
| Orange (TX1, Room C's door) | hallway, west wall | from Room C's door frame: ___ | ___ | |
| White (TX2, Room B's door) | hallway, west wall | from Room B's door frame: ___ | ___ | |
| Yellow (TX3, Room A's door) | hallway, east wall | from Room A's door frame: ___ | ___ | |
| Bed, Room A | | head end at ___ ; distance to the door wall ___ | top of the mattress ___ | |
| Bed, Room B | | head end at ___ ; distance to the door wall ___ | top of the mattress ___ | |
| Bed, Room C | | head end at ___ ; distance to the door wall ___ | top of the mattress ___ | |
| Mark rows A1-A3, B1-B3, C1-C3 | | direction of each row (towards the bed? straight in?) ___ | | |
| Doors A, B, C, Entrance | | width ___ ; hinge side ___ | door height ___ | |
| Entrance | | length ___ x width ___ | | |
| Upstairs waiting spot (only if you cannot leave) | above which room: ___ | where the stairs start (from the Entrance): ___ | | |

## Steps in recording order (blocks 0, 1, A, B, C: about 2 h 25 min)

| Step | Block | Where you are | Page: button, Place, Activity | Record for | Minutes |
|---|---|---|---|---|---|
| 1 | 0 | all | boards on their spots, cells in, measurements above, doors latched, Wi-Fi / Bluetooth / phone off | — | 20 |
| 2 | 1 | out of the building (else still upstairs, noted) | Baseline | other… 600 | 10 +1.5 |
| 3 | A | Room A, sitting on the bed | Teach, Room A, sitting | other… 600 | 10 +1 |
| 4 | A | out of the building (else still upstairs, noted) | Blind test (then truth: Empty) | other… 600 | 10 +1.5 |
| 5 | A | Room B, sitting on the bed | Teach, Room B, sitting | other… 600 | 10 +1 |
| 6 | A | Room C, sitting on the bed | Teach, Room C, sitting | other… 600 | 10 +1 |
| 7 | A | out of the building (else still upstairs, noted) | Blind test (then truth: Empty) | other… 600 | 10 +1.5 |
| 8 | B | Room B, lying on the bed, on your back | Teach, Room B, lying | other… 600 | 10 +1 |
| 9 | B | out of the building (else still upstairs, noted) | Blind test (then truth: Empty) | other… 600 | 10 +1.5 |
| 9a | A (option) | only if the user takes the option: Room A, sitting on the bed again | Teach, Room A, sitting | other… 600 | 10 +1 |
| 10 | C | Room A, walking around the whole room | Teach, Room A, walking | 2 min | 2 |
| 11 | C | Room B, standing still next to the bed | Teach, Room B, standing | 2 min | 2 |
| 12 | C | Room C, walking | Teach, Room C, walking | 2 min | 2 |
| 13 | C | Room A, standing | Teach, Room A, standing | 2 min | 2 |
| 14 | C | Room B, walking | Teach, Room B, walking | 2 min | 2 |
| 15 | C | Room C, standing | Teach, Room C, standing | 2 min | 2 +3 |
| 15a | C (option) | only if the user takes the option: the Hallway, walking along it between the doors (not into the Entrance) | Teach, Hallway, walking | 2 min | 2 |
| 16 | C | out of the building (else still upstairs, noted) | Blind test (then truth: Empty) | 2 min | 2 +1.5 |
| 17 | C | Room C, walking | Teach, Room C, walking | 2 min | 2 |
| 18 | C | Room A, standing | Teach, Room A, standing | 2 min | 2 |
| 19 | C | Room B, walking | Teach, Room B, walking | 2 min | 2 |
| 20 | C | Room C, standing | Teach, Room C, standing | 2 min | 2 |
| 21 | C | Room A, walking | Teach, Room A, walking | 2 min | 2 |
| 22 | C | Room B, standing | Teach, Room B, standing | 2 min | 2 +3 |
| 22a | C (option) | only if the user takes the option: the Hallway again, walking between the doors | Teach, Hallway, walking | 2 min | 2 |
| 23 | C | out of the building (else still upstairs, noted) | Blind test (then truth: Empty) | 2 min | 2 +1.5 |
| 24 | C | out of the building (else still upstairs, noted) | Blind test (then truth: Empty), after a short break | 2 min | 2 +1.5 |

After **every** step: look at its line in Notes and events. "TXn lost N % of packets" with N above 10 on any TX means:
record that step again now (once).

Then turn Wi-Fi back on only to send the results (or after the optional blocks).

## Optional blocks (each needs its own decision)

**G, small circles round 2** (about 20 min; do it BEFORE D if both are done, so no board moves in between): Teach,
activity walking, a small circle of about half a metre on the mark, 1 min each, with the floor mark picked:
B1, C3, A2, B3, C1, A3, B2, C2, A1. Then a Blind test, nobody home, 5 min (truth: Empty).

**Standing probes for D** (only if D is done): right after step 24, still in the old layout, stand still next to Room
B's bed (the side nearest the door) for 2 minutes, twice (Teach, Room B, standing, 2 min). After the move, the same two
probes again inside block D.

**D, Room B layout** (about 35 min; pink and the Mac move): pink and the Mac to the Entrance side of
Room B's south wall, as close as possible to Room B's bed on the other side, that is across the wall from the bed. It
helps Room B, but likely costs Rooms A and C: there yellow falls to about -82 and orange to about -72 dBm (S30, S31). Before recording, measure the new spot and
write the predicted gain (pre-registration, block D) into the step's note. New Baseline 10 min; Teach Room B sitting
5 min; Teach Room B lying 5 min; Blind test nobody home 5 min (truth: Empty). Then pink and the Mac back. All boards stay
at 100 packets a second (a higher rate is its own optional block, R below).

**D2, a high board for lying** (about 25 min; white moves): white taped at the TOP EDGE of Room B's
door (about 2.0 m), close to the door so that its line to the bed passes through the wooden door. Teach Room B lying
5 min (on your back, same spot); Blind test nobody home 5 min. Then white back at its usual height: the same two
recordings again. Write both heights in the notes. This is a one-shot try with no pass mark (amendment of 05:25).

**H, a person one floor up** (about 17 min if H1 is step 9, else about 26 min; alone; any time after step 2, best right
after step 9). All doors closed, Wi-Fi off, Bluetooth off, phone in flight mode, Start delay 90 s, as for every
nobody-home recording. Each is a **Blind test** with truth **Empty** and the note below (the analysis finds them by the
note; they never enter the Empty references of blocks A, B and C).
- **H1, out of the building:** step 9 counts as H1 if H2 and H3 follow right after it; otherwise a Blind test of 7 min,
  note "H1 out".
- **H2, walking upstairs:** walk around upstairs, over the test rooms, at a normal pace, the whole 7 min. Note "H2
  walking upstairs, over Room ...".
- **H3, sitting still upstairs:** sit still at the written-down upstairs spot, the whole 7 min. Note "H3 sitting
  upstairs, above Room ...".

**R, what a higher packet rate gives** (about 45 min; optional; ITS OWN SESSION: only after every block above is done and
the page is stopped, or on another day; needs flashing):
1. Upstairs, where the Mac has internet: unplug pink; white's cell out; white on the Mac's USB. Check white's
   MAC (40:22:d8:08:c8:04) and flash it to 200 packets a second. White off USB, then wires and cell as usual (D-015).
2. Downstairs, boards and pink at their usual spots, pink on the Mac's USB, Wi-Fi and Bluetooth off. Start the page with
   its own site and model file, so that the home model cannot be touched:

       tools/session.sh --site home-rate200 --no-model --model-file phase1/session/model_rate200.json

   At the top of the page TX2 white must show about 200/s, TX1 orange and TX3 yellow about 100/s. No Train, no blind
   tests. Ignore the page's room and walking answers during R (white is on another scale at 200).

| Step | Where you are | Page | Record for | Start delay | Minutes |
|---|---|---|---|---|---|
| R1 | out of the building | Baseline | other… 600 | 90 | 10 +1.5 |
| R2 | Room B, sitting naturally on the bed | Teach, Room B, sitting | other… 600 | 30 | 10 +0.5 |
| R3 | Room B, standing still next to the bed | Teach, Room B, standing | other… 240 | 20 | 4 +0.5 |
| R4 | Room B, lying on your back on the bed | Teach, Room B, lying | other… 600 | 30 | 10 +0.5 |
| R5 | Room B, walking around the room | Teach, Room B, walking | 2 min | 20 | 2 +0.5 |

3. Then Ctrl+C. Upstairs again: flash white back to 100 and check that it reports 100 before anything else
   is recorded; cells out (D-015).

**N, a night with nobody downstairs** (optional; any later night; no work beyond the setup):
1. Boards and pink at their usual spots, doors closed and latched, Wi-Fi and Bluetooth off. Power, your choice: fresh
   cells (a charge is known to last 3.5 hours; the analysis stops where the first link stops), or each transmitter on a
   USB wall charger with its cell OUT (D-015: never USB with the cell in). The cables must not move during the night.
2. The Mac on its charger with the lid OPEN (it is kept awake while the page runs; a closed lid puts it to sleep). You may
   dim the screen.
3. Start the page with its own site and model file:

       tools/session.sh --site home-night --no-model --model-file phase1/session/model_night.json

   Each chip about 100/s. Then **Baseline**, Record for **manual (STOP)**, Start delay **90**, START, and go upstairs
   for the night. No Train, no blind tests.
4. In the morning: press **STOP** on the page first, then Ctrl+C in Terminal. Cells out (D-015).

**L, a long lying test with a high board** (about 50 min with setup; optional; ITS OWN SESSION: after
every block above is done and the page is stopped, or on another day). Boards and pink at their usual spots, cells in as
usual (wires first, then the cell; D-015), Wi-Fi and Bluetooth off, phone in flight mode.
1. **Mark white's place on Room B's door with tape first** (the outline of the antenna and of its cable), so that it goes
   back to exactly the same place afterwards.
2. Tape white's antenna to the **top piece of Room B's door frame**, hallway side, centred over the door, about 1.9-2.0 m,
   just below the top edge of the closed door (its line into the room through the wooden door, not the concrete above).
   Measure its height from the floor and write it in L0's note. Room B's door shut and held with a wedge or tape.
   Orange, yellow and pink stay where they are.
3. Start the page with its own site and model file:

       tools/session.sh --site home-lying --no-model --model-file phase1/session/model_lying.json

   No Train. Ignore the page's answers during L.

| Step | Where you are | Page | Record for | Start delay | Minutes |
|---|---|---|---|---|---|
| L0 | Room B, standing still next to the bed | Teach, Room B, standing, note "white high, ... m" | 2 min | 20 | 2 +0.5 |
| L1 | Room B, lying on your back on the bed, naturally | Teach, Room B, lying | other… 1200 | 30 | 20 +0.5 |
| L2 | **out of the building** (not upstairs) | Blind test (then truth: Empty), note "L2 out" | other… 1200 | 90 | 20 +1.5 |
| L3 | (white back on its taped mark on the door) Room B, standing still next to the bed | Teach, Room B, standing, note "white back" | 2 min | 20 | 2 +0.5 |

4. Then STOP and Ctrl+C. Check that white's antenna sits exactly on its tape mark; cells out (D-015).

## Helper block E (two people; only on a helper night or after block C; about 60 min, 70 with E8; E0 adds 11, P 28)

Every rule of the top of this sheet holds (doors latched, Wi-Fi, Bluetooth and phones off for **both** of you, the loss
redo rule). During **E1** (and E0) the helper is **out of the building**, as the plan registers ("the helper out of the
house"): never in the hallway or the Entrance, where the boards and pink are. The first minute of every scene is not
counted. "People" is the page's own choice under Teach (0, 1, 2, 3+).

| Scene | Who, where | Page: button, Place, Activity, People, Note | Record for | Start delay | Minutes |
|---|---|---|---|---|---|
| E0 | option, only if the helper scenes are on their own day: you sitting naturally alone in Room A (the helper out) | Teach, Room A, sitting, People 1, note "E0 helper out" | other… 600 | 30 | 10 +0.5 |
| E1 | you walking alone in Room A (the helper out) | Teach, Room A, walking, People 1, note "helper out" | other… 360 | 20 | 6 +0.5 |
| E2 | both walking in Room A | Teach, Room A, walking, People 2 | other… 360 | 20 | 6 +0.5 |
| E3 | one walking in Room A, one in Room B | Teach, Room A, walking, People 2, note "one in B" | other… 360 | 20 | 6 +0.5 |
| E4 | both out of the building | Blind test (then truth: Empty), note "both out" | other… 300 | 90 | 5 +1.5 |
| E5 | both sitting naturally in Room A | Teach, Room A, sitting, People 2 | other… 600 | 30 | 10 +0.5 |
| E6 | one sitting in Room A, one in Room B | Teach, Room A, sitting, People 2, note "one in B" | other… 600 | 30 | 10 +0.5 |
| E7 | both out of the building | Blind test (then truth: Empty), note "both out" | other… 300 | 90 | 5 +1.5 |
| E8 | optional, a third person: three sitting, one per room | Teach, Room A, sitting, People 3+, note "one per room: A, B, C" | other… 600 | 30 | 10 +0.5 |

**Option P, the helper alone** (about 28 minutes; optional): you leave the building once for the whole block,
as for the nobody-home steps, and the helper runs the page alone, as you do on your own nights. Before you leave: type
**P2** in the page's **Person** field and show the helper the table below; write both heights here: you ___ cm, helper
___ cm. The helper starts each row with the start delay given, walks to the place, and after the end cue walks back to
the Mac for the next row; after P6 the helper fetches you. Phones off for both.

| Step | Who, where | Page: button, Place, Activity, People, Person | Record for | Start delay | Minutes |
|---|---|---|---|---|---|
| P1 | the helper walking in Room A | Teach, Room A, walking, People 1, Person P2 | 2 min | 20 | 2 +0.7 |
| P2 | the helper standing still in Room B | Teach, Room B, standing, People 1, Person P2 | 2 min | 20 | 2 +0.7 |
| P3 | the helper walking in Room C | Teach, Room C, walking, People 1, Person P2 | 2 min | 20 | 2 +0.7 |
| P4 | the helper standing still in Room A | Teach, Room A, standing, People 1, Person P2 | 2 min | 20 | 2 +0.7 |
| P5 | the helper walking in Room B | Teach, Room B, walking, People 1, Person P2 | 2 min | 20 | 2 +0.7 |
| P6 | the helper sitting naturally in Room B | Teach, Room B, sitting, People 1, Person P2 | other… 600 | 30 | 10 +0.7 |

Afterwards type **P1** back in the Person field before you record anything yourself.
If the helper would rather not run the page: you start each row yourself with **Start delay 90**, leave the building each
time and come back in after its end cue. That adds about 7 minutes (about 35 in all). You choose on the night.
