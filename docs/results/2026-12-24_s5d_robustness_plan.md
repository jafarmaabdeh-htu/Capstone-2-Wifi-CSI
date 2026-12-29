# Study 5 robustness plan: does V1 need the set-up walk's shares to be known? (2026-12-24, before computing)

**Exploratory.** V1's cuts assume the set-up walk's class shares. In study 5's CSI-Bench test, the set-up pool held
each distance equally, matching the assumed shares exactly, and that flatters V1 (0.54).

## Design (fixed now)

- **Set-up pools with uneven shares.** In each home x device group (as in study 5), the set-up pool is rebuilt from the
  half that is not scored, drawing samples (with replacement within a distance) with UNEVEN shares of the four
  distances. Labels are used only to build the pool, standing in for an installer who walks unevenly. They never set a
  cut.
  - **(a) Random shares:** Dirichlet(1, 1, 1, 1) shares per group, 20 draws (seed 20261224), averaged.
  - **(b) The farthest distance missing** (the walk stops short): 1/3 each for 0.5, 1.5 and 2.5 m.
  - **(c) The nearest distance missing** (the walk does not start at the board): 1/3 each for 1.5, 2.5 and 3.5 m.
- **The cuts stay** at the 75th and 25th percentiles: what an installer could derive from the room's length alone,
  walking from the board to the far wall at a steady pace.
- **Scored as in study 5:** three-class balanced accuracy on the other half, both halves, mean over groups.
- **Reported:** how much of 0.54 survives in each case, beside R1's 0.41 (no set-up).

## Reading (fixed now)

- If (a) stays at 0.50 or more and (b) and (c) at 0.45 or more, V1 tolerates an uneven walk.
- Otherwise V1 needs the walk to be done as assumed. The set-up instruction must then be "walk from the board to the
  far wall and back, once, at a steady pace", and the shares must come from the room's length.

## Predictions

- (a) 0.48-0.52;
- (b) 0.40-0.45: without the far end, the 25th percentile falls among the 2.5 m samples;
- (c) 0.45-0.50.
