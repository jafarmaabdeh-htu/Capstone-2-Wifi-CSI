# Counting people by the number of separate movements: results (2026-12-24, exploratory)

- **Plan:** 45242fb, committed before any number.
- **Code:** `phase1/analysis/2026-12-24_s4n_count_by_structure.py`; output beside it.
- **Data:**
  - WiMANS: three rooms x two bands, 1,725 samples;
  - WiCount: 15 recordings;
  - Brescia's count set: 32 captures, people sitting;
  - our house: 157 built scenes (S34's construction).

## Answer: no

The structure of the fluctuation does not count people across places. It is not better than C3's level result.

| Measure (cut chosen on the WiMANS classroom, 5 GHz) | Classroom 5 GHz (chosen there) | Other WiMANS cases, balanced (AUC) | Our built scenes, AUC |
|---|---|---|---|
| Effective rank, per link (the best there) | 0.76 (0.75) | 2.4 GHz: 0.38-0.40 (0.28-0.33); 5 GHz: 0.54, 0.63 | 0.75 |
| First component's share, per link | 0.64 | 2.4 GHz: 0.43-0.45 (0.34-0.42); 5 GHz: 0.50, 0.54 | 0.72 |
| Components above the empty level, joint | 0.74 | 2.4 GHz: 0.50 (0.48); 5 GHz: 0.61 (0.78), 0.81 (0.79) | 0.75 |

- **Worth proposing** needed a balanced accuracy of 0.75 on every other WiMANS case: **not met** (0.38-0.63).
- **1 / 2 / 3+:** mean recall 0.20-0.52 (chance 0.33). "Two people" was almost never found (recall 0-0.08).
- **C3's level result, known before:** 0.69-0.70 (classroom 5 GHz), 0.57-0.60 (2.4 GHz), 0.69 (our built scenes).

## Why

- **The direction is the opposite of the idea.** In the WiMANS classroom at 5 GHz, more people gave a *higher* first
  share and a *lower* effective rank. More people move more, and their movement rises above the receiver's noise,
  which otherwise spreads the components. So these measures mostly follow the strength of the movement against the
  noise: the level again, in another form.
- **At 2.4 GHz the direction flips** (AUC 0.22-0.42), so a cut learned in one band points the wrong way in the other.
- **Only WiCount** (one place, 14 recordings, everyone moving) shows the idea's direction, and perfectly (AUC 1.0
  against the trained direction; components above the empty level 1.0). That is too small and too narrow to stand on
  its own.
- **Still people** (WiMANS "nothing") were told apart at 5 GHz (0.85-0.91 in two rooms). Those are several still
  people's small movements adding up: strength again, not structure. At 2.4 GHz they were not told apart (0.48-0.60).
- **In our built scenes,** two walkers against one gives an AUC of 0.70-0.75 on every measure. That is about C3's
  level result there, and the WiMANS cut gives 0.50 on our scale. Two rooms are not easier than the same room
  (0.75 and 0.75).
- **Brescia's groups are tiny** (1-4 captures per count) and the people sit. No reading.

## What stays

- Counting stays where C3 left it: the level separates one from several only within a kind of activity and place.
  Neither form transfers to a new place.
- Question 5 (one against more than one; then 1 / 2 / 3+) keeps its earlier answer: not from our three
  boards without learning in the place.
