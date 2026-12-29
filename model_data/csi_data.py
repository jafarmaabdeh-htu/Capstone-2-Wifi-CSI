"""Loads the project's own WiFi CSI recordings for models. Needs numpy only.

    from csi_data import steps, feature_table, load_step

    X, y, rows = feature_table(link=3)          # ten values per window and the state: goes straight into scikit-learn
    rows = steps(state="walking", room="Room A")
    t, seq, csi = load_step(rows[0], link=3)    # the packets of one step: times, counters, (packets, 108) complex values

Steps of the blind tests and excluded steps are left out unless you ask for them, for example use=("open", "blind").
Links: 1 = orange (Room C's door), 2 = white (Room B's door), 3 = yellow (Room A's door).
"""
import csv
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EXPORT = HERE.parent / "phase1" / "export"
STATES = ["empty", "walking", "standing", "sitting", "lying"]
FEATURES = ["F1", "F2", "F3", "F4", "band_0.08-0.15", "band_0.15-0.30", "band_0.30-0.50", "band_0.50-0.80", "band_0.80-1.20", "band_1.20-2.0"]


def _read(name, use, **want):
    """rows of a table; every named column must hold the given value, or one of the given values"""
    use = (use,) if isinstance(use, str) else tuple(use)
    if not set(use) <= {"open", "blind", "excluded"}:
        raise ValueError("use is 'open', 'blind' or 'excluded', or several of them")
    want = {k: {str(v)} if isinstance(v, (str, int, float)) else {str(x) for x in v} for k, v in want.items() if v is not None}
    with open(HERE / name, newline="") as fh:
        rows = list(csv.DictReader(fh))
    unknown = set(want) - set(rows[0])
    if unknown:
        raise ValueError(f"no column {sorted(unknown)} in {name}")
    return [r for r in rows if r["use"] in use and all(r[k] in v for k, v in want.items())]


def steps(use="open", **want):
    """rows of steps.csv, for example steps(state=["sitting", "lying"], room="Room B")"""
    return _read("steps.csv", use, **want)


def feature_table(use="open", link=3, **want):
    """X (windows, 10), y (the states) and the rows of features.csv, for example feature_table(session_no=[1, 3, 4])"""
    rows = _read("features.csv", use, link=link, **want)
    X = np.array([[float(r[k]) for k in FEATURES] for r in rows]).reshape(-1, len(FEATURES))
    return X, np.array([r["state"] for r in rows]), rows


def packets(row, link):
    """one step's packets on one link as the project's code takes them: (t, seq, csi), and the step's start and stop"""
    path = EXPORT / row["file"]
    if not path.exists():
        raise FileNotFoundError(f"{path} is not here yet. Get it with: python model_data/download.py {row['session'][:10]}")
    with np.load(path) as z:
        if f"tx{link}_t" not in z:
            raise ValueError(f"step {row['step']} of {row['session']} has no data from link {link}")
        iq = z[f"tx{link}_iq"].astype(np.float32)
        d = z[f"tx{link}_t"], z[f"tx{link}_seq"].astype(np.int64), (iq[..., 0] + 1j * iq[..., 1]).astype(np.complex64)
        return d, {"t_start": float(z["span"][0]), "t_stop": float(z["span"][1])}


def load_step(row, link=3):
    """t (seconds from the step's start), the packet counter and the complex CSI (packets, 108), for the part of the step
    in which its label holds"""
    (t, seq, csi), g = packets(row, link)
    t = t - g["t_start"]
    m = (t >= float(row["from_s"])) & (t <= float(row["to_s"]))
    return t[m], seq[m], csi[m]
