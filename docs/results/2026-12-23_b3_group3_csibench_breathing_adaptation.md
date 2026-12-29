# Part B, group 3 adaptation note: CSI-Bench breathing files on disk, structure only (2026-12-23, about 02:02)

**Exploratory.** Written before scoring. No statistic split by label has been looked at. What was looked at:
- the sample descriptions (labels as text);
- each file's array shape.

The sampling rule is `2026-12-23_csibench_sampling_rule.md` (0f9f859, before drawing). No Kaggle call is made for this
note: these are the 419 files that were already on disk when the download paused at 01:53.

## What is on disk

- **Home E09:**
  - line of sight, fan off: 100 "sleep" and 100 "empty" samples. Four smart speakers (Echo Dot 2nd and 3rd
    generation, Echo Plus, Nest Hub), each a link to the home's router.
  - line of sight, fan on: 100 "sleep", no empty sample on disk.
  - not in line of sight, fan off: 19 "empty", no sleep sample on disk.
- **Bedroom E05 ("crossbed", a Lyra router):** 100 "sleep", no empty sample. It is not scored.
- **Each file:** `CSI_amps`, (subcarriers, 300, 1), float32. The subcarriers are 240 or 112 (E09) and 416 (E05).
  - Per the paper (arXiv 2505.21866, Secs. 3.2, 4.2, 5.1, A.6): breathing data are taken at 30 packets a second in
    10 s windows, so 300 = 10 s at 30/s.
  - The "sleep" class is recorded overnight during natural sleep. The paper does not say "bed", but a sleeping person
    is the closest public match to our lying person.

## Adaptation (as the plan says)

- **Amplitude:** each packet's subcarriers divided by their mean.
- **Times:** evenly spread over 10 s.
- **Rate 30/s:** below about 50/s, so **no fast statistic.** The plain slow statistic and the projection (4 Hz blocks,
  40 per window) and their J1b-z z.
- **Window:** the whole 10 s sample.
- **Places:** each (deployment, device) of E09 is its own place-link, because its samples come from one device's
  link. T1 uses the first 40 % of that place's empty samples, by sample id.
- **Scored:**
  - **4 (and 1):** a sleeping person against the empty home, line of sight with the fan off, per device and pooled:
    found at T0 and T1, AUC.
  - With the fan on there is no empty sample, so it is only how often the rules fire, with the fan's movement as a
    confound said plainly.
