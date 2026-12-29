# R4 plan, SIDE STUDY: presence memory, "hold the last room" (2026-12-23, about 14:25, before running)

**A side study, labelled so everywhere.** The aim of 22 December (D-043) stands: the core task is a person
already inside, with no history. Memory of an entry is not the core thing. This asks only whether events can carry a
still person when the signal cannot (our boards: still sitter and lyer 0 of 12 each).

## How it differs from the trackers that already failed (written first)

**Study 1b and amendment 3 (22 December, both FAILED)** held a room after movement:
- T1 held the last room;
- T2 held the room of the last 5 s of motion;
- an HMM added a floor plan.

They failed for two named reasons:
1. **The room of a movement came from a model trained on the two sessions of 20 December.** It transferred badly to
   21 December: 43 % of moving ticks right (Entrance 2 %, Room A 3 %). It had no "at the Mac" or Entrance class, so
   movement near pink was named as a room.
2. **There was no exit rule.** Every holding tracker kept a room for 100 % of nobody-home time: "nothing in the signal
   marks leaving through the Entrance".

**R4 changes exactly these two parts, and nothing else:**
1. **The room of a movement comes from the registered, untrained strongest-board rule**, not from a trained model. It
   names the room of 21 December's room walks right in about 0.87 of windows (C9's check, the same night).
2. **A named exit:**
   - the registered Hallway cut (orange's fast statistic above 0.30; option 15a, from ML-4: 32 of 32 Hallway windows,
     0 of 109 room windows) now marks "the person is on the hallway side". That ends the held room.
   - That cut also fires while the person is busy at the Mac (14 of 34 windows on 21 December). Going back to the Mac
     between steps, or leaving the building through the Entrance, both pass that way. So it is an exit rule the failed
     trackers did not have.

**Judgement:** the core idea (hold the last state) is the same, so this is not new as an idea. It differs in the two
parts that made the earlier trackers fail. It is run once as a side study. If the exit cut does not mark the walks out,
it will fail as they did, and that is reported plainly.

## The rule, fixed now

- **Data:** 21 December's per-field trace (`rawtrace_2026-12-21_223210.npz`, ticks of the fast statistic per link,
  loss under 10 %).
- **Windows:** 20 s windows stepping 10 s over the whole night, including the gaps between steps. Each window takes
  the median fast statistic per link.
- **Moving:** the best link above 0.05 (the registered walking cut).
- **Where:**
  - a moving window with orange above 0.30 is the hallway side;
  - otherwise it is the room of the strongest board (TX1 Room C, TX2 Room B, TX3 Room A).
- **State:**
  - "nobody in a room" at the start;
  - a moving window in room X sets X;
  - a moving window on the hallway side sets "nobody in a room";
  - a quiet window keeps the state.

## Readings (from the session's steps; truth from the sidecar and its corrections)

- **Still steps** (sitting, lying, and standing at marks or next to the bed), from 10 s after the start:
  - the share of each step's windows whose state is the step's room;
  - a step is "held" if at least 80 % are.
  - Count of steps held, against Study 1b and amendment 3 (11-16 of 36 for T1, T2 and the HMM).
- **Nobody-home recordings** (the baseline and the blind tests with truth Empty), from 60 s: the share of windows that
  claim a room. Against 100 % for every holding tracker on 22 December.
- **Walking steps:** the share of windows whose state is the step's room (a check).
- Every still step not held is listed with the room the state named instead.

## Predictions

- Still steps held: 20-28 of 36. The entry walk is usually named right.
- Nobody-home claims: 20-60 %. **The exit cut is the weak point.**
- If nobody-home claims stay near 100 %, the exit rule failed as before, and memory cannot be trusted without a way to
  see a person leave.

## How it connects to tonight's DH (plan T, reading (b))

- DH asks whether the signal alone keeps a still person "present" after a minute of circles.
- R4 asks whether memory keeps them.
- If DH's (b) fails and R4's rule holds, the state machine (move, then hold) is the way to a still person's distance,
  as in the published work.
- R4's rule is not added to tonight's frozen analysis. It can be applied to tonight's steps afterwards, labelled as a
  side study.

**Script:** `phase1/analysis/2026-12-23_r4_presence_memory.py`, written after this plan and before it is run.
