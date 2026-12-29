# Test day: session page (no internet needed)

A step-by-step guide for a working session at the new site with the session
page. It works **alone** (D-031): each step starts after a delay you choose,
records for the time you choose (default 2 minutes) and stops by itself, with a
sound at the start and at the end, so you are never walking around while it
records. STOP still ends a step early. How it works: `docs/session.md`. The
older room demo (`docs/test_day_room_demo.md`) still works as a fallback.

## Next session: what to do (ready since 2026-12-20, 03:35)

The room model trained on the 8 walks of 2026-12-20 (02:07 session) is already on the live page
(`phase1/session/model.json`; the previous one is kept as `model.prev.json`). Its Model card says
"Rooms: 88 % right on walks it never saw". It works after a new baseline, so no teaching is needed first:

1. Boards on their tape marks, at the doors in the hallway (never inside a room, D-033); cells in
   (wires first, D-015). Pink on the Mac's USB.
2. `tools/session.sh`
3. A fresh **Baseline**: tick "house empty", Record for 3 to 5 min, start delay 30 s, leave until the
   finish sound.
4. **Blind tests**, 2 to 3 per room in a mixed order (step 6). The score card is the real test of the model.

**Only if you are in the same place, with the boards on the same marks, as on 2026-12-20 (02:07 session;
the user confirmed the test place is that same place: `home-downstairs`, "Home, Down Stairs").** In another place, start the page with
its own name, `tools/session.sh --site site-2` (fill in `phase1/sites/site-2.json`); the page then warns that
the room model comes from `home-downstairs`, and its blind tests count as cross-site (D-035). In a different place (the test site, other rooms or other board positions), that model does
not apply: press **Clear model**, record the Baseline, then teach there first: two 3-minute walks per place,
in a mixed order (for example A, B, C, Hallway, then Hallway, C, A, B), press **Train** and read the honest
score (it needs two walks per place), then the blind tests.

**Metrics:** the Metrics card shows the blind tests (accuracy, macro-F1, precision / recall / F1 per room)
and the room model's honest check. "Report (Markdown)" and "Table (CSV)" download them; offline the same
report comes from `~/.venvs/csi-wifi/bin/python tools/metrics.py phase1/data/<time>_session.json`.

## 0. Once, before the first session: firmware 0.4.0 on the TXs

The pink receiver already runs 0.4.0. Each transmitter needs it too (100
packets/s instead of 50). One board at a time on the Mac's USB, **its cell
out**:

```bash
cd ~/Documents/University/CSIWifi
```

```bash
source tools/idf_env.sh && esptool.py -p /dev/cu.usbserial-1240 flash_id
```

Check the MAC: orange `40:22:d8:08:9f:90`, white `40:22:d8:08:c8:04`, yellow
`88:13:bf:00:9d:64` (pink `88:13:bf:00:26:28` never gets TX firmware). Then
flash it with its own number:

```bash
tools/fw.sh flash tx /dev/cu.usbserial-1240 --id 1
```

(`--id 1` orange, `--id 2` white, `--id 3` yellow). Check it:

```bash
~/.venvs/csi-wifi/bin/python tools/check_stream.py --port /dev/cu.usbserial-1240
```

It should show `ver=0.4.0`, its `tx_id`, `rate_hz=100`, about 100 sends/s, and
PASS. If you skip this, everything still works, at 50 packets/s; the page then
says "still on firmware 0.3.x?".

## 1. Set up

1. **Pink** (receiver) in the entrance, about 1 m up, antenna straight up,
   plugged into the Mac, **at least about 3 m from every transmitter** (deeper
   inside the entrance): a link that is too short barely reacts to people (TX3
   on 2026-12-19).
2. **Transmitters** in the hallway beside the doors, about 1 m up, antennas
   straight up: orange TX1 at Room C, white TX2 at Room B, yellow TX3 at Room A.
   **At least about 3 m apart from each other** where the doors allow (at home
   TX1 and TX2 were 1 m apart and Rooms B and C got confused). If Room A's door
   is close to the receiver, put TX3 in the hallway's far (north-east) corner
   instead.
3. **Cells:** cell out of the holder, red to 5V/VIN, black to GND (never 3V3),
   then cell in. Never USB and a cell on a transmitter at the same time.
