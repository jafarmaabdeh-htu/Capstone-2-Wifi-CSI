# First blind tests (2026-12-20, Home, Down Stairs)

Session `phase1/data/2026-12-20_222340_session.*`: a 5 min empty-house baseline at 22:25, then 15 blind tests of
1 min (20 s start delay, auto-stop), the user alone, doors closed, the room model trained the night before
(D-034, 8 walks of the 02:07 session) and the autocorrelation motion detector (D-032, Balanced).
Full report below (made by `tools/metrics.py`; CSV next to it).

## Reading

- **Rooms: 12 of 12 right** (3 each: Hallway, Room A, Room B, Room C). Exact 95 % interval 73.5 to 100 %;
  guessing among 4 places would give 12 of 12 once in 17 million. With the 3 empty-house tests: 13 of 15
  (87 %, interval 59.5 to 98.3 %, chance 20 %).
- **Room A is still the weakest**, as in the honest check (Room A recall 63 %): right in all three tests, but
  only 65 to 79 % of its named time said Room A (the rest Hallway and Room B). Hallway, B and C were named
  94 to 100 % of their named time.
- **Not the walk to the room:** replaying the tests through the page code without their first and last 10 s
  gives the same 12 answers (Room A shares 79 / 65 / 76 % become 86 / 65 / 86 %). No test looks mislabelled.
- **Motion seen** (share of each test with a room named): Hallway 89 to 96 %, Room A 96 %, Room B 89 to 95 %,
  Room C 86 / 96 / **47 %** (Room C stays the hardest to see).
- **Empty house: 1 of 3 clean** (23:15: nothing named). The two others (22:56, 22:58) named a room for 9 and 13 %
  of the minute (short bursts all through the minute, not at the edges), during an external disturbance: from
  22:49 to 23:02 the RX lost up to 50 packets/s (normally under 1), mostly from orange and white, with no other
  Wi-Fi frames on channel 6, so most likely non-Wi-Fi 2.4 GHz interference (a microwave oven, for example). It
  cleared by itself at 23:03; the 23:15 test was clean. So the detector false-alarms under heavy interference;
  in clean conditions none were seen (1 min tonight, 5 min last night): too little to state a rate.
- **Baseline** fine (5 min, no checks raised; thresholds 0.084 to 0.10; autocorrelation thresholds 0.071 on
  Balanced).

## Next

