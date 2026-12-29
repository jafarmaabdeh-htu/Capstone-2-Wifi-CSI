"""Common-mode removal across the three boards (exploratory; plan docs/results/2026-12-24_s6c_common_mode_plan.md, committed
before this file as 9779fe0): the empty house's spread, the six natural sittings of 21 December, false alarms, and the
room each rule names for the sitting and standing steps. Raw (plain slow statistic and smooth projection), CM1 (each
link minus what the other two links' values predict, fitted on the other sessions' nobody-home windows) and CM2 (inside
the window, each link's slow series after the other two links' projection series).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-24_s6c_common_mode.py
"""
import importlib.util, json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import corrections  # noqa: E402
_t = importlib.util.spec_from_file_location("ts", HERE / "2026-12-23_t_tonight.py"); ts = importlib.util.module_from_spec(_t); sys.modules["ts"] = ts; _t.loader.exec_module(ts)
sns = ts.sns
SESS = ["2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210"]
OWN = {"Room A": 3, "Room B": 2, "Room C": 1}; ROOM_OF = {v: k for k, v in OWN.items()}
NOB_FROM, NOB_LEN, NOB_MIN = 60.0, 70.0, 130.0
KINDS = ["raw", "cm1", "cm2"]; STATS = ["plain", "proj"]


def mdb(r): r = min(max(float(r), 1e-4), 1 - 1e-4) if np.isfinite(r) else np.nan; return 10 * np.log10(r / (1 - r)) if np.isfinite(r) else np.nan


def blocks_idx(t, amp, a, b):
    bi = np.floor(t / sns.BLOCK_S).astype(np.int64); sel = (bi >= int(np.ceil(a / sns.BLOCK_S))) & (bi < int(np.floor(b / sns.BLOCK_S)))
    if sel.sum() < 20: return np.zeros(0, np.int64), np.zeros((0, amp.shape[1]))
    idx = bi[sel]; u, start = np.unique(idx, return_index=True)
    return u, np.add.reduceat(amp[sel], start, axis=0) / np.diff(np.append(start, len(idx)))[:, None]


def window_values(data_i, A, B):
    """per link: raw plain / projection, and CM2 plain / projection, all on the blocks the three links share"""
    bl = {}
    for tx in (1, 2, 3):
        d = data_i.get(tx)
        if d is None: return None
        t, seq, amp, _ = ts.sel(d, A, B); bl[tx] = blocks_idx(t, amp, A, B)
    common = np.intersect1d(np.intersect1d(bl[1][0], bl[2][0]), bl[3][0])
    if len(common) < 40: return None
    X = {tx: bl[tx][1][np.searchsorted(bl[tx][0], common)] for tx in (1, 2, 3)}
    HP = {tx: sns.highpass(X[tx]) for tx in X}; PJ = {tx: sns.highpass(X[tx] @ sns.B3) for tx in X}
    out = {}
    for tx in (1, 2, 3):
        Z = np.hstack([PJ[o] for o in (1, 2, 3) if o != tx]); Z = np.column_stack([Z, np.ones(len(Z))])
        res = lambda Y: Y - Z @ np.linalg.lstsq(Z, Y, rcond=None)[0]
        out[tx] = dict(raw_plain=mdb(sns.lag1_mean(HP[tx])), raw_proj=mdb(sns.lag1_mean(PJ[tx])),
                       cm2_plain=mdb(sns.lag1_mean(res(HP[tx]))), cm2_proj=mdb(sns.lag1_mean(res(PJ[tx]))))
    return out


def auc(pos, neg):
    pos, neg = np.asarray([x for x in pos if np.isfinite(x)]), np.asarray([x for x in neg if np.isfinite(x)])
    if not len(pos) or not len(neg): return np.nan
    return float(np.mean((pos[:, None] > neg[None, :]) + 0.5 * (pos[:, None] == neg[None, :])))


