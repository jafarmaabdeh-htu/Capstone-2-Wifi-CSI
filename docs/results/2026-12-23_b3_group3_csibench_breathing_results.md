# Part B, group 3 results: CSI-Bench, a sleeping person against the empty home (E09) (2026-12-23, about 02:03)

**Exploratory.** Adaptation note 37eb62c, committed before scoring.
- The reader and scoring lines were written after the note and run before being committed.
- Output: `phase1/analysis/2026-12-23_b_score_group3_with_csibench_output.txt`. Per-window values:
  `phase1/analysis/b_features/csibench_breathing_e09.json`.
- These are only the 319 E09 files that were on disk when the Kaggle download paused. No call was made.

**Data.**
- One home (E09). Four smart speakers, each with its own link to the home's router; 5 GHz, 30 packets a second.
- 10 s samples, so slow statistics only.
- Line of sight, fan off: 100 samples of a person asleep (overnight, natural sleep), 100 of the empty home.

| Link (device) | Found at T0 (asleep) | False alarms at T0 (empty) | Found at T1 | AUC asleep against empty (slow / projection) |
|---|---|---|---|---|
| Echo Dot 2nd gen | **31 of 32** | 5 of 28 | 8 of 32 (five spreads too strict; one spread gives 0.97) | **1.00 / 1.00** |
| Echo Dot 3rd gen | 15 of 32 | 3 of 22 | 14 of 32 | 0.87 / 0.77 |
| Echo Plus | 7 of 24 | 0 of 27 | 2 of 24 | 0.69 / 0.61 |
| Nest Hub | 5 of 12 | 0 of 23 | 0 of 12 | 0.68 / 0.66 |
| **All four** | **58 of 100** | **8 of 100** | | |

- **With the fan on** (no empty sample on disk): the rule fires on 45 of 100 asleep samples. The fan's own movement
  cannot be told apart here.
- **Out of line of sight, empty:** 3 of 19 fire.

## Reading

- **A sleeping person can be found, but it depends on the link.**
  - One device's link sees the sleeper in almost every sample (AUC 1.00).
  - The other three see the sleeper partly (AUC 0.68-0.87).
  - Over all four, the no-setup rule finds 58 % of the asleep samples at 8 % false alarms.
- This is the first public evidence tonight for a still, lying person. It fits what our own house showed: it is found
  where a link passes the person.
  - The paper does not give the bed's position against the devices.
  - It does not say the person is in bed, only that they sleep.
- **T1's five spreads were again too strict** on the best link (8 of 32; one spread gives 0.97). This repeats Brescia
  40 MHz: when the empty recording varies, five spreads hide a weak but clear signal.

## All of home E09's deployments (added 2026-12-23, about 03:56; read as in the note aba3339, before scoring)

E09's 700 drawn files are in, read with the general CSI-Bench reader.
- Output: `phase1/analysis/2026-12-23_b_score_csibench_e09_all_deployments_output.txt`.
- The two other deployments are "not in line of sight", with the fan off and on, as the data labels them. The paper
  does not say what is hidden from what.

| Deployment | Asleep against empty, AUC (slow) per link | Found at T0 (asleep) | False alarms at T0 (empty) | T1 (balanced) |
|---|---|---|---|---|
| line of sight, fan off | 1.00, 0.87, 0.69, 0.68 | 57 of 100 | 7 of 100 | 0.50-0.72 |
| not in line of sight, fan off | **0.92, 0.92, 0.97, 0.98** | 76 of 99 | **30 of 99** | 0.53-0.91 |
| not in line of sight, fan on | **0.99, 0.93, 0.99, 0.93** | 85 of 100 | **22 of 99** | 0.72-0.94 |
| line of sight, fan on (no empty sample) | — | 45 of 100 | — | — |

### Reading

- **In this home a sleeping person is clearly separable from the empty home on every link in two of the three
  deployments: AUC 0.92-0.99.** In the third (line of sight, fan off) it is so on one link of four.
- **The lines do not use it well:**
  - The no-setup rule fires on 22-30 % of the empty home in the "not in line of sight" deployments.
  - The empty recording's five-spread line misses many sleepers on some links (1 of 18 on one, 26 of 27 on another).
  - This is C1's finding again: the separation is there, but no line from the empty recording alone places itself
    well. Someone present once at set-up would place it.
- **For question 4 in a new building:** a still, lying person is visible to commercial devices in a home, on most links
  in these deployments. Finding them with a fixed rule is the unsolved part.

## The second home, E10 (added 2026-12-23, about 05:14; read as in aba3339)

**Data.** E10's 696 drawn sleeper files. Only one deployment, "near the fridge", has empty samples: 100 empty and 100
asleep, over six mesh-router links. Its other deployments (on the dining table, near the faucet, three "sets") have no
empty sample, so they cannot be scored for presence. Output: `..._csibench_e10_output.txt`.

| Link (near the fridge) | Asleep against empty, AUC (slow / projection) | Found at T0 | False alarms at T0 |
|---|---|---|---|
| six Hex links | 0.34-0.78 / 0.31-0.85 | 3-6 of 7-19 per link | 1-7 of 8-19 per link |

**Here the sleeper is hard to see.** Most links are near chance. The best link reaches 0.78 (0.85 on the projection).
Devices "near the fridge" are presumably far from the bed. As in our house, the placement of the links decides.

**C4 by dates (labelled adaptation of the plan):** E10's empty samples carry no date, so they were split by session
order and the sleepers by date. Set-up on the first half, scored on the second.
- The set-up model gives 0.40-0.81, against 0.43-0.71 for the empty recording's line. It is better on three links,
  worse on two, equal on one, on 3-10 windows each.
- No reliable gain, as C4 found elsewhere. Output: `phase1/analysis/2026-12-23_c4_csibench_e10_output.txt`.
