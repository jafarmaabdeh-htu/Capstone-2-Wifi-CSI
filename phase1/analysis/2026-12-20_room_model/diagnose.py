import json, sys
import numpy as np
import warnings; warnings.simplefilter("ignore")
sys.path.insert(0, "/Users/camel/Documents/University/CSIWifi/phase1/session")
import session as S
d = np.load(sys.argv[1]); T = d["T"]; F = {1: d["F1"], 2: d["F2"], 3: d["F3"]}; segs = json.loads(str(d["segs"]))
TXS = (1, 2, 3)
def mask(g): return (T >= g["lo"]) & (T <= g["hi"])
B = next(g for g in segs if g["kind"] == "baseline" and g["base_id"] == 2)
W = [g for g in segs if g["kind"] == "teach"]
ROUND = {g["id"]: (1 if g["id"] <= 6 else 2) for g in W}
print("walks:", [(g["id"], g["place"], ROUND[g["id"]], round(g["hi"] - g["lo"])) for g in W])
# the page's 63 features against baseline #2
mb = mask(B)
X = np.full((len(T), 63), np.nan)
for k, tx in enumerate(TXS):
    R = F[tx][:, :S.NR]; okb = mb & ~np.isnan(R).any(1)
    bb = {"profile": R[okb, 9:116].mean(0), "rssi": float(R[okb, 116].mean()), "still_median": float(np.median(R[okb, 0]))}
    for i in np.where(~np.isnan(R).any(1))[0]:
        X[i, k * 21:(k + 1) * 21] = S.features(R[i], bb)
NAMES = ["log motion"] + [f"log cv band{i}" for i in range(1, 9)] + [f"profile dev band{i}" for i in range(1, 9)] + ["profile dev RMS", "RSSI vs base", "log slow", "motion vs still"]
FN = [f"TX{tx} {n}" for tx in TXS for n in NAMES]
STATIC = [k * 21 + j for k in range(3) for j in range(9, 19)]
DYN = [k * 21 + j for k in range(3) for j in list(range(0, 9)) + [19, 20]]
np.save(sys.argv[2], X)
# per-segment means
rooms = sorted({g["place"] for g in W})
M = {g["id"]: np.nanmean(X[mask(g)], 0) for g in W}
Vw = np.nanmean([np.nanvar(X[mask(g)], 0) for g in W], 0)
room_mean = {r: np.mean([M[g["id"]] for g in W if g["place"] == r], 0) for r in rooms}
V_room = np.var(np.stack(list(room_mean.values())), 0)
V_round = np.mean([np.var(np.stack([M[g["id"]] for g in W if g["place"] == r]), 0) for r in rooms], 0)
ratio = V_room / np.maximum(V_round, 1e-12)
order = np.argsort(-ratio)
print("\nfeatures that keep the room across rounds (room variance / same-room-different-round variance), top 15:")
for j in order[:15]:
    print(f"   {FN[j]:28s} ratio {ratio[j]:6.1f}   room means " + " ".join(f"{r[-1] if r != 'Hallway' else 'H'}:{room_mean[r][j]:+.2f}" for r in rooms) + f"   within-walk sd {np.sqrt(Vw[j]):.2f}")
print("\nthe static (signal-shape / RSSI vs baseline) features: median ratio", round(float(np.median(ratio[STATIC])), 2), "| dynamic (motion) features: median ratio", round(float(np.median(ratio[DYN])), 2))
print("worst drifters (ratio, lowest):", ", ".join(f"{FN[j]} {ratio[j]:.2f}" for j in order[-8:]))
# honest LOSO with subsets, page LDA
def loso(cols, label=""):
    pairs = []
    for g in W:
        tr = [h for h in W if h["id"] != g["id"]]
        Xtr = np.vstack([X[mask(h)][:, cols] for h in tr]); ytr = sum([[h["place"]] * int(mask(h).sum()) for h in tr], [])
        ok = ~np.isnan(Xtr).any(1); Xtr = Xtr[ok]; ytr = list(np.array(ytr)[ok])
        m = S.LDA().fit(Xtr, ytr)
        Xte = X[mask(g)][:, cols]; Xte = Xte[~np.isnan(Xte).any(1)]
        p, _ = m.proba(Xte)
        pairs += [(g["place"], m.classes[i]) for i in p.argmax(1)]
    acc = np.mean([a == b for a, b in pairs])
    rec = {r: np.mean([b == r for a, b in pairs if a == r]) for r in rooms}
    print(f"   {label:46s} {100*acc:5.1f} %   " + "  ".join(f"{r}: {100*v:3.0f}%" for r, v in rec.items()))
print("\nleave-one-walk-out (the page's honest check), page model, by feature set:")
loso(list(range(63)), "all 63 (the page now)")
loso(DYN, "motion only (33: spread, bands, slow, vs still)")
loso(STATIC, "signal shape / RSSI vs baseline only (30)")
for k, tx in enumerate(TXS):
    loso(list(range(k * 21, (k + 1) * 21)), f"TX{tx} alone (21)")
    loso([c for c in DYN if c // 21 == k], f"TX{tx} motion only (11)")