4. Mark each board's spot with tape and take photos. **Don't move boards
   during the session**; if one moves, record a new baseline.
   **Boards never go inside the rooms** (D-033): the point is to sense through
   closed doors and walls.
5. **Doors of rooms A, B, C closed.**

## 2. Start

```bash
cd ~/Documents/University/CSIWifi
```

```bash
tools/session.sh
```

It checks the transmitters (about 25 s, each should say OK about 100
packets/s), then opens the page (<http://localhost:8792>). Keep the Mac on its
charger with the lid open.

The top bar shows each link: packets per second, loss, signal strength, and
"× thr" (above 1 means that link sees motion).

**Response** (top right of the live view): **Fast** shows motion and the room
about a quarter of a second after it starts and goes back to STILL after about a
second, but may flicker more; **Balanced** (default) about 0.4 s and 1.2 s;
**Steady** about 0.5 s and 2 s, calmest. Change it any time; it doesn't affect
the recordings.

**Motion** (next to Response): **Sensitive** (default, D-032) also uses the
packet-to-packet autocorrelation, which sees walking behind a closed door that
the old rule missed; **Rule only** is the old amplitude-spread rule. With
Sensitive, the Response setting is a trade: weak motion shows after about 0.5 /
1 / 2.5 s and STILL comes back after about 2 / 3.5 / 8.5 s (Fast / Balanced /
Steady). Both need a Baseline first: it calibrates them.

**Sound check (once):** turn the Mac's volume up (the page warns below 60 %),
leave "Sound cues: loud", press **Test sound**, and listen from the farthest
room with its door closed. Start = two sonar pings and "Recording for 2
minutes"; finish = a fanfare and "Finished. You can come back".

## 3. Baseline (first, and after any board move)

1. Choose **Baseline**. Tick "house empty" if you will leave, otherwise
   everyone keeps still.
2. Leave **Record for: 2 min** and a **start delay** long enough to leave the
   house or sit down (20 to 45 s).
3. **START**, then leave (or sit still at a fixed spot away from the boards).
   Come back only after the finish sound.
4. The segment table shows the result. If it says "movement during the
   baseline", or suggests a trim, press **use** (or delete it and do it again).

A good idea: one baseline with the house empty (you outside with the Mac
running) and one with everyone still. The empty one teaches the model what
"nobody home" looks like.

## 4. Teach (the labelled data)

For each place, **at least twice**. Alone:

1. Choose **Teach**, set **Place** (Room A, B, C, Hallway, Entrance),
   **Activity** (walking, standing, sitting, lying, empty), **People** (1, 2,
   3+), optionally the floor mark and a note.
2. Leave **Record for: 2 min**, **Start delay: 20 s**, **Sound cues: loud**.
3. **START**, walk to the place and close the door. At the start sound (two
   pings, "Recording for 2 minutes") do the activity.
4. **Stay until the finish sound** (fanfare, "Finished. You can come back"),
   then walk back. Coming back earlier puts your walk into the recording.
5. Read the result in the table: "motion seen only 14 % of the time" means that
   place is hard to see from the boards. Note it; that is a result too.

With a helper, the same works; you can also choose **manual (STOP)** and stop
it yourself, then trim the end (step 5b).

Suggested order: each room walking (A, B, C, Hallway), then each room sitting,
then lying on the bed, then standing still; then the same with 2 people, and 3.
Repeat the whole round once more, in a different order (so the battery level
doesn't line up with any label).

## 4b. Activities and floor marks (from 2026-12-20)

- **Activities:** Teach with Activity = standing, sitting, lying or walking; 2 min each, **each activity in
  each room twice, in a mixed order**, so the Activity score on the Model card is honest (each step tested by a
  model that never saw it). The room model learns rooms from the **walking** steps only (still postures look
  alike from the hallway), so keep walking steps in every room too.
- **Don't record a new Baseline in the middle**: steps only count with the baseline they were recorded under
  (record a new one only if a board moved).
- **Floor marks:** in the Floor marks card, give each tape mark a name (e.g. A-door, A-mid, A-far), its room and
  its measured distance in metres to TX1, TX2, TX3 and RX, then Save mark (it is kept in
  `phase1/sites/<site>.json`). In a Teach step, pick the mark in the Floor mark field: the step stores the
  distances, the nearest board and far / close / very close (under 1 m, 1 to 2.5 m, over 2.5 m).

## 5b. Fix a segment: trim, delete, restore

The **used for training** column shows which part of each segment counts. When
the page sees someone walking in at the start or back out at the end, it says
"walking seen (...): skip first N s, last M s?" Press **use** to accept it, or
**trim…** to type your own two numbers (seconds to ignore at the start and at the
end). A trim also applies to baselines (their thresholds are recomputed) and to
blind-test answers. **delete** leaves a segment out; **restore** brings it back.
Nothing is ever removed from the recording.

## 5. Train

Press **Train on the taught segments**. The Model card's headline is the honest
score: how often the room is right on walks the model never saw. It needs two
walks per place; with one, it says "no honest score yet". The room model uses
each link's slow variation (D-034), so it keeps working after a new baseline.

**Reuse a model from an earlier session:** open that session with `--review`
(see "Rescue an earlier session"), press **Train**, then **Use this model on the
live page**, restart the live page and record a baseline.

## 6. Blind tests

1. Choose **Blind test**, **Record for: 2 min**, a start delay (20 s), and
   **START**.
2. The person goes into a room you haven't told the page about, closes the door,
   moves for about 30 s, then sits and lies still for 30 s each, and stays until
   the finish sound.
3. The table shows what the page said; click the room the person was really in.
   The Blind tests card keeps the score.
4. Write the room and the time on paper too.

## 7. Finish

1. Press **Ctrl+C** in the Terminal. It prints `saved: ...`.
2. **Take all three cells out.** Unplug the pink board.
3. Everything is on the Mac: `phase1/data/<time>_session.csi.txt` (raw, large:
   back it up), `phase1/data/<time>_session.json` (labels, results, notes),
   `phase1/logs/session_<time>.log`. Bring back your paper notes.

## Rescue an earlier session (review)

Segments recorded before the timer existed (or deleted ones) can be rescued
from their recording, with the live page stopped or running:

```bash
~/.venvs/csi-wifi/bin/python phase1/session/session.py --review phase1/data/2026-12-20_003531_session.json
```

Open <http://localhost:8793>. The page reads the recording again (about 20 s),
lists every segment with a suggested trim and whether it is usable, and offers
**use**, **trim…**, **restore** and **Train** as above. Your changes go to
`<time>_session.edits.json` and a model to `<time>_session.model.json`, next to
the recording; the recording and its sidecar are never changed. Ctrl+C ends it.

## Good to know

- **The person at the Mac is part of the scene**: the receiver is next to it,
  and every link ends there. Don't walk around while a step records: use the
  start delay to get to your place and wait for the finish sound.
- **Still people:** the page may show "STILL" when someone sits or lies. Teach
  sitting and lying segments: the model may still learn them from the static
  profile cue, but this is not proven yet.
- **Watching from a phone** only works if the Mac and the phone share a Wi-Fi
  network (`tools/session.sh --lan` prints the address).

| You see | Do this |
|---|---|
| "record a baseline first" | Record a Baseline (step 3) |
| "Signal changed a lot on TXn … did a board move?" | Check the board; record a new baseline |
| "TXn 50/s, expected 100 (still on firmware 0.3.x?)" | That transmitter still runs 0.3.1: fine for now, reflash later (step 0) |
| "movement during the baseline" | Delete it, redo it while completely still |
| "no data from TXn" | That board's cell, wires, power light |
| "model … made with another baseline" | Teach again after the new baseline, then Train |
| "TXa and TXb react the same way in every taught place" | Those two boards are too close: move them further apart (about 3 m), new baseline, teach again |
| Reacts too slowly / flickers | Response: Fast / Steady (top right) |
| "walking seen (...): skip first N s, last M s?" | Press **use** (or **trim…**) |
| "Radio interference on TXn … paused" / "INTERFERENCE: paused" | Something on 2.4 GHz (a microwave oven, for example) or a board losing packets: wait for it to clear before a blind test; if it stays, check that board's cell and antenna |
| "The Mac's sound is at 30 %" | Turn the volume up, press Test sound |
| A deleted segment you want back | **restore** |
| Terminal: "Address already in use" | Another session is still running: Ctrl+C in that window |
