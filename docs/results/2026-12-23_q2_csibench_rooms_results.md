# Question 2 at a new place: CSI-Bench's three-room homes (2026-12-23, about 06:24; home E01 first, the others as they land)

**Exploratory.** Rules fixed before scoring (aba3339, its addendum 5694bd2); script 5344151, committed before running.
Output: `phase1/analysis/2026-12-23_q2_csibench_rooms_e01_output.txt`. Window values:
`phase1/analysis/c_features/csibench_rooms_e01.json`.

**Data, home E01:**
- 592 of its 600 drawn samples, at 2.4 and 5 GHz, each holding three device links (smart plugs at 2.4 GHz, smart
  speakers at 5 GHz).
- One person walking in room 1, 2 or 3: 179 / 178 samples. Two people in two rooms: 118 / 118.
- 40 % of the one-person samples set the device-to-room assignment; the other 60 % are scored.

| E01 | (i) our untrained strongest-link rule | (ii) rule H's label-free ranks | (iii) a model trained in the home (ceiling, not our method) |
|---|---|---|---|
| 2.4 GHz, one person's room | **0.85** | 0.79 | 0.96 |
| 2.4 GHz, both rooms of two people | **0.98** | 0.81 | — |
| 5 GHz, one person's room | **0.84** | 0.84 | 0.89 |
| 5 GHz, both rooms of two people | 0.70 | **0.78** | — |

Chance is 0.33 for both tasks. The assignment set at set-up was the same in both bands: (2, 1, 0), the devices'
listed order reversed.

## Reading

- **The first public evidence for question 2 at a place our rule has never seen.** With one device per room and only
  the installer's knowledge of which device sits in which room (here read from a few labelled samples), our untrained
  strongest-link rule names a walker's room at 0.84-0.85 against chance 0.33. A model trained in that home reaches
  0.89-0.96.
- **Two walkers in two rooms:**
  - Both rooms come from the two strongest links in 0.70-0.98 of samples.
  - Our own house could not test this, since it had no two-person recordings.
  - S35's two-room attempts on built scenes stayed at 36-44 of 99.
- Walking only. CSI-Bench's room set has no resting person, so the room of a still person stays a house-only result
  (A2.2).
- **Not every home can serve:**
  - E03 and E06 label only one or two rooms;
  - E04, E07 and E08 have all three;
  - only E07 and E08 have empty samples, so they alone serve the walking-cut fair test and presence.
  - They are scored as they land.

## Where the devices sit, from the paper (read 2026-12-23, text of arXiv 2505.21866 v2)

**The paper does not say.**
- "Devices were positioned freely by users" (Sec. 3.4).
- No floor plan, device or router position, wall or door is given for any localisation home. Table 8 gives only each
  home's type and size: E01 is a 2,400 sq ft three-floor house, "multi-room".
- The data show only that each device's link is strongest when the person is in "its" room. That fits a device in or
  near that room, but does not tell inside from outside.
- **So 0.84-0.85 shows what our RULE does with one link per room. It does not show what our LAYOUT gives (boards
  outside the rooms, at closed doors).** Only our own second place can show that.

## Dated addition (2026-12-23, about 06:41, before computing): deciding one room or two by itself

**Why:**
- The rule as fixed has no cut for one against two rooms: it takes the two strongest links when told there are two
  people.
- To compare with S35 (on our built scenes no rule named both rooms: 36-44 of 99, with 18-31 % false second rooms for
  one walker), a deployed system must decide by itself.

**The rule:**
- "Two rooms" if the second-strongest link's fast statistic is at least r times the strongest's (negative values taken
  as 0).
- Then the two rooms are the two strongest links, with the assignment set at set-up as before.
- r is the one new free number. It is chosen on E01 only (both bands, all one- and two-walker samples outside the
  set-up part), by the balanced accuracy of "two rooms" against "one room", from {0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9}.
- It is then applied unchanged to E04, E07 and E08 (the homes with all three rooms) when they land.

**Reported, as in S35:**
- for one walker, the share called "two rooms" (false second rooms);
- for two walkers, the share called "two rooms" with both rooms right.

### Result on E01 (script d0470bc; output `phase1/analysis/2026-12-23_q2_one_or_two_rooms_e01_output.txt`)

r chosen on E01 = 0.3, the lowest value in the fixed grid.

| E01 | One walker called "two rooms" (false second room) | Two walkers called "two rooms" | ... with both rooms right | Balanced one / two |
|---|---|---|---|---|
| 2.4 GHz | 0.39 | 0.74 | **0.74** | 0.67 |
| 5 GHz | 0.42 | 0.60 | **0.37** | 0.59 |

**Set beside S35:**
- On scenes built from our own recordings, no rule named both rooms: 36-44 of 99, with 18-31 % false second rooms for
  one walker.
- Here, once the system must decide one room or two by itself, it names both rooms in 37-74 % of two-walker samples
  and calls a second room for 39-42 % of single walkers.
- The 0.70-0.98 above holds only when the system is told that two people are there.

So deciding "one or two rooms" from the links alone is weak in a real home too. A deployed system would need more than
the ranking of three links:
- a per-link "someone is in my room" line, from each room's own empty level, which this set does not give (E01 has no
  empty samples);
