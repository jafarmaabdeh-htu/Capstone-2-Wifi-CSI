"""RC: writes the step sheet docs/test_day_2026-12-27_rc.md from the stored list (27 December, after the registration
432985f, amendment 1 befd0f8 and the list d22cc5a; before any recording). The blind trials' cards are made from
2026-12-27_rc_list.json by this script, never typed: the card text for each kind is 27 December's, with one addition
on the lying cards (breathe as usual, no counting). The rest of the sheet is 27 December's sheet
with this session's numbers, the stop points of the registration (a break after trial 14; after trial 21 "three rounds
done as planned; round 4 is optional"; a stop after 28) and the optional end block. Then run
phase1/session/guide_plan.py 2026-12-27-rc to make the page's step list.

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-27_rc_make_sheet.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
LIST = HERE / "2026-12-27_rc_list.json"; OUT = ROOT / "docs/test_day_2026-12-27_rc.md"
NOTE = "blind: truth on the tester's list"
WHAT = {"walk": "Room A: side steps on mark A{mark}", "stand": "Room A: stand still on mark A{mark}", "empty": "out of the building",
        "sit": "Room A: sit on the bed", "lie": "Room A: lie on the bed, on your back; breathe as usual, no counting"}
HEAD = "| # | Step | Where you are | Page: button, Place, Activity, mark | Note | Record for | Delay | Min | Running total |\n|---|---|---|---|---|---|---|---|---|"


def row(t, total=""):
    n, k = t["trial"], t["kind"]; e = k == "empty"
    return (f"| {n + 2} | BT_{n:02d} | Blind trial {n} of 28: {WHAT[k].format(mark=t['mark'])} | "
            f"{'Blind test (then truth: Empty)' if e else 'Blind test'} | {NOTE} | 2 min | {'90 s' if e else '30 s'} | {'3.5' if e else '2.9'} | {total} |")


def stop(text): return f"| | | | {text} | | | | | |"


def nums(ns):
    """'trial 21' or 'trials 2 and 12'"""
    return ("trial " if len(ns) == 1 else "trials ") + (str(ns[0]) if len(ns) == 1 else ", ".join(map(str, ns[:-1])) + " and " + str(ns[-1]))


def how(emp, lie):
    return "\n".join([
        "- **Each trial:** press START at the Mac, then go to your place during the start delay and do the trial from the START",
        "  sound to the end sound (2 minutes). Then come back to the Mac for the next card.",
        "- **A person trial** (the card says what to do in Room A): go to Room A during the 30 s start delay, shut its door",
        "  behind you and do what the card says.",
        f"- **A nobody-home trial** (the card says \"out of the building\"; {nums(emp)}): leave the building during the",
        "  90 s start delay; come back after the end sound. Then press the card's \"Truth: Empty\".",
        "- **Side steps on a mark (no turning):** stand on the mark facing the door, then step side to side without turning: a",
        "  step or two to one side, then the same to the other side, staying within about half a metre of the mark and facing",
        "  the door all the time. Natural slow pace, for the whole recording.",
        "- **Standing still on a mark:** stand on the mark facing the door until the end sound. No phone.",
        "- **Natural sitting:** sit on the bed as you naturally would. No phone. No effort to move, and no effort to keep still.",
        "- **Natural lying:** lie on your back on the bed as you naturally would. No phone. No effort to move or to keep still.",
        f"  Breathe as usual and do not count your breaths ({nums(lie)}): counting is only for the end block.",
        "- **If you did something other than the card says,** write what you really did in the page's Notes (\"Notes and",
        "  events\", Add note) with the trial's number, after the trial. Never a truth click, never a room button.",
        "- **No truth for a numbered trial:** Never enter where you were on the page for a numbered trial (no truth click, no",
        "  room button): the only truth click is the card's 'Truth: Empty' on the nobody-home trials."])


def main():
    L = json.loads(LIST.read_text()); T = {t["trial"]: t for t in L["trials"]}
    assert sorted(T) == list(range(1, 29))
    emp = [n for n in T if T[n]["kind"] == "empty"]; lie = [n for n in T if T[n]["kind"] == "lie"]
    words = lambda ns: ", ".join(str(n) for n in ns[:-1]) + " and " + str(ns[-1])
    r12 = "\n".join(row(T[n], "1:07" if n == 14 else "") for n in range(1, 15))
    r3 = "\n".join(row(T[n], "1:38" if n == 21 else "") for n in range(15, 22))
    r4 = "\n".join(row(T[n], "1:59" if n == 28 else "") for n in range(22, 29))
    eb_lie = ("lie on the bed on your back as before and count your breaths from the start sound to the stop sound; then type "
              "the number into Notes, for example: breaths 35")
    text = f"""# Step sheet RC: the second Room A session (yellow alone)

