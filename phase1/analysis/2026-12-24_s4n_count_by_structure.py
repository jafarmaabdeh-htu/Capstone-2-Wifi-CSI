"""Counting people by structure (exploratory; plan docs/results/2026-12-24_s4n_count_by_structure_plan.md, committed before
this file as 45242fb): the lag-1 covariance across subcarriers of a 3 s window, its first share, effective rank and the
number of components above the place's empty level; per link (median) and joint (links side by side). Cuts chosen on the
WiMANS classroom at 5 GHz, scored on the other WiMANS cases, WiCount, Brescia's count set and our built two-person scenes
(S34's construction, unchanged).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-24_s4n_count_by_structure.py CACHE_DIR
(CACHE_DIR: a scratch folder for WiCount's parsed files and this study's feature file)
"""
import contextlib, importlib.util, io, itertools, json, sys
from collections import defaultdict
from multiprocessing import get_context
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; EXT = ROOT / "data/external"; sys.path.insert(0, str(HERE))
WIN = 3.0
TRAIN = ("WiMANS", "classroom", "5")
C3_KNOWN = {"WiMANS classroom 5": "0.69-0.70", "WiMANS classroom 2.4": "0.57-0.60", "Brescia": "0.34-0.50", "our house built scenes": "0.69"}
MEAS = ["top1", "erank", "nabove"]; WAYS = ["link", "joint"]


def scale1(amp): return amp / np.maximum(amp.mean(1, keepdims=True), 1e-9)
def detrend(A, t):
    X = np.column_stack([np.ones(len(t)), t - t.mean()]); return A - X @ np.linalg.lstsq(X, A, rcond=None)[0]
def eig_lag1(F):
    C = F[1:].T @ F[:-1] / max(len(F) - 1, 1); C = (C + C.T) / 2
    return np.sort(np.abs(np.linalg.eigvalsh(C)))[::-1]
def shares(lam):
    s = lam.sum(); p = lam[lam > 0] / s if s > 0 else np.array([1.0]); return float(lam[0] / s) if s > 0 else np.nan, float(np.exp(-(p * np.log(p)).sum()))


def window(amps, t):
    """amps: list of (T, K) arrays (one per link), already scaled -> per-link eigenvalues and the joint ones (top 30 kept)"""
    Fs = [detrend(A, t) for A in amps]
    per = [eig_lag1(F)[:30] for F in Fs]
    joint = eig_lag1(np.hstack(Fs))[:30] if len(Fs) > 1 else per[0]
    return [x.tolist() for x in per], joint.tolist()


# ------------------------------------------------------------------ the sets
def wimans_rows():
    out = []
    for line in open(ROOT / "docs/results/2026-12-23_wimans_files_taken.tsv"):
        f, env, band, n, acts, why = line.rstrip("\n").split("\t")
        p = EXT / "wimans_kaggle/amp" / Path(f).name
        if p.exists(): out.append(dict(set="WiMANS", place=env, band=band, n=int(n), acts=acts, why=why, path=str(p)))
    return out


def wimans_work(r):
    a = np.load(r["path"], allow_pickle=False); k = max(1, int(round(a.shape[0] / 300))); a = a[::k].astype(np.float64)
    t = np.arange(len(a)) * (WIN / len(a))
    per, joint = window([scale1(a[:, tx, rx, :] + 1e-6) for tx in range(3) for rx in range(3)], t)
    return dict(r, wins=[dict(per=per, joint=joint)])


def wicount_work(args):
    r, cache = args
    import wicount
    d = wicount.cached(r["path"], cache); amp = scale1(np.abs(d["csi"].astype(np.complex128))); t = np.asarray(d["t"], float); wins = []
    for a in np.arange(5.0, 55.0 - WIN + 1e-6, WIN):
        m = (t >= a) & (t < a + WIN)
        if m.sum() >= 100: per, joint = window([amp[m]], t[m]); wins.append(dict(per=per, joint=joint))
    return dict(set="WiCount", place="WiCount", band="", n=r["people"], acts="moving", why="", path=r["path"], wins=wins)


