# S2-S4: our frozen rules on two public datasets — plan, written before any outcome (2026-12-22, about 13:05)

**Status: exploratory.** The registered rules of the next session do not change. This plan is committed before any
statistic of the two datasets' CSI is computed. Before writing it I looked only at: the two Zenodo texts, the authors'
two dataloaders (read as text, never run), three of their papers (arXiv 2401.00964 and 2401.01388 for Wallhack1.8k,
2411.04224 for 3DO's setup; the 3DO paper itself was not available), and the files' headers, fixed fields, null
subcarriers, timestamp gaps, receiver counts, class labels and the ranges of the position labels. No amplitude, no RSSI
and no statistic of any recording. The downloads, their md5 checks and the libraries are described in each dataset
folder's README (outside git) and below.

## The two datasets (from their documentation)

| | 3DO (Zenodo 10925351) | Wallhack1.8k (Zenodo 13950918) |
|---|---|---|
| Boards | ESP32-S3 (DevKitC-1U, WROOM-1U), ALFA APA-M25 directional antennas | ESP32-S3 (DevKitC-1, WROOM-1); BQ: biquad 10-12 dBi at both ends; PIFA: the module's antenna with a copper reflector |
| Link | one transmitter and one receiver in the two rooms on either side of a 6 x 5 m office, 7.2 m apart, each 1 m behind a 0.1 m plasterboard wall; the activity area between them | 18 m: LOS, the two ends of a hallway facing each other; NLOS, the outer walls of rooms 5 and 1 of five rooms in a row (25 cm brick walls), the link crossing all five |
| Radio (file headers) | channel 11, HT 20 MHz, secondary channel below, one antenna, 256 values per packet (both training fields) | the same |
| Packets | 100 a second sent; 98-99 a second received | 100 sent; 92-99 received |
| People, activities | one person on three consecutive days: walking (anywhere in the area), sitting (alternating between two chairs, with head, arm and leg movements), lying; furniture moved on day 3 | one person (figures); 2 minutes walking and 2 minutes walking with arm-waving in each of five zones (1.8, 5.4, 9.4, 13.0, 16.6 m from the receiver: in the hallway, or in rooms 1-5) |
| Nobody | per day three 10-minute background recordings (b1-b3) | per scenario and system one recording (b1, about 10 minutes; the papers say 5) |
| Labels | per packet: class (0 background, 1 walking, 2 sitting, 3 lying) and x, y, z (metres by their ranges; the frame is not documented) | per file |
| Published | 3-class recognition trained on day 1: 98-99 % on day 1, 80-88 % on day 2, 70-87 % on day 3 (WiFlexFormer, Table 3) | 3 classes on 4 s windows: in-domain 86.8-92.0 % (ICIP paper, Table II); cross-domain 30.0-69.6 % over all their tables, of which BQ trained on LOS and tested on NLOS 36.4 % without and 58.9 % with their combined augmentation (AIAI paper, Table IV); chance 33 % |

Ours, for comparison: ESP32-WROOM-32UE boards (the classic ESP32) with external antennas, three transmitters at the
room doors and one receiver, channel 6, 100 packets a second each, the person behind closed doors.

What the labels show about the recordings (labels only): 3DO walking recordings are 130-326 s of walking; each sitting
recording has four sitting bouts of 43-134 s at two chairs, with walks of about 7 s between them; each lying recording is
a few seconds of walking, one lying bout of 296-375 s (z about 0.05 m), and a few seconds of walking.

## Our rules, applied unchanged

From `phase1/analysis/score_next_session.py` as frozen (functions imported, not copied):

- 107 subcarriers (legacy k = +1 left out); **each training field divided by its own mean in every packet** (D-044).
- **Fast statistic:** 200-packet windows moved by 50, mean and trend removed, lag-1 over consecutive packets only, at
  least 30 pairs, median over the windows. **Walking if it is above 0.05.**
- **Slow statistic:** 4 Hz blocks, high-pass at 0.08 Hz, lag-1, mean over subcarriers; the **smooth projection** (cosine
  orders 1-3 per field) for the sitting measures.
- **J1b-z (cold start, no baseline):** z of a window's value against 100 (fast) and 500 (slow) shuffles of its own
  packets or blocks; **present if a z is above 5** (plain: fast or slow; on the projection: slow).
- **V1 (with a baseline):** thresholds at the median + 5 robust spreads of the baseline's 50 s windows every 5 s from
  its first 60 s on; present if the fast or the slow value is above its threshold.
- **The activity rule (block C):** not present / walking (present and fast above 0.05) / still (present, not above).
- **Sitting and lying against nobody (blocks A, B):** AUC of the windows' projection values (primary) and plain slow
  values against the nobody windows', with a permutation over whole recordings; a pass needs AUC 0.80 or more and p below
  0.05.
- Windows: a short step from 10 s after its start (block C, 50 s); a long recording in 120 s chunks after its first
  60 s (blocks A, B); nobody recordings from 60 s.

## Adaptations their format forces (decided from documentation and headers)

1. **One link, not three.** "Best of three links" becomes the one link; no room by the strongest board. Wallhack's two
   antenna systems are separate links, scored separately.
2. **Sequence numbers rebuilt from timestamps** (no transmitter sequence number is stored; "id" is the receiver's
   count): each gap adds round(gap / 10 ms), at least one; a pair is consecutive when its gap rounds to one period
   (5-15 ms), as two consecutive sequence numbers do in our data. Timestamp wraps unwrapped; one row in 3DO d2/s4 whose
   timestamp jumps away and back gets its neighbours' midpoint.
3. **Subcarrier mapping** (from the null positions, identical in every file): legacy k = -26..-1, +1..+26 at complex
   indices 6-31, 33-58; HT k = -28..-1, +1..+28 at 68-95, 97-124; mapped onto our 108-value layout. The authors' cached
   arrays (legacy only, with each subcarrier's imaginary part paired with its neighbour's real part) are not used.
4. **Rate:** 92-99 packets a second against our 98-99: the windows stay as they are, in packets and in seconds.
5. **Radio:** their channel 11 against our 6, and the ESP32-S3 against our classic ESP32: nothing to adapt; the second
   is what S3 looks at.
6. **How their recordings are cut:** 3DO by its per-packet class labels into bouts, every window inside one bout;
   Wallhack by file.
7. **Window lengths by bout length, as our rule does by step length:** walking recordings (2-5 minutes), Wallhack's
   2-minute files and 3DO's 1-2 minute sitting bouts get the activity rule's 50 s windows from 10 s after the start;
   3DO's 5-6 minute lying bouts get blocks A/B's 120 s chunks after the first 60 s; nobody recordings both, from 60 s.
8. **The baseline for V1:** 3DO, b1 of the same day (b2 and b3 are then scored), and day 1's b1 for days 2 and 3
   ("across days"); Wallhack has a single nobody recording per link, so V1 there takes its thresholds from 60-330 s and
   scores the rest (secondary only; the cold-start rule J1b-z needs no baseline and is primary).
9. **Shuffles:** each window's J1b-z shuffles come from its own fixed seed (crc32 of the file and window), so results do
   not depend on the order of processing. Permutations over recordings: all labellings where there are at most 100,000,
   else 10,000 random ones with a fixed seed.

## S2, 3DO: our rules through a plasterboard wall, three days

Windows (all inside one labelled bout):

- **Walking:** every 50 s window from 10 s in the walking recordings (10-60, 60-110, ...). 14 recordings.
- **Sitting:** one 50 s window per sitting bout, 10-60 s after its start; bouts shorter than 60 s are left out (listed).
- **Lying:** 120 s chunks from 60 s after the bout's start (primary, block B); the 50 s window 10-60 s (secondary).
- **Nobody:** b1-b3 of every day: 50 s windows from 60 s on, and 120 s chunks from 60 s on.

Measures, per day and pooled over the three days, each as k of n with its exact 95 % interval:

- **Walking:** walking windows called walking by the activity rule with J1b-z, and with V1 (same day's b1; day 1's b1).
  *Carries over* if at least five sixths are called walking (our block C mark, 5 of 6), pooled; *does not* below.
- **False alarms:** nobody windows where J1b-z fires (50 s, plain), and where the projection's J1b-z fires (120 s
  chunks); V1 on b2 and b3. Alarms per hour of nobody recording. *Carries over* if at most 5 % of the 50 s windows fire,
  pooled; *does not* above 5 %.
