"""S10b (exploratory, per field): the model comparison again, on the corrected per-field features, with nothing scored
on what it was trained on.

Features per 50 s window (the cold-start study's windows) and link: the fast and the slow statistic (per field), and,
after the gain-step correction fitted on differences, the slow statistic, the smooth projection and the packet-rate
plane share (from 2026-12-22_s11_flow_leads.py); 15 features, standardised on the training part.
A. Activity in five classes (walking, standing, sitting, lying, nobody home): trained on 2026-12-20 01:39 and 02:07
   (walking, nobody home) and 2026-12-21 round 1 (walking, standing, sitting, lying); scored on 2026-12-21 round 2,
   the floor marks and its nobody-home windows, and 2026-12-20 22:23. Nearest centroid and shrunk LDA.
B. Room of a walker: leave one session out (four sessions); strongest board (no training) against nearest centroid and
   shrunk LDA on the 15 features.
C. Room of a standing person: trained on round 1, scored on round 2 and the marks; strongest board (slow) against the
   models.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_s10b_models.py FEATURES_NPY
"""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
rows = list(np.load(sys.argv[1], allow_pickle=True)); R1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30}
side = json.loads((ROOT / "phase1/data/2026-12-21_223210_session.json").read_text()); MARK = {g["id"]: g.get("mark") for g in side["segments"]}
OWN_ROOM = {0: "Room C", 1: "Room B", 2: "Room A"}


def feats(e):
    v = []
    for k, tx in enumerate((1, 2, 3)):
        L = e["links"][k]; M = e["L"][tx]; v += [L["f"], L["s"], M["slow"], M["proj"], M["plane"]]
    return np.nan_to_num(np.array(v, float), nan=0.0)


def role(e):
    if e["stamp"] == "2026-12-21_223210":
        return "score" if e["label"] == "empty" or not (e["sid"] in R1 and not MARK.get(e["sid"])) else "train"
    return "score" if e["stamp"] == "2026-12-20_222340" else "train"


class NC:
    def fit(self, X, y):
        self.mu, self.sd = X.mean(0), X.std(0) + 1e-9; Z = (X - self.mu) / self.sd; self.cl = sorted(set(y)); self.c = np.array([Z[np.array(y) == c].mean(0) for c in self.cl]); return self
    def predict(self, X):
        Z = (X - self.mu) / self.sd; return [self.cl[i] for i in np.argmin(((Z[:, None, :] - self.c[None]) ** 2).sum(2), 1)]


class LDA(NC):
    def fit(self, X, y, shrink=0.5):
        super().fit(X, y); Z = (X - self.mu) / self.sd; y = np.array(y)
        W = sum(np.cov((Z[y == c] - Z[y == c].mean(0)).T, bias=True) * (y == c).sum() for c in self.cl) / len(y)
        self.Si = np.linalg.inv((1 - shrink) * W + shrink * np.eye(Z.shape[1])); self.pri = np.array([np.mean(y == c) for c in self.cl]); return self
    def predict(self, X):
        Z = (X - self.mu) / self.sd; d = np.array([np.einsum("ij,jk,ik->i", Z - c, self.Si, Z - c) for c in self.c]).T - 2 * np.log(self.pri)
        return [self.cl[i] for i in np.argmin(d, 1)]


for e in rows: e["role"] = role(e); e["x"] = feats(e)
tr = [e for e in rows if e["role"] == "train"]; te = [e for e in rows if e["role"] == "score"]
print(f"A. activity, five classes: training {len(tr)} windows " + str(dict(Counter(e['label'] for e in tr))) + f"; scored {len(te)} " + str(dict(Counter(e['label'] for e in te))))
for name, m in (("nearest centroid", NC()), ("shrunk LDA", LDA())):
    m.fit(np.array([e["x"] for e in tr]), [e["label"] for e in tr]); pr = m.predict(np.array([e["x"] for e in te]))
    print(f"  {name}: right {sum(p == e['label'] for p, e in zip(pr, te))} of {len(te)}; per class (rows truth: walking / standing / sitting / lying / nobody home)")
    for lab in ("walking", "standing", "sitting", "lying", "empty"):
        c = Counter(p for p, e in zip(pr, te) if e["label"] == lab)
        print(f"     {lab:8s}: " + " / ".join(str(c.get(k, 0)) for k in ("walking", "standing", "sitting", "lying", "empty")))
print("\nB. room of a walker, leave one session out (walking windows in Rooms A, B, C)")
W = [e for e in rows if e["label"] == "walking" and e.get("room") in ("Room A", "Room B", "Room C")]
for st in sorted({e["stamp"] for e in W}):
    trn = [e for e in W if e["stamp"] != st]; tst = [e for e in W if e["stamp"] == st]
    sb = sum(OWN_ROOM[int(np.argmax([L["f"] for L in e["links"]]))] == e["room"] for e in tst)
    line = f"  held out {st[5:16]} ({len(tst)}): strongest board {sb}"
    for name, m in (("nearest centroid", NC()), ("shrunk LDA", LDA())):
        m.fit(np.array([e["x"] for e in trn]), [e["room"] for e in trn]); pr = m.predict(np.array([e["x"] for e in tst])); line += f", {name} {sum(p == e['room'] for p, e in zip(pr, tst))}"
    print(line)
print("\nC. room of a standing person: trained on round 1, scored on round 2 and the marks (Rooms A, B, C)")
S = [e for e in rows if e["label"] == "standing" and e.get("room") in ("Room A", "Room B", "Room C") and e["stamp"] == "2026-12-21_223210"]
trn = [e for e in S if e["role"] == "train"]; tst = [e for e in S if e["role"] == "score"]
sb = sum(OWN_ROOM[int(np.argmax([e["L"][tx]["slow"] for tx in (1, 2, 3)]))] == e["room"] for e in tst)
line = f"  scored {len(tst)} (trained on {len(trn)}): strongest board (corrected slow) {sb}"
for name, m in (("nearest centroid", NC()), ("shrunk LDA", LDA())):
    m.fit(np.array([e["x"] for e in trn]), [e["room"] for e in trn]); pr = m.predict(np.array([e["x"] for e in tst])); line += f", {name} {sum(p == e['room'] for p, e in zip(pr, tst))}"
print(line)
