# R4 results, SIDE STUDY: presence memory on 21 December (2026-12-23, about 14:26)

**A side study.** The core task stays a person already inside with no history (D-043).
- Plan and script: e24483b, committed before running.
- Output: `phase1/analysis/2026-12-23_r4_presence_memory_output.txt`.

| Reading | R4 (strongest board + hallway-side exit) | The failed trackers of 22 December |
|---|---|---|
| Still steps held in their room (at least 80 % of the step) | **26 of 36** | 11-16 of 36 |
| Nobody-home windows that claim a room | **1.00** (66 of 66) | 1.00 |
| Walking steps: state = the step's room | 0.94 | — |

**What it shows:**
- **Entering is seen.** With the untrained strongest-board rule naming the room, memory carries a still person through
  26 of 36 still steps. Our boards cannot see those steps at all (0 of 12 for sitting and lying alone).
- Of the 10 steps not held, 8 are in Room C, where the state said "nobody". This is a flaw in the rule. Orange is both
  Room C's own board and the hallway-side indicator, so walking into Room C trips the exit cut. The other 2 are in
  Room B (a neighbouring room was named).
- **Leaving is not seen, exactly as on 22 December.** Every nobody-home recording claims a room in 100 % of its windows.
  The walk out of the building passes pink in the Entrance. That moves all links, and the rule names it as a room, not
  as the hallway side. So the held room never ends.

**Reading:** "hold the last room" can carry a still person only if leaving is seen. On our layout it is not: the same
wall the 22 December trackers hit. **Not proposed.**
- For tonight's DH: if the signal alone does not keep a still person present (reading b), memory would, but only
  together with a way to see the person leave.
- An exit sensor is one way out (a board whose own link watches the Entrance or the stairs, outside every room). That
  is a layout question, not something these recordings can settle.
