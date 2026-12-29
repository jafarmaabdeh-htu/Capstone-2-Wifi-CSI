# All tests in one table (27 December 2026; from the committed result documents only, no new analysis)

Rows follow the project's questions: empty or not; which room; posture (walking, standing, sitting, lying); distance;
people count (set aside on 26 December). Nights are named by the evening they began.

**Kinds of result:**
- **Blind, registered:** rules frozen and committed before the recording; the truth joined after the answers were
  committed.
- **Blind:** the page answered live, before the truth was entered; not pre-registered.
- **Frozen reading:** a reading fixed in a plan before the recording; exploratory unless marked registered.
- **After the fact:** an exploratory reading of recordings already made, or an old night read again with rules made
  later.
- **After the test:** 27 December's plans RA and RA-2, run on the blind test's own trials after its answers and
  truth were known (plans committed before their numbers); not blind.

Intervals are exact two-sided 95 % (Clopper-Pearson), given only where the source gives them.

## 1. Is it empty?

| Night | What was tested | n | Result | 95 % | Kind | Source |
|---|---|---|---|---|---|---|
| 20 Dec | empty-house blind tests, 1 min | 3 | 1/3 called empty; 2 false alarms during radio interference | — | blind | `2026-12-20_blind_tests.md` |
| 21 Dec | training-free rule, empty steps | 18 | 18/18 | — | after the fact | `2026-12-21_posture_distance.md` |
| 19-21 Dec | cold start, nobody-home windows of four sessions | 39 | 0 false alarms | — | after the fact | `2026-12-21_posture_distance.md` |
| 24 Dec | Empty tests, 60 s windows | 6 | 6/6; 0 false alarms at 10, 30 and 60 s; lines 3-4 days old 0/16 | — | after the fact | `2026-12-25_part1_results.md` |
| 21 Dec | registered rules read on old nulls (acceptance D1) | 3 | 0/3 above the line | — | after the fact | `2026-12-26_blind_test_preregistration.md` |
| **27 Dec** | **Room A blind test, nobody-home trials** | **4** | **4/4; no false alarm in any 30 s window** | **0.40-1.00** | **blind, registered** | `2026-12-27_ra_results.md` |
| **27 Dec** | **Room A blind test, a person found (walking 12/12, standing 4/4, sitting 4/4, lying 3/4)** | **24** | **23/24** | **0.79-1.00** | **blind, registered (sum of the registered rows)** | `2026-12-27_ra_results.md` |
| **27 Dec** | **Room A blind test, empty or not over all 28 trials** | **28** | **27/28** | **0.82-1.00** | **blind, registered (sum of the registered rows)** | `2026-12-27_ra_results.md` |

## 2. Which room?

| Night | What was tested | n | Result | 95 % | Kind | Source |
|---|---|---|---|---|---|---|
| **20 Dec** | **blind tests, walking, 3 each in Hallway, A, B, C** | **12** | **12/12** | **0.735-1.00** | **blind** | `2026-12-20_blind_tests.md` |
| 20 Dec | the same with the 3 empty-house tests | 15 | 13/15 | 0.595-0.983 | blind | `2026-12-20_blind_tests.md` |
| 21 Dec | a walker: pooled model / strongest board | 16 / 15 | 15/16 / 14/15 | — | after the fact | `2026-12-21_posture_distance.md` |
| 21 Dec | a still person: standing, strongest board / sitting, own board | 24 / 6 | 18/24 / 5/6; lying no | — | after the fact | `2026-12-21_posture_distance.md` |
| 24 Dec | a walker, strongest board, 60 s windows / DW walks | 30 / 26 | 27/30 / 24/26 | — | after the fact | `2026-12-25_part1_results.md` |
| 24 Dec | resting, no walk first: 21 Dec sitting, 85 s | 6 | 5/6; Room B's bed named Room C | — | after the fact | `2026-12-25_part1_results.md` |
| 21 Dec | registered rules read on old steps (D5): standing / sitting | 6 / 6 | 5/6 / 4/6 | — | after the fact | `2026-12-26_blind_test_preregistration.md` |
| 27 Dec | not tested (one board; orange's and white's antennas cut) | — | — | — | — | `2026-12-27_ra_results.md` |

## 3. Posture

### Walking

