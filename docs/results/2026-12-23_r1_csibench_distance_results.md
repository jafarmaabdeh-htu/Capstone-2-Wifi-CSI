# R1 results: distance in public homes (CSI-Bench), 2026-12-23, about 14:21

**Exploratory.**
- Plan and script: 858a9b6, committed before scoring.
- Output: `phase1/analysis/2026-12-23_r1_csibench_distance_output.txt`.
- Data: 803 walking samples, 7 homes, 10 commercial devices, walking at 0.5, 1.5, 2.5 and 3.5 m from the device.

## Does the level fall with distance? (per home x device; 52 groups)

| Measure | Groups falling with distance | Median Spearman |
|---|---|---|
| **Our fast level** | **90 %** | **-0.62** |
| Our slow level | 56 % | -0.09 |
| F_p (Hu et al. 2024) | 79 % | -0.57 |

## Naming the distance class

Four classes (0.5 / 1.5 / 2.5 / 3.5 m; chance 0.25) and the user's three classes (very close / close / far; balanced
accuracy, chance 0.33).

| Reading | Fast level: four / three | F_p: four / three |
|---|---|---|
| New home, no set-up | **0.33** / 0.41 | 0.31 / 0.44 |
| New device, no set-up | **0.33** / 0.44 | 0.30 / 0.42 |
| New home, one known 1.5 m walk per device at set-up | **0.46 / 0.57** | 0.41 / 0.47 |
| *CSI-Bench's deep models, as published (four classes)* | *new environment 0.297, new device 0.307, new user 0.303; same places 0.775 (0.864 multi-task)* | |

The slow level does not carry distance (0.23-0.25 four-class, at chance).

## Reading

- **The order carries to new homes.** On our fast level, a walker's signal falls with distance in 90 % of device
  groups. This supports tonight's DM order test, its one pass mark.
- **The class does not carry without set-up.** Untrained, our fast level names the class at 0.33. That is no better
  than the published deep models in a new place (0.30), and only a little above chance (0.25). We do no better, and no
  worse.
- **One known walk at set-up helps clearly:** 0.46 four-class and 0.57 three-class. That is better than any published
  held-out number, but far below the 0.78 of models trained in the same place.
- **F_p is no better than the fast level.** Across these homes it correlates with it only moderately (+0.45). Its range
  is narrow: medians 0.85 / 0.83 / 0.82 / 0.76 from near to far. In our house the two tracked each other at +0.98.
- **The predictions:**
  - (a) was better than predicted (90 % against 60-75 %);
  - (b) was as predicted (0.33);
  - (c) was better than predicted (+0.13, against about +0.05);
  - (d) was wrong on the correlation (+0.45, against at least 0.8), but right that F_p does no better.

**For tonight:** DM's per-room cut-offs, learned on the same night (leaving a round out), are the counterpart of "one
known walk at set-up". This public evidence says such a set-up roughly doubles what an untrained rule gets above
chance.
