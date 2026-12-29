# Part B, group 3 adaptation note: CSI-Bench, every drawn task, structure only (2026-12-23, about 03:45)

**Exploratory.** Written before any of these tasks is scored. The breathing files of home E09 were scored before
(37eb62c, da31b79).
- **What was looked at:** the README, the paper's text (arXiv 2505.21866, read by a helper; quoted where used), the
  sample descriptions (labels as text), and the shapes of files on disk.
- The files come through the user's own run (tools/kaggle_fetch.py) in the drawn list's order: breathing, room
  localisation, activity and distance, motion source. At about 8 files a minute it ends around 17:00.
- The walking cut's scoring is fixed in 4161167.

## The tasks and what they can score

| Task | Labels | Places | Rate and length (paper) | Shape on disk | Questions |
|---|---|---|---|---|---|
| Breathing | empty / asleep | homes E09, E10, bedroom E05; deployments (line of sight or not, fan on or off, positions); E10 has dates | 30 a second, 10 s | (subcarriers, 300, 1): one device per sample | 1, 4 (a sleeper); C4 by dates (E10) |
| Room localisation | empty; one person walking in room 1, 2 or 3 (labels 1, 10, 100); two people in two rooms (11, 101, 110) | 6 places: E01, E03, E04, E06, E07, E08 | 100 a second, 5 s | not yet seen; each sample names a triple of devices | 1, **2**, 5 (one or two walkers), walking cut |
| Activity and distance | walking, running, waving, jumping, seated breathing; 0.5-3.5 m | 7 places | 100 a second, 5 s | (56, 500, 1) checked on one file: one device | 3 (walking against sitting still), distance; **no empty class** |
| Motion source | human, pet, robot vacuum, fan | 10 places | 100 a second, 5 s | not yet seen | 1: does our rule fire on what is not a person (no empty class, so the no-setup rule only) |

## Question 2 in room localisation: what its links are, and what it allows (fixed now)

**What is known:**
- Six places. The paper says homes, "three rooms per home are labeled for occupancy", and the users annotated their
  room by hand.
- Each sample names three devices (for example "EchoShow8-5G_AppleHomePod-5G_EchoSpot-5G"). If its array has three
  channels, that is **three simultaneous links**.
- **The paper does not say where the devices sit:** not one per room, and not which device faces which room. That is
  checked on the first files that land, before scoring. If a sample holds one device only, (i) and (ii) cannot apply.

**Which rules it allows:**
- **(i) Our untrained room rule (the room = the link with the strongest fast statistic).** It applies only if a sample
  holds three links. The device-to-room assignment is not given, so it is fixed at set-up: in each home, the
  permutation of the three devices over the three rooms that names the most of the first 40 % of one-person samples
  right. This is the counterpart of writing down which board sits at which room's door, as we do at home. It is then
  scored on the other 60 %.
