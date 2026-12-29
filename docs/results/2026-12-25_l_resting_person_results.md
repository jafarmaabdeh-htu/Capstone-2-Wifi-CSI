# L: finding a resting person and telling sitting from lying (results, 2026-12-25 about 04:58)

**Exploratory.**

**Why:** sitting and lying were still not detected reliably. The work has points 0 and L1-L7, then A-D and E-G.

**Plan:** `docs/results/2026-12-25_l_resting_person_plan.md` (71c8d1c; addenda af8695f and 9da6ecd), each part
committed before any of its numbers.

**Code and outputs:**
- Code: `phase1/analysis/2026-12-25_l_resting.py` (87eba0f), `..._l3x_aftermath.py` (f143c2c) and `..._lefg.py`
  (ed810bd).
- Outputs: `phase1/analysis/2026-12-25_l*_output.txt`.

Post hoc checks are named as such. Only recordings and public sets already on disk were used. Nothing was flashed,
merged, installed or pushed, and no registered reading changes.

## In short

| Question | Answer from the data we hold |
|---|---|
| A sitting person, found? | **Yes, in about 1-2 minutes.** Lines set on other nights put natural sitting above every empty window in 6 of 6 recordings (projection, 100 s). There was no false alarm in the night's own empty windows (L5). Against 24 December's truly empty minutes: 6 of 6 (L4). On the long-average z: 5 of 6 on orange (A). |
| A still, naturally lying person, found? | **No, in the present layout.** 0 of 6 against the truly empty line, 2-10 dB short or at the floor (L4). The long-average z sits near 0 (orange's mean +0.2, 0 of 6 above every empty stretch; A). No small movement in 12 minutes (L5). The breathing detector finds nothing (AUC 0.64, L2), although it works on a public set (3DO, AUC 0.96) and 21 December's noise would have shown even half of the peak seen on 24 December (E). The geometry says why: no present board has a mirror point on a lying trunk (L7). |
| A lying person who moves now and then? | **Found: each movement, and the person stays visible for at least the 20 s after it.** Each small movement shows (0.89, S9). Between movements every 20 s, the slow band does not return to the empty level before the next cue (no decay within 16-19 s; L3), and the 28 s before the first cue, ending about 35-40 s after the person lay down, are above every empty window of that length on orange (L3 d). How long the after-signal lasts beyond 20 s is not measured. With movements every 20 s, a watching time of 40-60 s on orange finds the person with no false alarm in 15 minutes of truly empty house (D). Orange carries one breathing-band rhythm at 13-17 per minute, seen in independent halves of the band (F). This is the aftermath of moving, not a person simply being there: natural lying sits at z about 0, against +4 when cued (A); the after-signal grows with the kind of movement (B); orange's own state gives z +0.2 when the house is empty (C). |
| Sitting against lying? | **Partly, two leads.** (1) Visibility: a natural sitter is seen and a natural lyer is not (6 of 6 against 0 of 6, once someone is known to be there). (2) In Room B, which board answers a movement, with its size: 27-28 of 36 movements (0.75-0.78). That one is post hoc, from one night and one room (L6). |
| What would find a still lying person? | The approved Room B test puts the trunk in the line's first Fresnel zone, 51-82 % of its length (L7): blocking, not mirroring. Dated predictions were written in plan T before any recording (f02f9fd; about 04:36). The two readings of tonight are fixed for B-8, D_lie and DX_lie (a25f172; about 04:56). |

## Point by point

### L0. The geometry the models use

Table: `phase1/analysis/2026-12-25_l0_geometry.txt` (df7cfd9). Every number is tagged measured, drawn, assumed or
fitted.
- **Measured:** the floor marks' distances, the beds' height (0.70 m, noted on 22 December), the ceiling,
  the walls' material.
- **Drawn:** every position.
- **Assumed:** every antenna height (1.0 m in all forecasts; S16 fits 1.9-2.05 m).

### L1. Inventory

- **21 December:** 6 natural sittings and 6 natural lyings, 2 minutes each, 2 per room, 22:48-00:18.
  - The Mac's Wi-Fi was on for all twelve; it went off at 00:28 (D-039).
- **24 December:** PM_sit and PM_lie in Room B, 7 minutes each, a cued movement every 20 s.
  - Wi-Fi and Bluetooth off.
  - Each has 257 s outside the cut-outs (-1..+8 s around each cue).
- **Still time outside the saved steps:** 0-14 s before and 2-11 s after each step.
- **Totals:** natural sitting 12.0 min, natural lying 12.0 min, cued 14.0 min (8.6 of it between movements).

### L3. Between the movements (24 December, Room B)

- **Fast statistic (2 s):** back inside the empty band 6-9 s after a cue.
- **The projection's slow statistic (6 s):** it never returns to the empty level by +16 s, sitting or lying, on any
  board. The level 13-19 s after a cue (just before the next) is the same. It is a plateau.
- **The 18-gap mean (+8..+19 s)** against 168 gated null gaps, projection:

  | Board | Sitting | Lying |
  |---|---|---|
  | Orange | +9.4 SD | +8.6 SD |
  | White | +7.5 SD | +5.4 SD |
  | Yellow | +5.6 SD | +3.2 SD |

  - Against each gap's own shuffles (independent of door state), orange's mean z is +4.1 sitting and +4.0 lying.

### L4. Truly empty nulls

- **Lines from 24 December's truly empty minutes:**
  - Natural sitting: 6 of 6 above (projection, any board).
  - Natural lying: 0 of 6, 2.3-9.8 dB short, half of them at the floor.
- **Post hoc:** the order is truly empty < 21 December lying < 21 December "empty" (the user awake upstairs).
  - The old empties against truly empty: AUC 0.72.
  - Lying against the old empties: 0.37.
  - On 22 December lying read lower than "nobody home" because nobody home was not empty.

### L2. A breathing detector, known answer first

- **Public sets:**
  - 3DO lying against empty: S1 AUC 0.958 (p 0.0005).
  - CSI-Bench E09 asleep against empty: 0.765, pooled over devices.
- **21 December (natural):** standing 1.00, sitting 0.72, lying 0.64.
- **24 December PM, gated:** orange 0.94 sitting, 0.91 lying.
- **Post hoc:** it is not the 20 s cue comb. Orange's maxima sit mostly at 0.21-0.28 Hz.

### L5. Sitting, one number

| Window | 21 December natural sittings (projection; lines from 20 and 24 December) | False alarms in the night's own empty windows |
|---|---|---|
| 30 s | 7/18 windows (4/6 recordings) | 0/24 |
| 60 s | 5/6 | 0/12 |
| 100 s | **6/6** (plain 5/6, CM2 5/6) | 0/6 (95 % bound 16.5 per hour: little empty time) |

Natural rate (21 December): sitting gives 0.18-0.29 windows per minute above the one-per-hour line; lying gives 0 in 12
minutes.

### L6. Which board answers (24 December, Room B; post hoc)

- **Orange minus white:** +1.9 dB sitting, +5.4 dB lying. White loses the lying movements.
- **Leave one cue out:** the two cues together get **27-28/36 (0.75-0.78)**.
- **Strength:** one occasion per posture, so a lead at most.

### L7. Mirror points on a lying body

- **Present layout:** no board has a mirror point on the lying trunk, for any bed variant or body line (mismatch
  0.8-1.9).
- **The Room B test:** the trunk lies in the line's first Fresnel zone, 51-82 % of its length.

### The coordinator's physics, checked (`2026-12-25_l_checks_output.txt`)

- **Mirror points:** in block D with pink at the foot end, white has one at x = -0.70 / -0.81 m. This agrees with the
  coordinator.
- **Walls:** white's direct path and its echo pass the same walls in block D and in the Room B test.
- **One knife edge:** the level drops 8-10 dB against the empty bed (the coordinator: 12 dB). The ripple is 6-10 dB
  smaller than in the coordinator's Kirchhoff sum.
- **S14's fine level in empty recordings:** white 0.15-0.16 dB per 4 Hz block.

### A-D (added after L3; addendum af8695f)

- **A. The long-average z on 21 December's uncued steps** (ten 11 s windows, J1b-z, projection):
  - Orange, natural lying: +0.92, -0.07, -0.07, +0.28, +0.57, -0.27. That is 0/6 above every empty stretch and 2/6
    above every truly empty one.
  - Orange, natural sitting: +0.15 to +4.58, 5/6 above both.
  - Cued lying was +4.0.
- **B. Aftermath inside 24 December:**
  - The late z does not follow the measured size of the cue's response (Spearman -0.31 to +0.38).
  - It does follow the movement's kind for lying (p 0.001-0.011): half turn +6.3 and scratch face +4.3 against turn
    head and shift shoulders +1.2, on orange.
- **C. PM_E as the null**, with orange in the same state (-73 dBm): z +0.24 against PM_sit +4.12 and PM_lie +3.79.
- **D. Time to find**, contiguous stretches against 15 minutes of truly empty house, on orange:

  | Watching time | Sitting | Lying |
  |---|---|---|
  | 20 s | 13/18 | 12/18 |
  | 40 s | 17/17 | 16/17 |
  | 60 s | 16/16 | 16/16 |
  | 100 s | 14/14 | 14/14 |

### E-G (on the breathing peak; addendum 9da6ecd)

- **E. Could 21 December have seen the peak?** Yes.
  - The peak's size on orange is about 8-10 times the empty level (RMS 1.3 x 10^-2 in the projection's units).
  - A 0.24 Hz tone of half that size added to 21 December's lying and empty windows is found in 12/12 and 21/21.
  - Orange's band noise differs by under 1 dB between Wi-Fi on and off.
