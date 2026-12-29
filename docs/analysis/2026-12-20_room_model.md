# Why the room model said 37 %, and a drift-free one (2026-12-20)

**Data:** session `phase1/data/2026-12-20_020702_session.*`: baseline #2 (02:27, 5 min, house empty), then
walking 3 min in each place, twice: round 1 Room A 02:38, Room B 02:42, Room C 02:47, Hallway 02:52;
round 2 Hallway 03:02, Room C 03:06, Room A 03:11, Room B 03:16. The user alone, doors closed, auto-stop.

## 1. What went wrong

After round 1 the page reported 100 % (a split inside each walk: optimistic). After round 2 the honest
check (each walk predicted by a model trained without it) gave **37 %**, chance being 25 %: Hallway 98 %,
Room C 50 %, **Room A 0 % (called Room B), Room B 0 % (called Room A)**. Each held-out walk looked like the
walk recorded a few minutes next to it (A 02:38 with B 02:42; A 03:11 with B 03:16): the model was telling
the times apart, not the rooms.

For each of the 63 features: the spread between rooms divided by the spread between two walks in the same
room. Signal shape and RSSI against the baseline (30 features): median 0.48, worst 0.01 to 0.05 (yellow's
and white's profile bands). They drift with time more than they change with the room; alone they score
17.5 %, below chance. Motion features (33): median 1.7; alone 56 %. Best by far: each link's slow variation
(16 to 22).

## 2. Search (numpy only; no packages installed)

11 feature families (the page's motion features; slow variation; autocorrelation at lags 1 to 25 packets
and per band; motion spectrum in 0.2 to 50 Hz bands, relative and absolute; spread per band; "which link
moves most"; 2 s and 5 s windows; combinations) x smoothing 0.5 / 5 / 10 s x shrunk LDA, logistic
regression, nearest centroid, 25-NN = 132 configurations, all with leave-one-walk-out.

| Model | Honest (leave one walk out) | 30 s votes | Round 1 -> 2 | Round 2 -> 1 |
|---|---|---|---|---|
| Page before (63 features, LDA) | 37 % | | | |
| Page motion features only (33) | 56 % | | | |
| **Slow variation per link (3), 5 s mean, LDA** | **88 %** (Hallway 99, A 63, B 90, C 99) | 86 % | 90 % | 78 % |
| Same, nearest centroid | 88 % | 86 % | 88 % | 79 % |
| Autocorrelation per band, 5 s (24), LDA | 79 to 81 % (Room B 50) | 84 % | | |

**Label-shuffle check:** the chosen pipeline on all 105 ways to split the 8 walks into 4 pairs. The true
rooms score highest (87.6 %); next best 64.7 %, median 23 %. The room structure is real (1 in 105), not a
lucky grouping. Still: 132 variants tried on 8 walks of one person on one night. Blind tests decide.

**The page's own code** (`page_round_test.py`): Train on all walks: 88 % honest. A model trained on round 1
only, replayed live over round 2: while motion was seen it named Room A 100 %, Hallway 97 %, Room B 63 %
(Room A 32 %), Room C correctly but motion was seen only 20 % of that walk.

## 3. Why it works, and its limits

Slow variation (the spread of 0.5 s block means over 5 s) measures how much each link's channel is
reshaped by the moving body, relative to that link's own still level. Each place reaches each link with a
different strength: the Hallway is strong on all three, Room C weak on all three, Room A and Room B differ in
how yellow compares with white. It needs no absolute signal shape, so it does not drift with time, and it
survives a new baseline. Limits: it measures strength, so a slow or small movement anywhere can look like
Room C; Room A and B are separated only by a modest yellow / white contrast; untested with still people,
two people, or another person.

## 4. Which links see which rooms (placement, D-033: boards stay outside)

Reaction per walk (median spread / still), orange / white / yellow: Room A 0.8-1.0 / 1.2-1.5 / 1.3-1.9;
Room B 0.7-0.9 / 1.0-2.5 / 1.1-1.7; Room C 0.7-0.9 / 0.7 / 1.6-1.7; Hallway 1.2-1.5 / 1.1-1.5 / 2.0-2.8.
Yellow reacts most everywhere; **orange (Room C's door) does not see Room C at all**, which is why Room C
is the hardest place (motion seen 18 to 56 % of its walks). White saw Room B clearly in round 2 only.
Candidate changes, one at a time, each followed by a new baseline and one walk in Room C and one elsewhere:
orange right against Room C's door on the hallway side, at about 1 m, antenna vertical; pink further from
where the operator sits (a 2-3 m USB cable); keep 3 m between boards (D-024). Ask the user: each board's
distance from its door and height, which side of the door it stands, the distance between boards and from
each to pink, where the Mac and the operator are, which way each door opens, and any metal near a board.