def brescia_work(p):
    import importlib
    bf = _bf(); cfg = json.load(open(Path(p).parent / "config_info.json")); n = int(cfg["people"]["num"]); rows = []
    with open(p) as f:
        for line in f:
            line = line.strip().rstrip(",")
            if line: rows.append(np.array([complex(x.replace("i", "j")) for x in line.split(",")], dtype=np.complex64))
    H = np.array(rows); t = bf._pcap_times(p[:-4] + ".pcap", len(H))
    if t is None: return None
    keep = np.abs(H).mean(0) > 0; amp = scale1(np.abs(H[:, keep])); t = t - t[0]; wins = []
    A = 60.0 if n == 0 else 10.0
    while A + WIN <= t[-1] + 1e-6:
        m = (t >= A) & (t < A + WIN)
        if m.sum() >= 40 and not np.any(np.diff(t[m]) > 1.0): per, joint = window([amp[m]], t[m]); wins.append(dict(per=per, joint=joint))
        A += WIN
    rel = str(Path(p).relative_to(EXT / "brescia_count_14651521/unzipped/csiq_dataset"))
    return dict(set="Brescia", place="Brescia " + rel.split("/")[0], band="", n=n, acts="sitting", why="", path=p, wins=wins, pkts_per_win=float(np.median(np.diff(np.searchsorted(t, np.arange(0, t[-1], WIN))))) if len(t) else 0.0)


_BF = {}
def _bf():
    if "m" not in _BF:
        s = importlib.util.spec_from_file_location("bfeat", HERE / "2026-12-23_b_features.py"); m = importlib.util.module_from_spec(s); sys.modules["bfeat"] = m
        with contextlib.redirect_stdout(io.StringIO()): s.loader.exec_module(m)
        _BF["m"] = m
    return _BF["m"]


