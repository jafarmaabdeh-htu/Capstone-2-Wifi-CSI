# Data

This page lists the recordings, says where they are and how to unpack them, and links the public datasets that were
used for comparison.

## Our recordings

There are 11 recordings, made at one home between 19 and 28 December 2026, with one person. Each has two parts:

- **The raw recording**, `<name>.csi.txt`: every line the receiver sent over USB, with the computer's time in front. The
  line format is in `firmware/README.md`. Together they are 4.4 GB, which is too large for a Git repository, so they are in
  the release **[recordings-2026-12-28](https://github.com/jafarmaabdeh-htu/Capstone-2-Wifi-CSI/releases/tag/recordings-2026-12-28)**, one compressed file each.
- **The session file**, `phase1/data/<name>.json`: the labels, times, notes and settings. These are small and are in this
  repository, together with the label corrections and the results the page saved.

| Recording | Session | Time (local, UTC+3) | What it holds | Size | Compressed |
|---|---|---|---|---|---|
| `2026-12-19_211058_room_test` | - | 19 Dec, 21:10 to 21:34 | First tests with the room demo page. No labelled steps. | 55 MB | 19 MB |
| `2026-12-20_001437_room_test` | - | 20 Dec, 00:14 to 00:34 | Room demo page again. No labelled steps. | 28 MB | 11 MB |
| `2026-12-20_003531_session` | - | 20 Dec, 00:35 to 01:37 | First use of the session page: 2 empty-house recordings, 5 walks. | 383 MB | 151 MB |
| `2026-12-20_013941_session` | 1 | 20 Dec, 01:39 to 02:05 | 1 empty-house recording, 2 walks. | 159 MB | 63 MB |
| `2026-12-20_020702_session` | 1 | 20 Dec, 02:07 to 03:22 | 2 empty-house recordings, 8 walks. | 458 MB | 183 MB |
| `2026-12-20_222340_session` | 2 | 20 Dec, 22:23 to 23:19 | 1 empty-house recording, 15 one-minute blind tests. | 329 MB | 134 MB |
| `2026-12-21_223210_session` | 3 | 21 Dec, 22:32 to 22 Dec, 02:04 | 64 steps: walking, standing, sitting, lying and empty house, in three rooms and the hallway. | 1,298 MB | 538 MB |
| `2026-12-24_205425_session` | 4 | 24 Dec, 20:54 to 25 Dec, 00:22 | 40 steps: movement at measured distances, small natural movements while sitting and lying, empty house. | 1,249 MB | 536 MB |
| `2026-12-27_075940_session` | - | 27 Dec, 07:59 to 08:05 | A 6-minute start without labelled steps, on the morning when two antennas were found cut. | 12 MB | 5 MB |
| `2026-12-27_084520_session` | 5 | 27 Dec, 08:45 to 10:47 | The registered blind test in Room A: 28 trials, plus the empty-house recording and the set-up walk. | 255 MB | 90 MB |
| `2026-12-28_053714_session` | 6 | 28 Dec, 05:37 to 13:01 | The second registered session in Room A: 14 trials, recorded until 06:56. The page then stayed open until 13:01. | 215 MB | 76 MB |

The session numbers are the ones used in `docs/results/2026-12-28_review_checks.md`. The two registered blind sessions
are described in `docs/results/2026-12-26_blind_test_preregistration.md` and `docs/results/2026-12-27_rc_registration.md`.

### Unpacking them

The scripts expect the unpacked files in `phase1/data/`. On macOS or Linux, with the
[GitHub command line tool](https://cli.github.com), from the folder of this repository:

```bash
gh release download recordings-2026-12-28 --pattern '*.csi.txt.bz2' --dir phase1/data
```

```bash
bunzip2 phase1/data/*.csi.txt.bz2
```

```bash
cd phase1/data && shasum -a 256 -c SHA256SUMS
```

The last command checks every file against the original. Without the tool, download the files from the release page in a
browser. On Windows, 7-Zip opens `.bz2` files.

## Ready for models

[`model_data/`](model_data/README.md) has every labelled step of every session in one form: a table of the corrected
labels, a table of the values the models use, a loader, and an example that runs the project's models. It works without
any download.

The packets of the steps are NumPy files in the same release, one file per step. `python model_data/download.py` gets
them. They go to `phase1/export/`, and `docs/data_format.md` describes them.

| File in the release | What it holds |
|---|---|
| `phase1_export_npz.tar` | The four sessions of 20 December |
| `phase1_export_npz_2026-12-21.tar` | Session 3 |
| `phase1_export_npz_2026-12-24.tar` | Session 4 |
| `phase1_export_npz_2026-12-27.tar` | Session 5, the first registered blind test |
| `phase1_export_npz_2026-12-28.tar` | Session 6, the second registered blind test |
| `phase1_export_npz_unlabelled.tar` | The three recordings without labelled steps, each as one file |
| `phase1_export_blind.tar.bz2` | The blind trials of 27 and 28 December exactly as the scorers read them, without their truth, and the two keys that were joined afterwards |

`tools/export_session.py` makes the NumPy files from any raw recording. The blind files were made by
`phase1/analysis/2026-12-26_blind_export.py` and `phase1/analysis/2026-12-27_roomA_export.py`.

## Public datasets by other authors

These were used to test the same rules in other buildings. They belong to their authors and are not copied here. Please
get them from the source and follow their licences. The scripts look for them in `data/external/`. The files
`phase1/analysis/b_features/`, `b5_features/` and `c_features/` hold only the statistics computed from them.

| Dataset | Source | Licence at the source |
|---|---|---|
| 3DO (Strohmayer, Kampel) | [Zenodo 10925351](https://doi.org/10.5281/zenodo.10925351) | CC BY 4.0; the authors ask for non-commercial research use and a citation |
| Wallhack1.8k (Strohmayer, Kampel) | [Zenodo 13950918](https://doi.org/10.5281/zenodo.13950918) | CC BY 4.0; the authors ask for non-commercial research use and a citation |
| TU Wien through-wall activity with the ESP32 (Strohmayer, Kampel) | [Zenodo 8021099](https://doi.org/10.5281/zenodo.8021099) | CC BY 4.0; the authors ask for non-commercial research use and a citation |
| Intel Wi-Fi CSI respiratory sensing (Zhu) | [Zenodo 20122379](https://doi.org/10.5281/zenodo.20122379) | CC BY 4.0 |
| ESP32-C3 home mesh, week 1 (Rodrigues) | [Zenodo 18486250](https://doi.org/10.5281/zenodo.18486250) | CC BY 4.0 |
| Brescia, 0 to 5 people (Tonini and others) | [Zenodo 14651521](https://doi.org/10.5281/zenodo.14651521) | CC BY-SA 4.0 |
| Exposing the CSI, scenario 6 (Cominelli and others) | [Zenodo 7751909](https://doi.org/10.5281/zenodo.7751909) | CC BY-SA 4.0 |
| ESP32-S2 lab, three weeks (Brunello and others) | [Zenodo 14212401](https://doi.org/10.5281/zenodo.14212401) | CC BY-NC 4.0 |
| WiMANS (Huang and others) | [Kaggle shuokanghuang/wimans](https://www.kaggle.com/datasets/shuokanghuang/wimans) | CC BY-NC-SA 4.0 |
| CSI-Bench (Zhu and others) | [Kaggle guozhenjennzhu/csi-bench](https://www.kaggle.com/datasets/guozhenjennzhu/csi-bench) | CC BY-NC-ND 4.0 |
| WiCount (Zhao and others) | [Hugging Face RS2002/WiCount](https://huggingface.co/datasets/RS2002/WiCount) | none stated |

The plans and adaptation notes in `docs/results/` say which files of each dataset were used, and `tools/kaggle_fetch.py` downloads the
WiMANS and CSI-Bench files that were drawn.

## What is not in this repository

- **The work log and the drafts.** Personal messages quoted in the other working notes were taken out as well. No rule,
  plan, number or result was changed, and every file whose checksum is registered is exactly the original.
- **The local commit history.** The documents cite commits of the original folder by their short number, as the record
  of which plan was written before which recording. `docs/commit_dates.tsv` gives the date and time of each one.
- Two draft branches that were never merged, the Python environments and the firmware's build output.
