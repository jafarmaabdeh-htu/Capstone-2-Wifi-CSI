# Part B, group 1: adaptation notes, written before scoring (2026-12-23, about 00:10)

Structure only: no statistic split by label has been looked at in the new sets (TU Wien 8021099, Intel 20122379). 3DO,
Wallhack1.8k and WiCount were analysed before (S2-S4, S33), so their rows are **re-analyses**. Part B's plan
(`2026-12-22_b_plan.md`) holds.

## The windows each set allows, and the statistics they allow

| Set | What a "recording" is | Rate | Window | Statistics possible |
|---|---|---|---|---|
| 3DO (ESP32-S3; one link with directional antennas through a plasterboard wall; 3 days) | its recordings, with per-packet class labels | about 100 a second | 50 s, inside one labelled bout | fast, slow, projection, quiet seconds |
| Wallhack1.8k (ESP32-S3; one link of 18 m; line of sight and through walls; two antenna types) | its recordings | 100 a second | 50 s | as above |
| WiCount (ESP32-S3; one link of 1.25 m in line of sight) | one-minute files | about 87 a second | 50 s (5-55 s) | as above |
| TU Wien 8021099 (ESP32; LOS: one room; NLOS: five rooms through walls) | each class is ONE continuous recording, cut in order into 4 s images (52 subcarriers x 400 packets, scaled per image to 0-1, 8 bit) | 100 a second | one image (4 s) | the fast statistic only (200 packets, 5 windows, median) and its J1b-z; the slow statistics need at least 5 s |
| Intel 20122379 (Intel, 20 MHz part, 52 subcarriers, complex; one receiver at a computer) | each file one recording of 39-92 s: Empty (2 files), one sitting (3 files), one sitting + one walking (2 files) | about 60 a second | 20 s windows from 5 s (several per file) | fast (at 60 a second; S20 says the 0.05 cut belongs to about 100 a second), slow, projection, quiet seconds on 20 s |

Adaptations, fixed now:
- **Packet scaling:** per packet, each set's amplitudes are divided by their mean over its subcarriers (one field).
- **TU Wien:** the images are already scaled per image. The per-packet scaling and the fast statistic are
  scale-free, so only the fast statistic is used.
- **The projection:** cosine orders 1-3 over the set's subcarriers, in their order.
- **Intel's 160 MHz files** are left out: the same scenes at 20 MHz are taken, one channel width, as ours.
- **Packet rate:** nothing is resampled. Each set is scored at its own rate, which is written beside its rows (the
  fast statistic depends on it, S20).

## Questions per set

| Set | 1 empty? | 2 which room? | 3 walking? | 4 postures | 5 more than one |
|---|---|---|---|---|---|
| 3DO | yes | no (one link) | yes | sitting, lying (with walking and empty) | no |
| Wallhack1.8k | yes | no | yes | no | no |
| WiCount | yes | no | no (all movers) | no | 0-3 people |
| TU Wien | DP: no presence against rooms 1-5 | **DP_NLOS: five rooms, but one link** | DA: no activity against walking | no | no |
| Intel | empty against one sitting | no | the walker in "one sitting + one walking" | sitting | one against two people |

**Set-ups:**
- **T0:** our numbers.
- **T1:** the first 40 % of the set's empty windows (whole recordings where it has several) as V1's baseline. The rest
  is scored.
- **T2:** applies only where a set has several links, one per room. None in group 1 has that, so T2 is not scored here
  and said so.
- **T3:** our statistics relative to the place's own empty windows (each value minus the median of T1's baseline
  windows, divided by their robust spread), and a logistic regression trained on all the other sets (our house
  included), scored on the set left out.

**Intervals:** 95 %, by resampling whole recordings. For TU Wien each class is one recording, so its intervals are by
window, and said so.
