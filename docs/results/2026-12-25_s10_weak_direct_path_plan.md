# S10, "a weak direct path helps": plan fixed before its numbers (2026-12-25, about 01:02)

**Status:** exploratory and POST HOC. The idea grew out of S8g, S9.1 and
S9.2, and every reading here is chosen after those numbers. Script: `phase1/analysis/2026-12-25_s10_weak_direct_path.py`,
output beside it.

**The idea under test:**
- The statistics measure the person's echo against the link's own noise.
- That noise is a fixed share of the direct path, plus a thermal floor that equals the share at P0 = -69 dBm (21
  December; confirmed by S9.8 (v) tonight).
- So, if the echo stays the same, a weaker direct path raises m by about 1 dB per dB above -69 dBm, and by about 0 below
  it.

## 0. A correction of S9.2 (a)

- The two-leg value v is the echo relative to the link's own direct path in the model's geometry. The model anchors
  orange at -61 dBm and white at -58 dBm (20-21 December).
- S9.2 put tonight's noise penalty on the model's relative value without moving that value to tonight's direct path
  (orange -73 dBm, 12 dB under the anchor). That mixed two frames.
- **Done consistently:**
  - absolute echo = v + anchor level;
  - absolute noise = tonight's level + 10 log10(1 + 10^((P0 - P)/10)) (+ a constant share);
  - predicted difference in dB of m = (difference of absolute echoes) - (difference of absolute noise).
  - This is printed for the D-x script's four beds and for the drawn bed, against the measured +5.4 (lying) and +1.9
    (sitting) of S9.2.
- **Which earlier forecasts used a noise term:** none. S30, S30b, S31, block D, D2, P3, D-x and the per-mark forecast
  compare relative values and keep a -69 dBm limit. For layouts that move a board's level, the change in noise term is
  printed beside them, for D-x and P3.

## Readings

**(a) Room C, tonight.** Per mark, the least-squares slope of dB of m (fast level, 10-55 s) on orange's RSSI in the step,
and pooled within marks:
- beside the pure reading's slope at the same levels, -(1 - d(penalty)/dP);
- beside it, the slope of F1 in dB (the relative echo: +1 dB per dB if the echo held) and of F2 (the absolute echo: 0 if
  it held).

**(b) The same link, place and activity at different levels, on other nights.**
- 21 December's two standing rounds per mark (own board's slow statistic, 10-55 s, as plan T's --before): for each
  mark, the change in dB of m against the change in the own board's RSSI between the two rounds, pooled per board.
- Yellow's two gain states: only if they can be found in those steps from the RSSI alone; otherwise this is said.

**(c) Detectability in orange's states.** Each Room C DM step's fast level against the empty recording whose orange
RSSI is nearest:
- the empty recordings are main step 2 at -63, PM_E -73, DM_E2 -75 and DM_E1 -78;
- each gives 45 s windows every 5 s, from 60 s;
- the distance is (level - empty median) / empty robust spread.

**(d) The lying confound** (21 December's still lying in Room B against tonight's cued lying):
- per board, the slow statistic's 8 s windows in dB of m relative to each night's own line (S9.2 (c)), for 21
  December's still lying, tonight's control windows and tonight's cue windows;
- the pure reading's shift for orange's change of state, with each night's median RSSI in those steps;
- the share of 21 December's windows that lie within that shift below the line;
- white (a strong direct path on both nights) as the control.

**(e) Practice (proposals only; nothing recorded or changed):**
- packet loss against orange's RSSI per step tonight;
- where the -69 dBm limit comes from;
- P3 as the planned test of the idea;
- ways to weaken one board's direct path without touching its path into the room.
