# Study plan: fewer false alarms and a lower line for a sitting person, by comparing the three boards with each other (2026-12-24, fixed before any number is computed)

**Exploratory.** The empty house's worst slow windows are real slow fluctuations. If part of them is common to all three
links (the receiver, the building, a person upstairs), removing that common part should narrow the empty house's
spread. A sitter in one room shows mostly on one board, so that board should keep its signal.

## Data

Our sessions:
- **Nobody-home recordings** of at least 130 s: baselines with the house empty, and Empty tests. 20 December 01:39,
  02:07 and 22:23; 21 December (three).
- **Windows:** 70 s from 60 s, every 70 s.
- **The six natural sittings and the standing steps of 21 December:** one window each, 30-100 s, as in the posture
  study.
- **Standing steps of 60 s** (at the marks): their 10-60 s window, reported apart.

## Measures (per window and link, fixed now)

Each measure is in dB of m = r / (1 - r), where r is the lag-1 statistic.
- **Raw:** the plain slow statistic, and the smooth projection (cosine orders 1-3 per field), as registered.
- **CM1, at the level of the statistic.** For each link, its value minus what the other two links' values predict: a
  linear fit (with a constant) learned on the nobody-home windows of the OTHER sessions (leave one session out).
- **CM2, at the level of the signal, inside the window.** Each link's high-passed block series (4 Hz blocks, 0.08 Hz
  high-pass) is regressed, at the same instant, on the other two links' high-passed projection series. The lag-1
  statistic is taken on what is left. For the projection: the link's projection series; for the plain statistic: all
  of the link's subcarriers.

## Readings (fixed now)

1. **The empty spread.** Over all nobody-home windows, per link, the robust spread (1.4826 x MAD) in dB, raw against
   CM1 and CM2, and the change in dB. Also the highest window above the median.
2. **A sitter.** The six sittings on the room's own board, and on the highest board:
   - the AUC against every nobody-home window;
   - the number above every nobody-home window of 21 December (the form of the earlier "projection 6 of 6, plain 4 of
     6");
   - with a cut at the highest nobody-home window of the other sessions, the sittings found and the held-out session's
     nobody-home windows above it (false alarms).

   Raw, CM1 and CM2, plain and projection.
3. **The room a rule names.** For the sitting and the standing steps, the room of the board with the highest value:
   raw (the strongest board), CM1 and CM2. Each against the true room, beside the earlier strongest-board results
   (standing 18 of 24, Room A 3 of 8; sitting own board 5 of 6).

## Worth proposing

The spread narrows by at least 2 dB on at least two links, no sitting is lost against the raw measure, and there are
no more false alarms. Anything less is reported as "no".

## Predictions (before looking)

- **The spread:** 0-2 dB narrower. Part of the empty house's slow wander is common to the links, but most of it is
  link-specific (each door and its antenna).
- **The sittings:** unchanged within one, 4-6 of 6.
- **The room:** CM2 improves standing in Room A a little, because yellow's faint common trace (S26) is removed.

**Script:** `phase1/analysis/2026-12-24_s6c_common_mode.py`, written after this plan.
