# Study 7 plan: weighting subcarriers by how weak their static level is (2026-12-24, fixed before any number is computed)

**Exploratory, and partly covered.**
- **The idea:** a subcarrier in a fade reacts more, relative to its level, to a small moving echo. Giving such
  subcarriers more weight might lift a resting person.
- **Covered already:**
  - The posture study (2026-12-21, study 3's follow-up) found that a relative measure (variance / mean² per
    subcarrier), which favours faded subcarriers by construction, is dominated by noise there. The ESP32 scales each
    packet itself, and int8 rounding weighs most on faded subcarriers.
  - SMARS's squared weighting did worse than plain on sitting (0.31 against 0.83).
  - SMARS's maximal-ratio combining for breathing failed (study 2b).
- **Not covered:** a fade weighting of the correlation-based slow statistic that we use now. Its lag-1 per subcarrier
  is already scale-free, and noise adds no lag-1 on average, only spread. So it is tested here, small.

## Design (fixed now)

- **Data:** as study 6 (commit 9779fe0's windows): 18 nobody-home windows of 70 s (four sessions), and the six natural
  sittings and six lying steps of 21 December (30-100 s).
- **Statistic:** the plain slow statistic (4 Hz blocks, 0.08 Hz high-pass, lag-1 per subcarrier), averaged over the
  subcarriers with weights:
  - p = 0: equal weights, the plain statistic as registered;
  - p = 1 and p = 2: w = (A / median A)^(-p), where A is a subcarrier's mean per-field-scaled amplitude over the window
    (no baseline needed), capped at 10 and normalised;
  - "faded quarter": equal weights on the window's 25 % weakest subcarriers only.
- **Readings, on the raw lag-1 scale (study 6's lesson):**
  - AUC of the sittings and of the lying steps against the nobody-home windows, on the own board and on the highest
    board;
  - the empty spread (robust spread) per board.
- **Worth noting:** a weighting that raises the sitting AUC by at least 0.05 on both boards' readings without widening
  the empty spread. Otherwise "no".

## Prediction

No gain. The faded subcarriers' extra noise from int8 rounding dilutes the person's lag-1. p = 2 and the faded quarter
are worst.
