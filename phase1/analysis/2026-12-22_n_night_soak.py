"""Option N, a night with nobody downstairs (pre-registration section N, written 2026-12-22 about 11:50 before any
recording; frozen with that text): false alarms over hours, with the frozen functions and no pass mark.

One long recording (a Baseline with "manual (STOP)") in its own session; non-overlapping 50 s windows from 60 s after its
start to its end (the last packet if STOP was not pressed), ending early at the first two consecutive windows in which a
link brings less than half its usual packets (a cell ran out). Per window and link: J1b-z (100 fast, 500 slow shuffles;
the plain slow statistic and, separately, the smooth projection), the fast and slow statistics, loss and level.
PRIMARY: windows on which the registered cold-start rule fires (any link, fast or plain slow z above 5), with the exact 95 %
interval and as alarms per hour. SECONDARY: V1 with the first 10 minutes after the first 60 s as its baseline (median +
5 robust spreads of the best-of-3 fast and slow statistics of 50 s windows every 5 s), scored on the windows after it;
and the projection's J1b-z. Every alarm listed with its clock time, its links and the loss around it; link levels and
loss per hour as a description. Prediction written first: fewer than 1 % of windows. Amplitudes come from the amplitude
cache built from the night's raw file (per field; equal to the raw path within its float16 storage).

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_n_night_soak.py N_MAP.json CACHE_DIR [--dry-run-old-data]
N_MAP.json: {"session": "phase1/data/<stamp>_session.json", "segment": <id of the long Baseline>}
"""
import importlib.util, json, os, sys
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import ampcache  # noqa: E402
_h = importlib.util.spec_from_file_location("hs", HERE / "score_helper_and_second_place.py"); hs = importlib.util.module_from_spec(_h); sys.modules["hs"] = hs; _h.loader.exec_module(hs)
sns = hs.sns
assert os.environ.get("CSI_PERFIELD") == "1"
WIN, FROM, V1_SPAN, PRED = 50.0, 60.0, 600.0, 0.01
NAME = {1: "orange", 2: "white", 3: "yellow"}


def link_window(c, tx, a, b):
    t, seq, rssi, amp = ampcache.window(c, tx, a, b); seq = np.asarray(seq).astype(np.int64); o = np.argsort(seq, kind="stable")
    return np.asarray(t)[o], seq[o], np.asarray(rssi)[o], np.asarray(amp)[o]


def one(args):
    stamp, cache, a, b = args; c = ampcache.load(Path(cache), stamp); rng = np.random.default_rng(int(a) % 2 ** 31); out = {}
    for tx in (1, 2, 3):
        t, seq, rssi, amp = link_window(c, tx, a, b)
        if len(t) < sns.FAST_PKTS: out[tx] = dict(n=len(t)); continue
        zf, zs = sns.zlink_arrays(t, seq, amp, a, b, rng); zp = sns.zlink_arrays(t, seq, amp, a, b, rng, use_proj=True)[1]
        X = sns.blocks(t, amp, a, b)
        out[tx] = dict(n=len(t), zf=zf, zs=zs, zp=zp, fast=sns.fast_stat(amp, seq), slow=sns.lag1_mean(sns.highpass(X)) if len(X) >= 20 else np.nan,
                       loss=float(1 - len(seq) / max(seq[-1] - seq[0] + 1, 1)), rssi=float(np.median(rssi)))
    return a, out


def v1_values(args):
    stamp, cache, a, b = args; c = ampcache.load(Path(cache), stamp); f, s = [], []
    for tx in (1, 2, 3):
        t, seq, _, amp = link_window(c, tx, a, b)
        if len(t) < sns.FAST_PKTS: continue
        X = sns.blocks(t, amp, a, b); f.append(sns.fast_stat(amp, seq)); s.append(sns.lag1_mean(sns.highpass(X)) if len(X) >= 20 else np.nan)
    return max([x for x in f if np.isfinite(x)], default=np.nan), max([x for x in s if np.isfinite(x)], default=np.nan)


