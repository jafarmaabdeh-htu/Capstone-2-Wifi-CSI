"""S21 (exploratory; per field; registered rules and cuts unchanged): how many boards, and which? For each of the 7 subsets
of the three transmitters (orange = Room C's door, white = Room B's, yellow = Room A's), on the 2026-12-20 and 2026-12-21
recordings:
 - cold-start presence, J1b-z (z above 5 against the window's own shuffles: 100 for the fast statistic, 500 for the plain
   slow statistic), firing if any link of the subset fires: walks found; standing found; sitting found at 30-100 s (the
   plain slow statistic, and separately the smooth projection's z); false alarms in the nobody-home windows;
 - walking called walking (present and the subset's best fast statistic above 0.05);
 - the room by the strongest board among the boards present; for walks in the room whose board is missing, which room
   they are given to, and whether "none of the remaining boards is strong" describes them (descriptive, no rule fitted);
 - the time to notice a walker and a standing person (fast or slow above the 99th percentile of nobody-home windows of
   the same length, the subset's best link);
 - and a coverage table: for a walker, a standing and a sitting person in each room, how often each single board alone
   fires (J1b-z), with the median size.
Windows: walks and standing 10-60 s (whole-room walks of 20 and 21 December and the 22:23 blind-test walks; standing in
Part 1 and on the floor marks of the rooms); natural sitting 30-100 s (21 December); nobody home 50 s windows from 30 s
(all baselines and Empty tests of the four sessions).

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s21_board_subsets.py AMPCACHE_DIR OUT.json
"""
import importlib.util, itertools, json, os, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import ampcache, corrections  # noqa: E402
_s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
assert os.environ.get("CSI_PERFIELD") == "1"
CACHE = Path(sys.argv[1]); STAMPS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
ROOM_OF = {1: "Room C", 2: "Room B", 3: "Room A"}; NAME = {1: "orange", 2: "white", 3: "yellow"}; ROOMS = ("Room A", "Room B", "Room C")
TS = (2, 6, 10, 20)


def windows():
    out = []
    for st in STAMPS:
        sp = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(sp.read_text()); corr = corrections.load(sp); rep = corrections.replaced(corr); relab = {}
        for r in corr.get("relabel", []): relab.setdefault(r["segment"], {})[r["field"]] = r["corrected"]
        for g in side["segments"]:
            if g.get("deleted") or g.get("t_start") is None or g["id"] in rep: continue
            g = dict(g, **relab.get(g["id"], {})); t0, dur = g["t_start"], g["t_stop"] - g["t_start"]
            if g["kind"] == "teach" and g.get("place") in ROOMS:
                if g.get("activity") == "walking" and not g.get("mark"): out.append(dict(st=st, id=g["id"], lab="walking", room=g["place"], a=t0 + 10, b=t0 + 60, start=t0))
                elif g.get("activity") == "standing": out.append(dict(st=st, id=g["id"], lab="standing", room=g["place"], a=t0 + 10, b=t0 + 60, start=t0))
                elif g.get("activity") == "sitting" and dur >= 100: out.append(dict(st=st, id=g["id"], lab="sitting", room=g["place"], a=t0 + 30, b=t0 + 100, start=t0))
            elif g["kind"] == "test" and g.get("truth") in ROOMS:
                out.append(dict(st=st, id=g["id"], lab="walking", room=g["truth"], a=t0 + 10, b=t0 + 60, start=t0))
            elif g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty"):
                for x in np.arange(30, dur - 50 + 1e-6, 50): out.append(dict(st=st, id=g["id"], lab="nobody", room=None, a=t0 + x, b=t0 + x + 50, start=t0))
    return out


def one(w):
    c = ampcache.load(CACHE, w["st"]); rng = np.random.default_rng(int(w["a"] * 10) % 2 ** 31); res = {}
    for tx in (1, 2, 3):
        t, seq, _, amp = ampcache.window(c, tx, w["a"], w["b"]); seq = np.asarray(seq).astype(np.int64); amp = np.asarray(amp); t = np.asarray(t)
        o = np.argsort(seq, kind="stable"); t, seq, amp = t[o], seq[o], amp[o]
        if len(t) < sns.FAST_PKTS: res[tx] = None; continue
        zf, zs = sns.zlink_arrays(t, seq, amp, w["a"], w["b"], rng); zp = sns.zlink_arrays(t, seq, amp, w["a"], w["b"], rng, use_proj=True)[1]
        X = sns.blocks(t, amp, w["a"], w["b"])
        res[tx] = dict(fast=sns.fast_stat(amp, seq), slow=sns.lag1_mean(sns.highpass(X)) if len(X) >= 20 else np.nan,
                       proj=sns.lag1_mean(sns.highpass(X @ sns.B3)) if len(X) >= 20 else np.nan, zf=zf, zs=zs, zp=zp)
    ttd = {}
    if w["lab"] in ("walking", "standing", "nobody"):
        starts = (10, 30, 50) if w["lab"] != "nobody" else (0,)
        for T in TS:
            for s0 in starts:
                a = (w["start"] + s0) if w["lab"] != "nobody" else w["a"]; b = a + T; v = {}
                for tx in (1, 2, 3):
                    t, seq, _, amp = ampcache.window(c, tx, a, b); seq = np.asarray(seq).astype(np.int64); amp = np.asarray(amp); o = np.argsort(seq, kind="stable")
                    t, seq, amp = np.asarray(t)[o], seq[o], amp[o]
                    f = sns.fast_stat(amp, seq, L=min(sns.FAST_PKTS, max(len(seq) - 1, 2))) if len(seq) >= 60 else np.nan
                    X = sns.blocks(t, amp, a, b) if T >= 5 else np.zeros((0, 1)); sl = sns.lag1_mean(sns.highpass(X)) if len(X) >= 20 else np.nan
                    v[tx] = (f, sl)
                ttd.setdefault(T, []).append(v)
    return dict(w=w, links=res, ttd=ttd)


def main():
    W = windows()
    with Pool(8) as pool: R = pool.map(one, W)
    Path(sys.argv[2]).write_text(json.dumps(R, default=lambda o: None if (isinstance(o, float) and not np.isfinite(o)) else (o.tolist() if hasattr(o, "tolist") else str(o))))
    print(f"{len(R)} windows written to {sys.argv[2]}: " + ", ".join(f"{k} {sum(r['w']['lab'] == k for r in R)}" for k in ("walking", "standing", "sitting", "nobody")))


if __name__ == "__main__":
    main()
