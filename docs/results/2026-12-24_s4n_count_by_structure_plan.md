# Study plan: counting people from the number of separate movements, not their strength (2026-12-24, fixed before any number is computed)

**Exploratory.** Question 5: one person against more than one, and then 1 / 2 / 3+.

**Why it might work where the level failed.** C3 counted from the level (balanced about 0.69 in the WiMANS classroom at
5 GHz, 0.57-0.60 at 2.4 GHz, 0.34-0.50 for Brescia's sitters, 0.69 on our built scenes; not proposed).
- One walker changes the channel along one family of paths, so the fast fluctuation across subcarriers is close to rank
  one: S5's one-path share was about 0.99 for a walker.
- Two or more people moving independently should need more components.
- This measures structure, so it should depend less on how strongly each person moves.

## Measures (per window and link, fixed now)

- **Windows:** 3 s, the WiMANS sample length.
  - Each subcarrier's amplitude is scaled per packet (the readers' committed scaling: `scale1`; for our recordings,
    per field), then its mean and linear trend over the window are removed, giving F.
  - From F, the lag-1 covariance across subcarriers is taken. White noise has none at lag 1.
  - It is made symmetric, and the absolute values of its eigenvalues are sorted, λ1 ≥ λ2 ≥ ....
- **Three measures:**
  - (i) the first component's share, λ1 / Σλ;
  - (ii) the effective rank, exp(-Σ p log p) with p = λ / Σλ;
  - (iii) the number of components above the place's empty level. That level is the 95th percentile of λ1 over the
    place's nobody-home windows on that link (from the same place's empty recordings, as our V1 rule uses its
    baseline).
- **Two ways over links:**
  - "per link": the median of the measure over the links;
  - "joint": the same measures on the subcarriers of all links side by side, where a set has several links (WiMANS 3 x 3
    antenna pairs; our house's three boards).
- Per recording, where a recording has several windows (WiCount, Brescia, our built scenes), the median over its
  windows.

## Data

- **WiMANS:** all three rooms (classroom, meeting room, empty room), 2.4 and 5 GHz, 0-5 people. Thinned to about 100
  packets a second, as in the committed reader.
- **WiCount:** 15 recordings (0, 1, 2, 3 people moving), 3 s windows from 5 to 55 s.
- **Brescia's count set:** people sitting, 3 s windows, the committed reader's windows.
- **Our house: S34's construction, unchanged** (aligned complex packets, H_X + H_Y - H_rest, sessions of 20 and 21
  December), with 3 s windows from its 50 s windows:
  - the one-person control (a walker plus a nobody-home window) against two walkers in the same room and in two rooms;
  - S34's noise reference (two nobody-home windows) as the empty level.

## Design (fixed now)

- **Cuts are chosen on the WiMANS classroom at 5 GHz** (where C3's factor was chosen) and **scored on the other five
  WiMANS room-and-band cases, WiCount, Brescia and our built scenes.**
  - **(Q5a) one against more than one:** for each of the six measure-and-way choices, the cut with the highest
    balanced accuracy on the classroom. Scored as balanced accuracy and AUC.
  - **(Q5b) 1 / 2 / 3+:** two cuts on the measure that does best in Q5a, chosen for the highest mean recall over the
    three classes on the classroom. Scored as the three recalls and their mean (chance 0.33).
- Only windows with at least one person enter Q5a and Q5b. Where several, the person count comes from the dataset's
  label.
- **By activity in WiMANS:** reported as well:
  - "all moving": several people, all walking, against one person walking;
  - "all still": several, all still, against one still. The measure should fail on still people.
- **Worth proposing:** balanced accuracy for Q5a at least 0.75 on every WiMANS room-and-band case it was not chosen on,
  and better than C3's level result in the same places. Otherwise "no".

## Predictions (before looking)

- **Q5a within WiMANS** (people moving): AUC 0.70-0.85. Transfer to the other rooms is lower (balanced 0.60-0.75).
  Still people give no signal.
- **Q5b:** mean recall 0.40-0.55 (chance 0.33).
- **WiCount** (moving): similar to WiMANS's moving cases.
- **Brescia** (sitting): about 0.5.
- **Our built scenes:** two walkers against one walker plus empty, AUC 0.65-0.80. Two rooms higher than the same room,
  since the paths differ more.
- **The joint way over links:** better than the per-link median, where links see different paths.

**Script:** `phase1/analysis/2026-12-24_s4n_count_by_structure.py`, written after this plan.