- or the one-against-several signal of question 5, which worked only on WiMANS's in-room 3x3 link.

r is scored unchanged on E04, E07 and E08 when they land.

## Home E04 (added 2026-12-23, about 07:54; rules and the cut unchanged from E01)

E04 is a 790 sq ft one-bedroom apartment on one floor (Table 8); E01 is a 2,400 sq ft three-floor house. 590 of E04's
600 drawn samples are in. Outputs: `..._q2_csibench_rooms_e01_e04_output.txt`, `..._q2_one_or_two_rooms_e04_output.txt`.

| E04 | (i) our strongest-link rule | (ii) rule H | (iii) trained in the home (ceiling) |
|---|---|---|---|
| one person's room, 2.4 / 5 GHz | **0.46 / 0.58** | 0.55 / 0.62 | 0.96 / 0.94 |
| both rooms of two, when told there are two | 0.86 / 0.37 | 0.79 / 0.62 | — |

**One or two rooms decided by itself (r = 0.3 from E01):**
- a single walker given a false second room: 0.80 / 0.56;
- two walkers with both rooms right: 0.82 / 0.27.

E03 labels only one room for one person, so its line in the output is no room test. It is left out, as the note said.

**Reading:**
- **Our rule carries in the large house (E01: 0.84-0.85) but only partly in the small apartment (E04: 0.46-0.58).**
  A model trained in each home reaches 0.94-0.96 in both.
- In a small flat with rooms side by side, the strongest link is often not the person's room's own device. Placement
  and distance decide again.
- Deciding one room or two by itself stays weak: false second rooms 0.56-0.80.
- Mean of the two homes with three rooms (E01, E04), one person's room:
  - our rule 0.68;
  - rule H 0.70;
  - trained 0.94;
  - chance 0.33.

## The slow-statistic reading, for homes E07 and E08 (added 2026-12-23, about 09:33)

**Every number in this section is "not the registered rule; a slow-statistic reading fixed on 23 December before
scoring".**

**Why it was needed:**
- E07 and E08 record 30 a second. So the registered rule, the strongest fast statistic, cannot be computed there
  (addendum 2 of the CSI-Bench adaptation note, 987a71b).
- So there is a reading on the slow statistic, with two conditions, fixed in addendum 3 (9f3e537):
  - it is scored first where the registered rule also exists;
  - every number is labelled.

### First, where both exist (the same samples; output `..._q2_slow_reading_e01_e04_house_output.txt`, 6e95988)

| Place | Registered rule (strongest fast) | Strongest slow link | Rule H on slow | Ceiling: fast, slow, projection (registered) / slow and projection |
|---|---|---|---|---|
| Our house, every walking 10 s window of rooms A-C (286) | **0.87** | 0.69 | — | — |
| E01, 2.4 / 5 GHz | **0.85 / 0.84** | 0.36 / 0.33 | 0.28 / 0.12 | 0.96 / 0.89; 0.77 / 0.69 |
| E04, 2.4 / 5 GHz | **0.46 / 0.58** | 0.59 / 0.26 | 0.59 / 0.42 | 0.96 / 0.94; 0.88 / 0.85 |
| E01, thinned to 30 a second | — | 0.35 / 0.50 | 0.31 / 0.45 | —; 0.77 / 0.66 |
| E04, thinned to 30 a second | — | 0.60 / 0.36 | 0.58 / 0.26 | —; 0.92 / 0.81 |

- The registered numbers reproduce the committed ones.
- Our house gives 0.87 when each window is counted once; C9's 0.88 counted windows once per set-up session.

**The read, as written:** the slow reading is lower by more than 0.05 in all three places (our house by 0.18, E01 by
0.50, E04 by 0.10, each the mean over its bands). **So it is clearly worse, and E07's and E08's numbers below are a
floor, not an estimate.**

### E07 (output `..._q2_slow_reading_e07_output.txt`)

| Home | Strongest slow link | Rule H on slow | Ceiling on slow and projection |
|---|---|---|---|
| E07, a two-bedroom flat, 5 GHz at 30 a second (105 walkers scored; no two-person samples) | **0.85** | 0.80 | 0.95 |

**Reading:**
- In E07 the strongest slow link names a walker's room at 0.85 (chance 0.33).
- That is a floor, not an estimate. The slow reading was clearly worse than the registered rule wherever both could be
  scored, and in E01 it was near chance.
- A model trained in the home on the slow statistics reaches 0.95.

### E08 (added about 10:02; output `..._q2_slow_reading_e08_output.txt`)

| Home | Strongest slow link | Rule H on slow | Ceiling on slow and projection |
|---|---|---|---|
| E08, a two-floor house, 5 GHz at 30 a second (107 one-walker samples scored; 177 two-walker samples) | **0.70**; both rooms of two 0.52 | 0.73; both rooms of two 0.71 | 0.84 |

**Reading:**
- In E08 the slow reading names a single walker's room at 0.70-0.73 (chance 0.33).
- It names both rooms of two walkers at 0.52-0.71, when told there are two.
- These are floors, not estimates. Trained on the slow statistics in the home: 0.84.

**E07 and E08 together, by the slow reading:** one walker's room 0.85 and 0.70 (rule H 0.80 and 0.73), all floors.
