# Test day: room + motion demo (no internet needed)

A step-by-step guide for running the room demo alone at the new site. Nothing
here needs internet, and nothing has to be sent anywhere: everything is saved on
the Mac automatically. How the demo works: `docs/demo_room.md`.

**What it does:** the page turns green with **MOTION DETECTED** and names the
room the motion is in (Room A, B, C, or "Hallway / entrance"). When the motion
stops, it shows where it was last seen.

## 0. Pack before you go

- The Mac and its charger.
- The **pink** board (the receiver) and the USB cable (and the hub, if you use one).
- The three transmitters with their antennas: **orange = TX1**, **white = TX2**,
  **yellow = TX3**.
- Three cell holders and three **charged** 18650 cells.
- Tape to mark where each board stands, and paper and a pen for notes.

## 1. Set up the boards

1. **Pink (receiver):** in the entrance, just inside the door to the hallway,
   about 1 m above the floor, antenna pointing straight up. Plug it into the
   Mac. It never gets a cell.
2. **Transmitters:** in the hallway, each beside its room's door, about 1 m
   up, antennas straight up and all pointing the same way:
   - orange **TX1** beside **Room C**'s door
   - white **TX2** beside **Room B**'s door
   - yellow **TX3** beside **Room A**'s door
3. **Power each transmitter from its cell.** Take the cell out of the holder
   first. Connect **red to 5V (or VIN)** and **black to GND**. Never use the
   3V3 pin. Then put the cell in, and the board's power light comes on.
   **Never plug a transmitter into USB while its cell is connected** (fire
   risk, D-015).
4. Mark each board's spot with tape and take a photo of each board in place.
   Don't move the boards during the session. If one moves, press
   **Recalibrate** (and teach the rooms again if you had taught them).
5. **Close the doors of rooms A, B and C.** They stay closed for the whole
   session (D-024).

## 2. Start the demo

Open Terminal and type:

```bash
cd ~/Documents/University/CSIWifi
```

```bash
tools/room_test.sh
```

- **Step 1 (about 25 s)** checks the three transmitters. Each should say
  `OK, 50 packets/s`. If one says **NOT HEARD**, look at that board's cell,
  wires and power light, then run the command again. You can also press Enter
  to start anyway.
- **Step 2** starts the demo and opens the page in the browser
  (<http://localhost:8791>). The Mac stays awake while the demo runs: keep the
  charger plugged in and the **lid open**.

## 3. Calibration (the first ~15 s)

- When the page says **"Calibrating: everyone keep still"**, nobody moves. Sit
  still with your hands off the keyboard, a couple of metres from the pink
  board if you can, or step out of the entrance.
- After that the page shows **Still**, with each link's value at the bottom
  (`TX1 (Room C) 0.40× thr`). Above `1.00×` means that link sees motion.
- If the page turns green while nobody moves, press **Recalibrate** and keep
  still again.

## 4. Quick check (2 minutes)

- Walk up and down the hallway: the page turns green.
- Stand still: after about a second it goes back to black and shows "last
  motion".

## 5. Blind test (repeat 3 to 5 times)

1. Decide which room you'll go into and write it down on paper. Don't type it
   into the page yet.
2. Press **Start blind test**. You have 20 seconds.
3. Go into that room and **close the door** behind you.
4. **Move** for about 30 s: walk around, turn, wave your arms.
5. Then stay **still**: sit on the bed for 30 s, then lie on the bed for 30 s.
6. Come back to the Mac. Under **Events**, the lines marked `TEST` show where
   the page saw you.
7. Type what you really did into the note box, for example
   `Test 1: Room B, moved 30 s, sat 30 s, lay 30 s`, and press **Add note**.
   Write the time on paper too.
8. Repeat with another room. Also do one test in the hallway, and one where
   nobody moves at all.

What to expect: while you move, the page should turn green and name a room.
While you sit or lie still it may go back to "Still". This simple rule only
sees movement. The raw data is saved, so stillness can be analysed later.

**The helper** can do the walking while you watch the screen (or the other
way round). For a test with two or three people, write down who was where.

## 6. If the rooms come out wrong: teach them (5 minutes)

1. Press **Teach rooms**. The page tells you where to go, in turn: Room A,
   Room B, Room C, Hallway. For each you get 10 s to get there, then you walk
   around in it for 15 s, with the door closed.
2. Afterwards the page says **"room by taught"**. Run the blind tests again.
3. The teaching is saved (`phase1/demo/rooms.json`) and reused next time.
   **Forget teaching** goes back to the simple rule. If a board moves, teach
   again.

## 7. Finish

1. Press **Ctrl+C** in the Terminal. It prints `saved: ...`.
2. **Take all three cells out of their holders** (D-015). Unplug the pink
   board.
3. Nothing needs to be sent: everything stays on the Mac.
   - `phase1/data/<time>_room_test.csi.txt` is the raw data. It is large and
     kept out of git, so copy it to a backup drive when you can.
   - `phase1/data/<time>_room_test.json` holds the calibration, events and
     your notes.
   - `phase1/logs/room_demo_<time>.log` is everything the Terminal printed.
   - `phase1/logs/<time>_room_test_check.txt` is the board check.
4. Bring back your paper notes: which room, at what time, and what you did
   there.

## Troubleshooting

| You see | Do this |
|---|---|
| "No board on the Mac's USB" | Plug the pink board in |
| "More than one board on USB" | Unplug every board except pink |
| "The board on USB is a transmitter" | That's not pink: swap it for the pink board |
| Page: "No CSI from TX2 (white, Room B)…" | That board's cell, wires, power light. If the cell is low, charge or swap it |
| Page: "No data from the RX" | Pink unplugged, or the Mac slept: plug it in or wake the Mac; the demo reconnects by itself |
| Page: "TX3 … started after calibration" | Press **Recalibrate** and keep still |
| Green while nobody moves | **Recalibrate**, keep still |
| Page: "Movement during calibration on …" | Press **Recalibrate** and keep completely still for the next 15 s |
| Never green when someone moves inside a room | The closed door and walls weaken the signal. Try **Teach rooms**, and note it: that is a result too |
| Terminal: "Address already in use" | Another demo is still running: press Ctrl+C in that Terminal window |