The page's step guide shows these same steps and fills the page in for each: start it with
`tools/session.sh --guide 2026-12-27_sheet_steps_rc`.

Home, Down Stairs, **you alone**. Everything works offline from the Mac: the page, saving and the board check.

**What this session is:**
- The second Room A session, to confirm the first: the same test as on 27 December, with every rule and model fixed
  beforehand (`docs/results/2026-12-27_rc_registration.md`). Is it empty, the posture (walking, standing, sitting, lying)
  and, while walking, the distance from yellow's board. Which room is not tested, and there is no people count.
- Orange's and white's antennas are cut: those two boards stay OFF (cells out) for the whole session. Only yellow, on
  Room A's door, is used.
- Up to 28 trials of 2 minutes each, in four rounds of seven. **Three rounds are planned (trials 1-21); round 4
  (trials 22-28) is optional.** Each card says what to do in that trial (the order was drawn outside the Mac and put on
  the cards before the first recording). The page records each trial as a "Blind test" with no place, activity or mark.
- The nobody-home trials are numbers {words(emp)} (out of the building).
- The lying trials of the blind test ({words(lie)}): breathe as usual, no counting. Counting is only in the end block.
- Given to the system: only the empty-house recording and the Room A set-up walk. Every answer comes from rules and
  models fixed before this session.
- About 1 h 40 min for three rounds: set-up and the empty house (about 22 min), the set-up walk (about 3 min), rounds 1
  and 2 (about 42 min), a break (10 min), round 3 (about 21 min). Round 4 adds about 21 min; the optional end block about
  25 min.
- **You may stop after any complete round from round 2 on** (after trial 14, 21 or 28), deciding without looking at any
  result. A round counts only when all seven of its trials are recorded: start round 4 only if you can finish it.
- After the last round, an optional end block (outside the blind test): two standing trials beside the bed, one or two
  lying trials with counted breaths, and a second empty-house recording.

## Rules for every recording

- **No board inside a room (D-033).**
- **Nothing else moving:** fans, fan heaters and anything else that moves by itself OFF in the test area, and no pets
  there. They move the signal like a person does.
- **Door shut:** Room A's door is shut to its floor mark and held there by a wedge or tape. Yellow's antenna stays on
  the door, as on 24 and 27 December.
- **Radios off:** the Mac's Wi-Fi OFF and Bluetooth OFF. The phone is not needed downstairs; if you carry it, flight
  mode. (The page does not need the Wi-Fi.)
- **During every nobody-home recording** (the empty-house recordings and the nobody-home trials): be out of the
  building, leaving during the 90 s start delay. Only if that is impossible: go upstairs during the start delay, sit
  still at one fixed spot, and write "upstairs" in the step's note.
