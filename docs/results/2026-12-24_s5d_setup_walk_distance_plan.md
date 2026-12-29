# Study plan: distance classes in a new place from one set-up walk, with no tape measure and no labels (2026-12-24, fixed before any number is computed)

**Exploratory.** R1 named the user's three classes (very close < 1 m, close 1-2.5 m, far > 2.5 m) at 0.41 (balanced,
three classes) in a new home with no set-up. With one walk at a KNOWN 1.5 m per device, it reached 0.57. Here the set-up
is one walk through the room, from the board to the far end and back, with no tape measure and no labels. The class cuts
come from that walk's own level distribution.

## Two versions (fixed now)

The level is our fast statistic, as log-odds: m = r / (1 - r) in dB.

- **V1, quantiles.** The walk's levels fall with distance, so its highest levels are its "very close" part and its
  lowest its "far" part. Each class's share of the walk is the share of the walk's path in that class, at a steady
  pace:
  - **CSI-Bench:** equal numbers of samples at 0.5, 1.5, 2.5 and 3.5 m, which R1 names very close / close / close /
    far. The walk's shares are therefore 25 % / 50 % / 25 %. Cuts at the walk's 75th percentile (very close above) and
    25th (far below).
  - **Our house:** a walk through a room about 4 m long: very close 0-1 m, close 1-2.5 m, far 2.5-4 m, so 25 % / 37.5 %
    / 37.5 %. Cuts at the 75th and 37.5th percentiles.
- **V2, dB steps from the two-leg law.** The board's leg alone falls 20 log10(r / 0.5 m) from the closest point: 6 dB at
  1 m and 14 dB at 2.5 m.
  - "Very close" if the level is within 6 dB of the walk's top level (its 95th percentile).
  - "Far" if it is more than 14 dB below.
  - "Close" between.
  - The person-to-receiver leg is ignored; it can go either way.

## Data and design

- **CSI-Bench**, R1's samples (803 walking samples, 7 homes, 10 devices, 0.5-3.5 m; R1's fast values, unchanged).
  - In each home x device group, the samples are shuffled (seed 20261224) and split in half.
  - One half is the set-up walk: its labels are never read. The other half is scored. Then the halves swap.
  - Groups with fewer than 8 samples are left out.
  - Score: three-class balanced accuracy per group, then the mean over groups, with the share of groups above R1's
    0.41.
  - Beside it: R1's no set-up (0.41) and known 1.5 m walk (0.57).
- **Our house, 21 December:**
  - The set-up walk of each room is its ordinary room walks (2 or 3 per room, 120 s each), taken as 2-second windows.
    Their distances to the board are unknown and never used.
  - Scored: the nine small-circle steps at the marks (A1-A3, B1-B3, C1-C3, 60 s), on the room's own board, each step as
    the median of its 2-second windows. The marks are 0.5 / 1.75 / 3.70 m, so very close / close / far.
  - Nine steps, three per room: descriptive only. Every 2-second window is reported as well.
  - The room walks went around the room, not from the board to the far end. This is a hard test of V1's assumption.

## Worth proposing

A version that beats R1's no-set-up 0.41 by at least 0.08 on CSI-Bench (mean over groups, both halves), so that it
comes close to the known-walk 0.57, and that does not fall below chance in our house.

## Predictions (before looking)

- **CSI-Bench:** V1 about 0.47-0.55, close to the known-walk result, because the cuts adapt to each device's own range.
  V2 about 0.42-0.50: the fast statistic's dB scale is compressed near the board, as plan T's prediction says.
- **Our house:** V1 better than V2. Both are noisy on nine steps.

**Script:** `phase1/analysis/2026-12-24_s5d_setup_walk_distance.py`, written after this plan.
