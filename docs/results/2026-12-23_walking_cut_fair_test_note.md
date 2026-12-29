# Dated note: how CSI-Bench and the office set will be scored for the walking cut, fixed before either is seen (2026-12-23, about 03:39)

**Exploratory.** It follows C8 (0722bce). There, the fraction f = 0.25 of the walk-based walking cut was read off a
curve: hindsight. CSI-Bench and "Exposing the CSI" S6 have not been looked at for walking, so for f = 0.25 they are
the first fair test. Nothing registered changes.

## Fixed now

- **Three cuts, each scored beside the others:**
  - the registered 0.05;
  - the walk-based cut with f = 0.5;
  - the walk-based cut with f = 0.25.
  - The walk-based cut is e + f x (w − e).
- **e and w, as in C2 and C8:**
  - e = the median best-link fast statistic over the first 40 % of a place's empty windows, in recording order;
  - w = the same over the first 40 % of its walking windows.
  - The rest of the place's windows is scored: walking against everything else with one person or nobody.
- **Reported per place and per data set:** walking recall, windows wrongly called walking (by label), and balanced
  accuracy.
- **Places:**
  - CSI-Bench: each room-localisation place (place x band; its three devices are three links). There, walking is
    against the empty home only.
  - The office set: each of its places, with whatever resting and other activities it labels.

## Which sets can serve

| Set | Walking, with an empty recording, at a usable rate? | Serves? |
|---|---|---|
| CSI-Bench room localisation | walking (one or two people) and empty, 100 a second, 5 s samples | **yes**, walking against empty only |
| CSI-Bench activity and distance | walking and other actions, but **no empty class** | **no**: e cannot be set |
| CSI-Bench breathing, motion source | no walking label (breathing); no empty class (motion source) | **no** |
| "Exposing the CSI" S6 (office) | walking, empty and resting postures among its activities; rate not yet known | **yes, if its rate is at least about 50 a second**; otherwise no, said when its structure note is written |

## Predictions (balanced accuracy)

| Set | 0.05 | f = 0.5 | f = 0.25 |
|---|---|---|---|
| CSI-Bench room localisation (walking against empty only) | 0.90-1.00 | 0.90-0.98 (recall a little lower) | 0.90-1.00 |
| the office set (resting people in the room, near the receivers) | 0.70-0.85 | 0.85-0.95 | 0.80-0.92 |

Read: a fair test supports f = 0.25 if, on both sets:
- it is within 0.03 of the better of the other two;
- and it is not below 0.05 by more than 0.03.