- **(ii) Rule H** (each link ranked among the home's own walking samples, no labels), with the same assignment, scored
  the same way.
- **(iii) A model trained in that home** (a logistic regression on the three links' statistics), trained leaving one
  recording session out (the sample descriptions' "session"). This is their task, not our method. It is reported as
  an upper bound only.
- **If the files show one device per sample, only (iii) applies, said plainly.** Then this set cannot show our room
  rule at a new place, and B4's row for question 2 says so.

**Scored:**
- one person: the room named, against chance 1/3;
- two people in two rooms: both rooms named by the two strongest links, against chance 1/3;
- per home, then the mean.

## Adaptation (as for the other sets)

- Each device's amplitudes, each sample divided by its mean.
- Times evenly spread over 5 s (100 a second) or 10 s (30 a second, breathing).
- At 100 a second: the fast statistic and the slow ones (5 s, 20 blocks); at 30 a second: the slow ones only.
- **Places:**
  - breathing: deployment x device;
  - localisation: place x band;
  - activity: place x device;
  - motion source: place.
- T1 is the first 40 % of a place's empty samples, where it has any.

## Addendum, before room localisation is scored (2026-12-23, about 05:13): what a sample holds

The first room-localisation files have landed (structure only).
- Each sample's `CSI_amps` is (168, 500, 1) at 2.4 GHz.
- The 168 subcarriers are **the three named devices side by side, 56 each.** Their levels step at 56 and 112, and the
  three blocks' per-sample means over time are nearly unrelated (correlations 0.15, -0.02, 0.03 on the first file).
- So a sample holds **three simultaneous links**, in the order of the device names. At 5 GHz, 2,496 = 3 x 832 is read
  the same way.

**Consequence, as fixed above:** (i) our untrained strongest-link rule and (ii) rule H both apply, with the
device-to-room assignment set at set-up from the first 40 % of one-person samples per home; (iii) is an upper bound
only. The reader splits each sample into its three links.

## Addendum 2, before homes E07 and E08 are scored (2026-12-23, about 09:23): 150 points per sample, so 30 a second

**What the files show (structure only):**
- Every E07 file (234 of the 236 drawn) and the first E08 files hold `CSI_amps` of (2496, 150, 1).
- That is three devices side by side, 832 subcarriers each, but with 150 time points, not 500.
- E01, E03, E04 and E06 hold (168, 500, 1).

**What the paper says** (arXiv 2505.21866 v2, read by a helper):
- Localisation samples are 5 s long (Secs. 4.2 and 5.1).
- The localisation hardware runs "at 30 or 100 Hz" (A.7).
- E07's and E08's rate is not stated.
- 150 points over 5 s is 30 a second. That is the reading taken here.

**By this note's rule ("at 30 a second: the slow ones only"), our fast statistic is not computed for E07 and E08.** So
these cannot be scored there:
- question 2 with the rules unchanged (the strongest fast statistic), and rule H on it;
- the one-or-two-rooms cut;
- C9's walk-based centres;
- the walking-cut fair test, which stays at one fair test (the office).

**Presence is scored as fixed for 30 a second:**
- T0 uses only the slow statistic's z.
- V1 uses only the slow statistic, from the first 40 % of each home's empty samples in recording order.
- Both are scored on the rest.

**The reader now takes the rate from each sample's length (the paper's 5 s; 10 s for breathing):**
- Every file read before is unchanged. 25 E04 files recomputed give identical values.
- E07 and E08 are read at 30 a second.
- Their 5 s samples hold 150 packets, under the 200 the fast statistic needs. So for these slow-only samples the
  reader's packet minimum is 20. The slow statistic still needs its 20 quarter-second blocks.

**Not run unless asked: a room reading on the slow statistic.**
- The room is the link with the strongest slow statistic, with the same set-up assignment, and rule H is applied to
  the slow statistic.
- The trained ceiling uses the slow and projection statistics.
- This is a different rule from our registered one. It is written down here, before E07 and E08 are seen for rooms.

## Addendum 3, the slow-statistic room reading as it will be run (2026-12-23, about 09:31, before any of it is scored)

It has two conditions. **Every number from it is labelled "not the registered rule; a
slow-statistic reading fixed on 23 December before scoring".**

**The reading** (addendum 2, made exact):
- **(i)** The room is the link with the strongest slow statistic. The device-to-room assignment is the permutation that
  names the most of the first 40 % of one-person samples right, in session order, by the slow statistic. It is scored
  on the other 60 %.
- **(ii)** Rule H on the slow statistic: each link's slow value is ranked among that link's own values over the home's
  walking samples. Its assignment is set the same way.
- **(iii)** The ceiling: a logistic regression on the three links' slow and projection statistics, trained in the
  home, five folds grouped by session.
- Two walkers in two rooms: both rooms come from the two strongest links, as before.

**First, where the registered rule can also be scored, on the same samples:**
- E01 and E04 at their own 100 a second (addendum 2 fixes no thinning).
- Added now, before any score: E01 and E04 thinned to 150 evenly spaced points per 5 s sample (30 a second), the
  condition of E07 and E08.
- Our house: every walking 10 s window of rooms A-C in A2's windows (the four sessions), with the installation's
  board-to-room mapping. The Hallway has no board.

**The read:**
- The slow reading is called clearly worse if, on the same samples, it is lower than the registered rule by more than
  0.05 in at least two of the three places (E01, E04, our house; each the mean over its bands).
- If so, E07's and E08's numbers are a floor, not an estimate.

**Then E07 and E08**, unchanged.

**Script:** `phase1/analysis/2026-12-23_q2_slow_reading.py`. The reader's thinning is an option (`CSIB_THIN30`) that
changes nothing unless it is set.

## Addendum 4, before the activity set is scored (2026-12-23, about 13:18)

**What the files show (structure only):**
- 1,603 of the 1,635 drawn files are in.
- They cover 7 places (E01-E06, E27) and 10 devices (smart plugs, speakers, an HP laptop).
- Every sample is one device's link at 100 a second over 5 s: 500 points, 56 subcarriers (the HP has 232).
- **Activities:**
  - walking at 0.5, 1.5, 2.5 and 3.5 m from the device (the four "walking cases");
  - running, jumping, waving and seated breathing, all at 1.5 m.
- There is no empty class.

**A reader fix:**
- In the drawn list, a Multitask row's label field holds the distance, and its activity is the cell's third part.
- The reader had taken the distance as the label. It now takes the activity from the cell and the distance from that
  field.
- Nothing from this set had been scored.

**Places:** there are about 3 samples per activity per device. So a place is scored with its devices pooled (each sample
is one device's link), not per device as this note first said.

**Scored, as this note and the sampling rule fixed** (question 3, and how far away a person is seen):
- **Walking against sitting still:** walking at all four distances against seated breathing, with our fixed walking cut
  (fast statistic above 0.05). Per place and pooled: walking found, sitters called walking, and balanced accuracy. As
  in C8, the fast statistic is used alone.
- **Labelled secondary:** walking against every other activity. Running, jumping and waving count as not walking.
- **By distance:** walking found at 0.5-3.5 m, with the median fast statistic. This is how far from a device a walker
  is seen.
- **The seated person** found by the no-setup rule (J1b-z above 5 on the fast or the slow statistic). There is no empty
  class, so there is no false-alarm rate: found only.
- **Not run:** the walk-based cut cannot be set without an empty class, and T3 is not run.
