# Study 7 results: weighting subcarriers in a fade (2026-12-24, exploratory)

- **Plan:** fb83376, committed before any number. It says what earlier studies had already covered: the posture study's
  relative measure on faded subcarriers, SMARS's squared weighting, study 2b's maximal-ratio combining.
- **Code:** `phase1/analysis/2026-12-24_s7f_fade_weighting.py`; output beside it.
- **Data:** study 6's windows (18 nobody-home, 6 sittings, 6 lying), raw lag-1 scale.

## Answer: no

| Weighting | Empty spread, orange / white / yellow | Sitting AUC, own / highest board | Lying AUC, own / highest |
|---|---|---|---|
| Equal (the registered plain statistic) | 0.012 / 0.021 / 0.019 | **0.93** / 0.83 | 0.30 / 0.14 |
| w = (A / median A)^-1 | 0.012 / 0.025 / 0.021 | 0.87 / 0.84 | 0.31 / 0.13 |
| w = (A / median A)^-2 | 0.012 / 0.025 / 0.021 | 0.87 / 0.86 | 0.35 / 0.16 |
| Only the faded quarter | 0.016 / 0.030 / 0.032 | 0.83 / 0.77 | 0.41 / 0.13 |

- Giving faded subcarriers more weight widens the empty house's spread on white and yellow, and lowers the sitter's
  own-board AUC. Lying stays far below the empty house.
- This is as predicted, and in line with the earlier studies: on the ESP32 a faded subcarrier carries more of the
  receiver's own rounding noise, and that dilutes the person's signal rather than lifting it.
- Nothing to propose.