def main():
    W = []                                       # windows: dict(session, kind, room, step, vals={tx: {...}})
    for st in SESS:
        sp = ROOT / f"phase1/data/{st}_session.json"; side = json.loads(sp.read_text()); corr = corrections.load(sp); rep = corrections.replaced(corr)
        rel = {r["segment"]: r["corrected"] for r in corr.get("relabel", []) if r.get("field") == "activity"}
        want = []
        for g in side["segments"]:
            if g.get("deleted") or g["id"] in rep or g.get("t_start") is None or g.get("t_stop") is None: continue
            dur = g["t_stop"] - g["t_start"]; act = rel.get(g["id"], g.get("activity"))
            nob = (g["kind"] == "baseline" and act == "empty") or (g["kind"] == "test" and g.get("truth") == "Empty")
            if nob and dur >= NOB_MIN:
                for a in np.arange(NOB_FROM, dur - NOB_LEN + 1e-6, NOB_LEN): want.append((g["id"], "nobody", None, a, a + NOB_LEN))
            elif g["kind"] == "teach" and act in ("sitting", "standing") and g.get("place") in OWN:
                if dur >= 100: want.append((g["id"], act, g["place"], 30.0, 100.0))
                elif act == "standing" and dur >= 60: want.append((g["id"], "standing60", g["place"], 10.0, 60.0))
        if not want: continue
        segs, data, raw = ts.load(sp, sorted({w[0] for w in want}))
        for sid, kind, room, a, b in want:
            g = segs[sid]; v = window_values(data[sid], g["t_start"] + a, g["t_start"] + b)
            if v: W.append(dict(session=st, kind=kind, room=room, step=sid, vals=v))
        del data
    nob = [w for w in W if w["kind"] == "nobody"]
    # CM1: per link and statistic, the link's raw value minus a linear prediction from the other two links' raw values,
    # fitted on the other sessions' nobody-home windows
    for w in W:
        for s in STATS:
            fit = [x for x in nob if x["session"] != w["session"]]
            for tx in (1, 2, 3):
                o = [k for k in (1, 2, 3) if k != tx]
                Xf = np.array([[1.0, x["vals"][o[0]][f"raw_{s}"], x["vals"][o[1]][f"raw_{s}"]] for x in fit]); yf = np.array([x["vals"][tx][f"raw_{s}"] for x in fit])
                ok = np.all(np.isfinite(Xf), 1) & np.isfinite(yf)
                beta = np.linalg.lstsq(Xf[ok], yf[ok], rcond=None)[0] if ok.sum() >= 4 else np.array([np.nan] * 3)
                w["vals"][tx][f"cm1_{s}"] = w["vals"][tx][f"raw_{s}"] - float(np.dot([1.0, w["vals"][o[0]][f"raw_{s}"], w["vals"][o[1]][f"raw_{s}"]], beta))
    print(f"COMMON MODE ACROSS THE BOARDS (exploratory; plan 9779fe0). Windows: {len(nob)} nobody-home (70 s), " +
          ", ".join(f"{k} {sum(w['kind'] == k for w in W)}" for k in ("sitting", "standing", "standing60")) + "; values in dB of m")
    print("  nobody-home windows per session: " + ", ".join(f"{st} {sum(w['session'] == st for w in nob)}" for st in SESS))
    rs = lambda v: 1.4826 * np.median(np.abs(np.asarray(v) - np.median(v)))
    print("\n1. THE EMPTY SPREAD (robust spread over the nobody-home windows, dB; in brackets the highest window above the median)")
    for s in STATS:
        for tx in (1, 2, 3):
            line = []
            for k in KINDS:
                v = np.array([w["vals"][tx][f"{k}_{s}"] for w in nob]); v = v[np.isfinite(v)]
                line.append(f"{k} {rs(v):.2f} ({v.max() - np.median(v):+.1f})")
            print(f"  {s:5s} {ROOM_OF[tx]} board ({sns.__name__ and ('orange', 'white', 'yellow')[tx - 1]}): " + "; ".join(line))
    print("\n2. THE SIX SITTINGS (own board; and the highest board) against the nobody-home windows")
    sit = [w for w in W if w["kind"] == "sitting"]
    for s in STATS:
        for k in KINDS:
            key = f"{k}_{s}"; own = [w["vals"][OWN[w["room"]]][key] for w in sit]; top = [max(w["vals"][tx][key] for tx in (1, 2, 3)) for w in sit]
            n_own = [w["vals"][tx][key] for w in nob for tx in (1, 2, 3)]; n_top = [max(w["vals"][tx][key] for tx in (1, 2, 3)) for w in nob]
            n21 = [w for w in nob if w["session"] == "2026-12-21_223210"]
            above21 = sum(o > max(w["vals"][OWN[x["room"]]][key] for w in n21) for o, x in zip(own, sit))
            others = [w for w in nob if w["session"] != "2026-12-21_223210"]; cut = max(max(w["vals"][tx][key] for tx in (1, 2, 3)) for w in others) if others else np.nan
            found = sum(t > cut for t in top)
            fa = 0; nn = 0
            for st in SESS:
                held = [w for w in nob if w["session"] == st]; oth = [w for w in nob if w["session"] != st]
                if not held or not oth: continue
                c = max(max(w["vals"][tx][key] for tx in (1, 2, 3)) for w in oth); fa += sum(max(w["vals"][tx][key] for tx in (1, 2, 3)) > c for w in held); nn += len(held)
            print(f"  {s:5s} {k}: AUC own board {auc(own, n_own):.2f}, highest board {auc(top, n_top):.2f}; own board above every 21 December nobody-home window {above21} of 6; "
                  f"with the other sessions' highest nobody-home window as the cut: found {found} of 6, false alarms {fa} of {nn}")
    print("\n3. THE ROOM NAMED (the board with the highest value) against the true room")
    for kind in ("sitting", "standing", "standing60"):
        steps = [w for w in W if w["kind"] == kind]
        if not steps: continue
        for s in STATS:
            line = []
            for k in KINDS:
                key = f"{k}_{s}"; right = [ROOM_OF[max((1, 2, 3), key=lambda tx: w["vals"][tx][key])] == w["room"] for w in steps]
                per = {r: (sum(x for x, w in zip(right, steps) if w["room"] == r), sum(w["room"] == r for w in steps)) for r in OWN}
                line.append(f"{k} {sum(right)} of {len(steps)} (" + ", ".join(f"{r[-1]} {a}/{b}" for r, (a, b) in per.items()) + ")")
            print(f"  {kind:10s} {s:5s}: " + "; ".join(line))


if __name__ == "__main__":
    main()