- **Sitting:** AUC of the sitting windows against the nobody windows (50 s), projection primary and plain secondary,
  permutation over whole recordings: by day (five sitting against three nobody recordings: 56 labellings, smallest
  p 0.018) and pooled across the three days. The cold-start calls on the projection and plain; the activity rule's call
  (still is right). *Carries over* if the pooled projection passes (AUC at least 0.80, p below 0.05); *does not*
  otherwise.
- **Lying:** the same against the nobody chunks (120 s). Our own finding is that lying is not seen (AUC 0.11-0.47): it
  *carries over* if the AUC is below 0.80; at or above 0.80 the lying person is seen there, unlike at home.
- **Distance (exploratory, under an assumption):** the frame of x, y, z is not documented. ASSUMPTION A1: the link runs
  along the x axis at y = 0 (documentation: transmitter and receiver on opposite sides of the room with the activity
  area between them; the labels' x spans 0 to 4.5 m and y -1.4 to 1.3 m around 0). Under A1, |y| is the walker's distance
  from the link line. Within each walking recording, per 200-packet window of the fast statistic, its lag-1 value against
  the walker's mean |y| in that window: Spearman per recording. *Carries over (under A1)* if at least 11 of the 14
  recordings correlate negatively (sign test p below 0.05). If A1 is wrong, this says nothing.

## S3, the receivers: per-field gain and the fixed pattern of S18

Nobody recordings only (3DO b1-b3 of three days, one receiver; Wallhack b1 of LOS and NLOS for each of its two systems),
next to ours computed with the same code (2026-12-20 01:39 baseline and 2026-12-21 #33, three links each):

- **(a) The field level ratio per packet** (mean amplitude of the legacy field over that of the HT field): median, and
  the share of packets more than 3 dB from the recording's median. Ours: orange steady near 0.53; yellow switching
  between about 0.52 and 1.05 in one packet of four. *The same behaviour* if 5 % or more of packets sit 3 dB or more off.
- **(b) The white floor** per field and with both fields scaled together (10 log10 of half the mean squared difference
  of consecutive packets). Ours: -27 to -29 dB per field, up to 13 dB higher scaled together. *The same behaviour* if
  scaling together raises it by 3 dB or more.
- **(c) The fixed pattern (S18's method):** per recording and field, the first component of each packet's deviation
  from the recording's mean shape (dB, per-field scaled); its share of the packet-to-packet deviation (ours: 37 % legacy,
  48 % HT); whether it is one pattern across their recordings (median |correlation| between recordings; ours 0.95-0.99);
  its |correlation| with ours (estimated on 2026-12-20 01:39, orange, per field, as in S18b); and the share of their
  packet-to-packet difference power that our fixed pattern removes (ours 31 % legacy, 48 % HT). *The same pattern as
  pink's* if the median |correlation| with ours is 0.8 or more in both fields; *a pattern of their own* if their
  recordings agree with each other (0.8 or more) but not with ours (below 0.5); *none* if the first component carries
  under 15 % or their recordings disagree (below 0.5); in between, said as it is.

## S4, Wallhack1.8k: our walking detector and J1b-z at 18 m, in a hallway and through four brick walls

Windows: each 2-minute file's 10-60 s (primary: exactly the activity rule's window for a 2-minute step) and 60-110 s
(secondary, a replication); the nobody recording in 50 s windows from 60 s.

Per scenario and system (LOS-BQ, LOS-PIFA, NLOS-BQ, NLOS-PIFA) and pooled over the four (our rule is never trained, so
"across scenarios" is the same rule everywhere), each as k of n with its exact 95 % interval:

- person windows (walking, and walking with arm-waving, separately and together) called present, and called walking;
- nobody windows called not present (false alarms);
- a two-class accuracy (nobody called not present, a person called walking), and the presence accuracy;
- for NLOS, the calls per room (rooms 1-5 at 1.8-16.6 m from the receiver), descriptive;
- V1 as secondary (thresholds from the nobody recording's 60-330 s, scored windows after 330 s).

*Carries over* if, per scenario and system, at least five sixths of the person windows are called walking and, pooled,
at most 5 % of the nobody windows fire. Next to their numbers with the caution that the tasks differ: theirs separates
walking from walking with arm-waving (three classes) on 4 s windows after training; ours makes two classes on 50 s
windows with no training at all.

## Code and libraries

- `phase1/analysis/extdata.py`: the reader (csv module only), with every format decision above in its docstring.
- To be written next: `2026-12-22_s2_3do.py`, `2026-12-22_s3_receivers.py`, `2026-12-22_s4_wallhack.py`; they import the
  frozen functions from `score_next_session.py` (and the exact interval from `score_helper_and_second_place.py`) and run
  on the same Python as the frozen scorers (`~/.venvs/csi-wifi`, numpy 2.5.5), with `-I` so that nothing is imported from
  the data folders.
- The three libraries (scikit-learn 1.10.0, matplotlib 3.11.2, umap-learn 0.6.1, with numpy pinned to the same 2.5.5)
  are in a separate environment `.venv-ml/` inside the project folder (ignored by git; versions in
  `requirements-ml.txt`). The frozen scorers and their tests keep `~/.venvs/csi-wifi`.
