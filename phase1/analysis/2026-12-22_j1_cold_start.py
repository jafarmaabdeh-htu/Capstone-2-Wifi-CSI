"""J1 (exploratory, core): activity thresholds with NO empty-house recording of the deployment; G: the statistics on white
noise; J4: the room of a still person from the signal alone. Read-only (raw stream through the per-packet cache).

Statistics, recomputed from the packets with one code for real and shuffled data:
 fast  per link, lag-1 over 200-packet windows (about 2 s) every 50 packets, consecutive sequence numbers only, mean and
       linear trend removed, averaged over the 107 subcarriers; median over the 50 s window;
 slow  per link, 4 Hz block means, FFT high-pass at 0.08 Hz, lag-1 per subcarrier, averaged.
The window's own null (J1b): the packets of the window shuffled in time (one permutation for all subcarriers of a link,
so the amplitude distribution and the correlation between subcarriers stay), 100 shuffles for fast; the 4 Hz block values
shuffled, 1000 shuffles for slow. z = (real - shuffled median) / (1.4826 x shuffled MAD) per link.
Rules compared (walking if fast says so, else standing if slow says so, else resting or empty; max over the 3 links):
 J1a  thresholds = 99th percentile of the same statistics on independent white noise (G);
 J1b-z  z > 5 on a link (median + 5 robust spreads of the window's own shuffles);
 J1b-p  real above 99 % of the shuffles on a link;
 V1   median + 5 robust spreads of the session's first baseline's 50 s windows (needs an empty-house recording).
J4 (still person, room): the link with the highest raw slow value; the highest z against the window's shuffles; the
highest z against the link's nobody-home windows; the highest rank among the session's standing windows.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_j1_cold_start.py TRACE_DIR CACHE_DIR OUT_JSON
"""
import importlib.util
import json
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import ampcache  # noqa: E402

SESS = ("2026-12-20_013941", "2026-12-20_020702", "2026-12-20_222340", "2026-12-21_223210")
R4 = ("Room A", "Room B", "Room C", "Hallway")
ROOMS = ("Room A", "Room B", "Room C")
OWN_ROOM = {0: "Room C", 1: "Room B", 2: "Room A"}
NF, NS = 100, 1000
CACHE = None


def _nt():
    spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def fast_stat(amp, seq, L=200, step=50):
    n = len(seq)
    if n < L:
        return np.nan
    st = np.arange(0, n - L + 1, step); idx = st[:, None] + np.arange(L)[None, :]
    X = amp[idx]; q = seq[idx].astype(np.float64)
    X = X - X.mean(1, keepdims=True); tt = q - q.mean(1, keepdims=True); den = np.maximum((tt ** 2).sum(1), 1e-9)
    X = X - tt[:, :, None] * (np.einsum("sl,slk->sk", tt, X) / den[:, None])[:, None, :]
    var = (X ** 2).mean(1)
    pair = (np.diff(seq[idx], axis=1) == 1).astype(np.float64); npair = pair.sum(1)
    prod = np.einsum("sl,slk->sk", pair, X[:, :-1] * X[:, 1:]) / np.maximum(npair, 1)[:, None]
    r = (prod / np.maximum(var, 1e-12)).mean(1); r[npair < 30] = np.nan
    return float(np.nanmedian(r)) if np.isfinite(r).any() else np.nan


def blocks(t, amp, a, b):
    bi = np.floor(t / 0.25).astype(np.int64); sel = (bi >= int(np.ceil(a / 0.25))) & (bi < int(np.floor(b / 0.25)))
    if sel.sum() < 20:
        return np.zeros((0, amp.shape[1]))
    idx = bi[sel]; _, start = np.unique(idx, return_index=True)
    S = np.add.reduceat(amp[sel], start, axis=0); C = np.diff(np.append(start, len(idx)))
    return S / C[:, None]


def slow_stat(X):
    if len(X) < 20:
        return np.nan
    x = X - X.mean(0); f = np.fft.rfftfreq(len(x), 0.25); F = np.fft.rfft(x, axis=0); F[f < 0.08] = 0
    x = np.fft.irfft(F, n=len(x), axis=0)
    return float(np.mean((x[:-1] * x[1:]).sum(0) / np.maximum((x ** 2).sum(0), 1e-12)))


def rob(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]; m = np.median(v); return m, 1.4826 * np.median(np.abs(v - m))


