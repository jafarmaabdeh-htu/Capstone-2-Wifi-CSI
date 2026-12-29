"""Study M follow-up (exploratory; the idea came from M1, so it is a variant chosen after looking): normalise each
training field of a packet by its OWN mean (legacy LTF and HT-LTF separately) instead of both together. M1 found that the
largest shape of the packet-to-packet noise on yellow (and on white with the Mac's Wi-Fi on) is a contrast between the
two fields (legacy against HT of the same subcarrier: correlation -0.90 on yellow), which per-field normalisation removes
exactly. Compared before / after on tonight's data: the white floor; the fast and slow statistics' empty-house levels;
sitting, lying, standing and walking against nobody home; and which board is highest for walking and standing per room."""
import importlib.util, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).parent))
import ampcache, rawwin
spec = importlib.util.spec_from_file_location("nt", ROOT / "phase1/analysis/2026-12-22_night_tracker_rule.py"); nt = importlib.util.module_from_spec(spec); spec.loader.exec_module(nt)
STAMP = "2026-12-21_223210"; OWN = {"Room C": 0, "Room B": 1, "Room A": 2}; LF = rawwin.LTF[rawwin.GOOD]
d = nt.load(Path(sys.argv[1]) / f"rawtrace_{STAMP}.npz"); c = ampcache.load(Path(sys.argv[2]), STAMP)
_, _, _, segs, rep = nt.truth_of(d, ROOT / f"phase1/data/{STAMP}_session.json")
def perfield(amp):
    out = amp.copy()
    for f in (0, 1):
        m = LF == f; out[:, m] = amp[:, m] / np.maximum(amp[:, m].mean(1, keepdims=True), 1e-9)
    return out
def get(k, a, b, pf):
    t, seq, _, amp = ampcache.window(c, k + 1, a, b); return t, seq, (perfield(amp) if pf else amp)
def floor(seq, amp):
    p = np.where(np.diff(seq) == 1)[0]; return 10 * np.log10(((amp[p + 1] - amp[p]) ** 2).mean() / 2)
def fast2(t, seq, amp, a, b):
    st = np.arange(a, b - 2 + 1e-9, 1.0); out = []
    i0 = np.searchsorted(t, st); i1 = np.searchsorted(t, st + 2)
    for i, j in zip(i0, i1):
        if j - i < 100: continue
        x = amp[i:j]; q = seq[i:j]; x = x - x.mean(0); tt = (q - q.mean()).astype(float); x = x - np.outer(tt, (tt @ x) / max(tt @ tt, 1e-9))
        var = (x ** 2).mean(0); p = np.where(np.diff(q) == 1)[0]
        if len(p) >= 30: out.append(np.mean((x[p] * x[p + 1]).mean(0) / np.maximum(var, 1e-12)))
    return np.array(out)
def slow(t, amp, a, b):
    bi = np.floor(t / 0.25).astype(np.int64); sel = (bi >= int(np.ceil(a / 0.25))) & (bi < int(np.floor(b / 0.25))); idx = bi[sel]
    _, start = np.unique(idx, return_index=True); X = np.add.reduceat(amp[sel], start, axis=0) / np.diff(np.append(start, len(idx)))[:, None]
    X = X - X.mean(0); f = np.fft.rfftfreq(len(X), 0.25); F = np.fft.rfft(X, axis=0); F[f < 0.08] = 0; X = np.fft.irfft(F, n=len(X), axis=0)
    return float(np.mean((X[:-1] * X[1:]).sum(0) / np.maximum((X ** 2).sum(0), 1e-12)))
