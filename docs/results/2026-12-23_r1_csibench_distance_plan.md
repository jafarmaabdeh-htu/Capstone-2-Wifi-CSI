# R1 plan: distance in public homes (CSI-Bench activity set), fixed before scoring (2026-12-23, about 14:18)

**Exploratory.** The data are CSI-Bench's walking samples: 7 homes, 10 devices, one device's link per 5 s sample at 100
a second, walking at 0.5, 1.5, 2.5 and 3.5 m from the device. They are read with the fixed reader (addendum 4, 561e901).

**Already seen before this plan** (activity results, 2eda98a): the pooled walking-found share and the pooled median fast
level by distance (0.58 / 0.54 / 0.49 / 0.34). Everything below is new.

**Measures per sample:**
- the fast and slow statistics (as read);
- F_p as frozen for tonight (`2026-12-23_t_tonight.py`, the plan's definition): one field of 56 subcarriers (232 on
  the laptop); adjacent pairs never bridge the middle (DC) pair; 2 s windows stepping 1 s inside the 5 s sample, median.

**Classes:**
- The published task's four classes: 0.5 / 1.5 / 2.5 / 3.5 m.
- The user's three classes: very close (0.5 m), close (1.5 and 2.5 m; "1 to 2.5 m" includes 2.5) and far (3.5 m).

## Readings, fixed now

- **(a) Order:** per home x device, the Spearman correlation of each measure with distance. Reported: the share of
  groups with rho < 0, and the median rho.
- **(b) No set-up:**
  - Each class's median level in the OTHER homes (devices pooled) are the class centres. Each sample of the held-out
    home goes to the nearest centre.
  - Four-class accuracy (chance 0.25) and three-class balanced accuracy (chance 1/3), per held-out home and pooled.
  - The same with devices held out instead of homes.
- **(c) One known walk at set-up:**
  - In the held-out home, per device, the first 1.5 m walking sample (in session order) is the set-up.
  - The other homes' centres are shifted by that sample's level minus the other homes' 1.5 m median, on the log-odds
    scale m = 10 log10(phi / (1 - phi)).
  - The rest is scored as in (b).
- **(d) F_p:** the readings (a)-(c) repeated with F_p, and the Spearman correlation between F_p and the fast level over
  all samples.

**Beside, as published** (CSI-Bench, arXiv 2505.21866; four distance classes, deep models trained on labels):
- 77.5 % in the same places (86.4 % multi-task);
- 29.7 % in a new environment, 30.7 % on a new device, 30.3 % for a new user;
- chance 25 %.

## Predictions

- (a) Most groups fall with distance (rho < 0 in 60-75 % of groups), but noisily.
- (b) Four classes about 0.30-0.35. That would be no better than the published held-out 30 %, said plainly if so.
  Three classes about 0.40.
- (c) The known walk adds about 0.05.
- (d) F_p tracks the fast level (rho at least 0.8) and does no better.

**Script:** `phase1/analysis/2026-12-23_r1_csibench_distance.py`, written after this plan and before it is run.