def house_rows():
    """S34's construction, unchanged: the one-person control (a walker plus a nobody-home window), two walkers in one room
    and in two rooms, and the noise reference (two nobody-home windows); 50 s windows cut into 3 s windows."""
    with contextlib.redirect_stdout(io.StringIO()):
        s = importlib.util.spec_from_file_location("s34", HERE / "2026-12-22_s34_synthetic.py"); S = importlib.util.module_from_spec(s); sys.modules["s34"] = S; s.loader.exec_module(S)
    rawwin, sns = S.rawwin, S.sns; out = []
    for st in S.SESS:
        side, St = S.steps(st); S.G.setdefault("steps", {})[st] = St
        need = [(sid, x["t0"] + (10 if x["kind"] != "empty" else 60) - 1, x["t0"] + min(x["dur"], 160 if x["kind"] != "empty" else 260) + 1) for sid, x in St.items()]
        D = rawwin.load(ROOT / "phase1/data" / side["raw_file"], need); S.G.setdefault("data", {})[st] = {}
        for sid in St:
            S.G["data"][st][sid] = {}
            for tx, (t, seq, csi) in D.get(sid, {}).items():
                t, seq, csi = S.clean(t, seq, csi); S.G["data"][st][sid][tx] = (t, seq, csi, S.align(csi).astype(np.complex64))
        del D
        b = S.SESS[st]["base"]; S.G.setdefault("rest", {})[st] = {}
        for tx in (1, 2, 3):
            t, seq, raw, al = S.G["data"][st][b][tx]; i = np.searchsorted(t, St[b]["t0"] + 60); S.G["rest"][st][tx] = al[i:].mean(0)
        walks = {r: [sid for sid, x in St.items() if x["kind"] == "walking" and x["room"] == r] for r in S.ROOMS}
        long_walks = {r: [sid for sid in walks[r] if St[sid]["dur"] >= 119] for r in S.ROOMS}
        nw = lambda sid, wins: [w for w in wins if w[1] <= St[sid]["dur"] + 1e-6]
        empties = [(e, w) for e in S.SESS[st]["empty"] for w in S.E50]; k = 0; specs = []
        for r in S.ROOMS:
            for sid in walks[r]:
                for i, w in enumerate(nw(sid, S.W50)):
                    e, we = empties[k % len(empties)]; k += 1; specs.append((1, "one walker + empty", ("sum", st, [(sid, *w), (e, *we)])))
            for x, y in itertools.combinations(walks[r], 2):
                for wx, wy in zip(nw(x, S.W50), nw(y, S.W50)): specs.append((2, "two walkers, same room", ("sum", st, [(x, *wx), (y, *wy)])))
        for r1, r2 in itertools.combinations(S.ROOMS, 2):
            for x in long_walks[r1]:
                for y in long_walks[r2]:
                    for wx, wy in zip(nw(x, S.W50), nw(y, S.W50)): specs.append((2, "two walkers, two rooms", ("sum", st, [(x, *wx), (y, *wy)])))
        E = S.SESS[st]["empty"]; pairs = list(itertools.combinations(E, 2)) if len(E) > 1 else [(E[0], E[0])]
        for e1, e2 in pairs:
            for i in range(len(S.E50)):
                w1 = S.E50[i]; w2 = S.E50[(i + 2) % len(S.E50)] if e1 == e2 else S.E50[i]; specs.append((0, "noise reference", ("sum", st, [(e1, *w1), (e2, *w2)])))
        for n, kind, spec in specs:
            links = {}
            for tx in (1, 2, 3):
                t, seq, csi, A, B = S.build(spec, tx); links[tx] = (t, sns.perfield(csi))
            wins = []
            for a in np.arange(0.0, 50.0 - WIN + 1e-6, WIN):
                parts = []
                for tx in (1, 2, 3):
                    t, amp = links[tx]; t0 = t[0] if len(t) else 0.0; m = (t >= t0 + a) & (t < t0 + a + WIN); parts.append((t[m], amp[m]))
                n_min = min(len(p[0]) for p in parts)
                if n_min < 100: continue
                tt = parts[0][0][:n_min]; per, joint = window([p[1][:n_min] for p in parts], tt - tt[0]); wins.append(dict(per=per, joint=joint))
            out.append(dict(set="house", place="our house built scenes", band="", n=n, acts=kind, why=st, path=repr(spec[2]), wins=wins))
    return out


# ------------------------------------------------------------------ scoring
def summarize(rows):
    """per recording: per-link medians and joint values of the three measures, with the place's empty levels"""
    lev = {}
    for key in {(r["set"], r["place"], r["band"]) for r in rows}:
        E = [w for r in rows if (r["set"], r["place"], r["band"]) == key and r["n"] == 0 for w in r["wins"]]
        if E:
            nl = len(E[0]["per"])
            lev[key] = dict(link=[float(np.percentile([w["per"][l][0] for w in E], 95)) for l in range(nl)], joint=float(np.percentile([w["joint"][0] for w in E], 95)))
    for r in rows:
        key = (r["set"], r["place"], r["band"]); L = lev.get(key); vals = defaultdict(list)
        for w in r["wins"]:
            per = [np.array(x) for x in w["per"]]; jo = np.array(w["joint"])
            t1 = [shares(x) for x in per]; vals["link_top1"].append(np.median([x[0] for x in t1])); vals["link_erank"].append(np.median([x[1] for x in t1]))
            s = shares(jo); vals["joint_top1"].append(s[0]); vals["joint_erank"].append(s[1])
            if L:
                vals["link_nabove"].append(np.median([np.sum(x > L["link"][l]) for l, x in enumerate(per)])); vals["joint_nabove"].append(float(np.sum(jo > L["joint"])))
        r["f"] = {k: float(np.median(v)) for k, v in vals.items() if v}
    return rows


