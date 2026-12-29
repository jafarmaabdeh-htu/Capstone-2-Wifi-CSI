# R3 plan: do our rules fire on a pet, a robot vacuum or a fan? (CSI-Bench motion source), fixed before scoring (2026-12-23, about 14:22)

**Exploratory.** This is the "is it empty?" question for real homes.

**The data (structure only, read from the drawn list):**
- CSI-Bench's motion-source task: 80 samples per place and source.
- Places E11-E19, with a human, a pet, a robot vacuum ("IRobot") or a fan as the only moving thing.
- Several places hold both a human and a non-human source:
  - E11: all four;
  - E13: human, pet, fan;
  - E15-E18: human, pet;
  - E19: human, vacuum.
- E12 holds only a pet and a fan.
- One device's link per 5 s sample, at 100 a second (read with the committed CSI-Bench reader).
- **There is no empty class.** So only the no-setup rules can be scored: no empty-recording line.

## Readings, fixed now

- **(i) The no-setup presence rule** (J1b-z above 5 on the fast or the slow statistic): the share of samples where it
  fires. Per place x source, and pooled per source.
- **(ii) Our walking rule** (present and the fast statistic above 0.05): the same.
- **(iii) Within places that hold a human and a non-human source:** the AUC of the human against each non-human
  source, on the fast and on the slow statistic. That is, can the level tell a person from the pet, vacuum or fan?
  Per place, and the median.

## Predictions

- (i) It fires on 80-100 % of human, pet and vacuum samples, and on 40-80 % of fan samples.
- (ii) The walking rule fires on most vacuum and pet samples too.
- (iii) Human against pet about 0.5-0.7 (barely told apart); human against fan higher, about 0.7-0.9.
- **What it would mean:** in a home with a pet, a robot vacuum or a running fan, our rule calls the home occupied. "Is it
  empty?" then means "is anything moving?", not "is a person here?".

**Script:** `phase1/analysis/2026-12-23_r3_motion_source.py`, written after this plan and before it is run. It runs
once the motion-source files are in.