def one_window(job):
    cache, stamp, a, b, seed = job
    c = ampcache.load(cache, stamp); rng = np.random.default_rng(seed); out = []
    for tx in (1, 2, 3):
        t, seq, _, amp = ampcache.window(c, tx, a, b)
        if len(t) < 400:
            out.append(dict(f=np.nan, s=np.nan, fm=np.nan, fs=np.nan, sm=np.nan, ss=np.nan, fp=np.nan, sp=np.nan)); continue
        f = fast_stat(amp, seq); fsh = [fast_stat(amp[rng.permutation(len(amp))], seq) for _ in range(NF)]
        X = blocks(t, amp, a, b); s = slow_stat(X); ssh = [slow_stat(X[rng.permutation(len(X))]) for _ in range(NS)]
        fm, fs = rob(fsh); sm, ss = rob(ssh)
        out.append(dict(f=f, s=s, fm=fm, fs=fs, sm=sm, ss=ss, fp=float(np.mean(np.array(fsh) >= f)), sp=float(np.mean(np.array(ssh) >= s))))
    return out


def white(job):
    seed, prof, cv = job; rng = np.random.default_rng(seed); n = 5000; f_, s_ = [], []
    for k in range(3):
        amp = np.abs(prof[k][None, :] * (1 + cv[k][None, :] * rng.standard_normal((n, 107))))
        amp = amp / amp.mean(1, keepdims=True); t = 1000.0 + np.arange(n) / 100.0 + 0.001
        f_.append(fast_stat(amp, np.arange(n))); s_.append(slow_stat(blocks(t, amp, 1000.0, 1050.0)))
    return f_, s_


