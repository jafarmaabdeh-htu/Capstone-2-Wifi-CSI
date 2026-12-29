# CSI-Bench: the sampling rule, written before any data file is drawn (2026-12-23, about 01:37)

**Exploratory.** CSI-Bench (Kaggle guozhenjennzhu/csi-bench, CC BY-NC-ND 4.0; cite Zhu et al., NeurIPS 2025). The
files are downloaded with a Kaggle account.

## What the README, the listing and the sample descriptions show (read as data only)

- 81.5 GB in all, by task: Multitask (activity, proximity, identity), BreathingDetection, FallDetection,
  Localization, MotionSourceRecognition, RawContinuousRecording.
- One HDF5 file per sample. Checked on one file: `CSI_amps`, 56 subcarriers x 500 samples x 1 antenna, so 5 s at
  100 a second.
- **The devices are commercial:** smart plugs, smart speakers, mesh routers, an HP laptop. **There is no ESP32-S3**
  (the first preference), so none can be preferred. The layout does allow a choice by device and place.
- **The tasks that serve the five questions:**

| Task | Labels | Places | Use |
|---|---|---|---|
| BreathingDetection | empty / a person sleeping | 2 homes (E09, E10) and one bedroom (E05); line of sight or not, a fan on or off, near a fridge, a faucet, a table; many days in 2022-23 | 1 and 4: an empty place against a still, lying person |
| Localization | empty / one walker / two walkers, with zone codes | 6 places, 2.4 and 5 GHz, three devices per sample (three links) | 1; 2 (zones with three links); 5 (one against two walkers) |
| Multitask (activity and proximity) | walking, running, waving, jumping, seated breathing; distance 0.5-3.5 m | 7 places, 10 devices | 3 (walking against sitting still); how far from the device a person is seen |
| MotionSourceRecognition | human / pet / robot vacuum / fan | 10 places | 1: does our rule fire on movement that is not a person |

FallDetection is not taken.

## The rule (script `phase1/analysis/2026-12-23_csibench_sample.py`, fixed seed 20261223, reads only the sample descriptions)

For each task, cells as below. Within a cell, a random draw, so dates, devices and people spread.

| Task | Cell | Files per cell |
|---|---|---|
| BreathingDetection | place x deployment x label | up to 100 |
| Localization | place x band x label | up to 60 |
| Multitask | place x band x activity x distance | up to 15 |
| MotionSourceRecognition | place x label | up to 80 |

- The list of files taken is kept beside this note (`2026-12-23_csibench_files_taken.tsv`).
- **Checks:** each file's size against the listing where the listing gives it (Kaggle gives no checksum). Every file
  is opened as HDF5 with h5py, reading arrays only.