def main():
    args = sys.argv[1:]; dry = "--dry-run-old-data" in args; M = json.loads(Path(args[0]).read_text()); cache = Path(args[1])
    sp = ROOT / M["session"]; side = json.loads(sp.read_text()); stamp = sp.name[:17]
    g = next((x for x in side["segments"] if x["id"] == M["segment"]), None)
    if g is None or g.get("t_start") is None: print(f"STOP: segment #{M['segment']} not found"); sys.exit(2)
    if not dry and g["kind"] != "baseline": print(f"STOP: segment #{g['id']} is a {g['kind']}, option N records one Baseline"); sys.exit(2)
    if not (cache / stamp).exists(): ampcache.build(stamp, cache)
    c = ampcache.load(cache, stamp); t_end = g.get("t_stop")
    if t_end is None: t_end = max(float(c[tx][0][-1]) for tx in (1, 2, 3)); note_end = "STOP was not pressed: the last packet is the end"
    else: note_end = "ended by STOP"
    starts = list(np.arange(g["t_start"] + FROM, t_end - WIN + 1e-6, WIN))
    print("=" * 100)
    if dry: print("DRY RUN ON OLD DATA. NOT A RESULT.")
    print(f"Option N, a night with nobody downstairs: {sp.name} #{g['id']}, {datetime.fromtimestamp(g['t_start']):%Y-%m-%d %H:%M} to {datetime.fromtimestamp(t_end):%H:%M} ({note_end})")
    print("=" * 100)
    with Pool(8) as pool: res = dict(pool.map(one, [(stamp, str(cache), a, a + WIN) for a in starts]))
    usual = {tx: np.median([res[a][tx]["n"] for a in starts]) for tx in (1, 2, 3)}; end = len(starts)
    for k in range(len(starts) - 1):
        if any(res[starts[k]][tx]["n"] < 0.5 * usual[tx] and res[starts[k + 1]][tx]["n"] < 0.5 * usual[tx] for tx in (1, 2, 3)):
            end = k; break
    used = starts[:end]
    if end < len(starts): print(f"the usable night ends at {datetime.fromtimestamp(starts[end]):%H:%M}: a link brought less than half its usual packets in two windows in a row (a cell ran out?)")
    hours = len(used) * WIN / 3600
    fire = lambda a, k: any(res[a][tx].get(k, -np.inf) is not None and np.isfinite(res[a][tx].get(k, np.nan)) and res[a][tx][k] > sns.J1_Z for tx in (1, 2, 3))
    prim = [a for a in used if fire(a, "zf") or fire(a, "zs")]; proj = [a for a in used if fire(a, "zp")]
    lo, hi = hs.clopper_pearson(len(prim), len(used)) if used else (np.nan, np.nan)
    print(f"\nPRIMARY: the cold-start rule (J1b-z, fast or plain slow z above 5 on any link) fires in {len(prim)} of {len(used)} windows of 50 s "
          f"({100 * len(prim) / max(len(used), 1):.2f} %, exact 95 % interval {100 * lo:.2f}-{100 * hi:.2f} %), {len(prim) / max(hours, 1e-9):.2f} alarms an hour over {hours:.1f} hours; "
          f"predicted under {100 * PRED:.0f} % of windows: " + ("as predicted" if len(prim) / max(len(used), 1) < PRED else "NOT as predicted"))
    v1s = [a for a in np.arange(g["t_start"] + FROM, min(g["t_start"] + FROM + V1_SPAN, t_end) - sns.V1_WIN + 1e-6, sns.V1_STEP)]   # never past the recording's end
    with Pool(8) as pool: vv = pool.map(v1_values, [(stamp, str(cache), a, a + sns.V1_WIN) for a in v1s])
    thr = sns.v1_thresholds([x[0] for x in vv], [x[1] for x in vv]); after = [a for a in used if a >= g["t_start"] + FROM + V1_SPAN]
    bf = lambda a, k: max((res[a][tx][k] for tx in (1, 2, 3) if np.isfinite(res[a][tx].get(k, np.nan))), default=np.nan)
    v1 = [a for a in after if (bf(a, "fast") > thr[0]) or (bf(a, "slow") > thr[1])]
    lo2, hi2 = hs.clopper_pearson(len(v1), len(after)) if after else (np.nan, np.nan); lo3, hi3 = hs.clopper_pearson(len(proj), len(used)) if used else (np.nan, np.nan)
    print(f"secondary: V1 (thresholds fast {thr[0]:+.4f}, slow {thr[1]:+.4f} from the first 10 minutes) fires in {len(v1)} of {len(after)} later windows ({100 * len(v1) / max(len(after), 1):.2f} %, {100 * lo2:.2f}-{100 * hi2:.2f} %)")
    print(f"secondary: the projection's J1b-z fires in {len(proj)} of {len(used)} windows ({100 * len(proj) / max(len(used), 1):.2f} %, {100 * lo3:.2f}-{100 * hi3:.2f} %)")
    print("\nevery alarm (clock time; which reading; each link's z fast / plain slow / projection; loss):")
    for a in sorted(set(prim) | set(proj) | set(v1)):
        which = ", ".join(n for n, s in (("J1b-z", prim), ("projection", proj), ("V1", v1)) if a in s)
        print(f"  {datetime.fromtimestamp(a):%H:%M:%S} ({which}): " + "; ".join(
            f"{NAME[tx]} {res[a][tx].get('zf', np.nan):+.1f} / {res[a][tx].get('zs', np.nan):+.1f} / {res[a][tx].get('zp', np.nan):+.1f}, loss {100 * res[a][tx].get('loss', np.nan):.1f} %" for tx in (1, 2, 3)))
    if not (prim or proj or v1): print("  none")
    print("\nlink levels and loss per hour (median over the hour's windows; description):")
    for h0 in np.arange(0, hours + 1e-9, 1.0):
        ws = [a for a in used if h0 * 3600 <= a - (g["t_start"] + FROM) < (h0 + 1) * 3600]
        if not ws: continue
        print(f"  hour {int(h0) + 1} (from {datetime.fromtimestamp(ws[0]):%H:%M}): " + "; ".join(
            f"{NAME[tx]} {np.median([res[a][tx].get('rssi', np.nan) for a in ws]):.0f} dBm, loss {100 * np.median([res[a][tx].get('loss', np.nan) for a in ws]):.1f} %" for tx in (1, 2, 3)))
    print("\nThis measures nobody on THIS floor; people upstairs are part of the real world the system is meant to stay quiet for.")
    if dry: print("\nDRY RUN ON OLD DATA. NOT A RESULT.")


if __name__ == "__main__":
    main()
