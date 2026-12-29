# The helper scenes (block E): the result (TEMPLATE, written 2026-12-22 before any recording)

Copy this file to `docs/results/<date>_helper_scenes_result.md` and fill in the blanks from the scorer's output only.
The tables, their order and their words are fixed now (`docs/results/2026-12-22_next_session_preregistration.md`,
block E and its clarifications). Nothing in a table is reworded once the result is known; anything that went
differently goes under "Deviations" at the end.

## 0. What was scored

| Item | Value |
|---|---|
| Session (sidecar) | `phase1/data/________________` |
| Confirmed step map | `________________` (confirmed by ______ at ______) |
| Scorer | `phase1/analysis/score_helper_and_second_place.py E` at commit ______ |
| Scorer output, kept as it was printed | `________________` |
| Scenes lost or cut short (the scorer's notes, word for word) | |
| Loss redos (scene: original -> redo) | |
| Packet loss per scene and link (reported; nothing excluded) | |
| The empty house's band-to-floor ratio per link (from E4 and E7) | orange ____ / white ____ / yellow ____ |

## 1. The one registered measure

| Scenes | Windows | Quiet-second shares per window | AUC (fewer quiet seconds = two) | Pass needs | Verdict |
|---|---|---|---|---|---|
| **E2, two walkers in Room A, against E1, one walker** | E2 ___, E1 ___ | E2: ____; E1: ____ | | AUC >= 0.70 | |

The caveat line, as printed: "the windows come from one recording per condition, so the AUC compares two single
recordings and is read as a description of them".

**Secondary reading (amendment of 2026-12-22 about 22:35): the plane share, E2 below E1, on yellow**

| Scenes | Windows | Medians (E1, E2) | AUC (lower share = two) | Pass needs | Verdict | Size: drop / one walker's between-recording spread (0.005) |
|---|---|---|---|---|---|---|
| E2 against E1, yellow | E2 ___, E1 ___ | ____, ____ | | AUC >= 0.70 | | ____ (under about 4 x: within what two one-walker recordings differ by) |

Orange, white, and E3 against E1 (descriptive): paste the scorer's lines unchanged.
S34's forecast, written before the recording (added 2026-12-22 about 22:50): on yellow a drop of +0.002 (AUC 0.58 on
synthetic 50 s windows) against the 0.01 needed; a pass would most likely be the two recordings' offset.

## 2. Descriptive (no pass marks)

| Item | The scorer's line |
|---|---|
| Quiet-second shares, every scene (E0-E8) | |
| One walker in Room A and one in Room B (E3) against one (E1), AUC | |
| E3 and E1: windows with both yellow and white above the fast cut (count from the per-window board lines; added 2026-12-22 about 22:50) | E3 ___ of ___; E1 ___ of ___ (S34's forecast: 14 of 20 with walkers in A and B; 11 of 26 one-walker windows with the other room's board above the cut) |
| Sitting: silent share P0 and N = ln P0 / ln P0(1), E5, E6, E8 (with P0(1) and where it came from) | |

The count measure cannot count sitting people (a sitting person leaves 98 to 100 % of seconds quiet), so "N
undefined" is the expected line for the sitting scenes (pre-registration, decision of about 09:50).

### The per-link table, DESCRIPTIVE, NO RULE

For each link, every scene's fast statistic, plain slow statistic, projection and plane share (median [lowest,
highest] over the scene's windows), next to the nobody-home scenes E4 and E7, with the windows above the registered
cuts. Paste the three tables (orange, white, yellow) and the per-window lines unchanged. A board above a cut is not a
count of people: one walker in Room A passes the cuts on all three links (dry run).

**Near ties (descriptive, `phase1/analysis/near_ties.py <plan> <confirmed map>`; it reruns the scorer unchanged and only reads its z values):** decisions within 0.5 of the cut: ___ of ___ (plain reading), ___ of ___ (projection); each near tie: ______. A count that rests on near ties is read with that in mind (S22: on 2026-12-21 one decision in 132 depended on the shuffles' seed).

## 3. Secondary reading (descriptive, NO pass or fail): windows with a link above 10 % loss left out

Paste the scorer's line unchanged.

## 4. Deviations (a fixed place; "none" if none)

| What happened | Why | Effect on the scoring |
|---|---|---|
| | | |
