# ESP32-S2 lab, three weeks: how long does an empty recording stay valid? (2026-12-23, about 02:31)

**Exploratory.** Note ae3a390 and script 8f0009b, both committed before running. Output
`phase1/analysis/2026-12-23_esp32s2_lab_output.txt`.

**Data.**
- 5,769,240 packets, 3-27 March 2023, 54 subcarriers kept.
- 6,276 five-minute windows (median 837 packets each). Of these, 1,023 are night windows (01:00-05:00, "probably
  empty" by the calendar) and 703 are working daytime windows.
- There is no occupancy label.

## What came out

**The movement stand-in follows the access point's traffic, not people.**
- In the working weeks its hourly median is higher at night (65-73, x 1000) than in working hours (46-50).
- Post hoc (labelled): it rises with the packets per window (correlation +0.40). The quarter of windows with the most
  packets has a median of 57, the quarter with the fewest 39.
- **A sniffed access point, whose own traffic sets when packets come, is not a link our statistics can use.** Our
  boards send at a steady 100 a second for this reason.

**A first night's line does not stay valid.**

| Days after the empty recording (night of 4 March) | Later nights above its line |
|---|---|
| 1-3 | 0.00, 0.00, 0.10 |
| 4-6 | 1.00, 1.00, 0.98 |
| 7-17 | 0.00-0.44 |
| 18-20 | 1.00 |
| 22-23 | 0.92-0.98 |

- Renewed every night (the night before as the base): 0.00 on 17 of 22 nights, but 0.21-1.00 on five.
- Working daytime above the first night's line: 0.01-0.85 by day. This says nothing about people, given the above.

**The still channel drifts in steps.** 1 minus its correlation with the first night is 0.0007 after one day and 0.06
after three weeks. It jumps on some days (7 March, 25-27 March) and does not follow the outdoor temperature.

## What this says for a new building

- This set cannot say how long an empty recording stays valid on a link like ours: its link is not like ours.
- What it does say is that **the link must be ours**: a dedicated sender at a steady rate.
- Our own house points the other way, for its no-baseline rule: 0 false alarms in 24 windows over the four sessions
  of 20-21 December (A1).
- How long a T1 recording stays valid on our hardware is still open. Repeating a short empty recording at set-up and
  after changes (furniture, doors) is the safe rule until it is measured.