| Night | What was tested | n | Result | 95 % | Kind | Source |
|---|---|---|---|---|---|---|
| 21 Dec | motion detector, steps / training-free rule, walking steps | 26 / 17 | 26/26 / 17/17 | — | after the fact | `2026-12-21_posture_distance.md` |
| 21 Dec | walking against standing, fast level above 0.05 | 39 / 28 | walking 36/39; standing kept still 24/28 | — | after the fact | `2026-12-21_posture_distance.md` |
| 24 Dec | side steps called moving, 10 s windows | 144 | 140/144 | — | after the fact | `2026-12-25_part1_results.md` |
| 21 Dec | registered rules read on old steps (D2) | 8 | 8/8 | — | after the fact | `2026-12-26_blind_test_preregistration.md` |
| **27 Dec** | **Room A blind test, walking trials** | **12** | **12/12 called walking** | **0.74-1.00** | **blind, registered** | `2026-12-27_ra_results.md` |

### Standing

| Night | What was tested | n | Result | 95 % | Kind | Source |
|---|---|---|---|---|---|---|
| 21 Dec | standing against nobody home (slow lag-1) / cold start | 28 windows / 28 | AUC 1.00 / 27/28 present | — | after the fact | `2026-12-21_posture_distance.md` |
| 21 Dec | registered rules read on old steps (D2) | 6 | 6/6 | — | after the fact | `2026-12-26_blind_test_preregistration.md` |
| **27 Dec** | **Room A blind test, standing trials** | **4** | **found 4/4; named standing 3/4 (1 called walking)** | **0.40-1.00 (found)** | **blind, registered** | `2026-12-27_ra_results.md` |

### Sitting

| Night | What was tested | n | Result | 95 % | Kind | Source |
|---|---|---|---|---|---|---|
| 21 Dec | sitting against nobody home, projection, 30-100 s | 6 | AUC 1.00; own board 5/6; the registered tests K2 and 2b failed | — | after the fact | `2026-12-21_posture_distance.md` |
| 24 Dec | small natural movements while sitting (PM), own board | 18 | cues 18/18 against controls 7/18 | — | frozen reading | `2026-12-25_part1_results.md` |
| 21 Dec | natural sitting against lines from 20 and 24 Dec, 100 s | 6 | 6/6 above every empty window; 0/6 false alarms | — | after the fact | `2026-12-25_l_resting_person_results.md` |
| 21 Dec | registered rules read on old steps (D1, D2): found / named | 6 | 6/6 / 6/6 | — | after the fact | `2026-12-26_blind_test_preregistration.md` |
| **27 Dec** | **Room A blind test, sitting trials** | **4** | **found 4/4; named sitting 0/4 (all called standing)** | **0.40-1.00 (found)** | **blind, registered** | `2026-12-27_ra_results.md` |

### Lying

| Night | What was tested | n | Result | 95 % | Kind | Source |
|---|---|---|---|---|---|---|
| 21 Dec | lying against nobody home | 6 | not seen (AUC 0.33); the registered tests K2 and 2b failed | — | after the fact | `2026-12-21_posture_distance.md` |
| 24 Dec | small movements while lying (PM): own board / any link | 18 | 10/18 / 17/18 against controls 4/18 / 7/18 | — | frozen reading | `2026-12-25_part1_results.md` |
| 21 Dec | natural lying against 24 Dec's truly empty line | 6 | 0/6 (2.3-9.8 dB short) | — | after the fact | `2026-12-25_l_resting_person_results.md` |
| 21 Dec | registered rules read on old steps (D1) | 6 | 0/6 above the line | — | after the fact | `2026-12-26_blind_test_preregistration.md` |
| **27 Dec** | **Room A blind test, lying trials** | **4** | **found 3/4 (called sitting); named lying 0/4 (the rules never name lying)** | **0.19-0.99 (found)** | **blind, registered** | `2026-12-27_ra_results.md` |
| 27 Dec | lying against empty, nearest centroid trained on the other rounds (RA, RA-2) | 8 | 8/8; exact shuffle p 0.125 (four pairs) | 0.63-1.00 | after the test | `2026-12-27_ra_results.md` |

## 4. Distance

