"""S3 (exploratory; plan committed before any outcome: 9585ec5, docs/results/2026-12-22_external_datasets_plan.md):
do other ESP32-family receivers show what ours (pink, a classic ESP32) shows?
 (a) the field level ratio per packet (legacy over HT mean amplitude) and its steps of 3 dB or more;
 (b) the white floor with each training field scaled on its own and with both scaled together;
 (c) S18's fixed packet-level pattern: the first component of each packet's deviation from the recording's mean shape
     (dB, per-field scaled), its share, whether it is one pattern across recordings, and whether it is OUR pattern
     (S18b's estimate: 2026-12-20 01:39, nobody home, orange).
Nobody recordings only: 3DO b1-b3 of three days (one ESP32-S3 receiver), Wallhack1.8k b1 of LOS and NLOS for each of its
two systems (ESP32-S3; BQ and PIFA), and ours with the same code (2026-12-20 01:39 #1, 2026-12-21 #33; three links each).

    ~/.venvs/csi-wifi/bin/python -I phase1/analysis/2026-12-22_s3_receivers.py <3DO cache> <Wallhack cache>
"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import extdata, rawwin  # noqa: E402
_s = importlib.util.spec_from_file_location("sns", HERE / "score_next_session.py"); sns = importlib.util.module_from_spec(_s); sys.modules["sns"] = sns; _s.loader.exec_module(sns)
_b = importlib.util.spec_from_file_location("s18b", HERE / "2026-12-22_s18b_fixed_pattern_gain.py"); s18b = importlib.util.module_from_spec(_b); _b.loader.exec_module(s18b)
G = rawwin.GOOD; LF = rawwin.LTF[G]; K = rawwin.K108[G]; FIELDS = {0: np.where(LF == 0)[0], 1: np.where(LF == 1)[0]}
D3 = ROOT / "data/external/3DO/unzipped/3DO"; WH = ROOT / "data/external/wallhack1.8k/unzipped/wallhack1.8k"
OURS = [("2026-12-20_013941", 1), ("2026-12-21_223210", 33)]


def theirs(c3, cw):
    out = []
    for p in sorted(D3.glob("d*/b*/csiposreg.csv")):
        d = extdata.cached(p, c3); out.append((f"3DO {p.parent.parent.name}/{p.parent.name}", "3DO", d["t"], d["seq"], d["csi"]))
    for sc in ("LOS", "NLOS"):
        for sy in ("BQ", "PIFA"):
            d = extdata.cached(WH / sc / sy / "b1.csv", cw); out.append((f"Wallhack {sc}/{sy} b1", f"Wallhack {sy}", d["t"], d["seq"], d["csi"]))
    return [(n, rx, t[t >= 60.0], s[t >= 60.0], c[t >= 60.0]) for n, rx, t, s, c in out]     # nobody recordings from 60 s


def ours():
    out = []
    for stamp, sid in OURS:
        side = json.loads((ROOT / f"phase1/data/{stamp}_session.json").read_text()); g = next(x for x in side["segments"] if x["id"] == sid)
        D = rawwin.load((ROOT / "phase1/data") / side["raw_file"], [("p", g["t_start"] + 60, g["t_stop"])])["p"]
        for tx in sorted(D):
            t, seq, csi = D[tx]; o = np.argsort(np.asarray(seq), kind="stable"); t, seq, csi = np.asarray(t)[o], np.asarray(seq).astype(np.int64)[o], np.asarray(csi)[o]
            keep = np.concatenate([[True], np.diff(seq) > 0]); out.append((f"ours {stamp[:10]} #{sid} {('orange', 'white', 'yellow')[tx - 1]}", "ours (pink)", t[keep], seq[keep], csi[keep]))
    return out


def measures(t, seq, csi, v0):
    A = np.abs(csi[:, G]).astype(np.float64); ok = (A[:, FIELDS[0]].mean(1) > 0) & (A[:, FIELDS[1]].mean(1) > 0); A, seq = A[ok], seq[ok]
    rho = A[:, FIELDS[0]].mean(1) / A[:, FIELDS[1]].mean(1); dev = 20 * np.log10(rho / np.median(rho))
    p = np.where(np.diff(seq) == 1)[0]
    pf = sns.perfield(csi[ok]); jt = A / np.maximum(A.mean(1, keepdims=True), 1e-9)
    def floor(a): return 10 * np.log10(((a[p + 1] - a[p]) ** 2).mean() / 2)
    db = 20 * np.log10(np.maximum(pf, 1e-3)); comp = {}
    for f, idx in FIELDS.items():
        X = db[:, idx] - db[:, idx].mean(0); X = X - X.mean(1, keepdims=True); Xc = X - X.mean(0)
        _, sv, vt = np.linalg.svd(Xc, full_matrices=False); d = np.diff(Xc, axis=0); dr = d - np.outer(d @ v0[f], v0[f])
        comp[f] = dict(v=vt[0], share=float(sv[0] ** 2 / (sv ** 2).sum()), with_ours=float(abs(np.corrcoef(vt[0], v0[f])[0, 1])), ours_removes=float(1 - (dr ** 2).sum() / (d ** 2).sum()))
    return dict(n=int(len(A)), ratio=float(np.median(rho)), off3=float(np.mean(np.abs(dev) > 3)), p5=float(np.percentile(dev, 5)), p95=float(np.percentile(dev, 95)),
                floor_pf=float(floor(pf)), floor_joint=float(floor(jt)), comp=comp)


def main():
    c3, cw = Path(sys.argv[1]), Path(sys.argv[2]); v0 = s18b.pattern()
    rows = [(n, rx, measures(t, s, c, v0)) for n, rx, t, s, c in ours() + theirs(c3, cw)]
    print("S3, the receivers (exploratory; plan 9585ec5). Nobody recordings from 60 s; ours with the same code.\n")
    print("(a) field level ratio per packet and (b) the white floor")
    for n, rx, m in rows:
        print(f"  {n:34s} {m['n']:6d} packets: ratio median {m['ratio']:.2f}, packets 3 dB or more off {100 * m['off3']:5.1f} % (5-95 %: {m['p5']:+.1f} to {m['p95']:+.1f} dB); "
              f"floor per field {m['floor_pf']:.1f} dB, both together {m['floor_joint']:.1f} dB ({m['floor_joint'] - m['floor_pf']:+.1f})")
    print("\n(c) the fixed pattern, per field")
    vbest = {}
    for f in (0, 1):
        nm = "legacy" if f == 0 else "HT"
        print(f"  {nm}:")
        for rx in ("ours (pink)", "3DO", "Wallhack BQ", "Wallhack PIFA"):
            sel = [(n, m) for n, r_, m in rows if r_ == rx]; V = np.array([m["comp"][f]["v"] for _, m in sel])
            cross = np.abs(np.corrcoef(V)); iu = np.triu_indices(len(V), 1)
            print(f"    {rx:14s} ({len(sel)} recordings): first component's share median {100 * np.median([m['comp'][f]['share'] for _, m in sel]):.0f} % "
                  f"[{100 * min(m['comp'][f]['share'] for _, m in sel):.0f}-{100 * max(m['comp'][f]['share'] for _, m in sel):.0f}]; one pattern across its recordings? |corr| median {np.median(cross[iu]):.2f} "
                  f"[{cross[iu].min():.2f}-{cross[iu].max():.2f}]; with ours (S18b) |corr| median {np.median([m['comp'][f]['with_ours'] for _, m in sel]):.2f} "
                  f"[{min(m['comp'][f]['with_ours'] for _, m in sel):.2f}-{max(m['comp'][f]['with_ours'] for _, m in sel):.2f}]; our pattern removes {100 * np.median([m['comp'][f]['ours_removes'] for _, m in sel]):.0f} % "
                  f"[{100 * min(m['comp'][f]['ours_removes'] for _, m in sel):.0f}-{100 * max(m['comp'][f]['ours_removes'] for _, m in sel):.0f}] of the packet-to-packet difference power")
            print("      per recording, |corr| with ours: " + ", ".join(f"{n.split(' ', 1)[1]} {m['comp'][f]['with_ours']:.2f}" for n, m in sel))
            ref = int(np.argmax(cross.sum(1))); keep = cross[ref] >= 0.5      # the medoid, and the recordings that share its component
            vm = V[keep] * np.sign(V[keep] @ V[ref])[:, None]; vbest[(rx, f)] = vm.mean(0) / np.linalg.norm(vm.mean(0))
        print(f"    (a random direction would remove about {100 / len(FIELDS[f]):.0f} %: one of {len(FIELDS[f])} subcarriers' worth)")
        for a, b in (("3DO", "Wallhack BQ"), ("3DO", "Wallhack PIFA"), ("Wallhack BQ", "Wallhack PIFA")):
            print(f"    between {a} and {b} (the component their recordings share, sign-aligned to the medoid): |corr| {abs(np.corrcoef(vbest[(a, f)], vbest[(b, f)])[0, 1]):.2f}")
        kk = K[FIELDS[f]]
        for rx in ("ours (pink)", "3DO", "Wallhack BQ", "Wallhack PIFA"):
            v = vbest[(rx, f)]; top = np.argsort(-np.abs(v))[:12]
            print(f"    largest weights, {rx:14s}: " + " ".join(f"{int(kk[i]):+d}{'+' if v[i] * np.sign(v[top[0]]) > 0 else '-'}" for i in sorted(top, key=lambda i: kk[i])))
    print("\n  PLAN: the same pattern as pink's if the median |corr| with ours is 0.8 or more in both fields; a pattern of their own if their recordings agree"
          " (0.8 or more) but not with ours (below 0.5); none if the first component carries under 15 % or their recordings disagree (below 0.5)")
    for rx in ("3DO", "Wallhack BQ", "Wallhack PIFA"):
        verdict, same = [], []
        for f in (0, 1):
            sel = [m for n, r_, m in rows if r_ == rx]; V = np.array([m["comp"][f]["v"] for m in sel]); cross = np.abs(np.corrcoef(V))[np.triu_indices(len(V), 1)]
            share = np.median([m["comp"][f]["share"] for m in sel]); wo = np.median([m["comp"][f]["with_ours"] for m in sel]); agree = np.median(cross)
            met = [c for c, ok in (("pink's (0.8 or more with ours)", wo >= 0.8), ("their own (agree 0.8 or more, under 0.5 with ours)", agree >= 0.8 and wo < 0.5),
                                   ("none (share under 15 % or agree under 0.5)", share < 0.15 or agree < 0.5)) if ok] or ["in between"]
            same.append(wo >= 0.8); verdict.append(f"{'legacy' if f == 0 else 'HT'}: share {100 * share:.0f} %, agree {agree:.2f}, with ours {wo:.2f} -> " + " AND ".join(met))
        print(f"  {rx}: " + "; ".join(verdict) + f". THE SAME PATTERN AS PINK'S (both fields): {'YES' if all(same) else 'NO'}")


if __name__ == "__main__":
    main()