def auc(p, q): return float(np.mean([(x > y) + 0.5 * (x == y) for x in p for y in q]))
nob = [g for g in segs if g["kind"] in ("baseline", "test")]
for pf in (False, True):
    tag = "PER-FIELD normalisation" if pf else "joint normalisation (as used so far)"
    print(f"\n=== {tag} ===")
    fl = [[floor(get(k, g["t_start"], g["t_stop"], pf)[1], get(k, g["t_start"], g["t_stop"], pf)[2]) for g in nob] for k in range(3)]
    print("  white floor per link, nobody home (#1, #2 Wi-Fi on; #33 off): " + "; ".join(f"TX{k + 1} " + "/".join(f"{v:.1f}" for v in fl[k]) + " dB" for k in range(3)))
    F2 = [np.concatenate([fast2(*get(k, g["t_start"], g["t_stop"], pf), g["t_start"], g["t_stop"]) for g in nob]) for k in range(3)]
    print("  fast 2 s lag-1 with nobody home: median " + "/".join(f"{np.median(v):+.3f}" for v in F2) + ", robust spread " + "/".join(f"{1.4826 * np.median(np.abs(v - np.median(v))):.3f}" for v in F2)
          + ", blip threshold (median + 5 spreads) " + "/".join(f"{np.median(v) + 5 * 1.4826 * np.median(np.abs(v - np.median(v))):+.3f}" for v in F2))
    # slow statistic, own board, 110 s chunks; and best of 3 links, 50 s windows
    emp110 = [[slow(*get(k, g["t_start"] + o, g["t_start"] + o + 110, pf)[::2], g["t_start"] + o, g["t_start"] + o + 110) for k in range(3)] for g in nob for o in (10, 120)]
    emp50 = [[slow(*get(k, g["t_start"] + 50 * i, g["t_start"] + 50 * (i + 1), pf)[::2], g["t_start"] + 50 * i, g["t_start"] + 50 * (i + 1)) for k in range(3)] for g in nob for i in range(6)]
    E110 = np.array(emp110); E50 = np.array(emp50)
    print("  slow lag-1 with nobody home (110 s, per link median): " + "/".join(f"{v:+.3f}" for v in np.median(E110, 0)) + "; 50 s best-of-3 99th pct " + f"{np.percentile(E50.max(1), 99):+.3f}")
    for act in ("sitting", "lying", "standing"):
        gs = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == act and g["place"] in OWN and g["t_stop"] - g["t_start"] >= 119]
        own110 = [slow(*get(OWN[g["place"]], g["t_start"] + 10, g["t_stop"], pf)[::2], g["t_start"] + 10, g["t_stop"]) for g in gs]
        emp_own = [E110[:, OWN[g["place"]]] for g in gs]
        a110 = np.mean([np.mean([(x > y) + 0.5 * (x == y) for y in e]) for x, e in zip(own110, emp_own)])
        best50 = [max(slow(*get(k, g["t_start"] + 10 + 50 * i, g["t_start"] + 60 + 50 * i, pf)[::2], g["t_start"] + 10 + 50 * i, g["t_start"] + 60 + 50 * i) for k in range(3)) for g in gs for i in range(2)]
        print(f"  {act:8s}: own board 110 s AUC vs nobody home {a110:.2f}; best of 3 links 50 s AUC {auc(best50, E50.max(1)):.2f}; above the 50 s 99th pct {sum(v > np.percentile(E50.max(1), 99) for v in best50)}/{len(best50)}")
    # which board is highest, walking (fast median over the step) and standing (slow), per room
    for act in ("walking", "standing"):
        line = []
        for room, k_own in OWN.items():
            gs = [g for g in segs if g["kind"] == "teach" and g["id"] not in rep and g["act"] == act and g["place"] == room]
            hits = 0; prof = []
            for g in gs:
                if act == "walking":
                    v = [np.median(fast2(*get(k, g["t_start"] + 10, g["t_start"] + 60, pf), g["t_start"] + 10, g["t_start"] + 60)) for k in range(3)]
                else:
                    v = [slow(*get(k, g["t_start"] + 10, g["t_start"] + 60, pf)[::2], g["t_start"] + 10, g["t_start"] + 60) for k in range(3)]
                prof.append(v); hits += int(np.argmax(v)) == k_own
            line.append(f"{room} {hits}/{len(gs)} (median " + "/".join(f"{x:+.3f}" for x in np.median(prof, 0)) + ")")
        print(f"  own board highest, {act}: " + "; ".join(line))
