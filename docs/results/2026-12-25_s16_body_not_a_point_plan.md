# S16, the body is not a point near a board: plan fixed before its numbers (2026-12-25, about 01:29)

**Status:** a model only; no data is read, nothing is changed. Exploratory and POST HOC.
Script: `phase1/analysis/2026-12-25_s16_pole.py`, output beside it.

**The laws, with no number fitted to tonight:**
- **Point** (the two-leg model as it stands): echo power proportional to 1 / (d1^2 d2^2).
- **Pole:** a standing body taller than the first Fresnel zone; echo power proportional to 1 / (d1 d2 (d1 + d2)).
  Here d1 and d2 are the horizontal distances from the board to the body and from the body to pink.
- **Plate (mirror), beside:** echo power proportional to 1 / (d1 + d2)^2.
- Each is taken against the link's direct path, with the model's walls unchanged.

## Readings

**(a) The per-mark forecast** (`2026-12-24_dm_marks_forecast.py`: its boards, pink, rows, scan of the unknowns and
walls). Per room, the two steps (mark 1 to 2, mark 2 to 3), median over the same geometries, for each law, beside:
- the old forecast;
- tonight's data (A 2.1 / 7.6, B 0.6 / 2.9, C 1.0 / 7.0);
- the model's error, 3.7 dB per difference.

Also each mark's first Fresnel radius sqrt(lambda d1 d2 / (d1 + d2)), with lambda = 0.125 m.

**(b) Other forecasts with a person within about 2 m of a board or pink:** block D and D-x (lying and sitting, the D-x
script's spots and beds) recomputed with the pole law in place of the point law. One line each, as dated notes; every
registered formula stays as it is.
- A lying body is horizontal, so a vertical pole is a crude stand-in there. This is said.

**(c) Orange's antenna: the frame's head piece (1.9 m) against the frame's side piece on the hallway side at chest
height (1.0, 1.1, 1.2 and 1.3 m).** For each:
- the mirror height on a pole, hs = (h1 d2 + h2 d1) / (d1 + d2), with pink at 0.75 m:
  - for Room C's marks;
  - for a person on Room C's bed, compared with the body's span: standing 0-1.7 m (trunk 0.9-1.5 m), sitting 0.45-1.3
    m, lying 0.5-0.8 m;
- the direct path to pink (3D distance; the walls in plan view are the same for both, since both sit at the doorway);
- the path into the room, in plan view the same doorway. The model cannot see a height-dependent wall above the door,
  and this is said.
- Whether each spot is free of the door's movement is judged from the geometry. Both are on the fixed frame.
- **Recommendation:** written after the numbers.
- **Antenna heights:** which heights today's curves are compatible with, from the condition that the mirror height at
  mark 1 lies on a standing body.

## Addendum of 2026-12-25 about 01:32 (before its numbers): the body's finite height

**Why:** the coordinator's physical-optics check found that a round body does not
act as a plate, and that antennas above head height flatten the first step.

**The finite pole:** the pole law times the Fresnel integral along the body's height,
A = | integral of exp(i pi u^2) du from (z_lo - hs)/F to (z_hi - hs)/F |.
- hs is the mirror height of (c), and F = sqrt(lambda d1 d2 / (d1 + d2)).
- A standing body spans 0 to 1.7 m.
- Nothing is fitted.

**Readings:**
1. Per room, the two steps at antenna heights 0.8, 1.0, 1.2, 1.5, 1.7, 1.9 and 2.05 m, with pink at 0.75 m and at
   0.3 m, beside the data. This shows which heights the data are compatible with in our model with walls.
2. White at the top of Room B's door (the high board, 2.0 m) against 1.0 m: the change of the echo at each of Room B's
   marks for a standing person, as a prediction written before any recording. It is not a change to the high board's
   registered reading.
