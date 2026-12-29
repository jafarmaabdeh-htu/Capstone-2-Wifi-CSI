"""ML-6 helper (plan 71bfa18): V1's thresholds with the labelled baseline per place, as registered (the baseline
recording's 50 s windows every 5 s from 60 s, best link's fast and slow statistics, median + 5 robust spreads): ours per
session (its baseline), 3DO per day (b1), Wallhack per link (b1, windows ending by 330 s). Written to JSON for the model
script, which runs on .venv-ml. The functions come from the S24 script and the frozen scorer, unchanged.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_ml6_v1_thresholds.py AMPCACHE 3DO_CACHE WALLHACK_CACHE OUT.json
"""
import importlib.util, json, os, sys
from multiprocessing import Pool
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
_m = importlib.util.spec_from_file_location("s24", HERE / "2026-12-22_s24_self_calibration.py"); s24 = importlib.util.module_from_spec(_m); sys.modules["s24"] = s24; _m.loader.exec_module(s24)
sns = s24.sns


def main():
    caches = sys.argv[1:4]; assert os.environ.get("CSI_PERFIELD") == "1"; jobs = []
    for st in s24.STAMPS:
        seg = next(s for s in s24.our_segments(st) if s["baseline"] and s["lab"] == "empty"); jobs.append((("ours", st), ("ours", (st, seg), caches)))
    for day in ("d1", "d2", "d3"):
        p = s24.D3 / day / "b1" / "csiposreg.csv"; jobs.append((("3DO", day), ("3do", (str(p), f"{day}/b1", day, "empty", caches[1]), caches)))
    for sc in ("LOS", "NLOS"):
        for sy in ("BQ", "PIFA"):
            p = s24.WH / sc / sy / "b1.csv"; jobs.append((("Wallhack", f"{sc}/{sy}"), ("wh", (str(p), f"{sc}/{sy}/b1", f"{sc}/{sy}", "empty", caches[2]), caches)))
    with Pool(8) as pool: recs = pool.map(s24.job, [j for _, j in jobs])
    out = {}
    for (key, _), r in zip(jobs, recs):
        bw = [w for w in r["windows"] if w["a"] >= r["t0"] + sns.DROP_S - 1e-9]
        if key[0] == "Wallhack": bw = [w for w in bw if w["b"] <= 330.0 + 1e-9]
        tf, ts = sns.v1_thresholds([w["f"] for w in bw], [w["s"] for w in bw]); out[f"{key[0]}|{key[1]}"] = dict(fast=tf, slow=ts, windows=len(bw))
        print(f"{key[0]} {key[1]}: fast {tf:+.4f}, slow {ts:+.4f} ({len(bw)} windows)")
    Path(sys.argv[4]).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
