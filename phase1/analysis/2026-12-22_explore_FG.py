"""Exploration F (walking cadence, short-time spectra) and G (near / middle / far inside a room for a moving
person). Read-only. Pre-registered primary for F (amendment 2): the share of walking steps whose own board shows a
spectral peak in 1.3-2.5 Hz above the nobody-home chunks' 95th percentile. G is descriptive and untested.

    ~/.venvs/csi-wifi/bin/python phase1/analysis/2026-12-22_explore_FG.py phase1/data/2026-12-21_223210_session.json
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import corrections  # noqa: E402
import rawwin  # noqa: E402
import svgplot  # noqa: E402

IMG = ROOT / "docs/results/img"
OWN = {"Room A": 3, "Room B": 2, "Room C": 1}
HZ = 20.0


def first_pc(t, csi, t0, t1, hz=HZ, band=(0.5, 5.0)):
    amp = np.abs(csi[:, rawwin.GOOD]).astype(np.float64); amp /= np.maximum(amp.mean(1, keepdims=True), 1e-9)
    g, _ = rawwin.grid(t, amp, t0, t1, hz)
    n = len(g); x = g - g.mean(0)
    tt = np.arange(n) - (n - 1) / 2; x -= np.outer(tt, (tt @ x) / (tt @ tt))
    f = np.fft.rfftfreq(n, 1 / hz); F = np.fft.rfft(x, axis=0); F[(f < band[0]) | (f > band[1])] = 0
    x = np.fft.irfft(F, n=n, axis=0)
    u, s, vt = np.linalg.svd(x, full_matrices=False)
    return u[:, 0] * s[0]


def peak_score(pc, hz=HZ, lo=1.3, hi=2.5, band=(0.5, 5.0)):
    w = np.hanning(len(pc)); P = np.abs(np.fft.rfft(pc * w)) ** 2; f = np.fft.rfftfreq(len(pc), 1 / hz)
    inb = (f >= lo) & (f <= hi); ref = (f >= band[0]) & (f <= band[1])
    i = np.argmax(np.where(inb, P, -1))
    return float(P[i] / np.median(P[ref])), float(f[i])


def acf_windows(t, seq, csi, t0, t1, win=5.0):
    amp = np.abs(csi[:, rawwin.GOOD]).astype(np.float64); out = []
    for s in np.arange(t0, t1 - win + 1e-9, 1.0):
        sel = (t >= s) & (t < s + win); a = amp[sel]; q = seq[sel]
        if len(q) < 100:
            out.append((s + win / 2, np.nan)); continue
        x = a - a.mean(0); tt = (q - q.mean()).astype(float)
        x -= np.outer(tt, (tt @ x) / (tt @ tt)); i = np.where(np.diff(q) == 1)[0]; var = (x ** 2).mean(0)
        out.append((s + win / 2, float(np.mean((x[i] * x[i + 1]).mean(0) / np.maximum(var, 1e-12)))))
    return out


def svg_png(fig, name):
    p = IMG / name; fig.save(p)
    subprocess.run(["qlmanage", "-t", "-s", "1400", "-o", str(IMG), str(p)], capture_output=True, timeout=60)
    if (IMG / (p.name + ".png")).exists():
        (IMG / (p.name + ".png")).rename(p.with_suffix(".png"))
    return p


def main():
    sp = Path(sys.argv[1]); side = json.loads(sp.read_text())
    corr = corrections.load(sp); rep = corrections.replaced(corr); relab = {r["segment"]: r["corrected"] for r in corr["relabel"]}
    segs = {g["id"]: g for g in side["segments"] if g.get("duration") and not g["deleted"]}
    for g in segs.values():
        g["activity"] = relab.get(g["id"], g.get("activity"))
    walks = [g for g in segs.values() if g["kind"] == "teach" and g["activity"] == "walking" and g["id"] not in rep]
    empties = [(f"E{g['id']}.{k}", g["t_start"] + 40 * k, g["t_start"] + 40 * (k + 1)) for g in segs.values() if g["kind"] in ("baseline", "test") for k in range(7)]
    wins = [(g["id"], g["t_start"] + 10, g["t_start"] + 50) for g in walks] + empties
    extra = [13, 17, 24, 30]                                      # redone originals (strong movement, cause not established), careful standing, for the spectra
    wins += [(f"X{i}", segs[i]["t_start"] + 10, segs[i]["t_start"] + 50) for i in extra]
    full = [(f"W{g['id']}", g["t_start"], g["t_stop"]) for g in walks if not g.get("mark") and g["place"] in OWN]
    circ = [(f"C{g['id']}", g["t_start"], g["t_stop"]) for g in walks if g.get("mark")]
    data = rawwin.load(sp.parent / side["raw_file"], wins + full + circ)

    # ---------- F: cadence ----------
    emp = []
    for key, t0, t1 in empties:
        sc = [peak_score(first_pc(*data[key][tx][:1], data[key][tx][2], t0, t1))[0] for tx in (1, 2, 3)]
        emp.append(max(sc))
    thr = float(np.percentile(emp, 95))
    print(f"F. nobody-home chunks: {len(emp)} x 40 s; peak score (best of 3 links) median {np.median(emp):.1f}, 95th percentile {thr:.1f}")
    rows = []
    for g in sorted(walks, key=lambda g: g["t_start"]):
        t0, t1 = g["t_start"] + 10, g["t_start"] + 50
        links = [OWN[g["place"]]] if g["place"] in OWN else [1, 2, 3]
        best = max((peak_score(first_pc(data[g["id"]][tx][0], data[g["id"]][tx][2], t0, t1)) for tx in links), key=lambda x: x[0])
        rows.append((g, best)); above = best[0] > thr
        print(f"  #{g['id']:2d} {g['place']:8s} {'circle ' + g['mark'] if g.get('mark') else 'whole room':12s} score {best[0]:6.1f} "
              f"{'ABOVE' if above else '     '} peak {best[1]:.2f} Hz = {60 * best[1]:.0f} per min")
    k = sum(r[1][0] > thr for r in rows)
    print(f"  primary: {k}/{len(rows)} walking steps with a 1.3-2.5 Hz peak above the nobody-home 95th percentile")
    big = [60 * r[1][1] for r in rows if r[1][0] > thr]
    if big:
        print(f"  their peak rates: {sorted(round(x) for x in big)} per min (median {np.median(big):.0f})")
    # short-time spectra (Doppler up to 50 Hz) of the first principal component at the full packet rate
    print("\nshort-time spectra, share of 0.5-50 Hz power in 0.5-2 / 2-10 / 10-50 Hz (own board or the strongest link):")
    examples = [("walking, Room A (#6)", 6), ("walking, Room C (#14)", 14), ("redone original, Room B (#13)", "X13"), ("redone original, Room A (#17)", "X17"),
                ("standing, Room B (#24)", "X24"), ("standing, redo Room B (#30)", "X30"), ("nobody home", "E33.2")]
    fig = svgplot.Fig(title="Short-time spectra: share of power by band (own board), walking vs in-place vs still",
                      xlabel="band (Hz)", ylabel="share of 0.5-50 Hz power", xlim=(0.5, 3.5), ylim=(0, 1))
    cols = ["#882255", "#D55E00", "#0072B2", "#56B4E9", "#009E73", "#7F7F7F", "#CC79A7"]
    for (name, key), col in zip(examples, cols):
        seg_id = int(str(key).lstrip("XE").split(".")[0])
        g = segs[seg_id]; tx = OWN.get(g.get("place"), 2)
        tt, _, cs = data[key][tx]
        t0 = tt[0]; t1 = min(tt[-1], t0 + 40)
        pc = first_pc(tt, cs, t0, t1, hz=100.0, band=(0.5, 50.0))
        P = np.abs(np.fft.rfft(pc * np.hanning(len(pc)))) ** 2; f = np.fft.rfftfreq(len(pc), 0.01)
        tot = P[(f >= 0.5) & (f <= 50)].sum()
        sh = [P[(f >= a) & (f < b)].sum() / tot for a, b in ((0.5, 2), (2, 10), (10, 50))]
        print(f"  {name:28s} " + "  ".join(f"{100 * s:4.0f} %" for s in sh))
        fig.line([1, 2, 3], sh, color=col, width=2, label=name); fig.points([1, 2, 3], sh, color=col, r=4)
    fig.text(1, -0.06, "0.5-2", size=11, anchor="middle"); fig.text(2, -0.06, "2-10", size=11, anchor="middle"); fig.text(3, -0.06, "10-50", size=11, anchor="middle")
    svg_png(fig, "2026-12-21_spectra_bands.svg")

    # ---------- G: near / middle / far over time during whole-room walks (untested) ----------
    print("\nG. zones from the own board's motion correlation, calibrated on the small circles (one round, untested):")
    cal = {}
    for key, t0, t1 in circ:
        g = segs[int(key[1:])]; tx = OWN[g["place"]]
        a = np.nanmedian([v for _, v in acf_windows(*data[key][tx], t0 + 5, t1)])
        cal.setdefault(g["place"], []).append((float(min(g["mark_dist"].values())), float(a)))
    for room in cal:
        cal[room].sort()
        print(f"  {room}: " + ", ".join(f"{d:.2f} m -> {a:+.3f}" for d, a in cal[room]))
    fig = svgplot.Fig(w=1000, h=420, title="Untested: estimated distance from the door board during whole-room walks",
                      xlabel="seconds into the walk", ylabel="estimated distance (m)", xlim=(0, 120), ylim=(0, 4.2))
    for key, t0, t1 in full:
        g = segs[int(key[1:])]; room = g["place"]; tx = OWN[room]
        pts = cal[room]; d_ = np.log([p[0] for p in pts]); a_ = np.array([p[1] for p in pts])
        if not np.all(np.diff(a_) < 0):
            print(f"  {room}: calibration not monotonic, skipped"); continue
        series = acf_windows(*data[key][tx], t0, t1)
        est = [(tm - t0, float(np.exp(np.interp(-v, -a_, d_)))) for tm, v in series if np.isfinite(v)]
        zones = [("near" if e < 1 else "middle" if e <= 2.5 else "far") for _, e in est]
        share = {z: f"{100 * zones.count(z) / len(zones):.0f}%" for z in ("near", "middle", "far")}
        print(f"  #{g['id']} {room} whole-room walk: time near / middle / far {share}")
        fig.line([e[0] for e in est], [e[1] for e in est], color=svgplot.PALETTE[room], width=1.6, label=f"#{g['id']} {room}")
    fig.line([0, 120], [1, 1], color="#bbb", width=1, dash="4,4"); fig.line([0, 120], [2.5, 2.5], color="#bbb", width=1, dash="4,4")
    svg_png(fig, "2026-12-21_zones_untested.svg")
    print("figures: docs/results/img/2026-12-21_spectra_bands.*, 2026-12-21_zones_untested.*")


if __name__ == "__main__":
    main()