def auc(pos, neg):
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    if not len(pos) or not len(neg): return np.nan
    return float(np.mean((pos[:, None] > neg[None, :]) + 0.5 * (pos[:, None] == neg[None, :])))


def bal(pos, neg, d, c):
    if not len(pos) or not len(neg): return np.nan
    return 0.5 * (np.mean(d * np.asarray(pos) >= c) + np.mean(d * np.asarray(neg) < c))


def main():
    cache = Path(sys.argv[1]); cache.mkdir(parents=True, exist_ok=True); feat = cache / "s4n_features.json"
    if feat.exists(): rows = json.loads(feat.read_text())
    else:
        rows = []
        with get_context("fork").Pool(6) as pool:
            rows += pool.map(wimans_work, wimans_rows(), chunksize=8); print(f"WiMANS: {len(rows)} samples", flush=True)
            import wicount
            rows += pool.map(wicount_work, [(r, str(cache)) for r in wicount.recordings(EXT / "wicount/unzipped")]); print("WiCount done", flush=True)
            br = sorted(str(p) for p in (EXT / "brescia_count_14651521/unzipped/csiq_dataset").rglob("capture*.csv"))
            rows += [x for x in pool.map(brescia_work, br) if x]; print("Brescia done", flush=True)
        rows += house_rows(); print("house done", flush=True)
        feat.write_text(json.dumps(rows))
    rows = summarize(rows)
    place = lambda r: f"{r['set']} {r['place']} {r['band']}".strip() if r["set"] == "WiMANS" else (r["place"] if r["set"] != "Brescia" else r["place"])
    groups = defaultdict(list)
    for r in rows: groups[place(r)].append(r)
    train = place(dict(set=TRAIN[0], place=TRAIN[1], band=TRAIN[2]))
    print(f"COUNTING BY STRUCTURE (exploratory; plan 45242fb). Cuts chosen on {train}; scored elsewhere.")
    print("recordings (people present) per place: " + "; ".join(f"{p}: " + ", ".join(f"{n}:{sum(r['n'] == n for r in g)}" for n in sorted({r['n'] for r in g})) for p, g in groups.items()))
    br = [r for r in rows if r["set"] == "Brescia"]
    if br: print(f"Brescia: median packets per 3 s window {np.median([r.get('pkts_per_win', 0) for r in br]):.0f}; windows per capture {np.median([len(r['wins']) for r in br]):.0f}")
    feats = [f"{w}_{m}" for w in WAYS for m in MEAS]
    tr = [r for r in groups[train] if r["n"] >= 1 and all(k in r["f"] for k in feats)]
    print("\nQ5a, ONE AGAINST MORE THAN ONE: the cut with the best balanced accuracy on the training place, then elsewhere (AUC in brackets)")
    rules = {}
    for k in feats:
        pos = [r["f"][k] for r in tr if r["n"] >= 2]; neg = [r["f"][k] for r in tr if r["n"] == 1]; best = (-1, 1, 0.0)
        for d in (1, -1):
            for c in np.unique(d * np.asarray(pos + neg)):
                b = bal(pos, neg, d, c)
                if b > best[0]: best = (b, d, float(c))
        rules[k] = best
    for k in feats:
        b0, d, c = rules[k]; line = []
        for p, g in groups.items():
            pos = [r["f"][k] for r in g if r["n"] >= 2 and k in r["f"]]; neg = [r["f"][k] for r in g if r["n"] == 1 and k in r["f"]]
            if pos and neg: line.append(f"{p} {bal(pos, neg, d, c):.2f} ({auc(d * np.asarray(pos), d * np.asarray(neg)):.2f})")
        print(f"  {k:13s} {'higher' if d == 1 else 'lower'} = more people: " + "; ".join(line))
    bestk = max(feats, key=lambda k: rules[k][0])
    print(f"\n  best on the training place: {bestk}. C3's level result, known before: " + "; ".join(f"{p} {v}" for p, v in C3_KNOWN.items()))
    wim = [p for p in groups if p.startswith("WiMANS") and p != train]
    b0, d, c = rules[bestk]
    tests = [bal([r["f"][bestk] for r in groups[p] if r["n"] >= 2], [r["f"][bestk] for r in groups[p] if r["n"] == 1], d, c) for p in wim]
    worth = all(x >= 0.75 for x in tests)
    print(f"  WORTH PROPOSING (balanced >= 0.75 on every other WiMANS case): {'yes' if worth else 'no'} (" + ", ".join(f"{x:.2f}" for x in tests) + ")")
    print("\n  by activity in WiMANS (balanced with the trained cut; AUC): all moving = several all walking against one walking; all still = several all still against one still")
    for p in [x for x in groups if x.startswith("WiMANS")]:
        g = groups[p]; out = []
        for name, P, N in (("all moving", [r for r in g if r["n"] >= 2 and r["why"] == "all walking"], [r for r in g if r["n"] == 1 and r["acts"] == "walk"]),
                           ("all still", [r for r in g if r["n"] >= 2 and r["why"] == "all still"], [r for r in g if r["n"] == 1 and r["acts"] == "nothing"])):
            pv = [r["f"][bestk] for r in P]; nv = [r["f"][bestk] for r in N]
            out.append(f"{name} {bal(pv, nv, d, c):.2f} ({auc(d * np.asarray(pv), d * np.asarray(nv)):.2f}; {len(pv)} vs {len(nv)})" if pv and nv else f"{name}: none")
        print(f"    {p}: " + "; ".join(out))
    print(f"\nQ5b, 1 / 2 / 3+ on {bestk}: two cuts with the best mean recall on the training place")
    sc = lambda r: d * r["f"][bestk]; cls = lambda n: 0 if n == 1 else (1 if n == 2 else 2)
    T = [(sc(r), cls(r["n"])) for r in tr]; q = np.unique(np.quantile([s for s, _ in T], np.linspace(0.02, 0.98, 49))); best = (-1, 0, 0)
    for c1, c2 in itertools.combinations(q, 2):
        rec = [np.mean([(0 if s < c1 else (1 if s < c2 else 2)) == k for s, kk in T if kk == k]) for k in (0, 1, 2) if any(kk == k for _, kk in T)]
        if np.mean(rec) > best[0]: best = (float(np.mean(rec)), c1, c2)
    _, c1, c2 = best
    for p, g in groups.items():
        G_ = [(sc(r), cls(r["n"])) for r in g if r["n"] >= 1 and bestk in r["f"]]
        rec = {k: np.mean([(0 if s < c1 else (1 if s < c2 else 2)) == k for s, kk in G_ if kk == k]) for k in (0, 1, 2) if any(kk == k for _, kk in G_)}
        if len(rec) >= 2: print(f"  {p}: recall 1 / 2 / 3+ = " + " / ".join(f"{rec[k]:.2f}" if k in rec else "–" for k in (0, 1, 2)) + f"; mean {np.mean(list(rec.values())):.2f}")
    hs = [r for r in rows if r["set"] == "house"]
    if hs:
        print("\nOUR HOUSE, built scenes (per 50 s scene window, the median over its 3 s windows): AUC against the one-person control")
        one = [r["f"][k] for r in hs for k in [bestk] if r["n"] == 1]
        for kind in ("two walkers, same room", "two walkers, two rooms"):
            two = [r["f"][bestk] for r in hs if r["acts"] == kind]
            print(f"  {kind}: {bestk} AUC {auc(d * np.asarray(two), d * np.asarray(one)):.2f} ({len(two)} against {len(one)}); balanced with the trained cut {bal(two, one, d, c):.2f}")


if __name__ == "__main__":
    main()
