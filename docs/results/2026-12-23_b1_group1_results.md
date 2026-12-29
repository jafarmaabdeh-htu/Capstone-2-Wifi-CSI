# Part B, group 1 results: five buildings beside our house (2026-12-23, about 00:27)

**Exploratory.** Plan `2026-12-22_b_plan.md`, group note `2026-12-23_b1_group1_adaptation.md`, both committed before
scoring. Code `2026-12-23_b_features.py` and `2026-12-23_b_score.py`; output and per-window values beside them.
- 3DO, Wallhack1.8k and WiCount are **re-analyses** (S2-S4, S33). TU Wien 8021099 and Intel 20122379 are new.
- **Set-ups:**
  - T0: our numbers, no setup.
  - T1: V1 from the first 40 % of the place's own empty windows; the rest is scored.
  - T3: a logistic regression on statistics relative to the place's empty windows, trained on all the OTHER buildings.
  - T2 (an unlabelled walk to name rooms) needs one link per room, which no set in group 1 has.

| Building | Hardware, geometry |
|---|---|
| Our house | ESP32, 3 links at doors, through doors, 1.9-5.9 m, 100/s |
| 3DO d1-d3 | ESP32-S3, 1 link with directional antennas, through a plasterboard wall, 100/s |
| Wallhack LOS / NLOS | ESP32-S3, 1 link of 18 m, line of sight / through five brick-walled rooms |
| TU Wien DP / DA, LOS / NLOS | ESP32, 1 link, 4 s images (only the fast statistic) |
| Intel | Intel, 1 link at a computer, 20 MHz, about 60/s |
| WiCount | ESP32-S3, 1.25 m, line of sight, about 87/s (one empty window only) |

## 1. Is it empty? (balanced accuracy; false alarms on empty windows)

| Building | T0 (our numbers) | T1 (short empty recording) | T3 (model from the others) | Found at T0 |
|---|---|---|---|---|
| Our house | 0.90, 0 / 24 | 0.83, 2 / 14 | 0.81 | walking 66/66, standing 29/30, sitting 0/12, lying 0/12 |
| 3DO d1 / d2 / d3 | 0.88 / 0.95 / 0.83; **7, 3, 10 of 30** | **1.00 / 1.00 / 1.00; 0** | 0.89 / 1.00 / 0.89 | walking, **sitting and lying all found** |
| TU Wien DP LOS / NLOS | 0.89 / 0.94; **17 / 75, 8 / 70** | **1.00 / 1.00; 0** | 0.96 / 0.99 | every room's person found |
| Wallhack LOS / NLOS | **0.50 / 0.53; 20 / 20, 19 / 20** | **1.00 / 1.00; 0** | 1.00 / 0.92 | walking 40/40 |
| Intel | 0.59; 0 / 5 | 0.53; 2 / 3 | 0.44 | sitting 2/9 |

- **Without any setup (T0), our no-baseline rule raises false alarms in every other building:** 10-33 % of 3DO's empty
  windows, 11-23 % of TU Wien's, and nearly all of Wallhack's. Its shuffle null is narrower than a real empty room, as
  S2b found.
- **With a short empty recording of the place (T1), every ESP32 building is at 1.00 with no false alarm.**
- The model from the other places (T3) is close but not better.
- Intel's sitter at a computer is not found by either.

## 3. Walking or not (balanced accuracy)

| Building | T0 | T1 | T3 | The building's own best fast cut against ours (0.05) |
|---|---|---|---|---|
| Our house | 0.94 (F1 0.93) | 0.93 | 0.86 | 0.037: same |
| 3DO d1 / d2 / d3 | 0.81 / 0.79 / 0.80 (precision 0.38-0.55) | 0.73-0.75 | 0.74-0.80 | **0.28-0.36 gives 1.00**: its sitters and lyers pass our cut |
| TU Wien DA LOS / NLOS | 0.89 / 0.95 | 1.00 / 1.00 | **0.51 / 0.50** | 0.31 / 0.12 |
| Wallhack LOS / NLOS | 0.95 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 0.08 / 0.02 |

- Walking carries.
- But **our walking cut of 0.05 belongs to our links**. In 3DO, whose person is right on the link line, the cut that
  separates is about 0.3.
- T3 fails on TU Wien's 4 s windows. The model leans on the slow statistics, which 4 s cannot give.

## 4. Postures at rest against nobody

| Building | Standing | Sitting | Lying |
|---|---|---|---|
| Our house | found 29/30 (AUC 1.00) | **0/12 (T1 1/12), AUC 0.86-0.90** | **0/12, AUC 0.39-0.49** |
| 3DO (three days) | not recorded | **found 49/49, AUC 0.97-1.00** | **found 13/13, AUC 0.97-1.00** |
| Intel | not recorded | 2/9 (T1 6/9), AUC slow 0.80 | not recorded |

**The method sees a sitting and a lying person in 3DO, at T0 already.** There the person is on the line between two
directional antennas, through a plasterboard wall. (Caveat, from S2: 3DO's sitting included deliberate head, arm and
leg movements, and its lying was a fall scene on the floor.) Our house's misses are therefore at least partly geometry:
our resting person is off every link's line, behind a door.

## The fixed numbers (empty against someone, balanced accuracy)

| Building | J1b-z cut: ours 5 / own best | V1's spreads: ours 5 / own best |
|---|---|---|
| Our house | 0.90 / 0.91 at 3.4 | 0.83 / 0.90 at 9 |
| 3DO d1-d3 | 0.83-0.95 / 1.00 at 8.7-13.5 | 1.00 / 1.00 |
| TU Wien DP LOS / NLOS | 0.89 / 0.94 / 1.00 at 10 and 0.96 at 6.4 | 1.00 / 1.00 |
| Wallhack LOS / NLOS | **0.50 / 0.53** / 1.00 at 24 and 16 | 1.00 / 1.00 |
| Intel | 0.59 / 0.82 at 2.7 | 0.53 / 0.53 |

- **V1's five spreads carry everywhere it can be scored.**
- The no-baseline z cut of 5 does not: each building wants its own, from 2.7 to 24.

## 5. More than one person (B3)

The quiet-second share saturates in both sets with counts:
- WiCount: 0.00 for every window with people, as S33 found;
- Intel: 1.00 for one and for two people.

So it says nothing there (AUC 0.50), and our built-scene cut (0.85) cannot be checked yet. The 0-5 people set (Brescia
14651521) is still downloading.

## 2. Which room

- TU Wien's five rooms are seen through one link only. Our rules name rooms by comparing boards, so with one link they
  cannot.
- No set in group 1 has one board per room. This stays a house-only question until a set with several links is
  scored.

## What group 1 says for a new building

| Need | What it takes | Evidence |
|---|---|---|
| "Empty?" | **a short empty recording of the place (T1)**; without it false alarms rise | ESP32 buildings: 1.00 balanced accuracy at T1 |
| Walking | carries | with the place's own cut it is perfect; ours costs up to 0.2 balanced accuracy where the person is on the link line (3DO) |
| A resting person | seen where the person is on the link line | 3DO; not in our house, nor at Intel's computer |
