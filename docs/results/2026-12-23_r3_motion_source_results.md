# R3 results: our rules on a pet, a robot vacuum and a fan (CSI-Bench motion source), 2026-12-23, about 16:18

**Exploratory.**
- Plan and script: f1def65, committed before scoring.
- Output: `phase1/analysis/2026-12-23_r3_motion_source_output.txt`.
- Data: 1,666 samples, places E11-E20, one commercial device's link per 5 s sample at 100 a second. In each sample, a
  person, a pet, a robot vacuum or a fan is the only moving thing.

| Source | Samples | No-setup presence rule fires | Walking rule fires |
|---|---|---|---|
| person | 637 | 1.00 | 1.00 |
| pet | 631 | **1.00** | **1.00** |
| robot vacuum | 159 | **1.00** | **1.00** |
| fan | 239 | **1.00** | **1.00** |

Every place gives 1.00 for every source.

**Can the level tell a person from them?** Places with a person and a non-human source; AUC, where 0.5 means it cannot
tell:

| Against | Fast statistic | Slow statistic | Places |
|---|---|---|---|
| pet | 0.42 (0.35-0.53) | 0.53 (0.51-0.69) | 6 |
| robot vacuum | 0.38 | 0.50 | 2 |
| fan | 0.41 | 0.48 | 2 |

An AUC under 0.5 means the non-human source moves the fast statistic MORE than the person does.

## Reading

- **Caveat:** this set has no empty-home samples. So "the rules fire 100 %" alone says little: the no-setup rule
  also fires on empty rooms in several public places. The telling part is the comparison with the person (AUC
  0.38-0.53).

- **In a home with a pet, a robot vacuum or a running fan, our rules say "someone is here, walking", every time.** Our
  statistics measure movement, not people. The level cannot tell a person from these sources: the AUCs sit around 0.5,
  and on the fast statistic the pet, vacuum and fan read higher than the person.
- **So "is it empty?" in a real home means "is anything moving?".**
  - This matters for the second place and for any home with a pet, a robot vacuum or a fan.
  - Telling a person apart would need something our statistics do not have: a gait rhythm, the movement's path, or a
    trained model (CSI-Bench's own task).
- **The predictions:**
  - Right: the rule fires on pets and vacuums as on people.
  - Wrong about the fan, which I expected to fire less (40-80 %; it fired 100 %).
  - Wrong that a fan would be easier to tell apart (AUC 0.41-0.48, not 0.7-0.9).
