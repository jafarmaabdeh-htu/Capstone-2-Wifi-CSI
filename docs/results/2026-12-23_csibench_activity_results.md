# CSI-Bench activity set: walking against sitting still, and how far a walker is seen (2026-12-23, about 13:20)

**Exploratory.** Fixed before scoring in addendum 4 of the CSI-Bench adaptation note (561e901), with a reader fix (the
labels had been the distances). Output: `phase1/analysis/2026-12-23_csibench_activity_output.txt`.

**The data:**
- 7 homes (E01-E06, E27), 10 commercial devices (smart plugs, speakers, a laptop), one device's link per 5 s sample, at
  100 a second.
- 1,617 samples:
  - walking at 0.5, 1.5, 2.5 and 3.5 m from the device;
  - running, jumping, waving and seated breathing, at 1.5 m.
- There is no empty class.

## Walking against sitting still, with our fixed cut (fast statistic above 0.05)

| Home | Walking found | Sitters called walking | Balanced |
|---|---|---|---|
| E01 | 116/118 (0.98) | 13/30 (0.43) | 0.77 |
| E02 | 69/89 (0.78) | 0/15 (0.00) | 0.89 |
| E03 | 118/119 (0.99) | 12/30 (0.40) | 0.80 |
| E04 | 113/119 (0.95) | 13/29 (0.45) | 0.75 |
| E05 | 109/119 (0.92) | 9/30 (0.30) | 0.81 |
| E06 | 118/120 (0.98) | 7/28 (0.25) | 0.87 |
| E27 | 86/119 (0.72) | 8/30 (0.27) | 0.73 |
| **All 7 homes** | **729/803 (0.91)** | **62/192 (0.32)** | **0.79** |

**Labelled secondary, walking against every other activity:** 0.53-0.63 balanced. Running, jumping and waving are
called walking 66-85 % of the time.

## How far from a device a walker is seen (all homes)

| Distance from the device | 0.5 m | 1.5 m | 2.5 m | 3.5 m |
|---|---|---|---|---|
| Walking found | 0.98 | 0.91 | 0.90 | 0.84 |
| Median fast statistic | +0.58 | +0.54 | +0.49 | +0.34 |

E27 is the weakest home: it falls to 0.48 at 3.5 m.

## A seated person, by the no-setup rule

63 of 192 seated breathers are found (0.33), between 0 of 15 and 15 of 28 per home. This is found only: with no empty
class there is no false-alarm rate.

## Reading

- **Walking carries to 7 homes our method never saw:** 91 % of walks are found with our fixed cut, out to 3.5 m from a
  commercial device (84 % there).
- **But the fixed cut also calls a third of seated people "walking".** Balanced accuracy is 0.79 (0.73-0.89 per home).
  This is the same lesson as the office: the fixed 0.05 is too low on other hardware.
  - A cut set from the place's own levels would be the fix, but this set has no empty recording to set it from.
- **Our fast statistic measures movement, not walking.** Running, jumping and waving look like walking (0.53-0.63
  balanced against them).
- **Without set-up, a seated person is seen in a third of samples.** There is no false-alarm rate to put beside that.