def windows_of(nt, d, stamp):
    rows = []
    if stamp == "2026-12-21_223210":
        _, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{stamp}_session.json")
        for g in segs:
            if g["kind"] in ("baseline", "test"):
                rows += [dict(label="empty", room=None, a=g["t_start"] + 50 * i, b=g["t_start"] + 50 * (i + 1), sid=g["id"], kind=g["kind"]) for i in range(6)]
            elif g["id"] in rep:
                rows.append(dict(label="replaced " + g["act"], room=g["place"], a=g["t_start"] + 10, b=g["t_start"] + 60, sid=g["id"], kind="replaced"))
            else:
                rows.append(dict(label=g["act"], room=g["place"], a=g["t_start"] + 10, b=g["t_start"] + 60, sid=g["id"], kind="teach"))
    else:
        for g in sorted([g for g in d["meta"]["segments"] if not g.get("deleted")], key=lambda g: g["t_start"]):
            if g["kind"] == "baseline":
                rows += [dict(label="empty", room=None, a=g["t_start"] + 50 * i, b=g["t_start"] + 50 * (i + 1), sid=g["id"], kind="baseline") for i in range(int((g["t_stop"] - g["t_start"]) // 50))]
            elif g["kind"] == "test" and g.get("truth") == "Empty":
                rows.append(dict(label="empty", room=None, a=g["t_start"] + 10, b=g["t_start"] + 60, sid=g["id"], kind="test"))
            elif (g["kind"] == "teach" and g.get("activity") == "walking" and not g.get("mark") and g.get("place") in R4) or (g["kind"] == "test" and g.get("truth") in R4):
                rows.append(dict(label="walking", room=g.get("place") if g["kind"] == "teach" else g.get("truth"), a=g["t_start"] + 10, b=g["t_start"] + 60, sid=g["id"], kind=g["kind"]))
    return rows


def classify(fv, sv, tf, ts):
    return "walking" if fv > tf else ("standing" if sv > ts else "resting or empty")


def main():
    global CACHE
    tdir, CACHE, out_json = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    nt = _nt(); allw = []; v1 = {}; nobw = {}
    for stamp in SESS:
        d = nt.load(tdir / f"rawtrace_{stamp}.npz")
        base = next(g for g in sorted(d["meta"]["segments"], key=lambda g: g["t_start"]) if g["kind"] == "baseline" and not g.get("deleted"))
        bw = [(x, x + 50) for x in np.arange(base["t_start"], base["t_stop"] - 50 + 1e-9, 5.0)]
        F = np.array([np.nanmax(nt.fast_med(d, x, y)) for x, y in bw]); S = np.array([np.nanmax(nt.slow_lag1(d, x, y)) for x, y in bw])
        (fm, fs), (sm, ss) = rob(F), rob(S); v1[stamp] = (fm + 5 * fs, sm + 5 * ss)
        for w in windows_of(nt, d, stamp):
            w["stamp"] = stamp; w["v1_f"] = float(np.nanmax(nt.fast_med(d, w["a"], w["b"]))); w["v1_s"] = float(np.nanmax(nt.slow_lag1(d, w["a"], w["b"])))
            allw.append(w)
        nobw[stamp] = []                                   # every nobody-home 50 s window, sliding by 5 s (measured null, J4 reference)
        for g in d["meta"]["segments"]:
            if not g.get("deleted") and (g["kind"] == "baseline" or (g["kind"] == "test" and g.get("truth") == "Empty")):
                nobw[stamp] += [(x, x + 50) for x in np.arange(g["t_start"], g["t_stop"] - 50 + 1e-9, 5.0)]
    print(f"{len(allw)} windows: " + str(dict(Counter((w['stamp'][:10] if w['stamp'] != '2026-12-21_223210' else 'tonight', w['label']) for w in allw))))
    jobs = [(CACHE, w["stamp"], w["a"], w["b"], 1000 + i) for i, w in enumerate(allw)]
    with Pool(4) as pool:
        res = pool.map(one_window, jobs, chunksize=2)
        # measured nobody-home null with the same code (no shuffles)
        meas = {}
        for stamp in SESS:
            c = ampcache.load(CACHE, stamp); vals = []
            for a, b in nobw[stamp]:
                row = []
                for tx in (1, 2, 3):
                    t, seq, _, amp = ampcache.window(c, tx, a, b)
                    row.append((fast_stat(amp, seq), slow_stat(blocks(t, amp, a, b))) if len(t) >= 400 else (np.nan, np.nan))
                vals.append(row)
            meas[stamp] = np.array(vals)                 # (windows, 3, 2)
        # white noise with each link's measured per-subcarrier noise level (tonight's baseline, first differences)
        c = ampcache.load(CACHE, "2026-12-21_223210"); base_t = [w for w in allw if w["stamp"] == "2026-12-21_223210" and w["kind"] == "baseline"][0]
        prof, cv = [], []
        for tx in (1, 2, 3):
            _, _, _, amp = ampcache.window(c, tx, base_t["a"], base_t["b"] + 250)
            prof.append(amp.mean(0)); cv.append(np.std(np.diff(amp, axis=0), 0) / np.sqrt(2) / amp.mean(0))
        wn = pool.map(white, [(7000 + i, prof, cv) for i in range(300)])
    WF = np.array([w[0] for w in wn]); WS = np.array([w[1] for w in wn])
    for w, r in zip(allw, res):
        w["links"] = r
    out_json.write_text(json.dumps(dict(windows=allw, v1={k: list(v) for k, v in v1.items()},
                                        meas={k: v.tolist() for k, v in meas.items()}, white_fast=WF.tolist(), white_slow=WS.tolist()), default=float))
    # ---------------- G ----------------
    print("\nG. the statistics on independent white noise (each link's own noise level, 300 windows of 50 s) vs nobody home (same code)")
    print(f"  white noise: fast mean {np.mean(WF):+.4f} per link (sd {np.std(WF):.4f}), best of 3 links: mean {np.mean(WF.max(1)):+.4f}, 99th pct {np.percentile(WF.max(1), 99):+.4f}")
    print(f"               slow mean {np.mean(WS):+.4f} per link (sd {np.std(WS):.4f}), best of 3 links: mean {np.mean(WS.max(1)):+.4f}, 99th pct {np.percentile(WS.max(1), 99):+.4f}")
    for stamp in SESS:
        m = meas[stamp]; mf, ms = np.nanmax(m[:, :, 0], 1), np.nanmax(m[:, :, 1], 1)
        print(f"  nobody home {stamp} ({len(m)} windows): fast per link {np.nanmean(m[:, :, 0]):+.4f}, best of 3 mean {np.nanmean(mf):+.4f}, 99th {np.nanpercentile(mf, 99):+.4f}; "
              f"slow per link {np.nanmean(m[:, :, 1]):+.4f}, best of 3 mean {np.nanmean(ms):+.4f}, 99th {np.nanpercentile(ms, 99):+.4f}")
    tfa, tsa = np.percentile(WF.max(1), 99), np.percentile(WS.max(1), 99)
    # ---------------- J1 ----------------
    def zf(L): return (L["f"] - L["fm"]) / max(L["fs"], 1e-9)
    def zs(L): return (L["s"] - L["sm"]) / max(L["ss"], 1e-9)
    emp = [w for w in allw if w["label"] == "empty"]
    print("\nJ1. the window's own shuffles: nobody-home windows (all four sessions, none used for anything)")
    for stamp in SESS:
        e = [w for w in emp if w["stamp"] == stamp]
        df = np.array([[L["f"] - L["fm"] for L in w["links"]] for w in e]); ds = np.array([[L["s"] - L["sm"] for L in w["links"]] for w in e])
        Zf = np.array([[zf(L) for L in w["links"]] for w in e]); Zs = np.array([[zs(L) for L in w["links"]] for w in e])
        print(f"  {stamp}: {len(e)} windows; fast real - shuffled median: median {np.nanmedian(df):+.4f}, max {np.nanmax(df):+.4f}; z max over links: median {np.nanmedian(np.nanmax(Zf, 1)):+.1f}, max {np.nanmax(Zf):+.1f} | "
              f"slow real - shuffled: median {np.nanmedian(ds):+.4f}, max {np.nanmax(ds):+.4f}; z: median {np.nanmedian(np.nanmax(Zs, 1)):+.1f}, max {np.nanmax(Zs):+.1f}")
    rules = {
        "J1a white noise": lambda w: classify(np.nanmax([L["f"] for L in w["links"]]), np.nanmax([L["s"] for L in w["links"]]), tfa, tsa),
        "J1b-z (z > 5)": lambda w: classify(np.nanmax([zf(L) for L in w["links"]]), np.nanmax([zs(L) for L in w["links"]]), 5, 5),
        "J1b-p (above 99 %)": lambda w: classify(-np.nanmin([L["fp"] for L in w["links"]]), -np.nanmin([L["sp"] for L in w["links"]]), -0.01, -0.01),
        "V1 (baseline)": lambda w: classify(w["v1_f"], w["v1_s"], *v1[w["stamp"]]),
    }
    groups = [("tonight", lambda w: w["stamp"] == "2026-12-21_223210" and w["kind"] != "replaced"),
              ("B1 walks + 2026-12-20 nobody home", lambda w: w["stamp"] != "2026-12-21_223210"),
              ("all nobody home, 4 sessions", lambda w: w["label"] == "empty")]
    labs_p = ("walking", "standing", "resting or empty")
    for rname, rule in rules.items():
        print(f"\n  {rname}" + (f" (fast {tfa:+.4f}, slow {tsa:+.4f})" if rname.startswith("J1a") else ""))
        for gname, gsel in groups:
            ws = [w for w in allw if gsel(w)]; c = Counter((w["label"], rule(w)) for w in ws)
            line = []
            for tl in ("walking", "standing", "sitting", "lying", "empty"):
                n = sum(v for (l, _), v in c.items() if l == tl)
                if n:
                    line.append(f"{tl} {n}: " + "/".join(str(c.get((tl, p), 0)) for p in labs_p))
            print(f"    {gname:36s} " + "; ".join(line) + "   (walking/standing/resting-or-empty)")
    rep = [w for w in allw if w["kind"] == "replaced"]
    print("\nJ2a. the redone originals (strong movement, cause not established), 50 s from 10 s after the start:")
    for w in rep:
        f = [L["f"] for L in w["links"]]; s = [L["s"] for L in w["links"]]
        print(f"  #{w['sid']} {w['label']} in {w['room']}: fast " + " ".join(f"{x:+.3f}" for x in f) + ", slow " + " ".join(f"{x:+.3f}" for x in s)
              + f" | V1 says {rules['V1 (baseline)'](w)}, J1b-z says {rules['J1b-z (z > 5)'](w)}; strongest board fast {OWN_ROOM[int(np.nanargmax(f))]}, slow {OWN_ROOM[int(np.nanargmax(s))]}")
    # ---------------- J4 ----------------
    print("\nJ4. the room of a standing person (tonight's standing windows in rooms), by the link chosen as:")
    st = [w for w in allw if w["stamp"] == "2026-12-21_223210" and w["label"] == "standing" and w["room"] in ROOMS]
    m = np.array(meas["2026-12-21_223210"])[:, :, 1]; mu = np.nanmedian(m, 0); sd = 1.4826 * np.nanmedian(np.abs(m - mu), 0)
    S = np.array([[L["s"] for L in w["links"]] for w in st]); R = np.argsort(np.argsort(S, 0), 0)
    ways = {"highest raw slow": S, "highest z vs the window's shuffles": np.array([[zs(L) for L in w["links"]] for w in st]),
            "highest z vs the link's nobody-home windows": (S - mu) / sd, "highest rank among the standing windows": R + 1e-3 * S}
    for name, M in ways.items():
        pr = [OWN_ROOM[int(np.nanargmax(r))] for r in M]
        print(f"  {name:44s} {sum(p == w['room'] for p, w in zip(pr, st))}/{len(st)}: " + ", ".join(f"{room} {sum(1 for p, w in zip(pr, st) if w['room'] == room and p == room)}/{sum(1 for w in st if w['room'] == room)}" for room in ROOMS))


if __name__ == "__main__":
    main()
