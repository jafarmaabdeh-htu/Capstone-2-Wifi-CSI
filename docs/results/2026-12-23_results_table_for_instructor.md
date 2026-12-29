# Wi-Fi sensing capstone: results at a glance (23 December 2026)

**How to read the numbers:**
- All results are exploratory re-analyses of our four recording sessions and of public recordings. Our registered
  rules were not changed.
- **Balanced accuracy and AUC:** 0.50 is chance, 1.00 is perfect.
- **"Which room":** the share of walks whose room is named right. Chance is 0.33.
- **"—"** means it cannot be measured at that place.
- **Q1** is given as two numbers: no set-up / with a few minutes' empty recording at set-up.
- **Q3** is given as two numbers: our fixed cut / a cut set from one short walk at set-up.

## Table 1: our house against lab-style sets (one link each)

| Question | **Our house** | 3DO | TU Wien | Wallhack | Brescia | Intel | WiCount |
|---|---|---|---|---|---|---|---|
| **Place details** | 3 ESP32 links at doors, through doors, 1.9-5.9 m; 3 rooms + hallway; 100 packets/s; 4 sessions | ESP32-S3; 1 link through a plasterboard wall, person on the link line; 3 days | ESP32; 1 link, one room (LOS) or through 5 rooms (NLOS) | ESP32-S3; 1 link, 18 m, LOS or through 5 brick-walled rooms | Wi-Fi 6 router (Broadcom); 1 link inside an office, people at desks; 20/40/80 MHz | Intel card; 1 link at a computer | ESP32-S3; 1 link, 1.25 m; 0-3 people moving |
| **1. Is it empty?** | **0.90** (no false alarm) / 0.83 | 0.83-0.95 / **1.00** | 0.89-0.94 / **1.00** | 0.50-0.53 / **1.00** | 0.82-0.95 / 0.50-1.00 (40 MHz: busy empty recording) | 0.59 / 0.53 (still person) | — |
| **2. Which room?** | **0.87** for rooms A-C while walking (0.73 counting the hallway, which has no board) | — (one link) | — | — | — | — | — |
| **3. Walking?** | **0.96 / 0.95** | 0.74 / 0.86 | 0.89 / 0.98 | 1.00 / 1.00 | — | — | — |
| **4. Other postures?** | standing found 29/30; sitting 0/12; lying 0/12 | sitting 49/49; lying 13/13 | — | — | sitting at desks 46/46 (AUC 1.00) | sitting 2/9 | — |
| **5. More than one person?** | built scenes only: balanced 0.66-0.85 | — | — | — | 1-5 people: not countable (one person already gives the full change) | — | more people, more movement: AUC 0.94 |

## Table 2: our house against real homes and multi-link sets

| Question | **Our house** | WiMANS (3 rooms) | Office ("Exposing the CSI" S6) | CSI-Bench big house E01 | CSI-Bench small flat E04 | CSI-Bench flat E07 / house E08 | CSI-Bench sleepers E09 / E10 |
|---|---|---|---|---|---|---|---|
| **Place details** | as in Table 1 | Intel 5300; one 3x3-antenna link inside each of 3 rooms; 2.4 and 5 GHz | three Wi-Fi 6 routers (160 MHz); 12 links inside the office | 3-floor house (2,400 sq ft); smart speakers, one device per room (3 rooms); 100/s | 1-bedroom flat (790 sq ft); same set-up | 2-bedroom flat / 2-floor house; 30/s, too slow for our fast statistic | smart speakers and mesh routers, 4-6 links, a person asleep; E10's devices near the fridge |
| **1. Is it empty?** | 0.90 / 0.83 | 5 GHz: 0.96-1.00 / **0.96-0.99**; 2.4 GHz: 0.50 (too noisy) | 0.58 / 0.63 (empty recording short and not quiet) | — (no empty samples) | — | 0.71 / 0.50 and **0.87** / 0.51 (people separable, AUC 0.91-0.95, but the line sits too high) | 0.65-0.91 / 0.50-0.94 and 0.44-0.69 / 0.50-0.67 |
| **2. Which room?** | 0.87 (rooms A-C) | — | — | **0.84-0.85** (a model trained in that home: 0.89-0.96) | 0.46-0.58 (trained there: 0.94-0.96) | 0.85 / 0.70 (a slower statistic, so a lower bound) | — |
| **3. Walking?** | 0.96 / 0.95 | 5 GHz: 0.70 / 0.79 | 0.55 / **0.84** (first fair test of the walk-based cut) | — | — | — | — |
| **4. Other postures?** | standing 29/30; sitting 0/12; lying 0/12 | standing still: AUC 0.93-1.00 | standing AUC 0.78; **sitting AUC 0.97**; lying 0.33 | — | — | — | asleep: **AUC 0.92-0.99** (E09) / 0.34-0.78 (E10, far from the bed) |
| **5. More than one person?** | built scenes only: 0.66-0.85 | **one against several: AUC 0.90-0.92**; 2-5 not told apart | — | both rooms of two walkers: 0.70-0.98 when told there are two | — | E08: 0.52-0.71 | — |

## Bottom line

1. **Is it empty?**
   - In a new building, a few minutes of empty recording at set-up gives 0.92 or more in 12 of 20 public places.
   - It fails where that recording is busy or short, where the hardware is noisy, or where the person is far from the
     links.
2. **Which room?**
   - Our untrained rule carries to a large house it never saw (0.84-0.85), but not to a small flat (0.46-0.58).
   - It needs one board per room and at least about 50 packets a second.
3. **Walking?** It carries to new buildings when the cut is set from one short walk at set-up.
4. **Resting people** are seen where a link passes near them (3DO, Brescia, the office, E09). In our house the boards
   sit behind doors, too far away.
5. **More than one person?** Only "one or several", and only with a strong multi-antenna link in the room.

## Addition of 25 December: our own data from the night of 24 December (Part 1)

Exploratory except one registered test. Details and every number: `docs/results/2026-12-25_part1_results.md`.

| Question | Before (our own data) | Tonight's own data |
|---|---|---|
| **Distance, three classes** (very close / close / far) | an ordering in Rooms A and C | **registered test passes** (Room A rho -0.95, Room C -0.77); three classes 0.70 (0.80 with each night's own tertiles); Room A 12/12; continuous median error 0.20 m |
| **Distance, far against near** | not answered | **29/30**; across rooms 0.95, one cut for the house 0.97, across nights 0.82-1.00; CSI-Bench homes 0.62-0.70 |
| **1. Is it empty?** | 0 false alarms in 24 windows | 0 false alarms at 10, 30 and 60 s; lines 3-4 days old still hold (0/16) |
| **2. Which room?** (walking) | 0.73-0.87 | 0.86-0.90 |
| **2. Which room?** (resting, no walk first) | standing 0.77, sitting 0.33, lying 0.25 | sitting 5/6; lying no; Room B's bed is named Room C (orange sees it best) |
| **4. A resting person** | sitting 0-6/12, lying 0/12 | **found by their movements:** every sitting and 0.89 of lying small movements above a line at about 1 false window per hour; every large movement above a line no empty minute crossed. A still lying person is still not seen. |
| **The whole answer** ("Room A · moving · close") | not measured | 15/24 one-minute answers right; the still minute keeps it 5/6; the empty house never named |
| **The whole answer, near / far** ("Room A · moving · far") | not measured | 21/24 one-minute answers right (three classes 15/24); the room is then the weakest stage |

**Still open:**
- a still, lying person;
- people count;
- the second place;
- the room of a resting person;
- distance across nights without calibration;
- Room C's antenna (moves with its door).
