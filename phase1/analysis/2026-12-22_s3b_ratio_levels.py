"""S3b (exploratory, POST HOC, descriptive: written after S3 (a) showed level ratios of about 0.26, 0.5 and 0.53 on
different receivers): where packets step off a recording's main legacy-to-HT level ratio, to which level, and how big is
the step? Nobody recordings: Wallhack1.8k's four, 3DO's three with steps (and d1/b1 without), ours 2026-12-21 #33
(orange, yellow).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s3b_ratio_levels.py phase1/analysis <3DO cache> <Wallhack cache>
"""
import sys, json
from pathlib import Path
import numpy as np
HERE = Path(sys.argv[1]); ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE)); import extdata, rawwin
G = rawwin.GOOD; LF = rawwin.LTF[G]
def levels(name, csi):
    A = np.abs(csi[:, G]).astype(float); r = A[:, LF == 0].mean(1) / np.maximum(A[:, LF == 1].mean(1), 1e-9); r = r[np.isfinite(r) & (r > 0)]
    d = 20 * np.log10(r / np.median(r)); off = np.abs(d) > 3; m1 = np.median(r[~off]); m2 = np.median(r[off]) if off.sum() else np.nan
    up = np.mean(d[off] > 0) if off.sum() else np.nan
    print(f"  {name:26s} main {m1:.3f} ({20*np.log10(m1):+.2f} dB); off {100*off.mean():4.1f} %: level {m2:.3f} ({20*np.log10(m2):+.2f} dB), step {20*np.log10(m2/m1):+.2f} dB (factor {m2/m1:.3f}), above the main {100*up:.0f} %")
WH = ROOT / "data/external/wallhack1.8k/unzipped/wallhack1.8k"; D3 = ROOT / "data/external/3DO/unzipped/3DO"
for sc in ("LOS", "NLOS"):
    for sy in ("BQ", "PIFA"): levels(f"Wallhack {sc}/{sy} b1", extdata.cached(WH / sc / sy / "b1.csv", sys.argv[3])["csi"])
for x in ("d3/b1", "d3/b2", "d1/b1"): levels(f"3DO {x}", extdata.cached(D3 / x / "csiposreg.csv", sys.argv[2])["csi"])
side = json.loads((ROOT / "phase1/data/2026-12-21_223210_session.json").read_text()); g = next(s for s in side["segments"] if s["id"] == 33)
D = rawwin.load((ROOT / "phase1/data") / side["raw_file"], [("p", g["t_start"], g["t_stop"])])["p"]
for tx, c in ((1, "orange"), (3, "yellow")): levels(f"ours #33 {c}", np.asarray(D[tx][2]))
