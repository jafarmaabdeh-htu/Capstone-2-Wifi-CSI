# Part B, group 2 adaptation note: Brescia 0-5 people (Zenodo 14651521), structure only (2026-12-23, about 00:51)

**Exploratory.** Written before the set is scored. No statistic split by label has been looked at. What was looked at:
- the README and each capture's `config_info.json`;
- per capture: the number of rows and columns, the non-zero columns of the first 300 rows, and the capture files'
  record headers (times and lengths).

The plan is `2026-12-22_b_plan.md`; the download is described in `data/external/brescia_count_14651521/README.md`.

## The set

- **Place and hardware:** one office (Brescia U004). Two Asus RT-AX82U access points (Broadcom BCM43684, Nexmon CSI),
  802.11ax, one antenna each, so **one link**. The positions are in the paper's map, which we do not have, so the link
  length and line of sight are unknown.
- **Captures:** 33, mostly about 600 s long.
  - One CSV row per packet: complex values, 256 / 512 / 1,024 columns at 20 / 40 / 80 MHz, of which 242 / 484 / 996
    are non-zero.
  - **Rate about 31 a second.** The 80 MHz five-people capture runs 61 s at 44 a second.
- **Times:** the CSV has no time column. In every capture, the number of CSV rows equals the number of 1,162-byte
  packets in the capture file, so each row takes that packet's time.
- **People, per the config files:**
  - 0 = empty office;
  - 1 = "one person sitting at the main desk, working on laptop";
  - 2-5 = people working on laptops, a meeting or a video call, mostly sitting. In the 40 MHz four-people capture one
    stands at the whiteboard and one walks around.
  - "moving" is false everywhere.

| Bandwidth | Count: day (captures) |
|---|---|
| 20 MHz | 0: 12 Jul (4, "people walking down the corridor outside the closed office door") and 24 Jul (4, "at night"); 1: 12 Jul (3, one 183 s long); 4: 24 Jul (4, one 266 s long with a 178 s gap) |
| 40 MHz | 0: 30 Jul (3, "at 3 PM"); 1: 2 Aug (1); 2: 1 Aug (2); 3: 1 Aug (1); 4: 1 Aug (2); 5: 1 Aug (2 set-ups) |
| 80 MHz | 0: 2 Aug (1, corridor traffic); 1: 2 Aug (1); 2: 2 Aug (2); 3, 4, 5: 1 Aug (1 each; the 5-people capture is 61 s) |

**Confound:** counts often come from different days, with one or two captures per count. The comparisons made on one
day are reported apart:
- 20 MHz: 0 against 1 on 12 July; 0 against 4 on 24 July;
- 80 MHz: 0, 1 and 2 on 2 August;
- 40 MHz: 2, 3, 4 and 5 on 1 August.

## Adaptation (as the plan says, fixed before scoring)

- **Amplitude:** the absolute value of the non-zero subcarriers, each packet divided by its mean (one field).
- **Rate:** about 31 a second is below about 50 a second, so there is **no fast statistic**, as the plan says.
  - The plain slow statistic and the projection are kept: 4 Hz blocks, about 8 packets each.
  - J1b-z (T0) and V1 (T1) therefore use the slow statistic only.
- **Windows:** 50 s, non-overlapping, from 10 s; for empty captures from 60 s, as registered. A window holding a gap
  over 1 s is dropped.
- **Quiet-second share:** computed on a 30 Hz grid.
  - The motion band stays 0.08-10 Hz.
  - The noise floor moves from 20-40 Hz, which is above the Nyquist frequency of about 15.5 Hz, to 11-15 Hz.
  - Each place's own empty band-to-floor ratio comes from its T1 windows, so the cut stays relative to the place.
  - This change is for the low rate only. It is fixed here.
- **Level:** none. The packet header carries no plain signal level we can read.
- **Places:** "Brescia 20 MHz", "Brescia 40 MHz" and "Brescia 80 MHz" are three places for the set-ups.
  - T1 uses the first 40 % of that bandwidth's empty windows, in capture order.
  - T3 never trains on any Brescia data when scoring Brescia.
- **Labels:**
  - count = the config's number;
  - the label is "nobody" (0), "sitting" (1, the person at the main desk), or "N people" (2-5);
  - the four-people capture with a walker is kept in the counts but is never a "walking" label, since there is no
    per-window label.

## Questions it scores

- 1 (empty; the same-day comparisons apart);
- 4 (one person sitting at a desk, against the empty office);
- 5 (counts).

Not 2 (one link, one room) or 3 (no walking labels).

**B3, as the plan says:**
- the quiet-second share and, in place of the fast statistic, the plain slow statistic relative to the place's T1;
- AUC per neighbouring pair of counts;
- the "1 against 2 or more" accuracy at a cut carried from another set: our built scenes' 0.85-0.88 to Brescia, and
  Brescia 40 MHz's own best cut to the other places.

## A correction to group 1, found while writing this

- **The problem.** Group 1's T3 trained on "all the other buildings", which included the same set's other days or
  scenarios (3DO's other days; TU Wien's and Wallhack's other scenario).
- **The fix.** From group 2 on, T3 leaves out the whole set when scoring one of its places.
- **The re-report.** Group 1's T3 numbers are reported again with this change, beside the old ones. T0 and T1 do not
  change.
