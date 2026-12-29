"""Amendment 4, C (exploratory, no tuning): how sturdy is "a standing person is visible to the slow lag-1"?
 1. Grid: block rate 2 / 4 / 5 Hz x trend cut 0.05 / 0.08 / 0.1 Hz: AUC standing (Part 1 standing and Part 2 marks)
    vs nobody home (50 s chunks of the baseline and both Empty tests), and detections at each setting's own threshold
    (99th percentile of the nobody-home chunks); sitting and lying flagged at that threshold.
 2. Thresholds (4 Hz, 0.08 Hz) from the early nobody-home recordings (baseline and Empty test 1, 22:34-22:46) applied to
    the late standing steps (Part 2), and from the late one (Empty test 2, 00:44) applied to the early ones (Part 1).
 3. The first 20 s against the last 20 s of each standing step (does the signal fade as a person settles?).

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_standing_sturdiness.py phase1/data/2026-12-21_223210_session.json
"""
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import corrections  # noqa: E402
import rawwin  # noqa: E402


def slow_lag1(t, csi, a, b, hz, cut):
    amp = np.abs(csi[:, rawwin.GOOD]).astype(np.float64)
    if os.environ.get("CSI_PERFIELD") == "1":                  # the page's scaling (D-044): each training field by its own mean
        for fld in (0, 1):
            m_ = rawwin.LTF[rawwin.GOOD] == fld; amp[:, m_] /= np.maximum(amp[:, m_].mean(1, keepdims=True), 1e-9)
    else:
        amp /= np.maximum(amp.mean(1, keepdims=True), 1e-9)
    g, _ = rawwin.grid(t, amp, a, b, hz)
    x = g - g.mean(0)
    f = np.fft.rfftfreq(len(x), 1 / hz); F = np.fft.rfft(x, axis=0); F[f < cut] = 0; x = np.fft.irfft(F, n=len(x), axis=0)
    return float(np.mean((x[:-1] * x[1:]).sum(0) / np.maximum((x ** 2).sum(0), 1e-12)))


def auc(pos, neg):
    pos, neg = np.asarray(pos), np.asarray(neg)
    return float(((pos[:, None] > neg[None]) + 0.5 * (pos[:, None] == neg[None])).mean())


def main():
    sp = Path(sys.argv[1]); side = json.loads(sp.read_text())
    corr = corrections.load(sp); rep = corrections.replaced(corr); relab = {r["segment"]: r["corrected"] for r in corr["relabel"]}
    segs = [g for g in side["segments"] if g.get("duration") and not g["deleted"]]
    for g in segs:
        g["activity"] = relab.get(g["id"], g.get("activity"))
    stand = [g for g in segs if g["kind"] == "teach" and g["activity"] == "standing" and g["id"] not in rep]
    rest = [g for g in segs if g["kind"] == "teach" and g["activity"] in ("sitting", "lying") and g["id"] not in rep]
    empt = [g for g in segs if g["kind"] in ("baseline", "test")]
    wins = [(("s", g["id"]), g["t_start"], g["t_stop"]) for g in stand + rest] + [(("e", g["id"], i), g["t_start"] + 50 * i, g["t_start"] + 50 * (i + 1)) for g in empt for i in range(6)]
    data = rawwin.load(sp.parent / side["raw_file"], wins)
    def score(key, a, b, hz, cut):
        return max(slow_lag1(data[key][tx][0], data[key][tx][2], a, b, hz, cut) for tx in (1, 2, 3))
    print("1. grid: AUC standing vs nobody home | standing detected / sitting or lying flagged at the setting's own threshold")
    print("            cut 0.05 Hz                cut 0.08 Hz                cut 0.10 Hz")
    for hz in (2.0, 4.0, 5.0):
        cells = []
        for cut in (0.05, 0.08, 0.10):
            E = [score(("e", g["id"], i), g["t_start"] + 50 * i, g["t_start"] + 50 * (i + 1), hz, cut) for g in empt for i in range(6)]
            Sv = [score(("s", g["id"]), g["t_start"] + 10, g["t_start"] + 60, hz, cut) for g in stand]
            Rv = [score(("s", g["id"]), g["t_start"] + 10, g["t_start"] + 60, hz, cut) for g in rest]
            thr = np.percentile(E, 99)
            cells.append(f"AUC {auc(Sv, E):.2f} {sum(v > thr for v in Sv):2d}/{len(Sv)} {sum(v > thr for v in Rv)}/{len(Rv)}")
        print(f"  {hz:.0f} Hz:   " + "   ".join(cells))
    print("\n2. thresholds from one part of the night applied to another (4 Hz, 0.08 Hz):")
    early = [g for g in empt if g["id"] in (1, 2)]; late = [g for g in empt if g["id"] == 33]
    p1 = [g for g in stand if not g.get("mark")]; p2 = [g for g in stand if g.get("mark")]
    for src, tgt, name in ((early, p2, "early empties (22:34-22:46) -> Part 2 standing (01:04-02:04)"), (late, p1, "late empty (00:44) -> Part 1 standing (22:51-00:35)")):
        E = [score(("e", g["id"], i), g["t_start"] + 50 * i, g["t_start"] + 50 * (i + 1), 4.0, 0.08) for g in src for i in range(6)]
        thr = np.percentile(E, 99)
        Sv = [score(("s", g["id"]), g["t_start"] + 10, g["t_start"] + 60, 4.0, 0.08) for g in tgt]
        Rv = [score(("s", g["id"]), g["t_start"] + 10, g["t_start"] + 60, 4.0, 0.08) for g in rest]
        print(f"  {name}: threshold {thr:.3f} from {len(E)} chunks; standing detected {sum(v > thr for v in Sv)}/{len(Sv)}; sitting or lying flagged {sum(v > thr for v in Rv)}/{len(Rv)}")
    print("\n3. first 20 s vs last 20 s of each standing step (4 Hz, 0.08 Hz; best link):")
    pairs = []
    for g in stand:
        a = score(("s", g["id"]), g["t_start"] + 5, g["t_start"] + 25, 4.0, 0.08); b = score(("s", g["id"]), g["t_stop"] - 20, g["t_stop"], 4.0, 0.08)
        pairs.append((g, a, b))
    d = np.array([b - a for _, a, b in pairs])
    print(f"  median first {np.median([a for _, a, _ in pairs]):.3f}, last {np.median([b for _, _, b in pairs]):.3f}; last lower in {int((d < 0).sum())}/{len(d)} steps "
          f"(Part 1: {sum(1 for g, a, b in pairs if not g.get('mark') and b < a)}/{sum(1 for g, _, _ in pairs if not g.get('mark'))}, "
          f"Part 2: {sum(1 for g, a, b in pairs if g.get('mark') and b < a)}/{sum(1 for g, _, _ in pairs if g.get('mark'))})")
    E20 = [score(("e", g["id"], i), g["t_start"] + 50 * i, g["t_start"] + 50 * i + 20, 4.0, 0.08) for g in empt for i in range(6)]
    thr20 = np.percentile(E20, 99)
    print(f"  20 s nobody-home threshold {thr20:.3f}: detected in the first 20 s {sum(a > thr20 for _, a, _ in pairs)}/{len(pairs)}, in the last 20 s {sum(b > thr20 for _, _, b in pairs)}/{len(pairs)}")


if __name__ == "__main__":
    main()
