"""Study 1 again, per field (exploratory): the static picture. Unit: a still step or a 2-minute nobody-home chunk, first
30 s dropped; per link the mean normalised amplitude shape in dB (107 values). Distance: RMS dB difference across
subcarriers, per link, summed over the three links.
(a) drift: distance between nobody-home chunks against their time gap, per field and joint;
(b) the room of a still person from the static picture alone: nearest neighbour in the OTHER round, same posture (lying,
    sitting, standing posture steps: 3 rooms x 2 rounds, chance 2 of 6), and across postures (sitting and standing as the
    reference, lying tested);
(c) a person against the nobody-home chunk nearest in time, next to nobody-home pairs at similar gaps (CONFOUNDED until
    the user says where they waited during the Empty recordings)."""
import importlib.util, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import rawwin
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
STAMP = "2026-12-21_223210"; G = rawwin.GOOD; LF = rawwin.LTF[G]
d = nt.load(Path(sys.argv[1]) / f"rawtrace_{STAMP}.npz")
_, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
round1 = {3, 4, 5, 6, 7, 8, 10, 11, 12, 14, 15, 29, 30}
units = []
for g in segs:
    if g["kind"] == "teach" and g["id"] not in rep and g["act"] in ("sitting", "lying", "standing") and not g.get("mark") and g["place"] in ("Room A", "Room B", "Room C"):
        units.append(dict(kind=g["act"], room=g["place"], rnd=1 if g["id"] in round1 else 2, key=str(g["id"]), a=g["t_start"] + 30, b=g["t_stop"]))
    if g["kind"] in ("baseline", "test"):
        for i in range(int((g["t_stop"] - g["t_start"]) // 120)):
            units.append(dict(kind="empty", room=None, rnd=0, key=f"{g['id']}_{i}", a=g["t_start"] + 120 * i + 30, b=g["t_start"] + 120 * (i + 1)))
data = rawwin.load(ROOT / f"phase1/data/{STAMP}_session.csi.txt", [(u["key"], u["a"], u["b"]) for u in units])
def shape(csi, perfield):
    amp = np.abs(csi[:, G]).astype(np.float64)
    if perfield:
        for f in (0, 1):
            m = LF == f; amp[:, m] /= np.maximum(amp[:, m].mean(1, keepdims=True), 1e-9)
    else:
        amp /= np.maximum(amp.mean(1, keepdims=True), 1e-9)
    return 20 * np.log10(np.maximum(amp.mean(0), 1e-3))
for pf in (True, False):
    for u in units:
        u[pf] = [shape(data[u["key"]][tx][2], pf) for tx in (1, 2, 3)]
def dist(u, v, pf): return sum(np.sqrt(np.mean((x - y) ** 2)) for x, y in zip(u[pf], v[pf]))
E = sorted([u for u in units if u["kind"] == "empty"], key=lambda u: u["a"])
print("(a) drift between nobody-home chunks: summed RMS dB distance against time gap")
for pf in (True, False):
    pts = [(abs(v["a"] - u["a"]) / 60, dist(u, v, pf)) for i, u in enumerate(E) for v in E[i + 1:]]
    near = [x for g_, x in pts if g_ < 5]; far = [x for g_, x in pts if g_ > 60]
    print(f"  {'per field' if pf else 'joint    '}: gap under 5 min median {np.median(near):.2f} dB (n={len(near)}); gap over 60 min median {np.median(far):.2f} dB (n={len(far)})")
print("\n(b) room of a still person from the static picture (nearest neighbour in the other round), per field / joint")
for pf in (True, False):
    line = []
    for post in ("lying", "sitting", "standing"):
        P = [u for u in units if u["kind"] == post]
        ok = sum(min([v for v in P if v["rnd"] != u["rnd"]], key=lambda v: dist(u, v, pf))["room"] == u["room"] for u in P)
        line.append(f"{post} {ok}/{len(P)}")
    ref = [u for u in units if u["kind"] in ("sitting", "standing")]; L = [u for u in units if u["kind"] == "lying"]
    okx = sum(min(ref, key=lambda v: dist(u, v, pf))["room"] == u["room"] for u in L)
    print(f"  {'per field' if pf else 'joint    '}: " + ", ".join(line) + f"; across postures (sitting + standing as reference, lying tested) {okx}/{len(L)} (chance 2 of 6)")
print("\n(c) person against the nobody-home chunk nearest in time (per field), next to nobody-home pairs at similar gaps (CONFOUNDED)")
for post in ("lying", "sitting", "standing"):
    P = [u for u in units if u["kind"] == post]; dd = []; gg = []
    for u in P:
        e = min(E, key=lambda v: abs(v["a"] - u["a"])); dd.append(dist(u, e, True)); gg.append(abs(e["a"] - u["a"]) / 60)
    ref = [dist(u, v, True) for i, u in enumerate(E) for v in E[i + 1:] if abs(abs(v["a"] - u["a"]) / 60 - np.median(gg)) < 30]
    print(f"  {post:8s}: median distance {np.median(dd):.2f} dB at a median gap of {np.median(gg):.0f} min; nobody-home pairs at similar gaps median {np.median(ref) if ref else np.nan:.2f} dB (n={len(ref)})")
