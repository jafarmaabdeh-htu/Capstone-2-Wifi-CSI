"""Exploratory (counted; split fixed before looking): walking against standing by how fast the body's signal
decorrelates, not by how strong it is. Per 50 s window (J1's windows: 10-60 s after each start; four sessions) and link,
per-field amplitude at 100 Hz, mean removed per window; rho(k) = lag-k autocorrelation by true sequence-number lag
(lost packets respected), averaged over subcarriers, k = 1, 2, 3, 5, 10, 20, 50; the link with the highest rho(1);
R(k) = rho(k) / rho(1) (the body's share of the variance cancels). Development / held-out: within each class and session,
recordings alternate in recording order (1st, 3rd, ... development; 2nd, 4th, ... held-out). On development ONE lag and
threshold are chosen (best balanced accuracy, walking below the threshold); held-out scored once, next to the registered
magnitude split (fast median above 0.05) on the same recordings.

    CSI_PERFIELD=1 ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_speed_split.py CACHE_DIR PF_J1_JSON
"""
import json, os, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import ampcache
assert os.environ.get("CSI_PERFIELD") == "1"
LAGS = (1, 2, 3, 5, 10, 20, 50)
cache = Path(sys.argv[1]); J = json.loads(Path(sys.argv[2]).read_text()); caches = {}
def rho(seq, amp):
    x = amp - amp.mean(0); var = (x ** 2).mean(0); s0 = seq - seq.min(); pos = np.full(s0.max() + max(LAGS) + 1, -1); pos[s0] = np.arange(len(s0))
    out = []
    for k in LAGS:
        j = pos[s0 + k]; ok = j >= 0
        out.append(float(np.mean((x[ok] * x[j[ok]]).mean(0) / np.maximum(var, 1e-12))) if ok.sum() > 100 else np.nan)
    return np.array(out)
rows = []
for w in J["windows"]:
    if w["label"] not in ("walking", "standing", "sitting", "lying") or w.get("kind") == "replaced":
        continue
    st = w["stamp"]; caches.setdefault(st, ampcache.load(cache, st)); c = caches[st]
    best = None
    for k in (1, 2, 3):
        t, seq, _, amp = ampcache.window(c, k, w["a"], w["b"])
        if len(t) < 1000: continue
        if (np.diff(seq) <= 0).any():
            cut = np.where(np.diff(seq) <= 0)[0][-1] + 1; seq, amp = seq[cut:], amp[cut:]
        r = rho(seq, amp)
        if best is None or r[0] > best[0]: best = r
    fast = max(L["f"] for L in w["links"])
    rows.append(dict(label=w["label"], stamp=st, a=w["a"], R=best / best[0], r1=best[0], fast=fast))
# development / held-out by alternation within class and session (recording order)
by = defaultdict(list)
for r in rows: by[(r["label"], r["stamp"])].append(r)
for key, rs in by.items():
    for i, r in enumerate(sorted(rs, key=lambda r: r["a"])): r["half"] = "dev" if i % 2 == 0 else "held"
def auc(p, q): return float(np.mean([(x > y) + 0.5 * (x == y) for x in p for y in q])) if len(p) and len(q) else np.nan
print("R(k) = rho(k)/rho(1), median per class (all halves):")
for lab in ("walking", "standing", "sitting", "lying"):
    R = np.array([r["R"] for r in rows if r["label"] == lab])
    print(f"  {lab:8s} n={len(R):2d}: " + " ".join(f"k={k}:{v:+.2f}" for k, v in zip(LAGS, np.nanmedian(R, 0))) + f"; rho(1) median {np.median([r['r1'] for r in rows if r['label'] == lab]):.3f}")
print("AUC of 'standing has the higher R(k)' (standing vs walking), development / held-out:")
for i, k in enumerate(LAGS):
    a = [auc([r["R"][i] for r in rows if r["label"] == "standing" and r["half"] == h], [r["R"][i] for r in rows if r["label"] == "walking" and r["half"] == h]) for h in ("dev", "held")]
    print(f"  k={k:2d}: {a[0]:.2f} / {a[1]:.2f}")
best = None
for i, k in enumerate(LAGS):
    if k == 1: continue
    W = [r["R"][i] for r in rows if r["label"] == "walking" and r["half"] == "dev"]; S = [r["R"][i] for r in rows if r["label"] == "standing" and r["half"] == "dev"]
    for th in np.unique(np.concatenate([W, S])):
        ba = (np.mean(np.array(W) <= th) + np.mean(np.array(S) > th)) / 2
        if best is None or ba > best[0]: best = (ba, i, k, th)
ba, i, k, th = best
print(f"chosen on development: lag {k} packets, walking if R({k}) <= {th:.3f} (development balanced accuracy {ba:.2f})")
for h in ("dev", "held"):
    W = [r for r in rows if r["label"] == "walking" and r["half"] == h]; S = [r for r in rows if r["label"] == "standing" and r["half"] == h]
    print(f"  {h:4s}: speed split: walking {sum(r['R'][i] <= th for r in W)}/{len(W)}, standing {sum(r['R'][i] > th for r in S)}/{len(S)} | "
          f"registered magnitude split (fast > 0.05): walking {sum(r['fast'] > 0.05 for r in W)}/{len(W)}, standing {sum(r['fast'] <= 0.05 for r in S)}/{len(S)}")
for lab in ("sitting", "lying"):
    v = [r["R"][i] for r in rows if r["label"] == lab]
    print(f"  {lab}: R({k}) " + ", ".join(f"{x:+.2f}" for x in v) + f" -> called walking {sum(x <= th for x in v)}/{len(v)} (if present)")