- **F. One rhythm.**
  - Orange's peak agrees between the legacy and the HT fields in 8/11 (lying) and 10/11 (sitting) windows, and
    between odd and even subcarriers in 8/11 and 9/11. The nulls give 0.24 and 0.40.
  - 8 of 11 lying peaks fall in 0.21-0.28 Hz (chance about 0.0002; the windows overlap).
- **G. Running phase against cue-locked phase: not decided.** With three gaps per window, frequency drift scrambles the
  phase.

## What it means for the question

- **Sitting is detected.** About 1-2 minutes of watching, on the projection, with lines from other nights.
- **Lying is detected when the person moves:**
  - each small movement is found (0.89);
  - the person stays visible for at least the 20 s after it; how long beyond 20 s is not measured;
  - with movements every 20 s, a watching time of 40-60 s on orange finds the person, with no false alarm in 15 minutes
    of truly empty house.
- **A still, naturally lying person is not detected in the present layout.** It is not the night's noise (E). The
  boards' geometry gives no mirror point on a lying trunk (L7).
- **Telling the two apart** works by visibility (a natural sitter is seen, a natural lyer is not), once someone is known
  to be in the room. A second lead is which board answers a movement in Room B.
- **The test that can find a still lyer** is the approved Room B test (the body in the line, blocking). Its predictions
  and readings are fixed before any recording.