- **Packet-loss redo (fixed rule), yellow only:**
  - After every step, read its line on the guide card (or in the page's Notes and events).
  - "TX3 lost N %" with N above 10 means: record that step again at once, with the same card, note "loss redo" (the
    card's "Record again: loss redo").
  - Only once per step.
  - TX1 and TX2 are off: "no data from TX1, TX2" after a step is expected. It is not a reason to redo.
- **A step spoiled any other way** (you lost your place, the door opened, a noise outside): record it again at once, the
  same card, note "redo" (the card's "Record again: redo"). Only once per step. If it cannot be done, write why in the
  page's Notes ("Notes and events", Add note) with the trial's number, and go on.
- **No truth for a numbered trial:** Never enter where you were on the page for a numbered trial (no truth click, no
  room button): the only truth click is the card's 'Truth: Empty' on the nobody-home trials.
- **The blind trials' order:** do them in their numbers' order, each as its card says. Never swap or skip one to save
  time; if one cannot be done, press "Skip this step" and write why in the page's Notes with the trial's number.
- **The "Note" field:** the guide fills in the note shown in the table (SW, the blind trials' note, "end block"). It is
  how the scorer finds those steps. Keep the step's Note field to that tag (and "redo" or "loss redo"); anything else
  goes into the page's Notes after the trial.
- **Floor mark and Note:** before every START, the page's Floor mark and Note must be exactly as the row says, and empty
  when the row has none. The guide sets both; the card says "The page is set for this step" when they agree.

## Battery rules (D-015)

- Never plug USB into a transmitter while its 18650 cell is connected.
- Never use 3V3: red to 5V/VIN, black to GND.
- Wires first, then the cell. Cells out after the session.
- Pink (the receiver, MAC 88:13:bf:00:26:28) is on the Mac's USB and never gets a cell.
- **Cells:**
  - Orange and white: cells OUT for the whole session (their antennas are cut).
  - Yellow: a fresh cell in just before the first recording (one of the spare cells from orange or white), without
    pulling on its antenna wire. One cell has run 3.5 hours without weakening.

## Fill in before the first recording (tape measure)

| What | Value | Note |
|---|---|---|
| Floor marks A1-A3 at 0.5 / 1.75 / 3.70 m from Room A's door board | still there? ___ (re-mark them if gone) | |
| Yellow's antenna on its door, as on 24 December? | yellow ___ (yes, or where) | |

## On the page

- Start with `tools/session.sh --guide 2026-12-27_sheet_steps_rc`. Its start check says that TX1 and TX2 are NOT HEARD
  and that not every transmitter is OK: that is expected. Press Enter to start the session anyway.
- Before the first START, TX3 shows about 100/s. TX1 and TX2 show nothing (they are off).
- **Start delays:** 30 s for every person trial (you also shut Room A's door behind you); 20 s for the set-up walk;
  **90 s for every nobody-home recording**.
- **Sound cues:** loud. At START the page says "Blind test" (or where to go, for the walk) and when the recording starts;
  then the START sound; at the end the end sound. During the set-up walk the page plays a short tone, unlike the START
  and END sounds, then says the action, at its time from the START sound. No stopwatch is needed.
- **The cards** say what to do in each trial. No list is needed.

---

## PART 1: set-up, the empty house and the Room A set-up walk (about 25 min)

{HEAD}
| 0 | set-up | all | yellow on Room A's door as on 24 December, fresh cell in yellow (without pulling on its antenna wire), cells OUT of orange and white (they stay off), pink and the Mac in the Entrance in front of the hallway door, fill-in table above, Room A's door shut at its mark, Wi-Fi / Bluetooth / phone off | | — | — | 10 | 0:10 |
| 1 | main 2 | out of the building | Baseline | | other… 600 | 90 s | 11.5 | 0:22 |

**SW, the Room A set-up walk (about 3 min).** Normal walking pace, in a straight line along the row, from mark A1 to
mark A3 and back. Stand still at each end until the next call. One half-turn at each end of a walk; no circles and no
loops. The page calls each action (a tone, then the words) at these times from the START sound:

- The walk sets Room A's distance cuts for the blind test, the way a new building would be set up.

| Time | What you do |
|---|---|
| until 0:10 | stand on mark A1 |
| 0:10 | walk to the far mark; stand still there |
| 0:30 | walk back to mark 1; stand still |
| 0:50 | walk out; stand |
| 1:10 | walk back; stand |
| 1:30 | walk out; stand |
| 1:50 | walk back; stand until the end sound |

{HEAD}
| 2 | SW_A | Room A: A1 to A3 and back, 3 times | Teach, Room A, walking, mark A3 | SW | 2 min | 20 s | 2.7 | 0:25 |

---

## PART 2: the blind test (up to 28 numbered trials of 2 minutes in four rounds of seven; three rounds planned)

**Blind test, half 1 (trials 1-14: rounds 1 and 2, about 42 min).** Every trial is 2 minutes. The card says what to do.

{how([n for n in emp if n <= 14], [n for n in lie if n <= 14])}

{HEAD}
{r12}
{stop("**STOP POINT: BREAK, about 10 minutes** (rounds 1 and 2 done; sit down and drink something, then round 3)")}

**Blind test, round 3 (trials 15-21, about 21 min).** The same as rounds 1 and 2: the card says what to do. After it,
three rounds are done as planned.

{how([n for n in emp if 15 <= n <= 21], [n for n in lie if 15 <= n <= 21])}

{HEAD}
{r3}
{stop("**STOP POINT: three rounds done as planned; round 4 is optional** (go on only if you can do all seven of its trials; otherwise skip it with the button below and go to the optional end block, or stop here)")}

**Blind test, round 4 (trials 22-28, optional, about 21 min).** The same again. Start it only if you can finish all seven
trials: a round counts only when all seven of its trials are recorded.

{how([n for n in emp if n >= 22], [n for n in lie if n >= 22])}

{HEAD}
{r4}
{stop("**STOP POINT** (round 4 done: the blind test is complete; the optional end block follows)")}

---

## PART 3: the optional end block (after the last round; outside the blind test; about 25 min)

**End block (optional, after the last round).** Each card says what to do. These trials are not part of the blind test
and never train anything.

- **When:** after the last round you did (after trial 21 or 28). Skip any card with "Skip this step", or the whole end
  block with the stop card's button.
- **Standing beside the bed (end block 1 and 2):** stand still beside the bed, at the middle of its long side, until the
  end sound. No phone.
- **Counted breathing (end block 3, and 4 if you like):** lie on the bed on your back as before. Count your breaths from
  the START sound to the end sound (one breath = in and out). Right after the end sound, type the number into the
  page's Notes ("Notes and events", Add note), for example: breaths 35.
- **The second empty-house recording (last, optional):** leave the building during the 90 s start delay, as for the
  first one, and come back after the end sound (10 minutes).
- **No truth clicks** on these cards either.

{HEAD}
| 31 | EB_1 | End block 1 of 4: Room A: stand still beside the bed, at the middle of its long side | Blind test | end block | 2 min | 30 s | 2.9 | |
| 32 | EB_2 | End block 2 of 4: Room A: stand still beside the bed, at the middle of its long side | Blind test | end block | 2 min | 30 s | 2.9 | |
| 33 | EB_3 | End block 3 of 4: Room A: {eb_lie} | Blind test | end block | 2 min | 30 s | 3.4 | |
| 34 | EB_4 | End block 4 of 4 (optional): Room A: {eb_lie} | Blind test | end block | 2 min | 30 s | 3.4 | |
| 35 | main 3 | out of the building (optional: a second empty-house recording) | Baseline | | other… 600 | 90 s | 11.5 | |
{stop("**STOP POINT** (the session is complete: all recordings are done)")}

---

## After the session (for whoever scores it; `docs/results/2026-12-27_rc_registration.md`, section 8)

1. Turn the Mac's Wi-Fi back on. Commit the session files.
2. The blind export: `phase1/analysis/2026-12-27_rc_export.py blind <session files>` copies each blind trial's packets
   from yellow under a serial number only (no place, activity, mark, note, plan_step, time or cue log).
3. Stage 1: `phase1/analysis/2026-12-27_rc_score.py stage1` reads only that export, the empty-house recording, the
   Room A set-up walk and the frozen models, and writes an answers file, which is committed before anything else.
4. Stage 2, on the coordinator's word: it uses only round 1's rows of `phase1/analysis/2026-12-27_rc_list.json`
   (stored before the session); committed.
5. Only then the join with the whole list; committed with the key.
6. The end block: `2026-12-27_rc_export.py endblock <session files>`, then `2026-12-27_rc_score.py endblock`.
"""
    OUT.write_text(text, encoding="utf-8"); print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