| Night | What was tested | n | Result | 95 % | Kind | Source |
|---|---|---|---|---|---|---|
| 21 Dec | a moving person, own board | rooms A, B, C | an ordering in Rooms A and C; Room B flat; the physical rule (Study 3, registered) failed | — | after the fact | `2026-12-21_posture_distance.md` |
| 21 Dec | a still person, distance bins | 22 | 9/22 (chance 8) | — | after the fact | `2026-12-21_posture_distance.md` |
| **24 Dec** | **ordering of the three marks (DM (a), the pass mark)** | **12 per room** | **passes: Room A rho -0.95 (p 0.0002), Room C -0.77 (p 0.0044)** | — | **registered** | `2026-12-25_part1_results.md` |
| 24 Dec | three classes, leave one round out (DM (b)) | 30 | 21/30 (Room A 12/12) | — | frozen reading | `2026-12-25_part1_results.md` |
| 24 Dec | far against near (S11) | 30 | 29/30 | — | after the fact | `2026-12-25_part1_results.md` |
| 24 Dec | registered rules read again (D3): three classes / far against near, Room A and C | 24 / 24 | 19/24 / 23/24 | — | after the fact | `2026-12-26_blind_test_preregistration.md` |
| **27 Dec** | **Room A blind test, far against near** | **12** | **12/12** | **0.74-1.00** | **blind, registered** | `2026-12-27_ra_results.md` |
| **27 Dec** | **Room A blind test, three classes** | **12** | **8/12 (very close called close 4 times)** | **0.35-0.90** | **blind, registered** | `2026-12-27_ra_results.md` |

## 5. The whole answer

| Night | What was tested | n | Result | 95 % | Kind | Source |
|---|---|---|---|---|---|---|
| 24 Dec | "Room A · moving · close" one-minute answers, with far/near / with three classes | 24 | 21/24 / 15/24 | — | after the fact | `2026-12-25_part1_results.md` |
| **27 Dec** | **Room A blind test, empty or posture (+ far/near for walking)** | **28** | **19/28** | **0.48-0.84** | **blind, registered** | `2026-12-27_ra_results.md` |
| **27 Dec** | **the same with the three distance classes** | **28** | **15/28** | **0.34-0.72** | **blind, registered** | `2026-12-27_ra_results.md` |
| 27 Dec | five classes, model trained on three rounds of the same session, leave one round out (RA) | 28 | 28/28; lying named 4/4 | 0.88-1.00 | after the test | `2026-12-27_ra_results.md` |
| 27 Dec | shuffle test of that whole procedure (RA-2) | 28 | the model 28/28; with mixed-up labels at most 16/28 in 1000 runs (p = 0.001) | — | after the test | `2026-12-27_ra_results.md` |
| 27 Dec | one round of training (7 trials), tested on the rest of the session, every choice pooled (RA-2) | 84 | LDA with the spectrum 80/84; LDA 79/84 | 0.88-0.99 | after the test | `2026-12-27_ra_results.md` |
| 27 Dec | a plain rule with a lying answer, cuts refitted on three rounds (RA-2) | 28 | 25/28 (standing 2/4, sitting 3/4, the rest all right) | 0.72-0.98 | after the test | `2026-12-27_ra_results.md` |
| 27 Dec | the same models trained on 21 Dec, tested on 27 Dec (RA; set-up changed between the nights) | 28 | 12/28 to 20/28 | — | after the test | `2026-12-27_ra_results.md` |

## 6. People count (set aside on 26 December)

| Night | What was tested | n | Result | Kind | Source |
|---|---|---|---|---|---|
| 22 Dec | built scenes from one-person recordings (never recorded with two people) | — | two walkers against one in one room AUC 0.83-0.89; sitting people not countable | after the fact (a forecast) | `2026-12-21_posture_distance.md` |

## 7. Other buildings and the second place (one line each)

- **Public recordings** (exploratory re-analyses, `2026-12-23_results_table_for_instructor.md`):
  - Empty: with a few minutes of empty recording at set-up, 0.92 or more in 12 of 20 public places.
  - Room: our untrained rule carries to a large house it never saw (0.84-0.85), not to a small flat (0.46-0.58).
  - Walking: carries to new buildings with a cut set from one short walk.
  - Resting people: seen where a link passes near them.
  - More than one person: only "one or several", with a strong multi-antenna link.
- **The second place:** planned (`docs/test_day_second_place.md`), never recorded.

## How many recordings the project holds (from the session files)

| Night | Recordings kept | What |
|---|---|---|
| 19 Dec (into 20 Dec) | 22 | room demo: 8 taught walks and 2 tests; two sessions: 3 and 9 (8 more recordings deleted on the page) |
| 20 Dec | 16 | 1 empty-house baseline, 15 blind tests |
| 21 Dec | 64 | 1 baseline, 2 Empty tests, 61 posture and distance steps |
| 24 Dec | 40 | 1 baseline, 3 Empty tests, 36 distance, walk and sitting/lying steps |
| 27 Dec (morning) | 30 | 1 baseline, 1 set-up walk, 28 blind trials |
| **In all** | **172** | blind tests among them: 15 (20 Dec) + 28 (27 Dec); with the room demo's 2, 45 |
