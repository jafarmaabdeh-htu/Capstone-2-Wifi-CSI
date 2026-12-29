# The next session: the result (TEMPLATE, written 2026-12-22 before any recording)

Copy this file to `docs/results/<date>_next_session_result.md` and fill in the blanks from the scorer's output only.
The tables, their order and their words are fixed now, like the tests themselves
(`docs/results/2026-12-22_next_session_preregistration.md`). Nothing in a table is reworded once the result is known;
anything that went differently goes under "Deviations" at the end. Primary readings first; every descriptive part is
marked as such.

## 0. What was scored

| Item | Value |
|---|---|
| Session (sidecar) | `phase1/data/________________` |
| Confirmed step map | `________________` (confirmed by ______ at ______) |
| Scorer | `phase1/analysis/score_next_session.py` at commit ______ (`git log -1 --format=%h -- phase1/analysis/score_next_session.py`) |
| Scorer output, kept as it was printed | `________________` |
| Steps lost or cut short (the scorer's notes, word for word) | |
| Loss redos (step: original -> redo, the sidecar's loss) | |
| Packet loss per step and link (reported; the primary reading excludes nothing) | |

## 1. Primary readings: the registered pass marks

### Block A, natural sitting (confirmatory; projection primary, plain secondary)

Recordings: sitting ______; nobody home ______; chunks of 120 s from 60 s: sitting ___, nobody home ___; labellings ___;
smallest possible p ______.

| Measure | AUC | Permutation p (rank of the observed labelling) | Pass needs | Verdict |
|---|---|---|---|---|
| **PRIMARY, smooth projection** | | | p < 0.05 and AUC >= 0.80 | |
| secondary, plain slow statistic | | | p < 0.05 and AUC >= 0.80 | |

### Block B, natural lying in Room B (prediction: no separation; AUC >= 0.80 would count as new)

| Measure | Lying chunks | AUC against the nobody-home chunks | Reading |
|---|---|---|---|
| smooth projection | | | |
| plain slow statistic | | | |

### Block C, the frozen activity rule and the room of a walker (judged twice: V1 with the baseline, J1b-z without)

V1 thresholds from step 2 (___ windows): fast ______, slow ______.

| Mark | V1 | J1b-z | Needs |
|---|---|---|---|
| walks called walking | ___ / 6 | ___ / 6 | 5 |
| standing present | ___ / 6 | ___ / 6 | 5 |
| standing called still | ___ / 6 | ___ / 6 | 4 |
| Empty tests called resting or empty | ___ / 3 | ___ / 3 | 3 |
| room (strongest board, walks called walking); binomial p against 1/3 | ___ / 6 (p ____) | ___ / 6 (p ____) | 5 |
| verdict of each mark, in the order above | | | |

Per step (the scorer's line, word for word), V1: ______; J1b-z: ______.

### Optional parts, only if recorded (each "not recorded" otherwise)

| Part | The scorer's line | Verdict |
|---|---|---|
| Hallway option (15a, 22a): Hallway walks called Hallway (needs 2 of 2), room walks called Hallway (at most 1 of 6) | | |
| Block G, small circles round 2: rooms ordered (needs 2 of 3); rank correlation with distance (needs -0.6 or lower) | | |
| Block D, Room B layout: both sitting chunks above every nobody-home chunk on white or orange | | |
| Block H: H2 against H1, AUC and exact p (pass: AUC >= 0.80 and p < 0.05) | | |
| Block H: H3 against H1, AUC and exact p | | |

Block H's caveat line, as printed: ______.

## 2. Reported with the primary readings (descriptive, no pass marks)

| Item | The scorer's line |
|---|---|
| Block A: chunk values per step (projection; plain) | |
| Block A: cold start (J1b-z on the projection, chunks at z > 5) | |
| Block A: room of a sitter (own board highest of 3) | |
| Block A: time to detect (J1b-z on the projection over the first T s after the first 60 s) | |
| Block C: room of every walk by the strongest board, whatever the activity call | |
| Block D: standing probes, gain per link (dB) | |
| Block D2, a high board for lying (one-shot): white high and low, lying, Empty, excess | |
| Block H: the projection's J1b-z per link; shares above the lying recording's 95th percentile; plane share | |
| Amendment 779898a (4): each nobody-home recording's plain slow statistic per link against the lying recording | |

**Near ties (descriptive, `phase1/analysis/near_ties.py <plan> <confirmed map>`; it reruns the scorer unchanged and only reads its z values):** decisions within 0.5 of the cut: ___ of ___ (plain reading), ___ of ___ (projection); each near tie: ______. A count that rests on near ties is read with that in mind (S22: on 2026-12-21 one decision in 132 depended on the shuffles' seed).

## 3. Secondary reading (descriptive, NO pass or fail): every scored window or chunk with a link above 10 % loss left out

Paste the scorer's SECONDARY READING lines here, unchanged.

## 4. Reported next to it, not computed by the scorer

| Item | Script | Result |
|---|---|---|
| Rule H, the label-free room rule (h = 0.35) | `2026-12-22_h_labelfree_room.py` | |
| The installed pooled room model (D-040), blind tests | the page's own answers | |

## 5. How to read the marks

The forecast written before the session ("How the marks behave" in the pre-registration) gives each mark's chance to
pass at the home rate and at a clearly worse rate. Quote it next to any pass or fail.

## 6. Deviations (a fixed place; "none" if none)

| What happened | Why | Effect on the scoring |
|---|---|---|
| | | |
