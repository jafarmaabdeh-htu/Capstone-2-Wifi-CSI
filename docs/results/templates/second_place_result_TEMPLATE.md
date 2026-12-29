# The second place (block F): the result (TEMPLATE, written 2026-12-22 before any recording)

Copy this file to `docs/results/<date>_second_place_result.md` and fill in the blanks from the scorer's output only.
The tables, their order and their words are fixed now (`docs/results/2026-12-22_next_session_preregistration.md`,
block F, its clarifications and the amendment of the walking mark). Nothing in a table is reworded once the result is
known; anything that went differently goes under "Deviations" at the end.

## 0. What was scored

| Item | Value |
|---|---|
| Place (site id) and its description | `place2`: ______ (rooms, walls, doors, board spots: `phase1/sites/place2.json`) |
| Session (sidecar) | `phase1/data/________________` |
| Confirmed step map | `________________` (confirmed by ______ at ______) |
| Scorer | `phase1/analysis/score_helper_and_second_place.py F` at commit ______ |
| Scorer output, kept as it was printed | `________________` |
| Steps lost or cut short; walks out of the registered order (the scorer's notes) | |
| Loss redos (step: original -> redo) | |
| Packet loss per step and link (reported; nothing excluded) | |

## 1. Primary readings: the registered pass marks

### The HEADLINE reading: J1b-z, no baseline (nothing from the place is used)

| Mark | Count | Needs | Verdict |
|---|---|---|---|
| strongest-board room: room walks called walking and named right | ___ / 12 | 9 | |
| walks called walking (amended mark) | ___ / 16 | 14 | |
| both Empty tests without a false alarm (60-110 s) | ___ / 2 | 2 | |

The fixed line under the walking mark, as printed: "___ of 16 called walking; the amended mark (14 of 16) ___; the
replaced mark (15 of 16, at least 90 %) ___".

**The number to quote for false alarms at a new place:** false alarms over every 50 s window from 60 s of both Empty
tests: ___ of ___ (___ %, exact 95 % interval ___-___ %).

### V1, with the place's baseline F1 (its own verdict)

V1 thresholds from F1 (___ windows): fast ______, slow ______.

| Mark | Count | Needs | Verdict |
|---|---|---|---|
| strongest-board room | ___ / 12 | 9 | |
| walks called walking (amended mark) | ___ / 16 | 14 | |
| both Empty tests without a false alarm | ___ / 2 | 2 | |

The fixed line under the walking mark (V1), as printed: ______. False alarms over every 50 s window: ___ of ___ (___ %,
___-___ %).

### Rule H, the label-free room rule (h = 0.35, the page's place vector at the pinned commit)

| Reading | Walks right | Needs | Per place (each needs 2 of 4) | Verdict |
|---|---|---|---|---|
| **PRIMARY: ranks among the calibration walk's windows alone** | ___ / 16 | 12 | Room A ___, Room B ___, Room C ___, Hallway ___ | |
| secondary: ranks among all walking windows of the place (no labels) | ___ / 16 | | | (no verdict) |

## 2. Reported with the primary readings (descriptive, no pass marks)

| Item | The scorer's line |
|---|---|
| Per step, J1b-z and V1 (every walk and Empty test) | |
| Strongest board of every walk, whatever the activity call | |
| Rule H's answer per walk (primary and secondary) | |
| Natural sitting F12 and F21 against the Empty tests, block A's measures (projection, plain, cold start, room of a sitter, time to detect) | |
| Each board's fast statistic, shared-space walks against room walks (F11, no rule) | |

**Near ties (descriptive, `phase1/analysis/near_ties.py <plan> <confirmed map>`; it reruns the scorer unchanged and only reads its z values):** decisions within 0.5 of the cut: ___ of ___ (plain reading), ___ of ___ (projection); each near tie: ______. A count that rests on near ties is read with that in mind (S22: on 2026-12-21 one decision in 132 depended on the shuffles' seed).

## 3. Secondary reading (descriptive, NO pass or fail): steps or windows with a link above 10 % loss left out

Paste the scorer's lines unchanged.

## 4. Reported next to it, not computed by the scorer (F9)

| Item | Result |
|---|---|
| The home model as it is, at the new place | |
| The home model with per-session ranks | |

## 5. How to read the marks

The forecast written before the session ("How the marks behave" in the pre-registration): at the home rate and at a
clearly worse rate, each mark's chance to pass. A new place can only be worse, so the home column is an upper bound.

## 6. Deviations (a fixed place; "none" if none)

| What happened | Why | Effect on the scoring |
|---|---|---|
| | | |