- Flag or ignore moments with heavy packet loss (over about 10 %) instead of naming a room.
- More empty-house and still-person tests (minutes, not one), for a false-alarm rate.
- Cross-environment (D-035): the same protocol at a second site; there the room model must be taught again
  (its rooms are this site's), the motion detector should transfer.

# Metrics: 2026-12-20_222340_session

Site: **home-downstairs**; room model trained at home-downstairs

### Blind tests one by one

| # | Time | Truth | Page said | Share of named time | Named (moving) | Checks |
|---|---|---|---|---|---|---|
| 2 | 22:37:05 | Room B | Room B | 99 % | 92 % |  |
| 3 | 22:39:35 | Hallway | Hallway | 100 % | 92 % |  |
| 4 | 22:42:08 | Room C | Room C | 98 % | 86 % |  |
| 5 | 22:44:43 | Room A | Room A | 79 % | 96 % |  |
| 6 | 22:47:17 | Room C | Room C | 94 % | 96 % |  |
| 7 | 22:51:29 | Room B | Room B | 96 % | 89 % |  |
| 8 | 22:53:41 | Hallway | Hallway | 100 % | 96 % | TX1 lost 8 % of packets |
| 9 | 22:56:07 | Empty | Room C | 100 % | 9 % | TX1 77/s, expected 100; TX1 lost 23 % of packets; TX2 lost 7 % of packets |
| 10 | 22:58:31 | Empty | Room B | 100 % | 13 % | TX1 lost 14 % of packets; TX2 lost 18 % of packets |
| 11 | 23:02:43 | Room A | Room A | 65 % | 96 % | TX2 lost 7 % of packets |
| 12 | 23:06:08 | Room B | Room B | 100 % | 95 % |  |
| 13 | 23:08:55 | Room A | Room A | 76 % | 96 % |  |
| 14 | 23:10:39 | Hallway | Hallway | 97 % | 89 % |  |
| 15 | 23:13:02 | Room C | Room C | 100 % | 47 % |  |
| 16 | 23:15:25 | Empty | nothing (Empty) | – | 0 % |  |

### Blind tests, one answer per test

15 tests: accuracy **87 %**, balanced accuracy 87 %, macro-F1 **0.84** (chance about 20 %).

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| Empty | 100 % | 33 % | 0.50 | 3 |
| Hallway | 100 % | 100 % | 1.00 | 3 |
| Room A | 100 % | 100 % | 1.00 | 3 |
| Room B | 75 % | 100 % | 0.86 | 3 |
| Room C | 75 % | 100 % | 0.86 | 3 |

Confusion (rows: truth, columns: what the page said):

| truth \ said | Empty | Hallway | Room A | Room B | Room C |
|---|---|---|---|---|---|
| Empty | 1 | 0 | 0 | 1 | 1 |
| Hallway | 0 | 3 | 0 | 0 | 0 |
| Room A | 0 | 0 | 3 | 0 | 0 |
| Room B | 0 | 0 | 0 | 3 | 0 |
| Room C | 0 | 0 | 0 | 0 | 3 |

### Blind tests, every page update while a place was named

3280 updates: accuracy **90 %**, balanced accuracy 74 %, macro-F1 **0.73** (chance about 20 %).

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| Empty | – | 0 % | 0.00 | 68 |
| Hallway | 86 % | 99 % | 0.92 | 832 |
| Room A | 100 % | 73 % | 0.85 | 863 |
| Room B | 82 % | 99 % | 0.90 | 831 |
| Room C | 96 % | 97 % | 0.96 | 686 |

Confusion (rows: truth, columns: what the page said):

| truth \ said | Empty | Hallway | Room A | Room B | Room C |
|---|---|---|---|---|---|
| Empty | 0 | 0 | 0 | 40 | 28 |
| Hallway | 0 | 825 | 0 | 7 | 0 |
| Room A | 0 | 113 | 632 | 118 | 0 |
| Room B | 0 | 12 | 0 | 819 | 0 |
| Room C | 0 | 9 | 0 | 12 | 665 |

### Room model, honest check (leave one segment out), every 0.5 s

2810 steps: accuracy **87 %**, balanced accuracy 88 %, macro-F1 **0.87** (chance about 25 %).

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| Hallway | 99 % | 100 % | 1.00 | 694 |
| Room A | 86 % | 63 % | 0.73 | 714 |
| Room B | 70 % | 89 % | 0.78 | 704 |
| Room C | 100 % | 98 % | 0.99 | 698 |

Confusion (rows: truth, columns: what the page said):

| truth \ said | Hallway | Room A | Room B | Room C |
|---|---|---|---|---|
| Hallway | 693 | 0 | 1 | 0 |
| Room A | 0 | 448 | 266 | 0 |
| Room B | 5 | 69 | 630 | 0 |
| Room C | 0 | 3 | 8 | 687 |

### Room model, honest check, one answer per walk (majority)

8 walks: accuracy **88 %**, balanced accuracy 88 %, macro-F1 **0.87** (chance about 25 %).

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| Hallway | 100 % | 100 % | 1.00 | 2 |
| Room A | 100 % | 50 % | 0.67 | 2 |
| Room B | 67 % | 100 % | 0.80 | 2 |
| Room C | 100 % | 100 % | 1.00 | 2 |

Confusion (rows: truth, columns: what the page said):

| truth \ said | Hallway | Room A | Room B | Room C |
|---|---|---|---|---|
| Hallway | 2 | 0 | 0 | 0 |
| Room A | 0 | 1 | 1 | 0 |
| Room B | 0 | 0 | 2 | 0 |
| Room C | 0 | 0 | 0 | 2 |
