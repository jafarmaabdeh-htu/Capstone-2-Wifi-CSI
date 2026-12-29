# CSI-Bench homes E07 and E08: what they can score, and presence (2026-12-23, about 09:24)

**Exploratory.** Fixed before scoring in addendum 2 of the CSI-Bench adaptation note (987a71b).
- **Why so little can be scored:** both homes' samples are 5 s at 30 a second (150 points). Our fast statistic is
  therefore not computed. Question 2 with the rules unchanged, the one-or-two-rooms cut, C9 and the walking-cut fair
  test cannot run there.
- **Presence can run**, with the slow statistic only, as fixed for 30 a second.
- E07 is a two-bedroom, two-bathroom apartment on one floor, 1,250 sq ft. E08 is a two-floor house, 1,790 sq ft
  (paper, Table 8).

## E07 (235 of 236 drawn samples)

**The samples:** 60 empty, and 175 with one person walking in room 1, 2 or 3. There are no two-person samples.

**Scoring:**
- T1 is set from the first 40 % of the empty samples (24); the first 40 % of the walking samples are also left out.
- The rest is scored: 105 walking against 36 empty.
- Output: `phase1/analysis/2026-12-23_csibench_e07_presence_output.txt`.

| Rule | People found | False alarms | Balanced |
|---|---|---|---|
| T0, no set-up (slow statistic's z above 5) | 46 of 105 | 1 of 36 | 0.71 |
| T1, V1 from the empty set-up part (slow statistic, five spreads) | 1 of 105 | 0 of 36 | 0.50 |

**Why (descriptive, not a rule):** walking and empty separate well on the best link's slow statistic (AUC 0.91; single
links 0.72-0.79), but both lines sit in the wrong place.
- T0's cut of 5 sits just above the walkers' median z of 4.3.
- The empty set-up samples vary widely (robust spread 0.10 around 0.08). Five spreads put V1's line at 0.56, above most
  walkers, whose median is 0.28.
- This is the same pattern as the sleepers in E09: separable, but the fixed lines place themselves poorly.

## E08 (415 of 420 drawn samples; added about 10:02)

**The samples:** 60 empty; 178 with one person walking in room 1, 2 or 3; 177 with two people walking in two rooms.

**Scoring:**
- T1 is set from the first 40 % of the empty samples (24); the first 40 % of the one-person samples are also left out.
- The rest is scored: 284 samples with people walking against 36 empty.
- Output: `phase1/analysis/2026-12-23_csibench_e08_presence_output.txt`.

| Rule | People found | False alarms | Balanced |
|---|---|---|---|
| T0, no set-up (slow statistic's z above 5) | **244 of 284** | 4 of 36 | **0.87** |
| T1, V1 from the empty set-up part (slow statistic, five spreads) | 5 of 284 | 0 of 36 | 0.51 |

**Why (descriptive, not a rule):** walking and empty separate well on the best link's slow statistic (AUC 0.95; single
links 0.58-0.93).
- The walkers' median z is 6.1, so T0's cut of 5 catches most of them.
- V1's line (0.59) sits above the walkers' median (0.44). The empty set-up samples vary widely (robust spread 0.10
  around 0.09).

## Both homes

- **With the empty recording's five-spread line, both homes are blind to walkers (0.50-0.51).** Yet walkers and the
  empty home separate at AUC 0.91-0.95.
- So there are now four places where the separation is there but the line sits far too high: Brescia at 40 MHz, E09's
  sleepers, and E07's and E08's walkers.
- Without any set-up, the no-setup rule does better here: 0.71 and 0.87.
