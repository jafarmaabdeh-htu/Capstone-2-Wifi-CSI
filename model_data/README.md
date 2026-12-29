# Recordings ready for models

Every labelled step of every session, in one form that goes straight into a model.

## Try it (no download needed)

```bash
pip install -r model_data/requirements.txt
```

```bash
python model_data/example.py
```

This trains and tests the project's models on the two registered blind sessions and prints the numbers of the report. It
needs Python 3.12 or newer.

## Your own model, in four lines

```python
import sys; sys.path.insert(0, "model_data")
from csi_data import feature_table
X, y, rows = feature_table(link=3, session_no=[3, 4], room=["Room A", "none"])    # 10 values per window, and the state
model.fit(X, y)                                                                   # any scikit-learn model
```

## What is here

| File | What it holds |
|---|---|
| `steps.csv` | One row per step, with its label: 186 steps in 8 sessions |
| `features.csv` | The ten values the models use, for every step, window and link: 639 rows |
| `csi_data.py` | Loads both tables, and the packets of any step |
| `download.py` | Gets the packets of the steps, as NumPy files, from the release |
| `example.py` | The project's models, trained and tested |
| `build_tables.py` | How the two tables were made |

## The packets themselves

```bash
python model_data/download.py 2026-12-28
```

```python
from csi_data import steps, load_step
row = steps(state="walking", session_no=4)[0]
t, seq, csi = load_step(row, link=3)        # times (s), packet counters, (packets, 108) complex values
```

`python model_data/download.py` lists the sessions and their sizes, and `all` gets everything (1.8 GB). The files are
described in `docs/data_format.md`. Use the labels of `steps.csv`; each new folder also holds its own part of it as
`labels.csv`.

## Columns of `steps.csv`

- **`state`**: empty, walking, standing, sitting or lying. These are the corrected labels.
- **`use`**:
  - `open`: free for training and testing.
  - `blind`: a blind test, whose truth was added after the answers. The loader leaves these out unless you ask for them,
    so that nobody trains on them by accident. Sessions 5 and 6 are the registered tests, session 2 the page's live one.
  - `excluded`: deleted, recorded again, or a one-off test. `note` says why.
- **`room`, `mark`, `distance_m`, `distance_class`**: where the person was. The distance is measured from the board on
  that room's door (in the Entrance, from the receiver).
- **`movement`**: how the person moved, for example walking around the room or side steps on a mark.
- **`from_s`, `to_s`**: the part of the step in which the label holds. Six steps of session 4 have two rows: a minute of
  side steps, then a minute of standing.
- **`links`**: 1 = orange (Room C's door), 2 = white (Room B's door), 3 = yellow (Room A's door). Sessions 5 and 6 have
  link 3 only, because the other two antennas were cut.

In the empty recordings of sessions 1 to 3 the person was one floor up. From session 4 on they were out of the building.

## Columns of `features.csv`

The windows are 70 s long, from second 30 of the step on, as in the registered tests. Steps of a minute have one window,
from 10 to 55 s.

| Column | Meaning |
|---|---|
| `F1` | Fast level: how much the signal changes from packet to packet. Above 0.05 means walking |
| `F2` | Slow level in dB: how much slow movement there is |
| `F3` | Share of the slow signal between 0.10 and 0.50 Hz, where breathing lies |
| `F4` | Share of the 2 s pieces whose fast level is above 0.05 |
| `band_...` | Share of the slow signal in six frequency bands (Hz), as a base-10 logarithm |
| `r` | The slow level before it is turned into dB. The fixed rules use it; it is not one of the ten |

They are computed by the project's own code, `feats()` in `phase1/analysis/2026-12-27_ra.py`.
