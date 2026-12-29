# Part B, group 3 adaptation note: WiMANS, the files on disk, structure only (2026-12-23, about 01:57)

**Exploratory.** Written before scoring. No statistic split by label has been looked at. What was looked at:
- annotation.csv (labels as text);
- the shape and packet count of each file;
- the share of all-zero packets in 50 files.

The sampling rule is `2026-12-23_wimans_sampling_rule.md` (f6d646f, before drawing); the files drawn are in
`2026-12-23_wimans_files_taken.tsv`.

## What is on disk (the download paused at 01:53)

- 589 of the 1,725 drawn files: every drawn classroom sample, 2.4 and 5 GHz, 0-5 people, plus 14 empty-room empty
  samples.
- So this note and its scoring cover **one place, the classroom**, as two bands.
- The empty room and the meeting room come only if the download resumes.

**Each file:** amplitude, float32, shape (packets, 3 transmit antennas, 3 receive antennas, 30 subcarriers).
- 2,400-2,999 packets in 3 s, so about 800-1,000 a second.
- No time column; no all-zero packets in the 50 files checked.
- Hardware per the WiMANS paper: Intel 5300 cards.

## Adaptation (as the plan says)

- **Links:** each of the 9 transmit-receive antenna pairs is a link; our rules take the best of them, as for the other
  sets. They share one transmitter and one receiver, so this is one place-link seen nine ways.
- **Amplitude:** per packet, each pair's 30 subcarriers divided by their mean (our per-field scaling).
- **Times:** the packets are taken as evenly spread over the sample's 3 s, since no time is given.
- **Rate:** thinned to about 100 a second by keeping every k-th packet, with k = the packet count / 300, rounded.
- **Window:** the whole 3 s sample. As the plan says for samples under 5 s, only the fast statistic (200 packets, by
  50, the median) and its J1b-z z.
  - No slow statistic, no quiet-second share, no level.
- **Places:** "WiMANS classroom 2.4 GHz" and "WiMANS classroom 5 GHz". T1 uses the first 40 % of that place's empty
  samples, in label order. The 14 empty-room samples are kept for a later group, not scored now.
- **Labels:**
  - count = number_of_users;
  - 0 = "nobody";
  - one person: "walking" (walk), "still" (nothing), "sitting down", "lying down", "standing up", or the other action's
    name;
  - 2-5 people: "N people, all still", "N people, all walking" or "N people, mixed".

## Questions it scores

- **1:** 0 against 1 or more, at T0, T1 and T3.
- **3:** one person walking against one person doing anything else.
- **4:** one person standing still ("nothing") against the empty classroom. Sitting down and lying down are
  movements, reported apart, never as postures.
- **5 (B3):** the fast statistic relative to T1, per count 0-5.
  - AUC per neighbouring pair;
  - the same among the all-still samples and among the all-walking samples, so moving and still people are counted
    apart.

## Addendum, before the other two rooms are scored (2026-12-23, about 02:32)

The user's own download (tools/kaggle_fetch.py) is bringing the drawn files of the empty room and the meeting room.
They are read and scored exactly as above:
- the same 9 antenna pairs, scaling, thinning and labels;
- each room and band its own place, with its own T1 from the first 40 % of its empty samples;
- the classroom's results do not change.

The plan's thinning (keep every k-th packet) stays the main reading. The packet-averaged reading (post hoc in the
classroom) is reported beside it, labelled post hoc.
