"""K1 (exploratory): what made the redone originals 9, 13 and 17 move? Body movement in the room (on the room's own link,
no loss) or a receiver-side effect of the Mac's Wi-Fi (all links at once, with loss)? Tonight's raw-stream trace and cache.
The Mac's Wi-Fi was on until 00:28 (D-039): baseline, Empty test 1 and steps 3-28 were recorded with it on."""
import importlib.util, sys
from datetime import datetime
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
STAMP = "2026-12-21_223210"; OWN = {"Room C": 0, "Room B": 1, "Room A": 2}; WIFI_OFF = datetime(2026, 12, 22, 0, 28).timestamp()
d = nt.load(Path(sys.argv[1]) / f"rawtrace_{STAMP}.npz"); c = ampcache.load(Path(sys.argv[2]), STAMP)
_, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
byid = {g["id"]: g for g in segs}; thr = d["thr"]
def describe(g, a=None, b=None):
    a = g["t_start"] + 10 if a is None else a; b = g["t_stop"] if b is None else b
    sel = (d["t"] >= a) & (d["t"] <= b); F = d["fast"][sel]; L = d["loss"][sel]; up = F > thr
    own = OWN.get(g.get("place")); runs = []
    anyup = up.any(1)
    for i, x in enumerate(anyup):
        if x and (i == 0 or not anyup[i - 1]): runs.append(1)
        elif x: runs[-1] += 1
    allup = up.all(1).sum() / max(anyup.sum(), 1)
    cc = np.corrcoef(np.nan_to_num(F.T)) if len(F) > 5 else np.full((3, 3), np.nan)
    lc = [np.corrcoef(np.nan_to_num(F[:, k]), np.nan_to_num(L[:, k]))[0, 1] for k in range(3)]
    rs = []
    for tx in (1, 2, 3):
        t, _, r, _ = ampcache.window(c, tx, a, b); rs.append(np.median(r) if len(r) else np.nan)
    s50 = nt.slow_lag1(d, g["t_start"] + 10, g["t_start"] + 60)
    return dict(share=up.mean(0), med=np.nanmedian(F, 0), mx=np.nanmax(F, 0), loss=np.nanmean(L, 0), lossmax=np.nanmax(L, 0), allup=allup,
                runs=(len(runs), np.median(runs) / 2 if runs else 0, max(runs) / 2 if runs else 0), cc=(cc[0, 1], cc[0, 2], cc[1, 2]), lc=lc, rssi=rs, slow=s50, own=own)
print(f"motion thresholds per link (nobody-home 99th pct of the 2 s lag-1): TX1 {thr[0]:+.3f}, TX2 {thr[1]:+.3f}, TX3 {thr[2]:+.3f}")
pairs = [(9, 29), (13, 30), (17, 31), (18, 32)]
for o, r in pairs:
    for sid in (o, r):
        g = byid[sid]; x = describe(g)
        wifi = "Wi-Fi on" if g["t_start"] < WIFI_OFF else "Wi-Fi off"
        print(f"#{sid:2d} {g['place']} {g['act']:8s} {datetime.fromtimestamp(g['t_start']):%H:%M:%S} ({wifi}{', ORIGINAL' if sid == o else ', redo'}): "
              f"moving ticks per link TX1/TX2/TX3 " + "/".join(f"{100 * v:.0f}%" for v in x["share"]) + f" (own TX{x['own'] + 1 if x['own'] is not None else '-'}); "
              f"median fast " + "/".join(f"{v:+.3f}" for v in x["med"]) + "; max " + "/".join(f"{v:+.2f}" for v in x["mx"]))
        print(f"      loss mean " + "/".join(f"{100 * v:.1f}%" for v in x["loss"]) + " (max " + "/".join(f"{100 * v:.0f}%" for v in x["lossmax"]) + f"); all three links up together in {100 * x['allup']:.0f}% of moving ticks; "
              f"fast corr between links {x['cc'][0]:+.2f}/{x['cc'][1]:+.2f}/{x['cc'][2]:+.2f}; fast vs loss corr per link " + "/".join(f"{v:+.2f}" for v in x["lc"])
              + f"; runs {x['runs'][0]} (median {x['runs'][1]:.1f} s, longest {x['runs'][2]:.1f} s); slow 50 s " + "/".join(f"{v:+.2f}" for v in x["slow"]) + "; RSSI " + "/".join(f"{v:.0f}" for v in x["rssi"]))
# Part 1 overall: does the Mac's Wi-Fi inflate the fast statistic? Empty test 1 (on) vs Empty test 2 (off); still steps on vs off
print("\nWi-Fi on vs off with nobody home and in still steps (median fast per link, mean loss):")
for sid in (1, 2, 33):
    g = byid[sid]; x = describe(g, g["t_start"], g["t_stop"])
    print(f"  #{sid} nobody home {'Wi-Fi on' if g['t_start'] < WIFI_OFF else 'Wi-Fi off'}: median fast " + "/".join(f"{v:+.3f}" for v in x["med"]) + ", moving ticks " + "/".join(f"{100 * v:.1f}%" for v in x["share"])
          + ", loss " + "/".join(f"{100 * v:.1f}%" for v in x["loss"]) + ", fast vs loss corr " + "/".join(f"{v:+.2f}" for v in x["lc"]))
for act in ("standing", "sitting", "lying", "walking"):
    on = [describe(g) for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == act and g["t_start"] < WIFI_OFF]
    off = [describe(g) for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == act and g["t_start"] >= WIFI_OFF]
    f = lambda xs, k: np.mean([x[k] for x in xs], 0) if xs else np.full(3, np.nan)
    print(f"  {act:8s}: Wi-Fi on {len(on):2d} steps: moving share " + "/".join(f"{100 * v:.0f}%" for v in f(on, 'share')) + ", loss " + "/".join(f"{100 * v:.1f}%" for v in f(on, 'loss'))
          + f" | Wi-Fi off {len(off):2d} steps: moving share " + "/".join(f"{100 * v:.0f}%" for v in f(off, 'share')) + ", loss " + "/".join(f"{100 * v:.1f}%" for v in f(off, 'loss')))
# per-tick relation over all of Part 1 still steps: is fast higher in ticks with loss?
sel = np.zeros(len(d["t"]), bool)
for g in segs:
    if g["kind"] == "teach" and g["id"] not in rep and g["act"] in ("standing", "sitting", "lying") and g["t_start"] < WIFI_OFF:
        sel |= (d["t"] >= g["t_start"] + 10) & (d["t"] <= g["t_stop"])
for k in range(3):
    L = d["loss"][sel, k]; F = d["fast"][sel, k]; hi = L >= 0.05; lo = L < 0.02
    print(f"  still steps with Wi-Fi on, TX{k + 1}: median fast in ticks with loss >= 5 % {np.nanmedian(F[hi]):+.3f} (n={hi.sum()}), with loss < 2 % {np.nanmedian(F[lo]):+.3f} (n={lo.sum()}); "
          f"moving share {100 * np.mean(F[hi] > thr[k]):.0f}% vs {100 * np.mean(F[lo] > thr[k]):.0f}%")
