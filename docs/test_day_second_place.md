# DRAFT — the second place, one page to take along

**Before you leave the house:**
1. The Mac charged, and its charger packed.
2. The four boards (pink, orange, white, yellow), the three 18650 cells **freshly charged** and **out of their holders**, and the wires;
   the battery rules of D-015 below hold for every connection.
3. The start command tried once at home, then closed again with Ctrl+C. Pink on the Mac's USB is enough; the
   transmitters can stay off. When it says a transmitter is not heard, press Enter. `--no-record` keeps the try from
   recording anything:

       tools/session.sh --site place2 --no-model --model-file phase1/session/model_place2.json --no-record

   The page must show **site place2** in its top bar and **"Not trained: rules only."** in the Model card.

What this tests: whether the rules found at home work in a place they have never seen (block F of
`docs/results/2026-12-22_next_session_preregistration.md`), with nothing taught there. One person, alone. Works offline.
About 2 hours including setting up.

**What the installed page fixes (this decides which place you can choose):** the place needs **three rooms whose doors
open onto one shared space**. The page knows only these names: the room at **yellow's** door is **Room A**, at
**white's** door **Room B**, at **orange's** door **Room C**, the shared space **Hallway**, and the spot of pink and the
Mac **Entrance**. A place with more or fewer rooms cannot be described on the installed page.

## Bring

- The three transmitters (orange TX1, white TX2, yellow TX3), each with its 18650 cell and holder, and the wires.
- Pink (the receiver) and its USB cable; the Mac and its charger.
- A tape measure, masking tape (to fix the boards, about 1 m up), a pen and this sheet.

## Battery rules (D-015, word for word)

- Never plug USB into a transmitter while its 18650 cell is connected.
- Never use 3V3: red to 5V/VIN, black to GND.
- Wires first, then the cell. Cells out after the session.
- Pink (the receiver, MAC 88:13:bf:00:26:28) is on the Mac's USB and never gets a cell.

**Cells (from our own recording; D-015 above is unchanged):** charge all three cells fully before each session. One
charge has run 3.5 hours with no sign of weakening (21 December: no transmitter rebooted, and in the last hour every
link kept 98.7-99.2 packets a second, 0.8-1.3 % loss and a steady level). Longer is not known: if the main session and
the helper scenes, or the second place, fall on the same day, recharge the cells in between or bring a charged spare set.

## Where the boards go

- Three rooms that open onto one shared space (a hallway or a living area). One transmitter **outside each room's
  door**, in the shared space, about 1 m up, placed as at home, so that its line into the room passes through the door,
  not through the wall beside it. At home the wall beside a door costs the room about 5-18 dB (S30, S31). The antenna
  card's choice for home holds here too. **Never inside a room** (D-033).
- The page has fixed names. Call the room at **yellow's** door **Room A**, at **white's** door **Room B**, at
  **orange's** door **Room C**; the shared space **Hallway**; the spot with pink and the Mac **Entrance**.
- Pink and the Mac where the lines from the three boards cross the shared space past the other rooms' doors (usually an
  entrance area at one end), **at least 3 m from every transmitter**.
- All room doors closed and latched for every recording (where a latch does not hold, held shut as you choose for home on
  the antenna card). The Mac's **Wi-Fi OFF**, its **Bluetooth OFF**, the phone in
  **flight mode** (or out of the place).

## Measure with the tape first (write the numbers here)

| What | Value |
|---|---|
| Room A, B, C: length x width | A ___ x ___ ; B ___ x ___ ; C ___ x ___ |
| Walls: material and thickness | ___ |
| Doors: material | ___ |
| Each board: wall, distance from its door frame, height | yellow ___ ; white ___ ; orange ___ |
| Pink: distance to each board (at least 3 m) | to yellow ___ ; to white ___ ; to orange ___ |
| Shared space and entrance: size | ___ |
| Where you will sit in Room A and in Room C (bed or chair) | A ___ ; C ___ |

## Start the page (no internet needed)

In Terminal, in the project folder:

    tools/session.sh --site place2 --no-model --model-file phase1/session/model_place2.json

- The first start with `--site place2` (the try at home before you leave, or the start at the place) makes the site
  file `phase1/sites/place2.json`; fill it in with the numbers above later.
- `--no-model --model-file ...` keeps the home model out of the page and out of reach.
- **AT THE SECOND PLACE, DO NOT PRESS "CLEAR MODEL" AND DO NOT PRESS "TRAIN".** Clear model deletes the model file the
  page has loaded, and Train writes over it: if the page was started without the flags above, that file is the home
  model. Nothing at the second place needs either button.
- Back home, start the page as always, with no flags:

      tools/session.sh
- On the page: Sound cues loud. **Start delay: 90** for every nobody-home recording, **20** for walks, **30** for
  sitting. 10 minutes = Record for "other…" and type 600.
- **Acceptance check before F1 (the baseline):** at the top of the page, each of the three transmitter chips shows about
  **100/s**, loss **under 5 %**, and a level of **-69 dBm or stronger** (for example -60, not -72; below about -69 dBm the
  receiver's own noise is no longer a small share of the signal). If a link is outside: move pink or that board along its
  wall, wait 30 s, look again. Write every move in the measurement table. **Once F1 has started, nothing moves.**
- Optional, only if a second person is with you (alone you cannot watch the screen): before F1, walk once through each
  room while the other person watches the chips; each room's own board should rise. Note any room no board sees.

## Steps in order

| Step | What you do | Page | Record for | Minutes |
|---|---|---|---|---|
| F1 | Leave the place: wait outside its front door | Baseline | other… 600 | 10 +1.5 |
| F2 | Calibration walk: about 30 s walking in Room A, 30 s in Room B, 30 s in Room C (open the door, go in, close it behind you) and 30 s along the shared space | Teach, Hallway, walking, note "calibration walk" | 2 min | 2 +0.5 |
| F3-F10 | Walks of 1 minute in this order: A, Hallway, C, B, Hallway, A, B, C | Teach, that place, walking | 1 min each | 12 |
| F11 | Leave the place: wait outside its front door | Blind test (then truth: Empty) | other… 600 | 10 +1.5 |
| F12 | Sit naturally in Room A (no phone, no effort to move or keep still) | Teach, Room A, sitting | other… 600 | 10 +0.5 |
| F13-F20 | Walks of 1 minute in this order: Hallway, C, A, B, B, Hallway, C, A | Teach, that place, walking | 1 min each | 12 |
| F21 | Sit naturally in Room C | Teach, Room C, sitting | other… 600 | 10 +0.5 |
| F22 | Leave the place: wait outside its front door | Blind test (then truth: Empty) | other… 600 | 10 +1.5 |

Walks: natural pace, anywhere in the room (or along the shared space), doors closed behind you.

Nobody-home steps (F1, F11, F22): be **outside the place's front door** for the whole recording (the 90 s start delay
gives you time). Never wait in the shared space or in a room: the boards are there.

**After every step:** look at its line in the page's **Notes and events** panel (for steps that stop by themselves this
is the only place it shows). If it says "TXn lost N % of packets" with N **above 10** for any TX, record that step again
at once, once only, and write "loss redo of #..." in its note.

## Options

- None for now. A standing step per room or a second calibration walk would be options; they are not registered.

Afterwards: cells out (D-015), the site file filled in with the numbers above, Wi-Fi back on to send the results.
