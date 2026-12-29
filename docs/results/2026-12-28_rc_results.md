# RC, the session of 28 December 2026 ("Session 6"): the registered blind result, recorded in part

**What this is.** The second Room A session on yellow alone. It was registered on 27 December, before the list existed on
the Mac and before any recording:
- the registration: 432985f;
- amendment 1: befd0f8;
- the note of 27 December, 23:50: 9646562 and 4c777db;
- the list: d22cc5a;
- the cards: 839786e.

Everything that decides an answer was fixed then. The scorer read only the blind export.

**The chain:**
- the session files: f788597;
- stage 1: 73cafd3;
- stage 2: a8d75d1;
- the join: the commit of this note, with `2026-12-28_rc_join_output.txt` and the key
  `2026-12-28_rc_key.json`.

The descriptive tables after the join are in `2026-12-28_rc_tables_output.txt`.

## The session

- **When:** 28 December, 05:37-06:56.
- **Recorded:**
  - main 2 (10 min, house empty);
  - SW_A (set-up walk, 2 min);
  - BT_01 to BT_14, each 120 s, each stopped by itself.
- **Packet loss:** yellow's loss was 0.0-0.2 % on every recording. TX1 and TX2 stayed off, as planned.
- **Rounds:** 1 and 2 are complete. Rounds 3 and 4 and the end block were not recorded, because the tester had to leave.
- **The counting rule:** two complete rounds gives the registered case "two or more complete rounds". So the endpoints
  stand as registered:
  - FIXED, M27, M27-z, EDGE and BREATH on the 14 counted trials;
  - ONE-ROUND and M27+R1 on round 2's 7 trials.
- **Amendment 1** does not apply: round 1 holds all five classes.

## Endpoints (exact 95 % intervals)

| Method | Five classes | Empty or not | Empty | Walking | Standing | Sitting | Lying |
|---|---|---|---|---|---|---|---|
| FIXED (14) | 11/14 (0.49-0.95) | 13/14 (0.66-1.00) | 2/2 | 6/6 | 2/2 | 1/2 | 0/2 |
| M27 (14) | 10/14 (0.42-0.92) | 14/14 (0.77-1.00) | 2/2 | 6/6 | 0/2 | 0/2 | 2/2 |
| M27-z (14) | 7/14 (0.23-0.77) | 10/14 (0.42-0.92) | 2/2 | 5/6 | 0/2 | 0/2 | 0/2 |
| ONE-ROUND (round 2, 7) | 7/7 (0.59-1.00) | 7/7 (0.59-1.00) | 1/1 | 3/3 | 1/1 | 1/1 | 1/1 |
| M27+R1 (round 2, 7) | 6/7 (0.42-1.00) | 7/7 (0.59-1.00) | 1/1 | 3/3 | 1/1 | 0/1 | 1/1 |

**Distance, on the 6 walking trials:**
- The spectral edge (frozen cuts 5.96 and 22.70 Hz): three classes 5/6 (0.36-1.00); far against near 6/6 (0.54-1.00).
- The registered fast-level rule: three classes 4/6 (0.22-0.96); far against near 6/6 (0.54-1.00).

**Breathing:**
- Lying called breathing: 2/2 (0.16-1.00).
- Nobody-home called not breathing: 2/2 (0.16-1.00).
- Descriptive: sitting 2/2 and standing 1/2 were also called breathing. A still person breathes too.

## Where the answers went wrong (descriptive, from the truth-by-answer tables)

- **FIXED:**
  - sitting #9 was called empty;
  - lying #5 and #13 were called sitting (the rules have no lying answer).
- **M27:**
  - standing #1 and #8 were called sitting;
  - sitting #3 and #9 were called lying;
  - empty, walking and lying were all right.
  - So each still posture moved one step "down": standing to sitting, sitting to lying.
- **M27-z:**
  - sitting and lying were called empty (four trials);
  - walking #11 was called lying;
  - standing was called sitting.
- **ONE-ROUND:** all 7 right.
- **M27+R1:** sitting #9 was called lying.
- **The spectral edge:**
  - A1 #7 (7.03 Hz) was called close;
  - A1 #10 (5.47 Hz) was called very close;
  - A2 and A3 were right.
- **The fast-level rule:** it called both A1 walks close.
- **The breathing criterion:**
  - The lying trials gave strongest rates of 13.25-15.25 per minute (#5) and 11.75-13.75 per minute (#13).
  - Both nobody-home trials stayed below the S1 line (S1 3.07-3.72 against 5.59).

## The registered predictions beside the results

The predictions were written for 21 trials. The registration says the rates hold for any number of rounds, so they are
compared as rates.

| Prediction | Rate predicted | Result | |
|---|---|---|---|
| Coordinator: fixed rules 13-15 of 21 | 62-71 % | 11/14, 79 % | above |
| Coordinator: M27 12-17 of 21 | 57-81 % | 10/14, 71 % | inside |
| Coordinator: one round in place 12-14 of 14 | 86-100 % | 7/7 | inside |
| Coordinator: spectral edge three classes 7-9 of 9 | 78-100 % | 5/6, 83 % | inside |
| Coordinator: lying found 2-3 of 3 | 67-100 % | 2/2 | inside |
| Mine: FIXED 14 of 21; sitting and lying 0 | 67 % | 11/14, 79 %; sitting 1/2 | above |
| Mine: M27 13-18 of 21; sitting against standing the risk | 62-86 % | 10/14, 71 %; that risk came true | inside |
| Mine: M27-z 11-16 of 21 | 52-76 % | 7/14, 50 % | just below |
| Mine: ONE-ROUND 12-14 of 14 | 86-100 % | 7/7 | inside |
| Mine: M27+R1 12-14 of 14 | 86-100 % | 6/7, 86 % | inside |
| Mine: EDGE three classes 7-9 of 9; far against near 9 of 9 | 78-100 %; 100 % | 5/6; 6/6 | inside |
| Mine: the fast-level rule three classes 5-7 of 9; far against near 9 of 9 | 56-78 %; 100 % | 4/6, 67 %; 6/6 | inside |
| Mine: BREATH lying 2-3 of 3; false alarms on nobody-home 0 of 3 | 67-100 %; 0 | 2/2; 0/2 | inside |

## Deviations and the tester's statement

These are listed beside the endpoints. They change no rule, and no trial was dropped: the scoring window starts 30 s
into each take.
- **Start delays:** person trials were registered with a 30 s delay.
  - BT_01, 03, 04, 06, 07, 08, 09 and 13 had 20 s.
  - BT_10 and BT_14 had 10 s.
  - Only BT_05 and BT_11 had 30 s.
  - Four 30 s starts were cancelled within 2 s and restarted with the shorter delay (before BT_03, 04, 06 and 10).
  - The nobody-home trials had the registered 90 s.
- Rounds 3 and 4 were not recorded, and there is no end block.
- The page was left open after the last card. Pink was unplugged at 07:20:24, and the page was ended at 13:01:22
  through its Ctrl C path.
- **The tester's statement** (28 December, 13:00): nobody else was in the
  building, and no trial was disturbed or done differently from its card.

## Plain reading

The posture model of 27 December still found nobody home, walking and lying on a new day, with nothing retrained. It
moved standing to sitting and sitting to lying.

Seven trials of training on the day (round 1) put all seven later trials right. That is the registered ONE-ROUND
endpoint, 7/7. With 7 trials, its interval is still 0.59-1.00.

Far against near held on every walk. The spectral edge also told very close from close on one of the two A1 walks.

These are 14 trials. One error moves the five-class rate by 7 points.
